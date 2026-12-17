"""Teks antarmuka dalam dua bahasa. Bahasa dipilih di layar pembuka dan disimpan di cookie `lang`."""

DEFAULT_LANG = "id"

STRINGS = {
    "id": {
        "tagline": "Lihat wujud asli sebuah pesan sebelum kamu klik.",
        "language": "Bahasa",
        "play": "Mulai",
        "back": "Kembali",
        "form_title": "Periksa pesan",
        "input_type": "Jenis input",
        "tab_text": "Teks",
        "tab_link": "Link",
        "tab_image": "Screenshot",
        "tab_eml": "Email",
        "text_label": "Tempel pesan yang mencurigakan",
        "text_placeholder": "Contoh: Paket Anda tertahan, cek resi di …",
        "link_label": "Tempel link yang mau dicek",
        "link_placeholder": "contoh-link.xyz/hadiah",
        "link_hint": "Link tidak akan dibuka. Shiden hanya mencocokkannya dengan daftar situs berbahaya.",
        "image_title": "Upload screenshot chat (PNG/JPG)",
        "eml_title": "Upload file email (.eml)",
        "eml_hint": 'Di Gmail: buka email, menu titik tiga, lalu "Download message".',
        "drop": "Tarik file ke sini atau klik untuk memilih",
        "submit": "Periksa",
        "disclaimer": "Hasil cek bukan jaminan. Label Aman berarti tidak ditemukan tanda bahaya, bukan pasti aman.",
        "sources": "Sumber data: VirusTotal, Google Safe Browsing, WHOIS, dan Gemini.",
    },
    "en": {
        "tagline": "See what a message really is before you click.",
        "language": "Language",
        "play": "Play",
        "back": "Back",
        "form_title": "Check a message",
        "input_type": "Input type",
        "tab_text": "Text",
        "tab_link": "Link",
        "tab_image": "Screenshot",
        "tab_eml": "Email",
        "text_label": "Paste the suspicious message",
        "text_placeholder": "Example: Your package is on hold, check the tracking at …",
        "link_label": "Paste the link to check",
        "link_placeholder": "example-link.xyz/prize",
        "link_hint": "The link is never opened. Shiden only matches it against lists of dangerous sites.",
        "image_title": "Upload a chat screenshot (PNG/JPG)",
        "eml_title": "Upload an email file (.eml)",
        "eml_hint": 'In Gmail: open the email, the three-dot menu, then "Download message".',
        "drop": "Drag a file here or click to choose",
        "submit": "Check",
        "disclaimer": "Results are not a guarantee. A Safe label means no warning signs were found, not that it is certainly safe.",
        "sources": "Data sources: VirusTotal, Google Safe Browsing, WHOIS, and Gemini.",
    },
}


def pick_lang(value: str | None) -> str:
    return value if value in STRINGS else DEFAULT_LANG
