"""Daftar subdomain sebuah domain dari log sertifikat publik crt.sh.

Domain hanya dikirim ke crt.sh sebagai parameter query. Server tidak pernah membuka subdomain yang ditemukan.
"""

import json
import logging
import re
import time

import httpx
import tldextract

from app.services import brand_check
from app.services.extractor import _host, _parse_ip

log = logging.getLogger(__name__)

_tld = tldextract.TLDExtract(suffix_list_urls=())

CRT_URL = "https://crt.sh/"
MAX_NAMES = 100
MAX_BYTES = 10 * 1024 * 1024
TIMEOUT = 20
CACHE_TTL = 3600
DOWN = "crt.sh tidak bisa dihubungi, coba lagi nanti"
TOO_BIG = "Terlalu banyak data dari crt.sh"

# Hanya huruf, angka, titik, dan tanda hubung: "%" dan "_" adalah wildcard di query crt.sh.
_DOMAIN_RE = re.compile(r"[a-z0-9.-]{1,253}")

# shortcut: cache di memori proses, hilang saat restart; ganti ke Redis kalau worker lebih dari satu.
_cache: dict[str, tuple[float, dict]] = {}


def host(raw: str) -> str:
    """Domain, host, atau URL -> host yang valid (subdomain tetap ada). "" kalau tidak valid atau berupa IP."""
    raw = raw.strip().lower().removeprefix("*.")
    h = _host(raw) if raw else ""
    if not h or not _DOMAIN_RE.fullmatch(h) or _parse_ip(h):
        return ""
    return h


def normalize(raw: str) -> str:
    """Domain, host, atau URL -> domain induk yang valid. "" kalau tidak valid atau berupa IP."""
    h = host(raw)
    return (_tld(h).top_domain_under_public_suffix or "") if h else ""


async def _fetch(client: httpx.AsyncClient, domain: str) -> list | str:
    """JSON crt.sh sebagai list, atau pesan error."""
    params = {"q": f"%.{domain}", "output": "json"}
    try:
        async with client.stream("GET", CRT_URL, params=params, timeout=TIMEOUT) as r:
            if r.status_code != 200:
                log.warning("crt.sh status %s untuk %s", r.status_code, domain)
                return DOWN
            body = bytearray()
            async for chunk in r.aiter_bytes():
                body += chunk
                if len(body) > MAX_BYTES:
                    return TOO_BIG
    except httpx.HTTPError as e:
        log.warning("crt.sh gagal untuk %s: %s", domain, type(e).__name__)
        return DOWN
    try:
        rows = json.loads(body)
    except ValueError:
        return DOWN
    return rows if isinstance(rows, list) else DOWN


def _names(rows: list, domain: str) -> dict[str, str]:
    """{nama: tanggal sertifikat pertama}, hanya nama di bawah domain ini."""
    first: dict[str, str] = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        seen = str(row.get("not_before") or "")[:10]
        for name in str(row.get("name_value", "")).lower().split("\n"):
            name = name.strip().removeprefix("*.")
            if name == domain or name.endswith("." + domain):
                if name not in first or seen < first[name]:
                    first[name] = seen
    return first


async def lookup(domain: str, client: httpx.AsyncClient | None = None) -> dict:
    """Maksimal 100 subdomain terbaru + total. Tidak pernah raise: kegagalan jadi {"domain", "error"}."""
    hit = _cache.get(domain)
    if hit and time.monotonic() - hit[0] < CACHE_TTL:
        return hit[1]

    async with client or httpx.AsyncClient() as c:
        rows = await _fetch(c, domain)
    if isinstance(rows, str):
        return {"domain": domain, "error": rows}  # error tidak di-cache supaya bisa dicoba lagi

    first = _names(rows, domain)
    ordered = sorted(first.items(), key=lambda kv: (kv[1], kv[0]), reverse=True)
    result = {
        "domain": domain,
        "total": len(first),
        "names": [{"name": n, "first_seen": d} for n, d in ordered[:MAX_NAMES]],
        "flagged": brand_check.impersonations([n for n, _ in ordered]),
    }
    _cache[domain] = (time.monotonic(), result)
    return result
