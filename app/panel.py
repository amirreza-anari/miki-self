"""Web setup panel / first-run wizard (stdlib only).

Deploy -> open the server address -> enter the one-time setup token printed
in the server console -> Persian wizard:
  1) phone number, 2) login code (sent by this server only to official
     my.telegram.org to fetch/create the owner's own api_id/api_hash;
     never stored or logged), 3) management bot token + owner ID,
  4) QR login of the self from the management bot.
Use HTTPS (or localhost/SSH tunnel) for the code step. After setup the
wizard closes and the panel becomes a status page.
"""
import hashlib
import hmac
import html
from pathlib import Path
import os
import secrets as pysecrets
import threading
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from .config import DATA_DIR, load_settings
from .quick_setup import MyTelegramClient
from .secrets_store import (is_configured, load_secrets, save_secrets,
                            validate_setup)

# In-memory wizard state only; the login code itself is never kept.
_pending = {}
_job = {}  # async wizard job: {"state": working|done|error, "error": str}
_cancel = threading.Event()  # set by the panel cancel button


def _create_with_retries(client, tries=288, delay=600):
    """Telegram often rejects app creation from datacenter IPs at first,
    then accepts later. The my.telegram.org session cookie stays on the
    user's own server, so creation retries in the background (every
    30 min, up to 48h) without asking for another login code."""
    import time
    _cancel.clear()
    last = None
    for attempt in range(tries):
        if _cancel.is_set():
            raise RuntimeError("cancelled")
        try:
            result = client.fetch_or_create_app()
            print("api_id/api_hash آماده شد.", flush=True)
            cookie = DATA_DIR / "mytelegram_cookies.txt"
            cookie.unlink(missing_ok=True)
            return result
        except Exception as exc:
            last = exc
            _job["wizard"] = {
                "state": "waiting", "attempt": attempt + 1,
                "error": f"تلگرام هنوز ساخت اپ رو قبول نکرده. سرور خودش "
                         f"هر ۱۰ دقیقه دوباره تلاش می‌کنه (تلاش {attempt + 1})؛ "
                         f"لازم نیست کاری بکنی. این صفحه رو بعداً رفرش کن."}
            if attempt + 1 < tries:
                for _ in range(delay):
                    if _cancel.is_set():
                        raise RuntimeError("cancelled")
                    time.sleep(1)
    raise last

SETUP_TOKEN = os.environ.get("SETUP_TOKEN") or pysecrets.token_urlsafe(18)


def _cookie_value():
    return hmac.new(SETUP_TOKEN.encode(), b"panel-session",
                    hashlib.sha256).hexdigest()


def check_setup_token(candidate):
    return bool(candidate) and hmac.compare_digest(candidate, SETUP_TOKEN)


