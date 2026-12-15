# Penempatan fitur admin baru

Panduan untuk developer yang menambah fitur di admin. Kerangka menu admin baru (Hari ini, Pembayaran,
Kelas & jadwal, Orang, Konten, Sistem, Lainnya) sudah tetap; fitur baru **mendaftar ke tempat yang ada**,
bukan membuat halaman dan menu sendiri. Rujukan rencana: tabel cakupan layar lama dan pohon keputusan di
plan mockup admin baru (2 Des 2026), §3, §6, §9a, §10.

## Tujuh titik sambung

| Titik | Bentuk di UI | Dasar kode | Fitur baru menambah… |
| --- | --- | --- | --- |
| **T1 Antrean** | Satu baris di Hari ini (prioritas, umur, satu tombol aksi) | `admin_antrean.py` + `admin_antrean_bayar/guru/jurnal/private/tunggu.py` | satu **jenis item antrean**, bukan lencana atau halaman antrean sendiri |
| **T2 Produk & pembayaran** | Satu nilai filter "Jenis" di Kotak masuk + satu baris di tabel Harga | `paket_belajar_katalog.py`, `harga.py`, harga Latihan Harian | satu **jenis produk**: harga, alur verifikasi, detail tagihan memakai pola Detail tagihan |
| **T3 Entitas + tab** | Detail Anak / Guru / Kelompok / Tagihan dengan tab atau kartu bagian | `admin_anak_pages.py`, `admin_guru_rumah_pages.py`, detail kelompok, detail tagihan | satu **tab/kartu** di entitas yang tepat, bukan halaman lepas |
| **T4 Sakelar** | Satu baris di Sakelar fitur, dikelompokkan per area | `sakelar_registry.py` + `feature_switch.py` (atau `sakelar_les_teks.py` + `pengaturan_les.py`) | satu **baris sakelar** + areanya, dengan nama, "Saat hidup", dan "Saat mati" tanpa istilah teknis |
| **T5 Aturan** | Satu isian angka/teks di Aturan les, dikelompokkan per area | `pengaturan_les.py` (`DEFINISI`, area di `pengaturan_les_admin_http.ATURAN_AREA`) | satu **isian aturan** (jenis, bawaan, batas) |
| **T6 Konten** | Sumbu **Kurikulum × Kelas × Bab** | `kurikulum_katalog.py`, `kurikulum_kelas.py`, `kurikulum_override.py` | satu **nilai sumbu** (kurikulum baru, kelas baru), bukan halaman kurikulum baru |
| **T7 Pesan** | Satu momen di Templat pesan + baris di antrean kirim, dengan kolom **kanal** | `wa_antrean.py`, `wa_antrean_aturan.py`, `wa_templat.py` | satu **momen** (dan kelak satu **kanal**, misalnya email) |

## Grup Laporan

Grup Laporan disiapkan di menu (dilipat di Lainnya) tetapi masih kosong. Fitur yang butuh rekap menambah
**satu kartu laporan** di halaman `/admin/laporan`, bukan dasbor sendiri. Grup ini menjadi grup penuh begitu
isinya ada. Kartu laporan membaca kueri baca-saja; tidak menulis dan tidak menambah tabel.

## Hak akses per grup (rencana)

Saat ini semua admin melihat semua grup. Arah ke depan: setiap grup (Pembayaran, Kelas & jadwal, Orang,
Konten, Sistem, Laporan, ditambah Hari ini yang selalu tampil) punya label kemampuan, dan akun admin staf
hanya diberi grup yang relevan. Kerangkanya sudah menyiapkan keadaan "grup disembunyikan" di `GRUP_SECTION`.
**Belum dibangun** dan bukan bagian pekerjaan tampilan: perubahan peran adalah jalur Kritis (auth/sesi),
butuh plan sendiri, tes negatif, dan tinjauan keamanan sebelum rilis. Jangan menambah pemeriksaan peran
ad-hoc di renderer halaman.

## Pohon keputusan menambah fitur

Dipakai di setiap plan fitur admin, sebelum menulis brief implementer:

1. Butuh tindakan manusia? → **T1**: tambah jenis item antrean.
2. Ada uang? → **T2**: tambah jenis produk + detail tagihan pola Detail tagihan.
3. Milik satu anak/guru/kelompok/tagihan? → **T3**: tambah tab/kartu di entitas itu.
4. Bisa dinyalakan/dimatikan? → **T4**. Ada angka yang bisa disetel? → **T5**.
5. Soal/materi? → **T6**. Mengirim pesan? → **T7**. Butuh rekap? → kartu Laporan.
6. Kalau tidak muat di T1–T7: halaman baru **di dalam grup yang ada** (maksimal 6 butir per grup).
   Grup baru hanya lewat keputusan Pemilik.

Setiap fitur baru juga menambah barisnya di tabel cakupan layar (plan mockup §6), supaya tidak ada layar
lama yang hilang tanpa tempat dan tidak ada butir menu yang tumbuh tanpa catatan.

## Checklist singkat

- Id `SECTION` lama tidak dihapus/diganti; id baru hanya untuk halaman baru. Pengelompokan lewat
  `GRUP_SECTION`, `MENU_INDUK`, dan label.
- Semua URL admin lama tetap menjawab (halaman baru atau 303 ke tempat barunya); tes
  `__tests__/test_admin_url_lama.py` menjaga daftar itu.
- Handler POST, CSRF, sandi per aksi, `confirm()` destruktif, dan palang kepemilikan tidak dilonggarkan.
  Form yang dipindah membawa nilai awal yang sama dan tetap mengirim ke rute lamanya.
- Pakai pola bersama `admin_pola.py` (zona bahaya, kosong + langkah, chip, tanggal WIB, ID pendek) dan
  warna hanya lewat `design_tokens.T.*`. Tabel beraksi memakai `admin-tabel-kartu` supaya di 390 px tidak
  ada aksi atau bukti yang harus digeser.
- Istilah UI: Anak, Guru, Orang tua, Paket Belajar; tanggal manusiawi; kontak orang tua disamarkan di luar form.
