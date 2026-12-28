import secrets
from datetime import timedelta
from unittest.mock import patch

import pyotp
import pytest
from django.core.management import call_command
from django.db import DatabaseError, transaction
from django.utils.timezone import now
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken
from test_platform import validate

from authentication.models import AuditEvent, Factor, Role, User

pytestmark = pytest.mark.django_db
URL = "/api/v1/"
PW = secrets.token_urlsafe(20)


@pytest.fixture(autouse=True)
def isolate(settings):
    settings.SECRET_KEY = secrets.token_hex(48)
    settings.ALAM_MASTER_KEY = secrets.token_hex(32)


def create(name="Admin"):
    return User.objects.create_user(
        username=name.lower(), password=PW, role=Role.objects.get(name=name)
    )


def post(c, path, data=None):
    csrf = c.get(URL + "auth/csrf/").json()["csrf_token"]
    return c.post(URL + path, data or {}, format="json", HTTP_X_CSRFTOKEN=csrf)


def login(c, user, **extra):
    return post(c, "auth/token/", {"username": user.username, "password": PW, **extra})


def signed(user):
    c = APIClient(enforce_csrf_checks=True)
    response = login(c, user)
    assert response.status_code == 200
    validate(response, "Access")
    c.credentials(HTTP_AUTHORIZATION="Bearer " + response.json()["access"])
    return c


def test_cookie_and_reuse():
    user = create()
    c = APIClient(enforce_csrf_checks=True)
    assert c.post(URL + "auth/token/").json()["error"]["code"] == "csrf_failed"
    c = signed(user)
    cookie = c.cookies["refresh"]
    old = cookie.value
    assert (
        cookie["secure"]
        and cookie["httponly"]
        and cookie["samesite"] == "Strict"
        and cookie["path"] == "/api/v1/auth/"
    )
    assert c.post(URL + "auth/token/refresh/").status_code == 403
    assert c.post(URL + "auth/logout/").status_code == 403
    res = post(c, "auth/token/refresh/")
    validate(res, "Refresh")
    assert c.cookies["refresh"].value != old
    c.cookies["refresh"] = old
    assert post(c, "auth/token/refresh/").json()["error"]["code"] == "token_reused"
    assert c.get(URL + "auth/me/").status_code == 401
    assert AuditEvent.objects.filter(action="auth.token.refresh_failure").exists()


def test_logout_and_expiry():
    user = create()
    c = signed(user)
    validate(c.get(URL + "auth/me/"), "User")
    token = AccessToken(c._credentials["HTTP_AUTHORIZATION"].split()[1])
    token.set_exp(lifetime=timedelta(seconds=-5))
    other = APIClient()
    other.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    assert other.get(URL + "auth/me/").status_code == 401
    assert post(c, "auth/logout/").status_code == 204
    assert not c.cookies["refresh"].value
    assert c.get(URL + "auth/me/").status_code == 401
    assert post(c, "auth/token/refresh/").status_code == 401


@pytest.mark.parametrize("role", ["Operator", "Viewer"])
def test_deny_admin(role):
    user = create(role)
    c = signed(user)
    for path in ["users/", "roles/", "audit-events/", f"users/{user.pk}/"]:
        assert c.get(URL + path).status_code == 403
    for method, path in [
        ("post", "users/"),
        ("patch", f"users/{user.pk}/"),
        ("delete", f"users/{user.pk}/"),
        ("post", f"users/{user.pk}/set-password/"),
    ]:
        assert getattr(c, method)(URL + path).status_code == 403
    user.auditor = True
    user.save()
    assert c.get(URL + "audit-events/").status_code == (
        200 if role == "Viewer" else 403
    )
    user.is_active = False
    user.save()
    assert c.get(URL + "auth/me/").status_code == 401


def test_management():
    admin = create()
    c = signed(admin)
    roles = c.get(URL + "roles/")
    validate(roles, "RolePage")
    viewer = Role.objects.get(name="Viewer")
    data = {"role_id": str(viewer.pk), "username": "lab", "password": PW}
    assert (
        c.post(URL + "users/", dict(data, is_superuser=True), format="json").status_code
        == 400
    )
    assert (
        c.post(URL + "users/", dict(data, password="short"), format="json").status_code
        == 400
    )
    res = c.post(URL + "users/", data, format="json")
    assert res.status_code == 201
    validate(res, "User")
    lab = User.objects.get(pk=res.json()["id"])
    assert lab.password.startswith("argon2") and PW not in res.content.decode()
    assert c.post(URL + "users/", data, format="json").status_code == 409
    validate(c.get(URL + "users/?page_size=1"), "UserPage")
    path = URL + f"users/{lab.pk}/"
    validate(c.get(path), "User")
    assert (
        c.patch(
            URL + f"users/{admin.pk}/", {"role_id": str(viewer.pk)}, format="json"
        ).status_code
        == 409
    )
    assert c.delete(URL + f"users/{admin.pk}/").status_code == 409
    b = signed(lab)
    assert (
        c.patch(
            path, {"role_id": str(Role.objects.get(name="Operator").pk)}, format="json"
        ).status_code
        == 200
    )
    assert b.get(URL + "auth/me/").status_code == 401
    assert c.delete(path).status_code == 204
    lab.refresh_from_db()
    assert not lab.is_active
    events = c.get(URL + f"audit-events/?actor={admin.pk}&action=user.created")
    validate(events, "AuditPage")
    assert events.json()["count"] == 1 and PW not in events.content.decode()
    with pytest.raises(DatabaseError), transaction.atomic():
        AuditEvent.objects.update(actor="changed")