PAGE = """<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>راه‌اندازی Miki Self</title>
<link rel="icon" type="image/webp" href="/logo.webp">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;600&display=swap" rel="stylesheet">
<style>
*{{box-sizing:border-box}}
body{{margin:0;min-height:100vh;display:flex;align-items:center;
justify-content:center;padding:24px 16px;color:#e8edf2;background:#0b0f14;
font-family:Vazirmatn,Tahoma,system-ui,sans-serif;font-size:16px;line-height:1.8}}
.card{{width:100%;max-width:480px;background:#11161d;
border:1px solid rgba(232,237,242,.08);border-radius:16px;padding:32px}}
.brand{{display:flex;align-items:center;gap:12px;margin-bottom:24px}}
.mark{{width:44px;height:44px;border-radius:12px;
display:flex;align-items:center;justify-content:center;flex:none}}
.mark svg{{width:20px;height:20px;fill:#fff;transform:scaleX(-1)}}
h2{{margin:0;font-size:20px;font-weight:600;line-height:1.4}}
.sub{{color:#94a3b8;margin:0;font-size:14px}}
p{{margin:0 0 16px}}
label{{display:block;margin:16px 0 8px;color:#cbd5e1;font-size:14px;font-weight:500}}
input{{width:100%;padding:12px 16px;border-radius:10px;font-size:16px;
font-family:inherit;border:1px solid rgba(232,237,242,.14);
background:#0b0f14;color:#e8edf2;direction:ltr;text-align:left;
transition:border-color .15s ease}}
input:focus{{outline:none;border-color:#2dd4bf;
box-shadow:0 0 0 3px rgba(45,212,191,.18)}}
button{{width:100%;margin-top:24px;padding:12px;border:0;border-radius:10px;
font-size:16px;font-weight:600;font-family:inherit;cursor:pointer;
color:#0b0f14;background:#e8edf2;transition:background .15s ease}}
button:hover{{background:#ffffff}}
button:active{{transform:scale(.99)}}
a{{color:#5eead4;text-decoration:none}}
a:hover{{text-decoration:underline}}
.note{{background:#161d26;border:1px solid rgba(232,237,242,.08);
border-radius:12px;padding:16px;font-size:14px;color:#cbd5e1}}
.err{{overflow-wrap:anywhere;background:#26191b;border:1px solid rgba(240,120,120,.25);
border-radius:12px;padding:16px;color:#f2c4c4;font-size:15px}}
.steps{{display:flex;gap:8px;margin:0 0 24px}}
.steps span{{flex:1;height:4px;border-radius:2px;background:rgba(232,237,242,.12)}}
.steps span.on{{background:#2dd4bf}}
ul{{padding-inline-start:20px;margin:0 0 16px}}
code{{direction:ltr;unicode-bidi:embed;font-family:ui-monospace,monospace}}
.phone{{display:flex;gap:8px}}
.phone #cc{{width:88px;flex:none;text-align:center}}
.alt{{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-top:24px;padding-top:20px;border-top:1px solid rgba(232,237,242,.08);font-size:14px;color:#94a3b8}}
.back{{display:inline-block;margin-bottom:20px;font-size:14px}}
.hint{{color:#94a3b8;font-size:14px;margin:8px 0 0}}
.steplabels{{display:flex;gap:8px;margin:-16px 0 24px}}
.steplabels span{{flex:1;font-size:13px;color:#64748b}}
.steplabels span.on{{color:#cbd5e1;font-weight:500}}
.spinner{{width:20px;height:20px;border-radius:50%;margin:8px 0 16px;
border:3px solid rgba(232,237,242,.15);border-top-color:#2dd4bf;
animation:spin .8s linear infinite}}
@keyframes spin{{to{{transform:rotate(360deg)}}}}
button[disabled]{{opacity:.6;cursor:wait}}
.dot{{display:inline-block;width:8px;height:8px;border-radius:50%;
background:#3fb97f;margin-inline-end:8px}}
@media (max-width:520px){{.card{{padding:24px 20px}}}}
@media (prefers-reduced-motion:reduce){{*{{transition:none!important}}}}
</style></head><body><main class="card">
<div class="brand"><img class="mark" src="/logo.webp" alt="لوگوی Miki Self" width="44" height="44">
<div><h2>Miki Self</h2><p class="sub">راه‌اندازی سلف شخصی تلگرام</p></div></div>
{body}</main><script>
document.querySelectorAll('form').forEach(f=>f.addEventListener('submit',()=>{{
const b=f.querySelector('button');if(b){{b.disabled=true;b.textContent='در حال انجام…'}}}}));
const first=document.querySelector('#phone')||document.querySelector('input:not([type=hidden])');
if(first&&matchMedia('(pointer:fine)').matches)first.focus();
</script></body></html>"""

def _waiting_body():
    job = _job.get("wizard", {})
    attempt = job.get("attempt")
    detail = (f" تا حالا {attempt} بار تلاش شده." if attempt else "")
    return (
        "<div class=steps><span class=on></span><span class=on></span><span></span></div>"
        "<div class=steplabels><span class=on>شماره موبایل</span>"
        "<span class=on>کد ورود</span><span>ربات مدیریت</span></div>"
        "<p><b>در حال ساخت api_id و api_hash</b></p>"
        "<p class=note>ورودت انجام شده و سشن روی همین سرور ذخیره‌ست، "
        "ولی تلگرام هنوز ساخت اپ رو قبول نکرده. سرور خودش هر ۱۰ دقیقه "
        f"دوباره تلاش می‌کنه؛ لازم نیست کد تازه‌ای بگیری.{detail} "
        "هر وقت ساخته شد، همین صفحه قدم ۳ رو نشون می‌ده.</p>"
        '<form method="post" action="/wizard/cancel">'
        "<button>لغو تلاش خودکار</button></form>"
        '<div class=alt><span>api_id و api_hash رو داری؟</span>'
        '<a href="/?manual=1">دستی وارد کن</a></div>' + RESET_FORM)


