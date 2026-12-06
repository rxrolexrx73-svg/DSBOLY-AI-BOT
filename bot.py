
import os
import httpx
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
BASE_URL = os.getenv("RENDER_EXTERNAL_URL")

MODEL = "gemini-3.5-flash-lite"

keyboard = [
    ["🤖 AI Assistant", "🖼️ ছবি এডিট"],
    ["🎬 ভিডিও এডিট", "🎙️ ভয়েস ও অডিও"],
    ["🌐 অনুবাদ", "ℹ️ সাহায্য"]
]

telegram_app = (
    Application.builder()
    .token(TOKEN)
    .updater(None)
    .build()
)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["history"] = []
    context.user_data["translate_mode"] = False

    await update.message.reply_text(
        "স্বাগতম ᴰˢ⸙B〄LY AI BOT-এ!\n\n"
        "আমি Gemini AI Assistant.\n"
        "আপনার প্রশ্ন লিখুন, আমি উত্তর দেওয়ার চেষ্টা করব।",
        reply_markup=ReplyKeyboardMarkup(
            keyboard, resize_keyboard=True
        )
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "আমাকে যেকোনো সাধারণ প্রশ্ন করতে পারেন।\n"
        "অনুবাদের জন্য অনুবাদ বাটন চাপুন।"
    )

async def ask_gemini(prompt, context):
    history = context.user_data.get("history", [])

    contents = history[-10:] + [
        {
            "role": "user",
            "parts": [{"text": prompt}]
        }
    ]

    url = (
        f"https://generativelanguage.googleapis.com/"
        f"v1beta/models/{MODEL}:generateContent"
    )

    payload = {
        "contents": contents,
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 1024
        }
    }

    headers = {
        "x-goog-api-key": GEMINI_API_KEY,
        "Content-Type": "application/json"
    }

    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            url, headers=headers, json=payload
        )

    if response.status_code != 200:
        if response.status_code == 429:
            return "AI ব্যবহারের সীমা শেষ হয়েছে। কিছুক্ষণ পরে চেষ্টা করুন।"
        if response.status_code in (400, 403):
            return "Gemini API-তে সমস্যা হয়েছে। API Key ও অনুমতি পরীক্ষা করতে হবে।"
        return f"AI সার্ভারে সমস্যা হয়েছে। Error: {response.status_code}"

    data = response.json()

    try:
        answer = data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError):
        return "দুঃখিত, AI থেকে উত্তর পাওয়া যায়নি। আবার চেষ্টা করুন।"

    history.append({"role": "user", "parts": [{"text": prompt}]})
    history.append({"role": "model", "parts": [{"text": answer}]})
    context.user_data["history"] = history[-10:]

    return answer

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()

    if text == "🤖 AI Assistant":
        context.user_data["translate_mode"] = False
        await update.message.reply_text("আপনার প্রশ্ন লিখুন।")
        return

    if text == "🌐 অনুবাদ":
        context.user_data["translate_mode"] = True
        await update.message.reply_text(
            "যে লেখা অনুবাদ করতে চান, সেটি পাঠান।"
        )
        return

    if text in ("🖼️ ছবি এডিট", "🎬 ভিডিও এডিট", "🎙️ ভয়েস ও অডিও"):
        await update.message.reply_text(
            "এই মিডিয়া ফিচারটি এখনো তৈরি হয়নি।"
        )
        return

    if text == "ℹ️ সাহায্য":
        await help_command(update, context)
        return

    if context.user_data.get("translate_mode"):
        prompt = (
            "Translate the following text. "
            "Detect its language and translate into Bengali "
            "if it is not Bengali; otherwise translate into English:\n\n"
            + text
        )
        context.user_data["translate_mode"] = False
    else:
        prompt = text

    await update.message.reply_text("উত্তর তৈরি হচ্ছে...")

    try:
        answer = await ask_gemini(prompt, context)
        await update.message.reply_text(answer)
    except Exception:
        await update.message.reply_text(
            "দুঃখিত, এখন AI-এর সঙ্গে সংযোগ করা যাচ্ছে না। পরে চেষ্টা করুন।"
        )

@asynccontextmanager
async def lifespan(app: FastAPI):
    if not TOKEN or not GEMINI_API_KEY or not WEBHOOK_SECRET or not BASE_URL:
        raise RuntimeError("প্রয়োজনীয় Environment Variables পাওয়া যায়নি।")

    await telegram_app.initialize()
    await telegram_app.start()

    await telegram_app.bot.set_webhook(
        url=f"{BASE_URL.rstrip('/')}/{WEBHOOK_SECRET}",
        secret_token=WEBHOOK_SECRET
    )

    print("DSBOLY AI BOT started successfully.")

    yield

    await telegram_app.bot.delete_webhook()
    await telegram_app.stop()
    await telegram_app.shutdown()

app = FastAPI(lifespan=lifespan)

@app.get("/")
async def home():
    return {"status": "DSBOLY AI BOT is running"}

@app.post("/{secret}")
async def webhook(secret: str, request: Request):
    if secret != WEBHOOK_SECRET:
        raise HTTPException(status_code=403, detail="Forbidden")

    received_secret = request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token"
    )

    if received_secret != WEBHOOK_SECRET:
        raise HTTPException(status_code=403, detail="Forbidden")

    data = await request.json()
    update = Update.de_json(data, telegram_app.bot)
    await telegram_app.process_update(update)

    return {"ok": True}
    
