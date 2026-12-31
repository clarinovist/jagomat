"""Design tokens — sumber tunggal untuk semua nilai visual aplikasi.

Modul lain merujuk `T.<TOKEN>`; hex/RGB literal di CSS dijaga
`__tests__/test_ui_tokens.py`. Kontrak pemakaian (permukaan, aturan 48/44px,
skala tipe, komponen) ada di docs/design-system.md; riwayat keputusan di
docs/design-system-history.md. Peran semantik per permukaan (token mana untuk
latar, teks, aksi, batas kontrol, fokus) dipetakan di design_roles.py.

== Keluarga palet ==

- Dasar hangat (cream LATAR_MURID + teal/coral/amber AKSEN_*, teks TEKS_*):
  landing, masuk, akun, tinjauan, Pendamping, murid.
- Profil anak dan beranda guru: ANAK_* (child_*_style.py, .guru-beranda-st).
- Panel pengelola: tema terang memakai alias token keluarga; ADMIN_* hanya
  adapter warna untuk tema server-side, ukuran/komponen mengikuti skala bersama.
- Cetak A4: CETAK_* hemat tinta, terpisah dari tema layar; lembar layar
  memakai LEMBAR_AKSEN yang dibekukan gate rilis.
- Geometri SVG soal (POLA_/STAT_/GEO_/RUANG_/...): satuan viewBox, bukan UI.
"""

# ─────────────────────────────────────────────────────────────────────
# Geometri visual soal (SVG). Satuan koordinat viewBox, bukan token UI.
# ─────────────────────────────────────────────────────────────────────

# Ukuran diagram pertanyaan yang dibagikan seluruh permukaan.
LEBAR_VISUAL_SOAL = "24rem"
# Pola v2 dan contoh belajar; koordinat tetap dua kolom.
POLA_LEBAR = 360
POLA_TINGGI = 320
POLA_SEL_LEBAR = 180
POLA_SEL_TINGGI = 160
POLA_BENTUK_Y = 64
POLA_RUAS = 22
POLA_GARIS = 2
POLA_TEBAL = 5
POLA_SAMBUNGAN = 3
POLA_FONT = 16
POLA_LABEL_Y = 122
POLA_TITIK_ATAS = 30
POLA_TITIK_JARAK = 22
POLA_TITIK_RADIUS = 5
# Geometri SVG statistika; satuan koordinat viewBox.
STAT_LEBAR = 360
STAT_MARGIN = 24
STAT_FONT = 16
STAT_GARIS = 2
STAT_GARIS_TIPIS = 1
STAT_LABEL_DX = 8
STAT_LABEL_DY = 5
STAT_ARSIR_JARAK = 8
STAT_NAMA_PER_BARIS = 18
STAT_BARIS = 96
STAT_ATAS = 28
STAT_PLOT_TINGGI = 280
STAT_PLOT_KIRI = 48
STAT_PLOT_KANAN = 336
STAT_RADIUS = 96
STAT_PUSAT_X = 180
STAT_PUSAT_Y = 124
STAT_IKON_RADIUS = 7
STAT_IKON_JARAK = 24
STAT_TURUS_JARAK = 8
STAT_TURUS_BUNDEL = 48
STAT_TURUS_TINGGI = 24

# Geometri SVG geometri datar; satuan koordinat viewBox.
GEO_LEBAR = 360
GEO_TINGGI = 250
GEO_MARGIN = 24
GEO_FONT = 15
GEO_FONT_CATATAN = 12
GEO_CATATAN_BAWAH = 4
GEO_GARIS = 2
GEO_GARIS_TIPIS = 1
GEO_PUTUS = "5 4"
GEO_ARSIR_JARAK = 8
GEO_BENTUK_ATAS = 30
GEO_BENTUK_LEBAR = 240
GEO_BENTUK_TINGGI = 150
GEO_RADIUS = 80
GEO_KISI_SEL = 24
GEO_TANDA_SIKU = 10
GEO_SUDUT_X = 180
GEO_SUDUT_Y = 155
GEO_RADIUS_LABEL_SUDUT = 100
GEO_BASELINE_LABEL_SUDUT = 5
GEO_JARAK_LABEL_SISI = 5
GEO_LABEL_DIAGONAL = ((100, 218), (280, 196))
GEO_LABEL_TINGGI_TRAPESIUM = (280, 218)
GEO_LABEL_SEGITIGA = ((112, 165), (245, 165), (190, 90))
GEO_LABEL_SEGITIGA_LUAR = ((112, 164), (175, 95), (277, 164))
GEO_LABEL_UKURAN = ((80, 218), (180, 218), (280, 198))
GEO_SINAR = 105
GEO_SEGITIGA_KIRI = 70
GEO_SEGITIGA_KANAN = 285
GEO_SEGITIGA_ALAS_Y = 180
GEO_SEGITIGA_PUNCAK_X = 190
GEO_SEGITIGA_PUNCAK_Y = 45
GEO_PERSEGI_X = 100
GEO_PERSEGI_Y = 35
GEO_PERSEGI_SISI = 160
GEO_JALAN_X = 80
GEO_JALAN_Y = 20
GEO_JALAN_SISI = 185
GEO_LABEL_UTAMA_Y = 218
GEO_LABEL_JALAN_Y = 222
JARAK_VISUAL_SOAL = "0.75rem"

# Adegan awal (Matematika Awal): deret ikon benda per kategori; satuan viewBox.
ADEGAN_LEBAR = 360
ADEGAN_MARGIN = 8
ADEGAN_FONT = 15
ADEGAN_LEADING = 17
ADEGAN_LABEL_PER_BARIS = 8
ADEGAN_IKON = 30
ADEGAN_IKON_JARAK = 2
ADEGAN_IKON_X = 92
ADEGAN_KOLOM = 8
ADEGAN_JEDA_BARIS = 8
ADEGAN_GARIS = 1

# Adegan awal sub-adegan `turus`: garis tegak per unit, unit kelima = satu coretan miring.
# Gambar soal cek kelas 1-2 (banding satuan, deret benda, pola, penggaris, potongan pita, susunan bangun).
ADEGAN_ISI_MERAH = "#f28b82"  # isi pastel; teks gelap di atasnya tetap berkontras tinggi
ADEGAN_ISI_BIRU = "#8ab4f8"
ADEGAN_ISI_HIJAU = "#81c995"
ADEGAN_ISI_KUNING = "#fdd663"
ADEGAN_ISI_UNGU = "#c58af9"
ADEGAN_ISI_PUTIH = "#ffffff"
ADEGAN_MEJA_ISI = "#c79a6b"
ADEGAN_CEK_BARIS = 32  # tinggi satu baris banding satuan dan potongan pita
ADEGAN_CEK_ISI_X = 108  # tepi kiri isi baris (setelah kolom nama)
ADEGAN_CEK_TEBAL = 2
ADEGAN_CEK_FONT_KECIL = 12
ADEGAN_BENDA_IKON = 56  # sisi ikon pada deret benda
ADEGAN_POLA_ISI = 40  # sisi gambar satu suku pola
ADEGAN_PENGGARIS_FONT = 10
ADEGAN_PITA_CM = 13  # lebar satu cm potongan pita
ADEGAN_TABEL_BARIS = 30  # tinggi satu baris tabel (kepala dan isi)
ADEGAN_TABEL_KIRI = 60  # tepi kiri tabel
ADEGAN_TABEL_LEBAR = 240
ADEGAN_TABEL_KOLOM_NILAI = 160  # jarak garis pemisah kolom nilai dari tepi kiri tabel
ADEGAN_TABEL_TEBAL = 2
ADEGAN_TURUS_TINGGI = 34
ADEGAN_TURUS_JARAK = 12  # antar garis tegak dalam satu kelompok
ADEGAN_TURUS_LEBIH = 5  # coretan miring menjorok melewati garis tegak pertama dan keempat
ADEGAN_TURUS_JEDA = 18  # ruang kosong antar kelompok lima
ADEGAN_TURUS_TEBAL = 3
ADEGAN_TURUS_MIRING_INSET = 3  # ujung coretan miring dari tepi atas/bawah garis tegak

# Adegan awal sub-adegan `pita_ukur`: satu sel persegi per satuan, ujung ke ujung.
ADEGAN_UKUR_SEL_MAKS = 26
ADEGAN_UKUR_BENDA = 30  # sisi ikon benda di kolom label (susunan bertumpuk)
ADEGAN_UKUR_JARAK = 6  # label ke pita (susunan sambung) dan ikon benda ke label
ADEGAN_PITA_ISI_NETRAL = "#f0edec"
ADEGAN_PITA_ISI_MERAH = "#fdecea"
ADEGAN_PITA_ISI_BIRU = "#e8f0fc"
ADEGAN_PITA_GARIS_NETRAL = "#555"
ADEGAN_PITA_GARIS_MERAH = "#c2352b"
ADEGAN_PITA_GARIS_BIRU = "#2c60ad"

