"""COOLGUY BANNING TECH — password gate + session control."""
from __future__ import annotations

import hmac
import time

import config
import storage


def hash_password(text: str) -> str:
    return config.sha256(text)


def may_login(cfg: config.Config, user_id: int) -> bool:
    """Owner lock: when OWNER_ID is set, nobody else can even try the password."""
    return not cfg.owner_ids or user_id in cfg.owner_ids


def is_authorized(cfg: config.Config, user_id: int) -> bool:
    if not may_login(cfg, user_id):
        return False
    return storage.load_session(cfg.db_path, user_id) > time.time()


def verify(cfg: config.Config, user_id: int, candidate: str) -> tuple[bool, str]:
    if not may_login(cfg, user_id):
        return False, "⛔ This terminal belongs to the owner only."

    _, locked_until = storage.get_attempts(cfg.db_path, user_id)
    now = time.time()
    if locked_until > now:
        return False, f"⏳ Locked after wrong passwords. Try again in {int(locked_until - now) + 1}s."

    if hmac.compare_digest(hash_password(candidate), cfg.password_hash):
        storage.reset_failures(cfg.db_path, user_id)
        storage.save_session(cfg.db_path, user_id, now + cfg.session_hours * 3600)
        return True, f"Session valid for {cfg.session_hours:g}h."

    fails, locked_until = storage.bump_failure(cfg.db_path, user_id, cfg.max_fails, cfg.lock_seconds)
    if locked_until > time.time():
        return False, f"❌ Wrong password.\n⏳ Locked for {cfg.lock_seconds}s."
    left = max(cfg.max_fails - fails, 1)
    return False, f"❌ Wrong password — {left} attempt(s) left."


def close_session(cfg: config.Config, user_id: int) -> None:
    storage.drop_session(cfg.db_path, user_id)
