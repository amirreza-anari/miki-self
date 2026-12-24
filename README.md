<div align="center">

<img src="assets/logo.png?v=2" alt="Miki Self" width="160">

# Miki Self

**An open-source Telegram self that runs on your own server, for your own account.**

No subscription, no middleman server, nothing shared between users.
Everyone deploys their own copy — your api_id, session, settings and management bot are all yours.

[![Docker image](https://img.shields.io/badge/ghcr.io-miki--self-blue?logo=docker)](https://github.com/amirreza-anari/miki-self/pkgs/container/miki-self)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue?logo=python)](https://www.python.org)

<p><b>English</b> · <a href="README.fa.md">فارسی</a></p>

</div>

---

## Why Miki Self?

Ready-made Telegram "self" services run on their owner's server. Your account session sits on someone else's machine, and they can cut you off or raise the price whenever they like. Miki Self is the opposite: the code is open source, it runs on your server, and nobody but you has access to your account.

Setup is built for non-technical users: deploy it, open the server address, and walk through a three-step wizard. No SSH, no terminal, no trip to my.telegram.org.

## Features

- **Always online** — keeps your account's online status up
- **Clock in name and bio** — a live Tehran clock in your last name or bio
- **Auto-seen** — incoming messages are marked read automatically
- **Offline reply** — answers messages with your text while you're away, with a per-chat anti-spam cooldown
- **Quick reply** — type a keyword, your prepared text is sent
- **Quick forward** — reply to a message with a keyword to forward it to a chosen destination
- **Scheduled tasks** — send a message or run a command at a set time, once or recurring
- **Kill switch** — one command stops everything
- **Management bot** — toggle every feature from inline buttons inside Telegram
- **Mini App panel** — the same switches inside Telegram, from the management bot
- **Anti-profanity and PV locks** — warn/block repeat offenders, lock message types in private chats
- **Friend/enemy/buddy lists** — automatic reactions and replies per category
- **Manual and tag replies** — keyword answers and a reply when you're mentioned
- **AI with your own key** — `.ai` answers and shop auto-reply with your own Gemini key
- **Media tools** — sticker/photo/PDF conversion, filters, watermark, round video, link and song download
- **Utilities** — calculator, QR, encryption, translation, weather, Wikipedia, currency, GitHub and Tron wallet checks
- **Games and fun** — dice, darts, basketball, football, bowling, slots, coin flip, jokes, fortune
- **Group tools** — tag admins, mute/ban/block, cleanup, backup and restore
- **Anonymous and group bots** — your own BotFather bots for an anonymous inbox and group moderation
- **Custom prefix and command names** — the default prefix is `.` and it's changeable

Commands work in any chat; you just type them yourself:

```
.منو        command menu
.راهنما     full help
.وضعیت      feature status
.خاموش      stop everything
.روشن       start again
```

## Quick start

### 1. Deploy

The ready-made Docker image is the simplest path:

```bash
docker run -d --name miki-self \
  -p 8080:8080 \
  -v miki-self-data:/app/data \
  -e SETUP_TOKEN=choose-your-own-token \
  ghcr.io/amirreza-anari/miki-self:latest
```

It works the same on cloud platforms with this image — set port `8080`, a data folder at `/app/data`, and the `SETUP_TOKEN` variable. Ready-made files for Render and Fly.io are in the repo (`render.yaml`, `fly.toml`), plus `docker-compose.caddy.yml` for a personal server with a domain and automatic HTTPS.

### 2. Complete the wizard

Open the server address and enter your setup token. Then three steps:

1. **Phone number** of your Telegram account
2. **Login code** — the server connects directly to the official my.telegram.org and creates your own api_id and api_hash. If Telegram temporarily rejects app creation, the server retries by itself every 10 minutes until it succeeds; you don't need to do anything.
3. **Management bot** — the token of a bot you created with @BotFather, and your numeric Telegram ID

### 3. Log in

Log the self in from the panel with your phone number and the code Telegram sends you — it works entirely from your phone. A QR login from the management bot (`/login`) is also available if you have a second device. The panel always shows the current login status, and a full-reset button wipes everything for a clean start.

## Security, plainly

- Your login code goes only from your own server to the official my.telegram.org. It is never stored and never reaches any bot or third party.
- Logs are redacted: phone numbers and long hex values (such as an api_hash) are stripped before anything is written to the server log.
- There is no shared api_id or session between users; every install is fully independent.
- The setup panel is protected by a token you choose, and the code step only works over HTTPS or a local connection.
- Official releases come only from this repo. A copy from elsewhere that asks for your login code is most likely an account-theft tool.

## An honest warning

A "self" is a program that logs into Telegram as your personal account. Telegram may restrict personal-account automation, especially anything that looks like spam. Miki Self has no spam, mass-advertising or impersonation features, and never will. Test it first on a secondary account, not your main one.

## Development

```bash
git clone https://github.com/amirreza-anari/miki-self
cd miki-self
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests
.venv/bin/python -m app.run_all
```

Project layout:

```
app/
  core.py         command logic and settings
  main.py         the self runtime (Telethon)
  manager.py      management bot
  panel.py        web panel and setup wizard
  quick_setup.py  api_id/api_hash creation via my.telegram.org
  run_all.py      single entry point
tests/            unit tests
```

## Project status

The full feature set above is in: setup wizard with automatic api_id/api_hash creation, phone-code and QR self login, management bot, Mini App panel, and the command set. Spam, harassment and impersonation features are intentionally not included — safe replacements are provided instead.

## License

[MIT](LICENSE) — use, change and share freely, keeping the copyright notice.
