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


# --- VirusTotal IP + GeoIP ---


def vt_ip_ok(malicious=0):
    attrs = {
        "last_analysis_stats": {"malicious": malicious, "suspicious": 0, "harmless": 60, "undetected": 30},
        "country": "US",
        "asn": 15169,
        "as_owner": "GOOGLE",
    }
    return httpx.Response(200, json={"data": {"attributes": attrs}})


def test_vt_ip_reputation_and_geo():
    seen = []

    def handler(req):
        seen.append(req)
        return vt_ip_ok(malicious=4)

    [res] = asyncio.run(virustotal.check_ips(["8.8.8.8"], client=mock_client(handler)))
    assert res == {"ip": "8.8.8.8", "found": True, "malicious": 4, "suspicious": 0, "total": 94, "country": "US", "asn": 15169, "as_owner": "GOOGLE"}
    assert seen[0].url.path == "/api/v3/ip_addresses/8.8.8.8" and seen[0].headers["x-apikey"] == "vt-test"


def test_vt_ip_not_found_is_cached():
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(404)

    for _ in range(2):
        assert asyncio.run(virustotal.check_ips(["9.9.9.9"], client=mock_client(handler))) == [{"ip": "9.9.9.9", "found": False}]
    assert len(calls) == 1  # 404 ikut di-cache 1 jam


def test_vt_ip_private_skipped_and_limit():
    calls = []

    def handler(req):
        calls.append(req.url.path.rsplit("/", 1)[1])
        return vt_ip_ok()

    ips = ["192.168.1.1", "8.8.8.8", "127.0.0.1", "1.1.1.1", "198.51.100.23", "9.9.9.9"]
    res = asyncio.run(virustotal.check_ips(ips, limit=2, client=mock_client(handler)))
    assert calls == ["8.8.8.8", "1.1.1.1"]  # IP privat/dokumentasi tidak dikirim, IP publik ke-3 melewati kuota
    assert [r["ip"] for r in res if r.get("private")] == ["192.168.1.1", "127.0.0.1", "198.51.100.23"]
    assert "9.9.9.9" not in [r["ip"] for r in res]


def test_vt_ip_without_key_and_quota(monkeypatch):
    res = asyncio.run(virustotal.check_ips(["8.8.8.8"], client=mock_client(lambda r: httpx.Response(429))))
    assert res == [{"ip": "8.8.8.8", "error": "VirusTotal status 429"}] and "8.8.8.8" not in virustotal._cache
    monkeypatch.setattr(settings, "vt_api_key", SecretStr(""))
    assert asyncio.run(virustotal.check_ips(["8.8.8.8", "10.0.0.1"])) == [
        {"ip": "8.8.8.8", "error": "VT_API_KEY belum diisi"},
        {"ip": "10.0.0.1", "private": True},
    ]


def test_check_all_ip_budget(monkeypatch):
    seen = {}

    async def vt_ip(ips, limit):
        seen["limit"] = limit
        return [{"ip": ip} for ip in ips[:limit]]

    async def noop(x):
        return []

    monkeypatch.setattr(virustotal, "check_urls", noop)
    monkeypatch.setattr(virustotal, "check_ips", vt_ip)
    monkeypatch.setattr(safebrowsing, "check_urls", noop)
    monkeypatch.setattr(domain_age, "check_domains", noop)
    iocs = {"urls": ["a.com", "b.com", "c.com", "d.com"], "domains": [], "ips": ["8.8.8.8", "1.1.1.1"]}
    res = asyncio.run(reputation.check_all(iocs))
    assert seen["limit"] == 1 and res["virustotal_ip"] == [{"ip": "8.8.8.8"}]  # 3 URL + 1 IP = 4 request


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


# --- VirusTotal host (subdomain) ---


