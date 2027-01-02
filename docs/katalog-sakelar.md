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

Kolom **Nama di halaman** = label yang dilihat admin (ditulis ulang 15 Des 2026 supaya terbaca tanpa istilah teknis;
menggantikan butir P3 dan P4 keputusan sakelar ringkas 8 Des). Nama, "Saat hidup", dan "Saat mati" ditulis di
`sakelar_registry.py` (sakelar fitur), `pengaturan_les.DEFINISI` (nama sakelar les), dan `sakelar_les_teks.py`
(penjelasan sakelar les). Mengubah gerbang di kode = memperbarui teks itu dan tabel
[akibat saat dimatikan](#akibat-saat-dimatikan).

## Sakelar fitur (`/admin/sakelar`)

| Sakelar | Nama di halaman | Membuka | Bawaan tanpa DB/env | Produksi 15 Des |
| --- | --- | --- | --- | --- |
| `FUNNEL_AKTIF` | Cek Kemampuan dan Peta Kemampuan | Cek Kemampuan, contoh Peta, beli Peta Kemampuan | mati | hidup (DB) |
| `PESANAN_TRANSFER_AKTIF` | Bayar Peta Kemampuan lewat transfer | Bayar Peta Kemampuan lewat transfer (perlu Cek Kemampuan hidup dan rekening diisi) | mati | hidup (DB) |
| `PAKET_BELAJAR` | Paket Belajar 1 Bulan | Paket Belajar 1 bulan Private/Mini: pilih, bayar, jadwal | mati | hidup (DB) |
| `DAFTAR_AKUN_ANAK` | Akun anak dan halaman orang tua | Pendaftaran publik membuat akun anak (perlu env `OSN_LEMBAGA_ANTREAN`); juga halaman orang tua, `/ortu/<token>`, `/pembayaran` | mati | hidup (DB; env lembaga terisi) |
| `DAFTAR_GURU` | Guru bisa daftar sendiri | Guru mendaftar sendiri lewat `/daftar?peran=guru` | mati | hidup (DB) |
| `LATIHAN_HARIAN` | Latihan Harian | Latihan Harian murid dan langganannya | mati | hidup (DB) |
| `OSN_LOMBA` | Latihan Lomba | Latihan Lomba murid, Paket Lomba, Lomba guru dan admin | mati | hidup (DB) |
| `OSN_BANK_KALIMAT` | Variasi kalimat soal cerita | Bank kalimat soal terkurasi | mati | hidup (DB) |
| `OSN_LOMBA_SASMO` | Simulasi SASMO (kelas 2-6) | Bank Simulasi SASMO kelas 2–6 (5 pilihan) bisa dipilih untuk event lomba; di bawah Latihan Lomba (keputusan Pemilik 14 Des 2026; env hanya fallback, hanya `"1"`). Aman sejak recovery 44c1c0e2 memahami 5 pilihan | mati | hidup (DB; dinyalakan ulang 15 Des 06.36 WIB di host baru) |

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

| Kunci | Nama di halaman | Membuka | Konstanta kode | Bawaan | Produksi 15 Des |
| --- | --- | --- | --- | --- | --- |
| `private_otomatis_aktif` | Jadwal Private otomatis | Orang tua pilih jam kosong, guru dipilih sistem, jadwal langsung terkunci | `PRIVATE_OTOMATIS_AKTIF = True` | mati | **hidup** (DB, sejak 8 Des) |
| `pengganti_tawar_aktif` | Tawarkan kelas pengganti ke guru lain | Tawar-terima-konfirmasi guru pengganti | — | mati | mati (bawaan) |
| `honor_guru_aktif` | Honor guru | Honor guru: aturan admin, rekening, Riwayat & Honor | — | mati | mati (bawaan) |
| `notifikasi_guru_aktif` | Notifikasi guru dan serah terima murid | Lonceng notifikasi guru, WA admin ke guru, serah terima | — | mati | mati (bawaan) |
| `xp_level_aktif` | XP dan Level anak | XP dan Level dari jawaban benar Latihan Harian | — | mati | mati (bawaan) |
| `lomba_fokus_aktif` | Latihan Fokus untuk anak | Anak melihat Latihan Fokus (soal yang perlu diulang) di Mode Lomba | — | mati | **hidup** (DB `pengaturan_les`, 7 Des 2026 atas izin Pemilik) |
| `lomba_belajar_aktif` | Belajar jenis soal untuk anak | Anak memilih satu jenis soal bank event, melihat contoh berjawaban, lalu mengerjakan 5 soal tanpa waktu dengan umpan balik per soal (tanpa sesi lomba; di bawah `OSN_LOMBA`) | — | mati | mati (bawaan; belum dirilis) |
| `ortu_bantu_ai_aktif` | Tombol Bantu jelaskan dengan AI | Halaman orang tua (akun anak dan tautan WA): tombol "Bantu jelaskan dengan AI" di contoh "Sering salah", dan (17 Des 2026) tombol "Salin pertanyaan untuk AI" pada soal salah/kosong di hasil Latihan Lomba anak; hanya menyalin pertanyaan ke papan klip, aplikasi tidak memanggil AI | — | mati | **hidup** (DB `pengaturan_les`, 15 Des 2026 atas izin Pemilik; rilis eca68276) |
| `akun_orang_tua_aktif` | Akun orang tua | `/daftar` membuat akun orang tua dengan nomor WhatsApp dan anak pertamanya (butuh `DAFTAR_AKUN_ANAK` dan lembaga antrean siap) | — | mati | **hidup** (DB `pengaturan_les`, 24 Des 2026 atas izin Pemilik; rilis c18430fe) |
| `honor_mini_izin_dihitung` | — | Bukan sakelar fitur: pilihan Ya/Tidak di kartu Honor Mini Class (Aturan les), anak Mini yang izin tetap dihitung honornya. Tidak tampil di `/admin/sakelar` | — | tidak | live 7 Des 2026 (d729f292), bawaan Tidak |

Angka dan teks yang juga diatur di halaman ini (bukan sakelar): `izin_hari_minimal`, `jam_jawab_pengganti`, `jam_mendadak_pengganti`, `bintang_tiga_persen`,
`bintang_dua_persen`, `menit_buka_kelas`, `jendela_wa_hari`, `harga_harian_bulanan`, `harga_harian_tahunan`,
`bobot_bintang_*`, `nama_lencana_rajin`, `nama_lencana_tepat`, `kuota_antrean_peta` (area Peta Kemampuan: batas order
Peta yang belum dibayar, 1–999, bawaan `pesanan_dasar.KUOTA_ORDER` = 100; order lunas tidak dihitung; galat baca =
bawaan). Bawaan dan batasnya ada di `pengaturan_les.DEFINISI`.

### Akibat saat dimatikan

Dicocokkan dengan gerbang di kode 15 Des 2026. Di halaman admin hanya akibat terbesarnya yang ditulis. Data tidak dihapus
oleh sakelar mana pun, tetapi **masa yang sudah dibayar tetap berjalan** (Paket Belajar, Latihan Harian, Paket Lomba).

| Sakelar | Tertutup | Tetap jalan | Gerbang |
| --- | --- | --- | --- |
| `FUNNEL_AKTIF` | Mulai Cek Kemampuan, beli Peta, cek ulang gratis dan Laporan Perkembangan anak les, transfer Peta | Akun dan latihan | `cek_murid`, `funnel_http`, `cek_http`, `pesanan`, `cek_ulang_aturan` |
| `PESANAN_TRANSFER_AKTIF` | Transfer untuk Peta Kemampuan | Bayar paket les, Latihan Harian, Paket Lomba (jalur sendiri) | `pesanan_transfer_gerbang` |
| `PAKET_BELAJAR` | Beli paket, pilih jadwal, tagihan; jadwal, Masuk kelas, materi, dan Paket selesai anak les; tugas dan catatan les di halaman orang tua; cek ulang gratis; Latihan Harian tanpa batas untuk anak yang sudah bayar tetapi belum dapat guru | Tanggal akhir paket; Latihan Harian tanpa batas anak yang sudah punya guru | `kelas_murid_http`, `student_http`, `jadwal_anak_kartu`, `les_materi_anak`, `orang_tua_guru`, `cek_ulang_aturan`, `akses_harian` |
| `DAFTAR_AKUN_ANAK` | Halaman orang tua, tautan `/ortu/<token>`, `/pembayaran`, Cek Kemampuan dan beli Peta dari akun anak; pendaftar baru mendapat akun guru | Masuk dengan akun anak yang sudah ada | `orang_tua_http`, `tautan_ortu_http`, `pembayaran_http`, `cek_murid`, `pesanan_murid_http`, `registration_http` |
| `DAFTAR_GURU` | `/daftar?peran=guru` | Akun guru yang sudah ada | `guru_daftar_http` |
| `LATIHAN_HARIAN` | Latihan Harian semua anak termasuk pelanggan, beli langganan | Tanggal akhir langganan; admin memeriksa bukti yang sudah masuk | `harian_http`, `harian_langganan_murid_http` |
| `OSN_LOMBA` | Latihan Lomba anak (juga yang Paket Lombanya lunas), Lomba di Panel Guru dan halaman orang tua, beli Paket Lomba | Akses tetap berakhir di hari lomba | `contest_gate`, `lomba_paket_murid_http`, `guru_lomba_http`, `orang_tua_kartu_lomba` |
| `OSN_BANK_KALIMAT` | Variasi kalimat dan nama di soal cerita baru | Soal yang sudah dibuat | `story_frames`, `variasi_kalimat` |
| `OSN_LOMBA_SASMO` | Pilihan bank SASMO untuk event baru | Event SASMO yang sudah ada | `contest_bank` |
| `private_otomatis_aktif` | Pilih jam kosong dan kunci otomatis | Pengajuan dua hari dan satu jam yang disetujui admin; jadwal terkunci | `jadwal_private_otomatis_http`, `jadwal_private_pola_http` |
| `pengganti_tawar_aktif` | Tawaran baru, jawaban guru, kepastian admin (tawaran berjalan tertahan) | Admin menetapkan pengganti langsung | `guru_pengganti_tawar`, `admin_pengganti_http`, `admin_kapasitas_http` |
| `honor_guru_aktif` | Halaman honor admin, Riwayat & Honor guru | Aturan, rekening, catatan bayar tersimpan | `admin_honor_http`, `guru_honor_http` |
| `notifikasi_guru_aktif` | Lonceng guru, pesan WhatsApp untuk guru, ringkasan serah terima | — | `guru_notifikasi_baca`, `wa_antrean_admin_http`, `admin_serah_terima_http` |
| `xp_level_aktif` | Tampilan XP, Level, target harian; bonus target selama mati tidak diberikan | XP dari jawaban benar terhitung lagi saat dinyalakan | `xp_level`, `xp_bonus` |
| `lomba_fokus_aktif` | Mulai Latihan Fokus | Sesi yang sedang berjalan dan hasil lama | `contest_http` |
| `lomba_belajar_aktif` | Tombol Belajar jenis soal dan rute `/murid/lomba/belajar...` (404) | Tanda Sudah tetap tersimpan | `contest_belajar_http` |
| `ortu_bantu_ai_aktif` | Tombol salin pertanyaan (halaman orang tua dan hasil anak) | Contoh soal, hasil, dan pembahasan | `orang_tua_bantu_ai`, `bantu_ai_sakelar` |
| `akun_orang_tua_aktif` | Pendaftaran akun orang tua (nomor WhatsApp); `/daftar` kembali membuat akun anak | Orang tua yang sudah punya akun tetap masuk, memakai PIN dan mode anak | `akun_ortu_gate`, `registration_http` |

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
| `TKA_BINDO` | Tryout TKA Bahasa Indonesia di `/tka/bahasa/*` beserta pintunya di `/tka` dan `/tka/bahan`; buka hanya sesudah guru memeriksa soal dan Pemilik setuju | tidak diisi (tertutup) |
| `SENSOR_KOLEKSI_SIAP` | Tawaran izin analitik tambahan (sensor) di halaman Akun; bukan izin keluarga | **tidak diisi (mati)**; host lama `1` (dibaca 25 Nov), tidak terbawa saat pindah VPS 14 Des |

## Cara mengecek nilai produksi

Paling aman lewat halaman admin `/admin/sakelar` (sakelar yang belum pernah disimpan di sana diberi keterangan "masih
memakai setelan awal dari server" di tombol "i") dan `/admin/kelas/pengaturan-les`. Pembacaan lewat SSH hanya read-only (`mode=ro` + `query_only`), tanpa menampilkan
actor id, sesuai [CLAUDE.md](../CLAUDE.md) §7.
