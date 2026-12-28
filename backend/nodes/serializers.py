import re
from ipaddress import ip_address

from rest_framework import serializers as s

from .models import Node, NodeGroup


class Strict(s.Serializer):
    def to_internal_value(self, data):
        if not isinstance(data, dict) or not data or data.keys() - self.fields.keys():
            raise s.ValidationError("Invalid fields.")
        for name, value in data.items():
            if isinstance(self.fields[name], s.CharField) and not isinstance(
                value, str
            ):
                raise s.ValidationError("Expected text.")
        return super().to_internal_value(data)


def identifier():
    return s.RegexField(r"\A[A-Za-z0-9][A-Za-z0-9._-]{0,99}\Z", trim_whitespace=False)


class GroupName(Strict):
    name = identifier()


class Credential(Strict):
    type = s.ChoiceField(choices=["ssh_private_key"])
    private_key = s.CharField(write_only=True, trim_whitespace=False, max_length=16384)


class Trust(Strict):
    candidate_id = s.UUIDField()
    fingerprint = s.CharField(max_length=120)


class NodePatch(GroupName):
    hostname = s.CharField(max_length=253, trim_whitespace=False)
    ip_address = s.CharField(max_length=45, trim_whitespace=False)
    ssh_port = s.IntegerField(min_value=1, max_value=65535)
    tags = s.ListField(
        child=s.RegexField(r"\A[a-z0-9][a-z0-9._-]{0,62}\Z", trim_whitespace=False),
        required=False,
        max_length=64,
    )
    group_id = s.UUIDField(required=False, allow_null=True)
    enabled = s.BooleanField(required=False)

    def to_internal_value(self, data):
        if isinstance(data, dict) and (
            ("ssh_port" in data and type(data["ssh_port"]) is not int)
            or ("enabled" in data and type(data["enabled"]) is not bool)
            or (
                "tags" in data
                and (
                    not isinstance(data["tags"], list)
                    or any(not isinstance(v, str) for v in data["tags"])
                )
            )
        ):
            raise s.ValidationError("Invalid types.")
        return super().to_internal_value(data)

    def validate_hostname(self, value):
        if not all(
            re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?", part)
            for part in value.split(".")
        ):
            raise s.ValidationError("Invalid hostname.")
        return value.lower()

    def validate_ip_address(self, value):
        try:
            if "%" in value:
                raise ValueError
            return str(ip_address(value))
        except ValueError:
            raise s.ValidationError("Invalid IP address.") from None

    def validate_group_id(self, value):
        if value and not NodeGroup.objects.filter(pk=value).exists():
            raise s.ValidationError("Unknown group.")
        return value


class NewNode(NodePatch):
    enabled = None
    ssh_user = s.RegexField(r"\A[a-z_][a-z0-9_-]{0,31}\Z", trim_whitespace=False)
    credential = Credential(required=False)


class NodeInfo(s.ModelSerializer):
    class Meta:
        model = Node
        fields = (
            "id",
            "name",
            "hostname",
            "ip_address",
            "ssh_port",
            "ssh_user",
            "group_id",
            "tags",
            "status",
            "enabled",
            "os_family",
            "host_key_status",
            "created_at",
            "updated_at",
        )

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if self.context.get("detail"):
            from automation.models import ExecutionJob

            status = (
                ExecutionJob.objects.filter(
                    targets__node_id=instance.pk, playbook__slug="system_info"
                )
                .order_by("-created_at")
                .values_list("status", flat=True)
                .first()
            )
            if status:
                data["collection_status"] = {
                    "cancelled": "failed",
                    "cancelling": "running",
                }.get(status, status)
        if not data["group_id"]:
            data.pop("group_id")
        key = next(
            (k for k in instance.credentials.all() if k.purpose == "automation"), None
        )
        if key:
            data["credential"] = {
                "type": "ssh_private_key",
                "fingerprint": key.fingerprint,
            }
        return data


def validated(cls, request, partial=False):
    obj = cls(data=request.data, partial=partial)
    obj.is_valid(raise_exception=True)
    return obj.validated_data
