# Design system — Jagomat

Rujukan desain tunggal untuk UI Jagomat. Isinya **kontrak yang berlaku sekarang**.
Catatan bertanggal dan alasan keputusan lama ada di
[riwayat design system](design-system-history.md).

## Sumber kebenaran

| Pertanyaan | Sumber |
| --- | --- |
| Nilai warna, ukuran, jarak, bayangan | `mesin/design_tokens.py` (`T.*`) |
| Token mana untuk peran apa di permukaan tertentu | `mesin/design_roles.py` (`peta_peran()`), dijaga `test_design_roles.py` |
| Melihat token, kontras, dan komponen ter-render | Katalog hidup `scripts/design_catalog.py` (lihat [Katalog](#katalog-hidup)) |
| Token untuk alat desain (Figma/Tokens Studio, VectorCraft, Canva) | `scripts/design_tokens_export.py` → `tokens.json` gaya DTCG + `tokens.css`, salinan baca (lihat [Ekspor token](#ekspor-token)) |
| Aturan pakai, komponen, keputusan | Dokumen ini |
| Bukti audit dan batas perangkat | [Audit UI lintas halaman](ui-consistency-audit.md), [audit admin](admin-ui-audit.md) |
| Alasan lama | [Riwayat](design-system-history.md), [keputusan redesain admin](redesign-decisions.md) |
| Mockup | `docs/mockup/` (canvas profil/ruang guru 19 Okt 2026), arsip lokal `../riset/referensi/desain-ui/` (PNG Agustus, pilot Figma 25 Sep) |

Urutan otoritas: **kode/DOM ter-render → dokumen ini → mockup**. Mockup adalah
acuan desain, bukan runtime dan bukan bukti aksesibilitas. Perubahan UI tetap
dirender dengan data sintetis sebelum diterima.

## Prinsip

1. **JS terbatas per kasus** (revisi 10 Nov 2026; sebelumnya Zero-JS default).
   HTML native (`<details>`, form, tautan GET) tetap pilihan pertama. JS hanya
   untuk kasus yang dicatat dan disetujui di `CLAUDE.md`, berhash CSP, dengan
   fallback native utuh.
2. **Satu aksi, satu entry point.** CTA atau form ganda untuk aksi yang sama adalah bug.
3. **Makna selalu berteks.** Ikon dan warna mendukung, tidak menggantikan label aksi
   atau status (status/badge selalu punya teks).
4. **Terbaca dewasa.** Teks informatif minimal 14px; input teks 16px; target sentuh
   minimal 44px.
5. **Hanya token.** Tidak ada hex/RGB literal di CSS modul lain (dijaga
   `test_ui_tokens.py`). Nilai baru masuk `design_tokens.py` dulu.
6. **Satu fondasi Jagomat.** Admin, keluarga, dan murid berbagi token warna terang,
   skala tipe/jarak/radius serta ukuran kontrol. Varian layout boleh berbeda sesuai
   tugas; adapter tema gelap bukan design system kedua.
7. **Sisi murid netral.** Anak hanya melihat tahap netral: tanpa kode diagnosis,
   label kelemahan, kunci, malrule, atau alasan internal.

## Permukaan

| Permukaan | Rute contoh | Stylesheet utama | Token warna | Wadah isi |
| --- | --- | --- | --- | --- |
| Publik | `/`, `/masuk`, `/daftar`, legal, riset publik | `style_stitch.GAYA_STITCH`, `landing.py`, `competitive_research.py` | Dasar hangat | `LEBAR_LANDING` 75rem (landing), `LEBAR_KONTEN` 46rem |
| Ruang guru | `/guru` | `GAYA_STITCH` (`.guru-beranda-st`) | `ANAK_*` + dasar | Isi 46rem di tengah wadah topbar 60rem, kartu satu kolom |
| Profil anak | `/anak/<id>` empat tab, laporan lama | `GAYA_STITCH` + `GAYA_PROFIL` + `child_style.GAYA_ANAK` | `ANAK_*` | `ANAK_LEBAR` 60rem isi, gutter 32/16px |
| Akun | `/akun`, `/persetujuan` (tinjau), Data Pendamping | `account_style.GAYA_AKUN` (`.akun-editorial-st`) | Dasar hangat | 60rem dua kolom (turun dari 72rem, 22 Nov 2026); 46rem (`.akun-sempit-st`) |
| Tinjauan, cetak, lampiran | sesi guru, lampiran foto | `CSS_SESI`, `teacher_style.GAYA_GURU` | Dasar + `KODE_*` | Isi 60rem (= wadah topbar; gutter di luar 60rem) |
| Laporan orang tua, Mode Lomba | `/anak/<id>/laporan-ortu`, `/anak/<id>/lomba` | `GAYA_STITCH` (`.bagikan-editorial-st`) | Dasar hangat | Isi 46rem di tengah wadah topbar 60rem |
| Pendamping | panel inline, kelola | `assistant_style.GAYA_PENDAMPING` | Dasar hangat | Panel penuh di HP |
| Murid | `/murid`, pengerjaan | `GAYA_STITCH` | Dasar hangat | Mobile-first, kolom 46rem di desktop |
| Lembar | `/lembar/<id>`, penilaian | `screen_style.GAYA_LAYAR`, `print_style.GAYA_CETAK` | Dasar + `LEMBAR_AKSEN` beku (layar), `CETAK_*` (kertas) | A4 |
| Admin | `/admin/...` | `admin_style.GAYA_ADMIN` | Dasar hangat + alias profil lewat `ADMIN_*` (adapter tema) | Sidebar 256px, kanvas fluida; form pendek maks. 46rem |

Topbar semua permukaan guru (ruang guru, profil anak, akun, tinjauan, laporan, lomba) satu wadah:
`LEBAR_SHELL_GURU` 60rem ditambah gutter `ANAK_GUTTER` 32px (16px di bawah `ANAK_BATAS_HP`),
diatur `shell_guru_style.GAYA_SHELL_GURU` lewat kelas `shell-guru-st` yang dipasang
`teacher_shell.kelas_shell()`. Posisi logo dan kontrol akun identik di semua rute; kolom isi yang
lebih sempit diletakkan di tengah (`> :not(.st-topbar)`). Guard: `test_shell_guru_selaras.py`.

Font: `FONT_HEADLINE` (Plus Jakarta Sans) dan `FONT_BODY` (Be Vietnam Pro). Diputuskan
pemilik 22 Nov 2026: semua halaman guru, termasuk yang privat (`privat=True` pada
`teacher_shell._halaman` atau `_halaman_stitch`), memakai font merek yang disajikan
same-origin dari `/aset/` (TTF berversi, daftar tunggal di `font_lokal.BERKAS_FONT`,
terdaftar di `brand.ASET`, `@font-face` disisipkan shell guru). Halaman privat tidak
memuat aset pihak ketiga sama sekali; Material Symbols tetap dari Google Fonts hanya di
halaman guru nonprivat. Publik, murid, dan lampiran masih memakai Google Fonts; Admin
tidak memuat webfont. `FONT_CETAK` khusus A4. CSP halaman guru privat memberi `font-src
'self'` (beranda guru: `'self' https://fonts.gstatic.com` untuk ikon). Mengganti isi
berkas font berarti menaikkan versi nama berkas (rute `/aset/` immutable). Jangan
menambah atau menghapus sumber font tanpa memeriksa CSP halaman yang bersangkutan.

## Warna

### Keluarga palet

**Dasar hangat** (publik, akun, tinjauan, Pendamping, murid, lembar layar):

| Token | Nilai | Peran |
| --- | --- | --- |
| `LATAR_MURID` | #FFF8EE | Latar halaman (cream) |
| `LATAR_KARTU` | #fff | Permukaan kartu |
| `TEKS_UTAMA` / `TEKS_JUDUL` | #111 / #16213e | Badan / judul |
| `TEKS_SUBTLE` / `TEKS_VARIAN` | #555 / #3d4949 | Teks sekunder |
| `BORDER_VARIAN` / `BORDER_HALUS` | #bcc9c8 / #d5d8de | Garis kartu dan pemisah (dekoratif, bukan batas kontrol) |
| `BORDER_KONTROL` | #7b8786 | Batas input, select, textarea (≥3:1 di putih dan cream) |
| `AKSEN_MURID_UTAMA` / `_KORAL` / `_AMBER` | #0FA3A3 / #FF6B5B / #FFB020 | Aksen **grafis**: border, ilustrasi, latar dengan teks gelap |
| `AKSEN_TEAL_TUA` / `AKSEN_KORAL_TUA` | #0F6B64 / #cc3f2b | Aksen **berteks**: tautan, teks status, tombol solid berteks putih |
| `AKSEN_TEAL_HOVER` / `AKSEN_KORAL_HOVER` | #0A4F4A / #ba3c2d | Hover tombol solid (lebih gelap) |
| `FOKUS_AKSEN` | = `AKSEN_TEAL_TUA` | Cincin fokus, border fokus input, hover kartu (≥3:1 di cream) |
| `LATAR_GALAT` / `TEKS_GALAT` | #fdecea / #93352b | Galat |
| `LATAR_TERSIMPAN` / `TEKS_TERSIMPAN` | #e8f6ec / #14532d | Sukses/tersimpan |

**Profil anak dan ruang guru** memakai `ANAK_*`: teks `ANAK_TEKS` (= `TEKS_JUDUL`),
aksen `ANAK_AKSEN` (= `AKSEN_TEAL_TUA`), garis kartu `ANAK_BORDER`, serta chip nada
`ANAK_PERHATIAN_*`, `ANAK_BAIK_*`, `ANAK_NETRAL_*`, `ANAK_INFO_*`. Batas kontrol
memakai `BORDER_KONTROL` yang sama dengan permukaan lain. Aksi utama profil memakai
teal, bukan coral.

**Satu teal berteks.** Sejak 25 Okt 2026 seluruh permukaan keluarga memakai satu teal
teks-aman, #0F6B64 dari mockup profil 19 Okt (6,0:1 di cream). Sebelumnya #0a7d7d
(tombol profil, tautan) dan #0F6B64 (pil, disclosure) tampil berdampingan di halaman
yang sama. Teal yang tersisa punya peran berbeda dan memang dibedakan:
`AKSEN_MURID_UTAMA` #0FA3A3 untuk grafis/border terang, `AKSEN_TEAL_HOVER` #0A4F4A
untuk hover, tema gelap admin yang memerlukan pasangan kontras berbeda, dan
`LEMBAR_AKSEN` #0a7d7d yang dibekukan pada lembar (lihat di bawah). Duplikat satu
peran ditulis sebagai alias eksplisit (`STATUS_*`, `ANAK_TEKS`, `ANAK_AKSEN*`,
`ANAK_BAIK_TEKS`, `ANAK_HEADER_AVATAR_TEKS`, `BORDER_KUAT`, `TEKS_REVIEW`, dan
lain-lain), bukan hex kembar.

**Lembar dibekukan.** HTML lembar latihan (`teacher_print_pages.halaman_lembar`, CSS
`screen_style.GAYA_LAYAR`) wajib identik byte-per-byte antara writer dan image
recovery yang dipin (`test_question_release.py`, gate rilis question pair). Karena itu
lembar memakai `LEMBAR_AKSEN`/`BORDER_CORET` sendiri dan tidak ikut restyle layar.
Mengubah gaya lembar hanya bersama pembaruan pasangan recovery menurut
[runbook rilis](production-release.md).

**Mode gelap Panel Anak (17 Des 2026)** mengikuti `prefers-color-scheme` perangkat secara bawaan, dengan palet Laut Malam `MALAM_*`. Cakupan: Latihan Harian dan Ulangi soal salah (`harian_gelap`), beranda murid
`/murid` (`beranda_gelap`), lembar tugas, Tugas terkirim, dan Paket selesai (`tugas_gelap`), serta Latihan Lomba sisi
anak termasuk Latihan Belajar dan hasil (`lomba_gelap`). Lapisan bersama (latar, topbar, fokus) ada di `gelap_dasar`.
Tiap gaya gelap satu blok media, dimuat paling akhir, dan hanya mengganti warna. Pilihan biasa, terpilih, dan fokus
keyboard dibedakan lebih dari satu isyarat (fokus amber `MALAM_FOKUS`, terpilih teal `MALAM_AKSEN`). Diagram SVG
bertinta gelap diberi alas terang `MALAM_ALAS_DIAGRAM`, bukan `filter`. Aturan halaman hasil lomba (`hl-*`) hanya
dimuat halaman hasil anak supaya layar soal tetap bebas nama kelas hasil; halaman guru tidak bermode gelap. Belum
bermode gelap: layar kerja sesi dari Guru (`/murid/kerjakan`), halaman orang tua, dan halaman masuk.

**Pilihan tampilan anak (18 Des 2026):** beranda `/murid` punya kontrol "Tampilan" di bagian paling bawah: Ikut HP
(bawaan), Terang, Gelap (`tema_anak.kontrol`; gaya `GAYA_KONTROL` + pasangan gelapnya lewat `gelap_dasar.media`).
Pilihan disimpan di kuki `jagomat_tema` lewat `POST /murid/tampilan` (tanpa DB). Untuk setiap respons berjalur
`/murid`, `web.terapkan_tema_anak_ke_respons` menukar `MEDIA_GELAP` di `<head>` menjadi `@media screen` (Gelap) atau
`@media not all` (Terang); `<body>` tidak disentuh, dan halaman admin/guru tidak berubah walau kuki terpasang.

**Kontras mode terang Latihan Harian (17 Des 2026):** bingkai pilihan jawaban dan baris kelas
memakai `BORDER_KONTROL` (≥ 3:1 terhadap latar krem), bingkai benar/salah memakai warna teks
statusnya (`ANAK_BAIK_TEKS`, `TEKS_GALAT`), tombol teal berteks putih memakai `AKSEN_TEAL_TUA`,
dan baris Jagoan Plus yang nonaktif diredupkan sebatas teksnya tetap ≥ 4,5:1. Dijaga
`test_harian_kontras.py`.

**Admin adalah varian layout dari fondasi yang sama**, bukan palet atau skala
komponen terpisah. Seluruh `ADMIN_*_CERAH` adalah alias token dasar/profil: cream
`LATAR_MURID`, kartu `LATAR_KARTU`, teal `AKSEN_TEAL_TUA`, batas `BORDER_KONTROL`,
dan status bersama. `ADMIN_*`/`--admin-*` hanya adapter tema agar gelap tetap terbaca;
garis pil filter memakai adapter `ADMIN_BORDER_PIL` (terang = `ANAK_BORDER_PIL`).
Tema Sistem mengikuti `prefers-color-scheme`; Terang/Gelap tetap cookie `HttpOnly`
server-side (`data-tema`). Tidak ada skala `ADMIN_UKURAN_*` atau `ADMIN_RADIUS*`.
Logo sidebar dan header HP memakai `brand.mark()` lokal yang sama; hanya satu
logo terlihat pada tiap viewport. CSS shell admin tetap tersekop; tidak memuat webfont.

**Cetak** memakai `CETAK_*` (tinta hitam, garis abu, tanpa latar berwarna) agar
tema layar tidak mengubah kertas.

**Status dan diagnosis:** `STATUS_KUAT/LEMAH/SALAH` untuk grafik tren;
`KODE_*_BG/_TEKS` untuk pill kode B/K/H/E/T/N di tinjauan guru (pill tinjauan B dan T
memakai teks `TEKS_JUDUL` di atas latar kodenya; pill lama `.kode.*` memakai
`KODE_*_TEKS`). Pill kode tidak pernah tampil di sisi murid.

### Aturan kontras

| Pemakaian | Minimum |
| --- | --- |
| Teks normal | 4,5:1 |
| Teks besar (≥24px, atau ≥18,66px tebal) | 3:1 |
| Batas kontrol (input, select, checkbox) terhadap latar sekitarnya | 3:1 |
| Indikator fokus | 3:1 |
| Grafis yang membawa informasi | 3:1 |

Aksen terang (`AKSEN_MURID_*`, `STATUS_*`) tidak dipakai sebagai warna teks atau
latar teks putih; versi berteksnya `AKSEN_TEAL_TUA`, `AKSEN_KORAL_TUA`,
`AKSEN_AMBER_TUA` #815600. `test_design_roles.py` memindai semua CSS dan hanya
mengizinkan daftar beralasan `design_roles.AKSEN_TERANG_DIIZINKAN` (amber di atas latar
navy, ikon dekoratif, glyph ikon, lembar beku). Rasio dihitung dengan luminansi relatif
sRGB (WCAG), bukan selisih hex.

### Peta peran

`design_roles.py` memetakan **peran semantik** ke nama token untuk tiap permukaan:
`dasar`, `profil` (profil anak dan ruang guru), `murid` (pengerjaan), `tinjauan`
(pill kode, nomor, jejak), `admin_cerah`, `admin_gelap`, `cetak`. Setiap entri menunjuk
aturan CSS nyata (modul, konstanta, selektor, properti). `test_design_roles.py` menukar
token di namespace terisolasi untuk membuktikan token itu mencapai aturan tersebut
(untuk admin juga bahwa nilai tema dipasang di blok `data-tema` yang benar), menjaga
satu peran = satu token per permukaan, lalu menghitung kontras pasangan yang tampil
bersama. Pemeriksaan hanya mencakup assignment pertama tiap konstanta CSS; blok `+=`
sesudahnya (mis. `GAYA_TEKS_MIN`) tidak dipetakan. Modul ini rujukan dan guard, bukan
dependensi runtime.

| Peran | dasar | profil | admin (cerah) |
| --- | --- | --- | --- |
| `latar_halaman` | `LATAR_MURID` | `LATAR_MURID` | `ADMIN_LATAR_CERAH` |
| `latar_kartu` | `LATAR_KARTU` | `LATAR_KARTU` | `ADMIN_PERMUKAAN_CERAH` |
| `teks_utama` | `TEKS_UTAMA` | `ANAK_TEKS` | `ADMIN_TEKS_CERAH` |
| `tautan` | `AKSEN_TEAL_TUA` | `ANAK_AKSEN` | — |
| `aksi_utama` / `teks_aksi` | `AKSEN_KORAL_TUA` / `TEKS_PUTIH` | `AKSEN_TEAL_TUA` / `TEKS_PUTIH` | `ADMIN_AKSEN_CERAH` / `ADMIN_PERMUKAAN_CERAH` |
| `batas_kontrol` | `BORDER_KONTROL` | `BORDER_KONTROL` | `ADMIN_BORDER_KUAT_CERAH` |
| `fokus` | `FOKUS_AKSEN` (= `AKSEN_TEAL_TUA`) | `AKSEN_TEAL_TUA` | `ADMIN_AKSEN_CERAH` (= `AKSEN_TEAL_TUA`) |

Keputusan pemilik 22 Nov 2026: semua permukaan **guru** (ruang guru, profil anak, akun, tinjauan
sesi `/sesi/<id>`, laporan, lomba) memakai `aksi_utama` teal; koral hanya untuk publik dan murid.
Tombol simpan/konfirmasi tinjauan sesi (`.koreksi-simpan-st`) dan `.panduan-rencana-st` mengikuti ini.

Peta lengkap (badge, chip, pill kode, galat/sukses) dibaca lewat
`design_roles.peta_peran("<permukaan>")`. Komponen baru yang memperkenalkan pasangan
warna teks/latar atau batas kontrol menambahkan pasangannya ke `design_roles.py`.

`PENGECUALIAN` mencatat pasangan yang sengaja ditunda beserta alasannya; test menuntut
daftar itu sama persis dengan kegagalan nyata. **Saat ini kosong**: sepuluh kegagalan
yang ditemukan saat peta dibuat (garis input 1,7:1, cincin fokus 2,9:1 di cream, badge
teks putih di teal/coral terang, tautan publik teal terang, select profil 2,1:1, pill
kode lama B/T dan teks kunci) diperbaiki 25 Okt 2026, dan test regresi memastikan nilai
lama itu merah lagi bila dikembalikan.

## Tipografi

| Peran | Token | Nilai | Pakai untuk |
| --- | --- | --- | --- |
| Judul halaman dewasa | `UKURAN_JUDUL_DEWASA` | clamp 22–26px | h1 ruang guru, akun, laporan, Pendamping |
| Judul bagian dewasa | `UKURAN_BAGIAN_DEWASA` | 18px | h2 dan judul kartu |
| Angka statistik | `UKURAN_ANGKA_DEWASA` | 24px | Statistik, peta laporan, nominal |
| Angka funnel | `UKURAN_ANGKA_FUNNEL` / `UKURAN_ANGKA_FUNNEL_HP` | 41,6 / 36px | Harga dan skor besar di halaman funnel publik |
| Badan | `UKURAN_BADAN_LAYAR` | 16px | Body dan semua input teks |
| Bantuan | `UKURAN_TEKS_BANTUAN` | 14,4px | Petunjuk dan teks bantuan |
| Label | `UKURAN_TEKS_LABEL` | 14px | Label, chip, metadata informatif; **batas bawah teks informatif** |
| Catatan | `UKURAN_TEKS_CATATAN` | 13px | Eyebrow kapital dekoratif saja |
| Meta | `UKURAN_TEKS_META` | 12px | Warisan; jangan dipakai untuk informasi baru |
| Judul Stitch | `UKURAN_JUDUL_STITCH` / `UKURAN_BAGIAN_STITCH` | 28 / 20px | `h1.st`/`h2.st` publik, murid, judul halaman anak |
| Admin | Skala dewasa yang sama | Judul 22–26 / isi 16 / statistik 24px | Tidak punya skala tersendiri |
| Cetak | `UKURAN_BADAN_CETAK` | 10,5pt | Lembar A4 |

`LINE_HEIGHT` 1,55 untuk badan. Judul anak/murid dan landing memakai skala Stitch
sendiri karena audiensnya berbeda. `GAYA_TEKS_MIN` di `style_stitch.py` menaikkan teks
informatif yang diketahui ke 14px secara tersekop. Ukuran relatif (`em`, `%`) dan
`clamp()` boleh untuk konteks komponen; nilai rem/px baru harus salah satu ukuran skala.

**Ratchet skala tipe.** Per 25 Okt 2026, 293 dari 444 deklarasi ukuran huruf literal
rem/px (`font-size` dan shorthand `font:`) di dalam string Python berada di luar skala
(terbanyak `style_stitch.py` 198, `teacher_style.py` 29, `screen_style.py` 14).
`test_type_scale.py` mengunci jumlah per berkas: literal di luar skala tidak boleh
bertambah, dan setiap pengurangan wajib menurunkan `BATAS`.
Menyamakan sisa literal itu ke skala adalah perubahan visual dan dikerjakan bertahap
per permukaan dengan render, bukan sapuan massal. Admin kini tanpa literal ukuran
font dan radius; tujuh penyimpangan tipenya sudah dihapus. Dua judul promosi40px
non-admin tetap dalam cakupan ratchet lama agar restyle admin tidak mengubahnya.
Per 1 Nov 2026 tersisa 265 (`style_stitch.py` 194, `teacher_style.py` 29, `screen_style.py`
14, `attachments.py` 10). Permukaan profil (`child_*`) sudah disamakan dengan aturan
**teks informatif dibulatkan ke atas, tidak pernah mengecil**: 15px → 16px, 17px → 18px,
judul 22px → `UKURAN_JUDUL_DEWASA`. Sisa yang sengaja dipertahankan: judul Latihan 26px
(mockup 19 Okt, dikunci test) dan angka statistik 32px (anak tangga di bawahnya
mengecilkan angka).

## Jarak, radius, wadah, breakpoint

| Jarak | `SP_1` | `SP_2` | `SP_3` | `SP_4` | `SP_5` | `SP_6` | `SP_7` | `SP_8` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Nilai | 4px | 8px | 12px | 16px | 24px | 32px | 48px | 64px |

Pakai `SP_*` hanya bila nilainya persis sama; jangan membulatkan nilai lain atau
mengikat tinggi/font ke skala jarak.

| Radius | Nilai | Pakai untuk |
| --- | --- | --- |
| `RADIUS_KARTU_BESAR` | 22px | Kartu konten utama |
| `RADIUS_KARTU` | 12px | Menu dropdown, banner peringatan, kartu kecil |
| `RADIUS_SEDANG` | 10px | Tombol dan input Stitch; semua kontrol tombol keluarga dan admin (termasuk tautan bergaya tombol dan summary Kelola) |
| `RADIUS_KECIL` | 8px | Catatan, input kecil |
| `RADIUS_PIL` / `RADIUS_BULAT` | 999px / 50% | Chip, pill / nomor bulat |

Admin memakai radius bersama: kartu utama22px, kartu layanan/menu12px, kontrol10px,
dan pil999px; tidak ada token radius khusus admin.

Breakpoint: `BATAS_HP` 30rem, `BATAS_KOLOM_BACA` 46rem, `BATAS_TABLET` 48rem,
`MULAI_DESKTOP` 64rem, `ANAK_BATAS_HP` 43,75rem; admin memakai ≤820px lokal. Kondisi
`@media` memakai interpolasi Python, bukan `var()`. Breakpoint khusus komponen boleh
tetap lokal.

Bayangan memakai deklarasi utuh `BAYANGAN_*`; varian yang ada sengaja tidak
disamakan. Gerak memakai `DURASI_CEPAT` dan `DURASI_STANDAR`, hanya di layar, dan
harus mati saat cetak serta `prefers-reduced-motion`.

## Ukuran kontrol dan target sentuh

| Token | Nilai | Pakai untuk |
| --- | --- | --- |
| `TINGGI_CTA` | 52px | CTA utama halaman |
| `TINGGI_KONTROL` | 48px | Tombol form, input teks, select, textarea, input berkas di keluarga/murid/admin |
| `TARGET_SENTUH` | 44px | Tautan, `summary`, chip/pill, nav, baris daftar, label centang, tombol ikon inset (mata sandi), tombol kecil, topbar |

`TINGGI_KONTROL` dipakai tombol dan input form di Stitch, akun, profil (filter, pilihan
isi, select Latihan), rentang tanggal laporan, langganan, lampiran (input dan baca
ulang), tombol halaman kelola Pendamping (`GAYA_PENDAMPING`), serta input/select/
textarea dasar `GAYA_GURU` yang tidak ditimpa aturan lebih spesifik. Tab profil juga
48px. Pengecualian yang disengaja tetap 44px:

- topbar/header dan tombol di dalamnya (harus muat `height: 44px`), termasuk tombol
  Keluar di kepala Akun;
- tombol bar Simpan tinjauan/Konfirmasi hasil di tinjauan editorial (versi dasar
  `.koreksi-simpan-st button` 48px) dan tombol ringkas/lewati di kartu tinjauan;
- tombol panel Pendamping inline (`.pendamping-inline button`), tombol kirim bulat
  Pendamping, `.tombol-kecil-st`, dan `.tombol-mata` (inset);
- tombol sekunder ringkas yang juga dipakai sebagai tautan: `.kerja-btn-sekunder-st`
  (halaman murid) dan tombol kelola tautan `.aksi-bagikan-st button` (profil);
- nav, tautan tabel, disclosure, tombol mata sandi dan kontrol topbar admin.

Form/input/tombol aksi/tab admin mengikuti `TINGGI_KONTROL`48px; pil filter 44px
seperti keluarga. Satu aksi utama (solid) per kartu; Cari/Terapkan/Saring, pager dan
aksi pendamping selalu Tombol sekunder (dijaga `test_admin_komponen_konsisten.py`
lewat render dan pindai sumber). Form akun/siswa/bulk pendek memakai
`.admin-form-pendek` dengan `LEBAR_KONTEN`46rem; field sandi konfirmasi selebar
kolomnya, maksimal 46rem. Daftar/tabel tetap kanvas fluida. Pencarian privat tetap
POST, form dan guard server tidak diubah oleh presentasi.

Ikon Info ⓘ berdiameter 18px dengan area sentuh 44px.

## Fokus dan state

- Fokus keyboard: `:focus-visible` dengan `outline: {T.TEBAL_FOKUS} solid <aksen>`,
  offset 2px. Jangan `outline: 0` tanpa pengganti yang sama jelasnya.
- Hover tombol solid memakai token `*_HOVER`; tombol berlatar terang memakai
  `LATAR_ELEVASI` atau `filter: brightness` (alasan di riwayat, Penerapan keempat).
- Disabled/read-only tetap terbaca; panel tersembunyi tidak men-disable field
  kecuali fieldset nonaktif `disabled hidden`.
- Galat berbeda dari sukses (warna **dan** teks). Konflik/basi menyediakan jalan
  pulih (tautan GET), bukan kiriman ulang diam-diam.
- Aksi destruktif memakai `confirm()` yang menyebut konsekuensi persis; handler POST
  tetap menegakkan invariant.

## Komponen

| Komponen | Kelas / helper | CSS | Aturan inti |
| --- | --- | --- | --- |
| Kartu | `.st-kartu` | `style_stitch.py` | Putih, `BORDER_VARIAN`, radius 22px, hover border aksen |
| Tombol utama | `.st-tombol-coral`, `a.tombol-coral` | `style_stitch.py` | `AKSEN_KORAL_TUA` berteks putih, hover `AKSEN_KORAL_HOVER`, tinggi 48px |
| Tombol sekunder | `.admin-tombol-sekunder`, `.admin-tautan`, `.admin-antrean-cta`; keluarga `.guru-tambah-st`, `.akun-tombol-garis-st`, Keluar dan Kelola Akun | `admin_style.py`, `style_stitch.py`, `account_style.py` | Latar permukaan, garis teal, radius 10px, hover `ANAK_AKSEN_LATAR`; untuk aksi pendamping (Cari, Terapkan, pager, Tinjau) di samping satu aksi utama |
| CTA rencana | `.rencana-cta-utama-st` | `style_stitch.py`, `child_beranda_style.py`, `profile_workspace.py` | Satu per halaman; 52px (`TINGGI_CTA`), 48px di beranda profil (`profile_workspace.py`); di profil teal |
| Input teks | `.st-input` | `style_stitch.py` | 16px, 48px, fokus border + ring aksen |
| Dropdown | `<select>` native | `form_style.GAYA_SELECT` | Chevron CSS 16px dari kanan, padding kanan 48px; wujud dasar `:where()` (specificity 0): tinggi 44px, garis `BORDER_KONTROL`, `RADIUS_SEDANG`, fokus `FOKUS_AKSEN`; warna lewat `--select-latar/-teks/-garis/-fokus` (admin memetakannya ke tema). Gaya lokal tetap menang; `multiple`/forced-colors tetap native |
| Pilihan pendek (pil) | `kontrol_pil.pil()` → `fieldset.pil-grup` + `label.pil` | `form_style.GAYA_PIL` | Radio native tak terlihat menutupi label; 2–6 pilihan tetap berlabel pendek, tampil sekaligus. Tepat satu `checked` = nilai bawaan select lama (kecuali `tanpa_pilihan_awal` untuk wajib-pilih). Chip `pil-tanda` untuk catatan kecil (mis. hampir habis): selalu satu baris, turun ke bawah label bila tidak muat |
| Kartu radio | `kontrol_pil.kartu_radio()` | `form_style.GAYA_PIL` | Pilihan berlabel panjang atau perlu penjelasan (judul + kalimat kecil); stepper tahap = kartu radio berurutan |
| Pilihan slot | `kontrol_slot.pilih_slot()` | `form_style.GAYA_PIL` | Hari + jam sebagai pil; slot penuh disaring pemanggil, tanpa slot = pesan tanpa form |
| Grid ketuk jadwal | `guru_jadwal_grid` + `guru_jadwal_grid_browser` | `guru_v2_style.py`, `admin_style.py` | Tombol `aria-pressed` per jam yang mengisi 28 select yang sudah ada; dropdown tetap di "Atur menit". Dropdown tetap dipakai untuk daftar panjang/dinamis (guru, topik, kelas) |
| Toggle sandi | `.kolom-sandi`, `.tombol-mata` | `style_stitch.py`, `teacher_style.py`, `admin_style.py` | Wajib di setiap input sandi |
| Info ⓘ | `button.info` + `.info-bubble[role=tooltip]` | `style_stitch.py` | Tanpa JS, `aria-label` = isi bubble; hanya penjelasan produk |
| Disclosure | `.rincian-ui-st`, `.anak-disclosure-st`, `child_components.disclosure()` | `style_stitch.py`, `child_style.py` | Untuk penjelasan sekunder, bukan menyembunyikan status/konsekuensi |
| Chip status | `.anak-chip-st` + nada, `child_components.chip_status()` | `child_style.py` | Nada perhatian/baik/netral/info/galat; selalu berteks |
| Pil filter | `.anak-pil-st[aria-current]`, `.guru-chip-st`, `.admin-chip[aria-current]` | `child_style.py`, `style_stitch.py`, `admin_style.py` | Tautan GET 44px, garis `ANAK_BORDER_PIL`, teks redup; aktif = border 2px teal + `ANAK_AKSEN_LATAR`, tebal 700 |
| Badge | `.st-badge` (`diagnostik`, `latihan`, `baru`, `selesai`, `review`) | `style_stitch.py` | Status berteks; "Selesai" = konfirmasi aktif, bukan penguasaan |
| Badge peran | `.badge-peran` | `style_stitch.py`, `child_header.py`, `teacher_style.py` | Pengelola amber, Guru teal |
| Pill kode diagnosis | `.koreksi-status-st.<kode>`, pill lama `.kode.<kode>` | `style_stitch.py` (`CSS_SESI`), `teacher_style.py` | `KODE_*`; hanya permukaan guru |
| Banner tautan | `.anak-banner-st`, `child_components.banner_tautan()` | `child_style.py` | Satu tautan aksi di kanan |
| Kartu sesi | `.anak-kartu-sesi-st`, `child_components.kartu_sesi()` | `child_style.py` | Satu status dan satu aksi per baris |
| Tab profil | `.profil-tabs-st`, `profile_workspace.navigasi_profil()` | `child_header.py` | Beranda, Latihan, Riwayat, Perkembangan; 48px; satu baris di 320px |
| Tab | `.profil-tabs-st a`, `.admin-tab`, Akun `.nav-samping a`, Alat sesi `.pil-sesi-st a` | `child_header.py`, `admin_style.py`, `style_stitch.py` | Ganti tampilan; aktif = `aria-current="page"`, teks + garis bawah 3px teal, 48px, bukan pil. Lompat dalam halaman memakai tautan teks (`.admin-navigasi-bagian`) |
| Tautan kembali | `.sesi-jejak-st`, `.jejak` editorial, `.admin-jejak` | `style_stitch.py`, `admin_style.py` | Teks "← tujuan" teal, target 44px, bukan tombol (`.jejak` abu di `teacher_style.py` adalah gaya lama) |
| Header | `.st-topbar`, `.menu-pengguna` | `shell_guru_style.py` (guru), `admin_style.py` | Satu `teacher_shell._topbar_stitch` untuk semua halaman guru: lockup kiri, peran + nama dalam satu menu native dengan chevron; isi menu Ruang guru, Akun & Siswa, pemisah, Keluar (tautan bahaya, bukan tombol solid); satu form Keluar, juga di cek dan kontak. Menu `<details>` tanpa JavaScript: dibuka/ditutup lewat klik atau Enter/Spasi pada ringkasan; Esc tidak menutupnya karena halaman privat sengaja tanpa skrip (keputusan 22 Nov 2026) |
| Pemicu Pendamping | `.pendamping-pemicu` | `style_stitch.py` | Pil "Tanya" mengambang kanan bawah di semua halaman guru; tidak di dalam topbar |
| Bar simpan | `.kerja-simpan-strip-st`, `.koreksi-simpan-st` | `style_stitch.py` | Mengikuti aliran form, tidak menutupi kontrol, tidak menggandakan CTA |
| Banner peringatan cetak | `.mesin-banner` | `screen_style.py`, `print_style.py` | Radius 12px |
| Admin | `.admin-kartu`, `.admin-tombol`, `.admin-bahaya`, `.admin-form-pendek`, badge `admin_komponen.badge_status()` | `admin_style.py` | Fondasi bersama; tombol sekunder, pil, tab, tautan kembali dan header memakai baris komponen di atas; badge "Normal" netral |
| Pendamping | `.pendamping-tombol`, `.pendamping-tautan` | `assistant_style.py` | Kontrak izin/memori di [runtime Pendamping](pendamping-runtime.md) |

Lembar anak (`/lembar/<id>`) tidak boleh memuat kunci; lembar penilaian memuatnya.
Dijaga `test_web_worksheet.py`.

### Katalog hidup

```bash
cd /Users/nugroho/Documents/jagomat/aplikasi && mesin/.venv/bin/python scripts/design_catalog.py --output <folder-baru>
```

Skrip menulis satu `index.html` statis ke folder baru (tidak menimpa): tabel peran
dan kontras tiap permukaan, skala tipe/jarak/radius, lalu contoh komponen di dalam
`iframe sandbox srcdoc` yang memuat **CSS aplikasi asli** per permukaan (dasar,
profil/ruang guru, tinjauan, akun, admin terang/gelap). Tanpa DB, jaringan, atau
JavaScript; webfont dibuang sehingga teks memakai font sistem. Contoh memakai helper
nyata bila ada (`child_components`, `profile_workspace.navigasi_profil`,
`admin_komponen.badge_status`). `test_design_catalog.py` menolak kelas contoh yang
tidak punya aturan di CSS permukaannya, jadi katalog ikut merah bila komponen
berganti nama. Hover dan fokus tetap harus dicoba langsung di browser. Simpan keluaran
di folder sementara, bukan di repo dan bukan di `mesin/publik/` (folder itu masuk image
dan disajikan publik; katalog memuat contoh gaya kunci/kode diagnosis).

### Ekspor token

```bash
cd /Users/nugroho/Documents/jagomat/aplikasi && mesin/.venv/bin/python scripts/design_tokens_export.py --output <folder-baru>
```

Menulis `tokens.json` (gaya DTCG: `$type`/`$value`, dikelompokkan per keluarga palet
dan skala, plus `peran.<permukaan>` sebagai alias ke token dari `design_roles.py`) dan
`tokens.css` (custom property `--nama-token` untuk template HTML/SVG). Geometri SVG soal
dan adapter `var(--admin-*)` tidak diekspor; clamp dan bayangan hanya ada di CSS (daftar
di `$extensions.jagomat.hanya_css`). Hasilnya salinan baca dengan SHA sumber: jangan
diedit manual atau di-commit, ekspor ulang bila token berubah. Dijaga
`test_design_tokens_export.py` (nilai identik sumber, peran valid, tidak menimpa).

## Padanan token mockup ↔ kode

Mockup Ruang Kerja memakai variabel CSS yang sama di semua berkas. Saat menerjemahkan mockup ke kode, pakai token
`T.*` di kanan, jangan menyalin hex. Dicek terhadap `design_tokens.py` pada 3 Des 2026.

| Variabel mockup | Hex | Token kode |
| --- | --- | --- |
| `--latar` | #FFF8EE | `LATAR_MURID` |
| `--kartu` | #FFFFFF | `LATAR_KARTU` |
| `--judul` | #16213E | `TEKS_JUDUL` |
| `--teks` | #3D4949 | `TEKS_VARIAN` |
| `--garis` | #EADFCB | `ANAK_BORDER` |
| `--teal` | #0F6B64 | `AKSEN_TEAL_TUA` (teks/tombol) |
| `--teal-cerah` | #0FA3A3 | `AKSEN_MURID_UTAMA` (grafis, bukan teks) |
| `--teal-muda` | #E6F2EF | `ANAK_AKSEN_LATAR` |
| `--amber` | #FFB020 | `AKSEN_MURID_AMBER` (grafis) |
| `--amber-tua` | #6B3F00 | `ANAK_PERHATIAN_TEKS` |
| `--amber-muda` | #FEF0D0 | `ANAK_PERHATIAN_LATAR` |
| `--amber-latar` | #FFF6E3 | belum ada; terdekat `LATAR_CATATAN` (#FFF7E6) |
| `--koral` | #CC3F2B | `AKSEN_KORAL_TUA` (aksi utama) |
| `--koral-hover` | #BA3C2D | `AKSEN_KORAL_HOVER` |
| `--koral-cerah` | #FF6B5B | `AKSEN_MURID_KORAL` (grafis) |
| `--koral-muda` | #FDE7E3 | `LAPORAN_V3_KORAL_MUDA` |
| `--koral-teks` | #93352B | `TEKS_GALAT` |
| `--hijau` | #2E9E6B | `LAPORAN_V3_HIJAU` |
| `--hijau-muda` | #DDF1E4 | `ANAK_BAIK_LATAR` |
| `--hijau-teks` | #14532D | `TEKS_TERSIMPAN` |
| `--biru-muda` | #E3E9F6 | `BAYAR_CHIP_BIRU_LATAR` |
| `--biru-teks` | #23408E | `BAYAR_CHIP_BIRU_TEKS` |
| `--netral`, `--track` | #ECE7DA | `ANAK_NETRAL_LATAR` |
| `--netral-teks` | #3F4654 | `ANAK_TEKS_REDUP` |
| `--navy-teks` | #C3CBE0 | belum ada; terdekat `TEKS_DI_NAVY_REDUP` (#C9D0E4) |
| `--lama` | #9AA3B5 | `LAPORAN_V3_RATA` |
| `--font-h` (Plus Jakarta Sans) | — | `FONT_HEADLINE` |
| `--font-b` (Be Vietnam Pro) | — | `FONT_BODY` |

Dua variabel tanpa padanan exact: pakai token terdekat bila selisihnya tidak terlihat, atau tambahkan token baru
di `design_tokens.py` (bukan hex di modul lain). Komponen mockup (kartu, pil status, chip, tab, kartu stat) saat ini
punya beberapa implementasi per area admin (misalnya `admin_komponen.badge_status`, `admin_kapasitas_pages._kartu_stat`);
satukan bila ada pekerjaan yang menyentuhnya, jangan menambah varian baru.

## Merek: logo, maskot, sosial media

- **Satu lambang** untuk semua permukaan lewat `brand.mark()`: `mark-sederhana.svg` untuk
  ukuran ≤32px (`LOGO_TOPBAR`, `LOGO_BADGE`), `mark-penuh.svg` untuk hero ≥48px
  (`LOGO_HERO`). `mark-tinta.svg`/`lockup-cetak.svg` (navy) untuk cetak atau satu tinta.
  Lambang di UI dekoratif (`alt=""`); jangan digambar ulang atau diubah warnanya.
  Teal logo di cream hanya 2,9:1. Itu sah untuk logotype besar, tetapi di ukuran kecil
  atau di latar ramai pakai versi tinta. Ruang kosong di sekeliling lockup minimal setengah
  tinggi lockup; lockup minimal 120px lebar di layar; lambang minimal 16px (favicon).
- **Maskot bukan logo** (`brand.maskot()`): enam pose v3, 240px atau 96px, `alt=""`
  kecuali membawa informasi. Aset runtime terbesar 240px; materi besar (slide 1080px)
  memakai crop HD 900px dari master yang sama (`maskot-<pose>-v3-900.png` di kit merek dan
  Design System, bukan aset runtime).
- Aset baru di `mesin/aset/` wajib masuk allow-list `brand.ASET` (dijaga `test_brand.py`).
- **Kit merek** di luar Git, `../riset/referensi/desain-ui/brand-kit/`: panduan
  merek, template SVG feed 1080×1350 (tepi aman 64px) dan story 1080×1920 (aman
  250px atas/bawah), font, logo, maskot, dan hasil ekspor token. Versi daring untuk
  desain dengan Claude ada di Design System "Jagomat" di claude.ai (privat). Keduanya
  salinan; repo tetap sumber kebenaran, jadi ekspor ulang bila token atau aset berubah.
  Arah komunikasi sosmed lihat Keputusan desain; copy di kit masih draf dan belum terbit.

## Ikon

- Ikon selalu dekoratif (`aria-hidden="true"`, `focusable="false"`); makna ada di teks.
  Tanpa emoji di UI produk. Ukuran standar `UKURAN_IKON` 24px.
- Halaman publik/murid nonprivat boleh memakai Material Symbols Outlined dari Google Fonts
  (`arrow_forward`, `close`, `lightbulb`, `menu_book`, `photo_camera`, `restart_alt`,
  `schedule`). Halaman privat dan admin tidak memuat aset jaringan, jadi memakai SVG lokal.
- SVG lokal: garis 24×24, `stroke="currentColor"`, tebal 1,8, ujung bulat, nama mengikuti
  Material Symbols. Helper: `admin_ikon.ikon()` (sidebar admin), `review_pages.ikon_status()`
  (status sesi), `profile_workspace.ikon()` (profil), `student_pages._ikon_beranda()` (beranda
  murid). Ikon baru masuk helper permukaannya, bukan SVG tempel di markup.
- Daftar lengkap per helper ada di Design System dan kit merek.

## Bahasa dan konten UI

- Orang dewasa di UI guru disebut **Guru/Anda**; **Pendamping** adalah nama fitur AI.
- Aksi utama berlabel teks. Kartu akun tanpa ikon emoji.
- Tahap belajar memakai enam segmen terbuka dengan satu penanda aktif, bukan
  centang kelulusan.
- Bubble Info tidak memuat kunci jawaban, aturan kritis yang wajib terbaca, atau data
  anak. Jangan memakai atribut `title=` sebagai pengganti (tidak muncul di layar sentuh).

## Pemakaian di kode

```python
import design_tokens as T

# CSS sebagai f-string; kurung kurawal CSS digandakan.
CSS = f"""
.soal {{
  background: {T.LATAR_KARTU};
  border-radius: {T.RADIUS_KARTU_BESAR};
}}
@media (max-width: {T.BATAS_HP}) {{ .soal {{ padding: {T.SP_3}; }} }}
"""
```

- Ubah nilai di `design_tokens.py`, bukan di CSS modul.
- Token baru: tambahkan ke `design_tokens.py`, catat di dokumen ini, dan pastikan
  ada pemakainya (token tanpa pemakai dihapus).
- Gaya tersekop memakai kelas pembungkus permukaan (`.akun-editorial-st`,
  `.profil-workspace-st`, `.guru-beranda-st`), bukan override global.
- Ukuran/progres dinamis boleh inline; gaya statis tidak.

## Workflow halaman atau komponen baru

1. Tentukan jalur risiko menurut `CLAUDE.md`; halaman/alur baru minimal Normal,
   perubahan akses/data tetap Kritis. Mockup baru hanya bila butuh keputusan visual.
2. Pilih permukaan dan keluarga tokennya dari tabel di atas.
3. Pakai komponen yang ada sebelum membuat yang baru; komponen baru dicatat di
   tabel Komponen.
4. Ekstrak nilai visual baru ke `design_tokens.py` bila memang perlu.
5. Render dan lihat dengan data/profil sintetis sesuai
   [workflow](workflow-reference.md#visual-sintetis--desain); jalankan scoped test
   markup/style dan gate jalur.

## Keputusan desain

Usulan mockup/riwayat yang sebelumnya menunggu keputusan diputuskan 25 Okt 2026 atas
rekomendasi agent yang diterima umum oleh pengguna (bukan keputusan per butir).
Membuka kembali salah satunya memerlukan keputusan produk baru.

| Usulan | Keputusan | Alasan |
| --- | --- | --- |
| Header Akun abu rata khusus (canvas "Jagomat Akun Redesign") | Tidak diadopsi | Akun memakai `teacher_shell._topbar_stitch` yang sama dengan ruang guru dan profil; varian header per halaman memecah shell bersama |
| Isi kartu anak terbuka dengan satu tombol Simpan | Tidak diadopsi | Kelola berisi tiga aksi independen (kelas sekolah, sandi anak, hapus anak) dengan form/handler sendiri; satu Simpan mencampur aksi destruktif dengan edit dan mengubah kontrak handler data anak (jalur Kritis) demi kosmetik |
| Varian header profil anak (pil nama tanpa label "Guru", menu berbeda, Keluar tombol hijau solid) dan pemicu Tanya ikon di header tinjauan | Disatukan 22 Nov 2026 (keputusan pemilik: "selaras semua dengan design system") | Header Akun sudah ditolak sebagai varian (25 Okt); varian profil anak dan tinjauan juga memecah shell; kini satu topbar, satu menu, satu pil Tanya, satu wadah 60rem. Keluar pindah dari kepala Akun ke menu topbar (tetap satu form) |
| Tombol Keluar kedua di dasar halaman HP | Ditolak | Melanggar satu aksi satu entry point; audit 24 Okt sengaja menyisakan satu form Keluar di header |
| Ikon, jumlah pesan, dan rentang tanggal di daftar chat Pendamping | Tidak diadopsi | Daftar sengaja hanya metadata minimal; jumlah/rentang butuh query turunan isi percakapan, ikon tidak menambah makna. Pengelompokan per tanggal tetap |
| Meter "0/12 karakter" dan chip paket di header | Tetap tidak diadopsi | Butuh JavaScript baru dan data langganan di header (keputusan 22 Okt) |
| Satu konfigurasi pemuatan font | Diputuskan pemilik 22 Nov 2026 (menggantikan keputusan per halaman 26 Okt) | Font merek same-origin dari `/aset/` di semua halaman guru termasuk privat; tanpa aset pihak ketiga di halaman privat; Material Symbols tetap hanya di halaman nonprivat; admin tetap tanpa webfont |
| Admin satu design system | Disetujui pengguna setelah audit lanjutan | Menggantikan pengecualian palet/skala admin25 Okt: token terang, logo, tipe, radius, spacing dan kontrol48px bersama; sidebar/tabel serta adapter gelap tetap |
| Lembar latihan ikut teal tunggal | Ditunda | Lembar dibekukan gate rilis question pair; perlu pembaruan pasangan recovery tersendiri |
| Sisa literal `font-size` di luar skala | Bertahap | Dikunci ratchet `test_type_scale.py`; tiap penyamaan dirender per permukaan |
| Ruang kosong dan ukuran minimum logo | Ditetapkan 1 Nov 2026 (rekomendasi agent diterima pengguna lewat delegasi) | Ruang kosong ≥ setengah tinggi lockup, lockup ≥ 120px, lambang ≥ 16px; dasar: favicon 16px tetap terbaca |
| Arah komunikasi sosmed | Diperbarui 7 Nov 2026 (keputusan pemilik; menggantikan arah 1 Nov) | Bimbel matematika SD–SMP online: enam pilar (kenapa anak salah, cara belajar, matematika sekolah sehari-hari, persiapan TKA, ajakan sesi percobaan, di balik layar; sumber: DRAF 5 di Nextcloud); boleh mengajak daftar sesi percobaan gratis lewat halaman pendaftaran; tanpa harga, tanpa klaim hasil, tanpa permintaan DM/nomor HP di komentar. Sumber: `COPY-DRAF.md` di kit merek |

Tindak lanjut terbuka: tiga PDF riset publik di `mesin/publik/` dicetak ulang 1 Nov 2026
dari `halaman()` dengan Chromium (origin `jagomat.id` diintersepsi, A4, latar dicetak), jadi
aksennya kini teal tunggal `AKSEN_TEAL_TUA`. Isi dan `VERSI_ISI` tetap; PDF bisnis dicetak
dengan `<details>` terbuka seperti versi sebelumnya. Penyimpangan yang dicatat 26 Okt dirapikan 31 Okt 2026
(dijaga `test_keluarga_komponen_konsisten.py`). CTA beranda/latihan profil, CTA murid, dan
Keluar murid kini memakai `RADIUS_SEDANG`. Begitu juga input/select keluarga, termasuk
aturan dasar shell editorial yang dulu menimpa input tersekop dengan 8px. Banner profil
memakai `RADIUS_KARTU`. Pemilih Ringkasan/Per materi tetap **sakelar segmen** sesuai mockup
Perkembangan 19 Okt (sengaja beda dari tab profil di atasnya); hanya sudutnya yang menjadi
10px. Sisa yang dicatat 31 Okt dirapikan 1 Nov 2026: tombol dasar `GAYA_GURU` (`button`,
`.btn`, `.tombol-kecil`), tombol panel Langganan, dan tombol lampiran kini `RADIUS_SEDANG`;
label centang filter profil ("belum mengenal tugas") minimal 44px. `.menu-isi` (baris
menu, 6px) dan `.tombol-mata` (ikon inset) sengaja di luar acuan tombol. Masih terbuka:
halaman Langganan memakai shell tanpa wadah editorial sehingga header dasar `.st-topbar`
lama (pita abu) masih tampil di sana; tombol mengambang Tanya (Pendamping) menutupi sebagian
judul tahap dan CTA Latihan di lebar 390px.

## Batas verifikasi

Safari/iOS, screen reader nyata, HP/printer fisik, dan semua kombinasi data/state
belum dibuktikan. Proksi yang sudah dijalankan 31 Okt 2026: mesin WebKit Playwright dengan
emulasi iPhone (320/390px, data sintetis, 15 rute publik/guru/murid), tanpa page overflow
dan tanpa error JS. Itu bukan Safari iOS di perangkat. Kontras dan ukuran di dokumen ini adalah target desain yang
diuji pada data sintetis, bukan sertifikasi aksesibilitas.