# Adegan awal sub-adegan `bentuk`: bangun datar dan ruang buatan kode (bukan raster); satuan viewBox.
ADEGAN_BANGUN_TINGGI_SATU = 160  # tinggi viewBox satu bangun
ADEGAN_BANGUN_KOTAK_SATU = 140  # sisi kotak tempat satu bangun digambar (ukuran besar)
ADEGAN_BANGUN_SEL = 64  # sisi sel satu bangun pada baris
ADEGAN_BANGUN_KOTAK_SEL = 52  # sisi kotak bangun di dalam sel (ukuran besar)
ADEGAN_BANGUN_KOLOM = 5  # bangun per baris sebelum pindah ke baris berikutnya
ADEGAN_BANGUN_TEBAL = 3  # garis tepi bangun; gelap, jadi warna bukan satu-satunya pembeda
ADEGAN_BANGUN_SKALA_KECIL = 0.7
# Tiga nada per warna: (terang, sedang, gelap) untuk sisi atas, depan, dan samping bangun ruang.
ADEGAN_BANGUN_BIRU = ("#e6f0fc", "#b9d4f4", "#8cb4e6")
ADEGAN_BANGUN_KUNING = ("#fdf4d6", "#f8e08d", "#e8c24c")
ADEGAN_BANGUN_HIJAU = ("#e4f4e6", "#b6e0bc", "#86c791")

# Adegan awal sub-adegan `jam_analog`: muka jam buatan kode; satuan viewBox.
ADEGAN_JAM_TINGGI = 210  # tinggi viewBox
ADEGAN_JAM_RADIUS = 96  # jari-jari muka jam
ADEGAN_JAM_MUKA = "#fffbea"  # isi muka jam; terang agar angka dan jarum (#111) berkontras tinggi
ADEGAN_JAM_TEBAL_MUKA = 4  # garis tepi muka jam
ADEGAN_JAM_TICK_LUAR = 93  # jarak ujung luar tanda jam dan tanda menit dari pusat
ADEGAN_JAM_TICK_JAM = 84  # jarak ujung dalam tanda jam (12 buah, tebal)
ADEGAN_JAM_TICK_MENIT = 88  # jarak ujung dalam tanda menit (48 buah, tipis)
ADEGAN_JAM_TEBAL_TICK_JAM = 3
ADEGAN_JAM_TEBAL_TICK_MENIT = 1.5
ADEGAN_JAM_ANGKA_JARI = 67  # jarak pusat angka 1..12 dari pusat muka
ADEGAN_JAM_ANGKA_FONT = 19
ADEGAN_JAM_PANJANG_PENDEK = 36  # jarum jam
ADEGAN_JAM_PANJANG_PANJANG = 54  # jarum menit; selalu >= 1,3 kali jarum jam
ADEGAN_JAM_TEBAL_PENDEK = 8  # jarum jam lebih tebal, digambar di atas jarum menit
ADEGAN_JAM_TEBAL_PANJANG = 4
ADEGAN_JAM_PUSAT = 5  # jari-jari titik pusat jarum

# Adegan awal sub-adegan `busur`: busur derajat setengah lingkaran dengan dua skala; satuan viewBox.
ADEGAN_BUSUR_TINGGI = 224  # tinggi viewBox
ADEGAN_BUSUR_PUSAT_Y = 192  # y titik sudut (pusat busur, di garis alas)
ADEGAN_BUSUR_RADIUS = 144  # jari-jari busur
ADEGAN_BUSUR_ISI = "#eef5fc"  # isi busur; terang agar angka dan sinar berkontras tinggi
ADEGAN_BUSUR_TEBAL_TEPI = 2.5
ADEGAN_BUSUR_TEBAL_ALAS = 2
ADEGAN_BUSUR_ALAS_LEBIH = 6  # garis alas menjorok keluar dari busur di kedua sisi
ADEGAN_BUSUR_TANDA = (4, 7, 11)  # panjang tanda 1, 5, dan 10 derajat dari tepi busur ke dalam
ADEGAN_BUSUR_TEBAL_TANDA = (0.7, 1, 1.4)
ADEGAN_BUSUR_ANGKA_LUAR_JARI = 124  # jarak pusat angka skala luar dari pusat busur
ADEGAN_BUSUR_ANGKA_DALAM_JARI = 104  # jarak pusat angka skala dalam dari pusat busur
ADEGAN_BUSUR_ANGKA_FONT = 11
ADEGAN_BUSUR_ANGKA_DALAM = "#1d4e96"  # skala dalam berwarna biru agar tidak tertukar dengan skala luar
ADEGAN_BUSUR_SINAR = "#b3261e"  # sinar sudut merah tua
ADEGAN_BUSUR_TEBAL_SINAR = 2.5
ADEGAN_BUSUR_PANJANG_SINAR = 154  # sinar melewati kedua skala sampai di luar busur
ADEGAN_BUSUR_HURUF_JARI = 169  # jarak pusat huruf ujung sinar dari titik sudut
ADEGAN_BUSUR_HURUF_FONT = 16
ADEGAN_BUSUR_PUSAT = 4  # jari-jari titik pusat
ADEGAN_BUSUR_ANGKA_NAIK = 7  # angka di garis alas (0 dan 180) digeser ke atas agar tidak tertimpa garis
ADEGAN_BUSUR_LEBAR_HURUF = 0.6  # lebar satu angka skala, kali ukuran huruf (untuk latar angka)
ADEGAN_BUSUR_LATAR_ANGKA_LEBIH = 2  # latar angka melebihi teks di sisi kiri dan kanan
ADEGAN_BUSUR_HURUF_TITIK_TURUN = 20  # huruf titik sudut di bawah garis alas

# Adegan awal sub-adegan `tumpukan_kubus`: kubus satuan isometrik di lantai berpetak; satuan viewBox.
ADEGAN_TUMPUKAN_TINGGI = 288  # tinggi viewBox
ADEGAN_TUMPUKAN_LEBAR_MUKA = 34  # selisih x satu petak pada sumbu kolom atau baris (tiap rusuk datar)
ADEGAN_TUMPUKAN_MIRING = 20  # selisih y satu petak pada sumbu kolom atau baris (rusuk datar miring)
ADEGAN_TUMPUKAN_RUSUK = 40  # panjang rusuk tegak satu kubus (dua kali miring)
ADEGAN_TUMPUKAN_MUKA = ADEGAN_BANGUN_KUNING  # muka atas, muka kiri (depan), muka kanan: terang ke gelap
ADEGAN_TUMPUKAN_TEBAL = 2  # garis tepi tiap muka kubus
ADEGAN_TUMPUKAN_LANTAI_ISI = ADEGAN_PITA_ISI_NETRAL
ADEGAN_TUMPUKAN_LANTAI_GARIS = ADEGAN_PITA_GARIS_NETRAL
ADEGAN_TUMPUKAN_TEBAL_LANTAI = 1.5
ADEGAN_TUMPUKAN_TINGGI_MAKS = 3  # kubus tertinggi yang boleh digambar; menentukan ruang atas viewBox
ADEGAN_TUMPUKAN_LABEL_FONT = 16
ADEGAN_TUMPUKAN_LABEL_RUANG = 28  # ruang di bawah tepi lantai untuk label arah
ADEGAN_TUMPUKAN_LABEL_TURUN = 22  # label arah di bawah titik tengah tepi lantai
ADEGAN_TUMPUKAN_LABEL_GESER = 16  # label "depan" bergeser ke kiri dan "kanan" ke kanan agar tidak berdekatan

