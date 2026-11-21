# Backup and restore

## PostgreSQL

Run from the project root with PostgreSQL client tools on PATH or pass `--pg-bin`.
The script uses existing DATABASE_URL, POSTGRES_* or PG* environment variables;
it does not load .env automatically. Use clients compatible with the source server.
The isolated recovery drill used PostgreSQL server and clients 16.16.

```powershell
python scripts/postgres_backup.py backup backups/semester-1448-1.zip --pg-bin "C:\Program Files\PostgreSQL\16\bin"
```

Create a separate empty recovery database using your provider or database administrator.
Keep connection settings pointing to its server and explicitly name that database:

```powershell
python scripts/postgres_backup.py restore backups/semester-1448-1.zip --database loms_recovery --pg-bin "C:\Program Files\PostgreSQL\16\bin"
```

The archive contains a native custom-format dump and version/checksum metadata.
Existing backup files are never overwritten. Restore validates the archive and digest,
refuses a nonempty target and restores schema/data in one transaction. Use a dedicated
recovery target without concurrent writers. Review the restored application before
changing the application's database connection. Keep the original database available.

Application accounts/password hashes, courses, students, marks, reports and audit data
are included. Database-server roles, ownership and grants must be provisioned separately;
restore intentionally omits original ownership/grants. Store backups privately outside
source control because they contain student data and password hashes. The checksum
checks file integrity; it is not an authenticity signature.

2026-11-21 isolated drill: every public table's rows matched after recovery; account
password verification, report reads, next student ID and audit immutability passed.
Corrupted archives, invalid metadata, existing backup files and nonempty recovery
targets were rejected. See tests/test_postgres_backup.py. No live database was restored.

Scheduled/offsite backups, retention policy and a live Neon recovery rehearsal remain
pending operational setup. This CLI does not configure them.

## Local SQLite

The SQLite tool uses SQLite's backup API, checks integrity and foreign keys, verifies
the result and refuses to overwrite destinations:

```powershell
python scripts/sqlite_backup.py path/to/demo.sqlite3 path/to/backups/unique-backup.sqlite3
python scripts/sqlite_backup.py path/to/backups/unique-backup.sqlite3 path/to/restore-check.sqlite3
```

2026-11-13: a local snapshot and separate restored copy passed integrity checks;
the live database was not replaced. To use a verified restored local database, stop
the app, retain the original and point SQLITE_PATH at the restored file.
Do not use SQLite tooling on PostgreSQL.
