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
