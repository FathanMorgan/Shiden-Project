import pytest

from app.services.redactor import redact, redact_deep


@pytest.mark.parametrize(
    "text, expected",
    [
        ("WA ke 081234567890 ya", "WA ke [NOMOR_HP] ya"),
        ("hubungi 0812-3456-7890.", "hubungi [NOMOR_HP]."),
        ("CS: +62 812 3456 7890", "CS: [NOMOR_HP]"),
        ("nomor 6281234567890", "nomor [NOMOR_HP]"),
        ("NIK 3201234567890001 sesuai KTP", "NIK [NIK] sesuai KTP"),
        ("transfer ke BCA 1234567890 a.n. Budi", "transfer ke BCA [REKENING] a.n. Budi"),
        ("rek Mandiri 123-00-1234567-8", "rek Mandiri [REKENING]"),
        ("email budi.s@gmail.com segera", "email [EMAIL]@gmail.com segera"),
        ("From: Bank <cs@bank-palsu.xyz>", "From: Bank <[EMAIL]@bank-palsu.xyz>"),
    ],
)
def test_redacts_personal_data(text, expected):
    assert redact(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "kode OTP 482913 jangan dibagikan",  # OTP 6 digit
        "hadiah Rp1.500.000 untuk Anda",  # nominal bertitik
        "tanggal 18-12-2026 jam 10.07",
        "buka http://198.51.100.23/daftar",  # IP di URL
        "cek https://cek-resi.top/track?id=081234567890",  # angka di dalam URL tetap utuh (IOC)
        "http://3232235777/login",  # IP desimal di URL
        "bit.ly/1234567890123",
        "server 198.51.100.23 aktif",
        "sha256 " + "a3f9" * 16,
    ],
)
def test_keeps_non_personal(text):
    assert redact(text) == text


def test_redact_deep_only_strings():
    data = {"text": "WA 081234567890", "list": ["NIK 3201234567890001", 1234567890], "n": None}
    assert redact_deep(data) == {"text": "WA [NOMOR_HP]", "list": ["NIK [NIK]", 1234567890], "n": None}
