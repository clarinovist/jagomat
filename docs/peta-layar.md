# Peta layar → rute → modul → sakelar

Disusun 4 Des 2026 (rilis 47502613, nilai sakelar produksi 3 Des), lalu diperbarui per baris; perubahan terakhir mengikuti
rilis live f2458919 (15 Des 2026).
Sepuluh sakelar Pengaturan les dipensiunkan 15 Des 2026, jadi layarnya selalu hidup dan kolom sakelarnya "—" (lihat
[katalog sakelar](katalog-sakelar.md#pengaturan-les-pensiun)). Dokumen ini **indeks**, bukan kontrak: perilaku rinci ada di
[spec.md](spec.md) dan dokumen fitur; batas akses di [matriks akses](matriks-akses.md). Mockup ada di artifact
Ruang Kerja Jagomat (nama berkas mockup di kolom pertama).

**Status:** **Live** = kode di produksi dan sakelar efektif hidup · **Live, sakelar mati** = kode di produksi,
fitur tertutup sampai sakelar dinyalakan · **Belum dibangun** = baru ada di mockup.
**Modul:** `handler_http → halaman` (semua di `mesin/`). Dispatcher dan urutan palang ada di `web.py`
(`AKSES_RUTE_GET`/`AKSES_RUTE_POST`, diuji `__tests__/test_route_access_matrix.py`).

Cara memperbarui: ubah baris di sini dalam commit yang sama dengan perubahan rute/sakelar/layar.

## Publik (tanpa akun)

| Layar (mockup) | Rute | Modul | Sakelar | Status |
| --- | --- | --- | --- | --- |
| Landing cek kemampuan gratis (`cek-kemampuan-live`) | `/`, `/cek-kemampuan` | `public_http`, `funnel_http` → `landing`, `funnel_landing_pages`, `funnel_pages` | `FUNNEL_AKTIF` | Live |
| Contoh Peta Kemampuan | `/contoh-peta-kemampuan`, `…/lembar` | `funnel_http` → `peta_komponen`, `peta_contoh_data` | `FUNNEL_AKTIF` | Live |
| Contoh Laporan Perkembangan | `/contoh-laporan-perkembangan` | `funnel_http` → `contoh_laporan_perkembangan` (renderer `laporan_perkembangan`, data sintetis, tanpa DB) | — | Live 3 Des |
| Landing Tryout TKA kelas 6 | `/tka` | `tka_http` → `tka_landing_pages` | kelengkapan bahan (`tka_soal.terbuka()`); Pixel dari iklan | Live |
| Tryout TKA 1 (publik), 2-3 (perlu akun) dan kuncinya | `/tka/tryout/<n>`, `/tka/kunci/<n>` | `tka_http` → `tka_tryout_pages`, `tka_soal` | idem | Live |
| Tryout TKA Bahasa Indonesia 1 (publik), 2-3 (perlu akun) dan kuncinya | `/tka/bahasa/tryout/<n>`, `/tka/bahasa/kunci/<n>` | `tka_http` → `tka_tryout_pages`, `tka_mapel`, `tka_bindo_soal` | env `TKA_BINDO=1` dan soal sah | Tertutup, menunggu guru |
| Bahan TKA (perlu akun): jalur tryout, ringkasan dan panduan PDF, tawaran Mini Class untuk orang tua | `/tka/bahan`, `/tka/berkas/<kode>.pdf` | `tka_http` → `tka_bahan_pages`, `tka_bahan`, `tka_tawaran` | idem | Live |
| Anak mengerjakan cek lewat tautan | `/mulai/<token>` | `share_http` → `cek_anak_http`, `cek_anak_pages` | `FUNNEL_AKTIF` (jalur cek) | Live |
| Masuk (Pintu Masuk layar 1: tautan daftar ikut sakelar, pesan sesudah keluar) | `/masuk`, `/masuk?keluar=1` | `auth_http` | tautan daftar: `DAFTAR_AKUN_ANAK` | Live; tampilan Pintu Masuk live 3 Des |
| Daftar akun anak / guru | `/daftar`, `/daftar?peran=guru` | `registration_http`, `registration_anak_http` → `daftar_anak_pages`, `guru_daftar_pages`, `saran_nama_login` | `DAFTAR_AKUN_ANAK`, `DAFTAR_GURU` | Live; tampilan Pintu Masuk live 3 Des |
| Persetujuan sekali di awal | `/persetujuan` | `policy_http` → `policy_pages` | — | Live; teks Pintu Masuk live 3 Des |
| Perlu masuk / Halaman tidak ada | (semua rute 401/404 umum) | `support_pages` (`isi_kanonis`) | — | Live 3 Des |
| Kebijakan, syarat, lupa sandi | `/kebijakan-privasi`, `/syarat-penggunaan`, `/lupa-sandi` | `public_http` → `landing`, `policy_terms` | — | Live; teks Lupa sandi Pintu Masuk live 3 Des |

## Anak (Ruang Anak, `ruang-anak`)

| Layar (mockup) | Rute | Modul | Sakelar | Status |
| --- | --- | --- | --- | --- |
| Beranda anak | `/murid` | `student_http` → `student_pages`, `beranda_anak`, `murid_shell`, `tka_kartu_anak` | — (kartu ikut sakelar fiturnya) | Live |
| Latihan Harian: pilih kelas, sesi, ringkasan | `/murid/latihan-harian…` | `harian_http` → `harian_pages` | `LATIHAN_HARIAN` | Live |
| Ulangi soal salah (di dalam Latihan Harian) | `/murid/latihan-harian/ulangi/…` | `ulangi_http` → `ulangi_pages`, `ulangi_salah` | `LATIHAN_HARIAN` | Live |
| XP dan Level | bagian Latihan Harian/beranda | `xp_level`, `xp_bonus` | `xp_level_aktif` | Live, sakelar mati |
| Masuk kelas | `/murid/kelas/masuk` | `student_http` → `masuk_kelas`, `jadwal_anak_kartu` | — | Live |
| Tugas dari guru: foto, kirim, Terkirim | `/murid/tugas/<id>/…` | `student_http` → `tugas_anak_pages`, `tugas_anak_baca` | `PAKET_BELAJAR` | Live |
| Mengerjakan soal | `/murid/kerjakan/<id>` | `student_http` → `student_pages` | — | Live |
| Paket selesai + lencana | `/murid/paket-selesai` | `student_http` → `paket_selesai_pages`, `lencana_les` | — | Live |
| Cek ulang | `/murid/cek-ulang`, POST `…/mulai` | `cek_ulang_http` | `PAKET_BELAJAR` + `FUNNEL_AKTIF` | Live |
| Cek dari akun anak | POST `/murid/cek/mulai` | `cek_murid_http` | `DAFTAR_AKUN_ANAK` + `FUNNEL_AKTIF` | Live |
| Akun siap (sesudah daftar) | `/murid/akun-siap` | `student_http` → `akun_siap_pages` | `DAFTAR_AKUN_ANAK` (tombol cek: + `FUNNEL_AKTIF`) | Live 3 Des |
| Mode Lomba (`lomba`, peran anak) | `/murid/lomba/…`, Latihan Fokus `/murid/lomba/fokus`, Belajar jenis soal `/murid/lomba/belajar` (daftar, `jenis`, `soal`, `selesai`, POST `jawab`) | `contest_http` → `contest_pages`, `contest_results_pages`, `contest_fokus_pages`; Belajar: `contest_belajar_http` → `contest_belajar_pages` | `OSN_LOMBA`; Latihan Fokus: `lomba_fokus_aktif` (bawaan mati; hidup di produksi sejak 7 Des 2026; tidak masuk nilai terbaik); Belajar: `lomba_belajar_aktif` (bawaan mati; tanpa sesi lomba) | Live; Latihan Fokus live 7 Des 2026; Belajar belum dirilis |

## Orang tua (halaman orang tua di akun anak, `halaman-orang-tua` dan alur beli)

| Layar (mockup) | Rute | Modul | Sakelar | Status |
| --- | --- | --- | --- | --- |
| Halaman orang tua (Ayah/Bunda), termasuk Laporan Perkembangan | `/murid/orang-tua` | `student_http` → `orang_tua_http` → `orang_tua_pages`, `orang_tua_kartu_*`, `laporan_perkembangan*` | `DAFTAR_AKUN_ANAK`; Laporan Perkembangan ikut sakelar Cek ulang | Live |
| PIN tirai (buka, pasang, hapus) | POST `/murid/orang-tua/pin`, `…/pin/atur`, `…/pin/hapus` | `orang_tua_http`, `tirai_orang_tua`, `pin_orang_tua_store` | `DAFTAR_AKUN_ANAK` | Live |
| Tautan WhatsApp otomatis | `/ortu/<token>` | `tautan_ortu_http` | `DAFTAR_AKUN_ANAK` (+ PIN tirai) | Live |
| Kode anak untuk guru, setujui permintaan guru | POST `/murid/orang-tua/kode`, `…/tautan` | `orang_tua_tautan_http` → `orang_tua_tautan_pages` | konstanta `KODE_ANAK_AKTIF` | Live |
| Hasil gratis + Harga Peta Kemampuan (`peta-kemampuan-harga`) | `/murid/pesanan…` | `pesanan_murid_http` → `pesanan_permukaan` | `DAFTAR_AKUN_ANAK`, `PESANAN_TRANSFER_AKTIF` | Live |
| Laporan Peta Kemampuan v2 (`laporan-peta-kemampuan-v2`) | `/murid/orang-tua/peta`, `…/peta/pdf` | `orang_tua_http` → `peta_laporan_ortu_*`, `peta_v4_*`, `peta_pdf` | `DAFTAR_AKUN_ANAK` | Live |
| Beli kelas: pilih paket, jadwal, ringkasan, terdaftar (`daftar-kelas`) | `/murid/paket…` | `kelas_murid_http` → `kelas_pages`, `kelas_private_pages`, `jadwal_private_*`, `jadwal_tunggu_mini_http` | `PAKET_BELAJAR` | Live |
| Jadwal Private otomatis (pilih jam, guru dipilih sistem) | POST `/murid/paket/jadwal-private/otomatis` | `jadwal_private_otomatis_http` | `private_otomatis_aktif` | Live, sakelar mati |
| Langganan Latihan Harian | `/murid/langganan` | `harian_langganan_murid_http` → `harian_langganan_pages` | `LATIHAN_HARIAN` | Live |
| Paket Lomba | `/murid/paket-lomba` | `lomba_paket_murid_http` → `lomba_paket_ortu_pages` | `OSN_LOMBA` | Live 15 Des |
| Halaman Pembayaran (`pembayaran`) | `/pembayaran?produk=peta\|private\|mini\|lanjut\|langganan` | `pembayaran_http` → `pembayaran_pages` | `DAFTAR_AKUN_ANAK` + sakelar produk | Live |
| Persiapan lomba (kartu orang tua, `lomba`) | bagian `/murid/orang-tua` | `orang_tua_kartu_lomba`, `contest_contoh`, `orang_tua_bantu_ai` | `OSN_LOMBA`; tombol "Bantu jelaskan dengan AI": `ortu_bantu_ai_aktif` (bawaan mati) | Live (Sering salah + contoh sejak 7 Des 2026); tombol salin pertanyaan AI live 15 Des 2026 (rilis eca68276), sakelar hidup sejak 15 Des 2026 |

## Akun orang tua (`akun-orang-tua`, mockup 24 Des 2026)

Sakelar `akun_orang_tua_aktif` hanya mengatur pendaftaran; rute lain melayani akun yang sudah ada. Status semua
baris: live 24 Des 2026 (rilis c18430fe).

| Layar (mockup) | Rute | Modul |
| --- | --- | --- |
| Daftar akun Ayah/Bunda | `/daftar` | `registration_ortu_http` → `daftar_ortu_pages`; tujuan dan `?dari=` → `pantauan_asal` |
| Masuk dengan nomor WhatsApp | `/masuk` | `auth_http` → `akun_ortu_layanan.identitas_masuk` |
| Beranda, buat/ganti PIN | `/orang-tua`, `/orang-tua/pin` | `akun_ortu_http` → `akun_ortu_pages`; anak kelas 6 saat TKA terbuka: kartu dan pengalihan ke `/tka/bahan`; daftar dari tryout (`untuk=tka`, `tka_asal`) juga dialihkan, apa pun kelasnya, dan kartunya bertahan di peramban itu lewat kuki `jagomat_tka` |
| Email kabar layanan (isi, ganti, kirim ulang konfirmasi, berhenti); kartu ajakan di beranda | `/orang-tua/email` | `surel_ortu_http` → `surel_ortu_pages`, `surel_ortu_alamat`; live 31 Des, termasuk wajib sandi saat mengisi/mengganti |
| Konfirmasi dan berhenti dari tautan di email (publik, GET hanya tombol) | `/surel/konfirmasi/<token>`, `/surel/berhenti/<token>` | `surel_ortu_http`; live 31 Des |
| Lupa sandi lewat email: minta tautan, buat sandi baru (publik) | form di `/lupa-sandi`, POST `/surel/lupa-sandi`, `/surel/sandi/<token>` | `surel_ortu_sandi_http` → `surel_ortu_sandi`, `surel_ortu_pages`; live 31 Des |
| Selesai daftar dari iklan (hanya saat ID Pixel terisi dan akunnya tercatat dari iklan; belum rilis) | `/orang-tua/selesai-daftar` | `akun_ortu_http` → `akun_ortu_pages`, `meta_pixel` |
| Mulai mode anak (opsional `ke=cek\|fokus\|cek-ulang`), kembali dengan PIN atau sandi | POST `/orang-tua/anak/<id>/mulai`, `/orang-tua/kunci` | `akun_ortu_http`, `akun_ortu_layanan` |
| Hasil, laporan, tagihan, dan pembelian per anak | `/orang-tua/anak/<id>`, `…/ruang/<rute lama>` | `akun_ortu_ruang` → modul halaman orang tua dan pembelian di atas |
| Tambah anak, login anak, ganti sandi | `/orang-tua/anak/tambah`, `/orang-tua/anak/<id>/login`, `/orang-tua/sandi` | `akun_ortu_kelola_http` → `akun_ortu_kelola_pages` |
| Alat admin: sambung, lepas, setel ulang sandi, ganti nomor, hapus | tab Orang tua di detail anak admin, POST `/admin/siswa/ortu/…` | `admin_ortu_http` → `admin_ortu_layanan`, `admin_ortu_pages` |

## Guru (Panel Guru v2, `panel-guru`, `panel-guru-diagnosis`, `lomba`)

| Layar (mockup) | Rute | Modul | Sakelar | Status |
| --- | --- | --- | --- | --- |
| Beranda (Halo, jadwal hari ini, Perlu kamu kerjakan) | `/guru` | `teacher_http` → `guru_panel_http` → `guru_v2_pages`, `guru_v2_shell` | — | Live |
| Jadwal Mengajar | `/guru/jadwal-mengajar` | `guru_panel_http` → `guru_kalender_pages` | — | Live |
| Murid (Private + Mini Class) + profil 5 tab | `/guru/murid`, `/guru/murid/<order>`, `/guru/anak/<siswa>` | `guru_murid_http` → `guru_murid_pages`, `guru_anak_pages` | — | Live |
| Tab Latihan & Diagnosis (buat sesi, cetak, tinjau B/K/H/E/N/T, konfirmasi) | `/guru/anak/<siswa>`, POST `…/sesi`, `/sesi/…`, `/lembar/` | `guru_sesi_v2_http`, `session_http`, `learning_cycle_http` → `guru_diagnosis_pages`, `teacher_print_pages` | — | Live |
| Mini Class | `/guru/kelas`, `/guru/kelas/<kelompok>` | `guru_jadwal_http` → `guru_jadwal_pages` | — | Live |
| Catat kehadiran dan laporan sesi | `/guru/pertemuan/<id>` | `guru_pertemuan_http` → `guru_pertemuan_pages` | — | Live |
| Tugas & Penilaian (Perlu diperiksa, Semua tugas, Buat tugas) | `/guru/tugas-penilaian`, `/guru/periksa…`, `/guru/tugas…` | `guru_tugas_http` → `guru_tugas_penilaian_http`, `guru_periksa_http` | — | Live |
| Lomba (ringkasan, Tugaskan, catat hasil) | `/guru/lomba` | `guru_lomba_http` → `guru_lomba_pages` | `OSN_LOMBA` | Live |
| Ketersediaan: jadwal tetap, izin | `/guru/jadwal-tetap`, POST `/guru/izin` | `guru_jadwal_tetap_http`, `guru_izin_http` → v2: `guru_ketersediaan_v2` (gaya `guru_v2_style`; editor grid ketuk `guru_jadwal_grid` + skrip `guru_jadwal_grid_browser`); v1: `guru_jadwal_tetap_pages`, `guru_ketersediaan_pages` | — | Live |
| Tawaran guru pengganti (terima/tolak) | POST `/guru/pengganti/terima`, `…/tolak` | `guru_pengganti_http`, `guru_pengganti_tawar` | `pengganti_tawar_aktif` | Live, sakelar mati |
| Riwayat & Honor | `/guru/honor` | `guru_honor_http` → `guru_honor_pages` | `honor_guru_aktif` | Live, sakelar mati |
| Notifikasi (lonceng) dan serah terima murid | `/guru/notifikasi` | `guru_notifikasi_http` → `guru_notifikasi_pages` | `notifikasi_guru_aktif` | Live, sakelar mati |
| Catatan akhir paket | `/guru/catatan-akhir/<order>` | `guru_catatan_akhir_http` → `guru_catatan_akhir_pages` | — | Live |
| Peta Kemampuan (buat, catatan, terbitkan) | `/anak/<id>/peta` | `peta_laporan_guru_http` → `peta_laporan_guru_pages` | — | Live |
| Cari murid | `/guru/cari` | `guru_cari` | — | Live |
| Lembaga (pemilik les) | `/lembaga` | `lembaga_http` → `lembaga_v2_pages` | — (hanya pemilik les) | Live |
| Akun (sandi, WhatsApp) | `/akun`, `/akun/kontak` | `account_http`, `kontak_http` → `account_pages`, `kontak_pages` | — | Live |
| Bagikan sesi lewat tautan | POST `/sesi/<id>/bagikan`, `…/cabut-tautan` | `share_http` | — | Live |

## Admin (`admin-baru`, menu 6 grup)

Semua `/admin…` dijawab `admin_http` (bukan admin = 404 identik). Aksi tulis memakai tinjauan bertanda tangan + sandi ulang.

| Grup / layar | Rute | Modul | Sakelar | Status |
| --- | --- | --- | --- | --- |
| Hari ini | `/admin` | `admin_http` → `admin_pages`, `admin_hari_ini`, `admin_antrean*` | — | Live |
| Pembayaran: order Peta, verifikasi transfer, refund, voucher, rekening | `/admin/pesanan…` | `admin_pesanan_http`, `admin_verifikasi_http`, `admin_rekening_http` | `PESANAN_TRANSFER_AKTIF` | Live |
| Pembayaran: bukti Paket Belajar | `/admin/kelas`, `…/verifikasi`, `…/bukti` | `kelas_admin_http` → `kelas_admin_pages` | — (tetap terbuka walau `PAKET_BELAJAR` mati) | Live |
| Pembayaran: bukti Paket Lomba | `/admin/bukti-lomba…` | `lomba_paket_bukti_admin_http` | — | Live 15 Des |
| Anak: akses Lomba gratis (tab Paket & tagihan) | `/admin/siswa/akses-lomba/…` | `admin_anak_lomba_http` | `OSN_LOMBA` | Live 15 Des |
| Pembayaran: langganan Latihan Harian | `/admin/langganan…` | `harian_langganan_admin_http` | `LATIHAN_HARIAN` | Live |
| Pembayaran: semua pembayaran, harga | `/admin/pembayaran`, `/admin/harga` | `admin_pembayaran_http`, `admin_harga_http` | — | Live |
| Kelas & jadwal: kelompok Mini, penempatan, pertemuan | `/admin/kelas/kelompok…`, `/admin/kelas/penempatan…`, `/admin/kelas/pertemuan…` | `jadwal_admin_http`, `admin_penempatan_http` | — | Live |
| Kelas & jadwal: Penempatan Murid | `/admin/kelas/penempatan-murid` | `admin_penempatan_http` → `admin_penempatan_pages` | — | Live |
| Kelas & jadwal: jadwal Private, tawar jam | `/admin/kelas/private…` | `jadwal_private_admin_http`, `jadwal_private_tawar_pages` | — | Live |
| Kelas & jadwal: kapasitas, jadwal tetap guru, izin | `/admin/jadwal/kapasitas`, `/admin/jadwal/tetap` | `admin_kapasitas_http`, `admin_jadwal_tetap_http` | — | Live |
| Kelas & jadwal: guru pengganti | `/admin/jadwal/pengganti…` | `admin_pengganti_http` | `pengganti_tawar_aktif` | Live, sakelar mati |
| Kelas & jadwal: Pesan WhatsApp, templat | `/admin/kelas/pesan-wa`, `/admin/templat-pesan` | `wa_antrean_admin_http` | — | Live |
| Kelas & jadwal: serah terima murid | `/admin/kelas/serah-terima` | `admin_serah_terima_http` | `notifikasi_guru_aktif` | Live, sakelar mati |
| Orang: guru, anak, lembaga, profil guru | `/admin?section=guru`, `/admin/siswa`, `/admin/lembaga…`, `/admin/profil-guru` | `admin_http`, `admin_lembaga_http`, `admin_profil_guru_http`, `admin_guru_*`, `admin_anak_*` | — | Live |
| Orang: honor guru | `/admin/honor…` | `admin_honor_http` | `honor_guru_aktif` | Live, sakelar mati |
| Konten: kurikulum, CP, label, cetakan | `/admin/kurikulum…` | `admin_kurikulum_*_http` | — | Live |
| Konten: Lomba (event, bank, contoh soal) | `/admin/lomba…` | `admin_lomba_http`, `admin_lomba_contoh_http` | `OSN_LOMBA` (unggah contoh: —) | Live |
| Sistem: sakelar fitur, pengaturan les | `/admin/sakelar`, `/admin/kelas/pengaturan-les` | `admin_sakelar_http`, `pengaturan_les_admin_http` | — | Live |
| Sistem: pantauan email orang tua (tautan di Sakelar fitur, tab Pembayaran dan layanan) | `/admin/email` | `admin_surel_ortu_http` → `admin_surel_ortu`, `_pages` | — | Live |
| Sistem: kartu Meta Pixel (di Pengaturan layanan) | `/admin/sakelar#pixel-iklan`, POST `/admin/iklan/pixel` | `admin_pixel_http`, `admin_pixel_pages`, `meta_pixel_atur` | — | Belum rilis |
| Lainnya: Laporan (uang, corong keluarga, Cek per materi) | `/admin/laporan` | `admin_laporan_http` → `admin_laporan_pages`, `pantauan_corong`, `pantauan_pages` | — | Kartu pantauan belum rilis |

## Mockup yang belum dibangun

Semua layar mockup di atas sudah punya kode. Selisih yang masih terbuka:

- `pintu-masuk` (mockup 3 Des 2026): **LIVE 3 Des 2026 (65e319d8)** (keputusan Pemilik 3 Des:
  sandi anak 8/guru-admin 12 tidak disamakan, Akun siap dipakai, "Serahkan ke Ayah/Bunda" dipensiunkan, pilihan
  Pendamping dibuang tanpa ubah VERSI, tombol ganti anak ditunda). Selisih dari mockup: tombol "Chat admin" di
  halaman Tidak ada tidak dibuat (butuh konfigurasi dukungan di modul tanpa akses data); 404 varian lain
  ("Sesi tidak ada", "Berkas hilang") tetap teks lama.
- Buat tugas guru: pilihan tingkat kesulitan **Campur** dibuang dari layar (keputusan Pemilik 7 Des 2026): satu sesi
  di generator berisi satu level, dan level sesi dipakai diagnosis serta siklus belajar.
  **Kompetensi** (satu template dari komposisi topik) dan **Simpan draf** (per perangkat, tanpa skema baru) sudah
  LIVE sejak rilis 453d12a6 (3 Des 2026 malam).
- Lencana guru (keputusan Pemilik 7 Des 2026): admin memberi penghargaan "Guru bintang <Bulan>" ke Guru terbaik
  peringkat 1 dari kartu Guru terbaik; guru penerima melihat lencananya di kartu "Penghargaan" beranda Panel Guru.
- Audit Guru & Cek (keputusan Pemilik 8 Des 2026), **LIVE** (3329494b dan e2b89e64 sudah di rilis ffc5555a, dicek 16 Des 2026): Lomba guru v2 ikut tata letak mockup
  (3329494b; pemilih event di judul, laci Tugaskan anak, panel anak dengan Paling sering salah, Atur dilipat) dan
  Topik pertemuan laporan sesi v2 jadi pil ketuk (e2b89e64). Mockup disamakan dengan kode untuk legenda Arti kode,
  empat kartu Honor tanpa saring, Ketersediaan tanpa nama anak, tugas laporan sesi berupa pilihan, dan kartu
  Status laporan Peta Kemampuan.
- **Halaman lama (warisan)** yang tidak digambar di mockup, pensiunnya dikerjakan terpisah: guru `/guru/tugas` dan
  profil anak bertab `/anak/<n>?section=…`; Cek Kemampuan `/cek-kemampuan/mulai`, `/cek-kemampuan/hasil`,
  `/paket-coba`, `/pesanan`, `/mulai/<token>`.

## Rilis 904e654c (LIVE 3 Des 2026 sore)

Tayang sejak rilis T4 3 Des 2026 (904e654c). Selisih dari mockup yang sengaja diambil:

- **Buat tugas**: Pratinjau soal dan Ganti semua soal sebelum dikirim. Tingkat kesulitan Mudah/Sedang/Sulit relatif
  kelas anak. Pilihan jumlah 5/8/10/15/20/30. Diagnostik baku tidak lagi ditawarkan di form
  (ikut mockup, 4 Des 2026); server tetap menerima jenis itu dari form lama.
- **Detail murid guru, tab Latihan & Diagnosis**: kartu Perkembangan Peta Kemampuan diambil dari laporan Peta yang
  terakhir terbit, bukan "hanya dari sesi terkonfirmasi" seperti di mockup.
- **Nonaktifkan guru**: kartu "Yang terjadi otomatis" hanya menyebut perilaku nyata:
  - login dicabut seketika saat Nonaktifkan, bukan "setelah tanggal terakhir";
  - honor dihitung sampai tanggal terakhir mengajar;
  - draf serah terima ditinjau admin, tidak terbit otomatis;
  - orang tua **tidak** dikabari otomatis soal guru baru; admin mendapat momen "Guru baru (ganti permanen)" di antrean Pesan WhatsApp (Private; Mini belum), lalu mengirim manual (live 7 Des 2026).

  Guru nonaktif juga ditolak sebagai tujuan pindah anak lembaga dan serah terima.
- **Langganan lama** (admin): kolom Akun, Mulai, Tagihan, Hak akses; hanya akun yang masih ada. Menunya hilang sendiri
  bila sudah tidak ada akun tersisa, jadi tidak perlu dicabut manual seperti catatan di mockup.
- **Tawarkan kursi Mini** ke daftar tunggu: semi-manual. Pesan masuk antrean WhatsApp admin, tidak terkirim otomatis.
- **Halaman guru lama** (cari, periksa, pertemuan, detail Mini lama): di HP memakai laci "Lainnya" seperti Panel Guru v2.
- **Contoh Laporan Perkembangan** publik (data sintetis, tanpa DB) ditautkan dari layar cek ulang anak.
- **Lampiran lama** (`/sesi/<id>/lampiran`) dipertahankan karena dipakai tombol "Tambah foto" di layar Tinjau.
- **Papan coret sesi diagnostik** (keputusan Pemilik 7 Des 2026): sesi buatan guru non-tugas punya papan coret per soal
  di `/murid/kerjakan`; coretan tampil sebagai gambar "Papan coret soal N" di Tinjau v2. Cek gratis dan cek ulang tanpa papan.

Keputusan Pemilik 7 Des 2026:
- Cari anak lewat 4 digit WhatsApp hanya di Anak & orang tua (privasi).
- Nama kelompok Mini tampil di pesan WhatsApp (momen ganti/ulang dan tenggat Mini; momen kursi sudah memuatnya; live 7 Des 2026).
- Momen WhatsApp "guru baru" untuk Private (satu per anak per batch ganti guru permanen). Mini belum: belum ada jejak guru lama. Live 7 Des 2026.
- Aturan les › Honor Mini Class: pilihan Ya/Tidak "anak Mini Class yang izin tetap dihitung honornya" (bawaan Tidak). Izin Private tidak punya pilihan: tetap dijadwal ulang dan dibayar saat terlaksana. Live 7 Des 2026.