def test_password():
    admin = create()
    c = signed(admin)
    user = create("Viewer")
    other = signed(user)
    assert (
        post(c, f"users/{user.pk}/set-password/", {"password": PW}).status_code == 204
    )
    assert other.get(URL + "auth/me/").status_code == 401
    other = signed(user)
    assert other.post(URL + "auth/mfa/setup/").status_code == 403
    assert (
        post(
            other,
            "auth/change-password/",
            {"current_password": "wrong", "new_password": PW},
        ).status_code
        == 403
    )
    assert (
        post(
            other,
            "auth/change-password/",
            {"current_password": PW, "new_password": secrets.token_urlsafe(20)},
        ).status_code
        == 204
    )
    assert other.get(URL + "auth/me/").status_code == 401
    user.refresh_from_db()
    assert not user.must_change_password


def test_mfa():
    user = create()
    c = signed(user)
    res = post(c, "auth/mfa/setup/")
    validate(res, "Enrollment")
    assert res["Cache-Control"] == "no-store"
    totp = pyotp.parse_uri(res.json()["provisioning_uri"])
    assert isinstance(totp, pyotp.TOTP)
    assert totp.secret.encode() not in bytes(Factor.objects.get().ciphertext)
    otp = totp.now()
    response = post(c, "auth/mfa/verify/", {"otp": otp})
    validate(response, "Recovery")
    code = response.json()["recovery_codes"][0]
    assert code not in Factor.objects.get().recovery_hashes
    assert post(c, "auth/mfa/setup/").status_code == 409
    assert post(c, "auth/mfa/step-up/", {"otp": otp}).status_code == 403
    step = post(c, "auth/mfa/step-up/", {"otp": totp.at(now() + timedelta(seconds=30))})
    validate(step, "Verified")
    assert login(c, user, otp=otp).status_code == 401
    assert login(c, user, recovery_code=code).status_code == 200
    assert login(c, user, recovery_code=code).status_code == 429


def test_recovery_once(monkeypatch):
    monkeypatch.setattr("authentication.views.limit", lambda *args: None)
    user = create()
    c = signed(user)
    uri = post(c, "auth/mfa/setup/").json()["provisioning_uri"]
    totp = pyotp.parse_uri(uri)
    assert isinstance(totp, pyotp.TOTP)
    code = post(c, "auth/mfa/verify/", {"otp": totp.now()}).json()["recovery_codes"][0]
    assert login(c, user).status_code == 401
    assert login(c, user, recovery_code=code).status_code == 200
    assert login(c, user, recovery_code=code).status_code == 401
    assert login(c, user, otp=totp.at(now() + timedelta(seconds=30))).status_code == 200


def test_throttle():
    c = APIClient()
    for i in range(5):
        assert (
            post(c, "auth/token/", {"username": str(i), "password": PW}).status_code
            == 401
        )
    response = post(c, "auth/token/", {"username": "x", "password": PW})
    assert response.status_code == 429 and int(response["Retry-After"]) > 0


def test_bootstrap():
    with patch(
        "authentication.management.commands.bootstrap_admin.getpass", return_value=PW
    ):
        call_command("bootstrap_admin", "owner")
    assert User.objects.get(username="owner").role.name == "Admin"


@pytest.mark.django_db(transaction=True)
def test_concurrent_admin_deactivation():
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from django.db import connections

    role, _ = Role.objects.get_or_create(name="Admin")
    first = User.objects.create_user(username="first", password=PW, role=role)
    second = User.objects.create_user(username="second", password=PW, role=role)
    clients = [signed(first), signed(second)]
    barrier = Barrier(2)

    def disable(index):
        try:
            barrier.wait(timeout=10)
            target = [second, first][index]
            return clients[index].delete(URL + f"users/{target.pk}/").status_code
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(disable, [0, 1]))
    assert results.count(204) == 1
    assert set(results) <= {204, 401, 403, 409}
    assert User.objects.filter(role=role, is_active=True).count() == 1


def test_bad_origin_and_bad_fields():
    c = APIClient(enforce_csrf_checks=True)
    csrf = c.get(URL + "auth/csrf/").json()["csrf_token"]
    res = c.post(
        URL + "auth/token/",
        {},
        format="json",
        HTTP_X_CSRFTOKEN=csrf,
        HTTP_ORIGIN="https://example.invalid",
    )
    assert res.status_code == 403
    admin = signed(create())
    for value in ["invalid", False, {}, None]:
        res = admin.post(
            URL + "users/",
            {"role_id": value, "username": "example", "password": PW},
            format="json",
        )
        assert res.status_code == 400


def test_invalid_master_key_fails_closed(settings):
    c = signed(create())
    settings.ALAM_MASTER_KEY = ""
    assert post(c, "auth/mfa/setup/").status_code == 503
    assert not Factor.objects.exists()
