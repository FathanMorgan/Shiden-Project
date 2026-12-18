# Desain: Cek subdomain

Tanggal: 2026-12-18. Status: draf, menunggu persetujuan user.

## Maksud

User ingin Shiden bisa memeriksa subdomain, dan semuanya bisa diakses lewat web app. Ada tiga fitur terpisah:

1. **Deteksi brand di subdomain.** Contoh: `login.bca.co.id.akun-aman.xyz` memakai nama BCA di subdomain domain lain.
2. **Reputasi host.** Subdomain diperiksa di VirusTotal sebagai host tersendiri, tidak hanya URL lengkapnya.
3. **Daftar subdomain.** Tab baru **Subdomain**: pengguna mengetik domain, lalu Shiden menampilkan subdomain yang tercatat di log sertifikat (crt.sh).

User belum menyebut alasannya. Asumsi kerja: fitur ini memperkuat deteksi phishing untuk orang awam (fitur 1 dan 2), dan menambah alat untuk rekruter atau tim SOC di Mode Teknis (fitur 3). Kedua kelompok ini adalah pengguna yang tercatat di ROADMAP.

## Keadaan sekarang

- `extractor.extract()` sudah mengembalikan host lengkap di `iocs["domains"]`, termasuk subdomain.
- VirusTotal dan Safe Browsing memeriksa URL lengkap, jadi subdomain ikut sebagai bagian URL.
- WHOIS (`domain_age.py`) memeriksa domain induk lewat `tldextract`, dan itu tetap benar.
- Kuota VirusTotal per cek adalah 4 request (`virustotal.MAX_REQUESTS`). URL memakai maksimal 3 request, dan IP memakai sisanya (`reputation.check_all`).

## Tujuan

- Orang awam mendapat peringatan otomatis saat nama brand dipasang di subdomain domain lain, tanpa langkah tambahan.
- Mode Teknis menampilkan reputasi host subdomain dan alasan deteksi brand.
- Tab Subdomain menampilkan daftar subdomain sebuah domain, dan menandai yang memakai nama brand.

## Bukan tujuan

- Typosquatting di domain induk, misalnya `bca-login.xyz` atau `bcaa.co.id`.
- Brute-force DNS atau resolve DNS subdomain.
- Kota GeoIP (rencana terpisah di ROADMAP).

## Anti-tujuan (gagal walau jalan)

- Server membuka atau mengunjungi subdomain. Domain hanya dikirim ke API reputasi (VirusTotal, crt.sh).
- Analisis di tab Teks, Link, Screenshot, atau Email jadi lambat karena crt.sh. crt.sh hanya dipanggil dari tab Subdomain.
- Cek URL yang sudah ada gagal karena kuotanya dipakai fitur baru.
- Situs resmi ikut ditandai, misalnya `docs.google.com` atau `m.klikbca.com`.

## Pendekatan yang dipertimbangkan

| Pendekatan | Untung | Rugi |
| --- | --- | --- |
| **Dipisah (dipilih user)**: fitur 1 dan 2 otomatis di tab lama, fitur 3 di tab baru | Deteksi penyamaran langsung dirasakan orang awam. crt.sh yang lambat tidak mengganggu tab lain. Tiap fitur bisa dites dan di-commit sendiri | Ada tiga bagian kerja, bukan satu |
| Semua di satu tab Subdomain | Satu tempat | Orang yang menempel pesan penipuan tidak mendapat deteksi penyamaran |
| Semua otomatis, termasuk daftar subdomain di setiap link | Paling lengkap | crt.sh sering butuh 10–30 detik atau error, jadi seluruh analisis ikut lambat. Daftar panjang membingungkan orang awam |

## Fitur 1: Deteksi brand di subdomain

- Modul baru `app/services/brand_check.py` berisi data brand dan satu fungsi murni, misalnya `impersonations(hosts) -> list[dict]`. Hasilnya: `{"host", "brand", "registered"}`.
- Data brand berupa dict: nama brand → daftar domain resmi yang terdaftar. Contoh: `"bca": ["bca.co.id", "klikbca.com"]`.
- Daftar awal: bank Indonesia (BCA, BRI, BNI, Mandiri, BTN, BSI, CIMB, Permata, Danamon), e-wallet (DANA, OVO, GoPay, LinkAja, ShopeePay), marketplace (Shopee, Tokopedia, Bukalapak, Lazada, Blibli), kurir (JNE, J&T, SiCepat, Pos Indonesia), layanan global (PayPal, Apple, iCloud, Microsoft, Google, Facebook, Instagram, WhatsApp, Netflix). Builder melengkapi domain resminya.
- Cara mencocokkan:
  1. Ambil bagian subdomain lewat `tldextract`, dengan daftar suffix bawaan seperti di `extractor.py`.
  2. Pecah di `.` dan `-` jadi token.
  3. Kena kalau ada token yang sama persis dengan nama brand, dan domain induknya tidak ada di daftar domain resmi brand itu.