# Sketsa ruang dan proyeksi isometrik kisi kubus.
RUANG_ASAL = (165, 200)
RUANG_SUMBU = ((90, -25), (-60, -40), (0, -90))
RUANG_PRISMA = ((80, 180), (235, 180), (130, 80))
RUANG_PRISMA_GESER = (45, -30)
RUANG_LIMAS = ((110, 180), (235, 190), (275, 150), (150, 140), (185, 45))
RUANG_TABUNG_PUSAT = (175, 75)
RUANG_TABUNG_RADIUS = (65, 23)
RUANG_TABUNG_TINGGI = 110
RUANG_KERUCUT_PUNCAK = (175, 45)
RUANG_GRID_RUSUK = 90
RUANG_GRID_ASAL = (180, 210)
RUANG_LABEL_S = (210, 224)
RUANG_LABEL_L = (58, 188)
RUANG_LABEL_T = (308, 148)
RUANG_LABEL_R = (205, 46)
RUANG_LABEL_A = (158, 208)
RUANG_LABEL_H = (46, 123)
RUANG_TITIK_PUSAT = 2
RUANG_LABEL_PRISMA_T = (285, 92)
RUANG_LABEL_TOTAL = (180, 22)
RUANG_LABEL_JUMLAH = (180, 224)
RUANG_LABEL_SKALA = (180, 258)
RUANG_TINGGI = 275
RUANG_JARING_SEL = 22
RUANG_JARING_BARIS = 130
RUANG_JARING_TINGGI = 430
RUANG_JARING_PUSAT = (90, 270, 180)
RUANG_JARING_ATAS = 42
RUANG_JARING_LABEL = 26
# Diagram petak dan linimasa: koordinat tetap, data tidak mengikuti viewport.
FASE6_LEBAR = 360
FASE6_TINGGI = 290
PETAK_AREA_LEBAR = 280
PETAK_AREA_TINGGI = 190
PETAK_ATAS = 38
PETAK_SEL = 40
PETAK_TITIK = 1.8
PETAK_LABEL_JARAK = 16
PETAK_CATATAN_Y = 275
JAM_PUSAT_X = (90, 270)
JAM_PUSAT_Y = 110
JAM_RADIUS = 56
JAM_TANDA_DALAM = 0.9
JAM_ANGKA_RADIUS = 0.73
JAM_JARUM_PENDEK = 0.40
JAM_JARUM_PANJANG = 0.55
JAM_ANGKA_FONT = 12
JAM_JUDUL_Y = 30
JAM_DIGITAL_Y = 190
JAM_HARI_Y = 212
JAM_DURASI_Y = 247
JAM_CATATAN_Y = 277
JAM_PENGHUBUNG_X = (158, 202)
JAM_PANAH = 6
PETA_UJUNG_X = (60, 300)
PETA_GARIS_Y = 105
PETA_KOTA_Y = 78
PETA_TANDA = 6
PETA_JARAK_Y = 145
PETA_SKALA_Y = 195
PETA_NYATA_Y = 232
PETA_CATATAN_Y = 278
VENN_PUSAT_X = (125, 235)
VENN_PUSAT_Y = 138
VENN_RADIUS = 75
VENN_TOTAL_Y = 32
VENN_NAMA_Y = 125
VENN_IRISAN_Y = 143
VENN_IRISAN_LABEL_Y = 252
OBJEK_LEBAR = 28
OBJEK_TINGGI = 32
OBJEK_JARAK = 10
OBJEK_PER_BARIS = 6
OBJEK_ATAS = 55
OBJEK_BARIS = 46
OBJEK_JUDUL_Y = 27
SLOT_ATAS = 203
SLOT_JUDUL_Y = 185
SLOT_LABEL_JARAK = 19
TIM_UJUNG_X = (65, 295)
SUSUNAN_CATATAN_Y = 282

# ─────────────────────────────────────────────────────────────────────
# Palet dasar (nama lama "INTI"): judul/teks/garis, kartu, status bersama
# ─────────────────────────────────────────────────────────────────────

# Latar
LATAR_INTI = "#f0f1f4"          # abu muda, badan halaman
LATAR_KARTU = "#fff"            # putih, kartu/soal
LATAR_KARTU_SEKUNDER = "#eef3fb"  # biru muda, petunjuk/kartu interaktif

# Teks & border
TEKS_UTAMA = "#111"             # hampir hitam, body
TEKS_JUDUL = "#16213e"          # biru tua, heading/judul/border
TEKS_SUBTLE = "#555"            # abu, label/meta
BORDER_HALUS = "#d5d8de"
BORDER_INTERAKTIF = "#c4d3ea"
BORDER_KUAT = TEKS_JUDUL

# Aksen sekunder (catatan, penanda)
LATAR_CATATAN = "#fff7e6"
BORDER_CATATAN = "#ecd9a8"

# Konfirmasi positif
LATAR_TERSIMPAN = "#e8f6ec"
BORDER_TERSIMPAN = "#9ed4b0"
TEKS_TERSIMPAN = "#14532d"

# Teks kontras di atas aksen (butuh teks putih di atas teal/coral/amber)
TEKS_PUTIH = "#ffffff"

# Galat (pesan error) — netral merah lembut
LATAR_GALAT = "#fdecea"
BORDER_GALAT = "#f5b5ae"
TEKS_GALAT = "#93352b"

# ─────────────────────────────────────────────────────────────────────
# Palet hangat (nama lama "MURID"): latar cream + aksen grafis seluruh
# permukaan keluarga, bukan hanya /murid
# ─────────────────────────────────────────────────────────────────────

LATAR_MURID = "#FFF8EE"         # cream hangat
AKSEN_MURID_UTAMA = "#0FA3A3"   # teal grafis: border, nomor badge (teks: AKSEN_TEAL_TUA)
AKSEN_MURID_KORAL = "#FF6B5B"   # coral grafis (tombol/teks: AKSEN_KORAL_TUA)
AKSEN_MURID_AMBER = "#FFB020"   # amber grafis: star/challenge, latar berteks gelap
LATAR_KARTU_MURID = LATAR_KARTU

# Status Dashboard (mockup guru-laporan)
STATUS_KUAT = AKSEN_MURID_UTAMA    # teal
STATUS_LEMAH = AKSEN_MURID_AMBER   # amber
STATUS_SALAH = AKSEN_MURID_KORAL   # coral

# Aksen versi teks-aman: kontras >= 4.5:1 di atas putih/krem. Dipakai saat
# aksen menjadi WARNA TEKS (tautan, status, badge) atau latar tombol solid
# ber-teks putih. AKSEN_MURID_* tetap untuk border, badge besar, dan elemen
# grafis besar (di sana 3:1 cukup). Teal/coral terang di atas teks kecil
# gagal kontras (3.1:1 / 2.8:1) — dua token ini penggantinya.
# Teal teks-aman TUNGGAL seluruh permukaan keluarga (25 Okt 2026: disatukan
# dengan teal mockup profil #0F6B64; sebelumnya #0a7d7d bercampur di satu halaman).
AKSEN_TEAL_TUA = "#0F6B64"
AKSEN_KORAL_TUA = "#cc3f2b"
AKSEN_AMBER_TUA = "#815600"   # amber teks-aman (bintang tantangan, teks status review)

# Badge peran topbar: Pengelola amber berteks gelap, Guru teal teks-aman
# berteks putih.
BADGE_ADMIN_BG = AKSEN_MURID_AMBER
BADGE_ADMIN_TEKS = "#5b430a"
BADGE_GURU_BG = AKSEN_TEAL_TUA     # teks putih butuh teal teks-aman
BADGE_GURU_TEKS = TEKS_PUTIH

# Kode diagnosis — warna pill di halaman sesi guru (mockup guru-sesi).
# Mengikuti STATUS_* supaya satu rasa: kuat=teal, lemah=amber, salah=coral.
KODE_BENAR_BG = "#e6f6ec"
KODE_BENAR_TEKS = "#157347"
KODE_SALAH_KONSEP_BG = "#fdecea"   # K
KODE_SALAH_KONSEP_TEKS = "#c2352b"
KODE_SALAH_BACA_BG = "#fdf3e0"     # B
KODE_SALAH_BACA_TEKS = "#8c600d"   # >=4,5:1 di latar B dan cream
KODE_SALAH_HITUNG_BG = "#e8f0fc"   # H
KODE_SALAH_HITUNG_TEKS = "#2c60ad"
KODE_SALAH_TULIS_BG = "#f0ecfb"    # E
KODE_SALAH_TULIS_TEKS = "#6a4bb0"
KODE_BELUM_LIAT_BG = "#eaf4ef"     # T
KODE_BELUM_LIAT_TEKS = "#37704c"   # >=4,5:1 di latar T
KODE_MENEBAK_BG = "#efeff1"        # N
KODE_MENEBAK_TEKS = "#5b5b63"

# Chart tren (mockup guru-laporan) — SVG. Axis digelapkan dari #8a91a3:
# label 11px-nya teks kecil, butuh ~4.5:1 di atas putih.
CHART_AXIS = "#6f7690"

# ─────────────────────────────────────────────────────────────────────
# Identitas produk — SUMBER TUNGGAL nama & tagline (launch publik).
# Ganti nama di sini, efek ke semua permukaan (landing, login, dashboard).
# ─────────────────────────────────────────────────────────────────────

NAMA_PRODUK = "Jagomat"
TAGLINE = "Jago karena tahu caranya."

