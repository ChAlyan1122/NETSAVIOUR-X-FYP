"""One SQLite connection per request; migrations and writes have transaction boundaries."""
from contextlib import contextmanager
from datetime import datetime, timezone
import os
from pathlib import Path
import sqlite3
import time


ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS = Path(__file__).with_name("migrations")


def utc_stamp(moment=None):
    return (moment or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat(
        timespec="microseconds"
    ).replace("+00:00", "Z")


def connect(path):
    db = sqlite3.connect(path, timeout=8, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


def initialize(path=None):
    path = Path(path or os.getenv("NETSAVIOUR_DB_PATH") or ROOT / "runtime" / "campus.sqlite3")
    path.parent.mkdir(parents=True, exist_ok=True)
    db = connect(path)
    try:
        # Switching a populated database to WAL can return SQLITE_BUSY immediately
        # when a second launcher is changing its journal mode at the same time.
        deadline = time.monotonic() + 8
        while True:
            try:
                db.execute("PRAGMA journal_mode=WAL").fetchone()
                break
            except sqlite3.OperationalError as error:
                if (error.sqlite_errorcode & 0xFF) != sqlite3.SQLITE_BUSY or time.monotonic() >= deadline:
                    raise
                time.sleep(0.05)
        scripts = sorted(MIGRATIONS.glob("[0-9][0-9][0-9]_*.sql"))
        # Take the migration lock before reading the version. Two simultaneous
        # Windows launchers must not both attempt the same ALTER TABLE.
        with transaction(db, write=True):
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version > len(scripts):
                raise RuntimeError("Database schema is newer than this application.")
            for sequence, script in enumerate(scripts, 1):
                if sequence <= version:
                    continue
                pending = ""
                for line in script.read_text(encoding="utf-8").splitlines(keepends=True):
                    pending += line
                    if sqlite3.complete_statement(pending):
                        db.execute(pending)
                        pending = ""
                if pending.strip():
                    raise RuntimeError(f"Incomplete statement in {script.name}.")
                db.execute(f"PRAGMA user_version={sequence}")
    finally:
        db.close()
    return path


@contextmanager
def transaction(db, write=False):
    db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise
