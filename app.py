import os
import secrets

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import Update
from fastapi import FastAPI, HTTPException, Request
from pydantic import ValidationError

from bot import VERSION, dp
from catalog import CATEGORIES, TOTAL_BENEFITS

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/")
async def health():
    return {"status": "ok", "version": VERSION, "categories": len(CATEGORIES), "benefits": TOTAL_BENEFITS}


@app.post("/api/webhook")
async def telegram_webhook(request: Request):
    token = os.environ.get("BOT_TOKEN", "")
    secret = os.environ.get("WEBHOOK_SECRET", "")
    if not token or not secret:
        raise HTTPException(503, "Bot is not configured")
    supplied = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
    if not secrets.compare_digest(supplied, secret):
        raise HTTPException(403, "Forbidden")
    try:
        update = Update.model_validate(await request.json())
    except (ValidationError, ValueError):
        raise HTTPException(400, "Invalid update") from None
    async with Bot(
        token=token, default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    ) as bot:
        # Await the reply before returning: do not leave work in background tasks.
        await dp.feed_update(bot, update)
    return {"ok": True}
