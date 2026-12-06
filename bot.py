
import os
import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request, HTTPException
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
WEBHOOK_SECRET = os.environ["WEBHOOK_SECRET"]
RENDER_URL = os.environ["RENDER_EXTERNAL_URL"]

MODEL = "gemini-3.5-flash-lite"

telegram_app = Application.builder().token(BOT_TOKEN).build()

keyboard = ReplyKeyboardMarkup(
    [
        ["🤖 AI Assistant", "🌐 অনুবাদ"],
        ["ℹ️ সাহায্য"],
    ],
    resize_keyboard=True,
)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "স্বাগতম! আমি DS BOLY AI BOT।\n"
        "আমাকে যেকোনো প্রশ্ন করুন।",
        reply_markup=keyboard,
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "আমাকে বাংলায় বা ইংরেজিতে প্রশ্ন করুন।\n"
        "অনুবাদের জন্য লেখার আগে 'অনুবাদ:' লিখুন।"
    )

async def ask_gemini(prompt: str) -> str:
    url = (
        "https://generativelanguage.googleapis.com/v1beta/"
        f"models/{MODEL}:generateContent"
    )

    headers = {
        "x-goog-api-key": GEMINI_API_KEY,
        "Content-Type": "application/json",
    }

    payload = {
        "contents": [
            {
                "parts": [{"text": prompt}]
            }
        ]
    }

    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            url, headers=headers, json=payload
        )
        response.raise_for_status()
        data = response.json()

    return data["candidates"][0]["content"]["parts"][0]["text"]

async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not update.message or not update.message.text:
        return

    message = update.message.text.strip()

    if message == "ℹ️ সাহায্য":
        await help_command(update, context)
        return

    if message == "🤖 AI Assistant":
        await update.message.reply_text(
            "আপনার প্রশ্নটি লিখে পাঠান।"
        )
        return

    if message == "🌐 অনুবাদ":
        await update.message.reply_text(
            "যে লেখাটি অনুবাদ করতে চান সেটি পাঠান।"
        )
        return

    prompt = (
        "তুমি DS BOLY AI BOT, একজন সহায়ক AI সহকারী। "
        "ব্যবহারকারীর ভাষা অনুযায়ী উত্তর দাও। "
        "বাংলা প্রশ্নের উত্তর বাংলায় দাও।\n\n"
        + message
    )

    try:
        await update.message.chat.send_action("typing")
        answer = await ask_gemini(prompt)

        if len(answer) > 4000:
            answer = answer[:4000]

        await update.message.reply_text(answer)

    except httpx.HTTPStatusError as error:
        logger.error("Gemini API error: %s", error)
        await update.message.reply_text(
            "AI সার্ভারে সমস্যা হয়েছে। পরে আবার চেষ্টা করুন।"
        )

    except Exception:
        logger.exception("Message handling failed")
        await update.message.reply_text(
            "দুঃখিত, একটি সমস্যা হয়েছে। আবার চেষ্টা করুন।"
        )

telegram_app.add_handler(CommandHandler("start", start))
telegram_app.add_handler(CommandHandler("help", help_command))
telegram_app.add_handler(
    MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    await telegram_app.initialize()
    await telegram_app.start()

    await telegram_app.bot.set_webhook(
        url=f"{RENDER_URL}/{WEBHOOK_SECRET}",
        secret_token=WEBHOOK_SECRET,
    )

    yield

    await telegram_app.bot.delete_webhook()
    await telegram_app.stop()
    await telegram_app.shutdown()

app = FastAPI(lifespan=lifespan)

@app.get("/")
async def home():
    return {"status": "DS BOLY AI BOT is running"}

@app.post("/{secret}")
async def telegram_webhook(secret: str, request: Request):
    if secret != WEBHOOK_SECRET:
        raise HTTPException(status_code=403)

    header_secret = request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token"
    )

    if header_secret != WEBHOOK_SECRET:
        raise HTTPException(status_code=403)

    data = await request.json()
    update = Update.de_json(data, telegram_app.bot)
    await telegram_app.process_update(update)

    return {"ok": True}
    
import os
import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request, HTTPException
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
WEBHOOK_SECRET = os.environ["WEBHOOK_SECRET"]
RENDER_URL = os.environ["RENDER_EXTERNAL_URL"].rstrip("/")

MODEL = "gemini-3.5-flash-lite"

keyboard = ReplyKeyboardMarkup(
    [
        ["🤖 AI Assistant", "🌐 অনুবাদ"],
        ["ℹ️ সাহায্য"],
    ],
    resize_keyboard=True,
)

telegram_app = Application.builder().token(BOT_TOKEN).build()


