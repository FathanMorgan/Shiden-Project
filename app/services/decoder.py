"""Buka teks tersandi (URL encoding, hex, Base64), berlapis sampai 3 lapis.

Hanya parsing string, tanpa panggilan jaringan. Satu lapis diterima hanya kalau hasilnya teks UTF-8 yang terbaca,
supaya teks biasa yang kebetulan lolos sebagai Base64 tidak berubah jadi sampah.
"""

import base64
import binascii
import re
from urllib.parse import unquote_to_bytes

MAX_LAYERS = 3
MAX_CHARS = 10_000
MIN_READABLE = 0.9
MIN_ASCII = 0.5  # hasil acak dari kata pendek cenderung huruf non-Latin, misalnya "y袚ɟ"


def _url(s: str) -> bytes | None:
    if not re.search(r"%[0-9A-Fa-f]{2}", s):
        return None
    # "+" berarti spasi di teks form, tapi di link bisa tanda plus asli.
    return unquote_to_bytes(s if s.lower().startswith("http") else s.replace("+", " "))


def _hex(s: str) -> bytes | None:
    marked = re.search(r"0[xX]|\\x", s)
    s = re.sub(r"\s|[:,]|\\x|0[xX]", "", s)  # 48 65, 48:65, \x48\x65, 0x48 0x65, 0x48,0x65
    if not marked and s.isdigit():  # tanggal atau nomor seperti 20242025 atau 0812 3456, bukan hex
        return None
    if len(s) % 2 or not re.fullmatch(r"[0-9a-fA-F]{8,}", s):
        return None
    return bytes.fromhex(s)


def _base64(s: str) -> bytes | None:
    s = re.sub(r"[\r\n]", "", s)  # hanya pindah baris: kalimat berspasi bukan Base64
    if not re.fullmatch(r"[A-Za-z0-9+/_-]{8,}={0,2}", s):
        return None
    s = s.rstrip("=").replace("-", "+").replace("_", "/")
    try:
        return base64.b64decode(s + "=" * (-len(s) % 4), validate=True)
    except (binascii.Error, ValueError):
        return None


def _readable(data: bytes | None) -> str | None:
    """Teks UTF-8 tidak kosong, minimal 90% bisa dicetak dan minimal 50% ASCII, atau None."""
    try:
        text = (data or b"").decode("utf-8")
    except UnicodeDecodeError:
        return None
    if not text.strip():
        return None
    ok = sum(ch.isprintable() or ch in "\n\r\t" for ch in text)
    ascii_ = sum(ch.isascii() for ch in text)
    return text if ok / len(text) >= MIN_READABLE and ascii_ / len(text) >= MIN_ASCII else None


_DECODERS = (("URL encoding", _url), ("Hex", _hex), ("Base64", _base64))


def decode(text: str) -> dict:
    """{"steps": ["Base64", ...], "text": hasil}. steps kosong berarti tidak ada encoding yang dikenali."""
    text, steps = text.strip(), []
    while len(steps) < MAX_LAYERS:
        for name, fn in _DECODERS:
            out = _readable(fn(text))
            if out is not None:
                text = out.strip()
                steps.append(name)
                break
        else:
            break
    return {"steps": steps, "text": text[:MAX_CHARS]}
