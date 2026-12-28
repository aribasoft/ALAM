from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[3] / ".env")
from . import base as base_settings  # noqa: E402
from .base import *  # noqa: E402,F403

if not base_settings.EMAIL_HOST:
    EMAIL_BACKEND = "django.core.mail.backends.filebased.EmailBackend"
    EMAIL_FILE_PATH = Path.home() / ".local" / "state" / "alam" / "mail"

# Development runs the reviewed checkout directly.
ALAM_PLAYBOOK_DIR = str(Path(__file__).resolve().parents[3] / "ansible" / "playbooks")
