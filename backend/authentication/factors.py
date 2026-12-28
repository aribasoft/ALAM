import secrets
from datetime import timedelta

import pyotp
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from django.conf import settings
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import Factor, User
from .security import Unavailable


def master() -> AESGCM:
    try:
        key = bytes.fromhex(settings.ALAM_MASTER_KEY)
        if len(key) != 32:
            raise ValueError
        return AESGCM(key)
    except ValueError as exc:
        raise Unavailable from exc


def enroll(user: User, sid: str) -> str:
    # Wrap an independent data key for each secret, bound to its owner.
    secret = pyotp.random_base32()
    key = AESGCM.generate_key(bit_length=256)
    aad = user.pk.bytes
    n1, n2 = secrets.token_bytes(12), secrets.token_bytes(12)
    wrapped = master().encrypt(n1, key, aad)
    encrypted = AESGCM(key).encrypt(n2, secret.encode(), aad)
    Factor.objects.update_or_create(
        user=user,
        defaults={
            "ciphertext": n1 + wrapped + n2 + encrypted,
            "setup_session": sid,
            "last_step": -1,
        },
    )
    return pyotp.TOTP(secret).provisioning_uri(name=user.username, issuer_name="ALAM")


def consume(factor: Factor, otp: str) -> bool:
    blob = bytes(factor.ciphertext)
    aad = factor.user_id.bytes
    try:
        key = master().decrypt(blob[:12], blob[12:60], aad)
        secret = AESGCM(key).decrypt(blob[60:72], blob[72:], aad)
    except (InvalidTag, ValueError) as exc:
        raise Unavailable from exc
    code = pyotp.TOTP(secret.decode())
    now = timezone.now()
    for offset in (0, -1, 1):
        step = code.timecode(now + timedelta(seconds=offset * code.interval))
        if step > factor.last_step and secrets.compare_digest(
            code.generate_otp(step), otp
        ):
            factor.last_step = step
            factor.save(update_fields=["last_step"])
            return True
    return False


def digest(code: str) -> str:
    return salted_hmac("alam.recovery", code, algorithm="sha256").hexdigest()


def recover(factor: Factor, code: str) -> bool:
    hashed = digest(code)
    if hashed not in factor.recovery_hashes:
        return False
    factor.recovery_hashes.remove(hashed)
    factor.save(update_fields=["recovery_hashes"])
    return True
