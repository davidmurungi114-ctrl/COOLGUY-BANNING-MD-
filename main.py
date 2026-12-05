import asyncio
asyncio.set_event_loop(asyncio.new_event_loop())

import os, random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters

JOKES = [
    "Why did the chicken cross the road? To get to the other side 😂",
    "Why do programmers prefer dark mode? Because light attracts bugs 🐛",
    "What do you call a fish without eyes? A fsh 😹",
    "Why did Uganda's wifi go to school? To get a better connection 📶",
]

def get_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("😂 Joke - /joke", callback_data="joke")],
        [InlineKeyboardButton("🕒 Time - /time", callback_data="time")],
        [InlineKeyboardButton("❓ Help - /help", callback_data="help")],
        [InlineKeyboardButton("🏠 Menu - /menu", callback_data="menu")],
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Yo bro! I'm your CoolGuy Good Bot 🔥\n\nMy commands:\n/start - show menu\n/joke - random joke\n/time - Uganda time\n/help - help\n/menu - show menu\n\nPick one below:",
        reply_markup=get_keyboard()
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "My commands:\n/start - show menu\n/joke - random joke\n/time - Uganda time\n/menu - show menu",
        reply_markup=get_keyboard()
    )

async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)

async def joke(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(random.choice(JOKES), reply_markup=get_keyboard())

async def time_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    from datetime import datetime, timezone, timedelta
    now = datetime.now(timezone(timedelta(hours=3))).strftime("%H:%M - %d %b %Y")
    await update.message.reply_text(f"Uganda time now is: {now} 🇺🇬", reply_markup=get_keyboard())

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "joke":
        await query.message.reply_text(random.choice(JOKES), reply_markup=get_keyboard())
    elif query.data == "time":
        from datetime import datetime, timezone, timedelta
        now = datetime.now(timezone(timedelta(hours=3))).strftime("%H:%M - %d %b %Y")
        await query.message.reply_text(f"Uganda time now is: {now} 🇺🇬", reply_markup=get_keyboard())
    elif query.data == "help":
        await query.message.reply_text("My commands:\n/start - menu\n/joke - joke\n/time - time\n/menu - menu", reply_markup=get_keyboard())
    elif query.data == "menu":
        await query.message.reply_text("Yo bro! Pick one below:", reply_markup=get_keyboard())

async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"I got your message: {update.message.text}\nType /menu to see the menu!", reply_markup=get_keyboard())

def main():
    token = os.getenv("BOT_TOKEN")
    app = ApplicationBuilder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("menu", menu))
    app.add_handler(CommandHandler("joke", joke))
    app.add_handler(CommandHandler("time", time_cmd))
    app.add_handler(CallbackQueryHandler(button))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, echo))
    print("Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
