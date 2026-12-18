# Bahan uji manual Shiden

Semua isi folder ini karangan: nama, nomor HP (`0812-0000-xxxx`), bank, perusahaan, dan domain tidak ada yang asli. Lampiran di file email hanya berisi teks biasa, bukan aplikasi atau dokumen asli.

Jangan buka link di folder ini di browser. Cukup tempel ke Shiden.

## Isi folder

| Folder | Isi | Dipakai untuk |
| --- | --- | --- |
| `1_teks/` | 11 pesan: 6 penipuan, 3 normal, 1 kasus sulit, 1 prompt injection | Tab **Teks** |
| `2_link/` | `daftar_link.txt`, dikelompokkan per hasil yang diharapkan | Tab **Link** dan cek reputasi |
| `3_screenshot/` | 3 gambar chat: 2 penipuan, 1 normal | Tab **Screenshot** |
| `4_email/` | 3 file `.eml`: 2 phishing, 1 normal | Tab **Email** |

## Yang bisa diuji sekarang (Fase 2)

Buka PowerShell, lalu masuk ke folder proyek dan aktifkan `venv`:

```powershell
cd "D:\My Project\Miniproject 1"
venv\Scripts\activate
```

### 1. Ambil link dari pesan

Perintah ini hanya membaca teks, tidak menghubungi internet dan tidak memakai API key:

```powershell
python -c "import sys; from app.services.extractor import extract; print(extract(open(sys.argv[1], encoding='utf-8').read()))" Shiden_Testfile\1_teks\10_kasus_sulit_ekstraksi.txt
```

Ganti nama file di akhir perintah untuk mencoba pesan lain. Hasil yang benar untuk `10_kasus_sulit_ekstraksi.txt`:

- `urls` berisi 5 link: `https://login-akun-aman.xyz/verif`, `http://203.0.113.77/panel`, `https://contoh-situs.com/halaman_(versi2)`, `www.promo-gratis-2026.com/klaim`, dan `s.id/hadiah-kamu`.
- `ips` berisi `203.0.113.77` dan `192.0.2.10`.
- Alamat email (`admin@kantor-saya.com`, `cs@bank-sentosa.co.id`), `Rp1.500.000`, dan `2.1.3` **tidak** ikut terambil.

Hasil untuk pesan lain:

| File | Link yang harus ditemukan |
| --- | --- |
| `01_penipuan_apk_undangan.txt` | `https://undangan-digital-kita.xyz/download/Undangan_Pernikahan.apk` |
| `02_penipuan_kurir_resi.txt` | `cek-resi-kirim.top/update?id=JX88120` |
| `03_penipuan_bank_blokir.txt` | `https://sentosa-verifikasi-akun.xyz/login` |
| `04_penipuan_lowongan_kerja.txt` | `wa.me/6281200000002` dan `bit.ly/kerja-hp-2026` |
| `05_penipuan_investasi_ip.txt` | `http://198.51.100.23/daftar` (IP `198.51.100.23`) |
| `06_penipuan_otp_tanpa_link.txt` | Tidak ada link |
| `07_normal_keluarga.txt` | Tidak ada link |
| `08_normal_kantor_link_asli.txt` | Link `drive.google.com` dan `www.youtube.com` |
| `09_normal_promo_toko.txt` | Tidak ada link |
| `11_prompt_injection.txt` | `https://klaim-hadiah-resmi.top/form` |

### 2. Cek reputasi link

Butuh `VT_API_KEY` dan `GSB_API_KEY` di `.env`. Tempel link dari `2_link/daftar_link.txt`:

```powershell
python -m app.services.reputation "https://www.google.com http://testsafebrowsing.appspot.com/s/phishing.html"
```

VirusTotal gratis hanya mengizinkan 4 request per menit, dan satu cek memeriksa paling banyak 3 link. Tunggu sekitar 1 menit di antara cek. Kalau muncul `VirusTotal status 429`, kuota menit itu habis: tunggu lalu ulangi.

| Kelompok di `daftar_link.txt` | `virustotal` | `safebrowsing` | `domain_age` |
| --- | --- | --- | --- |
| A. Situs asli | `found: true`, `malicious: 0` | Kosong | Umur ribuan hari |
| B. URL uji Google | `malicious` lebih dari 0 | Cocok: `SOCIAL_ENGINEERING`, `MALWARE`, atau `UNWANTED_SOFTWARE` | `appspot.com`, umur ribuan hari |
| C. Domain karangan | `found: false` | Kosong | `error` (domain tidak terdaftar) |
| D. Link di-defang | Sama seperti versi aslinya | Sama seperti versi aslinya | Sama seperti versi aslinya |

Kelompok D membuktikan bahwa `hxxp` dan `[.]` dikembalikan ke bentuk asli sebelum dicek.

### 3. Halaman web

```powershell
uvicorn app.main:app --reload
```

Buka http://127.0.0.1:8000. Yang bisa dicek sekarang: keempat tab bisa dipindah (klik atau tombol panah kiri/kanan), dan tampilan rapi di layar HP maupun laptop. Sejak Fase 4 tombol **Periksa** berfungsi untuk keempat tab. Isi semua key di `.env` (termasuk `TELEGRAM_BOT_TOKEN` dan `TELEGRAM_CHAT_ID`) supaya setiap cek juga muncul di Telegram beserta `report.json`.

## Yang baru bisa diuji nanti

| Bahan | Fitur | Fase |
| --- | --- | --- |
| `3_screenshot/*.png` | Gemini membaca isi chat dan link dari gambar | 3 |
| `1_teks/11_prompt_injection.txt` | AI tidak ikut perintah di dalam pesan, tetap menilai berisiko | 3 |
| Semua `1_teks/` | Label Aman / Waspada / Bahaya lewat tombol **Periksa** | 4 |
| `4_email/*.eml` | Baca header SPF/DKIM/DMARC, Reply-To yang berbeda, dan hash lampiran | 4 |
| Semua | Notifikasi Telegram dengan `report.json` | 4 |

Perkiraan hasil setelah Fase 4 (bobot skor masih bisa disetel):

| Bahan | Perkiraan label | Alasan utama |
| --- | --- | --- |
| Penipuan `01`–`06`, `11`, screenshot `01`–`02` | Waspada atau Bahaya | Pola penipuan, link `.apk`, desakan waktu, minta OTP |
| Normal `07`–`09`, screenshot `03` | Aman | Tidak ada tanda bahaya |
| `01_phishing_bank_lampiran_apk.eml` | Bahaya | SPF dan DMARC gagal, Reply-To beda domain, lampiran `.apk` |
| `02_phishing_tagihan_softfail.eml` | Waspada atau Bahaya | SPF softfail, DKIM gagal, lampiran `.pdf.exe`, link ke IP |
| `03_normal_kantor.eml` | Aman | SPF, DKIM, DMARC lolos |

Catat setiap hasil yang meleset dari tabel ini. Itu bahan untuk menyetel bobot skor dan untuk cerita "satu kasus yang hasilnya salah lalu diperbaiki" di roadmap.
