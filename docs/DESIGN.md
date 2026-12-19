# Desain antarmuka

File ini adalah acuan tampilan Shiden, dan setiap template HTML wajib mengikutinya.

Konsepnya **pixel art** dengan dark mode hitam-ungu dan unsur Jepang yang tipis. Bayangkan jendela aplikasi retro: garis tepi tebal, sudut bertakik, tombol yang terasa bisa ditekan, dan semua teks memakai font pixel. Kesannya tetap alat keamanan yang serius dan mudah dibaca, bukan game dan bukan situs bertema anime.

Gambar referensi hanya dipakai untuk gaya visualnya (garis tepi, sudut, tombol, ikon). Jangan memakai karakter, nama, logo, atau aset apa pun dari game yang ada.

## Warna

Palet tidak berubah. Hanya dark mode. Semua pasangan teks dan latar di bawah sudah dicek dengan rasio kontras WCAG minimal 4.5:1.

| Peran | Hex | Pemakaian |
| --- | --- | --- |
| Latar halaman | `#0A0A0F` | Background `body` |
| Kartu / panel | `#13111C` | Kartu input, kartu hasil, Mode Teknis |
| Garis tepi | `#2A2438` | Border kartu, pemisah, tab tidak aktif, blok kosong di bar skor |
| Ungu utama | `#7C3AED` | Tombol utama (teks putih di atasnya, kontras 5.7:1), tab aktif, bilah judul kartu |
| Ungu terang | `#A78BFA` | Teks aksen, link, ikon, kanji dekoratif, border tombol utama (kontras 6.9:1) |
| Glow | `#A855F7` | Hanya untuk cincin cahaya pixel (`box-shadow` tanpa blur), bukan untuk teks |
| Teks utama | `#F4F4F5` | Judul dan isi (kontras 17:1) |
| Teks sekunder | `#A1A1AA` | Keterangan, label kecil (kontras 7.3:1) |
| Status Aman | `#4ADE80` | Label dan bar skor |
| Status Waspada | `#FBBF24` | Label dan bar skor |
| Status Bahaya | `#F87171` | Label dan bar skor |

Warna status sengaja tidak ungu, supaya hasil cek tidak tertukar dengan warna dekorasi. Gelap dan terang untuk efek tombol 3D hanya boleh dari warna palet yang diberi transparansi: `rgba(10, 10, 15, 0.4)` untuk sisi gelap dan `rgba(244, 244, 245, 0.25)` untuk sisi terang. Tidak ada hex baru.

## Tipografi

Semua font gratis dari Google Fonts dengan lisensi **SIL Open Font License 1.1** (boleh dipakai, di-embed, dan dipakai komersial tanpa biaya; yang dilarang hanya menjual file fontnya sendiri).

