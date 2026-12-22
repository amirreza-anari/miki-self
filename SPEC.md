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

## Rexo panel screenshots (2026-12-22, from owner)
- Dashboard: subscription type, connection status, active commands count
  (224), self device name. Modules: پروفایل و فونت، دسترسی، جواب خودکار،
  کامنت‌گذار، دوست/دشمن، قفل‌ها، ربات ناشناس، ربات مدیریت گروه،
  پاسخ سریع، تسک (خودکار)، تبچی (قفل)، گزارشات تبچی (قفل)،
  پاکسازی اکانت، لوکوساز، هوش مصنوعی، تنظیمات، دستورها، کانفیگ، فروشگاه.
  Bottom nav: داشبورد + shortcuts. Web panel is a Telegram Mini App.
- Profile & fonts: first/last name fields; clock placement next to first
  or last name; font pickers per target (نام و فامیل، ساعت نام، بیوگرافی،
  ساعت بیو) and per script (digits, Persian, English) with live preview;
  save button applies to Telegram.
- Outgoing message modes (instant, no save): bold, quote, auto spell
  correction with intensity (کم: فقط غلط املایی / زیاد: غلط تایپی هم)
  and an allowed-words list.
- دسترسی module tabs: سوییچ‌ها، لوکیشن فیک، لیست سکوت، تنظیم کانال، سین.
  Switches (instant toggles): سلف (master), ساعت زنده در نام/بیو, همیشه
  آنلاین, کانال تصادفی پروفایل, سین خودکار پی‌وی/گروه/کانال, پاسخ خودکار
  دستی/هنگام آفلاین/به تگ و ریپلای/با هوش مصنوعی, کامنت‌گذار خودکار,
  ذخیره پیام‌های پاک‌شده, ذخیره پیام‌های ویرایش‌شده, ذخیره خودکار
  زمان‌دارها, ضد فحش, ذخیره استوری مخاطبین, تصحیح خودکار غلط املایی.
- لیست سکوت پی‌وی: per-chat mute list, add/remove, refresh.
- لوکیشن فیک: lat/lon fields, map picker, duration minutes (cap 45),
  custom trigger phrase (ارسال بی‌صدا). Flagged: safe replacement is
  static public-place location / self reminder, not fake live location.
- تنظیم کانال: channel scheduling — destination channel, delay days
  before pinning, auto footer text appended to posts.
- سین خودکار: per-type toggles (PV/group/channel), selective chats list
  (0/100, add via panel or in-chat command), mark-all-read with
  PV/group/channel checkboxes.
- پاک‌شده‌های کانال: watch up to 3 channels; deleted posts (text+media)
  reported into a "پیام‌های پاک‌شده" topic in the reports group; last 100
  posts tracked; media kept by Telegram up to 30 days, downloaded via
  file reference; private channels via invite link.
- ضد فحش: profane PV messages deleted for both sides, warning sent,
  block after 3 warnings; admin-managed word list (36 words default),
  whitelist of exempt people, custom warning text, optional showing the
  deleted text in the warning report.
- جواب خودکار tabs: دستی، آفلاین، تگ، هوش مصنوعی.
  Manual: keyword answers list + "ارتباط با ادمین انسانی" button under
  answers with custom short text. Offline: reply only when offline,
  contacts-only option, answer type (text/...), custom text, active
  time-window option. Tag: auto-reply when tagged/replied to, custom text.
  هوش مصنوعی فروشگاه: AI answers shop PVs from channel posts as knowledge
  (Gemini/GPT/Grok/Claude/DeepSeek), only-when-offline option, admin AI
  settings (model, API keys, knowledge channel, texts, time window,
  human handoff); no API key + knowledge channel = no answers.
- کامنت‌گذار: registered channels list, auto-comment toggle per channel.
  Flagged as-is; safe version comments only under own channel posts.
- دوست/دشمن: people list (friend/enemy/close-friend), auto-reaction and
  auto-reply switches per category (default on), customizable reply texts
  per category, insult-spam text, and "حمله" attack media sets (texts,
  GIFs, stickers, videos). Attack/insult parts flagged; safe replacement
  is insult-free enemy mode (auto-mute, polite boundary reply).
- قفل‌ها: PV locks per message type (sticker, GIF, voice, music, video
  message, video, photo, link) — locked type deleted for both sides;
  forced channel membership before PV (channels, text, whitelist);
  tell-sender-why toggle (max hourly), exceptions list for all locks.
- ربات ناشناس: own BotFather bot as anonymous inbox; messages arrive in
  bot PV with a reply button, answered from there.
- ربات مدیریت گروه: own BotFather bot added as group admin; welcome,
  captcha, filters, anti-spam, warnings, stats; per-group settings.
- پاسخ سریع: keyword/text list management in panel.
- تسک (خودکار): scheduled tasks list, add task.
- تنظیمات tabs: حساب، شخصی‌سازی، امنیت. Personalization: panel theme
  (system/light/dark), command prefix, spam delay (0.7s) and spam cap
  (50) — spam settings flagged, not copied; timezone search.
  Security: change api_id/api_hash, transfer settings to another account
  via code, full settings reset (logs self out), panel password change.
  Account: reports group (link sent to Saved Messages), Telegram account
  connection status, logout.
