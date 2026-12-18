import json
from pathlib import Path

import pytest

from app.services.extractor import extract

SAMPLES = Path(__file__).parent / "samples"
EXPECTED = json.loads((SAMPLES / "expected.json").read_text(encoding="utf-8"))


def test_ten_samples_present():
    assert len(EXPECTED) == 10
    assert sum(v["label"] == "bahaya" for v in EXPECTED.values()) == 5


@pytest.mark.parametrize("name", EXPECTED)
def test_samples(name):
    result = extract((SAMPLES / name).read_text(encoding="utf-8"))
    exp = EXPECTED[name]
    assert result == {"urls": exp["urls"], "domains": exp["domains"], "ips": exp["ips"]}


@pytest.mark.parametrize(
    "text, urls",
    [
        ("buka (https://evil.xyz/a) sekarang", ["https://evil.xyz/a"]),
        ("lihat https://id.wikipedia.org/wiki/Kilat_(cuaca).", ["https://id.wikipedia.org/wiki/Kilat_(cuaca)"]),
        ("IOC: hxxps://evil[.]xyz/login", ["https://evil.xyz/login"]),
        ("HTTPS://EVIL.XYZ/A", ["HTTPS://EVIL.XYZ/A"]),
    ],
)
def test_url_edges(text, urls):
    assert extract(text)["urls"] == urls


def test_domain_lowercased_and_deduplicated():
    r = extract("https://Evil.xyz/a lalu evil.xyz/b lalu https://Evil.xyz/a")
    assert r["urls"] == ["https://Evil.xyz/a", "evil.xyz/b"]
    assert r["domains"] == ["evil.xyz"]


def test_email_address_is_not_a_url():
    assert extract("balas ke cs@bank-palsu.com ya") == {"urls": [], "domains": [], "ips": []}


@pytest.mark.parametrize("text", ["Rp1.500.000.000", "versi 999.1.1.1", "jam 10.30.", "kak.ini lucu", "file foto.jpg"])
def test_no_false_positives(text):
    assert extract(text) == {"urls": [], "domains": [], "ips": []}


def test_bare_ip():
    assert extract("server di 198.51.100.7.")["ips"] == ["198.51.100.7"]


# Browser (parser URL WHATWG) membaca semua bentuk host ini sebagai alamat IP.
@pytest.mark.parametrize(
    "text, url, ip",
    [
        ("klaim http://3627734734/klaim", "http://216.58.214.206/klaim", "216.58.214.206"),  # desimal
        ("klaim http://0xC0A80101/login", "http://192.168.1.1/login", "192.168.1.1"),  # hex
        ("klaim http://0300.0250.01.01/a", "http://192.168.1.1/a", "192.168.1.1"),  # oktal
        ("klaim http://192.168.0x1.1/a", "http://192.168.1.1/a", "192.168.1.1"),  # campuran
        ("klaim http://192.168.257/a", "http://192.168.1.1/a", "192.168.1.1"),  # bentuk pendek
        ("klaim http://1.2.3.4./a", "http://1.2.3.4/a", "1.2.3.4"),  # titik di akhir
        ("klaim http://[2001:DB8::1]/a", "http://[2001:db8::1]/a", "2001:db8::1"),  # IPv6
        ("klaim http://u@0xC0A80101:8080/a?b=1", "http://u@192.168.1.1:8080/a?b=1", "192.168.1.1"),
    ],
)
def test_ip_host_forms_normalized(text, url, ip):
    r = extract(text)
    assert r["urls"] == [url]
    assert r["ips"] == [ip]
    assert r["domains"] == []


def test_trailing_dot_domain():
    r = extract("buka http://evil.xyz./a")
    assert r["urls"] == ["http://evil.xyz./a"]
    assert r["domains"] == ["evil.xyz"]


@pytest.mark.parametrize("host", ["08.1.1.1", "256.1.1.1", "1.2.3.4.5", "0x1g", "1.2.3.4..", "1_000"])
def test_invalid_ip_hosts_dropped(host):
    # Browser juga menolak host ini, jadi tidak ada link yang bisa dibuka.
    assert extract(f"http://{host}/a")["urls"] == []
