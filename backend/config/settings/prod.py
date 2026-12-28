from os import environ
from urllib.parse import urlsplit

from django.core.exceptions import ImproperlyConfigured

from . import base
from .base import *  # noqa: E402,F403

for name in (
    "DJANGO_SECRET_KEY",
    "DJANGO_ALLOWED_HOSTS",
    "DJANGO_CSRF_TRUSTED_ORIGINS",
    "POSTGRES_PASSWORD",
    "POSTGRES_DB",
    "POSTGRES_HOST",
    "POSTGRES_USER",
    "REDIS_URL",
    "CELERY_BROKER_URL",
    "ALAM_MASTER_KEY",
    "ALAM_PLAYBOOK_DIR",
):
    value = environ.get(name, "").strip()
    if not value or value.lower().startswith("change-me"):
        raise ImproperlyConfigured(f"Missing or placeholder {name}")
if (
    len(base.SECRET_KEY) < 50
    or len(set(base.SECRET_KEY)) < 5
    or base.SECRET_KEY.startswith("django-insecure-")
    or environ.get("DJANGO_DEBUG", "").lower() != "false"
    or base.LOG_LEVEL == "DEBUG"
    or not base.ALLOWED_HOSTS
    or "*" in base.ALLOWED_HOSTS
    or not base.CSRF_TRUSTED_ORIGINS
    or any(not origin.startswith("https://") for origin in base.CSRF_TRUSTED_ORIGINS)
):
    raise ImproperlyConfigured("Unsafe production configuration")
try:
    if len(bytes.fromhex(base.ALAM_MASTER_KEY)) != 32:
        raise ValueError
except ValueError:
    raise ImproperlyConfigured(
        "ALAM_MASTER_KEY requires 32 hex-encoded bytes"
    ) from None
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")


origin = urlsplit(base.ALAM_PUBLIC_URL)
if (
    origin.scheme != "https"
    or not origin.hostname
    or origin.username
    or origin.path
    or origin.query
    or origin.fragment
    or not base.EMAIL_HOST
    or not base.EMAIL_USE_TLS
    or "example.invalid" in base.DEFAULT_FROM_EMAIL
):
    raise ImproperlyConfigured(
        "Set ALAM_PUBLIC_URL to the HTTPS dashboard origin and configure SMTP with STARTTLS and DEFAULT_FROM_EMAIL"
    )
