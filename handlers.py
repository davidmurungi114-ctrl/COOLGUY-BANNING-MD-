"""COOLGUY REPORT DESK — owner-only Telegram UI (complete file)."""
from __future__ import annotations

import datetime as dt
import re

from telegram import (
    ForceReply,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    Update,
)
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

import config
import storage

cfg = config.get()

BTN_ADD = "➕ ADD NUMBER"
BTN_LIST = "📋 CAMPAIGNS"
BTN_REPORT = "✅ LOG A REPORT"
BTN_STATS = "📊 STATS"

FOOTER = "<i>⚡ Powered by COOLGUY TECH WRLD</i>"
BANNER = (
    "╔══════════════════════════╗\n"
    "  🥶 <b>COOLGUY REPORT DESK</b>\n"
    "╚══════════════════════════╝"
)

MENU_TEXT = (
    f"{BANNER}\n\n"
    "Private desk · owner only\n\n"
    "➕ <b>ADD NUMBER</b> — start a campaign\n"
    "📋 <b>CAMPAIGNS</b> — progress per number\n"
    "✅ <b>LOG A REPORT</b> — record a filed report\n"
    "📊 <b>STATS</b> — totals\n\n"
    f"Target per number: <b>{cfg.target_reports}</b> reports\n"
    f"{FOOTER}"
)


# ------------------------------------------------------------------ helpers

def keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [
            [KeyboardButton(BTN_ADD), KeyboardButton(BTN_REPORT)],
            [KeyboardButton(BTN_LIST), KeyboardButton(BTN_STATS)],
        ],
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder="Pick an action 👇",
    )


def box(hint: str) -> ForceReply:
    return ForceReply(force_reply=True, selective=True, input_field_placeholder=hint)


def bar(done: int, total: int) -> str:
    total = max(total, 1)
    filled = min(10, round(done / total * 10))
    return "█" * filled + "░" * (10 - filled)


def clean_number(raw: str) -> str:
    digits = re.sub(r"\D+", "", raw or "")
    if len(digits) < 8 or len(digits) > 15:
        raise ValueError("Need 8–15 digits including the country code.")
    return "+" + digits


def days_ago(ts) -> str:
    if not ts:
        return "never"
    return dt.datetime.fromtimestamp(float(ts)).strftime("%d %b %H:%M")


def is_owner(update: Update) -> bool:
    user = update.effective_user
    return user is not None and user.id == cfg.owner_id


# ------------------------------------------------------------------ entry

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_owner(update):
        if update.message:
            await update.message.reply_text("⛔ This desk belongs to its owner.")
        return
    context.user_data.clear()
    await update.message.reply_text(
        MENU_TEXT, reply_markup=keyboard(), parse_mode=ParseMode.HTML
    )


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.message
    if message is None or not message.text:
        return
    if not is_owner(update):
        await message.reply_text("⛔ Owner only.")
        return

    text = message.text.strip()
    state = context.user_data.get("state")

    if text == BTN_ADD:
        context.user_data["state"] = "number"
        await message.reply_text(
            "➕ <b>NEW CAMPAIGN</b>\n\nSend the number with country code.",
            reply_markup=box("+256 781 539 746"),
            parse_mode=ParseMode.HTML,
        )
        return

    if text == BTN_REPORT:
        await show_report_picker(message)
        return

    if text == BTN_LIST:
        context.user_data["state"] = None
        await show_campaigns(message)
        return

    if text == BTN_STATS:
        context.user_data["state"] = None
        await show_stats(message)
        return

    if text == "➕ ADD NUMBER" and state:
        pass

    if state == "number":
        try:
            number = clean_number(text)
        except ValueError as exc:
            await message.reply_text(
                f"❌ {exc}", reply_markup=box("+256 781 539 746")
            )
            return
        context.user_data["draft"] = number
        context.user_data["state"] = "reason"
        await message.reply_text(
            f"📱 <code>{number}</code>\n\n"
            "Now send the reason — one line, it goes into your report text.",
            reply_markup=box("scam, threats, spam…"),
            parse_mode=ParseMode.HTML,
        )
        return

    if state == "reason":
        number = context.user_data.get("draft")
        if not number:
            context.user_data["state"] = None
            await message.reply_text("Start again with ➕ ADD NUMBER.", reply_markup=keyboard())
            return
        storage.save_target(cfg.db_path, number, text[:300])
        context.user_data["state"] = None
        context.user_data["draft"] = None
        await message.reply_text(
            f"✅ <b>CAMPAIGN OPEN</b>\n\n"
            f"📱 <code>{number}</code>\n"
            f"📝 {text[:300]}\n\n"
            f"Target: <b>{cfg.target_reports}</b> reports.\n"
            "File them from different WhatsApp accounts, on different days.",
            reply_markup=keyboard(),
            parse_mode=ParseMode.HTML,
        )
        return

    await message.reply_text(
        MENU_TEXT, reply_markup=keyboard(), parse_mode=ParseMode.HTML
    )


