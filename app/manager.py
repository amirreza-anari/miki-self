"""Management bot: owner-only inline menu + QR login for the self.

The bot never asks for a phone number or login code. /login creates a
Telegram QR-login link; the owner approves it in their own Telegram app
(Settings -> Devices -> Link Desktop Device, or by opening the link).
"""
import asyncio
import os

from telethon import Button, TelegramClient, events

from .config import DATA_DIR, SESSION_FILE, load_settings, save_settings
from .secrets_store import load_secrets

TOGGLES = [
    ("enabled", "سلف"),
    ("always_online", "همیشه آنلاین"),
    ("clock_in_name", "ساعت نام"),
    ("clock_in_bio", "ساعت بیو"),
    ("auto_seen", "سین خودکار"),
    ("auto_seen_pv", "سین پی‌وی"),
    ("auto_seen_group", "سین گروه"),
    ("auto_seen_channel", "سین کانال"),
    ("offline_reply_enabled", "پاسخ آفلاین"),
    ("manual_reply_enabled", "جواب دستی"),
    ("tag_reply_enabled", "پاسخ به تگ"),
    ("save_deleted", "ذخیره پاک‌شده‌ها"),
    ("save_edited", "ذخیره ویرایش‌شده‌ها"),
    ("save_timed", "ذخیره زمان‌دارها"),
    ("anti_profanity", "ضد فحش"),
    ("bold_mode", "بولد خودکار"),
    ("quote_mode", "نقل‌قول خودکار"),
]


def menu_buttons(settings):
    rows = []
    for key, label in TOGGLES:
        state = "✅" if settings.get(key) else "⬜"
        rows.append([Button.inline(f"{state} {label}", data=f"toggle:{key}")])
    rows.append([Button.inline("🔐 لاگین سلف با QR", data="login")])
    return rows


async def run_manager():
    secrets = load_secrets()
    if not secrets:
        print("ربات مدیریت: هنوز از پنل وب راه‌اندازی نشده.")
        return
    owner_id = secrets["owner_id"]
    bot = TelegramClient(str(DATA_DIR / "manager_session"), secrets["api_id"],
                         secrets["api_hash"])
    await bot.start(bot_token=secrets["bot_token"])

    panel_url = os.environ.get("PANEL_URL", "").rstrip("/")
    if panel_url:
        try:
            from telethon.tl.functions.bots import SetBotMenuButtonRequest
            from telethon.tl.types import BotMenuButton
            owner_peer = await bot.get_input_entity(owner_id)
            await bot(SetBotMenuButtonRequest(
                user_id=owner_peer,
                button=BotMenuButton(text="Open",
                                     url=f"{panel_url}/app")))
            print("دکمه Open مینی‌اپ تنظیم شد.")
        except Exception as exc:
            print("تنظیم دکمه Open ناموفق:", exc)

    def is_owner(event):
        return event.sender_id == owner_id

    @bot.on(events.NewMessage(pattern=r"/(start|help|menu)"))
    async def start(event):
        print(f"manager: پیام از {event.sender_id} (مالک: {owner_id})")
        if not is_owner(event):
            await event.respond(
                "این ربات مدیریت شخصیه و فقط برای مالکش کار می‌کنه.")
            return
        panel_url = os.environ.get("PANEL_URL", "").rstrip("/")
        if panel_url:
            # Inline webview button: unlike the simple reply-keyboard
            # webview, this passes signed initData to the Mini App.
            from telethon.tl.types import (InlineButtonTypeWebView,
                                           KeyboardButtonRow,
                                           KeyboardInlineButton,
                                           ReplyInlineMarkup)
            markup = ReplyInlineMarkup(rows=[KeyboardButtonRow(buttons=[
                KeyboardInlineButton(
                    "📱 پنل مدیریت",
                    InlineButtonTypeWebView(f"{panel_url}/app"))])])
            from telethon.tl.types import ReplyKeyboardHide
            await event.respond("کیبورد قدیمی حذف شد.",
                                buttons=ReplyKeyboardHide())
            await event.respond("🤖 پنل مدیریت سلف", buttons=markup)
        await event.respond("🤖 پنل مدیریت سلف",
                            buttons=menu_buttons(load_settings()))

    @bot.on(events.CallbackQuery)
    async def callback(event):
        if not is_owner(event):
            await event.answer("دسترسی نداری.", alert=True)
            return
        data = event.data.decode()
        settings = load_settings()
        if data.startswith("toggle:"):
            key = data.split(":", 1)[1]
            if key in dict(TOGGLES):
                settings[key] = not settings.get(key)
                save_settings(settings)
            await event.edit("🤖 پنل مدیریت سلف",
                             buttons=menu_buttons(settings))
        elif data == "login":
            await qr_login(event, secrets)

    @bot.on(events.NewMessage(pattern="/login"))
    async def login_cmd(event):
        if is_owner(event):
            await qr_login(event, secrets)

    @bot.on(events.NewMessage(incoming=True))
    async def any_message(event):
        if is_owner(event) and not (event.raw_text or "").startswith("/"):
            await event.respond(
                "🤖 پنل مدیریت سلف — /start برای منو، /login برای لاگین QR",
                buttons=menu_buttons(load_settings()))

    print("ربات مدیریت روشنه.")
    await bot.run_until_disconnected()


async def qr_login(event, secrets):
    """Start QR login for the user account; owner approves in Telegram."""
    client = TelegramClient(str(SESSION_FILE), secrets["api_id"],
                            secrets["api_hash"])
    await client.connect()
    if await client.is_user_authorized():
        me = await client.get_me()
        await event.respond(f"✅ سلف از قبل لاگین است: {me.first_name}")
        await client.disconnect()
        return
    qr = await client.qr_login()
    # Send the QR as an image: the tg:// link alone cannot be scanned.
    import io
    import segno
    buf = io.BytesIO()
    segno.make(qr.url, error="m").save(buf, kind="png", scale=8, border=2)
    buf.seek(0)
    buf.name = "miki-self-login.png"
    await event.respond(
        "برای لاگین سلف، این QR رو با تلگرام گوشیت اسکن کن: "
        "تنظیمات ← دستگاه‌ها ← اتصال دستگاه.\n"
        "اگه با همون گوشی داری این پیام رو می‌بینی، این لینک رو باز کن:\n"
        f"{qr.url}\n\nاین کد چند دقیقه اعتبار داره و فقط برای اکانت خودته.",
        file=buf)
    try:
        await qr.wait(timeout=180)
        me = await client.get_me()
        await event.respond(f"✅ لاگین انجام شد: {me.first_name}. سلف آماده‌ست.")
    except asyncio.TimeoutError:
        await event.respond("⏰ لینک لاگین منقضی شد؛ دوباره /login رو بزن.")
    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(run_manager())
