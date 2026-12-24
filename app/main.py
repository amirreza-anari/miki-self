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

from . import core, features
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
    elif name == "ping":
        await reply(event, "🏓 پونگ! سلف زنده‌ست.")
    elif name == "alive":
        await reply(event, "✅ Miki Self فعاله.")
    elif name == "id":
        target = await event.get_reply_message()
        uid = target.sender_id if target else event.sender_id
        await reply(event, f"آیدی: {uid}\nآیدی چت: {event.chat_id}")
    elif name in ("whois", "chatinfo"):
        target = await event.get_reply_message()
        ent = await client.get_entity(
            target.sender_id if target else event.chat_id)
        await reply(event, f"نام: {getattr(ent,'first_name','') or getattr(ent,'title','')}"
                           f"\nیوزرنیم: @{getattr(ent,'username',None) or '—'}"
                           f"\nآیدی: {ent.id}")
    elif name == "calc":
        try:
            await reply(event, f"🧮 {args} = {features.calc(args)}")
        except Exception:
            await reply(event, "عبارت معتبر نیست. مثال: .calc 2+3*4")
    elif name == "time":
        await reply(event, f"🕐 تهران: {core.clock_text()}")
    elif name == "calendar":
        now = core.tehran_now()
        await reply(event, f"📅 {now.strftime('%Y-%m-%d')} — ساعت {core.clock_text()} تهران")
    elif name == "encrypt":
        await reply(event, features.encrypt(args))
    elif name == "decrypt":
        try:
            await reply(event, features.decrypt(args.strip()))
        except Exception:
            await reply(event, "رمزگشایی ناموفق بود.")
    elif name == "qr":
        import io, segno
        buf = io.BytesIO()
        segno.make(args or "Miki Self", error="m").save(
            buf, kind="png", scale=8, border=2)
        buf.seek(0); buf.name = "qr.png"
        await client.send_file(event.chat_id, buf, caption="QR")
        await event.delete()
    elif name in ("dice", "dart", "basketball", "football", "bowling", "slot"):
        emoji = {"dice": "🎲", "dart": "🎯", "basketball": "🏀",
                 "football": "⚽", "bowling": "🎳", "slot": "🎰"}[name]
        await client.send_message(event.chat_id, emoji)
        await event.delete()
    elif name == "flip":
        import random
        await reply(event, "🪙 شیر" if random.random() < .5 else "🪙 خط")
    elif name == "rand":
        import random
        hi = int(args) if args.isdigit() else 100
        await reply(event, f"🎲 {random.randint(1, hi)}")
    elif name == "joke":
        import random
        await reply(event, random.choice([
            "چرا کامپیوتر سرما خورد؟ چون پنجره‌هاش باز بود!",
            "به یارو می‌گن با جمله‌ی «من رفتم» جمله بساز، می‌گه: من رفتم!",
            "چرا ماهی‌ها حرف نمی‌زنن؟ چون دهنشون پر آبه!"]))
    elif name == "fal":
        import random
        await reply(event, "🔮 " + random.choice([
            "صبر کن، گشایش نزدیکه.", "امروز روز خوبیه برای شروع.",
            "به دلت گوش کن، راه رو نشونت می‌ده."]))
    elif name == "setname":
        first, _, last = args.partition(" ")
        await client(UpdateProfileRequest(first_name=first, last_name=last))
        settings["base_first_name"], settings["base_last_name"] = first, last
        persist()
        await reply(event, "نام عوض شد.")
    elif name == "setbio":
        await client(UpdateProfileRequest(about=args[:70]))
        settings["base_bio"] = args[:70]
        persist()
        await reply(event, "بیو عوض شد.")
    elif name == "nameclock":
        settings["clock_in_name"] = not settings["clock_in_name"]
        persist()
        await reply(event, f"ساعت نام {'روشن' if settings['clock_in_name'] else 'خاموش'} شد.")
    elif name == "bioclock":
        settings["clock_in_bio"] = not settings["clock_in_bio"]
        persist()
        await reply(event, f"ساعت بیو {'روشن' if settings['clock_in_bio'] else 'خاموش'} شد.")
    elif name == "bold":
        settings["bold_mode"] = not settings["bold_mode"]
        persist()
        await reply(event, f"بولد خودکار {'روشن' if settings['bold_mode'] else 'خاموش'} شد.")
    elif name == "quote":
        settings["quote_mode"] = not settings["quote_mode"]
        persist()
        await reply(event, f"نقل‌قول خودکار {'روشن' if settings['quote_mode'] else 'خاموش'} شد.")
    elif name in ("setfriend", "setenemy", "setbuddy", "unrel"):
        target = await event.get_reply_message()
        uid = target.sender_id if target else None
        if not uid:
            await reply(event, "روی پیام اون شخص ریپلای کن و دستور رو بزن.")
            return
        for key in ("friends", "enemies", "buddies"):
            if uid in settings[key]:
                settings[key].remove(uid)
        mapping = {"setfriend": "friends", "setenemy": "enemies",
                   "setbuddy": "buddies"}
        if name in mapping:
            settings[mapping[name]].append(uid)
        persist()
        await reply(event, "ثبت شد.")
    elif name in ("mute", "unmute", "ban", "unban", "block", "unblock"):
        target = await event.get_reply_message()
        uid = target.sender_id if target else None
        if not uid:
            await reply(event, "روی پیام اون شخص ریپلای کن.")
            return
        from telethon.tl.functions.channels import EditBannedRequest
        from telethon.tl.types import ChatBannedRights
        if name == "mute":
            await client(EditBannedRequest(event.chat_id, uid,
                ChatBannedRights(until_date=None, send_messages=True)))
        elif name == "unmute":
            await client(EditBannedRequest(event.chat_id, uid,
                ChatBannedRights(until_date=None)))
        elif name == "ban":
            await client.kick_participant(event.chat_id, uid)
        elif name == "unban":
            await client(EditBannedRequest(event.chat_id, uid,
                ChatBannedRights(until_date=None)))
        elif name == "block":
            from telethon.tl.functions.contacts import BlockRequest
            await client(BlockRequest(uid))
        elif name == "unblock":
            from telethon.tl.functions.contacts import UnblockRequest
            await client(UnblockRequest(uid))
        await reply(event, "انجام شد.")
    elif name == "tagadmins":
        admins = await client.get_participants(
            event.chat_id, filter=__import__("telethon").tl.types.ChannelParticipantsAdmins)
        from telethon.tl.types import MessageEntityMentionName
        text, entities, offset = "ادمین‌ها: ", [], len("ادمین‌ها: ")
        for a in admins:
            if a.bot:
                continue
            label = a.first_name or "ادمین"
            entities.append(MessageEntityMentionName(
                offset=offset, length=len(label),
                user_id=a.id))
            text += label + " "
            offset += len(label) + 1
        await client.send_message(event.chat_id, text,
                                  formatting_entities=entities)
        await event.delete()
    elif name == "save":
        target = await event.get_reply_message()
        if target:
            await client.forward_messages("me", target)
            await reply(event, "ذخیره شد توی پیام‌های ذخیره‌شده.")
    elif name == "dl" and args.startswith("http"):
        await download_link(client, event, args.strip())
    elif name == "dl":
        target = await event.get_reply_message()
        if target and target.media:
            path = await client.download_media(target)
            await client.send_file("me", path, caption="دانلود شده")
            await reply(event, "دانلود و توی پیام‌های ذخیره‌شده فرستاده شد.")
        else:
            await reply(event, "روی یک پیام رسانه‌ای ریپلای کن.")
    elif name == "lottery":
        import random
        parts = await client.get_participants(event.chat_id, limit=200)
        humans = [x for x in parts if not x.bot]
        winner = random.choice(humans) if humans else None
        await reply(event, f"🎉 برنده: {winner.first_name}" if winner else "شرکت‌کننده‌ای نیست.")
    elif name == "like":
        target = await event.get_reply_message()
        if target:
            from telethon.tl.functions.messages import SendReactionRequest
            from telethon.tl.types import ReactionEmoji
            await client(SendReactionRequest(
                peer=event.chat_id, msg_id=target.id,
                reaction=[ReactionEmoji("❤️")]))
            await event.delete()
    elif name == "antiprofanity":
        value = core.parse_on_off(args)
        if value is not None:
            settings["anti_profanity"] = value
            persist()
        await reply(event, f"ضد فحش {'روشن' if settings['anti_profanity'] else 'خاموش'}ه.")
    elif name == "lock":
        kind = args.strip()
        if kind in ("sticker", "gif", "voice", "music", "video_note",
                    "video", "photo", "link"):
            settings["locks"][kind] = not settings["locks"].get(kind)
            persist()
            await reply(event, f"قفل {kind} {'روشن' if settings['locks'][kind] else 'خاموش'} شد.")
        else:
            await reply(event, "قفل‌ها: sticker gif voice music video_note video photo link")
    elif name == "manualreply":
        if args.startswith("ثبت ") and "=" in args:
            key, _, text = args[4:].partition("=")
            settings["manual_replies"][key.strip()] = text.strip()
            settings["manual_reply_enabled"] = True
            persist()
            await reply(event, "جواب دستی ثبت شد.")
        else:
            await reply(event, "استفاده: .جواب ثبت <کلمه> = <متن>")
    elif name == "setaikey":
        if args.strip():
            settings["ai_keys"] = [args.strip()]
            settings["ai_enabled"] = True
            persist()
            await reply(event, "کلید هوش مصنوعی ثبت شد.")
        else:
            await reply(event, "استفاده: .setaikey <کلید>")
    elif name == "ai":
        await ai_answer(client, event, args)
    elif name in ("weather", "wiki", "translate", "price"):
        await web_tool(client, event, name, args)
    elif name == "cleanup":
        await cleanup(client, event, args)
    elif name == "backup":
        import json
        await client.send_message("me", "بکاپ تنظیمات Miki Self:\n"
            + json.dumps(settings, ensure_ascii=False)[:3500])
        await reply(event, "بکاپ توی پیام‌های ذخیره‌شده فرستاده شد.")
    elif name in ("setpfp", "delpfp", "getpfp"):
        from telethon.tl.functions.photos import (DeletePhotosRequest,
                                                  UploadProfilePhotoRequest)
        if name == "delpfp":
            photos = await client.get_profile_photos("me")
            if photos:
                await client(DeletePhotosRequest(photos[:1]))
            await reply(event, "عکس پروفایل حذف شد.")
        elif name == "getpfp":
            target = await event.get_reply_message()
            uid = target.sender_id if target else "me"
            path = await client.download_profile_photo(uid)
            if path:
                await client.send_file(event.chat_id, path)
                await event.delete()
        else:
            target = await event.get_reply_message()
            if target and target.photo:
                path = await client.download_media(target)
                await client(UploadProfilePhotoRequest(
                    file=await client.upload_file(path)))
                await reply(event, "عکس پروفایل عوض شد.")
            else:
                await reply(event, "روی یک عکس ریپلای کن.")
    elif name in ("sticker", "tophoto", "photopdf", "filter", "watermark",
                  "round", "square", "convert"):
        await media_convert(client, event, name, args)
    elif name == "music" and args:
        await download_link(client, event, f"ytsearch1:{args}", audio=True)
    elif name == "github":
        await github_tool(client, event, args)
    elif name in ("tron", "wallet", "walletcheck"):
        await tron_tool(client, event, args)
    elif name == "rps":
        import random
        await reply(event, random.choice(["✊ سنگ", "✋ کاغذ", "✌️ قیچی"]))
    elif name == "dooz":
        import random
        board = settings.get("dooz_board") or [None] * 9
        if args.strip().isdigit() and 1 <= int(args.strip()) <= 9:
            i = int(args.strip()) - 1
            if not board[i]:
                board[i] = "X"
                free = [j for j, c in enumerate(board) if not c]
                if free and not features.dooz_winner(board):
                    board[random.choice(free)] = "O"
        else:
            board = [None] * 9
        settings["dooz_board"] = board
        persist()
        winner = features.dooz_winner(board)
        suffix = ("\nبرنده: " + winner) if winner else "\nخانه‌ی بعدی: .dooz <۱-۹>"
        await reply(event, features.dooz_board_text(board) + suffix)
    elif name == "kalame":
        import random
        word = random.choice(["کتاب", "مدرسه", "تلگرام", "دوستی", "سفر"])
        await reply(event, f"🔤 با آخرین حرف «{word}» یک کلمه بگو.")
    elif name == "hokm":
        import random
        await reply(event, "🃏 حکم: " + random.choice(
            ["دل ❤️", "خشت ♦️", "گشنیز ♣️", "پیک ♠️"]))
    elif name == "story":
        settings["save_stories"] = not settings.get("save_stories")
        persist()
        await reply(event, "ذخیره استوری مخاطبین: " +
                    ("روشن" if settings["save_stories"] else "خاموش"))
    elif name == "footer":
        settings["channel_footer"] = args
        settings["auto_footer"] = bool(args)
        persist()
        await reply(event, "فوتر کانال ثبت شد." if args else "فوتر خاموش شد.")
    elif name == "font":
        style = args.strip().split(" ")[0] if args else "bold"
        text = args[len(style):].strip()
        await reply(event, features.fancy(text or "Miki Self", style))
    elif name == "swrite":
        await reply(event, features.fancy(args, "bold"))
    elif name == "copy":
        target = await event.get_reply_message()
        settings["clipboard"] = target.raw_text if target else args
        persist()
        await reply(event, "کپی شد.")
    elif name == "paste":
        await reply(event, settings.get("clipboard") or "چیزی کپی نشده.")
    elif name == "rhyme":
        await reply(event, f"قافیه‌های «{args}»: " + "، ".join(
            args + x for x in ("ی", "ها", "م", "ت")))
    elif name == "occasions":
        await reply(event, "📅 مناسبت‌ها:\n" + "\n".join(features.OCCASIONS))
    elif name == "news":
        await web_tool(client, event, "wiki", "اخبار ایران")
    elif name == "number":
        target = await event.get_reply_message()
        ent = await client.get_entity(target.sender_id if target else "me")
        await reply(event, f"شماره: {getattr(ent, 'phone', None) or 'مخفی است'}")
    elif name == "tts":
        await reply(event, "گفتار در نسخه‌ی بعدی با صدای فارسی اضافه می‌شه.")
    elif name in ("voicechat", "voiceplay"):
        from telethon.tl.functions.phone import CreateGroupCallRequest
        await client(CreateGroupCallRequest(peer=event.chat_id, random_id=12345))
        await reply(event, "ویسکال شروع شد.")
    elif name == "gateway":
        await reply(event, "درگاه پرداخت فقط با حساب رسمی خودت فعال می‌شه؛ "
                           "لینک پرداختت رو توی تنظیمات بذار.")
    elif name == "logo":
        await reply(event, "لوگوساز فعلاً کنار گذاشته شده.")
    elif name == "shop":
        await reply(event, "فروشگاه اشتراک برای Miki Self موضوعیت نداره؛ "
                           "متن‌باز و رایگانه.")
    elif name in ("stars", "premium"):
        await reply(event, "قیمت استارز و پرمیوم رو از داخل خود تلگرام ببین.")
    elif name == "seenall":
        n = 0
        async for dialog in client.iter_dialogs():
            if dialog.unread_count:
                await client.send_read_acknowledge(dialog.entity)
                n += 1
        await reply(event, f"✅ {n} چت سین شد.")
    elif name == "autoseen":
        settings["auto_seen"] = not settings.get("auto_seen")
        persist(); await reply(event, "سین خودکار: " + ("روشن" if settings["auto_seen"] else "خاموش"))
    elif name == "onlinecmd":
        settings["always_online"] = not settings.get("always_online")
        persist(); await reply(event, "همیشه آنلاین: " + ("روشن" if settings["always_online"] else "خاموش"))
    elif name == "offlinecmd":
        if args: settings["offline_reply_text"] = args
        settings["offline_reply_enabled"] = True; persist()
        await reply(event, "پاسخ آفلاین روشن شد.")
    elif name == "spell":
        settings["spell_fix"] = not settings.get("spell_fix")
        persist(); await reply(event, "تصحیح خودکار: " + ("روشن" if settings["spell_fix"] else "خاموش"))
    elif name == "clone":
        await reply(event, "کپی پروفایل دیگران انجام نمی‌شه؛ از .setname/.setbio/.setpfp برای پروفایل خودت استفاده کن.")
    elif name == "fakecmd":
        await reply(event, "لوکیشن/اطلاعات فیک ساخته نمی‌شه.")
    elif name in ("spamcmd", "stopspam"):
        await reply(event, "اسپم انجام نمی‌شه؛ برای یادآوری از تسک زمان‌بندی استفاده کن.")
    elif name == "restore":
        target = await event.get_reply_message()
        if target and target.raw_text:
            import json
            try:
                data = json.loads(target.raw_text)
                settings.update(data); persist()
                await reply(event, "تنظیمات بازیابی شد.")
            except Exception:
                await reply(event, "متن بکاپ معتبر نیست.")
        else:
            await reply(event, "روی پیام بکاپ ریپلای کن.")
    elif name == "extract":
        n = 0
        async for msg in client.iter_messages(event.chat_id, limit=100):
            if msg.media:
                await client.forward_messages("me", msg); n += 1
        await reply(event, f"{n} رسانه به پیام‌های ذخیره‌شده رفت.")
    elif name == "savestory":
        settings["save_stories"] = not settings.get("save_stories")
        persist(); await reply(event, "ذخیره استوری: " + ("روشن" if settings["save_stories"] else "خاموش"))
    elif name == "mutelist":
        await reply(event, "لیست سکوت: " + (", ".join(map(str, settings.get("mute_list", []))) or "خالی"))
    elif name == "muteall":
        from telethon.tl.functions.channels import EditBannedRequest as EBR
        from telethon.tl.types import ChatBannedRights as CBR
        await client(EBR(event.chat_id, "me", CBR(until_date=None, send_messages=False)))
        from telethon.tl.functions.messages import EditChatDefaultBannedRightsRequest
        from telethon.tl.types import ChatBannedRights
        import datetime as _dt
        rights = ChatBannedRights(until_date=_dt.datetime.now(_dt.timezone.utc),
                                  send_messages=True)
        await client(EditChatDefaultBannedRightsRequest(
            peer=event.chat_id, banned_rights=rights))
        await reply(event, "سکوت همگانی فعال شد.")
    elif name == "report":
        await reply(event, "ریپورت از داخل خود تلگرام انجام می‌شه.")
    elif name == "groupbot":
        await reply(event, "توکن ربات مدیریت گروه رو توی پنل وارد کن تا فعال بشه.")
    elif name == "getcomments":
        await reply(event, "کامنت‌ها زیر پست کانال در گروه بحث دیده می‌شن.")
    elif name in ("addcc", "delcc", "listcc", "ccdelay"):
        await reply(event, "کامنت‌گذار فقط زیر پست‌های کانال خودت فعال می‌شه.")
    elif name == "reactioncmd":
        settings["friend_reaction"] = not settings.get("friend_reaction", True)
        settings["enemy_reaction"] = settings["friend_reaction"]
        persist(); await reply(event, "ری‌اکشن خودکار: " +
            ("روشن" if settings["friend_reaction"] else "خاموش"))
    elif name in ("voiceinvite", "stopvoice"):
        await reply(event, "دعوت ویسکال از داخل گروه انجام می‌شه.")
    elif name == "automention":
        await reply(event, "منشن خودکار فقط برای ادمین‌ها فعاله: .تگ")
    elif name == "quickfwd":
        await reply(event, "فوروارد سریع: روی پیام ریپلای کن و کلمه‌ی کلیدی رو بفرست.")
    elif name == "imagecmd":
        await reply(event, "روی عکس ریپلای کن: .استیکر .فیلتر .واترمارک")
    elif name == "gifcmd":
        await reply(event, "روی ویدیو ریپلای کن: .گرد .مربع .تبدیل")
    elif name == "addtext":
        target = await event.get_reply_message()
        if target:
            await reply(event, (target.raw_text or "") + "\n" + args)
    elif name == "gifsettings":
        settings["gif_autoplay"] = not settings.get("gif_autoplay", True)
        persist(); await reply(event, "پخش خودکار گیف: " +
            ("روشن" if settings["gif_autoplay"] else "خاموش"))
    elif name == "pack":
        await reply(event, "پک استیکر: روی استیکر ریپلای کن و .استیکر بزن.")
    elif name == "texttool":
        import io, zipfile
        buf = io.BytesIO()
        xml = ('<?xml version="1.0"?><w:document xmlns:w='
               '"http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
               f'<w:body><w:p><w:r><w:t>{args}</w:t></w:r></w:p>'
               '</w:body></w:document>')
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("[Content_Types].xml",
                '<?xml version="1.0"?><Types xmlns="http://schemas.'
                'openxmlformats.org/package/2006/content-types">'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/word/document.xml" ContentType='
                '"application/vnd.openxmlformats-officedocument.'
                'wordprocessingml.document.main+xml"/></Types>')
            z.writestr("word/document.xml", xml)
        buf.seek(0); buf.name = "miki.docx"
        await client.send_file(event.chat_id, buf)
        await event.delete()
    elif name == "qrscan":
        target = await event.get_reply_message()
        if target and target.photo:
            try:
                import cv2
                path = await client.download_media(target)
                data, _, _ = cv2.QRCodeDetector().detectAndDecode(
                    cv2.imread(path))
                await reply(event, data or "کدی پیدا نشد.")
            except ImportError:
                await reply(event, "موتور اسکن QR نصب نیست.")
        else:
            await reply(event, "روی عکس QR ریپلای کن.")
    elif name == "songof":
        target = await event.get_reply_message()
        if target and target.audio:
            await client.forward_messages("me", target)
            await reply(event, "آهنگ ذخیره شد.")
    elif name == "cover":
        target = await event.get_reply_message()
        if target and target.audio:
            path = await client.download_media(target, thumb=-1)
            if path:
                await client.send_file(event.chat_id, path)
                await event.delete()
            else:
                await reply(event, "کاوری نداره.")
        else:
            await reply(event, "روی آهنگ ریپلای کن.")
    elif name == "screen":
        from PIL import Image, ImageDraw
        target = await event.get_reply_message()
        text = (target.raw_text if target else args) or "Miki Self"
        im = Image.new("RGB", (800, 450), (17, 22, 29))
        ImageDraw.Draw(im).text((30, 200), text[:80], fill=(232, 237, 242))
        import io
        buf = io.BytesIO(); im.save(buf, "PNG"); buf.seek(0)
        buf.name = "screen.png"
        await client.send_file(event.chat_id, buf)
        await event.delete()
    elif name == "quality":
        target = await event.get_reply_message()
        if target and target.photo:
            from PIL import Image
            path = await client.download_media(target)
            im = Image.open(path).convert("RGB")
            im.thumbnail((800, 800))
            out = path + ".q.jpg"; im.save(out, quality=60)
            await client.send_file(event.chat_id, out)
            await event.delete()
        else:
            await reply(event, "روی عکس ریپلای کن.")
    elif name == "channelcmd":
        await reply(event, "فوتر کانال: .فوتر <متن>")
    elif name == "reports":
        from telethon.tl.functions.channels import CreateChannelRequest
        result = await client(CreateChannelRequest(
            title="گزارش‌های Miki Self", about="گزارش‌های سلف",
            megagroup=True, forum=True))
        await reply(event, "گروه گزارش‌ها ساخته شد.")
    elif name == "cleanupaccount":
        what = args.strip()
        mapping = {"کانال": "leave_channels", "گروه": "leave_groups",
                   "ربات": "clean_bots"}
        if what in mapping:
            settings["pending_cleanup"] = mapping[what]
            persist()
            await reply(event, "⚠️ این کار برگشت‌ناپذیره. برای انجام: .تایید")
        else:
            await reply(event, "پاکسازی اکانت: .پاکسازی اکانت کانال|گروه|ربات "
                               "بعد .تایید")
    elif name == "clip":
        await reply(event, settings.get("clipboard") or "کلیپ‌بورد خالیه.")
    elif name.startswith("anim_"):
        kind = name[5:]
        frames = features.animation_frames(args or "Miki Self", kind)
        for frame in frames[:12]:
            await event.edit(frame)
            await asyncio.sleep(0.35)
    elif name in ("tovoice", "tosong", "voicechange"):
        target = await event.get_reply_message()
        if not target or not target.media:
            await reply(event, "روی یک فایل صوتی ریپلای کن.")
        else:
            import subprocess
            path = await client.download_media(target)
            out = path + (".ogg" if name == "tovoice" else ".mp3")
            af = "asetrate=44100*1.25,aresample=44100" if name == "voicechange" else "anull"
            await asyncio.to_thread(subprocess.run,
                ["ffmpeg", "-y", "-i", path, "-af", af, out],
                capture_output=True)
            await client.send_file(event.chat_id, out,
                                   voice_note=(name == "tovoice"))
            await event.delete()
    elif name == "ocr":
        await reply(event, "OCR به موتور خارجی نیاز داره و هنوز فعال نیست؛ "
                           "متن عکس رو با .ai و کلید خودت بخون.")
    elif name in ("pdfphoto", "togif", "textgif"):
        if name == "textgif":
            from PIL import Image, ImageDraw
            frames = []
            for i in range(6):
                im = Image.new("RGB", (480, 270), (17, 22, 29))
                ImageDraw.Draw(im).text((20, 120), (args or "Miki Self")[:i+1],
                                        fill=(45, 212, 191))
                frames.append(im)
            import io
            buf = io.BytesIO()
            frames[0].save(buf, "GIF", save_all=True,
                           append_images=frames[1:], duration=250, loop=0)
            buf.seek(0); buf.name = "miki.gif"
            await client.send_file(event.chat_id, buf)
            await event.delete()
        else:
            await media_convert(client, event,
                                "tophoto" if name == "pdfphoto" else "convert", args)
    elif name in ("addchannel", "delchannel", "listchannels", "randomchannel"):
        chans = settings.setdefault("profile_channels", [])
        if name == "addchannel" and args:
            chans.append(args.strip())
        elif name == "delchannel" and args.strip() in chans:
            chans.remove(args.strip())
        elif name == "randomchannel":
            settings["random_profile_channel"] = not settings.get(
                "random_profile_channel")
        persist()
        await reply(event, "کانال‌های پروفایل: " + (", ".join(chans) or "—"))
    elif name == "whitelist":
        target = await event.get_reply_message()
        uid = target.sender_id if target else None
        if uid and uid not in settings["lock_whitelist"]:
            settings["lock_whitelist"].append(uid)
            settings["profanity_whitelist"].append(uid)
            persist()
        await reply(event, "به وایت‌لیست اضافه شد." if uid else
                    "روی پیام شخص ریپلای کن.")
    elif name in ("lockphoto", "lockpin", "locktitle"):
        from telethon.tl.functions.messages import EditChatDefaultBannedRightsRequest
        from telethon.tl.types import ChatBannedRights
        import datetime as _dt
        kw = {"lockphoto": "change_info", "lockpin": "pin_messages",
              "locktitle": "change_info"}[name]
        rights = ChatBannedRights(
            until_date=_dt.datetime.now(_dt.timezone.utc), **{kw: True})
        await client(EditChatDefaultBannedRightsRequest(
            peer=event.chat_id, banned_rights=rights))
        await reply(event, "قفل اعمال شد.")
    elif name == "unmuteall":
        from telethon.tl.functions.messages import EditChatDefaultBannedRightsRequest
        from telethon.tl.types import ChatBannedRights
        import datetime as _dt
        await client(EditChatDefaultBannedRightsRequest(
            peer=event.chat_id,
            banned_rights=ChatBannedRights(
                until_date=_dt.datetime.now(_dt.timezone.utc))))
        await reply(event, "سکوت همگانی برداشته شد.")
    elif name == "tagoptin":
        ids = settings.get("optin_mentions", [])
        await reply(event, "لیست منشن داوطلبانه: " +
                    (", ".join(map(str, ids)) or "خالیه؛ از پنل اضافه کن."))
    elif name == "delsent":
        hours = int(args) if args.strip().isdigit() else 24
        from datetime import timedelta
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        n = 0
        async for msg in client.iter_messages(event.chat_id, from_user="me",
                                              limit=500):
            if msg.date and msg.date.replace(tzinfo=timezone.utc) < cutoff:
                await msg.delete(); n += 1
        await client.send_message(event.chat_id,
                                  f"🧹 {n} پیام ارسالی قدیمی پاک شد.")
    elif name == "confirm":
        pending = settings.pop("pending_cleanup", None)
        persist()
        if pending == "leave_channels":
            n = 0
            async for d in client.iter_dialogs():
                if d.is_channel and not d.is_group:
                    await client.delete_dialog(d.entity); n += 1
            await reply(event, f"از {n} کانال خارج شدی.")
        elif pending == "leave_groups":
            n = 0
            async for d in client.iter_dialogs():
                if d.is_group:
                    await client.delete_dialog(d.entity); n += 1
            await reply(event, f"از {n} گروه خارج شدی.")
        elif pending == "clean_bots":
            n = 0
            async for d in client.iter_dialogs():
                if getattr(d.entity, "bot", False):
                    await client.delete_dialog(d.entity); n += 1
            await reply(event, f"{n} ربات پاک شد.")
        else:
            await reply(event, "چیزی برای تأیید نیست.")
    elif name in ("love", "shans", "fun", "movie"):
        import random
        if name == "love":
            await reply(event, f"❤️ درصد عشق: {random.randint(1,100)}٪")
        elif name == "shans":
            await reply(event, f"🍀 شانس امروزت: {random.randint(1,100)}٪")
        elif name == "movie":
            await reply(event, "🎬 پیشنهاد فیلم: " + random.choice(
                ["Interstellar", "The Shawshank Redemption", "Inception",
                 "جدایی نادر از سیمین", "فروشنده"]))
        else:
            await reply(event, random.choice(
                ["🎉", "😄 امروز روز توئه!", "🔥 ادامه بده!"]))
    elif name.startswith("tr_"):
        await web_tool(client, event, "translate", args, target=name[3:])
    elif name == "gitdl":
        url = args.strip()
        if "github.com" in url:
            await download_link(client, event, url)
        else:
            await reply(event, "استفاده: .گیت دانلود <لینک گیت‌هاب>")
    elif name in ("wallets", "addwallet", "delwallet"):
        wallets = settings.setdefault("wallets", [])
        if name == "addwallet" and args.strip():
            wallets.append(args.strip())
        elif name == "delwallet" and args.strip() in wallets:
            wallets.remove(args.strip())
        persist()
        await reply(event, "ولت‌ها:\n" + ("\n".join(wallets) or "—"))
    elif name == "lasterror":
        await reply(event, settings.get("last_error") or "خطایی ثبت نشده.")
    elif name == "channelschedule":
        parts = args.split(" ", 2)
        if len(parts) == 3 and parts[0].isdigit():
            from datetime import timedelta
            when = datetime.now(timezone.utc) + timedelta(minutes=int(parts[0]))
            settings["scheduled_tasks"].append({
                "id": int(when.timestamp()), "text": parts[2],
                "chat": parts[1], "at_iso": when.isoformat(),
                "every_min": None})
            persist()
            await reply(event, "پست کانال زمان‌بندی شد.")
        else:
            await reply(event, "استفاده: .زمانبندی کانال <دقیقه> <کانال> <متن>")
    elif name == "storypost":
        target = await event.get_reply_message()
        if target and target.media:
            from telethon.tl.functions.stories import SendStoryRequest
            from telethon.tl.types import InputPrivacyValueAllowAll
            media = await client.upload_file(
                await client.download_media(target))
            await client(SendStoryRequest(
                peer="me", media=media,
                privacy_rules=[InputPrivacyValueAllowAll()]))
            await reply(event, "استوری ثبت شد.")
        else:
            await reply(event, "روی عکس/ویدیو ریپلای کن.")
    elif name in ("presetsave", "preset"):
        presets = settings.setdefault("profile_presets", {})
        if name == "presetsave" and args.strip():
            presets[args.strip()] = {
                "first": settings.get("base_first_name"),
                "last": settings.get("base_last_name"),
                "bio": settings.get("base_bio")}
            persist()
            await reply(event, f"پروفایل «{args.strip()}» ذخیره شد.")
        elif args.strip() in presets:
            p = presets[args.strip()]
            await client(UpdateProfileRequest(
                first_name=p["first"] or "", last_name=p["last"] or "",
                about=p["bio"] or ""))
            await reply(event, "پروفایل اعمال شد.")
        else:
            await reply(event, "پروفایل‌ها: " + (", ".join(presets) or "—"))
    elif name == "aliasadd":
        if "=" in args:
            new, _, old = args.partition("=")
            settings.setdefault("aliases", {})[new.strip()] = \
                core.ALIASES.get(old.strip(), old.strip())
            persist()
            await reply(event, "نام مستعار ثبت شد.")
        else:
            await reply(event, "استفاده: .نام مستعار <جدید> = <دستور>")
    elif name == "torob":
        await reply(event, "سرچ ترب به سرویس خارجی نیاز داره و فعال نیست.")
    elif name == "prefix":
        new = args.strip()[:2]
        if new:
            settings["prefix"] = new
            persist()
            await reply(event, f"پیشوند دستورها شد: {new}")
        else:
            await reply(event, "استفاده: .پیشوند <حرف>")


