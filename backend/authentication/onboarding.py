from uuid import uuid4

from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.db import transaction
from django.middleware.csrf import rotate_token
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import ValidationError as BadInput
from rest_framework.response import Response

from . import serializers as s
from .admin_views import password
from .models import Registration, Role, User
from .security import audit, limit
from .tasks import deliver_reset
from .views import Public, clear_refresh, csrf_check, failure


class Register(Public):
    @extend_schema(operation_id="registrationStatus", responses=s.RegistrationStatus)
    def get(self, request) -> Response:
        state = Registration.objects.filter(pk=1).first()
        available = not (state and state.completed) and not User.objects.exists()
        return Response(
            {
                "open": available,
                "code_issued": bool(
                    available and state and state.expires_at > timezone.now()
                ),
            }
        )

    @extend_schema(
        operation_id="registerAdmin",
        request=s.RegistrationInput,
        responses={201: s.UserInfo},
    )
    def post(self, request) -> Response:
        csrf_check(request)
        limit("registration", request.META["REMOTE_ADDR"], 5)
        data = s.validated(s.RegistrationInput, request.data)
        with transaction.atomic():
            role = Role.objects.select_for_update().get(name="Admin")
            state = Registration.objects.select_for_update().filter(pk=1).first()
            if User.objects.exists() or (state and state.completed):
                return failure(
                    request,
                    409,
                    "conflict",
                    "Registration is closed. Sign in or contact your administrator.",
                )
            digest = salted_hmac(
                "registration", data["code"], algorithm="sha256"
            ).hexdigest()
            if (
                not state
                or state.expires_at <= timezone.now()
                or not constant_time_compare(state.digest, digest)
            ):
                audit(request, "registration.denied")
                return failure(
                    request,
                    403,
                    "permission_denied",
                    "Invalid or expired registration code.",
                )
            user = User(
                username=User.normalize_username(data["username"]),
                role=role,
                email=data["email"],
            )
            password(user, data["password"])
            try:
                user.full_clean()
            except ValidationError as exc:
                raise BadInput(exc.message_dict) from exc
            user.save()
            state.completed = True
            state.digest = ""
            state.save(update_fields=["digest", "completed"])
            audit(request, "registration.completed", user, user)
            rotate_token(request)
            return Response(s.UserInfo(user).data, status=201)


class Forgot(Public):
    @extend_schema(
        operation_id="forgotPassword", request=s.ForgotPassword, responses={202: None}
    )
    def post(self, request) -> Response:
        csrf_check(request)
        limit("reset-ip", request.META["REMOTE_ADDR"], 5)
        address = s.validated(s.ForgotPassword, request.data)["email"].lower()
        limit("reset-email", address, 3)
        reset_id = uuid4()
        with transaction.atomic():
            user = (
                User.objects.select_for_update()
                .filter(email__iexact=address, is_active=True, role__isnull=False)
                .first()
            )
            if user:
                user.reset_id = reset_id
                user.save(update_fields=["reset_id"])
            audit(request, "password.reset_requested", target=user)
            # Enqueue the same operation for unknown addresses without sending email.
            transaction.on_commit(
                lambda: deliver_reset.apply_async(args=[str(reset_id)], expires=300)
            )
        return Response(status=202)


class Reset(Public):
    @extend_schema(
        operation_id="resetForgottenPassword",
        request=s.ResetInput,
        responses={204: None},
    )
    def post(self, request) -> Response:
        csrf_check(request)
        limit("reset-confirm", request.META["REMOTE_ADDR"], 10)
        data = s.validated(s.ResetInput, request.data)
        with transaction.atomic():
            user = (
                User.objects.select_for_update()
                .filter(reset_id=data["uid"], is_active=True, role__isnull=False)
                .first()
            )
            if not user or not default_token_generator.check_token(user, data["token"]):
                audit(request, "password.reset_denied")
                return failure(
                    request,
                    400,
                    "validation_error",
                    "This link is invalid or expired. Request a new one.",
                )
            if user.check_password(data["password"]):
                return failure(
                    request, 400, "validation_error", "Choose a different password."
                )
            password(user, data["password"])
            user.reset_id = None
            user.must_change_password = False
            user.save(update_fields=["reset_id", "must_change_password", "password"])
            user.logins.update(revoked=True)
            audit(request, "password.reset_completed", target=user)
            rotate_token(request)
        return clear_refresh(Response(status=204))