- پاکسازی اکانت: clear all PV chats, delete all PVs (both-sides option),
  clean bots, leave all channels, leave all groups, with explicit
  irreversibility confirmation; delete my sent messages older than N
  hours; scheduled auto-delete of sent messages older than N hours (24).
- هوش مصنوعی: provider picker (Google Gemini active, no key), model
  picker (gemini-3.8-flash default), up to 5 API keys per provider,
  test-AI button.
- دستورها: searchable command guide, categories, add-alias (+) per command.
  عمومی: .ping .alive .prefix .خاموش .روشن .درباره خطا .ایمیل فیک
  .ساخت فیک .ایمیل فیک من .صندوق ایمیل فیک .menu .help
  پروفایل: .نقل قول .swrite .setfont .بولد .online .افزودن کانال
  .حذف کانال .کانال ها .کانال تصادفی .nameclock .bioclock .setname
  .setbio .setpfp .delpfp .clone .تصحیح
  ابزار: .ai .setaikey .کپی .پیست .کلیپ .فیک .لوکیشن فیک
  .لغو لوکیشن جعلی .قرعه کشی .درگاه .لوگو .متن عکس .کیوار (list continues)
  ابزار (ادامه): .قیمت .کیوار .اسکن .قافیه .فروشگاه .تقویم .مناسبت ها
  .قیمت استارز .قیمت پرمیوم .استارز .calc .time .رمزنگاری .رمزگشایی
  .متن به ورد .متن
  رسانه: .ابشاری .تایپی .موجی .قلبی .تبدیل به ویس .تبدیل به اهنگ .اسکرین
  .کیفیت .افزودن متن .تنظیمات گیف .gif .image .music .dl .ذخیره .آهنگش
  .تگ .cover .عکس به pdf .pdf به عکس .فیلتر .استیکر .پک .tophoto
  .تبدیل به گیف .متن به گیف .گفتار .پخش ویسکال (list continues)
  رسانه (ادامه): .گفتار .پخش ویسکال .ویسکال .گرد .مربع .تغییر صدا .واترمارک
  اطلاعات: .id .my id .whois .chatinfo .save .news .شماره .getpfp
  .تعقیب .لغو تعقیب .لیست تعقیب .سرچ ترب
  ترجمه: .fin .translate .ترجمه .arabic .turkish .russian .chinese
  .german .french .spanish
  آنلاین: .weather .wiki
  اجتماعی: .like .addcc .delcc .ccdelay .listcc .بکاپ گیف .restore
  .بیرون بکش .savestory .spam .q (list continues)
  اجتماعی (ادامه): .stopspam .q .fquick .جواب فوروارد .setfriend
  .setenemy .setbuddy .unrel .reaction .ری اکشن رگباری .ثبت استوری
  .ویس اینوایت .استاپ ویس
  کانال: .تنظیم کانال زمانبندی .تنظیم فوتر کانال .autofooter .زمانبندی کانال
  مدیریت: .ضد فحش .وایت لیست .اتومنش .اتوسین .سین خودکار .سین همه .بکاپ
  .قفل عکس چت .قفل سنجاق .قفل عنوان .قفل ها .دریافت کامنت ها .ربات گروه
  .mute .unmute .سکوت همگانی .حذف سکوت همگانی .mutelist .ban .unban
  .block .unblock .قفل پی وی .وایت لیست استیکر .وایت لیست گیف
  .وایت لیست ویس .وایت لیست موسیقی (list continues)
  مدیریت (ادامه): .وایت لیست ویس/موسیقی/ویدیومسیج/ویدیو/تصویر/لینک/عضویت
  .ریپورت .تگ ادمین .تگ همه
  پاکسازی: .پاکسازی گیف ها/ویدئو ها/عکس ها/ویس ها/فایل ها/ویدئو نوت ها
  .حذف پیام های ارسالی .تایید
  پاسخ خودکار: .offline
  حمله: .حمله (flagged)
  فحش: .فحش بده .فحش کشش کن .فحش رگباری .ناموسی (flagged)
  سرگرمی: .dice .dart .basketball .football .bowling .slot .flip .rand
  .love .fal .joke .shans .fun .fun2 .topmovies .movie
  بازی: .سنگ کاغذ (list continues)
  بازی: .dooz .سنگ کاغذ قیچی .kalame .hokm
  گیت‌هاب: .گیت دانلود .گیت یوزر
  کریپتو: .ترون .چک ولت .ولت .ولت ها .افزودن ولت .حذف ولت .پنل ولت
  تبچی: .پنل تبچی (commands list ends here per screenshots)
- دستگاه سلف: per-account random device identity shown in Telegram
  Devices (e.g. OPPO Reno12, Android 14, app 11.2.3) to make detection
  harder; warns to terminate unknown sessions. Our equivalent: Telethon
  device_model/system_version/app_version parameters, configurable.
