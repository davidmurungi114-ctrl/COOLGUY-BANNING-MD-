"""COOLGUY BANNING TECH — SQLite persistence (bans, sessions, login attempts)."""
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
    verdict    TEXT NOT NULL,
    detail     TEXT NOT NULL DEFAULT '',
    hits       INTEGER NOT NULL DEFAULT 0,
    misses     INTEGER NOT NULL DEFAULT 0,
    elapsed    REAL NOT NULL DEFAULT 0,
    user_id    INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    user_id    INTEGER PRIMARY KEY,
    expires_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS attempts (
    user_id      INTEGER PRIMARY KEY,
    fails        INTEGER NOT NULL DEFAULT 0,
    locked_until REAL NOT NULL DEFAULT 0
);
"""


def _conn(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def _write(db_path: Path, sql: str, params: tuple = ()) -> int:
    conn = _conn(db_path)
    try:
        with conn:
            cur = conn.execute(sql, params)
            return int(cur.lastrowid or 0)
    finally:
        conn.close()


def _read(db_path: Path, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
    conn = _conn(db_path)
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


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
    verdict: str,
    detail: str,
    hits: int,
    misses: int,
    elapsed: float,
    user_id: int,
) -> int:
    return _write(
        db_path,
        "INSERT INTO bans (number, cc, local, verdict, detail, hits, misses, elapsed, user_id, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            number,
            cc,
            local,
            verdict,
            detail[:900],
            int(hits),
            int(misses),
            float(elapsed),
            int(user_id),
            datetime.now(timezone.utc).isoformat(timespec="seconds"),
        ),
    )


def recent_bans(db_path: Path, limit: int = 10) -> list[dict]:
    rows = _read(db_path, "SELECT * FROM bans ORDER BY id DESC LIMIT ?", (limit,))
    return [dict(r) for r in rows]


def counts(db_path: Path) -> tuple[int, int]:
    rows = _read(
        db_path,
        "SELECT COUNT(*) AS total, SUM(CASE WHEN verdict IN ('BANNED','HAMMERED') THEN 1 ELSE 0 END) AS done FROM bans",
    )
    if not rows:
        return 0, 0
    return int(rows[0]["total"] or 0), int(rows[0]["done"] or 0)


# ---------- sessions ----------

def save_session(db_path: Path, user_id: int, expires_at: float) -> None:
    _write(
        db_path,
        "INSERT INTO sessions (user_id, expires_at) VALUES (?, ?)"
        " ON CONFLICT(user_id) DO UPDATE SET expires_at = excluded.expires_at",
        (int(user_id), float(expires_at)),
    )


def load_session(db_path: Path, user_id: int) -> float:
    rows = _read(db_path, "SELECT expires_at FROM sessions WHERE user_id = ?", (int(user_id),))
    return float(rows[0]["expires_at"]) if rows else 0.0


def drop_session(db_path: Path, user_id: int) -> None:
    _write(db_path, "DELETE FROM sessions WHERE user_id = ?", (int(user_id),))


# ---------- login attempts ----------

def get_attempts(db_path: Path, user_id: int) -> tuple[int, float]:
    rows = _read(db_path, "SELECT fails, locked_until FROM attempts WHERE user_id = ?", (int(user_id),))
    if not rows:
        return 0, 0.0
    return int(rows[0]["fails"] or 0), float(rows[0]["locked_until"] or 0)


def bump_failure(db_path: Path, user_id: int, max_fails: int, lock_seconds: int) -> tuple[int, float]:
    fails, _ = get_attempts(db_path, user_id)
    fails += 1
    locked_until = 0.0
    if fails >= max_fails:
        import time

        locked_until = time.time() + lock_seconds
        fails = 0
    _write(
        db_path,
        "INSERT INTO attempts (user_id, fails, locked_until) VALUES (?, ?, ?)"
        " ON CONFLICT(user_id) DO UPDATE SET fails = excluded.fails, locked_until = excluded.locked_until",
        (int(user_id), int(fails), float(locked_until)),
    )
    return fails, locked_until


def reset_failures(db_path: Path, user_id: int) -> None:
    _write(
        db_path,
        "INSERT INTO attempts (user_id, fails, locked_until) VALUES (?, 0, 0)"
        " ON CONFLICT(user_id) DO UPDATE SET fails = 0, locked_until = 0",
        (int(user_id),),
  )
