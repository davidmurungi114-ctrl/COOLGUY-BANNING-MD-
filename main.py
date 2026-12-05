"""COOLGUY BANNING TECH — Telegram entrypoint. Public bot, no password."""
from __future__ import annotations

import logging

from telegram import BotCommand, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    MessageHandler,
    filters,
)

import config
import handlers
import storage

logging.basicConfig(
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    level=logging.INFO,
)
logging.getLogger("httpx").setLevel(logging.WARNING)
log = logging.getLogger("coolguy")


async def _post_init(app: Application) -> None:
    await app.bot.set_my_commands(
        [
            BotCommand("start", "Open the console"),
            BotCommand("menu", "Buttons + input boxes"),
            BotCommand("ban", "Temp ban: /ban 919876543210"),
            BotCommand("pban", "Permanent ban: /pban 919876543210"),
            BotCommand("check", "Lookup: /check 919876543210"),
            BotCommand("bancheck", "Ban test: /bancheck 919876543210"),
            BotCommand("log", "Last bans"),
        ]
    )
    me = await app.bot.get_me()
    log.info("COOLGUY BANNING TECH online as @%s — Powered by COOLGUY TECH WRLD", me.username)


def main() -> None:
    cfg = config.get()
    storage.init_db(cfg.db_path)

    app = (
        Application.builder()
        .token(cfg.token)
        .concurrent_updates(True)
        .post_init(_post_init)
        .build()
    )

    app.add_handler(CommandHandler("start", handlers.start))
    app.add_handler(CommandHandler("menu", handlers.menu_cmd))
    app.add_handler(CommandHandler("help", handlers.help_cmd))
    app.add_handler(CommandHandler("ban", handlers.ban_cmd))
    app.add_handler(CommandHandler("pban", handlers.pban_cmd))
    app.add_handler(CommandHandler("check", handlers.check_cmd))
    app.add_handler(CommandHandler("bancheck", handlers.bancheck_cmd))
    app.add_handler(CommandHandler("log", handlers.log_cmd))
    app.add_handler(CallbackQueryHandler(handlers.on_button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.on_text))

    log.info("Starting polling…")
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)


if __name__ == "__main__":
    main()