# Ukuran lambang (mark) per konteks. Audit 3 Sep menemukan ikon brand yang
# sama dirender 20,8px di satu CSS dan 21,6px di CSS lain — akibat ukuran
# ditulis sebagai angka lepas per stylesheet, bukan token.
LOGO_TOPBAR = "26px"   # topbar & ikon kecil (<=32px): pakai mark-sederhana
LOGO_BADGE = "40px"    # badge bulat di kartu masuk / sapaan anak
LOGO_HERO = "80px"     # hero landing (>=48px): pakai mark-penuh

# Warna wordmark — satu nilai. Sebelumnya #0FA3A3 di satu tempat dan
# #0a7d7d (teal tua) di tempat lain, jadi nama produk berganti rona antar
# halaman.
WARNA_WORDMARK = AKSEN_MURID_UTAMA

# ─────────────────────────────────────────────────────────────────────
# Tipografi
# ─────────────────────────────────────────────────────────────────────

FONT_LAYAR = (
    '-apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif'
)
FONT_CETAK = '"Helvetica Neue", Arial, sans-serif'

# Ukuran teks dasar; skala tipe resmi di docs/design-system.md
UKURAN_BADAN_LAYAR = "16px"
UKURAN_BADAN_CETAK = "10.5pt"
LINE_HEIGHT = "1.55"

# Tipografi layar dewasa: admin/orang tua, bukan anak, soal, atau cetak.
# Body dan kontrol tetap 16px; hanya hierarki judul/statistik yang dipadatkan.
UKURAN_JUDUL_DEWASA = "clamp(1.375rem, 2.2vw, 1.625rem)"  # 22–26px
UKURAN_BAGIAN_DEWASA = "1.125rem"                         # 18px
UKURAN_ANGKA_DEWASA = "1.5rem"                            # 24px

# Angka besar funnel publik (harga dan skor): mockup funnel 16 Nov 2026.
# Dua ukuran eksplisit karena breakpoint 560px sudah dikunci mockup.
UKURAN_ANGKA_FUNNEL = "2.6rem"      # 41,6px, desktop
UKURAN_ANGKA_FUNNEL_HP = "2.25rem"  # 36px, <=560px

# Judul Stitch (publik, murid, judul halaman anak): skala sendiri, lebih besar.
UKURAN_JUDUL_STITCH = "1.75rem"   # 28px, h1.st
UKURAN_BAGIAN_STITCH = "1.25rem"  # 20px, h2.st

# Teks soal untuk anak (lembar kerja dan Latihan Lomba): satu skala supaya kalimat tanya tidak
# berganti ukuran/bobot antar permukaan (audit area anak #7, 22 Nov 2026).
UKURAN_SOAL = "1.125rem"  # 18px
BOBOT_SOAL = "600"
LINE_HEIGHT_SOAL = "1.5"

# ─────────────────────────────────────────────────────────────────────
# Spacing — skala 4px base (lihat docs/design-system.md)
# ─────────────────────────────────────────────────────────────────────

SP_1 = "0.25rem"   # 4px
SP_2 = "0.5rem"    # 8px
SP_3 = "0.75rem"   # 12px
SP_4 = "1rem"      # 16px
SP_5 = "1.5rem"    # 24px
SP_6 = "2rem"      # 32px

# ─────────────────────────────────────────────────────────────────────
# Radius
# ─────────────────────────────────────────────────────────────────────

RADIUS_KARTU = "12px"
RADIUS_SEDANG = "10px"
RADIUS_KECIL = "8px"
RADIUS_PIL = "999px"       # pilihan cara, badge
RADIUS_BULAT = "50%"       # nomor badge

# ─────────────────────────────────────────────────────────────────────
# Touch target
# ─────────────────────────────────────────────────────────────────────

TARGET_SENTUH = "44px"     # pedoman aksesibilitas WCAG 2.5.5
LEBAR_KONTEN = "46rem"     # maksimum lebar konten layar (kolom baca & form)
LEBAR_SHELL_GURU = "60rem"  # wadah topbar semua halaman guru (22 Nov 2026); isi boleh lebih sempit

# Landing publik = permukaan marketing, bukan kolom baca. 46rem di sana
# menyisakan ~776px kosong di laptop 1512px (terukur 4 Sep: konten 736px,
# 48,7% viewport — keluhan "tampilannya cuma separo"). 75rem = 1200px,
# sama dengan container mockup Stitch landing_page_desktop.
LEBAR_LANDING = "75rem"


# ─────────────────────────────────────────────────────────────────────
# Token Stitch (adopsi ui 2026-09-01 — lebih dekat Material 3 "surface")
# ─────────────────────────────────────────────────────────────────────

FONT_HEADLINE = (
    '"Plus Jakarta Sans", -apple-system, "Segoe UI", Roboto, sans-serif'
)
FONT_BODY = (
    '"Be Vietnam Pro", -apple-system, "Segoe UI", Roboto, sans-serif'
)
FONT_MONO = 'ui-monospace, "SF Mono", Menlo, Consolas, monospace'

BAYAR_CHIP_BIRU_LATAR = "#E3E9F6"
BAYAR_CHIP_BIRU_TEKS = "#23408e"

LATAR_SEKUNDER_LEMBUT = "#f6f3f2"   # surface-container-low (bg blok murid, grid halus)
LATAR_SEKUNDER_NETRAL = "#f0edec"   # surface-container (elemen di dalam kartu)
LATAR_ELEVASI         = "#ebe7e7"   # surface-container-high (hover ringan, level 2)
TEKS_VARIAN           = "#3d4949"   # on-surface-variant — pengganti TEKS_SUBTLE untuk kartu
BORDER_VARIAN         = "#bcc9c8"   # outline-variant (border kartu lembut, dekoratif)
BORDER_KONTROL        = "#7b8786"   # batas input/select/textarea >=3:1 di putih & cream

# Status
STATUS_DIAGNOSTIK_BG  = AKSEN_TEAL_TUA      # bg pill diagnostik (teal teks putih)
STATUS_DIAGNOSTIK_TEKS = TEKS_PUTIH
STATUS_LATIHAN_BG     = "#ffba4b"           # broader "latihan" (amber gelap)
STATUS_LATIHAN_TEKS   = "#291800"           # amber text on light pill

# Indikator fokus/hover (outline 2px, border fokus input): >=3:1 di cream.
FOKUS_AKSEN = AKSEN_TEAL_TUA

# ─────────────────────────────────────────────────────────────────────
# Token Figma v2 — sinkron dari file "Jagomat · Sistem Desain & Pilot UI"
# (pilot 2026-09-25). Hanya nilai yang BELUM ada di atas yang ditulis di sini;
# padanan yang sudah ada tidak diduplikasi (mis. cream = LATAR_MURID,
# teal-strong = AKSEN_TEAL_TUA, radius/lg 12 = RADIUS_KARTU,
# radius/pill = RADIUS_PIL, size/touch-min 44 = TARGET_SENTUH).
#
# Semua token blok ini sudah dipakai di CSS; aturan pemakaiannya di
# docs/design-system.md.
# ─────────────────────────────────────────────────────────────────────

# Warna hover tombol solid (Figma action/*-hover) — lebih gelap dari dasarnya.
AKSEN_KORAL_HOVER = "#ba3c2d"    # hover tombol coral (aksi utama)
AKSEN_TEAL_HOVER = "#0A4F4A"     # hover tombol teal, lebih gelap dari AKSEN_TEAL_TUA

# Balon penjelasan pola "ⓘ" (komponen Info di Figma: bg/tooltip & text/tooltip).
# Nilainya sama dengan token judul/putih supaya balon tetap tinggi kontras.
LATAR_TOOLTIP = BORDER_KUAT      # #16213e
TEKS_TOOLTIP = TEKS_PUTIH

# Geometri komponen Info "ⓘ" (Figma `Jagomat/Info` 28:14): lingkaran ikon 18px
# di dalam kotak sentuh 26x26, lebar maksimum balon 260px.
UKURAN_INFO = "18px"
TARGET_INFO = TARGET_SENTUH  # area klik 44px; jejak layout tetap 26px lewat margin negatif
LEBAR_TOOLTIP = "260px"

# Radius kartu konten utama versi Figma (22px); menu dropdown dan banner kecil
# tetap RADIUS_KARTU 12px, kontrol memakai RADIUS_SEDANG/RADIUS_KECIL.
RADIUS_KARTU_BESAR = "22px"

