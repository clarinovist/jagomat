# Glosarium produk

Per 3 Des 2026, kode = rilis live 93b21f35 (sejak itu `mesin/` hanya berubah di test/skrip rilis).

Satu istilah, satu arti, dipakai sama di UI, kode, dan percakapan. Bahasa untuk guru (mengganti istilah teknis
seperti malrule, probe, checkpoint) diatur terpisah di [glosarium-guru.md](glosarium-guru.md).

| Istilah | Arti | Nama di kode |
| --- | --- | --- |
| **Cek Kemampuan** | Tes awal anak per kelas (15 atau 20 soal). Versi gratis dibuka dari landing publik. | `cek_gratis*`, `cek_anak_*`, `cek_blueprint_p*`, sakelar `FUNNEL_AKTIF` |
| **Peta Kemampuan** | Laporan lengkap hasil cek untuk orang tua: peta materi, aspek berpikir, jenis kesalahan, saran di rumah. Dibeli Rp49.000, ditulis/diterbitkan Guru, bisa diunduh PDF. | `peta_*`, `peta_laporan*`, `peta_v4_*`, `orang_tua_peta_kartu` |
| **Paket Coba** | Nama lama pembelian Cek Kemampuan berbayar lewat akun guru. Jalur akun anak memakai "Peta Kemampuan". | `funnel_*`, `pesanan_*` |
| **Paket Belajar** | Paket les 1 bulan (8 pertemuan), Private atau Mini Class, dibayar transfer lalu disetujui admin. | `kelas_*`, `paket_belajar_*`, sakelar `PAKET_BELAJAR` |
| **Private** | Les satu guru satu anak. Jadwal diajukan orang tua (slot, pola dua hari + jam, atau otomatis). | `KODE_PRIVATE`, `jadwal_private*` |
| **Mini Class** | Les kelompok kecil dengan kuota dan daftar tunggu. | `jadwal_kelompok`, `jadwal_mini_*`, `jadwal_tunggu_mini*` |
| **Paket lanjutan** | Paket kelas yang dibeli lagi untuk anak yang pernah punya akses paket itu. | `kelas_masa.pernah_aktif`, `/pembayaran?produk=lanjut` |
| **Latihan Harian** | Latihan soal harian per tingkat untuk anak: satu sesi gratis per hari, tanpa batas untuk pelanggan dan murid les. | `harian_*`, sakelar `LATIHAN_HARIAN` |
| **Jagoan Plus** | Sebutan anak pelanggan Latihan Harian (langganan bulanan/tahunan). Membuka Ulangi soal salah dan semua kelas. | `harian_langganan_*`, `COPY_JAGOAN_PLUS` |
| **Ulangi soal salah** | Latihan ulang soal yang salah di Latihan Harian, dengan angka baru (generator ulang). | `ulangi_*`, sakelar `ulangi_soal_aktif` |
| **XP / Level** | Poin dan tingkat anak dari jawaban benar Latihan Harian. | `xp_level`, `xp_bonus`, sakelar `xp_level_aktif` |
| **Lencana** | Penghargaan anak di akhir paket: *Jagoan Rajin* (hadir semua + tugas lengkap) dan *Selalu Tepat Waktu*. | `lencana_anak`, `lencana_les` |
| **Ruang Anak** | Semua layar sisi anak: beranda, Latihan Harian, les dengan guru, cek ulang, Mode Lomba. | `student_*`, `murid_shell`, `beranda_anak` |
| **Halaman orang tua** | Halaman "Ayah/Bunda" di dalam akun anak: Peta, nilai, laporan Guru, tagihan, kehadiran, tugas. Orang tua tidak punya akun sendiri. | `orang_tua_*` |
| **Tautan orang tua** | Tautan WhatsApp pribadi per anak (`/ortu/<token>`) yang membuka halaman orang tua baca-saja tanpa login. | `tautan_ortu_*` |
| **Tirai / PIN tirai** | PIN yang dipasang orang tua agar halaman orang tua tidak bisa dibuka anak. Bukan batas keamanan data. | `tirai_*`, `pin_orang_tua_store` |
| **Kode murid** | Kode permanen `JM-XXX-XXX` per anak, **bukan rahasia**, untuk menyebut anak tanpa nama (admin, tagihan, WhatsApp, Panel Guru). | `kode_murid` |
| **Kode anak** | Kode **rahasia** yang dibuat orang tua untuk menautkan anak ke guru; hanya hash yang disimpan. Guru tidak bisa lagi menautkan anak baru (K-B). | `guru_tautan_*`, `admin_kode_anak_*` |
| **Laporan Perkembangan** | Laporan setelah cek ulang: skor dan kategori sebelum/sesudah, perubahan per materi, catatan guru. | `laporan_perkembangan*`, sakelar `laporan_lengkap_aktif` |
| **Cek ulang** | Cek gratis setelah satu paket selesai, pembanding untuk Laporan Perkembangan. Istilah guru untuk *checkpoint*. | `cek_ulang*`, sakelar `cek_ulang_aktif` |
| **Catatan akhir paket** | Catatan guru setelah paket selesai, tampil di Laporan Perkembangan. Append-only. | `catatan_akhir_paket`, `guru_catatan_akhir_*` |
| **Paket selesai** | Keadaan setelah pertemuan ke-8 berakhir; membuka lencana, cek ulang, dan catatan akhir. | `lencana_les`, `paket_selesai_pages` |
| **Panel Guru v2** | Aplikasi guru: Beranda, Jadwal Mengajar, Murid, Mini Class, Tugas & Penilaian, Lomba, Ketersediaan, Riwayat & Honor, Lembaga. v1 dipensiunkan 3 Des 2026. | `guru_v2_*`, `guru_panel_*`, sakelar `panel_guru_aktif` |
| **Tugas guru** | Soal yang dikirim guru ke anak per pertemuan; anak mengerjakan lalu guru memeriksa. | `guru_tugas_*`, `guru_periksa_*`, `tugas_anak_*` |
| **Bahas di kelas** | Tanda guru pada soal tugas yang akan dibahas; komentarnya tampil ke anak setelah selesai diperiksa. | `guru_periksa_*`, `tinjauan_untuk_anak` |
| **Lembaga / koordinator** | Lembaga les yang menampung anak pendaftar; koordinator memegang anak sebelum dipindah ke guru anggota. | `lembaga_*`, `lembaga_koordinator` |
| **Penempatan** | Menetapkan anak berbayar ke kelompok Mini atau guru Private. | `jadwal_penempatan`, `admin_penempatan_*`, `penempatan_baca` |
| **Jadwal tetap / Ketersediaan** | Jam mengajar tetap guru; jam kosong = jadwal tetap − sesi terisi − izin. | `guru_jadwal_tetap_*`, `kapasitas*` |
| **Izin guru** | Pengajuan tidak mengajar pada satu hari; admin menyetujui lalu menangani tiap sesi. | `guru_izin*`, sakelar `izin_guru_aktif` |
| **Guru pengganti** | Guru yang memegang satu sesi milik guru lain, tanpa akses profil murid. | `guru_pengganti*`, sakelar `pengganti_tawar_aktif` |
| **Serah terima** | Pemindahan murid dan jadwal dari guru yang dinonaktifkan ke guru tujuan, beserta ringkasannya. | `guru_serah_terima`, `admin_guru_serah*` |
| **Honor guru** | Rekap honor per periode berdasarkan aturan persentase admin. | `guru_honor_*`, sakelar `honor_guru_aktif` |
| **Bintang guru** | Nilai guru dari 6 komponen berbobot; tampil bila minimal 3 komponen berdata. | `bintang_guru*` |
| **Lomba / event lomba** | Persiapan lomba umum untuk banyak event: admin membuat event dan bank soal, anak berlatih di Mode Lomba setelah Paket Lomba lunas atau diberi akses gratis oleh admin; guru memantau. | `contest_*`, `admin_lomba_*`, sakelar `OSN_LOMBA` |
| **Diagnosis B/K/H/E/T/N** | Kode jenis kesalahan per jawaban, hanya untuk guru/admin. | `diagnosis`, `catalog_diagnosis` |
| **Malrule** | Pola kesalahan terdaftar pada soal (istilah guru: "pola kesalahan"). | `catalog_malrules` |
| **Siklus belajar** | Pemetaan → fokus → intervensi → penguatan → evaluasi berjeda → checkpoint. | `learning_cycle*`; [siklus-belajar-terpandu.md](siklus-belajar-terpandu.md) |
| **Pendamping** | Fitur asisten AI yang **sudah dicabut** (3 Des 2026); tabelnya dihapus. | sisa `assistant_schema` |
