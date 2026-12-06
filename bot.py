
import os
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

keyboard = [
    ["🤖 AI Assistant", "🖼️ ছবি এডিট"],
    ["🎬 ভিডিও এডিট", "🎙️ ভয়েস ও অডিও"],
    ["🌐 অনুবাদ", "ℹ️ সাহায্য"]
]

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "স্বাগতম ᴰˢ⸙B〄LY AI BOT-এ!\n\n"
        "আমি তোমার All-in-One AI Assistant.\n"
        "নিচের মেনু থেকে একটি ফিচার বেছে নাও।",
        reply_markup=ReplyKeyboardMarkup(
            keyboard,
            resize_keyboard=True
        )
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "সাহায্যের জন্য মেসেজ পাঠাও।\n"
        "AI Assistant, ছবি ও ভিডিও ফিচার "
        "ধাপে ধাপে যুক্ত করা হবে।"
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text == "🤖 AI Assistant":
        reply = "AI Assistant শিগগিরই যুক্ত করা হবে।"
    elif text == "🖼️ ছবি এডিট":
        reply = "ছবি পাঠানোর সুবিধা শিগগিরই যুক্ত করা হবে।"
    elif text == "🎬 ভিডিও এডিট":
        reply = "ভিডিও এডিটিং সুবিধা শিগগিরই যুক্ত করা হবে।"
    elif text == "🎙️ ভয়েস ও অডিও":
        reply = "ভয়েস ও অডিও সুবিধা শিগগিরই যুক্ত করা হবে।"
    elif text == "🌐 অনুবাদ":
        reply = "অনুবাদ সুবিধা শিগগিরই যুক্ত করা হবে।"
    elif text == "ℹ️ সাহায্য":
        reply = "সহায়তার জন্য /help লিখুন।"
    else:
        reply = "তোমার মেসেজ পেয়েছি। AI সুবিধা যুক্ত করার কাজ চলছে।"

    await update.message.reply_text(reply)

def main():
    if not TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN সেট করা নেই!")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )

    print("DSBOLY AI BOT is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
  
