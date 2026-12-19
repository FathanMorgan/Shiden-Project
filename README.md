<h1 align="center">
  <img src="docs/picture/banner.png" alt="SHIDEN 紫電" width="480">
</h1>

<p align="center">
  <a href="https://github.com/FathanMorgan/Shiden-Project/actions/workflows/tests.yml"><img src="https://github.com/FathanMorgan/Shiden-Project/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
</p>

Shiden adalah web untuk mengecek pesan, link, atau email yang mencurigakan. Tempel isinya, lalu Shiden memberi label **Aman / Waspada / Bahaya** dengan penjelasan dalam bahasa sehari-hari dan saran apa yang sebaiknya dilakukan.

## Untuk apa

Penipuan lewat chat dan email biasanya datang dalam bentuk yang mirip: "paket tertahan, cek resi di link ini", "akun bank diblokir, verifikasi sekarang", atau file `.apk` yang disebut undangan nikah. Shiden membantu menjawab satu pertanyaan sebelum link diklik: **ini aman atau tidak?**

Caranya, Shiden mengambil semua link, domain, dan IP dari input, mengecek reputasinya ke beberapa sumber, meminta AI membaca pola penipuannya, lalu menggabungkan semuanya jadi satu skor. Pengguna awam cukup melihat label dan sarannya. Pengguna teknis bisa membuka **Mode Teknis** untuk melihat IOC dan hasil mentah tiap pengecekan.

## Fitur

Tujuh tab input di halaman utama:

| Tab | Isi | Yang dicek |
| --- | --- | --- |
| **Teks** | Pesan chat atau SMS | Link, domain, dan IP di dalam pesan, plus analisis AI atas isi pesannya |
| **Link** | Satu URL | Reputasi URL, umur domain, dan pemakaian nama brand di subdomain |
| **IP** | Alamat IP | Reputasi IP di VirusTotal, plus negara, ASN, dan pemilik jaringan |
| **Subdomain** | Nama domain | Daftar subdomain dari log sertifikat publik (crt.sh), plus subdomain yang memakai nama brand |
| **Decode** | Teks tersandi | Membuka Base64, hex, dan URL encoding sampai 3 lapis, lalu hasilnya dicek seperti tab Teks |
| **Screenshot** | Gambar chat (PNG/JPG) | AI membaca isi gambar dan URL di dalamnya |
| **Email** | File `.eml` | Header SPF/DKIM/DMARC, link di badan email, dan hash lampiran |

Fitur lain:

