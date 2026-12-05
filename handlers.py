"""COOLGUY BANNING TECH — Telegram UI: password gate, buttons, ban flow."""
from __future__ import annotations

import asyncio
import html

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Message, Update
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import ContextTypes

import auth
import ban_engine
import config
import regions
import storage
import utils

cfg = config.get()

BANNER = (
    "╔══════════════════════════╗\n"
    "  🥶 <b>COOLGUY BANNING TECH</b>\n"
    "╚══════════════════════════╝\n"
    "<i>WhatsApp execution console · v1.0</i>"
)

MENU_TEXT = (
    f"{BANNER}\n\n"
    "Select an action 👇\n"
    "🔨 <b>BAN</b> — kill a number\n"
    "🔍 <b>CHECK</b> — look up a number\n"
    "📋 <b>LOG</b> — last executions\n"
    "🌍 <b>CODES</b> — country codes"
)

HELP_TEXT = (
    f"{BANNER}\n\n"
    "<b>HOW TO USE</b>\n"
    "1. Tap 🔨 <b>BAN NUMBER</b>\n"
    "2. Send the number <b>with country code</b>\n"
    "   <code>+91 9876543210</code>\n"
    "   <code>919876543210</code>\n"
    "3. Tap 🔨 <b>CONFIRM BAN</b>\n"
    "4. Watch the 10s countdown\n\n"
    "<b>FAST COMMANDS</b>\n"
    "/ban 919876543210 — ban instantly\n"
    "/check 919876543210 — lookup\n"
    "/menu — main menu\n"
    "/id — your Telegram ID\n"
    "/logout — close session\n\n"
    "<i>Engine: WhatsApp v2 registration endpoints, fresh X25519 identity per strike.</i>"
)

VERDICT_LINE = {
    "BANNED": "🥶 <b>BANNED</b> — WhatsApp dropped the number",
    "HAMMERED": "🔨 <b>HAMMERED</b> — abuse-lock pushed, logins + OTP dead",
    "FLAGGED": "⚠️ <b>FLAGGED</b> — throttled, run one more strike",
    "PARTIAL": "🌐 <b>PARTIAL</b> — network hiccup, retry",
    "FAILED": "❌ <b>FAILED</b> — WhatsApp refused every strike",
}


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🔨 BAN NUMBER", callback_data="ban"),
                InlineKeyboardButton("🔍 CHECK NUMBER", callback_data="check"),
            ],
            [
                InlineKeyboardButton("📋 BAN LOG", callback_data="log"),
                InlineKeyboardButton("🌍 COUNTRY CODES", callback_data="codes"),
            ],
            [
                InlineKeyboardButton("ℹ️ HELP", callback_data="help"),
                InlineKeyboardButton("🔒 LOCK", callback_data="logout"),
            ],
        ]
    )


def back_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ MENU", callback_data="menu")]])


def confirm_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[
            InlineKeyboardButton("🔨 CONFIRM BAN", callback_data="confirm_ban"),
            InlineKeyboardButton("❌ CANCEL", callback_data="cancel"),
        ]]
    )


# --------------------------------------------------------------------------- gate

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    message = update.message
    if user is None or message is None:
        return

    if auth.is_authorized(cfg, user.id):
        await message.reply_text(MENU_TEXT, reply_markup=main_menu(), parse_mode=ParseMode.HTML)
        return

    if not auth.may_login(cfg, user.id):
        await message.reply_text(
            "⛔ <b>ACCESS DENIED</b>\nThis terminal belongs to the owner only.",
            parse_mode=ParseMode.HTML,
        )
        return

    context.user_data.clear()
    context.user_data["state"] = "password"
    await message.reply_text(
        f"{BANNER}\n\n🔐 <b>Send the access password.</b>",
        parse_mode=ParseMode.HTML,
    )


async def menu_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    if message is None or update.effective_user is None:
        return
    if not auth.is_authorized(cfg, update.effective_user.id):
        await start(update, context)
        return
    await message.reply_text(MENU_TEXT, reply_markup=main_menu(), parse_mode=ParseMode.HTML)


