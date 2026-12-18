import hashlib
from pathlib import Path

from app.services.email_parser import parse
from app.services.extractor import extract

EML = Path(__file__).parent.parent / "Shiden_Testfile" / "4_email"


def test_phishing_apk_attachment():
    e = parse((EML / "01_phishing_bank_lampiran_apk.eml").read_bytes())
    assert e["auth"] == {"spf": "fail", "dkim": "none", "dmarc": "fail"}
    assert e["auth_failed"] and e["reply_to_mismatch"]
    assert [a["filename"] for a in e["attachments"]] == ["Verifikasi_Sentosa.apk"]
    assert "https://sentosa-verifikasi-akun.xyz/login" in extract(e["text"])["urls"]
    assert "Lampiran: Verifikasi_Sentosa.apk" in e["text"]


def test_softfail_and_attachment_hash():
    e = parse((EML / "02_phishing_tagihan_softfail.eml").read_bytes())
    assert e["auth"] == {"spf": "softfail", "dkim": "fail", "dmarc": "none"}
    assert e["auth_failed"] and not e["reply_to_mismatch"]
    [a] = e["attachments"]
    assert a["filename"] == "Rincian_Tagihan.pdf.exe"
    data = b"FILE UJI SHIDEN. Ini bukan aplikasi atau dokumen asli, hanya teks biasa.\n"
    assert a["sha256"] == hashlib.sha256(data).hexdigest() and a["size"] == len(data)
    iocs = extract(e["text"])
    assert "http://198.51.100.23/invoice" in iocs["urls"] and "198.51.100.23" in iocs["ips"]


def test_normal_email_passes():
    e = parse((EML / "03_normal_kantor.eml").read_bytes())
    assert set(e["auth"].values()) == {"pass"} and not e["auth_failed"]
    assert e["subject"] == "Jadwal gathering kantor"


def test_html_only_keeps_link_targets():
    raw = (
        b"From: a@bank.example\r\nSubject: x\r\nContent-Type: text/html; charset=utf-8\r\n\r\n"
        b'<p>Klik <a href="https://phish.xyz/login">di sini</a> &amp; masuk</p><script>alert(1)</script>'
    )
    e = parse(raw)
    assert "https://phish.xyz/login" in e["text"] and "& masuk" in e["text"]
    assert "<" not in e["text"] and "alert" not in e["text"]
    assert e["auth"] == {} and not e["auth_failed"] and e["attachments"] == []
