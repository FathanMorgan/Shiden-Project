"""Klien VirusTotal API v3 untuk reputasi URL dan IP.

Hanya mengirim URL/IP ke VirusTotal, tidak pernah membuka URL itu sendiri.
Public API dibatasi 4 request/menit, jadi hasil di-cache 1 jam dan satu cek maksimal 4 request:
maksimal 3 URL, sisanya untuk IP.
"""

import base64
import ipaddress
import logging
import time

import httpx

from app.config import settings

log = logging.getLogger(__name__)

API_BASE = "https://www.virustotal.com/api/v3/"
MAX_URLS = 3
MAX_REQUESTS = 4
CACHE_TTL = 3600

# shortcut: cache di memori proses, hilang saat restart; ganti ke Redis kalau worker lebih dari satu.
_cache: dict[str, tuple[float, dict]] = {}


def _normalize(url: str) -> str:
    return url if url.lower().startswith(("http://", "https://")) else "http://" + url


def _url_id(url: str) -> str:
    return base64.urlsafe_b64encode(url.encode()).decode().rstrip("=")


async def _lookup(client: httpx.AsyncClient, path: str, field: str, value: str, key: str, extra=lambda a: {}) -> dict:
    """GET /api/v3/{path}. Hasil di-cache per URL/IP; extra(attributes) menambah kolom khusus jenisnya."""
    hit = _cache.get(value)
    if hit and time.monotonic() - hit[0] < CACHE_TTL:
        return hit[1]

    try:
        r = await client.get(API_BASE + path, headers={"x-apikey": key}, timeout=15)
    except httpx.HTTPError as e:
        log.warning("VirusTotal gagal untuk %s: %s", value, e)
        return {field: value, "error": "VirusTotal tidak bisa dihubungi"}

    if r.status_code == 404:
        result = {field: value, "found": False}
    elif r.status_code == 200:
        attrs = r.json()["data"]["attributes"]
        stats = attrs.get("last_analysis_stats", {})
        result = {
            field: value,
            "found": True,
            "malicious": stats.get("malicious", 0),
            "suspicious": stats.get("suspicious", 0),
            "total": sum(stats.values()),
            **extra(attrs),
        }
    else:
        # 429 (kuota habis) dan error lain tidak di-cache supaya bisa dicoba lagi.
        log.warning("VirusTotal status %s untuk %s", r.status_code, value)
        return {field: value, "error": f"VirusTotal status {r.status_code}"}

    _cache[value] = (time.monotonic(), result)
    return result


def _geo(attrs: dict) -> dict:
    # GeoIP dari VirusTotal: kode negara, nomor ASN, dan pemilik jaringan. Kota tidak tersedia di sini.
    return {"country": attrs.get("country", ""), "asn": attrs.get("asn"), "as_owner": attrs.get("as_owner", "")}


async def _check_one(client: httpx.AsyncClient, url: str, key: str) -> dict:
    url = _normalize(url)
    return await _lookup(client, "urls/" + _url_id(url), "url", url, key)


async def check_urls(urls: list[str], client: httpx.AsyncClient | None = None) -> list[dict]:
    """Cek maksimal 3 URL. Tidak pernah raise: kegagalan dikembalikan sebagai {"error": ...}."""
    urls = urls[:MAX_URLS]
    key = settings.vt_api_key.get_secret_value()
    if not key:
        return [{"url": _normalize(u), "error": "VT_API_KEY belum diisi"} for u in urls]

    async with client or httpx.AsyncClient() as c:
        # Berurutan, bukan paralel, supaya tidak menembus limit 4 request/menit sekaligus.
        return [await _check_one(c, u, key) for u in urls]


def _is_public(ip: str) -> bool:
    try:
        return ipaddress.ip_address(ip).is_global
    except ValueError:
        return False


async def check_ips(ips: list[str], limit: int = MAX_REQUESTS, client: httpx.AsyncClient | None = None) -> list[dict]:
    """Reputasi + GeoIP untuk maksimal `limit` IP publik. Tidak pernah raise.

    IP privat atau khusus (192.168.x, 127.x, rentang dokumentasi) tidak dikirim ke VirusTotal: hasilnya
    {"ip", "private": True}. IP publik di luar batas kuota tidak ikut dikembalikan.
    """
    public = [ip for ip in ips if _is_public(ip)][: max(limit, 0)]
    private = [{"ip": ip, "private": True} for ip in ips if not _is_public(ip)]
    key = settings.vt_api_key.get_secret_value()
    if not public:
        return private
    if not key:
        return [{"ip": ip, "error": "VT_API_KEY belum diisi"} for ip in public] + private

    async with client or httpx.AsyncClient() as c:
        return [await _lookup(c, "ip_addresses/" + ip, "ip", ip, key, _geo) for ip in public] + private


async def check_domains(hosts: list[str], limit: int = MAX_REQUESTS, client: httpx.AsyncClient | None = None) -> list[dict]:
    """Reputasi maksimal `limit` host (subdomain) lewat GET /api/v3/domains/{host}. Tidak pernah raise."""
    hosts = hosts[: max(limit, 0)]
    if not hosts:
        return []
    key = settings.vt_api_key.get_secret_value()
    if not key:
        return [{"domain": h, "error": "VT_API_KEY belum diisi"} for h in hosts]

    async with client or httpx.AsyncClient() as c:
        return [await _lookup(c, "domains/" + h, "domain", h, key) for h in hosts]
