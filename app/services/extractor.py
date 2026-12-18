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
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""
    # Satu titik di akhir host diabaikan browser: "evil.xyz." sama dengan "evil.xyz".
    return host[:-1] if host.endswith(".") else host


# Bagian host IPv4 menurut parser URL WHATWG (dipakai browser): hex 0x.., oktal 0.., atau desimal.
_IP_PART = ((re.compile(r"0x([0-9a-f]*)"), 16), (re.compile(r"0([0-7]+)"), 8), (re.compile(r"([1-9]\d*|0)"), 10))


def _parse_ip(host: str) -> str:
    """Host yang dibaca browser sebagai IP -> bentuk baku ipaddress, selain itu "".

    Menangkap 3627734734, 0xC0A80101, 0300.0250.1.1, 192.168.257, dan IPv6 (tanpa kurung siku).
    """
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        pass
    parts = host.split(".")
    if len(parts) > 4:
        return ""
    nums = []
    for part in parts:
        for rx, base in _IP_PART:
            if m := rx.fullmatch(part):
                nums.append(int(m.group(1) or "0", base))
                break
        else:
            return ""
    # Bagian terakhir mengisi semua byte sisanya, misalnya 192.168.257 = 192.168.1.1.
    *head, last = nums
    if any(n > 255 for n in head) or last >= 256 ** (5 - len(nums)):
        return ""
    value = last + sum(n << (8 * (3 - i)) for i, n in enumerate(head))
    return str(ipaddress.IPv4Address(value))


def _with_host(url: str, host: str) -> str:
    """Tulis ulang host URL ke bentuk baku, supaya VirusTotal dan Safe Browsing melihat alamat yang sama dengan browser."""
    parts = urlsplit(url)
    userinfo, at, _ = parts.netloc.rpartition("@")
    port = f":{parts.port}" if parts.port is not None else ""  # port tidak valid -> ValueError
    host = f"[{host}]" if ":" in host else host
    return parts._replace(netloc=f"{userinfo}{at}{host}{port}").geturl()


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
        ip = _parse_ip(host) if host else ""
        if ip:  # URL "www.…" tidak pernah ber-host IP, jadi di sini selalu ada skema
            try:
                urls.append(_with_host(url, ip))
            except ValueError:
                pass  # port tidak valid: browser juga menolak URL ini
        elif host and _valid_domain(host):
            urls.append(url)
    remaining = _URL_RE.sub(" ", text)

    for m in _BARE_RE.finditer(remaining):
        url = _clean(m.group())
        if _valid_domain(_host(url)):
            urls.append(url)

    domains, ips = [], []
    for url in urls:
        host = _host(url)
        (ips if _parse_ip(host) else domains).append(host)
    ips += [ip for ip in _IPV4_RE.findall(text) if _is_ip(ip)]

    unique = lambda items: list(dict.fromkeys(items))  # noqa: E731
    return {"urls": unique(urls), "domains": unique(domains), "ips": unique(ips)}
