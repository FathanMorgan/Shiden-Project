"""Samarkan data pribadi sebelum teks dikirim ke Gemini dan sebelum hasil dikirim ke Telegram.

Yang disamarkan: alamat email, nomor HP, NIK (16 digit), dan nomor rekening (10-15 digit).
URL dan domain dibiarkan utuh karena itu IOC yang perlu dicek dan dibaca AI.
Domain email juga dibiarkan (`[EMAIL]@bank-palsu.xyz`): yang pribadi adalah nama akunnya,
sedangkan domain pengirim adalah sinyal phishing.
"""

import re

from app.services.extractor import _BARE_RE, _URL_RE

# Bagian teks yang tidak disentuh: URL dan domain.
_KEEP_RE = re.compile(f"{_URL_RE.pattern}|{_BARE_RE.pattern}", re.IGNORECASE)

_RULES = [
    (re.compile(r"[\w.+-]+@((?:[\w-]+\.)+[a-z]{2,63})\b", re.IGNORECASE), r"[EMAIL]@\1"),
    # 08xx / +62 8xx / 62 8xx, boleh dipisah spasi, titik, atau strip: 0812-3456-7890.
    (re.compile(r"(?<![\w+])(?:\+?62[ .-]?|0)8\d(?:[ .-]?\d){6,11}(?![\w])"), "[NOMOR_HP]"),
    (re.compile(r"(?<![\w.])\d{16}(?![\w.])"), "[NIK]"),
    # Dijalankan setelah NIK. Titik tidak dipakai sebagai pemisah supaya nominal "1.500.000" aman.
    (re.compile(r"(?<![\w.])\d(?:[ -]?\d){9,14}(?![\w.])"), "[REKENING]"),
]


def _scrub(text: str) -> str:
    for pattern, token in _RULES:
        text = pattern.sub(token, text)
    return text


def redact(text: str) -> str:
    """Ganti data pribadi dengan token, kecuali di dalam URL dan domain."""
    out, pos = [], 0
    for m in _KEEP_RE.finditer(text):
        out += [_scrub(text[pos : m.start()]), m.group()]
        pos = m.end()
    return "".join(out) + _scrub(text[pos:])


def redact_deep(obj):
    """redact() untuk setiap string di dalam dict/list, misalnya seluruh hasil cek sebelum ke Telegram."""
    if isinstance(obj, str):
        return redact(obj)
    if isinstance(obj, dict):
        return {k: redact_deep(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact_deep(v) for v in obj]
    return obj
