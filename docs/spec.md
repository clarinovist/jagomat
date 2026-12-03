# Jagomat — Spesifikasi ringkas

Ringkasan produk; detail di [referensi produk](product-reference.md), status dan
pekerjaan tersisa di [status proyek](status-proyek.md), arsitektur di [context.md](context.md).
Bukan keputusan produk baru atau bukti deployment.

## Tujuan dan pengguna

Latihan matematika SD untuk persiapan OSN/SASMO, diprioritaskan sebagai alat guru
les **in-house** untuk menentukan satu langkah belajar berikutnya. Sasaran jenjang
kelas 1 SD–kelas 9 dibuka bertahap (keputusan pemilik 28 Okt 2026); saat ini latihan
berkonten P3–P6 dan profil anak menyimpan kelas sekolah 1–6. Topik `bilangan-dasar`
menambah penjumlahan teks untuk Latihan manual P1 (hasil ≤10) / P2 (11–20). Source juga
memuat pengurangan, bilangan yang hilang, nilai tempat, dan membandingkan (tanda <, >, =)
untuk P1 (bilangan ≤20, tambah-kurang ≤10) / P2 (≤100, tambah-kurang ≤20); jenis itu hanya
dibuat bila `OSN_DASAR_LENGKAP=1` (bawaan kode 0; **produksi 1 sejak 6 Nov 2026** atas
keputusan pemilik setelah self-review, bukan ulasan guru independen), sedangkan pembaca
selalu mengenalnya. Recovery `c58390a` (writer katalog1/teori1) mengenal kelima jenis.
Topik `bilangan-sekolah` (P3–P5, mode sekolah: nilai tempat, mengurutkan, penjumlahan/pengurangan
bersusun, perkalian/pembagian, kalimat matematika; semua teks angka) hanya dibuat bila
`OSN_BILANGAN_SEKOLAH=1` (bawaan kode 0; **produksi 1 sejak 23 Nov 2026** setelah ulasan Mutia atas
rentang dan malrule) dan **hanya untuk Latihan manual guru dan lembar cetak**: tidak masuk Campuran,
siklus terpandu, Pendamping, atau sisi murid.
Topik `matematika-awal` ("Matematika Awal"; level P1 sampai P6) mengisi bab Kurikulum Merdeka SD yang
belum cukup soal dengan 25 jenis soal (teks, dan bergambar lewat keluarga visual `matematika-awal` yang flagnya belum menyala): P1 `kenali_bentuk`, `ukur_satuan_tak_baku`,
`baca_diagram_gambar`, `bilang_benda_awal`, `tambah_kurang_20`, `kenali_bangun_awal`; P2 `kenali_bentuk`, `pola_posisi`,
`pecahan_setengah`, `waktu_berat_awal`, `turus_gambar_awal`, `tambah_kurang_100`, `kenali_bangun_awal`, `baca_jam_awal`; P3 `ukur_konversi_awal`,
`unsur_bangun_datar`; P4 `pecahan_senilai_desimal`, `luas_petak_volume_kubus`, `ciri_komposisi_bangun`;
P5 `bandingkan_ciri_bangun`, `keliling_gabungan`, `ukur_sudut_awal`, `piktogram_lima_awal`; P6 `peluang_dasar`, `pecahan_bilangan_asli_desimal`, `pecahan_campur_awal`, `tampak_kubus_awal`.
Status bab di `/admin/kurikulum` (40 bab): 40 "Sudah ada soal", 0 "Perlu disempurnakan", 0 "Belum ada
soal" di kode lokal (22 Nov 2026; belum push/deploy). Jenis berkecocokan "ada" menaikkan bab dengan sub-materi yang
tertutup soal teks (K1 B1, K1 B6, K2 B2, K3 B4, K4 B2, K4 B4, K4 B5, K5 B4, K6 B1 lewat `pecahan_campur_awal`;
K2 B4, K2 B5, K3 B3, K5 B7, K6 B4 atas keputusan pemilik 21 Nov 2026). K3 B5 dan K4 B6 "ada" lewat pelatih `statistika`
yang `wajib_visual` (flag visual menyala di produksi per `/opt/osn/visual.conf`, dibaca 21 Nov 2026). Sembilan bab
bergambar lewat keluarga `matematika-awal` (K1 B4, K1 B7, K1 B8, K2 B3, K2 B6, K2 B8, K5 B6, K5 B8, K6 B3)
"ada" mengandaikan flag keluarga itu, yang BELUM menyala di produksi dan tak boleh sebelum recovery/reader membaca
skema `adegan_awal` (tanpa flag soalnya teks yang tetap bisa dijawab). Celah isi yang dicatat untuk ulasan Mutia:
K5 B6 belum memuat sudut bertolak belakang/sehadap, K5 B8 tanpa gambar setengah dan tanpa membuat piktogram dari tabel,
K2 B6 "Membandingkan berat" hanya teks, jam hanya jam penuh dan setengah.
Sama seperti `bilangan-sekolah`, topik ini **hanya untuk Latihan manual guru dan lembar cetak** (bukan
Campuran, siklus, Pendamping, sisi murid). Karena memuat P3+ ia bukan "materi dasar": `OSN_MATERI_DASAR`
tidak menyembunyikannya. Pembuatan di balik `OSN_MATEMATIKA_AWAL` (env-only, "0"/"1", **bawaan 1** atas
keputusan pemilik 21 Nov 2026, jadi menyala otomatis di image yang memuat kode ini). Rentang angka,
malrule, dan fakta bangun datar belum diulas Mutia/guru.
Soal dalam lembar tidak kembar hingga seluruh domain level terpakai; setelah itu
pengulangan diizinkan. Latihan satu topik menawarkan kartu Variasi Dasar 1/2 dengan contoh
hanya untuk materi dasar; bawaan tetap otomatis dan tingkat anak tidak berubah. Form Buat latihan guru kini hanya satu topik (atau Campuran): mode "Dari hasil terbaru" (remedial) dan "Gabungan topik" dihapus 2 Des 2026 karena tak dipakai; sesi lama berjenis remedial atau bertopik gabungan tetap terbaca dan tampil.
`OSN_MATERI_DASAR=0` (bawaan kode; **produksi 1 sejak 4 Nov 2026** atas keputusan pemilik) menyembunyikan penawaran dan menolak pembuatan materi
dasar, termasuk draf Pendamping; sesi yang sudah ada tetap dapat dibaca, ditinjau, dicetak, dan dilaporkan.
Visual, cerita, dan integrasi siklus menyusul. Tingkat internal siswa,
siklus dan pilot tetap P3–P6 (keputusan 30 Okt 2026). Batas klaim publik di
[referensi workflow](workflow-reference.md#konteks-kurikulum--batas-klaim-produk). Pengembangan
pivot memakai data sintetis; pilot dengan data nyata perlu keputusan dan gerbang
privasi tersendiri. Peran teknis `guru` mencakup orang tua dan hanya mengelola data
miliknya; `murid` mengerjakan latihan; `admin` mengelola lintas keluarga dengan
batas khusus. **Akun anak (23 Nov 2026; produksi aktif sejak rilis 7a4d388: sakelar `DAFTAR_AKUN_ANAK` = 1 lewat
`visual.conf`, lembaga antrean id 1 "jagomat" milik `koordinator-jagomat`; lihat Fitur di bawah):** pendaftaran publik
membuat akun anak; orang tua melihat hasil lewat halaman orang tua di akun anak (anak boleh ikut
melihat, kecuali orang tua memasang PIN tirai); `guru` khusus guru les; anak pendaftar dipegang
lembaga Jagomat lalu dipindah ke guru anggota; Latihan Harian per tingkat (Rp39.000/bulan,
Rp299.000/tahun, termasuk untuk murid les; mesin soal Latihan Harian = F4, langganan = F5 di bawah). Pada UI guru, orang dewasa disebut **Guru/Anda**, **Pendamping** nama AI.
**Pemilik les** adalah akun guru yang oleh admin dijadikan pemilik sebuah lembaga
(tersimpan di DB, bukan peran baru di berkas akun). Admin mengatur lembaga, anggota,
dan pembubaran di `/admin/lembaga` (setiap aksi tulis meminta sandi admin; pembubaran juga meminta nama
lembaga diketik persis, divalidasi di server); satu guru maksimal satu lembaga; login guru yang
masih terikat lembaga tidak bisa dihapus. Pemilik les hanya melihat ringkasan per guru
anggota di `/lembaga` (anak, jumlah sesi, sesi terakhir, menunggu konfirmasi) dan bisa
memindahkan anak antar guru lembaganya; ia **tidak** membuka sesi/jawaban anak guru lain.
Pindah ditolak bila anak sedang punya sesi berjalan; nama kembar di guru tujuan tidak menolak,
tetapi nama anak diberi pembeda "(2)", "(3)", dst. (ditolak hanya bila pembeda habis di "(99)").
Pemilik les juga bisa **memindahkan banyak anak sekaligus** ke satu guru tujuan: centang anak di `/lembaga`
(HTML native, satu form per seksi guru asal: daftar centang hanya berisi anak guru itu dan pilihan tujuan tidak memuat guru asal; maksimal 50 per permintaan; `POST /lembaga/pindah-banyak`), satu transaksi semua-atau-tidak-sama-sekali
dengan kewenangan yang sama seperti pindah satu anak (anak dan tujuan penghuni lembaga yang sama, selain itu 404 identik).
Seluruh permintaan ditolak tanpa mengubah apa pun, dengan jumlah anak bermasalah di pesan, bila ada anak yang
sudah di guru tujuan, bersesi berjalan, atau pembeda nama habis; nama kembar (juga antar anak dalam batch) diberi
pembeda, dan tiap anak mendapat satu jejak pindah.
Admin yang melepas anggota hanya menghapus keanggotaannya: **anaknya tetap milik guru itu** (keputusan Pemilik KP-33,
2 Des 2026; tanpa perpindahan, nama, atau jejak pindah baru, dan sesi berjalan tidak menahan lepas). Pemilik les tidak
lagi melihat atau memindahkan anak itu; aksinya dicatat di log server (lembaga, id guru, jumlah anak, pelaku) dan di jurnal `lembaga_jurnal` (append-only, hanya id akun dan jumlah anak, tanpa nama atau data anak). Setiap aksi lembaga (buat, tambah, lepas, bubarkan, ganti koordinator) menulis jurnalnya dalam transaksi yang sama; galat jurnal membatalkan aksinya. Kartu tiap lembaga di `/admin/lembaga` menampilkan "Riwayat aksi" 20 aksi terakhir. Hapus keluarga guru yang memiliki/menjadi anggota lembaga juga menulis baris `bubarkan`/`lepas` (id guru pseudonim, pelaku penanda sistem) di transaksi penghapusan yang sama.
Riwayat belajar ikut anak, jejak pindah append-only. Guru lain mendapat 404 identik.
**Akses alat diagnosis guru (keputusan Pemilik K1 = (a), 2 Des 2026; kode lokal, belum dirilis):** sesi, lembar,
lampiran, bagikan, hapus, konfirmasi/tinjauan, `/anak/<id>`, dan laporan boleh dipakai admin, guru pemilik keluarga
(`siswa.pemilik`), ATAU guru dengan penugasan aktif atas anak itu (Private, kelompok Mini, ganti guru permanen; order
aktif). Guru pengganti izin satu sesi tidak; akses penugasan berakhir saat order tidak aktif. Setelah ganti guru
permanen, hanya guru hasil ganti terakhir yang memegang order; guru asal kehilangan akses dan anak hilang dari daftar Murid
v2-nya (kecuali ia pemilik keluarga). Daftar Murid v2 menampilkan juga "Anak di akunmu" (anak `siswa.pemilik` = guru,
tanpa order) dengan profil `/guru/anak/<id>`. Sejak P8d, guru (bukan admin) yang membuka ruang kerja lama `/anak/<id>` saat v2 hidup dialihkan ke profil itu (tab Latihan & Diagnosis); guard akses sama, yang tidak berhak tetap 404 identik. Chip `?jenis=` (P6e): Semua, Private (tabel saja), Anak saya (anak
`siswa.pemilik` = guru), Perlu ditinjau (tugas menunggu periksa, laporan sesi belum dikirim, catatan akhir belum ditulis,
atau sesi perlu ditinjau); semua chip hanya menyaring murid milik guru sesi, nilai asing = Semua. Tab Latihan & Diagnosis (v2) memuat Buat sesi (Latihan campuran, Latihan
cepat, Tes diagnostik baku; POST `/guru/anak/<id>/sesi` dengan token + cek asal, layanan sama dengan rute lama), daftar
sesi (Tinjau/Cetak/Bagikan/Hapus lewat rute lama), fokus putaran (maks 2, baca-saja), dan jumlah kode B/K/H/E/N/T bulan
ini (konfirmasi aktif saja, hanya sisi guru). Saat Panel Guru v2 hidup, layar Tinjau sesi `/sesi/<id>` untuk guru tampil
di shell v2 dengan jejak ke tab itu, dan redirect setelah hapus/batalkan/cabut tautan kembali ke tab tersebut (tujuan
dihitung server; admin dan v2 mati tetap tampilan lama). Beranda v2 memuat kartu "Latihan mandiri" (bila ada anak di
akun guru) yang menaut ke "Anak di akunmu", bukan ke daftar latihan lama. Lonceng v2 membuka layar Notifikasi
`/guru/notifikasi` (hanya guru, v2 + `notifikasi_guru_aktif` hidup, selain itu 404 identik; tombol Tandai dibaca memakai
POST lama lalu kembali ke layar itu); jejak Laporan sesi dan catatan akhir paket v2 tidak lagi menaut ke "Setelah sesi" v1. Catatan akhir paket tampil di shell v2
(subjudul jenis + sesi selesai, penghitung 0/600; server tetap membatasi 600, field form sama). Akun guru v2 `/akun`
satu halaman: Nomor WhatsApp (POST `/akun/kontak` lama; GET `/akun/kontak` dialihkan ke `/akun#wa`), kata sandi, dan
Anak saya + Tambah anak; Langganan tidak tampil, kartu Data Pendamping tetap; kelola kelas/hapus anak tetap di
`/akun?section=siswa`. Admin dan v2 mati tetap halaman lama.
Satu guard
`guru_akses`; DB jadwal tak terbaca = tolak (pemilik tetap). Baca foto AI tetap hanya pemilik keluarga (kuota keluarga).

## Cakupan aktif

Rincian per fitur (dengan tanggal keputusan, rute, dan sakelar) ada di
[cakupan fitur rinci](cakupan-rinci.md); keadaan live per layar di [peta layar](peta-layar.md).

- **Inti belajar:** generator soal deterministik, lembar cetak, latihan daring/manual, foto
  atau isi lembar, Tes Diagnostik Baku, tinjauan guru dengan diagnosis B/K/H/E/T/N, dan
  lembar persiapan sesi. HP anak adalah jalur utama sesi les.
- **Ruang anak:** Beranda → Latihan → Riwayat → Perkembangan dengan satu CTA dari reducer;
  Latihan Harian, Ulangi soal salah, dan Latihan Lomba di balik sakelarnya masing-masing.
- **Akun anak dan orang tua:** pendaftaran publik membuat akun anak; orang tua melihat hasil
  lewat halaman orang tua di akun anak (bisa dipasangi PIN tirai): cek kemampuan, Peta
  Kemampuan (otomatis, dengan jalur Guru sebagai cadangan), tagihan, jadwal, laporan, tugas.
- **Guru les:** Panel Guru (jadwal, kelas, kehadiran dan jurnal, tugas dari guru, izin,
  pengganti, kode anak, editor Peta). Guru hanya melihat anak miliknya.
- **Penjualan dan pembayaran:** Paket Belajar, langganan Latihan Harian, Private dan Mini
  Class, transfer rekening dengan verifikasi admin, dan halaman Pembayaran bersama.
- **Admin:** menu berkelompok (Hari ini, Pembayaran, Anak & orang tua, Guru, Harga & rekening,
  Lembaga, Konten, Kurikulum, Pengaturan layanan, Riwayat, Laporan). Daftar sakelar dan
  nilainya di [katalog sakelar](katalog-sakelar.md); siapa melihat apa di
  [matriks akses](matriks-akses.md).
- Akses awal **nonkomersial**. Fondasi paket/pembayaran tidak berarti trial,
  kampanye, checkout v2, refund atau penegakan paket telah dibuka.

## Kontrak belajar dan perlindungan

**Pemetaan → fokus → intervensi/contoh → terbimbing → penguatan → evaluasi
berjeda → checkpoint → maju/eskalasi.** [Kontrak lengkap](siklus-belajar-terpandu.md).

- Bukti hanya snapshot outcome append-only yang dikonfirmasi eksplisit; status
  review mutable bukan bukti. Koreksi menginvalidasi bukti aktif tanpa menulis ulang histori.
- Maksimal dua fokus `(template_id, kode_intervensi, malrule_id)`. B/K/H/E/N/T
  mempunyai tindakan masing-masing; T lewat pengenalan, bukan langsung remedial.
- Benar belum cukup tanpa penjelasan. Evaluasi ≥4 probe/fokus; checkpoint 28 hari
  ≥3 probe/fokus; gagal kedua/tidak ada alternatif → eskalasi. Syarat kelulusan
  lengkap tetap mengikuti kontrak, bukan jumlah soal saja. Checkpoint yang lebih dini
  dari 28 hari tidak dihitung sebagai retensi, meski sesinya ada.
- Jawaban angka ditulis bebas: pemisah ribuan titik atau spasi (`8.000`, `8 000`)
  dibaca sebagai bilangan bulat; koma tetap desimal. Format salah bukan alasan
  mencatat jawaban benar sebagai salah.
- Manual/PG/terbimbing/penguatan tidak otomatis menjadi bukti penguasaan;
  konteks profil/representasi dan provenance tidak dicampur diam-diam.
- Guru asing mendapat **404 identik**, tanpa efek samping; murid tidak menerima
  kunci, malrule, diagnosis atau laporan. Admin tidak mengubah akun sesama admin.
- Data anak, credential, sesi, wawancara dan backup tidak masuk Git/log/fixture.
  Kontak hanya untuk orang dewasa pembayar demi penagihan (keputusan 6 Nov 2026), bukan
  kontak anak/orang tua murid. Satu-satunya kontak terstruktur: nomor WhatsApp per akun
  (`kontak_akun`, kunci `id_akun`, tanpa kunci ke data anak), wajib hanya pada pendaftaran
  jalur funnel (`/daftar?jalur=cek`, di balik `FUNNEL_AKTIF`, bawaan mati) dan dilengkapi akun lama
  lewat `/akun/kontak` (guru). Tidak tampil ke murid/tautan; retensi 12 bulan sejak aktivitas
  terakhir akun. Kontak ikut terhapus saat loginnya dihapus (admin hapus login, hapus siswa, hapus akun murid);
  nama orang tua (`kontak_nama`, 2-60 karakter, tanpa kontrol/arah teks, tanpa "@" dan paling banyak lima angka)
  hanya diisi admin di form Orang tua, hanya tampil samar di halaman admin (Anak & orang tua, Penempatan), dan
  tidak pernah ke murid, guru, tautan orang tua, CSV, log, atau layanan AI; ikut terhapus bersama kontak;
  sapuan berkala di pemeliharaan server menghapus sisa yatim dan yang kedaluwarsa, dan ditahan bila akan
  menghapus yatim melebihi batas aman (peringatan agregat tanpa id/nomor). Hapus keluarga memerlukan verifikasi,
  preview/backup/cutover; bukan sekadar menghapus login atau bukti immutable.
- Halaman publik funnel `/cek-kemampuan` dan `/paket-coba` (Fase 1) ada di balik `FUNNEL_AKTIF` (bawaan
  mati: halaman "belum dibuka"). Sejak 20 Nov 2026 beranda `/` untuk pengunjung anonim memakai landing
  `/cek-kemampuan` yang sama saat `FUNNEL_AKTIF` hidup; saat mati `/` kembali ke landing lama (guru/admin login
  tetap ke berandanya). Sejak 19 Nov 2026 (Keputusan 19) `/cek-kemampuan` bergaya playful (bagian cerita statis,
  demo tebak langkah, satu CTA; bagian harga hanya hasil gratis, tawaran Rp49.000 ada di halaman hasil dan FAQ) dan `/contoh-peta-kemampuan` menampilkan contoh laporan Peta Kemampuan v1 sintetis memakai renderer nyata `peta_laporan_ortu_pages.blok_peta` (skor/kategori, `<meter>` per materi, materi perlu dilatih, catatan Guru "Ditinjau Guru Jagomat", kartu konsultasi & kelas Rp300.000/bulan; tanpa tab Pola kesalahan atau peringkat)
  plus lembar A4 1 halaman `/contoh-peta-kemampuan/lembar`. Sejak 21 Nov 2026 (Keputusan 20) kartu kelas di akhir laporan contoh menampilkan kelas kecil Jagomat dari katalog Paket Belajar (Mini Class Rp300.000 per bulan, 8 pertemuan x 60 menit, online lewat Zoom atau Google Meet, maksimal 5 anak; tautan dikirim setelah pendaftaran; tagihannya lewat Paket Belajar di bawah); halaman publik landing/`/paket-coba` tetap tanpa harga kelas. Laporan nyata pesanan berbayar terbit otomatis (Peta otomatis); jalur Guru di `/anak/<id>/peta` tetap cadangan; agregat skor per kelas belum dibangun. Fase 2: cek gratis per anak di `/cek-kemampuan/mulai` (centang persetujuan wajib,
  tersimpan), `/hasil`, `/tautan` (peran guru; anak mengerjakan lewat `/mulai/<token>` yang ada); sesi biasa PG 15 soal
  (`tujuan='bebas'`, bukan bukti siklus). Pendaftaran jalur cek mewajibkan kelas. Halaman siap mulai menawarkan
  "Kerjakan di HP ini" (`cara=hp_ini`: sesi login dihapus di server, lalu anak dibawa ke tautan) atau "Di HP/tablet anak"
  (QR); cek berjalan dilanjutkan lewat `/tautan` dengan status X/15. Untuk sesi cek (dan hanya saat `FUNNEL_AKTIF`),
  `/mulai/<token>` memakai tampilan anak khusus: satu soal per layar, jeda regang setelah soal 5 dan 10, peta soal,
  Kumpulkan, layar Hore berbasis usaha (jumlah soal dijawab, tanpa benar/salah/skor); sesi biasa tak berubah. Topik cek
  mengikuti kelas (kelas 3: berhitung sekolah, geometri datar, statistika; 4: berhitung sekolah, pengukuran, geometri datar;
  5–6: aritmetika dasar, aritmetika lanjut, geometri datar; 1–2: bilangan dasar), 5 soal per topik; nama materi boleh tampil
  di layar anak (hanya nama, bukan label kemampuan). Orang tua
  kembali lewat `/masuk?lanjut=/cek-kemampuan/hasil` (allow-list persis dua rute cek, peran guru). Hasil gratis hanya skor (benar/15), kategori, ringkasan nama topik (label awam dari `topik_awam`; hasil lama tersimpan dipetakan saat render), berlabel "belum
  ditinjau guru". **Pengecualian bercakupan sempit** atas larangan skor/persentase di laporan orang tua (Keputusan 17): skor cek
  dihitung di `cek_gratis` dan tidak lewat `parent_report_snapshot`. Bahan mentah dihapus 30 hari setelah selesai (sapuan
  `sapu_cek_gratis` dijadwalkan harian lewat `cek_retensi.py` + cron host); turunan tetap selama akun aktif. Data perilaku per soal
  (detik mengerjakan dan jumlah ganti jawaban, tanpa isi jawaban) ikut terhapus bersama sesinya dan tidak pernah tampil ke murid. Akun funnel tetap akun guru biasa, jadi halaman guru
  yang ada (mis. `/sesi/<id>`) tetap terjangkau; bagian "terkunci" hanya berlaku di halaman hasil cek.
- Fase 3 (Paket Coba sekali bayar Rp49.000, kode selesai, **belum aktif**): guru yang cek anaknya sudah selesai dan punya WhatsApp
  bisa memesan lewat `/paket-coba/pesan` dan memantau di `/pesanan` (QR QRIS via Midtrans, jendela bayar bisa dibuka ulang
  sampai batas). Nominal selalu konstanta server; status lunas hanya dari ledger yang diisi provider (callback atau periksa
  server-ke-server), tidak dari URL/form. Pembayaran hanya hidup bila tiga syarat terpenuhi: `FUNNEL_AKTIF`, sakelar pembayaran
  efektif, dan tahap `checkout`; selain itu halaman status jujur/404 dan POST tanpa efek. Admin memantau di `/admin/pesanan`
  (daftar minimal dengan kolom Laporan, periksa status, catat refund manual, catat voucher dipakai; tanpa API refund; refund ditolak sesudah voucher dipakai). Belum ada worker rekonsiliasi; kebijakan refund dan
  hapus keluarga vs catatan keuangan menunggu keputusan Pemilik. Di halaman pesanan akun anak (murid), pembeli yang sudah lunas
  melihat kartu "Deposit dan laporan" (Rp49.000 menjadi deposit yang memotong tagihan bulan pertama kelas bersama Guru bila mendaftar, berlaku 90 hari, status deposit, janji terbit tanpa angka jam (kalimat "Laporan langsung terbit setelah pembayaran terverifikasi"; status terlambat dihitung di `purna.py` dengan SLA 48 jam internal); deposit ditahan sementara bila pembayaran order perlu diperiksa tim; tanpa kode voucher dan tanpa tombol).
  Tidak ada uang kembali otomatis dan tidak ada pilihan pembeli (keputusan Pemilik 24 Nov 2026): bila laporan terlambat, kartu meminta maaf dan meminta pembeli menghubungi tim lewat WhatsApp; terbitnya laporan dicatat otomatis oleh jalur Guru atau Peta otomatis (admin tidak mencatat terbit). Halaman orang tua menampilkan teks status terbit bila sudah terbit serta tautan "Lihat potongan & rincian pesanan" ke `/murid/pesanan`. Kebijakan privasi menjelaskan bahan mentah cek dihapus 30 hari sementara laporan Peta tersimpan hingga keluarga dihapus.
  Jalur transfer rekening (verifikasi manual admin, **belum aktif**): bila `PESANAN_TRANSFER_AKTIF=1`, funnel aktif, runtime produksi ada,
  dan admin sudah mengisi rekening, `/pesanan` menawarkan "Bayar lewat transfer" (nominal Rp49.000 + kode unik, harus persis) dan
  unggah bukti (JPEG/PNG/PDF, maks 5 MB, maks 5 bukti); QRIS tampil sebagai pilihan kedua bila Midtrans juga terbuka. Status
  `menunggu_verifikasi`/`ditolak`; lunas hanya setelah admin menyetujui. Admin memverifikasi di `/admin/pesanan` (tab Menunggu
  verifikasi, pratinjau bukti, setujui atau tolak dengan alasan, sandi ulang) dan mengisi rekening di `/admin/pesanan/rekening`; guru dapat
  membuka waktu pembayaran baru (maks 5 jendela) bila waktu habis tanpa bukti dan Midtrans tertutup. Satu akun hanya boleh punya satu
  pesanan menunggu verifikasi; admin melihat penanda "Menunggu > 72 jam", "Dibayar lewat dua jalur" (QRIS + transfer, cek refund), dan
  peringatan bila berkas bukti identik muncul di order lain. Bukti dihapus 30 hari sesudah keputusan lewat CLI operator dan tidak ikut backup.
- **Panel Guru v2 (Rilis R2, 1 Des 2026, di balik sakelar bawaan MATI)**:
  - `pengganti_tawar_aktif`: alur tawaran kelas pengganti (`tawar -> terima/tolak -> konfirmasi`, tunjuk langsung K4 tetap berlaku) di `/admin/jadwal/pengganti` dan Panel Guru; akses terbatas K5 (target, nama anak, topik lemah Peta, catatan persiapan guru utama) dicabut otomatis setelah laporan sesi berstatus `terkirim`.
  - `honor_guru_aktif`: aturan persentase honor (bawaan 50% Private, 25% Mini Class, tanggal bayar 5) di `/admin/honor`, hitung berbasis `kelas_tagihan.nominal / 8` hanya untuk sesi `hadir` dan laporan `terkirim` (pengganti dibayar satu kali ke guru pelaksana; guru sesi = penulis catatan terkirim, bukan guru kelompok sekarang), sunting rekening guru di detail guru admin (`/admin/guru/rekening`), ekspor CSV aman (`/admin/honor/csv`), dan halaman `/guru/honor` dengan nomor rekening tersamar (`****1234 — ubah lewat admin`).
  - `notifikasi_guru_aktif`: notifikasi in-app Panel Guru (`/guru/notifikasi/baca`), antrean WhatsApp admin ke guru (K9) di `/admin/kelas/pesan-wa/guru`, serta ringkasan serah terima murid (K8) di `/admin/kelas/serah-terima` dan `/guru/serah-terima/baca` (hanya `guru_tujuan` yang berhak melihat dan menandai dibaca).
- **Fase 7-1 — Kunci tingkat Latihan Harian (2 Des 2026, plan Kritis `docs/plan/2026-12-02-fase7-kunci-tingkat-latihan-harian.md`; kode lokal, belum dirilis):** guru pemilik murid dapat memasang/mlepas kunci tingkat (`harian_tingkat.KODE_SAH`) lewat kartu Latihan Harian di profil murid v2, dengan token dan `POST /guru/murid/kunci-tingkat` (404 identik untuk guru lain). Anak hanya mendapat soal pada tingkat terkunci: beranda Latihan Harian menyembunyikan pilihan kelas dan POST `tingkat` asing tidak pernah dipakai. Dua tabel aditif lazy di `latihan.db` (`harian_kunci_tingkat`, `harian_kunci_log` append-only) tidak menaikkan `VERSI_SKEMA` dan ikut dihapus bersama keluarga. Tidak ada kunci jawaban, malrule, atau diagnosis yang tampil ke sisi guru maupun anak. **Kontrak berubah** → rilis berikutnya wajib preflight/backup/migrasi.
- **Sinkron gaya Panel Guru v2 dengan mockup (2 Des 2026, plan lokal `docs/plan/2026-12-02-sinkron-gaya-ruang-guru.md`; masih di balik sakelar yang sama, tanpa rute tulis atau kontrak data baru):** gaya bersama kartu/chip/tombol (`guru_v2_style.py`) dan bingkai (`guru_v2_shell.py`) dipakai semua halaman v2; topbar lama diganti merek + profil guru di sidebar dan bilah cari + lonceng di semua halaman (K5). R1 kisi jam × hari Jadwal Mengajar + agenda HP; R2 tabel Murid Private hanya paket `private` (K1), lima tab profil, Mini Class, dan form "Laporan sesi kelompok" di detail kelompok yang memakai builder form dan POST `/guru/pertemuan/<id>` yang sama (token, validasi, kepemilikan 404 identik); R3 Tugas & Penilaian, Periksa (K2 label "Kunci <nilai>" di sisi guru lewat `guru_periksa_baca.soal_tinjauan`, K3 hanya soal salah/bercoretan + ringkasan; kunci tetap tidak pernah tampil di sisi anak), Laporan sesi, Honor, Ketersediaan, dan Beranda. Sakelar mati = halaman v1 byte-identik; `PROBE_KONTRAK` tidak berubah.
- [Backup operasional](operational-backup.md) manual mencakup core, riset dan foto;
  scheduler/off-site otomatis belum tersedia, bukan janji pemulihan seluruh VPS.

## Batas dan keputusan

Batch katalog aktif dan bank kalimat tidak mengesahkan seluruh katalog. Revisi
penilaian1/pilot bank dan [draf koreksi lanjutan2](catalog-followup.md) tetap
offline/default0; playbook masih draf; efektivitas
pada guru/anak belum dibuktikan. Pancingan dan tiga playbook `berhitung-sekolah` yang
live 15 Nov 2026 masih **draf belum direview manusia**, dan pemetaan terpandu P3
bergeser karena topik baru (tiga pola keluar, tiga masuk) atas pilihan pemilik —
bukan hasil ulasan guru. Tidak menjanjikan siap juara atau penguasaan seluruh
kurikulum. Pekerjaan [dibatalkan/ditunda](status-proyek.md) tidak dibuka otomatis.

Acuan: [playbook](playbook-guru.md) · [Pendamping](pendamping-runtime.md) ·
[paket](subscription-packages.md) · [privasi/dukungan](support-operations.md) ·
aturan proyek. Perubahan cakupan harus memperbarui ringkasan ini
bersama kontrak detail; status operasi dicatat terpisah di runbook rilis.
