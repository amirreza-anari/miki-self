"""Server-side secrets for the management bot / panel. Never committed."""
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("DATA_DIR", ROOT))
DATA_DIR.mkdir(parents=True, exist_ok=True)
SECRETS_FILE = DATA_DIR / "server_secrets.json"

BOT_TOKEN_RE = re.compile(r"^\d{6,}:[A-Za-z0-9_-]{30,}$")


def validate_setup(form, developer_api=None):
    """Return (clean_dict, errors_list) for the web setup form.

    developer_api=(api_id, api_hash) is the hosted/simple mode: the developer
    pre-installs their own app credentials on the server, so the end user
    never sees my.telegram.org and the api fields may be left empty.
    """
    errors = []
    bot_token = (form.get("bot_token") or "").strip()
    owner_id = (form.get("owner_id") or "").strip()
    api_id = (form.get("api_id") or "").strip()
    api_hash = (form.get("api_hash") or "").strip()
    if not api_id and not api_hash and developer_api:
        api_id, api_hash = str(developer_api[0]), str(developer_api[1])
    if not BOT_TOKEN_RE.match(bot_token):
        errors.append("توکن ربات معتبر نیست (از BotFather بگیر).")
    if not owner_id.isdigit():
        errors.append("آیدی عددی مالک باید عدد باشد.")
    if not api_id.isdigit():
        errors.append("api_id باید عدد باشد.")
    if len(api_hash) < 16:
        errors.append("api_hash معتبر نیست.")
    clean = {
        "bot_token": bot_token,
        "owner_id": int(owner_id) if owner_id.isdigit() else None,
        "api_id": int(api_id) if api_id.isdigit() else None,
        "api_hash": api_hash,
    }
    return clean, errors


def save_secrets(data, path=SECRETS_FILE):
    path = Path(path)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def load_secrets(path=SECRETS_FILE):
    path = Path(path)
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def is_configured(path=SECRETS_FILE):
    data = load_secrets(path)
    return bool(data and data.get("bot_token") and data.get("owner_id")
                and data.get("api_id") and data.get("api_hash"))
