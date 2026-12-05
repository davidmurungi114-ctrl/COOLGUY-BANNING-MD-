"""COOLGUY BAN HAMMER — configuration loader. Powered by COOLGUY TECH WRLD."""

import os

from dotenv import load_dotenv

load_dotenv()


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


BOT_TOKEN = os.getenv("9166214563:AAGuNBhRXRH-M2WHlBrKU2Ihi4lLx3g12n4", "").strip()
ADMIN_IDS = {
    int(x)
    for x in os.getenv("ADMIN_IDS", "").replace(" ", "").split(",")
    if x.strip().lstrip("-").isdigit()
}

REPORTS_PER_RUN = _int("REPORTS_PER_RUN", 120)
CONCURRENCY = _int("CONCURRENCY", 20)
BAN_WINDOW = _int("BAN_WINDOW", 40)
COOLDOWN = _int("COOLDOWN", 90)
PROXY_FILE = os.getenv("PROXY_FILE", "proxies.txt").strip()

BRIDGE_URL = os.getenv("BRIDGE_URL", "").strip().rstrip("/")
BRIDGE_KEY = os.getenv("BRIDGE_KEY", "").strip()

BRAND = "⚡ Powered by COOLGUY TECH WRLD ⚡"
BRAND2 = "☠️ COOLGUY BAN HAMMER v1.0 ☠️"

if not BOT_TOKEN:
    raise SystemExit("BOT_TOKEN missing. Copy .env.example -> .env and fill it in.")
