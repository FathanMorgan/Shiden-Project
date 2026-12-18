"""Kirim ringkasan hasil cek ke Telegram (sendMessage) plus data lengkap sebagai report.json (sendDocument).

Semua URL dan domain di pesan di-defang (hxxp, [.]) supaya tidak terbuka tidak sengaja dari HP.
Kegagalan kirim hanya dicatat di log, tidak pernah membuat request pengguna gagal.
"""

import json
import logging
import re
from datetime import datetime

import httpx

from app.config import settings
from app.services.domain_age import _registered
from app.services.extractor import _BARE_RE, _IPV4_RE, _URL_RE, _host
from app.services.virustotal import _normalize

log = logging.getLogger(__name__)

API = "https://api.telegram.org/bot{token}/{method}"
MAX_LEN = 4096
KANJI = {"Aman": "安全", "Waspada": "注意", "Bahaya": "危険"}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
KINDS = {"text": "teks", "link": "link", "ip": "IP", "subdomain": "subdomain", "decode": "decode", "image": "screenshot", "eml": "email"}


def defang(value: str) -> str:
    """https://a.b -> hxxps://a[.]b"""
    return re.sub(r"http", "hxxp", value, flags=re.I).replace(".", "[.]")


def defang_text(text: str) -> str:
    """Defang setiap URL, domain, dan IP di dalam teks bebas; teks lain dibiarkan."""
    text = _URL_RE.sub(lambda m: defang(m.group()), text)
    text = _BARE_RE.sub(lambda m: defang(m.group()), text)
    return _IPV4_RE.sub(lambda m: defang(m.group()), text)


def _url_line(url: str, rep: dict) -> str:
    vt = next((r for r in rep.get("virustotal", []) if r.get("url") == _normalize(url)), {})
    if "malicious" in vt:
        parts = [f"VT {vt['malicious']}/{vt['total']}"]
    else:
        parts = ["VT tidak ditemukan" if vt.get("found") is False else "VT -"]
    gsb = rep.get("safebrowsing", {})
    parts.append("Safe Browsing: " + ("-" if "matches" not in gsb else "cocok" if url in gsb["matches"] else "tidak cocok"))
    age = next((d for d in rep.get("domain_age", []) if d.get("domain") == _registered(_host(url))), {})
    if "age_days" in age:
        parts.append(f"umur domain {age['age_days']} hari")
    return " · ".join(parts)


def _ip_line(ip: str, rep: dict) -> str:
    """VT + GeoIP satu IP, misalnya "VT 3/94 · ID · AS7713 Telkom". Kosong kalau tidak ada yang bisa ditampilkan."""
    vt = next((v for v in rep.get("virustotal_ip", []) if v.get("ip") == ip), {})
    if "malicious" in vt:
        geo = [vt.get("country", ""), f"AS{vt['asn']} {vt.get('as_owner', '')}".strip() if vt.get("asn") else ""]
        return " · ".join(filter(None, [f"VT {vt['malicious']}/{vt['total']}", *geo]))
    return "VT belum ada data" if vt.get("found") is False else ""


def format_message(r: dict) -> str:
    """Ringkasan Telegram sesuai contoh di docs/ROADMAP.md, maksimal 4096 karakter."""
    t = datetime.fromisoformat(r["time"])
    lines = [
        f"⚡ SHIDEN 紫電 · {KANJI[r['label']]} {r['label'].upper()} (skor {r['score']})",
        f"{t.day} {MONTHS[t.month - 1]} {t.year} {t:%H:%M}",
        f"Input: {KINDS.get(r['input']['kind'], r['input']['kind'])}",
        "",
        "IOC:",
    ]
    start = len(lines)
    iocs = r["iocs"]
    checked = iocs["urls"][:3]
    for url in iocs["urls"]:
        lines.append(f"- {defang(url)}")
        if url in checked:
            lines.append(f"  {_url_line(url, r['reputation'])}")
    url_hosts = {_host(u) for u in iocs["urls"]}
    for ip in iocs["ips"]:
        info = _ip_line(ip, r["reputation"])
        if ip in url_hosts and not info:
            continue  # IP sudah tampil sebagai host link di atas
        lines.append(f"- IP: {defang(ip)}")
        if info:
            lines.append(f"  {defang_text(info)}")  # nama pemilik jaringan bisa berupa domain
    for a in (r.get("email") or {}).get("attachments", []):
        lines.append(f"- File: {defang_text(a['filename'])} (SHA-256 {a['sha256'][:4]}…)")
    if len(lines) == start:
        lines.append("- tidak ada")

    ai = r["ai"]
    if ai.get("skipped"):
        lines += ["", "AI: tidak dipakai (tab Subdomain)"]
    else:
        lines += ["", f"AI: tidak tersedia ({ai['error']})" if "error" in ai else f"AI: {ai['scam_type']}. {' '.join(ai['reasons'][:1])}"]
    inp = r["input"]
    if inp.get("text"):
        excerpt = inp["text"][:120] + ("…" if len(inp["text"]) > 120 else "")
        lines.append(f'Teks: "{defang_text(excerpt)}"')
    if email := r.get("email"):
        auth = " ".join(f"{k}={v}" for k, v in email["auth"].items()) or "tidak ada"
        lines.append(f"Email: {defang_text(email['from'])} · {defang_text(email['subject'])} · {auth}")
    if inp.get("filename"):
        lines.append(f"File: {defang_text(inp['filename'])}")
    lines += ["", "📎 report.json"]

    msg = "\n".join(lines)
    return msg if len(msg) <= MAX_LEN else msg[: MAX_LEN - 1] + "…"


async def send(result: dict, client: httpx.AsyncClient | None = None) -> bool:
    """Kirim pesan lalu report.json. Kembalikan True kalau keduanya terkirim. Tidak pernah raise."""
    token = settings.telegram_bot_token.get_secret_value()
    chat = settings.telegram_chat_id
    if not token or not chat:
        log.warning("Telegram dilewati: TELEGRAM_BOT_TOKEN atau TELEGRAM_CHAT_ID belum diisi")
        return False

    report = json.dumps(result, ensure_ascii=False, indent=2).encode()
    try:
        async with client or httpx.AsyncClient(timeout=15) as c:
            r = await c.post(API.format(token=token, method="sendMessage"), json={"chat_id": chat, "text": format_message(result)})
            r.raise_for_status()
            r = await c.post(
                API.format(token=token, method="sendDocument"),
                data={"chat_id": chat},
                files={"document": ("report.json", report, "application/json")},
            )
            r.raise_for_status()
    except httpx.HTTPError as e:
        # Jangan log URL request: token bot ada di path.
        status = e.response.status_code if isinstance(e, httpx.HTTPStatusError) else ""
        log.warning("Telegram gagal: %s %s", type(e).__name__, status)
        return False
    except Exception:  # background task: error apa pun cukup dicatat
        log.exception("Telegram gagal")
        return False
    return True
