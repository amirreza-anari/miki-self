"""Anonymous inbox bot + group management bot (own BotFather bots)."""
import asyncio

from telethon import Button, TelegramClient, events

from .config import DATA_DIR, load_settings
from .secrets_store import load_secrets


async def run_anon_bot():
    secrets = load_secrets() or {}
    token = secrets.get("anon_bot_token")
    if not token:
        return
    owner = secrets["owner_id"]
    bot = TelegramClient(str(DATA_DIR / "anon_session"),
                         secrets["api_id"], secrets["api_hash"])
    await bot.start(bot_token=token)
    pending = {}

    @bot.on(events.NewMessage(incoming=True))
    async def incoming(event):
        if event.sender_id == owner:
            if event.is_reply:
                original = await event.get_reply_message()
                target = pending.get(original.id)
                if target:
                    await bot.send_message(target, event.raw_text)
                    await event.respond("✅ جواب فرستاده شد.")
            return
        sent = await bot.send_message(
            owner, f"📩 پیام ناشناس:\n{event.raw_text or '[رسانه]'}",
            buttons=[Button.inline("↩️ پاسخ (ریپلای کن)", data=b"reply")])
        pending[sent.id] = event.sender_id
        await event.respond("پیامت رسید و ناشناس موند.")

    print("ربات ناشناس روشنه.")
    await bot.run_until_disconnected()


async def run_group_bot():
    secrets = load_secrets() or {}
    token = secrets.get("group_bot_token")
    if not token:
        return
    bot = TelegramClient(str(DATA_DIR / "group_session"),
                         secrets["api_id"], secrets["api_hash"])
    await bot.start(bot_token=token)
    warnings = {}

    @bot.on(events.ChatAction)
    async def welcome(event):
        if event.user_joined or event.user_added:
            user = await event.get_user()
            await event.respond(
                f"خوش اومدی {user.first_name}! قوانین گروه رو رعایت کن.")

    @bot.on(events.NewMessage(incoming=True))
    async def guard(event):
        if not event.is_group:
            return
        from . import features
        text = event.raw_text or ""
        settings = load_settings()
        if features.contains_profanity(
                text, settings.get("profanity_words") or None):
            await event.delete()
            key = (event.chat_id, event.sender_id)
            warnings[key] = warnings.get(key, 0) + 1
            if warnings[key] >= 3:
                await bot.kick_participant(event.chat_id, event.sender_id)
            else:
                await event.respond(
                    f"اخطار {warnings[key]} از ۳: فحش ممنوعه.")
        elif "t.me/" in text or "http" in text:
            await event.delete()
            await event.respond("ارسال لینک توی این گروه ممنوعه.")

    print("ربات مدیریت گروه روشنه.")
    await bot.run_until_disconnected()
