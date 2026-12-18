# CLAUDE.md — Shiden 紫電

Catatan untuk Claude Code supaya sesi di device mana pun bisa melanjutkan tanpa konteks sebelumnya.

## Sumber kebenaran

- Spesifikasi, aturan kerja, dan checklist per fase: [docs/ROADMAP.md](docs/ROADMAP.md). Baca bagian "Instruksi untuk Claude Code" sebelum mulai.
- Desain antarmuka: [docs/DESIGN.md](docs/DESIGN.md).
- `docs/backup/` (kalau ada) adalah salinan manual ROADMAP lama milik user. Jangan dihapus, jangan dibaca sebagai spesifikasi, dan jangan di-commit.

## Status (per 2026-12-18)

- Fase 1–5 selesai. Fase 6 sebagian: redaksi (`app/services/redactor.py`), rate limit `slowapi` 10/jam, batas upload 5 MB, disclaimer, `render.yaml`, dan cek riwayat git (bersih) sudah dikerjakan.
- Deploy **ditunda atas permintaan user**. Alternatif yang sempat dibahas: Vercel (perlu Telegram di-await, upload maks 4 MB, IP dari `x-real-ip`, rate limit/cache memori tidak andal di serverless).
- `pytest`: 138 test lulus di lokal, dan GitHub Actions (`.github/workflows/tests.yml`) jalan di setiap push.
- Repo: github.com/FathanMorgan/Shiden-Project, masih **privat**.

## Sesi terakhir (2026-12-18)

- Fitur cek IP + GeoIP dikerjakan lebih dulu, deploy ditunda. Commit `3d1ee11`.
- Tab **IP** ditambahkan di form, ikon `app/static/icons/server.svg` diambil dari pixelarticons.
- `Shiden_Testfile/5_ip/` berisi 3 skenario pesan, `daftar_ip.txt`, dan `campuran_ip.txt`. File campuran memuat IP aman (8.8.8.8, 1.1.1.1, 9.9.9.9, 208.67.222.222), IP berbahaya, dan 1 IP privat, dibagi 3 grup. Kunci jawaban di `Shiden_Testfile/PANDUAN.md` bagian 4.
- Semua IP publik di bahan uji sudah dicek ke VirusTotal sungguhan. IP berbahaya diambil dari abuse.ch Feodo Tracker, Emerging Threats, dan CINS Army. Satu cek maksimal 4 IP publik, jeda sekitar 1 menit antar cek.
- Satu grup ditempel per baris di tab IP, dengan IP dipisah spasi. Kolom IP hanya satu baris, jadi baris baru bisa hilang saat ditempel.
- Pertanyaan yang sempat dibahas: deploy ke Vercel, dan model subagent (haiku atau sonnet). Agent utama tetap Opus.

## Langkah berikutnya

1. **Sisa Fase 6** (lihat ROADMAP): pilih platform dan deploy (Render atau Vercel), lalu repo dibuka publik, lalu Checklist portofolio. Tunggu user memintanya.
2. **Cek IP + GeoIP** sudah dikerjakan sebelum deploy, atas permintaan user: tab **IP** di form (`kind=ip`, sinyal IP mentah tidak dihitung), `virustotal.check_ips()`, hasil di `reputation["virustotal_ip"]`, bahan uji di `Shiden_Testfile/5_ip/`. Sisa: kota (MaxMind GeoLite2), belum diminta.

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
