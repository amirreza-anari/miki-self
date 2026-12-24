"""Local quick setup (open source, runs on the user's own machine/server).

The user types their phone number and the Telegram login code into THIS
local program only. The code is sent solely to https://my.telegram.org
(the official endpoint) to fetch/create their own api_id/api_hash, is
never stored or logged, and never goes to any bot or third party.
"""
import http.cookiejar
import json
import re
import secrets as _secrets
import urllib.parse
import urllib.request

BASE = "https://my.telegram.org"


def redact_for_log(text):
    """Strip secrets and personal data before anything reaches a log.

    The my.telegram.org pages echo the account phone number and, on some
    dashboard markups, the api_hash itself. Debug logging of a raw page
    would copy both into the host's console logs, so every page or error
    body passes through here first.
    """
    text = re.sub(r"\b[0-9a-fA-F]{32,}\b", "[redacted]", str(text))
    text = re.sub(r"\+?\d[\d\s\-()]{7,}\d", "[redacted]", text)
    return text


def parse_app_credentials(html_text):
    """Extract (api_id, api_hash) from the /apps page, or (None, None)."""
    id_match = re.search(r'for="app_id"[^>]*>.*?<strong>\s*(\d+)\s*</strong>',
                         html_text, re.S)
    hash_match = re.search(
        r'for="app_hash"[^>]*>.*?<span[^>]*>\s*([0-9a-fA-F]{32})\s*</span>',
        html_text, re.S)
    if id_match and hash_match:
        return int(id_match.group(1)), hash_match.group(1)
    # Fallbacks for markup variations on the same page.
    id_match = re.search(r'app_id[^0-9]{0,80}(\d{5,})', html_text)
    hash_match = re.search(r'app_hash[^0-9a-fA-F]{0,80}([0-9a-fA-F]{32})',
                           html_text)
    if id_match and hash_match:
        return int(id_match.group(1)), hash_match.group(1)
    # New dashboard markup: credentials shown as plain values.
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html_text,
                  flags=re.S | re.I)
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))
    m = re.search(r"api_id\D{0,40}(\d{5,})", text, re.I)
    h = re.search(r"api_hash\D{0,40}([0-9a-fA-F]{32})", text, re.I)
    if m and h:
        return int(m.group(1)), h.group(1)
    # New dashboard: api_id is plain text, api_hash is masked in text
    # but present as an input value. Combine both sources.
    values = re.findall(r'value="([^"]+)"', html_text)
    hashes = [v for v in values if re.fullmatch(r"[0-9a-fA-F]{32}", v)]
    ids = [v for v in values if re.fullmatch(r"\d{5,10}", v)]
    text_id = re.search(r"api_id\D{0,40}(\d{5,})", text, re.I)
    if hashes and (ids or text_id):
        return int(ids[0] if ids else text_id.group(1)), hashes[0]
    # Last resort: a lone 32-hex token plus a lone long number on a page
    # that already lists an existing app.
    if "created" in text and "Credentials" in text:
        hashes = re.findall(r"\b([0-9a-f]{32})\b", text)
        ids = re.findall(r"\b(\d{6,10})\b", text)
        if hashes and ids:
            return int(ids[0]), hashes[0]
    return None, None


def parse_create_form_hash(html_text):
    match = re.search(r'name="hash"\s+value="([^"]+)"', html_text)
    return match.group(1) if match else None


