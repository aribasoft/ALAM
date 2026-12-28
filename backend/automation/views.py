from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import serializers as s
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from authentication.admin_views import Pages
from authentication.models import AuditEvent
from authentication.security import grants
from authentication.views import failure
from nodes.idempotency import once
from nodes.serializers import Strict, validated
from nodes.views import audit

from . import catalog, service, tasks
from .models import ACTIVE, RISKS, CatalogSync, ExecutionJob, Playbook


class Entry(s.ModelSerializer):
    class Meta:
        model = Playbook
        fields = (
            "slug",
            "name",
            "description",
            "enabled",
            "risk_level",
            "version",
            "parameter_schema",
            "supports_os",
        )


class Patch(Strict):
    enabled = s.BooleanField(required=False)
    description = s.CharField(required=False, max_length=500)
    risk_level = s.ChoiceField(required=False, choices=RISKS)


class Targets(Strict):
    node_ids = s.ListField(child=s.UUIDField(), allow_empty=False, required=False)
    group_ids = s.ListField(child=s.UUIDField(), allow_empty=False, required=False)

    def validate(self, data):
        if any(len(ids) != len(set(ids)) for ids in data.values()):
            raise ValidationError
        return data


class Launch(Strict):
    playbook = s.RegexField(r"\A[a-z][a-z0-9_]{0,79}\Z", trim_whitespace=False)
    targets = Targets()
    params = s.DictField()
    secret_refs = s.DictField(required=False)


def page(request, qs, render=list):
    pages = Pages()
    return pages.get_paginated_response(render(pages.paginate_queryset(qs, request)))


def visible(user):
    # All three built-in roles have fleet-wide read. No role without both grants can see targets.
    if {"node:read", "job:read"} <= grants(user):
        return ExecutionJob.objects.prefetch_related("targets").order_by(
            "-created_at", "id"
        )
    return ExecutionJob.objects.none()


def info(job):
    return {
        "id": job.pk,
        "status": job.status,
        "created_by": job.created_by,
        "created_at": job.created_at,
        "started_at": job.started_at,
        "finished_at": job.finished_at,
        "request_revision": job.request_revision,
        "params": job.frozen["params"],
        "playbook": {
            k: job.frozen[k] for k in ("slug", "name", "version", "risk_level")
        },
        "targets": [
            {
                "node_id": t.node_id,
                "node_name": t.node_name,
                "status": t.status,
                "changed": t.changed,
                "failed": t.failed,
                "unreachable": t.status == "unreachable",
                **({"message": t.message} if t.message else {}),
            }
            for t in job.targets.all()
        ],
    }


class Books(APIView):
    grants = {"GET": "playbook:read"}

    @extend_schema(operation_id="catalog", responses=dict)
    def get(self, request):
        q = request.query_params
        books = Playbook.objects.order_by("slug")
        if "enabled" in q:
            books = books.filter(enabled=s.BooleanField().run_validation(q["enabled"]))
        if "risk_level" in q:
            books = books.filter(risk_level=q["risk_level"])
        if tag := q.get("tag"):
            books = books.filter(slug__icontains=tag)
        return page(request, books, lambda items: Entry(items, many=True).data)


class Sync(APIView):
    grants = {"POST": "playbook:manage"}

    @extend_schema(operation_id="syncCatalog", request=None, responses=dict)
    def post(self, request):
        if request.data:
            raise ValidationError

        def update():
            row = CatalogSync.objects.create(counts=catalog.sync())
            audit(request, row, "catalog.synced", **row.counts)
            return row.pk

        return once(
            request,
            {},
            update,
            lambda pk: Response(CatalogSync.objects.get(pk=pk).counts),
        )


class Book(APIView):
    grants = {"GET": "playbook:read", "PATCH": "playbook:manage"}

    @extend_schema(operation_id="playbook", responses=Entry)
    def get(self, request, slug):
        return Response(Entry(get_object_or_404(Playbook, slug=slug)).data)

    @extend_schema(operation_id="editPlaybook", request=Patch, responses=Entry)
    @transaction.atomic
    def patch(self, request, slug):
        book = get_object_or_404(Playbook.objects.select_for_update(), slug=slug)
        data = validated(Patch, request)
        if "enabled" in data and type(request.data["enabled"]) is not bool:
            raise ValidationError
        for key, value in data.items():
            setattr(book, key, value)
        if book.enabled:
            catalog.verify(book)
        book.version += 1
        book.save()
        audit(
            request,
            book,
            "playbook.updated",
            enabled=book.enabled,
            risk=book.risk_level,
        )
        return Response(Entry(book).data)


