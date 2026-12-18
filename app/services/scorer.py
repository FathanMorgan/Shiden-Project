"""Gabungkan semua sinyal jadi skor 0–100 dan label. Bobot sesuai tabel di docs/ROADMAP.md."""

from urllib.parse import urlsplit

# Batas bawah skor tiap label, dari yang tertinggi.
LABELS = ((60, "Bahaya"), (30, "Waspada"), (0, "Aman"))


def _is_apk(name: str) -> bool:
    return urlsplit(name).path.lower().endswith(".apk")


def score(
    iocs: dict[str, list[str]],
    reputation: dict,
    ai_risk: str | None = None,
    attachments: list[str] = (),
    email_auth_failed: bool = False,
    impersonation: list[dict] = (),
) -> dict:
    """iocs = extractor.extract(), reputation = reputation.check_all().

    ai_risk: "tinggi" | "sedang" | "rendah" | None (AI tidak dijalankan).
    impersonation = brand_check.impersonations(): brand di subdomain domain lain.
    Kembalikan {"score", "label", "signals": [{"signal", "points"}]}; tiap sinyal dihitung sekali.
    """
    vt = [*reputation.get("virustotal", []), *reputation.get("virustotal_ip", []), *reputation.get("virustotal_domain", [])]
    vt_max = max((r.get("malicious", 0) for r in vt), default=0)
    checks = [
        (bool(reputation.get("safebrowsing", {}).get("matches")), "URL ada di daftar Google Safe Browsing", 40),
        (vt_max >= 3, "VirusTotal: 3 engine atau lebih menandai malicious", 35),
        (1 <= vt_max <= 2, "VirusTotal: 1–2 engine menandai malicious", 15),
        (ai_risk == "tinggi", "AI menilai risiko tinggi", 30),
        (ai_risk == "sedang", "AI menilai risiko sedang", 15),
        (any(map(_is_apk, [*iocs["urls"], *attachments])), "Ada link atau lampiran .apk", 20),
        (bool(iocs["ips"]), "Link atau alamat memakai IP mentah, bukan nama domain", 20),
        (any(d.get("age_days", 30) < 30 for d in reputation.get("domain_age", [])), "Umur domain di bawah 30 hari", 15),
        (email_auth_failed, "Email gagal SPF, DKIM, atau DMARC", 10),
        (bool(impersonation), "Nama brand dipakai di subdomain domain lain", 30),
    ]
    signals = [{"signal": name, "points": points} for hit, name, points in checks if hit]
    total = min(sum(s["points"] for s in signals), 100)
    label = next(name for floor, name in LABELS if total >= floor)
    return {"score": total, "label": label, "signals": signals}
