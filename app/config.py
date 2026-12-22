"""Local config: .env for secrets (never committed), settings.json for state."""
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("DATA_DIR", ROOT))
DATA_DIR.mkdir(parents=True, exist_ok=True)
ENV_FILE = ROOT / ".env"
SETTINGS_FILE = DATA_DIR / "settings.json"
SESSION_FILE = DATA_DIR / "self_session"

DEFAULT_SETTINGS = {
    "enabled": True,
    "prefix": ".",
    "always_online": False,
    "clock_in_name": False,
    "clock_in_bio": False,
    "base_first_name": None,
    "base_last_name": None,
    "base_bio": None,
    "auto_seen": False,
    "offline_reply_enabled": False,
    "offline_reply_text": "سلام، الان در دسترس نیستم. پیامت رو دیدم و به محض اینکه برگردم جواب می‌دم.",
    "offline_reply_cooldown_min": 60,
    "quick_replies": {},      # keyword -> text (typed by owner, expanded)
    "quick_forwards": {},     # keyword -> [chat_id_or_username, ...]
    "scheduled_tasks": [],    # {id, text, chat, at_iso, every_min, last_sent_iso}
    "aliases": {},            # custom command name -> built-in command name
    # Rexo-style switches
    "auto_seen_pv": False, "auto_seen_group": False, "auto_seen_channel": False,
    "save_deleted": False, "save_edited": False, "save_timed": False,
    "save_stories": False,
    "manual_reply_enabled": False, "manual_replies": {},
    "tag_reply_enabled": False, "tag_reply_text": "سلام، الان در دسترس نیستم.",
    "anti_profanity": False, "profanity_words": [], "profanity_whitelist": [],
    "profanity_warnings": {},
    "locks": {},              # sticker/gif/voice/music/video_note/video/photo/link -> bool
    "lock_whitelist": [], "lock_notify": True,
    "mute_list": [],          # chat ids muted in PV
    "friends": [], "enemies": [], "buddies": [],
    "friend_reaction": True, "enemy_reaction": True, "buddy_reaction": True,
    "friend_reply": "", "enemy_reply": "لطفاً مزاحم نشو.", "buddy_reply": "",
    "bold_mode": False, "quote_mode": False,
    "channel_footer": "", "auto_footer": False,
    "ai_enabled": False, "ai_provider": "gemini", "ai_model": "gemini-2.0-flash",
    "ai_keys": [],
    "device_model": "OPPO Reno12", "system_version": "Android 14",
    "app_version": "11.2.3",
}


def load_env(path=ENV_FILE):
    """Tiny .env parser; real environment variables win."""
    values = {}
    if Path(path).exists():
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip().strip('"').strip("'")
    for key in ("TG_API_ID", "TG_API_HASH", "TG_PHONE"):
        if os.environ.get(key):
            values[key] = os.environ[key]
    return values


def load_settings(path=SETTINGS_FILE):
    settings = dict(DEFAULT_SETTINGS)
    if Path(path).exists():
        try:
            settings.update(json.loads(Path(path).read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError):
            pass
    return settings


def save_settings(settings, path=SETTINGS_FILE):
    Path(path).write_text(
        json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8"
    )
