"""Deteksi nama brand yang dipasang di subdomain domain lain, misalnya login.bca.co.id.akun-aman.xyz.

Hanya parsing string, tanpa panggilan jaringan. Brand yang hanya muncul di domain induk (bca-promo.xyz) tidak dicek.
"""

import re

import tldextract

_tld = tldextract.TLDExtract(suffix_list_urls=())

# Nama tampilan -> token di subdomain dan domain induk resmi. Token yang terlalu umum tidak dipakai:
# "pos", "wa", "fb", dan "outlook" (webmail Outlook milik kampus atau kantor sering bernama outlook.<domain>).
BRANDS: dict[str, dict] = {
    "BCA": {"tokens": ("bca", "klikbca"), "domains": ("bca.co.id", "klikbca.com", "bcasyariah.co.id")},
    "BRI": {"tokens": ("bri", "brimo"), "domains": ("bri.co.id",)},
    "BNI": {"tokens": ("bni",), "domains": ("bni.co.id",)},
    "Mandiri": {"tokens": ("mandiri", "livin"), "domains": ("bankmandiri.co.id",)},
    "BTN": {"tokens": ("btn",), "domains": ("btn.co.id",)},
    "BSI": {"tokens": ("bsi", "bankbsi"), "domains": ("bankbsi.co.id",)},
    "CIMB Niaga": {"tokens": ("cimb", "cimbniaga", "octo"), "domains": ("cimbniaga.co.id", "cimb.com")},
    "Permata": {"tokens": ("permata", "permatabank"), "domains": ("permatabank.com",)},
    "Danamon": {"tokens": ("danamon",), "domains": ("danamon.co.id",)},
    "DANA": {"tokens": ("dana",), "domains": ("dana.id",)},
    "OVO": {"tokens": ("ovo",), "domains": ("ovo.id",)},
    "GoPay": {"tokens": ("gopay", "gojek"), "domains": ("gopay.co.id", "gojek.com")},
    "LinkAja": {"tokens": ("linkaja",), "domains": ("linkaja.id",)},
    "Shopee": {"tokens": ("shopee", "shopeepay"), "domains": ("shopee.co.id", "shopee.com", "shopeepay.co.id")},
    "Tokopedia": {"tokens": ("tokopedia",), "domains": ("tokopedia.com", "tokopedia.net")},
    "Bukalapak": {"tokens": ("bukalapak",), "domains": ("bukalapak.com",)},
    "Lazada": {"tokens": ("lazada",), "domains": ("lazada.co.id", "lazada.com")},
    "Blibli": {"tokens": ("blibli",), "domains": ("blibli.com",)},
    "JNE": {"tokens": ("jne",), "domains": ("jne.co.id",)},
    "J&T": {"tokens": ("jnt", "jntexpress"), "domains": ("jet.co.id", "jtexpress.co.id")},
    "SiCepat": {"tokens": ("sicepat",), "domains": ("sicepat.com",)},
    "Pos Indonesia": {"tokens": ("posindonesia", "posind"), "domains": ("posindonesia.co.id",)},
    "PayPal": {"tokens": ("paypal",), "domains": ("paypal.com", "paypal.me")},
    "Apple": {"tokens": ("apple", "appleid"), "domains": ("apple.com",)},
    "iCloud": {"tokens": ("icloud",), "domains": ("icloud.com", "apple.com")},
    "Microsoft": {
        "tokens": ("microsoft", "office365", "onedrive"),
        "domains": ("microsoft.com", "live.com", "outlook.com", "office.com", "microsoftonline.com", "office365.com", "sharepoint.com"),
    },
    "Google": {
        "tokens": ("google", "gmail"),
        "domains": ("google.com", "google.co.id", "gmail.com", "googleusercontent.com", "googleapis.com", "youtube.com"),
    },
    "Facebook": {"tokens": ("facebook",), "domains": ("facebook.com", "fb.com", "fb.me", "meta.com")},
    "Instagram": {"tokens": ("instagram",), "domains": ("instagram.com",)},
    "WhatsApp": {"tokens": ("whatsapp",), "domains": ("whatsapp.com", "whatsapp.net", "wa.me")},
    "Netflix": {"tokens": ("netflix",), "domains": ("netflix.com",)},
}

_TOKEN_TO_BRAND = {token: name for name, b in BRANDS.items() for token in b["tokens"]}


def _parts(host: str):
    host = host.lower()
    return _tld(host[:-1] if host.endswith(".") else host)


def subdomain(host: str) -> str:
    """login.bca.co.id.akun-aman.xyz -> login.bca.co.id; akun-aman.xyz -> ""."""
    return _parts(host).subdomain


def impersonations(hosts: list[str]) -> list[dict]:
    """Satu {"host", "brand", "registered"} per host yang memakai token brand di subdomain domain lain."""
    found = {}
    for host in hosts:
        ext = _parts(host)
        registered = ext.top_domain_under_public_suffix
        if not ext.subdomain or not registered or host in found:
            continue
        for token in re.split(r"[.-]", ext.subdomain):
            brand = _TOKEN_TO_BRAND.get(token)
            if brand and registered not in BRANDS[brand]["domains"]:
                found[host] = {"host": host, "brand": brand, "registered": registered}
                break
    return list(found.values())
