"""Klien Google Safe Browsing Lookup API v4.

Hanya mengirim URL ke Google, tidak pernah membuka URL itu sendiri.
Hasil wajib ditampilkan dengan atribusi "Advisory provided by Google".
"""

import logging

import httpx

from app.config import settings

log = logging.getLogger(__name__)

API = "https://safebrowsing.googleapis.com/v4/threatMatches:find"
THREAT_TYPES = ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE", "POTENTIALLY_HARMFUL_APPLICATION"]


async def check_urls(urls: list[str], client: httpx.AsyncClient | None = None) -> dict:
    """Kembalikan {"matches": {url: [threatType, ...]}} atau {"error": ...}. Tidak pernah raise."""
    if not urls:
        return {"matches": {}}
    key = settings.gsb_api_key.get_secret_value()
    if not key:
        return {"error": "GSB_API_KEY belum diisi"}

    body = {
        "client": {"clientId": "shiden", "clientVersion": "0.1"},
        "threatInfo": {
            "threatTypes": THREAT_TYPES,
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": u} for u in urls],
        },
    }
    try:
        async with client or httpx.AsyncClient() as c:
            r = await c.post(API, params={"key": key}, json=body, timeout=15)
        r.raise_for_status()
    except httpx.HTTPError as e:
        # Jangan log URL request: berisi API key di query string.
        log.warning("Safe Browsing gagal: %s", type(e).__name__)
        return {"error": "Safe Browsing tidak bisa dihubungi"}

    matches: dict[str, list[str]] = {}
    for m in r.json().get("matches", []):
        matches.setdefault(m["threat"]["url"], []).append(m["threatType"])
    return {"matches": matches}
