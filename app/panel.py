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
import os
import secrets as pysecrets
import threading
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from .config import load_settings
from .quick_setup import MyTelegramClient
from .secrets_store import (is_configured, load_secrets, save_secrets,
                            validate_setup)

# In-memory wizard state only; the login code itself is never kept.
_pending = {}
_job = {}  # async wizard job: {"state": working|done|error, "error": str}

SETUP_TOKEN = os.environ.get("SETUP_TOKEN") or pysecrets.token_urlsafe(18)


def _cookie_value():
    return hmac.new(SETUP_TOKEN.encode(), b"panel-session",
                    hashlib.sha256).hexdigest()


def check_setup_token(candidate):
    return bool(candidate) and hmac.compare_digest(candidate, SETUP_TOKEN)


PAGE = """<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>راه‌اندازی Miki Self</title><style>
*{{box-sizing:border-box}}body{{margin:0;min-height:100vh;display:flex;
align-items:center;justify-content:center;padding:24px 16px;
font-family:Tahoma,system-ui,sans-serif;line-height:1.9;color:#e8ecf4;
background:radial-gradient(900px 500px at 80% -10%,#2b4c7e,transparent),
linear-gradient(160deg,#0b1220,#101a2e)}}
.card{{width:100%;max-width:520px;background:rgba(255,255,255,.06);
border:1px solid rgba(255,255,255,.12);border-radius:20px;padding:32px 28px;
box-shadow:0 24px 60px rgba(0,0,0,.45);backdrop-filter:blur(8px)}}
h2{{margin:0 0 4px;font-size:26px}}.sub{{color:#9fb0c9;margin:0 0 20px}}
label{{display:block;margin:14px 0 6px;color:#c7d3e8;font-size:14px}}
input{{width:100%;padding:12px 14px;border-radius:12px;font-size:16px;
border:1px solid rgba(255,255,255,.18);background:rgba(0,0,0,.25);
color:#fff;direction:ltr;text-align:left}}
input:focus{{outline:2px solid #4da3ff;border-color:transparent}}
button{{width:100%;margin-top:20px;padding:13px;border:0;border-radius:12px;
font-size:16px;font-weight:700;cursor:pointer;color:#fff;
background:linear-gradient(135deg,#2f9e44,#1971c2)}}
button:hover{{filter:brightness(1.12)}}a{{color:#7cc0ff}}
.note{{background:rgba(77,163,255,.12);border:1px solid rgba(77,163,255,.35);
border-radius:12px;padding:12px 14px;font-size:14px;color:#cfe6ff}}
.err{{background:rgba(255,90,90,.12);border:1px solid rgba(255,90,90,.4);
border-radius:12px;padding:12px 14px;color:#ffd7d7}}
.steps{{display:flex;gap:8px;margin:0 0 18px}}
.steps span{{flex:1;height:6px;border-radius:99px;background:rgba(255,255,255,.15)}}
.steps span.on{{background:linear-gradient(90deg,#2f9e44,#4da3ff)}}
ul{{padding-right:20px}}code{{direction:ltr;unicode-bidi:embed}}
</style></head><body><main class="card">
<h2>Miki Self</h2><p class="sub">راه‌اندازی سلف شخصی تلگرام</p>
{body}</main></body></html>"""

