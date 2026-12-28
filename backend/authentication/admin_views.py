from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from . import serializers as s
from .models import AuditEvent, Factor, Role, User
from .security import RequireGrant, audit, grants, limit
from .views import clear_refresh, failure


def password(user: User, raw: str) -> None:
    try:
        validate_password(raw, user)
    except ValidationError as exc:
        raise serializers.ValidationError({"password": exc.messages}) from exc
    user.set_password(raw)


def lock_admin(request, grant: str) -> None:
    # Serialize admin writes and recheck the actor after waiting.
    Role.objects.select_for_update().get(name="Admin")
    actor = User.objects.select_for_update().get(pk=request.user.pk)
    if (
        grant not in grants(actor)
        or not actor.logins.filter(pk=request.auth["sid"], revoked=False).exists()
    ):
        raise PermissionDenied


class Pages(PageNumberPagination):
    page_size = 25
    page_size_query_param = "page_size"
    max_page_size = 100


class AdminList(generics.ListAPIView):
    permission_classes = (RequireGrant,)
    pagination_class = Pages
    grants = {"GET": "user:read"}


class Users(AdminList):
    serializer_class = s.UserInfo
    queryset = User.objects.select_related("role", "factor").order_by("username")
    grants = {"GET": "user:read", "POST": "user:create"}

    @extend_schema(operation_id="users")
    def get(self, request) -> Response:
        return self.list(request)

    @extend_schema(
        operation_id="addUser", request=s.NewUser, responses={201: s.UserInfo}
    )
    @transaction.atomic
    def post(self, request) -> Response:
        data = s.validated(s.NewUser, request.data)
        lock_admin(request, "user:create")
        user = User(
            username=User.normalize_username(data["username"]),
            role=data["role"],
            email=data.get("email"),
            must_change_password=True,
        )
        password(user, data["password"])
        try:
            with transaction.atomic():
                user.save()
        except IntegrityError:
            return failure(
                request, 409, "conflict", "Username or email already exists."
            )
        audit(request, "user.created", target=user)
        return Response(s.UserInfo(user).data, status=201)


class Detail(APIView):
    permission_classes = (RequireGrant,)
    grants = {"GET": "user:read", "PATCH": "user:update", "DELETE": "user:delete"}

    @extend_schema(operation_id="user", responses=s.UserInfo)
    def get(self, request, id) -> Response:
        return Response(s.UserInfo(get_object_or_404(User, pk=id)).data)

    @extend_schema(operation_id="editUser", request=s.UserPatch, responses=s.UserInfo)
    def patch(self, request, id) -> Response:
        return self.update(request, id, s.validated(s.UserPatch, request.data))

    @extend_schema(operation_id="removeUser", responses={204: None})
    def delete(self, request, id) -> Response:
        return self.update(request, id, {"is_active": False})

    @transaction.atomic
    def update(self, request, id, data) -> Response:
        lock_admin(request, self.grants[request.method])
        target = get_object_or_404(User.objects.select_for_update(), pk=id)
        if target.pk == request.user.pk:
            audit(request, "user.self_change_denied", target=target)
            return failure(
                request, 409, "conflict", "You cannot change your own role or status."
            )
        active = data.get("is_active", target.is_active)
        role = data.get("role", target.role)
        if (
            target.is_active
            and target.role
            and target.role.name == "Admin"
            and (not active or role.name != "Admin")
            and not User.objects.filter(is_active=True, role__name="Admin")
            .exclude(pk=id)
            .exists()
        ):
            return failure(request, 409, "conflict", "Keep at least one active Admin.")
        changed = target.role != role
        if changed:
            target.auditor = False
        target.role = role
        target.is_active = active
        email = data.get("email", target.email)
        email = email.lower() if email else None
        email_changed = target.email != email
        target.email = email
        if changed or not active or email_changed:
            target.reset_id = None
        try:
            with transaction.atomic():
                target.save()
        except IntegrityError:
            return failure(request, 409, "conflict", "Email already in use.")
        if email_changed:
            audit(request, "user.email_changed", target=target)
        if changed or not active or email_changed:
            target.logins.update(revoked=True)
        if changed:
            audit(request, "user.role_changed", target=target)
        audit(request, "user.updated" if active else "user.deactivated", target=target)
        if request.method == "DELETE":
            return Response(status=204)
        return Response(s.UserInfo(target).data)


