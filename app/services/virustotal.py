"""Klien VirusTotal API v3 untuk reputasi URL.

Hanya mengirim URL ke VirusTotal, tidak pernah membuka URL itu sendiri.
Public API dibatasi 4 request/menit, jadi hasil di-cache 1 jam dan satu cek maksimal 3 URL.
"""

import base64
import logging
import time

import httpx

from app.config import settings

log = logging.getLogger(__name__)

API = "https://www.virustotal.com/api/v3/urls/"
MAX_URLS = 3
CACHE_TTL = 3600

# shortcut: cache di memori proses, hilang saat restart; ganti ke Redis kalau worker lebih dari satu.
_cache: dict[str, tuple[float, dict]] = {}


def _normalize(url: str) -> str:
    return url if url.lower().startswith(("http://", "https://")) else "http://" + url


def _url_id(url: str) -> str:
    return base64.urlsafe_b64encode(url.encode()).decode().rstrip("=")


async def _check_one(client: httpx.AsyncClient, url: str, key: str) -> dict:
    url = _normalize(url)
    hit = _cache.get(url)
    if hit and time.monotonic() - hit[0] < CACHE_TTL:
        return hit[1]

    try:
        r = await client.get(API + _url_id(url), headers={"x-apikey": key}, timeout=15)
    except httpx.HTTPError as e:
        log.warning("VirusTotal gagal untuk %s: %s", url, e)
        return {"url": url, "error": "VirusTotal tidak bisa dihubungi"}

    if r.status_code == 404:
        result = {"url": url, "found": False}
    elif r.status_code == 200:
        stats = r.json()["data"]["attributes"].get("last_analysis_stats", {})
        result = {
            "url": url,
            "found": True,
            "malicious": stats.get("malicious", 0),
            "suspicious": stats.get("suspicious", 0),
            "total": sum(stats.values()),
        }
    else:
        # 429 (kuota habis) dan error lain tidak di-cache supaya bisa dicoba lagi.
        log.warning("VirusTotal status %s untuk %s", r.status_code, url)
        return {"url": url, "error": f"VirusTotal status {r.status_code}"}

    _cache[url] = (time.monotonic(), result)
    return result


async def check_urls(urls: list[str], client: httpx.AsyncClient | None = None) -> list[dict]:
    """Cek maksimal 3 URL. Tidak pernah raise: kegagalan dikembalikan sebagai {"error": ...}."""
    urls = urls[:MAX_URLS]
    key = settings.vt_api_key.get_secret_value()
    if not key:
        return [{"url": _normalize(u), "error": "VT_API_KEY belum diisi"} for u in urls]

    async with client or httpx.AsyncClient() as c:
        # Berurutan, bukan paralel, supaya tidak menembus limit 4 request/menit sekaligus.
        return [await _check_one(c, u, key) for u in urls]
