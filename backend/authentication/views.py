import secrets
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.middleware.csrf import get_token, rotate_token
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import PermissionDenied, Throttled
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken, TokenError

from api.errors import envelope

from . import factors
from . import serializers as s
from .models import Factor, LoginSession, User
from .security import COOKIE_PATH, audit, issue, limit


def failure(request, status: int, code: str, message: str) -> Response:
    data = envelope(request, status)
    data["error"].update(code=code, message=message)
    return Response(data, status=status)


def csrf_check(request) -> None:
    try:
        SessionAuthentication().enforce_csrf(request)
    except PermissionDenied:
        audit(request, "auth.csrf_denied")
        raise PermissionDenied(code="csrf_failed") from None


def set_refresh(response: Response, value: str) -> Response:
    response.set_cookie(
        "refresh",
        value,
        max_age=int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds()),
        secure=True,
        httponly=True,
        samesite="Strict",
        path=COOKIE_PATH,
    )
    return response


def clear_refresh(response: Response) -> Response:
    response.set_cookie(
        "refresh",
        "",
        max_age=0,
        secure=True,
        httponly=True,
        samesite="Strict",
        path=COOKIE_PATH,
    )
    return response


class Public(APIView):
    authentication_classes = ()
    permission_classes = (AllowAny,)


class Csrf(Public):
    @extend_schema(operation_id="csrf", responses=s.Csrf)
    def get(self, request) -> Response:
        return Response({"csrf_token": get_token(request)})


class Login(Public):
    @extend_schema(operation_id="login", request=s.Login, responses=s.Access)
    def post(self, request) -> Response:
        csrf_check(request)
        data = s.validated(s.Login, request.data)
        username = User.normalize_username(data["username"])
        try:
            limit("login-ip", request.META["REMOTE_ADDR"], 5)
            limit("login-user", username.casefold(), 5, True)
        except Throttled:
            audit(request, "auth.login.throttled")
            raise
        with transaction.atomic():
            user = (
                User.objects.select_for_update()
                .filter(username__iexact=username)
                .first()
            )
            if not user:
                User().set_password(data["password"])
            valid = bool(
                user
                and user.check_password(data["password"])
                and user.is_active
                and user.role_id
            )
            if valid:
                factor = (
                    Factor.objects.select_for_update()
                    .filter(user=user, enabled=True)
                    .first()
                )
                if factor:
                    if "recovery_code" in data:
                        valid = factors.recover(factor, data["recovery_code"])
                        if valid:
                            audit(request, "mfa.recovery_used", user)
                    else:
                        valid = factors.consume(factor, data.get("otp", ""))
            if not valid:
                audit(request, "auth.login.failure", user)
                return failure(
                    request, 401, "authentication_failed", "Invalid credentials."
                )
            access, refresh = issue(user, LoginSession(user=user))
            audit(request, "auth.login.success", user)
            rotate_token(request)
            return set_refresh(
                Response({"access": access, "user": s.UserInfo(user).data}), refresh
            )


class Refresh(Public):
    @extend_schema(operation_id="refresh", request=None, responses=s.Refresh)
    def post(self, request) -> Response:
        csrf_check(request)
        rejected = failure(request, 401, "invalid_token", "Sign in again.")
        raw = request.COOKIES.get("refresh")
        if not raw:
            return rejected
        try:
            token = RefreshToken(raw)
            sid = token["sid"]
        except (TokenError, KeyError):
            audit(request, "auth.token.refresh_failure")
            return clear_refresh(rejected)
        limit("refresh", sid, 20)
        with transaction.atomic():
            # Match the user-before-session lock order used by password and role changes.
            user = User.objects.select_for_update().filter(pk=token["user_id"]).first()
            session = (
                LoginSession.objects.select_for_update()
                .filter(id=sid, user_id=token["user_id"])
                .first()
            )
            if (
                not user
                or not session
                or session.revoked
                or not user.is_active
                or not user.role_id
                or session.expires_at <= timezone.now()
            ):
                audit(request, "auth.token.refresh_failure")
                return clear_refresh(rejected)
            if session.refresh_jti != token["jti"]:
                session.revoked = True
                session.save(update_fields=["revoked"])
                audit(request, "auth.token.refresh_failure", user)
                return clear_refresh(
                    failure(request, 401, "token_reused", "Sign in again.")
                )
            access, refresh = issue(user, session)
            audit(request, "auth.token.refreshed", user)
            rotate_token(request)
            return set_refresh(Response({"access": access}), refresh)


