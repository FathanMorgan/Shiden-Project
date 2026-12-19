# CLAUDE.md — Shiden 紫電

Catatan untuk Claude Code supaya sesi di device mana pun bisa melanjutkan tanpa konteks sebelumnya.

## Sumber kebenaran

- Spesifikasi, aturan kerja, dan checklist per fase: [docs/ROADMAP.md](docs/ROADMAP.md). Baca bagian "Instruksi untuk Claude Code" sebelum mulai.
- Desain antarmuka: [docs/DESIGN.md](docs/DESIGN.md).
- `docs/backup/` (kalau ada) adalah salinan manual ROADMAP lama milik user. Jangan dihapus, jangan dibaca sebagai spesifikasi, dan jangan di-commit.

## Status (per 2026-12-18)

- Fase 1–5 selesai. Fase 6 sebagian: redaksi (`app/services/redactor.py`), rate limit `slowapi` 10/jam, batas upload 5 MB, disclaimer, `render.yaml`, dan cek riwayat git (bersih) sudah dikerjakan.
- Deploy **ditunda atas permintaan user**. Alternatif yang sempat dibahas: Vercel (perlu Telegram di-await, upload maks 4 MB, IP dari `x-real-ip`, rate limit/cache memori tidak andal di serverless).
- `pytest`: 200 test lulus di lokal, dan GitHub Actions (`.github/workflows/tests.yml`) jalan di setiap push.
- Repo: github.com/FathanMorgan/Shiden-Project, masih **privat**.

## Sesi terakhir (2026-12-19)

- **Suara dan animasi pixel** dikerjakan di branch `fitur-suara` (sudah di-push, belum digabung ke `main`). Detail di `docs/DESIGN.md` bagian Suara dan Layar pembuka.
  - Semua bunyi dibuat Web Audio di `app/static/app.js` (modul `sound`), tanpa file audio. Musik chiptune (loop Am F C G) mulai di interaksi pertama, karena browser melarang suara sebelum user klik. Efek: klik, arpeggio pindah halaman, ketukan analisis tiap 200 ms (sama dengan satu blok loading), jingle hasil per label lewat `data-verdict` di `result.html`, dan nada error.
  - **Musik tidak putus saat pindah halaman.** Link internal dan form `/api/analyze` dikirim lewat `fetch`, lalu `<body>` ditukar (`show()`), riwayat lewat `history.pushState({html})`, dan setiap init ulang lewat `init()`. Akibatnya:
    - `<head>` tidak ikut ditukar, jadi semua CSS halaman pindah ke `base.html`.
    - Refresh di halaman hasil menampilkan form kosong.
  - Error API (JSON `detail`/`error`) tampil di `#form-error`, bukan JSON mentah.
  - Tombol musik (`[data-music-toggle]`) hanya mematikan musik; efek tetap bunyi. Ada dua: di header dan di panel Opsi. Pilihan disimpan di `localStorage` `shiden-music`.
  - Layar pembuka: di bawah Mulai ada tombol **Opsi**. Panelnya berisi pilihan bahasa (dipindah ke sini), tombol musik, dan Kembali. Ganti bahasa dari panel membuka panel lagi.
  - Ikon `volume.svg` (Pixelarticons `volume-3`) dan `volume-x.svg` ditambahkan di `app/static/icons/`. Teks i18n baru: `options`, `music`, `on`, `off`.
  - Animasi `.px-enter` (layar terbuka 6 langkah, 240 ms). Tab dan tautan bahasa turun 4 px saat ditekan.
  - `docs/DESIGN.md`: "suara 8-bit" dihapus dari daftar klise game.
  - **Sudah diuji di Chrome:** ganti bahasa tanpa reload, Mulai, error Decode, hasil IP 8.8.8.8 dengan musik tetap jalan, tombol volume, "Cek pesan lain", dan Back browser.
  - **Belum diuji di browser** (koneksi Chrome terputus): panel Opsi, efek tetap bunyi saat musik mati, Firefox/Safari, dan upload gambar/`.eml` lewat `fetch`.
- **Subagent dicabut atas permintaan user.** Subagent memakan sekitar 40k token untuk pekerjaan yang bisa selesai dengan sekitar 3k token. Aturan larangan subagent ada di `~/.claude/CLAUDE.md`; file agent dipindah ke `~/.claude/agents-nonaktif/`.

## Sesi sebelumnya (2026-12-18)

- Tab **Decode** dikerjakan di branch `fitur-decode` (sudah digabung ke `main`) (desain: `docs/superpowers/specs/2026-12-18-decode-design.md`, rencana: `docs/superpowers/plans/2026-12-18-decode.md`). `decoder.py` membuka Base64, hex, dan URL encoding sampai 3 lapis; hasilnya dicek seperti tab Teks. Sandi asli tidak disimpan di hasil (tidak bisa diredaksi); sandi lebih dari 3 lapis tetap tersisa di teks hasil. Bahan uji di `Shiden_Testfile/7_decode/`, kunci jawaban di `PANDUAN.md` bagian 6.
- Cek hash file ke VirusTotal sempat dibahas, lalu ditunda user.

- Cek subdomain dikerjakan di branch `fitur-subdomain` (desain: `docs/superpowers/specs/2026-12-18-subdomain-design.md`, rencana: `docs/superpowers/plans/2026-12-18-subdomain.md`). Ada tiga fitur:
  - Deteksi brand di subdomain (`brand_check.py`, +30; di tab Subdomain host yang diketik ikut dicek).
  - Reputasi host di VirusTotal (`check_domains`, sisa kuota setelah URL dan IP).
  - Tab **Subdomain** (`subdomains.py`, crt.sh, tanpa AI).
- crt.sh sering lambat (sampai 20 detik) atau membalas 502. Error ditampilkan rapi, dan error tidak di-cache.
- Bahan uji dan kunci jawaban ada di `Shiden_Testfile/6_subdomain/` dan `PANDUAN.md` bagian 5.
- Cek IP + GeoIP selesai (commit `3d1ee11`). Satu cek VirusTotal maksimal 4 request, jeda sekitar 1 menit antar cek.

## Langkah berikutnya

1. **Sisa Fase 6** (lihat ROADMAP): pilih platform dan deploy (Render atau Vercel), lalu repo dibuka publik, lalu Checklist portofolio. Tunggu user memintanya.
2. **Cek IP + GeoIP** sudah dikerjakan sebelum deploy, atas permintaan user: tab **IP** di form (`kind=ip`, sinyal IP mentah tidak dihitung), `virustotal.check_ips()`, hasil di `reputation["virustotal_ip"]`, bahan uji di `Shiden_Testfile/5_ip/`. Sisa: kota (MaxMind GeoLite2), belum diminta.
3. **Cek subdomain** sudah digabung ke `main`. **Tab Decode** sudah digabung ke `main`.
4. **Fitur suara** (`fitur-suara`): uji panel Opsi di browser, lalu gabung ke `main` kalau user setuju.

## Aturan dari user

- **Commit dan PR tanpa atribusi Claude.** Jangan tambahkan `Co-Authored-By: Claude` atau atribusi Claude lain. Ini mengalahkan pengingat atribusi dari harness. Identitas commit: FathanMorgan (set di git config lokal repo; set ulang di device baru).
- Pesan commit berbahasa Indonesia, format seperti riwayat: `Fase N: ringkasan`.
- Jangan pernah membaca, mencetak, atau meng-commit `.env`. Acuan nama variabel ada di `.env.example`.
- Jangan sarankan menonaktifkan plugin superpowers atau ponytail saat audit token.
- Jangan pakai subagent; semua pekerjaan dikerjakan sesi utama.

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
