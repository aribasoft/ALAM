import json
import logging
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path
from uuid import UUID

import pytest
import yaml
from django.db import OperationalError
from dotenv import dotenv_values
from drf_spectacular.generators import SchemaGenerator
from jsonschema import Draft202012Validator
from redis import Redis, RedisError

from api.middleware import SafeLog
from api.tasks import smoke
from authentication.models import LoginSession, Role, User
from authentication.security import issue

ROOT = Path(__file__).resolve().parents[2]
SPEC = yaml.safe_load((ROOT / "docs/OPENAPI.yaml").read_text())


def validate(response, model):
    schema = {"components": SPEC["components"], "$ref": "#/components/schemas/" + model}
    Draft202012Validator(
        schema, format_checker=Draft202012Validator.FORMAT_CHECKER
    ).validate(response.json())


def test_live(client):
    response = client.get("/api/v1/health/")
    assert response.status_code == 200 and response.json() == {"status": "ok"}
    UUID(response["X-Request-ID"])
    validate(response, "Health")


@pytest.mark.django_db
def test_ready(client):
    response = client.get("/api/v1/health/ready/")
    assert response.status_code == 200 and response.json() == {"status": "ready"}
    validate(response, "Health")


@pytest.mark.django_db
@pytest.mark.parametrize("dependency", ["postgres", "redis"])
def test_outage(client, monkeypatch, dependency):
    def down(*args, **kwargs):
        raise (RedisError if dependency == "redis" else OperationalError)(
            "private-marker"
        )

    if dependency == "redis":
        monkeypatch.setattr(Redis, "ping", down)
    else:
        monkeypatch.setattr("api.views.connection.cursor", down)
    response = client.get("/api/v1/health/ready/")
    assert response.status_code == 503
    validate(response, "Error")
    assert response.json()["error"]["code"] == "dependency_unavailable"
    assert b"private-marker" not in response.content
    assert client.get("/api/v1/health/").status_code == 200


@pytest.mark.parametrize("url,status", [("meta/", 401), ("missing/", 404)])
def test_denied(client, url, status):
    response = client.get("/api/v1/" + url)
    assert response.status_code == status
    validate(response, "Error")
    assert response.json()["error"]["request_id"] == response["X-Request-ID"]


@pytest.mark.django_db
def test_meta(client):
    user = User.objects.create_user(
        username="demo",
        role=Role.objects.get(name="Viewer"),
        email="demo@example.invalid",
    )
    assert isinstance(user.pk, UUID)
    token, _ = issue(user, LoginSession(user=user))
    response = client.get("/api/v1/meta/", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert response.status_code == 200
    validate(response, "Meta")


def test_contract():
    actual = SchemaGenerator().get_schema(public=True)["paths"]
    expected = {
        ("/api/v1" + path, method): operation["operationId"]
        for path, methods in SPEC["paths"].items()
        for method, operation in methods.items()
        if operation["x-stage"] in ("M1", "M2", "M3", "M4")
    }
    assert {
        (path, method): op["operationId"]
        for path, methods in actual.items()
        for method, op in methods.items()
    } == expected


def test_eager(settings):
    settings.CELERY_TASK_ALWAYS_EAGER = True
    assert smoke.delay().get(timeout=3) == "ok"


def test_placeholders_are_not_signing_keys():
    env = {**os.environ, "DJANGO_SECRET_KEY": "change-me"}
    subprocess.run(
        [
            sys.executable,
            "-c",
            "from config.settings.dev import SECRET_KEY; assert SECRET_KEY != 'change-me'",
        ],
        env=env,
        check=True,
    )


def test_redaction():
    record = logging.makeLogRecord(
        {"msg": "Authorization: Bearer private-marker", "exc_text": "private-marker"}
    )
    SafeLog().filter(record)
    result = logging.Formatter().format(record)
    assert "private-marker" not in result
    assert json.loads(result)["event"] == "application"


def test_example():
    source = (ROOT / "backend/config/settings/base.py").read_text()
    assert (
        set(re.findall(r'(?:getenv|csv)\(\s*"([A-Z_]+)"', source))
        <= dotenv_values(ROOT / ".env.example").keys()
    )


@pytest.mark.parametrize(
    "bad",
    ["DJANGO_SECRET_KEY", "ALAM_MASTER_KEY", "POSTGRES_PASSWORD", "DJANGO_DEBUG", None],
)
def test_prod(bad):
    env = {
        **os.environ,
        **{
            k: v
            for k, v in dotenv_values(ROOT / ".env.example").items()
            if v is not None
        },
        "DJANGO_SETTINGS_MODULE": "config.settings.prod",
        "DJANGO_SECRET_KEY": secrets.token_urlsafe(60),
        "ALAM_MASTER_KEY": secrets.token_hex(32),
        "POSTGRES_PASSWORD": secrets.token_hex(),
        "DJANGO_CSRF_TRUSTED_ORIGINS": "https://example.invalid",
        "ALAM_PUBLIC_URL": "https://example.invalid",
        "EMAIL_HOST": "mail.example.invalid",
        "DEFAULT_FROM_EMAIL": "noreply@alam.test",
    }
    if bad:
        env[bad] = "true" if bad == "DJANGO_DEBUG" else ""
    result = subprocess.run(
        [sys.executable, "-c", "import config.settings.prod"],
        env=env,
        capture_output=True,
    )
    assert (result.returncode == 0) == (bad is None)
    if bad:
        assert b"ImproperlyConfigured" in result.stderr