# Tinggi kontrol & CTA (ukuran Figma: kontrol 48, CTA utama 52) + ikon standar.
TINGGI_KONTROL = "48px"
LEBAR_LABEL_CHIP = "4rem"  # label "Jenis"/"Status" di baris chip Kotak masuk: lebar tetap supaya chip sejajar
TINGGI_CTA = "52px"
UKURAN_IKON = "24px"

# Ketebalan garis seperti di Figma (border/width & border/focus-width).
TEBAL_GARIS = "1px"
TEBAL_FOKUS = "2px"

# Lanjutan skala spacing 4px (SP_1..SP_6 sudah di atas: 4/8/12/16/24/32).
SP_7 = "3rem"                    # 48px
SP_8 = "4rem"                    # 64px

# ─────────────────────────────────────────────────────────────────────
# Pelengkap UI bersama. Ejaan nilai lama dipertahankan agar ekstraksi
# token tidak mengubah keluaran CSS, ukuran cetak, atau urutan cascade.
# Nilai khusus satu komponen tidak otomatis menjadi token global.
# ─────────────────────────────────────────────────────────────────────

# Teks invers versi CSS singkat; TEKS_PUTIH tetap untuk konsumen lama/SVG.
TEKS_INVERS = "#fff"
LATAR_NONAKTIF = "#f3f4f6"
LATAR_REVIEW = "#fff0d6"
TEKS_REVIEW = AKSEN_AMBER_TUA
GARIS_ISIAN = "#333"
GARIS_RESTATE = "#667"
BORDER_CORET = "#99a"
LATAR_CORET = "#fafafc"
TEKS_CENTANG = "#444"

# Cetak sengaja terpisah dari tema layar: tetap hemat tinta.
CETAK_TINTA = "#000"
CETAK_TEKS_SEKUNDER = "#333"
CETAK_GARIS_HALUS = "#666"
CETAK_GARIS_TULIS = "#c4c4c4"
CETAK_LATAR_PETUNJUK = "#f7f7f7"
CETAK_LATAR_TABEL = "#eee"

# Lembar latihan layar dibekukan byte-per-byte: gate rilis question pair
# menuntut render lembar identik antara writer dan image recovery. Ubah hanya
# bersama pembaruan pasangan recovery (docs/production-release.md).
LEMBAR_AKSEN = "#0a7d7d"

# Bayangan utuh, bukan warna RGB yang tercecer per stylesheet.
BAYANGAN_KARTU_GURU = "0 1px 3px rgba(22,33,62,0.04)"
BAYANGAN_KARTU = "0 4px 6px -1px rgba(0,0,0,0.05)"
BAYANGAN_KARTU_HOVER = "0 2px 8px rgba(0,106,106,0.12)"
BAYANGAN_MENU_GURU = "0 8px 24px rgba(0,0,0,.08)"
BAYANGAN_MENU = "0 8px 24px rgba(0,0,0,.10)"
BAYANGAN_NOMOR = "0 2px 6px rgba(0,0,0,.18)"
BAYANGAN_FOKUS_GURU = "0 0 0 2px rgba(15,163,163,0.12)"
BAYANGAN_FOKUS_RINGAN = "0 0 0 3px rgba(15,163,163,0.12)"
BAYANGAN_FOKUS = "0 0 0 3px rgba(15,163,163,0.18)"
BAYANGAN_FOKUS_PILIHAN = "0 0 0 3px rgba(15,163,163,0.20)"
BAYANGAN_FOKUS_KUAT = "0 0 0 3px rgba(15,163,163,0.28)"
BAYANGAN_SIMPAN = "0 4px 12px rgba(204,63,43,.25)"        # rona AKSEN_KORAL_TUA
BAYANGAN_SIMPAN_MURID = "0 4px 12px rgba(204,63,43,.30)"

# Skala teks kecil existing, bukan pembulatan/penyamaan hierarki.
UKURAN_TEKS_META = ".75rem"
UKURAN_TEKS_CATATAN = ".8125rem"
UKURAN_TEKS_LABEL = ".875rem"
UKURAN_TEKS_BANTUAN = ".9rem"

# Breakpoint dipakai di @media melalui interpolasi Python, bukan var(--…)
# (CSS custom property tidak berlaku pada kondisi media query).
BATAS_HP = "30rem"
BATAS_KOLOM_BACA = "46rem"
BATAS_TABLET = "48rem"
MULAI_DESKTOP = "64rem"

# Form akun: nilai lama, scoped; bukan skala spacing global baru.
AKUN_JARAK_AKSI = ".3rem"
AKUN_JARAK_FORM = ".4rem"
AKUN_JARAK_TOMBOL = ".6rem"
AKUN_JARAK_CATATAN = ".7rem"
AKUN_JARAK_BLOK = ".8rem"

# Gerak layar (CSS-only, Zero-JS): dipakai layar saja; cetak +
# prefers-reduced-motion wajib mematikannya di stylesheet.
DURASI_CEPAT = "0.15s"
DURASI_STANDAR = "0.35s"

# Profil anak (/anak/{id}) dan beranda guru — selaras mockup docs/mockup;
# dipakai child_*_style.py, child_header.py, mastery_report.py, style_stitch.py.
ANAK_LEBAR = "60rem"            # 960px lebar isi, sama di keempat tab
ANAK_GUTTER = "2rem"            # 32px sisi; 1rem di layar sempit
ANAK_TEKS = TEKS_JUDUL
ANAK_TEKS_REDUP = "#3F4654"
ANAK_TEKS_BANTUAN = "#4B5563"
ANAK_AKSEN = AKSEN_TEAL_TUA
ANAK_AKSEN_HOVER = AKSEN_TEAL_HOVER
ANAK_AKSEN_LATAR = "#E6F2EF"    # pilihan aktif, banner tautan
ANAK_BORDER = "#EADFCB"
ANAK_BORDER_PIL = "#D8CDB6"
ANAK_ABU_HANGAT = "#F4F1EA"     # kotak angka, blok cara
ANAK_PERHATIAN_LATAR = "#FEF0D0"
ANAK_PERHATIAN_TEKS = "#6B3F00"
ANAK_PERHATIAN_BORDER = "#E3B15A"   # tepi kartu anak yang menunggu tindakan guru
ANAK_BAIK_LATAR = "#DDF1E4"
ANAK_BAIK_TEKS = TEKS_TERSIMPAN
ANAK_NETRAL_LATAR = "#ECE7DA"
ANAK_NETRAL_TEKS = ANAK_TEKS_REDUP
ANAK_BATAS_HP = "43.75rem"      # 700px
ANAK_INFO_LATAR = "#E4E9F5"
ANAK_INFO_TEKS = "#1E3A8A"
ANAK_STATUS_DIPELAJARI = "#3F7FD1"  # bar status peta materi; biru agar tak sama dengan amber butuh tindakan
ANAK_STATUS_PERLU_CEK = "#B4423A"
ANAK_STATUS_BELUM = "#DAD3C3"
ANAK_LATAR_KARTU_HALUS = "#FFFDF9"   # kartu centang topik/remedial

# Header /anak/<id>, canvas Header Jagomat Anak; tidak mengubah token bersama.
ANAK_HEADER_BORDER_AKUN = "#E6D9C0"
ANAK_HEADER_AVATAR_LATAR = "#D5ECEC"
ANAK_HEADER_AVATAR_TEKS = AKSEN_TEAL_TUA
ANAK_HEADER_META = "#556060"
ANAK_HEADER_BAYANGAN = "0 3px 8px rgb(22 33 62 / 8%)"

