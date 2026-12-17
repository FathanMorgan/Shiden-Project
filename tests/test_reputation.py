import asyncio
import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from pydantic import SecretStr

from app.config import settings
from app.services import domain_age, reputation, safebrowsing, virustotal


@pytest.fixture(autouse=True)
def keys(monkeypatch):
    monkeypatch.setattr(settings, "vt_api_key", SecretStr("vt-test"))
    monkeypatch.setattr(settings, "gsb_api_key", SecretStr("gsb-test"))
    virustotal._cache.clear()


def mock_client(handler):
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def vt_ok(malicious=0):
    stats = {"malicious": malicious, "suspicious": 1, "harmless": 60, "undetected": 30}
    return httpx.Response(200, json={"data": {"attributes": {"last_analysis_stats": stats}}})


# --- VirusTotal ---


def test_vt_parses_stats_and_sends_key():
    seen = []

    def handler(req):
        seen.append(req)
        return vt_ok(malicious=12)

    [res] = asyncio.run(virustotal.check_urls(["https://undangan-nikah.xyz/apk"], mock_client(handler)))
    assert res == {"url": "https://undangan-nikah.xyz/apk", "found": True, "malicious": 12, "suspicious": 1, "total": 103}
    assert seen[0].headers["x-apikey"] == "vt-test"
    assert seen[0].url.path.endswith(virustotal._url_id("https://undangan-nikah.xyz/apk"))


def test_vt_max_three_urls_and_cache():
    calls = []

    def handler(req):
        calls.append(req)
        return vt_ok()

    urls = ["a.com", "b.com", "c.com", "d.com"]
    assert len(asyncio.run(virustotal.check_urls(urls, mock_client(handler)))) == 3
    asyncio.run(virustotal.check_urls(urls, mock_client(handler)))
    assert len(calls) == 3  # putaran kedua dari cache


def test_vt_not_found_and_quota():
    responses = iter([httpx.Response(404), httpx.Response(429)])
    res = asyncio.run(virustotal.check_urls(["a.com", "b.com"], mock_client(lambda r: next(responses))))
    assert res[0] == {"url": "http://a.com", "found": False}
    assert res[1]["error"] == "VirusTotal status 429"
    assert "http://b.com" not in virustotal._cache  # error tidak di-cache


def test_vt_network_error():
    def handler(req):
        raise httpx.ConnectError("down")

    [res] = asyncio.run(virustotal.check_urls(["a.com"], mock_client(handler)))
    assert "error" in res


def test_vt_without_key(monkeypatch):
    monkeypatch.setattr(settings, "vt_api_key", SecretStr(""))
    [res] = asyncio.run(virustotal.check_urls(["a.com"]))
    assert res["error"] == "VT_API_KEY belum diisi"


# --- Safe Browsing ---


def test_gsb_matches():
    def handler(req):
        body = json.loads(req.content)
        assert req.url.params["key"] == "gsb-test"
        assert body["threatInfo"]["threatEntries"] == [{"url": "a.com"}, {"url": "b.com"}]
        return httpx.Response(200, json={"matches": [{"threatType": "SOCIAL_ENGINEERING", "threat": {"url": "a.com"}}]})

    res = asyncio.run(safebrowsing.check_urls(["a.com", "b.com"], mock_client(handler)))
    assert res == {"matches": {"a.com": ["SOCIAL_ENGINEERING"]}}


def test_gsb_clean_and_error():
    assert asyncio.run(safebrowsing.check_urls(["a.com"], mock_client(lambda r: httpx.Response(200, json={})))) == {"matches": {}}
    assert "error" in asyncio.run(safebrowsing.check_urls(["a.com"], mock_client(lambda r: httpx.Response(400))))
    assert asyncio.run(safebrowsing.check_urls([])) == {"matches": {}}


# --- WHOIS ---


class FakeWhois:
    def __init__(self, creation_date):
        self.creation_date = creation_date


def test_domain_age(monkeypatch):
    now = datetime.now(timezone.utc).replace(tzinfo=None)  # WHOIS memberi datetime naive dalam UTC
    three_days_ago = now - timedelta(days=3, hours=1)
    asked = []

    def fake(domain):
        asked.append(domain)
        if domain == "rusak.xyz":
            raise Exception("timeout")
        if domain == "kosong.com":
            return FakeWhois(None)
        return FakeWhois([three_days_ago, now])

    monkeypatch.setattr(domain_age.whois, "whois", fake)
    res = asyncio.run(domain_age.check_domains(["www.baru.com", "baru.com", "rusak.xyz", "kosong.com", "lebih.com"]))
    assert sorted(asked) == ["baru.com", "kosong.com", "rusak.xyz"]  # domain terdaftar, unik, maksimal 3
    assert res[0]["age_days"] == 3 and res[0]["domain"] == "baru.com"
    assert "error" in res[1] and "error" in res[2]


# --- Gabungan ---


def test_check_all_runs_three_checks(monkeypatch):
    async def vt(urls):
        return [{"url": u} for u in urls]

    async def gsb(urls):
        return {"matches": {}, "n": len(urls)}

    async def age(domains):
        return [{"domain": d} for d in domains]

    monkeypatch.setattr(virustotal, "check_urls", vt)
    monkeypatch.setattr(safebrowsing, "check_urls", gsb)
    monkeypatch.setattr(domain_age, "check_domains", age)

    iocs = {"urls": ["a.com/1", "b.com", "c.com", "d.com"], "domains": ["a.com", "b.com"], "ips": []}
    res = asyncio.run(reputation.check_all(iocs))
    assert len(res["virustotal"]) == 3
    assert res["safebrowsing"]["n"] == 3
    assert res["domain_age"] == [{"domain": "a.com"}, {"domain": "b.com"}]
