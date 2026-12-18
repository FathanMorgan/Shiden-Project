"""Jalankan VirusTotal (URL, IP, dan host), Safe Browsing, dan WHOIS bersamaan untuk IOC hasil extractor."""

import asyncio

from app.services import brand_check, domain_age, safebrowsing, virustotal

MAX_URLS = 3


async def check_all(iocs: dict[str, list[str]]) -> dict:
    """iocs = output extractor.extract(). Kembalikan hasil mentah tiap pengecekan."""
    urls = iocs["urls"][:MAX_URLS]
    # Kuota VirusTotal per cek (4 request): URL dulu, lalu IP publik, lalu host bersubdomain dari sisanya.
    ip_slots = max(virustotal.MAX_REQUESTS - len(urls), 0)
    n_ip = min(sum(map(virustotal._is_public, iocs["ips"])), ip_slots)
    hosts = [d for d in iocs["domains"] if brand_check.subdomain(d) not in ("", "www")]
    vt, vt_ip, vt_host, gsb, age = await asyncio.gather(
        virustotal.check_urls(urls),
        virustotal.check_ips(iocs["ips"], limit=ip_slots),
        virustotal.check_domains(hosts, limit=ip_slots - n_ip),
        safebrowsing.check_urls(urls),
        domain_age.check_domains(iocs["domains"]),
    )
    return {"virustotal": vt, "virustotal_ip": vt_ip, "virustotal_domain": vt_host, "safebrowsing": gsb, "domain_age": age}


if __name__ == "__main__":
    # Uji manual dengan API asli: python -m app.services.reputation "pesan atau link"
    import json
    import sys

    from app.services.extractor import extract

    print(json.dumps(asyncio.run(check_all(extract(" ".join(sys.argv[1:])))), indent=2, ensure_ascii=False))