class MyTelegramClient:
    def __init__(self, opener=None, cookie_file=None):
        self.cookie_file = cookie_file
        if cookie_file:
            self.jar = http.cookiejar.MozillaCookieJar(str(cookie_file))
            try:
                self.jar.load(ignore_discard=True, ignore_expires=True)
            except Exception:
                pass
        else:
            self.jar = http.cookiejar.CookieJar()
        self.opener = opener or urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.jar))

    HEADERS = {
        "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                       "AppleWebKit/537.36 (KHTML, like Gecko) "
                       "Chrome/126.0 Safari/537.36"),
        "Accept": "text/html,application/xhtml+xml,application/json",
        "Accept-Language": "en-US,en;q=0.9",
        "Origin": BASE,
        "Referer": BASE + "/auth",
        "X-Requested-With": "XMLHttpRequest",
    }

    def _post(self, path, data, referer=None):
        headers = {**self.HEADERS,
                   "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                   "Accept": "*/*"}
        if referer:
            headers["Referer"] = referer
        request = urllib.request.Request(
            BASE + path,
            data=urllib.parse.urlencode(data).encode(),
            headers=headers)
        try:
            with self.opener.open(request, timeout=20) as response:
                return response.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            body = redact_for_log(exc.read().decode("utf-8", "replace"))[:300]
            raise RuntimeError(
                f"my.telegram.org پاسخ {exc.code} داد: {body}") from exc

    def _get(self, path):
        request = urllib.request.Request(BASE + path, headers=self.HEADERS)
        with self.opener.open(request, timeout=20) as response:
            return response.read().decode("utf-8", "replace")

    def send_code(self, phone):
        phone = re.sub(r"[\s\-()]", "", phone.strip())
        if phone.startswith("00"):
            phone = "+" + phone[2:]
        raw = self._post("/auth/send_password", {"phone": phone})
        try:
            result = json.loads(raw)
        except json.JSONDecodeError:
            raise RuntimeError(
                "پاسخ my.telegram.org قابل خواندن نبود: "
                + redact_for_log(raw)[:300]) from None
        if "random_hash" not in result:
            raise RuntimeError("ارسال کد ناموفق بود: "
                               + redact_for_log(result))
        return result["random_hash"]

    def save_cookies(self):
        if self.cookie_file:
            self.jar.save(ignore_discard=True, ignore_expires=True)
            try:
                import os
                os.chmod(self.cookie_file, 0o600)
            except OSError:
                pass

    def login(self, phone, random_hash, code):
        self._post("/auth/login", {
            "phone": phone, "random_hash": random_hash,
            "password": code, "remember": "1",
        })

    def fetch_or_create_app(self, title="Miki Self", shortname="mikiself"):
        page = self._get("/apps")
        api_id, api_hash = parse_app_credentials(page)
        if api_id:
            return api_id, api_hash
        form_hash = parse_create_form_hash(page)
        if not form_hash:
            raise RuntimeError(
                "صفحه‌ی ساخت اپ پیدا نشد؛ شاید تلگرام موقتاً ساخت اپ رو "
                "محدود کرده. بعداً دوباره تلاش کن یا دستی از my.telegram.org بساز.")
        # Telegram rejects creation with a bare ERROR for many form
        # combinations (reserved words like "Telegram" in fields, URL
        # shape, platform). Rotate clean variants across retries so one
        # rejected combination does not block setup forever.
        suffix = _secrets.token_hex(3)
        variants = [
            {"app_title": "MikiSelf", "app_shortname": "mikiself" + suffix,
             "app_url": "", "app_platform": "desktop",
             "app_desc": "Personal automation tool on my own server."},
            {"app_title": "Miki Self", "app_shortname": "miki" + suffix,
             "app_url": "https://example.com", "app_platform": "other",
             "app_desc": "Personal assistant for my own account."},
            {"app_title": "WorkAssistant" + suffix,
             "app_shortname": "workassistant" + suffix,
             "app_url": "", "app_platform": "android",
             "app_desc": "Personal productivity application."},
            {"app_title": "MyApp" + suffix,
             "app_shortname": "myapp" + suffix,
             "app_url": "https://example.com", "app_platform": "web",
             "app_desc": "Personal application for daily tasks."},
        ]
        import random
        variant = random.choice(variants)
        print(f"ساخت اپ: تلاش با {variant['app_title']} / "
              f"{variant['app_platform']}", flush=True)
        last = self._post("/apps/create",
                          {"hash": form_hash, **variant},
                          referer=BASE + "/apps")
        cleaned0 = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", last,
                          flags=re.S | re.I)
        text0 = re.sub(r"\s+", " ",
                       re.sub(r"<[^>]+>", " ", cleaned0)).strip()
        print(f"پاسخ ساخت اپ: {redact_for_log(text0)[:1500]}", flush=True)
        # Shapes only, never values: a form value can be a credential.
        shapes = [("hex32" if re.fullmatch(r"[0-9a-fA-F]{32}", v)
                   else "num" if v.isdigit() else f"text{len(v)}")
                  for v in re.findall(r'value="([^"]+)"', last)]
        print(f"مقادیر فرم: {shapes[:20]}", flush=True)
        page = self._get("/apps")
        api_id, api_hash = parse_app_credentials(page)
        if api_id:
            return api_id, api_hash
        cleaned = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", last,
                         flags=re.S | re.I)
        alert = re.search(r'class="[^"]*alert[^"]*"[^>]*>(.*?)</div>',
                          cleaned, re.S)
        detail = re.sub(r"<[^>]+>", " ", alert.group(1) if alert else cleaned)
        detail = re.sub(r"\s+", " ", detail).strip()
        if detail.startswith("App configuration"):
            detail = ""
        detail = redact_for_log(detail)[:200]
        raise RuntimeError(
            "اپ ساخته نشد؛ سرور خودش با ترکیب‌های مختلف فرم دوباره تلاش می‌کنه."
            + (f" پاسخ تلگرام: {detail}" if detail else ""))


def main():
    print("راه‌اندازی سریع Miki Self")
    print("کد ورودت فقط به سایت رسمی my.telegram.org ارسال می‌شه، "
          "ذخیره نمی‌شه و به هیچ ربات یا شخص دیگه‌ای نمی‌رسه.\n")
    phone = input("شماره موبایل با کد کشور (مثل +98912...): ").strip()
    client = MyTelegramClient()
    random_hash = client.send_code(phone)
    code = input("کدی که توی تلگرام اومد رو اینجا وارد کن: ").strip()
    client.login(phone, random_hash, code)
    api_id, api_hash = client.fetch_or_create_app()
    print(f"\n✅ api_id و api_hash اکانت خودت آماده شد (api_id: {api_id}).")
    from .secrets_store import load_secrets, save_secrets
    secrets = load_secrets() or {}
    secrets.update({"api_id": api_id, "api_hash": api_hash})
    save_secrets(secrets)
    print("روی همین دستگاه/سرور ذخیره شد. حالا پنل وب رو باز کن و "
          "توکن ربات مدیریت و آیدی خودت رو وارد کن؛ بعد از داخل ربات "
          "با /login سلف رو وصل کن.")


if __name__ == "__main__":
    main()
