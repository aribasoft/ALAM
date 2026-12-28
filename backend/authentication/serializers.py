from django.contrib.auth.validators import UnicodeUsernameValidator
from rest_framework import serializers as s

from .models import AuditEvent, Role, User
from .security import ADMIN_GRANTS, MANAGE_NODES, READ_NODES, grants, needs_mfa


class Strict(s.Serializer):
    def to_internal_value(self, data):
        if not isinstance(data, dict) or set(data) - set(self.fields):
            raise s.ValidationError({"non_field_errors": ["Invalid fields"]})
        for key, value in data.items():
            if isinstance(self.fields[key], s.CharField) and not isinstance(value, str):
                raise s.ValidationError({"non_field_errors": ["Invalid type"]})
        return super().to_internal_value(data)


class Login(Strict):
    username = s.CharField(max_length=150)
    password = s.CharField(trim_whitespace=False, write_only=True, max_length=1024)
    otp = s.RegexField(r"^[0-9]{6}$", required=False, write_only=True)
    recovery_code = s.RegexField(r"^[a-f0-9]{32}$", required=False, write_only=True)

    def validate(self, data):
        if "otp" in data and "recovery_code" in data:
            raise s.ValidationError("Choose one factor")
        return data


class Otp(Strict):
    otp = s.RegexField(r"^[0-9]{6}$", write_only=True)


class Password(Strict):
    password = s.CharField(trim_whitespace=False, write_only=True, max_length=1024)


class PasswordChange(Strict):
    current_password = s.CharField(
        trim_whitespace=False, write_only=True, max_length=1024
    )
    new_password = s.CharField(trim_whitespace=False, write_only=True, max_length=1024)


class NewUser(Password):
    email = s.EmailField(max_length=254, required=False)
    username = s.CharField(max_length=150, validators=[UnicodeUsernameValidator()])
    role_id = s.PrimaryKeyRelatedField(source="role", queryset=Role.objects.all())


class UserPatch(Strict):
    email = s.EmailField(max_length=254, required=False)
    role_id = s.PrimaryKeyRelatedField(
        source="role", queryset=Role.objects.all(), required=False
    )
    is_active = s.BooleanField(required=False)

    def validate(self, data):
        if not data or (
            "is_active" in data and type(self.initial_data["is_active"]) is not bool
        ):
            raise s.ValidationError("Invalid update")
        return data


class UserInfo(s.ModelSerializer):
    mfa_required = s.SerializerMethodField()

    def get_mfa_required(self, user) -> bool:
        return needs_mfa(user)

    mfa_enabled = s.SerializerMethodField()

    def get_mfa_enabled(self, user) -> bool:
        return bool(getattr(getattr(user, "factor", None), "enabled", False))

    role = s.CharField(source="role.name", default="Unassigned")
    permissions = s.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "email",
            "mfa_enabled",
            "mfa_required",
            "role",
            "is_active",
            "must_change_password",
            "permissions",
        )

    def get_permissions(self, user) -> list[str]:
        return sorted(grants(user))


class RoleInfo(s.ModelSerializer):
    permissions = s.SerializerMethodField()

    class Meta:
        model = Role
        fields = ("id", "name", "permissions")

    def get_permissions(self, role) -> list[str]:
        return sorted(
            {"Admin": ADMIN_GRANTS, "Operator": MANAGE_NODES, "Viewer": READ_NODES}.get(
                role.name, set()
            )
        )


class AuditInfo(s.ModelSerializer):
    class Meta:
        model = AuditEvent
        fields = (
            "id",
            "actor",
            "action",
            "target_type",
            "target_id",
            "metadata",
            "ip_address",
            "created_at",
        )


class AuditFilters(Strict):
    actor = s.UUIDField(required=False)
    action = s.CharField(required=False, max_length=80)
    target_type = s.CharField(required=False, max_length=32)
    date_from = s.DateTimeField(required=False)
    date_to = s.DateTimeField(required=False)


class Access(s.Serializer):
    access = s.CharField()
    user = UserInfo()


class Refresh(s.Serializer):
    access = s.CharField()


class Csrf(s.Serializer):
    csrf_token = s.CharField()


class Enrollment(s.Serializer):
    provisioning_uri = s.CharField()


class Recovery(s.Serializer):
    recovery_codes = s.ListField(child=s.CharField())


class Verified(s.Serializer):
    verified_until = s.DateTimeField()


def validated(serializer, data) -> dict:
    form = serializer(data=data)
    form.is_valid(raise_exception=True)
    return form.validated_data


class RegistrationStatus(s.Serializer):
    open = s.BooleanField()
    code_issued = s.BooleanField()


class RegistrationInput(Password):
    username = s.CharField(max_length=150, validators=[UnicodeUsernameValidator()])
    email = s.EmailField(max_length=254)
    code = s.CharField(write_only=True, max_length=128)


class ForgotPassword(Strict):
    email = s.EmailField(max_length=254)


class ResetInput(Password):
    uid = s.UUIDField()
    token = s.CharField(max_length=128, write_only=True)


class FactorChange(Password):
    otp = s.RegexField(r"^[0-9]{6}$", required=False, write_only=True)
    recovery_code = s.RegexField(r"^[a-f0-9]{32}$", required=False, write_only=True)

    def validate(self, data):
        if ("otp" in data) == ("recovery_code" in data):
            raise s.ValidationError("Supply exactly one authentication factor.")
        return data


class EmailChange(Password):
    email = s.EmailField(max_length=254)
