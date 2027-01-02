# Jagomat — Spesifikasi ringkas

Ringkasan produk; detail di [referensi produk](product-reference.md), status dan
pekerjaan tersisa di [status proyek](status-proyek.md), arsitektur di [context.md](context.md).
Bukan keputusan produk baru atau bukti deployment.

## Tujuan dan pengguna

Latihan matematika SD untuk persiapan OSN/SASMO, diprioritaskan sebagai alat guru les **in-house**
untuk menentukan satu langkah belajar berikutnya. Rincian (topik, jenjang, lembaga, akses guru) ada di
[cakupan fitur rinci](cakupan-rinci.md#tujuan-dan-pengguna-rinci).

- **Jenjang:** sasaran kelas 1 SD–kelas 9 dibuka bertahap (keputusan pemilik 28 Okt 2026); tingkat internal,
  siklus terpandu, dan pilot tetap P3–P6. Batas klaim publik di
  [referensi workflow](workflow-reference.md#konteks-kurikulum--batas-klaim-produk).
- **Topik tambahan** (bilangan dasar lengkap, Bilangan Sekolah, Matematika Awal, materi dasar) selalu tersedia;
  sakelarnya dipensiunkan 15 Des 2026 ([katalog sakelar](katalog-sakelar.md#sakelar-pensiun)). Bilangan Sekolah dan
  Matematika Awal hanya untuk Latihan manual guru dan lembar cetak, bukan Campuran, siklus, atau sisi murid.
- **Peran:** `murid` (anak) mengerjakan latihan; `orang_tua` (keputusan Pemilik 24 Des 2026, sakelar
  `akun_orang_tua_aktif`, hidup di produksi) memegang satu akun per keluarga untuk beberapa anak; orang tua dari akun anak
  lama yang belum disambungkan melihat hasil di halaman orang tua di akun anak (bisa dipasangi PIN tirai); `guru` khusus guru les; **pemilik les** = guru pemilik lembaga
  (bukan peran baru); `admin` mengelola lintas keluarga dengan batas khusus. Pendaftaran publik membuat akun orang tua beserta anak pertamanya
  yang dipegang lembaga Jagomat lalu dipindah ke guru anggota.
- **Akses guru:** alat diagnosis anak hanya untuk admin, guru pemilik keluarga, atau guru dengan penugasan aktif
  atas anak itu; selain itu 404 identik. Rincian di [matriks akses](matriks-akses.md).
- **Pengecualian palang (Pemilik 7 Des 2026):** kartu Persiapan lomba di halaman orang tua (yang juga terbuka dari
  akun anak dan tautan) menampilkan "Sering salah" (6 percobaan terakhir per jenis) dan contoh soal BARU berikut
  jawaban serta langkahnya, dan di akun anak (bukan tautan) satu tautan "Mulai Latihan Fokus" ke pengantar Fokus bila Fokus tersedia untuk anak itu (Pemilik 17 Des 2026); soal sesi anak tetap tertutup dan contoh hari itu tidak dipakai di Latihan Fokus. Belajar jenis soal (Pemilik 16 Des 2026; `lomba_belajar_aktif`) menampilkan kunci dan langkah soal Belajar ke anak; soal itu tidak pernah sama dengan soal tersimpan anak.
  Di balik `ortu_bantu_ai_aktif` (bawaan mati; Pemilik 14 Des 2026) contoh itu membawa tombol "Bantu jelaskan dengan
  AI" yang hanya menyalin pertanyaan (contoh, langkah, jawaban, kelas; tanpa nama dan tanpa jawaban anak) ke papan
  klip; aplikasi tidak memanggil AI. Sakelar yang sama (Pemilik 17 Des 2026) menampilkan tombol "Salin pertanyaan untuk
  AI" pada soal salah/kosong di hasil Latihan Lomba anak (satu soal: soal, pilihan, jawaban benar, langkah; tanpa nama,
  jawaban anak, dan label kesalahan); halaman guru tidak memilikinya.
  Tombol "Tonton caranya" (Pemilik 17 Des 2026, tanpa sakelar baru) muncul di hasil anak (soal salah/kosong), contoh Belajar
  jenis soal, dan contoh "Sering salah" hanya untuk jenis yang videonya ditempel admin di Admin > Lomba > Video (link
  YouTube, atau berkas Jagomat sendiri `https://video.jagomat.id/NNN-vVV.mp4`, 25 Des 2026); pemutar baru dimuat setelah
  tombol ditekan.
- **Batas bayar:** 72 jam. Bukti transfer yang ditolak sesudah batas itu lewat memberi orang tua 24 jam untuk unggah ulang dengan nominal sama ([alur status](alur-status.md)).
- **Akun guru (K2):** admin membuat akun dari Buat akun guru dengan nama pengguna, WhatsApp, lembaga, kelas, dan sandi admin. Sandi awal dibuat sistem, tampil sekali sebagai pop-up (tanpa redirect, `no-store`; tombol Salin sandi dan Salin pesan untuk guru, sama untuk Reset sandi guru), dan hanya hash yang disimpan; admin menyerahkannya secara privat. Sandi admin salah membuat form tampil lagi dengan isian dibawa dan pesan jelas; Reset sandi guru yang ditolak (sandi admin salah, belum verifikasi, sandi baru pendek) tetap di tinjauan dengan pesan sebabnya. Replay token yang sama tidak membuat akun lagi.
- Pengembangan memakai data sintetis; pilot dengan data nyata perlu keputusan dan gerbang privasi tersendiri.


## Cakupan aktif

Rincian per fitur (dengan tanggal keputusan, rute, dan sakelar) ada di
[cakupan fitur rinci](cakupan-rinci.md); keadaan live per layar di [peta layar](peta-layar.md).

- **Inti belajar:** generator soal deterministik, lembar cetak, latihan daring/manual, foto
  atau isi lembar, Tes Diagnostik Baku, tinjauan guru dengan diagnosis B/K/H/E/T/N, dan
  lembar persiapan sesi. Papan coret per soal (PNG tanpa AI) tersimpan untuk tugas guru dan sesi buatan guru,
  bukan cek gratis/cek ulang; hanya guru tertaut dan admin yang membukanya. HP anak adalah jalur utama sesi les.
- **Ruang anak:** Beranda → Latihan → Riwayat → Perkembangan dengan satu CTA dari reducer;
  Latihan Harian, Ulangi soal salah, dan Latihan Lomba di balik sakelarnya masing-masing; Latihan Fokus (soal yang perlu diulang) di balik `lomba_fokus_aktif` (bawaan mati) dan tidak masuk nilai terbaik; Belajar jenis soal (pilih satu jenis dari bank event, contoh berjawaban, lalu 5 soal tanpa waktu dengan umpan balik per soal) di balik `lomba_belajar_aktif` (bawaan mati), tanpa sesi lomba sehingga di luar nilai, banding, tren, target, dan Sering salah. Bank soal lomba per event: Level 1 (bawaan) atau Level 2 (pengembangan materi yang sama ke level lomba berikutnya untuk keempat topik; topik yang belum punya cukup jenis Level 2 memakai soal Level 1), Persiapan OSN-K, atau Persiapan OSN-P (Bank Soal OSN SD, keputusan Pemilik 13 Des 2026: soal buatan Jagomat bergaya OSN 2022-2026, bukan salinan naskah; lima topik silabus; OSN-K Simulasi 30 pilihan ganda, OSN-P Simulasi 20 isian, 60 menit; Latihan 10 soal; Skor OSN berbobot mudah 1, sedang 1,25, sulit 1,5, salah 0, tampil di hasil anak dan Guru). Event OSN dibuat admin lewat form event (tanpa seed otomatis); satu program aktif per anak lewat penugasan event; hanya admin yang menyalakan atau mematikan Mode Lomba anak, guru hanya memantau dan mengatur target (keputusan Pemilik 15 Des 2026). Bank kelas SASMO (`sasmo_p2`..`sasmo_p6`: pilihan ganda 5 opsi A-E, Simulasi 25 soal = 15 PG + 10 isian 0-9999, skor Simulasi awal 15, PG +2/-1/0, isian +4, lantai 0, maks 85; Latihan skor biasa; durasi 90/20 menit diatur admin per event; soal buatan Jagomat dari analisis jenis soal SASMO 2019-2024, bukan salinan naskah: 28 jenis di lima topik termasuk bergambar, spasial, dan logika jujur-bohong; kelas 2 memakai 19 jenis yang dikecilkan angkanya plus 13 jenis khas kelas 2 (enam dari paper P2: persamaan lambang, pola berulang, jarak tiang, urutan berbaris, konversi satuan, ambil tanpa melihat; tujuh jenis baru 16 Des 2026 atas keputusan Pemilik: menyusun bilangan dari kartu angka, angka hilang, tumpukan kubus, jaring kubus, teka-teki kisi, piktogram dan tabel turus, antrean), tanpa pecahan, peluang, atau aljabar; sejak 16 Des 2026 delapan di antaranya (persamaan lambang, pola berulang, urutan berbaris, menyusun bilangan, antrean, teka-teki kisi, tumpukan kubus, jaring kubus) juga ada di kelas 3-6 dengan angka dan langkah lebih sulit, ditambah tanda operasi yang hilang (kelas 2-6), tampak kubus (kelas 3-6), serta persen dalam cerita dan campuran (kelas 5-6), dan sejak 17 Des 2026 tiga jenis yang jarang keluar: kartu bilangan diputar terbalik (kelas 2-6), mewarnai peta (kelas 3-5), jadwal tercepat (kelas 3-4); Simulasi bagian A 15 PG urut mudah-sulit, bagian B 10 isian dengan nomor 16 menghitung bangun dan nomor 25 kriptaritma) bisa dipilih admin bila sakelar admin `OSN_LOMBA_SASMO` hidup (`/admin/sakelar`, env hanya fallback; bawaan mati; aman dinyalakan sejak recovery memahami 5 pilihan).
- **Tampilan anak:** beranda anak punya pilihan Ikut HP (bawaan) / Terang / Gelap di bagian bawah; pilihan tersimpan di kuki peramban, hanya memengaruhi halaman anak (`/murid`), tanpa data anak.
- **Akun anak dan orang tua:** pendaftaran publik membuat akun anak, lalu layar Akun siap
  (nama login tanpa sandi/kontak) mengarah ke cek gratis; orang tua melihat hasil
  lewat halaman orang tua di akun anak (bisa dipasangi PIN tirai): cek kemampuan, Peta
  Kemampuan (otomatis, dengan jalur Guru sebagai cadangan), tagihan, jadwal, laporan, tugas.
  Masuk umum tetap di `/masuk`. Untuk bekerja bersamaan di perangkat tim, buka `/admin/masuk` dan `/guru/masuk`. Keluar dari setiap panel sebelum menyerahkan perangkat. Untuk lupa sandi anak, admin memverifikasi pemohon
  lewat jalur terpisah lalu membuat **sandi sementara** dari tab Login detail anak (dibuat sistem,
  tampil sekali sebagai pop-up dengan Salin pesan untuk orang tua, `no-store`, perlu sandi admin; tanpa reset
  otomatis; login murid baru dan reset sandi login memakai pop-up yang sama). Persetujuan awal: tombol utama
  hanya menyimpan pilihan opsional yang dicentang.
- **Email orang tua** (31 Des 2026, tanpa sakelar): form daftar akun orang tua mewajibkan email; akun lama mengisi,
  mengganti (wajib sandi akun), atau menghentikannya di `/orang-tua/email` (kartu ajakan di beranda bila belum aktif).
  Konfirmasi pertama sekaligus mengabarkan akunnya sudah jadi, dengan tautan bahan TKA untuk keluarga TKA. Kabar (tagihan,
  bukti transfer, masa paket, pengganti/guru baru, kelompok, catatan les) baru dikirim sesudah alamat dikonfirmasi, satu
  email per momen, tanpa nama, nilai, atau jawaban anak, lewat Resend; tanpa `RESEND_API_KEY` tidak ada yang dikirim.
  Email konfirmasi dibatasi per akun, per kotak surat, dan per IP pendaftaran (lewat batas: daftar tetap jalan, alamat
  menunggu). Galat email tidak menggagalkan daftar, login, pembayaran, atau pemeliharaan. Alamat tidak tampil ke anak, tautan
  `/ortu/`, guru, URL, atau log; dihapus bersama akun atau setelah 365 hari tanpa aktivitas.
- **Lupa sandi akun orang tua lewat email:** `/lupa-sandi` menerima nomor WhatsApp dan mengirim tautan (1 jam, sekali pakai)
  hanya ke email yang sudah dikonfirmasi; jawabannya sama untuk nomor apa pun. Sesudah diganti semua sesi lama mati dan pengguna masuk
  sendiri. Email belum dikonfirmasi atau dihentikan, serta akun anak, guru, dan admin, tetap lewat admin. Sandi yang disetel admin
  menghapus email akun itu; orang tua mengisinya lagi. Admin memantau pengiriman di `/admin/email` dan papan Hari ini.
- **Akun orang tua** (sakelar `akun_orang_tua_aktif`, hidup di produksi sejak 24 Des 2026): `/daftar` meminta nomor WhatsApp, email, sandi, nama anak,
  kelas, dan tujuan (nilai sekolah, persiapan lomba, atau kebiasaan latihan), lalu membuat akun orang tua beserta anak
  pertamanya. Tujuan dan sumber tautan (`?dari=`, kode tetap) dicatat terpisah dari akun; gagal mencatat tidak
  menggagalkan pendaftaran. Orang tua masuk dengan nomor itu, membuat PIN 4 angka,
  dan menyerahkan HP lewat **mode anak**: sesi orang tua diganti sesi murid, dan kembali hanya dengan PIN (5 kali salah =
  hanya sandi). Dari beranda orang tua: hasil, laporan, tagihan, dan pembelian per anak, tambah anak, login anak sendiri,
  ganti PIN dan sandi. Anak yang sudah punya wali tidak bisa membuka halaman orang tua dan pembelian dari sesinya. Akun
  anak lama disambungkan admin setelah memastikan pemohon, tidak pernah otomatis dari nomor yang sama; login, riwayat,
  dan pembayaran anak tidak dipindah. Sakelar yang dimatikan lagi hanya menutup pendaftaran baru.
- **Tryout TKA kelas 6** (keputusan Pemilik 30 dan 31 Des 2026; tertutup sampai soal dan PDF lengkap): `/tka` dan tryout 1
  tanpa daftar; tryout 2-3, ringkasan, dan panduan orang tua butuh akun. 30 soal dicicil 3 bagian tanpa
  batas waktu dan boleh dilanjut hari lain di perangkat yang sama; hasil keluar sesudah ketiganya selesai. Pilihan "seperti ujian"
  tetap 30 soal dalam 75 menit. Jawaban hanya tersimpan di
  peramban perangkat itu, tidak dikirim ke server; kunci dan pembahasan diminta terpisah sesudah anak menekan Selesai.
  Pintunya di halaman publik: tautan "TKA Kelas 6" di menu (tetap tampil di HP) dan pita di bawah pembuka beranda; tombol
  utama beranda tetap tes gratis. Di layar lebar halaman TKA memakai dua kolom, dan tryout menampilkan daftar nomor di sebelah soal.
  `/tka` berbicara ke orang tua: tombol utamanya daftar, disusul contoh hasil, contoh satu pembahasan, dan yang didapat gratis
  (keputusan Pemilik 31 Des 2026); tulisannya sedikit, contoh hasil dan pembahasannya bisa ditekan. Kuis 5 soal untuk anak hanya tautan kecil dan tautan WhatsApp (`#kuis`): hasil dan cara
  singkat langsung tampil, tanpa batas waktu, tidak disimpan dan tidak dihitung pantauan; soalnya berbeda dari soal tryout. Harga Mini Class hanya satu butir tanya jawab dari harga aktif admin.
  Saat tertutup semua `/tka*` berperilaku seperti halaman tidak ada dan halaman lain tidak berubah. Saat terbuka, orang
  tua yang anaknya kelas 6 diarahkan ke `/tka/bahan` sesudah membuat PIN dan melihat kartu bahan di beranda. Keluarga
  yang mendaftar dari tryout (penanda `untuk=tka`, hanya memilih halaman tujuan, tidak disimpan di server) juga diarahkan
  ke sana, apa pun kelas anaknya. Peramban yang dipakai mendaftar menyimpan kuki fungsional `jagomat_tka=1` (180 hari,
  tanpa data pribadi, hanya jalur `/orang-tua`) supaya tautan bahan TKA tetap ada di beranda orang tua di situ saja; kuki
  ini tidak memberi akses. Beranda anak kelas 6 punya kartu "Tryout TKA". Tanda ragu-ragu tidak memengaruhi penilaian dan
  tampil lagi di pembahasan. Benar/salah yang terisi sebagian disebut "Belum lengkap" dan tetap tidak mendapat skor. Hasil
  berurutan: nilai, perkiraan nilai TKA, urutan topik yang paling menaikkan nilai, grafik per kelompok, tombol daftar,
  lalu kotak nomor 1-30 yang membuka satu pembahasan. Pembahasan berupa langkah pendek dan hitungan, bukan paragraf, dan menyebut langkah yang keliru pada pilihan salah yang dipilih anak. Tryout tidak
  terbuka di sesi orang tua: tombolnya memindahkan HP ke mode anak, dan kembali ke halaman Ayah/Bunda memakai PIN.
  Halaman bahan menampilkan jalur tiga tryout dengan nilai dan hasil terakhir yang dibaca dari peramban HP itu; bila anaknya lebih
  dari satu, nilai tidak dipasangkan ke nama. Tawaran Mini Class (disetujui Pemilik 31 Des 2026) hanya untuk orang tua dan hanya
  bila dua tryout terakhir sama-sama keliru di atas 30% dan minimal 3 soal pada kelompok yang sama (soal kosong tidak dihitung),
  `PAKET_BELAJAR` menyala, harga admin terbaca, dan belum ada anak yang punya paket aktif. Tombolnya WhatsApp admin tanpa data
  anak; tidak menyebut kelas TKA dan tidak menjanjikan nilai.
- **Mutu dan nama Tryout TKA** (permintaan Pemilik 2 Jan 2027): namanya "Tryout TKA Jagomat", kalimat jualnya "Jagonya Matematika,
  lengkap untuk TKA.", dan tiap halaman memuat "Jagomat bukan penyelenggara TKA dan tidak berafiliasi dengan Kemendikdasmen."
  Kata "pasti", "dijamin", dan "terbukti" tidak dipakai. Perkiraan nilai selalu rentang, disebut perkiraan, dan baru tampil bila
  soal kosong paling banyak 3; tryout lain di HP yang sama ikut dihitung. Ketepatannya belum terukur sampai ada minimal 200 nilai
  asli. Soal yang isinya berubah membuat simpanan jawaban versi lamanya di HP tidak terpakai.
  **Tryout Bahasa Indonesia** (3 paket, 10 bacaan dan 30 soal masing-masing, bagian 12/9/9) terbuka atas keputusan
  Pemilik 2 Jan 2027: paket 1 tanpa daftar, paket 2-3 sesudah daftar. Soalnya diperiksa agen AI, bukan guru, jadi halaman publik tidak
  menyebut "diperiksa guru". Bila ditutup lewat sakelar, halaman menulis "menyusul" dan `/tka/bahasa/*` sama dengan halaman tidak ada. Akses, mode anak, dan
  penyimpanannya mengikuti Matematika. Analisis salah langkah, Peta Kemampuan, Mini Class, dan Private tetap khusus Matematika.
  Soal Matematika buatan mesin ("cetakan") tetap tidak tayang sebelum diperiksa guru.
- **Meta Pixel** (mati sampai admin mengisi ID Pixel di Pengaturan layanan, `/admin/sakelar`; kosongkan untuk
  mematikan, tanpa rilis): hanya untuk pengunjung dari tautan iklan
  (`?dari=iklan`). PageView di `/`, `/cek-kemampuan`, dan `/tka` bagi yang belum masuk; CompleteRegistration di halaman antara
  `/orang-tua/selesai-daftar` (hanya akun yang tercatat daftar dari iklan). Tidak pernah di formulir daftar, halaman PIN, atau halaman anak; tanpa nama, nomor, kelas,
  atau id akun. Kebijakan Privasi sudah menjelaskannya (`/kebijakan-privasi`), hidup atau mati.
- **Guru les:** Panel Guru (jadwal, kelas, kehadiran dan jurnal, tugas dari guru, izin,
  pengganti, kode anak, editor Peta). Guru hanya melihat anak miliknya. Laporan sesi memakai satu topik utama untuk statistik dan maksimal dua tambahan untuk orang tua. Setelah disimpan, ringkasan mengarah ke Lanjutkan mengisi atau Edit laporan.
- **Penjualan dan pembayaran:** Peta Kemampuan mendukung transfer manual tanpa Midtrans bila server mengizinkan dan ledger siap. Paket Belajar, langganan Latihan Harian, Private dan Mini
  Class, Paket Lomba per event (penuh atau upgrade dari les Private; lunas menyalakan Mode Lomba sampai hari H; admin bisa memberi akses gratis beralasan, guru hanya memantau), transfer rekening dengan verifikasi admin, dan halaman Pembayaran bersama.
- **Admin:** menu berkelompok (Hari ini, Pembayaran, Anak & orang tua, Guru, Harga & rekening,
  Lembaga, Konten, Kurikulum, Pengaturan layanan, Riwayat, Laporan). Daftar sakelar dan
  nilainya di [katalog sakelar](katalog-sakelar.md). Laporan memuat juga corong per keluarga akun orang tua (7 dan 30
  hari, per sumber tautan dan tujuan) dan hasil Cek per materi; kunjungan halaman depan dan daftar, halaman TKA, serta tryout 1 dibuka dan selesai dihitung per hari
  tanpa cookie, IP, atau jenis perangkat, dan tidak tampil di sisi murid atau orang tua; siapa melihat apa di
  [matriks akses](matriks-akses.md). Ketersediaan guru menghitung izin, perubahan jadwal tetap dan sesi tanpa pengganti. ID event lomba dibuat dari nama dengan akhiran angka bila diperlukan.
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
  kontak anak/orang tua murid. Akun orang tua menyimpan nomor WhatsApp untuk masuk (`ortu_login`, selama akunnya ada)
  dan alamat email untuk kabar layanan (`surel-ortu.db`, lihat Email orang tua di atas).
  Selain itu satu-satunya kontak terstruktur: nomor WhatsApp per akun
  (`kontak_akun`, kunci `id_akun`, tanpa kunci ke data anak), wajib hanya pada pendaftaran
  jalur funnel (`/daftar?jalur=cek`, di balik `FUNNEL_AKTIF`, bawaan mati) dan dilengkapi akun lama
  lewat `/akun/kontak` (guru). Tidak tampil ke murid/tautan; di admin nomor lengkap hanya di halaman
  detail anak (dengan Salin) dan detail guru, daftar memakai nomor samar; retensi 12 bulan sejak aktivitas
  terakhir akun. Kontak ikut terhapus saat loginnya dihapus (admin hapus login, hapus siswa, hapus akun murid);
  nama orang tua (`kontak_nama`, 2-60 karakter, tanpa kontrol/arah teks, tanpa "@" dan paling banyak lima angka)
  hanya diisi admin di form Orang tua, hanya tampil samar di halaman admin (Anak & orang tua, Penempatan), dan
  tidak pernah ke murid, guru, tautan orang tua, CSV, log, atau layanan AI; ikut terhapus bersama kontak;
  alasan refund tulis sendiri (wajib saat memilih Lainnya; 3-200 karakter, tanpa email/nomor HP) hanya tampil
  di Detail order admin, append-only, tidak pernah ke orang tua, murid, guru, atau layanan AI;
  refund (domain) boleh sebagian: nominal 1 sampai tagihan (tanpa nilai nol atau melebihi tagihan); refund sebagian tetap menghentikan paket dan nominalnya hanya untuk pembukuan (status tetap `direfund`); di form Peta (Detail order dan Detail tagihan) nominal bawaan = tagihan dan centang "uang sudah saya transfer balik" wajib (server menolak tanpa centang); Latihan Harian punya refund lewat aplikasi (live 5 Des 2026, 09e7c242: tagihan = harga paket tanpa kode unik, penuh atau sebagian, akses berhenti saat dicatat; lihat [cakupan rinci](cakupan-rinci.md) bagian F5); Paket Belajar punya refund lewat Detail tagihan (live 5 Des 2026, 09e7c242: hanya catatan uang kembali; paket, akses, jadwal, kursi, dan honor tidak berubah, admin merapikan jadwal sendiri lewat menu Jadwal bila perlu; [rincian](cakupan-rinci.md#refund-paket-belajar-rinci));
  sapuan berkala di pemeliharaan server menghapus sisa yatim dan yang kedaluwarsa, dan ditahan bila akan
  menghapus yatim melebihi batas aman (peringatan agregat tanpa id/nomor). Hapus keluarga memerlukan verifikasi,
  preview/backup/cutover; bukan sekadar menghapus login atau bukti immutable.
- Sebelum sapuan retensi cek gratis, sistem menyimpan total benar/soal per materi, bulan (WIB), dan kelas tanpa
  identitas anak, serta tanggal mulai cek per akun orang tua (dibuang bila akunnya dihapus). Total per materi tetap ada sesudah bahan cek
  dihapus ([skema data](skema-data.md)).
- Funnel publik, Paket Coba, pembayaran transfer, deposit/voucher Peta, serta perilaku Panel Guru v2 dan
  Latihan Harian per fitur: lihat [cakupan fitur rinci](cakupan-rinci.md#kontrak-per-fitur-rinci).
- [Backup operasional](operational-backup.md) manual mencakup core dan foto (store Riset konsumen dicabut 5 Des 2026 pada K3 tahap 2; bundle baru tidak memuat `riset-konsumen.db`, salinan di backup lama tetap sampai terotasi, dan berkas sisa di volume dihapus lewat operasi terpisah berizin);
  scheduler/off-site otomatis belum tersedia, bukan janji pemulihan seluruh VPS.

- **Profil guru publik:** kartu tampil di halaman publik hanya setelah admin mencentang persetujuan tertulis guru di form tambah; server menolak tambah tanpa centang. Persetujuan itu tidak disimpan sebagai data. Yang tampil hanya nama, latar pendidikan, dan lama mengajar.

## Batas dan keputusan

Cek kemampuan 20 soal memvariasikan kalimat cerita dan nama tokoh saat sesi dibuat (sakelar Variasi
kalimat soal cerita); angka, kunci, pilihan jawaban, dan pembahasan tidak berubah ([detail](story-frames.md)). Soal pembuka
cek memakai angka lebih ringan daripada latihan: perkalian nomor 1 kelas 3 (sampai 25 × 6) dan kelas 4 (sampai
40 × 9), serta pecahan nomor 2 kelas 2 tanpa bentuk dua langkah (`cek_sesi_blueprint.SYARAT_PARAMETER`).
Cek kelas 6 berbeda dari kelas 5 di 10 dari 20 nomor (FPB, hitung campuran, kali-bagi dan campuran pecahan, satuan
luas/volume, berpapasan, sudut luar, pembesaran, kecepatan, lingkaran); cek kelas 6 lama tetap terbaca
(`cek_materi.BLUEPRINT_LAMA`).
Batch katalog aktif dan bank kalimat tidak mengesahkan seluruh katalog. Revisi
penilaian1/pilot bank dan [draf koreksi lanjutan2](catalog-followup.md) tetap
offline/default0; playbook masih draf; efektivitas
pada guru/anak belum dibuktikan. Pancingan dan tiga playbook `berhitung-sekolah` yang
live 15 Nov 2026 masih **draf belum direview manusia**, dan pemetaan terpandu P3
bergeser karena topik baru (tiga pola keluar, tiga masuk) atas pilihan pemilik —
bukan hasil ulasan guru. Tidak menjanjikan siap juara atau penguasaan seluruh
kurikulum. Pekerjaan [dibatalkan/ditunda](status-proyek.md) tidak dibuka otomatis.

Acuan: [playbook](playbook-guru.md) · [Pendamping (historis)](pendamping-runtime.md) ·
[paket](subscription-packages.md) · [privasi/dukungan](support-operations.md) ·
aturan proyek. Perubahan cakupan harus memperbarui ringkasan ini
bersama kontrak detail; status operasi dicatat terpisah di runbook rilis.