# ------------------------------------------------------------------ views

async def show_campaigns(message) -> None:
    rows = storage.list_targets(cfg.db_path)
    if not rows:
        await message.reply_text(
            "📋 No campaigns yet. Tap ➕ ADD NUMBER.", reply_markup=keyboard()
        )
        return

    lines = []
    for row in rows:
        n = int(row["n"] or 0)
        lines.append(
            f"<b>{row['number']}</b>\n"
            f"  {bar(n, cfg.target_reports)} {n}/{cfg.target_reports}\n"
            f"  🕒 last: {days_ago(row['last'])} · 📝 {row['reason'][:60] or '—'}"
        )
    await message.reply_text(
        "📋 <b>CAMPAIGNS</b>\n━━━━━━━━━━━━━━━━━━━━\n" + "\n\n".join(lines) + f"\n\n{FOOTER}",
        reply_markup=keyboard(),
        parse_mode=ParseMode.HTML,
    )


async def show_report_picker(message) -> None:
    rows = storage.list_targets(cfg.db_path)
    if not rows:
        await message.reply_text("Nothing to log. Add a number first.", reply_markup=keyboard())
        return

    buttons = [
        [
            InlineKeyboardButton(
                f"{row['number']} ({row['n']}/{cfg.target_reports})",
                callback_data=f"log:{row['id']}",
            )
        ]
        for row in rows[:12]
    ]
    await message.reply_text(
        "✅ <b>Which number did you just report?</b>",
        reply_markup=InlineKeyboardMarkup(buttons),
        parse_mode=ParseMode.HTML,
    )


async def show_stats(message) -> None:
    targets, reports = storage.totals(cfg.db_path)
    await message.reply_text(
        "📊 <b>STATS</b>\n━━━━━━━━━━━━━━━━━━━━\n"
        f"🎯 Campaigns: <b>{targets}</b>\n"
        f"✅ Reports filed: <b>{reports}</b>\n\n"
        f"{FOOTER}",
        reply_markup=keyboard(),
        parse_mode=ParseMode.HTML,
    )


async def show_campaigns_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_owner(update):
        await update.message.reply_text("⛔ Owner only.")
        return
    await show_campaigns(update.message)


async def show_stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_owner(update):
        await update.message.reply_text("⛔ Owner only.")
        return
    await show_stats(update.message)


# ------------------------------------------------------------------ callback

async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None:
        return
    if query.from_user.id != cfg.owner_id:
        await query.answer("Owner only.", show_alert=True)
        return

    data = query.data or ""
    if not data.startswith("log:"):
        await query.answer()
        return

    try:
        target_id = int(data.split(":", 1)[1])
    except ValueError:
        await query.answer("Bad button.", show_alert=True)
        return

    target = storage.get_target(cfg.db_path, target_id)
    if target is None:
        await query.answer("That campaign is gone.", show_alert=True)
        return

    count = storage.add_report(cfg.db_path, target_id)
    dates = storage.report_dates(cfg.db_path, target_id)
    remaining = max(0, cfg.target_reports - count)

    await query.answer("Logged ✅")
    await query.edit_message_text(
        "✅ <b>REPORT LOGGED</b>\n━━━━━━━━━━━━━━━━━━━━\n"
        f"📱 <code>{target['number']}</code>\n"
        f"{bar(count, cfg.target_reports)} <b>{count}/{cfg.target_reports}</b>\n"
        f"🕒 Last: {days_ago(dates[0] if dates else None)}\n"
        + (
            "🏁 Target reached — keep going from a new account.\n"
            if remaining == 0
            else f"➡️ {remaining} more to hit target.\n"
        )
        + f"\n{FOOTER}",
        parse_mode=ParseMode.HTML,
    )