RESET_FORM = """
<div class=alt><span>می‌خوای از اول و تمیز شروع کنی؟</span></div>
<form method="post" action="/reset"
 onsubmit="return confirm('همه‌چیز پاک می‌شه: لاگین سلف، ربات مدیریت، تنظیمات و api. مطمئنی؟')">
<button style="background:#26191b;color:#f2c4c4;border:1px solid rgba(240,120,120,.35)">
ریست کامل و فراموش کردن همه‌چیز</button></form>"""


SETUP_FORM = """
<p>۱) توی تلگرام به <bdi dir=ltr><b>@BotFather</b></bdi> پیام بده و یک ربات مدیریت بساز؛ توکنش رو اینجا بذار.<br>
۲) آیدی عددی خودت رو از <bdi dir=ltr><b>@userinfobot</b></bdi> بگیر.<br>
۳) برای api_id و api_hash برو به <a href="https://my.telegram.org" target="_blank">my.telegram.org</a>
← API development tools ← یک اپ بساز و مقادیر رو اینجا وارد کن.
کد ورود تلگرامت رو هیچ‌جا وارد نکن؛ لاگین سلف بعداً با اسکن QR از داخل ربات مدیریت انجام می‌شه.</p>
{errors}
<form method="post" action="/setup">
<label>توکن ربات مدیریت</label><input id=bot_token name="bot_token" autocomplete="off" placeholder="123456:ABC-DEF…" required>
<label>آیدی عددی مالک</label><input id=owner_id name="owner_id" inputmode="numeric" placeholder="123456789" required>
<label>api_id (اگه روی سرور از قبل تنظیم شده، خالی بذار)</label><input id=api_id name="api_id" inputmode="numeric">
<label>api_hash (اگه روی سرور از قبل تنظیم شده، خالی بذار)</label><input id=api_hash name="api_hash" autocomplete="off">
<button type="submit">ذخیره و اتصال ربات</button></form>"""