- Sinyal baru di `scorer.py`: "Nama brand dipakai di subdomain domain lain", **+25**, dihitung sekali. **Revisi 2026-12-18: dinaikkan ke +30** atas permintaan user, karena `login.bca.co.id.verifikasi-akun.xyz` (domain karangan, tanpa data VirusTotal/WHOIS) berlabel Aman. False positive seperti `apple.tokobuah.com` kini ikut Waspada, dan itu diterima. Tambahkan juga ke tabel bobot di ROADMAP.
  - Alasan bobot: kalau sendirian, skor 25 masih "Aman", jadi false positive (misalnya `apple.tokobuah.com`) tidak langsung berlabel Waspada. Kalau digabung umur domain di bawah 30 hari (+15), skornya 40 dan berlabel Waspada.
- Dijalankan di semua tab yang punya `iocs["domains"]`: Teks, Link, Screenshot, Email, dan Subdomain. Hasilnya disimpan di `result`, misalnya `result["impersonation"]`.
- Halaman hasil: alasan yang bisa dibaca orang awam, misalnya "Nama BCA dipakai di subdomain akun-aman.xyz, yang bukan domain resmi BCA". Detailnya juga muncul di Mode Teknis.

## Fitur 2: Reputasi host di VirusTotal

- Pakai `GET /api/v3/domains/{host}` lewat `_lookup` yang sudah ada (field `"domain"`), dengan cache 1 jam yang sama.
- Hanya untuk host yang punya subdomain selain `www`. Host tanpa subdomain sudah cukup terwakili cek URL, dan ini menghemat kuota.
- Urutan kuota per cek tetap 4 request: **URL, lalu IP, lalu host**. Perilaku URL dan IP yang sudah ada tidak berubah. Host hanya memakai sisa kuota, dan kalau kuota habis, host tidak dicek (sama seperti IP sekarang).
- Hasil disimpan di `reputation["virustotal_domain"]`. Hasil malicious ikut dihitung di sinyal VirusTotal yang sudah ada (`vt_max` di `scorer.py`), tanpa sinyal baru.
- Halaman hasil: bagian "VirusTotal host", dengan pola yang sama seperti "VirusTotal IP".

## Fitur 3: Tab Subdomain

- Tab baru **Subdomain** di form (`kind=subdomain`). Isinya satu kolom satu baris, dengan ikon dari pixelarticons. Endpoint, rate limit (10/jam), dan batas input sama seperti tab lain.
- Input boleh berupa domain, host, atau URL. Shiden memakai domain induknya, jadi `login.bca.co.id` menjadi `bca.co.id`. Kalau tidak ada domain yang valid (termasuk kalau input berupa IP), muncul error berbahasa sesuai pilihan (string i18n baru).
- Sumber data: `GET https://crt.sh/?q=%.{domain}&output=json` lewat `httpx`.
  - URL dasarnya tetap. Domain dikirim sebagai parameter query yang di-encode, tidak pernah disambung ke host.
  - Timeout sekitar 20 detik.
- Olah hasil:
  1. Pecah `name_value` per baris dan ubah ke huruf kecil.
  2. Buang awalan `*.`.
  3. Simpan hanya nama yang berakhiran `.{domain}`, lalu hilangkan duplikat.
  4. Catat tanggal sertifikat pertama (`not_before` paling awal) per nama.
  5. Urutkan dari yang terbaru, karena subdomain baru lebih menarik untuk phishing.
  6. Tampilkan maksimal 100 nama beserta jumlah totalnya.
