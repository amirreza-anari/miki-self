"""Pure logic for phase 1 — no Telegram calls here, so it is unit-testable."""
from datetime import datetime, timedelta, timezone

TEHRAN = timezone(timedelta(hours=3, minutes=30))

# Built-in commands and their Persian/English aliases (Rexo-style).
ALIASES = {
    "منو": "menu", "menu": "menu",
    "راهنما": "help", "help": "help",
    "آنلاین": "online", "online": "online",
    "ساعت": "clock", "clock": "clock",
    "سین": "seen", "seen": "seen",
    "آفلاین": "offline", "offline": "offline",
    "پاسخ": "quick", "quick": "quick",
    "فوروارد": "qforward", "qforward": "qforward",
    "تسک": "task", "task": "task",
    "وضعیت": "status", "status": "status",
    "پیشوند": "prefix", "prefix": "prefix",
    "خاموش": "off", "off": "off",
    "روشن": "on", "on": "on",
    "ping": "ping", "alive": "alive",
    "id": "id", "whois": "whois", "chatinfo": "chatinfo",
    "calc": "calc", "محاسبه": "calc", "ماشین": "calc",
    "time": "time", "ساعت جهانی": "time",
    "قیمت": "price", "تقویم": "calendar",
    "رمزنگاری": "encrypt", "رمزگشایی": "decrypt",
    "کیوار": "qr", "اسکن": "qrscan",
    "ترجمه": "translate", "translate": "translate",
    "weather": "weather", "آب و هوا": "weather", "wiki": "wiki",
    "dice": "dice", "dart": "dart", "basketball": "basketball",
    "football": "football", "bowling": "bowling", "slot": "slot",
    "flip": "flip", "rand": "rand", "joke": "joke", "fal": "fal",
    "setname": "setname", "setbio": "setbio", "setpfp": "setpfp",
    "delpfp": "delpfp", "nameclock": "nameclock", "bioclock": "bioclock",
    "بولد": "bold", "نقل": "quote",
    "setfriend": "setfriend", "setenemy": "setenemy",
    "setbuddy": "setbuddy", "unrel": "unrel",
    "mute": "mute", "unmute": "unmute", "ban": "ban", "unban": "unban",
    "block": "block", "unblock": "unblock",
    "تگ": "tagadmins", "ذخیره": "save", "save": "save",
    "dl": "dl", "music": "music", "image": "image", "gif": "gif",
    "استیکر": "sticker", "tophoto": "tophoto",
    "پاکسازی": "cleanup", "بکاپ": "backup", "restore": "restore",
    "قرعه": "lottery", "like": "like", "گزارشات": "reports", "reports": "reports",
    "ai": "ai", "setaikey": "setaikey",
    "ضد": "antiprofanity", "قفل": "lock",
    "جواب": "manualreply",
    "تبدیل": "convert", "گرد": "round", "مربع": "square",
    "واترمارک": "watermark", "فیلتر": "filter",
    "عکس": "photopdf", "گیت": "github", "ترون": "tron",
    "ولت": "wallet", "چک": "walletcheck",
    "سنگ": "rps", "dooz": "dooz", "kalame": "kalame", "hokm": "hokm",
    "استوری": "story", "کانال": "channelcmd", "فوتر": "footer",
    "فونت": "font", "setfont": "font", "swrite": "swrite",
    "کپی": "copy", "پیست": "paste", "کلیپ": "clip",
    "متن": "texttool", "قافیه": "rhyme", "مناسبت": "occasions",
    "news": "news", "شماره": "number", "getpfp": "getpfp",
    "آهنگش": "songof", "cover": "cover", "گفتار": "tts",
    "ویسکال": "voicechat", "پخش": "voiceplay",
    "اسکرین": "screen", "کیفیت": "quality", "پک": "pack",
    "درگاه": "gateway", "لوگو": "logo", "فروشگاه": "shop",
    "استارز": "stars", "پرمیوم": "premium",
    "restore": "restore", "بیرون": "extract", "savestory": "savestory",
    "q": "quickfwd", "fquick": "quickfwd", "reaction": "reactioncmd",
    "ری": "reactioncmd", "ثبت": "story", "ویس": "voiceinvite",
    "استاپ": "stopvoice", "اتومنش": "automention", "اتوسین": "autoseen",
    "سین همه": "seenall", "بکاپ": "backup", "دریافت": "getcomments",
    "ربات": "groupbot", "سکوت": "muteall", "mutelist": "mutelist",
    "ریپورت": "report", "offline": "offlinecmd",
    "image": "imagecmd", "gif": "gifcmd", "ذخیره": "save",
    "تگ": "tagadmins", "افزودن": "addtext", "تنظیمات": "gifsettings",
    "پک": "pack", "متن": "texttool", "اسکن": "qrscan",
    "تقویم": "calendar", "مناسبت": "occasions",
    "addcc": "addcc", "delcc": "delcc", "listcc": "listcc",
    "ccdelay": "ccdelay", "spam": "spamcmd", "stopspam": "stopspam",
    "clone": "clone", "تصحیح": "spell", "online": "onlinecmd",
    "فیک": "fakecmd", "لوگو": "logo", "کیوار": "qr",
    "قیمت": "price", "weather": "weather", "wiki": "wiki",
    "translate": "translate", "ترجمه": "translate",
    "رمزنگاری": "encrypt", "رمزگشایی": "decrypt",
    "قرعه": "lottery", "like": "like", "گزارشات": "reports", "reports": "reports",
}