from .miniapp import MINIAPP


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, body, status=200, headers=None):
        data = PAGE.format(body=body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)

    def _authed(self):
        jar = cookies.SimpleCookie(self.headers.get("Cookie", ""))
        morsel = jar.get("panel")
        return bool(morsel) and hmac.compare_digest(morsel.value,
                                                    _cookie_value())

    def do_GET(self):
        if self.path == "/logo.webp":
            data = (Path(__file__).parent / "logo.webp").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/webp")
            self.send_header("Cache-Control", "public, max-age=86400")
            self.end_headers()
            self.wfile.write(data)
            return
        if self.path == "/app":
            self._send(MINIAPP)
            return
        if not self._authed():
            self._send(
                "<p>توکن راه‌اندازی رو که توی کنسول سرور چاپ شده وارد کن:</p>"
                '<form method="post" action="/auth">'
                '<input id=token name="token" type="password" autocomplete="off" required>'
                "<button>ورود</button></form>")
            return
        if self.path == "/wizard/sending":
            job = _job.get("phone", {})
            if job.get("state") == "working":
                self._send("<div class=spinner></div><p><b>در حال ارسال کد…</b></p>"
                           "<script>setTimeout(()=>location.reload(),3000)</script>")
            elif job.get("state") == "error":
                err = job.get("error", "")
                hint = ("تلگرام موقتاً تلاش‌های ورود رو محدود کرده "
                        "(too many tries). چند ساعت صبر کن و دوباره تلاش کن؛ "
                        "تلاش پی‌درپی محدودیت رو طولانی‌تر می‌کنه."
                        if "too many" in err.lower() else
                        "اگه سرور داخل ایرانه، اتصال به my.telegram.org "
                        "ممکنه فیلتر باشه.")
                self._send(f"<p class=err>ارسال کد ناموفق بود: {html.escape(err)}</p>"
                           f"<p class=note>{hint}</p>"
                           '<p><a href="/">تلاش دوباره</a></p>')
            elif "wizard" in _pending:
                self._send(
                "<div class=steps><span class=on></span><span class=on></span><span></span></div><div class=steplabels><span class=on>شماره موبایل</span><span class=on>کد ورود</span><span>ربات مدیریت</span></div>"
                "<p><b>قدم ۲ از ۳ — کد ورود</b></p>"
                "<p>کدی که توی تلگرامت اومد رو وارد کن:</p>"
                '<form method="post" action="/wizard/code">'
                '<input id=code name="code" inputmode="numeric" autocomplete="one-time-code" placeholder="12345" required>'
                "<button>ادامه</button></form>"
                '<div class=alt><span>شماره اشتباهه؟</span><a href="/">تغییر شماره</a></div>')
            else:
                self._send("<p>در حال انتقال…</p><script>location='/'</script>")
            return
        if self.path == "/wizard/working":
            job = _job.get("wizard", {})
            if job.get("state") == "working":
                self._send("<div class=spinner></div><p><b>در حال ساخت api_id و api_hash…</b></p>"
                           "<p class=note>این مرحله گاهی یک دقیقه طول می‌کشه. "
                           "صفحه خودش تازه می‌شه؛ نبندش.</p>"
                           "<script>setTimeout(()=>location.reload(),3000)</script>")
            elif job.get("state") == "waiting":
                self._send(_waiting_body())
            elif job.get("state") == "error":
                self._send(f"<p class=err>ناموفق بود: {html.escape(job.get('error',''))}</p>"
                           '<p><a href="/">تلاش دوباره</a></p>')
            else:
                self._send("<p>در حال انتقال…</p><script>location='/'</script>")
            return
        if is_configured():
            s = load_settings()
            rows = "".join(
                f"<li>{html.escape(k)}: {'روشن' if s.get(k) else 'خاموش'}</li>"
                for k in ("enabled", "always_online", "clock_in_name",
                          "clock_in_bio", "auto_seen",
                          "offline_reply_enabled"))
            status = self_status()
            login_block = (
                f"<p><span class=dot></span>سلف {html.escape(status)}</p>"
                if status else
                "<p><b>لاگین سلف با شماره و کد</b></p>"
                "<p class=note>شماره رو بزن، کد توی تلگرامت میاد، "
                "همین‌جا واردش کن. کد فقط به تلگرام می‌ره و ذخیره نمی‌شه.</p>"
                '<form method="post" action="/self/phone">'
                '<div class=phone dir=ltr>'
                '<input id=cc name="cc" type="tel" value="+98" required>'
                '<input id=phone name="phone" type="tel" '
                'placeholder="912 345 6789" required></div>'
                "<button>ارسال کد ورود</button></form>")
            self._send(
                "<p><span class=dot></span>ربات مدیریت وصل است. "
                "ادامه‌ی کار از داخل رباته.</p>"
                f"<ul>{rows}</ul>" + login_block + RESET_FORM)
        elif "manual=1" in self.path:
            self._send('<a class=back href="/">→ بازگشت</a>' + SETUP_FORM.format(errors=""))
        elif (DATA_DIR / "mytelegram_cookies.txt").exists() and not (load_secrets() or {}).get("api_id"):
            self._send(_waiting_body())
        elif (load_secrets() or {}).get("api_id"):
            self._send("<p><span class=dot></span>api_id و api_hash اکانتت آماده و روی همین "
                       "سرور ذخیره شد. حالا ربات مدیریت رو وصل کن:</p>"
                       + SETUP_FORM.format(errors=""))
        else:
            self._send(
                "<div class=steps><span class=on></span><span></span><span></span></div><div class=steplabels><span class=on>شماره موبایل</span><span>کد ورود</span><span>ربات مدیریت</span></div>"
                "<p><b>قدم ۱ از ۳ — شماره موبایل</b></p>"
                "<p class=note>کد ورودت فقط از همین سرور به سایت رسمی "
                "my.telegram.org ارسال می‌شه تا api_id و api_hash "
                "اکانت خودت ساخته بشه؛ ذخیره نمی‌شه و به هیچ ربات یا "
                "شخص دیگه‌ای نمی‌رسه. این صفحه رو فقط با HTTPS یا "
                "روی سرور خودت باز کن.</p>"
                '<form method="post" action="/wizard/phone">'
                '<label for=phone>شماره موبایل تلگرام</label>'
                '<div class=phone dir=ltr>'
                '<input id=cc name="cc" type="tel" inputmode="tel" '
                'autocomplete="tel-country-code" value="+98" '
                'aria-label="پیش‌شماره کشور" required>'
                '<input id=phone name="phone" type="tel" inputmode="tel" '
                'autocomplete="tel-national" placeholder="912 345 6789" '
                'aria-describedby=phone-hint required></div>'
                '<p class=hint id=phone-hint>همون شماره‌ای که اکانت تلگرامت روشه؛ '
                'کد ورود توی خود تلگرام میاد.</p>'
                "<button>ارسال کد ورود</button></form>"
                '<div class=alt><span>api_id و api_hash رو داری؟</span>'
                '<a href="/?manual=1">دستی وارد کن</a></div>' + RESET_FORM)

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        form = {k: v[0] for k, v in parse_qs(
            self.rfile.read(length).decode("utf-8")).items()}
        if self.path == "/auth":
            if check_setup_token(form.get("token", "").strip()):
                self._send("<p>در حال انتقال…</p><script>location='/'</script>",
                           headers={"Set-Cookie":
                                    f"panel={_cookie_value()}; HttpOnly; Path=/"})
            else:
                self._send("<p>توکن اشتباه است.</p>", status=403)
            return
        if self.path == "/wizard/phone" and self._authed():
            phone = (form.get("cc", "").strip() + form.get("phone", "").strip().lstrip("0"))
            client = MyTelegramClient(cookie_file=DATA_DIR / "mytelegram_cookies.txt")
            _job["phone"] = {"state": "working"}
            def send():
                try:
                    random_hash = client.send_code(phone)
                except Exception as exc:
                    _job["phone"] = {"state": "error", "error": str(exc)}
                    return
                _pending["wizard"] = (client, phone, random_hash)
                _job["phone"] = {"state": "done"}
            threading.Thread(target=send, daemon=True).start()
            self._send("<p>در حال انتقال…</p>"
                       "<script>location='/wizard/sending'</script>")
            return
        if False:
            self._send(
                "<div class=steps><span class=on></span><span class=on></span><span></span></div><div class=steplabels><span class=on>شماره موبایل</span><span class=on>کد ورود</span><span>ربات مدیریت</span></div>"
                "<p><b>قدم ۲ از ۳ — کد ورود</b></p>"
                "<p>کدی که توی تلگرامت اومد رو وارد کن:</p>"
                '<form method="post" action="/wizard/code">'
                '<input id=code name="code" inputmode="numeric" autocomplete="one-time-code" placeholder="12345" required>'
                "<button>ادامه</button></form>"
                '<div class=alt><span>شماره اشتباهه؟</span><a href="/">تغییر شماره</a></div>')
            return
        if self.path == "/wizard/code" and self._authed():
            state = _pending.pop("wizard", None)
            if not state:
                self._send('<p>مرحله‌ی کد منقضی شده. <a href="/">از اول</a></p>',
                           status=400)
                return
            client, phone, random_hash = state
            code = form.get("code", "").strip()
            # Run in background: my.telegram.org can be slow, and proxies
            # (Cloudflare) cut long requests with a 502.
            _job["wizard"] = {"state": "working"}
            def work():
                try:
                    client.login(phone, random_hash, code)
                    client.save_cookies()
                    api_id, api_hash = _create_with_retries(client)
                except Exception as exc:
                    if str(exc) != "cancelled":
                        _job["wizard"] = {"state": "error", "error": str(exc)}
                    return
                secrets = load_secrets() or {}
                secrets.update({"api_id": api_id, "api_hash": api_hash})
                save_secrets(secrets)
                _job["wizard"] = {"state": "done"}
            threading.Thread(target=work, daemon=True).start()
            self._send("<p>در حال انتقال…</p>"
                       "<script>location='/wizard/working'</script>")
            return
        if self.path == "/wizard/cancel" and self._authed():
            _cancel.set()
            (DATA_DIR / "mytelegram_cookies.txt").unlink(missing_ok=True)
            _job.pop("wizard", None)
            self._send("<p>تلاش خودکار لغو شد و سشن ذخیره‌شده پاک شد.</p>"
                       '<p><a href="/">بازگشت به پنل</a></p>')
            return
        if self.path == "/api/settings":
            import json as _json
            secrets = load_secrets() or {}
            user = verify_init_data(form.get("initData", ""),
                                    secrets.get("bot_token", ""))
            if not user or user.get("id") != secrets.get("owner_id"):
                print("miniapp auth failed: initData len",
                      len(form.get("initData", "")),
                      "user", bool(user), flush=True)
                self._send("<p>دسترسی نداری.</p>", status=403)
                return
            from .config import save_settings
            settings = load_settings()
            action, key = form.get("action", "get"), form.get("key", "")
            if action == "toggle" and isinstance(settings.get(key), bool):
                settings[key] = not settings[key]
                save_settings(settings)
            elif action == "secret" and key in (
                    "anon_bot_token", "group_bot_token"):
                try:
                    token = _json.loads(form.get("value", '""'))
                    if isinstance(token, str) and ":" in token:
                        secrets[key] = token.strip()
                        save_secrets(secrets)
                except Exception:
                    pass
            elif action == "set" and key in settings and key not in (
                    "ai_keys", "profanity_warnings", "pending_cleanup"):
                try:
                    settings[key] = _json.loads(form.get("value", '""'))
                    save_settings(settings)
                except Exception:
                    pass
            safe = {k: v for k, v in settings.items()
                    if k not in ("ai_keys", "clipboard")}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(_json.dumps(safe, ensure_ascii=False).encode())
            return
        if self.path == "/api/toggle":
            import json as _json
            secrets = load_secrets() or {}
            user = verify_init_data(form.get("initData", ""),
                                    secrets.get("bot_token", ""))
            if not user or user.get("id") != secrets.get("owner_id"):
                self._send("<p>دسترسی نداری.</p>", status=403)
                return
            from .config import save_settings
            settings = load_settings()
            key = form.get("key", "")
            if key in settings and isinstance(settings[key], bool):
                settings[key] = not settings[key]
                save_settings(settings)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(_json.dumps(
                {k: v for k, v in settings.items()
                 if isinstance(v, bool)}).encode())
            return
        if self.path == "/self/phone" and self._authed():
            phone = (form.get("cc", "").strip()
                     + form.get("phone", "").strip().lstrip("0"))
            try:
                result = self_send_code(phone)
            except Exception as exc:
                self._send(f"<p class=err>ارسال کد ناموفق بود: "
                           f"{html.escape(str(exc))}</p>"
                           '<p><a href="/">بازگشت</a></p>')
                return
            if result == "already":
                self._send("<p><span class=dot></span>سلف از قبل لاگین است.</p>")
                return
            self._send(
                "<p><b>کد ورود</b></p><p>کدی که توی تلگرامت اومد رو وارد کن:</p>"
                '<form method="post" action="/self/code">'
                '<input id=code name="code" inputmode="numeric" '
                'autocomplete="one-time-code" required>'
                "<button>ورود</button></form>")
            return
        if self.path == "/self/code" and self._authed():
            try:
                result = self_sign_in(form.get("code", "").strip(),
                                      form.get("password") or None)
            except Exception as exc:
                self._send(f"<p class=err>ورود ناموفق بود: "
                           f"{html.escape(str(exc))}</p>"
                           '<p><a href="/">بازگشت</a></p>')
                return
            if result == "password":
                self._send(
                    "<p><b>رمز دومرحله‌ای</b></p>"
                    '<form method="post" action="/self/code">'
                    f'<input type="hidden" name="code" '
                    f'value="{html.escape(form.get("code",""))}">'
                    '<input id=password name="password" type="password" required>'
                    "<button>ورود</button></form>")
                return
            _status_cache.update(at=0, text=None)
            self._send(f"<p><span class=dot></span>لاگین انجام شد: "
                       f"{html.escape(result[3:])}. سلف آماده‌ست.</p>")
            return
        if self.path == "/reset" and self._authed():
            _cancel.set()
            _pending.clear()
            _job.clear()
            _self_pending.clear()
            for name in ("server_secrets.json", "settings.json",
                         "mytelegram_cookies.txt", "self_session.session",
                         "manager_session.session",
                         "self_session.session-journal",
                         "manager_session.session-journal"):
                (DATA_DIR / name).unlink(missing_ok=True)
            self._send("<p><span class=dot></span>همه‌چیز پاک شد. "
                       "برنامه خودش ری‌استارت می‌شه؛ چند ثانیه صبر کن، "
                       "بعد همین صفحه رو رفرش کن و از قدم یک شروع کن.</p>"
                       '<p><a href="/">بازگشت به پنل</a></p>')
            # Exit so the platform restarts us clean (no stale sessions
            # or settings held in memory).
            threading.Timer(1.0, lambda: os._exit(0)).start()
            return
        if self.path == "/setup" and self._authed():
            dev_api = None
            saved = load_secrets() or {}
            if saved.get("api_id") and saved.get("api_hash"):
                dev_api = (saved["api_id"], saved["api_hash"])
            elif os.environ.get("TG_API_ID") and os.environ.get("TG_API_HASH"):
                dev_api = (os.environ["TG_API_ID"], os.environ["TG_API_HASH"])
            clean, errors = validate_setup(form, developer_api=dev_api)
            if errors:
                items = "".join(f"<li>{html.escape(e)}</li>" for e in errors)
                self._send(SETUP_FORM.format(
                    errors=f"<ul style='color:red'>{items}</ul>"), status=400)
                return
            save_secrets(clean)
            self._send("<p><span class=dot></span>ذخیره شد. ربات مدیریت در حال اتصال است؛ "
                       "به ربات پیام بده و /login رو بزن.</p>")
            return
        self._send("<p>یافت نشد.</p>", status=404)


