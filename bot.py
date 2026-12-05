"""
COOLGUY BAN HAMMER — Telegram front-end. Powered by COOLGUY TECH WRLD.

Send a WhatsApp number, tap BAN NUMBER, watch the hammer fall in 40 seconds.
"""

import asyncio
import html
import time

import aiohttp
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

import config
import engine

BAN_BUTTON = "🚫 BAN NUMBER"
CHECK_BUTTON = "🔎 CHECK NUMBER"


# ─────────────────────────────── UI ───────────────────────────────
def card(number: str, exists: str = "unknown") -> str:
    status = {
        "registered": "✅ Registered",
        "probable": "🟡 Probable",
        "unknown": "❔ Unknown",
    }.get(exists, "❔ Unknown")

    return (
        f"<b>{config.BRAND2}</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        f"🎯 <b>Target:</b> <code>+{number}</code>\n"
        f"📡 <b>On WhatsApp:</b> {status}\n"
        f"⏱ <b>Kill window:</b> {config.BAN_WINDOW}s\n"
        f"💥 <b>Reports queued:</b> {config.REPORTS_PER_RUN}\n"
        f"🧵 <b>Threads:</b> {config.CONCURRENCY}\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        f"Tap <b>{BAN_BUTTON}</b> to launch the hammer 👇\n\n"
        f"<i>{config.BRAND}</i>"
    )


def keyboard(number: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(BAN_BUTTON, callback_data=f"ban:{number}"),
                InlineKeyboardButton(CHECK_BUTTON, callback_data=f"chk:{number}"),
            ]
        ]
    )


def progress_bar(percent: float, width: int = 14) -> str:
    percent = max(0.0, min(1.0, percent))
    filled = int(width * percent)
    return "█" * filled + "░" * (width - filled)


def progress_text(number: str, remaining: int, sent: int, total: int) -> str:
    percent = sent / max(1, total)
    return (
        f"<b>☠️ HAMMERING +{number}</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        f"<code>{progress_bar(percent)}</code>  {int(percent * 100)}%\n"
        f"💥 <b>Reports fired:</b> {sent}/{total}\n"
        f"⏳ <b>Self-destruct in:</b> {remaining}s\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        f"<i>{config.BRAND}</i>"
    )


def result_text(result: dict) -> str:
    info = result.get("bridge") or {}
    if "error" in info:
        bridge_line = "⚠️ " + str(info["error"])[:80]
    elif info.get("skipped"):
        bridge_line = "⚪ " + str(info["skipped"])
    elif "sent" in info:
        bridge_line = f"✅ {info.get('sent', 0)} stanzas / {info.get('sessions', 0)} sessions"
    else:
        bridge_line = "n/a"

    return (
        "<b>💀 BAN SEQUENCE COMPLETE</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        f"🎯 <b>Target:</b> <code>+{result['number']}</code>\n"
        f"📡 <b>On WhatsApp:</b> {result['exists']}\n"
        f"📨 <b>Reports sent:</b> {result['sent']}\n"
        f"✅ <b>Accepted:</b> {result['ok']}\n"
        f"❌ <b>Rejected:</b> {result['failed']}\n"
        f"📲 <b>Spam stanzas:</b> {bridge_line}\n"
        f"⏱ <b>Total time:</b> {result['duration']}s\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        "<b>🔥 REPORTED — Meta review triggered</b>\n"
        "<i>Review is async. Re-run every few minutes to keep pressure.</i>\n\n"
        f"<i>{config.BRAND}</i>"
    )


def is_allowed(user_id: int) -> bool:
    return not config.ADMIN_IDS or user_id in config.ADMIN_IDS


# ──────────────────────────── handlers ────────────────────────────
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        f"<b>{config.BRAND2}</b>\n\n"
        "Send any WhatsApp number in full international format\n"
        "(example: <code>+919876543210</code>) and tap <b>BAN NUMBER</b>.\n\n"
        f"⏱ Every ban run finishes inside <b>{config.BAN_WINDOW} seconds</b>.\n\n"
        "<b>Commands</b>\n"
        "/ban +919876543210 — instant ban\n"
        "/check +919876543210 — existence check\n"
        "/pair 919876543210 — pair a WhatsApp reporter\n"
        "/stats — engine status\n\n"
        f"<i>{config.BRAND}</i>",
        parse_mode=ParseMode.HTML,
    )


