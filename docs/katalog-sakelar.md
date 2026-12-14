# Katalog sakelar fitur

Kolom produksi = pembacaan 3 Des 2026 (rilis 93b21f35), kecuali dicatat lain. Daftar kunci diperbarui 14 Des 2026
(`ortu_bantu_ai_aktif`, live sejak rilis eca68276 dan dinyalakan 15 Des 2026; sebelumnya rilis d729f292, live 7 Des 2026 malam).

Ada **tiga lapis** yang menentukan apakah sebuah fitur hidup:

1. **Konstanta kode** (misalnya `GURU_TUGAS_AKTIF = True`). Mengubahnya butuh rilis.
2. **Sakelar admin**, dua jenis:
   - **Sakelar fitur** (`feature_switch.NAMA_SAKELAR`, halaman `/admin/sakelar`): baris DB `sakelar.db` menang;
     tanpa baris, nilai dibaca dari env lama; env tidak sah = mati (`feature_switch.aktif`, `sakelar_registry`).
   - **Pengaturan les** (`pengaturan_les.DEFINISI`, halaman `/admin/kelas/pengaturan-les`): tabel append-only
     `pengaturan_les` di `latihan.db`; baris terbaru per kunci berlaku; tanpa baris = nilai bawaan.
3. **Nilai efektif** = konstanta kode **dan** sakelar admin hidup.

Kolom **Produksi** dibaca read-only dari container live pada 3 Des 2026 (sumber nilai disebut: *DB*, *env*,
atau *bawaan*). Nilai ini basi begitu admin mengubah sakelar: cek ulang di halaman admin sebelum mengandalkannya.

## Sakelar fitur (`/admin/sakelar`)

| Sakelar | Membuka | Bawaan tanpa DB/env | Produksi 3 Des |
| --- | --- | --- | --- |
| `FUNNEL_AKTIF` | Cek Kemampuan publik, contoh Peta, Paket Coba | mati | hidup (DB) |
| `PESANAN_TRANSFER_AKTIF` | Bayar lewat transfer rekening (perlu rekening diisi) | mati | hidup (DB) |
| `PAKET_BELAJAR` | Paket Belajar 1 bulan Private/Mini: pilih, bayar, jadwal | mati | hidup (DB) |
| `DAFTAR_AKUN_ANAK` | Pendaftaran publik membuat akun anak (perlu env `OSN_LEMBAGA_ANTREAN`); juga halaman orang tua, `/ortu/<token>`, `/pembayaran` | mati | hidup (DB; env lembaga terisi) |
| `DAFTAR_GURU` | Guru mendaftar sendiri lewat `/daftar?peran=guru` | mati | hidup (DB) |
| `LATIHAN_HARIAN` | Latihan Harian murid dan langganannya | mati | hidup (DB) |
| `OSN_LOMBA` | Latihan Lomba murid, Lomba guru dan admin | mati | hidup (DB) |
| `OSN_CETAK_RINGKAS` | Tata letak cetak pilihan ganda ringkas | mati | hidup (DB) |
| `OSN_BANK_KALIMAT` | Bank kalimat soal terkurasi | mati | hidup (DB) |
| `OSN_CEK_BLUEPRINT` | Cek 20 soal per kelas (blueprint) | mati | hidup (env) |
| `OSN_DASAR_LENGKAP` | Jenis soal bilangan dasar kelas 1–2 yang lengkap | mati | hidup (env) |
| `OSN_BILANGAN_SEKOLAH` | Topik Bilangan Sekolah | mati | hidup (env) |
| `OSN_MATEMATIKA_AWAL` | Topik Matematika Awal | **hidup** (`BAWAAN = "1"`) | hidup (bawaan) |
| `OSN_MATERI_DASAR` | Materi dasar di latihan dan cek | mati | hidup (env) |
| `OSN_LOMBA_SASMO` | Bank Simulasi SASMO kelas 2–6 (5 pilihan) bisa dipilih untuk event lomba; di bawah Latihan Lomba (keputusan Pemilik 14 Des 2026; env hanya fallback, hanya `"1"`). Aman sejak recovery 44c1c0e2 memahami 5 pilihan | mati | hidup (DB, 14 Des) |

