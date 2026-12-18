import base64
from urllib.parse import quote

from app.services.decoder import MAX_CHARS, decode


def b64(s: str) -> str:
    return base64.b64encode(s.encode()).decode()


def test_base64():
    assert decode(b64("Paket tertahan, cek http://cek-resi.top/x")) == {"steps": ["Base64"], "text": "Paket tertahan, cek http://cek-resi.top/x"}


def test_base64_urlsafe_without_padding():
    raw = base64.urlsafe_b64encode("https://a.xyz/?q=ä~~".encode()).decode().rstrip("=")
    assert decode(raw)["text"] == "https://a.xyz/?q=ä~~"


def test_base64_with_line_breaks():
    s = b64("halo " * 30)
    assert decode(s[:40] + "\n" + s[40:])["text"] == ("halo " * 30).strip()


def test_hex_variants():
    for s in ("48656c6c6f20776f726c64", "48 65 6c 6c 6f 20 77 6f 72 6c 64", "0x48656c6c6f20776f726c64", r"\x48\x65\x6c\x6c\x6f\x20\x77\x6f\x72\x6c\x64"):
        assert decode(s) == {"steps": ["Hex"], "text": "Hello world"}, s


def test_url_encoding():
    assert decode("https%3A%2F%2Fa.xyz%2Fmasuk%3Fid%3D1") == {"steps": ["URL encoding"], "text": "https://a.xyz/masuk?id=1"}


def test_layers_are_listed_in_order():
    assert decode(b64(quote("https://a.xyz/x y", safe="")))["steps"] == ["Base64", "URL encoding"]


def test_stops_after_three_layers():
    s = "halo dunia"
    for _ in range(4):
        s = b64(s)
    r = decode(s)
    assert r["steps"] == ["Base64"] * 3 and r["text"] == b64("halo dunia")


def test_plain_text_rejected():
    for s in ("halo apa kabar", "password", "12345678", "Paket Anda tertahan", ""):
        assert decode(s)["steps"] == [], s


def test_unreadable_rejected():
    assert decode(base64.b64encode(bytes(range(256))).decode())["steps"] == []


def test_output_truncated():
    assert len(decode(b64("a" * 20_000))["text"]) == MAX_CHARS


def test_digits_only_not_hex():
    assert decode("20242025")["steps"] == []  # tanggal atau nomor, bukan hex


def test_short_word_not_turned_into_garbage():
    assert decode("eeiimsmf")["steps"] == []  # dulu jadi "y袚ɟ"


def test_whitespace_result_rejected():
    assert decode(b64("        "))["steps"] == []


def test_hex_per_byte():
    for s in ("0x48 0x65 0x6c 0x6c 0x6f 0x20 0x77 0x6f 0x72 0x6c 0x64", "0x48,0x65,0x6c,0x6c,0x6f,0x20,0x77,0x6f,0x72,0x6c,0x64"):
        assert decode(s) == {"steps": ["Hex"], "text": "Hello world"}, s


def test_plus_becomes_space_outside_links():
    assert decode("halo+dunia%21")["text"] == "halo dunia!"
    assert decode("https%3A%2F%2Fa.xyz%2F%3Fq%3Da+b")["text"] == "https://a.xyz/?q=a+b"  # di link, + bisa tanda plus asli


def test_spaced_digits_not_hex():
    for s in ("2024 2025", "0812 3456 7890", "20:24:20:25"):
        assert decode(s)["steps"] == [], s


def test_digit_only_hex_with_marker_still_works():
    assert decode("0x31 0x32 0x33 0x34") == {"steps": ["Hex"], "text": "1234"}
