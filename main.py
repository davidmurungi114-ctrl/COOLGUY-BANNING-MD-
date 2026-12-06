"""COOLGUY REPORT DESK — owner-only Telegram bot."""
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
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s", level=logging.INFO
)
log = logging.getLogger("coolguy")


async def _post_init(app: Application) -> None:
    await app.bot.set_my_commands(
        [
            BotCommand("start", "Open the desk"),
            BotCommand("campaigns", "List campaigns"),
            BotCommand("stats", "Totals"),
        ]
    )
    me = await app.bot.get_me()
    log.info("COOLGUY REPORT DESK online as @%s", me.username)


def main() -> None:
    cfg = config.get()
    storage.init(cfg.db_path)

    app = (
        Application.builder()
        .token(cfg.token)
        .concurrent_updates(True)
        .post_init(_post_init)
        .build()
    )

    app.add_handler(CommandHandler("start", handlers.start))
    app.add_handler(CommandHandler("campaigns", handlers.show_campaigns_cmd))
    app.add_handler(CommandHandler("stats", handlers.show_stats_cmd))
    app.add_handler(CallbackQueryHandler(handlers.on_button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.on_text))

    log.info("Polling…")
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)


if __name__ == "__main__":
    main()
