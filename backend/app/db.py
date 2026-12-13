"""SQLite connection, migration runner and idempotent seed data."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from . import config
from .text import clean_text, normalize_text, tokenize


def utc_now_iso() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


def connect(db_path: Path) -> sqlite3.Connection:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    # FastAPI may run the dependency and the endpoint in different threadpool
    # workers, so the per-request connection must not be thread-bound.
    connection = sqlite3.connect(str(db_path), timeout=30, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 30000")
    return connection


def init_db(db_path: Path) -> None:
    connection = connect(db_path)
    try:
        _run_migrations(connection)
        _seed_defaults(connection)
        connection.commit()
    finally:
        connection.close()


def _run_migrations(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version    INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL
        )
        """
    )
    applied = {
        row["version"]
        for row in connection.execute("SELECT version FROM schema_migrations")
    }
    for path in sorted(config.MIGRATIONS_DIR.glob("*.sql")):
        version = int(path.stem.split("_", 1)[0])
        if version in applied:
            continue
        connection.executescript(path.read_text(encoding="utf-8"))
        connection.execute(
            "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)",
            (version, utc_now_iso()),
        )
        connection.commit()


def _seed_defaults(connection: sqlite3.Connection) -> None:
    for name in config.DEFAULT_FORMATS:
        _insert_format(connection, name)
    for name in config.DEFAULT_TAGS:
        _insert_tag(connection, name)


def _insert_format(connection: sqlite3.Connection, name: str) -> None:
    cleaned = clean_text(name)
    connection.execute(
        "INSERT OR IGNORE INTO formats (name, name_key) VALUES (?, ?)",
        (cleaned, normalize_text(cleaned)),
    )


def _insert_tag(connection: sqlite3.Connection, name: str) -> None:
    cleaned = clean_text(name)
    key = normalize_text(cleaned)
    connection.execute(
        "INSERT OR IGNORE INTO tags (name, name_key) VALUES (?, ?)",
        (cleaned, key),
    )
    row = connection.execute("SELECT id FROM tags WHERE name_key = ?", (key,)).fetchone()
    if row is None:
        return
    for word in tokenize(cleaned):
        connection.execute(
            "INSERT OR IGNORE INTO tag_words (tag_id, word) VALUES (?, ?)",
            (row["id"], word),
        )