- **Ekstraksi IOC**: URL, domain, IP (termasuk bentuk desimal, hex, oktal, dan IPv6), serta hash SHA-256 lampiran email.
- **Cek reputasi**: VirusTotal (URL, IP, dan domain), Google Safe Browsing, dan umur domain lewat WHOIS. Semua dijalankan bersamaan.
- **Deteksi brand palsu**: nama brand terkenal yang dipakai di subdomain milik domain lain, misalnya `bca.login-aman.xyz`.
- **Analisis AI**: Gemini menilai pola penipuan, lalu menulis alasan dan saran tindakan.
- **Skor 0–100** dari gabungan semua sinyal (lihat [Bobot skor](#bobot-skor)).
- **Dua bahasa**: Indonesia dan English, dipilih di layar pembuka.
- **Notifikasi Telegram** (opsional): setiap hasil cek dikirim ke Telegram pemilik server sebagai ringkasan plus file `report.json`. Data pribadi sudah disamarkan dan semua URL di-defang (`hxxps`, `[.]`).

Server **tidak pernah** membuka atau mengunduh link dari input. Link hanya dikirim ke VirusTotal dan Google Safe Browsing, dan domain hanya dikirim ke crt.sh.

## Tampilan

| Layar pembuka | Form cek |
| --- | --- |
| ![Layar pembuka](docs/picture/Dashboard.png) | ![Form cek, tab Decode](docs/picture/Main%20Menu.png) |
| **Halaman hasil** | **Notifikasi Telegram** |
| ![Halaman hasil berlabel Waspada](docs/picture/Result.png) | ![Notifikasi hasil cek di Telegram](docs/picture/Result%20Telegram.png) |

## Cara kerja

1. Pengguna mengirim input lewat form di halaman utama.
2. Server mengambil URL, domain, dan IP dari input. Untuk `.eml`, header SPF/DKIM/DMARC dan lampiran ikut dibaca.
3. Nomor HP, rekening, NIK, dan email disamarkan. Analisis AI (atas teks yang sudah disamarkan) dan cek reputasi jalan bersamaan.
4. Semua sinyal dijumlahkan jadi skor dan label.
5. Halaman hasil langsung tampil. Notifikasi Telegram dikirim di latar belakang, jadi pengguna tidak ikut menunggu.

### Bobot skor

| Sinyal | Poin |
| --- | --- |
| URL ada di daftar Google Safe Browsing | +40 |
| VirusTotal: 3 engine atau lebih menandai malicious | +35 |
| VirusTotal: 1–2 engine menandai malicious | +15 |
| AI menilai risiko tinggi / sedang | +30 / +15 |
| Nama brand dipakai di subdomain domain lain | +30 |
| Ada link atau lampiran `.apk` | +20 |
| Link memakai IP mentah, bukan nama domain | +20 |
| Umur domain di bawah 30 hari | +15 |
| Email gagal SPF, DKIM, atau DMARC | +10 |

Skor maksimal 100. Label: 0–29 Aman, 30–59 Waspada, 60–100 Bahaya.

## Tech stack

Python 3.12, FastAPI, Jinja2, Tailwind (CDN), `google-genai`, `httpx`, `slowapi`, `python-whois`, `tldextract`, dan `pytest`.

## Instalasi

Butuh [Python 3.12](https://www.python.org/downloads/) dan Git. Perintah di bawah untuk PowerShell di Windows.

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

   Di macOS atau Linux, ganti baris kedua dengan `source venv/bin/activate`.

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

   Semua key boleh dikosongkan. Pengecekan yang key-nya kosong dilewati, dan aplikasi tetap jalan. Tanpa `GEMINI_API_KEY`, AI dianggap risiko sedang. Tanpa token Telegram, notifikasi tidak dikirim. Model Gemini bisa diganti lewat `GEMINI_MODEL` (default `gemini-3.5-flash-lite`).

   File `.env` berisi kunci rahasia. Jangan dibagikan dan jangan di-commit (sudah masuk `.gitignore`).

## Cara memakai

Setiap membuka terminal baru, masuk ke folder proyek dan aktifkan `venv` dulu:

```powershell
cd Shiden-Project
venv\Scripts\activate
```

### Menjalankan web

```powershell
uvicorn app.main:app --reload
```

Tunggu sampai muncul `Uvicorn running on http://127.0.0.1:8000`, lalu buka **http://127.0.0.1:8000** di browser. Pilih bahasa, pilih tab, isi, lalu klik **Periksa**.

Biarkan terminal tetap terbuka selama web dipakai. Tekan `Ctrl+C` untuk mematikan server.

VirusTotal versi gratis hanya mengizinkan 4 request per menit, dan satu cek Shiden memakai paling banyak 4 request. Beri jeda sekitar 1 menit di antara cek yang berisi banyak link atau IP.

### Bahan uji

Folder [Shiden_Testfile](Shiden_Testfile/PANDUAN.md) berisi contoh pesan, link, IP, subdomain, teks tersandi, screenshot, dan email untuk dicoba, lengkap dengan kunci jawabannya di `PANDUAN.md`. Semuanya karangan. Jangan buka link di dalamnya di browser, cukup tempel ke Shiden.

### Uji dari terminal

Tanpa membuka web, cek reputasi dan analisis AI bisa dicoba sendiri:

```powershell
python -m app.services.reputation "Halo kak, cek paketnya di https://contoh-link.xyz/resi"
python -m app.services.ai_analyzer "Halo kak, cek paketnya di https://contoh-link.xyz/resi"
python -m app.services.ai_analyzer --image Shiden_Testfile\3_screenshot\01_penipuan_kurir.png
```

### Menjalankan test

```powershell
pytest
```

Semua API luar (Gemini, VirusTotal, Safe Browsing, WHOIS, crt.sh, Telegram) di-mock, jadi test tidak butuh API key atau internet. Test yang sama dijalankan GitHub Actions ([`.github/workflows/tests.yml`](.github/workflows/tests.yml)) di setiap push.

### Deploy ke Render

File [`render.yaml`](render.yaml) sudah disiapkan. Di dashboard Render, pilih **New > Blueprint**, pilih repo ini, lalu isi API key di **Environment Variables**.

## Keamanan

- API key dan token hanya ada di `.env` dan dibaca sebagai `SecretStr`, jadi tidak ikut tercetak di log.
- Pesan pengguna dibungkus sebagai data di prompt Gemini. Output AI wajib JSON dan divalidasi Pydantic.
- **Redaksi data pribadi**: nomor HP, rekening, NIK, dan nama akun email diganti token (`[NOMOR_HP]`, `[REKENING]`, `[NIK]`, `[EMAIL]@domain`) sebelum teks dikirim ke Gemini dan sebelum hasil dikirim ke Telegram. URL dan domain dibiarkan karena itu IOC.
- Screenshot tidak bisa disamarkan otomatis. Form meminta pengguna menutupi data pribadi sebelum upload, dan gambar asli tidak diteruskan ke Telegram (hanya nama file).
- Di tab Decode, teks tersandi aslinya tidak disimpan di hasil karena tidak bisa disamarkan.
- Jenis screenshot dicek dari isi file, bukan dari nama atau Content-Type.
- **Rate limit** 10 cek per IP per jam. Di Render, IP dibaca dari header `True-Client-IP`, bukan `X-Forwarded-For` yang bisa dipalsukan.
- **Upload** hanya PNG/JPG/.eml, maksimal 5 MB. Lampiran di dalam .eml hanya di-hash, tidak disimpan atau dibuka.
- Gagal kirim ke Telegram hanya dicatat di log, tidak membuat cek pengguna gagal.
- Data di free tier Gemini dapat dipakai Google. Saat menguji, jangan tempel nomor HP atau rekening asli orang lain.

## Catatan

Proyek portofolio non-komersial: VirusTotal Public API dan Google Safe Browsing hanya boleh dipakai untuk non-komersial. Label **Aman** berarti tidak ditemukan tanda bahaya, bukan jaminan pesan itu aman. Advisory provided by Google.
