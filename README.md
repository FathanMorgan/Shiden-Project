# SHIDEN 紫電

[![tests](https://github.com/FathanMorgan/Shiden-Project/actions/workflows/tests.yml/badge.svg)](https://github.com/FathanMorgan/Shiden-Project/actions/workflows/tests.yml)

Tempel pesan, link, screenshot chat, atau email yang mencurigakan, lalu dapatkan label **Aman / Waspada / Bahaya** dengan penjelasan bahasa sehari-hari.

> **Status: Fase 6 (publikasi) sedang berjalan.** Redaksi data pribadi, rate limit, dan batas upload sudah aktif. Deploy ke Render menyusul. Rencana lengkap ada di [docs/ROADMAP.md](docs/ROADMAP.md).

## Fitur

- **Empat jenis input**: teks pesan, link, screenshot chat (PNG/JPG), dan file email `.eml`.
- **Ekstraksi IOC**: URL, domain, IP (termasuk bentuk desimal, hex, oktal, IPv6), dan hash lampiran email.
- **Cek reputasi**: VirusTotal, Google Safe Browsing, dan umur domain lewat WHOIS, dijalankan bersamaan.
- **Cek IP + GeoIP**: reputasi IP di VirusTotal, plus negara, ASN, dan pemilik jaringan. IP privat tidak dikirim ke VirusTotal.
- **Analisis AI**: Gemini menilai pola penipuan, menulis alasan dan saran tindakan, serta membaca URL dari screenshot.
- **Skor 0–100** dari gabungan semua sinyal, dipetakan ke label Aman / Waspada / Bahaya.
- **Halaman hasil** bergaya pixel art: label, bar skor, ringkasan AI, alasan, saran, dan **Mode Teknis** berisi IOC, hasil mentah tiap pengecekan, dan rincian poin skor.
- **Dua bahasa**: Indonesia dan English, dipilih di layar pembuka.
- **Notifikasi Telegram**: setiap hasil cek dikirim sebagai ringkasan plus file `report.json`. Semua URL di-defang (`hxxps`, `[.]`).

## Alur kerja

1. Pengguna mengirim input lewat form di halaman utama.
2. Server mengambil URL, domain, dan IP dari input. Untuk `.eml`, header SPF/DKIM/DMARC dan lampiran ikut dibaca.
3. `redactor.py` menyamarkan nomor HP, rekening, NIK, dan email. Analisis Gemini (teks yang sudah diredaksi) dan cek reputasi jalan bersamaan. Untuk screenshot, Gemini jalan dulu karena URL baru diketahui setelah gambar dibaca.
4. `scorer.py` menjumlahkan poin dari tiap sinyal.
5. Halaman hasil langsung tampil. Notifikasi Telegram (versi yang sudah diredaksi) dikirim di latar belakang, jadi pengguna tidak ikut menunggu.

Server **tidak pernah** membuka atau mengunduh link dari input. Link hanya dikirim ke VirusTotal dan Google Safe Browsing.

### Bobot skor

| Sinyal | Poin |
| --- | --- |
| URL ada di daftar Google Safe Browsing | +40 |
| VirusTotal: 3 engine atau lebih menandai malicious | +35 |
| VirusTotal: 1–2 engine menandai malicious | +15 |
| AI menilai risiko tinggi / sedang | +30 / +15 |
| Ada link atau lampiran `.apk` | +20 |
| Link memakai IP mentah, bukan nama domain | +20 |
| Umur domain di bawah 30 hari | +15 |
| Email gagal SPF, DKIM, atau DMARC | +10 |

Skor maksimal 100. Label: 0–29 Aman, 30–59 Waspada, 60–100 Bahaya.

## Tech stack

Python 3.12, FastAPI, Jinja2, Tailwind (CDN), `google-genai`, `httpx`, `python-whois`, `tldextract`, dan `pytest`.

## Persiapan (sekali saja)

Butuh Windows, [Python 3.12](https://www.python.org/downloads/), dan Git. Semua perintah di bawah dijalankan di PowerShell.

1. Ambil kode dan masuk ke foldernya:

   ```powershell
   git clone https://github.com/FathanMorgan/Shiden-Project.git
   cd Shiden-Project
   ```

2. Buat lingkungan Python dan install paketnya:

   ```powershell
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Buat file `.env` dari contohnya, lalu buka di Notepad:

   ```powershell
   copy .env.example .env
   notepad .env
   ```

4. Isi API key tepat setelah tanda `=`, tanpa spasi dan tanpa tanda kutip, lalu simpan:

   | Nama | Dapat dari |
   | --- | --- |
   | `GEMINI_API_KEY` | [Google AI Studio](https://aistudio.google.com/apikey): klik **Create API key** |
   | `VT_API_KEY` | [virustotal.com](https://www.virustotal.com): daftar, lalu klik nama akun > **API key** |
   | `GSB_API_KEY` | [Google Cloud Console](https://console.cloud.google.com): aktifkan **Safe Browsing API**, lalu **Credentials > Create credentials > API key** |
   | `TELEGRAM_BOT_TOKEN` | Chat [@BotFather](https://t.me/BotFather) di Telegram, kirim `/newbot`, lalu salin token yang diberikan |
   | `TELEGRAM_CHAT_ID` | Kirim pesan apa saja ke bot kamu, lalu buka `https://api.telegram.org/bot<TOKEN>/getUpdates` dan salin angka di `"chat":{"id":...}` |

   Semua key boleh dikosongkan. Pengecekan yang key-nya kosong dilewati, dan aplikasi tetap jalan. Tanpa `GEMINI_API_KEY`, AI dianggap risiko sedang. Tanpa token Telegram, notifikasi tidak dikirim.

   File `.env` berisi kunci rahasia. Jangan dibagikan dan jangan di-commit (sudah masuk `.gitignore`).

## Cara memakai

Setiap membuka PowerShell baru, masuk ke folder proyek dan aktifkan `venv` dulu:

```powershell
cd Shiden-Project
venv\Scripts\activate
```

### Menjalankan web

```powershell
uvicorn app.main:app --reload
```

Tunggu sampai muncul `Uvicorn running on http://127.0.0.1:8000`, lalu buka **http://127.0.0.1:8000** di browser. Pilih bahasa, pilih tab **Teks / Link / IP / Screenshot / Email**, isi, lalu klik **Periksa**.

Biarkan jendela PowerShell tetap terbuka selama web dipakai. Tekan `Ctrl+C` untuk mematikan server.

VirusTotal gratis hanya mengizinkan 4 request per menit, dan satu cek memeriksa paling banyak 3 URL. Beri jeda sekitar 1 menit di antara cek yang berisi banyak link.

### Bahan uji

Folder [Shiden_Testfile](Shiden_Testfile/PANDUAN.md) berisi contoh pesan, link, screenshot, dan email untuk dicoba. Semuanya karangan. Jangan buka link di dalamnya di browser, cukup tempel ke Shiden.

### Uji dari terminal

Tanpa membuka web, setiap bagian bisa dicoba sendiri:

```powershell
python -m app.services.reputation "Halo kak, cek paketnya di https://contoh-link.xyz/resi"
python -m app.services.ai_analyzer "Halo kak, cek paketnya di https://contoh-link.xyz/resi"
python -m app.services.ai_analyzer --image Shiden_Testfile\3_screenshot\01_penipuan_kurir.png
```

### Menjalankan test

```powershell
pytest
```

Semua API luar (Gemini, VirusTotal, Safe Browsing, WHOIS, Telegram) di-mock, jadi test tidak butuh API key atau internet. Test yang sama dijalankan GitHub Actions ([`.github/workflows/tests.yml`](.github/workflows/tests.yml)) di setiap push.

## Keamanan

- API key dan token hanya ada di `.env` dan dibaca sebagai `SecretStr`, jadi tidak ikut tercetak di log.
- Pesan pengguna dibungkus sebagai data di prompt Gemini. Output AI wajib JSON dan divalidasi Pydantic.
- Jenis screenshot dicek dari isi file, bukan dari nama atau Content-Type.
- Gagal kirim ke Telegram hanya dicatat di log, tidak membuat cek pengguna gagal.
- **Redaksi data pribadi**: nomor HP, rekening, NIK, dan nama akun email diganti token (`[NOMOR_HP]`, `[REKENING]`, `[NIK]`, `[EMAIL]@domain`) sebelum teks dikirim ke Gemini dan sebelum hasil dikirim ke Telegram. URL dan domain dibiarkan karena itu IOC.
- Screenshot tidak bisa diredaksi otomatis. Form meminta pengguna menutupi data pribadi sebelum upload, dan gambar asli tidak diteruskan ke Telegram (hanya nama file).
- **Rate limit** 10 cek per IP per jam (`slowapi`). Di Render, IP dibaca dari header `True-Client-IP`, bukan `X-Forwarded-For` yang bisa dipalsukan.
- **Upload** hanya PNG/JPG/.eml, maksimal 5 MB. Lampiran di dalam .eml hanya di-hash (SHA-256), tidak disimpan atau dibuka.
- Data di free tier Gemini dapat dipakai Google. Saat menguji, jangan tempel nomor HP atau rekening asli orang lain.

## Catatan

Proyek portofolio non-komersial: VirusTotal Public API dan Google Safe Browsing hanya boleh dipakai untuk non-komersial. Hasil cek dicatat ke Telegram untuk pemantauan setelah data pribadi disamarkan. Label **Aman** berarti tidak ditemukan tanda bahaya, bukan jaminan pesan itu aman. Advisory provided by Google.