def _resume_creation_retries():
    cookie = DATA_DIR / "mytelegram_cookies.txt"
    if not cookie.exists() or (load_secrets() or {}).get("api_id"):
        return
    def work():
        client = MyTelegramClient(cookie_file=cookie)
        try:
            api_id, api_hash = _create_with_retries(client)
        except Exception as exc:
            if str(exc) != "cancelled":
                _job["wizard"] = {"state": "error", "error": str(exc)}
            return
        secrets = load_secrets() or {}
        secrets.update({"api_id": api_id, "api_hash": api_hash})
        save_secrets(secrets)
        _job["wizard"] = {"state": "done"}
    threading.Thread(target=work, daemon=True).start()


def serve(host="0.0.0.0", port=8080):
    _resume_creation_retries()
    print(f"پنل راه‌اندازی: http://{host}:{port}")
    print(f"توکن راه‌اندازی (فقط همین‌جا دیده می‌شه): {SETUP_TOKEN}")
    ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    serve(port=int(os.environ.get("PORT", "8080")))


# --- Self login by phone + code (own panel only) and Telegram Mini App ---
_self_pending = {}


def _self_client():
    from telethon import TelegramClient
    from .config import SESSION_FILE
    secrets = load_secrets() or {}
    s = load_settings()
    return TelegramClient(str(SESSION_FILE), int(secrets["api_id"]),
                          secrets["api_hash"],
                          device_model=s.get("device_model", "OPPO Reno12"),
                          system_version=s.get("system_version", "Android 14"),
                          app_version=s.get("app_version", "11.2.3"))


