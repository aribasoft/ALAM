from datetime import timedelta
from uuid import UUID

from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils.timezone import now
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from authentication.admin_views import Pages
from authentication.models import AuditEvent
from authentication.security import grants, limit
from authentication.views import failure

from . import serializers as s
from . import ssh, tasks, vault
from .idempotency import once
from .models import Node, NodeGroup, Operation


def audit(request, obj, action, **metadata):
    AuditEvent.objects.create(
        actor_id=request.user.pk,
        actor=request.user.username,
        action=action,
        target_type=obj._meta.model_name,
        target_id=str(obj.pk),
        metadata={"request_id": request.META["ALAM_REQUEST_ID"], **metadata},
        ip_address=request.META["REMOTE_ADDR"],
    )


def conflict(request):
    return failure(
        request,
        409,
        "conflict",
        "Check for a duplicate name, endpoint or active operation.",
    )


def pinned(request, node):
    if node.host_key_status == "mismatch":
        return failure(
            request,
            409,
            "host_key_mismatch",
            "Host key changed. Investigate before verifying again.",
        )
    return failure(request, 409, "host_key_unverified", "Verify the host key first.")


class Base(APIView):
    serializer_class = s.NodeInfo

    def handle_exception(self, exc):
        if isinstance(exc, ValidationError):
            hints = {
                "name": "Use a name without spaces or special characters.",
                "hostname": "Enter a valid hostname.",
                "ip_address": "Enter an IPv4 or IPv6 address.",
                "ssh_port": "Enter a port between 1 and 65535.",
                "ssh_user": "Enter a valid Linux username.",
                "group_id": "Choose an existing group.",
                "tags": "Use lowercase tags without spaces.",
                "credential": "Use an unencrypted Ed25519 OpenSSH private key.",
            }
            if isinstance(exc.detail, dict):
                for field, hint in hints.items():
                    if field in exc.detail:
                        return failure(self.request, 400, "validation_error", hint)
            if isinstance(self, Credential) or (
                isinstance(exc.detail, list)
                and str(exc.detail[0]).startswith("Expected an unencrypted")
            ):
                return failure(
                    self.request, 400, "validation_error", hints["credential"]
                )
        if isinstance(exc, IntegrityError):
            return conflict(self.request)
        return super().handle_exception(exc)


class Groups(Base):
    grants = {"GET": "node:read", "POST": "node:update"}

    @extend_schema(operation_id="groups", responses=dict)
    def get(self, request):
        pages = Pages()
        return pages.get_paginated_response(
            pages.paginate_queryset(
                NodeGroup.objects.order_by("name").values("id", "name"), request
            )
        )

    @extend_schema(
        operation_id="createGroup", request=s.GroupName, responses={201: dict}
    )
    @transaction.atomic
    def post(self, request):
        group = NodeGroup.objects.create(**s.validated(s.GroupName, request))
        audit(request, group, "group.created")
        return Response({"id": group.pk, "name": group.name}, 201)


class Group(Base):
    grants = {"PATCH": "node:update", "DELETE": "node:delete"}

    @extend_schema(operation_id="editGroup", request=s.GroupName, responses=dict)
    @transaction.atomic
    def patch(self, request, id):
        group = get_object_or_404(NodeGroup.objects.select_for_update(), pk=id)
        group.name = s.validated(s.GroupName, request)["name"]
        group.save()
        audit(request, group, "group.updated")
        return Response({"id": id, "name": group.name})

    @extend_schema(operation_id="removeGroup", responses={204: None})
    @transaction.atomic
    def delete(self, request, id):
        group = get_object_or_404(NodeGroup, pk=id)
        audit(request, group, "group.deleted")
        group.delete()
        return Response(status=204)