Lima sakelar terbawah belum punya baris di `sakelar.db` karena tabelnya baru diperlebar saat sakelar diubah
pertama kali. Cadangkan `sakelar.db` sebelum mengubahnya ([production-release.md](production-release.md)).

## Pengaturan les (`/admin/kelas/pengaturan-les`)

| Kunci | Membuka | Konstanta kode | Bawaan | Produksi 3 Des |
| --- | --- | --- | --- | --- |
| `guru_tugas_aktif` | Ruang Anak les: tugas guru, Masuk kelas, lencana, Paket selesai | `GURU_TUGAS_AKTIF = True` | hidup | hidup (bawaan) |
| `cek_ulang_aktif` | Cek ulang gratis setelah paket + Laporan Perkembangan | `CEK_ULANG_AKTIF = True` | hidup | hidup (bawaan) |
| `wa_antrean_aktif` | Antrean Pesan WhatsApp admin | `WA_ANTREAN_AKTIF = True` | hidup | hidup (bawaan) |
| `jadwal_tetap_aktif` | Jadwal tetap guru + peta kapasitas | `GURU_JADWAL_TETAP_AKTIF = True` | hidup | hidup (bawaan) |
| `izin_guru_aktif` | Izin guru + penanganan sesi | `IZIN_GURU_AKTIF = True` | mati | hidup (DB) |
| `profil_murid_guru_aktif` | Panel Guru: Murid saya + profil murid | `PROFIL_MURID_AKTIF = True` | mati | hidup (DB) |
| `laporan_lengkap_aktif` | Laporan Perkembangan lengkap + catatan akhir paket | — | mati | hidup (DB) |
| `panel_guru_aktif` | Panel Guru v2 (beranda, menu samping, Jadwal Mengajar, Lomba, cari) | — | mati | hidup (DB) |
| `ulangi_soal_aktif` | Ulangi soal salah di Latihan Harian (Jagoan Plus) | — | mati | hidup (DB, sejak 2 Des) |
| `private_otomatis_aktif` | Jadwal Private otomatis (guru dipilih sistem) | `PRIVATE_OTOMATIS_AKTIF = True` | mati | mati (bawaan) |
| `pengganti_tawar_aktif` | Tawar-terima-konfirmasi guru pengganti | — | mati | mati (bawaan) |
| `honor_guru_aktif` | Honor guru: aturan admin, rekening, Riwayat & Honor | — | mati | mati (bawaan) |
| `notifikasi_guru_aktif` | Lonceng notifikasi guru, WA admin ke guru, serah terima | — | mati | mati (bawaan) |
| `xp_level_aktif` | XP dan Level anak | — | mati | mati (bawaan) |
| `lomba_unggah_aktif` | Admin mengunggah contoh soal Lomba | — | mati | **hidup** (DB, dinyalakan 4 Des 2026 atas izin Pemilik) |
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

## Hanya konstanta kode (tanpa sakelar admin)

| Konstanta | Nilai | Akibat |
| --- | --- | --- |
| `guru_tautan_aturan.KODE_ANAK_AKTIF` | `True` | Orang tua bisa membuat kode anak untuk guru |
| `guru_tautan_aturan.GURU_TAUTAN_BARU_AKTIF` | `False` | Guru tidak bisa menautkan anak **baru** lewat kode anak (K-B); tautan lama tetap |

## Env lain yang mengubah perilaku

Bukan sakelar admin; diatur di konfigurasi server.

| Env | Arti | Produksi 3 Des |
| --- | --- | --- |
| `OSN_LEMBAGA_ANTREAN` | Lembaga penampung akun anak pendaftar (syarat `DAFTAR_AKUN_ANAK`) | terisi |
| `PENDAMPING_AKTIF` | Sisa gerbang Pendamping AI (fitur sudah dicabut 3 Des) | `0` |
| `OSN_PG_TANPA_PETUNJUK_EKSAK` | Sembunyikan petunjuk isian eksak di cetak pilihan ganda | tidak diisi (mati) |

## Cara mengecek nilai produksi

Paling aman lewat halaman admin `/admin/sakelar` dan `/admin/kelas/pengaturan-les` (kolom sumber "diatur admin"
vs "nilai bawaan server"). Pembacaan lewat SSH hanya read-only (`mode=ro` + `query_only`), tanpa menampilkan
actor id, sesuai [CLAUDE.md](../CLAUDE.md) §7.
