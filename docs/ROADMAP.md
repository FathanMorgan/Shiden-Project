# SHIDEN 紫電 — Roadmap dan Spesifikasi

**Shiden** (紫電, "kilat ungu") adalah web app tempat orang awam menempelkan pesan, link, screenshot chat, atau email yang mencurigakan, lalu mendapat label **Aman / Waspada / Bahaya** dengan penjelasan bahasa sehari-hari. Setiap hasil cek juga dikirim ke Telegram lengkap dengan datanya.

Urutannya: dipakai sendiri dulu (Fase 1–5), lalu dipublikasikan dengan redaksi data pribadi (Fase 6). Dikerjakan di Windows, biaya Rp0.

## Instruksi untuk Claude Code

- Kerjakan **satu fase per sesi**, berurutan. Jangan mulai fase berikutnya sebelum syarat "Selesai jika" fase sekarang terpenuhi.
- Setelah setiap fase: jalankan `pytest`, laporkan hasilnya, dan centang tugas yang selesai di file ini.
- Lingkungan: Windows, Python 3.12, `venv`. Tulis perintah dalam format PowerShell/CMD.
- Jangan pernah membaca isi, mencetak, atau meng-commit `.env`. Gunakan `.env.example` sebagai acuan nama variabel.
- Semua panggilan ke API luar (Gemini, VirusTotal, Safe Browsing, WHOIS, Telegram) harus di-mock di test.
- Server **tidak boleh** membuka atau mengunduh URL dari input pengguna. URL hanya dikirim ke API reputasi.
- Jangan menambahkan redaksi data pribadi sebelum Fase 6.
- Semua template HTML wajib mengikuti [DESIGN.md](DESIGN.md). Jangan memakai warna, font, atau ornamen di luar yang tertulis di sana.
- Patuhi **Larangan desain "AI slop"** secara ketat. Kalau ragu, pilih yang lebih sederhana dan lebih datar.

## Ringkasan

Pengguna:

- **Orang awam**: butuh jawaban cepat dan saran tindakan (jangan klik, blokir, lapor).
- **Rekruter dan tim SOC**: melihat Mode Teknis berisi IOC, hasil tiap pengecekan, dan cara skor dihitung.

Fitur MVP:

1. Input: teks pesan, link, screenshot (PNG/JPG), file .eml
2. Ekstraksi IOC: URL, domain, IP, hash lampiran
3. Cek reputasi: VirusTotal, Google Safe Browsing, umur domain lewat WHOIS
4. Analisis AI: Gemini menilai pola penipuan dan menulis penjelasan
5. Skor gabungan 0–100, dipetakan ke label
6. Halaman hasil: label, alasan, saran tindakan, plus Mode Teknis
7. Notifikasi Telegram: ringkasan hasil sebagai pesan, data lengkap sebagai file `report.json`

Ditambahkan saat publikasi: redaksi data pribadi, rate limit, deploy publik.
Di luar rencana: login, riwayat cek, bot Telegram untuk pengguna, aplikasi mobile.

## Desain antarmuka

Lihat [DESIGN.md](DESIGN.md).

## Tech stack

