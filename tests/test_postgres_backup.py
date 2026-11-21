"""Native PostgreSQL archive restoration and rejection behavior on isolated databases."""

from dataclasses import replace
from hashlib import sha256
import json
import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4
from zipfile import ZipFile

import pytest
from django.contrib.auth.hashers import check_password
from django.db import connection
import psycopg
from psycopg import sql

from repository import models as m
from scripts.postgres_backup import backup, restore, connection_environment
from services.course import CourseService
from services.reports import ReportService
from services.teaching import TeachingService
from services.workflow import WorkflowService
from domain.objects import MarkSpec
from decimal import Decimal

pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.skipif(
        connection.vendor != "postgresql" or not os.getenv("LOMS_PG_BIN"),
        reason="Requires PostgreSQL and native client tools in LOMS_PG_BIN",
    ),
]


def fingerprint(cursor):
    """Compare every row in every application, authentication and migration table."""
    cursor.execute("SET TIME ZONE 'UTC'")
    cursor.execute("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename")
    tables = [row[0] for row in cursor.fetchall()]
    result = {}
    for table in tables:
        query = sql.SQL(
            "SELECT row_to_json(t)::text FROM {} t ORDER BY row_to_json(t)::text"
        ).format(sql.Identifier(table))
        cursor.execute(query)
        rows = [row[0] for row in cursor.fetchall()]
        result[table] = {"count": len(rows), "sha256": sha256("\n".join(rows).encode()).hexdigest()}
    return result


@pytest.fixture
def recovery_target(monkeypatch):
    """Create a disposable target distinct from the Django source test database."""
    config = connection.settings_dict
    for suffix, key in (
        ("HOST", "HOST"),
        ("PORT", "PORT"),
        ("USER", "USER"),
        ("PASSWORD", "PASSWORD"),
    ):
        monkeypatch.setenv("POSTGRES_" + suffix, str(config[key]))
    monkeypatch.setenv("POSTGRES_DB", config["NAME"])
    monkeypatch.delenv("DATABASE_URL", raising=False)
    name = "loms_restore_test_" + uuid4().hex
    environment = connection_environment(name)
    pg_bin = Path(os.environ["LOMS_PG_BIN"])
    arguments = dict(
        host=config["HOST"],
        port=config["PORT"],
        user=config["USER"],
        password=config["PASSWORD"],
        connect_timeout=5,
        autocommit=True,
    )
    with psycopg.connect(dbname="postgres", **arguments) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    try:
        with psycopg.connect(dbname=name, **arguments) as target:
            yield environment, pg_bin, target
    finally:
        assert name.startswith("loms_restore_test_")
        with psycopg.connect(dbname="postgres", **arguments) as admin:
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


