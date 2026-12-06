"""Register the deployed URL without putting the bot token in browser history."""
import asyncio
import getpass
import os
from urllib.parse import urlparse

from aiogram import Bot


async def main():
    base = input("Vercel URL (https://your-project.vercel.app): ").strip().rstrip("/")
    parsed = urlparse(base)
    if parsed.scheme != "https" or not parsed.netloc or parsed.path not in ("", "/"):
        raise SystemExit("Enter the HTTPS root URL of your deployment.")
    token = os.environ.get("BOT_TOKEN") or getpass.getpass("BOT_TOKEN: ")
    secret = os.environ.get("WEBHOOK_SECRET") or getpass.getpass("WEBHOOK_SECRET: ")
    if not secret or len(secret) > 256 or any(
        c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"
        for c in secret
    ):
        raise SystemExit("WEBHOOK_SECRET must be 1-256 letters, digits, _ or -.")
    try:
        async with Bot(token=token) as bot:
            await bot.set_webhook(
                base + "/api/webhook",
                secret_token=secret,
                allowed_updates=["message", "callback_query"],
            )
            info = await bot.get_webhook_info()
            print("Webhook URL:", info.url)
            print("Pending updates:", info.pending_update_count)
    except Exception as exc:
        # Avoid printing exception URLs containing the bot token.
        raise SystemExit(f"Telegram request failed ({type(exc).__name__}). Check token/network.") from None


if __name__ == "__main__":
    asyncio.run(main())
