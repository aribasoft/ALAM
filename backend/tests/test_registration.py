import secrets
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import StringIO
from threading import Barrier
from unittest.mock import patch
from urllib.parse import parse_qsl, urlsplit

import pytest
from django.core import mail
from django.core.management import CommandError, call_command
from django.db import connections
from django.utils.timezone import now
from rest_framework.test import APIClient
from test_auth import PW, URL, create, post, signed
from test_platform import validate

from authentication.factors import digest
from authentication.models import AuditEvent, Factor, Registration, Role, User
from authentication.tasks import deliver_reset

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def configuration(settings):
    settings.SECRET_KEY = secrets.token_hex(48)
    settings.ALAM_MASTER_KEY = secrets.token_hex(32)
    settings.ALAM_PUBLIC_URL = "https://alam.example.invalid"
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    Role.objects.get_or_create(name="Admin")


def generate():
    out = StringIO()
    call_command("registration_code", stdout=out)
    return out.getvalue().strip()


def registration(code):
    return {
        "username": "owner",
        "email": "Owner@example.com",
        "password": PW,
        "code": code,
    }


def test_registration():
    c = APIClient(enforce_csrf_checks=True)
    path = URL + "auth/register/"
    validate(c.get(path), "RegistrationStatus")
    assert c.get(path).json() == {"open": True, "code_issued": False}
    old = generate()
    code = generate()
    assert Registration.objects.get().digest != code
    assert c.post(path, registration(code), format="json").status_code == 403
    assert post(c, "auth/register/", registration(old)).status_code == 403
    assert (
        post(c, "auth/register/", dict(registration(code), role="Admin")).status_code
        == 400
    )
    assert (
        post(
            c, "auth/register/", dict(registration(code), password="short")
        ).status_code
        == 400
    )
    res = post(c, "auth/register/", registration(code))
    assert res.status_code == 201
    validate(res, "User")
    assert "refresh" not in res.cookies and "access" not in res.json()
    owner = User.objects.get()
    assert owner.role.name == "Admin" and owner.email == "owner@example.com"
    assert owner.password.startswith("argon2") and owner.check_password(PW)
    assert not Registration.objects.get().digest
    assert c.get(path).json() == {"open": False, "code_issued": False}
    assert post(c, "auth/register/", registration(code)).status_code == 409
    assert signed(owner).get(URL + "users/").status_code == 200
    with pytest.raises(CommandError):
        generate()


def test_expired_and_disabled():
    code = generate()
    Registration.objects.update(expires_at=now() - timedelta(seconds=1))
    assert post(APIClient(), "auth/register/", registration(code)).status_code == 403
    user = create()
    user.is_active = False
    user.save()
    assert post(APIClient(), "auth/register/", registration(code)).status_code == 409


@pytest.mark.django_db(transaction=True)
def test_registration_race():
    code = generate()
    barrier = Barrier(2)

    def attempt(i):
        try:
            barrier.wait(timeout=10)
            return post(APIClient(), "auth/register/", registration(code)).status_code
        finally:
            connections.close_all()

    with ThreadPoolExecutor(2) as pool:
        results = sorted(pool.map(attempt, range(2)))
    assert results == [201, 409] and User.objects.count() == 1


def test_reset(django_capture_on_commit_callbacks, settings):
    user = create()
    user.email = "owner@example.com"
    user.save()
    c = signed(user)
    Factor.objects.create(
        user=user,
        enabled=True,
        setup_session=secrets.token_hex(16),
        ciphertext=b"fixture",
    )
    public = APIClient(enforce_csrf_checks=True)
    assert public.post(URL + "auth/forgot-password/").status_code == 403

    def request(address):
        with (
            patch.object(
                deliver_reset,
                "apply_async",
                side_effect=lambda args, expires: deliver_reset(*args),
            ),
            django_capture_on_commit_callbacks(execute=True),
        ):
            result = post(public, "auth/forgot-password/", {"email": address})
        assert result.status_code == 202 and not result.content

    request("unknown@example.com")
    assert not mail.outbox
    request("OWNER@example.com")

    def link():
        url = urlsplit(mail.outbox[-1].body.splitlines()[2])
        assert (
            url.scheme == "https"
            and url.netloc == "alam.example.invalid"
            and not url.query
        )
        return dict(parse_qsl(url.fragment), password=secrets.token_urlsafe(24))

    stale = link()
    request(user.email)
    valid = link()
    assert post(public, "auth/reset-password/", stale).status_code == 400
    assert (
        post(public, "auth/reset-password/", dict(valid, token="incorrect")).status_code
        == 400
    )
    assert (
        post(public, "auth/reset-password/", dict(valid, password="bad")).status_code
        == 400
    )
    assert post(public, "auth/reset-password/", valid).status_code == 204
    assert post(public, "auth/reset-password/", valid).status_code == 400
    assert c.get(URL + "auth/me/").status_code == 401
    user.refresh_from_db()
    assert user.check_password(valid["password"]) and user.factor.enabled
    assert valid["token"] not in str(list(AuditEvent.objects.values()))
    request(user.email)
    settings.PASSWORD_RESET_TIMEOUT = -1
    assert post(public, "auth/reset-password/", link()).status_code == 400


def test_mfa_maintenance():
    user = create()
    c = signed(user)
    code = secrets.token_hex(16)
    Factor.objects.create(
        user=user,
        enabled=True,
        setup_session=secrets.token_hex(16),
        ciphertext=b"fixture",
        recovery_hashes=[digest(code)],
    )
    data = {"password": PW, "recovery_code": code}
    assert post(c, "auth/mfa/disable/", dict(data, password="wrong")).status_code == 403
    res = post(c, "auth/mfa/recovery-codes/", data)
    validate(res, "Recovery")
    assert post(c, "auth/mfa/disable/", data).status_code == 403
    assert (
        post(
            c,
            "auth/mfa/disable/",
            dict(data, recovery_code=res.json()["recovery_codes"][0]),
        ).status_code
        == 204
    )
    assert not Factor.objects.exists()
    assert c.get(URL + "auth/me/").status_code == 401


def test_change_email():
    user = create()
    c = signed(user)
    data = {"password": PW, "email": "Owner@example.com"}
    assert (
        post(c, "auth/change-email/", dict(data, password="wrong")).status_code == 403
    )
    assert post(c, "auth/change-email/", data).status_code == 204
    user.refresh_from_db()
    assert user.email == "owner@example.com"
    assert c.get(URL + "auth/me/").status_code == 401


def test_admin_mfa_policy(settings):
    import pyotp

    settings.ALAM_MFA_REQUIRED_FOR_ADMIN = True
    c = signed(create())
    assert c.get(URL + "auth/me/").json()["mfa_required"]
    assert c.get(URL + "users/").status_code == 403
    uri = post(c, "auth/mfa/setup/").json()["provisioning_uri"]
    totp = pyotp.parse_uri(uri)
    assert isinstance(totp, pyotp.TOTP)
    code = post(c, "auth/mfa/verify/", {"otp": totp.now()}).json()["recovery_codes"][0]
    assert c.get(URL + "users/").status_code == 200
    assert (
        post(
            c, "auth/mfa/disable/", {"password": PW, "recovery_code": code}
        ).status_code
        == 403
    )
