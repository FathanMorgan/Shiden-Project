from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_index_page():
    r = client.get("/")
    assert r.status_code == 200
    assert "SHIDEN" in r.text and "Periksa" in r.text and 'id="play"' in r.text


def test_docs_page():
    assert client.get("/docs").status_code == 200


def test_strings_same_keys():
    from app.i18n import STRINGS

    assert STRINGS["id"].keys() == STRINGS["en"].keys()


def test_language_switch():
    c = TestClient(app)
    r = c.get("/?lang=en", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/"
    assert "lang=en" in r.headers["set-cookie"]
    r = c.get("/")
    assert '<html lang="en">' in r.text and "Check a message" in r.text and "Play" in r.text

    c.get("/?lang=xx")  # nilai asing jatuh ke bahasa Indonesia
    r = c.get("/")
    assert "Periksa pesan" in r.text and "Mulai" in r.text and "Play" not in r.text


# --- POST /api/analyze: Gemini, reputasi, dan Telegram di-mock ---

import pytest  # noqa: E402

from app.routers.analyze import MAX_UPLOAD, limiter  # noqa: E402
from app.services import ai_analyzer, notifier, reputation  # noqa: E402

SAMPLES = Path(__file__).parent.parent / "Shiden_Testfile"
AI_HIGH = {"risk_level": "tinggi", "scam_type": "kurir palsu", "reasons": ["Mengaku kurir.", "Link aneh."], "advice": ["Jangan klik link ini"], "urls_found": ["cek-resi.top/x"]}
CLEAN = {"virustotal": [], "safebrowsing": {"matches": {}}, "domain_age": []}


@pytest.fixture
def mocked(monkeypatch):
    calls = {"ai": [], "rep": [], "sent": []}

    async def fake_ai(text="", image=None, mime_type="image/png", lang="id", client=None):
        calls["ai"].append({"text": text, "image": image, "mime": mime_type, "lang": lang})
        return calls.get("ai_reply", AI_HIGH)

    async def fake_rep(iocs):
        calls["rep"].append(iocs)
        return CLEAN

    async def fake_send(result, client=None):
        calls["sent"].append(result)
        return True

    monkeypatch.setattr(ai_analyzer, "analyze", fake_ai)
    monkeypatch.setattr(reputation, "check_all", fake_rep)
    monkeypatch.setattr(notifier, "send", fake_send)
    limiter.reset()  # batas 10 cek per jam berlaku lintas test
    return calls


def test_analyze_text(mocked):
    r = client.post("/api/analyze", data={"kind": "text", "text": "Paket tertahan, cek resi di cek-resi.top/x"})
    assert r.status_code == 200
    assert "<title>WASPADA · SHIDEN" in r.text and "st-warn" in r.text  # AI tinggi saja = 30 -> Waspada
    assert 'aria-valuenow="30"' in r.text and "kurir palsu" in r.text and "Jangan klik link ini" in r.text
    assert "cek-resi[.]top/x" in r.text  # IOC di Mode Teknis di-defang
    assert mocked["rep"][0]["urls"] == ["cek-resi.top/x"]
    [sent] = mocked["sent"]  # Telegram dikirim sekali lewat BackgroundTasks
    assert sent["input"] == {"kind": "text", "text": "Paket tertahan, cek resi di cek-resi.top/x"}
    assert sent["score"] == 30 and sent["label"] == "Waspada" and sent["ai"] == AI_HIGH


def test_analyze_link_english(mocked):
    mocked["ai_reply"] = {"risk_level": "rendah", "scam_type": "tidak ada", "reasons": ["Domain resmi."], "advice": [], "urls_found": []}
    c = TestClient(app, cookies={"lang": "en"})
    r = c.post("/api/analyze", data={"kind": "link", "url": "https://www.google.com"})
    assert r.status_code == 200 and "<title>SAFE · SHIDEN" in r.text
    assert mocked["ai"][0]["lang"] == "en"
    assert "Advisory provided by Google" in r.text


def test_analyze_image_runs_ai_first(mocked):
    png = (SAMPLES / "3_screenshot" / "01_penipuan_kurir.png").read_bytes()
    r = client.post("/api/analyze", data={"kind": "image"}, files={"image": ("chat.png", png, "image/png")})
    assert r.status_code == 200
    assert mocked["ai"][0]["image"] == png and mocked["ai"][0]["mime"] == "image/png"
    assert mocked["rep"][0]["urls"] == ["cek-resi.top/x"]  # URL dari AI diteruskan ke reputasi
    assert mocked["sent"][0]["input"] == {"kind": "image", "filename": "chat.png"}


def test_analyze_image_rejects_non_image(mocked):
    r = client.post("/api/analyze", data={"kind": "image"}, files={"image": ("x.png", b"<html>", "image/png")})
    assert r.status_code == 400 and not mocked["ai"] and not mocked["sent"]


def test_analyze_eml(mocked):
    raw = (SAMPLES / "4_email" / "01_phishing_bank_lampiran_apk.eml").read_bytes()
    r = client.post("/api/analyze", data={"kind": "eml"}, files={"eml": ("bank.eml", raw, "message/rfc822")})
    assert r.status_code == 200 and "<title>BAHAYA · SHIDEN" in r.text
    sent = mocked["sent"][0]
    points = {s["signal"]: s["points"] for s in sent["signals"]}
    assert points["Ada link atau lampiran .apk"] == 20 and points["Email gagal SPF, DKIM, atau DMARC"] == 10
    assert sent["score"] == 60 and sent["label"] == "Bahaya"
    assert sent["input"] == {"kind": "eml", "filename": "bank.eml"} and "text" not in sent["email"]
    assert "Verifikasi_Sentosa.apk" in mocked["ai"][0]["text"]
    assert "Verifikasi_Sentosa.apk" in r.text and sent["email"]["attachments"][0]["sha256"] in r.text


def test_analyze_ai_unavailable_shows_signals(mocked):
    mocked["ai_reply"] = {"risk_level": "sedang", "error": "GEMINI_API_KEY belum diisi"}
    r = client.post("/api/analyze", data={"kind": "text", "text": "buka http://198.51.100.23/daftar"})
    assert r.status_code == 200 and "Analisis AI tidak tersedia." in r.text
    assert "Link atau alamat memakai IP mentah" in r.text  # alasan diambil dari sinyal skor
    assert mocked["sent"][0]["score"] == 35


def test_analyze_empty_and_unknown(mocked):
    assert client.post("/api/analyze", data={"kind": "text", "text": "  "}).status_code == 400
    assert client.post("/api/analyze", data={"kind": "zip"}).status_code == 400
    assert not mocked["sent"]


def test_redaction_before_gemini_and_telegram(mocked):
    text = "Transfer ke BCA 1234567890, konfirmasi WA 081234567890 atau cs@bank-palsu.xyz, cek bit.ly/abc"
    r = client.post("/api/analyze", data={"kind": "text", "text": text})
    assert r.status_code == 200
    redacted = "Transfer ke BCA [REKENING], konfirmasi WA [NOMOR_HP] atau [EMAIL]@bank-palsu.xyz, cek bit.ly/abc"
    assert mocked["ai"][0]["text"] == redacted
    assert mocked["rep"][0]["urls"] == ["bit.ly/abc"]  # IOC tetap diambil dari teks asli
    sent = mocked["sent"][0]
    assert sent["input"]["text"] == redacted and "081234567890" not in str(sent)


def test_redaction_eml_header(mocked):
    raw = (SAMPLES / "4_email" / "01_phishing_bank_lampiran_apk.eml").read_bytes()
    client.post("/api/analyze", data={"kind": "eml"}, files={"eml": ("bank.eml", raw, "message/rfc822")})
    assert "[EMAIL]@" in mocked["ai"][0]["text"] and "[EMAIL]@" in mocked["sent"][0]["email"]["from"]


def test_upload_too_large(mocked):
    big = b"\x89PNG\r\n\x1a\n" + b"0" * MAX_UPLOAD
    r = client.post("/api/analyze", data={"kind": "image"}, files={"image": ("big.png", big, "image/png")})
    assert r.status_code == 413 and not mocked["ai"]


def test_screenshot_warning_and_logging_notice():
    r = client.get("/")
    assert "Tutupi nomor rekening dan data pribadimu sebelum upload." in r.text
    assert "dicatat untuk pemantauan" in r.text


def test_rate_limit_10_per_hour(mocked):
    for _ in range(10):
        assert client.post("/api/analyze", data={"kind": "text", "text": "halo"}).status_code == 200
    r = client.post("/api/analyze", data={"kind": "text", "text": "halo"})
    assert r.status_code == 429 and len(mocked["sent"]) == 10


def test_analyze_shows_ip_geo(mocked, monkeypatch):
    async def rep_ip(iocs):
        return {**CLEAN, "virustotal_ip": [{"ip": "8.8.8.8", "found": True, "malicious": 0, "total": 90, "country": "US", "asn": 15169, "as_owner": "GOOGLE"}, {"ip": "192.168.1.1", "private": True}]}

    monkeypatch.setattr(reputation, "check_all", rep_ip)
    r = client.post("/api/analyze", data={"kind": "text", "text": "server 8.8.8.8 dan router 192.168.1.1"})
    assert r.status_code == 200
    assert "VIRUSTOTAL IP" in r.text and "Alamat IP" in r.text  # ringkasan di hasil utama + Mode Teknis
    assert r.text.count("8[.]8[.]8[.]8: 0/90 malicious · US · AS15169 GOOGLE") == 2
    assert "IP privat/khusus, tidak dicek" in r.text


def test_ip_tab(mocked):
    r = client.get("/")
    assert 'data-tab="ip"' in r.text and 'name="ip"' in r.text

    r = client.post("/api/analyze", data={"kind": "ip", "ip": "8.8.8.8"})
    assert r.status_code == 200 and 'aria-valuenow="30"' in r.text  # hanya AI tinggi (+30), tanpa +20 IP mentah
    assert mocked["rep"][0]["ips"] == ["8.8.8.8"] and mocked["ai"][0]["text"] == "8.8.8.8"
    sent = mocked["sent"][0]
    assert sent["input"] == {"kind": "ip", "text": "8.8.8.8"}
    assert not any("IP mentah" in s["signal"] for s in sent["signals"])  # di tab IP, IP bukan sinyal bahaya


def test_ip_tab_rejects_non_ip(mocked):
    r = client.post("/api/analyze", data={"kind": "ip", "ip": "bukan-ip"})
    assert r.status_code == 400 and not mocked["ai"]


def test_brand_impersonation_shown(mocked):
    r = client.post("/api/analyze", data={"kind": "link", "url": "https://login.bca.co.id.akun-aman.xyz/masuk"})
    assert r.status_code == 200
    assert "Nama BCA dipakai di subdomain akun-aman[.]xyz, yang bukan domain resmi BCA" in r.text
    assert "BRAND" in r.text  # baris Mode Teknis
    assert mocked["sent"][0]["impersonation"][0]["brand"] == "BCA"


def test_analyze_shows_vt_host(mocked, monkeypatch):
    async def rep_host(iocs):
        return {**CLEAN, "virustotal_domain": [{"domain": "login.akun-aman.xyz", "found": True, "malicious": 6, "total": 90}]}

    monkeypatch.setattr(reputation, "check_all", rep_host)
    r = client.post("/api/analyze", data={"kind": "link", "url": "https://login.akun-aman.xyz/"})
    assert r.status_code == 200 and "VIRUSTOTAL HOST" in r.text
    assert r.text.count("login[.]akun-aman[.]xyz: 6/90 malicious") == 2  # ringkasan + Mode Teknis


@pytest.fixture
def sub_rep(monkeypatch):
    calls = []

    async def fake(domain):
        calls.append(domain)
        crt = {
            "domain": domain,
            "total": 2,
            "names": [
                {"name": "login.bca.co.id.akun-aman.xyz", "first_seen": "2026-12-10"},
                {"name": "mail.akun-aman.xyz", "first_seen": "2026-11-02"},
            ],
            "flagged": [{"host": "login.bca.co.id.akun-aman.xyz", "brand": "BCA", "registered": "akun-aman.xyz"}],
        }
        return {**CLEAN, "virustotal_ip": [], "virustotal_domain": [], "crtsh": crt}

    monkeypatch.setattr(reputation, "check_subdomains", fake)
    return calls


def test_subdomain_tab(mocked, sub_rep):
    page = client.get("/").text
    assert 'data-tab="subdomain"' in page and 'name="domain"' in page

    r = client.post("/api/analyze", data={"kind": "subdomain", "domain": "https://login.akun-aman.xyz/x"})
    assert r.status_code == 200 and sub_rep == ["akun-aman.xyz"]
    assert not mocked["ai"] and not mocked["rep"]  # Gemini dan check_all tidak dipanggil
    assert "mail[.]akun-aman[.]xyz" in r.text and "2026-11-02" in r.text
    assert "2 ditemukan, sumber crt.sh" in r.text and "memakai nama BCA" in r.text
    assert 'aria-valuenow="30"' in r.text  # hanya sinyal brand
    assert "Tab Subdomain tidak memakai AI" in r.text
    sent = mocked["sent"][0]
    assert sent["input"] == {"kind": "subdomain", "text": "akun-aman.xyz"}
    assert sent["impersonation"][0]["brand"] == "BCA"


def test_subdomain_tab_checks_typed_host(mocked, monkeypatch):
    # Domain karangan: crt.sh tidak punya data, tapi host yang diketik tetap memakai nama BCA.
    async def fake(domain):
        return {**CLEAN, "virustotal_domain": [], "crtsh": {"domain": domain, "total": 0, "names": [], "flagged": []}}

    monkeypatch.setattr(reputation, "check_subdomains", fake)
    r = client.post("/api/analyze", data={"kind": "subdomain", "domain": "login.bca.co.id.verifikasi-akun.xyz"})
    assert "Nama BCA dipakai di subdomain verifikasi-akun[.]xyz" in r.text
    assert 'aria-valuenow="30"' in r.text and mocked["sent"][0]["impersonation"][0]["brand"] == "BCA"


def test_subdomain_tab_rejects_invalid(mocked, sub_rep):
    for bad in ("8.8.8.8", "bca.co.id%", "a_b.com", ""):
        assert client.post("/api/analyze", data={"kind": "subdomain", "domain": bad}).status_code == 400
    assert not sub_rep


def test_subdomain_tab_crtsh_error(mocked, monkeypatch):
    async def fake(domain):
        return {**CLEAN, "virustotal_domain": [], "crtsh": {"domain": domain, "error": "crt.sh tidak bisa dihubungi, coba lagi nanti"}}

    monkeypatch.setattr(reputation, "check_subdomains", fake)
    r = client.post("/api/analyze", data={"kind": "subdomain", "domain": "akun-aman.xyz"})
    assert r.status_code == 200 and "crt.sh tidak bisa dihubungi" in r.text


def test_subdomain_tab_more_than_100(mocked, monkeypatch):
    async def fake(domain):
        names = [{"name": f"s{i}.{domain}", "first_seen": "2026-12-01"} for i in range(100)]
        return {**CLEAN, "virustotal_domain": [], "crtsh": {"domain": domain, "total": 340, "names": names, "flagged": []}}

    monkeypatch.setattr(reputation, "check_subdomains", fake)
    r = client.post("/api/analyze", data={"kind": "subdomain", "domain": "akun-aman.xyz"})
    assert "menampilkan 100 terbaru dari 340" in r.text


def test_subdomain_tab_one_line_per_brand_and_domain(mocked, monkeypatch):
    async def fake(domain):
        flagged = [{"host": f"{p}.bca.akun-aman.xyz", "brand": "BCA", "registered": "akun-aman.xyz"} for p in ("login", "m", "ib")]
        names = [{"name": f["host"], "first_seen": "2026-12-01"} for f in flagged]
        return {**CLEAN, "virustotal_domain": [], "crtsh": {"domain": domain, "total": 3, "names": names, "flagged": flagged}}

    monkeypatch.setattr(reputation, "check_subdomains", fake)
    r = client.post("/api/analyze", data={"kind": "subdomain", "domain": "akun-aman.xyz"})
    assert r.text.count("Nama BCA dipakai di subdomain akun-aman[.]xyz") == 1


# --- Tab Decode ---


def test_decode_tab(mocked):
    import base64

    page = client.get("/").text
    assert 'data-tab="decode"' in page and 'name="encoded"' in page

    msg = "Paket tertahan, cek resi di cek-resi.top/x"
    r = client.post("/api/analyze", data={"kind": "decode", "encoded": base64.b64encode(msg.encode()).decode()})
    assert r.status_code == 200
    assert mocked["ai"][0]["text"] == msg and "cek-resi.top" in str(mocked["rep"][0])
    assert "Hasil decode" in r.text and "Langkah: Base64" in r.text and msg in r.text
    assert mocked["sent"][0]["input"] == {"kind": "decode", "text": msg, "steps": ["Base64"]}  # sandi asli tidak ikut


def test_decode_tab_rejects_plain_text(mocked):
    for bad, detail in (("halo apa kabar", "Tidak ada encoding yang dikenali"), ("  ", "Input kosong")):
        r = client.post("/api/analyze", data={"kind": "decode", "encoded": bad})
        assert r.status_code == 400 and r.json()["detail"] == detail
    assert not mocked["ai"] and not mocked["rep"]


def test_decode_tab_escapes_html(mocked):
    import base64

    r = client.post("/api/analyze", data={"kind": "decode", "encoded": base64.b64encode(b"<script>alert(1)</script>").decode()})
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in r.text and "<script>alert(1)" not in r.text