class Nodes(Base):
    grants = {"GET": "node:read", "POST": "node:create"}

    @extend_schema(operation_id="nodes", responses=dict)
    def get(self, request):
        qs = Node.objects.prefetch_related("credentials").order_by("name")
        q = request.query_params
        if query := q.get("search"):
            qs = qs.filter(
                Q(name__icontains=query)
                | Q(hostname__icontains=query)
                | Q(ip_address__icontains=query)
            )
        if tag := q.get("tag"):
            qs = qs.filter(tags__contains=[tag])
        if group := q.get("group"):
            try:
                qs = qs.filter(group_id=UUID(group))
            except ValueError:
                raise ValidationError from None
        for flag in ("status", "os_family"):
            if q.get(flag):
                qs = qs.filter(**{flag: q[flag]})
        pages = Pages()
        return pages.get_paginated_response(
            s.NodeInfo(pages.paginate_queryset(qs, request), many=True).data
        )

    @extend_schema(
        operation_id="addNode", request=s.NewNode, responses={201: s.NodeInfo}
    )
    def post(self, request):
        data = s.validated(s.NewNode, request)
        if "credential" in data and "credential:write" not in grants(request.user):
            raise PermissionDenied

        def create():
            credential = data.pop("credential", None)
            node = Node.objects.create(**data)
            if credential:
                vault.rotate(node, credential["private_key"])
                audit(
                    request, node, "credential.created", purpose="automation", version=1
                )
            audit(request, node, "node.created")
            return node.pk

        return once(
            request,
            data,
            create,
            lambda pk: Response(s.NodeInfo(get_object_or_404(Node, pk=pk)).data, 201),
        )


def lock(id):
    return get_object_or_404(Node.objects.select_for_update(), pk=id)


class Detail(Base):
    grants = {"GET": "node:read", "PATCH": "node:update", "DELETE": "node:delete"}

    @extend_schema(operation_id="node")
    def get(self, request, id):
        return Response(
            s.NodeInfo(get_object_or_404(Node, pk=id), context={"detail": True}).data
        )

    @extend_schema(operation_id="editNode", request=s.NodePatch)
    @transaction.atomic
    def patch(self, request, id):
        node = lock(id)
        if tasks.busy(node):
            return conflict(request)
        before = ssh.endpoint(node)
        for field, value in s.validated(s.NodePatch, request, True).items():
            setattr(node, field, value)
        if before != ssh.endpoint(node):
            node.revisions.update(active=False)
            node.host_key_status = "unverified"
            node.status = node.os_family = "unknown"
            node.last_seen_at = None
            node.last_error = ""
            audit(request, node, "host.invalidated")
        node.save()
        audit(request, node, "node.updated")
        return Response(s.NodeInfo(node).data)

    @extend_schema(operation_id="removeNode", responses={204: None})
    @transaction.atomic
    def delete(self, request, id):
        node = lock(id)
        if tasks.busy(node):
            return conflict(request)
        audit(request, node, "node.deleted")
        node.delete()
        return Response(status=204)


class Credential(Base):
    grants = {"POST": "credential:write"}

    @extend_schema(
        operation_id="setCredential", request=s.Credential, responses={204: None}
    )
    @transaction.atomic
    def post(self, request, id):
        node = lock(id)
        if tasks.busy(node):
            return conflict(request)
        key = vault.rotate(node, s.validated(s.Credential, request)["private_key"])
        audit(
            request,
            node,
            "credential.rotated",
            version=key.version,
            purpose=key.purpose,
        )
        return Response(status=204)


class Discover(Base):
    grants = {"POST": "node:verify_host"}

    @extend_schema(operation_id="discoverHost", request=None, responses=dict)
    @transaction.atomic
    def post(self, request, id):
        limit("discover", str(request.user.pk), 20)
        node = lock(id)
        if not node.enabled or tasks.busy(node):
            return conflict(request)
        try:
            key = ssh.discover(node)
        except Exception:
            audit(request, node, "host.discovery_failed")
            return failure(
                request, 503, "dependency_unavailable", "SSH discovery failed."
            )
        old = node.revisions.filter(active=True).first()
        if old and old.verified_at and old.public_key == key["public_key"]:
            return conflict(request)
        if old and old.verified_at:
            node.host_key_status = "mismatch"
            node.status = "unreachable"
            node.save()
            audit(request, node, "host.mismatch")
        node.revisions.update(active=False)
        rev = node.revisions.create(endpoint=ssh.endpoint(node), **key)
        audit(request, node, "host.discovered")
        return Response(
            {
                "candidate_id": rev.pk,
                "algorithm": rev.algorithm,
                "fingerprint": rev.fingerprint,
            }
        )


