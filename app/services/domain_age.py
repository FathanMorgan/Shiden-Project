"""Umur domain lewat WHOIS (python-whois, tanpa API key).

Query dikirim ke server WHOIS registrar, bukan ke situs domain itu sendiri.
"""

import asyncio
import logging
from datetime import datetime, timezone

import tldextract
import whois

log = logging.getLogger(__name__)

_tld = tldextract.TLDExtract(suffix_list_urls=())
MAX_DOMAINS = 3


def _registered(domain: str) -> str:
    """www.hadiah.com -> hadiah.com, supaya WHOIS menanyakan domain yang didaftarkan."""
    return _tld(domain).top_domain_under_public_suffix or domain


def _lookup(domain: str, now: datetime) -> dict:
    try:
        created = whois.whois(domain).creation_date
    except Exception as e:  # python-whois melempar banyak jenis error untuk TLD yang tidak dikenal.
        # Baris pertama saja: pesan error python-whois memuat seluruh teks syarat server WHOIS.
        log.warning("WHOIS gagal untuk %s: %s", domain, (str(e).splitlines() or [""])[0])
        return {"domain": domain, "error": "WHOIS tidak tersedia"}

    if isinstance(created, list):
        created = min(created)
    if not isinstance(created, datetime):
        return {"domain": domain, "error": "Tanggal pendaftaran tidak ditemukan"}
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    return {"domain": domain, "created": created.date().isoformat(), "age_days": (now - created).days}


async def check_domains(domains: list[str]) -> list[dict]:
    """Cek maksimal 3 domain terdaftar secara paralel. Tidak pernah raise."""
    unique = list(dict.fromkeys(_registered(d) for d in domains))[:MAX_DOMAINS]
    now = datetime.now(timezone.utc)
    # python-whois memakai socket blocking, jadi dijalankan di thread.
    return list(await asyncio.gather(*(asyncio.to_thread(_lookup, d, now) for d in unique)))
