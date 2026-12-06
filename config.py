"""COOLGUY REPORT DESK — config."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _int(name: str, default: int) -> int:
    try:
        return int((os.getenv(name) or "").strip() or default)
    except ValueError:
        return default


@dataclass(frozen=True)
class Config:
    token: str
    owner_id: int
    db_path: Path
    target_reports: int

    @classmethod
    def load(cls) -> "Config":
        token = (os.getenv("BOT_TOKEN") or "").strip()
        owner = _int("OWNER_ID", 0)
        if not token:
            raise SystemExit("BOT_TOKEN missing in .env")
        if not owner:
            raise SystemExit("OWNER_ID missing in .env")
        db = Path((os.getenv("DB_PATH") or "data/reports.db").strip())
        if not db.is_absolute():
            db = BASE_DIR / db
        return cls(
            token=token,
            owner_id=owner,
            db_path=db,
            target_reports=max(1, _int("TARGET_REPORTS", 5)),
        )


_CFG: Config | None = None


def get() -> Config:
    global _CFG
    if _CFG is None:
        _CFG = Config.load()
    return _CFG
