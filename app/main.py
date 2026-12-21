"""Phase 1 self: commands/menu, always-online, clock, auto-seen,
quick reply/forward, offline auto-reply, scheduled tasks, kill switch.

Login is done by the account owner in this terminal (phone + code typed
here, never in chat). The session file stays on this computer only.
"""
import asyncio
import sys
from datetime import datetime, timezone

from telethon import TelegramClient, events
from telethon.tl.functions.account import UpdateProfileRequest, UpdateStatusRequest

from . import core
from .config import SESSION_FILE, load_env, load_settings, save_settings

settings = load_settings()
last_offline_reply = {}  # chat_id -> datetime


def persist():
    save_settings(settings)


async def reply(event, text):
    await event.edit(text)


async def handle_command(client, event, name, args):
    if name in ("menu", "help"):
        await reply(event, core.MENU_TEXT)
    elif name == "status":
        s = settings
        await reply(event, (
            "وضعیت سلف:\n"
            f"فعال: {'بله' if s['enabled'] else 'نه'}\n"
            f"همیشه آنلاین: {'روشن' if s['always_online'] else 'خاموش'}\n"
            f"ساعت نام: {'روشن' if s['clock_in_name'] else 'خاموش'} | "
            f"ساعت بیو: {'روشن' if s['clock_in_bio'] else 'خاموش'}\n"
            f"سین خودکار: {'روشن' if s['auto_seen'] else 'خاموش'}\n"
            f"پاسخ آفلاین: {'روشن' if s['offline_reply_enabled'] else 'خاموش'}\n"
            f"پاسخ‌های سریع: {len(s['quick_replies'])} | "
            f"تسک‌ها: {len(s['scheduled_tasks'])}"
        ))
    elif name == "on":
        settings["enabled"] = True
        persist()
        await reply(event, "✅ سلف روشن شد.")
    elif name == "off":
        settings["enabled"] = False
        persist()
        await reply(event, "⏸ سلف خاموش شد. برای روشن کردن: .روشن")
    elif name == "online":
        value = core.parse_on_off(args)
        if value is None:
            await reply(event, "استفاده: .آنلاین روشن یا .آنلاین خاموش")
            return
        settings["always_online"] = value
        persist()
        await reply(event, f"همیشه آنلاین {'روشن' if value else 'خاموش'} شد.")
    elif name == "clock":
        where = args.strip()
        if where == "نام":
            settings["clock_in_name"] = True
        elif where == "بیو":
            settings["clock_in_bio"] = True
        elif where == "خاموش":
            settings["clock_in_name"] = settings["clock_in_bio"] = False
            await restore_profile(client)
        else:
            await reply(event, "استفاده: .ساعت نام | .ساعت بیو | .ساعت خاموش")
            return
        persist()
        await reply(event, "⏰ تنظیم ساعت اعمال شد.")
    elif name == "seen":
        value = core.parse_on_off(args)
        if value is None:
            await reply(event, "استفاده: .سین روشن یا .سین خاموش")
            return
        settings["auto_seen"] = value
        persist()
        await reply(event, f"سین خودکار {'روشن' if value else 'خاموش'} شد.")
    elif name == "offline":
        if args.startswith("متن "):
            settings["offline_reply_text"] = args[4:].strip()
            persist()
            await reply(event, "متن پاسخ آفلاین ثبت شد.")
            return
        value = core.parse_on_off(args)
        if value is None:
            await reply(event, "استفاده: .آفلاین روشن/خاموش یا .آفلاین متن <متن>")
            return
        settings["offline_reply_enabled"] = value
        persist()
        await reply(event, f"پاسخ آفلاین {'روشن' if value else 'خاموش'} شد.")
    elif name == "quick":
        # .پاسخ ثبت <کلید> = <متن>   |   .پاسخ حذف <کلید>   |   .پاسخ لیست
        if args.startswith("ثبت ") and "=" in args:
            key, _, text = args[4:].partition("=")
            settings["quick_replies"][key.strip()] = text.strip()
            persist()
            await reply(event, f"پاسخ سریع «{key.strip()}» ثبت شد.")
        elif args.startswith("حذف "):
            settings["quick_replies"].pop(args[4:].strip(), None)
            persist()
            await reply(event, "حذف شد.")
        else:
            keys = "، ".join(settings["quick_replies"]) or "—"
            await reply(event, f"پاسخ‌های سریع: {keys}")
    elif name == "qforward":
        if args.startswith("ثبت ") and "=" in args:
            key, _, chat = args[4:].partition("=")
            settings["quick_forwards"][key.strip()] = [chat.strip()]
            persist()
            await reply(event, f"فوروارد سریع «{key.strip()}» ثبت شد.")
        else:
            keys = "، ".join(settings["quick_forwards"]) or "—"
            await reply(event, f"فورواردهای سریع: {keys}")
    elif name == "task":
        # .تسک ثبت <دقیقه از الان> <چت> <متن>
        parts = args.split(" ", 3)
        if len(parts) == 4 and parts[0] == "ثبت" and parts[1].isdigit():
            from datetime import timedelta
            when = datetime.now(timezone.utc) + timedelta(minutes=int(parts[1]))
            settings["scheduled_tasks"].append({
                "id": int(when.timestamp()),
                "text": parts[3],
                "chat": parts[2],
                "at_iso": when.isoformat(),
                "every_min": None,
            })
            persist()
            await reply(event, f"تسک ثبت شد؛ {parts[1]} دقیقه دیگه به {parts[2]} ارسال می‌شه.")
        else:
            await reply(event, "استفاده: .تسک ثبت <دقیقه> <چت> <متن>")
    elif name == "prefix":
        new = args.strip()[:2]
        if new:
            settings["prefix"] = new
            persist()
            await reply(event, f"پیشوند دستورها شد: {new}")
        else:
            await reply(event, "استفاده: .پیشوند <حرف>")


