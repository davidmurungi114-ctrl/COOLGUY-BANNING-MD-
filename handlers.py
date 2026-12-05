"""COOLGUY BANNING TECH — Telegram UI: 4 buttons, input boxes, ban + checker."""
from __future__ import annotations

import asyncio
import html

from telegram import (
    ForceReply,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    Update,
)
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import ContextTypes

import ban_engine
import config
import regions
import storage
import utils

cfg = config.get()

BTN_BAN = "🔨 BAN NUMBER"
BTN_PERM = "☠️ PERMANENT BAN"
BTN_CHECK = "🔍 CHECK NUMBER"
BTN_BANCHECK = "🛡️ BAN CHECKER"
BTN_LOG = "📋 BAN LOG"
BTN_HELP = "ℹ️ HELP"

FOOTER = "<i>⚡ Powered by COOLGUY TECH WRLD</i>"

BANNER = (
    "╔══════════════════════════╗\n"
    "  🥶 <b>COOLGUY BANNING TECH</b>\n"
    "╚══════════════════════════╝"
)

MENU_TEXT = (
    f"{BANNER}\n\n"
    "Public mode · no password\n\n"
    "🔨 <b>BAN NUMBER</b> — push an abuse lock\n"
    "☠️ <b>PERMANENT BAN</b> — 3 waves, hard kill\n"
    "🔍 <b>CHECK NUMBER</b> — is it on WhatsApp\n"
    "🛡️ <b>BAN CHECKER</b> — is it banned right now\n\n"
    f"{FOOTER}"
)

HELP_TEXT = (
    f"{BANNER}\n\n"
    "<b>HOW TO USE</b>\n"
    "1. Tap a button below\n"
    "2. A box opens — type the number <b>with country code</b>\n"
    "   <code>+91 9876543210</code>\n"
    "   <code>919876543210</code>\n"
    "3. Tap 🔨 <b>CONFIRM</b>\n\n"
    "<b>COMMANDS</b>\n"
    "/ban 919876543210\n"
    "/pban 919876543210\n"
    "/check 919876543210\n"
    "/bancheck 919876543210\n"
    "/log · /menu\n\n"
    f"{FOOTER}"
)

VERDICT_LINE = {
    "BANNED": "🥶 <b>BANNED</b> — WhatsApp dropped the number",
    "HAMMERED": "🔨 <b>HAMMERED</b> — abuse lock active, logins + OTP dead",
    "FLAGGED": "⚠️ <b>FLAGGED</b> — throttled, strike again",
    "PARTIAL": "🌐 <b>PARTIAL</b> — network hiccup, retry",
    "FAILED": "❌ <b>FAILED</b> — every strike refused",
}

MODE_LABEL = {
    "temp": ("🔨 TEMP BAN", 1),
    "perm": ("☠️ PERMANENT BAN", cfg.perm_waves),
}

PROMPTS = {
    "ban": (
        "🔨 <b>BAN NUMBER</b>",
        f"Type the number with country code in the box below.\nExample: <code>+91 9876543210</code>",
    ),
    "perm": (
        "☠️ <b>PERMANENT BAN</b>",
        f"Type the number with country code in the box below.\n"
        f"<i>{cfg.perm_waves} waves × {cfg.perm_burst} strikes</i>",
    ),
    "check": (
        "🔍 <b>CHECK NUMBER</b>",
        "Type the number with country code in the box below.",
    ),
    "bancheck": (
        "🛡️ <b>BAN CHECKER</b>",
        "Type the number with country code in the box below — I will run a live ban test.",
    ),
}


# --------------------------------------------------------------------------- keyboards

def main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [
            [KeyboardButton(BTN_BAN), KeyboardButton(BTN_PERM)],
            [KeyboardButton(BTN_CHECK), KeyboardButton(BTN_BANCHECK)],
            [KeyboardButton(BTN_LOG), KeyboardButton(BTN_HELP)],
        ],
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder="Pick an action 👇",
    )


def input_box(hint: str = "+91 9876543210") -> ForceReply:
    return ForceReply(
        force_reply=True,
        selective=True,
        input_field_placeholder=hint,
    )


def confirm_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[
            InlineKeyboardButton("🔨 CONFIRM", callback_data="go"),
            InlineKeyboardButton("❌ CANCEL", callback_data="no"),
        ]]
    )


def score_bar(score: int) -> str:
    if score < 0:
        return "░░░░░░░░░░"
    filled = max(0, min(10, round(score / 10)))
    return "█" * filled + "░" * (10 - filled)


# --------------------------------------------------------------------------- entrypoints

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    if message is None:
        return
    context.user_data["state"] = None
    context.user_data["pending"] = None
    await message.reply_text(
        MENU_TEXT, reply_markup=main_menu(), parse_mode=ParseMode.HTML
    )