def test_vt_domain_lookup_path():
    seen = []

    def handler(req):
        seen.append(req.url.path)
        return vt_ok(malicious=4)

    [res] = asyncio.run(virustotal.check_domains(["login.akun-aman.xyz"], client=mock_client(handler)))
    assert seen == ["/api/v3/domains/login.akun-aman.xyz"]
    assert res["domain"] == "login.akun-aman.xyz" and res["malicious"] == 4


def test_vt_domain_limit_and_no_key(monkeypatch):
    calls = []
    hosts = ["a.x.com", "b.x.com"]
    assert asyncio.run(virustotal.check_domains(hosts, limit=0, client=mock_client(calls.append))) == []
    monkeypatch.setattr(settings, "vt_api_key", SecretStr(""))
    assert asyncio.run(virustotal.check_domains(hosts, limit=1)) == [{"domain": "a.x.com", "error": "VT_API_KEY belum diisi"}]
    assert not calls


def _patch_all(monkeypatch):
    calls = {}

    def fake(name):
        async def f(items, limit=None):
            calls[name] = (list(items), limit)
            return []

        return f

    monkeypatch.setattr(virustotal, "check_urls", fake("urls"))
    monkeypatch.setattr(virustotal, "check_ips", fake("ips"))
    monkeypatch.setattr(virustotal, "check_domains", fake("domains"))
    monkeypatch.setattr(safebrowsing, "check_urls", fake("gsb"))
    monkeypatch.setattr(domain_age, "check_domains", fake("age"))
    return calls


def test_check_all_hosts_use_leftover_quota(monkeypatch):
    calls = _patch_all(monkeypatch)
    iocs = {"urls": ["http://a.x.com/1"], "domains": ["a.x.com", "www.y.com", "z.com"], "ips": ["8.8.8.8", "192.168.1.1"]}
    res = asyncio.run(reputation.check_all(iocs))
    assert calls["domains"] == (["a.x.com"], 2)  # 4 - 1 URL - 1 IP publik; www dan tanpa subdomain dilewati
    assert res["virustotal_domain"] == []


def test_check_all_three_urls_no_host_quota(monkeypatch):
    calls = _patch_all(monkeypatch)
    iocs = {"urls": ["http://a.x.com/1", "http://b.x.com", "http://c.x.com"], "domains": ["a.x.com"], "ips": ["8.8.8.8"]}
    asyncio.run(reputation.check_all(iocs))
    assert calls["ips"][1] == 1 and calls["domains"][1] == 0


def test_check_subdomains_runs_three_checks(monkeypatch):
    from app.services import subdomains

    calls = {}

    async def crt(domain):
        calls["crt"] = domain
        return {"domain": domain, "total": 0, "names": [], "flagged": []}

    async def vt_domains(hosts, limit):
        calls["vt"] = (hosts, limit)
        return [{"domain": hosts[0]}]

    async def age(domains):
        calls["age"] = domains
        return []

    monkeypatch.setattr(subdomains, "lookup", crt)
    monkeypatch.setattr(virustotal, "check_domains", vt_domains)
    monkeypatch.setattr(domain_age, "check_domains", age)
    res = asyncio.run(reputation.check_subdomains("akun-aman.xyz"))
    assert calls == {"crt": "akun-aman.xyz", "vt": (["akun-aman.xyz"], 1), "age": ["akun-aman.xyz"]}
    assert res["crtsh"]["total"] == 0 and res["virustotal_domain"] == [{"domain": "akun-aman.xyz"}]
    assert res["virustotal"] == [] and res["virustotal_ip"] == [] and res["safebrowsing"] == {}


def test_check_all_three_urls_no_ip_no_host(monkeypatch):
    calls = _patch_all(monkeypatch)
    iocs = {"urls": ["http://a.x.com/1", "http://b.x.com", "http://c.x.com"], "domains": ["a.x.com"], "ips": []}
    asyncio.run(reputation.check_all(iocs))
    assert calls["domains"][1] == 0  # spec: 3 URL tidak menyisakan kuota untuk host