| Peran | Font | Ukuran yang boleh |
| --- | --- | --- |
| Logo dan judul | [Silkscreen](https://fonts.google.com/specimen/Silkscreen) 700, huruf kapital, `tracking-wider` | 24 px (judul), 32 px (logo dan label status) |
| Label kecil, tab, tombol | Silkscreen 400, huruf kapital | 16 px |
| Isi, alasan, saran | [Pixelify Sans](https://fonts.google.com/specimen/Pixelify+Sans) 400–500, `leading-relaxed` | 16 px |
| IOC, hash, URL, Mode Teknis, skor angka | [VT323](https://fonts.google.com/specimen/VT323) (monospace) | 20 px (VT323 tampak kecil, 20 px setara 16 px font lain) |
| Kanji | [DotGothic16](https://fonts.google.com/specimen/DotGothic16) | 16 px atau 32 px |

Aturan font pixel:

- Ukuran font hanya yang ada di tabel. Ukuran ganjil seperti 15 px atau 18 px membuat pixel huruf pecah dan buram.
- Jangan pernah pakai font pixel di bawah 16 px. Kalau terasa terlalu besar, kurangi teksnya, bukan ukurannya.
- Tidak ada font halus (sans-serif biasa) di antarmuka. Fallback di CSS hanya untuk saat font belum termuat.
- Tambahkan `-webkit-font-smoothing: none;` dan `font-smooth: never;` di `body` supaya tepi huruf tetap tajam di browser yang mendukung.

Cara memuat (di `<head>` `base.html`). DotGothic16 dimuat terpisah dengan parameter `text=` supaya hanya kanji yang dipakai yang diunduh, karena file font Jepang lengkapnya besar:

```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Pixelify+Sans:wght@400..700&family=Silkscreen:wght@400;700&family=VT323&display=swap" rel="stylesheet">
<link href="https://fonts.googleapis.com/css2?family=DotGothic16&text=%E7%B4%AB%E9%9B%BB%E5%AE%89%E5%85%A8%E6%B3%A8%E6%84%8F%E5%8D%B1%E9%99%BA&display=swap" rel="stylesheet">
```

Parameter `text=` di atas adalah `紫電安全注意危険` yang di-encode. Kalau menambah kanji baru, tambahkan juga di situ.

Konfigurasi Tailwind (taruh di `base.html` setelah script CDN Tailwind):

```html
<script>
  tailwind.config = {
    theme: {
      extend: {
        colors: {
          void: '#0A0A0F',
          panel: '#13111C',
          edge: '#2A2438',
          shiden: { DEFAULT: '#7C3AED', light: '#A78BFA', glow: '#A855F7' },
          ink: { DEFAULT: '#F4F4F5', muted: '#A1A1AA' },
          safe: '#4ADE80', warn: '#FBBF24', danger: '#F87171'
        },
        fontFamily: {
          display: ['Silkscreen', 'monospace'],
          sans: ['"Pixelify Sans"', 'monospace'],
          mono: ['VT323', 'monospace'],
          jp: ['DotGothic16', 'monospace']
        },
        borderRadius: { none: '0' },
        borderWidth: { px4: '4px' }
      }
    }
  }
</script>
```

## Grid pixel dan komponen dasar

Satu "pixel art" di Shiden = **4 px layar**. Semua garis tepi, takik sudut, bayangan, dan jarak adalah kelipatan 4 px.

Kelas dasar ini ditulis sekali di `<style>` `base.html` dan dipakai ulang di semua template:

```css
:root { --px: 4px; }

body {
  -webkit-font-smoothing: none;
  font-smooth: never;
}

/* Sudut bertakik: satu pixel art (4 px) dipotong di tiap sudut */
.px-box {
  border: var(--px) solid #2A2438;
  border-radius: 0;
  clip-path: polygon(
    var(--px) 0, calc(100% - var(--px)) 0,
    100% var(--px), 100% calc(100% - var(--px)),
    calc(100% - var(--px)) 100%, var(--px) 100%,
    0 calc(100% - var(--px)), 0 var(--px)
  );
}

/* Tombol 3D: sisi terang kiri-atas, sisi gelap kanan-bawah */
.px-btn {
  box-shadow:
    inset var(--px) var(--px) 0 rgba(244, 244, 245, 0.25),
    inset calc(var(--px) * -1) calc(var(--px) * -1) 0 rgba(10, 10, 15, 0.4);
}
.px-btn:active {
  box-shadow:
    inset var(--px) var(--px) 0 rgba(10, 10, 15, 0.4);
  transform: translateY(var(--px));
}

/* Glow pixel: cincin bertingkat tanpa blur */
.px-glow {
  box-shadow:
    0 0 0 var(--px) rgba(168, 85, 247, 0.35),
    0 0 0 calc(var(--px) * 2) rgba(168, 85, 247, 0.15);
}

/* Ikon dan dekorasi pixel tetap tajam saat diperbesar */
.px-art { image-rendering: pixelated; shape-rendering: crispEdges; }
```

Catatan: `clip-path` memotong `box-shadow` di luar elemen, jadi `.px-glow` dipasang di elemen pembungkus yang tidak memakai `.px-box`, atau di input yang sudutnya dibiarkan siku.

## Ikon

Satu set saja: [Pixelarticons](https://github.com/halfmage/pixelarticons) (lisensi MIT, gratis, grid 24×24). SVG yang dipakai disalin ke `app/static/icons/` beserta file `LICENSE`-nya, lalu disisipkan inline supaya warnanya ikut `currentColor`.

- Ukuran hanya 24 px atau 48 px (kelipatan bulat dari grid aslinya), dengan kelas `.px-art`.
- Ikon yang dipakai: `zap` (logo dan loading), `message` (tab Teks), `link` (tab Link), `server` (tab IP), `globe` (tab Subdomain), `code` (tab Decode), `image` (tab Screenshot), `mail` (tab Email), `check` (Aman), `warning-diamond` (Waspada), `close` (Bahaya), `chevron-down` / `chevron-up` (Mode Teknis), `copy` (salin IOC), `arrow-left` (tombol Kembali).

## Unsur Jepang (sedikit saja)

- **Logo**: tulisan `SHIDEN` (Silkscreen 700, 32 px) dengan kanji `紫電` (DotGothic16, 16 px, ungu terang) di sampingnya, didahului ikon `zap` 24 px.
- **Label hasil dengan kanji**: `安全 AMAN`, `注意 WASPADA`, `危険 BAHAYA`. Kanji DotGothic16 di atas atau di samping kata Indonesia.
- **Watermark kanji**: `紫電` besar dan vertikal (`writing-mode: vertical-rl`, DotGothic16) di sisi kanan header, opacity 4–6%, tidak bisa diklik atau dipilih. Ukurannya kelipatan 32 px supaya titik-titiknya tetap kotak.
- **Motif kilat pixel**: garis zig-zag bertangga (bukan garis miring halus), tebal 4 px, ungu terang, sebagai pemisah antar-bagian dan sebagai animasi loading. Dibuat dari SVG dengan `shape-rendering: crispEdges`.
- **Pola seigaiha pixel** (ombak Jepang versi kotak-kotak) di latar belakang, ubin SVG 32×32 px, opacity maksimal 3%.

Hindari: karakter anime atau game, maskot, bunga sakura berlebihan, torii, katana, font tiruan "gaya Jepang", dan teks Jepang panjang yang tidak dipahami pengguna.

## Komponen

- **Kartu (gaya jendela pixel)**: `.px-box` dengan latar `#13111C`. Bagian atasnya bilah judul setinggi 40 px berlatar ungu utama dengan judul Silkscreen 16 px kapital, misalnya `PERIKSA PESAN` atau `HASIL`. Tidak ada tombol minimize/maximize/close palsu di bilah judul.
- **Tab input**: deretan tab bergaya map file. Tab aktif berlatar ungu utama dan menempel ke kartu (border bawah hilang), tab tidak aktif berlatar `#13111C` dengan border `#2A2438`. Setiap tab: ikon 24 px. Label Silkscreen 16 px hanya tampil di tab aktif mulai lebar `sm` (tujuh label tidak muat satu baris); tab lain cukup ikon dengan tooltip `title`, label tetap ada untuk pembaca layar. Deretan tab mengisi lebar penuh kartu supaya tepi kiri dan kanan seimbang.
- **Input dan textarea**: latar `#0A0A0F`, border 4 px `#2A2438`, sudut siku, teks Pixelify Sans 16 px. Saat fokus: border ungu terang + `.px-glow`. Placeholder berwarna teks sekunder.
- **Tombol utama "Periksa"**: `.px-box .px-btn`, latar ungu utama, border ungu terang, teks putih Silkscreen 16 px. Saat hover dan fokus keyboard: `.px-glow` di pembungkusnya. Saat ditekan: turun 4 px.
- **Tombol sekunder** (misalnya "Cek pesan lain", "Salin"): sama, tapi latar `#13111C`, border `#2A2438`, teks ungu terang.
- **Area upload** (Screenshot dan Email): kotak dengan border 4 px putus-putus bertangga (`border-style: dashed`), ikon 48 px di tengah, teks "Tarik file ke sini atau klik untuk memilih". Preview screenshot pengguna **tidak** dipixelkan, supaya isinya tetap terbaca.
- **Pemisah**: motif kilat pixel, bukan garis `<hr>` biasa.

## Halaman hasil

- **Label status**: kotak `.px-box` dengan border 4 px berwarna status. Isinya ikon status 48 px, kanji DotGothic16 32 px, dan kata `AMAN` / `WASPADA` / `BAHAYA` dalam Silkscreen 700 32 px. Status selalu terbaca dari ikon dan teks, tidak hanya dari warna.
- **Bar skor bersegmen**: 20 blok kotak (masing-masing mewakili 5 poin), jarak antar-blok 4 px. Blok terisi berwarna status, blok kosong `#2A2438`. Di sebelahnya angka skor `85/100` dalam VT323 20 px. Diberi `role="meter"` dengan `aria-valuenow`.
- **Ringkasan AI**: kotak dialog pixel (border 4 px ungu terang, latar `#0A0A0F`) berisi jenis modus dan satu kalimat penjelasan. Teks langsung muncul utuh, tanpa efek mengetik huruf per huruf.
- **Daftar alasan**: setiap butir diawali kotak pixel 8×8 px berwarna status, teks Pixelify Sans 16 px rata kiri.
- **Saran tindakan**: daftar bernomor dengan nomor dalam kotak kecil (`[1]`, `[2]`) Silkscreen 16 px, teks tindakan singkat seperti "Jangan klik link ini".
- **Atribusi**: "Advisory provided by Google" dalam teks sekunder 16 px saat ada hasil Safe Browsing.

## Mode Teknis

Panel bergaya terminal pixel, bisa dibuka-tutup.

- Tombol pembuka: bilah lebar penuh dengan teks `MODE TEKNIS` (Silkscreen 16 px) dan ikon `chevron-down` / `chevron-up`. Memakai `<button aria-expanded>`.
- Isi panel: latar `#0A0A0F`, border 4 px `#2A2438`, semua teks VT323 20 px warna teks utama, label kolom teks sekunder kapital.
- Tiga bagian berurutan, dipisah garis putus-putus 4 px: **IOC** (tabel jenis, nilai yang sudah di-defang, tombol `copy`), **Hasil pengecekan** (VirusTotal, Safe Browsing, WHOIS, AI, masing-masing satu baris ringkas plus nilai mentah), dan **Rincian skor** (tabel sinyal dan poin, total di baris terakhir).
- Nilai yang terlalu panjang (URL, hash) dipotong dengan `…` di tengah dan tampil lengkap saat disalin. Tidak ada scroll horizontal di HP.

## Efek dan animasi

Semua animasi memakai `steps()` supaya bergerak per frame seperti pixel art, bukan meluncur halus.

- Glow pixel (`.px-glow`) hanya di tombol utama saat hover/fokus dan input yang sedang fokus.
- **Loading**: saat proses cek berjalan, bar 20 blok di kartu terisi satu per satu dari kiri ke kanan (`animation: … steps(20)`), dengan ikon `zap` berkedip 2 frame dan teks "Menganalisis…" yang titiknya bertambah per frame. Tombol "Periksa" dinonaktifkan selama loading.
- **Hasil muncul**: label status tampil dalam 3 frame (`steps(3)`, total sekitar 300 ms): kotak kosong, border menyala, lalu isi lengkap. Blok bar skor terisi berurutan dalam sekitar 400 ms.
- Tidak ada efek scanline CRT, layar bergetar, atau partikel melayang.
- Semua animasi dimatikan kalau pengguna mengaktifkan `prefers-reduced-motion`: hasil langsung tampil, loading cukup teks "Menganalisis…" statis.
- **Pindah halaman**: layar baru terbuka dari atas ke bawah dalam 6 langkah (`.px-enter`, 240 ms). Tab dan tautan bahasa turun 4 px saat ditekan, sama seperti `.px-btn`.

## Suara

Atas permintaan user, Shiden punya suara chiptune. Semua bunyi dibuat Web Audio di `app/static/app.js` (gelombang square dan triangle), tanpa file audio.

- **Musik latar**: loop 4 bar (Am F C G), mulai di interaksi pertama (browser melarang suara sebelum user klik). Musik tidak berhenti saat pindah halaman karena link internal dan form dibuka lewat `fetch`, lalu `<body>` ditukar tanpa reload.
- **Efek**: bunyi klik di setiap tombol dan link, arpeggio naik saat pindah halaman, ketukan tiap 200 ms selama analisis (sama dengan satu blok bar loading), dan jingle hasil sesuai label: naik (Aman), bolak-balik (Waspada), turun (Bahaya). Error memakai dua nada rendah.
- **Tombol musik** ada di header (ikon Pixelarticons `volume-3` dan `volume-x`) dan di panel Opsi layar pembuka (ikon + teks `NYALA` / `MATI`). Tombol ini hanya mematikan musik; efek klik, ketukan analisis, dan jingle hasil tetap bunyi. Pilihan disimpan di `localStorage` (`shiden-music`).

## Tata letak

- Satu kolom di tengah, lebar maksimal `max-w-2xl`, nyaman dibuka di HP.
- **Layar pembuka**: lihat bagian Layar pembuka. Header, kartu, dan footer baru tampil setelah tombol mulai ditekan.
- **Header**: ikon `zap` + logo SHIDEN 紫電 di kiri, tagline Pixelify Sans 16 px teks sekunder di bawahnya: *"Lihat wujud asli sebuah pesan sebelum kamu klik."* Watermark kanji vertikal di kanan.
- **Kartu input**: jendela pixel `PERIKSA PESAN` dengan tab Teks / Link / IP / Subdomain / Decode / Screenshot / Email, area input, tombol utama "Periksa".
- **Kartu hasil**: jendela pixel `HASIL` berisi label status, bar skor bersegmen, ringkasan AI, daftar alasan, dan saran tindakan.
- **Mode Teknis**: di bawah kartu hasil, tertutup secara default.
- **Footer**: disclaimer singkat dan atribusi sumber data, teks sekunder 16 px.

## Layar pembuka

Layar penuh yang muncul sekali per sesi browser sebelum alat utama.

- Isi, rata tengah vertikal dan horizontal: ikon `zap` 48 px, judul `SHIDEN` (Silkscreen 700, 64 px di HP, 96 px mulai lebar `sm`), kanji `紫電` (DotGothic16 32 px, ungu terang), tagline Pixelify Sans 16 px teks sekunder, lalu tombol utama mulai: `MULAI` di bahasa Indonesia, `PLAY` di bahasa Inggris.
- Ukuran judul 64 px dan 96 px adalah pengecualian dari tabel tipografi, khusus layar ini. Keduanya kelipatan 32 px supaya pixel huruf tetap kotak.
- Tombol mulai memakai gaya tombol utama "Periksa" (`.px-box .px-btn`, glow pixel saat hover dan fokus), lebar 192 px. Tombol langsung mendapat fokus, jadi Enter juga bisa dipakai.
- Setelah tombol mulai ditekan, layar pembuka hilang, alat utama tampil, dan fokus pindah ke tab yang aktif. Penanda disimpan di `sessionStorage`, jadi reload dan kembali dari halaman hasil langsung ke alat utama. Tab atau jendela baru menampilkan layar pembuka lagi.
- Di bawah tombol mulai ada tombol sekunder `OPSI` / `OPTIONS` (lebar 192 px, latar `#13111C`, border `#2A2438`, teks ungu terang). Menekannya mengganti tombol Mulai dan Opsi dengan panel Opsi (`.px-box`, lebar 288 px) berisi pilihan bahasa, tombol musik, dan tombol `KEMBALI` untuk menutup panel. Pilihan bahasa: dua kotak `ID` dan `ENG` (Silkscreen 16 px, border 4 px). Di dalam tiap kotak, di kiri teks, ada bendera pixel 40×24 px (grid 10×6, 1 unit = 4 px). `ID`: merah di atas, putih di bawah. `ENG`: bendera Inggris (salib merah di atas putih). Merah memakai `#F87171` dan putih `#F4F4F5` dari palet, tanpa hex baru. Bahasa yang aktif berlatar ungu utama dengan border ungu terang; yang tidak aktif berlatar `#13111C` dengan border `#2A2438`. Mengganti bahasa dari panel Opsi membuka panel itu lagi di bahasa baru.
- Pilihan bahasa disimpan di cookie `lang` selama 1 tahun. Semua teks antarmuka ada di `app/i18n.py`, bahasa Indonesia sebagai bawaan.
- Tanpa JavaScript, layar pembuka tidak muncul dan alat utama langsung tampil.
- **Tombol Kembali**: di header alat utama, sebelah kanan logo. Tombol sekunder (`.px-box .px-btn`, latar `#13111C`, border `#2A2438`, teks ungu terang) berisi ikon `arrow-left` 24 px dan teks `KEMBALI` / `BACK`. Di HP hanya ikonnya yang tampil, teksnya tetap terbaca screen reader. Menekannya menghapus penanda sesi dan kembali ke layar pembuka dengan fokus di tombol mulai. Tanpa JavaScript tombol ini disembunyikan.
- Tidak ada animasi berkedip, teks "PRESS START", atau efek game lain. Satu-satunya unsur bernuansa game adalah kata `PLAY` di versi bahasa Inggris.

## Larangan desain "AI slop"

Tampilan Shiden harus terasa dirancang manusia dengan selera, bukan template generik hasil AI. Aturan di bawah ini **wajib**, bukan saran.

Visual yang dilarang:

- Gradient apa pun di latar, kartu, tombol, atau teks. Pixel art memakai warna solid per blok.
- Teks gradient (`bg-clip-text`) untuk judul atau logo.
- Glassmorphism: `backdrop-blur`, kartu transparan berkabut, atau efek kaca.
- Blur dalam bentuk apa pun: `blur()`, `box-shadow` dengan nilai blur, `drop-shadow` halus. Semua bayangan dan glow tanpa blur.
- Blob atau lingkaran warna-warni yang melayang di latar.
- Glow di mana-mana. Glow pixel hanya boleh di tombol utama dan input yang sedang fokus.
- Bayangan berlapis atau bayangan offset di kartu. Kartu dipisahkan dengan border `#2A2438`. Efek 3D (`.px-btn`) hanya untuk tombol.
- Sudut membulat (`rounded-*` selain `rounded-none`). Sudut kartu dan tombol memakai takik pixel `.px-box`, input memakai sudut siku.
- Ukuran, border, atau jarak yang bukan kelipatan 4 px. Garis 1 px, 2 px, atau 3 px merusak grid pixel.
- Mencampur gaya: ikon garis halus (Lucide, Heroicons), font halus, atau ilustrasi vektor mulus di samping elemen pixel.
- Emoji di antarmuka web, termasuk ✨🚀🔒🛡️. Ikon hanya dari Pixelarticons.
- Ikon sparkles atau bintang untuk menandai "AI".
- Badge "Powered by AI", "AI-Driven", atau "Next-Gen".
- Klise game: hati/nyawa, koin, "LEVEL UP", "GAME OVER", "PRESS START", karakter atau maskot pixel. Shiden memakai gaya pixel, bukan tema game. Pengecualian: tombol `PLAY` di layar pembuka versi bahasa Inggris, dan suara chiptune (lihat bagian Suara).
- Tombol jendela palsu (minimize/maximize/close) yang tidak berfungsi.

Struktur halaman yang dilarang:

- Landing page dengan hero besar, tiga kartu fitur berikon, testimoni, dan bagian FAQ. Halaman utama Shiden adalah alatnya: selain layar pembuka sekali per sesi, form input langsung terlihat tanpa perlu scroll.
- Statistik palsu seperti "10.000+ pesan diperiksa" atau "99% akurat".
- Testimoni, logo partner, atau nama pengguna karangan.
- Semua elemen diratakan ke tengah. Teks isi rata kiri; yang di tengah hanya logo, label status, dan isi layar pembuka.

Teks yang dilarang:

- Kata pemasaran kosong: "revolusioner", "canggih", "seamless", "unlock", "supercharge", "next-level", "didukung kecerdasan buatan mutakhir".
- Kalimat pembuka generik seperti "Lindungi dirimu di era digital".
- Teks placeholder atau lorem ipsum di versi yang di-commit.

Teks ditulis dalam bahasa Indonesia sehari-hari yang pendek dan jelas, dan versi bahasa Inggrisnya sama pendek dan jelasnya. Contoh: "Tempel pesan yang mencurigakan", "Periksa", "Jangan klik link ini", "Blokir nomornya".

Yang membuat tampilannya terasa dirancang:

- Hierarki dibangun dari ukuran dan ketebalan huruf, bukan dari warna-warni.
- Skala jarak konsisten: kelipatan 4 px (`p-4`, `gap-6`, `mt-8`), tidak ada angka acak.
- Maksimal tiga ukuran teks di satu layar, selain logo: 16 px, 24 px, dan 32 px (VT323 20 px dihitung setara 16 px).
- Ungu dipakai hemat: satu tombol utama, tab aktif, bilah judul kartu, dan aksen kecil. Sebagian besar layar tetap hitam dan abu-abu.
- Data teknis ditampilkan rapi seperti alat SOC: font VT323, tabel rata kiri, label kecil kapital Silkscreen.
- Setiap elemen harus punya fungsi. Kalau dihapus tanpa ada yang hilang, berarti memang tidak perlu ada.

Pemeriksaan sebelum fase yang menyentuh tampilan dianggap selesai: ambil screenshot halaman di lebar 390 px (HP) dan 1280 px (laptop), lalu periksa satu per satu terhadap daftar larangan di atas. Perbesar screenshot 200% dan pastikan tepi huruf, ikon, dan sudut tetap kotak tajam, tidak buram. Semua pelanggaran diperbaiki dulu.