async def menu_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await start(update, context)


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    if message:
        await message.reply_text(
            HELP_TEXT, reply_markup=main_menu(), parse_mode=ParseMode.HTML
        )


# --------------------------------------------------------------------------- prompts

async def send_prompt(message: Message, context: ContextTypes.DEFAULT_TYPE, kind: str) -> None:
    title, body = PROMPTS[kind]
    context.user_data["state"] = f"{kind}_number"
    await message.reply_text(
        f"{title}\n\n{body}",
        reply_markup=input_box(),
        parse_mode=ParseMode.HTML,
    )


async def ask_confirm(
    message: Message, context: ContextTypes.DEFAULT_TYPE, raw: str, mode: str
) -> None:
    try:
        target = utils.parse_target(raw)
    except utils.NumberError as exc:
        await message.reply_text(
            f"❌ <b>Bad number.</b>\n{html.escape(str(exc))}\n\n"
            "Example: <code>+91 9876543210</code>",
            reply_markup=input_box(),
            parse_mode=ParseMode.HTML,
        )
        context.user_data["state"] = f"{mode}_number"
        return

    context.user_data["pending"] = (target, mode)
    context.user_data["state"] = None

    label, waves = MODE_LABEL[mode]
    burst = cfg.burst if mode == "temp" else cfg.perm_burst
    window = cfg.ban_timeout if mode == "temp" else cfg.perm_timeout

    await message.reply_text(
        f"🎯 <b>TARGET LOCKED</b> — {label}\n\n"
        f"📱 Number: <code>{target.e164}</code>\n"
        f"🌍 Country code: <code>{target.cc}</code>\n"
        f"🔢 Local: <code>{target.local}</code>\n"
        f"🔨 Strikes: <b>{burst * waves}</b> ({waves} wave(s) × {burst})\n"
        f"⏱ Window: <b>{window:g}s</b>\n\n"
        "<b>Confirm?</b>",
        reply_markup=confirm_menu(),
        parse_mode=ParseMode.HTML,
    )


# --------------------------------------------------------------------------- runners

async def run_ban(query, context: ContextTypes.DEFAULT_TYPE, target: utils.Target, mode: str) -> None:
    total = int(round(cfg.ban_timeout if mode == "temp" else cfg.perm_timeout))
    label = MODE_LABEL[mode][0]

    message = await query.edit_message_text(
        f"{label}\n\n🔨 <b>{target.e164}</b>\n⏳ <b>{total}s</b> countdown started…",
        parse_mode=ParseMode.HTML,
    )

    if mode == "temp":
        task = asyncio.create_task(
            ban_engine.ban_number(
                target,
                mode="temp",
                burst=cfg.burst,
                waves=1,
                gap=0.0,
                timeout=cfg.ban_timeout,
            )
        )
    else:
        task = asyncio.create_task(
            ban_engine.ban_number(
                target,
                mode="perm",
                burst=cfg.perm_burst,
                waves=cfg.perm_waves,
                gap=1.0,
                timeout=cfg.perm_timeout,
            )
        )

    for left in range(total - 1, -1, -1):
        if task.done():
            break
        await asyncio.sleep(1)
        if task.done():
            break
        try:
            await message.edit_text(
                f"{label}\n\n🔨 <b>{target.e164}</b>\n"
                f"⏳ <b>{left}s</b> left · strikes in flight",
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
        mode=mode,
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


def report_text(report: ban_engine.BanReport) -> str:
    line = VERDICT_LINE.get(report.verdict, report.verdict)
    reasons = html.escape(report.top_reasons or "n/a")
    label = MODE_LABEL.get(report.mode, ("BAN", 1))[0]
    return (
        f"🥶 <b>COOLGUY BANNING TECH</b> — {label}\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"📱 Number: <code>{report.number}</code>\n"
        f"⏱ Time: <b>{report.elapsed:.1f}s</b>\n"
        f"🔨 Accepted: <b>{report.hits}</b> · refused: <b>{report.misses}</b>\n"
        f"📡 Before: {report.exists_before} → After: {report.exists_after}\n"
        f"🧾 WhatsApp: <code>{reasons}</code>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"{line}\n"
        f"{FOOTER}"
    )


async def run_check(message: Message, raw: str) -> None:
    try:
        target = utils.parse_target(raw)
    except utils.NumberError as exc:
        await message.reply_text(
            f"❌ {html.escape(str(exc))}", reply_markup=input_box(), parse_mode=ParseMode.HTML
        )
        return

    note = await message.reply_text(
        f"📡 <b>Checking {target.e164} …</b>", parse_mode=ParseMode.HTML
    )
    response = await ban_engine._exist_now(target)  # single live probe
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
        f"🧾 <code>{html.escape(detail)}</code>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"{FOOTER}",
        parse_mode=ParseMode.HTML,
    )