ALIASES.update({
 "ابشاری":"anim_waterfall","تایپی":"anim_typing","موجی":"anim_wave","قلبی":"anim_heart",
 "تبدیل به ویس":"tovoice","تبدیل به اهنگ":"tosong","تغییر صدا":"voicechange",
 "متن عکس":"ocr","عکس به pdf":"photopdf","pdf به عکس":"pdfphoto",
 "تبدیل به گیف":"togif","متن به گیف":"textgif","متن به ورد":"texttool",
 "افزودن کانال":"addchannel","حذف کانال":"delchannel","کانال ها":"listchannels",
 "کانال تصادفی":"randomchannel","وایت لیست":"whitelist","ضد فحش":"antiprofanity",
 "قفل پی وی":"lock","قفل عکس چت":"lockphoto","قفل سنجاق":"lockpin","قفل عنوان":"locktitle",
 "حذف سکوت همگانی":"unmuteall","تگ ادمین":"tagadmins","تگ همه":"tagoptin",
 "حذف پیام های ارسالی":"delsent","تایید":"confirm","پاکسازی اکانت":"cleanupaccount",
 "love":"love","shans":"shans","fun":"fun","fun2":"fun","movie":"movie","topmovies":"movie",
 "arabic":"tr_ar","turkish":"tr_tr","russian":"tr_ru","chinese":"tr_zh",
 "german":"tr_de","french":"tr_fr","spanish":"tr_es","english":"tr_en","fin":"translate",
 "گیت دانلود":"gitdl","گیت یوزر":"github","ولت ها":"wallets","افزودن ولت":"addwallet",
 "حذف ولت":"delwallet","پنل ولت":"wallets","درباره خطا":"lasterror",
 "تنظیم کانال زمانبندی":"channelschedule","زمانبندی کانال":"channelschedule",
 "تنظیم فوتر کانال":"footer","autofooter":"footer","ثبت استوری":"storypost",
 "پروفایل ذخیره":"presetsave","پروفایل":"preset","نام مستعار":"aliasadd",
 "سرچ ترب":"torob","قیمت استارز":"stars","قیمت پرمیوم":"premium",
 "ری اکشن رگباری":"reactioncmd","جواب فوروارد":"quickfwd",
})
ON_WORDS = {"روشن", "on", "فعال", "1", "true"}
OFF_WORDS = {"خاموش", "off", "غیرفعال", "0", "false"}