def _run(coro):
    import asyncio
    return asyncio.run(coro)


_status_cache = {"at": 0, "text": None}


def self_status():
    """Cached login status for the panel home (checked at most 1/min)."""
    import time
    if time.time() - _status_cache["at"] < 60 and _status_cache["text"]:
        return _status_cache["text"]
    secrets = load_secrets() or {}
    if not secrets.get("api_id"):
        return None
    async def go():
        client = _self_client()
        await client.connect()
        try:
            if await client.is_user_authorized():
                me = await client.get_me()
                return f"لاگین است: {me.first_name} (@{me.username or '—'})"
            return None
        finally:
            await client.disconnect()
    try:
        text = _run(go())
    except Exception:
        text = None
    _status_cache.update(at=time.time(), text=text)
    return text


def self_send_code(phone):
    async def go():
        client = _self_client()
        await client.connect()
        try:
            if await client.is_user_authorized():
                return "already"
            sent = await client.send_code_request(phone)
            _self_pending["phone"] = phone
            _self_pending["hash"] = sent.phone_code_hash
            return "sent"
        finally:
            await client.disconnect()
    return _run(go())


def self_sign_in(code, password=None):
    async def go():
        from telethon.errors import SessionPasswordNeededError
        client = _self_client()
        await client.connect()
        try:
            try:
                await client.sign_in(_self_pending["phone"], code,
                                     phone_code_hash=_self_pending["hash"])
            except SessionPasswordNeededError:
                if not password:
                    return "password"
                await client.sign_in(password=password)
            me = await client.get_me()
            return f"ok:{me.first_name}"
        finally:
            await client.disconnect()
    return _run(go())


def verify_init_data(init_data, bot_token):
    """Validate Telegram Mini App initData (HMAC-SHA256)."""
    import json as _json
    from urllib.parse import parse_qsl
    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received = pairs.pop("hash", "")
    if not received:
        return None
    check = "\n".join(f"{k}={pairs[k]}" for k in sorted(pairs))
    secret = hmac.new(b"WebAppData", bot_token.encode(),
                      hashlib.sha256).digest()
    calc = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calc, received):
        return None
    try:
        return _json.loads(pairs.get("user", "{}"))
    except Exception:
        return None
