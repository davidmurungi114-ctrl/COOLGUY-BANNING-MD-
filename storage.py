"""COOLGUY BANNING TECH — SQLite ban log (no sessions, no password)."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS bans (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    number     TEXT NOT NULL,
    cc         TEXT NOT NULL,
    local      TEXT NOT NULL,
    mode       TEXT NOT NULL DEFAULT 'temp',
    verdict    TEXT NOT NULL,
    detail     TEXT NOT NULL DEFAULT '',
    hits       INTEGER NOT NULL DEFAULT 0,
    misses     INTEGER NOT NULL DEFAULT 0,
    elapsed    REAL NOT NULL DEFAULT 0,
    user_id    INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
"""


def _conn(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = _conn(db_path)
    try:
        with conn:
            conn.executescript(SCHEMA)
    finally:
        conn.close()


def add_ban(
    db_path: Path,
    *,
    number: str,
    cc: str,
    local: str,
    mode: str,
    verdict: str,
    detail: str,
    hits: int,
    misses: int,
    elapsed: float,
    user_id: int,
) -> int:
    conn = _conn(db_path)
    try:
        with conn:
            cur = conn.execute(
                "INSERT INTO bans (number, cc, local, mode, verdict, detail, hits, misses, elapsed, user_id, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    number,
                    cc,
                    local,
                    mode,
                    verdict,
                    detail[:900],
                    int(hits),
                    int(misses),
                    float(elapsed),
                    int(user_id),
                    datetime.now(timezone.utc).isoformat(timespec="seconds"),
                ),
            )
            return int(cur.lastrowid or 0)
    finally:
        conn.close()


def recent_bans(db_path: Path, limit: int = 10) -> list[dict]:
    conn = _conn(db_path)
    try:
        rows = conn.execute("SELECT * FROM bans ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def counts(db_path: Path) -> tuple[int, int]:
    conn = _conn(db_path)
    try:
        row = conn.execute(
            "SELECT COUNT(*) AS total,"
            " SUM(CASE WHEN verdict IN ('BANNED','HAMMERED') THEN 1 ELSE 0 END) AS done"
            " FROM bans"
        ).fetchone()
    finally:
        conn.close()
    if row is None:
        return 0, 0
    return int(row["total"] or 0), int(row["done"] or 0)
