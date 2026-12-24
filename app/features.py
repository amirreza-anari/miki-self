"""Pure helpers for Rexo-style features (unit-testable, no Telegram)."""
import ast
import base64
import operator

# --- calculator (safe AST evaluation) ---
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.Pow: operator.pow,
        ast.Mod: operator.mod, ast.USub: operator.neg, ast.UAdd: operator.pos}


def calc(expr):
    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.operand))
        raise ValueError("bad expression")
    result = ev(ast.parse(expr.replace("×", "*").replace("÷", "/"), mode="eval"))
    return int(result) if float(result).is_integer() else round(result, 6)


# --- fancy fonts (unicode maps) ---
_FONTS = {
    "bold": (0x1D400, 0x1D41A, 0x1D7CE),
    "italic": (0x1D434, 0x1D44E, None),
    "mono": (0x1D670, 0x1D68A, 0x1D7F6),
    "double": (0x1D538, 0x1D552, 0x1D7D8),
}


def fancy(text, style="bold"):
    if style not in _FONTS:
        return text
    upper, lower, digit = _FONTS[style]
    out = []
    for ch in text:
        if "A" <= ch <= "Z":
            out.append(chr(upper + ord(ch) - 65))
        elif "a" <= ch <= "z":
            out.append(chr(lower + ord(ch) - 97))
        elif digit and ch.isdigit():
            out.append(chr(digit + int(ch)))
        else:
            out.append(ch)
    return "".join(out)


# --- simple message encryption (XOR + base64, for fun not security) ---
def encrypt(text, key="miki"):
    data = text.encode()
    kb = key.encode()
    return base64.b64encode(bytes(b ^ kb[i % len(kb)]
                                   for i, b in enumerate(data))).decode()


def decrypt(token, key="miki"):
    data = base64.b64decode(token)
    kb = key.encode()
    return bytes(b ^ kb[i % len(kb)] for i, b in enumerate(data)).decode()


# --- anti-profanity ---
DEFAULT_PROFANITY = ["فحش", "کص", "کیر", "جنده", "حرومزاده", "بی‌شرف",
                     "گوه", "عن", "مادرجنده", "خارکصده"]


def contains_profanity(text, words=None):
    if not text:
        return False
    lowered = text.lower()
    return any(w and w.lower() in lowered
               for w in (words or DEFAULT_PROFANITY))


# --- PV locks: message kind detection from Telethon message flags ---
def message_kind(msg):
    if getattr(msg, "sticker", None):
        return "sticker"
    if getattr(msg, "gif", None):
        return "gif"
    if getattr(msg, "voice", None):
        return "voice"
    if getattr(msg, "audio", None):
        return "music"
    if getattr(msg, "video_note", None):
        return "video_note"
    if getattr(msg, "video", None):
        return "video"
    if getattr(msg, "photo", None):
        return "photo"
    text = getattr(msg, "raw_text", "") or ""
    if "http://" in text or "https://" in text or "t.me/" in text:
        return "link"
    return "text"

# --- fonts for digits / Persian decoration ---
_DIGIT_FONTS = {"normal": "0123456789", "bold": "𝟎𝟏𝟐𝟑𝟒𝟓𝟔𝟕𝟖𝟗",
                "mono": "𝟶𝟷𝟸𝟹𝟺𝟻𝟼𝟽𝟾𝟿", "double": "𝟘𝟙𝟚𝟛𝟜𝟝𝟞𝟟𝟠𝟡",
                "fa": "۰۱۲۳۴۵۶۷۸۹", "circle": "⓪①②③④⑤⑥⑦⑧⑨"}

def font_digits(text, style="normal"):
    table = _DIGIT_FONTS.get(style)
    if not table or style == "normal":
        return text
    return "".join(table[int(c)] if c.isdigit() else c for c in text)

def apply_font(text, style="normal"):
    if style in _DIGIT_FONTS:
        return font_digits(text, style)
    return fancy(text, style)

# --- spell fix (common Persian typos, intensity-aware) ---
_SPELL = {"میخام": "می‌خوام", "نمیخام": "نمی‌خوام", "میشه": "می‌شه",
          "نمیشه": "نمی‌شه", "هستش": "هست", "چطوریی": "چطوری",
          "سلامم": "سلام", "خدافظ": "خداحافظ", "مرسیی": "مرسی",
          "باشهه": "باشه", "اره": "آره", "انشالله": "ان‌شاءالله"}

def spell_fix(text, intensity="low", allowed=None):
    allowed = set(allowed or [])
    out = []
    for word in text.split(" "):
        if word in allowed:
            out.append(word); continue
        fixed = _SPELL.get(word, word)
        if intensity == "high":
            # collapse 3+ repeated letters (typing slips)
            import re
            fixed = re.sub(r"(.)\1{2,}", r"\1", fixed)
        out.append(fixed)
    return " ".join(out)

# --- send animations: frames to edit through ---
def animation_frames(text, kind):
    if kind == "typing":
        return [text[:i] for i in range(1, len(text) + 1)]
    if kind == "wave":
        return [text, "〰️ " + text, text + " 〰️", text]
    if kind == "heart":
        return ["❤️", "❤️❤️", text + " ❤️"]
    if kind == "waterfall":
        return ["\n".join(text[:i]) for i in range(1, len(text) + 1)]
    return [text]

# --- games logic ---
def dooz_winner(board):
    lines = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
    for a,b,c in lines:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    return "draw" if all(board) else None

def dooz_board_text(board):
    cells = [c or str(i+1) for i, c in enumerate(board)]
    return "\n".join(" | ".join(cells[i:i+3]) for i in (0,3,6))

def rps_result(mine, theirs):
    beats = {"سنگ": "قیچی", "کاغذ": "سنگ", "قیچی": "کاغذ"}
    if mine == theirs: return "مساوی"
    return "بردی" if beats[mine] == theirs else "باختی"

OCCASIONS = ["نوروز: ۱ فروردین", "روز طبیعت: ۱۳ فروردین",
             "روز معلم: ۱۲ اردیبهشت", "یلدا: ۳۰ آذر",
             "چهارشنبه‌سوری: آخرین سه‌شنبه سال"]

def in_time_window(window, hour):
    """window '22-7' style; empty = always."""
    if not window or "-" not in str(window):
        return True
    try:
        start, end = (int(x) for x in str(window).split("-", 1))
    except ValueError:
        return True
    return start <= hour < end if start < end else hour >= start or hour < end
