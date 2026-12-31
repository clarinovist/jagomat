# Ringkasan skema data

Per 3 Des 2026, kode = rilis live 93b21f35 (sejak itu `mesin/` hanya berubah di test/skrip rilis). Sumber: source `mesin/` dan [operational-backup.md](operational-backup.md); tidak ada DB yang dibuka
untuk dokumen ini. Path produksi berada di `/data/` dalam container; tiap DB bisa diganti lewat env.

**Append-only** = tabel dijaga trigger yang menolak UPDATE/DELETE, atau dinyatakan ledger append-only di modulnya.
Status kebanyakan diturunkan dari ledger ini (lihat [alur status](alur-status.md)).

## DB wajib

### `latihan.db` — DB belajar (env `OSN_BERKAS_DB`)

Skema inti di `schema.py` (versi lewat `PRAGMA user_version`, dicek `database.py`); banyak fitur menambah tabel
aditif secara lazy tanpa menaikkan versi.

| Tabel | Isi | Modul pemilik | Append-only |
| --- | --- | --- | --- |
| `siswa`, `kode_murid` | Anak dan kode murid | `students`, `kode_murid` | `kode_murid` tidak bisa diubah |
| `soal`, `malrule` | Soal ber-parameter dan pola kesalahan | `generator`, `catalog_*` | — |
| `sesi`, `sesi_soal`, `tautan_sesi` | Sesi latihan, snapshot penyajian soal, tautan bagikan | `session_store`, `share_links` | snapshot `sesi_soal` terkunci |
| `jawaban`, `diagnosis`, `lampiran` | Jawaban anak, kode diagnosis, foto | `answer_store`, `diagnosis`, `attachment_store` | — |
| `putaran_fokus`, `anggota_fokus`, `bukti_fokus`, `konfirmasi_hasil`, `snapshot_outcome`, `penyajian_outcome`, `kejadian_belajar` | Bukti dan kejadian siklus belajar | `learning_cycle*`, `learning_evidence_store` | ya (trigger) |
| `operasi_foto_baca` | Receipt operasi baca foto | `attachments` | ya |
| `profil_belajar` | Profil belajar anak | `learning_profile` | — |
| `harian_sesi`, `harian_soal`, `harian_jawaban`, `harian_kunci_tingkat`, `harian_kunci_log` | Latihan Harian, kunci tingkat oleh guru | `harian_*` | `harian_kunci_log` ya |
| `harian_order`, `harian_tagihan`, `harian_bukti`, `harian_verifikasi`, `harian_akses`, `harian_bukti_hapus`, `harian_refund` | Langganan Latihan Harian | `harian_langganan_store`, `harian_refund` | ledger append-only |
| `lombapaket_katalog` | Paket Lomba per event (nama, pertemuan, harga, harga upgrade) | `lomba_paket_katalog` | tidak dihapus, hanya diarsipkan |
| `lombapaket_order`, `lombapaket_tagihan`, `lombapaket_bukti`, `lombapaket_verifikasi`, `lombapaket_bukti_hapus`, `lombapaket_refund` | Pembelian Paket Lomba | `lomba_paket_beli`, `lomba_paket_putusan`, `lomba_paket_retensi` | ledger append-only |
| `pengaturan_les` | Pengaturan les, sakelar `*_aktif`, dan ID Meta Pixel (kunci `meta_pixel_id`: angka atau `mati`) | `pengaturan_les`, `meta_pixel_atur` | ya |
| `lomba_video` | Video cara mengerjakan per jenis soal (ID YouTube atau `jgm.NNN.vVV` berkas sendiri, tambah-saja; kosong = dicabut) | `lomba_video` | ya |
| `lomba_akses_manual` | Akses Lomba gratis dari admin (alasan, pemberi, pencabutan) | `lomba_akses_manual` | ikut terhapus bersama anak |
| `lomba_sesi`, `lomba_soal`, `lomba_jawaban` | Sesi Mode Lomba | `contest_*` | — |
| `cek_ulang`, `catatan_akhir_paket`, `tugas_ragu`, `lomba_ragu`, `lomba_sesi_fokus`, `lomba_belajar_selesai`, `lembaga_jurnal`, `peta_laporan` | Tabel aditif fitur | modul senama | `catatan_akhir_paket`, `lembaga_jurnal` ya |
| `lembaga`, `anggota_lembaga`, `pindah_siswa` | Lembaga les | `lembaga_store` | `pindah_siswa` ya |
| `persetujuan_daftar_anak`, `pin_orang_tua`, `pin_orang_tua_jejak` | Pendaftaran akun anak, PIN tirai | `daftar_anak_store`, `pin_orang_tua_store` | `pin_orang_tua_jejak` ya |
| `ortu_login`, `ortu_pin`, `wali_anak`, `ortu_jejak` | Login nomor WhatsApp, PIN mode anak, sambungan orang tua-anak, jejak tindakan admin | `schema_akun_ortu`, `akun_ortu_store` | `ortu_jejak` ya; `wali_anak` hanya bisa dicabut |
| `kontak_akun`, `kontak_nama` | WhatsApp dan nama orang dewasa pembayar (tanpa FK ke anak) | `kontak_akun`, `kontak_nama` | — |
| `ortu_login`, `ortu_pin`, `wali_anak` | Akun orang tua: nomor login (unik), PIN keluar mode anak, sambungan ke anak (satu wali aktif per anak). | `akun_ortu_store`, `schema_akun_ortu` | `wali_anak`: hanya pencabutan sekali; ikut terhapus bila baris `siswa` dihapus. `ortu_login` baru bisa dihapus setelah semua sambungannya dicabut |
| `cek_gratis`, `laporan_ortu`, `tautan_laporan` | Cek gratis, laporan Guru lama dan tautannya (hash) | `cek_gratis`, `parent_report_store` | — |
| `eksekusi_pendamping` | Tabel warisan Pendamping | — | — |

