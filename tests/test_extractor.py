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
