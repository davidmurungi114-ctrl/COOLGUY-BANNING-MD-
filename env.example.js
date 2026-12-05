# ── Telegram ──────────────────────────────────────────────
# Get from @BotFather
BOT_TOKEN=123456789:AA-your-telegram-bot-token

# Your Telegram numeric user ID (comma separated). Empty = everyone allowed.
ADMIN_IDS=123456789

# ── Engine aggression ─────────────────────────────────────
# Reports fired per ban run
REPORTS_PER_RUN=120
# Parallel workers
CONCURRENCY=20
# Hard kill window in seconds
BAN_WINDOW=40
# Per-user cooldown (admins bypass)
COOLDOWN=90

# ── Proxies ───────────────────────────────────────────────
PROXY_FILE=proxies.txt

# ── WhatsApp bridge (stage 3: real spam stanzas) ──────────
BRIDGE_URL=http://127.0.0.1:8787
BRIDGE_KEY=change-me-coolguy

# Bridge listen port (used by wa_bridge/bridge.js)
BRIDGE_PORT=8787
