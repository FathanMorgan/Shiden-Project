import asyncio

import httpx
import pytest

from app.services import subdomains

CRT = [
    {"name_value": "*.akun-aman.xyz\nlogin.bca.co.id.akun-aman.xyz", "not_before": "2026-12-10T00:00:00"},
    {"name_value": "mail.akun-aman.xyz", "not_before": "2026-11-02T00:00:00"},
    {"name_value": "MAIL.akun-aman.xyz", "not_before": "2026-10-01T00:00:00"},
    {"name_value": "evil.other.com", "not_before": "2026-12-01T00:00:00"},
]
DOWN = "crt.sh tidak bisa dihubungi, coba lagi nanti"


@pytest.fixture(autouse=True)
def clear_cache():
    subdomains._cache.clear()


def mock_client(handler):
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("https://login.bca.co.id/path", "bca.co.id"),
        ("*.bca.co.id", "bca.co.id"),
        ("  Akun-Aman.XYZ ", "akun-aman.xyz"),
        ("akun-aman.xyz.", "akun-aman.xyz"),
        ("8.8.8.8", ""),
        ("bca.co.id%", ""),
        ("a_b.com", ""),
        ("bukan domain", ""),
        ("", ""),
    ],
)
def test_normalize(raw, expected):
    assert subdomains.normalize(raw) == expected


def test_lookup_parses_dedups_sorts_and_flags():
    seen = []

    def handler(req):
        seen.append(req.url)
        return httpx.Response(200, json=CRT)

    r = asyncio.run(subdomains.lookup("akun-aman.xyz", mock_client(handler)))
    assert seen[0].host == "crt.sh"
    assert seen[0].params["q"] == "%.akun-aman.xyz" and seen[0].params["output"] == "json"
    assert r["domain"] == "akun-aman.xyz" and r["total"] == 3
    assert r["names"] == [
        {"name": "login.bca.co.id.akun-aman.xyz", "first_seen": "2026-12-10"},
        {"name": "akun-aman.xyz", "first_seen": "2026-12-10"},
        {"name": "mail.akun-aman.xyz", "first_seen": "2026-10-01"},
    ]
    assert [f["brand"] for f in r["flagged"]] == ["BCA"]


def test_lookup_caps_names_flags_all_and_caches():
    rows = [{"name_value": f"s{i}.akun-aman.xyz", "not_before": f"2026-01-01T00:00:{i % 60:02d}"} for i in range(150)]
    rows.append({"name_value": "paypal.akun-aman.xyz", "not_before": "2020-01-01T00:00:00"})  # tertua, di luar 100 teratas
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(200, json=rows)

    r = asyncio.run(subdomains.lookup("akun-aman.xyz", mock_client(handler)))
    assert r["total"] == 151 and len(r["names"]) == subdomains.MAX_NAMES == 100
    assert [f["brand"] for f in r["flagged"]] == ["PayPal"]  # dicek dari seluruh daftar, sebelum dipotong
    assert asyncio.run(subdomains.lookup("akun-aman.xyz", mock_client(handler))) == r
    assert len(calls) == 1  # panggilan kedua dari cache


def test_lookup_empty():
    r = asyncio.run(subdomains.lookup("akun-aman.xyz", mock_client(lambda req: httpx.Response(200, json=[]))))
    assert r == {"domain": "akun-aman.xyz", "total": 0, "names": [], "flagged": []}


@pytest.mark.parametrize("resp", [httpx.Response(502), httpx.Response(200, text="<html>sibuk</html>")])
def test_lookup_errors_not_cached(resp):
    calls = []

    def handler(req):
        calls.append(req)
        return resp

    for _ in range(2):
        r = asyncio.run(subdomains.lookup("akun-aman.xyz", mock_client(handler)))
        assert r == {"domain": "akun-aman.xyz", "error": DOWN}
    assert len(calls) == 2


def test_lookup_timeout():
    def handler(req):
        raise httpx.ReadTimeout("lambat", request=req)

    assert asyncio.run(subdomains.lookup("akun-aman.xyz", mock_client(handler))) == {"domain": "akun-aman.xyz", "error": DOWN}


def test_lookup_too_big(monkeypatch):
    monkeypatch.setattr(subdomains, "MAX_BYTES", 10)
    r = asyncio.run(subdomains.lookup("akun-aman.xyz", mock_client(lambda req: httpx.Response(200, json=CRT))))
    assert r == {"domain": "akun-aman.xyz", "error": "Terlalu banyak data dari crt.sh"}


def test_lookup_skips_odd_rows():
    rows = ["bukan dict", None, {"name_value": "a.akun-aman.xyz", "not_before": None}, {"name_value": "b.akun-aman.xyz", "not_before": "2026-01-01T00:00:00"}]
    r = asyncio.run(subdomains.lookup("akun-aman.xyz", mock_client(lambda req: httpx.Response(200, json=rows))))
    assert r["names"] == [{"name": "b.akun-aman.xyz", "first_seen": "2026-01-01"}, {"name": "a.akun-aman.xyz", "first_seen": ""}]