SETUP_FORM = """
<p>۱) توی تلگرام به <b>@BotFather</b> پیام بده و یک ربات مدیریت بساز؛ توکنش رو اینجا بذار.<br>
۲) آیدی عددی خودت رو از <b>@userinfobot</b> بگیر.<br>
۳) برای api_id و api_hash برو به <a href="https://my.telegram.org" target="_blank">my.telegram.org</a>
← API development tools ← یک اپ بساز و مقادیر رو اینجا وارد کن.
کد ورود تلگرامت رو هیچ‌جا وارد نکن؛ لاگین سلف بعداً با اسکن QR از داخل ربات مدیریت انجام می‌شه.</p>
{errors}
<form method="post" action="/setup">
<label>توکن ربات مدیریت<br><input name="bot_token" style="width:100%" required></label><br><br>
<label>آیدی عددی مالک<br><input name="owner_id" style="width:100%" required></label><br><br>
<label>api_id (اگه روی سرور از قبل تنظیم شده، خالی بذار)<br><input name="api_id" style="width:100%"></label><br><br>
<label>api_hash (اگه روی سرور از قبل تنظیم شده، خالی بذار)<br><input name="api_hash" style="width:100%"></label><br><br>
<button type="submit">ذخیره و اتصال ربات</button></form>"""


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
        if not self._authed():
            self._send(
                "<p>توکن راه‌اندازی رو که توی کنسول سرور چاپ شده وارد کن:</p>"
                '<form method="post" action="/auth">'
                '<input name="token" style="width:100%">'
                "<br><br><button>ورود</button></form>")
            return
        if self.path == "/wizard/sending":
            job = _job.get("phone", {})
            if job.get("state") == "working":
                self._send("<p><b>در حال ارسال کد…</b></p>"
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
                "<div class=steps><span class=on></span><span class=on></span><span></span></div>"
                "<p><b>قدم ۲ از ۳ — کد ورود</b></p>"
                "<p>کدی که توی تلگرامت اومد رو وارد کن:</p>"
                '<form method="post" action="/wizard/code">'
                '<input name="code" style="width:100%" required>'
                "<br><br><button>ادامه</button></form>")
            else:
                self._send("<p>در حال انتقال…</p><script>location='/'</script>")
            return
        if self.path == "/wizard/working":
            job = _job.get("wizard", {})
            if job.get("state") == "working":
                self._send("<p><b>در حال ساخت api_id و api_hash…</b></p>"
                           "<p class=note>این مرحله گاهی یک دقیقه طول می‌کشه. "
                           "صفحه خودش تازه می‌شه؛ نبندش.</p>"
                           "<script>setTimeout(()=>location.reload(),3000)</script>")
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
            self._send(
                "<p>✅ ربات مدیریت وصل است. ادامه‌ی کار از داخل رباته: "
                "به ربات مدیریت پیام بده و <b>/login</b> رو بزن تا QR لاگین سلف رو بگیری.</p>"
                f"<ul>{rows}</ul>")
        elif "manual=1" in self.path:
            self._send(SETUP_FORM.format(errors=""))
        elif (load_secrets() or {}).get("api_id"):
            self._send("<p>✅ api_id و api_hash اکانتت آماده و روی همین "
                       "سرور ذخیره شد. حالا ربات مدیریت رو وصل کن:</p>"
                       + SETUP_FORM.format(errors=""))
        else:
            self._send(
                "<div class=steps><span class=on></span><span></span><span></span></div>"
                "<p><b>قدم ۱ از ۳ — شماره موبایل</b></p>"
                "<p class=note>کد ورودت فقط از همین سرور به سایت رسمی "
                "my.telegram.org ارسال می‌شه تا api_id و api_hash "
                "اکانت خودت ساخته بشه؛ ذخیره نمی‌شه و به هیچ ربات یا "
                "شخص دیگه‌ای نمی‌رسه. این صفحه رو فقط با HTTPS یا "
                "روی سرور خودت باز کن.</p>"
                '<form method="post" action="/wizard/phone">'
                '<label>شماره با کد کشور (مثل +98912...)<br>'
                '<input name="phone" style="width:100%" required></label>'
                "<br><br><button>ارسال کد ورود</button></form>"
                '<p><a href="/?manual=1">api_id و api_hash رو خودم دارم، '
                "دستی وارد می‌کنم</a></p>")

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
            phone = form.get("phone", "").strip()
            client = MyTelegramClient()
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
                "<div class=steps><span class=on></span><span class=on></span><span></span></div>"
                "<p><b>قدم ۲ از ۳ — کد ورود</b></p>"
                "<p>کدی که توی تلگرامت اومد رو وارد کن:</p>"
                '<form method="post" action="/wizard/code">'
                '<input name="code" style="width:100%" required>'
                "<br><br><button>ادامه</button></form>")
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
                    api_id, api_hash = client.fetch_or_create_app()
                except Exception as exc:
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
            self._send("<p>✅ ذخیره شد. ربات مدیریت در حال اتصال است؛ "
                       "به ربات پیام بده و /login رو بزن.</p>")
            return
        self._send("<p>یافت نشد.</p>", status=404)


def serve(host="0.0.0.0", port=8080):
    print(f"پنل راه‌اندازی: http://{host}:{port}")
    print(f"توکن راه‌اندازی (فقط همین‌جا دیده می‌شه): {SETUP_TOKEN}")
    ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    serve(port=int(os.environ.get("PORT", "8080")))