class Confirm(Base):
    grants = {"POST": "node:verify_host"}

    @extend_schema(operation_id="verifyHost", request=s.Trust)
    @transaction.atomic
    def post(self, request, id):
        node = lock(id)
        data = s.validated(s.Trust, request)
        rev = node.revisions.filter(
            pk=data["candidate_id"],
            active=True,
            verified_at=None,
            endpoint=ssh.endpoint(node),
            discovered_at__gt=now() - timedelta(minutes=10),
        ).first()
        if not rev or not node.enabled:
            return failure(
                request, 409, "stale_revision", "Discover a fresh candidate."
            )
        if rev.fingerprint != data["fingerprint"]:
            audit(request, node, "host.confirmation_failed")
            return failure(
                request, 409, "host_key_mismatch", "Fingerprint does not match."
            )
        rev.verifier = request.user.pk
        rev.verified_at = now()
        rev.save()
        node.host_key_status = "verified"
        node.save()
        audit(request, node, "host.verified", revision=str(rev.pk))
        return Response(s.NodeInfo(node).data)


class Submit(Base):
    grants = {"POST": "node:execute"}

    def submit(self, request, id, kind):
        if request.data:
            raise ValidationError

        def create():
            node = lock(id)
            if not node.enabled or tasks.busy(node):
                return conflict(request)
            rev = node.revisions.filter(
                active=True, verified_at__isnull=False, endpoint=ssh.endpoint(node)
            ).first()
            if not rev or node.host_key_status != "verified":
                return pinned(request, node)
            key = node.credentials.filter(purpose="automation").first()
            if not key:
                return failure(request, 409, "conflict", "Add an automation key first.")
            op = Operation.objects.create(
                node=node,
                kind=kind,
                actor=request.user.username,
                actor_id=request.user.pk,
                ip=request.META["REMOTE_ADDR"],
                revision=rev.pk,
                credential_version=key.version,
            )
            audit(request, node, "node." + kind + ".queued", operation_id=str(op.pk))
            transaction.on_commit(lambda: tasks.dispatch(op.pk))
            return op.pk

        def result(pk):
            op = get_object_or_404(Operation, pk=pk, node_id=id)
            return Response({"probe_id": op.pk}, 202)

        return once(request, {}, create, result)


class Collect(Base):
    grants = {"POST": "node:execute"}

    @extend_schema(operation_id="collectInfo", request=None, responses={202: dict})
    def post(self, request, id):
        from automation.views import launch

        if request.data:
            raise ValidationError
        if "job:create" not in grants(request.user):
            raise PermissionDenied
        get_object_or_404(Node, pk=id)
        return launch(
            request,
            {"playbook": "system_info", "params": {}, "targets": {"node_ids": [id]}},
            202,
        )


class TestConnection(Submit):
    @extend_schema(operation_id="testConnection", request=None, responses={202: dict})
    def post(self, request, id):
        return self.submit(request, id, "probe")


class Probe(Base):
    grants = {"GET": "node:execute"}

    @extend_schema(operation_id="probe", responses=dict)
    def get(self, request, id):
        op = get_object_or_404(Operation, pk=id, kind="probe")
        if op.expired:
            return Response(
                {
                    "node_id": op.node_id,
                    "status": "unreachable",
                    "checks": {},
                    "error": "expired",
                    "checked_at": now(),
                }
            )
        return Response(op.result or {"status": op.state})


class Metrics(Base):
    grants = {"GET": "metrics:read"}

    @extend_schema(operation_id="snapshot", responses=dict)
    def get(self, request, id):
        if "node:read" not in grants(request.user):
            raise PermissionDenied
        node = get_object_or_404(Node, pk=id)
        snapshot = (
            node.snapshots.filter(facts__endpoint=ssh.endpoint(node))
            .order_by("-collected_at")
            .first()
        )
        if not snapshot:
            return failure(request, 404, "not_found", "No snapshot available.")
        return Response(
            {
                "node_id": id,
                "id": snapshot.pk,
                "collected_at": snapshot.collected_at,
                **snapshot.facts["metrics"],
            }
        )


class Summary(Base):
    grants = {"GET": "dashboard:read"}

    @extend_schema(operation_id="summary", responses=dict)
    def get(self, request):
        counts = Node.objects.aggregate(
            total_nodes=Count("pk"),
            **{
                status: Count("pk", filter=Q(status=status))
                for status in ("online", "offline", "unreachable")
            },
        )
        from automation.views import info, visible

        jobs = visible(request.user)
        totals = {
            row["status"]: row["total"]
            for row in jobs.order_by().values("status").annotate(total=Count("pk"))
        }
        return Response(
            {
                **counts,
                "jobs_by_status": totals,
                "recent_jobs": [info(j) for j in jobs[:3]],
            }
        )