### `admin-control.db` — admin, pembayaran, kelas (env `ADMIN_BERKAS_DB`)

`admin_store_core.VERSI_SKEMA = 7`.

| Kelompok tabel | Isi | Modul pemilik | Append-only |
| --- | --- | --- | --- |
| `pesanan_order`, `pesanan_jendela`, `pesanan_pengamatan`, `pesanan_receipt`, `pesanan_yatim`, `pesanan_refund` | Pesanan Peta (QRIS) | `pesanan_*` | ledger |
| `transfer_tagihan`, `transfer_bukti`, `transfer_bukti_hapus`, `transfer_verifikasi`, `transfer_lunas`, `transfer_refund` | Transfer rekening | `pesanan_transfer*` | ledger |
| `kelas_order`, `kelas_tagihan`, `kelas_bukti`, `kelas_verifikasi`, `kelas_akses`, `kelas_keluarga`, `tagihan_catatan` | Paket Belajar | `kelas_*` | ledger |
| `jadwal_kelompok`, `jadwal_penempatan`, `jadwal_pertemuan` | Jadwal kelas | `jadwal_store`, `jadwal_*` | — |
| `purna_voucher_pakai`, `purna_laporan_terbit` | Voucher Peta, laporan terbit | `purna` | ya |
| `refund_alasan` | Alasan refund tulis sendiri (kode `lainnya`, 4 Des 2026; migrasi `refund_migrasi.py`) | `pesanan_refund_alasan` | ya |
| `nominal_refund` | Nominal refund sebagian (K1a, 5 Des 2026; baris hanya untuk refund sebagian; migrasi `refund_nominal_migrasi.py`) | `pesanan_refund_nominal` | ya |
| `pengembalian_kelas` | Catatan refund Paket Belajar (hanya catatan uang, paket tidak diubah; kolom `nominal` kosong = penuh; migrasi `pengembalian_kelas_migrasi.py`; seperti `kelas_order`, tidak ikut dihapus bersama keluarga) | `pengembalian_*` | ya |
| `harga_produk`, `harga_riwayat` | Harga aktif dan riwayatnya | `harga` | `harga_riwayat` ya |
| `paket_akun`, `paket_invoice`, `paket_receipt`, `paket_grant`, `paket_rekonsiliasi` | Paket langganan v2 lama | `subscription_package_*` | — |

### DB wajib lain

