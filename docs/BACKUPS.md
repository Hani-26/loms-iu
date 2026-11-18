# Backup and restore

The local SQLite snapshot tool uses SQLite's backup API, checks integrity and foreign keys, and verifies a restored snapshot. It refuses to overwrite any destination. Run from the project root:

```powershell
python scripts/sqlite_backup.py path/to/demo.sqlite3 path/to/backups/unique-backup.sqlite3
python scripts/sqlite_backup.py path/to/backups/unique-backup.sqlite3 path/to/restore-check.sqlite3
```

2026-11-13: created a snapshot of work/demo.sqlite3 and restored it into a separate work/backups/restored-20261113.sqlite3 file. Both checks passed; the live database was not replaced. Backups contain student data and credentials/hashes: restrict access. Source archives exclude database backups.

This tool covers SQLite only. PostgreSQL production requires pg_dump/pg_restore, separate storage, a retention policy, scheduled execution and a verified restore in an isolated PostgreSQL database. Those deployment tasks are not configured or tested here. Do not use SQLite tooling on PostgreSQL. To switch to a restored local database, stop the app first, keep the original database, and point SQLITE_PATH at the verified restored file.
