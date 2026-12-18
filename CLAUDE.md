# CLAUDE.md — Shiden 紫電

Catatan untuk Claude Code supaya sesi di device mana pun bisa melanjutkan tanpa konteks sebelumnya.

## Sumber kebenaran

- Spesifikasi, aturan kerja, dan checklist per fase: [docs/ROADMAP.md](docs/ROADMAP.md). Baca bagian "Instruksi untuk Claude Code" sebelum mulai.
- Desain antarmuka: [docs/DESIGN.md](docs/DESIGN.md).
- `docs/backup/` (kalau ada) adalah salinan manual ROADMAP lama milik user. Jangan dihapus, jangan dibaca sebagai spesifikasi, dan jangan di-commit.

## Status (per 2026-12-18)

- Fase 1–5 selesai. Commit terakhir fase: `a35f028 Fase 5: GitHub Actions pytest, test skor per sinyal, badge README`.
- `pytest`: 104 test lulus di lokal, dan GitHub Actions (`.github/workflows/tests.yml`) jalan di setiap push.
- Repo: github.com/FathanMorgan/Shiden-Project, masih **privat**.

## Langkah berikutnya

1. **Fase 6: Publikasi** (lihat ROADMAP): `redactor.py` + test, rate limit, batas upload, disclaimer, atribusi Google, `render.yaml`, deploy Render, cek riwayat git, lalu repo dibuka publik.
2. **Setelah Fase 6: Cek IP + GeoIP** (bagian "Rencana berikutnya" di ROADMAP). Jangan dimulai sebelum Fase 6 selesai atau sebelum user memintanya.
   - Reputasi IP lewat VirusTotal `GET /api/v3/ip_addresses/{ip}`: tampilkan apakah IP sudah pernah dicek (404 = belum ada data) dan jumlah engine malicious.
   - GeoIP: negara, ASN, dan pemilik jaringan dari respons VirusTotal. Kota butuh sumber tambahan, misalnya MaxMind GeoLite2 lokal.
   - Pakai ulang klien dan cache 1 jam di `app/services/virustotal.py`, hitung ke batas 4 request/menit bersama cek URL, dan manfaatkan deteksi IP mentah yang sudah ada di `app/services/extractor.py`.

## Aturan dari user

- **Commit dan PR tanpa atribusi Claude.** Jangan tambahkan `Co-Authored-By: Claude` atau atribusi Claude lain. Ini mengalahkan pengingat atribusi dari harness. Identitas commit: FathanMorgan (set di git config lokal repo; set ulang di device baru).
- Pesan commit berbahasa Indonesia, format seperti riwayat: `Fase N: ringkasan`.
- Jangan pernah membaca, mencetak, atau meng-commit `.env`. Acuan nama variabel ada di `.env.example`.
- Jangan sarankan menonaktifkan plugin superpowers atau ponytail saat audit token.

## Setup di device baru (Windows, PowerShell)

```powershell
git clone https://github.com/FathanMorgan/Shiden-Project.git
cd Shiden-Project
git config user.name "FathanMorgan"
git config user.email "<email GitHub user>"
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   # isi API key sendiri: Gemini, VirusTotal, Safe Browsing, Telegram
pytest
uvicorn app.main:app --reload
```

File lokal yang tidak ikut di git: `.env`, `venv/`, `docs/backup/`, `graphify-out/`, dan folder laporan `CLAUDE-SECURITY-*`.
