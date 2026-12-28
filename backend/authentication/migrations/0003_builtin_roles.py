from django.db import migrations


def seed(apps, schema_editor):
    role = apps.get_model("authentication", "Role")
    for name in ("Admin", "Operator", "Viewer"):
        role.objects.get_or_create(name=name)


class Migration(migrations.Migration):
    dependencies = [("authentication", "0002_access_control")]
    operations = [
        migrations.RunPython(seed, migrations.RunPython.noop),
        migrations.RunSQL(
            """
        CREATE FUNCTION alam_audit_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN RAISE EXCEPTION 'Audit events are append only'; END; $$;
        CREATE TRIGGER protect_audit BEFORE UPDATE OR DELETE ON authentication_auditevent
        FOR EACH ROW EXECUTE FUNCTION alam_audit_immutable();
    """,
            "DROP TRIGGER protect_audit ON authentication_auditevent; DROP FUNCTION alam_audit_immutable();",
        ),
    ]
