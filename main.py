"""COOLGUY BANNING TECH — Telegram entrypoint (long polling, no webhook)."""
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
            BotCommand("start", "Open the console / log in"),
            BotCommand("menu", "Main menu"),
            BotCommand("ban", "Ban a number: /ban 919876543210"),
            BotCommand("check", "Look up a number"),
            BotCommand("id", "Show your Telegram ID"),
            BotCommand("logout", "Lock the console"),
        ]
    )
    me = await app.bot.get_me()
    log.info("COOLGUY BANNING TECH online as @%s", me.username)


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
    app.add_handler(CommandHandler("ban", handlers.ban_cmd))
    app.add_handler(CommandHandler("check", handlers.check_cmd))
    app.add_handler(CommandHandler("id", handlers.whoami))
    app.add_handler(CommandHandler("logout", handlers.logout))
    app.add_handler(CallbackQueryHandler(handlers.on_button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.on_text))

    log.info("Starting polling…")
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)


if __name__ == "__main__":
    main()