# Admin adalah layout dari design system yang sama. Tema terang hanya alias
# token keluarga; custom property mempertahankan pilihan tema server-side.
# Gelap adalah adapter warna existing, bukan skala/komponen tersendiri.
ADMIN_LATAR_CERAH = LATAR_MURID
ADMIN_PERMUKAAN_CERAH = LATAR_KARTU
ADMIN_BORDER_CERAH = ANAK_BORDER
ADMIN_BORDER_KUAT_CERAH = BORDER_KONTROL
ADMIN_BORDER_PIL_CERAH = ANAK_BORDER_PIL
ADMIN_PEMISAH_CERAH = ANAK_BORDER
ADMIN_TEKS_CERAH = TEKS_JUDUL
ADMIN_REDUP_CERAH = TEKS_SUBTLE
ADMIN_AKSEN_CERAH = AKSEN_TEAL_TUA
ADMIN_AKSEN_TEKS_CERAH = AKSEN_TEAL_HOVER
ADMIN_AKSEN_LATAR_CERAH = ANAK_AKSEN_LATAR
ADMIN_AKSEN_BORDER_CERAH = BORDER_TERSIMPAN
ADMIN_BAIK_LATAR_CERAH = ANAK_BAIK_LATAR
ADMIN_BAIK_TEKS_CERAH = TEKS_TERSIMPAN
ADMIN_PERHATIAN_LATAR_CERAH = ANAK_PERHATIAN_LATAR
ADMIN_PERHATIAN_TEKS_CERAH = ANAK_PERHATIAN_TEKS
ADMIN_BANNER_LATAR_CERAH = LATAR_CATATAN
ADMIN_BANNER_BORDER_CERAH = BORDER_CATATAN
ADMIN_BANNER_TEKS_CERAH = ANAK_PERHATIAN_TEKS
ADMIN_BAHAYA_LATAR_CERAH = LATAR_GALAT
ADMIN_BAHAYA_BORDER_CERAH = BORDER_GALAT
ADMIN_BAHAYA_TEKS_CERAH = TEKS_GALAT
ADMIN_BAHAYA_TOMBOL_CERAH = AKSEN_KORAL_TUA
ADMIN_NETRAL_LATAR_CERAH = ANAK_NETRAL_LATAR
ADMIN_NETRAL_TEKS_CERAH = ANAK_NETRAL_TEKS
ADMIN_HOVER_CERAH = ANAK_LATAR_KARTU_HALUS
ADMIN_NAV_HOVER_CERAH = ANAK_ABU_HANGAT
ADMIN_URGEN_TITIK_CERAH = AKSEN_KORAL_TUA
ADMIN_URGEN_TEKS_CERAH = TEKS_GALAT
ADMIN_AKSEN_PERHATIAN_CERAH = AKSEN_AMBER_TUA
ADMIN_BAIK_TITIK_CERAH = AKSEN_TEAL_TUA
ADMIN_NETRAL_TITIK_CERAH = TEKS_SUBTLE
ADMIN_BIRU_LATAR_CERAH = BAYAR_CHIP_BIRU_LATAR  # mockup --biru-muda: chip Arsip Lomba
ADMIN_BIRU_TEKS_CERAH = BAYAR_CHIP_BIRU_TEKS  # mockup --biru-teks (7,86:1 di latar terang)

# Tema gelap admin: abu netral-hangat (sewarna krem mode terang). Kartu dipisah lewat beda permukaan
# (1,2:1 terhadap latar), bingkai dekoratif halus (1,5:1); bingkai kontrol tetap >= 3:1.
ADMIN_LATAR_GELAP = "#12110F"
ADMIN_PERMUKAAN_GELAP = "#252320"
ADMIN_BORDER_GELAP = "#433F39"
ADMIN_BORDER_KUAT_GELAP = "#85807A"
ADMIN_BORDER_PIL_GELAP = ADMIN_BORDER_GELAP  # garis pil dekoratif; label pil berteks
ADMIN_PEMISAH_GELAP = "#3B3732"
ADMIN_TEKS_GELAP = "#F5F1EA"
ADMIN_REDUP_GELAP = "#B8B1A6"
ADMIN_AKSEN_GELAP = "#5EC4B8"
ADMIN_AKSEN_TEKS_GELAP = "#7FD6CB"
ADMIN_AKSEN_LATAR_GELAP = "#173430"
ADMIN_AKSEN_BORDER_GELAP = "#3F7D76"
ADMIN_BAIK_LATAR_GELAP = "#123A28"
ADMIN_BAIK_TEKS_GELAP = "#7FE1A8"
ADMIN_PERHATIAN_LATAR_GELAP = "#422F13"
ADMIN_PERHATIAN_TEKS_GELAP = "#FFD184"
ADMIN_BANNER_LATAR_GELAP = "#3A2B14"
ADMIN_BANNER_BORDER_GELAP = "#79602F"
ADMIN_BANNER_TEKS_GELAP = "#FFE0A3"
ADMIN_BAHAYA_LATAR_GELAP = "#431E1D"
ADMIN_BAHAYA_BORDER_GELAP = "#88504C"
ADMIN_BAHAYA_TEKS_GELAP = "#FFB4AC"
ADMIN_BAHAYA_TOMBOL_GELAP = "#F27068"
ADMIN_NETRAL_LATAR_GELAP = "#35322D"
ADMIN_NETRAL_TEKS_GELAP = "#DBD5CB"
ADMIN_HOVER_GELAP = "#2D2A27"
ADMIN_NAV_HOVER_GELAP = "#33302C"
ADMIN_URGEN_TITIK_GELAP = "#FF7B72"
ADMIN_URGEN_TEKS_GELAP = "#FFACA6"
ADMIN_AKSEN_PERHATIAN_GELAP = "#F8B65D"
ADMIN_BAIK_TITIK_GELAP = "#4FD08A"
ADMIN_NETRAL_TITIK_GELAP = "#9F988D"
ADMIN_BIRU_LATAR_GELAP = "#1E2B4D"
ADMIN_BIRU_TEKS_GELAP = "#B7C8F2"  # 8,33:1 di latar gelap

ADMIN_LATAR = "var(--admin-latar)"
ADMIN_PERMUKAAN = "var(--admin-permukaan)"
ADMIN_BORDER = "var(--admin-border)"
ADMIN_BORDER_KUAT = "var(--admin-border-kuat)"
ADMIN_BORDER_PIL = "var(--admin-border-pil)"
ADMIN_PEMISAH = "var(--admin-pemisah)"
ADMIN_TEKS = "var(--admin-teks)"
ADMIN_REDUP = "var(--admin-redup)"
ADMIN_AKSEN = "var(--admin-aksen)"
ADMIN_AKSEN_TEKS = "var(--admin-aksen-teks)"
ADMIN_AKSEN_LATAR = "var(--admin-aksen-latar)"
ADMIN_AKSEN_BORDER = "var(--admin-aksen-border)"
ADMIN_BAIK_LATAR = "var(--admin-baik-latar)"
ADMIN_BAIK_TEKS = "var(--admin-baik-teks)"
ADMIN_PERHATIAN_LATAR = "var(--admin-perhatian-latar)"
ADMIN_PERHATIAN_TEKS = "var(--admin-perhatian-teks)"
ADMIN_BANNER_LATAR = "var(--admin-banner-latar)"
ADMIN_BANNER_BORDER = "var(--admin-banner-border)"
ADMIN_BANNER_TEKS = "var(--admin-banner-teks)"
ADMIN_BAHAYA_LATAR = "var(--admin-bahaya-latar)"
ADMIN_BAHAYA_BORDER = "var(--admin-bahaya-border)"
ADMIN_BAHAYA_TEKS = "var(--admin-bahaya-teks)"
ADMIN_BAHAYA_TOMBOL = "var(--admin-bahaya-tombol)"
ADMIN_NETRAL_LATAR = "var(--admin-netral-latar)"
# Gelembung pesan WhatsApp admin (mockup .gelembung): hijau muda, ekor kiri-bawah; gelap = hijau tua yang setara.
GELEMBUNG_WA_CERAH = "#E7F7E3"  # pratinjau pesan WhatsApp (mockup admin)
GELEMBUNG_WA_GELAP = "#203B2D"
ADMIN_GELEMBUNG_LATAR_CERAH = GELEMBUNG_WA_CERAH
ADMIN_GELEMBUNG_LATAR_GELAP = GELEMBUNG_WA_GELAP
ADMIN_GELEMBUNG_LATAR = "var(--admin-gelembung-latar)"
ADMIN_GELEMBUNG_RADIUS = "14px 14px 14px 4px"
ADMIN_NETRAL_TEKS = "var(--admin-netral-teks)"
ADMIN_HOVER = "var(--admin-hover)"
ADMIN_NAV_HOVER = "var(--admin-nav-hover)"
ADMIN_URGEN_TITIK = "var(--admin-urgen-titik)"
ADMIN_URGEN_TEKS = "var(--admin-urgen-teks)"
ADMIN_AKSEN_PERHATIAN = "var(--admin-aksen-perhatian)"
ADMIN_BAIK_TITIK = "var(--admin-baik-titik)"
ADMIN_NETRAL_TITIK = "var(--admin-netral-titik)"
ADMIN_BIRU_LATAR = "var(--admin-biru-latar)"
ADMIN_BIRU_TEKS = "var(--admin-biru-teks)"
ADMIN_SIDEBAR = "264px"  # mockup admin: sidebar 264 px (hanya dipakai panel admin)
# Kerangka admin ikut mockup (8 Des 2026). Token murid/guru di atas tidak diubah; token ini khusus admin.
ADMIN_JARAK_JEJAK = "6px"  # mockup .jejak: jarak antar butir
ADMIN_JARAK_GRUP_MENU = "20px"  # mockup .grp: jarak antar grup menu
ADMIN_TEKS_GRUP_MENU = "11px"  # mockup .grp: label grup menu
ADMIN_PADDING_LABEL_GRUP = "0 12px 6px"  # mockup .grp: padding label grup
ADMIN_PADDING_BUTIR_MENU = "0 14px"  # mockup .menu button: padding butir menu
ADMIN_TINGGI_LENCANA = "20px"  # mockup .badge: tinggi lencana menu
ADMIN_SUDUT_LENCANA = "10px"  # mockup .badge: radius lencana menu
ADMIN_PADDING_LENCANA = "0 6px"  # mockup .badge: padding lencana menu
ADMIN_SUDUT_KARTU = "16px"
ADMIN_ISI_KARTU = "24px 28px"
ADMIN_ISI_KARTU_HP = "20px"
ADMIN_JARAK_BLOK = "28px"
ADMIN_JUDUL_HALAMAN = "28px"
ADMIN_JUDUL_HALAMAN_HP = "24px"
ADMIN_LEBAR_ISI = "84rem"
ADMIN_PADDING_ISI = "32px 48px 64px"
ADMIN_PADDING_ISI_HP = "20px 16px 40px"
ADMIN_TINGGI_TOMBOL = "44px"
ADMIN_PADDING_TOMBOL = "0 16px"
ADMIN_SUDUT_TOMBOL = "12px"
ADMIN_TINGGI_TOMBOL_KECIL = "36px"
ADMIN_PADDING_TOMBOL_KECIL = "0 12px"
ADMIN_SUDUT_TOMBOL_KECIL = "10px"
ADMIN_TINGGI_CHIP = "40px"
ADMIN_PADDING_CHIP = "0 14px"
ADMIN_SUDUT_CHIP = "20px"
ADMIN_PADDING_CHIP_STATUS = "2px 10px"
ADMIN_SUDUT_CHIP_STATUS = "12px"
ADMIN_PADDING_CACAH = "0 7px"
ADMIN_TINGGI_INPUT = "44px"  # mockup input: kontrol form admin 44 px; TINGGI_KONTROL (48) tetap global
ADMIN_SUDUT_CACAH = "10px"
ADMIN_JARAK_KOSONG = "20px"  # mockup .kosong: jarak ikon dan teks
ADMIN_PADDING_KOSONG = "36px 32px"  # mockup .kosong: padding keadaan kosong
ADMIN_PADDING_KOSONG_HP = "24px 18px"  # mockup HP .kosong


