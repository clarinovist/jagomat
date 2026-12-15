# Katalog sakelar fitur

Kolom produksi = pembacaan read-only 15 Des 2026 pagi di host `nugrohopramono` (setelah pindah VPS 14 Des), kecuali
dicatat lain. Enam sakelar materi dan sepuluh sakelar Pengaturan les dipensiunkan 15 Des 2026: fiturnya selalu hidup
(lihat [Sakelar pensiun](#sakelar-pensiun) dan [Pengaturan les pensiun](#pengaturan-les-pensiun)).

Ada **tiga lapis** yang menentukan apakah sebuah fitur hidup:

1. **Konstanta kode** (misalnya `PRIVATE_OTOMATIS_AKTIF = True`). Mengubahnya butuh rilis.
2. **Sakelar admin**, dua jenis:
   - **Sakelar fitur** (`feature_switch.NAMA_SAKELAR`, halaman `/admin/sakelar`): baris DB `sakelar.db` menang;
     tanpa baris, nilai dibaca dari env lama; env tidak sah = mati (`feature_switch.aktif`, `sakelar_registry`).
   - **Pengaturan les** (`pengaturan_les.DEFINISI`, halaman `/admin/kelas/pengaturan-les`): tabel append-only
     `pengaturan_les` di `latihan.db`; baris terbaru per kunci berlaku; tanpa baris = nilai bawaan.
3. **Nilai efektif** = konstanta kode **dan** sakelar admin hidup.

Kolom **Produksi** dibaca read-only dari container live pada 15 Des 2026 (sumber nilai disebut: *DB*, *env*,
atau *bawaan*). Nilai ini basi begitu admin mengubah sakelar: cek ulang di halaman admin sebelum mengandalkannya.

## Sakelar fitur (`/admin/sakelar`)

| Sakelar | Membuka | Bawaan tanpa DB/env | Produksi 15 Des |
| --- | --- | --- | --- |
| `FUNNEL_AKTIF` | Cek Kemampuan publik, contoh Peta, Paket Coba | mati | hidup (DB) |
| `PESANAN_TRANSFER_AKTIF` | Bayar lewat transfer rekening (perlu rekening diisi) | mati | hidup (DB) |
| `PAKET_BELAJAR` | Paket Belajar 1 bulan Private/Mini: pilih, bayar, jadwal | mati | hidup (DB) |
| `DAFTAR_AKUN_ANAK` | Pendaftaran publik membuat akun anak (perlu env `OSN_LEMBAGA_ANTREAN`); juga halaman orang tua, `/ortu/<token>`, `/pembayaran` | mati | hidup (DB; env lembaga terisi) |
| `DAFTAR_GURU` | Guru mendaftar sendiri lewat `/daftar?peran=guru` | mati | hidup (DB) |
| `LATIHAN_HARIAN` | Latihan Harian murid dan langganannya | mati | hidup (DB) |
| `OSN_LOMBA` | Latihan Lomba murid, Lomba guru dan admin | mati | hidup (DB) |
| `OSN_BANK_KALIMAT` | Bank kalimat soal terkurasi | mati | hidup (DB) |
| `OSN_LOMBA_SASMO` | Bank Simulasi SASMO kelas 2–6 (5 pilihan) bisa dipilih untuk event lomba; di bawah Latihan Lomba (keputusan Pemilik 14 Des 2026; env hanya fallback, hanya `"1"`). Aman sejak recovery 44c1c0e2 memahami 5 pilihan | mati | hidup (DB; dinyalakan ulang 15 Des 06.36 WIB di host baru) |

Semua sakelar sudah punya baris di `sakelar.db` produksi. Cadangkan `sakelar.db` sebelum mengubahnya
([production-release.md](production-release.md)).

## Sakelar pensiun

Dipensiunkan 15 Des 2026 atas keputusan Pemilik. Fiturnya selalu hidup (sama dengan keadaan produksi saat itu) dan
barisnya tidak tampil lagi di `/admin/sakelar`. Env `OSN_*` lama untuk nama-nama ini tidak dibaca lagi.

| Sakelar lama | Sekarang selalu |
| --- | --- |
| `OSN_CEK_BLUEPRINT` | Cek Kemampuan baru 20 soal untuk kelas 1–6; cek 15 soal yang sudah ada tetap bisa dikerjakan dan dibaca |
| `OSN_MATERI_DASAR` | Materi dasar P1–P2 di Latihan dan Cek kelas 1–2 |
| `OSN_DASAR_LENGKAP` | Lima jenis soal bilangan dasar P1–P2, dua soal per jenis |
| `OSN_BILANGAN_SEKOLAH` | Topik Bilangan Sekolah (Latihan manual guru dan lembar cetak) |
| `OSN_MATEMATIKA_AWAL` | Topik Matematika Awal (Latihan manual guru dan lembar cetak) |
| `OSN_CETAK_RINGKAS` | Tata letak cetak pilihan ganda ringkas |

Nama-nama ini tetap ada di CHECK tabel `sakelar` (`feature_switch._NAMA_SKEMA`), karena `PRAGMA integrity_check`
ikut memeriksa CHECK dan image lama harus tetap bisa membaca DB. Barisnya (semua hidup di produksi) **jangan dihapus
atau diubah** selama image pemulihan masih kode lama: kode lama membaca baris itu, dan tanpa baris ia jatuh ke env
yang di host baru kosong (= mati). Kode baru mengabaikan baris itu; riwayat lama tetap tampil dengan label lamanya.
Pemeriksaan pasangan rilis (`scripts/release_question_pair.py`) menyetel env `OSN_CETAK_RINGKAS=1` khusus untuk image
pemulihan lama, supaya hash cetak dibandingkan pada keadaan produksi; baris env itu boleh dihapus setelah image
pemulihan memuat kode pensiun ini.

## Pengaturan les (`/admin/kelas/pengaturan-les`)

| Kunci | Membuka | Konstanta kode | Bawaan | Produksi 15 Des |
| --- | --- | --- | --- | --- |
| `private_otomatis_aktif` | Jadwal Private otomatis (guru dipilih sistem) | `PRIVATE_OTOMATIS_AKTIF = True` | mati | **hidup** (DB, sejak 8 Des) |
| `pengganti_tawar_aktif` | Tawar-terima-konfirmasi guru pengganti | — | mati | mati (bawaan) |
| `honor_guru_aktif` | Honor guru: aturan admin, rekening, Riwayat & Honor | — | mati | mati (bawaan) |
| `notifikasi_guru_aktif` | Lonceng notifikasi guru, WA admin ke guru, serah terima | — | mati | mati (bawaan) |
| `xp_level_aktif` | XP dan Level anak | — | mati | mati (bawaan) |
| `lomba_fokus_aktif` | Anak melihat Latihan Fokus (soal yang perlu diulang) di Mode Lomba | — | mati | **hidup** (DB `pengaturan_les`, 7 Des 2026 atas izin Pemilik) |
| `ortu_bantu_ai_aktif` | Halaman orang tua (akun anak dan tautan WA): tombol "Bantu jelaskan dengan AI" di contoh "Sering salah"; hanya menyalin pertanyaan ke papan klip, aplikasi tidak memanggil AI | — | mati | **hidup** (DB `pengaturan_les`, 15 Des 2026 atas izin Pemilik; rilis eca68276) |
| `honor_mini_izin_dihitung` | Bukan sakelar fitur: pilihan Ya/Tidak di kartu Honor Mini Class (Aturan les), anak Mini yang izin tetap dihitung honornya. Tidak tampil di `/admin/sakelar` | — | tidak | live 7 Des 2026 (d729f292), bawaan Tidak |

Angka dan teks yang juga diatur di halaman ini (bukan sakelar): `izin_hari_minimal`, `jam_jawab_pengganti`, `jam_mendadak_pengganti`, `bintang_tiga_persen`,
`bintang_dua_persen`, `menit_buka_kelas`, `jendela_wa_hari`, `harga_harian_bulanan`, `harga_harian_tahunan`,
`bobot_bintang_*`, `nama_lencana_rajin`, `nama_lencana_tepat`, `kuota_antrean_peta` (area Peta Kemampuan: batas order
Peta yang belum dibayar, 1–999, bawaan `pesanan_dasar.KUOTA_ORDER` = 100; order lunas tidak dihitung; galat baca =
bawaan). Bawaan dan batasnya ada di `pengaturan_les.DEFINISI`.

**Baris yatim:** produksi masih punya baris `ganti_paket_status_aktif = 1`. Kunci itu sudah dihapus dari kode
(ganti paket berstatus dipensiunkan 2 Des 2026) dan diabaikan.

## Pengaturan les pensiun

Dipensiunkan 15 Des 2026 atas keputusan Pemilik. Fiturnya selalu hidup (sama dengan keadaan produksi saat itu) dan
barisnya tidak tampil lagi di `/admin/sakelar`. Mematikannya butuh rilis.

| Kunci lama | Sekarang selalu hidup | Gerbang di kode |
| --- | --- | --- |
| `guru_tugas_aktif` | Ruang Anak les: tugas guru, Masuk kelas, lencana, Paket selesai | `guru_tugas_aturan.GURU_TUGAS_AKTIF` |
| `cek_ulang_aktif` | Cek ulang gratis setelah paket + Laporan Perkembangan (tetap butuh `PAKET_BELAJAR` dan `FUNNEL_AKTIF`) | `cek_ulang_aturan.CEK_ULANG_AKTIF` |
| `wa_antrean_aktif` | Antrean Pesan WhatsApp admin | `wa_antrean_aturan.WA_ANTREAN_AKTIF` |
| `jadwal_tetap_aktif` | Jadwal tetap guru + peta kapasitas | `guru_jadwal_tetap_aturan.GURU_JADWAL_TETAP_AKTIF` |
| `izin_guru_aktif` | Izin guru + penanganan sesi | `guru_izin_aturan.IZIN_GURU_AKTIF` |
| `profil_murid_guru_aktif` | Panel Guru: Murid + profil murid | `guru_murid_http.PROFIL_MURID_AKTIF` |
| `laporan_lengkap_aktif` | Laporan Perkembangan lengkap + catatan akhir paket | `orang_tua_http.LAPORAN_LENGKAP_AKTIF` |
| `panel_guru_aktif` | Panel Guru (beranda, menu samping, Jadwal Mengajar, Lomba, cari) | `guru_panel_http.PANEL_GURU_AKTIF` |
| `ulangi_soal_aktif` | Ulangi soal salah di Latihan Harian (tetap butuh `LATIHAN_HARIAN`) | `ulangi_http.ULANGI_AKTIF` |
| `lomba_unggah_aktif` | Unggah contoh soal Lomba, hanya untuk pengelola | tanpa konstanta |

Nama-nama ini tercatat di `pengaturan_les.KUNCI_PENSIUN` dan tidak boleh dipakai ulang (modul menolak dimuat bila
sebuah setelan baru memakainya). Baris lamanya di tabel `pengaturan_les` produksi **jangan dihapus**: kode baru
mengabaikannya, tetapi image pemulihan lama masih membacanya. Enam di antaranya berbawaan mati di kode lama
(`izin_guru_aktif`, `profil_murid_guru_aktif`, `laporan_lengkap_aktif`, `panel_guru_aktif`, `ulangi_soal_aktif`,
`lomba_unggah_aktif`), jadi tanpa baris itu fiturnya ikut mati saat kembali ke image lama.

## Hanya konstanta kode (tanpa sakelar admin)

| Konstanta | Nilai | Akibat |
| --- | --- | --- |
| `guru_tautan_aturan.KODE_ANAK_AKTIF` | `True` | Orang tua bisa membuat kode anak untuk guru |
| `guru_tautan_aturan.GURU_TAUTAN_BARU_AKTIF` | `False` | Guru tidak bisa menautkan anak **baru** lewat kode anak (K-B); tautan lama tetap |

## Env lain yang mengubah perilaku

Bukan sakelar admin; diatur di konfigurasi server.

| Env | Arti | Produksi 15 Des |
| --- | --- | --- |
| `OSN_LEMBAGA_ANTREAN` | Lembaga penampung akun anak pendaftar (syarat `DAFTAR_AKUN_ANAK`) | terisi |
| `PENDAMPING_AKTIF` | Sisa gerbang Pendamping AI (fitur sudah dicabut 3 Des) | `0` |
| `OSN_PG_TANPA_PETUNJUK_EKSAK` | Sembunyikan petunjuk isian eksak di cetak pilihan ganda | tidak diisi (mati) |
| `OSN_VISUAL_KELUARGA` | Keluarga soal bergambar yang menyala | `statistika,geometri-datar,geometri-ruang,pengukuran,kombinatorik,pola-bilangan` (tanpa `matematika-awal`) |
| `SENSOR_KOLEKSI_SIAP` | Tawaran izin analitik tambahan (sensor) di halaman Akun; bukan izin keluarga | **tidak diisi (mati)**; host lama `1` (dibaca 25 Nov), tidak terbawa saat pindah VPS 14 Des |

## Cara mengecek nilai produksi

Paling aman lewat halaman admin `/admin/sakelar` dan `/admin/kelas/pengaturan-les` (kolom sumber "diatur admin"
vs "nilai bawaan server"). Pembacaan lewat SSH hanya read-only (`mode=ro` + `query_only`), tanpa menampilkan
actor id, sesuai [CLAUDE.md](../CLAUDE.md) §7.
