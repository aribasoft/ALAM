import base64
import hashlib
import secrets

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PublicFormat,
    load_ssh_private_key,
)
from rest_framework.exceptions import ValidationError

from authentication.factors import master

from .models import SshCredential


def fingerprint(blob):
    return "SHA256:" + base64.b64encode(hashlib.sha256(blob).digest()).decode().rstrip(
        "="
    )


def seal(raw, aad):
    dek = AESGCM.generate_key(bit_length=256)
    nonce = secrets.token_bytes(12)
    data_nonce = secrets.token_bytes(12)
    return (
        nonce
        + master().encrypt(nonce, dek, aad)
        + data_nonce
        + AESGCM(dek).encrypt(data_nonce, raw, aad)
    )


def unseal(blob, aad):
    blob = bytes(blob)
    dek = master().decrypt(blob[:12], blob[12:60], aad)
    return AESGCM(dek).decrypt(blob[60:72], blob[72:], aad)


def binding(key):
    return f"ssh:{key.node_id}:{key.purpose}:{key.username}:{key.version}:{key.fingerprint}".encode()


def rotate(node, raw, purpose="automation", username=None):
    username = username or node.ssh_user
    try:
        key = load_ssh_private_key(raw.encode(), password=None)
        if not isinstance(key, Ed25519PrivateKey):
            raise ValueError
        public = key.public_key().public_bytes(Encoding.OpenSSH, PublicFormat.OpenSSH)
    except Exception:
        raise ValidationError("Expected an unencrypted Ed25519 key.") from None
    fp = fingerprint(base64.b64decode(public.split()[1]))
    if (
        purpose == "terminal" and username == node.ssh_user
    ) or node.credentials.exclude(purpose=purpose).filter(fingerprint=fp).exists():
        raise ValidationError("Separate identities required.")
    record = node.credentials.filter(purpose=purpose).first()
    if record:
        record.version += 1
    else:
        record = SshCredential(node=node, purpose=purpose)
    record.username = username
    record.fingerprint = fp
    record.ciphertext = seal(raw.strip().encode() + b"\n", binding(record))
    record.save()
    return record