async def run_bancheck(message: Message, raw: str) -> None:
    try:
        target = utils.parse_target(raw)
    except utils.NumberError as exc:
        await message.reply_text(
            f"❌ {html.escape(str(exc))}", reply_markup=input_box(), parse_mode=ParseMode.HTML
        )
        return

    note = await message.reply_text(
        f"🛡️ <b>BAN TEST on {target.e164} …</b>", parse_mode=ParseMode.HTML
    )
    result = await ban_engine.inspect(target)

    await note.edit_text(
        "🛡️ <b>BAN CHECKER</b>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"📱 <code>{result.number}</code>\n"
        f"{result.verdict}\n"
        f"📊 Ban score: <b>{max(result.score, 0)}%</b> <code>{score_bar(result.score)}</code>\n"
        f"🧾 <code>{html.escape(result.detail)}</code>\n"
        "━━━━━━━━━━━━━━━━━━━━\n"
        f"{FOOTER}",
        parse_mode=ParseMode.HTML,
    )


async def send_log(message: Message) -> None:
    rows = storage.recent_bans(cfg.db_path, 10)
    total, done = storage.counts(cfg.db_path)
    if not rows:
        body = "No bans recorded yet."
    else:
        lines = []
        for row in rows:
            icon = "☠️" if row.get("mode") == "perm" else "🔨"
            lines.append(
                f"{icon} <code>{html.escape(str(row['number']))}</code> — "
                f"{html.escape(str(row['verdict']))} · "
                f"{float(row['elapsed'] or 0):.1f}s · "
                f"{str(row['created_at'])[:16]}"
            )
        body = "\n".join(lines)

    await message.reply_text(
        f"📋 <b>BAN LOG</b>\nTotal: <b>{total}</b> · executed: <b>{done}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n{body}\n\n{FOOTER}",
        reply_markup=main_menu(),
        parse_mode=ParseMode.HTML,
    )


# --------------------------------------------------------------------------- router

BUTTONS = {
    BTN_BAN: "ban",
    BTN_PERM: "perm",
    BTN_CHECK: "check",
    BTN_BANCHECK: "bancheck",
}


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    if message is None or not message.text:
        return

    text = message.text.strip()
    state = context.user_data.get("state")

    if text in BUTTONS:
        await send_prompt(message, context, BUTTONS[text])
        return
    if text == BTN_LOG:
        context.user_data["state"] = None
        await send_log(message)
        return
    if text == BTN_HELP:
        context.user_data["state"] = None
        await message.reply_text(
            HELP_TEXT, reply_markup=main_menu(), parse_mode=ParseMode.HTML
        )
        return

    if state == "ban_number":
        await ask_confirm(message, context, text, "temp")
    elif state == "perm_number":
        await ask_confirm(message, context, text, "perm")
    elif state == "check_number":
        context.user_data["state"] = None
        await run_check(message, text)
    elif state == "bancheck_number":
        context.user_data["state"] = None
        await run_bancheck(message, text)
    else:
        await message.reply_text(
            MENU_TEXT, reply_markup=main_menu(), parse_mode=ParseMode.HTML
        )


async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None:
        return
    data = query.data or ""

    if data == "go":
        pending = context.user_data.get("pending")
        if not pending:
            await query.answer("Nothing pending — tap a button first.", show_alert=True)
            return
        target, mode = pending
        context.user_data["pending"] = None
        await query.answer("Hammering…")
        await run_ban(query, context, target, mode)
    elif data == "no":
        context.user_data["pending"] = None
        context.user_data["state"] = None
        await query.answer("Cancelled")
        await query.edit_message_text(
            f"❌ <b>Cancelled.</b>\n\n{FOOTER}", parse_mode=ParseMode.HTML
        )
    else:
        await query.answer()


# --------------------------------------------------------------------------- commands

async def ban_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    args = context.args or []
    if not args:
        await send_prompt(update.message, context, "ban")
        return
    await ask_confirm(update.message, context, " ".join(args), "temp")


async def pban_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    args = context.args or []
    if not args:
        await send_prompt(update.message, context, "perm")
        return
    await ask_confirm(update.message, context, " ".join(args), "perm")


async def check_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    args = context.args or []
    if not args:
        await send_prompt(update.message, context, "check")
        return
    await run_check(update.message, " ".join(args))


async def bancheck_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    args = context.args or []
    if not args:
        await send_prompt(update.message, context, "bancheck")
        return
    await run_bancheck(update.message, " ".join(args))


async def log_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message:
        await send_log(update.message)