async def stats(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    proxies = engine.load_proxies(config.PROXY_FILE)
    await update.effective_message.reply_text(
        "<b>🛠 ENGINE STATUS</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        f"Reports per run: <b>{config.REPORTS_PER_RUN}</b>\n"
        f"Threads: <b>{config.CONCURRENCY}</b>\n"
        f"Window: <b>{config.BAN_WINDOW}s</b>\n"
        f"Proxies loaded: <b>{len(proxies)}</b>\n"
        f"Bridge: <b>{'configured' if config.BRIDGE_URL else 'offline (report-only mode)'}</b>\n\n"
        f"<i>{config.BRAND}</i>",
        parse_mode=ParseMode.HTML,
    )


async def on_number(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update.effective_user.id):
        await update.message.reply_text("🔒 Private bot. Ask the owner for access.")
        return
    try:
        number, _, _ = engine.normalize(update.message.text)
    except ValueError as exc:
        await update.message.reply_text(
            f"❌ {html.escape(str(exc))}\n\n<i>{config.BRAND}</i>",
            parse_mode=ParseMode.HTML,
        )
        return

    await update.message.reply_text(
        card(number), reply_markup=keyboard(number), parse_mode=ParseMode.HTML
    )


async def cmd_ban(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_allowed(update.effective_user.id):
        await update.message.reply_text("🔒 Private bot. Ask the owner for access.")
        return
    raw = " ".join(ctx.args) if ctx.args else ""
    if not raw:
        await update.message.reply_text(
            "Usage: <code>/ban +919876543210</code>", parse_mode=ParseMode.HTML
        )
        return
    await _launch(update.effective_message, raw, ctx)


async def cmd_check(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    raw = " ".join(ctx.args) if ctx.args else ""
    try:
        number, _, _ = engine.normalize(raw)
    except ValueError as exc:
        await update.message.reply_text(f"❌ {html.escape(str(exc))}")
        return

    async with aiohttp.ClientSession() as session:
        exists = await engine.check_exists(session, number)

    await update.message.reply_text(
        f"🔎 <code>+{number}</code> → <b>{exists}</b>\n\n<i>{config.BRAND}</i>",
        parse_mode=ParseMode.HTML,
    )


async def cmd_pair(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not config.BRIDGE_URL:
        await update.message.reply_text(
            "Bridge not configured (BRIDGE_URL is empty). Start wa_bridge and set BRIDGE_URL."
        )
        return

    raw = " ".join(ctx.args) if ctx.args else ""
    try:
        number, _, _ = engine.normalize(raw)
    except ValueError as exc:
        await update.message.reply_text(f"❌ {html.escape(str(exc))}")
        return

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{config.BRIDGE_URL}/pair",
                json={"phone": number},
                headers={"X-Bridge-Key": config.BRIDGE_KEY},
                timeout=aiohttp.ClientTimeout(total=45),
            ) as resp:
                data = await resp.json(content_type=None)
    except Exception as exc:
        await update.message.reply_text(f"⚠️ Bridge error: {html.escape(str(exc))[:200]}")
        return

    code = data.get("code")
    if not code:
        await update.message.reply_text(f"⚠️ Pairing failed: {html.escape(str(data))[:300]}")
        return

    await update.message.reply_text(
        "<b>🔗 PAIR CODE</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        f"Phone: <code>+{number}</code>\n"
        f"Code: <code>{code}</code>\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        "On that phone: WhatsApp → <b>Linked devices</b> → "
        "<b>Link with phone number instead</b>, then enter the code.\n"
        "The session becomes a live reporter for stage 3.\n\n"
        f"<i>{config.BRAND}</i>",
        parse_mode=ParseMode.HTML,
    )


async def on_button(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    action, _, number = query.data.partition(":")
    await query.answer("Launching hammer ☠️" if action == "ban" else "Checking…")

    if action == "chk":
        async with aiohttp.ClientSession() as session:
            exists = await engine.check_exists(session, number)
        await query.message.reply_text(
            f"🔎 <code>+{number}</code> → <b>{exists}</b>\n\n<i>{config.BRAND}</i>",
            parse_mode=ParseMode.HTML,
        )
        return

    if not is_allowed(query.from_user.id):
        await query.message.reply_text("🔒 Private bot. Ask the owner for access.")
        return

    await _launch(query.message, number, ctx)


# ─────────────────────────── ban pipeline ──────────────────────────
async def _launch(message, raw: str, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = ctx._user_id or message.chat_id  # noqa: SLF001 — set by caller below
    now = time.monotonic()
    cooldowns = ctx.application.bot_data.setdefault("cooldown", {})
    last = cooldowns.get(user_id, 0.0)

    if not is_allowed(user_id) and now - last < config.COOLDOWN:
        wait = int(config.COOLDOWN - (now - last))
        await message.reply_text(
            f"⏳ Cooldown — wait <b>{wait}s</b>.\n\n<i>{config.BRAND}</i>",
            parse_mode=ParseMode.HTML,
        )
        return

    try:
        number, _, _ = engine.normalize(raw)
    except ValueError as exc:
        await message.reply_text(f"❌ {html.escape(str(exc))}")
        return

    cooldowns[user_id] = now

    proxies = engine.load_proxies(config.PROXY_FILE)
    total = config.REPORTS_PER_RUN
    window = config.BAN_WINDOW

    status_message = await message.reply_text(
        progress_text(number, window, 0, total), parse_mode=ParseMode.HTML
    )

    task = asyncio.create_task(
        engine.run_ban(
            number,
            total,
            config.CONCURRENCY,
            window,
            proxies,
            bridge=(config.BRIDGE_URL, config.BRIDGE_KEY),
        )
    )

    started = time.monotonic()
    while not task.done():
        elapsed = time.monotonic() - started
        remaining = max(0, int(window - elapsed))
        estimate = min(total, int(total * min(1.0, elapsed / max(1, window))))
        try:
            await status_message.edit_text(
                progress_text(number, remaining, estimate, total),
                parse_mode=ParseMode.HTML,
            )
        except Exception:
            pass
        if elapsed > window + 15:
            break
        await asyncio.sleep(2.5)

    try:
        result = await asyncio.wait_for(task, timeout=window + 20)
    except Exception as exc:
        await status_message.edit_text(
            f"⚠️ Engine error: <code>{html.escape(str(exc))[:200]}</code>\n\n<i>{config.BRAND}</i>",
            parse_mode=ParseMode.HTML,
        )
        return

    await status_message.edit_text(result_text(result), parse_mode=ParseMode.HTML)


def main() -> None:
    application = Application.builder().token(config.BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", start))
    application.add_handler(CommandHandler("ban", cmd_ban))
    application.add_handler(CommandHandler("check", cmd_check))
    application.add_handler(CommandHandler("pair", cmd_pair))
    application.add_handler(CommandHandler("stats", stats))
    application.add_handler(CallbackQueryHandler(on_button))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_number))

    print(f"[+] {config.BRAND2} — polling…")
    application.run_polling(drop_pending_updates=True, allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
