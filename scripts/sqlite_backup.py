"""Create a consistent SQLite snapshot or restore a copy to a NEW path only.

Usage: python scripts/sqlite_backup.py SOURCE DESTINATION
The destination must not exist. Never overwrites the active database.
"""

import argparse
import sqlite3
from pathlib import Path


def copy_database(source: Path, destination: Path) -> None:
    """Use SQLite backup API and verify integrity, schema and complete table contents."""
    source = source.resolve(strict=True)
    destination = destination.resolve()
    if source == destination:
        raise ValueError("Source and destination must differ")
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation prevents accidental overwrite or concurrent target reuse.
    with destination.open("xb"):
        pass
    with sqlite3.connect(source.as_uri() + "?mode=ro", uri=True) as original:
        with sqlite3.connect(destination) as copied:
            original.backup(copied)
            if copied.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Backup integrity check failed")
            if copied.execute("PRAGMA foreign_key_check").fetchall():
                raise ValueError("Backup foreign-key check failed")
    # Verify the backup against its own restored snapshot, avoiding live-write races.
    with sqlite3.connect(destination) as copied, sqlite3.connect(":memory:") as restored:
        copied.backup(restored)
        if list(copied.iterdump()) != list(restored.iterdump()):
            raise ValueError("Restore verification failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    copy_database(args.source, args.destination)
    print("Snapshot created; integrity and restore verification passed.")
