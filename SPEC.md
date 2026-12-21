# Telegram Self — build spec (from Rexo Self public inventory, 2026-12-22)

Source: public channel @RexoSelf, post 15 feature list + all posts Jul 5–Dec 21,
read read-only via public preview. No login/bot start/message/join was done.
Their list: 82 self items (numbering jumps 70→80, 88→99) + 8 tabchi items,
plus later update-post features. In-bot menus/help/current prices unverified
(not public). Prices seen in channel: permanent self 70 Stars (Sep 29),
permanent tabchi 70 Stars + 3-day free test (Aug 26), payment-gateway
intermediary fee 15%, wallet min top-up 20,000 toman, VPN 3,000 toman/GB.

## Feature groups to build (our own implementation)

### Core engine
- Userbot login (MTProto), command prefix customizable (default "."), command
  aliases, custom/renamed commands, reset commands
- .منو quick on/off menu; web control panel; settings backup/restore
- Reports group on the account, split into topics by content type
- Scheduled tasks: send a set text to a set chat on a schedule
- Kill switch (self on/off), restart, help command

### AI
- Ask AI in any chat; AI auto-reply to incoming messages (optionally based on
  own channel content); offline auto-reply (Premium-style); smart-chat mode;
  custom reply when tagged/mentioned

### Account presence & profile
- Always-online; clock next to name and/or in bio; custom font for name and
  outgoing messages; message-send animations (4 types); auto-mention/quote
  own outgoing messages; auto-seen (two list entries); auto-reaction for
  friend/enemy lists; friend/enemy/close-friend lists with custom texts
- Story posting by command; delete all own sent messages; bulk-leave/delete
  groups/channels/bots (selectable); quick-reply and quick-forward by keyword

### Chat tools
- Backup a 1:1 chat's messages; backup GIFs; backup stickers; show deleted
  messages; save timed photos; mute a user in PV without blocking; lottery/
  giveaway in group/channel; like/poll with colored buttons; account info;
  chat info; GitHub user info; Tron hash check

### Media & files
- Download: YouTube, Instagram, TikTok, SoundCloud, Pinterest, Telegram
  stories, GitHub; song search (by title/video/link/audio snippet); rename
  song, change cover; voice↔song conversion; voice changer; TTS voice
  creation; voice-to-text
- GIF: add text, full settings (color/font), search+send GIF/photo/song,
  text/sticker→GIF, sticker↔GIF; photo↔PDF; photo filters; video↔round
  video message; watermark media; photo↔sticker; text→Word; OCR text from photo

### Utilities
- QR create + scan; graphical calculator; world clock/time by country;
  message encrypt/decrypt; translation fa↔en/ar/tr/ru/zh/de/fr/es; weather;
  Wikipedia search; currency prices; entertainment section (10 items) and
  games (Dooz/tic-tac-toe, rock-paper-scissors, word game, Hokm)

### Group management
- Tag admins; mute admins/channel members; mute all group members; ban,
  warn, locks, cleanup commands; auto-leave muted groups

## Flagged: will NOT copy as-is (spam / harassment / impersonation / fraud risk)
- Tabchi auto-advertising to groups/linkdoni/contacts/PVs, banner forwarding,
  auto-join for ads, member extraction and mass-adding members
- Spam (text/media, any count/interval), auto-commenter under posts,
  tag-all-members, mass-invite to voice chat, mass report with counts
- فحش‌کش (insult-spam commands)
- Copy another user's profile onto own account; fake live location; fake
  personal info; fake email inbox; find profile by phone number
- Auto-mining other bots' coins; random sticker sending to chats
- Payment gateway via intermediary, VPN-config selling, Gemini account selling
  (their business services, not self features)
Safer equivalents can be discussed per item (e.g. scheduled post only to own
channel/groups he admins; announcement to opted-in contacts).

