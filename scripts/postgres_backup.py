"""Create a native PostgreSQL backup or restore it into an empty database.

Connection settings use DATABASE_URL, POSTGRES_* or standard PG* environment
variables. Passwords are passed in the child environment. Use --help for CLI usage.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import file_digest
from hmac import compare_digest
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, unquote, urlparse
from zipfile import BadZipFile, ZipFile, ZIP_STORED

FORMAT = "loms-postgres-native-v1"
EMPTY_DATABASE = """SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
WHERE n.nspname NOT IN ('pg_catalog','information_schema')
AND n.nspname NOT LIKE 'pg_toast%' AND c.relkind IN ('r','p','S','v','m','f')"""


def connection_environment(database: str | None = None) -> dict[str, str]:
    """Pass libpq settings without exposing credentials in process arguments."""
    environment = dict(os.environ)
    names = {
        "HOST": "PGHOST",
        "PORT": "PGPORT",
        "DB": "PGDATABASE",
        "USER": "PGUSER",
        "PASSWORD": "PGPASSWORD",
    }
    for suffix, key in names.items():
        if "POSTGRES_" + suffix in environment:
            environment[key] = environment["POSTGRES_" + suffix]
    if environment.get("DATABASE_URL"):
        apply_database_url(environment)
    if database is not None:
        environment["PGDATABASE"] = database
    if not environment.get("PGDATABASE"):
        raise ValueError("Set POSTGRES_DB, PGDATABASE or DATABASE_URL.")
    environment.setdefault("PGCONNECT_TIMEOUT", "10")
    return environment


def run(
    program: str, arguments: list[str], environment: dict[str, str], pg_bin: Path | None
) -> str:
    """Run a native client and surface a bounded operator diagnostic on failure."""
    executable = native_client(program, pg_bin)
    command = [executable, *arguments]
    if arguments != ["--version"]:
        command.insert(1, "--no-password")
    completed = subprocess.run(
        command,
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=600,
    )
    if completed.returncode:
        raise ValueError(f"{program} failed: {completed.stderr.strip()[:1500]}")
    return completed.stdout.strip()


def sha256(path: Path) -> str:
    """Stream a complete file digest without retaining the archive in memory."""
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def backup(destination: Path, environment: dict[str, str], pg_bin: Path | None) -> dict:
    """Publish one exclusive archive after pg_dump and native archive validation."""
    destination = destination.resolve()
    if destination.exists():
        raise ValueError("The backup destination already exists. Choose a new filename.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="loms-pg-backup-", dir=destination.parent) as directory:
        root = Path(directory)
        dump = root / "database.dump"
        run("pg_dump", ["--format=custom", "--file", str(dump)], environment, pg_bin)
        run("pg_restore", ["--list", str(dump)], environment, pg_bin)
        metadata = {
            "format": FORMAT,
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "sha256": sha256(dump),
            "server_version": run(
                "psql", ["-X", "-t", "-A", "-c", "SHOW server_version"], environment, pg_bin
            ),
            "client_version": run("pg_dump", ["--version"], environment, pg_bin),
        }
        package = root / "backup.zip"
        with ZipFile(package, "w", compression=ZIP_STORED) as archive:
            archive.write(dump, "database.dump")
            archive.writestr("metadata.json", json.dumps(metadata, indent=2))
        # Exclusive creation prevents a repeated command from overwriting a prior backup.
        with destination.open("xb") as target, package.open("rb") as source:
            shutil.copyfileobj(source, target)
            target.flush()
            os.fsync(target.fileno())
    return metadata


def restore(source: Path, environment: dict[str, str], pg_bin: Path | None) -> dict:
    """Validate first, then restore all schema/data in one transaction into an empty DB."""
    with TemporaryDirectory(prefix="loms-pg-restore-") as directory:
        dump = Path(directory) / "database.dump"
        with ZipFile(source) as archive:
            if set(archive.namelist()) != {"database.dump", "metadata.json"}:
                raise ValueError("This is not a LOMS native PostgreSQL backup.")
            metadata = json.loads(archive.read("metadata.json"))
            if (
                not isinstance(metadata, dict)
                or metadata.get("format") != FORMAT
                or not isinstance(metadata.get("sha256"), str)
            ):
                raise ValueError("Unsupported or invalid backup metadata.")
            with archive.open("database.dump") as stored, dump.open("wb") as target:
                shutil.copyfileobj(stored, target)
        if not compare_digest(sha256(dump), metadata["sha256"]):
            raise ValueError("Backup checksum mismatch. Restore was not started.")
        run("pg_restore", ["--list", str(dump)], environment, pg_bin)
        tables = run("psql", ["-X", "-t", "-A", "-c", EMPTY_DATABASE], environment, pg_bin)
        if tables != "0":
            raise ValueError("Restore requires an empty database. Existing data was preserved.")
        run(
            "pg_restore",
            [
                "--exit-on-error",
                "--single-transaction",
                "--no-owner",
                "--no-privileges",
                "--dbname",
                environment["PGDATABASE"],
                str(dump),
            ],
            environment,
            pg_bin,
        )
    return metadata


def main() -> None:
    """Run the operator CLI with explicit destination database selection for restore."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["backup", "restore"])
    parser.add_argument("archive", type=Path)
    parser.add_argument(
        "--pg-bin", type=Path, help="Directory containing pg_dump, pg_restore and psql"
    )
    parser.add_argument("--database", help="Database name override; required for restore")
    args = parser.parse_args()
    if args.action == "restore" and not args.database:
        parser.error("Restore requires an explicit --database target.")
    try:
        environment = connection_environment(args.database)
        operation = backup if args.action == "backup" else restore
        metadata = operation(args.archive, environment, args.pg_bin)
    except (ValueError, OSError, BadZipFile, subprocess.TimeoutExpired) as exc:
        parser.exit(1, str(exc) + "\n")
    print(f'{args.action.capitalize()} completed. SHA-256 {metadata["sha256"]}')


def apply_database_url(environment: dict[str, str]) -> None:
    """Apply URL credentials and libpq options after explicit POSTGRES aliases."""
    parsed = urlparse(environment["DATABASE_URL"])
    if parsed.scheme not in {"postgres", "postgresql"}:
        raise ValueError("DATABASE_URL must be a PostgreSQL URL.")
    environment.update(
        PGHOST=parsed.hostname or "",
        PGPORT=str(parsed.port or 5432),
        PGDATABASE=unquote(parsed.path.lstrip("/")),
        PGUSER=unquote(parsed.username or ""),
        PGPASSWORD=unquote(parsed.password or ""),
    )
    apply_libpq_options(environment, parsed.query)
    environment.setdefault("PGSSLMODE", "require")


def apply_libpq_options(environment: dict[str, str], query: str) -> None:
    """Forward only the existing supported URL options using their libpq variable names."""
    options = parse_qs(query)
    for option in (
        "sslmode",
        "sslrootcert",
        "sslcert",
        "sslkey",
        "sslpassword",
        "channel_binding",
        "options",
        "connect_timeout",
    ):
        if option in options:
            key = (
                "PGCONNECT_TIMEOUT"
                if option == "connect_timeout"
                else "PG" + option.upper().replace("_", "")
            )
            environment[key] = options[option][-1]


def native_client(program: str, pg_bin: Path | None) -> str:
    """Resolve the selected PostgreSQL client directory or existing PATH installation."""
    name = program + (".exe" if os.name == "nt" else "")
    executable = str(pg_bin / name) if pg_bin else shutil.which(name)
    if not executable:
        raise ValueError("Install PostgreSQL client tools or supply --pg-bin.")

    return executable


if __name__ == "__main__":
    main()
