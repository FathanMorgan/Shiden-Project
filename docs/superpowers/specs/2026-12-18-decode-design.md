# Tab Decode: buka teks tersandi lalu cek isinya

Tanggal: 2026-12-18. Status: disetujui user, dikerjakan di branch `fitur-decode`.

## Tujuan

Pengguna menempel teks yang disandikan (Base64, hex, URL encoding). Shiden membukanya jadi teks biasa, menampilkan langkah bukaannya, lalu mengecek hasilnya persis seperti tab Teks: link dan IP diekstrak lalu dicek reputasinya, dan AI menilai isinya.

Alasan: link phishing dan pesan penipuan kadang menyembunyikan alamat tujuan dalam sandi. Tab ini membuat isi aslinya terlihat dan ikut dinilai. Fitur ini juga menambah kesan alat SOC di portofolio.

## Bukan tujuan

- Deteksi otomatis teks tersandi di tab Teks atau Link (opsi A). Bisa ditambah nanti.
- Sandi klasik (ROT13, Caesar) dan enkripsi sungguhan (AES dan sejenisnya).
- Cek hash file ke VirusTotal. Dibahas, lalu ditunda oleh user.

## Anti-tujuan

- Teks hasil decode tidak boleh pernah dijalankan atau dirender sebagai HTML. Teks itu selalu di-escape.
- Teks biasa yang kebetulan lolos sebagai Base64 tidak boleh berubah jadi sampah lalu dinilai.

## Pendekatan

| Opsi | Isi | Kenapa (tidak) dipilih |
| --- | --- | --- |
| A. Otomatis di tab Teks/Link | Cari potongan tersandi di pesan dan link, buka, cek ikut | Rawan salah tebak dan mengotori hasil tab Teks |
| **B. Tab baru Decode** (dipilih user) | Pengguna menempel teks tersandi, Shiden mencoba semua encoding berlapis, lalu mengecek hasilnya | Jelas dan bisa dijelaskan langkah demi langkah. Kekurangannya: pengguna harus sadar teksnya tersandi |

## Desain

- **Service baru `app/services/decoder.py`**, hanya parsing string tanpa jaringan. `decode(text) -> {"steps": [...], "text": ...}`.
  - Urutan coba tiap lapis: URL encoding (ada `%XX`; `+` jadi spasi kecuali teksnya link `http`), lalu hex (hanya karakter hex, panjang genap, boleh dengan spasi, titik dua, koma, `0x` per byte, atau `\x`), lalu Base64 (standar dan URL-safe, padding diperbaiki, minimal 8 karakter).
  - Hasil satu lapis diterima hanya kalau valid UTF-8 dan minimal 90% karakternya bisa dicetak. Kalau tidak memenuhi, encoding berikutnya dicoba.
  - Tambahan setelah review: hasil juga harus tidak kosong dan minimal 50% ASCII; deretan angka saja (misalnya `20242025`, `2024 2025`, atau `0812 3456`) tidak dianggap hex kecuali bertanda `0x` atau `\x`; Base64 hanya membuang pindah baris, bukan spasi.
  - Maksimal 3 lapis. Berhenti kalau tidak ada encoding lagi yang cocok.
  - Kalau tidak ada satu lapis pun yang terbuka, kembalikan error 400 "Tidak ada encoding yang dikenali".
  - Hasil dipotong maksimal 10.000 karakter.
- **Router**: `kind="decode"`, field form `encoded`. Setelah decode, alurnya sama dengan tab Teks: `extract`, `ai_analyzer.analyze(redact(...))`, `reputation.check_all`, `score`. `inp` menyimpan hasil decode beserta langkahnya. Teks asli yang tersandi tidak disimpan, karena redaksi tidak bisa melihat data pribadi di dalam sandi (keputusan di rencana kerja).
- **Form**: tab ke-7 "Decode" dengan textarea, label, placeholder, dan petunjuk dalam ID dan EN di `i18n.py`. Ikon dari Pixelarticons (misalnya `code`), disalin ke `app/static/icons/`. Lebar kartu tetap `max-w-2xl`. Kalau baris tab meluber, naikkan ke `max-w-3xl`.
- **Halaman hasil**: bagian "Hasil decode" berisi rantai langkah (misalnya `Base64 → URL encoding`) dan teks hasil decode dalam font VT323, di-escape. Bagian lain sama dengan hasil tab Teks.
- **Telegram**: `notifier.KINDS` ditambah `decode`. Teks diredaksi seperti biasa.
- **Test**: unit test `decoder.py` (tiap encoding, berlapis, teks biasa ditolak, batas 3 lapis, hasil tidak terbaca ditolak) dan test API untuk tab Decode.
- **Bahan uji**: `Shiden_Testfile/7_decode/` (Base64 berisi pesan penipuan dengan link, URL encoding, hex, berlapis, dan teks biasa yang harus ditolak), dengan kunci jawaban di `PANDUAN.md`.
- **Dokumen**: ROADMAP (checklist Fase 6), DESIGN (daftar ikon dan tab), CLAUDE.md (status).

## Diserahkan ke pembangun

Nama fungsi internal, teks pesan error yang tepat, dan ikon Pixelarticons mana yang paling cocok.
