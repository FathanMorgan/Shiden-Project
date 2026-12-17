# SHIDEN 紫電

Tempel pesan, link, screenshot chat, atau email yang mencurigakan, lalu dapatkan label **Aman / Waspada / Bahaya** dengan penjelasan bahasa sehari-hari.

> **Status: dalam pengerjaan (Fase 2 dari 6).** README ini versi sementara. Rencana lengkap ada di [docs/ROADMAP.md](docs/ROADMAP.md).

## Yang sudah bisa dipakai

| Bagian | Status |
| --- | --- |
| Halaman web dengan form input (tab Teks / Link / Screenshot / Email) | Bisa dibuka, tombol **Periksa** belum berfungsi |
| Ambil URL, domain, dan IP dari teks | Jalan |
| Cek reputasi: VirusTotal, Google Safe Browsing, umur domain (WHOIS) | Jalan, lewat terminal |
| Analisis AI, skor, halaman hasil, notifikasi Telegram | Belum (Fase 3–4) |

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
   | `VT_API_KEY` | [virustotal.com](https://www.virustotal.com): daftar, lalu klik nama akun > **API key** |
   | `GSB_API_KEY` | [Google Cloud Console](https://console.cloud.google.com): aktifkan **Safe Browsing API**, lalu **Credentials > Create credentials > API key** |
   | `GEMINI_API_KEY`, `TELEGRAM_*` | Boleh dikosongkan dulu, baru dipakai di Fase 3–4 |

   File `.env` berisi kunci rahasia. Jangan dibagikan dan jangan di-commit (sudah masuk `.gitignore`).

## Cara memakai

Setiap membuka PowerShell baru, masuk ke folder proyek dan aktifkan `venv` dulu:

```powershell
cd Shiden-Project
venv\Scripts\activate
```

### Membuka halaman web

```powershell
uvicorn app.main:app --reload
```

Tunggu sampai muncul `Uvicorn running on http://127.0.0.1:8000`, lalu buka **http://127.0.0.1:8000** di browser. Dokumentasi API ada di http://127.0.0.1:8000/docs.

Biarkan jendela PowerShell tetap terbuka selama web dipakai. Tekan `Ctrl+C` untuk mematikan server.

### Mengecek reputasi link

Tempel pesan atau link di antara tanda kutip:

```powershell
python -m app.services.reputation "Halo kak, cek paketnya di https://contoh-link.xyz/resi"
```

Hasilnya berupa JSON dengan tiga bagian:

- `virustotal`: berapa engine yang menandai URL sebagai berbahaya (`malicious`) dari total engine. `found: false` berarti URL belum pernah dicek di VirusTotal.
- `safebrowsing`: URL yang ada di daftar situs berbahaya Google, beserta jenis ancamannya. Kosong berarti tidak ada yang cocok. Advisory provided by Google.
- `domain_age`: tanggal domain didaftarkan dan umurnya dalam hari. Domain yang sangat baru patut dicurigai.

Satu kali cek memeriksa paling banyak 3 URL. VirusTotal gratis hanya mengizinkan 4 request per menit, jadi beri jeda sekitar 1 menit di antara cek. Kalau muncul `VirusTotal status 429`, tunggu sebentar lalu coba lagi.

Server tidak pernah membuka link yang dicek. Link hanya dikirim ke VirusTotal dan Google Safe Browsing.

### Menjalankan test

```powershell
pytest
```

Semua API luar di-mock, jadi test tidak butuh API key atau internet.

## Catatan

Proyek portofolio non-komersial. Label **Aman** berarti tidak ditemukan tanda bahaya, bukan jaminan pesan itu aman.
