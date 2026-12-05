"""COOLGUY BANNING TECH — configuration loader."""
from __future__ import annotations

import hashlib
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


def _owner_ids() -> tuple[int, ...]:
    raw = _str("OWNER_ID")
    out: list[int] = []
    for chunk in raw.replace(";", ",").split(","):
        chunk = chunk.strip()
        if chunk.lstrip("-").isdigit():
            out.append(int(chunk))
    return tuple(out)


def sha256(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Config:
    token: str
    password_hash: str
    owner_ids: tuple[int, ...]
    session_hours: float
    db_path: Path
    burst: int
    ban_timeout: float
    max_fails: int
    lock_seconds: int

    @classmethod
    def load(cls) -> "Config":
        token = _str("BOT_TOKEN")
        if not token:
            raise SystemExit("BOT_TOKEN missing — copy .env.example to .env and fill it in.")

        pw_hash = _str("BOT_PASSWORD_HASH").lower()
        if not pw_hash:
            plain = _str("BOT_PASSWORD")
            if not plain:
                raise SystemExit("Set BOT_PASSWORD (or BOT_PASSWORD_HASH) in .env")
            pw_hash = sha256(plain)

        db = Path(_str("DB_PATH", "data/coolguy.db"))
        if not db.is_absolute():
            db = BASE_DIR / db

        return cls(
            token=token,
            password_hash=pw_hash,
            owner_ids=_owner_ids(),
            session_hours=max(1.0, _float("SESSION_HOURS", 12.0)),
            db_path=db,
            burst=max(2, min(_int("BAN_BURST", 6), 12)),
            ban_timeout=max(5.0, min(_float("BAN_TIMEOUT", 10.0), 20.0)),
            max_fails=max(1, _int("MAX_LOGIN_FAILS", 3)),
            lock_seconds=max(5, _int("LOCK_SECONDS", 60)),
        )


_CFG: Config | None = None


def get() -> Config:
    global _CFG
    if _CFG is None:
        _CFG = Config.load()
    return _CFG
