"""Ambil IOC (URL, domain, IP) dari teks bebas.

Hanya parsing string. Modul ini tidak pernah membuka atau mengunduh URL.
"""

import ipaddress
import re
from urllib.parse import urlsplit

import tldextract

# Pakai daftar suffix bawaan paket, supaya tidak mengunduh apa pun dari internet.
_tld = tldextract.TLDExtract(suffix_list_urls=())

# URL dengan skema atau diawali www.
_URL_RE = re.compile(r"(?:https?://|www\.)[^\s<>\"'`]+", re.IGNORECASE)

# Domain tanpa skema, misalnya "bit.ly/abc". Tidak boleh menempel ke "@" (alamat email).
_BARE_RE = re.compile(
    r"(?<![@\w.-])"
    r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}"
    r"(?::\d{1,5})?"
    r"(?:/[^\s<>\"'`]*)?"
    r"(?![\w@-])",
    re.IGNORECASE,
)

_IPV4_RE = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.]*\d)")

_TRAILING = ".,;:!?]}'\""


def _refang(text: str) -> str:
    """Kembalikan IOC yang di-defang (hxxp, [.]) ke bentuk aslinya."""
    text = re.sub(r"hxxp", "http", text, flags=re.IGNORECASE)
    return text.replace("[.]", ".").replace("(.)", ".").replace("[:]", ":")


def _clean(url: str) -> str:
    url = url.rstrip(_TRAILING)
    # Kurung tutup dipertahankan kalau pasangannya ada di dalam URL.
    while url.endswith(")") and url.count("(") < url.count(")"):
        url = url[:-1].rstrip(_TRAILING)
    return url


def _host(url: str) -> str:
    if not re.match(r"https?://", url, re.IGNORECASE):
        url = "http://" + url
    try:
        return (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""


def _is_ip(value: str) -> bool:
    try:
        ipaddress.IPv4Address(value)
        return True
    except ValueError:
        return False


def _valid_domain(host: str) -> bool:
    ext = _tld(host)
    return bool(ext.domain and ext.suffix)


def extract(text: str) -> dict[str, list[str]]:
    """Kembalikan {"urls": [...], "domains": [...], "ips": [...]}, unik dan urut sesuai kemunculan."""
    text = _refang(text)
    urls: list[str] = []

    for m in _URL_RE.finditer(text):
        url = _clean(m.group())
        host = _host(url)
        if host and (_is_ip(host) or _valid_domain(host)):
            urls.append(url)
    remaining = _URL_RE.sub(" ", text)

    for m in _BARE_RE.finditer(remaining):
        url = _clean(m.group())
        if _valid_domain(_host(url)):
            urls.append(url)

    domains, ips = [], []
    for url in urls:
        host = _host(url)
        (ips if _is_ip(host) else domains).append(host)
    ips += [ip for ip in _IPV4_RE.findall(text) if _is_ip(ip)]

    unique = lambda items: list(dict.fromkeys(items))  # noqa: E731
    return {"urls": unique(urls), "domains": unique(domains), "ips": unique(ips)}
