"""NFR8 append-only database guard; indefinite retention exceeds five academic years."""
from django.db import migrations


def install(apps: object, schema_editor: object) -> None:
    """Prevent accidental ORM/raw SQL deletion or rewriting of audit history."""
    if schema_editor.connection.vendor == "sqlite":
        for action in ("UPDATE", "DELETE"):
            schema_editor.execute(f"CREATE TRIGGER loms_audit_no_{action.lower()} BEFORE {action} ON repository_auditentry BEGIN SELECT RAISE(ABORT, 'Audit entries are retained indefinitely'); END")
    elif schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("CREATE FUNCTION loms_audit_immutable() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'Audit entries are retained indefinitely'; END; $$")
        schema_editor.execute("CREATE TRIGGER loms_audit_immutable BEFORE UPDATE OR DELETE ON repository_auditentry FOR EACH ROW EXECUTE FUNCTION loms_audit_immutable()")


def uninstall(apps: object, schema_editor: object) -> None:
    """Allow explicit operator migration rollback; no application purge exists."""
    if schema_editor.connection.vendor == "sqlite":
        for action in ("update", "delete"):
            schema_editor.execute(f"DROP TRIGGER IF EXISTS loms_audit_no_{action}")
    elif schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("DROP TRIGGER IF EXISTS loms_audit_immutable ON repository_auditentry")
        schema_editor.execute("DROP FUNCTION IF EXISTS loms_audit_immutable()")


class Migration(migrations.Migration):
    """Append-only protection on both supported database engines."""
    dependencies = [("repository", "0001_initial")]
    operations = [migrations.RunPython(install, uninstall)]