async def ask_ai(prompt: str) -> str:
    url = (
        "https://generativelanguage.googleapis.com/v1beta/"
        f"models/{MODEL}:generateContent"
    )

    headers = {
        "x-goog-api-key": GEMINI_API_KEY,
        "Content-Type": "application/json",
    }

    payload = {
        "contents": [
            {"parts": [{"text": prompt}]}
        ]
    }

    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            url,
            headers=headers,
            json=payload,
        )
        response.raise_for_status()
        data = response.json()

    candidates = data.get("candidates", [])
    if not candidates:
        raise ValueError("Gemini returned no answer")

    parts = candidates[0].get("content", {}).get("parts", [])
    answer = "\n".join(
        part["text"] for part in parts if "text" in part
    )

    if not answer:
        raise ValueError("Empty AI response")

    return answer


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["translate_mode"] = False

    await update.message.reply_text(
        "স্বাগতম! আমি DS BOLY AI BOT।\n\n"
        "আপনি আমাকে যেকোনো প্রশ্ন করতে পারেন। "
        "আমি AI দিয়ে উত্তর দেওয়ার চেষ্টা করব।",
        reply_markup=keyboard,
    )


async def help_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    await update.message.reply_text(
        "ব্যবহার করার নিয়ম:\n\n"
        "🤖 AI Assistant: যেকোনো প্রশ্ন করুন।\n"
        "🌐 অনুবাদ: অনুবাদের ভাষা ও লেখা পাঠান।\n"
        "/start: বট শুরু করুন।\n"
        "/help: সাহায্য দেখুন।"
    )


async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not update.message or not update.message.text:
        return

    message = update.message.text.strip()

    if message == "ℹ️ সাহায্য":
        await help_command(update, context)
        return

    if message == "🤖 AI Assistant":
        context.user_data["translate_mode"] = False
        await update.message.reply_text(
            "আপনার প্রশ্নটি লিখে পাঠান।"
        )
        return

    if message == "🌐 অনুবাদ":
        context.user_data["translate_mode"] = True
        await update.message.reply_text(
            "কোন ভাষায় অনুবাদ চান তা লিখুন। "
            "যেমন: ইংরেজিতে অনুবাদ করুন।"
        )
        return

    if context.user_data.get("translate_mode"):
        prompt = (
            "Translate the following text according to the "
            "user's requested target language. "
            "Return only the translation.\n\n"
            + message
        )
        context.user_data["translate_mode"] = False

    elif message.lower().startswith("অনুবাদ:"):
        prompt = (
            "Translate this text into the language requested "
            "by the user. If no target language is specified, "
            "translate into Bengali.\n\n"
            + message.split(":", 1)[1].strip()
        )

    else:
        prompt = (
            "তুমি DS BOLY AI BOT, একজন সহায়ক AI সহকারী। "
            "ব্যবহারকারীর ভাষা অনুযায়ী সঠিক ও পরিষ্কার উত্তর দাও। "
            "কোনো তথ্য নিশ্চিত না হলে তা স্পষ্ট করে বলো।\n\n"
            + message
        )

    try:
        await update.message.chat.send_action("typing")
        answer = await ask_ai(prompt)

        for i in range(0, len(answer), 4000):
            await update.message.reply_text(answer[i:i + 4000])

    except httpx.HTTPStatusError as error:
        logger.error("Gemini API error: %s", error)
        await update.message.reply_text(
            "AI সার্ভারে সমস্যা হয়েছে। পরে আবার চেষ্টা করুন।"
        )

    except Exception:
        logger.exception("Message processing failed")
        await update.message.reply_text(
            "দুঃখিত, উত্তর দিতে সমস্যা হয়েছে। আবার চেষ্টা করুন।"
        )


telegram_app.add_handler(CommandHandler("start", start))
telegram_app.add_handler(CommandHandler("help", help_command))
telegram_app.add_handler(
    MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await telegram_app.initialize()
    await telegram_app.start()

    await telegram_app.bot.set_webhook(
        url=f"{RENDER_URL}/{WEBHOOK_SECRET}",
        secret_token=WEBHOOK_SECRET,
    )

    logger.info("Telegram webhook configured")

    yield

    await telegram_app.bot.delete_webhook()
    await telegram_app.stop()
    await telegram_app.shutdown()


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def home():
    return {"status": "DS BOLY AI BOT is running"}


@app.post("/{secret}")
async def telegram_webhook(secret: str, request: Request):
    if secret != WEBHOOK_SECRET:
        raise HTTPException(status_code=403)

    header_secret = request.headers.get(
        "X-Telegram-Bot-Api-Secret-Token"
    )

    if header_secret != WEBHOOK_SECRET:
        raise HTTPException(status_code=403)

    data = await request.json()
    update = Update.de_json(data, telegram_app.bot)
    await telegram_app.process_update(update)

    return {"ok": True}
    