| DB | Isi | Catatan |
| --- | --- | --- |
| `ai-control.db` (`AI_BERKAS_DB`) | Konfigurasi dan ledger AI (draf cetakan) | `ai_store.VERSI_SKEMA = 2` |
| `pendamping.db` | Sisa skema Pendamping: kuota, kebijakan, konteks | `assistant_schema.VERSI_SKEMA = 5` (tabel chat di-DROP 3 Des) |
| `riset-konsumen.db` (sisa, tidak dibaca) | Riset konsumen (store dicabut K3 tahap 2) | Dihapus lewat operasi terpisah berizin; tidak ikut backup baru |
| `sandi.json` (`OSN_BERKAS_SANDI`) | Akun dan hash sandi | Ditulis atomik (`auth`, `json_storage`) |

## DB fitur (dibuat saat fiturnya pertama dipakai)

| Berkas `/data/…` | Isi | Modul |
| --- | --- | --- |
| `sakelar.db` | Sakelar fitur + `audit_sakelar` | `feature_switch` |
| `kurikulum.db`, `cetakan.db`, `cetakan_ai.db` | Override kurikulum, cetakan soal, kuota draf AI | `kurikulum_override`, `cetakan_store`, `cetakan_ai_store` |
| `guru-tautan.db` | Kode anak, permintaan, putusan penautan | `guru_tautan_*` (ledger) |
| `guru-tugas.db` | Tugas guru | `guru_tugas_*` |
| `guru-catatan.db` | Catatan sesi, tugas pertemuan, tinjauan tugas | `guru_catatan_*` (append-only) |
| `guru-pertemuan.db` | Kehadiran dan jurnal pertemuan | `guru_pertemuan_*` |
| `guru-jadwal-tetap.db` | Jadwal tetap dan usulannya | `guru_jadwal_tetap_*` |
| `jadwal-private.db` | Slot, pengajuan, pola Private, kelas guru | `jadwal_private_*`, `guru_kelas` |
| `tautan-ortu.db` | Handle tautan orang tua (token mentah tidak disimpan) | `tautan_ortu_*` |
| `guru-honor.db` | Aturan, rekening, pembayaran honor | `guru_honor_*` |
| `guru-pengganti.db` | Tawaran guru pengganti | `guru_pengganti_tawar` |
| `guru-panel-v2.db` | Notifikasi dibaca, WA ke guru, serah terima | `guru_notifikasi_*` |
| `guru-kontak-jurnal.db`, `guru-status-jurnal.db` | Jurnal sunting WA guru, jurnal aktif/nonaktif guru | `guru_kontak_jurnal`, `guru_status_jurnal` (append-only) |
| `pantauan.db` (`PANTAUAN_DB`) | Hitungan tanpa identitas anak: total Cek per materi, tanggal mulai cek per akun, tujuan dan sumber tautan per akun orang tua, kunjungan halaman depan dan daftar per hari. CHECK sumber diperluas di tempat (`user_version` tetap 1) | `pantauan_dasar`, `pantauan_harian` (dipanggil `cek_retensi` sebelum sapuan), `pantauan_asal` (sesudah daftar), `pantauan_kunjungan`; dibaca `pantauan_corong` |
| `surel-ortu.db` (`SUREL_ORTU_DB`, 0600) | Alamat email orang tua (`alamat`: status dan token) dan antrean kirim (`kiriman`: antara lain `alamat_sidik` untuk cek alamat sama, `kotak_sidik` untuk batas per kotak surat, `siswa_id` yang walinya diperiksa sebelum kirim; NULL untuk konfirmasi dan sandi; `data` jenis `sandi` memuat token utuh hanya selama antre); terpisah dari data belajar anak, dibuat saat tulis pertama. Retensi 365 hari tanpa aktivitas | `surel_ortu_*` |
| `lomba-contoh.db` + `/data/contoh-lomba/` | Contoh soal Lomba (hapus otomatis 180 hari) | `lomba_contoh_*` |

## Backup

Backup harian dan bundle rilis diatur di [operational-backup.md](operational-backup.md) dan
[production-release.md](production-release.md). Ringkasnya: lima DB wajib + `sandi.json` + semua DB fitur di atas
(bila ada) masuk backup harian. **Tidak** ikut: lampiran (ikut bundle rilis), bukti transfer (sementara 30 hari),
kunci tautan orang tua, dan contoh soal Lomba (keputusan Pemilik 3 Des 2026).
