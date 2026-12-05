import os, random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters

JOKES = [
    "Why did the chicken cross the road? To get to the other side 😂",
    "Why do programmers prefer dark mode? Because light attracts bugs 🐛",
    "What do you call a fish without eyes? A fsh 😹",
    "Why did Uganda's wifi go to school? To get a better connection 📶",
]

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("😂 Joke", callback_data="joke")],
        [InlineKeyboardButton("🕒 Time", callback_data="time")],
        [InlineKeyboardButton("❓ Help", callback_data="help")],
    ]
    await update.message.reply_text(
        "Yo bro! I'm your CoolGuy Good Bot 🔥\nPick one below:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("/start - show menu\n/joke - random joke\n/time - Uganda time\n/menu - show menu")

async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)

async def joke(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(random.choice(JOKES))

async def time_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    from datetime import datetime, timezone, timedelta
    now = datetime.now(timezone(timedelta(hours=3))).strftime("%H:%M - %d %b %Y")
    await update.message.reply_text(f"Uganda time now is: {now} 🇺🇬")

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if query.data == "joke":
        await query.message.reply_text(random.choice(JOKES))
    elif query.data == "time":
        await time_cmd(update, context)
    elif query.data == "help":
        await query.message.reply_text("/start - menu\n/joke - joke\n/time - time")

async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"I got your message: {update.message.text}\nType /menu to see the menu!")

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