def parse_command(text, prefix=".", aliases=None):
    """Return (command_name, args_text) if text is an owner command, else None."""
    if not text or not text.startswith(prefix):
        return None
    body = text[len(prefix):].strip()
    if not body:
        return None
    head, _, rest = body.partition(" ")
    table = dict(ALIASES)
    if aliases:
        table.update(aliases)
    two = body.split(" ", 2)
    if len(two) >= 2:
        name2 = table.get(f"{two[0]} {two[1]}".lower())
        if name2:
            return name2, (two[2].strip() if len(two) > 2 else "")
    name = table.get(head.strip().lower())
    if name is None:
        return None
    return name, rest.strip()


def parse_on_off(args):
    word = (args or "").strip().split(" ")[0].lower() if args else ""
    if word in ON_WORDS:
        return True
    if word in OFF_WORDS:
        return False
    return None


def tehran_now(now=None):
    return (now or datetime.now(timezone.utc)).astimezone(TEHRAN)


def clock_text(now=None):
    return tehran_now(now).strftime("%H:%M")


def name_with_clock(base_first, base_last, now=None):
    """Append the Tehran clock to the last name, Rexo-style."""
    clock = clock_text(now)
    last = f"{base_last} {clock}".strip() if base_last else clock
    return base_first, last[:64]


def bio_with_clock(base_bio, now=None):
    clock = clock_text(now)
    bio = f"{base_bio} | {clock}".strip(" |") if base_bio else clock
    return bio[:70]


def expand_quick_reply(text, quick_replies):
    """If the owner typed exactly a keyword, return its expansion."""
    if not text:
        return None
    return (quick_replies or {}).get(text.strip())


def should_offline_reply(settings, last_reply_at, now=None):
    if not settings.get("enabled") or not settings.get("offline_reply_enabled"):
        return False
    if last_reply_at is None:
        return True
    cooldown = timedelta(minutes=settings.get("offline_reply_cooldown_min", 60))
    return (now or datetime.now(timezone.utc)) - last_reply_at >= cooldown


def due_tasks(settings, now=None):
    """Scheduled tasks whose time has come (one-shot or recurring)."""
    now = now or datetime.now(timezone.utc)
    due = []
    for task in settings.get("scheduled_tasks", []):
        at = task.get("at_iso")
        if not at:
            continue
        try:
            when = datetime.fromisoformat(at)
        except ValueError:
            continue
        if when.tzinfo is None:
            when = when.replace(tzinfo=TEHRAN)
        if when <= now:
            due.append(task)
    return due


def advance_task(task, now=None):
    """After sending: reschedule recurring tasks, drop one-shot tasks."""
    now = now or datetime.now(timezone.utc)
    every = task.get("every_min")
    if every:
        task["at_iso"] = (now + timedelta(minutes=int(every))).isoformat()
        task["last_sent_iso"] = now.isoformat()
        return task
    return None


MENU_TEXT = """🤖 Miki Self — منو (پیشوند دستورها: .)
عمومی: .ping .alive .منو .راهنما .وضعیت .خاموش .روشن .پیشوند
پروفایل: .setname .setbio .setpfp .delpfp .nameclock .bioclock .بولد .نقل .فونت
ابزار: .calc .time .تقویم .کیوار .رمزنگاری .رمزگشایی .کپی .پیست .قافیه
رسانه: .استیکر .tophoto .فیلتر .واترمارک .گرد .مربع .dl .music .ذخیره
اطلاعات: .id .whois .chatinfo .weather .wiki .ترجمه .قیمت .github .چک ولت
اجتماعی: .setfriend .setenemy .setbuddy .unrel .like .قرعه .تگ
مدیریت: .mute .unmute .ban .unban .block .unblock .قفل .ضد فحش .سین
پاسخ خودکار: .جواب ثبت <کلمه> = <متن> .offline .فوتر
سرگرمی: .dice .dart .basketball .football .bowling .slot .flip .rand .joke .fal .dooz .kalame .hokm
هوش مصنوعی: .setaikey .ai
پاکسازی و بکاپ: .پاکسازی .بکاپ .restore .حذف پیام های ارسالی
انیمیشن: .ابشاری .تایپی .موجی .قلبی | رسانه: .تبدیل به ویس .تبدیل به اهنگ .تغییر صدا .متن عکس
"""