# ─────────────────────────────────────────────────────────────────────
# Landing Cek Kemampuan gaya playful (v4, 19 Nov 2026)
# ─────────────────────────────────────────────────────────────────────
# Tint ubin ikon (latar lembut + ikon warna tua); teal dan amber memakai
# ANAK_AKSEN_LATAR dan LATAR_REVIEW yang sudah ada.
LATAR_UBIN_KORAL = "#FFE7E2"
LATAR_UBIN_NAVY = "#E8ECF6"
LATAR_UBIN_MINT = "#DDF3F3"
# Glyph dekoratif (+ × ÷ ½) di hero; variasi ukuran lewat transform: scale().
UKURAN_DOODLE = "3.6rem"
# Tepi bawah tombol coral (efek timbul), lebih gelap dari AKSEN_KORAL_TUA.
AKSEN_KORAL_TEPI = "#8f2a1d"
# Teks di atas teal tua (AKSEN_TEAL_TUA): kontras 5,5:1 dan 4,85:1.
TEKS_DI_TEAL = "#e3f2ee"
TEKS_DI_TEAL_REDUP = "#cfe6e0"
# Teks di atas navy (TEKS_JUDUL): kontras 14:1 dan 10,3:1.
TEKS_DI_NAVY = "#eef1f7"
ADMIN_BILAH_LATAR_CERAH = TEKS_JUDUL  # bilah simpan sakelar: navy di terang, sama seperti sebelumnya
ADMIN_BILAH_TEKS_CERAH = TEKS_DI_NAVY
ADMIN_BILAH_LATAR_GELAP = "#35322D"  # latar bilah di tema gelap (tidak sama dengan kartu gelap)
ADMIN_BILAH_TEKS_GELAP = "#F5F1EA"
ADMIN_BILAH_LATAR = "var(--admin-bilah-latar)"
ADMIN_BILAH_TEKS = "var(--admin-bilah-teks)"
TEKS_DI_NAVY_REDUP = "#c9d0e4"
# Jalur bar/cincin yang belum terisi dan garis kisi buku latihan.
LATAR_JALUR_BAR = "#e2e6ef"
GARIS_KISI = "#eef1f7"
# Putih bening di atas teal tua: chip fakta, doodle dan garis dekoratif.
LATAR_BENING_PUTIH = "rgba(255,255,255,.14)"
DOODLE_PUTIH = "rgba(255,255,255,.13)"
GARIS_BENING_PUTIH = "rgba(255,255,255,.25)"
# Bayangan timbul "tepi bawah" tanpa blur.
BAYANGAN_TIMBUL_TIPIS = "0 3px 0 rgba(22,33,62,.12)"
BAYANGAN_TIMBUL_SEDANG = "0 5px 0 rgba(22,33,62,.12)"
BAYANGAN_TIMBUL_HALUS = "0 3px 0 rgba(22,33,62,.06)"
BAYANGAN_TIMBUL_GELAP = "0 3px 0 rgba(0,0,0,.15)"
BAYANGAN_TIMBUL_KARTU = "0 8px 0 rgba(0,0,0,.14)"
BAYANGAN_MASKOT = "drop-shadow(0 6px 0 rgba(0,0,0,.15))"

# ─────────────────────────────────────────────────────────────────────
# Laporan Peta Kemampuan playful (v4, 19 Nov 2026): /contoh-peta-kemampuan dan
# lembar 1 halaman. Kit merek: tint per materi, bayangan timbul, lapisan putih
# di atas hero teal. Nilai sama dengan mockup tim/founder; hanya dipakai
# peta_style.py, peta_style_lembar.py, dan SVG peta_donat.py/peta_ikon.py.
# ─────────────────────────────────────────────────────────────────────
LAPORAN_TINT_KORAL = "#FFE7E2"
LAPORAN_TINT_NAVY = "#E8ECF6"
LAPORAN_TINT_MINT = "#DDF3F3"
LAPORAN_BORDER_KORAL = "#f5c2b8"
LAPORAN_BORDER_NAVY = "#cfd7ea"
LAPORAN_BORDER_MINT = "#cfe7df"
LAPORAN_KERTAS_GARIS = "#eef1f7"
LAPORAN_GRID_BAR = "#e2e6ef"
LAPORAN_TEKS_HERO = "#d9efea"
LAPORAN_TEKS_KONSUL = "#e6e9f2"
LAPORAN_MEJA_LEMBAR = "#d9d4cc"
LAPORAN_PUTIH_10 = "rgba(255,255,255,.1)"
LAPORAN_PUTIH_14 = "rgba(255,255,255,.14)"
LAPORAN_PUTIH_16 = "rgba(255,255,255,.16)"
LAPORAN_PUTIH_22 = "rgba(255,255,255,.22)"
LAPORAN_PUTIH_25 = "rgba(255,255,255,.25)"
LAPORAN_SIMBOL_TEAL = "rgba(15,107,100,.12)"
LAPORAN_BAYANGAN_UBIN = "0 3px 0 rgba(22,33,62,.12)"
LAPORAN_BAYANGAN_TOMBOL = "0 3px 0 rgba(22,33,62,.15)"
LAPORAN_BAYANGAN_TIMBUL = "0 4px 0 rgba(0,0,0,.12)"
LAPORAN_BAYANGAN_TIMBUL_KUAT = "0 5px 0 rgba(0,0,0,.14)"
LAPORAN_BAYANGAN_LEMBAR = "0 6px 24px rgba(0,0,0,.18)"

# Latihan Lomba: warna gambar SVG soal (kontras jelas untuk anak, bukan warna merek).
GEO_LOMBA_MERAH = "#d94a3d"
GEO_LOMBA_BIRU = "#3b82c4"
GEO_LOMBA_KUNING = "#f2c94c"
GEO_LOMBA_HIJAU = "#6aa84f"
GEO_LOMBA_HIJAU_MUDA = "#c8e0c0"   # sel kisi satuan
GEO_LOMBA_KREM = "#f5e6a8"         # papan kisi, kartu
GEO_LOMBA_BIRU_MUDA = "#c8dcec"    # persegi ditempel
GEO_LOMBA_GARIS = TEKS_UTAMA
GEO_LOMBA_LATAR = LATAR_KARTU