def test_native_backup_restores_all_rows_passwords_and_audit_protection(
    course, recovery_target, tmp_path
):
    environment, pg_bin, target = recovery_target
    oid, section = course["offering"].pk, course["sections"][0]
    teacher = course["users"]["instructor"].pk
    coordinator = course["users"]["coordinator"].pk
    TeachingService().save_marks(
        teacher,
        oid,
        section.pk,
        (MarkSpec(course["enrollments"][0].pk, course["questions"][0].pk, Decimal(9)),),
    )
    TeachingService().save_grades(teacher, oid, section.pk, {course["enrollments"][0].pk: "A+"})
    workflow = WorkflowService()
    for group in course["sections"]:
        workflow.submit_section(group.instructor_id, oid, group.pk)
    workflow.submit_course(coordinator, oid)
    workflow.approve(course["users"]["department_head"].pk, oid)
    workflow.reopen(course["users"]["administrator"].pk, oid, "اختبار استعادة سجل الاعتماد")
    objective = ReportService().snapshot(oid).objectives[0]
    CourseService().save_outcome(
        coordinator,
        oid,
        replace(objective, target=Decimal(90), measurement_comment="تعليق عربي محفوظ"),
    )
    m.UserRole.objects.create(user_id=coordinator, role="instructor")
    with connection.cursor() as cursor:
        before = fingerprint(cursor)
    archive = tmp_path / "semester-backup.zip"
    source_environment = connection_environment(connection.settings_dict["NAME"])
    script = Path(__file__).resolve().parents[1] / "scripts/postgres_backup.py"
    for action, database in (
        ("backup", connection.settings_dict["NAME"]),
        ("restore", environment["PGDATABASE"]),
    ):
        result = subprocess.run(
            [
                sys.executable,
                str(script),
                action,
                str(archive),
                "--pg-bin",
                str(pg_bin),
                "--database",
                database,
            ],
            env=source_environment,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        assert result.returncode == 0, result.stderr
        assert "completed" in result.stdout
    smoke = f"""import django; django.setup()
from services.reports import ReportService
r=ReportService().report({coordinator},{oid})
assert r['started']==2
assert r['snapshot'].groups[0].learners[0].letter_grade=='A+'
assert r['snapshot'].objectives[0].target==90
"""
    target_environment = dict(
        source_environment,
        POSTGRES_DB=environment["PGDATABASE"],
        DJANGO_SETTINGS_MODULE="config.settings",
        DATABASE_URL="",
    )
    result = subprocess.run(
        [sys.executable, "-c", smoke],
        env=target_environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    with target.cursor() as cursor:
        assert fingerprint(cursor) == before
    password = target.execute(
        "SELECT password FROM auth_user WHERE username='instructor'"
    ).fetchone()[0]
    assert check_password("Strong!Course#1447", password)
    with pytest.raises(psycopg.Error):
        target.execute("UPDATE repository_auditentry SET previous='\"tampered\"'::jsonb")
    with target.cursor() as cursor:
        assert fingerprint(cursor) == before
    # Sequence state must allow the restored application to create another student.
    inserted = target.execute(
        "INSERT INTO repository_student(number,name) VALUES('AFTER-RESTORE','طالب جديد') RETURNING id"
    ).fetchone()[0]
    assert inserted > max(enrollment.student_id for enrollment in course["enrollments"])
    original_bytes = archive.read_bytes()
    with pytest.raises(ValueError, match="already exists"):
        backup(archive, source_environment, pg_bin)
    assert archive.read_bytes() == original_bytes


def test_restore_rejects_corruption_and_nonempty_targets(course, recovery_target, tmp_path):
    environment, pg_bin, target = recovery_target
    archive = tmp_path / "original.zip"
    backup(archive, connection_environment(connection.settings_dict["NAME"]), pg_bin)
    damaged = tmp_path / "damaged.zip"
    with ZipFile(archive) as source, ZipFile(damaged, "w") as output:
        metadata = json.loads(source.read("metadata.json"))
        metadata["sha256"] = "0" * 64
        output.writestr("metadata.json", json.dumps(metadata))
        output.writestr("database.dump", source.read("database.dump"))
    with pytest.raises(ValueError, match="checksum mismatch"):
        restore(damaged, environment, pg_bin)
    assert (
        target.execute("SELECT count(*) FROM pg_tables WHERE schemaname='public'").fetchone()[0]
        == 0
    )
    for index, invalid_metadata in enumerate(("[]", "{}", "null", "{invalid json")):
        invalid = tmp_path / f"invalid-{index}.zip"
        with ZipFile(archive) as source, ZipFile(invalid, "w") as output:
            output.writestr("metadata.json", invalid_metadata)
            output.writestr("database.dump", source.read("database.dump"))
        with pytest.raises(ValueError):
            restore(invalid, environment, pg_bin)
    assert (
        target.execute("SELECT count(*) FROM pg_tables WHERE schemaname='public'").fetchone()[0]
        == 0
    )
    target.execute("CREATE TABLE preserved(value text)")
    target.execute("INSERT INTO preserved VALUES('keep me')")
    with pytest.raises(ValueError, match="empty database"):
        restore(archive, environment, pg_bin)
    assert target.execute("SELECT value FROM preserved").fetchone()[0] == "keep me"
    assert (
        target.execute("SELECT count(*) FROM pg_tables WHERE schemaname='public'").fetchone()[0]
        == 1
    )