| Bagian | Pilihan | Batas gratis / catatan |
| --- | --- | --- |
| Bahasa | Python 3.12 | `venv` |
| Backend | FastAPI + Uvicorn | Dokumentasi API otomatis di `/docs` |
| Frontend | Jinja2 + Tailwind CSS (CDN) + sedikit JavaScript | Tanpa build tool. Gaya pixel art: font Google Fonts (OFL), ikon Pixelarticons (MIT) |
| AI | Gemini API (model Flash atau Flash-Lite) lewat SDK `google-genai` | Ada free tier; limit per model dilihat di AI Studio. Data di free tier dipakai Google untuk meningkatkan produknya ([pricing](https://ai.google.dev/pricing), [rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)) |
| Reputasi URL/hash | VirusTotal Public API v3 | 4 request/menit, 500/hari, non-komersial ([docs](https://docs.virustotal.com/docs/public-vs-premium-api)) |
| Daftar situs berbahaya | Google Safe Browsing Lookup API v4 | Gratis, non-komersial, wajib atribusi "Advisory provided by Google" ([usage](https://developers.google.com/safe-browsing/v4/usage-limits)) |
| Umur domain | `python-whois` | Tanpa API key |
| Parsing email | Modul bawaan `email` | Header, `Authentication-Results`, lampiran |
| Notifikasi | Telegram Bot API (`sendMessage` + `sendDocument`) lewat `httpx` | Satu pesan maksimal 4096 karakter |
| Testing | `pytest` + `httpx` | Semua API luar di-mock |
| Deploy (Fase 6) | Render Free Web Service | Tidur setelah 15 menit tanpa trafik, bangun sekitar 1 menit, file lokal hilang saat restart ([docs](https://render.com/docs/free)) |

Karena VirusTotal hanya 4 request per menit, batasi satu pengecekan maksimal 3 URL dan simpan hasil di cache memori selama 1 jam.

`requirements.txt` awal:

```text
fastapi
uvicorn[standard]
jinja2
python-multipart
pydantic-settings
httpx
google-genai
python-whois
tldextract
pytest
```

## Alur kerja

Urutan proses di `POST /api/analyze`:

1. Terima input: teks, link, gambar (PNG/JPG), atau file .eml.
2. Ambil IOC dengan `extractor.py`. Untuk .eml, jalankan `email_parser.py` dulu, lalu `extractor.py`.
3. Jalankan bersamaan (`asyncio.gather`): `ai_analyzer.py` dan pengecekan reputasi (`virustotal.py`, `safebrowsing.py`, `domain_age.py`). Untuk screenshot, `ai_analyzer.py` jalan lebih dulu karena URL-nya baru diketahui setelah dibaca Gemini.
4. `scorer.py` menggabungkan semua sinyal jadi skor 0–100 dan label.
5. Kembalikan halaman hasil ke pengguna.
6. `notifier.py` mengirim ringkasan dan `report.json` ke Telegram lewat `BackgroundTasks`, supaya halaman hasil tidak ikut menunggu.

Selama Fase 1–5, teks dan screenshot dikirim ke Gemini apa adanya. Di Fase 6, `redactor.py` disisipkan sebelum Gemini dan sebelum `notifier.py`.

## Struktur folder

```text
shiden/
├── app/
│   ├── main.py              # membuat app FastAPI, mendaftarkan router dan static files
│   ├── config.py            # membaca API key dan token dari .env (pydantic-settings)
│   ├── schemas.py           # model Pydantic: AnalyzeRequest, Indicator, AIResult, AnalyzeResult
│   ├── routers/
│   │   ├── pages.py         # GET / (form) dan halaman hasil
│   │   └── analyze.py       # POST /api/analyze (teks, link, gambar, .eml)
│   ├── services/
│   │   ├── extractor.py     # ambil URL, domain, IP dari teks
│   │   ├── email_parser.py  # parse .eml: From, Reply-To, Authentication-Results, lampiran
│   │   ├── virustotal.py    # klien VirusTotal v3 + cache 1 jam
│   │   ├── safebrowsing.py  # klien Google Safe Browsing Lookup v4
│   │   ├── domain_age.py    # umur domain lewat WHOIS
│   │   ├── reputation.py    # jalankan VirusTotal, Safe Browsing, WHOIS bersamaan
│   │   ├── ai_analyzer.py   # panggil Gemini (teks + gambar), minta output JSON
│   │   ├── scorer.py        # gabungkan semua sinyal jadi skor 0–100 + label
│   │   ├── notifier.py      # kirim ringkasan + report.json ke Telegram, URL di-defang
│   │   └── redactor.py      # [Fase 6] samarkan nomor HP, rekening, NIK, email
│   ├── prompts/
│   │   └── scam_analysis.txt  # prompt AI, dipisah dari kode
│   ├── templates/
│   │   ├── base.html
│   │   ├── index.html       # form input dengan tab Teks / Link / IP / Screenshot / Email
│   │   └── result.html      # label, alasan, saran, Mode Teknis (bisa dibuka-tutup)
│   └── static/
│       ├── app.js           # loading state, preview gambar, toggle Mode Teknis
│       └── icons/           # SVG Pixelarticons yang dipakai + LICENSE (MIT)
├── tests/
│   ├── samples/             # contoh pesan dan .eml buatan sendiri, tanpa data asli
│   ├── test_extractor.py
│   ├── test_scorer.py
│   ├── test_notifier.py     # format pesan dan defang URL
│   ├── test_api.py          # API luar dan Telegram di-mock
│   └── test_redactor.py     # [Fase 6]
├── docs/
│   ├── ROADMAP.md           # file ini
│   ├── architecture.png
│   └── screenshots/
├── .env.example
├── .gitignore               # wajib berisi .env dan venv/
├── requirements.txt
├── render.yaml              # [Fase 6] konfigurasi deploy Render
├── LICENSE                  # MIT
└── README.md
```

`.env.example`:

```text
GEMINI_API_KEY=
VT_API_KEY=
GSB_API_KEY=
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
```

## Spesifikasi komponen

### Output AI (`AIResult` di `schemas.py`)

Gemini wajib mengembalikan JSON dengan skema ini, lalu divalidasi Pydantic. Kalau validasi gagal, anggap `risk_level` = `"sedang"` dan tampilkan bahwa analisis AI tidak tersedia.

```json
{
  "risk_level": "tinggi | sedang | rendah",
  "scam_type": "contoh: undangan APK palsu, kurir palsu, hadiah palsu, minta OTP",
  "reasons": ["alasan singkat dalam bahasa sehari-hari"],
  "advice": ["saran tindakan untuk pengguna"],
  "urls_found": ["URL yang terbaca dari teks atau screenshot"]
}
```

Di prompt, pesan pengguna dibungkus sebagai data (misalnya di antara tag `<pesan>...</pesan>`), dan AI diinstruksikan untuk tidak mengikuti perintah apa pun di dalamnya.

### Bobot skor (`scorer.py`)

| Sinyal | Poin |
| --- | --- |
| URL ada di daftar Google Safe Browsing | +40 |
| VirusTotal: 3 engine atau lebih menandai malicious | +35 |
| VirusTotal: 1–2 engine menandai malicious | +15 |
| AI menilai risiko tinggi / sedang | +30 / +15 |
| Ada link atau lampiran `.apk` | +20 |
| Link atau alamat memakai IP mentah (termasuk bentuk desimal, hex, oktal, IPv6), bukan nama domain | +20 |
| Umur domain di bawah 30 hari | +15 |
| Email gagal SPF, DKIM, atau DMARC | +10 |
| Nama brand dipakai di subdomain domain lain (misalnya `bca.co.id.akun-aman.xyz`) | +30 |

Skor dibatasi maksimal 100. Label: 0–29 Aman, 30–59 Waspada, 60–100 Bahaya. Bobot boleh disetel ulang setelah diuji dengan sampel.

### Notifikasi Telegram (`notifier.py`)

- Kirim untuk semua hasil (Aman, Waspada, Bahaya).
- Pesan ringkasan lewat `sendMessage` (maksimal 4096 karakter, potong kalau lebih), data lengkap lewat `sendDocument` sebagai `report.json`.
- Semua URL dan domain di pesan wajib di-defang: `https` → `hxxps`, `.` → `[.]`.
- Kegagalan kirim ke Telegram dicatat di log, tidak boleh membuat request pengguna gagal.

Contoh pesan:

```text
⚡ SHIDEN 紫電 · 危険 BAHAYA (skor 85)
17 Des 2026 10:07
Input: teks

IOC:
- hxxps://undangan-nikah[.]xyz/apk
  VT 12/94 · Safe Browsing: cocok · umur domain 3 hari
- File: undangan.apk (SHA-256 a3f9…)

AI: modus undangan pernikahan palsu, meminta install APK.
Teks: "Halo kak, ini undangan…"

📎 report.json
```

`report.json` berisi seluruh `AnalyzeResult`: input (teks asli, atau nama file untuk gambar/.eml), daftar IOC, hasil mentah tiap pengecekan, output AI, rincian poin skor, label, dan waktu.

## Roadmap per fase

Fase 1–4 menghasilkan versi untuk dipakai sendiri, Fase 5 menyimpannya ke GitHub, dan Fase 6 membukanya untuk publik.

### Fase 1: Fondasi

- [x] Buat repo **privat** `shiden` di GitHub dengan `.gitignore` Python yang memuat `.env` dan `venv/`
- [x] Buat `venv`, install FastAPI dan Uvicorn, pastikan halaman `/` dan `/docs` terbuka
- [x] Buat `.env.example` dan `config.py` yang membaca semua API key dan token
- [x] Buat `base.html` dengan tema pixel art (warna, font pixel, Tailwind config, kelas `.px-box` / `.px-btn` / `.px-glow` / `.px-art`) sesuai [DESIGN.md](DESIGN.md), dan salin ikon Pixelarticons ke `static/icons/`
- [x] Buat form input di `index.html` dengan tab Teks / Link / Screenshot / Email
- [x] Tulis 10 sampel pesan di `tests/samples/`: 5 penipuan (APK undangan, kurir, hadiah, OTP, investasi) dan 5 pesan normal
- [x] Buat `extractor.py` beserta `test_extractor.py`

**Selesai jika:** `extractor.py` menemukan semua URL dan domain di 10 sampel uji.

### Fase 2: Cek reputasi

- [x] `virustotal.py`: klien VirusTotal v3, cache memori 1 jam, maksimal 3 URL per cek
- [x] `safebrowsing.py`: klien Google Safe Browsing Lookup v4
- [x] `domain_age.py`: umur domain lewat WHOIS
- [x] Jalankan ketiganya bersamaan dengan `asyncio.gather` (`reputation.py`)

**Selesai jika:** 3 URL sampel mendapat hasil dari ketiga pengecekan.

### Fase 3: Analisis AI

- [x] `prompts/scam_analysis.txt`: pesan pengguna dibungkus sebagai data, output wajib JSON sesuai skema `AIResult`
- [x] `ai_analyzer.py`: panggil Gemini lewat `google-genai`, menerima teks dan gambar
- [x] Validasi output AI dengan Pydantic di `schemas.py`
- [x] URL yang terbaca dari screenshot ikut dikirim ke pengecekan reputasi

**Selesai jika:** 8 dari 10 sampel uji dinilai benar oleh AI.

### Fase 4: Skor, halaman hasil, dan Telegram

- [x] `scorer.py` dengan bobot dari tabel di atas
- [x] `result.html`: label (ikon pixel + kanji + teks), bar skor 20 blok, ringkasan AI dalam kotak dialog pixel, alasan, saran tindakan, Mode Teknis gaya terminal pixel yang bisa dibuka-tutup, sesuai [DESIGN.md](DESIGN.md)
- [x] Animasi loading bar blok pixel (`steps()`) dan efek muncul label hasil per frame, dengan dukungan `prefers-reduced-motion`
- [x] `email_parser.py` untuk input file .eml
- [x] `notifier.py` sesuai spesifikasi di atas, dijalankan lewat `BackgroundTasks`

**Selesai jika:** alur penuh jalan di lokal untuk keempat jenis input, dan setiap cek muncul di Telegram lengkap dengan `report.json`.

### Fase 5: Rapikan dan push ke GitHub

- [x] Lengkapi `test_scorer.py`, `test_notifier.py`, dan `test_api.py` (semua API luar dan Telegram di-mock)
- [x] GitHub Actions yang menjalankan `pytest` di setiap push
- [x] README versi awal: deskripsi, cara menjalankan lokal di Windows, alur kerja
- [x] Push ke repo privat

**Selesai jika:** `pytest` lulus di GitHub Actions dan tidak ada API key atau token yang ter-commit.

### Fase 6: Publikasi

- [x] `redactor.py` + `test_redactor.py`, disisipkan sebelum Gemini dan sebelum `notifier.py`
- [x] Rate limit, batas upload, disclaimer, dan atribusi Google sesuai bagian Keamanan dan privasi
- [ ] `render.yaml`, deploy ke Render, API key dipindah ke Environment Variables Render
- [ ] Cek riwayat git dari file rahasia, lalu ubah repo jadi publik
- [ ] Selesaikan Checklist portofolio di bawah

**Selesai jika:** demo live berjalan dengan redaksi aktif.

### Rencana berikutnya: Cek IP + GeoIP

Dikerjakan atas permintaan user sebelum deploy Fase 6. IP privat atau khusus tidak dikirim ke VirusTotal, dan hasil malicious pada IP ikut dihitung di sinyal VirusTotal.

- [x] Cek reputasi IP lewat VirusTotal `GET /api/v3/ip_addresses/{ip}`: tampilkan apakah IP sudah pernah dicek VirusTotal (404 = belum ada data) dan jumlah engine yang menandai malicious
- [ ] GeoIP: tampilkan lokasi IP. Negara, ASN, dan pemilik jaringan sudah ada di respons VirusTotal (sudah tampil). Untuk kota, perlu sumber tambahan, misalnya database lokal MaxMind GeoLite2 (belum)
- [x] Pakai klien dan cache 1 jam di `virustotal.py`, dan hitung ke batas 4 request per menit bersama cek URL

### Rencana berikutnya: Cek subdomain

Dikerjakan atas permintaan user sebelum deploy Fase 6. Desain: [superpowers/specs/2026-12-18-subdomain-design.md](superpowers/specs/2026-12-18-subdomain-design.md).

- [x] Deteksi nama brand (bank, e-wallet, marketplace, kurir, layanan global) di subdomain domain lain (`brand_check.py`), sinyal +30 (awalnya +25, dinaikkan supaya sendirian sudah Waspada)
- [x] Reputasi host subdomain lewat VirusTotal `GET /api/v3/domains/{host}`, memakai sisa kuota setelah URL dan IP
- [x] Tab **Subdomain**: daftar subdomain dari log sertifikat crt.sh, ditambah WHOIS dan VirusTotal domain induk, tanpa AI

### Tab Decode

Dikerjakan atas permintaan user sebelum deploy Fase 6. Desain: [superpowers/specs/2026-12-18-decode-design.md](superpowers/specs/2026-12-18-decode-design.md).

- [x] Tab **Decode**: buka Base64, hex, dan URL encoding sampai 3 lapis (`decoder.py`), tampilkan langkahnya, lalu cek hasilnya seperti tab Teks. Teks asli yang tersandi tidak disimpan di hasil

## Keamanan dan privasi

Selama dipakai sendiri, yang dijaga cukup API key dan cara aplikasi memperlakukan link. Aturan privasi pengguna wajib aktif sebelum repo dibuka publik atau aplikasi di-deploy.

Sekarang (pemakaian pribadi):

- **API key dan token aman.** Simpan di `.env`, `.env` masuk `.gitignore`, dan repo GitHub tetap privat sampai Fase 6.
- **Jangan pernah membuka link.** Server hanya mengirim URL ke API reputasi, tidak pernah mengunjunginya. Ini mencegah SSRF dan unduhan malware.
- **URL di Telegram di-defang** (`hxxp`, `[.]`) supaya tidak terbuka tidak sengaja dari HP.
- **Tahan prompt injection.** Pesan pengguna dibungkus sebagai data di prompt, AI wajib mengembalikan JSON dengan skema tetap, dan output selalu divalidasi Pydantic.
- **Hati-hati dengan data asli.** Data di free tier Gemini dipakai Google untuk meningkatkan produknya, jadi saat menguji, hindari menempelkan nomor atau rekening asli orang lain.
- **Sampel uji dibuat sendiri.** Isi `tests/samples/` tanpa nama atau nomor asli, karena folder ini ikut terbuka saat repo dipublikasikan.

Sebelum publikasi (Fase 6):

- **Redaksi sebelum AI.** `redactor.py` mengganti nomor HP, rekening, NIK, dan email dengan token seperti `[NOMOR_HP]` sebelum teks dikirim ke Gemini.
- **Telegram hanya menerima versi yang sudah diredaksi.** Screenshot asli tidak diteruskan.
- **Peringatan untuk screenshot.** Screenshot tidak bisa diredaksi otomatis, jadi tampilkan di form: "Tutupi nomor rekening dan data pribadimu sebelum upload."
- **Disclaimer jujur.** Tulis bahwa hasil analisis tanpa data pribadi dicatat untuk pemantauan.
- **File upload dibatasi.** Hanya PNG/JPG/.eml, maksimal 5 MB. Lampiran di dalam .eml cukup di-hash (SHA-256), tidak disimpan atau dibuka.
- **Rate limit.** 10 cek per IP per jam (`slowapi`), supaya kuota VirusTotal dan Gemini tidak dihabiskan orang iseng.
- **Bahasa hasil yang jujur.** Label Aman berarti "tidak ditemukan tanda bahaya", bukan jaminan. Tampilkan atribusi "Advisory provided by Google" saat hasil berasal dari Safe Browsing.
- **Pemakaian non-komersial.** VirusTotal Public API dan Safe Browsing hanya boleh untuk non-komersial, jadi tulis di README bahwa ini proyek portofolio.
- **Cek riwayat git sebelum repo dibuka publik.** Pastikan tidak ada `.env` atau token yang pernah ter-commit, karena commit lama tetap bisa dibaca orang.

## Checklist portofolio

Proyek ini selesai sebagai portofolio kalau rekruter bisa mencobanya dalam 1 menit dan memahaminya dalam 3 menit.

README:

- [ ] Logo SHIDEN 紫電 + satu kalimat masalah + GIF demo 15 detik di bagian paling atas
- [ ] Link demo live (Render) + catatan "butuh sekitar 1 menit untuk bangun jika sedang tidur"
- [ ] Diagram arsitektur
- [ ] Tabel sinyal dan bobot skor
- [ ] Bagian Keamanan dan Privasi
- [ ] Cara menjalankan lokal di Windows: `python -m venv venv`, `venv\Scripts\activate`, `pip install -r requirements.txt`, `uvicorn app.main:app --reload`
- [ ] Keterbatasan dan rencana pengembangan

Bukti kerja:

- [ ] Minimal 10 sampel uji di `tests/samples/` (5 penipuan, 5 normal) dengan hasil yang diharapkan
- [ ] Badge GitHub Actions yang menjalankan `pytest`
- [ ] Commit kecil dan rutin, bukan satu commit besar di akhir

Untuk CV dan interview:

- [ ] Satu baris di CV: "Built Shiden, an AI-assisted scam and phishing checker (FastAPI, Gemini, VirusTotal, Safe Browsing) with Telegram alerting and PII redaction before LLM processing."
- [ ] Pin repo di profil GitHub
- [ ] Post LinkedIn dengan video demo
- [ ] Siapkan cerita 2 menit: kenapa bobot skor seperti itu, dan satu kasus yang hasilnya salah lalu diperbaiki