def deny(request, reason):
    slug = request.data.get("playbook") if isinstance(request.data, dict) else None
    if not isinstance(slug, str) or not catalog.SLUG.fullmatch(slug):
        slug = "invalid"
    AuditEvent.objects.create(
        actor_id=request.user.pk,
        actor=request.user.username,
        action="job.denied",
        target_type="playbook",
        target_id=slug[:64],
        metadata={"request_id": request.META["ALAM_REQUEST_ID"], "reason": reason},
        ip_address=request.META["REMOTE_ADDR"],
    )


def launch(request, data, status):
    def create():
        book = get_object_or_404(
            Playbook.objects.select_for_update(), slug=data["playbook"]
        )
        try:
            job = service.submit(request, book, data)
        except service.Blocked as exc:
            audit(request, book, "job.denied", reason=exc.code)
            return failure(
                request,
                409,
                exc.code,
                "Approval is unavailable."
                if exc.code == "approval_unavailable"
                else "Check enabled playbook, target trust, credentials and active jobs.",
            )
        transaction.on_commit(lambda: tasks.dispatch(job.pk))
        return job.pk

    return once(
        request,
        data,
        create,
        lambda pk: Response(
            info(get_object_or_404(visible(request.user), pk=pk)), status
        ),
    )


class Jobs(APIView):
    grants = {"GET": "job:read", "POST": "job:create"}

    @extend_schema(operation_id="jobs", responses=dict)
    def get(self, request):
        jobs = visible(request.user)
        q = request.query_params
        if v := q.get("status"):
            jobs = jobs.filter(status=v)
        if v := q.get("playbook"):
            jobs = jobs.filter(playbook__slug=v)
        if v := q.get("node"):
            jobs = jobs.filter(targets__node_id=s.UUIDField().run_validation(v))
        if v := q.get("created_by"):
            jobs = jobs.filter(actor_id=s.UUIDField().run_validation(v))
        for field, lookup in [("date_from", "gte"), ("date_to", "lte")]:
            if v := q.get(field):
                jobs = jobs.filter(
                    **{"created_at__" + lookup: s.DateTimeField().run_validation(v)}
                )
        return page(request, jobs, lambda items: [info(j) for j in items])

    @extend_schema(operation_id="launch", request=Launch, responses={201: dict})
    def post(self, request):
        try:
            return launch(request, validated(Launch, request), 201)
        except (Http404, ValidationError) as exc:
            # The launch transaction has rolled back, so this record survives.
            deny(request, "not_found" if isinstance(exc, Http404) else "invalid")
            raise


class Job(APIView):
    grants = {"GET": "job:read"}

    @extend_schema(operation_id="job", responses=dict)
    def get(self, request, id):
        return Response(info(get_object_or_404(visible(request.user), pk=id)))


class Cancel(APIView):
    grants = {"POST": "job:cancel"}

    @extend_schema(operation_id="cancelJob", request=None, responses=dict)
    def post(self, request, id):
        if request.data:
            raise ValidationError

        def cancel():
            job = get_object_or_404(visible(request.user).select_for_update(), pk=id)
            if job.status not in ACTIVE:
                service.audit(job, "cancel_denied", "already_finished", request.user)
                return failure(request, 409, "conflict", "Job already finished.")
            if job.status != "cancelling":
                service.transition(
                    job,
                    "cancelled" if job.status == "queued" else "cancelling",
                    "cancel_requested",
                    request.user,
                )
            return job.pk

        return once(
            request,
            {},
            cancel,
            lambda pk: Response(info(get_object_or_404(visible(request.user), pk=pk))),
        )


class Logs(APIView):
    grants = {"GET": "job:read"}

    @extend_schema(operation_id="jobLogs", responses=dict)
    def get(self, request, id):
        job = get_object_or_404(visible(request.user), pk=id)
        after = s.IntegerField(min_value=0).run_validation(
            request.query_params.get("after_sequence", 0)
        )
        return page(
            request,
            job.logs.filter(sequence__gt=after).values(
                "sequence", "stream", "content", "truncated"
            ),
        )