async def whoami(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    user = update.effective_user
    if message is None or user is None:
        return
    owners = ", ".join(str(i) for i in cfg.owner_ids) or "anyone with the password"
    await message.reply_text(
        f"🆔 Your ID: <code>{user.id}</code>\n🔑 Access: <code>{owners}</code>",
        parse_mode=ParseMode.HTML,
    )


async def logout(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    user = update.effective_user
    if message is None or user is None:
        return
    auth.close_session(cfg, user.id)
    context.user_data.clear()
    await message.reply_text(
        "🔒 <b>SESSION CLOSED.</b>\nSend /start and the password to get back in.",
        parse_mode=ParseMode.HTML,
    )


async def _guard(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    message = update.message
    user = update.effective_user
    if message is None or user is None:
        return False
    if auth.is_authorized(cfg, user.id):
        return True
    context.user_data["state"] = "password"
    await message.reply_text("🔐 Locked. Send the access password.")
    return False


# --------------------------------------------------------------------------- ban flow

async def ban_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _guard(update, context):
        return
    args = context.args or []
    if not args:
        context.user_data["state"] = "ban_number"
        await update.message.reply_text(
            "📱 <b>Send the number with its country code.</b>\n"
            "Example: <code>+91 9876543210</code>",
            parse_mode=ParseMode.HTML,
            reply_markup=back_menu(),
        )
        return
    await ask_confirm(update.message, context, " ".join(args))


async def check_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not await _guard(update, context):
        return
    args = context.args or []
    if not args:
        context.user_data["state"] = "check_number"
        await update.message.reply_text(
            "🔍 <b>Send the number to look up (with country code).</b>",
            parse_mode=ParseMode.HTML,
            reply_markup=back_menu(),
        )
        return
    await do_check(update.message, " ".join(args))


async def ask_confirm(message: Message, context: ContextTypes.DEFAULT_TYPE, raw: str) -> None:
    try:
        target = utils.parse_target(raw)
    except utils.NumberError as exc:
        await message.reply_text(
            f"❌ <b>Bad number.</b>\n{html.escape(str(exc))}\n\nExample: <code>+91 9876543210</code>",
            parse_mode=ParseMode.HTML,
        )
        return

    context.user_data["pending"] = target
    context.user_data["state"] = None
    await message.reply_text(
        "🎯 <b>TARGET LOCKED</b>\n\n"
        f"📱 Number: <code>{target.e164}</code>\n"
        f"🌍 Country code: <code>{target.cc}</code>\n"
        f"🔢 Local: <code>{target.local}</code>\n"
        f"🔨 Strikes queued: <b>{cfg.burst}</b>\n"
        f"⏱ Window: <b>{cfg.ban_timeout:g}s</b>\n\n"
        "<b>Hammer it?</b>",
        reply_markup=confirm_menu(),
        parse_mode=ParseMode.HTML,
    )


async def do_check(message: Message, raw: str) -> None:
    try:
        target = utils.parse_target(raw)
    except utils.NumberError as exc:
        await message.reply_text(f"❌ {html.escape(str(exc))}", parse_mode=ParseMode.HTML)
        return

    note = await message.reply_text(
        f"📡 <b>Checking {target.e164} …</b>", parse_mode=ParseMode.HTML
    )
    response = await ban_engine.check_number(target)
    state = ban_engine.state_of(response)
    label = {
        "registered": "✅ REGISTERED on WhatsApp",
        "blocked": "🥶 BANNED / BLOCKED",
        "unregistered": "⚪ NOT ON WHATSAPP",
    }.get(state, "❔ UNKNOWN")
    detail = str(response.get("reason") or response.get("status") or "n/a")
    await note.edit_text(
        "🔍 <b>WHATSAPP LOOKUP</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"📱 <code>{target.e164}</code>\n"
        f"{label}\n"
        f"🧾 <code>{html.escape(detail)}</code>",
        parse_mode=ParseMode.HTML,
    )


def report_text(report: ban_engine.BanReport) -> str:
    line = VERDICT_LINE.get(report.verdict, report.verdict)
    reasons = html.escape(report.top_reasons or "n/a")
    return (
        "🥶 <b>COOLGUY BANNING TECH — REPORT</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"📱 Number: <code>{report.number}</code>\n"
        f"⏱ Time: <b>{report.elapsed:.1f}s</b> / {cfg.ban_timeout:g}s\n"
        f"🔨 Strikes accepted: <b>{report.hits}</b> · refused: <b>{report.misses}</b>\n"
        f"📡 Before: {report.exists_before} → After: {report.exists_after}\n"
        f"🧾 WhatsApp: <code>{reasons}</code>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"{line}\n"
        "<i>#COOLGUYBANNINGTECH</i>"
    )


async def execute_ban(query, context: ContextTypes.DEFAULT_TYPE, target: utils.Target) -> None:
    total = int(round(cfg.ban_timeout))
    message = await query.edit_message_text(
        f"🔨 <b>BANNING {target.e164}</b>\n\n⏳ <b>{total}s</b> countdown started…",
        parse_mode=ParseMode.HTML,
    )
    task = asyncio.create_task(
        ban_engine.ban_number(target, burst=cfg.burst, timeout=cfg.ban_timeout)
    )

    for left in range(total - 1, -1, -1):
        if task.done():
            break
        await asyncio.sleep(1)
        if task.done():
            break
        try:
            await message.edit_text(
                f"🔨 <b>BANNING {target.e164}</b>\n\n"
                f"⏳ <b>{left}s</b> left · {cfg.burst} strikes in flight",
                parse_mode=ParseMode.HTML,
            )
        except BadRequest:
            pass

    report = await task

    storage.add_ban(
        cfg.db_path,
        number=report.number,
        cc=report.cc,
        local=report.local,
        verdict=report.verdict,
        detail=report.top_reasons,
        hits=report.hits,
        misses=report.misses,
        elapsed=report.elapsed,
        user_id=query.from_user.id,
    )

    text = report_text(report)
    try:
        await message.edit_text(text, parse_mode=ParseMode.HTML)
    except BadRequest:
        await query.message.reply_text(text, parse_mode=ParseMode.HTML)


# --------------------------------------------------------------------------- text router

async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    user = update.effective_user
    if message is None or user is None or not message.text:
        return

    state = context.user_data.get("state")

    if state == "password":
        try:
            await message.delete()
        except BadRequest:
            pass
        ok, note = auth.verify(cfg, user.id, message.text)
        if ok:
            context.user_data["state"] = None
            await message.chat.send_message(
                f"✅ <b>ACCESS GRANTED</b>\n<i>{html.escape(note)}</i>\n\n{MENU_TEXT}",
                reply_markup=main_menu(),
                parse_mode=ParseMode.HTML,
            )
        else:
            await message.chat.send_message(note, parse_mode=ParseMode.HTML)
        return

    if not auth.is_authorized(cfg, user.id):
        context.user_data["state"] = "password"
        await message.reply_text("🔐 Locked. Send the access password.")
        return

    if state == "ban_number":
        await ask_confirm(message, context, message.text)
    elif state == "check_number":
        context.user_data["state"] = None
        await do_check(message, message.text)
    else:
        await message.reply_text(MENU_TEXT, reply_markup=main_menu(), parse_mode=ParseMode.HTML)


# --------------------------------------------------------------------------- buttons

async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None or query.from_user is None:
        return
    user = query.from_user
    data = query.data or ""

    if not auth.is_authorized(cfg, user.id):
        await query.answer("🔐 Locked. Send /start and the password.", show_alert=True)
        return

    if data == "menu":
        await query.answer()
        await query.edit_message_text(MENU_TEXT, reply_markup=main_menu(), parse_mode=ParseMode.HTML)
    elif data == "ban":
        await query.answer()
        context.user_data["state"] = "ban_number"
        await query.edit_message_text(
            "🔨 <b>BAN CONSOLE</b>\n\n"
            "Send the number <b>with its country code</b>.\n"
            "Accepted:\n"
            "<code>+91 9876543210</code>\n"
            "<code>919876543210</code>\n"
            "<code>+1 415 555 0100</code>",
            reply_markup=back_menu(),
            parse_mode=ParseMode.HTML,
        )
    elif data == "check":
        await query.answer()
        context.user_data["state"] = "check_number"
        await query.edit_message_text(
            "🔍 <b>LOOKUP</b>\n\nSend the number with country code.",
            reply_markup=back_menu(),
            parse_mode=ParseMode.HTML,
        )
    elif data == "confirm_ban":
        target = context.user_data.get("pending")
        if target is None:
            await query.answer("Nothing pending — tap BAN first.", show_alert=True)
            return
        await query.answer("Hammering…")
        context.user_data["pending"] = None
        await execute_ban(query, context, target)
    elif data == "cancel":
        context.user_data["pending"] = None
        context.user_data["state"] = None
        await query.answer("Cancelled")
        await query.edit_message_text(
            "❌ <b>Ban cancelled.</b>", reply_markup=back_menu(), parse_mode=ParseMode.HTML
        )
    elif data == "log":
        await query.answer()
        rows = storage.recent_bans(cfg.db_path, 10)
        total, done = storage.counts(cfg.db_path)
        if not rows:
            body = "No bans recorded yet."
        else:
            lines = []
            for row in rows:
                lines.append(
                    f"• <code>{html.escape(str(row['number']))}</code> — "
                    f"{html.escape(str(row['verdict']))} · "
                    f"{float(row['elapsed'] or 0):.1f}s · "
                    f"{str(row['created_at'])[:16]}"
                )
            body = "\n".join(lines)
        await query.edit_message_text(
            f"📋 <b>BAN LOG</b>\nTotal: <b>{total}</b> · executed: <b>{done}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n{body}",
            reply_markup=back_menu(),
            parse_mode=ParseMode.HTML,
        )
    elif data == "codes":
        await query.answer()
        await query.edit_message_text(
            f"🌍 <b>COUNTRY CODES</b>\n\n<code>{regions.code_hint()}</code>\n\n"
            "Send any number in international format — the country code is detected automatically.",
            reply_markup=back_menu(),
            parse_mode=ParseMode.HTML,
        )
    elif data == "help":
        await query.answer()
        await query.edit_message_text(HELP_TEXT, reply_markup=back_menu(), parse_mode=ParseMode.HTML)
    elif data == "logout":
        await query.answer("Session closed")
        auth.close_session(cfg, user.id)
        context.user_data.clear()
        await query.edit_message_text(
            "🔒 <b>SESSION CLOSED.</b>\nSend /start and the password.",
            parse_mode=ParseMode.HTML,
        )
    else:
        await query.answer()
