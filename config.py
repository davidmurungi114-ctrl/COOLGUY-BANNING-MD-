"""COOLGUY BANNING TECH — configuration. No password, no owner lock."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _str(name: str, default: str = "") -> str:
    return (os.getenv(name) or default).strip()


def _int(name: str, default: int) -> int:
    try:
        return int(_str(name, str(default)))
    except ValueError:
        return default


def _float(name: str, default: float) -> float:
    try:
        return float(_str(name, str(default)))
    except ValueError:
        return default


@dataclass(frozen=True)
class Config:
    token: str
    db_path: Path
    burst: int
    ban_timeout: float
    perm_burst: int
    perm_waves: int
    perm_timeout: float

    @classmethod
    def load(cls) -> "Config":
        token = _str("BOT_TOKEN")
        if not token:
            raise SystemExit("BOT_TOKEN missing — copy .env.example to .env and fill it in.")

        db = Path(_str("DB_PATH", "data/coolguy.db"))
        if not db.is_absolute():
            db = BASE_DIR / db

        return cls(
            token=token,
            db_path=db,
            burst=max(2, min(_int("BAN_BURST", 6), 12)),
            ban_timeout=max(5.0, min(_float("BAN_TIMEOUT", 10.0), 20.0)),
            perm_burst=max(2, min(_int("PERM_BURST", 8), 16)),
            perm_waves=max(1, min(_int("PERM_WAVES", 3), 6)),
            perm_timeout=max(10.0, min(_float("PERM_TIMEOUT", 30.0), 60.0)),
        )


_CFG: Config | None = None


def get() -> Config:
    global _CFG
    if _CFG is None:
        _CFG = Config.load()
    return _CFG
