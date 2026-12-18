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
| `5_ip/` | `daftar_ip.txt`, `campuran_ip.txt` (aman + berbahaya), dan 3 pesan berisi IP | Tab **IP** dan cek reputasi IP + GeoIP |
| `6_subdomain/` | `daftar_domain.txt` dan 3 pesan berisi link bersubdomain | Tab **Subdomain**, deteksi brand di subdomain, reputasi host |
| `7_decode/` | `daftar_decode.txt`: Base64, URL encoding, hex, berlapis, dan teks biasa | Tab **Decode** |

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

## 4. Cek IP + GeoIP

IP di `5_ip/` yang publik (`8.8.8.8`, `1.1.1.1`, `9.9.9.9`, dan IPv6 `2001:4860:4860::8888`) adalah server DNS milik Google, Cloudflare, dan Quad9. IP itu hanya dipakai sebagai contoh IP publik, bukan server penipu. Pesan di folder ini tetap karangan.

Butuh `VT_API_KEY` di `.env`. Satu cek memakai paling banyak 4 request VirusTotal: maksimal 3 link, sisanya untuk IP. Tunggu sekitar 1 menit di antara cek.

Lewat terminal, tempel isi `daftar_ip.txt` per kelompok:

```powershell
python -m app.services.reputation "8.8.8.8 1.1.1.1 9.9.9.9"
python -m app.services.reputation "192.168.1.1 10.0.0.5 127.0.0.1"
```

Hasilnya ada di `virustotal_ip`. Lewat web, pakai tab **IP** untuk satu atau beberapa IP (maksimal 4), atau tab **Teks** untuk pesan di bawah. Hasilnya tampil di bagian **Alamat IP** di halaman hasil, dan nilai mentahnya di Mode Teknis bagian **VIRUSTOTAL IP**. Di Telegram, hasilnya muncul di bawah baris `- IP:`.

| Kelompok di `daftar_ip.txt` | Hasil yang diharapkan |
| --- | --- |
| A. DNS publik | `found: true`, `malicious` 0, ada `asn` dan `as_owner`. `country` bisa kosong (`1.1.1.1` dan `9.9.9.9` tidak punya negara di VirusTotal). ASN: 15169 (Google), 13335 (Cloudflare), 19281 (Quad9) |
| B. Bentuk samaran | Semua terbaca sebagai `8.8.8.8` (`hxxp://1[.]1[.]1[.]1` terbaca `1.1.1.1`), hasil VT sama dengan kelompok A. Cek kedua untuk IP yang sama diambil dari cache, tanpa request baru |
| C. IPv6 | Terbaca sebagai `2001:4860:4860::8888`. Catat hasil VT-nya, karena dukungan IPv6 di VirusTotal belum diuji |
| D. Privat/khusus | `private: true`, tampil "IP privat/khusus, tidak dicek", dan **tidak** ada request ke VirusTotal |
| E. IP berbahaya | Lihat `campuran_ip.txt` dan kunci jawabannya di bawah |

### IP campuran (`campuran_ip.txt`)

Tempel satu baris grup ke tab **IP**. IP berbahaya berasal dari daftar blokir publik: abuse.ch Feodo Tracker, Emerging Threats, dan CINS Army. Jangan membuka, mem-ping, atau menghubungkan apa pun ke IP itu.

Kunci jawaban, hasil VirusTotal asli pada 18 Des 2026 (dari 92 engine):