- Error crt.sh (timeout, 5xx, JSON rusak) tidak pernah melempar exception. Hasilnya berupa `{"error": ...}`, dan halaman menampilkan "crt.sh tidak bisa dihubungi, coba lagi nanti". Cache di memori 1 jam per domain, memakai pola `shortcut:` yang sama seperti VirusTotal.
- Pemeriksaan lain di tab ini:
  - WHOIS untuk domain induk.
  - VirusTotal `domains/{domain}` untuk domain induk (1 request).
  - Fitur 1 dijalankan ke seluruh daftar subdomain, dan yang kena ditandai di daftar.
  - Skor dihitung dengan `score()` tanpa AI.
- Gemini **tidak** dipanggil, karena tidak ada pesan untuk dianalisis. Halaman hasil harus tetap rapi tanpa bagian AI.
- Notifikasi Telegram tetap dikirim lewat `notifier.send(redact_deep(result))` seperti tab lain.

## Batasan

- Semua panggilan API luar (VirusTotal, crt.sh) di-mock di test, sesuai ROADMAP.
- Template mengikuti `docs/DESIGN.md` dan larangan desain "AI slop".
- String baru ditulis di `app/i18n.py` dalam bahasa Indonesia dan Inggris.
- Perintah ditulis untuk Windows (PowerShell).
- Commit berbahasa Indonesia, format `Fase 6: ...`, tanpa atribusi Claude.

## Keputusan Claude setelah review builder

Bagian ini belum dikonfirmasi user.

1. **Kuota host.** Host hanya memakai sisa kuota setelah URL dan IP. Pesan dengan 3 URL tidak menyisakan kuota, jadi host tidak dicek, dan itu memang disengaja. Batas host = `MAX_REQUESTS - len(urls) - jumlah IP publik yang dicek`, minimal 0.
2. **Skor host.** Hasil `virustotal_domain` bentuknya sama dengan hasil URL dan IP (ada `malicious`). Hasil itu digabung ke list `vt` di `scorer.py`, sama seperti `virustotal_ip`. Signature `score()` tidak berubah.
3. **Domain resmi.** Yang dicocokkan adalah domain induk (`top_domain_under_public_suffix`) secara persis terhadap daftar resmi. Jadi `m.klikbca.com` (induk `klikbca.com`) aman. Daftar resmi brand global memuat domain utama per negara yang umum, misalnya `google.com`, `google.co.id`, `googleusercontent.com`, `live.com`, `microsoftonline.com`. Sisa false positive diterima karena bobotnya cuma +25.
4. **Token brand.** Token yang terlalu umum tidak dipakai. Contoh: "pos" diganti "posindonesia" dan "posind". J&T memakai token "jnt" dan "jntexpress". "dana" tetap dipakai, karena jarang muncul sebagai subdomain di domain yang tidak berhubungan.
5. **Skor tab Subdomain.** `iocs = {"urls": [], "domains": [domain induk], "ips": []}`. Sinyal brand menyala sekali kalau ada subdomain di daftar crt.sh yang kena. Hasil `impersonation` untuk tab ini diambil dari daftar crt.sh.
6. **Validasi input tab Subdomain.** Buang awalan `*.` dan skema, lalu ambil domain induk. Domain induk wajib cocok dengan `^[a-z0-9.-]{1,253}$`, sehingga `%`, `_`, dan wildcard lain ditolak sebelum dikirim ke crt.sh. Input IP ditolak.
7. **Ukuran crt.sh.** Respons dibaca maksimal 10 MB. Kalau lebih, hasilnya `{"error": ...}` dengan pesan "Terlalu banyak data dari crt.sh". Yang disimpan di cache hanya hasil olahan, yaitu maksimal 100 nama ditambah total, bukan JSON mentah.
8. **Bahasa sinyal.** Nama sinyal di `scorer.py` tetap bahasa Indonesia, sama seperti sinyal lain. String UI baru (tab, error, judul bagian) masuk `app/i18n.py` dalam bahasa Indonesia dan Inggris.

## Diserahkan ke builder

- Isi lengkap domain resmi tiap brand.
- Nama fungsi, nama key `result`, dan susunan template, selama mengikuti pola file yang ada.
- Ikon tab Subdomain dari pixelarticons.
- Bahan uji manual di `Shiden_Testfile/6_subdomain/` dan bagian baru di `Shiden_Testfile/PANDUAN.md`, mengikuti pola `5_ip/`.
- Checklist baru di ROADMAP ("Rencana berikutnya: Cek subdomain"), mengikuti pola bagian Cek IP.
- Urutan kerja: fitur 1, lalu 2, lalu 3. Tiap fitur selesai dengan `pytest` lulus dan satu commit.
