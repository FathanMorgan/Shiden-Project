import pytest

from app.services.extractor import extract
from app.services.scorer import score

CLEAN = {"virustotal": [], "safebrowsing": {"matches": {}}, "domain_age": []}
NO_IOC = {"urls": [], "domains": [], "ips": []}


def points(result):
    return {s["signal"]: s["points"] for s in result["signals"]}


def test_nothing_found_is_safe():
    assert score(NO_IOC, CLEAN) == {"score": 0, "label": "Aman", "signals": []}


@pytest.mark.parametrize(
    "text",
    [
        "klaim http://3627734734/klaim",  # desimal
        "klaim http://0xC0A80101/login",  # hex
        "klaim http://0300.0250.01.01/a",  # oktal
        "klaim http://1.2.3.4./a",  # titik di akhir
        "klaim http://[2001:db8::1]/a",  # IPv6
        "klaim http://203.0.113.45/daftar",  # dotted-quad biasa
    ],
)
def test_raw_ip_host_is_a_signal(text):
    r = score(extract(text), CLEAN)
    assert points(r) == {"Link atau alamat memakai IP mentah, bukan nama domain": 20}
    assert r["label"] == "Aman"  # sendirian belum cukup untuk Waspada


def test_raw_ip_with_medium_ai_is_waspada():
    r = score(extract("klaim http://3627734734/klaim"), CLEAN, ai_risk="sedang")
    assert r["score"] == 35 and r["label"] == "Waspada"


def test_domain_host_is_not_ip_signal():
    assert score(extract("buka https://evil.xyz/a"), CLEAN)["signals"] == []


@pytest.mark.parametrize("malicious, pts", [(0, None), (1, 15), (2, 15), (3, 35), (12, 35)])
def test_virustotal_tiers(malicious, pts):
    rep = {**CLEAN, "virustotal": [{"malicious": 0}, {"malicious": malicious}, {"error": "x"}]}
    assert sum(points(score(NO_IOC, rep)).values()) == (pts or 0)


def test_all_signals_capped_at_100():
    iocs = extract("http://0xC0A80101/x https://undangan.xyz/Undangan.APK?v=1")
    rep = {
        "virustotal": [{"malicious": 5}],
        "safebrowsing": {"matches": {"https://undangan.xyz/Undangan.APK?v=1": ["MALWARE"]}},
        "domain_age": [{"domain": "undangan.xyz", "age_days": 3}, {"domain": "x.com", "error": "WHOIS tidak tersedia"}],
    }
    r = score(iocs, rep, ai_risk="tinggi", email_auth_failed=True)
    assert len(r["signals"]) == 7
    assert r["score"] == 100 and r["label"] == "Bahaya"


def test_apk_attachment_and_label_bounds():
    assert score(NO_IOC, CLEAN, attachments=["undangan.apk"])["score"] == 20
    assert score(NO_IOC, CLEAN, ai_risk="tinggi")["label"] == "Waspada"  # 30
    vt3 = {**CLEAN, "virustotal": [{"malicious": 3}]}
    assert score(NO_IOC, vt3, ai_risk="sedang")["label"] == "Waspada"  # 50
    assert score(NO_IOC, vt3, ai_risk="tinggi")["label"] == "Bahaya"  # 65


@pytest.mark.parametrize(
    "rep, kw, signal, pts",
    [
        ({"safebrowsing": {"matches": {"https://a.xyz/": ["SOCIAL_ENGINEERING"]}}}, {}, "URL ada di daftar Google Safe Browsing", 40),
        ({}, {"ai_risk": "sedang"}, "AI menilai risiko sedang", 15),
        ({}, {"ai_risk": "rendah"}, None, 0),
        ({"domain_age": [{"domain": "a.xyz", "age_days": 29}]}, {}, "Umur domain di bawah 30 hari", 15),
        ({"domain_age": [{"domain": "a.xyz", "age_days": 30}]}, {}, None, 0),
        ({}, {"email_auth_failed": True}, "Email gagal SPF, DKIM, atau DMARC", 10),
    ],
)
def test_each_signal_alone(rep, kw, signal, pts):
    assert points(score(NO_IOC, {**CLEAN, **rep}, **kw)) == ({signal: pts} if signal else {})


def test_label_edges():
    sb = {**CLEAN, "safebrowsing": {"matches": {"https://a.xyz/": ["MALWARE"]}}}
    young = {**sb, "domain_age": [{"domain": "a.xyz", "age_days": 1}]}
    assert score(NO_IOC, young)["label"] == "Waspada"  # 55
    assert score(NO_IOC, sb, attachments=["a.apk"])["label"] == "Bahaya"  # 60


def test_virustotal_ip_counts_as_virustotal_signal():
    rep = {"virustotal": [{"malicious": 0}], "virustotal_ip": [{"ip": "8.8.8.8", "malicious": 5}]}
    res = score(extract("buka 8.8.8.8"), rep)
    assert {"signal": "VirusTotal: 3 engine atau lebih menandai malicious", "points": 35} in res["signals"]


def test_brand_in_subdomain_signal():
    hit = [{"host": "bca.co.id.akun-aman.xyz", "brand": "BCA", "registered": "akun-aman.xyz"}]
    r = score(NO_IOC, CLEAN, impersonation=hit * 2)
    assert points(r) == {"Nama brand dipakai di subdomain domain lain": 30} and r["label"] == "Waspada"


def test_virustotal_domain_counts_as_virustotal_signal():
    rep = {**CLEAN, "virustotal_domain": [{"domain": "a.x.com", "malicious": 5}]}
    assert points(score(NO_IOC, rep)) == {"VirusTotal: 3 engine atau lebih menandai malicious": 35}