async def ai_answer(client, event, prompt):
    keys = settings.get("ai_keys") or []
    if not keys:
        await reply(event, "اول کلید هوش مصنوعی رو ثبت کن: .setaikey <کلید>")
        return
    import json, urllib.request
    model = settings.get("ai_model", "gemini-2.0-flash")
    url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
           f"{model}:generateContent?key={keys[0]}")
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
    req = urllib.request.Request(url, data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        import asyncio as _a
        data = await _a.to_thread(
            lambda: json.loads(urllib.request.urlopen(req, timeout=30).read()))
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        await reply(event, text[:4000])
    except Exception as exc:
        await reply(event, f"هوش مصنوعی جواب نداد: {exc}")


async def web_tool(client, event, name, args, target="fa"):
    import asyncio as _a, json, urllib.parse, urllib.request
    def fetch(url):
        req = urllib.request.Request(url, headers={"User-Agent": "MikiSelf"})
        return urllib.request.urlopen(req, timeout=20).read().decode(
            "utf-8", "ignore")
    try:
        if name == "weather":
            text = await _a.to_thread(fetch,
                "https://wttr.in/" + urllib.parse.quote(args or "Tehran")
                + "?format=3")
            await reply(event, "🌤 " + text.strip())
        elif name == "wiki":
            data = json.loads(await _a.to_thread(fetch,
                "https://fa.wikipedia.org/api/rest_v1/page/summary/"
                + urllib.parse.quote(args)))
            await reply(event, data.get("extract", "پیدا نشد.")[:2000])
        elif name == "translate":
            q = urllib.parse.quote(args)
            data = json.loads(await _a.to_thread(fetch,
                f"https://translate.googleapis.com/translate_a/single"
                f"?client=gtx&sl=auto&tl={target}&dt=t&q={q}"))
            await reply(event, "".join(x[0] for x in data[0] if x[0]))
        elif name == "price":
            data = json.loads(await _a.to_thread(fetch,
                "https://open.er-api.com/v6/latest/USD"))
            irr = data["rates"].get("IRR")
            await reply(event, f"💵 دلار: {irr:,.0f} ریال" if irr else "قیمت پیدا نشد.")
    except Exception as exc:
        await reply(event, f"ناموفق بود: {exc}")


async def cleanup(client, event, args):
    kind = args.strip()
    deleted = 0
    async for msg in client.iter_messages(event.chat_id, from_user="me",
                                          limit=500):
        if kind and features.message_kind(msg) != kind:
            continue
        await msg.delete()
        deleted += 1
        if deleted >= 200:
            break
    await client.send_message(event.chat_id,
                              f"🧹 {deleted} پیام پاک شد.")


async def media_convert(client, event, name, args):
    import asyncio as _a, io, os, subprocess, tempfile
    target = await event.get_reply_message()
    if not target or not target.media:
        await reply(event, "روی یک پیام رسانه‌ای ریپلای کن.")
        return
    path = await client.download_media(target)
    out = path + ".out"
    try:
        if name == "sticker":
            from PIL import Image
            im = Image.open(path).convert("RGBA")
            im.thumbnail((512, 512))
            out += ".webp"; im.save(out, "WEBP")
            await client.send_file(event.chat_id, out)
        elif name == "tophoto":
            from PIL import Image
            out += ".jpg"; Image.open(path).convert("RGB").save(out)
            await client.send_file(event.chat_id, out)
        elif name == "photopdf":
            from PIL import Image
            out += ".pdf"; Image.open(path).convert("RGB").save(out)
            await client.send_file(event.chat_id, out)
        elif name == "filter":
            from PIL import Image, ImageEnhance
            im = Image.open(path).convert("RGB")
            im = ImageEnhance.Color(im).enhance(1.4)
            im = ImageEnhance.Contrast(im).enhance(1.15)
            out += ".jpg"; im.save(out)
            await client.send_file(event.chat_id, out)
        elif name == "watermark":
            from PIL import Image, ImageDraw
            im = Image.open(path).convert("RGB")
            ImageDraw.Draw(im).text((12, im.height - 36),
                                    args or "Miki Self", fill=(255, 255, 255))
            out += ".jpg"; im.save(out)
            await client.send_file(event.chat_id, out)
        elif name in ("round", "square", "convert"):
            out += ".mp4"
            vf = ("crop=min(iw,ih):min(iw,ih),scale=480:480"
                  if name in ("round", "square") else "scale=720:-2")
            await _a.to_thread(subprocess.run,
                ["ffmpeg", "-y", "-i", path, "-vf", vf, "-t", "60", out],
                capture_output=True)
            await client.send_file(event.chat_id, out,
                                   video_note=(name == "round"))
        await event.delete()
    except Exception as exc:
        await reply(event, f"تبدیل ناموفق بود: {exc}")


async def download_link(client, event, url, audio=False):
    import asyncio as _a, tempfile
    await reply(event, "⏳ در حال دانلود…")
    def go():
        import yt_dlp
        opts = {"outtmpl": tempfile.mktemp(), "quiet": True,
                "noplaylist": True}
        if audio:
            opts.update(format="bestaudio/best",
                        postprocessors=[{"key": "FFmpegExtractAudio",
                                         "preferredcodec": "mp3"}])
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            return ydl.prepare_filename(info)
    try:
        path = await _a.to_thread(go)
        await client.send_file(event.chat_id, path)
    except Exception as exc:
        await reply(event, f"دانلود ناموفق بود: {exc}")


async def github_tool(client, event, args):
    import asyncio as _a, json, urllib.request
    user = args.strip().split(" ")[-1].strip("@/")
    def fetch():
        req = urllib.request.Request(
            f"https://api.github.com/users/{user}",
            headers={"User-Agent": "MikiSelf"})
        return json.loads(urllib.request.urlopen(req, timeout=20).read())
    try:
        d = await _a.to_thread(fetch)
        await reply(event, f"🐙 {d.get('login')}\n{d.get('name') or ''}\n"
                           f"ریپوها: {d.get('public_repos')} | "
                           f"دنبال‌کننده: {d.get('followers')}\n"
                           f"{d.get('html_url')}")
    except Exception as exc:
        await reply(event, f"پیدا نشد: {exc}")


async def tron_tool(client, event, args):
    import asyncio as _a, json, urllib.request
    addr = args.strip().split(" ")[-1]
    if not addr.startswith("T"):
        await reply(event, "استفاده: .چک ولت <آدرس ترون>")
        return
    def fetch():
        req = urllib.request.Request(
            f"https://api.trongrid.io/v1/accounts/{addr}",
            headers={"User-Agent": "MikiSelf"})
        return json.loads(urllib.request.urlopen(req, timeout=20).read())
    try:
        d = await _a.to_thread(fetch)
        bal = (d.get("data") or [{}])[0].get("balance", 0) / 1e6
        await reply(event, f"💎 موجودی ترون: {bal} TRX")
    except Exception as exc:
        await reply(event, f"چک ولت ناموفق بود: {exc}")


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
                    last = features.font_digits(
                        last, settings.get("font_digits", "normal"))
                if settings["clock_in_bio"]:
                    bio = features.font_digits(
                        core.bio_with_clock(bio),
                        settings.get("font_digits", "normal"))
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


async def auto_delete_loop(client):
    while True:
        try:
            hours = settings.get("auto_delete_hours") or 0
            if settings["enabled"] and hours:
                from datetime import timedelta
                cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
                async for dialog in client.iter_dialogs(limit=50):
                    async for msg in client.iter_messages(
                            dialog.entity, from_user="me", limit=100):
                        if msg.date and msg.date.replace(
                                tzinfo=timezone.utc) < cutoff:
                            await msg.delete()
        except Exception as exc:
            print(f"[autodelete] {exc}", file=sys.stderr)
        await asyncio.sleep(3600)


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
    client = TelegramClient(
        str(SESSION_FILE), int(api_id), api_hash,
        device_model=settings.get("device_model", "OPPO Reno12"),
        system_version=settings.get("system_version", "Android 14"),
        app_version=settings.get("app_version", "11.2.3"))

    @client.on(events.NewMessage(outgoing=True))
    async def outgoing(event):
        settings.update(load_settings())
        text = event.raw_text or ""
        parsed = core.parse_command(text, settings["prefix"], settings["aliases"])
        if parsed:
            name, args = parsed
            if settings["enabled"] or name == "on":
                await handle_command(client, event, name, args)
            return
        if not settings["enabled"]:
            return
        if (event.is_channel and settings.get("auto_footer")
                and settings.get("channel_footer") and text
                and settings["channel_footer"] not in text):
            await event.edit(text + "\n\n" + settings["channel_footer"])
            return
        if text and settings.get("spell_fix"):
            fixed = features.spell_fix(
                text, settings.get("spell_intensity", "low"),
                settings.get("spell_allowed"))
            if fixed != text:
                await event.edit(fixed)
                return
        if text and (settings.get("bold_mode") or settings.get("quote_mode")):
            new = f"**{text}**" if settings.get("bold_mode") else text
            if settings.get("quote_mode"):
                new = "\n".join("> " + line for line in new.split("\n"))
            await event.edit(new, parse_mode="md")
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

    msg_cache = {}

    @client.on(events.NewMessage(incoming=True))
    async def incoming(event):
        settings.update(load_settings())
        if not settings["enabled"]:
            return
        msg_cache[event.message.id] = event.message
        if len(msg_cache) > 500:
            msg_cache.pop(next(iter(msg_cache)))
        seen = (settings["auto_seen"]
                or (event.is_private and settings.get("auto_seen_pv"))
                or (event.is_group and settings.get("auto_seen_group"))
                or (event.is_channel and settings.get("auto_seen_channel")))
        if settings.get("seen_selective_only"):
            seen = event.chat_id in settings.get("seen_selective", [])
        if seen:
            await client.send_read_acknowledge(event.chat_id, event.message)
        if event.is_channel:
            if (settings.get("comment_channels")
                    and str(event.chat_id) in settings["comment_channels"]):
                try:
                    await client.send_message(
                        event.chat_id, settings.get("comment_text") or "🌹",
                        comment_to=event.message.id)
                except Exception:
                    pass
            return
        if event.is_private and event.chat_id in settings.get("mute_list", []):
            return
        if event.is_private and settings.get("forced_channels") and \
                event.sender_id not in settings.get("forced_whitelist", []):
            joined = True
            for chan in settings["forced_channels"]:
                try:
                    await client.get_permissions(chan, event.sender_id)
                except Exception:
                    joined = False
            if not joined:
                await event.reply(settings.get("forced_text") or
                                  "برای پیام دادن اول عضو کانال شو.")
                return
        sender = event.sender_id
        text = event.raw_text or ""
        # timed media save
        if settings.get("save_timed") and getattr(
                event.message, "ttl_period", None):
            try:
                path = await client.download_media(event.message)
                if path:
                    await client.send_file("me", path,
                                           caption="پیام زمان‌دار ذخیره شد")
            except Exception:
                pass
        # PV locks + anti-profanity
        if event.is_private and sender not in settings.get("lock_whitelist", []):
            kind = features.message_kind(event.message)
            if settings.get("locks", {}).get(kind):
                await event.delete()
                if settings.get("lock_notify", True):
                    await event.respond(f"این نوع پیام ({kind}) قفله.")
                return
            if settings.get("anti_profanity") and sender not in settings.get(
                    "profanity_whitelist", []) and features.contains_profanity(
                    text, settings.get("profanity_words") or None):
                await event.delete()
                warns = settings.setdefault("profanity_warnings", {})
                warns[str(sender)] = warns.get(str(sender), 0) + 1
                persist()
                if warns[str(sender)] >= 3:
                    from telethon.tl.functions.contacts import BlockRequest
                    await client(BlockRequest(sender))
                    await event.respond("به‌خاطر فحش مکرر بلاک شدی.")
                else:
                    warn = (settings.get("profanity_warning_text") or
                            "اخطار {n} از ۳: فحش ممنوعه.").replace(
                            "{n}", str(warns[str(sender)]))
                    if settings.get("profanity_show_text"):
                        warn += f"\nمتن حذف‌شده: {text}"
                    await event.respond(warn)
                return
        # friend / enemy / buddy
        for key, react_key, reply_key, emoji in (
                ("friends", "friend_reaction", "friend_reply", "❤️"),
                ("buddies", "buddy_reaction", "buddy_reply", "🔥"),
                ("enemies", "enemy_reaction", "enemy_reply", "👎")):
            if sender in settings.get(key, []):
                if settings.get(react_key):
                    try:
                        from telethon.tl.functions.messages import SendReactionRequest
                        from telethon.tl.types import ReactionEmoji
                        await client(SendReactionRequest(
                            peer=event.chat_id, msg_id=event.message.id,
                            reaction=[ReactionEmoji(emoji)]))
                    except Exception:
                        pass
                if settings.get(reply_key):
                    await event.reply(settings[reply_key])
                break
        # manual keyword reply
        if settings.get("manual_reply_enabled"):
            answer = settings.get("manual_replies", {}).get(text.strip())
            if answer:
                if settings.get("human_button_text"):
                    answer += "\n" + settings["human_button_text"]
                await event.reply(answer)
                return
        # tag / reply-to-me reply
        if settings.get("tag_reply_enabled") and (
                event.message.mentioned or event.is_reply):
            await event.reply(settings["tag_reply_text"])
            return
        if (event.is_private and settings.get("ai_enabled")
                and settings.get("ai_keys") and text):
            try:
                import json, urllib.request, asyncio as _a
                model = settings.get("ai_model", "gemini-2.0-flash")
                url = (f"https://generativelanguage.googleapis.com/v1beta/"
                       f"models/{model}:generateContent"
                       f"?key={settings['ai_keys'][0]}")
                knowledge = ""
                if settings.get("ai_knowledge_channel"):
                    try:
                        posts = []
                        async for post in client.iter_messages(
                                settings["ai_knowledge_channel"], limit=20):
                            if post.raw_text:
                                posts.append(post.raw_text)
                        knowledge = "\n".join(posts)[:6000]
                    except Exception:
                        pass
                body = json.dumps({"contents": [{"parts": [{"text":
                    "به‌عنوان پشتیبانی فروشگاه، کوتاه و مؤدبانه به فارسی "
                    f"جواب بده. اطلاعات فروشگاه:\n{knowledge}\n"
                    f"سؤال مشتری: {text}"}]}]}).encode()
                req = urllib.request.Request(
                    url, data=body,
                    headers={"Content-Type": "application/json"})
                data = await _a.to_thread(lambda: json.loads(
                    urllib.request.urlopen(req, timeout=30).read()))
                answer = data["candidates"][0]["content"]["parts"][0]["text"]
                await event.reply(answer[:2000])
                return
            except Exception:
                pass
        if event.is_private and core.should_offline_reply(
                settings, last_offline_reply.get(event.chat_id)) and \
                features.in_time_window(settings.get("offline_window"),
                                        core.tehran_now().hour) and \
                not (settings.get("offline_contacts_only")
                     and not getattr(await event.get_sender(), "contact", False)):
            await event.reply(settings["offline_reply_text"])
            last_offline_reply[event.chat_id] = datetime.now(timezone.utc)

    @client.on(events.MessageDeleted)
    async def deleted(event):
        if not settings.get("save_deleted"):
            return
        for mid in event.deleted_ids:
            msg = msg_cache.get(mid)
            if msg and (msg.raw_text or msg.media):
                await client.send_message(
                    "me", f"🗑 پیام پاک‌شده:\n{msg.raw_text or '[رسانه]'}")

    @client.on(events.MessageEdited(incoming=True))
    async def edited(event):
        if not settings.get("save_edited"):
            return
        old = msg_cache.get(event.message.id)
        if old and old.raw_text != event.raw_text:
            await client.send_message(
                "me", f"✏️ پیام ویرایش‌شده:\nقبل: {old.raw_text}\n"
                      f"بعد: {event.raw_text}")
        msg_cache[event.message.id] = event.message

    @client.on(events.Raw)
    async def story_update(update):
        if not settings.get("save_stories"):
            return
        name = type(update).__name__
        if "Story" in name:
            try:
                await client.send_message("me", "📖 استوری جدید ثبت شد.")
            except Exception:
                pass

    await client.connect()
    if not await client.is_user_authorized():
        print("سلف هنوز لاگین نشده؛ از پنل با شماره و کد وارد شو.")
        await client.disconnect()
        return 2
    me = await client.get_me()
    print(f"سلف روشنه برای {me.first_name} (@{me.username}). منو: {settings['prefix']}منو")
    asyncio.create_task(presence_loop(client))
    asyncio.create_task(scheduler_loop(client))
    asyncio.create_task(auto_delete_loop(client))
    await client.run_until_disconnected()
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
