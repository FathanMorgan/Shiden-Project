"""Jalankan VirusTotal (URL dan IP), Safe Browsing, dan WHOIS bersamaan untuk IOC hasil extractor."""

import asyncio

from app.services import domain_age, safebrowsing, virustotal

MAX_URLS = 3


async def check_all(iocs: dict[str, list[str]]) -> dict:
    """iocs = output extractor.extract(). Kembalikan hasil mentah tiap pengecekan."""
    urls = iocs["urls"][:MAX_URLS]
    vt, vt_ip, gsb, age = await asyncio.gather(
        virustotal.check_urls(urls),
        # IP memakai sisa kuota VirusTotal per cek (4 request) setelah URL.
        virustotal.check_ips(iocs["ips"], limit=virustotal.MAX_REQUESTS - len(urls)),
        safebrowsing.check_urls(urls),
        domain_age.check_domains(iocs["domains"]),
    )
    return {"virustotal": vt, "virustotal_ip": vt_ip, "safebrowsing": gsb, "domain_age": age}


if __name__ == "__main__":
    # Uji manual dengan API asli: python -m app.services.reputation "pesan atau link"
    import json
    import sys

    from app.services.extractor import extract

    print(json.dumps(asyncio.run(check_all(extract(" ".join(sys.argv[1:])))), indent=2, ensure_ascii=False))