class Logout(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(operation_id="logout", request=None, responses={204: None})
    @transaction.atomic
    def post(self, request) -> Response:
        csrf_check(request)
        request.user.logins.filter(id=request.auth["sid"]).update(revoked=True)
        audit(request, "auth.logout")
        return clear_refresh(Response(status=204))


class Me(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(operation_id="me", responses=s.UserInfo)
    def get(self, request) -> Response:
        return Response(s.UserInfo(request.user).data)


class Setup(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(operation_id="setupMfa", request=None, responses=s.Enrollment)
    @transaction.atomic
    def post(self, request) -> Response:
        user = User.objects.select_for_update().get(pk=request.user.pk)
        if Factor.objects.filter(user=user, enabled=True).exists():
            return failure(request, 409, "conflict", "MFA is already enabled.")
        uri = factors.enroll(user, request.auth["sid"])
        audit(request, "mfa.setup")
        return Response({"provisioning_uri": uri})


def new_codes(factor: Factor) -> list[str]:
    codes = [secrets.token_hex(16) for _ in range(8)]
    factor.recovery_hashes = [factors.digest(code) for code in codes]
    factor.save()
    return codes


def verify(request, setup: bool) -> Response:
    otp = s.validated(s.Otp, request.data)["otp"]
    sid = request.auth["sid"]
    limit("otp-user", str(request.user.pk), 5)
    limit("otp-session", sid, 5)
    with transaction.atomic():
        user = User.objects.select_for_update().get(pk=request.user.pk)
        factor = (
            Factor.objects.select_for_update()
            .filter(user=user, enabled=not setup)
            .first()
        )
        if (
            not factor
            or (
                setup
                and (
                    str(factor.setup_session) != sid
                    or factor.created_at < timezone.now() - timedelta(minutes=10)
                )
            )
            or not factors.consume(factor, otp)
        ):
            audit(request, "mfa.denied")
            return failure(
                request, 403, "mfa_required", "A fresh authenticator code is required."
            )
        if setup:
            factor.enabled = True
            codes = new_codes(factor)
            user.logins.exclude(id=sid).update(revoked=True)
            audit(request, "mfa.enabled")
            return Response({"recovery_codes": codes})
        until = timezone.now() + timedelta(seconds=300)
        user.logins.filter(id=sid, revoked=False).update(verified_until=until)
        audit(request, "mfa.step_up")
        return Response({"verified_until": until})


class Verify(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(operation_id="verifyMfa", request=s.Otp, responses=s.Recovery)
    def post(self, request) -> Response:
        return verify(request, True)


class StepUp(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(operation_id="stepUp", request=s.Otp, responses=s.Verified)
    def post(self, request) -> Response:
        return verify(request, False)


def change_factor(request, disable: bool) -> Response:
    data = s.validated(s.FactorChange, request.data)
    limit("otp-user", str(request.user.pk), 5)
    with transaction.atomic():
        user = User.objects.select_for_update().get(pk=request.user.pk)
        factor = (
            Factor.objects.select_for_update().filter(user=user, enabled=True).first()
        )
        if (
            disable
            and settings.ALAM_MFA_REQUIRED_FOR_ADMIN
            and user.role.name == "Admin"
        ):
            return failure(
                request,
                403,
                "mfa_required",
                "Admin accounts must keep two-factor authentication enabled.",
            )
        valid = False
        if (
            factor
            and user.check_password(data["password"])
            and user.logins.filter(pk=request.auth["sid"], revoked=False).exists()
        ):
            if "otp" in data:
                valid = factors.consume(factor, data["otp"])
            else:
                valid = factors.recover(factor, data["recovery_code"])
                if valid:
                    audit(request, "mfa.recovery_used")
        if not valid:
            audit(request, "mfa.change_denied")
            return failure(
                request,
                403,
                "mfa_required",
                "Check your password and use a fresh code.",
            )
        user.logins.update(verified_until=None)
        if disable:
            factor.delete()
            user.logins.update(revoked=True)
            audit(request, "mfa.disabled")
            return clear_refresh(Response(status=204))
        user.logins.exclude(pk=request.auth["sid"]).update(revoked=True)
        audit(request, "mfa.recovery_replaced")
        return Response({"recovery_codes": new_codes(factor)})


class ReplaceCodes(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(
        operation_id="replaceRecoveryCodes",
        request=s.FactorChange,
        responses=s.Recovery,
    )
    def post(self, request) -> Response:
        return change_factor(request, False)


class DisableFactor(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(
        operation_id="disableMfa", request=s.FactorChange, responses={204: None}
    )
    def post(self, request) -> Response:
        return change_factor(request, True)
