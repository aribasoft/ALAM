from datetime import timedelta
from os import getenv

from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key


def csv(name: str, default: str = "") -> list[str]:
    return [s.strip() for s in getenv(name, default).split(",") if s.strip()]


SECRET_KEY = getenv("DJANGO_SECRET_KEY", "")
if not SECRET_KEY or SECRET_KEY.startswith("change-me"):
    SECRET_KEY = get_random_secret_key()
DEBUG = getenv("DJANGO_DEBUG", "false").lower() == "true"
ALLOWED_HOSTS = csv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = csv("DJANGO_CSRF_TRUSTED_ORIGINS")
LOG_LEVEL = getenv("DJANGO_LOG_LEVEL", "INFO").upper()
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "rest_framework",
    "drf_spectacular",
    "authentication",
    "nodes",
    "automation",
    "api",
]
AUTH_USER_MODEL = "authentication.User"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.Argon2PasswordHasher"]
ROOT_URLCONF = "config.urls"
MIDDLEWARE = [
    "api.middleware.RequestID",
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
]
USE_TZ = True
TIME_ZONE = "UTC"
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": getenv("POSTGRES_HOST", "127.0.0.1"),
        "PORT": getenv("POSTGRES_PORT", "5432"),
        "NAME": getenv("POSTGRES_DB", "alam"),
        "USER": getenv("POSTGRES_USER", "alam"),
        "PASSWORD": getenv("POSTGRES_PASSWORD", ""),
        "OPTIONS": {"connect_timeout": 3},
    }
}
REDIS_URL = getenv("REDIS_URL", "redis://127.0.0.1:6379/0")
CELERY_BROKER_URL = getenv("CELERY_BROKER_URL", "redis://127.0.0.1:6379/1")
CELERY_RESULT_BACKEND = getenv("CELERY_RESULT_BACKEND", "redis://127.0.0.1:6379/2")
CELERY_WORKER_HIJACK_ROOT_LOGGER = False
ALAM_MASTER_KEY = getenv("ALAM_MASTER_KEY", "")
ALAM_PLAYBOOK_DIR = getenv("ALAM_PLAYBOOK_DIR", "/opt/alam/ansible/playbooks")
ALAM_INVENTORY_DIR = getenv("ALAM_INVENTORY_DIR", "/opt/alam/ansible/run")
ALAM_JOB_TIMEOUT_SECONDS = int(getenv("ALAM_JOB_TIMEOUT_SECONDS", "900"))
ALAM_JOB_LOG_MAX_BYTES = int(getenv("ALAM_JOB_LOG_MAX_BYTES", "1048576"))
ALAM_SSH_CONNECT_TIMEOUT = int(getenv("ALAM_SSH_CONNECT_TIMEOUT", "10"))
ALAM_AUDIT_RETENTION_DAYS = int(getenv("ALAM_AUDIT_RETENTION_DAYS", "365"))
ALAM_APPROVAL_REQUIRED_RISK_LEVELS = csv(
    "ALAM_APPROVAL_REQUIRED_RISK_LEVELS", "high,critical"
)
if getenv("ALAM_ALLOW_HOST_KEY_MISMATCH", "false").lower() != "false" or not {
    "high",
    "critical",
}.issubset(ALAM_APPROVAL_REQUIRED_RISK_LEVELS):
    raise ImproperlyConfigured("Cannot relax host key or approval requirements")
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["authentication.security.SessionJWT"],
    "DEFAULT_PERMISSION_CLASSES": ["authentication.security.RequireGrant"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "api.errors.handle",
}
SPECTACULAR_SETTINGS = {
    "TITLE": "ALAM",
    "VERSION": "0.1.0.dev0",
    "SERVE_INCLUDE_SCHEMA": False,
    "OAS_VERSION": "3.1.0",
}
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"safe": {"()": "api.middleware.SafeLog"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "filters": ["safe"]}},
    "loggers": {
        name: {"handlers": ["console"], "level": LOG_LEVEL, "propagate": False}
        for name in ("django", "django.server", "celery")
    },
    "root": {"handlers": ["console"], "level": LOG_LEVEL},
}

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
]
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(
        minutes=int(getenv("JWT_ACCESS_TOKEN_LIFETIME_MINUTES", "15"))
    ),
    "REFRESH_TOKEN_LIFETIME": timedelta(
        days=int(getenv("JWT_REFRESH_TOKEN_LIFETIME_DAYS", "7"))
    ),
    "ISSUER": "alam",
    "AUDIENCE": "alam-api",
}
CSRF_COOKIE_SAMESITE = "Strict"
DATA_UPLOAD_MAX_MEMORY_SIZE = 1048576

ALAM_PUBLIC_URL = getenv("ALAM_PUBLIC_URL", "http://127.0.0.1:5197").rstrip("/")
DEFAULT_FROM_EMAIL = getenv("DEFAULT_FROM_EMAIL", "ALAM <noreply@example.invalid>")
EMAIL_HOST = getenv("EMAIL_HOST", "")
EMAIL_PORT = int(getenv("EMAIL_PORT", "587"))
EMAIL_HOST_USER = getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = getenv("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = getenv("EMAIL_USE_TLS", "true").lower() == "true"
EMAIL_TIMEOUT = 10
PASSWORD_RESET_TIMEOUT = 1800
ALAM_MFA_REQUIRED_FOR_ADMIN = (
    getenv("ALAM_MFA_REQUIRED_FOR_ADMIN", "false").lower() == "true"
)

CELERY_BEAT_SCHEDULE = {
    "reconcile-executions": {"task": "automation.tasks.reconcile", "schedule": 60.0},
}