# Laporan Peta versi 3 (F6): adegan peta, pulau materi, dan grafik waktu per soal. Warna yang sudah ada dipakai ulang.
LAPORAN_V3_LANGIT_ATAS = "#DDF2F3"
LAPORAN_V3_LANGIT_BAWAH = "#E9F6EC"
LAPORAN_V3_RUMPUT = "#BFE3B4"
LAPORAN_V3_RUMPUT_TUA = "#A9D99C"
LAPORAN_V3_TEPI_PETA = "#CFE6DD"
LAPORAN_V3_JALUR = "#C9A574"
LAPORAN_V3_PAPAN = "#8A5A2B"
LAPORAN_V3_PAPAN_TEKS = "#FFF3DC"
LAPORAN_V3_PAPAN_TEPI = "#6A4220"
LAPORAN_V3_PULAU_BAYANG = "#9CCB8E"
LAPORAN_V3_HERO_ATAS = "#FFF3D6"
LAPORAN_V3_HERO_BAWAH = "#FFFDF7"
LAPORAN_V3_HERO_TEPI = "#F1DDB0"
# Amber muda untuk teks di atas AKSEN_TEAL_TUA: 4,97:1 (AKSEN_MURID_AMBER hanya 3,47:1).
LAPORAN_V3_AMBER_DI_TEAL = "#FFE0A3"
LAPORAN_V3_HIJAU = "#2E9E6B"
LAPORAN_V3_KORAL_MUDA = "#FDE7E3"
LAPORAN_V3_BATANG_SALAH = "#F2A49B"
LAPORAN_V3_BATANG_CEPAT = "#7C8BA8"
LAPORAN_V3_BATANG_CEPAT_TERANG = "#B9C2D3"
LAPORAN_V3_BATANG_ABU = "#C9CED8"
LAPORAN_V3_RATA = "#9AA3B5"
LAPORAN_V3_PENUTUP_BAWAH = "#13857C"
LAPORAN_V3_PENUTUP_TEKS = "#d4ece9"
LAPORAN_V3_JENIS_KONSEP = "#E5484D"
LAPORAN_V3_JENIS_LANGKAH = "#FF9F43"
LAPORAN_V3_JENIS_TELITI = "#F4C542"

# ─────────────────────────────────────────────────────────────────────
# Panel Guru v2 (sinkron mockup 1 Des 2026) — nilai yang belum punya
# padanan di atas. Semua warna/ukuran kustom mockup tinggal di sini supaya
# modul halaman tetap bebas hexliteral (test_ui_tokens).
# ─────────────────────────────────────────────────────────────────────
PG_SUBTLE = "#5b6463"                 # teks sekunder panel guru
PG_PLACEHOLDER = "#8a9392"            # placeholder kolom cari
PG_SEL_KALENDER = "#F7F3EA"           # sel jam kosong kisi jadwal
PG_HIJAU_BORDER = "#BFE3CB"           # tepi kartu pengganti diterima
PG_BIRU_BORDER = "#9fb2e0"            # tepi blok jadwal ulang
PG_KERTAS_CORET = "#DDE6F2"           # garis kertas coretan
PG_KORAL_TEPI = "#9b2e20"             # bayangan bawah tombol koral
PG_AMBER_TEPI = "#C98500"             # bayangan bawah tombol amber
PG_BAYANGAN_BINGKAI = "0 20px 50px rgba(22,33,62,.10)"
PG_BAYANGAN_CARI = "0 12px 30px rgba(22,33,62,.14)"
PG_SOAL_SALAH_LATAR = "#FFFBFA"      # latar kartu soal salah (sangat pucat)

# ─────────────────────────────────────────────────────────────────────
# Mode gelap Panel Anak: palet "Laut Malam" (17 Des 2026). Dipakai
# `harian_gelap.GAYA_HARIAN_GELAP` (halaman Latihan Harian anak) saat perangkat
# memilih gelap. Rasio kontras tiap pasangan dijaga test_harian_gelap.py.
# ─────────────────────────────────────────────────────────────────────
MALAM_LATAR = "#0B1524"               # latar halaman
MALAM_KARTU = "#192D42"               # kartu soal, pilihan, kotak cara
MALAM_BORDER = "#2C4560"              # garis dekoratif (tepi kartu, garis topbar)
MALAM_TEKS = "#EAF3FC"                # teks utama; 16,3:1 di latar, 12,5:1 di kartu
MALAM_REDUP = "#B0C4D9"               # teks sekunder; 10,2:1 di latar
MALAM_AKSEN = "#58DFCB"               # teal: pilihan terpilih, merek, progres terisi
MALAM_AKSEN_LATAR = "#103A44"         # isi pilihan terpilih
MALAM_BATAS_PILIHAN = "#7C95B0"       # bingkai pilihan biasa; 5,9:1 di latar, 4,5:1 di kartu
MALAM_LENCANA = "#2E4862"             # lingkaran huruf A-D yang belum dipilih
MALAM_FOKUS = "#FFD166"               # cincin fokus keyboard; amber supaya beda dari teal terpilih
MALAM_PROGRES_KOSONG = "#33495F"      # segmen progres yang belum dikerjakan
MALAM_BAIK_LATAR = "#123A2C"
MALAM_BAIK_BORDER = "#4FD08A"
MALAM_BAIK_TEKS = "#8CE8B4"
MALAM_SALAH_LATAR = "#41201F"
MALAM_SALAH_BORDER = "#F27068"
MALAM_SALAH_TEKS = "#FFB4AC"
MALAM_HANGAT_LATAR = "#3A2B14"        # banner "belum tepat": hangat, bukan merah
MALAM_HANGAT_BORDER = "#A8873F"
MALAM_HANGAT_TEKS = "#FFE0A3"
MALAM_ALAS_DIAGRAM = "#F2F6FA"        # alas terang lokal untuk SVG bertinta gelap
MALAM_SOROT = "#FFC46B"               # kata yang ditekankan di gelembung maskot (terang: koral)

# ─────────────────────────────────────────────────────────────────────
# Halaman TKA (`/tka`, desain disetujui Pemilik 30 Des 2026): adegan kamar malam
# dan teks di atas latar gelap/toska. Warna lain memakai token yang sudah ada.
# ─────────────────────────────────────────────────────────────────────
TKA_MALAM_DINDING = "#223055"
TKA_MALAM_JENDELA = "#0f1830"
TKA_MALAM_KUSEN = "#3a4a78"
TKA_MALAM_BULAN = "#FFF1CF"
TKA_MALAM_MEJA = LAPORAN_V3_PAPAN
TKA_MALAM_MEJA_TEPI = "#a9713a"
TKA_MALAM_SOROT = "#FFD37A"
TKA_MALAM_GARIS = "#3a4666"
TKA_MALAM_TEKS = "#e6eaf4"          # teks di atas navy (TEKS_JUDUL)
TKA_MALAM_SOROT_TEKS = "#FFE2A3"    # kalimat penenang dan judul agenda
TKA_TOSKA_TEKS_LEMBUT = "#dcefeb"   # teks pendukung di atas AKSEN_TEAL_TUA
# Ukuran huruf desain `/tka` yang tidak ada di skala layar; dipakai juga angka skor tryout.
TKA_UKURAN_RINCI = "15px"           # teks padat di kartu dan agenda
TKA_UKURAN_ANTAR = "17px"           # paragraf pengantar, tombol, pertanyaan FAQ
TKA_UKURAN_SUBJUDUL = "19px"
TKA_UKURAN_TANGGAL = "21px"
TKA_UKURAN_MEREK = "24px"           # nama di bilah atas; sama dengan topbar murid
TKA_UKURAN_SKOR_CONTOH = "26px"
TKA_UKURAN_HARGA = "34px"
TKA_UKURAN_ANGKA_HP = "44px"
TKA_UKURAN_ANGKA = "56px"
TKA_UKURAN_SOAL = "19px"            # soal kuis dan angka langkah di layar sempit
TKA_UKURAN_HITUNG = "20px"          # hitungan di "Caranya", jawaban di kotak pembanding
TKA_UKURAN_SKOR = "60px"
# Tampilan baru (31 Des 2026): tombol timbul dan status jawaban.
TKA_TOMBOL_TEPI_KORAL = "#8f2a1d"   # sisi bawah tombol AKSEN_KORAL_TUA; sisi tombol teal memakai AKSEN_TEAL_HOVER
TKA_BENAR_TEPI = "#2f8a57"          # tepi pilihan yang tepat di atas ANAK_BAIK_LATAR
TKA_RUAS_KELIRU = "#FFE0A3"         # ruas kemajuan soal yang belum tepat, di atas teal
