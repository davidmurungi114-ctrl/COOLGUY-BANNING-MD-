"""COOLGUY REPORT DESK — SQLite storage."""
from __future__ import annotations

import sqlite3
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS targets (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    number     TEXT NOT NULL UNIQUE,
    reason     TEXT NOT NULL DEFAULT '',
    created    REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS reports (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    target_id  INTEGER NOT NULL,
    note       TEXT NOT NULL DEFAULT '',
    created    REAL NOT NULL
);
"""


def _conn(db: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db), timeout=15)
    conn.row_factory = sqlite3.Row
    return conn


def init(db: Path) -> None:
    db.parent.mkdir(parents=True, exist_ok=True)
    conn = _conn(db)
    try:
        with conn:
            conn.executescript(SCHEMA)
    finally:
        conn.close()


def save_target(db: Path, number: str, reason: str) -> int:
    conn = _conn(db)
    try:
        with conn:
            conn.execute(
                "INSERT INTO targets (number, reason, created) VALUES (?, ?, ?)"
                " ON CONFLICT(number) DO UPDATE SET reason = excluded.reason",
                (number, reason, time.time()),
            )
            row = conn.execute("SELECT id FROM targets WHERE number = ?", (number,)).fetchone()
            return int(row["id"])
    finally:
        conn.close()


def list_targets(db: Path) -> list[dict]:
    conn = _conn(db)
    try:
        rows = conn.execute(
            "SELECT t.id, t.number, t.reason, t.created,"
            " (SELECT COUNT(*) FROM reports r WHERE r.target_id = t.id) AS n,"
            " (SELECT MAX(created) FROM reports r WHERE r.target_id = t.id) AS last"
            " FROM targets t ORDER BY t.id DESC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_target(db: Path, target_id: int) -> dict | None:
    conn = _conn(db)
    try:
        row = conn.execute("SELECT * FROM targets WHERE id = ?", (target_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def add_report(db: Path, target_id: int, note: str = "") -> int:
    conn = _conn(db)
    try:
        with conn:
            conn.execute(
                "INSERT INTO reports (target_id, note, created) VALUES (?, ?, ?)",
                (target_id, note, time.time()),
            )
            row = conn.execute(
                "SELECT COUNT(*) AS n FROM reports WHERE target_id = ?", (target_id,)
            ).fetchone()
            return int(row["n"])
    finally:
        conn.close()


def report_dates(db: Path, target_id: int) -> list[float]:
    conn = _conn(db)
    try:
        rows = conn.execute(
            "SELECT created FROM reports WHERE target_id = ? ORDER BY created DESC",
            (target_id,),
        ).fetchall()
        return [float(r["created"]) for r in rows]
    finally:
        conn.close()


def delete_target(db: Path, target_id: int) -> None:
    conn = _conn(db)
    try:
        with conn:
            conn.execute("DELETE FROM reports WHERE target_id = ?", (target_id,))
            conn.execute("DELETE FROM targets WHERE id = ?", (target_id,))
    finally:
        conn.close()


def totals(db: Path) -> tuple[int, int]:
    conn = _conn(db)
    try:
        row = conn.execute(
            "SELECT (SELECT COUNT(*) FROM targets) AS t, (SELECT COUNT(*) FROM reports) AS r"
        ).fetchone()
        return int(row["t"] or 0), int(row["r"] or 0)
    finally:
        conn.close()