class ResetPassword(APIView):
    permission_classes = (RequireGrant,)
    grants = {"POST": "user:update"}

    @extend_schema(
        operation_id="resetPassword", request=s.Password, responses={204: None}
    )
    @transaction.atomic
    def post(self, request, id) -> Response:
        lock_admin(request, "user:update")
        target = get_object_or_404(User.objects.select_for_update(), pk=id)
        if target.pk == request.user.pk:
            return failure(request, 409, "conflict", "Use change password.")
        password(target, s.validated(s.Password, request.data)["password"])
        target.must_change_password = True
        target.reset_id = None
        target.save(update_fields=["password", "must_change_password", "reset_id"])
        target.logins.update(revoked=True)
        audit(request, "password.reset_by_admin", target=target)
        return Response(status=204)


class ChangePassword(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(
        operation_id="changePassword", request=s.PasswordChange, responses={204: None}
    )
    @transaction.atomic
    def post(self, request) -> Response:
        limit("change-password", str(request.user.pk), 5)
        data = s.validated(s.PasswordChange, request.data)
        target = User.objects.select_for_update().get(pk=request.user.pk)
        if not target.check_password(data["current_password"]):
            audit(request, "password.change_denied", target=target)
            return failure(
                request, 403, "permission_denied", "Unable to change password."
            )
        if data["current_password"] == data["new_password"]:
            raise serializers.ValidationError(
                {"password": ["Choose a different password."]}
            )
        target.must_change_password = False
        password(target, data["new_password"])
        target.reset_id = None
        target.save(update_fields=["password", "must_change_password", "reset_id"])
        target.logins.update(revoked=True)
        audit(request, "password.changed", target=target)
        return clear_refresh(Response(status=204))


class Roles(AdminList):
    serializer_class = s.RoleInfo
    queryset = Role.objects.order_by("name")

    @extend_schema(operation_id="roles")
    def get(self, request) -> Response:
        return self.list(request)


class Audit(AdminList):
    serializer_class = s.AuditInfo
    grants = {"GET": "audit:read"}
    queryset = AuditEvent.objects.order_by("-id")

    def get_queryset(self):
        query = self.request.query_params.dict()
        for key in ("page", "page_size"):
            query.pop(key, None)
        filters = s.validated(s.AuditFilters, query)
        fields = {
            "actor": "actor_id",
            "date_from": "created_at__gte",
            "date_to": "created_at__lte",
        }
        return self.queryset.filter(**{fields.get(k, k): v for k, v in filters.items()})

    @extend_schema(operation_id="audit", parameters=[s.AuditFilters])
    def get(self, request) -> Response:
        return self.list(request)


class ChangeEmail(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(
        operation_id="changeEmail", request=s.EmailChange, responses={204: None}
    )
    @transaction.atomic
    def post(self, request) -> Response:
        limit("change-email", str(request.user.pk), 5)
        data = s.validated(s.EmailChange, request.data)
        user = User.objects.select_for_update().get(pk=request.user.pk)
        session = user.logins.filter(pk=request.auth["sid"], revoked=False)
        if not session.exists() or not user.check_password(data["password"]):
            audit(request, "email.change_denied", target=user)
            return failure(
                request, 403, "permission_denied", "Check your current password."
            )
        if (
            Factor.objects.filter(user=user, enabled=True).exists()
            and not session.filter(verified_until__gt=timezone.now()).exists()
        ):
            return failure(
                request,
                403,
                "mfa_required",
                "Verify a fresh code on your account page first.",
            )
        user.email = data["email"].lower()
        user.reset_id = None
        try:
            with transaction.atomic():
                user.save(update_fields=["email", "reset_id"])
        except IntegrityError:
            return failure(
                request, 409, "conflict", "Unable to use this email address."
            )
        user.logins.update(revoked=True)
        audit(request, "email.changed", target=user)
        return clear_refresh(Response(status=204))