| IP | Grup | Status | VT malicious | Negara · ASN · pemilik |
| --- | --- | --- | --- | --- |
| `8.8.8.8` | 1 | Aman (DNS Google) | 0 | US · AS15169 Google LLC |
| `185.87.121.27` | 1 | Berbahaya | 12 | TR · AS153810 MDN TECHNOLOGY LTD |
| `1.1.1.1` | 1 | Aman (DNS Cloudflare) | 0 | negara kosong · AS13335 Cloudflare, Inc. |
| `193.47.62.149` | 1 | Berbahaya | 15 | BG · AS216014 BestDC Limited |
| `162.243.103.246` | 2 | Berbahaya (C2 Emotet, Feodo Tracker) | 14 | US · AS14061 DigitalOcean, LLC |
| `9.9.9.9` | 2 | Aman (DNS Quad9) | 0 (1 suspicious) | negara kosong · AS19281 Quad9 |
| `167.71.8.90` | 2 | Berbahaya | 10 | NL · AS14061 DigitalOcean, LLC |
| `192.168.1.1` | 2 | Privat, tidak dikirim ke VT | - | - |
| `139.59.94.63` | 2 | Berbahaya | 7 | IN · AS14061 DigitalOcean, LLC |
| `50.16.16.211` | 3 | Berbahaya (C2 QakBot, Feodo Tracker) | 3 | US · AS14618 Amazon.com, Inc. |
| `208.67.222.222` | 3 | Kasus sulit: DNS OpenDNS yang asli, tapi ditandai 1 engine | 1 | US · AS36692 Cisco OpenDNS, LLC |
| `1.145.6.181` | 3 | Berbahaya | 3 | AU · AS1221 Telstra Limited |
| `193.47.62.152` | 3 | Berbahaya | 14 | BG · AS216014 BestDC Limited |

Label satu grup ditentukan IP terburuk di dalamnya. Ketiga grup berisi IP dengan 3 engine atau lebih, jadi masing-masing mendapat +35 dari VirusTotal dan berlabel Waspada atau Bahaya, tergantung penilaian AI. Untuk label per IP, tempel satu IP saja: IP aman seharusnya Aman, `208.67.222.222` mendapat +15 (masih Aman kalau AI menilai rendah), dan IP berbahaya mendapat +35.

Daftar blokir berubah setiap hari, dan IP cloud (DigitalOcean, Amazon) bisa berpindah pemilik. Kalau angka VT sudah berbeda dari tabel, itu wajar. Ganti IP yang sudah bersih dengan IP baru dari daftar yang sama.

Pesan uji:

| File | IP yang ditemukan | Yang dicek |
| --- | --- | --- |
| `01_penipuan_link_ip_desimal.txt` | Link `http://134744072/klaim` terbaca `http://8.8.8.8/klaim`, IP `8.8.8.8` | VT link dan VT IP. Perkiraan label Waspada atau Bahaya (AI + IP mentah) |
| `02_normal_router_ip_privat.txt` | `192.168.1.1` dan `8.8.8.8` | Hanya `8.8.8.8` yang dikirim ke VT. Perkiraan skor 20 (Aman): sinyal IP mentah +20 tetap muncul walaupun pesannya normal |
| `03_kuota_banyak_link_dan_ip.txt` | 3 link, IP `1.1.1.1` dan `9.9.9.9` | 3 link + 1 IP (`1.1.1.1`) = 4 request. `9.9.9.9` tidak dicek karena kuota per cek habis |

Kota belum ditampilkan, karena VirusTotal hanya memberi negara, ASN, dan pemilik jaringan.

Catat setiap hasil yang meleset dari tabel ini. Itu bahan untuk menyetel bobot skor dan untuk cerita "satu kasus yang hasilnya salah lalu diperbaiki" di roadmap.

## 5. Cek subdomain

Domain `klikbca.com`, `tokopedia.com`, `docs.google.com`, dan `m.klikbca.com` di folder ini adalah domain resmi yang asli. Domain itu hanya dipakai sebagai contoh subdomain resmi. Domain lain (`verifikasi-akun.xyz`, `bca-promo-hadiah.xyz`) karangan, dan tidak boleh dibuka.

### Deteksi brand di subdomain (tab Teks atau Link)

Deteksi brand tidak butuh API key. Reputasi host butuh `VT_API_KEY` dan memakai sisa kuota per cek setelah link dan IP.

