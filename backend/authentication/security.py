from datetime import datetime
from datetime import timezone as tz
from typing import cast

from django.conf import settings
from django.utils import timezone
from django.utils.crypto import salted_hmac
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from redis import Redis, RedisError
from rest_framework.exceptions import (
    APIException,
    AuthenticationFailed,
    PermissionDenied,
    Throttled,
)
from rest_framework.permissions import BasePermission
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import RefreshToken

from .models import AuditEvent, LoginSession, User

READ_NODES = {
    "node:read",
    "metrics:read",
    "dashboard:read",
    "playbook:read",
    "job:read",
}
MANAGE_NODES = READ_NODES | {
    "job:create",
    "job:cancel",
    "node:create",
    "node:update",
    "node:delete",
    "node:execute",
    "credential:write",
}
ADMIN_GRANTS = MANAGE_NODES | {
    "playbook:manage",
    "node:verify_host",
    "user:read",
    "user:create",
    "user:update",
    "user:delete",
    "audit:read",
}
COOKIE_PATH = "/api/v1/auth/"


def needs_mfa(user: User) -> bool:
    return bool(
        settings.ALAM_MFA_REQUIRED_FOR_ADMIN
        and user.role_id
        and user.role.name == "Admin"
        and not getattr(getattr(user, "factor", None), "enabled", False)
    )


def grants(user: User) -> set[str]:
    if not user.is_active or not user.role_id:
        return set()
    if user.role.name == "Admin":
        return ADMIN_GRANTS.copy()
    if user.role.name == "Operator":
        return MANAGE_NODES.copy()
    if user.role.name == "Viewer":
        return READ_NODES | ({"audit:read"} if user.auditor else set())
    return set()


class RequireGrant(BasePermission):
    def has_permission(self, request, view) -> bool:
        grant = getattr(view, "grants", {}).get(request.method)
        return bool(
            request.user.is_authenticated and grant and grant in grants(request.user)
        )


class SessionJWT(JWTAuthentication):
    def authenticate(self, request):
        result = super().authenticate(request)
        if result:
            user = cast(User, result[0])
            common = {
                "/api/v1/auth/me/",
                "/api/v1/auth/logout/",
                "/api/v1/auth/change-password/",
            }
            if request.path not in common:
                if user.must_change_password:
                    raise PermissionDenied
                if needs_mfa(user) and request.path not in {
                    "/api/v1/auth/mfa/setup/",
                    "/api/v1/auth/mfa/verify/",
                }:
                    raise PermissionDenied(code="mfa_required")
        return result

    def get_user(self, validated_token) -> User:
        user = cast(User, super().get_user(validated_token))
        sid = validated_token.get("sid")
        if (
            not sid
            or not user.role_id
            or not user.logins.filter(
                pk=sid, revoked=False, expires_at__gt=timezone.now()
            ).exists()
        ):
            raise AuthenticationFailed()
        return user


class JwtSchema(OpenApiAuthenticationExtension):
    target_class = SessionJWT
    name = "Bearer"

    def get_security_definition(self, auto_schema) -> dict:
        return {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}


def issue(user: User, session: LoginSession) -> tuple[str, str]:
    refresh = RefreshToken.for_user(user)
    refresh["sid"] = str(session.id)
    refresh["role"] = user.role.name
    session.refresh_jti = refresh["jti"]
    session.expires_at = datetime.fromtimestamp(refresh["exp"], tz.utc)
    session.save()
    return str(refresh.access_token), str(refresh)


def audit(request, action: str, actor=None, target=None) -> None:
    if actor is None and request.user.is_authenticated:
        actor = request.user
    AuditEvent.objects.create(
        actor_id=actor.pk if actor else None,
        actor=actor.username if actor else "anonymous",
        action=action,
        target_type="user" if target else "login",
        target_id=str(target.pk if target else (actor.pk if actor else "unknown")),
        metadata={"request_id": request.META["ALAM_REQUEST_ID"]},
        ip_address=request.META["REMOTE_ADDR"],
    )


class Unavailable(APIException):
    status_code = 503


# A single atomic counter per shared Redis bucket. Repeated attempts impose a
# progressively longer cooldown from the third attempt until the minute ends.
def limit(scope: str, key: str, maximum: int, backoff: bool = False) -> None:
    bucket = (
        "alam:rate:"
        + scope
        + ":"
        + salted_hmac("rate", key, algorithm="sha256").hexdigest()
    )
    try:
        with Redis.from_url(
            settings.REDIS_URL, socket_timeout=2, socket_connect_timeout=2
        ) as cache:
            wait = cache.eval(
                """
            local count=redis.call('INCR',KEYS[1])
            if count==1 then redis.call('EXPIRE',KEYS[1],60) end
            if count>tonumber(ARGV[1]) then return redis.call('TTL',KEYS[1]) end
            if ARGV[2]=='1' and count>=3 then
              local delay=redis.call('TTL',KEYS[2])
              if delay>=0 then return math.max(1,delay) end
              redis.call('SET',KEYS[2],1,'EX',2^(count-3))
            end
            return 0
            """,
                2,
                bucket,
                bucket + ":delay",
                maximum,
                int(backoff),
            )
    except RedisError as exc:
        raise Unavailable from exc
    if wait:
        raise Throttled(wait=max(1, wait))
