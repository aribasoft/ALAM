import hashlib
import json
import os
import re
import stat
from pathlib import Path

from django.conf import settings
from django.db import transaction
from rest_framework.exceptions import ValidationError

from .models import RISKS, Playbook

# Only code-reviewed entries have an executable policy. Discovery alone grants nothing.
REVIEWED = {
    "system_info": (
        "System information",
        "Collect Linux facts and resource usage.",
        ("disk_report",),
    ),
    "disk_report": ("Disk report", "Measure root filesystem usage.", ()),
    "install_git": (
        "Install Git",
        "Ensure Git is installed using the OS package manager.",
        (),
    ),
}
SLUG = re.compile(r"[a-z][a-z0-9_]{0,79}")
EMPTY = {"type": "object", "properties": {}, "additionalProperties": False}


def bundle(slug):
    if not SLUG.fullmatch(slug):
        raise ValidationError("Invalid slug.")
    root = Path(settings.ALAM_PLAYBOOK_DIR).resolve()
    names = [slug, *REVIEWED.get(slug, ("", "", ()))[2]]
    files = {}
    try:
        for name in names:
            path = root / (name + ".yml")
            with os.fdopen(
                os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb"
            ) as f:
                if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
                    raise ValueError
                content = f.read(1048577)
                if not content.strip() or len(content) > 1048576:
                    raise ValueError
                files[path.name] = content
    except (ValueError, OSError):
        raise ValidationError("Artifact unavailable.") from None
    manifest = {k: hashlib.sha256(v).hexdigest() for k, v in files.items()}
    return files, hashlib.sha256(
        json.dumps(manifest, sort_keys=True).encode()
    ).hexdigest()


@transaction.atomic
def sync():
    root = Path(settings.ALAM_PLAYBOOK_DIR)
    if not root.is_dir():
        raise ValidationError("Missing catalog.")
    counts = dict(added=0, updated=0, disabled=0)
    known = {p.slug: p for p in Playbook.objects.select_for_update().order_by("slug")}
    for path in sorted(root.glob("*.yml")):
        slug = path.stem
        if not SLUG.fullmatch(slug) or path.is_symlink():
            continue
        try:
            _, digest = bundle(slug)
        except ValidationError:
            continue
        book = known.pop(slug, None)
        if not book:
            name, description, _ = REVIEWED.get(
                slug, (slug, "Requires a reviewed execution policy.", ())
            )
            Playbook.objects.create(
                slug=slug,
                name=name,
                description=description,
                digest=digest,
                risk_level="low" if slug in REVIEWED else "high",
                supports_os=["debian", "rhel"],
                parameter_schema=EMPTY,
            )
            counts["added"] += 1
        elif book.digest != digest:
            counts["updated"] += 1
            counts["disabled"] += int(book.enabled)
            book.enabled = False
            book.version += 1
            book.digest = digest
            book.save()
    for book in known.values():
        if book.enabled:
            book.enabled = False
            book.save()
            counts["disabled"] += 1
    return counts


def gated(book):
    return book.risk_level in {
        "critical",
        "high",
        *settings.ALAM_APPROVAL_REQUIRED_RISK_LEVELS,
    }


def validate_params(schema, params, secret_refs):
    # No M4 playbook accepts secrets. Explicitly reject unbound references.
    if secret_refs or not isinstance(params, dict):
        raise ValidationError
    fields = schema["properties"]
    if params.keys() - fields.keys() or set(schema.get("required", [])) - params.keys():
        raise ValidationError
    for name, value in params.items():
        if (
            not re.fullmatch("[a-z][a-z0-9_]{0,62}", name)
            or name.startswith(("ansible", "lookup", "inventory", "hostvars"))
            or re.search("password|token|secret|private_key", name)
        ):
            raise ValidationError
        field = fields[name]
        expected = {"integer": int, "boolean": bool, "string": str}.get(field["type"])
        if type(value) is not expected:
            raise ValidationError
        if "enum" in field and value not in field["enum"]:
            raise ValidationError
        if isinstance(value, str) and (
            len(value) > field.get("maxLength", 128)
            or not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_.-]*", value)
        ):
            raise ValidationError
        if type(value) is int and not field.get(
            "minimum", -2147483648
        ) <= value <= field.get("maximum", 2147483647):
            raise ValidationError


def verify(book):
    if book.slug not in REVIEWED or book.risk_level not in RISKS:
        raise ValidationError
    files, digest = bundle(book.slug)
    if digest != book.digest:
        raise ValidationError("Catalog changed.")
    return files
