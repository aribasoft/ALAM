from django.conf import settings
from django.db import DatabaseError, connection
from django.utils.timezone import now
from drf_spectacular.utils import extend_schema
from redis import Redis, RedisError
from redis.backoff import NoBackoff
from redis.retry import Retry
from rest_framework import serializers
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .errors import envelope


class Health(serializers.Serializer):
    status = serializers.ChoiceField(choices=["ok", "ready"])


class Meta(serializers.Serializer):
    version = serializers.CharField()
    server_time = serializers.DateTimeField()
    feature_flags = serializers.DictField()


class Failure(serializers.Serializer):
    code = serializers.CharField()
    message = serializers.CharField()
    request_id = serializers.UUIDField()


class Error(serializers.Serializer):
    error = Failure()


class Liveness(APIView):
    authentication_classes = ()
    permission_classes = [AllowAny]

    @extend_schema(operation_id="health", responses=Health)
    def get(self, request: Request) -> Response:
        return Response({"status": "ok"})


class Readiness(Liveness):
    @extend_schema(operation_id="ready", responses={200: Health, 503: Error})
    def get(self, request: Request) -> Response:
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            with Redis.from_url(
                settings.REDIS_URL,
                socket_connect_timeout=2,
                socket_timeout=2,
                retry=Retry(NoBackoff(), 0),
            ) as client:
                client.ping()
        except (DatabaseError, RedisError):
            return Response(envelope(request, 503), status=503)
        return Response({"status": "ready"})


class Metadata(APIView):
    permission_classes = (IsAuthenticated,)

    @extend_schema(operation_id="meta", responses={200: Meta, 401: Error})
    def get(self, request: Request) -> Response:
        return Response(
            {
                "version": settings.SPECTACULAR_SETTINGS["VERSION"],
                "server_time": now(),
                "feature_flags": {},
            }
        )