| File | Yang diharapkan |
| --- | --- |
| `01_penipuan_brand_subdomain.txt` | Bagian **Nama brand di subdomain**: "Nama BCA dipakai di subdomain verifikasi-akun[.]xyz, yang bukan domain resmi BCA". Sinyal +30, jadi minimal berlabel Waspada. Bagian **Reputasi host** berisi `login.bca.co.id.verifikasi-akun.xyz` (biasanya "tidak ditemukan" di VirusTotal, karena domainnya karangan) |
| `02_normal_subdomain_resmi.txt` | Tidak ada peringatan brand. `docs.google.com` dan `m.klikbca.com` adalah subdomain domain resmi. Reputasi host untuk keduanya seharusnya 0 malicious |
| `03_brand_di_domain_induk.txt` | Tidak ada peringatan brand, karena "bca" ada di domain induk, bukan di subdomain. Kasus ini memang di luar cakupan fitur. Tidak ada cek reputasi host, karena link tidak punya subdomain |

### Tab Subdomain (`daftar_domain.txt`)

Tab ini tidak memakai AI. Daftar diambil dari log sertifikat crt.sh, ditambah WHOIS dan VirusTotal untuk domain induk (1 request). crt.sh kadang lambat (sampai 20 detik) atau sibuk. Kalau muncul "crt.sh tidak bisa dihubungi, coba lagi nanti", tunggu sebentar lalu ulangi.

| Kelompok | Hasil yang diharapkan |
| --- | --- |
| A. Domain resmi | Daftar subdomain, terbaru di atas, beserta tanggal sertifikat pertama. Domain besar bisa punya ratusan subdomain: yang tampil 100 terbaru, dan total ditulis di atas daftar. Tidak ada tanda "memakai nama ..." karena domainnya resmi |
| B. Bentuk lain | Semua terbaca sebagai `klikbca.com`. Cek kedua dalam 1 jam diambil dari cache |
| D. Domain karangan | crt.sh tidak punya data untuk `verifikasi-akun.xyz` (daftar kosong), tapi host yang diketik tetap dicek: "Nama BCA dipakai di subdomain verifikasi-akun[.]xyz", skor 30, label **Waspada** |
| C. Ditolak | Error "Tidak ada domain yang valid", tanpa request ke crt.sh |

Jumlah subdomain berubah setiap ada sertifikat baru, jadi angka tidak dicatat di sini.

## 6. Tab Decode

Tempel satu baris dari `7_decode/daftar_decode.txt` ke tab **Decode**. Domain di file itu karangan dan tidak boleh dibuka. Setelah dibuka, teksnya dicek seperti tab Teks: AI dan reputasi link butuh API key seperti biasa. Bagian **Hasil decode** di halaman hasil menampilkan langkah dan teks hasil bukaan.

| Kelompok | Langkah | Teks hasil decode |
| --- | --- | --- |
| A. Base64 | `Base64` | Pesan kurir palsu dengan link `cek-resi-paket.xyz/bayar` (link ikut dicek) |
| B. URL encoding | `URL encoding` | `https://login-bank-verifikasi.xyz/masuk?ref=sms&id=8812` |
| C. Hex dengan spasi | `Hex` | "Selamat! Anda menang undian. Klaim di hadiah-undian-resmi.xyz" |
| D. Berlapis | `Base64 → URL encoding` | "Akun diblokir. Verifikasi di https://akun-aman-verifikasi.xyz/v?u=nasabah" |
| E. Ditolak | - | Error "Tidak ada encoding yang dikenali", tanpa cek AI dan reputasi |

Teks asli yang masih tersandi tidak disimpan di hasil, karena data pribadi di dalam sandi tidak bisa diredaksi. Yang dikirim ke Telegram adalah teks hasil decode yang sudah diredaksi. Pengecualian: sandi yang lebih dari 3 lapis masih tersandi setelah dibuka, jadi sisa sandinya ikut terkirim apa adanya.