## Safe replacements (agreed direction 2026-12-22, his request)
- 31 tag-all-members → tag admins only, or mention an opt-in list he maintains
- 35 copy another's profile → own profile presets: save/restore/switch his own
  name/bio/photo sets (e.g. work vs personal)
- 39 auto-commenter → auto-comment only under his own channel's posts;
  elsewhere, draft a comment for his approval
- 42 spam → capped repeat/reminder series to his own Saved Messages or a
  group he admins, with a hard count limit
- 46 mass voice-chat invite → send invite link to an opt-in list, or invite a
  small hand-picked set after his confirmation
- 47 fake personal info → clearly-labelled fictional test data for form/app
  testing only
- 48 fake live location → share a public place's static location, or a
  location reminder to himself
- 57 find profile by phone → look up public info by username; check whether a
  number is already in his own contacts
- 80 payment gateway → payment link/invoice from his own official gateway
  merchant account, in his own name
- 85 auto-mine other bots → scheduled tasks/reminders for his own bots and
  chats; claim reminders instead of automated claiming
- 86 media spam → scheduled media posts to his own channel; album sending
- 87 insult mode → enemy mode without insults: auto-mute, polite boundary
  auto-reply, block/report shortcuts
- 88 fake email → manage his own email aliases/inboxes for signups he owns
- 99 track a person → change alerts for his own account and channels/groups
  he admins; new-post alerts for public channels he follows
- Tabchi 1/4 ads to groups/forwarding → scheduled posts/forwards only to his
  own channels and groups he admins
- Tabchi 2 auto-comment → same as 39 above
- Tabchi 5 ads to contacts/PVs → broadcast only to opted-in subscribers via
  his own bot, with unsubscribe
- Tabchi 7 random sticker → random sticker on command in his own chats

## Management bot + web setup panel (his request 2026-12-22)
Like Rexo, the self ships with a management bot. Deployment flow he wants:
deploy on a server → open the server address → web panel takes the bot
connection info → bot connects → everything else is managed from the bot.

Safe version of that flow (Rexo's phone-number + login-code-in-bot flow is
NOT copied — a login code sent to a bot is full account access):
1. Server starts with a one-time setup token printed in the server console.
2. Web panel (setup token required, HTTPS) asks for: management bot token
   (from @BotFather), owner Telegram user ID, api_id/api_hash (he creates
   them at my.telegram.org himself; panel links and guides, never logs in
   for him and never receives a Telegram login code).
3. Panel validates the bot token, stores secrets server-side only, starts
   the management bot; bot answers only the owner ID.
4. Self login from the bot/panel via QR code: panel/bot shows a QR, he scans
   it in Telegram (Settings → Devices → Link Desktop Device). No phone
   number or login code is typed into the bot. 2FA password, if set, is
   entered by him in the panel over HTTPS only.
5. After login, all feature toggles/settings live in the management bot
   (inline menus) and mirror in the web panel.

## Build phases
1. Core: login flow he runs himself, prefix/commands, menu, settings store,
   reports group, kill switch, always-online, clock, auto-seen, quick reply/
   forward, offline auto-reply, scheduled tasks.
2. AI auto-reply + ask-AI (needs an AI provider key he approves).
3. Media/utilities modules (downloaders, converters, QR, calculator, weather,
   currency, translation, OCR, TTS/STT).
4. Group management + entertainment/games + web panel.

## External access needed (explain + approval before each, per his rule)
- PyPI downloads: Telethon (MTProto client) and later module deps
  (yt-dlp etc.). Nothing of his is sent; packages come to this computer.
- my.telegram.org: he creates api_id/api_hash himself; keys stay local.
- Telegram servers: login with his phone + code he enters himself (never in
  chat); session file stored locally only.
- Later, per module: AI provider (message text sent), weather/currency/
  translation/Wikipedia APIs (query text sent), download sources (URL sent).
- Hosting: runs on this computer first; always-on hosting decided later.