async def capture_base_profile(client):
    if settings.get("base_first_name") is None:
        me = await client.get_me()
        settings["base_first_name"] = me.first_name
        settings["base_last_name"] = me.last_name
        full = await client.get_entity(me.id)
        settings["base_bio"] = getattr(full, "about", None)
        persist()


async def restore_profile(client):
    if settings.get("base_first_name") is not None:
        await client(UpdateProfileRequest(
            first_name=settings["base_first_name"],
            last_name=settings["base_last_name"] or "",
            about=settings["base_bio"] or "",
        ))


async def presence_loop(client):
    while True:
        try:
            if settings["enabled"] and settings["always_online"]:
                await client(UpdateStatusRequest(offline=False))
            if settings["enabled"] and (settings["clock_in_name"] or settings["clock_in_bio"]):
                await capture_base_profile(client)
                first, last = settings["base_first_name"], settings["base_last_name"]
                bio = settings["base_bio"]
                if settings["clock_in_name"]:
                    first, last = core.name_with_clock(first, last)
                if settings["clock_in_bio"]:
                    bio = core.bio_with_clock(bio)
                await client(UpdateProfileRequest(
                    first_name=first, last_name=last or "", about=bio or ""))
        except Exception as exc:  # keep the loop alive, log locally only
            print(f"[presence] {exc}", file=sys.stderr)
        await asyncio.sleep(60)


async def scheduler_loop(client):
    while True:
        try:
            if settings["enabled"]:
                remaining = []
                for task in settings["scheduled_tasks"]:
                    if task in core.due_tasks(settings):
                        await client.send_message(task["chat"], task["text"])
                        nxt = core.advance_task(task)
                        if nxt:
                            remaining.append(nxt)
                    else:
                        remaining.append(task)
                if len(remaining) != len(settings["scheduled_tasks"]):
                    settings["scheduled_tasks"] = remaining
                    persist()
        except Exception as exc:
            print(f"[scheduler] {exc}", file=sys.stderr)
        await asyncio.sleep(30)


async def main():
    env = load_env()
    api_id, api_hash = env.get("TG_API_ID"), env.get("TG_API_HASH")
    if not api_id or not api_hash:
        from .secrets_store import load_secrets
        secrets = load_secrets() or {}
        api_id, api_hash = secrets.get("api_id"), secrets.get("api_hash")
    if not api_id or not api_hash:
        print("api_id/api_hash نیست. اول راه‌اندازی رو از پنل وب یا "
              "quick_setup.py انجام بده.")
        return 1
    client = TelegramClient(str(SESSION_FILE), int(api_id), api_hash)

    @client.on(events.NewMessage(outgoing=True))
    async def outgoing(event):
        text = event.raw_text or ""
        parsed = core.parse_command(text, settings["prefix"], settings["aliases"])
        if parsed:
            name, args = parsed
            if settings["enabled"] or name == "on":
                await handle_command(client, event, name, args)
            return
        if not settings["enabled"]:
            return
        expanded = core.expand_quick_reply(text, settings["quick_replies"])
        if expanded:
            await event.edit(expanded)
            return
        targets = settings["quick_forwards"].get(text.strip())
        if targets and event.is_reply:
            original = await event.get_reply_message()
            for target in targets:
                await client.forward_messages(target, original)
            await event.delete()

    @client.on(events.NewMessage(incoming=True))
    async def incoming(event):
        if not settings["enabled"] or event.is_channel:
            return
        if settings["auto_seen"]:
            await client.send_read_acknowledge(event.chat_id, event.message)
        if event.is_private and core.should_offline_reply(
                settings, last_offline_reply.get(event.chat_id)):
            await event.reply(settings["offline_reply_text"])
            last_offline_reply[event.chat_id] = datetime.now(timezone.utc)

    await client.start(phone=env.get("TG_PHONE") or None)
    me = await client.get_me()
    print(f"سلف روشنه برای {me.first_name} (@{me.username}). منو: {settings['prefix']}منو")
    asyncio.create_task(presence_loop(client))
    asyncio.create_task(scheduler_loop(client))
    await client.run_until_disconnected()
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
