import asyncio
import json

import httpx
import pytest
from pydantic import SecretStr

from app.config import settings
from app.services import notifier

RESULT = {
    "time": "2026-12-17T10:07:00+07:00",
    "input": {"kind": "text", "text": "Halo kak, ini undangan https://undangan-nikah.xyz/apk buka ya, atau 198.51.100.23"},
    "iocs": {
        "urls": ["https://undangan-nikah.xyz/apk"],
        "domains": ["undangan-nikah.xyz"],
        "ips": ["198.51.100.23"],
    },
    "reputation": {
        "virustotal": [{"url": "https://undangan-nikah.xyz/apk", "found": True, "malicious": 12, "suspicious": 0, "total": 94}],
        "safebrowsing": {"matches": {"https://undangan-nikah.xyz/apk": ["MALWARE"]}},
        "domain_age": [{"domain": "undangan-nikah.xyz", "created": "2026-12-14", "age_days": 3}],
    },
    "ai": {"risk_level": "tinggi", "scam_type": "undangan APK palsu", "reasons": ["Meminta install APK."], "advice": []},
    "email": None,
    "score": 85,
    "label": "Bahaya",
    "signals": [],
}


def test_defang():
    assert notifier.defang("https://a.b.c/x") == "hxxps://a[.]b[.]c/x"
    assert notifier.defang_text("buka www.x.com dan s.id/a lalu 1.2.3.4, Rp1.500.000") == (
        "buka www[.]x[.]com dan s[.]id/a lalu 1[.]2[.]3[.]4, Rp1.500.000"
    )


def test_message_format():
    msg = notifier.format_message(RESULT)
    lines = msg.splitlines()
    assert lines[0] == "⚡ SHIDEN 紫電 · 危険 BAHAYA (skor 85)"
    assert lines[1] == "17 Des 2026 10:07"
    assert "Input: teks" in lines
    assert "- hxxps://undangan-nikah[.]xyz/apk" in lines
    assert "  VT 12/94 · Safe Browsing: cocok · umur domain 3 hari" in lines
    assert "- IP: 198[.]51[.]100[.]23" in lines
    assert "AI: undangan APK palsu. Meminta install APK." in lines
    assert lines[-1] == "📎 report.json"
    # Tidak ada URL, domain, atau IP yang lolos tanpa defang.
    assert "https://" not in msg and "nikah.xyz" not in msg and "198.51" not in msg



def test_message_ip_reputation_and_geo():
    rep = {**RESULT["reputation"], "virustotal_ip": [
        {"ip": "203.0.113.9", "found": True, "malicious": 3, "total": 94, "country": "ID", "asn": 7713, "as_owner": "Telkom.net"},
        {"ip": "8.8.4.4", "found": False},
    ]}
    r = {**RESULT, "iocs": {"urls": ["http://203.0.113.9/x"], "domains": [], "ips": ["203.0.113.9", "8.8.4.4", "10.0.0.1"]}, "reputation": rep}
    lines = notifier.format_message(r).splitlines()
    assert "- IP: 203[.]0[.]113[.]9" in lines and "  VT 3/94 · ID · AS7713 Telkom[.]net" in lines  # IP host link tetap dapat GeoIP
    assert "- IP: 8[.]8[.]4[.]4" in lines and "  VT belum ada data" in lines
    assert "- IP: 10[.]0[.]0[.]1" in lines


def test_message_email_and_ai_error():
    r = {
        **RESULT,
        "input": {"kind": "eml", "filename": "tagihan.eml"},
        "iocs": {"urls": [], "domains": [], "ips": []},
        "ai": {"risk_level": "sedang", "error": "Gemini tidak bisa dihubungi"},
        "email": {
            "from": "Tagihan <billing@tagihan.xyz>",
            "subject": "Bayar di bit.ly/x",
            "auth": {"spf": "softfail"},
            "attachments": [{"filename": "Rincian.pdf.exe", "sha256": "a3f9" + "0" * 60, "size": 1}],
        },
    }
    msg = notifier.format_message(r)
    assert "Input: email" in msg and "- File: Rincian[.]pdf[.]exe (SHA-256 a3f9…)" in msg
    assert "AI: tidak tersedia (Gemini tidak bisa dihubungi)" in msg
    assert "bit[.]ly/x" in msg and "spf=softfail" in msg and "File: tagihan[.]eml" in msg


def test_message_truncated():
    r = {**RESULT, "iocs": {**RESULT["iocs"], "urls": [f"https://x{i}.xyz/" + "a" * 50 for i in range(200)]}}
    msg = notifier.format_message(r)
    assert len(msg) == 4096 and msg.endswith("…")


@pytest.fixture
def creds(monkeypatch):
    monkeypatch.setattr(settings, "telegram_bot_token", SecretStr("123:abc"))
    monkeypatch.setattr(settings, "telegram_chat_id", "42")


def test_send_message_and_report(creds):
    calls = []

    def handler(req: httpx.Request):
        calls.append(req)
        return httpx.Response(200, json={"ok": True})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    assert asyncio.run(notifier.send(RESULT, client=client)) is True

    msg, doc = calls
    assert msg.url.path == "/bot123:abc/sendMessage"
    assert json.loads(msg.content) == {"chat_id": "42", "text": notifier.format_message(RESULT)}
    assert doc.url.path == "/bot123:abc/sendDocument"
    body = doc.content.decode()
    assert 'filename="report.json"' in body and '"label": "Bahaya"' in body


def test_send_failure_never_raises(creds, caplog):
    client = httpx.AsyncClient(transport=httpx.MockTransport(lambda req: httpx.Response(401)))
    assert asyncio.run(notifier.send(RESULT, client=client)) is False
    assert "123:abc" not in caplog.text  # token tidak boleh bocor ke log

    def boom(req):
        raise httpx.ConnectError("down")

    client = httpx.AsyncClient(transport=httpx.MockTransport(boom))
    assert asyncio.run(notifier.send(RESULT, client=client)) is False


def test_send_skipped_without_token(monkeypatch):
    monkeypatch.setattr(settings, "telegram_bot_token", SecretStr(""))
    assert asyncio.run(notifier.send(RESULT)) is False


def test_message_subdomain_tab_ai_skipped():
    r = {
        **RESULT,
        "input": {"kind": "subdomain", "text": "akun-aman.xyz"},
        "iocs": {"urls": [], "domains": ["akun-aman.xyz"], "ips": []},
        "ai": {"skipped": True},
    }
    msg = notifier.format_message(r)
    assert "Input: subdomain" in msg and "AI: tidak dipakai (tab Subdomain)" in msg
