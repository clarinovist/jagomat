# Rilis integrasi — status, kontrak dan riwayat

### Prasyarat transfer Peta tanpa Midtrans (belum dirilis)

Periksa dahulu dengan koneksi baca-saja ke DB admin bahwa `schema_pesanan.validasi` dan `schema_transfer.validasi` keduanya benar serta rekening publik tersedia. Kedua ledger dipasang ulang 16 Des 2026 10:28 WIB (lihat operasi pulihkan skema di bawah); yang tersisa untuk transfer Peta adalah env `OSN_TRANSFER_PRODUKSI` (belum ada di container) dan rekening publik. Jika belum ada, perlukan izin operasi data, backup terverifikasi, gladi di salinan, hold dan migrasi eksplisit dengan `pesanan_transfer_migrasi.py --database <salinan-atau-target-terverifikasi> --termasuk-pesanan`. Ulangi validasi dan cek FK serta idempotensi sebelum membuka akses. Jangan membuka bila skema parsial. Pulihkan bundle saat hold jika migrasi gagal.

Aktifkan `OSN_TRANSFER_PRODUKSI=1` hanya di konfigurasi server produksi saat rilis berizin. Pastikan kedua sakelar aktif dan rekening terbaca tanpa mencetak nilainya. Periksa gerbang transfer dan status QRIS secara terpisah tanpa transaksi nyata. Untuk membatalkan izin mandiri, cabut variabel dan buat ulang container lewat prosedur rilis. Pertahankan ledger.

Mulai dari snapshot terbaru di bawah. Bagian bertanggal berikutnya adalah histori;
SHA/pin/status lama bukan target deploy saat ini. Pin/mode otoritatif source ada di
`scripts/release-metadata.json` dan workflow; status pekerjaan di [status proyek](status-proyek.md).
Kontrak [mode](#kontrak-mode-dan-bootstrap) dan [operasi](#deploy-rutin-vs-migrasi)
tetap berlaku. Rilis rutin (bawaan, tanpa Caddy) ada di [rilis rutin](#rilis-rutin-satu-perintah--jalur-bawaan-sejak-14-desember-2026); bagian halaman galat Caddy hanya berlaku untuk host lama/kit migrasi. Izin operasi mengikuti workspace/CLAUDE, bukan larangan push/SSH lama.

Deployer di host: `/usr/local/bin/osn-deploy` **identik byte-per-byte dengan `scripts/deploy.py`** (sejak 14 Des 2026 sha256 `e82e98cf…`, menambah log-opt + health-start-interval; versi sebelumnya `87854d90…` per commit 21098113..09e7c242
(sha256 `87854d90e0593fce…`, dipasang 5 Des 2026 di rilis refund2; cadangan deployer `9e41e9b8…` di `/opt/osn/osn-deploy.bak-20261205T174450`,
cadangan lebih lama `/opt/osn/osn-deploy.bak-20261203T074254`), jadi sumbernya terlacak di Git. Hanya satu fungsi `docker run`
(`Docker.jalankan`) yang dipakai jalur utama dan rollback, jadi `ENV_TETAP` (tanpa `RISET_BERKAS_DB`, dengan `PENDAMPING_AKTIF=0`),
mount, dan pengaman sama di kedua jalur. Jalur `/opt/osn/osn-deploy` pada catatan lama sudah tidak ada. Perubahan deployer tetap
perlu persetujuan, dan pasang ulang hanya dengan salinan yang sama dengan commit. Rollback Opsi A ke image sebelum 09e7c242 memakai
deployer cadangan `9e41e9b8…` (image lama mengimpor `research_store` di probe-nya).

## Pulihkan skema admin-control.db setelah reset — 16 Desember 2026 10:28 WIB

**Sifat:** operasi data, bukan rilis. Image tetap 377dd9ba. Izin Pemilik 16 Des ("langsung di server produksi"); gladi di
salinan **dilewati atas keputusan Pemilik**; tanpa hold (kit hold masih Caddy, nginx dipakai tenant lain, trafik hampir nol).
**Sebab:** reset 15 Des hanya menjalankan `database.siapkan` + `admin_store.siapkan`, jadi semua validator skema migrator
False dan tujuh layar fail-closed (`/murid/paket`, penempatan, Kelompok Mini, Jadwal Private, Ketersediaan guru
[`StoreBelumSiap`], Profil guru, pesanan Peta). **Langkah:** backup online `20261216-102729` (status ok, `admin-control.db`
integrity ok, sha256 `d09dd9db…`), lalu `docker exec osn-mesin python /app/<x>.py --database /data/admin-control.db` berurutan:
`pesanan_transfer_migrasi --termasuk-pesanan` → purna → kelas → jadwal → tagihan → harga → refund → refund_nominal →
pengembalian_kelas → `profil_guru_settings`; semua exit 0. **Verifikasi:** 11 validator True, integrity ok, foreign_key_check
0, tabel 36 → 68, jalankan ulang 10 migrator exit 0 (idempoten), pemilik berkas tetap 10001, container healthy, smoke `/` 200,
`/akun` 401, `/murid/` 303. **Lanjutan 10:35 WIB (izin Pemilik):** backup `20261216-103450`, lalu `policy_schema.migrasikan` (memasang `sensor_*` +
`policy_receipt`) di `admin-control.db` dan `database.migrasikan_operasi_foto` di `latihan.db`; validator True, integrity ok,
FK 0, jalankan ulang idempoten. Fiturnya tetap mati (`SENSOR_KOLEKSI_SIAP` tidak diset; Pendamping dicabut). **Sengaja tidak
dipasang:** `paket_*` (paket8 opt-in langganan guru lama) dan `kuota_pendamping_*` (Pendamping dicabut tahap C); tabel tambahan
`latihan.db` dan berkas `guru-*.db` dibuat lazy. `OSN_TRANSFER_PRODUKSI=1` ditambahkan ke `/opt/osn/visual.conf` (cadangan
`visual.conf.bak-20261216`, root 0600); baru berlaku saat container dibuat ulang oleh rilis SHA baru (deployer tidak swap bila
kandidat = image aktif). Sakelar `PESANAN_TRANSFER_AKTIF`, funnel, dan rekening publik sudah terpenuhi. **Belum:** layar
admin belum dilihat ulang oleh Pemilik; env aktif sejak rilis 05afaf11 (10:41 WIB). **Recovery:** hentikan container → salin `admin-control.db` dari bundle
(10001:10001, 0600) → hapus -wal/-shm basi → jalankan → cek health.

## Reset data menyeluruh "mulai dari nol" — 15 Desember 2026 malam

**Sifat:** operasi data, bukan rilis kode. Image tetap **6e29c2b6** (`sha256:71066205…907d`), deployer
tidak dipakai, tidak ada push kode yang memicu build. Izin: keputusan Pemilik 15 Des 2026 ("bersihkan
semua akun beserta history-nya, kita mulai lagi semua dari awal"), dipilih setelah angka isi produksi
(82 anak, 389 sesi soal, 34 tagihan transfer, 120 pertemuan, 42 pesanan kelas, 4 paket, 1 invoice)
ditunjukkan lebih dulu.

**Urutan yang dijalankan:** arsip privat `/opt/osn/arsip-reset-20261215/` (`data-20261215.tar.gz`
sha256 `8c29749f…2221`, `receipts-20261215.tar.gz` sha256 `bdfd6c85…b5eb`; mode 700/600, 42 dan 449
entri tar) → container dihentikan → `/opt/osn/data` dipindah ke arsip sebagai `data-lama` → direktori
data baru `10001:10001` mode 700 → seed di kontainer tanpa jaringan → container dinyalakan lagi
(healthy 27 detik). Data lama tidak dihapus dari host, hanya keluar dari jalur aplikasi.

**Isi seed** (skrip tersimpan di arsip `skrip/seed.py`, log `skrip/seed-live.log`): skema belajar
(`database.siapkan`) + migrasi opt-in receipt registrasi profil (`migrasikan_profil_registrasi`,
syarat `/daftar` mode anak), skema panel (`admin_store.siapkan`); 9 sakelar aktif disemai dengan nilai
produksi sebelumnya (termasuk `DAFTAR_AKUN_ANAK`, `DAFTAR_GURU`, `LATIHAN_HARIAN`, `PAKET_BELAJAR`,
`OSN_LOMBA`, `OSN_LOMBA_SASMO`, `FUNNEL_AKTIF`, `PESANAN_TRANSFER_AKTIF`, `OSN_BANK_KALIMAT`);
`pengaturan_les` diisi nilai TERBARU per kunci (11 kunci, riwayat tidak dibawa); konfigurasi
`rekening_konfigurasi` dan `dukungan_konfigurasi` disalin dari arsip. `langganan_aturan`,
`pembayaran_konfigurasi`, dan `konfigurasi_pendaftaran` sengaja memakai bawaan instalasi karena
sudah dibandingkan identik dengan produksi (hanya kolom metadata yang beda). Akun: `jagomat`
(admin panel) dan `koordinator` (guru pemilik lembaga antrean); lembaga `jagomat` **id 1** + 1 baris
`lembaga_jurnal`. Sandi awal acak, hanya diserahkan ke Pemilik lewat berkas privat di mesinnya
(tidak dicatat di dokumen ini) dan wajib diganti di panel.

**Gladi sebelum cutover:** salinan data baru di kontainer tanpa jaringan. `GET /daftar` 200 dengan
form mode anak, `POST` satu anak sintetis menghasilkan 1 baris `siswa` dengan `pemilik=koordinator`
di lembaga 1, akun murid 1; login admin → `/admin`, `/admin/lembaga?baru=1`, `/admin/sakelar` 200.
Salinan dibuang setelah lulus. Dua percobaan gladi gagal lebih dulu dan diperbaiki sebelum produksi:
`pembayaran_konfigurasi` menolak `DELETE` (trigger) dan `rekening_konfigurasi` belum berbaris setelah
migrasi.

**Keadaan akhir (terverifikasi):** akun 2 (`jagomat` admin, `koordinator` guru); siswa 0, sesi 0,
jawaban 0, snapshot 0; lembaga 1 (jurnal 1); tabel uang/jadwal lama tidak ada (`transfer_tagihan` belum ada). **Koreksi 16 Des:** tabel ini
**tidak** dibuat lazy; skema `pesanan_*`, `transfer_*`, `kelas_*`, `jadwal_*`, dst. hanya dipasang migrator operator, jadi
seed reset berikutnya wajib menjalankan rantai migrator di bawah. Publik: `/` 200, `/akun` 401, `/murid/` 303 → `/masuk`, `/masuk` 200,
`/daftar` 200 (form anak), `/daftar?peran=guru` 200; login admin ke `/admin/lembaga` dan
`/admin/sakelar` 200. Gerbang pendaftaran anak kembali `ANAK` tanpa rilis, karena lembaga antrean
kembali **id 1** (env `OSN_LEMBAGA_ANTREAN=1` tidak diubah).

**Konsekuensi dan sisa:** seluruh tagihan, transfer, jadwal, pesanan kelas, bukti belajar, dan audit
lama tidak lagi ada di aplikasi (tetap ada di arsip host + 17 cadangan harian `backup-harian` 172 MB
dan salinan offsite yang **tidak** dihapus). Uji pendaftaran sungguhan di produksi belum dilakukan
(bukti = gladi salinan), dan panel admin dengan akun baru belum dijelajah penuh. Sandi admin bawaan
reset wajib diganti Pemilik.

## Rilis migrasi: Lomba berbayar, 16 sakelar pensiun, perbaikan Panel Guru — LIVE 15 Desember 2026 sore (f2458919)

**Deploy:** `deploy-v2` memasang **f2458919** (`f24589190e51742b913105801ff80af137f59ff3`, digest `sha256:a6ad23a3…6b9d`) menggantikan **eca68276**. Recovery **BARU c38618ff** (branch `recovery-lomba-berbayar-20261215` = eca68276 + lapisan data Paket Lomba byte-identik main + pengenal susunan cek kelas 6 baru; digest `sha256:8b03a275…1320`). **Kontrak berubah `5bff514b…` → `d634fe2d…`**: tujuh tabel `lombapaket_*` dan `lomba_akses_manual`, semuanya aditif. CI dispatch `49493612627` hijau (pasangan terverifikasi, mode migrasi). Deployer host tidak diubah (`e82e98cf…`).

**Isi:** Lomba berbayar (paket per event, bukti bayar, akses gratis beralasan, penutupan penugasan gratis lama); enam belas sakelar dipensiunkan; halaman Topik Cek mengikuti susunan 20 soal; perbaikan layar Periksa dan Laporan sesi di Panel Guru; pop-up sandi sekali tampil; kalender jadwal guru; variasi kalimat, soal pembuka lebih ringan, dan susunan kelas 6 baru di cek kemampuan. Gambar soal cek kelas 1–2 ikut di kode tetapi belum tampil: `matematika-awal` belum ada di `OSN_VISUAL_KELUARGA`, dan recovery c38618ff tidak mengenal gambar itu.

**Cara:** kit ramping pertama untuk host nginx, `docs/plan/deploy-rilis-lomba-20261215/kit.py` (lokal), langkah `siap` → `gladi` → `pasang` → `periksa` → `tutup`. nginx tidak disentuh: container dihentikan dan nginx menyajikan `502.html`. Empat cron penulis dijeda dengan akhiran `.tahan`. Backup akhir `20261215-152131` diambil setelah container berhenti. Situs berhenti 74 detik.

**Verifikasi:** gladi pada salinan backup tanpa jaringan (kandidat, recovery, kandidat lagi, lalu image lama) sehat dalam 21–28 detik dan data lama identik. Setelah rilis: integritas dan foreign key bersih, tabel lama utuh, `lomba_penugasan` aktif 4 → 0 (log `lomba gratis lama ditutup: 4 penugasan`), smoke publik lulus. Jelajah GET dengan akun login pada salinan: admin 165 jenis halaman, guru 139 (8 akun), murid 19 (15 akun). Satu 500 ditemukan: `/admin?section=langganan&id=…` (Langganan lama) untuk akun yang punya baris `paket_akun`, karena `FiturNonaktif` dari `admin_subscription.detail` tidak ditangkap `admin_launch_http.get`. Kode pemicu dan penangkap galatnya sama persis dengan eca68276, jadi bukan akibat rilis ini (versi lama sendiri hanya dijelajah sebagai murid). Belum diperbaiki.

**Belum diuji:** berkas tes yang disesuaikan di 532153de dan 3a19b8c9 tidak dijalankan ulang dan full suite tidak dijalankan (permintaan Pemilik 15 Des: berhenti uji lokal). Anchor `JUMLAH_RECOVERY` untuk c38618ff di `test_pytest_shard.py` belum diukur, jadi tes lokal itu merah sampai diukur. Layar Periksa belum dilihat dengan tugas sungguhan: data produksi belum punya tugas guru. Bukti mutation untuk guard Lomba berbayar (order harus lunas, jalur guru tertutup) belum dibuat. Alur beli Paket Lomba (tagihan, bukti, setujui, Mode Lomba menyala, uang kembali) belum dicoba di live, karena saat rilis belum ada paket di katalog. Kode pembayarannya dibaca ulang sesudah rilis tanpa menemukan celah; itu self-review, bukan tinjauan independen.

**Kembali versi:** `kit.py mundur` (recovery) atau `kit.py darurat` (image eca68276). Keduanya tidak menyalakan lagi penugasan lomba gratis; itu lewat akses gratis admin.

## Rilis terkendali: perbaikan nama login, soal TKA, Tryout Bahasa Indonesia — LIVE 2 Januari 2027 20.05 WIB (fd027dc7)

**Deploy:** `deploy-v2` memasang **fd027dc7** (`fd027dc73ef427a71239bfb113ddd4444428a530`, digest `sha256:0c721741…42cc`) menggantikan
**2d617190**. Recovery **cc7893a3** (cabang `recovery-auth-nama-20270102` = c18430fe + perbaikan login; digest `sha256:ba28af77…20dd`).
**Kontrak `1b0ef828…` → `0895dd2c…`** hanya karena `auth.py` berubah; skema dan data tetap, tanpa tabel baru. CI push 53299892018 dan
dispatch 53299973759 hijau. Izin push, deploy, perubahan policy, dan penutupan situs dari Pemilik 2 Jan.

**Isi:** nama login mirip Unicode tidak lagi merusak berkas akun (565faddb); keterangan pilihan salah paket 3; paket 1 nomor 28 memakai
"ember kecil" (jawaban Tryout 1 versi lama di HP tidak terpakai); Tryout TKA Bahasa Indonesia dibuka (`TKA_BINDO=0` menutupnya). Soal Bahasa
Indonesia diperiksa agen AI, bukan guru.

**Cara:** `docs/plan/deploy-rilis-login-20270102/kit.py` (lokal): `siap` → `gladi` → `pasang` → `periksa` → `tutup`, dijalankan lewat `systemd-run`
supaya SSH yang putus tidak menghentikan langkah. Situs berhenti 42 detik, backup akhir `20270102-200419`. `periksa`: data lama tidak berubah,
log tanpa traceback, empat cron kembali. Policy rutin di server sudah memakai kontrak baru dan recovery cc7893a3, jadi rilis rutin jalan lagi.

**Kembali versi:** `kit.py mundur` ke cc7893a3; recovery ini tidak punya halaman TKA sama sekali.

**Belum diuji di live:** masuk dengan akun sungguhan, paket 2 dan 3 sesudah daftar, HP sungguhan, full suite.

## Rilis migrasi: akun orang tua — LIVE 24 Desember 2026 12.53 WIB (c18430fe)

**Deploy:** `deploy-v2` memasang **c18430fe** (`c18430fe9bbb6e74779f8ae4e5178b828dd20d53`, digest `sha256:b3507fd5…7624`) menggantikan
**d3fbc82f**. Recovery saat pemasangan **ea13bc8f** (cabang `recovery-akun-ortu-20261224` = a5052a0c + lapisan data byte-identik main;
digest `sha256:5ea92cb4…d3c1`). **Kontrak `d634fe2d…` → `1b0ef828…`**: tabel `ortu_login`, `ortu_pin`, `wali_anak`, `ortu_jejak`, semuanya
aditif. CI dispatch `51517587765` hijau (mode migrasi, pasangan terverifikasi). Deployer host tidak diubah.

**Cara:** kit nginx 15 Des yang disesuaikan, `docs/plan/deploy-rilis-akun-ortu-20261224/kit.py` (lokal): `siap` → `gladi` → `pasang` →
`periksa` → `tutup`. Situs berhenti 94 detik, backup akhir `20261224-125157`. Gladi empat versi pada salinan dan `periksa` di live:
data lama tidak berubah, tanpa galat selain sambungan yang ditutup pemeriksa kesehatan (ada juga di versi lama).

**Sakelar `akun_orang_tua_aktif` dinyalakan 12.59 WIB (izin Pemilik):** lewat `pengaturan_les.simpan`, backup `20261224-125917` lebih dulu.
Sebelumnya dicoba pada salinan terisolasi dengan keluarga sintetis (`gladi_sakelar.py`): daftar, PIN, mode anak, PIN salah, kembali, anak
keluarga lain 404, masuk dengan nomor WhatsApp, restart. Policy rutin dan pin repo pindah ke recovery **c18430fe**.

**Kembali versi:** jangan ke d3fbc82f atau yang lebih lama begitu ada akun orang tua, karena semua login akan mati (`kit.py darurat` tidak lagi sah).
Mematikan sakelar hanya menutup pendaftaran baru.

**Belum diuji:** pendaftaran sungguhan di live, HP sungguhan, full suite.

## Rilis rutin satu perintah — jalur bawaan sejak 14 Desember 2026

**Live 2 Jan 2027 08:43 WIB: 2d617190** (`2d6171908ae391a5971d00453bd730b146c41292`, digest `sha256:239d5222…a7e3`): rilis rutin menggantikan 5a66ca3a. Isi: perkiraan nilai berupa
rentang, urutan topik, dan langkah yang keliru di hasil Tryout TKA Matematika; perbaikan soal (`docs/tka-perubahan-soal.md`, jawaban versi lama di HP
tidak terpakai lagi); GET kunci wajib membawa sidik soal. Kontrak skema tetap. Izin push dan deploy Pemilik 2 Jan. CI push 53230623706 dan dispatch
53230704505 hijau, recovery `sha256:3a364e75…a4e7`, backup online `20270102-084230`, `--terapkan` exit 0; container healthy, restart 0. Tes lokal terarah
lolos; `/tka` dan tryout 1 dikerjakan sampai hasil di live (ukuran HP dan laptop). Tryout Bahasa Indonesia tertutup: `TKA_BINDO` tidak dipasang dan
modul soalnya hanya ada di branch lokal `tka-bindo-soal`. Sekitar 08:45 sampai setidaknya 09:09 WIB SSH dari Mac macet
sesudah login; pulih tanpa restart saat dicek 14:10. Jurnal server menunjukkan sesi tetap terbuka normal dan tidak ada peringatan sistem, jadi dugaan
terkuat jalur jaringan, bukan rilis (penyebab pasti belum diketahui). Situs publik normal; 14:10 container healthy, restart 0, galat log 0. Belum diuji di live: alur dengan akun (tryout 2 dan 3, bahan) dan HP sungguhan.

**Live 1 Jan 2027 05:31 WIB: 5a66ca3a** (`5a66ca3a45647a5281480610d5190d0f2780260d`, digest `sha256:71bb4323…45a7`): rilis rutin menggantikan aab4b65a. Isi: pintu TKA dari
beranda (menu dan pita) dan tampilan desktop untuk `/tka`, tryout, dan bahan TKA. Kontrak skema tetap. Izin push dan deploy Pemilik 1 Jan. CI push
53048428603 dan dispatch 53048426953 hijau, recovery `sha256:3dac6e03…9dfe`, backup online `20270101-053038`, `--terapkan` exit 0; container healthy,
restart 0. Tes lokal terarah lolos; beranda, `/tka`, dan tryout 1 dilihat di live. Belum diuji di live: halaman bahan sesudah masuk dan HP sungguhan.

**Live 31 Des 2026 21:06 WIB: aab4b65a** (`aab4b65a40cd0c98cbf515430a3004dd9c9e4988`, digest `sha256:6420282f…b00c`): rilis rutin menggantikan f28ea59c. Isi: halaman bahan TKA
baru (jalur tryout, hasil dari HP, ringkasan bergambar) dan tawaran Mini Class untuk orang tua. Kontrak skema tetap. Izin push dan deploy
Pemilik 31 Des. CI push 52977932476 dan dispatch 52977943722 hijau, recovery `sha256:0b5ce808…a868`, backup online `20261231-210535`,
`--terapkan` exit 0; container healthy. Tes lokal terarah lolos (2.440, ditambah 11 tes mutasi beranda guru sesudah commit). Belum diuji di
live: halaman bahan sesudah masuk, tombol WhatsApp-nya, dan HP sungguhan.

**Live 31 Des 2026 20:39 WIB: f28ea59c** (`f28ea59cca1c482c6c46124fe39ad514b0fd0db2`, digest `sha256:0cd9c3ba…cf14`): rilis rutin menggantikan
dc2f2643. Isi: tampilan baru TKA (halaman depan untuk orang tua, kuis 5 soal, tryout dicicil 3 bagian, 90 pembahasan langkah pendek), email
"akun sudah jadi", lupa sandi akun orang tua lewat email, dan `/admin/email`. Kontrak skema tetap. Izin push dan deploy Pemilik 31 Des. CI push
52973990133 dan dispatch 52973997368 hijau, recovery `sha256:810c8be7…6dfe`, backup online `20261231-203833`, `--terapkan` exit 0; container healthy,
restart 0. Tes lokal terarah 2.782 lolos, 1 gagal yang juga gagal di dc2f2643 (`test_orang_tua_ditolak_di_permukaan_guru_admin_dan_murid` masih
mengharapkan `/masuk`, aplikasi mengalihkan orang tua ke `/orang-tua`). Belum diuji: HP sungguhan dan pengiriman email lupa sandi di live.

**Live 31 Des 2026 18:49 WIB: dc2f2643** (`dc2f2643b8a8a6acc67edd7308599d6c1f12c77e`, digest `sha256:6193a4f5…60c5`): rilis rutin menggantikan
1e9e0dbf. Isi: tanggal pengumuman hasil TKA menjadi 10 Mei 2027 di /tka dan PDF panduan orang tua. Izin push dan deploy Pemilik 31 Des.
CI push 52958807451 dan dispatch 52958815836 hijau, recovery `sha256:5bd570c1…051a`, backup online `20261231-184925`, `--terapkan` exit 0.

**Live 31 Des 2026 18:45 WIB: 1e9e0dbf** (`1e9e0dbfd637db456ddd7dfc26693b95d367db68`, digest `sha256:54644635…6def`): rilis rutin menggantikan
4df9773d. Isi: daftar dari tryout TKA diantar sampai bahan TKA (`untuk=tka`, kuki fungsional `jagomat_tka`), kartu "Tryout TKA" di beranda anak
kelas 6, keterangan ragu-ragu, label "Belum lengkap", dan `manifest-src` di CSP privat. Kontrak skema dan sakelar tetap. Izin push dan deploy
Pemilik 31 Des. CI push 52958106330 dan dispatch 52958104820 hijau, recovery `sha256:535b4278…134d`, backup online `20261231-184423`,
`--terapkan` exit 0; container healthy, restart 0. Tes lokal terarah 643 lolos. Belum diuji: pendaftaran sungguhan di live dan HP sungguhan.

**Live 31 Des 2026 17:55 WIB: 4df9773d** (`4df9773d9763ce210fd39f0ae9e589e9fc6ae6a4`, digest `sha256:ca6faa44…5127`): rilis rutin menggantikan
38333004. Isi: kalimat tryout TKA 2 nomor 13 dan tryout 3 nomor 5 diperjelas; angka, pilihan, dan kunci tetap. Izin push dan deploy
Pemilik 31 Des. CI push 52951339000 dan dispatch 52951347091 hijau, recovery `sha256:9e6b6fa6…4aab`, backup online `20261231-175546`, `--terapkan` exit 0.

**Live 31 Des 2026 16:16 WIB: 38333004** (`383330042b9802f10ac883f2c748b2d96cd63769`, digest `sha256:3ef8fe4c…4944`): rilis rutin menggantikan
742d7287. Isi: pembahasan tryout TKA 3 nomor 11 dirinci per pernyataan. Izin push dan deploy Pemilik 31 Des. CI push 52937500572 dan
dispatch 52937509218 hijau, recovery `sha256:d454e988…7e89`, backup online `20261231-161621`, `--terapkan` exit 0.

**Live 31 Des 2026 15:38 WIB: 742d7287** (`742d72871e3a4fd3214ce3c5b9dcbbc090af6e75`, digest `sha256:e7757868…b9b1`): rilis rutin menggantikan
327af86c. Isi: klaim "guru mengerjakan ulang setiap soal" di `/tka` dihapus sampai guru mengerjakan ulang soal yang diubah. Izin push dan
deploy Pemilik 31 Des. CI push 52932427878 dan dispatch 52932438596 hijau, recovery `sha256:5aaa4952…7bc2`, backup online `20261231-153827`,
`--terapkan` exit 0. 75 menit cocok dengan Kepmendikdasmen 56/2026; 30 soal dan tanggal 2027 belum bersumber resmi.

**Live 31 Des 2026 15:25 WIB: 327af86c** (`327af86c4d8d44af053d9d7bf7baf56a2259f120`, digest `sha256:bfe9706c…bcd6`): rilis rutin menggantikan
a16281e1. Isi: **tryout TKA kelas 6 terbuka untuk umum** (90 soal, 21 gambar, 5 PDF; terbuka otomatis karena bahan lengkap), dan tryout dari
akun orang tua masuk lewat mode anak. Kontrak skema dan sakelar tetap. Izin push dan deploy Pemilik 31 Des. CI push 52930242480 dan
dispatch 52930522929 hijau pada SHA yang sama (dispatch 52930250025 gagal karena galat sesaat GHCR saat mengirim image), recovery
`sha256:84339489…0c03`, backup online `20261231-152527`, `rilis_rutin.py --terapkan` exit 0. Cek publik: `/tka` dan tryout 1 200, tryout 2
ke `/daftar`, bahan dan PDF ke `/masuk`, HTML tryout tanpa kunci. Belum diuji: HP sungguhan, alur akun orang tua di live, soal yang diubah
belum dikerjakan ulang oleh guru, tanggal jadwal TKA belum bersumber resmi. Menutup lagi: hapus satu modul `tka_data_<n>.py` atau PDF, lalu rilis.

**Live 31 Des 2026 06:12 WIB: a16281e1** (`a16281e17ee06ffdf3df9e358f9e2f7da1892c83`, digest `sha256:7ec37975…3050`): rilis rutin menggantikan
620bc216. Isi: email orang tua lewat Resend (wajib di `/daftar`, `/orang-tua/email`, konfirmasi dua langkah, tautan berhenti, kabar tagihan,
masa paket, dan jadwal; TANPA sakelar, aktif sejak rilis) beserta kebijakan dan copy barunya, dan kartu Meta Pixel di `/admin/sakelar`
(ad1f4d68; ID kosong = mati, diisi Pemilik). Kontrak skema tetap; `surel-ortu.db` dibuat saat alamat pertama disimpan. Izin push dan deploy
Pemilik 31 Des. CI dispatch 52859174547 hijau, recovery `sha256:b4005de8…d5a7`, backup online `20261231-061209`, `--terapkan` exit 0.
Sebelum deploy: `RESEND_API_KEY` dan `TAUTAN_ORTU_KUNCI` dirotasi (aktif di kontainer ini), backup-tool dan backup_harian dipasang dari
a16281e1 (salinan lama di `/root/alat-backup-sebelum-a16281e1`). Menghentikan kiriman saja: kosongkan `RESEND_API_KEY` lalu buat ulang
kontainer. Belum diuji: alur konfirmasi dengan email sungguhan di produksi, kartu Pixel dari sesi admin sungguhan. Tes lokal 1.930 lolos,
10 gagal bawaan (`test_peran_orang_tua`, `test_route_access_matrix`: pengalihan orang tua ke `/orang-tua`).
Bersamaan: konten.jagomat.id 469773f (tautan Atur Meta Pixel), digest `sha256:531dd1b1…12a3`, mundur ke `sha256:d11d020a…6e18`.

**Live 30 Des 2026 21:43 WIB: 620bc216** (`620bc216b0a1a6414a97741373061b9b45fa9e30`, digest `sha256:a8b3049d…98af`): rilis rutin menggantikan
db005fa9. Isi: Meta Pixel (mati, `META_PIXEL_ID` belum disetel), sumber `?dari=iklan`, Kebijakan Privasi baru, dan tryout TKA yang masih
tertutup (`/tka*` dijawab sama dengan rute tak dikenal). Kontrak skema dan sakelar tetap; CHECK sumber `pantauan.db` diperluas saat tulis
pertama. Izin push dan deploy Pemilik 30 Des. CI push 52772084093 dan dispatch 52772083835 hijau pada SHA yang sama, recovery
`sha256:2634b2ac…cacc4`, backup online `20261230-214308`, `rilis_rutin.py --terapkan` exit 0 (kandidat sehat, smoke publik lulus).
Belum diuji: Pixel dengan Meta sungguhan, TKA di HP sungguhan. Sebelum Pixel dihidupkan: `/orang-tua/selesai-daftar` belum memeriksa
bahwa pendaftarnya memang dari iklan. Sebelum TKA dibuka: `/tka/bahan` memakai sesi orang tua, belum mode anak
(diperbaiki di source 31 Des 2026, belum dirilis).

**Live 30 Des 2026 12:04 WIB: db005fa9** (`db005fa9093f1bd43e44695dc35eec7d0ed810d7`, digest `sha256:4bfa4f28…267f`): rilis rutin menggantikan
6ab9b2f8. Temuan daftar uji Mutia 30 Des: tautan WhatsApp admin (atur jadwal, kartu tagihan, akun orang tua) membawa pesan siap kirim,
dan total waktu di laporan Peta (web dan PDF) ditulis termasuk jeda. Kontrak skema dan sakelar tetap. Izin push dan deploy Pemilik 30 Des.
CI push 52683111039 dan dispatch 52683110974 hijau pada SHA yang sama, recovery `sha256:7834c70c…c0fc`, backup online
`20261230-120316`, `rilis_rutin.py --terapkan` exit 0 (kandidat sehat, smoke publik lulus). Image sebelumnya `sha256:c9c7a6c3…e8e0`.
Belum diuji: tautan WhatsApp dari HP sungguhan. Diketahui: 10 tes pengalihan `/orang-tua` (`test_peran_orang_tua`,
`test_route_access_matrix`) sudah gagal sejak sebelum rilis ini.

**Live 29 Des 2026 19:00 WIB: 6ab9b2f8** (`6ab9b2f86d707ff6c126ada2fc228b84599408f8`, digest `sha256:c9c7a6c3…e8e0`): rilis rutin menggantikan
6bc7db38. Tampilan `/admin/sakelar` saja: kotak cari, tab, kalimat dampak per baris, tombol "i", dan baris terkunci di HP. Kontrak skema
dan sakelar tetap. Izin push dan deploy Pemilik 29 Des. CI push 52515327467 dan dispatch 52515326110 hijau pada SHA yang sama, recovery
`sha256:c779dc43…de8f`, backup online `20261229-185952`, `rilis_rutin.py --terapkan` exit 0 (kandidat sehat, smoke publik lulus). Image
sebelumnya `sha256:e755c379…2452`. Belum diuji: halaman itu dengan akun admin sungguhan di produksi.

**Live 29 Des 2026 14:19 WIB: 6bc7db38** (`6bc7db38436661f2e5e0265d48cdd5c3835678f2`, digest `sha256:e755c379…2452`): rilis rutin menggantikan
13ad92a4. Enam temuan daftar uji Mutia: ganti guru sesudah guru yang sama jadi pengganti satu sesi (C18), kabar foto tugas (C10), tombol
"Selesai diperiksa" (C11), alasan laporan belum bisa diisi (C13), tumpukan di Peta (B12), dan pesan WhatsApp konsultasi (B16). Kontrak skema
dan sakelar tetap. Izin push dan deploy Pemilik 29 Des. CI push 52470635999 dan dispatch 52470635459 hijau pada SHA yang sama, recovery
`sha256:b9a88106…9783`, backup online `20261229-141612`, `rilis_rutin.py --terapkan` exit 0 (kandidat sehat, smoke publik lulus). Image
sebelumnya `sha256:32258743…ac9f`. Belum diuji: keenam perbaikan dengan akun uji di produksi dan HP sungguhan.

**Live 28 Des 2026 20:07 WIB: 13ad92a4** (`13ad92a41cca68b7cd94b04c0bd146d2ddfdd2a8`, digest `sha256:32258743…ac9f`): rilis rutin menggantikan
2f3fe2a6. "Cek Kemampuan" keluar dari topik tugas guru, dan pesan sandi admin salah dibedakan dari form yang tidak sah. Kontrak
skema dan sakelar tetap. Izin deploy Pemilik 28 Des. CI push 52258130854 dan dispatch 52300426117 hijau pada SHA yang sama, recovery
`sha256:78a99088…e962`, backup online `20261228-200530`, `rilis_rutin.py --terapkan` exit 0 (kandidat sehat, smoke publik lulus),
restart 0. Image sebelumnya `sha256:12354192…e2cd`. Belum diuji: form tugas dan pesan sandi dengan akun sungguhan di produksi.

**Live 28 Des 2026 15:23 WIB: 2f3fe2a6** (`2f3fe2a6d4f8f70fa8be48cd701d500764dd1183`, digest `sha256:12354192…e2cd`): rilis rutin menggantikan
9626a47d. Tugas dan "Buat sesi" guru untuk anak pendaftar memakai kelas sekolah bila `siswa.tingkat` kosong, Topik di Buat tugas
disaring menurut level, papan coret iPhone tidak terseleksi, baris kartu Peta tidak bertumpuk, dan kartu konsultasi di laporan Peta.
Kontrak skema dan sakelar tetap. Izin push dan deploy Pemilik 28 Des. CI push 52254974337 dan dispatch 52254979122 hijau pada SHA
yang sama, recovery `sha256:906c8017…e4d3`, backup online `20261228-152144`, `rilis_rutin.py --terapkan` exit 0 (kandidat sehat,
smoke publik lulus), restart 0. Cek baca-saja: 10 siswa ber-tingkat kosong kini terbaca P2 (6) dan P5 (4). Image sebelumnya
`sha256:1b6ea62c…1192`. Belum diuji: papan coret di iPhone dan pembuatan tugas/sesi dengan akun guru di produksi.

**Live 28 Des 2026 14:47 WIB: 9626a47d** (`9626a47d52e073ffd5c322e6e4994e3209e37670`, digest `sha256:1b6ea62c…1192`): rilis
rutin menggantikan 14e6bfb1. Tujuan belajar di form daftar orang tua, sumber tautan `?dari=`, corong keluarga dan hasil Cek per
materi di `/admin/laporan`, ringkasan Cek sebelum sapuan 30 hari, pembahasan 13 jenis soal, dan Kebijakan Privasi per 28 Desember
2026. Data baru di `pantauan.db`; kontrak skema tetap. Izin push dan deploy Pemilik 28 Des. CI push 52249801019 dan dispatch
52249800732 hijau pada SHA yang sama, recovery `sha256:1b831bd9…f33d`, backup online `20261228-144510`,
`rilis_rutin.py --terapkan` exit 0 (kandidat sehat, smoke publik lulus), restart 0. Sebelum deploy, `backup_harian.py`,
`operational_backup.py`, dan `pantauan_bentuk.py` di host diperbarui; dua berkas lama ada di `/opt/osn/cadangan/alat-20261228`.
Image sebelumnya `sha256:77537223…fa28`. Belum diuji: pendaftaran sungguhan dan `/admin/laporan` lewat browser dengan akun admin.

**Live 25 Des 2026 21:28 WIB: 14e6bfb1** (`14e6bfb183f5b96739f2d63d491fd143083621a1`, digest `sha256:77537223…fa28`): rilis
rutin menggantikan 9df50c16. Pencarian Admin > Lomba > Video mengenal nomor dan judul video 201-287, dan sepuluh video lama yang
juga dipakai soal OSN (1, 2, 27, 44, 71, 73, 81, 108, 109, 111) menunjuk ke jenis OSN-nya. Hanya data statis dan tes; tanpa
sakelar atau skema baru. Izin rilis Pemilik 25 Des. CI push 51798943661 dan dispatch 51798942589 hijau pada SHA yang sama,
recovery `sha256:a57e7393…3afd`, backup online `20261225-212539`, `rilis_rutin.py --terapkan` exit 0. Di container live ke-87
nomor menemukan jenis yang tepat, tiga halaman contoh memutar videonya, `healthy`, restart 0. Image sebelumnya
`sha256:9520ad72…cc05`.

**Live 25 Des 2026 07:16 WIB: 9df50c16** (`9df50c16714e21d0d6558f526c63f48f2c128022`, digest `sha256:9520ad72…cc05`):
rilis rutin menggantikan 6e5b3302, tombol "Tonton caranya" bisa memutar video sendiri dari `video.jagomat.id` (ID `jgm.NNN.vVV`,
`media-src` hanya di halaman yang punya video sendiri; YouTube tetap jalan) dan Kebijakan Privasi per 25 Desember 2026. Tanpa sakelar
baru; izin push dan deploy Pemilik 25 Des. CI push 51691864983 dan dispatch 51691863791 hijau pada SHA yang sama, recovery
`sha256:b3925762…1882`, backup online `20261225-071523`, `rilis_rutin.py --terapkan` exit 0 (kandidat sehat, smoke publik lulus).
Dua jam kemudian container `healthy`, digest kandidat persis, restart 0. Image sebelumnya `sha256:3a084849…7741`.

**Link video diisi setelah rilis (izin Pemilik 25 Des, 09:27 WIB):** 77 jenis soal SASMO kelas 2-6 mendapat 41 video sendiri lewat
`lomba_video.simpan` (append-only, oleh "agen-cc izin Pemilik 25 Des 2026"); backup online `20261225-092739` dibuat lebih dulu.
75 link YouTube yang sudah ada tidak berubah (total 152), `quick_check` ok. Dua jenis sengaja tidak mengikuti nomor di
`lomba_video_daftar`: `sasmo_p3_barisan` memakai video 019 dan `sasmo_p5_kriptaritma` memakai 048, karena bentuk soalnya sama dengan
video itu. Mencabut = kosongkan link di Admin > Lomba > Video, tanpa rollback image. Uji: tiga halaman contoh Belajar yang dirender
container live, dibuka di Chrome headless dengan CSP asli, memutar video 013, 041, dan 092 tanpa galat. Belum diuji: Safari iPhone,
klik dengan akun anak sungguhan, dan halaman hasil berdata.

**Video tim yang belum ada di YouTube (izin Pemilik 25 Des, 10:24 WIB):** 23 video (10-12, 30-40, 80-82, 103-107, 111) dikecilkan dari
berkas Nextcloud, diunggah ke `video.jagomat.id`, dan dipasang di 36 jenis soal SASMO yang masih kosong, dengan cara yang sama; backup
online `20261225-102434` lebih dulu, 152 link sebelumnya tidak berubah (total 188), `quick_check` ok. `sasmo_p5_hitung_persegi_panjang`
sengaja memakai 047, bukan 082, karena soalnya menanyakan persegi panjang sedangkan 082 menghitung persegi. Lima halaman
contoh dari container live diputar di Chrome headless tanpa galat.

**Link YouTube dibetulkan (izin Pemilik 25 Des, 10:28 WIB):** video 7, 18, dan 67 tadinya salah tempel (memutar video 6, 17, 68), kini
sesuai spreadsheet tim; `sasmo_p5/p6_persen_cerita` diisi video 109; `sasmo_p5/p6_tampak_kubus` memakai video 70, bukan 104 (hanya
sekitar 20% soalnya tentang kubus tersembunyi). Backup online `20261225-102813` lebih dulu. Ke-47 link spreadsheet cocok dengan aplikasi
dan ke-186 jenis soal SASMO punya video (111 dari `video.jagomat.id`, 75 YouTube).

**Video soal OSN 201-215 (izin Pemilik 25 Des, 13:26 WIB):** 15 video diunggah ke `video.jagomat.id` dan dipasang di 32 jenis soal OSN
(16 keluarga, pilihan ganda dan isian; 201 dipakai `osn_sta_rata_baru` dan `osn_sta_dua_remedial`) dengan cara yang sama; backup online
`20261225-132641` lebih dulu, 190 link sebelumnya tidak berubah (total 222), `quick_check` ok. Pasangan nomor dan jenis:
`motion/soal-osn/daftar-video-osn.md`. Enam belas halaman contoh (satu per keluarga) dari container live memutar videonya di Chrome headless
tanpa galat. Belum diuji: Safari iPhone dan akun anak sungguhan. Nomor dan judul 201+ masuk pencarian Admin > Lomba > Video
sejak rilis 14e6bfb1.

**Video soal OSN 216-220 (izin Pemilik 25 Des, 13:48 WIB):** lima video, 12 jenis soal (6 keluarga; 220 dipakai `osn_kom_jalur_petak` dan
`osn_kom_jalur_larang`), cara yang sama; backup online `20261225-134847` lebih dulu, 222 link sebelumnya tidak berubah (total 234),
`quick_check` ok, enam halaman contoh memutar videonya tanpa galat.

**Video soal OSN 228-231 (izin Pemilik 25 Des untuk 228-287, dipasang bertahap 14:07-14:12 WIB):** empat video, 8 jenis soal
(`osn_geo_kubus_kardus`, `osn_geo_arsir_lingkaran`, `osn_geo_unsur_ruang`, `osn_geo_air_naik`), cara yang sama; backup online
`20261225-140743`, `20261225-141023`, `20261225-141221` lebih dulu, link sebelumnya tidak berubah (total 242), `quick_check` ok,
empat halaman contoh memutar videonya tanpa galat.

**Video soal OSN 221-227 (izin Pemilik 25 Des, dipasang 17:46 WIB):** tujuh video, 14 jenis soal (`osn_kom_kriptaritma`,
`osn_kom_persegi_ajaib`, `osn_kom_jumlah_susunan`, `osn_kom_logika_nilai`, `osn_bil_sisa_dua`, `osn_ari_jumlah_pasang`,
`osn_kom_ekstrem`), cara yang sama; backup online `20261225-174616` lebih dulu, 242 link sebelumnya tidak berubah (total 256),
`quick_check` ok, tujuh halaman contoh memutar videonya tanpa galat. 201-231 kini terpasang semua.

**Video soal OSN 232-243 (izin Pemilik 25 Des, dipasang 18:25 WIB):** dua belas video, 26 jenis soal (`osn_geo_keliling_susun`,
`osn_geo_luas_permukaan`, `osn_geo_tabung`, `osn_geo_hitung_persegi`, `osn_geo_kubus_cat`, `osn_geo_roda`,
`osn_geo_segitiga_dalam`, `osn_geo_sudut_banding` dan `osn_geo_sudut_pelurus` (keduanya 239), `osn_geo_pythagoras`,
`osn_geo_luas_kisi`, `osn_geo_arsir_bangun`, `osn_geo_persegi_panjang`), cara yang sama; backup online `20261225-182511` lebih
dulu, 256 link sebelumnya tidak berubah (total 282), `quick_check` ok. Uji putar 13 halaman: 11 langsung jalan; 236 belum termuat dan
240 menampilkan pesan galat pada percobaan pertama, lalu keduanya jalan di dua uji ulang (sebab pastinya tidak diketahui, berkas utuh).

**Video soal OSN 260-276 (izin Pemilik 25 Des, dipasang 20:23 WIB):** tujuh belas video, 32 jenis soal
(`osn_ari_pecahan_campur`, `osn_ari_berbalik`, `osn_ari_koin`, `osn_ari_urut_bentuk`, `osn_ari_resep`, `osn_ari_skala`,
`osn_ari_hitung_cerdik`, `osn_ari_persen_dasar`, `osn_ari_tebak_bilangan`, `osn_ari_debit_bocor`, `osn_ari_rasio_pindah`,
`osn_ari_kerja_bersama`, `osn_ari_papasan`, `osn_ari_umur`, `osn_ari_waktu_tempuh`, `osn_ari_paket_murah`,
`osn_ari_untung_persen`), cara yang sama; `osn_ari_pecahan_campur` dan `osn_ari_urut_bentuk` hanya punya versi pilihan ganda,
jadi tanpa `_isian` (percobaan pertama berhenti di pemeriksaan awal karena ini, tanpa menulis apa pun). Backup online
`20261225-202213` lebih dulu, 282 link sebelumnya tidak berubah (total 314), `quick_check` ok. Uji putar 17 halaman: 15 langsung
jalan; 267 dan 269 belum termuat pada percobaan pertama, lalu jalan di uji ulang (269 baru pada uji ulang kedua; berkas
publiknya identik dengan aslinya).

**Video soal OSN 244-259 (izin Pemilik 25 Des, dipasang 20:33 WIB):** enam belas video, 30 jenis soal (`osn_bil_bagi_rentang`,
`osn_bil_jumlah_deret`, `osn_bil_jumlah_prima`, `osn_bil_bulat_negatif`, `osn_bil_hitung_angka`, `osn_bil_nol_akhir`,
`osn_bil_prima_paritas`, `osn_bil_fpb_kpk`, `osn_bil_hari_ke`, `osn_bil_akar_luas`, `osn_bil_banyak_faktor`,
`osn_bil_hasil_negatif`, `osn_bil_korek_api`, `osn_bil_barisan_kali`, `osn_bil_suku_ke`, `osn_bil_operasi_baru`), cara yang
sama; `osn_bil_hari_ke` dan `osn_bil_hasil_negatif` hanya pilihan ganda, jadi tanpa `_isian`. Backup online `20261225-203318`
lebih dulu, 314 link sebelumnya tidak berubah (total 344), `quick_check` ok. Uji putar 16 halaman: 8 belum mulai dalam 5 detik
saat koneksi penguji sedang lambat (72-556 KB/detik, video lama ikut lambat, cache Cloudflare HIT); uji ulang kedelapannya jalan
dalam 1-4 detik. 201-276 kini terpasang semua.

**Video soal OSN 277-287 (izin Pemilik 25 Des, dipasang 21:14 WIB):** sebelas video, 23 jenis soal (`osn_kom_pilih_tim`,
`osn_kom_setelan`, `osn_kom_irisan`, `osn_kom_ambil_pasti`, `osn_kom_bilangan_angka`, `osn_kom_bilangan_syarat`,
`osn_kom_duduk_melingkar`, `osn_kom_logika_kelompok`, `osn_kom_pilih_larang`, `osn_kom_berdampingan`, `osn_kom_simbol_tabel`,
`osn_kom_jabat_tangan`; dua jenis bilangan sama-sama memakai 281), cara yang sama; `osn_kom_logika_kelompok` hanya pilihan
ganda. Backup online `20261225-211436` lebih dulu, 344 link sebelumnya tidak berubah (total 367), `quick_check` ok, 12 halaman
contoh memutar videonya dalam 0,5-4 detik. 201-287 kini terpasang semua. Belum punya video: 17 jenis OSN (sembilan keluarga yang
di daftar memakai video SASMO, link-nya belum dipasang) dan 74 jenis soal di luar OSN/SASMO.

**Delapan video lama untuk soal OSN (izin Pemilik 25 Des, 21:19 WIB):** 15 jenis soal memakai video yang sudah ada:
`osn_ari_jumlah_selisih` (1), `osn_ari_kaki_hewan` (2), `osn_bil_huruf_ke` (27, hanya pilihan ganda), `osn_kom_logika_urutan`
(44), `osn_sta_skor_lomba` (71), `osn_kom_dua_dadu` (73), `osn_geo_hitung_segitiga` (81), `osn_bil_teleskop` (111). Backup
online `20261225-211913` lebih dulu, 367 link sebelumnya tidak berubah (total 382), `quick_check` ok. Video 44, 81, dan 111
diputar di halaman contoh tanpa galat; lima video YouTube hanya dicek tombol dan `frame-src`-nya. Dari soal OSN dan SASMO
tinggal `osn_bil_satuan_pangkat` (dan isiannya) yang belum punya video: video 106 menampilkan nama lomba di layar, jadi menunggu
versi bersih.

**Video 106 untuk soal OSN (izin Pemilik 26 Des, 04:39 WIB):** `osn_bil_satuan_pangkat` dan isiannya memakai video 106 apa
adanya; Pemilik menerima tulisan nama lomba di layarnya. Backup online `20261226-043920` lebih dulu, 382 link sebelumnya tidak
berubah (total 384), `quick_check` ok, halaman contoh memutar videonya. Semua jenis soal OSN dan SASMO kini punya video. Di
pencarian Admin, nomor 106 baru menunjuk ke jenis OSN ini setelah rilis berikutnya.

**Live 24 Des 2026 21:29 WIB: 6e5b3302** (`6e5b330297328ed3d5b14b5ca7e216fbaf32ab92`, digest `sha256:3a084849…7741`):
rilis rutin menggantikan 46e41697, sisa audit 24 Des: penulisan jam dan perbandingan yang setara dinilai benar; deposit Peta dipegang
tagihan kelas sejak dibuat; nama guru, cek bentrok, izin, jurnal, dan bintang mengikuti guru sesudah ganti guru; id tak wajar = 404/400;
nama login internal anak tidak tampil; tombol kembali sesudah PIN. CI push 51603982523 dan dispatch 51603999469 hijau, backup
`20261224-212746`, sidik kontrak tetap `1b0ef828…`, container healthy, `quick_check` ok dan FK 0 di tiga DB, smoke publik lulus. Satu
`BrokenPipeError` di log (klien memutus). Belum diuji: alur di browser sungguhan; full suite tidak dijalankan.

**Live 24 Des 2026 19:48 WIB: 46e41697** (`46e41697bbb30ffb0cd306f9ea42c968bf5c8d4e`, digest `sha256:3cab4a7e…0248`):
perbaikan hasil audit 24 Des (9 commit): soal antrean berjawaban tunggal, tombol cek dan Latihan Fokus orang tua, pertemuan lama
sesudah perpanjangan, izin guru lama, tugas ikut guru baru, jawaban bersatuan dan titik ribuan, serta 24 jam unggah ulang bila bukti
ditolak sesudah 72 jam. Kontrak skema tetap `1b0ef828…`, tanpa sakelar baru; izin deploy Pemilik 24 Des. CI dispatch 51587377240
dan push 51581952205 hijau pada SHA yang sama, recovery `sha256:4cb90ad0…a712`, backup online `20261224-194715`,
`rilis_rutin.py --terapkan` exit 0 (kandidat sehat, smoke publik lulus). Sesudahnya container `healthy` dengan digest kandidat
persis, restart 0. Image sebelumnya `sha256:b3507fd5…7624` (c18430fe). Belum diuji: alur unggah ulang di browser sungguhan.

**Live 22 Des 2026 15:53 WIB: d3fbc82f** (`d3fbc82f144ec194a526447935250fc053a1dc45`, digest `sha256:1cae0fa0…a83d`):
rilis rutin ke-22, bingkai pemutar video kembali 9:16 di kartu lebar (admin Lomba > Video, hasil anak, Belajar, halaman orang
tua) dan tautan "Buka di YouTube" terbaca di mode gelap; gaya saja. Tanpa perubahan kontrak skema atau sakelar; izin push dan
deploy Pemilik 22 Des. CI dispatch 51014439182 dan push 51014439724 hijau pada SHA yang sama, recovery `sha256:ab378065…924a`,
backup online `20261222-155137`, `rilis_rutin.py --terapkan` exit 0 (kandidat sehat, smoke publik lulus). Sesudahnya container
`healthy` dengan digest kandidat persis, restart 0, gaya baru ada di image live. Image sebelumnya `sha256:e4834b65…ff5b`.
Belum diuji: pemutaran video YouTube sungguhan di browser dengan akun admin.

**Live 22 Des 2026 10:54 WIB: 84bb6c90** (`84bb6c901030d59e21a26dfb47b6fa6f52b50583`, digest `sha256:e4834b65…ff5b`):
rilis rutin ke-21, kotak cari di Admin > Lomba > Video (nomor, judul, judul YouTube, atau kode jenis; semua bank) dan nomor
serta judul video di tiap baris. Tanpa perubahan kontrak skema, sakelar, atau sisi anak; izin Pemilik 22 Des. CI dispatch
50964182774 dan push 50964183927 hijau pada SHA yang sama, backup online `20261222-105313`, `rilis_rutin.py --terapkan` exit 0
(kandidat sehat, smoke publik lulus). Pencarian "36" dan "becak" di container memberi kelas 3 dan 4. Image sebelumnya
`sha256:f1910cfd…0724`. Belum diuji: klik di browser sungguhan dengan akun admin.
**Kendala:** dry-run pertama gagal `docker pull` (403) karena login `ghcr.io` di `/root/.docker/config.json` tertimpa token
sementara GitHub Actions (21 Des 08:50). Paket Jagomat publik, jadi atas izin Pemilik login itu dicadangkan
(`config.json.bak-20261222`) lalu dihapus dengan `docker logout ghcr.io`; tarik anonim berhasil. Bisa terulang bila proyek lain di
host ini login lagi memakai token sementara.

**Live 18 Des 2026 20:10 WIB: 926484e7** (`926484e7e48c9c82e35ad578cb1720daa682b656`, digest `sha256:f1910cfd…0724`):
rilis rutin ke-20, hierarki layar anak. Layar pilih kelas Latihan Harian untuk anak gratis menaruh kelas saran paling
atas dengan dua kelas tetangga saja, Ulangi soal salah pindah ke antara kelas dan Tantangan; layar Latihan selesai tanpa
"Latihan lagi" saat jatah habis; urutan kartu beranda (Latihan lainnya, Mode Lomba) mengikuti mockup. CI dispatch
50301184398 dan push 50301179660 hijau pada SHA yang sama, backup online `20261218-200837`, kandidat sehat, smoke publik
lulus. Image sebelumnya `sha256:b5617d48…bbbd`. Belum diuji: klik di browser sungguhan dan beranda berdata pascarilis.

**Live 18 Des 2026 18:19 WIB: 15833257** (`158332574e0cf1010e08cc701dbee963e67a2bf3`, digest `sha256:b5617d48…bbbd`):
rilis rutin ke-19, pilihan tampilan Ikut HP / Terang / Gelap di bagian bawah beranda anak (kuki `jagomat_tema`, rute
`POST /murid/tampilan`, tanpa sakelar dan tanpa DB; hanya halaman berjalur `/murid`). Tanpa perubahan kontrak skema; izin
push dan deploy Pemilik 18 Des. CI dispatch 50283681792 (push 50283682591) hijau, recovery `sha256:2dea7257…d335`, backup online
`20261218-181835`. `rilis_rutin.py --terapkan` exit 0 (kandidat sehat, smoke publik lulus). Pemeriksaan read-only sesudahnya:
container `osn-mesin` `healthy` dengan digest kandidat persis, restart 0, `tema_anak.py` ada di image live, tidak ada
proses deployer tersisa, smoke publik manual lulus (`/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`; `POST /murid/tampilan`
tanpa sesi 401). Beranda anak berdata belum dilihat manual pascarilis; HP sungguhan dan Safari/iOS belum diuji.

**Live 17 Des 2026 20:43 WIB: 219ea557** (`219ea5578e41247353c029476e3172c9b3e74cf0`, digest `sha256:af630237…56e3`):
rilis rutin ke-18, kartu Latihan Harian dan Persiapan lomba di halaman orang tua dibuat lebih visual (mockup V1-V3: titik hari,
cincin persen, batang beruas, ubin nilai, titik Sering salah; tampilan saja, tanpa sakelar). Tanpa perubahan kontrak skema; izin
push dan deploy Pemilik 17 Des. CI dispatch 50065941745 (push 50065953589) hijau, recovery `sha256:af67cce5…be0a`, backup online
`20261217-204204`. `rilis_rutin.py --terapkan` exit 0 (kandidat sehat, smoke publik lulus). Pemeriksaan read-only sesudahnya:
container `osn-mesin` `healthy` dengan digest kandidat persis, restart 0, `harian_ortu_visual.py` ada di image live, tidak ada
proses deployer tersisa, smoke publik manual lulus (`/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`). Halaman orang tua berdata
belum dilihat manual pascarilis; Safari/iOS belum diuji.

**Live 17 Des 2026 19:32 WIB: ef282f43** (`ef282f43147d6d97bb27adab11a4e7b63c4f6e5c`, digest `sha256:d081fca2…509c`):
rilis rutin ke-17, mode gelap halaman anak diperluas dari layar soal ke beranda, ringkasan, dan layar gagal Latihan Harian (d8d6ed06),
beranda murid `/murid`, lembar tugas, dan Latihan Lomba sisi anak (5995a079; mengikuti `prefers-color-scheme`, tanpa sakelar),
perbaikan kontras mode terang Latihan Harian (a9d2d879; bingkai pilihan, tombol teal, baris Jagoan Plus), serta dua perubahan
halaman orang tua (0d3dd4d8 kartu sambutan cek tanpa maskot, ef282f43 tombol Mulai Latihan Fokus). Tanpa perubahan kontrak skema;
izin deploy Pemilik 17 Des. CI dispatch 50051247035 (push 50051082644) hijau, recovery `sha256:5f7d2faf…7617`, backup online
`20261217-193118`. `rilis_rutin.py --terapkan` exit 0 (kandidat sehat, smoke publik lulus). Pemeriksaan read-only sesudahnya:
container `osn-mesin` `healthy` dengan digest kandidat persis, restart 0, kelima modul `*gelap.py` ada di image live, tidak ada
proses deployer tersisa, smoke publik manual lulus (`/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`). Tampilan berdata di
produksi belum dicek (perlu akun anak); bukti tampilan dari render sintetis lokal.

**Live 17 Des 2026 15:22 WIB: 4b3a344c** (`4b3a344c955e5c1efca82fea7633d3a7f5f69173`, digest `sha256:6407cbe8…047b`):
rilis rutin ke-16, penjelasan arti chip Jagoan Plus di layar pilih kelas Latihan Harian (702513dd; hanya untuk anak gratis yang
kelasnya dibatasi) dan mode gelap layar soal Latihan Harian serta Ulangi soal salah (4b3a344c; mengikuti `prefers-color-scheme`
perangkat, tanpa sakelar; mode terang tidak berubah). Tanpa perubahan kontrak skema; izin push dan deploy Pemilik 17 Des. CI dispatch
50008571036 (push 50008220586) hijau, recovery `sha256:576e9aaa…70b1`, backup online `20261217-152118`. `rilis_rutin.py --terapkan`
exit 0 (kandidat sehat, smoke publik lulus). Pemeriksaan read-only sesudahnya: container `osn-mesin` `healthy` dengan digest kandidat
persis, restart 0, `harian_gelap.py` ada di image live, tidak ada proses deployer tersisa, smoke publik manual lulus (`/` 200,
`/akun` 401, `/murid/` 303). Layar soal berdata di produksi (mode gelap di HP sungguhan) belum dicek manual pascarilis; bukti
tampilan baru dari render sintetis lokal.

**Live 17 Des 2026 11:11 WIB: a4366719** (`a43667192db4545ef35ba168d6e4a2c54395b6ba`, digest `sha256:76ee33e0…82e7`):
rilis rutin ke-15, tombol "Salin pertanyaan untuk AI" di hasil Latihan Lomba anak (807893fa; sakelar `ortu_bantu_ai_aktif` yang sudah
hidup, jadi langsung tampil) dan video "Tonton caranya" per jenis soal (a4366719; Admin Lomba tab Video, tabel aditif `lomba_video`
dibuat saat simpan pertama, tanpa sakelar; belum ada link yang diisi, jadi belum ada tombol video yang tampil). Tanpa perubahan kontrak
skema; izin push dan deploy Pemilik 17 Des. CI dispatch 49972905143 (push 49972905644) hijau, recovery `sha256:e74af958…958e`, backup
online `20261217-110926`. `rilis_rutin.py --terapkan` melaporkan exit 255 (koneksi SSH putus di tengah deployer, tidak diulang);
pemeriksaan read-only sesudahnya: container `osn-mesin` `healthy` dengan digest kandidat persis, restart 0, berkas baru ada di image
live, tidak ada proses deployer tersisa, smoke publik manual lulus (`/` 200, `/akun` 401, `/murid/` 303). Keluaran akhir deployer
sendiri tidak terbaca. Layar berdata (hasil anak, admin Video) dan pemutaran video sungguhan belum dicek manual pascarilis.

**Live 17 Des 2026 06:51 WIB: 9ac522d5** (`9ac522d56f4851ba9808c21f6eb8c05f36c78646`, digest `sha256:e556b0bb…43f5`):
rilis rutin ke-14, 20 jenis soal OSN dan SASMO kelas 3-6 dari 16 Des (f4b899ce, 00200fcf) ditambah delapan jenis 17 Des (9ac522d5);
bank 458 template, langsung berlaku untuk sesi Latihan/Simulasi baru dan Belajar jenis soal. Tanpa perubahan skema atau sakelar;
izin push dan deploy Pemilik 17 Des. CI dispatch 49934592956 (push 49934593233) hijau, recovery `sha256:a6145344…9951`, backup
online `20261217-064930`, deployer exit 0, smoke publik lulus; container `healthy` dengan image kandidat, 18 template baru dibuat di
container live dan kuncinya cocok verifikator. Pull pertama kandidat gagal (koneksi GHCR terputus), berhasil setelah diulang.
Layar anak berdata belum dicek manual pascarilis.

**Live 16 Des 2026 20:34 WIB: 312e8d09** (`312e8d09aa3818b41dddd0cad086ca7a40610a70`, digest `sha256:db8bd37c…284a`):
rilis rutin ke-13, Belajar jenis soal untuk anak (sakelar `lomba_belajar_aktif`, bawaan MATI dan belum dinyalakan) dan tujuh
jenis soal baru SASMO kelas 2 (bank 25 menjadi 32 jenis, langsung berlaku untuk sesi baru event kelas 2); izin rilis Pemilik
16 Des. CI dispatch 49807990926 (push 49807938534) hijau, recovery `sha256:cf1423e7…4cc8`, backup online `20261216-203313`,
deployer exit 0, smoke publik lulus; container `healthy` dengan image kandidat. Layar anak berdata belum dicek manual pascarilis.

**Sakelar dinyalakan setelah rilis (izin Pemilik 16 Des, 20:49 WIB):** `lomba_belajar_aktif` = 1 di `pengaturan_les`
(`/data/latihan.db`, append-only, lewat `pengaturan_les.simpan`, oleh "agen-cc izin Pemilik 16 Des 2026"); backup online
`20261216-204948` dibuat lebih dulu; dibaca ulang read-only = hidup. Mematikan = tambah baris `0` lewat Admin Sakelar (kartu
Fitur belajar, di bawah Latihan Lomba), tanpa rollback image.

**Live 16 Des 2026 15:27 WIB: ffc5555a** (`ffc5555ae335dc1ab0f1f087dfd7776f67b6a77d`, digest `sha256:1738bdcf…1717`):
rilis rutin ke-12, temuan uji 16 Des lanjutan (hapus login guru pindah ke Zona bahaya detail guru; dropdown Tambah guru di
Lembaga diawali "Pilih guru…"; izin push+deploy Pemilik 16 Des). CI dispatch 49752624171 (push 49752626005) hijau, recovery
`sha256:23da637c…a2f2`, backup online `20261216-152557`, deployer exit 0, smoke publik lulus; container `healthy` dan kode
baru ada di image live. Layar admin berdata belum dicek manual pascarilis.

**Live 16 Des 2026 14:57 WIB: 0af3bf71** (`0af3bf7129b69ef1945339dee85ebd72b0ebea4c`, digest `sha256:125d85d1…4d85`):
rilis rutin ke-11, temuan uji 16 Des lanjutan (sesudah Lepas anggota, Lembaga menampilkan banner menuju akun guru dan
"Tinjau penghapusan login"; izin push+deploy Pemilik 16 Des). CI dispatch 49747832201 (push 49747833223) hijau, recovery
`sha256:f6dd3910…0c9b`, backup online `20261216-145659`, deployer exit 0, smoke publik lulus; container `healthy` dan
kode baru ada di image live. Layar admin berdata belum dicek manual pascarilis.

**Live 16 Des 2026 14:32 WIB: bdcbf87f** (`bdcbf87fe8d7ccf985afa2c5f2446445d4da0d84`, digest `sha256:d3e55068…45c1c`):
rilis rutin ke-10, temuan uji 16 Des (keterangan Isian di Latihan ikut pilihan, chip "hampir habis" pada pil tidak terpotong,
pesan siap kirim di tombol "Hubungi admin" jalur tautan orang tua, catatan hapus login guru di lembaga + tautan Lembaga;
izin push+deploy Pemilik 16 Des). CI dispatch 49743850620 (push 49743838832) hijau, recovery `sha256:0be75e42…00c9`,
backup online `20261216-143128`, deployer exit 0, smoke publik lulus; container `healthy` dan CSS pil baru tersaji di
halaman publik. Layar admin/orang tua berdata belum dicek manual pascarilis.

**Live 16 Des 2026 10:41 WIB: 05afaf11** (`05afaf1193a122ade5258ab8b92a25c7f1d23559`, digest `sha256:48a1b7c5…5ae9`):
rilis rutin ke-9, hanya dokumen; tujuannya membuat ulang container agar `OSN_TRANSFER_PRODUKSI=1` dari `visual.conf` terbaca
(izin push+deploy Pemilik 16 Des). CI dispatch 49711471019 hijau, recovery `sha256:9a440393…bcf`, backup online
`20261216-103955`, deployer exit 0, smoke publik lulus. Pascarilis: env terbaca, `merchant_transfer` = `transfer_manual`,
rekening publik terbuka untuk pembeli; alur bayar Peta belum dicoba dengan transaksi nyata.

**Live 16 Des 2026 09:41 WIB: 377dd9ba** (`377dd9baba53f8bcc84276de56397070068fafba`, digest `sha256:74031480…2306`):
semua commit main sejak 6e29c2b6 (sesi panel guru/admin terpisah, transfer manual tanpa Midtrans, ringkasan jadwal,
pengajuan, ID lomba otomatis, revisi laporan bertopik tambahan, perbaikan test). Rilis rutin ke-8: CI dispatch 49702028551
(push 49702016484) hijau, kontrak **tetap `d634fe2d…`**, recovery c38618ff `sha256:eaed6efb…a0f6`, backup online
`20261216-094039`, deployer exit 0, smoke publik lulus. Pascarilis: sehat, revisi 377dd9ba, log 1 `BrokenPipeError` pada
tulis 401 `/akun` (klien menutup koneksi), tanpa galat DB.

**Gate:** test terarah lokal 22 berkas test yang berubah sejak 6e29c2b6 + kontrak: 743 lolos, 1 gagal (kontrak, lihat
bawah); setelah perbaikan 8 berkas lomba + kontrak 213 lolos, `-W error`. Kompilasi dan `check_repo` bersih. Full suite
tidak dijalankan.

**Tiga penghalang yang dibereskan:** (1) 3090c279 menaruh `id_otomatis` (baca-saja) di `admin_lomba_store.py`; sidik kontrak
menghitung semua `*store*.py` sehingga kontrak jadi `ddb34081…` tanpa perubahan skema dan manifest CI ditolak
(`metadata_rilis_ditolak`, dispatch 49695941276). 377dd9ba memindahkannya ke `admin_lomba_http.py`; berkas store kembali
identik e7540faf. (2) Reset 15 Des malam tidak membuat `pendamping.db`, padahal `backup_harian.py` mewajibkannya:
**cron backup harian 15 Des 21.45 gagal** (bundle terakhir sebelum perbaikan `20261215-205323`). Atas izin Pemilik dibuat
kosong lewat `assistant_schema.siapkan` di container live (v5, WAL, integrity ok, tanpa tabel tahap C). (3) Reset juga tidak
membawa `deepseek.key`; deployer menolak di `konfigurasi()` tanpa pesan. Atas izin Pemilik disalin dari
`arsip-reset-20261215/data-lama` (10001:10002, 640; sidik sama dengan kunci di env container lama). Pelajaran: seed reset
data berikutnya wajib menyertakan `pendamping.db` dan `deepseek.key`, lalu uji `backup_harian.py` sekali.

**Live 15 Des 2026 20:37 WIB: 6e29c2b6** (`6e29c2b648829129b069447ba09a4ad4e55a2c89`, digest `sha256:71066205…907d`):
hapus keluarga kini melepas tanda terima pendaftaran mode anak bersama akunnya. Sebelumnya keluarga yang anaknya mendaftar
sendiri lewat halaman publik tidak bisa dihapus: login anak dihapus dan profilnya dianonimkan, tetapi intent + receipt publik
di auth serta baris immutable `registrasi_profil_anak` tetap menunjuk keduanya, sehingga validasi bundle menolak seluruh hasil
("schema atau intent registrasi profil tidak sah"). Sekarang intent mode anak dan receipt publiknya dilepas dari auth, baris
`registrasi_profil_anak` dihapus dalam transaksi yang sama dengan trigger dipulihkan dari SQL yang dibaca sendiri, skema akhir
dibuktikan ulang lewat `admin_registration.validasi_schema_profil`, dan jumlah yang dihapus dicatat di receipt operasi. Rilis
rutin ke-7: CI dispatch 49551855711 (push 49551854886) hijau, kontrak **tetap `d634fe2d…`**, recovery c38618ff
`sha256:e3d1afc6…8687`, backup online `20261215-204402`, deployer exit 0, smoke publik lulus. Catatan jujur: container
sempat 502 sekitar 40 detik saat tukar container (normal pada rilis rutin), dan panggilan CLI pemantau terputus; keadaan
akhir diverifikasi manual: revisi `6e29c2b6`, sehat, kode baru ada di image, `/` 200, `/akun` 401, `/murid/` 303.

**Operasi data 20:45–20:47 WIB (izin Pemilik, "hapus semua termasuk koordinator"):** 8 akun guru (7 anggota lembaga +
koordinator-jagomat) dihapus lewat primitive, lalu 2 anak yatim (edi, keluarga-b) lewat jalur admin. Jendela tulis ditahan
87 detik; percobaan pertama batal sebelum cutover karena penanda path salah dan container dinyalakan lagi (data tidak
tersentuh), percobaan kedua bersih. Keadaan akhir: akun 70 → **23** (2 admin + 21 tombstone nonaktif, 0 login murid);
82 profil semuanya dianonimkan; sesi 28, jawaban 0; bukti belajar tetap 8 konfirmasi + 89 snapshot; lembaga 0 (jurnal
lembaga 8 baris), ledger `paket_akun` 4 / `langganan_invoice` 1 utuh; 6 kelompok jadwal tidak disentuh. Integritas + FK
bersih di 11 berkas dan `validasi_bundle` pada cadangan pasca-operasi `20261215-205323` lolos. **Konsekuensi yang disetujui
Pemilik:** gerbang pendaftaran anak kini `belum_siap` (`/daftar` 503) karena `OSN_LEMBAGA_ANTREAN=1` menunjuk lembaga yang
sudah bubar; memulihkannya perlu akun guru koordinator baru + lembaga baru (id berikutnya 2 karena AUTOINCREMENT) lalu
setelan antrean diarahkan ke id itu lewat rilis.

**Live 15 Des 2026 19:39 WIB: 57da0396** (`57da03963893001cabb23b58ed3eb2d04b0f6d17`, digest `sha256:494201db…1395`):
pagar hapus-keluarga tidak lagi menolak hanya karena ada baris tagihan langganan. `family_deletion._penghalang_rekonsiliasi()`
sekarang menahan eksplisit per pekerjaan belum selesai (operasi admin pending/uncertain, kuota Pendamping, foto, registrasi
profil); `billing` dari `RingkasanBackup.perlu_rekonsiliasi` tidak lagi menjadi penghalang, sehingga primitive retensi bisa
dipakai di database yang punya riwayat langganan. Rilis rutin ke-6: CI dispatch 49541085252 (push 49541075958) hijau pada SHA
yang sama, kontrak **tetap `d634fe2d…`** (modul ini bukan bagian sidik `PROBE_KONTRAK`), recovery c38618ff `sha256:251804ce…24d0`,
backup online `20261215-193805`, deployer exit 0, smoke publik lulus. Sesudahnya container `healthy`, revisi cocok, `/` 200,
`/akun` 401, `/murid/` 303. Uji: `test_family_deletion` 23, mutasi family deletion 13 (3 mutasi baru merah→hijau), laporan
ortu/KPI 12, `test_admin_backup` 12, semuanya `-W error`.

**Operasi data sesudah rilis (izin Pemilik):** 13 keluarga lama dihapus tuntas hari itu — 12 akun pada 19.41–19.43 WIB dan
keluarga-a pada 20.07 WIB — lewat primitive yang sudah diperbaiki, masing-masing pada jendela tulis ditahan (container berhenti,
snapshot coherent 5 berkas, operasi `succeeded`, cutover 5 berkas, container sehat ±21–26 detik setelah dinyalakan; jendela
76 detik lalu 54 detik). Ditambah Putri lewat jalur admin biasa, akun 99 → **70**. Keadaan akhir: 13 tombstone nonaktif
berseudonim (tidak bisa login, tanpa sesi sah), 37 profil dianonimkan, jawaban aktif keluarga itu 0, bukti belajar tetap
8 konfirmasi + 89 snapshot (semuanya milik keluarga yang dihapus, sengaja dipertahankan), sesi 156 → 70, kontak 54 → 48,
ledger `paket_akun` 4 / `langganan_invoice` 1 utuh, 6 kelompok jadwal dan guru kelompok "Filia" tidak disentuh, integritas +
FK bersih di 11 berkas, `validasi_bundle` pada cadangan pasca-operasi `20261215-194428` dan `20261215-200759` lolos, dan daftar
"Akun lama" di panel kini kosong. Cadangan sebelum tiap operasi: `20261215-194057` dan `20261215-200508`; snapshot pra-operasi
disimpan privat di `/opt/osn/hapus-akun-lama-20261215/pasang-*/`. Belum diuji: halaman admin dengan login sungguhan.

**Live 15 Des 2026 19:04 WIB: cc3b39ee** (`cc3b39eef3dfdfd7e01555493b58900e342c383a`, digest `sha256:68c403cc…fb15`):
tab "Pembayaran dan layanan" halaman Sakelar fitur ditulis ulang dengan bahasa sehari-hari (lipatan Detail teknis dibuang,
baris QRIS berlabel Siap hanya bila terbuka DAN keempat syaratnya siap) dan halaman Langganan lama betul: detail akun yang
sudah memakai paket baru tidak lagi galat 500, daftar hanya memuat akun yang masih ada, kode internal K9 tidak tampil, menunya
hilang sendiri bila tak ada akun tersisa. Rilis rutin ke-5: CI dispatch 49532485992 (dan push 49532478619) hijau pada SHA yang
sama, manifest `compatible`/`pair_verified` true, kontrak `d634fe2d…` sama dengan kebijakan host, recovery c38618ff
`sha256:d51017b0…8124`, backup online `20261215-185928`, deployer exit 0, smoke publik lulus, total ±5,7 menit (sebagian besar
preflight probe tiga image). Sesudahnya container `healthy`, revisi `cc3b39ee` cocok dengan digest, log tanpa galat DB (dua
`BrokenPipeError` = sambungan ditutup klien), lalu cek publik langsung: `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`.
Menggantikan dc3cebd2 (di bawah). **Belum diuji:** halaman Langganan lama dan tab "Pembayaran dan layanan" belum dibuka dengan
login admin sungguhan di live; bukti tab hanya uji lokal 13 uji baru + penjaga istilah. Full suite tidak dijalankan.

**Live 15 Des 2026 17:41 WIB: dc3cebd2** (`dc3cebd2b6dcca878fbcd569b0d8d0c1b049fcd8`, digest `sha256:9e821d86…9f7e`): nama dan
penjelasan enam belas sakelar fitur dalam bahasa sehari-hari, dengan tiga peringatan keliru dibetulkan (cara kerja sakelar tidak
berubah), serta a8337977 (kartu Bank soal Lomba dan warna tema gelap panel admin). Rilis rutin ke-4: CI dispatch 49520001530,
recovery rev c38618ff `sha256:9b736173…be72`, backup online `20261215-174005`, deployer exit 0, smoke publik lulus, total 137 dtk;
situs tidak bisa dibuka ±20 dtk saat container ditukar. Sesudahnya container sehat, revisi cocok, dan tanpa galat DB (dua
`BrokenPipeError` di log = sambungan yang ditutup klien). Tes terarah: 15 berkas sakelar 332 lolos, 12 berkas Lomba dan tema admin
221 lolos; tampilan terang dan gelap dilihat dengan data sintetis. Belum diuji: full suite, dan halaman admin live dengan login.
Menggantikan f2458919 (di atas).

**Live 15 Des 2026 04:53 WIB: eca68276** (`eca682760fdb77d5147ea31374f4d88ed58c33c7`, digest `sha256:72c1d2bd…feb9`): tombol salin
pertanyaan "Bantu jelaskan dengan AI" di contoh "Sering salah" halaman orang tua (akun anak dan tautan WA) di balik sakelar
`ortu_bantu_ai_aktif` (bawaan mati; dibaca read-only setelah rilis: tanpa baris DB, jadi mati), barisnya di Admin Sakelar, dan
paragraf Kebijakan Privasi (versi tetap). Rilis rutin ke-3: CI dispatch 49400979612, recovery rev 44c1c0e2
`sha256:55591094…0f1d`, backup online `20261215-045151`, deployer exit 0, smoke publik lulus, total 159 dtk. Menggantikan
f6764cc6 (di bawah).

**Sakelar dinyalakan setelah rilis (izin Pemilik 15 Des, 05:25 WIB):** `ortu_bantu_ai_aktif` = 1 di `pengaturan_les`
(`/data/latihan.db`, append-only, lewat `pengaturan_les.simpan`, oleh "agen-cc izin Pemilik 15 Des 2026"); backup online
`20261215-052507` dibuat lebih dulu. Mematikan = tambah baris `0` lewat Admin Sakelar (kartu Fitur belajar, di bawah Latihan
Lomba), tanpa rollback image.

**Live 14 Des 2026 20:35 WIB: f6764cc6** (`f6764cc6cf3a14d171a1bfab2dbbc81d65dae18f`, digest `sha256:e2c72eed…4d1c`): landing cek
(kalimat depan resmi, deskripsi bagikan, isi Peta, kartu harga kelas dari harga aktif admin) + dokumen rilis. Rilis rutin ke-2:
CI dispatch 49297634447, recovery rev 44c1c0e2 `sha256:76b94d84…af1e`, backup online `20261214-203418`, deployer exit 0,
smoke publik lulus, total 218 dtk. Menggantikan 1673bd78 (di bawah).

**Live 14 Des 2026 19:19 WIB: 1673bd78** (`1673bd782d6d579e571cdfcae515f2243d906b25`, digest `sha256:bea0c6a4…65f8`), rilis rutin
pertama lewat `rilis_rutin.py --terapkan` (CI dispatch 49283564418; recovery rev 44c1c0e2 build ulang `sha256:0ca61a55…b34d`;
backup online `20261214-191658`; deployer exit 0; smoke publik lulus; total 248 dtk, sebagian besar preflight probe image).

Untuk rilis **tanpa perubahan kontrak skema** (kandidat, recovery, dan container live punya fingerprint `PROBE_KONTRAK` sama):

1. Push ke `main` (izin push), lalu dispatch build: `gh workflow run 'CI Hybrid' --repo clarinovist/jagomat --ref main`;
   tunggu hijau (`gh run watch <id> --repo clarinovist/jagomat --exit-status`).
2. Periksa: `python3 scripts/rilis_rutin.py --sha <sha40>` (dry-run: unduh manifest CI, cek `compatible`/`pair_verified`,
   pull dua digest di host). Manifest bertanda `requires_controlled_migration: true` dan `siap_pasang: false` itu normal selama
   mode di `release-metadata.json` masih `migrasi`: `release_metadata.py` hanya menyalin mode itu. Yang menentukan rutin atau
   bukan adalah kesamaan kontrak.
3. Pasang (izin deploy): `python3 scripts/rilis_rutin.py --sha <sha40> --terapkan` — backup online `backup_harian.py`,
   `osn-deploy 'deploy-rutin-v1 <kandidat> <recovery>'`, smoke publik. Exit 0 sukses; 1 kandidat gagal tetapi recovery sehat;
   2 ditolak/intervensi manual; 3 smoke gagal.

Deployer (`/usr/local/bin/osn-deploy` = `scripts/deploy.py`, sha256 `e82e98cf…`) menegakkan sendiri policy
`/opt/osn/routine-policy.json` (root 0600: `enabled`, `schema_target` 4, `deployer_sha256`, sejak 15 Des 2026 sore `contract_sha256`
`d634fe2d…` dan `recovery_revision` c38618ff), kontrak ketiga image, health container lama sebelum swap, dan fallback otomatis ke recovery.
Tanpa Caddy, hold, approval sekali pakai, atau kit per rilis. Container layanan kini `--log-opt max-size=10m/max-file=5` dan
`--health-start-interval 2s` (selama 60 dtk pertama) (terukur pada rilis rutin pertama: ±10 dtk 502 saat container ditukar, lalu ±45 dtk respons lambat >2 dtk selama aplikasi baru panas; total gangguan ±1 menit); selama jeda nginx menyajikan
`/opt/osn/halaman-galat/502.html` (`error_page 502 504`, tanpa `proxy_intercept_errors`, jadi halaman galat aplikasi tetap).
Preflight deployer (probe kontrak tiga image) memakan ±2–3 menit sambil situs tetap jalan.
Uji 14 Des: `deploy-rutin-v1 <live d0fd5e12> <recovery 37afdef2>` → "Candidate sudah aktif dan sehat; tidak ada swap. Exit 0"; argv `docker run` baru dicoba lewat `docker create` di daemon host (diterima, lalu dihapus). Swap nyata lewat jalur ini sudah dijalankan empat kali (rilis rutin ke-1 sampai ke-4).

**Kapan bukan rutin:** perubahan kontrak skema (CI menolak pasangan, atau deployer menolak di preflight exit 2). Saat itu:
naikkan pin recovery (`scripts/release-metadata.json` + checkout recovery di workflow), dan pakai kit migrasi (backup,
rehearsal). Turunkan dari `docs/plan/deploy-rilis-lomba-20261215/kit.py`: tanpa hold proxy, cukup container dihentikan dan nginx
menyajikan `502.html`. Kit lama (`tahan_akses.py`, `operations.py`) menulis Caddyfile dan tidak berlaku di host ini. Setelah pin recovery atau deployer berubah, perbarui
`routine-policy.json` (`recovery_revision`, `contract_sha256` dari probe deployer, `deployer_sha256`). CI tetap:
job `pasang` literal false, `OSN_DEPLOY_RUTIN_SIAP` 0, secret `VPS_*` tidak dipakai. Pencabutan: hapus policy atau
pulihkan deployer lama `/opt/osn/osn-deploy.bak-87854d90`.

## Kembali ke `biznet-sekolahdesain` — 29 Desember 2026

**Keadaan:** Biznet (103.150.101.11) di-rebuild Pemilik (Ubuntu 24.04, disk lama hilang) lalu Jagomat dipindah dari `nugrohopramono`
±15.59–16.01 WIB atas izin Pemilik, jeda maksimal ±2 menit. Image tetap **6bc7db38** (`sha256:e755c379…2452`), tanpa rilis atau migrasi.
Data disalin setelah app sumber berhenti: 47 berkas, sha256 cocok, termasuk `lampiran/` dan `bukti-transfer/`. Gladi sebelumnya memakai
bundle `20261229-141612`. Tata letak `/opt/osn`, deployer `e82e98cf…`, enam cron `osn-*`, off-site R2, dan rotasi log sama seperti host lama.

**Beda dari host lama:** login `sekolahdesain` + `sudo -n` (bukan root), vhost `/etc/nginx/sites-available/jagomat`, service `kelas-daftar`
tidak dipasang (kelas.jagomat.id hanya redirect; `daftar.db` tetap ikut backup). Login GHCR root memakai token `gh` Pemilik.

**Host lama:** `osn-mesin` berhenti (`restart=no`), data dan cron disimpan (`/opt/osn`, `/root/osn-pindah-20261229`), vhost `jagomat-standby`
meneruskan ke Biznet untuk DNS yang belum berubah. `tim.jagomat.id` dan `uji.jagomat.id` tetap di sana. **Rollback:** app Biznet sudah
menerima input, jadi hentikan dulu dan salin balik datanya sebelum menghidupkan yang lama; jangan hanya membalik DNS.

## Pindah VPS ke `nugrohopramono` — 14 Desember 2026

**Keadaan:** host lama `biznet-sekolahdesain` (103.150.101.11) tidak bisa diakses (SSH timeout di banner). Failover ke
`nugrohopramono` (173.249.28.105, user root, proxy **nginx** bersama tenant lain, bukan Caddy) memakai bundle backup harian
`20261213-214501` dan image yang sama dengan rilis terakhir (**39a6a1b0**, digest `sha256:d0fd5e12…a8a6`).
Perapian 14 Des 18.22 WIB (jeda ±1,5 menit): data dipindah ke `/opt/osn/data`, container `osn-mesin` di `127.0.0.1:8724`
dengan `PENGAMAN` + `--log-opt max-size=10m/max-file=5`, env-file `/opt/osn/visual.conf` + `/opt/osn/pendamping.conf`
(`PENDAMPING_AKTIF=0`, `OSN_LEMBAGA_ANTREAN=1`) lalu `ENV_TETAP` (tanpa `DEEPSEEK_API_KEY`), `/opt/osn/midtrans` (kosong; sakelar
Midtrans semua mati), nginx `jagomat-standby` → 8724. `PROBE_SKEMA` = `OSN_SCHEMA_ADMIN9_AI2_OK`; publik `/` 200, `/akun` 401,
`/murid/` 303, `/daftar` 200 (sebelumnya 503). Deployer `/usr/local/bin/osn-deploy` dipasang identik `87854d90…` (sore itu diganti `e82e98cf…`, lihat Rilis rutin di atas).
Backup harian + off-site dipasang ulang ([backup](operational-backup.md)); cron aplikasi dipasang ulang byte-sama dengan kit
rilis: `osn-cek-retensi` 20.43, `osn-pendamping-retensi` 20.17, `osn-pesanan-retensi` 21.17, `osn-surel-tunggakan` 08.30 (tertahan
exit 2 sampai `SUREL_ADMIN`/`RESEND_API_KEY` ada). `osn-rekonsiliasi-langganan` TIDAK dipasang (sakelar Midtrans mati, argumen
persis tidak tercatat). `/opt/osn/backup-tool` dipasang dari source `aadc8ff3` (`mesin/*.py` + `scripts/operational_backup.py`).
Image recovery tag `sha-44c1c0e2…` ditarik (digest `dec75009…`, build kandidat 13 Des; digest pasangan recovery `37afdef2…`
belum ada di host). Recovery perapian: `/root/osn-pindah-20261214/migrasi.sh` (rollback) + snapshot `pra-perbaikan/` (data
anak, root 0700; hapus setelah rekonsiliasi host lama selesai, paling lambat 28 Des 2026). Container standby lama sudah dihapus.

**Kunci (14 Des 18.40 WIB):** `/opt/osn/data/deepseek.key` (10001:10002 0640, grup `osn-deploy` gid 10002 dibuat) + env
`DEEPSEEK_API_KEY` (`llm.aktif()` True); `pendamping.conf` kini memuat `RESEND_API_KEY` (kunci kirim-saja), `SUREL_ADMIN`, dan
`TAUTAN_ORTU_KUNCI` **baru** (32 byte acak; tautan orang tua lama tidak berlaku). Surel tunggakan manual: exit 0.

**Data:** Pemilik menyatakan data produksi masih dummy (14 Des), jadi tulisan host lama setelah 13 Des 21.45 WIB, `lampiran/`
(13 baris) dan `bukti-transfer/` tidak direkonsiliasi. **Masih terbuka:** rahasia Midtrans (sakelar mati), forced-command SSH deploy dan
secret GitHub `VPS_*` (masih host lama; tidak dipakai selama `pasang` false); DNS `osn.lesprivate.id` masih ke host lama.
Rilis rutin dan rilis migrasi kini tanpa Caddy (lihat dua bagian di atas).

## Rilis: sakelar admin Simulasi SASMO + recovery 44c1c0e2 — LIVE 14 Desember 2026 pagi (39a6a1b0)

**Deploy:** controlled `deploy-v2` memasang **39a6a1b0** (`39a6a1b06d64f91d308533efc0721c0db3b71498`, digest `sha256:d0fd5e12…a8a6`) menggantikan **44c1c0e2**. Recovery **BARU 44c1c0e2** (rilis gabungan lomba, memahami sesi 5 pilihan; dibangun ulang CI, digest `sha256:37afdef2…2fef`). **Kontrak TETAP `5bff514b…`**, tanpa migrasi (`PEMERIKSAAN_SKEMA_OK`). Deployer host tidak diubah (`87854d90…`). Kit `docs/plan/deploy-rilis-sasmo-20261214` (lokal). Isi: `OSN_LOMBA_SASMO` menjadi sakelar admin `/admin/sakelar` (kelompok Fitur belajar, di bawah Latihan Lomba; env hanya fallback), keputusan Pemilik 14 Des 2026. `visual.conf` tidak disentuh.

**Gate:** test terarah lokal: sakelar baru 13 lolos (mutasi baca DB → env saja: 3 merah, pulih hijau), 43 berkas pengguna sakelar/bank 1277 lolos, 32 berkas rilis/shard/deployer 808 lolos, `-W error`. Koleksi recovery 44c1c0e2: 42526. Kompilasi dan `check_repo` bersih. CI push dan dispatch `49171815844` hijau. Full suite tidak dijalankan. `uji_kit.py`: 1 gagal yang bukan risiko (`test_abort_menolak_bila_bukan_container_lama`: live = recovery = 44c1c0e2, jadi abort ke recovery = abort ke live, kode identik).

**Verifikasi:** probe baru `PROBE_SASMO_ROLLBACK` di sandbox image B dan C (DB sintetis /tmp): sesi Simulasi SASMO 5 pilihan, jawab E, kumpulkan, `hasil_rinci` lulus. Prepare sempat berhenti dua kali sebelum produksi berubah (probe memanggil pool SASMO saat sakelar mati; daftar sakelar 14 nama di probe lama), reopen sekali (hitungan sakelar 14 di probe harga harian; diperbaiki, situs 503 sekitar 12 menit). `LIVE_ADMIN_HEALTHY`; postcheck lulus penuh (33 rute tanpa 5xx, galat log 0, `config_restored`, `history_hash_preserved`, `visual_conf_tidak_berubah`). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303. `cleanup.py` VPS dijalankan. **Sakelar dinyalakan** atas permintaan Pemilik lewat `feature_switch.ubah` (audit `actor_id=deploy-izin-pemilik-14des`, revisi 2); hanya `OSN_LOMBA_SASMO` yang berubah nilai, bank `sasmo_p2`..`sasmo_p6` bisa dipilih.

## Rilis gabungan lomba: Level 2 Corexis, bank OSN-K/OSN-P, PG 5 pilihan (SASMO di balik sakelar mati) — LIVE 13 Desember 2026 malam (44c1c0e2)

**Deploy:** controlled `deploy-v2` memasang **44c1c0e2** (`44c1c0e2183b714aba927516f1e1acca1e182444`, digest `sha256:dec75009…a9a3`) menggantikan **c98048a2** (kode aplikasi = 4fd844cc). Recovery **BARU 29b1f879** (branch `recovery-lomba-lima-20261213` = 4fd844cc + `schema_lomba.py`/`contest_store.py` byte-identik main + `HURUF_LIMA`; digest `sha256:54ec6912…92ce`). **Kontrak berubah `1bc7c03d…` → `5bff514b…`**: `lomba_soal` di-rebuild saat start kandidat (CHECK `posisi_kunci` -1..4, nomor soal 1..35), baris lama utuh. Deployer host tidak diubah (`87854d90…`). Kit `docs/plan/deploy-rilis-lomba5-20261213` (lokal). Isi: Lomba Level 2 (36 jenis di Bilangan, Aritmetika, Pengukuran, Bangun), bank OSN-K/OSN-P (85 jenis) dengan format dan rentang per bank, bank Simulasi SASMO kelas 2–6 dengan 5 pilihan. **`OSN_LOMBA_SASMO` tetap MATI** (tidak ada di `visual.conf`/env): recovery 29b1f879 belum memahami sesi 5 pilihan di UI/hasil, jadi sakelar baru boleh dinyalakan setelah rilis berikutnya menjadikan kandidat ini recovery.

**Gate:** test terarah lokal 95 berkas (lomba, golden, database, rilis, migrasi, SASMO, pengimpor `contest_*`): 7370 lolos, 230 dilewati, 0 gagal, `-W error`. Recovery: test lomba/database 3354 lolos, test migrasi 5 lolos, collect 38904. Kompilasi dan `check_repo` bersih. CI push `49120821226` dan dispatch `49120943980` hijau (pasangan image terverifikasi, mode migrasi). Full suite tidak dijalankan. `uji_kit.py` tanpa pohon kode: 42 lolos; dengan pohon kode, `test_semua_probe_rilis_lulus_pada_kode_kandidat` merah karena probe usang (sama persis di kit jurnal 9 Des, jadi baseline).

**Verifikasi:** approval rilis 9 Des (kedaluwarsa, terpakai) diarsipkan lewat `--konfirmasi-approval`. Latihan pemulihan G1b/G1c/G1c2/G1d lolos setelah image recovery lama faeb8f5b ditarik ulang di VPS. `PERSIAPAN_OK` (probe baru `PROBE_LOMBA_LIMA`/`PROBE_LOMBA_BANK` pada salinan pasca-startup), `REHEARSAL_ADMIN_C_B_C_OK` (rebuild `lomba_soal`: jumlah baris `lomba_soal`/`lomba_jawaban` sama, FK bersih), `BACKUP_LOCAL_HASH_OK`, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0. Reopen sempat berhenti karena `ai-control.db` `ledger` turun 23→22: retensi 90 hari `ai_store` saat start (baris tertua 90,5 hari), bukan kehilangan data; pengecualian "hanya boleh turun" ditambahkan di kit lalu reopen dilanjutkan. `LIVE_ADMIN_HEALTHY`; postcheck lulus penuh (33 rute tanpa 5xx, galat log 0, `config_restored`, `cron_cek`, `history_hash_preserved`). Agregat live: DDL `lomba_soal` memuat `-1 AND 4`, `foreign_key_check` kosong, soal 5 pilihan 0. Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303. `cleanup.py` VPS dijalankan.

## Rilis: baris "kelas X" di bawah nama Kelompok Mini — LIVE 9 Desember 2026 sore (4fd844cc)

**Deploy:** controlled `deploy-v2` memasang **4fd844cc** (`4fd844cc1a45c0036d5c8fecdeda5359bed3051f`, digest `sha256:01f2a24c…dda5`) menggantikan **5cb63e13**. Recovery **revisi tetap faeb8f5b**. **Kontrak TETAP `1bc7c03d…`**, tanpa migrasi (`PEMERIKSAAN_SKEMA_OK`). Deployer host tidak diubah. Isi: daftar Kelompok Mini menampilkan kelas sekolah anggota di bawah nama kelompok ("kelas 3" / "kelas 4–5"), ikut mockup admin-baru.

**Gate:** test terarah lokal 4 berkas (155 lolos, `-W error`; implementer 244 lolos di 11 berkas), kompilasi dan `check_repo` bersih. CI dispatch `48271183514` hijau. Full suite tidak dijalankan. `uji_kit.py` tidak diulang (kit identik dengan rilis 5cb63e13 kecuali REV_OLD; atas permintaan Pemilik agar lebih cepat).

**Verifikasi:** id approval dibaca lebih dulu lalu kit jalan satu putaran dengan `--konfirmasi-approval`. Backup, rehearsal C-B-C, `BACKUP_LOCAL_HASH_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; postcheck lulus penuh (33 rute tanpa 5xx, galat log 0, `config_restored`, `history_hash_preserved`). Smoke publik `https://jagomat.id`: / 200, /akun 401, /murid/ 303. `cleanup.py` VPS dijalankan.

## Rilis: Kelompok Mini rapi, pilih guru kotak cari, Private terkunci ke Terdaftar — LIVE 9 Desember 2026 sore (5cb63e13)

**Deploy:** controlled `deploy-v2` memasang **5cb63e13** (`5cb63e13cb471ef5b37e4472bca8ca6e1eab8cc7`, digest `sha256:30052524…05d5`) menggantikan **a89d4e43**. Recovery **revisi tetap faeb8f5b**, dibangun ulang CI (digest `sha256:f2227dad…5722`). **Kontrak TETAP `1bc7c03d…`**, tanpa migrasi (`PEMERIKSAAN_SKEMA_OK`). Deployer host tidak diubah (`87854d90…`). Isi: temuan uji "UPDATEAN TEMUAN SEMENTARA2" (keputusan Pemilik 9 Des): daftar Kelompok Mini ikut mockup (label "pertemuan ke-N" di baris sendiri, nama pendek tidak lagi ke tengah); pemilih guru di Ketersediaan guru jadi kotak pilih + kolom cari nama (mockup admin-baru ikut diubah); kunci jadwal Private otomatis mendarat di layar Terdaftar seperti Mini.

**Gate:** test terarah lokal 7 berkas (125 lolos, `-W error`; implementer 742 lolos di 37 berkas), kompilasi dan `check_repo` bersih. CI push `48266245567` dan dispatch `48266297727` hijau. Full suite tidak dijalankan. `uji_kit.py` = baseline (3 test kit usang yang sama).

**Verifikasi:** arsip-approval dilanjutkan dengan `--konfirmasi-approval` (approval rilis a89d4e43). Putaran kedua putus di rehearse karena SSH `Broken pipe` (jaringan lokal); `rehearsal.json` di VPS sudah ok (C2-B2-C2, ditulis paling akhir), jadi dilanjutkan dari `verify-backup` tanpa mengulang rehearsal. `DRY_RUN_BUNDLE_OK`, `BACKUP_LOCAL_HASH_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`, `CRON_CEK_TERPASANG`; postcheck lulus penuh (healthy, revisi 5cb63e13, smoke internal 33 rute tanpa 5xx, Traceback/OperationalError/IntegrityError 0, `config_restored`, `cron_cek`, `history_hash_preserved`). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303. `cleanup.py` VPS: 4 folder sementara dihapus, bundle cadangan utuh, tanpa container probe. Situs 503 sekitar 10 menit selama hold.

## Rilis: admin — simpan dan putusan bukti kembali ke halaman asal — LIVE 9 Desember 2026 siang (a89d4e43)

**Deploy:** controlled `deploy-v2` memasang **a89d4e43** (`a89d4e433fd6a4fa6d2d1f0139727a58ca87c99a`, digest `sha256:a30f5389…9f99`) menggantikan **6e35eca9**. Recovery **revisi tetap faeb8f5b**, dibangun ulang CI (digest `sha256:b2d01750…384a`). **Kontrak TETAP `1bc7c03d…`**, tanpa migrasi (`PEMERIKSAAN_SKEMA_OK`). Deployer host tidak diubah (`87854d90…`). Isi: temuan uji "UPDATEAN TEMUAN SEMENTARA" + tiga kasus serupa: harga Latihan Harian dari Harga & rekening kembali ke sana; Setujui/Tolak bukti paket Private kembali ke Jadwal Private (Mini tetap ke Kelompok Mini); ruang kelas Private, kelas yang diajar, dan masuk lembaga dari detail guru kembali ke detail guru itu dengan banner.

**Gate:** test terarah lokal 12 berkas (523 lolos, `-W error`), `test_release_contract_compatibility` lolos, kompilasi dan `check_repo` bersih. CI push `48246399816` dan dispatch `48246493636` hijau. Full suite tidak dijalankan. `uji_kit.py` = baseline (3 test kit usang yang sama).

**Verifikasi:** arsip-approval berhenti meminta konfirmasi lalu dilanjutkan dengan `--konfirmasi-approval` (approval rilis 6e35eca9 yang kedaluwarsa). `DRY_RUN_BUNDLE_OK`, `REHEARSAL_ADMIN_C_B_C_OK`, `BACKUP_LOCAL_HASH_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`, `CRON_CEK_TERPASANG`; postcheck lulus penuh (healthy, revisi a89d4e43, smoke internal 33 rute tanpa 5xx, Traceback/OperationalError/IntegrityError 0, `config_restored`, `cron_cek`, `history_hash_preserved`). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303. `cleanup.py` VPS: 4 folder sementara dihapus, bundle cadangan utuh, tanpa container probe. Situs 503 beberapa menit selama hold.

## Rilis: halaman orang tua — dua paket lunas tampil keduanya, tautan laporan ganda dibuang — LIVE 9 Desember 2026 pagi (6e35eca9)

**Deploy:** controlled `deploy-v2` memasang **6e35eca9** (`6e35eca9e3e2fd55d84fc072d8c0601ca202ca00`, digest `sha256:458d74f6…6c9f`) menggantikan **77c7c962**. Recovery **revisi tetap faeb8f5b**, dibangun ulang CI (digest `sha256:70badaa3…3878`). **Kontrak TETAP `1bc7c03d…`**, tanpa migrasi (`PEMERIKSAAN_SKEMA_OK`). Deployer host tidak diubah (`87854d90…`). Isi: temuan uji "POINT YANG BELUM BERES": kartu "Kelas sedang diikuti" memuat semua paket aktif (tiap paket belum berpenempatan dengan tombol pilih sendiri, juga saat paket lain sudah punya kartu les), dan kartu Urutan belajar tanpa tautan "Buka laporan Peta Kemampuan" (sudah ada "Buka laporan lengkap" di kartu Peta).

**Gate:** test terarah lokal: 28 berkas test halaman orang tua (609 lolos) + 13 berkas pemakai modul (280 lolos), `-W error`; kompilasi dan `check_repo` bersih. CI push `48178402800` dan dispatch `48178420215` hijau. Full suite tidak dijalankan. `uji_kit.py` = baseline (3 test kit usang yang sama).

**Verifikasi:** arsip-approval berhenti meminta konfirmasi lalu dilanjutkan dengan `--konfirmasi-approval`. `DRY_RUN_BUNDLE_OK`, `REHEARSAL_ADMIN_C_B_C_OK`, `BACKUP_LOCAL_HASH_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`, `CRON_CEK_TERPASANG`; postcheck lulus penuh (healthy, revisi 6e35eca9, smoke internal 33 rute tanpa 5xx, Traceback/OperationalError/IntegrityError 0, `config_restored`, `cron_cek`, `history_hash_preserved`). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303. `cleanup.py` VPS dijalankan: 4 folder sementara dihapus (48 MB → 11 MB), bundle cadangan utuh, tanpa container probe. Situs 503 beberapa menit selama hold.

## Rilis: panel admin ikut mockup lanjutan (≥95%) — LIVE 9 Desember 2026 dini hari (77c7c962)

**Deploy:** controlled `deploy-v2` memasang **77c7c962** (`77c7c962d15ce3a0556cab84a95ea308ef81cf79`, digest `sha256:64a27c28…1ef73`) menggantikan **76d57742**. Recovery **revisi tetap faeb8f5b**, dibangun ulang CI (digest `sha256:38b8da26…bfbf`). **Kontrak TETAP `1bc7c03d…`**, tanpa migrasi (`PEMERIKSAAN_SKEMA_OK`). Deployer host tidak diubah (`87854d90…`). Isi: 45 commit penyesuaian panel admin ke mockup admin-baru (skor audit 217/228 = 95,2%: Hari ini, verifikasi bukti Harian/Paket Belajar, Tagihan, Harga & rekening, Penempatan, Private/Mini, Pesan WA, detail anak/guru, Cetakan, Sakelar) dan perbaikan kartu galat Aturan les (`RuntimeError` dari `pl.revisi()` kini ditangkap).

**Gate:** test terarah per perubahan (`-W error`), `check_repo` dan `test_release_contract_compatibility.py` bersih; CI push `48167228411` dan dispatch `48170553345` hijau. **Full suite pada 77c7c962 TIDAK lengkap**: 6 dari 56 batch lolos, lalu dihentikan atas permintaan Pemilik ("langsung deploy"). `uji_kit.py` = baseline (3 test kit usang yang sama).

**Verifikasi:** langkah `latihan` sempat berhenti karena image recovery rilis sebelumnya (`sha256:a5e346cd…`, faeb8f5b) sudah tidak ada di VPS; image itu ditarik ulang per digest (bukan build), revisi dicek, lalu rilis dilanjutkan dari `latihan`. Deploy exit 0, `LIVE_ADMIN_HEALTHY`, `CRON_CEK_TERPASANG`; postcheck lulus penuh (healthy, revisi 77c7c962, smoke internal 33 rute tanpa 5xx, Traceback/OperationalError/IntegrityError 0, `config_restored`, `cron_cek`, `history_hash_preserved`). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303. Log container pascarilis: 0 baris galat. `cleanup.py` VPS tidak dijalankan (opsional).

## Rilis: panel admin ikut mockup (P1–P7 + K1–K4) dan momen WA Kelompok Mini baru — LIVE 9 Desember 2026 dini hari (76d57742)

**Deploy:** controlled `deploy-v2` memasang **76d57742** (`76d5774201ec746db6e26f70c22737dc991c3048`, digest `sha256:cc6d85ba…cd00`) menggantikan **c9f95818**. Recovery **revisi tetap faeb8f5b**, dibangun ulang CI (digest `sha256:a5e346cd…23a3`). **Kontrak TETAP `1bc7c03d…`**, tanpa migrasi (`PEMERIKSAAN_SKEMA_OK`); fungsi baca `tagihan_lunas_terbaru` sesi lain dipindah dari `kelas_store.py` ke `kelas_lunas_baca.py` (e73872a3) agar sidik kontrak tidak bergeser. Deployer host tidak diubah (`87854d90…`). Isi: 127 commit (panel admin ikut mockup admin-baru keputusan Pemilik 8 Des, plus commit sesi lain yang sudah ada di main lokal), termasuk sandi sementara anak dari tab Login (Kritis), nomor WA lengkap di detail anak/guru, jendela sandi bukti "sisa N menit" + spanduk habis, lipatan zona refund, dan momen antrean WA "Kelompok Mini baru" (kunci `kelompok:<siswa>_<waktu>`, tanpa skema).

**Gate:** full suite lokal serial di worktree terpatok **b200ba5c** (1.356 berkas, 55 batch × 25, `nice -n 10`, load ≤ 4 sebelum tiap batch, ±89 menit): 5 test gagal di 4 berkas, semuanya test usang terhadap UI ikut mockup, diperbaiki di 76d57742 (hanya berkas test; 4 berkas diulang: 57 lolos). CI push `48125912548`/`48143734358` dan dispatch `48143779956` hijau. `test_release_contract_compatibility.py` dan `check_repo` bersih. `uji_kit.py` = baseline kit galat (3 test kit usang yang sama: riset dicabut, teks migrasi).

**Self-attestation agen:** approval ditulis agen atas perintah eksplisit Pemilik (/goal 8 Des: "push semua commit ... full suite ... lalu deploy produksi"); approval c9f95818 (`39d5b5d0…`) diarsipkan sebelum `prepare`. Kit `docs/plan/deploy-rilis-admin-20261209` = turunan kit galat-20261208 (REV_OLD → c9f95818, `manifest-lama.json` = manifest c9f95818).

**Verifikasi:** `LATIHAN_PEMULIHAN_OK`, `BACKUP_CURRENT_OK_5_FILE`, `PELENGKAP_OK`, `DRY_RUN_BUNDLE_OK`, `REHEARSAL_ADMIN_C_B_C_OK`, `BACKUP_LOCAL_HASH_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`, `CRON_CEK_TERPASANG`; postcheck lulus penuh (healthy, revisi 76d57742, smoke internal 33 rute tanpa 5xx, Traceback/OperationalError/IntegrityError 0, `config_restored`, `cron_cek`, `history_hash_preserved`). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303. Log container 5 menit pascarilis: 0 baris galat. `cleanup.py` VPS tidak dijalankan (opsional). Situs 503 beberapa menit selama hold.

**Rollback:** sesudah reopen = image c9f95818 (kontrak sama) atau recovery `faeb8f5b` lewat runbook §5, atas keputusan Pemilik. Approval rilis ini ada di `/opt/osn/rollout-approval.json`; **arsipkan sebelum `prepare` berikutnya**.

## Rilis: kartu Peta lunas dan layar lunas pesanan ikut mockup, halaman 500/form ditolak ikut mockup, kartu tunggu beranda les, hold bersyarat — LIVE 8 Desember 2026 sore (c9f95818)

**Deploy:** controlled `deploy-v2` memasang **c9f95818** (`c9f95818874c2d2a07e5a5116d72f52e3212220b`, digest `sha256:59d13ee4…2448`) menggantikan **59c8c371**. Recovery **revisi tetap faeb8f5b**, dibangun ulang CI (digest `sha256:e511db59…83bb`). **Kontrak TETAP `1bc7c03d…`**, tanpa migrasi (`PEMERIKSAAN_SKEMA_OK`). Deployer host tidak diubah (`87854d90…`). Isi (4 commit): kartu tunggu beranda les 5b/5c/5d (67f14ddd), halaman 500 dan form ditolak 400/403/413 ikut mockup (4474bd6d), generator halaman galat Caddy 503/502 + `scripts/tahan_akses.py` hold bersyarat (cc847267), kartu Peta lunas di halaman orang tua dan layar lunas `/murid/pesanan` ikut mockup tanpa tombol/kotak potongan (c9f95818).

**Halaman galat Caddy BELUM dipasang:** penanda `# jagomat-halaman-galat v1` tidak ada di Caddyfile VPS (dicek SSH-RO sebelum rilis), jadi hold rilis ini tetap respon 503 lama. Pemasangan = langkah terpisah di antara rilis dengan izin Pemilik (bagian [halaman galat](#halaman-galat-caddy-503-tertahan-502504)). Kit rilis ini masih membawa salinan `tahan_akses.py` lama (setara selama penanda tidak ada); kit pertama SETELAH pemasangan wajib menyalin ulang `scripts/tahan_akses.py`, menyesuaikan `HOLD` di `operations.py`, dan menguji kedua cabang di `uji_kit`.

**Gate:** CI push `48008120402` dan dispatch `48008282230` hijau (`compatible`/`pair_verified` true, `provider_calls` 0). Sebelum push: `test_release_contract_compatibility.py` + test terarah commit sesi lain (8 berkas, 221 lolos), test terarah + mutation commit c9f95818 (lolos; mutation 38/38), `halaman_galat.py --periksa` dan `check_repo` bersih. Full suite tidak dijalankan (aturan repo). `uji_kit.py` tidak dijalankan ulang (kit turunan REV_OLD saja).

**Self-attestation agen:** approval ditulis agen atas perintah eksplisit Pemilik ("push dan deploy sekalian", 8 Des), id `39d5b5d02946f0a36bb731ba045e2e50`; approval 59c8c371 (`fb192855…`) diarsipkan sebelum `prepare`. Kit `docs/plan/deploy-rilis-galat-20261208` = turunan kit kartu-20261208 (REV_OLD → 59c8c371).

**Verifikasi:** `PELENGKAP_OK`, `DRY_RUN_BUNDLE_OK`, `REHEARSAL_ADMIN_C_B_C_OK`, `BACKUP_LOCAL_HASH_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`, `CRON_CEK_TERPASANG`; postcheck lulus penuh (healthy, revisi c9f95818, smoke internal 33 rute tanpa 5xx, Traceback/OperationalError/IntegrityError 0, `config_restored`, `cron_cek`, `history_hash_preserved`). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303, `/murid/paket` 303, `/cek-kemampuan` 200, `/kebijakan-privasi` 200. Log container 10 menit pascarilis: 0 baris galat. Cleanup VPS: 4 direktori sementara dihapus, backup tetap. Situs 503 beberapa menit selama hold.

**Rollback:** sesudah reopen = image 59c8c371 (kontrak sama) atau recovery `faeb8f5b` lewat runbook §5, atas keputusan Pemilik. Approval rilis ini ada di `/opt/osn/rollout-approval.json`; **arsipkan sebelum `prepare` berikutnya**.

## Rilis: tombol Kumpulkan cek anak, kartu kelas orang tua ke Ringkasan, Ringkasan ikut mockup, Cek status bayar, paket aktif, jadwal Private kosong — LIVE 8 Desember 2026 sore (59c8c371)

**Deploy:** controlled `deploy-v2` memasang **59c8c371** (`59c8c3715fe52de7b7eac5644df22440b958225b`, digest `sha256:6a7dc7d3…b212`) menggantikan **3170edc1**. Recovery **revisi tetap faeb8f5b**, dibangun ulang CI (digest `sha256:624f6ca5…4713`). **Kontrak TETAP `1bc7c03d…`**, tanpa migrasi (`PEMERIKSAAN_SKEMA_OK`). Deployer host tidak diubah (`87854d90…`). Isi (7 commit dari tiga terminal yang dikoordinasikan satu orchestrator): tombol "Kumpulkan jawaban" disembunyikan saat konfirmasi terbuka di peta soal cek anak (699e49bf), kartu Private/Mini di halaman orang tua setelah Peta lunas langsung ke Ringkasan tanpa tombol Daftar kelas (b529a61b), tombol Cek status pembayaran saat bukti diperiksa (566956b6), layar Ringkasan ikut mockup daftar-kelas layar 1 (78b5d68a), semua layar alur paket di laptop satu kolom seukuran HP (ed6544bd), paket aktif tidak ditawarkan lagi di Lihat paket lain (6a89f5d5), kotak admin jadwal Private kosong tanpa "jam penuh" (59c8c371).

**Gate:** CI push `48001155128` dan dispatch `48001256931` hijau (`compatible`/`pair_verified` true). `test_release_contract_compatibility.py` lolos sebelum push. Test terarah per sesi (laporan sesi) dan pemeriksaan gabungan orchestrator di HEAD: 7 berkas lintas sesi **323 lolos**, `check_repo` bersih per commit. Full suite tidak dijalankan (aturan repo). `uji_kit.py` tidak dijalankan ulang (kit turunan REV_OLD saja).

**Self-attestation agen:** approval ditulis agen atas perintah eksplisit Pemilik ("push dan deploy sekarang", 8 Des), id `fb192855904d10aeb407caf5aac3662b`; approval 3170edc1 (`54b0c9ce…`) diarsipkan sebelum `prepare`. Kit `docs/plan/deploy-rilis-kartu-20261208` = turunan kit paket-20261208 (REV_OLD → 3170edc1).

**Verifikasi:** `PELENGKAP_OK`, `DRY_RUN_BUNDLE_OK`, `REHEARSAL_ADMIN_C_B_C_OK`, `BACKUP_LOCAL_HASH_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`, `CRON_CEK_TERPASANG`; postcheck lulus penuh (healthy, revisi 59c8c371, smoke internal tanpa 5xx, Traceback/OperationalError/IntegrityError 0, `config_restored`, `cron_cek`, `history_hash_preserved`). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303, `/murid/paket` 303, `/cek-kemampuan` 200, `/kebijakan-privasi` 200. Log: satu `BrokenPipeError` (klien memutus koneksi). Cleanup VPS: 4 direktori sementara dihapus, backup tetap. Situs 503 beberapa menit selama hold.

**Rollback:** sesudah reopen = image 3170edc1 (kontrak sama) atau recovery `faeb8f5b` lewat runbook §5, atas keputusan Pemilik. Approval rilis ini ada di `/opt/osn/rollout-approval.json`; **arsipkan sebelum `prepare` berikutnya**.

## Rilis: Pembayaran ikut mockup, keadaan jarang Peta, pilih jadwal/kelompok + Terdaftar, sakelar admin ringkas, kuota antrean Peta — LIVE 8 Desember 2026 siang (3170edc1)

**Deploy:** controlled `deploy-v2` memasang **3170edc1** (`3170edc129fd0d76d85f3504418f1686eb950b62`, digest `sha256:df0fb42c…02e3`) menggantikan **5384095f**. Recovery **revisi tetap faeb8f5b**, dibangun ulang CI (digest `sha256:64f65180…8d53`). **Kontrak TETAP `1bc7c03d…`**, tanpa migrasi (`PEMERIKSAAN_SKEMA_OK`); kuota antrean Peta memakai kunci baru di tabel append-only `pengaturan_les` yang sudah ada. Deployer host tidak diubah (`87854d90…`). Isi (9 commit dari empat terminal yang dikoordinasikan satu orchestrator): kuota antrean pesanan Peta (naik ke 100, hanya menghitung yang belum bayar, diatur admin di Aturan les; 1940e54d, 0eb39512, db511075), keadaan jarang Peta di sisi orang tua (kedaluwarsa + buka waktu bayar baru, bukti ditolak lalu habis, sedang diperiksa, dikembalikan, lunas belum terbit) memakai halaman Pembayaran bersama (11114890), halaman Pembayaran ikut mockup + satu tampilan bayar paket (278e92b8), halaman Pembayaran di laptop satu kolom seukuran HP (1902c062), sakelar admin ringkas (6b13e035), kartu Pilih jadwal Private / Pilih kelompok Mini ikut mockup (8701a969), bar langkah 4 segmen, bilah produk, dan layar Terdaftar ikut mockup (3170edc1).

**Gate:** CI push `47979143397` dan dispatch `47979242748` hijau (`compatible`/`pair_verified` true). `test_release_contract_compatibility.py` lolos sebelum push. Test terarah per sesi (laporan sesi) dan pemeriksaan gabungan orchestrator di HEAD: 15 berkas lintas sesi **597 lolos**, `check_repo` bersih, kompilasi `mesin/*.py` ok. Full suite tidak dijalankan (aturan repo). `uji_kit.py`: 2 gagal + 1 error = tes usang warisan yang sama.

**Self-attestation agen:** approval ditulis agen atas perintah eksplisit Pemilik ("oke bisa push dan deploy", 8 Des), id `54b0c9ce9d18de00c8e6410fbfc4cc07`; approval 5384095f (`c161bb31…`) diarsipkan sebelum `prepare`. Kit `docs/plan/deploy-rilis-paket-20261208` = turunan kit ulang-20261208 (REV_OLD → 5384095f).

**Verifikasi:** `PELENGKAP_OK`, `DRY_RUN_BUNDLE_OK`, `REHEARSAL_ADMIN_C_B_C_OK`, `BACKUP_LOCAL_HASH_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`, `CRON_CEK_TERPASANG`; postcheck lulus penuh (healthy, revisi 3170edc1, smoke internal tanpa 5xx, Traceback/OperationalError/IntegrityError 0, `config_restored`, `cron_cek`, `history_hash_preserved`). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303, `/murid/paket` 303, `/cek-kemampuan` 200, `/kebijakan-privasi` 200. Log: satu `BrokenPipeError` (klien memutus koneksi). Cleanup VPS: 4 direktori sementara dihapus, backup tetap. Situs 503 beberapa menit selama hold.

**Rollback:** sesudah reopen = image 5384095f (kontrak sama) atau recovery `faeb8f5b` lewat runbook §5, atas keputusan Pemilik. Approval rilis ini ada di `/opt/osn/rollout-approval.json`; **arsipkan sebelum `prepare` berikutnya**.

## Rilis ulang: build baru dari HEAD tanpa perubahan kode aplikasi — LIVE 8 Desember 2026 dini hari (5384095f)

**Deploy:** atas permintaan Pemilik ("deploy ulang dan bangun lagi"), controlled `deploy-v2` memasang **5384095f** (`5384095f56a7165b850697ba5df4f175f5e35850`, digest `sha256:91fc8720…4b75`) menggantikan **d729f292**. Selisih d729f292..5384095f hanya dokumen dan satu test (`test_admin_http_d.py`); tidak ada berkas yang masuk image, jadi perilaku aplikasi identik. Recovery **faeb8f5b** dibangun ulang CI (digest `sha256:c6050868…e836`). **Kontrak TETAP `1bc7c03d…`**, tanpa migrasi (`PEMERIKSAAN_SKEMA_OK`). Deployer host tidak diubah (`87854d90…`).

**Gate:** dispatch CI `47889409479` hijau (`compatible`/`pair_verified` true); push `47856204870` hijau. Full suite atas kode aplikasi yang sama sudah lolos (lihat rilis d729f292: 38.264 lolos, 1 test usang diperbaiki). `uji_kit.py`: 2 gagal + 1 error = tes usang warisan yang sama.

**Self-attestation agen:** approval ditulis agen atas perintah eksplisit Pemilik, id `c161bb313677724aff37687a3eb5b29d`; approval d729f292 (`ef1cd124…`) diarsipkan sebelum `prepare`. Kit `docs/plan/deploy-rilis-ulang-20261208` = turunan kit fokus-20261207 (REV_OLD → d729f292).

**Verifikasi:** `PERSIAPAN_OK`, `LATIHAN_PEMULIHAN_OK` (G1b/G1c/G1c2/G1d), `PELENGKAP_OK`, `DRY_RUN_BUNDLE_OK`, `REHEARSAL_ADMIN_C_B_C_OK`, `BACKUP_LOCAL_HASH_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; postcheck lulus penuh (healthy, revisi 5384095f, smoke internal tanpa 5xx, Traceback/OperationalError/IntegrityError 0, `config_restored`, `cron_cek`, `history_hash_preserved`). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303, `/murid/lomba/fokus` 303, `/cek-kemampuan` 200, `/kebijakan-privasi` 200. Sakelar `lomba_fokus_aktif` tetap terbaca hidup di container baru. Log: satu `BrokenPipeError` (klien memutus koneksi). Cleanup VPS: 4 direktori sementara dihapus, backup tetap. Situs 503 beberapa menit selama hold.

**Rollback:** sesudah reopen = image d729f292 (kode aplikasi sama) atau recovery `faeb8f5b` lewat runbook §5, atas keputusan Pemilik. Approval rilis ini ada di `/opt/osn/rollout-approval.json`; **arsipkan sebelum `prepare` berikutnya**.

## Rilis: Lomba Sering salah + Latihan Fokus, momen WA guru baru, Honor Mini izin, admin ikut mockup — LIVE 7 Desember 2026 malam (d729f292)

**Deploy:** controlled `deploy-v2` memasang **d729f292** (`d729f292f439f75ca4128e5d1ab6c986959612b7`, digest `sha256:6c7acd3d…0ede`) menggantikan **327e6421**. Recovery **revisi tetap faeb8f5b**, dibangun ulang CI (digest `sha256:16382c54…41ac1`). **Kontrak TETAP `1bc7c03d…`**, tanpa migrasi skema (`PEMERIKSAAN_SKEMA_OK`); tabel aditif `lomba_sesi_fokus` dibuat lazy saat Latihan Fokus pertama dimulai. Deployer host tidak diubah (`87854d90…`). Isi (327e6421..d729f292, 40+ commit termasuk sesi lain): kartu orang tua "Sering salah" di Persiapan lomba dengan contoh soal angka baru (tidak pernah sama dengan soal tersimpan anak) dan Latihan Fokus anak (`/murid/lomba/fokus`, tidak masuk nilai terbaik); momen WhatsApp "Guru baru" Private dan nama kelompok Mini di pesan WA; pilihan Honor Mini izin di Aturan les; jam jawab/mendadak pengganti di Aturan les; banyak penyelarasan tampilan admin dengan mockup; perbaikan lampiran/papan coret.

**Kontrak sempat bergeser (diperbaiki sebelum push):** Latihan Fokus awalnya menambah fungsi di `contest_store.py` dan pembaca tanggal anggota di `lembaga_store.py`; keduanya masuk sidik `deploy.PROBE_KONTRAK` sehingga `test_release_contract_compatibility.py` merah. Perbaikan d729f292 memindah logika ke `contest_fokus_mulai.py` dan `lembaga_baca.py`; kedua berkas store kembali byte-identik dengan origin, sidik kembali `1bc7c03d`.

**Gate:** CI push `47834798189` dan dispatch `47834911005` hijau (`compatible`/`pair_verified` true). Test terarah lokal per butir (termasuk mutasi guard contoh ≠ soal tersimpan) dan `test_release_contract_compatibility.py` lolos, dijalankan saat load average < 5. **Full suite lokal dijalankan sesudah rilis atas permintaan Pemilik** (7 Des malam, 53 tahap × 25 berkas, serial `nice -n 10`, tiap tahap hanya mulai bila load ≤ 4): 1.325 berkas, **38.264 lolos, 1 gagal, 0 error**, ±85 menit. Satu gagal = test usang `test_admin_http_d.py` (pager memakai 27 akun dengan asumsi 25 baris per halaman; batas jadi 10 di 5b8b15b3); test diperbaiki membaca `admin_anak_baca.BATAS_BARIS`, lolos ulang. Kode aplikasi tidak berubah, jadi image live tetap sah.

**Self-attestation agen:** approval rilis ini ditulis agen atas perintah eksplisit Pemilik ("push dan deploy dan nyalakan sakelar nya", 7 Des), id `ef1cd1248a4f5627d306ac17e5df8533`; approval 327e6421 (`65d0d693…`) diarsipkan sebelum `prepare`. Kit `docs/plan/deploy-rilis-fokus-20261207` = turunan kit panelguru (REV_OLD → 327e6421, kontrak lama 1bc7c03d, membawa `RETENSI_SENSOR`).

**Verifikasi:** `PERSIAPAN_OK`, `LATIHAN_PEMULIHAN_OK` (G1b/G1c/G1c2/G1d), `PELENGKAP_OK` 4 DB, `DRY_RUN_BUNDLE_OK`, `REHEARSAL_ADMIN_C_B_C_OK`, `BACKUP_LOCAL_HASH_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; postcheck lulus penuh (healthy, revisi d729f292, smoke internal tanpa 5xx). Smoke publik `https://jagomat.id`: `/` 200, `/murid/` 303, `/murid/lomba/fokus` 303. Log pascarilis: satu `BrokenPipeError` (klien memutus koneksi), bukan galat aplikasi. Cleanup VPS: 4 direktori sementara dihapus, backup tetap. Situs 503 beberapa menit selama hold.

**Sakelar dinyalakan setelah rilis (izin Pemilik 7 Des):** `lomba_fokus_aktif` = 1 di `pengaturan_les` (`/data/latihan.db`, append-only, oleh "aplikasi-ce izin Pemilik 7 Des"); salinan DB `latihan-pra-sakelar.db` dibuat lebih dulu. Mematikan = tambah baris `0` lewat Aturan les/sakelar, tanpa rollback image.

**Rollback:** sebelum reopen = `pulihkan_bundle.py` dari bundle kit. Sesudah reopen = recovery `faeb8f5b` atau image 327e6421 (kontrak sama) lewat runbook §5, hanya atas keputusan Pemilik; tabel `lomba_sesi_fokus` diabaikan image lama. Approval rilis ini ada di `/opt/osn/rollout-approval.json`; **arsipkan sebelum `prepare` berikutnya**.

## Rilis: keputusan Panel Guru 7 Des (penghargaan Guru bintang, papan coret sesi diagnostik, honor dari aturan admin, Mini di Murid) — LIVE 7 Desember 2026 pagi (327e6421)

**Deploy:** controlled `deploy-v2` memasang **327e6421** (`327e6421382364645182b03b8dc9d35594942117`, digest `sha256:a09413bf…b2e6`) menggantikan **90d26dec**. Recovery **revisi tetap faeb8f5b**, dibangun ulang CI (digest `sha256:265422f1…108c`). **Kontrak TETAP `1bc7c03d…`**, tanpa migrasi skema (`PEMERIKSAAN_SKEMA_OK`); tabel aditif `guru_penghargaan` (latihan.db) dibuat lazy saat admin pertama kali memberi penghargaan. Deployer host tidak diubah (`87854d90…`). Isi (90d26dec..327e6421): Campur dibuang dari Buat tugas; keterangan laci Lainnya HP; "Cara honor dihitung" dari aturan aktif admin; anak Mini Class di tabel Murid; penghargaan Guru bintang (POST `/admin/guru/penghargaan`, lencana di beranda Panel Guru); papan coret di sesi buatan guru (akun anak dan tautan HP `/mulai`), tampil di Tinjau v2/lama; perbaikan security review (dimensi PNG, `max_num_fields`, no-store + CSP sandbox berkas `tugas-*`); 4 test diselaraskan sesi lain.

**Gate:** CI push `47717678793` dan dispatch `47717755642` hijau (`compatible`/`pair_verified` true). Test terarah lokal per butir (termasuk mutasi guard baru) dan `test_release_contract_compatibility.py` 5 lolos. **Full suite lokal TIDAK dijalankan** (dua kali ditolak izin otomatis; kebijakan Pemilik 22 Nov: bukti = test terarah). `uji_kit.py`: 2 gagal + 1 error = tes usang warisan yang sama dengan rilis 90d26dec/5e555d81.

**Self-attestation agen:** approval rilis ini ditulis agen atas perintah eksplisit Pemilik ("push ke repo semua commit dan jalankan deploy", "pakai deploy-v2 ya kerjakan sampai selesai", 7 Des), id `65d0d6934d1f87adeb1c7a7d878d59bc`; approval 90d26dec (`46a86d06…`) diarsipkan sebelum `prepare`. Kit `docs/plan/deploy-rilis-panelguru-20261207` = turunan kit kurikulum (REV_OLD → 90d26dec).

**Gangguan saat jalan:** SSH lokal putus ("Can't assign requested address") tepat setelah `hold-backup` selesai di server (held.json 23:49:24 UTC, backup.json 23:50:00). Proses server sudah selesai; `jalankan-rilis.py hold-backup` diulang (idempoten: `BACKUP_CURRENT_OK_5_FILE_VERIFIED`) lalu lanjut tanpa masalah. Situs 503 ±5 menit (23:49–23:54 UTC).

**Verifikasi:** `PERSIAPAN_OK`, `LATIHAN_PEMULIHAN_OK` (G1b/G1c/G1c2/G1d true), `PELENGKAP_OK` 4 DB, `DRY_RUN_BUNDLE_OK`, `REHEARSAL_ADMIN_C_B_C_OK`, `BACKUP_LOCAL_HASH_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; postcheck lulus penuh (healthy, revisi 327e6421, Traceback/OperationalError/IntegrityError 0, `history_hash_preserved`, `config_restored`, `cron_cek`). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303, `/cek-kemampuan` 200, `/kebijakan-privasi` 200. Cleanup VPS: 4 direktori sementara dihapus, backup tetap.

**Rollback:** sebelum reopen = `pulihkan_bundle.py` dari bundle kit. Sesudah reopen = recovery `faeb8f5b` (digest dari manifest kit) atau image 90d26dec (kontrak sama) lewat runbook §5, hanya atas keputusan Pemilik. Approval rilis ini ada di `/opt/osn/rollout-approval.json`; **arsipkan sebelum `prepare` berikutnya**.

## Rilis: papan Kurikulum (angka soal + cepat) dan kode tagihan disembunyikan — LIVE 6 Desember 2026 siang (90d26dec)

**Deploy:** controlled `deploy-v2` memasang **90d26dec** (`90d26dec485a1c7a767a75ccdfe64a755bb9d8ad`, digest `sha256:58f1f1b1…5d1f`) menggantikan **5e555d81**. Recovery **revisi tetap faeb8f5b**, dibangun ulang CI (digest `sha256:76decf1a…`). **Kontrak TETAP `1bc7c03d…`**, tanpa migrasi skema (`PEMERIKSAAN_SKEMA_OK`). Deployer host tidak diubah (`87854d90…`). Isi (5e555d81..90d26dec): kode tagihan/order mentah disembunyikan di Kotak masuk, jejak Tagihan, daftar tunggu dan anggota Mini Class; papan Kurikulum menghitung variasi hanya untuk kelas yang dibuka + pemanas cache di utas daemon (`kurikulum_panas.py`, `OSN_PANASKAN_KURIKULUM=0` mematikan); kolom Variasi/Dipakai, total kelas, kartu "Soal sudah dibuat"; catatan rilis 5e555d81.

**Build pertama ditolak (benar):** dispatch `47601505278` untuk 986af4f3 gagal `metadata_rilis_ditolak` karena pemanas sempat ditulis di `serve.py`, yang termasuk sidik `deploy.PROBE_KONTRAK`, sehingga kontrak kandidat ≠ recovery. Perbaikan 90d26dec memindah logika ke `kurikulum_panas.py` (serve.py hanya import + satu pemanggilan); sidik semantik identik dengan 5e555d81 (diuji lokal dengan probe yang sama); dispatch `47601979427` hijau, `compatible`/`pair_verified` true. Pelajaran: perubahan `serve.py`/berkas `*store*`/`*schema*` wajib menjalankan `test_release_contract_compatibility.py` sebelum push.

**Reopen berhenti, akses dibuka atas keputusan Pemilik:** `reopen` gagal `bandingkan_baseline` pada `admin-control.db` `sensor_episode` 32→31 dan `sensor_event` 55→53: retensi rutin 30 hari (`sensor_store`, ON DELETE CASCADE) menghapus satu episode yang melewati batas umur saat container kandidat start; tabel lain identik. Situs 503 selama itu. Agen menanyakan Pemilik; pilihan **"Kecualikan retensi sensor"**: kit menambah `RETENSI_SENSOR` (dua tabel itu hanya boleh TURUN), unggah ulang `operations.py` (`UPLOAD_HASH_OK`), lalu `reopen` penuh (semua probe lain tetap) → `LIVE_ADMIN_HEALTHY`. Hold mulai 03:20:43 UTC, akses kembali ±03:33 UTC (**±13 menit 503**, sebagian menunggu keputusan). Kit berikutnya sebaiknya membawa pengecualian ini sejak awal.

**Self-attestation agen:** approval ditulis agen atas perintah eksplisit Pemilik ("push dan deploy ya", 6 Des siang), id `46a86d06742c15263e3e00af57e1a942`; approval 5e555d81 (`df835328…`) diarsipkan sebelum `prepare`. Kit `docs/plan/deploy-rilis-kurikulum-20261206` = turunan kit namaakun (REV_OLD → 5e555d81). `uji_kit.py`: 2 gagal + 1 error = tes usang warisan (sama seperti rilis pagi).

**Verifikasi:** postcheck lulus penuh (healthy, revisi 90d26dec, Traceback/OperationalError/IntegrityError 0, `history_hash_preserved`, `config_restored`, `cron_cek`); log container tanpa "panaskan kurikulum gagal". Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303. Cleanup kit di VPS: 4 direktori sementara dihapus, backup tetap.

**Rollback:** recovery `faeb8f5b` (digest dari manifest kit) atau image 5e555d81 lewat runbook §5, hanya atas keputusan Pemilik.

## Rilis: nama login menggantikan id akun di panel admin + tautan Pembayaran ke Tagihan — LIVE 6 Desember 2026 pagi (5e555d81)

**Deploy:** controlled `deploy-v2` memasang **5e555d81** (`5e555d812a3336de47eb478dc62d28e8b954ffe8`, digest `sha256:9a1fb426…02c3`) menggantikan **fdcba24e**. Recovery **revisi tetap faeb8f5b**, dibangun ulang CI dengan digest baru `sha256:748a9a2f…602b`. **Kontrak TETAP `1bc7c03d…`** (manifest kandidat = recovery = live) sehingga **tanpa migrasi skema**; `migrate` hanya `PEMERIKSAAN_SKEMA_OK`. Deployer host **tidak diubah** (`87854d90…`, `install-deployer` = `DEPLOYER_SUDAH_TERPASANG`, policy = `POLICY_SUDAH_SESUAI`). Isi (5 commit fdcba24e..5e555d81): kolom Oleh/Pelaku/Akun di panel admin memakai nama login lewat modul baru `nama_akun` (id yang akunnya sudah tidak ada = "Akun terhapus (akun_xxxxxxxx)"); baris Pembayaran di Riwayat admin bertaut ke halaman Tagihan; harness mutasi tidak lagi menimpa conftest asli; catatan rilis fdcba24e.

**Self-attestation agen (dicatat terbuka):** approval rilis ini **ditulis oleh agen** (langkah `deploy` kit, id `df83532846b5fa06cb7809d5fcbc2a63`) **atas perintah eksplisit Pemilik** di sesi 6 Des 2026 (pilihan "Agen tulis atas perintah saya"). Approval lama fdcba24e (`a3748813…`) diarsipkan ke `<kit>/approval-consumed-a3748813….json` sebelum `prepare`.

**CI & Kit:** push `47595121185` dan dispatch `47595453356` hijau (`compatible`/`pair_verified` true; Deploy ke VPS skipped). Kit `docs/plan/deploy-rilis-namaakun-20261206` = turunan kit soal-20261205 dengan perubahan `REV_OLD` → fdcba24e (+ docstring); `OLD_CONTRACT` dicocokkan ke `manifest-lama.json`. `PERSIAPAN_OK`, `LATIHAN_PEMULIHAN_OK` (G1b/G1c/G1c2/G1d true), hold **221 detik**, `BACKUP_CURRENT_OK_5_FILE`, `PELENGKAP_OK` 4 DB, `DRY_RUN_BUNDLE_OK`, `REHEARSAL_ADMIN_C_B_C_OK`, `BACKUP_LOCAL_HASH_OK`, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`, cleanup turunan (backup induk tetap). `uji_kit.py` dijalankan: 42 lulus, **3 gagal = tes usang** warisan kit refund2 (kopling riset-konsumen dan `pulihkan-migrasi` yang sengaja dicabut di kit soal) — dicatat sebagai celah kit, bukan klaim lulus penuh.

**Verifikasi:** postcheck lulus penuh (healthy, revisi 5e555d81, galat log 0, `history_hash_preserved`, `config_restored`, `cron_cek`). Smoke publik `https://jagomat.id` dari luar: `/` 200, `/akun` 401, `/murid/` 303, `/cek-kemampuan` 200, `/kebijakan-privasi` 200.

**Rollback:** sebelum reopen = `pulihkan_bundle.py` dari bundle kit `deploy-rilis-namaakun-20261206`. Sesudah reopen = recovery `faeb8f5b` digest `sha256:748a9a2f…`; image fdcba24e juga kompatibel (kontrak sama). Approval rilis ini ada di `/opt/osn/rollout-approval.json`; **arsipkan sebelum `prepare` berikutnya**.

## Rilis: inti soal dipasang lewat `pasang_inti` (pembaca sakelar + pemuat topik wajib di titik masuk) — LIVE 5 Desember 2026 malam (fdcba24e)

**Deploy:** controlled `deploy-v2` memasang **fdcba24e** (`fdcba24eea16b2911a08bc71a60e808d2e0e97d4`, digest `sha256:1ba4b898…3806`) menggantikan **09e7c242**. Recovery **revisi tetap faeb8f5b**, dibangun ulang CI dengan digest baru `sha256:0679bf44…a650`. **Kontrak TETAP `1bc7c03d…` pada ketiga image** (dibuktikan `PROBE_KONTRAK` di VPS: kandidat, recovery, image live) sehingga **tanpa migrasi skema**; langkah `migrate` kit hanya `PEMERIKSAAN_SKEMA_OK` (`PROBE_SKEMA` deployer pada salinan segar data live, tanpa tulis). Deployer host **tidak diubah** (`87854d90…` = `scripts/deploy.py` HEAD). Isi (14 commit 09e7c242..fdcba24e): `topik_pemuat` → **`pasang_inti`** memasang pembaca sakelar dan pemuat topik cek-blueprint di titik masuk; `sakelar_port.aktif` **fail-loud** bila pembaca belum dipasang (tanpa fallback env diam-diam); `domain_sidik` pindah ke inti (`generator`); tiga pancingan blueprint dirapikan; tes titik masuk baru.

**Self-attestation agen (dicatat terbuka):** approval rilis ini **ditulis oleh agen** (`operations.py` langkah `deploy`, id `a3748813aba841f9e7ed99f58dc6b9d0`, `issued` 21:05:33, TTL 600 dtk, `backup_pair` = nama kit, `writes_held`/`maintenance_paused` true) **atas perintah eksplisit Pemilik** di sesi 5 Des 2026 (pilihan "Anda tulis atas perintah saya"). Artinya gerbang approval di sini adalah **attestasi agen + izin Pemilik di chat**, bukan berkas yang ditulis tangan Pemilik; receipt sekali pakai `.approval-consumed-a3748813….json` ada di `/opt/osn`. Approval lama 09e7c242 (`a6776e65…`) diarsipkan ke `<kit>/approval-consumed-a6776e65….json` sebelum `prepare`.

**CI & Kit:** push `47525542036` dan dispatch `47525643982` hijau (`compatible`/`pair_verified` true; job `pasang`/Deploy ke VPS skipped). Kit lokal/host `docs/plan/deploy-rilis-soal-20261205` (turunan kit refund2, disesuaikan: kopling `riset-konsumen.db` dicabut karena berkasnya sudah dihapus dari volume 5 Des sore, `migrate` jadi pemeriksaan, G1d memakai deployer terpasang bukan `9e41e9b8`, shim `import pasang_inti` di depan setiap probe sandbox/`docker exec`). `PERSIAPAN_OK` (≈40 probe + dry-reopen lulus pada kandidat dan recovery), `LATIHAN_PEMULIHAN_OK` (G1b/G1c/G1c2/G1d), hold `21:03:25–21:08:26` (**301 detik**), `BACKUP_CURRENT_OK_5_FILE`, `PELENGKAP_OK` 4 DB non-bundle, `DRY_RUN_BUNDLE_OK`, `REHEARSAL_ADMIN_C_B_C_OK`, backup tersalin lokal + hash cocok (`BACKUP_LOCAL_HASH_OK`), `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`, cleanup 4 folder turunan (backup induk tetap).

**Dua kegagalan saat jalan (dan perbaikannya):** (1) `hold-backup` pertama berhenti di `no_writer` — `fuser` masih menyertakan `riset-konsumen.db` yang sudah tidak ada sehingga stderr tidak kosong; situs sudah tertahan + container sudah berhenti, diperbaiki dengan mencabut berkas itu dari daftar lalu `hold-backup` diulang (resume dari `held.json`, backup belum dibuat). (2) `reopen` pertama berhenti di `PROBE_BLUEPRINT_LIVE` (`template blueprint tanpa topik pemilik`) karena `docker exec` menjalankan proses baru yang tidak mengimpor `pasang_inti`; probe diberi shim, `reopen` diulang → `LIVE_ADMIN_HEALTHY`. Durasi tertahan total ≈ 5 menit (rencana 3–4 menit). Postcheck pertama juga gagal karena sebab (2) di `postcheck.py`; setelah shim, postcheck lulus penuh.

**Verifikasi:** postcheck lulus (container healthy, revisi fdcba24e, `blueprint_hidup`, `drop_tahap_c_v5`, `penugasan_7a2_pk_komposit`, `pendamping_identik_rute_tak_dikenal`, galat log `Traceback`/`OperationalError`/`IntegrityError` = 0, `history_hash_preserved`, `config_restored`, `cron_cek` true). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303; `/cek-kemampuan`, `/paket-coba`, `/contoh-peta-kemampuan`, `/kebijakan-privasi`, `/daftar?jalur=cek`, `/daftar?peran=guru` 200. Bukti test = probe rilis + latihan kit + CI pair; `uji_kit.py` **tidak dijalankan ulang** untuk kit ini (kit turunan dengan perubahan langkah `migrate`/riset) — dicatat sebagai celah, bukan klaim lulus.

**Rollback:** sebelum reopen = `pulihkan_bundle.py` dari bundle kit (`deploy-rilis-soal-20261205`). Sesudah reopen = recovery `faeb8f5b` digest `sha256:0679bf44…`; image 09e7c242 juga kompatibel (kontrak sama, tanpa migrasi). Approval rilis ini ada di `/opt/osn/rollout-approval.json`; **arsipkan sebelum `prepare` berikutnya**.

## Rilis: refund disederhanakan (Paket Belajar hanya catatan uang), refund Peta nominal sebagian, sandi awal guru dibuat sistem, sandi admin di Aturan les, K3 Riset konsumen dicabut, ganti deployer — LIVE 5 Desember 2026 sore (09e7c242)

**Deploy:** controlled `deploy-v2` mode **migrasi** memasang **09e7c242** (`09e7c242006957f02ff2fbb30df05b80fee3c907`, digest `sha256:af619ce6…1877`) dengan recovery baru **faeb8f5b** (`recovery-refund2-20261205` = 0f57404d live + K3 tahap 1/2 + berkas lapisan data `admin_store_core`, `schema_harian_langganan`, `harian_langganan_store`, `harian_langganan_dasar`, `schema_refund_nominal`, `schema_pengembalian_kelas` byte-identik main; digest `sha256:65ab1ce5…3478`), menggantikan 0f57404d. **Kontrak bergeser** `847bbd1d…` → `1bc7c03d…`; kandidat = recovery. **Deployer host diganti** `9e41e9b8…` → `87854d90…` (langkah `install-deployer` setelah arsip approval dan sebelum policy/prepare; deployer lama memprobe `research_store` yang sudah tidak ada di kedua image). **Migrasi aditif** `nominal_refund` dan `pengembalian_kelas` (admin-control.db, append-only, tanpa bump `user_version`) di dalam hold setelah backup terverifikasi dan tersalin lokal (`MIGRASI_NOMINAL_PENGEMBALIAN_OK`; `sebelum` [false, false], idempoten, integrity + FK bersih, 0 baris). `harian_refund` (latihan.db) dibuat lazy oleh kandidat. Policy root diperbarui (recovery faeb8f5b, kontrak 1bc7c03d, deployer 87854d90, `enabled` tetap false). Approval 0f57404d (`f6866c02…`) diarsipkan sebelum `install-deployer`.

**riset-konsumen.db tidak disentuh:** berkas tetap di volume (90.112 byte, mtime 20 Nov, sha `97859f82…` sama dengan hash mentah saat hold; `reopen` mencocokkan ulang). Container baru tidak lagi menerima `RISET_BERKAS_DB`. Backup terpisah `riset-separate.db` ada di bundle kit. Penghapusan berkas itu tetap operasi terpisah berizin.

**CI & Kit:** push `47510118166` hijau; dispatch `47510132813` hijau (`compatible`/`pair_verified` true). Kit lokal `docs/plan/deploy-rilis-refund2-20261205` (turunan kit admin: REV_OLD 0f57404d, OLD_CONTRACT 847bbd1d, G1d image 0f57404d + recovery 8ff6e732 dengan deployer lama; `migrate`/`pulihkan-migrasi` dari kit refund 4 Des; `install-deployer` + `restore-deployer`; `prepare` menjalankan PROBE_SKEMA deployer baru terhadap container lama). `uji_kit.py` 45/45 (simulasi `UJI_MESIN` 09e7c242, `UJI_LAMA` f30cbe31). `PERSIAPAN_OK`, latihan G1b/G1c/G1c2/G1d lulus. Hold: backup 5 berkas + riset, pelengkap 4, dry-run bundle, rehearsal C–B–C, hash lokal cocok, migrasi, deploy exit 0, `LIVE_ADMIN_HEALTHY`; cleanup 4 folder, backup induk tetap.

**Verifikasi:** postcheck lulus (container healthy, revisi 09e7c242, `nominal_pengembalian_valid`, `harian_refund_absen_atau_sah`, galat log nol, histori hash utuh, config pulih). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303. Test deployer/probe/kontrak lokal: 476 + 154 + 5 lolos. Bukti test fitur = test terarah lokal per batch; full suite tidak dijalankan (keputusan Pemilik). Merah pra-ada yang dicatat di rilis 0f57404d (`test_design_roles`, `test_type_scale`, `test_batas_soal` ×2, `test_harga_rilis_mutation[probe-image-tanpa-foreign-key-check]`, refund 400≠409) sudah hijau di 3b16c62c/0685fae6; test hierarki Hari ini (regex grup Sistem) diperbaiki di 6e9adc0c.

## Catatan rilis: migrasi aditif `pengembalian_kelas` (dirilis 5 Des 2026, 09e7c242)

- **Skema:** tabel `pengembalian_kelas` (append-only, namespace `pengembalian_*`, tanpa bump `user_version`) dipasang lewat migrator operator `mesin/pengembalian_kelas_migrasi.py --database <admin-control.db>` (exit 2 bila ledger kelas belum terpasang). Probe `PROBE_PENGEMBALIAN_SKEMA` ikut `PROBE_SKEMA`; blok `PROBE_IMAGE` memasang tabel di container sintetis dan melewati image lama tanpa modul. Dimigrasi di produksi dalam hold rilis 09e7c242 (recovery faeb8f5b), setelah backup dan rehearsal. DDL final tanpa kolom snapshot (refund Paket Belajar hanya catatan uang, adaa0657).

## K3 tahap 2: store Riset konsumen dicabut (dirilis 5 Des 2026, 09e7c242)

- **Isi:** modul `research_store.py`, `research_schema.py`, `research_instrument.py`, dan `research_backup.py` dihapus beserta sambungannya: `serve.py`, `berkas_data.py`, `admin_maintenance.py` (retensi riset), `launch_preview.py`, env `RISET_BERKAS_DB` di Dockerfile dan `ENV_TETAP`, probe riset di `scripts/deploy.py`, cek riset di `scripts/verify_release_image.py`, serta `operational_backup.py` dan `backup_harian.py` yang tidak lagi mewajibkan riset. `jurnal_wal` dipertahankan. Halaman publik `/riset` tidak berubah.
- **Skema:** tanpa migrasi. Kode ini tidak membuat, membaca, atau menghapus `riset-konsumen.db`. Berkas sisa di volume produksi **dihapus 5 Des 2026 sore** atas izin Pemilik (berkas + `-wal`/`-shm` kosong; tidak ada proses yang membukanya). Sebelumnya `backup_harian.py` host diganti ke versi repo (sha `21b05cfd…`, tanpa riset di `WAJIB`; cadangan `backup_harian.py.bak-20261205`) dan diuji ke folder sementara (`status ok`, 9 DB, `--validasi` lulus). Salinan terakhir yang tersisa: bundle harian `20261204-214501` (VPS, retensi 14 hari, dan off-site R2 30 hari), `riset-separate.db` di kit rilis refund2 (VPS) dan salinan lokalnya; ketiganya `integrity_check` ok.
- **Backup:** bundle baru tidak memuat `riset-separate.db`. Bundle lama yang memuatnya tetap diterima dan ditandai `riset_lama_diabaikan`; integritas dan mode privat tetap diperiksa, isinya tidak dibaca.
- **Rollback:** image tahap 1 tetap bisa dipakai pada volume yang masih memuat `riset-konsumen.db` maupun yang tidak. Probe baru tidak membutuhkan berkas itu (diuji di `test_deployer.py`). Pada rilis 09e7c242, rehearsal C–B–C dan PROBE_SKEMA kedua image berjalan di VPS terhadap salinan volume yang masih memuat berkas itu.
- **Pin:** `recovery_revision` faeb8f5b dan `recovery_contract` 1bc7c03d (09e7c242).
- **Deployer host:** diganti ke `87854d90…` (tanpa `research_store`) sebelum `prepare` rilis 09e7c242; cadangan `9e41e9b8…` disimpan.

## Rilis: audit visual admin 21 menu ikut mockup "Admin Jagomat baru" (Hari ini lima grup + Sudah saya hubungi, Kesiapan layanan, Harga, Sakelar, Ketersediaan, Penempatan Sesi N/T, dll.) — LIVE 4 Desember 2026 malam (0f57404d)

**Deploy:** controlled `deploy-v2` mode **migrasi** memasang **0f57404d** (`0f57404dc894072d0912325c201e538f66a09787`, digest `sha256:4a2bc9d3…f9cf`) menggantikan 5e00a842. Recovery **tetap revisi 8ff6e732**, dibangun ulang CI dengan digest baru `sha256:f85e81d2…4789` (bukan `0f090055…` rilis sebelumnya). **Kontrak tetap** `847bbd1d…`; **tanpa migrasi skema** (`refund_*` sudah live; `migrate` hanya pemeriksaan, `PEMERIKSAAN_SKEMA_OK`). Deployer `9e41e9b8…` dan `PENDAMPING_AKTIF=0` tetap; policy root sudah sesuai. Isi (UI admin + baca-saja, jalur Normal; 23 commit 1575ccad..0f57404d): seluruh 21 menu admin diselaraskan dengan mockup, termasuk Hari ini lima grup dengan tombol "Sudah saya hubungi" (token tinjauan + CSRF, guard dikunci test mutasi), Kesiapan layanan dan syarat QRIS tertutup, kartu rekening ganda di Sakelar dihapus (`/admin/harga#rekening`), teks deposit dan tagihan bersih Harga di lipatan Ubah, togel Profil guru dengan sandi ulang, kolom Sesi N/T + chip habis ≤ 7 hari di Peserta paket aktif (query baca-saja), dan Setujui/Tolak usulan dari kartu "Perlu keputusan" Ketersediaan. Approval 5e00a842 (`8e902dda…`) diarsipkan sebelum `prepare`.

**CI & Kit:** push `47360063532` hijau; dispatch `47360224138` hijau (`compatible`/`pair_verified` true). Kit lokal `docs/plan/deploy-rilis-admin-20261204` (turunan kit refund, bentuk `migrate`/`pulihkan-migrasi` tanpa tulis dari kit murid: REV_OLD 5e00a842, OLD_CONTRACT 847bbd1d, G1d image 5e00a842 + recovery 8ff6e732); `uji_kit.py` 42/42 (simulasi `UJI_MESIN` 0f57404d, `UJI_LAMA` f30cbe31; probe pemeriksaan pada data ber-`refund_*` tidak mengubah hash DB). Percobaan `prepare` pertama berhenti tertutup karena OLD_CONTRACT kit masih 3c47d58b (produksi tidak berubah); diperbaiki, unggah ulang, lalu `PERSIAPAN_OK`, latihan G1b/G1c/G1c2/G1d lulus. Hold: backup 5 berkas + riset, pelengkap 4, dry-run bundle, rehearsal C–B–C, hash lokal cocok, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; cleanup 4 folder, backup induk tetap.

**Verifikasi:** postcheck lulus (container healthy, revisi 0f57404d, `refund_schema_valid`, galat log nol, histori hash utuh, config pulih). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`. Bukti test = test terarah lokal per batch (berkas admin tersentuh + pemanggil, termasuk test guard/mutasi baru); full suite tidak dijalankan (keputusan Pemilik). **Merah pra-ada** (juga merah di base 5f44b04c, bukan dari batch ini, belum diperbaiki): `test_design_roles::test_aksen_terang_bukan_teks_kecuali_tercatat`, `test_type_scale` (guru_v2_style), `test_batas_soal` ×2, `test_harga_rilis_mutation[probe-image-tanpa-foreign-key-check]` (guard rilis), dan refund 400≠409 di `test_admin_transfer_verifikasi.py`.

**Rollback:** sebelum reopen = restore bundle + pasangan lama; sesudah reopen = recovery `8ff6e732` digest `sha256:f85e81d2…`. Image 5e00a842 kompatibel data (kontrak sama, tanpa migrasi). Approval rilis ini (`f6866c02…`) ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Rilis: dropdown A+B (gaya dasar select, pil/kartu radio, slot jadwal pil, grid ketuk jadwal tetap, Ketersediaan v2 ikut mockup) + alasan refund "Lainnya" tulis sendiri (K5) — LIVE 4 Desember 2026 siang (5e00a842)

**Deploy:** controlled `deploy-v2` mode **migrasi** memasang **5e00a842** (`5e00a842477531afe5658d53e127f0c253cc22d3`, digest `sha256:cbd643f2…ccda7`) dengan recovery baru **8ff6e732** (`recovery-refund-20261204` = recovery lama + dua berkas lapisan data refund `schema_refund.py`/`pesanan_refund_alasan.py` byte-identik main; digest `sha256:0f090055…dba08`), menggantikan 125edd9c. **Kontrak bergeser** `3c47d58b…` → `847bbd1d…`; kandidat = recovery. **Migrasi aditif** `refund_alasan` (tabel append-only + trigger, namespace terpisah, tanpa bump `user_version`) dijalankan di dalam hold setelah backup terverifikasi dan tersalin lokal (`MIGRASI_REFUND_OK`; `sebelum` false, idempoten, integrity + FK bersih, 0 baris). Deployer `9e41e9b8…` (host) dan `PENDAMPING_AKTIF=0` tetap; deployer host tidak menjalankan `PROBE_REFUND_SKEMA` (hanya ada di `scripts/deploy.py` main) — sengaja, ganti deployer perlu persetujuan tersendiri. Policy root diperbarui (recovery 8ff6e732, kontrak 847bbd1d, `enabled` tetap false). Isi: Ketersediaan v2 ikut mockup (b53cf254), gaya dasar `<select>` di semua bingkai (2393a975), komponen `kontrol_pil` pil/kartu radio + payload bawaan setara select (ae1eb837, ca6b06d7), dropdown pendek admin (b6bc66d4) dan guru (789ee80c) jadi pil/kartu radio, slot jadwal sebagai pil dengan chip hampir habis (2c607f1b), grid ketuk per jam di editor jadwal tetap (d9ec4e91), alasan refund "Lainnya" wajib ditulis sendiri 3–200 karakter tanpa email/telepon (b647d7b2). Approval 125edd9c (`1e6e7aae…`) diarsipkan sebelum `prepare`.

**CI & Kit:** push `47277507728` hijau; dispatch `47277730900` hijau (`compatible`/`pair_verified` true). Kit lokal `docs/plan/deploy-rilis-refund-20261204` (turunan kit murid: REV_OLD 125edd9c, OLD_CONTRACT 3c47d58b, G1d image 125edd9c + recovery lama, langkah `migrate` + `pulihkan-migrasi`, rehearsal/postcheck memeriksa `schema_refund`); `uji_kit.py` 42/42 (termasuk simulasi `PROBE_MIGRASI` pada data tanpa `refund_*`). `PERSIAPAN_OK`, latihan G1b/G1c/G1c2/G1d lulus. Hold: backup 5 berkas + riset, pelengkap 4, dry-run bundle, rehearsal C–B–C, hash lokal cocok, migrasi refund, deploy exit 0, `LIVE_ADMIN_HEALTHY`; cleanup 4 folder, backup induk tetap.

**Verifikasi:** postcheck lulus (container healthy, revisi 5e00a842, `refund_schema_valid`, galat log nol, histori hash utuh, config pulih). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`. Bukti test = test terarah lokal per fase (berkas pil/slot/grid/form tersentuh + pemanggil), berkas refund (97 lulus termasuk 9 mutasi + kontrol), 118 test terarah di pohon recovery, test kontrak/shard (6 lulus); full suite tidak dijalankan (keputusan Pemilik).

**Rollback:** sebelum reopen = restore bundle + pasangan lama; sesudah reopen = recovery `8ff6e732` (`sha256:0f090055…`; memuat lapisan data refund, tanpa UI dropdown baru). Image 125edd9c mengabaikan tabel `refund_alasan` (tidak membacanya), tetapi bila dipakai admin tidak bisa mencatat alasan "Lainnya"; pulihkan bundle pra-migrasi hanya atas keputusan Pemilik. Approval rilis ini ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Rilis: Ruang Anak & Halaman Orang Tua selaras mockup (lebar kolom orang tua, topbar bertumpuk, urutan beranda tanpa les, kartu Latihan untukmu/Belajar bareng guru) — LIVE 4 Desember 2026 siang (125edd9c)

**Deploy:** controlled `deploy-v2` mode **migrasi** memasang **125edd9c** (`125edd9c4262edfe57e8240ae54e1436ba799fa9`, digest `sha256:d79edf99…8978`) menggantikan 47502613. Recovery **tetap revisi 6006dcd3**, tetapi dibangun ulang oleh CI dengan digest baru `sha256:23628160…8e62` (bukan `40a5f37d…` rilis sebelumnya). **Kontrak tetap** `3c47d58b…`; tanpa migrasi skema. Deployer `9e41e9b8…` dan `PENDAMPING_AKTIF=0` tetap; policy root diperbarui (recovery 6006dcd3, kontrak 3c47d58b, `enabled` tetap false). Isi (UI saja, jalur Normal): kolom halaman orang tua selebar beranda, topbar "Halaman orang tua" + "← Kembali" (jalur tautan: "Nama · Kelas N"), kartu Laporan kosong rata kiri, kartu "Belajar bareng guru" berikon dan "Latihan untukmu" tanpa maskot kedua (6ca2d47c); beranda tanpa les menaruh tugas/latihan dari guru di atas kartu ajakan (67c02a9e); topbar beranda tanpa les "Nama · Kelas N" di atas Keluar, Peta di atas promo (2b9e286c); sub-halaman Peta "← Kembali" dan komentar CSS yang memerahkan test larangan kata "Slot" (125edd9c). Approval 47502613 (`2979354b…`) diarsipkan sebelum `prepare`.

**CI & Kit:** push `47263855423` hijau; dispatch `47263955986` hijau (`compatible`/`pair_verified` true). Kit lokal `docs/plan/deploy-rilis-murid-20261204` (turunan kit lomba4: REV_OLD 47502613, OLD_CONTRACT 3c47d58b, G1d image 47502613 + recovery 6006dcd3); `uji_kit.py` 41/41 (simulasi `UJI_MESIN` 125edd9c, `UJI_LAMA` f30cbe31). `PERSIAPAN_OK`, latihan G1b/G1c/G1c2/G1d lulus. Hold: backup 5 berkas + riset, pelengkap 4, dry-run bundle, rehearsal C–B–C, hash lokal cocok, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; cleanup 4 folder, backup induk tetap.

**Verifikasi:** postcheck lulus (container healthy, revisi 125edd9c, galat log nol, histori hash utuh, config pulih). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`. Bukti test = test terarah lokal: 66 berkas beranda/murid + shell (2057 lulus) dan berkas orang tua/Peta/tautan WA (821 lulus + 3 merah yang lalu diperbaiki di 125edd9c; 4 berkas terdampak dijalankan ulang, 64 lulus); full suite tidak dijalankan (keputusan Pemilik).

**Rollback:** sebelum reopen = restore bundle + pasangan lama; sesudah reopen = recovery `6006dcd3` digest `sha256:23628160…`. Image 47502613 kompatibel data (kontrak sama, tanpa migrasi). Approval rilis ini ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Rilis: Lomba sisa terbuka (token form, cek guru_akses di transaksi tulis, sesi event lama tidak dilanjutkan, form Atur di HP) + riwayat murid "Lihat hasil" — LIVE 4 Desember 2026 siang (47502613)

**Deploy:** controlled `deploy-v2` mode **migrasi** memasang **47502613** (`47502613b5db4d242114f6d2a8ac620c3ed7d173`, digest `sha256:4f8e5169…ab11`) dengan recovery baru **6006dcd3** (`recovery-lomba2-20261204` = fdc22e8d + cherry-pick 7 commit Lomba 5a967cea..d4519fce, tanpa fix murid; digest `sha256:40a5f37d…7d91`), menggantikan 96adf691. **Kontrak bergeser** `1beff16a…` → `3c47d58b…` (contest_store, 67037f46); kandidat = recovery. Tanpa migrasi skema baru. Deployer `9e41e9b8…` dan `PENDAMPING_AKTIF=0` tetap; policy root diperbarui (recovery 6006dcd3, kontrak 3c47d58b, `enabled` tetap false). Isi: Lomba (sesi aplikasi-54) POST pengaturan Mode Lomba wajib token form (5a967cea), cek `guru_akses` Tugaskan/Catat hasil di transaksi tulis yang sama (8ae11b50, 9493ffc6), halaman Latihan guru lama hanya memuat sesi event penugasan (1871690b), sesi berjalan event lama dikumpulkan saat Mulai di event baru (67037f46), form Atur panel guru bertumpuk di HP (632d8f8d); riwayat beranda murid (sesi aplikasi-a5): sesi non-tugas yang sudah diperiksa tidak menawarkan "Lihat hasil" kosong (dbb60c6c) dan sesi tugas guru yang direview tetap punya "Lihat hasil" (6259ac10). Sakelar `lomba_unggah_aktif` sudah hidup sejak 4 Des pagi (dinyalakan terpisah, bukan oleh rilis ini). Approval 96adf691 diarsipkan sebelum `prepare`.

**CI & Kit:** push `47251871682` hijau; dispatch `47251963602` hijau (`compatible`/`pair_verified` true). Kit lokal `docs/plan/deploy-rilis-lomba4-20261204` (turunan kit lomba3: REV_OLD 96adf691, OLD_CONTRACT 1beff16a, G1d image 96adf691 + recovery fdc22e8d); `uji_kit.py` 41/41 (simulasi `UJI_MESIN` 47502613, `UJI_LAMA` f30cbe31). `PERSIAPAN_OK`, latihan G1b/G1c/G1c2/G1d lulus. Hold: backup 5 berkas + riset, pelengkap, dry-run bundle, rehearsal C–B–C, hash lokal cocok, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; cleanup 4 folder, backup induk tetap.

**Verifikasi:** postcheck lulus (container healthy, revisi 47502613, galat log nol, histori hash utuh, config pulih, cek Lomba tetap lulus). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`, `/contoh-laporan-perkembangan` 200. Bukti test = 93 berkas test tersentuh + pemanggil pada arsip SHA beku 6259ac10 (2371 lulus), 46 berkas di recovery 6006dcd3 (1357 lulus), anchor koleksi recovery 37294 nodeid; full suite tidak dijalankan (keputusan Pemilik).

**Rollback:** sebelum reopen = restore bundle + pasangan lama; sesudah reopen = recovery `6006dcd3` (`sha256:40a5f37d…`; tanpa fix riwayat murid). Image 96adf691/fdc22e8d kompatibel data (tanpa migrasi baru), tetapi tidak memuat perilaku 67037f46. Approval rilis ini ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Rilis: Lomba T4b (multi-event, "Tidak ikut", keterangan event, isian per event, kartu WA ortu) + Laporan Perkembangan Ruang Kerja + Panel Guru Latihan & Diagnosis / Tinjau sesi v2 — LIVE 4 Desember 2026 pagi (96adf691)

**Deploy:** controlled `deploy-v2` mode **migrasi** memasang **96adf691** (`96adf691aa579a7d4cc463913b0acd67888900a8`, digest `sha256:93fa0a02…a918`) dengan recovery baru **fdc22e8d** (`recovery-lomba-20261204` = 40779017 (kode live 453d12a6) + cherry-pick 13 commit Lomba T4b 5cf53b10..41e245e8 + 57c5dc6b + cdcb2dc5, tanpa UI Laporan/Panel Guru; digest `sha256:8f72a52f…17f1`), menggantikan 453d12a6. **Kontrak bergeser** `c91a4d80…` → `1beff16a…` (schema_lomba.perlebar_hasil_resmi, lomba_event.keterangan, admin_lomba_store, contest_store, contest_assignment_store); kandidat = recovery. Deployer `9e41e9b8…` dan `PENDAMPING_AKTIF=0` tetap; policy root diperbarui (recovery fdc22e8d, kontrak 1beff16a, `enabled` tetap false). Migrasi kecil saat start kandidat: `lomba_hasil_resmi` dibangun ulang (CHECK + `tidak_ikut`, id/isi sama, foreign_key_check) dan `lomba_event` ADD COLUMN `keterangan`; DB contoh lomba ADD COLUMN `format_lomba` lazy. Isi: Lomba T4b A–H (sesi aplikasi-54) + fix angka anak/kartu ortu per event terpilih (41e245e8), Laporan Perkembangan mengikuti mockup Ruang Kerja (3dd00547, 0542d0c2; teks templat baru disetujui tayang oleh pengguna 4 Des), Panel Guru tab Latihan & Diagnosis, daftar Murid, Tinjau sesi v2, buang Diagnostik baku (89571fb1, 67ff5ac8, 1c89823b, 1552182a), token skala font Akun siap (57c5dc6b), test tab Perkembangan pasca-Pendamping (cdcb2dc5). Sakelar `lomba_unggah_aktif` TIDAK dinyalakan oleh rilis ini.

**Dua percobaan gagal sebelum LIVE (akses dipulihkan, DB live tidak ditulis):** kandidat f88f2369 dan 1ecf6752 berhenti di `rehearse` karena validator `admin_backup.rehearsal_bundle` membandingkan tuple `SELECT *` sehingga kolom ADD COLUMN dianggap "state belajar/privat berubah". `drive.py abort` = `ABORT_REOPENED` dua kali (hold ±5 menit tiap kali), smoke publik normal, container 453d12a6 tetap healthy. Perbaikan 1ecf6752 + 96adf691: pembanding memproyeksikan baris ke kolom awal (nilai/baris/kolom/tabel hilang tetap terdeteksi; test regresi + mutasi), lalu validator diverifikasi pada salinan folder validasi di VPS (sandbox tanpa jaringan) sebelum hold ketiga. Kit gagal: `deploy-rilis-lomba-20261204`, `deploy-rilis-lomba2-20261204` (turunan dihapus, bundle disimpan).

**CI & Kit:** push f88f2369 `47232909378`, 1ecf6752, 96adf691 `47246421955` hijau; dispatch akhir `47246534308` hijau (`compatible`/`pair_verified` true). Kit lokal `docs/plan/deploy-rilis-lomba3-20261204` (turunan kit selisih: REV_OLD 453d12a6, G1d image 453d12a6 + recovery 0ea360c4, postcheck + cek migrasi Lomba); `uji_kit.py` 41/41 (dengan simulasi `UJI_MESIN` f88f2369, `UJI_LAMA` f30cbe31). `PERSIAPAN_OK`, latihan G1b/G1c/G1c2/G1d lulus. Hold: backup 5 berkas + riset, pelengkap 4 berkas, dry-run bundle, rehearsal C–B–C, hash lokal cocok, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; cleanup 4 folder, backup induk tetap. Approval 453d12a6 diarsipkan sebelum `prepare` percobaan pertama.

**Verifikasi:** postcheck lulus (container healthy, revisi 96adf691, galat log nol, histori hash utuh, config pulih, `lomba_hasil_resmi` memuat `tidak_ikut`, `lomba_event.keterangan` ada, FK bersih). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`, `/contoh-laporan-perkembangan` 200. Bukti test = 105 berkas test tersentuh + pemanggil + skema/migrasi/rilis pada arsip SHA beku 41e245e8 (3240 lulus; 2 kegagalan `test_release_image` khusus arsip tanpa `.git`, lulus di repo), 45 berkas di recovery (1398 lulus), 15 berkas test backup untuk fix validator; full suite tidak dijalankan (keputusan Pemilik).

**Rollback:** sebelum reopen = restore bundle + pasangan lama; sesudah reopen = recovery `fdc22e8d` (`sha256:8f72a52f…`; menyaring "Tidak ikut" dari anak/ortu, tanpa UI Laporan/Panel Guru baru). Image lama 453d12a6/0ea360c4 tidak menyaring `tidak_ikut` dan menutup event dengan isian selain 2/5: pulihkan bundle pra-migrasi bila rollback ke sana. Approval rilis ini ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Rilis: selisih akhir Panel Guru v2 vs mockup (jumlah soal 5–30, Kompetensi, Simpan draf, serah terima lima bagian, pratinjau Laporan Perkembangan) — LIVE 3 Desember 2026 malam (453d12a6)

**Deploy:** controlled `deploy-v2` mode **migrasi** memasang **453d12a6** (`453d12a68f13d3ddc5142772a92db1a216bf4bd7`, digest `sha256:f31c462b…c6ce`) dengan recovery tetap **0ea360c4** (digest build ulang `sha256:edfa3967…f589`; rollback memakai digest manifest ini), menggantikan 37755605. Kontrak kandidat = recovery = `c91a4d80…` (tidak bergeser; skema, deployer `9e41e9b8…` dan `PENDAMPING_AKTIF=0` tetap; policy sudah sesuai). Isi: selisih kecil Panel Guru v2 (jumlah soal 5/8/10/15/20/30, sapaan pengganti "kamu", murid aktif per jenis, meta Peta dan catatan akhir), "Lihat Laporan Perkembangan" di Catatan akhir paket (pratinjau baca-saja, hanya cek ulang paket yang sama), ringkasan serah terima lima bagian tanpa skema, Kompetensi di Buat tugas, Simpan draf tugas per perangkat + baris Draf/Lanjutkan dan chip Draf, serta perbaikan Ruang Anak/halaman orang tua dari sesi lain (7d77e127, 9aa051f8, 0c875676, 49142095). Approval 37755605 diarsipkan sebelum `prepare`.

**CI & Kit:** push `47125505199` hijau; dispatch `47125566482` hijau (`compatible`/`pair_verified` true). Kit lokal `docs/plan/deploy-rilis-selisih-20261203`, diturunkan dari kit temuan (hanya fakta live 37755605/c91a4d80, kit lama, dan teks); `uji_kit.py` 41/41 lulus dengan simulasi migrasi (`UJI_MESIN` arsip 453d12a6, `UJI_LAMA` f30cbe31). `PERSIAPAN_OK`, latihan G1b/G1c/G1c2/G1d lulus (termasuk image 37755605 dan recovery 0ea360c4). Hold: backup 5 berkas + riset, pelengkap 4 berkas, dry-run bundle, rehearsal C–B–C, hash lokal cocok, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; cleanup 4 folder, backup induk tetap.

**Verifikasi:** postcheck lulus (container healthy, revisi 453d12a6, galat log nol, histori hash utuh, config pulih). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`. Bukti test = 30 berkas test yang disentuh rilis + caller terkait pada arsip SHA exact, satu berkas per perintah (680 lulus, 0 gagal); full suite tidak dijalankan (keputusan Pemilik).

**Rollback:** sebelum reopen = restore bundle + pasangan lama; sesudah reopen = recovery `0ea360c4` (`sha256:edfa3967…`). Approval rilis ini ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Rilis: temuan uji DOC 3 Des (F1–F6) dan follow-up — LIVE 3 Desember 2026 malam (37755605)

**Deploy:** controlled `deploy-v2` mode **migrasi** memasang **37755605** (`3775560566e4ef22ee50d2f870754cb13cc9aa61`, digest `sha256:bb48c2b4…0843`) dengan recovery tetap **0ea360c4** (digest build ulang `sha256:d14b13db…1855`; rollback memakai digest manifest ini), menggantikan 65e319d8. Kontrak kandidat = recovery = `c91a4d80…` (tidak bergeser; skema, deployer `9e41e9b8…` dan `PENDAMPING_AKTIF=0` tetap; policy sudah sesuai). Isi: tautan Penempatan admin ke detail order (F2), kelas saran anak gratis tanpa radio (F5/D3), langkah Kelas bercentang bila paket aktif (F1/D1), paket kelas lunas = Latihan Harian tanpa batas termasuk kartu status "Tanpa batas lewat paket kelas" (F3/D2), tombol Pilih kelompok/jadwal untuk paket lunas belum ditempatkan dan kabar "belum ada kelompok" di `/murid/paket` (F4), PDF Peta setara laporan web v3/v4 dengan halaman mengalir, pulau dibungkus, dan font merek tersemat (F6/D4), serta "N% dikuasai" hanya untuk kelas cek yang sama. Approval 65e319d8 diarsipkan sebelum `prepare`.

**CI &amp; Kit:** push `47109568220` hijau; dispatch `47109677849` hijau (`compatible`/`pair_verified` true). Kit lokal `docs/plan/deploy-rilis-temuan-20261203`, diturunkan dari kit lembaga (hanya fakta live 65e319d8/c91a4d80, kit lama, dan teks); `uji_kit.py` 41 test OK. `PERSIAPAN_OK`, latihan G1b/G1c/G1c2/G1d lulus (termasuk image 65e319d8 dan recovery 0ea360c4). Hold: backup 5 berkas + riset, pelengkap 4 berkas, dry-run bundle, rehearsal C–B–C, hash lokal cocok, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; cleanup 4 folder, backup induk tetap.

**Verifikasi:** postcheck lulus (container healthy, revisi 37755605, galat log nol, histori hash utuh, config pulih). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`. Bukti test = test terarah lokal per berkas yang disentuh (satu berkas per perintah); full suite tidak dijalankan (keputusan Pemilik).

**Rollback:** sebelum reopen = restore bundle + pasangan lama; sesudah reopen = recovery `0ea360c4` (`sha256:d14b13db…`). Approval rilis ini ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Rilis: Pintu Masuk F1–F6, perapian Panel Guru v2, bukti PDF dan penolakan bayar, akun tak terbaca 503 — LIVE 3 Desember 2026 (65e319d8)

**Deploy:** controlled `deploy-v2` mode **migrasi** memasang **65e319d8** (`65e319d8aea7ae070390b81968408acd8737f5a3`, digest `sha256:8017bfee…836b`) dengan recovery baru **0ea360c4** (`recovery-lembaga-20261203` = 904e654c + cherry-pick 9a82c74e, digest `sha256:aded39d9…507a`), menggantikan 904e654c. Kontrak kandidat = recovery = `c91a4d80…` (bergeser dari `aa9b01ff…` karena `auth.muat_akun_ketat` dan `lembaga_store` di 9a82c74e; skema, deployer `9e41e9b8…` dan `PENDAMPING_AKTIF=0` tetap). Isi: Pintu Masuk F1–F6 (Masuk, Daftarkan anak, Perlu masuk/Tidak ada, Akun siap, Persetujuan tanpa pilihan Pendamping, temuan Low), perapian Panel Guru v2 (jarak antarblok, tombol Keluar, profil murid), bukti transfer PDF selalu diunduh di admin (CSP sandbox tidak dilonggarkan), penolakan bukti Peta setelah waktu bayar habis tampil ke orang tua dengan alasan + bayar ulang, serta akun tak terbaca di lembaga/serah-terima menjawab 503. Policy root diperbarui (recovery 0ea360c4, kontrak c91a4d80, `enabled` tetap false). Approval 904e654c diarsipkan sebelum `prepare`.

**CI & Kit:** push `47069599662` hijau; dispatch `47069743139` hijau (`compatible`/`pair_verified` true, kontrak identik). Kit lokal `docs/plan/deploy-rilis-lembaga-20261203`, diturunkan dari kit T4 (hanya fakta live 904e654c/aa9b01ff, kit lama, dan teks); `uji_kit.py` 41/41 lulus dengan simulasi migrasi pada sumber kandidat exact. Sebelum hold: `PERSIAPAN_OK`, latihan G1b/G1c/G1c2/G1d lulus (termasuk image 904e654c dan recovery 14cb82a2). Hold ±4 menit (15.56–16.00 WIB): backup 5 berkas + riset, pelengkap 4 berkas, dry-run bundle, rehearsal C–B–C, hash lokal cocok, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; cleanup 4 folder, backup induk tetap.

**Verifikasi:** postcheck lulus (container healthy, revisi 65e319d8, galat log nol, histori hash utuh, config pulih). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`. Bukti test = gate gabungan 28 berkas test yang disentuh rilis pada arsip SHA exact (893 lulus; `test_pytest_shard` lulus di pohon kerja karena arsip tanpa `.github`) + test pin rilis 233 lulus + test lembaga di recovery 107 lulus; full suite tidak dijalankan (keputusan Pemilik).

**Rollback:** sebelum reopen = restore bundle + pasangan lama; sesudah reopen = recovery `0ea360c4` (`sha256:aded39d9…`). Approval rilis ini ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Rilis: T4 beres-mockup (T4a–T4f, contoh Laporan Perkembangan) — LIVE 3 Desember 2026 (904e654c)

**Deploy:** controlled `deploy-v2` mode **migrasi** memasang **904e654c** (`904e654cb463b0fac449b9d5668cb0ecb2f7ca21`, digest `sha256:9cea572c…e929`) dengan recovery baru **14cb82a2** (`recovery-t4-20261203` = 93b21f35 + T4f-1 + guard `lembaga_store.guru_aktif`, digest `sha256:71f5e433…92bd`), menggantikan 93b21f35. Kontrak kandidat = recovery = `aa9b01ff…` (bergeser dari `59392417…` karena pembuat sesi remedial mati dihapus dan guard guru nonaktif di `lembaga_store`; skema, deployer `9e41e9b8…` dan `PENDAMPING_AKTIF=0` tetap). Isi utama: Buat tugas guru (pratinjau dan ganti soal, tingkat relatif kelas, jumlah 5–30), kartu "Yang terjadi otomatis" saat menonaktifkan guru dan tolak guru nonaktif sebagai tujuan, laci Lainnya di HP untuk halaman guru lama, halaman publik `/contoh-laporan-perkembangan` (data sintetis, tanpa DB) beserta tautannya dari cek ulang. Sakelar Pengaturan les tidak diubah. Policy root diperbarui (recovery 14cb82a2, kontrak aa9b01ff, `enabled` tetap false). Approval 93b21f35 diarsipkan sebelum `prepare`.

**CI & Kit:** push `47055516772` hijau; dispatch `47055536901` hijau (pasangan terverifikasi, kontrak identik). Kit lokal `docs/plan/deploy-rilis-t4-20261203`, diturunkan dari kit rilis pagi: tanpa `install-deployer`/`g10b`, `prepare` menuntut env live identik dengan berkas (tanpa selisih disengaja), `no_pending` menuntut tabel Pendamping `operasi` tetap tidak ada, G1d memakai salinan segar live (bundle pagi masih pra-DROP), tanpa sapuan retensi awal (cron sudah terpasang). Sebelum hold: `PERSIAPAN_OK` (termasuk dry-run probe reopen terhadap kandidat), latihan G1b/G1c/G1c2/G1d lulus, rehearsal C–B–C pada salinan live lulus. Hold 14.27–14.31 WIB: backup 5 berkas + riset, pelengkap 4 berkas, dry-run bundle, rehearsal C–B–C, hash lokal cocok, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; cleanup 4 folder, backup induk tetap.

**Verifikasi:** postcheck lulus (container healthy, revisi 904e654c, galat log nol, histori hash utuh, config pulih). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`, `/contoh-laporan-perkembangan` 200. Bukti test = gate rilis pada arsip SHA exact (2307 lulus) + test scoped; full suite tidak dijalankan (keputusan Pemilik).

**Rollback:** sebelum reopen = restore bundle + pasangan lama; sesudah reopen = recovery `14cb82a2` (`sha256:71f5e433…`). Image 93b21f35 membaca bentuk data yang sama (G1d pada salinan live lulus). Approval rilis ini ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Rilis: gabungan P8 pensiun v1 + 7a-ii + P10 (Pendamping dicabut) + fitur skema — LIVE 3 Desember 2026 (93b21f35)

**Deploy:** controlled `deploy-v2` mode **migrasi** memasang **93b21f35** (`93b21f35df7a4f97b4f3125dcbef285f549fc37c`, digest `sha256:fd54c22b…1252`) dengan recovery baru **34d10661** (`recovery-p10-final2`, digest `sha256:fe87b01e…f0e0`), menggantikan f30cbe31. Kontrak kandidat = recovery = `59392417…`. Isi: Panel Guru v1 dipensiunkan (v2 untuk semua guru), migrasi 7a-ii (penugasan Lomba per (siswa, event)), KPI P10, Pendamping dicabut (`PENDAMPING_AKTIF=0` lewat `ENV_TETAP` deployer dan `pendamping.conf`; `pendamping.db` v5 dengan 10 tabel tahap C di-DROP tanpa arsip; sembilan modul UI/web `assistant_*` dihapus), serta fitur skema F1–F4 (jurnal aksi lembaga, Tawarkan jam lain termasuk jam penuh, nama orang tua bermasker, honor Mini ikut guru asal). Deployer baru `9e41e9b8…`; policy root diperbarui (recovery 34d10661, kontrak 59392417, `enabled` tetap false). Approval f30cbe31 diarsipkan sebelum `install-deployer`.

**CI & Kit:** push `47004633831` hijau; dispatch `47004759856` hijau (verify kedua image `ok`, `drop_checks` 2, skema 5). Kit lokal `docs/plan/deploy-rilis-gabungan-20261203`. Selama persiapan diperbaiki: tujuh probe lama yang usang terhadap kode P8/P9 (modul pensiun dan `nav_riwayat`), PROBE_SKEMA di `prepare`/`migrate` kini dijalankan pada salinan pasca-startup (salinan live masih v4), dan pencocokan "no such object" huruf kecil Docker 29 di `pulihkan_bundle`/`tahan_akses` (2a507acf). `PERSIAPAN_OK`, latihan G1b/G1c/G1c2/G1d lulus. Hold 08.17–08.20 WIB: backup 5 berkas + riset, pelengkap 4 berkas, dry-run bundle, rehearsal C–B–C, hash lokal cocok, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; cleanup 4 folder, backup induk tetap.

**Verifikasi:** postcheck lulus (diulang 08.31 setelah cron surel kembali). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`, `/pendamping` dan `/pendamping/chat` identik (status+body) dengan rute tak dikenal; container healthy, `PENDAMPING_AKTIF=0`, `pendamping.db` user_version 5, galat log nol. Bukti test = test rilis terarah pada kandidat berpin (504 lulus) + test scoped; full suite tidak dijalankan (keputusan Pemilik).

**Catatan operasi:** cron `osn-surel-tunggakan` ditahan Pemilik khusus 3 Des (berkas dilepas 08.16, dikembalikan identik 08.31), jadi kiriman surel tunggakan 3 Des tidak jalan. Salinan `pendamping.conf.sebelum-g10` (berisi rahasia) dihapus dari VPS 3 Des atas keputusan Pemilik.

**Rollback:** sebelum reopen = restore bundle + pasangan lama; sesudah reopen = recovery `34d10661` (`sha256:fe87b01e…`) membuka DB termigrasi. Image lama f30cbe31 TIDAK bisa membuka data termigrasi (pendamping v5, PK latihan); restore bundle ke image lama hanya atas keputusan Pemilik (data sejak cutoff hilang). Approval rilis ini ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Rilis: maintenance 2 Desember 2026 (tujuh butir laporan penguji) — LIVE 2 Desember 2026 (f30cbe31)

**Deploy:** controlled `deploy-v2` memasang **f30cbe31** (`f30cbe317ff0d7893ed0ace9eb5b8a71557692b2`, digest `sha256:e48a3575…f9bb`) dengan recovery tetap **ba5539b8** (digest build ulang `sha256:3b0758aa…11b0`, berbeda dari `98541ebd…` rilis sebelumnya; rollback memakai digest manifest ini), menggantikan 7bbb76f9. Isi: satu pintu ke halaman orang tua di beranda anak, catatan refund ringkas + kalimat potongan "saat Ayah/Bunda mendaftarkan <anak>", hash CSP `SKRIP_BERKAS` (nama berkas bukti tampil), kolom "Anak" di admin Jadwal Private, info kelompok utama + tombol "Pilih kelompok ini" outline, lipatan "Perpanjang lebih awal" di `/murid/langganan`, dan galat buat akun guru dirender di form dengan isian tetap. Image-swap tanpa migrasi; kontrak `84ca8d4b…` tetap, FLAGS kosong, `visual.conf` tidak disentuh, deployer tetap `1be64797…`.

**CI & Kit:** push `46841450273` hijau; dispatch `46841611714` hijau (`compatible`/`pair_verified` true, kontrak kandidat = recovery = `84ca8d4b…`). Kit lokal `docs/plan/deploy-maintenance-20261202` (turunan kit e60c43f9): approval 7bbb76f9 diarsipkan ke `approval-consumed-7bbb76f9.json` sebelum `prepare`; `PERSIAPAN_OK` termasuk dry-run probe reopen terhadap image kandidat. Hold 15.40–15.46 WIB: backup + hash lokal cocok, rehearsal C–B–C lulus, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; cleanup 4 folder rehearsal, backup induk tetap.

**Verifikasi:** postcheck lulus (healthy, revisi/digest cocok, galat nol, `config_restored`, `cron_cek`, `history_hash_preserved`, `visual_conf_tidak_berubah`). Smoke publik `https://jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303, `/cek-kemampuan` 200. Bukti test = tes terarah lokal per butir (full suite tidak dijalankan).

**Rollback:** recovery `ba5539b8` (`sha256:3b0758aa…`) membuka DB yang sama; tanpa restore DB. Approval rilis ini ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Rilis: Fase 7-1 kunci tingkat Latihan Harian + unduh PDF Peta + Panel Guru v2 — LIVE 2 Desember 2026 (7bbb76f9)

**Deploy:** controlled `deploy-v2` memasang **7bbb76f9** (`7bbb76f9385c1fd6068021622d08891b837e6777`, digest `sha256:cd0365d8…d07d`) dengan recovery baru **ba5539b8** (`sha256:98541ebd…1f23`), menggantikan e60c43f9. **Mode migrasi:** kontrak bergeser `a4343fe8…` → `84ca8d4b…` karena `harian_kunci_store.py` (dua tabel aditif lazy `harian_kunci_tingkat`/`harian_kunci_log` di `latihan.db`, tanpa menaikkan `VERSI_SKEMA`) dan pendaftaran `POST /guru/murid/kunci-tingkat`. Isi: kunci tingkat oleh guru pemilik murid (token, 404 identik, anak hanya menerima tingkat terkunci), unduhan PDF vektor A4 laporan Peta v4 tanpa header/footer Safari, Panel Guru v2 R1–R3, empat opsi kelas 4–6, tombol kelompok lebih kecil, dan tautan perpanjang Latihan Harian. Deployer tetap `1be64797…`, FLAGS kosong, `visual.conf` tidak disentuh.

**CI & Kit:** push `46833403996` hijau; dispatch `46833521626` hijau (`compatible`/`pair_verified` true, kontrak kandidat = recovery = `84ca8d4b…`, `siap_pasang` false karena mode migrasi). Kit lokal `docs/plan/2026-12-02-rilis-migrasi-fase7-kunci.md`; approval `4ccc9b29` diarsipkan ke `approval-consumed-4ccc9b29.json` sebelum `prepare`. SSH putus saat `prepare` (perintah di host tetap selesai), dilanjutkan dari `hold-backup` tanpa mengulang `prepare`. Backup lima berkas + riset tersalin lokal (`BACKUP_LOCAL_HASH_OK`), rehearsal C–B–C lulus, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; cleanup 4 folder rehearsal, backup induk tetap. Postcheck pertama gagal karena assertion tambahan kit (modul `web` tidak tersedia di namespace postcheck), dibuang lalu postcheck bawaan diulang dan lulus — bukan kegagalan aplikasi.

**Verifikasi:** postcheck lulus (healthy, revisi/digest cocok, galat nol, `config_restored`, `cron_cek`, `history_hash_preserved`, kontrak `84ca8d4b…`, `visual_conf_tidak_berubah`). Smoke publik: `/` 200, `/akun` 401, `/murid/` 303 → `/masuk`, `/cek-kemampuan` 200. Probe tambahan: `POST /guru/murid/kunci-tingkat` anonim = 401 (sama seperti rute guru lain), bukan 404. Image live `sha256:cd0365d8…` healthy sejak 07.46 UTC.

**Rollback:** recovery `ba5539b8` membuka DB yang sama; dua tabel aditif dibiarkan (image lama mengabaikannya), tanpa restore DB. Approval rilis ini ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Rilis: perbaikan 500 daftar Guru saat jadwal tetap aktif — LIVE 2 Desember 2026 (e60c43f9)

**Deploy:** controlled `deploy-v2` memasang **e60c43f9** (`e60c43f95d0cd571fc2ef4f9a2f5e522ad03eb7d`, digest `sha256:8a060176…e4c`) dengan recovery tetap **c576780f** (digest build ulang `sha256:24496dad…a47c`), menggantikan 415c0826. Isi: satu commit `fix(admin)` — `admin_guru_baca` memanggil `ringkas_blok` dari `admin_jadwal_tetap_pages`, bukan `guru_jadwal_tetap_pages`, sehingga `GET /admin?section=guru` tidak lagi 500 begitu ada jadwal tetap aktif; tes regresi menyertakan kasus itu. Image-swap tanpa migrasi; kontrak `a4343fe8` tetap, berkas `store`/`schema` tidak berubah, FLAGS kosong, `visual.conf` tidak disentuh.

**CI & Kit:** push `46814857719` hijau; dispatch `46816200997` hijau (`compatible`/`pair_verified` true, kontrak kandidat = recovery = `a4343fe8`). Kit `docs/plan/deploy-guru-jadwal-20261202` (turunan `deploy-gabungan-20261202`): approval 415c0826 diarsipkan ke `approval-consumed-415c0826.json` sebelum `prepare`. Backup lima berkas + riset tersalin lokal (`BACKUP_LOCAL_HASH_OK`), rehearsal C–B–C lulus (`REHEARSAL_ADMIN_C_B_C_OK`), `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; cleanup 4 folder rehearsal, backup induk tetap. Probe tambahan `PROBE_GURU_JADWAL` lolos di image kandidat maupun di kontainer live.

**Verifikasi:** postcheck lulus (healthy, revisi/digest cocok, galat nol, `config_restored`, `cron_cek`, `history_hash_preserved`, cek sintetis true, smoke tanpa 5xx). Smoke publik: `/ 200`, `/akun 401`, `/murid/ 303`.

**Rollback:** recovery `c576780f` membuka DB yang sama. Approval rilis ini (`e60c43f9`) ada di `/opt/osn/rollout-approval.json`; arsipkan ke `approval-consumed-e60c43f9.json` sebelum `prepare` berikutnya.

## Rilis: admin gabungan (G1B/G2B, temuan Low), Ruang Anak R1–R6, dan mockup Pembayaran — LIVE 2 Desember 2026 (415c0826)

**Deploy:** controlled `deploy-v2` memasang **415c0826** (`415c082697a585a086dfb32f0125c53b08e07f97`, digest `sha256:edc415ca…4242d85`) dengan recovery tetap **c576780f** (`sha256:8d100e88…b0918`), menggantikan 73ead87a. Isi: halaman Pembayaran sesuai mockup untuk semua produk, kabar lewat aplikasi dengan batas 1×24 jam dan kalimat tanpa refund otomatis; admin G1B (buat akun guru, ganti koordinator), G2B (Riwayat gabungan enam sumber) dan temuan Low review keamanan; Ruang Anak R1–R6 (beranda, layar Kirim, Tugas terkirim/Paket selesai, baris "Dari les", ringkasan materi pertemuan terlewat, lampiran foto kertas). Image-swap tanpa migrasi; kontrak `a4343fe8` tetap, berkas `store`/`schema` tidak berubah, FLAGS kosong, `visual.conf` tidak disentuh.

**CI & Kit:** push `46806912233` hijau; dispatch `46807007339` hijau (`compatible`/`pair_verified` true, kontrak kandidat = recovery = `a4343fe8`). Kit `docs/plan/deploy-gabungan-20261202` (turunan `deploy-adminselisih-20261202`): approval 73ead87a diarsipkan ke `approval-consumed-73ead87a.json` sebelum `prepare`. Backup + hash cocok (`BACKUP_LOCAL_HASH_OK`), rehearsal C–B–C lulus (`REHEARSAL_ADMIN_C_B_C_OK`), `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; cleanup 4 folder rehearsal, backup induk tetap.

**Verifikasi:** postcheck lulus (healthy, revisi/digest cocok, galat nol, `config_restored`, `cron_cek`, `history_hash_preserved`, semua cek sintetis true, smoke tanpa 5xx). Smoke publik: `/ 200`, `/akun 401`, `/murid/ 303`, `/cek-kemampuan 200`, `/daftar?jalur=cek 200`. Tes terarah di pohon gabungan: 160 lulus.

## Rilis: selisih mockup + perilaku server admin — LIVE 2 Desember 2026 (73ead87a)

**Deploy:** controlled `deploy-v2` memasang **73ead87a** (`73ead87ac0d6941d7bbdcf06b6bb2be54b794132`, digest `sha256:17cbe22b…7585`) dengan recovery tetap **c576780f**, menggantikan 9728f245. Isi: S1/S2 selisih mockup (lencana Kotak masuk/Penempatan, Periksa bukti tanpa kartu & tabel dobel, Pesan WA tab + chip Momen, cari Kotak masuk, Penempatan, Kelompok Mini jadwal + kursi, Sakelar per area, Detail guru Perlu perhatian, Kurikulum ringkas); S3/S4 perilaku server baru (Simpan per area di Sakelar — hanya menyalakan, mematikan tetap per baris dengan konfirmasi; tab Riwayat dan kolom Pilih di Anak; konfirmasi refund; Setujui Private ditolak bila bentrok, keputusan Pemilik 2 Des 2026 ikut mockup; lencana Pesan WA; jejak di atas judul verifikasi; Topik satu tabel); S5 perbaikan temuan review keamanan. Image-swap tanpa migrasi; berkas store/schema tidak berubah.

**CI & Kit:** push `46786604227` hijau; dispatch `46786693480` hijau (`compatible`/`pair_verified` true, kontrak `a4343fe8`). Kit `docs/plan/deploy-adminselisih-20261202` (turunan `deploy-adminbaru-20261202`). Probe kit + probe postcheck diuji lokal (data sintetis) identik dengan 9728f245; rute admin anonim 404 identik. Approval `9728f245` diarsipkan ke `approval-consumed-9728f245.json`; backup + hash cocok, rehearsal C-B-C lulus, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; cleanup 4 folder rehearsal, backup induk tetap. Gerbang tes: 119 berkas tes yang menyebut modul berubah, hijau kecuali yang merah sejak sebelum rilis ini (`test_admin_transfer_mutation[O]`, `test_level_latihan_manual[P1/P2]`). Security review (subagen, dibaca sesi utama): tanpa High; 3 Medium + 4 Low diperbaiki di S5, kecuali jendela balapan dua admin menyetujui Private bersamaan (diterima, dulu tidak diblokir).

**Verifikasi:** postcheck lulus (healthy, galat nol, `config_restored`, `cron_cek`, `history_hash_preserved`, cek sintetis true, smoke tanpa 5xx). Smoke publik: `/ 200`, `/akun 401`, `/murid/ 303`. Arsipkan approval 73ead87a sebelum `prepare` berikutnya.

## Rilis: admin baru F0–F13 — LIVE 2 Desember 2026 (9728f245)

**Deploy:** controlled `deploy-v2` memasang **9728f245** (`9728f24589208618a18828ce3fca4ceb7c5bb790`, digest `sha256:74c8809b…68c8`) dengan recovery tetap **c576780f**, menggantikan 894e9b91. Isi: 4b93c07e (bukti terbaru di atas tabel verifikasi) + F0–F13 admin baru (menu 6 grup, Hari ini, Kotak masuk, verifikasi bukti dua kolom, Anak & orang tua, Guru, Penempatan/Mini/Jadwal Private/Pesan WA, grid Ketersediaan guru JS K7, Harga, Lembaga, Kurikulum, Sakelar, Aturan les, Riset, Riwayat, Laporan, audit URL lama). Image-swap tanpa migrasi, tanpa sakelar baru; berkas store/schema tidak berubah.

**CI & Kit:** push `46743245804` hijau; dispatch `46743510258` hijau (`compatible`/`pair_verified` true, kontrak kandidat = recovery = `a4343fe8`). Kit `docs/plan/deploy-adminbaru-20261202` (turunan `deploy-penguji-20261201`); dua probe kit disesuaikan karena `/admin/pembayaran` kini 303 ke Kotak masuk `/admin/pesanan` (`PROBE_ADMIN_BAYAR`, `PROBE_KELAS_LIVE`, postcheck). Percobaan pertama berhenti di dry-run `prepare` (`PROBE_KELAS_LIVE`), sebelum hold, produksi tidak berubah; dilanjutkan dari `prepare` setelah probe diperbaiki. Approval `894e9b91` diarsipkan ke `approval-consumed-894e9b91.json`; backup + hash cocok, rehearsal C-B-C lulus, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; cleanup server 4 folder rehearsal, backup induk tetap. Security review diff (subagen, dibaca sesi utama): tanpa High/Medium; dua Low dicatat sebagai tindak lanjut (dialog konfirmasi "Catat uang kembali" di detail tagihan baru tanpa skrip; harga Latihan Harian tanpa sandi ulang, perilaku lama).

**Verifikasi:** postcheck lulus (healthy, revisi/digest cocok, galat nol, `config_restored`, `cron_cek`, `history_hash_preserved`, semua cek sintetis true, smoke tanpa 5xx). Smoke publik: `/ 200`, `/akun 401`, `/murid/ 303`. Arsipkan approval 9728f245 sebelum `prepare` berikutnya.

## Rilis: Panel Guru v2 Rilis 1+2 + dasar honor — LIVE 1 Desember 2026 (601d5e68)

**Deploy:** controlled `deploy-v2` memasang **601d5e68** (`601d5e68e367a1d90f93fe65de0e1bc45496d8c7`, digest `sha256:040787a4…68ec`) dengan recovery tetap **c576780f** (digest build ulang `sha256:df1db1f8…31a3`), menggantikan 6bbdd310. Isi: 37dacf4d (Panel Guru v2 R1: Fase 0b, 1–4), c02cab18 (R2: Fase 5 pengganti, 5b honor, 6 notifikasi/WA guru/serah terima), 601d5e68 (dasar honor = nominal + potongan deposit Peta; keputusan Pemilik opsi B). Empat sakelar baru bawaan MATI: `panel_guru_v2_aktif`, `pengganti_tawar_aktif`, `honor_guru_aktif`, `notifikasi_guru_aktif`. Image-swap tanpa migrasi; DB baru (`guru-pengganti.db`, `guru-honor.db`, `guru-panel-v2.db`, `guru-kontak-jurnal.db`) dibuat lazy saat sakelar dipakai dan belum masuk bundle backup.

**CI & Kit:** push hijau; dispatch `46606284087` hijau (`compatible`/`pair_verified` true, kontrak `a4343fe8`, dicek lokal juga identik). Kit `docs/plan/deploy-panelguru-v2-20261201` (turunan `deploy-jangkar-20261201`). Percobaan pertama salah menjalankan kit lama `deploy-panelguru-20261201` (nama bentrok dengan rilis pagi 72f436fa); berhenti di `arsip-approval` (`arsip_sudah_ada`), sebelum `prepare`, produksi tidak berubah. Run kit baru: approval `6bbdd310` diarsipkan ke `approval-consumed-6bbdd310.json`; SSH lokal putus saat `prepare` tetapi `prepared.json` sudah tertulis (Caddy/cron utuh, tanpa hold), dilanjutkan dari `hold-backup`. Backup + hash cocok, rehearsal C-B-C lulus, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; cleanup server 4 folder rehearsal, backup induk tetap.

**Verifikasi:** postcheck lulus (healthy, revisi/digest cocok, 32 jalur smoke tanpa 5xx, galat nol, `config_restored`, `cron_cek`, `history_hash_preserved`, semua cek sintetis true). Smoke publik: `/ 200`, `/akun 401`, `/murid/ 303`, `/cek-kemampuan 200`, `/guru/honor 401`.

**Rollback:** recovery `c576780f` membuka DB yang sama. Approval rilis ini (`601d5e68`) ada di `/opt/osn/rollout-approval.json`; arsipkan ke `approval-consumed-601d5e68.json` sebelum `prepare` berikutnya.

## Rilis: pesan WhatsApp tagihan langsung ke kartu tagihan — LIVE 1 Desember 2026 (6bbdd310)

**Deploy:** controlled `deploy-v2` memasang **6bbdd310** (`6bbdd310d677cf425115648a683a18eb20f3cfd2`, digest `sha256:35a67776…0597`) dengan recovery tetap **c576780f**, menggantikan 6fb9fa13. Isi: satu commit, tautan di pesan antrean WhatsApp "Tagihan terbit" dan "Bukti perlu diunggah ulang" memakai jangkar `#ortu-tagihan-banner` (keputusan Pemilik K3: tagihan hanya di halaman orang tua). Image-swap tanpa migrasi.

**CI & Kit:** push hijau; dispatch `46590182986` hijau (`compatible`/`pair_verified` true, kontrak `a4343fe8`). Kit `docs/plan/deploy-jangkar-20261201` (turunan `deploy-sisamockup-20261201`): approval `6fb9fa13` (sudah kedaluwarsa) diarsipkan ke `approval-consumed-6fb9fa13.json` sebelum `prepare`. Backup + hash cocok, rehearsal C-B-C lulus, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`; cleanup server dijalankan (4 folder rehearsal, backup induk tetap).

**Verifikasi:** postcheck lulus (healthy, revisi/digest cocok, 32 jalur smoke tanpa 5xx, galat nol, `config_restored`, `cron_cek`, `history_hash_preserved`, `visual_conf_tidak_berubah`). Smoke publik: `/ 200`, `/akun 401`, `/murid/ 303`, `/cek-kemampuan 200`. Tes WA 22 lolos (tes jangkar merah sebelum fix).

**Rollback:** recovery `c576780f` membuka DB yang sama. Approval rilis ini (`6bbdd310`) ada di `/opt/osn/rollout-approval.json`; arsipkan ke `approval-consumed-6bbdd310.json` sebelum `prepare` berikutnya.

## Rilis: sisa selisih mockup (cetak 2 halaman, tagihan hanya di orang tua, guru/kelompok, tautan baca-saja, asal tugas, lencana materi, saran kelas 1–2) — LIVE 1 Desember 2026 (6fb9fa13)

**Deploy:** controlled `deploy-v2` memasang **6fb9fa13** (`6fb9fa13550ba84741baf32bee9980b8467cb1da`, digest `sha256:46a75610…fddf`) dengan recovery tetap **c576780f** (digest build ulang `sha256:145f058d…e47d`), menggantikan 3267d908. Isi (17 commit, plan lokal `docs/plan/2026-12-01-sisa-selisih-mockup.md`): Laporan Perkembangan tercetak tepat 2 halaman A4 (Peta v4 sudah 2 halaman); nominal dan ajakan bayar dihapus dari layar anak; tautan WhatsApp "Minta ganti guru"; nama guru, "Kelompok X · N anak" dan "Sisa N sesi" di kartu les; perilaku "Memeriksa ulang"/total waktu dan dumbbell aspek di Laporan Perkembangan; jalur `/ortu/<token>` hanya tautan WhatsApp untuk "Pilihan lain"; penanda "Dibuka dari akun"; tabel aditif `tugas_sumber` di `guru-tugas.db` (dibuat pada tulis pertama, tanpa menaikkan `VERSI_SKEMA`; skema di `guru_tugas_dasar.py`, bukan berkas kontrak) untuk "Disiapkan khusus untuk <nama>"; momen WhatsApp tenggat tugas Mini; kartu "Belajar bareng guru"; lencana materi "Jago <materi>" (≥80%, dihitung saat baca); saran rumah kelas 1–2; plus maintenance penguji (kartu kode anak dihapus dari halaman orang tua, pilih kelas bercentang, daftar paket dilipat, rute `/murid/orang-tua/peta`). Image-swap tanpa migrasi DB yang dibackup.

**CI & Kit:** push `46586327064` hijau; dispatch `46586396005` hijau (`compatible: true`, `pair_verified: true`, kontrak kandidat = recovery = `a4343fe8`). `PROBE_KONTRAK` lokal cocok sebelum push. Kit `docs/plan/deploy-sisamockup-20261201` (turunan `deploy-jagomat30-20261201`): approval `3267d908` diarsipkan ke `approval-consumed-3267d908.json` sebelum `prepare` (`PERSIAPAN_OK`). Backup 5 berkas + riset tersalin (`BACKUP_LOCAL_HASH_OK`), rehearsal C-B-C lulus, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, reopen `LIVE_ADMIN_HEALTHY`.

**Verifikasi:** postcheck lulus (`healthy: true`, revisi/digest cocok, 32 jalur smoke tanpa 5xx, galat nol, `config_restored`, `cron_cek`, `history_hash_preserved`, `visual_conf_tidak_berubah`). Smoke publik `https://jagomat.id`: `/ 200`, `/akun 401`, `/murid/ 303 -> /masuk`, `/cek-kemampuan 200`. Tes terarah per area lolos (CETAK 6, TAGIHAN 295, Fase 1 236, Fase 2 294, RA-3a 384, Fase 3–4 211, tugas 171, Peta 278); dua tes pra-ada diperbaiki (anchor mutan F6c, sidik golden v2 setelah 7b5ed5cf). Security review diff: tanpa temuan berkeyakinan tinggi; satu bug fungsional (kunci `tugas_sumber` memakai id baris) diperbaiki sebelum rilis (b2a8598a).

**Rollback:** recovery `c576780f` membuka DB yang sama dan tidak membaca `tugas_sumber`. Approval rilis ini (`6fb9fa13`) ada di `/opt/osn/rollout-approval.json`; arsipkan ke `approval-consumed-6fb9fa13.json` sebelum `prepare` berikutnya. `private_otomatis_aktif` tetap mati (menunggu jadwal tetap guru Private).

## Rilis: perbaikan JAGOMAT30 (8 butir: akun guru, lembaga, Mini Class, privasi admin, PDF & pembayaran) — LIVE 1 Desember 2026 (3267d908)

**Deploy:** controlled `deploy-v2` memasang **3267d908** (`3267d9082028e738c1f40246cfe2fa95eecef999`, digest `sha256:319be18f…e1a9`) dengan recovery tetap **c576780f** (`c576780f071740c09f9e933e01f9ffcc8a21eef5`, digest `sha256:1d33a1b5…8be0`), menggantikan 9957207d. Isi (8 butir `UPDATE PERBAIKAN APLIKASI JAGOMAT30.docx`; butir #11 sudah live di `9957207d`): perbaikan 500 `/admin?section=guru` (`admin_guru_akun_http.py`), penyaringan `id_orang_tua_lama` dan alur kembali `dari=lembaga`/`dari=guru` serta kejelasan pesan 409 alias/pemilik di `POST /admin/akun` (#5, #6), kelonggaran batas akses Mini Class di modul non-`*store*` `mesin/jadwal_mini_aksi.py` agar `mesin/jadwal_store.py` tetap 0-diff terhadap `9957207d` (#12), tampilan username `/admin/pesanan` dan nama anak khusus admin privat `/admin/kelas` & `/admin/kelas/kelompok` (#2, #13), pengetatan `@media print` laporan Peta sehingga cetak PDF turun dari 4 ke 2 halaman (#4), serta perapihan blok transfer, kartu `.funnel-halaman-st .kartu-st`, dan ringkasan status lunas Peta & `/pembayaran` (#1, #3). Tanpa migrasi skema; image-swap.

**CI & Kit:** push `46566020057` hijau; dispatch `46566392437` hijau (`compatible: true`, `pair_verified: true`, kontrak `a4343fe8`). Kit `docs/plan/deploy-jagomat30-20261201`: approval `9957207d` diarsipkan ke `approval-consumed-9957207d.json` sebelum `prepare` (`PERSIAPAN_OK`). Backup 5 berkas + riset tersalin (`BACKUP_LOCAL_HASH_OK`), rehearsal C-B-C lulus (`REHEARSAL_ADMIN_C_B_C_OK`), `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, reopen `LIVE_ADMIN_HEALTHY`.

**Verifikasi:** postcheck lulus (`healthy: true`, `revision` dan `digest` cocok, 32 jalur smoke tanpa 5xx, `errors: {Traceback: 0, OperationalError: 0, IntegrityError: 0}`, `config_restored: true`, `cron_cek: true`, `history_hash_preserved: true`, `visual_conf_tidak_berubah: true`). Smoke publik ke `https://jagomat.id`: `/ 200`, `/akun 401`, `/murid/ 303 -> https://jagomat.id/masuk`, `/cek-kemampuan 200`. Uji lokal pada `3267d908`: `PROBE_KONTRAK` cocok persis (`a4343fe80a187d06cd56db1d6c96ddc04185b5bb7eb82e8474eb74f5ee2dccf0`), kompilasi 2074 berkas Python bersih, `test_jadwal_mini_aksi.py` 3 lulus, dan 376 tes terarah Tahap 1 lulus.

**Rollback:** recovery `c576780f` membuka DB yang sama; tanpa perubahan skema atau data. Approval rilis ini (`3267d908`) ada di `/opt/osn/rollout-approval.json`; arsipkan ke `approval-consumed-3267d908.json` sebelum `prepare` berikutnya.

## Rilis: pesan berkas bukti duplikat + log alasan tolak bukti kelas — LIVE 1 Desember 2026 (9957207d)

**Deploy:** controlled `deploy-v2` memasang **9957207d** (`9957207d1716f265ba5a88e557f40851d8365fe6`, digest `sha256:8cf02db9…ea4b`) dengan recovery tetap **c576780f** (digest build ulang `sha256:288bfb80…5313`), menggantikan 23d5fe9b. Isi: unggah bukti Paket Belajar dengan berkas yang SHA-nya sudah dipakai (kelas atau Peta) kini menampilkan pesan khusus (`COPY_BERKAS_DUPLIKAT`, 409) alih-alih "Tidak ada tagihan yang sedang menerima bukti"; guard duplikat lintas akun tidak berubah. `bukti_tolak_log` mencatat satu baris JSON `{"tolak_bukti":{rute,kode,alasan}}` ke stdout di setiap penolakan `/murid/paket/bukti` (tanpa SHA, nama berkas, akun, atau token). Tanpa migrasi skema; image-swap.

**Kontrak (pelajaran):** dispatch pertama (run 46560278904, candidate 56b480a2 = 2f58ffe0 + docs) GAGAL di langkah "Simpan manifest pasangan image" (`metadata_rilis_ditolak`). Sebab: `kelas_store.py` masuk fingerprint kontrak image (`deploy.PROBE_KONTRAK` memuat setiap berkas ber-nama `store`), dan satu baris `raise` yang diubah di sana menggeser kontrak sehingga pasangan dengan recovery tidak kompatibel. Perbaikan 9957207d: `kelas_store.py` dikembalikan persis seperti 23d5fe9b (selisih 0 baris), duplikat dibedakan di `kelas_murid_http` lewat `kelas_dasar.berkas_sudah_dipakai` (pesan tetap `PESAN_BERKAS_SUDAH_DIPAKAI`, dikunci tes). Aturan ke depan: jangan ubah berkas ber-nama `store`/`schema`/`migrat`/`database` untuk perubahan image-swap; hitung fingerprint lokal sebelum push dengan menjalankan `deploy.PROBE_KONTRAK` (ganti `akar`) pada pohon kerja dan pohon live, hasilnya harus sama.

**CI:** push 46560929082 hijau; dispatch 46561016405 hijau (`compatible`/`pair_verified` true, kontrak kandidat = recovery = a4343fe8). Kit `docs/plan/deploy-bukti-20261201` (turunan `deploy-aksen-20261201`): approval 23d5fe9b diarsipkan ke `approval-consumed-23d5fe9b.json` sebelum `prepare` (`PERSIAPAN_OK`). Backup lima berkas + riset tersalin dan hash cocok, rehearsal C-B-C lulus, `PEMERIKSAAN_SKEMA_OK`.

**Kejadian saat deploy:** SSH dari laptop terputus di tengah langkah `deploy` ("Can't assign requested address", galat jaringan lokal). Orkestrator berhenti dan menyuruh cek `recover-access`, tetapi di server `deployed.json` berisi `exit 0` ("Candidate sehat. Writehold/maintenance tetap"), kontainer kandidat sehat, dan tidak ada proses deploy aktif; `recover-access` TIDAK dijalankan (itu hanya untuk deploy exit 1). Rilis dilanjutkan dari langkah `reopen` saja (`jalankan-rilis.py reopen`). Situs 503 selama hold, ±6 menit total termasuk jeda itu.

**Verifikasi:** postcheck lulus (healthy, revisi/digest cocok, galat nol, `config_restored`, `history_hash_preserved`, `visual_conf_tidak_berubah`, sesi sintetis kelas 1-6 = 20). Smoke publik: / 200, /akun 401, /murid/ 303, /cek-kemampuan 200; 32 jalur smoke tanpa 5xx. Tes terarah 163 lulus (kelas unggah, murid http, store, tirai, bukti_tolak_log, golden identity) plus 345 pada 18 berkas kelas; security-review diff: tanpa temuan berkeyakinan tinggi. Unggah sungguhan tidak diuji di produksi (data anak).

**Rollback:** recovery c576780f membuka DB yang sama; tanpa perubahan skema atau data. Approval rilis ini (9957207d) ada di `/opt/osn/rollout-approval.json`; arsipkan ke `approval-consumed-9957207d.json` sebelum `prepare` berikutnya. Cleanup direktori kit lama belum dijalankan.

## Rilis: pagar aksen terang lunas (kontras bintang, nomor jalur, sorot, label amber) — LIVE 1 Desember 2026 (23d5fe9b)

**Deploy:** controlled `deploy-v2` memasang **23d5fe9b** (`23d5fe9b3ae4c2923fbcd4678cae2c2bdf5fa952`, digest `sha256:5e2e9db1…f7c3`) dengan recovery tetap **c576780f** (digest build ulang `sha256:ad3535c0…8b46`), menggantikan 2f5cda7e. Isi: satu commit CSS (kontras): bintang riwayat tugas anak amber tua, nomor jalur selesai halaman orang tua teal tua, sorot amber di kartu putih Latihan Harian orang tua amber tua tebal (sebelumnya amber terang di atas putih), sorot hero teal tua sebagai teks besar tebal, dan pendaftaran amber-di-atas-navy di `design_roles`. Image-swap tanpa migrasi: kontrak `a4343fe8…` tetap, deployer tetap, FLAGS kosong, `visual.conf` tidak disentuh.

**CI:** push 46557504014 dan dispatch 46557592222 hijau (`compatible`/`pair_verified` true). Kit `docs/plan/deploy-aksen-20261201` (turunan `deploy-ketersediaan-20261201`): approval 2f5cda7e diarsipkan ke `approval-consumed-2f5cda7e.json` sebelum `prepare` (`PERSIAPAN_OK`). Hold ±3 menit; backup dan hash cocok, rehearsal C-B-C lulus, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`.

**Verifikasi:** postcheck lulus (healthy, revisi/digest cocok, galat nol, `config_restored`, `history_hash_preserved`, `visual_conf_tidak_berubah`). Smoke publik lewat curl dari server ke https://jagomat.id: / 200, /akun 401, /murid/ 303, /pembayaran 303, /guru 401, /guru/murid 401, /guru/jadwal-tetap 401, /cek-kemampuan 200. Pagar `test_aksen_terang_bukan_teks_kecuali_tercatat` hijau; 1910 tes terarah lulus; tiga tes gagal sudah gagal di 2f5cda7e (F6c, dan dua tes hash byte-identik v2/v3 yang basi sejak kalimat "Ulangi cek kemampuan" ditambah).

**Rollback:** recovery c576780f membuka DB yang sama; tanpa perubahan skema atau data. Approval rilis ini (23d5fe9b) ada di `/opt/osn/rollout-approval.json`; arsipkan ke `approval-consumed-23d5fe9b.json` sebelum `prepare` berikutnya.

## Rilis: Ketersediaan guru 09.00-20.00 + daftar Murid berupa kartu — LIVE 1 Desember 2026 (2f5cda7e)

**Deploy:** controlled `deploy-v2` memasang **2f5cda7e** (`2f5cda7e59ec6be7e1a8d73f8426c7549b7fe037`, digest `sha256:b13923b9…022e`) dengan recovery tetap **c576780f** (digest build ulang `sha256:6be4595f…6e0d`), menggantikan 72f436fa. Isi: satu commit tampilan: grid Ketersediaan selalu 09.00-20.00 (melebar bila ada ruas di luar itu) dengan sel kosong bergaris putus, dan daftar Murid Panel Guru berupa kartu. Image-swap tanpa migrasi: kontrak `a4343fe8…` tetap, deployer tetap, FLAGS kosong, `visual.conf` tidak disentuh.

**CI:** push 46554885298 dan dispatch 46554968271 hijau (`compatible`/`pair_verified` true). Kit `docs/plan/deploy-ketersediaan-20261201` (turunan `deploy-panelguru-20261201`): approval 72f436fa diarsipkan ke `approval-consumed-72f436fa.json` sebelum `prepare` (`PERSIAPAN_OK`). Hold ±3 menit; backup dan hash cocok, rehearsal C-B-C lulus, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`.

**Verifikasi:** postcheck lulus (healthy, revisi/digest cocok, galat nol, `config_restored`, `history_hash_preserved`, `visual_conf_tidak_berubah`). Smoke publik lewat curl dari server ke https://jagomat.id (curl dari laptop gagal resolve DNS saat itu): / 200, /akun 401, /murid/ 303, /pembayaran 303, /guru 401, /guru/murid 401, /guru/jadwal-tetap 401, /cek-kemampuan 200. Tes terarah 1132 lulus; render dicek di desktop; perubahan hanya render (semua nilai di-escape), tanpa pembacaan data baru. Guard `test_aksen_terang_bukan_teks_kecuali_tercatat` tetap merah karena 5 pelanggaran lama.

**Rollback:** recovery c576780f membuka DB yang sama; tanpa perubahan skema atau data. Approval rilis ini (2f5cda7e) ada di `/opt/osn/rollout-approval.json`; arsipkan ke `approval-consumed-2f5cda7e.json` sebelum `prepare` berikutnya.

## Rilis: restyle Panel Guru sisa (menu berlencana, Setelah sesi, Periksa tugas, Mini Class, profil murid) — LIVE 1 Desember 2026 (72f436fa)

**Deploy:** controlled `deploy-v2` memasang **72f436fa** (`72f436fa5840c4e9a59e365fdb0b73223289b2e4`, digest `sha256:b407d559…a50d`) dengan recovery tetap **c576780f** (digest build ulang `sha256:144b9db9…05a8`), menggantikan 3c3f1b94. Isi: tujuh commit tampilan Panel Guru (397d858b..72f436fa): Setelah sesi, Periksa tugas, Ketersediaan, dan Murid memakai panel + menu berlencana; Setelah sesi dua kolom; Periksa tugas kartu soal + antrean; tabel Mini Class bertitik/chip/batang + kartu usul amber; profil murid dua kolom. `panel_guru_aktif` sudah hidup di produksi (revisi pengaturan 5), jadi perubahan langsung terlihat guru. Image-swap tanpa migrasi: kontrak `a4343fe8…` tetap, deployer tetap, FLAGS kosong, `visual.conf` tidak disentuh.

**CI:** push 46538524371 dan dispatch 46538622018 hijau (`compatible`/`pair_verified` true). Kit `docs/plan/deploy-panelguru-20261201` (turunan `deploy-mockup-20261201`): approval 3c3f1b94 diarsipkan ke `approval-consumed-3c3f1b94.json` sebelum `prepare` (`PERSIAPAN_OK`). Hold ±3 menit; backup lima berkas + riset tersalin dan hash cocok, rehearsal C-B-C lulus, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`.

**Verifikasi:** postcheck lulus (healthy, revisi/digest cocok, galat nol, `config_restored`, `history_hash_preserved`, `visual_conf_tidak_berubah`). Dari luar: / 200, /akun 401, /murid/ 303, /pembayaran 303, /guru 401, /guru/periksa 401, /guru/jadwal-tetap 401, /cek-kemampuan 200. Tes terarah 2471 lulus; security-review diff tujuh commit: tanpa temuan berkeyakinan tinggi. Guard `test_aksen_terang_bukan_teks_kecuali_tercatat` merah karena 5 pelanggaran lama (merah juga di aa81b650), bukan dari rilis ini.

**Rollback:** recovery c576780f membuka DB yang sama; tanpa perubahan skema atau data. Approval rilis ini (72f436fa) ada di `/opt/osn/rollout-approval.json`; arsipkan ke `approval-consumed-72f436fa.json` sebelum `prepare` berikutnya.

## Rilis: gaya mockup (orang tua, Laporan Perkembangan, beranda anak, Panel Guru, Pembayaran, Penempatan) + sisa mockup Fase A–F — LIVE 1 Desember 2026 (3c3f1b94)

**Deploy:** controlled `deploy-v2` memasang **3c3f1b94** (`3c3f1b94e037000a968fdb7bd1129bba28dd6624`, digest `sha256:cc243038…8739`) dengan recovery tetap **c576780f** (digest build ulang `sha256:e1fa121f…68bd`), menggantikan a95c3ae6. Isi: 24 commit di atas aa81b650 — Fase A–F sisa mockup (kartu tagihan paket empat keadaan, momen WA bukti transfer disetujui/ditolak, satu alamat `/pembayaran?produk=`, Laporan Perkembangan dengan grafik riwayat, kartu beranda anak, sisa detail mockup F, spanduk nominal kembar) dan gaya mockup (halaman orang tua, Laporan Perkembangan, beranda anak, Panel Guru, Pembayaran, banner Penempatan). Image-swap tanpa migrasi: kontrak `a4343fe8…` tetap (kandidat = recovery), deployer tetap `1be64797…`, FLAGS kosong, `visual.conf` tidak disentuh. Panel Guru tetap di balik `panel_guru_aktif` (bawaan MATI), jadi gayanya belum terlihat di produksi sampai sakelar dinyalakan.

**CI:** push 46521965471 hijau; dispatch 46522070914 hijau (`compatible`/`pair_verified` true). Kit `docs/plan/deploy-mockup-20261201` (turunan `deploy-harga-20261130`; hanya konstanta revisi/TS, target arsip approval, dan manifest yang diganti): approval a95c3ae6 diarsipkan ke `approval-consumed-a95c3ae6.json` sebelum `prepare` (`PERSIAPAN_OK`). Hold ±3 menit; backup lima berkas + riset disalin lokal dan hash cocok, rehearsal C–B–C lulus, `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`.

**Verifikasi:** postcheck lulus (healthy, revisi/digest cocok, galat nol, `config_restored`, `history_hash_preserved`, `visual_conf_tidak_berubah`, sesi sintetis kelas 1-6 = 20). Dari luar: `/` 200, `/akun` 401, `/murid/` 303, `/pembayaran` 303 (anonim ke masuk), `/cek-kemampuan` 200, `/guru` 401. Cleanup 4 direktori; backup disimpan. Tes terarah gabungan (24 berkas tes yang disentuh) lulus; security-review diff 24 commit: tidak ada temuan berkeyakinan tinggi.

**Rollback:** recovery c576780f membuka DB yang sama; tidak ada perubahan skema atau data. Approval rilis ini (3c3f1b94) ada di `/opt/osn/rollout-approval.json`; arsipkan ke `approval-consumed-3c3f1b94.json` sebelum `prepare` berikutnya.

## Rilis: harga Latihan Harian diatur admin + migrasi CHECK `harian_order` — LIVE 30 November 2026 (a95c3ae6)

**Deploy:** controlled `deploy-v2` memasang **a95c3ae6** (`a95c3ae635421a09db4cf57077f55878d89782ec`, digest `sha256:55d6267d…0680`) dengan recovery **c576780f** (`c576780f071740c09f9e933e01f9ffcc8a21eef5`, digest `sha256:042a3faa…9b50`), menggantikan 2c303969. Branch `rilis-20261130-harga-harian` = origin/main e5be6110 + enam komit: c5019338 (empat gerbang konten env-only menjadi sakelar admin), c66b7416 (harga Latihan Harian diatur admin lewat Pengaturan les), d49f9092 (`OSN_DASAR_LENGKAP` menjadi sakelar admin; writer dasar dibaca saat dipakai), c08d9226 (pin recovery), 7fd3bc56 (form Pengaturan les usang ditolak lewat `target_revisi`/409), a95c3ae6 (catatan rilis). **Kontrak bergeser** 352c666e → **a4343fe8** (database.py, schema_harian_langganan.py, harian_langganan_store.py); deployer tetap `1be64797…`; FLAGS kosong dan `visual.conf` tidak disentuh — sakelar konten tidak diubah sama sekali. CI run 46369384107 hijau termasuk gate pasangan (`compatible`/`pair_verified` true).

**Migrasi:** satu-satunya perubahan skema adalah bangun-ulang `harian_order` di `database.siapkan` — CHECK harga dari pasangan `(paket, rupiah)` tetap menjadi rentang + kelipatan (131 trigger disalin, `VERSI_SKEMA` tetap 1, aman dibaca image lama). Ini memperbaiki cacat LIVE: CHECK lama mengunci tahunan Rp349.000 sedangkan harga live Rp299.000, sehingga pembuatan tagihan tahunan Latihan Harian berisiko gagal. Karena itu rilis berjalan mode migrasi terkendali: hold total ±3,4 menit (14.18.59–14.22.25 WIB), backup lima berkas + `riset-konsumen.db` disalin ke lokal dan hash cocok (`BACKUP_LOCAL_HASH_OK`) sebelum skema disentuh, rehearsal C–B–C (`REHEARSAL_ADMIN_C_B_C_OK`), `PEMERIKSAAN_SKEMA_OK`, deploy exit 0, `LIVE_ADMIN_HEALTHY`.

**Kit:** `docs/plan/deploy-harga-20261130` (turunan `deploy-gabungan2-20261130`; probe `HARGA_HARIAN`/`HARGA_HARIAN_LIVE`, `HARGA_BARU` untuk kandidat dan `HARGA_RECOVERY` untuk pin recovery, plus dry-run probe pasca-deploy di sandbox). Approval 2c303969 diarsipkan ke `approval-consumed-2c303969.json` sebelum `prepare`; `prepare` = `PERSIAPAN_OK` untuk kedua image.

**Verifikasi:** postcheck lulus (healthy, revisi/digest cocok, galat nol, `config_restored`, `history_hash_preserved`, `visual_conf_tidak_berubah`, `harga_harian_migrasi_dan_baris_utuh`, sesi sintetis kelas 1-6 = 20). Dari luar: `/`, `/daftar?jalur=cek`, `/cek-kemampuan`, `/kebijakan-privasi` = 200; Caddy tanpa 503. Di DB live: `harian_order` memakai CHECK `rupiah BETWEEN`, tanpa kunci 349000; 9 order bulanan Rp39.000 utuh. Container yang berjalan adalah image kandidat (`f429415d…`). Cleanup 4 direktori; backup disimpan di `/opt/osn/cadangan/deploy-harga-20261130` dan salinan lokal terverifikasi.

**Rollback:** recovery c576780f membuka DB yang sama (CHECK longgar tidak menghalangi) dan harga kembali ke perilaku pin recovery. Data tidak berubah selain skema `harian_order` yang dilonggarkan.

**Security-review:** APPROVE tanpa CRITICAL/HIGH (`docs/plan/2026-11-30-ringkasan-security-review.md`). Dua MEDIUM: nominal transfer kembar lintas dua DB **masih TERBUKA** (keputusan Pemilik; mitigasi operasional: pastikan tak ada tagihan terbuka di pita harga baru sebelum mengubah harga), dan form Pengaturan les usang (diperbaiki 7fd3bc56).

## Rilis gabungan: blueprint cek kelas 1-2 + jadwal tetap guru (tanggal mulai, Ketersediaan, kunci dampak, kabari orang tua) — LIVE 30 November 2026 (2c303969)

**Deploy:** controlled `deploy-v2` memasang **2c303969** (`2c303969582738b8d6c6564d9090893c072a32f1`, digest `sha256:917b22ed…ccec`) dengan recovery tetap **c1778a0** (digest build ulang `sha256:e2aec8c4…ca70`), menggantikan 9ab3a2a6. Satu rilis dari satu terminal: branch `rilis-20261130-kelas12-jadwal` = merge `blueprint-kelas-2` (6 commit) + `jadwal-tetap-mockup` (4 commit) di atas main f5949eff. Isi: cek kelas 1 dan 2 menjadi 20 soal blueprint P1/P2 (kelas 1 materi Pecahan diganti Penjumlahan & pengurangan; operasi <= 20, membilang <= 100; 9 jenis baru per kelas; PG 4 opsi) dan FAQ landing menjadi "20 soal untuk kelas 1, 2, 3, 4, 5, dan 6"; jadwal tetap guru mendapat tanggal mulai berlaku (tabel ADITIF `tetap_mulai`, `VERSI_SKEMA` tetap 1), layar "Ketersediaan saya" sesuai mockup Panel Guru, kunci Setujui/Tetapkan selama ada sesi terdampak (409 tanpa tulis), dan label "Tetapkan pengganti dan kabari orang tua". Image-swap tanpa migrasi: kontrak `352c666e…` tetap, deployer tetap `1be64797…`, FLAGS kosong (`OSN_CEK_BLUEPRINT=1`, `OSN_MATERI_DASAR=1`, `OSN_DASAR_LENGKAP=1`, `OSN_BILANGAN_SEKOLAH=1` sudah hidup; `visual.conf` tidak disentuh). Dispatch CI 46357387204 hijau (push cabang rilis tidak memicu CI karena workflow push hanya `main`). Kit `docs/plan/deploy-gabungan2-20261130` (turunan `deploy-gabungan-20261130`; probe blueprint diperluas ke kelas 1-6 termasuk fallback recovery untuk id sesi kelas 1-2, probe `JADWAL_TETAP`): approval 9ab3a2a6 diarsipkan ke `approval-consumed-9ab3a2a6.json` sebelum `prepare`. Postcheck pertama gagal di kit (bukan aplikasi): sesi sintetis kelas 1-2 di sandbox postcheck tidak menerima `OSN_MATERI_DASAR`/`OSN_DASAR_LENGKAP` sehingga `CekBelumTersedia`; aplikasi sudah live dan sehat, postcheck kit diperbaiki lalu diulang dan lulus (healthy, revisi/digest cocok, galat nol, `config_restored`, `history_hash_preserved`, `visual_conf_tidak_berubah`, sesi sintetis kelas 1-6 = 20, `JADWAL_TETAP_OK`). Smoke publik dari luar: `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`, `/cek-kemampuan` 200 dengan FAQ kelas 1-6, `/guru/jadwal-tetap` 401, `/admin/jadwal/tetap` 404, `/admin/jadwal/kapasitas` 404. Hold situs 12.14.51-12.17.33 WIB (±2,7 menit); cleanup 4 direktori, backup disimpan. Dijalankan dengan `caffeinate -dims`, SSH keepalive, dan pemantauan per langkah. Approval 2c303969 ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

**Rollback:** recovery c1778a0 (atau image 9ab3a2a6) membuka DB yang sama. Tabel `tetap_mulai` diabaikan image lama, sehingga perubahan jadwal yang disetujui dengan tanggal mulai di masa depan langsung berlaku setelah rollback (perilaku turun, bukan gangguan). Sesi blueprint kelas 1-2 jatuh ke paket bawaan lewat `topics.dari_sesi` (label materi bisa salah selama recovery); `PROBE_RECOVERY_BLUEPRINT` membuktikannya. Data tidak berubah.

## Rilis gabungan: sisa mockup akhir + blueprint cek kelas 3 + halaman Pembayaran seragam — LIVE 30 November 2026 (9ab3a2a6)

**Deploy:** controlled `deploy-v2` memasang **9ab3a2a6** (`9ab3a2a6f73d5cca76c7bb68a36bc532afd6a809`, digest `sha256:c95652ff…895a`) dengan recovery tetap **c1778a0** (digest build ulang `sha256:0fdbf22b…5d71`), menggantikan e7dcd38a. Satu rilis dari satu terminal (branch `sisa-akhir-2` + merge `pembayaran-seragam` b925d1ff). Langsung tampil tanpa sakelar: label "Cocok dengan Peta Kemampuan" di pilih kelompok Mini; sesi Mini terlewat + tombol WhatsApp pindah kelompok/jam (kode murid, tanpa nama) di halaman orang tua dan Ruang Anak; "Perubahan per materi" + "Cek ulang berikutnya" di Laporan Perkembangan (hanya dua cek 20 soal); cek kelas 3 menjadi 20 soal (blueprint P3, batas 1.000; tanpa sakelar per kelas, ikut `OSN_CEK_BLUEPRINT=1`); FAQ "20 soal untuk kelas 3, 4, 5, dan 6"; halaman bayar murid berganti susunan seragam (Peta, Paket Belajar, Latihan Harian), akun anak transfer saja (rute QR/Midtrans murid tertutup), pesan Peta murid langsung membuat tagihan transfer. Di balik sakelar Pengaturan les bawaan MATI: `ulangi_soal_aktif` (Ulangi soal salah) dan `xp_level_aktif` (XP/Level). Image-swap tanpa migrasi, kontrak `352c666e…` tetap (tabel baru hanya aditif lazy di latihan.db), deployer tetap. Push CI 46348574260, dispatch 46348667780 hijau. Security review branch (B2, E, Pembayaran): tanpa temuan. Kit `docs/plan/deploy-gabungan-20261130` (turunan `deploy-panelortu-20261130`; probe blueprint diperbarui untuk kelas 3, fallback recovery mencakup id sesi kelas 3): approval e7dcd38a diarsipkan ke `approval-consumed-e7dcd38a.json` sebelum `prepare`; FLAGS kosong. Postcheck lulus (healthy, galat nol, `config_restored`, `history_hash_preserved`, `visual_conf_tidak_berubah`, sesi sintetis kelas 3/4/5/6 = 20). Smoke publik dari luar: `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`, `/cek-kemampuan` 200 dengan FAQ kelas 3. Cleanup 4 direktori, backup disimpan. Dijalankan dengan `caffeinate -dims`, SSH keepalive, dan pemantauan per langkah. Approval 9ab3a2a6 ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Panel Guru + halaman orang tua — LIVE 30 November 2026 (e7dcd38a)

**Deploy:** controlled `deploy-v2` memasang **e7dcd38a** (`e7dcd38a522493d4ef3a99e598e0c1d2692fbe96`, digest `sha256:b9260809…7efd37`) dengan recovery tetap **c1778a0**, menggantikan 704710ce. Isi: Panel Guru sesuai mockup di balik sakelar `panel_guru_aktif` (bawaan MATI: beranda /guru, menu samping, tabel Mini Class + jauh di depan + usul pindah, saran tugas, materi dari soal dibahas, komentar guru di layar Terkirim anak); profil murid guru dan halaman orang tua (Usulan A kartu Peta/kelas, Paket selesai + cek ulang, riwayat pembayaran, Ganti ke tahunan) tanpa sakelar baru. Image-swap tanpa migrasi, kontrak `352c666e…` tetap. Dispatch 46338093920 hijau. Kit `docs/plan/deploy-panelortu-20261130`: approval 704710ce diarsipkan ke `approval-consumed-704710ce.json`. Postcheck lulus; smoke publik `/` 200, `/akun` 401, `/murid/` 303. Approval e7dcd38a ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Cocok kelas guru — LIVE 30 November 2026 (704710ce)

**Deploy:** controlled `deploy-v2` memasang **704710ce** (`704710ceb4e019decc4d1c74b46419bb56a89554`, digest `sha256:53151ac0…a156`) dengan recovery tetap **c1778a0**, menggantikan d97c88f7. Isi: rentang kelas yang diajar per guru (tabel aditif `guru_kelas` di jadwal-private.db, isian di `/admin/jadwal/kapasitas`) menyaring guru pengganti, penempatan Private otomatis, dan ganti guru; guru belum diisi = semua kelas. Image-swap tanpa migrasi, kontrak `352c666e…` tetap. Dispatch 46288848222 hijau. Kit `docs/plan/deploy-sisamockup3-20261130`: approval d97c88f7 diarsipkan ke `approval-consumed-d97c88f7.json`. Postcheck lulus. Approval 704710ce ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Ganti guru ikut memindahkan tugas + kode murid di tagihan, Ruang Anak, Laporan Perkembangan, Peta — LIVE 29 November 2026 (d97c88f7)

**Deploy:** controlled `deploy-v2` memasang **d97c88f7** (`d97c88f7000d5b3ec43e220c27435ef9d1dddff7`, digest `sha256:21610937…776d`) dengan recovery tetap **c1778a0** (digest build ulang `sha256:a1547141…6541`), menggantikan 8e8a897f. Isi: guru baru hasil "Ganti guru" admin ikut tertaut untuk tugas/periksa (guru pengganti karena izin tidak), kode murid di tagihan Paket Belajar, beranda Ruang Anak, Laporan Perkembangan, dan di atas laporan Peta halaman orang tua. Image-swap tanpa migrasi, kontrak `352c666e…` tetap. Dispatch 46276464387 hijau. Kit `docs/plan/deploy-sisamockup2-20261129`: approval 8e8a897f diarsipkan ke `approval-consumed-8e8a897f.json`. Postcheck lulus (healthy, galat nol, `SISA_MOCKUP_LIVE_OK`). Security review diff e520527..d97c88f7: tanpa temuan berkepercayaan tinggi. Approval d97c88f7 ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Sisa mockup Ruang Kerja (kapasitas guru, izin + pengganti, kode murid, Penempatan Murid, jadwal Private otomatis, profil murid guru, ganti paket berstatus, Laporan Perkembangan lengkap) — LIVE 29 November 2026 (8e8a897f)

**Deploy:** controlled `deploy-v2` memasang **8e8a897f** (`8e8a897fb273d1f30b5df1ea75721c498e09bdfe`, digest `sha256:264b6b6f…1209`) dengan recovery tetap **c1778a0** (digest build ulang `sha256:3ca84d28…ea93`), menggantikan 5d84c2f. Isi: Fase 1-7 plan sisa mockup (c74165d..8e8a897f; keputusan Pemilik K-A s.d. K-G 29 Nov 2026). Gerbang kode hidup; sakelar Pengaturan les baru bawaan MATI (`izin_guru_aktif`, `private_otomatis_aktif`, `profil_murid_guru_aktif`, `ganti_paket_status_aktif`, `laporan_lengkap_aktif`), `jadwal_tetap_aktif` bawaan hidup; K-B (penautan anak baru oleh guru) mati di kode. Image-swap tanpa migrasi: kontrak `352c666e…` tidak bergeser (manifest CI), deployer tetap; penyimpanan baru = tabel aditif di latihan.db, jadwal-private.db, guru-catatan.db (tanpa DB baru; tool backup HOST sudah memuat DB itu, tidak dipasang ulang). Dispatch 46274852799 hijau. Kit `docs/plan/deploy-sisamockup-20261129` (diturunkan dari `deploy-ruanganak-20261129`): approval 5d84c2f diarsipkan ke `approval-consumed-5d84c2f.json` sebelum `prepare`; FLAGS kosong. Postcheck lulus (healthy, galat nol, `SISA_MOCKUP_LIVE_OK`, `RUANG_ANAK_LIVE_OK`, smoke rute baru admin 404 / guru 401 anonim). Smoke publik dari luar: `/` 200, `/akun` 401, `/murid/` 303, `/admin/jadwal/kapasitas` 404. Operasi data sesudah deploy: `kode_murid_backfill.py` pratinjau (54 anak tanpa kode) lalu `--terapkan` (54 ditulis), putaran ulang 0. Dijalankan dengan `caffeinate -dims`, SSH keepalive, dan pemantauan per langkah. Approval 8e8a897f ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Ruang Anak les + cek ulang/Laporan Perkembangan + antrean Pesan WhatsApp + Pengaturan les + blueprint cek kelas 6 — LIVE 29 November 2026 (5d84c2f)

**Deploy:** controlled `deploy-v2` memasang **5d84c2f** (`5d84c2f9bbc2e7113a1e28205f40fd02bcb4b3bd`, digest `sha256:9c804c17…57f6`) dengan recovery tetap **c1778a0** (digest build ulang `sha256:58a77a59…48c5`), menggantikan f351c98. Isi: blueprint cek kelas 6 + saran rumah kelas 5-6 + pengganti pengecoh 0 (ac666be, bbd54ef, 0a3b9bb, tertunda sejak 29 Nov sore) dan Ruang Anak les 1a-1d, Fase 2 cek ulang + Laporan Perkembangan, Fase 3 antrean Pesan WhatsApp, templat pesan admin, halaman Pengaturan les (9f4841e..4b2b9ff), dengan gerbang `GURU_TUGAS_AKTIF`, `CEK_ULANG_AKTIF`, `WA_ANTREAN_AKTIF` menyala atas izin Pemilik (bisa dimatikan tanpa rilis di `/admin/kelas/pengaturan-les`). Dispatch pertama (4b2b9ff) GAGAL di verifikasi pasangan (`cetak_bank_berubah`): perubahan tampilan PG ac666be (petunjuk isian eksak disembunyikan) mengubah hash halaman cetak; 5d84c2f menaruhnya di balik flag `OSN_PG_TANPA_PETUNJUK_EKSAK` (bawaan mati, TIDAK dinyalakan di rilis ini: PG tetap menampilkan petunjuk seperti f351c98). Image-swap tanpa migrasi: kontrak `352c666e…` tidak bergeser (manifest CI), deployer tetap `1be64797…`; penyimpanan baru = tabel aditif lazy di latihan.db. Dispatch 46266636973 hijau. Kit `docs/plan/deploy-ruanganak-20261129` (folder host sama namanya), diturunkan dari `deploy-kelas5-20261129`: approval f351c98 diarsipkan ke `approval-consumed-f351c98.json` sebelum `prepare`; FLAGS kosong (`visual.conf` tidak disentuh). Tool backup HOST sudah sama dengan repo (hash diverifikasi), tidak dipasang ulang. Hold situs ±3-4 menit. Postcheck pertama gagal karena asersi FAQ basi di kit (bukan aplikasi); diperbaiki lalu postcheck diulang dan lulus: healthy, galat nol, `config_restored`, `history_hash_preserved`, `visual_conf_tidak_berubah`, sesi cek sintetis kelas 4/5/6 = 20/20/20, `RUANG_ANAK_LIVE_OK`. Smoke publik dari luar: `/` 200, `/akun` 401, `/murid/` 303, `/murid/paket-selesai` 303, `/admin/kelas/pengaturan-les` 404 anonim. Dijalankan dengan `caffeinate -dims`, SSH keepalive, dan pemantauan per langkah. Approval 5d84c2f ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Blueprint cek kelas 5 (20 soal, P5) + FAQ "kelas 4 dan 5" + contoh lembar A4 20 soal — LIVE 29 November 2026 (f351c98)

**Deploy:** controlled `deploy-v2` memasang **f351c98** (`f351c983ea405a6b5130977259a1a00a630ce3e2`, digest `sha256:ebdd5e1f…6108`) dengan recovery tetap **c1778a0** (digest build ulang `sha256:a5a4123e…cc0a`), menggantikan 7e6fa2f. Isi: f41a13b (docstring), 0042210 (contoh lembar A4 = Aisyah 20 soal, skor 75, lima materi), ec20811 (blueprint kelas 5: `desimal_persen_ingat` + perluasan P5 satuan baku, jumlah pecahan beda penyebut, cerita dua langkah, pecahan dari suatu jumlah), 4345222 (tes), f351c98 (FAQ "20 soal untuk kelas 4 dan 5, 15 soal untuk kelas lain"). Isi kelas 5 dan teks FAQ disetujui Pemilik 29 Nov 2026. Image-swap tanpa migrasi: kontrak `352c666e…` tidak bergeser (manifest CI), deployer tetap `1be64797…`. Push CI 46241843692, dispatch 46241897180 hijau (job `pasang` dilewati sesuai desain). Kit `docs/plan/deploy-kelas5-20261129` (folder host sama namanya), diturunkan dari `deploy-blueprint-20261129`: approval 7e6fa2f diarsipkan ke `approval-consumed-7e6fa2f.json` sebelum `prepare`; FLAGS kosong (sakelar `OSN_CEK_BLUEPRINT=1` sudah hidup sejak 7e6fa2f, `visual.conf` tidak disentuh dan postcheck menegaskan hash sama dengan saat prepare). Probe kandidat di sandbox: kelas 4/5/6 = 20/20/15 saat sakelar hidup (dengan `OSN_BILANGAN_SEKOLAH=1`, yang dibutuhkan kelas 5), 15/15/15 saat mati; recovery `dari_sesi` untuk id gabungan kelas 4 dan kelas 5 tanpa galat. Hold situs 15.22.42-15.26.02 WIB (±3,3 menit). Postcheck lulus: healthy, galat nol, `config_restored`, `history_hash_preserved`, `visual_conf_tidak_berubah`, `BLUEPRINT_LIVE_OK` (kelas 4 = 20, kelas 5 = 20, kelas 6 = 15). Smoke publik dari luar: `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`, `/cek-kemampuan` 200 (FAQ "20 soal untuk kelas 4 dan 5" tayang), `/contoh-peta-kemampuan` 200, `/contoh-peta-kemampuan/lembar` 200 (20 soal, skor 75). Cleanup 4 direktori. Dijalankan dengan `caffeinate -dims`, SSH keepalive, dan pemantauan per langkah. Approval f351c98 ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya. Kelas 3 dan 6 menyusul per rilis.

## Sakelar blueprint cek kelas 4 HIDUP (20 soal) + revisi isi tujuh template + copy 20 soal — LIVE 29 November 2026 (7e6fa2f)

**Deploy:** controlled `deploy-v2` memasang **7e6fa2f** (`7e6fa2f30e9927135be8dfd0e9599a9242930610`, digest `sha256:46c29d3c…e82f`) dengan recovery tetap **c1778a0** (digest build ulang `sha256:f5992b54…da5d`), menggantikan 3092741. Image-swap tanpa migrasi: kontrak `352c666e…` tidak bergeser (manifest CI), deployer tetap `1be64797…`. Push CI 46237208327, dispatch 46237249148 hijau (job `pasang` dilewati sesuai desain). Kit `docs/plan/deploy-blueprint-20261129` (folder host sama namanya): approval 3092741 diarsipkan ke `approval-consumed-3092741.json` sebelum `prepare`; `OSN_CEK_BLUEPRINT=1` ditulis CAS ke `/opt/osn/visual.conf` di langkah `deploy` (`flag.json`; `abort` memulihkan). Hold situs 14.23.30-14.26.51 WIB (±3,4 menit). Postcheck lulus: healthy, galat nol, `config_restored`, `history_hash_preserved`, sakelar hidup di kontainer (`BLUEPRINT_LIVE_OK`: kelas 4 = 20 soal, kelas 5 = 15) dan sesi cek SINTETIS kelas 4 = 20 / kelas 5 = 15 di sandbox image kandidat (tmpfs, tanpa `/data`). Smoke publik dari luar: `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`, `/cek-kemampuan` 200 (copy "15–20 soal sesuai kelas" dan FAQ "20 soal untuk kelas 4, 15 soal untuk kelas lain" tayang), `/contoh-peta-kemampuan` 200 ("Kelas 4 · 20 soal"). Cleanup 4 direktori. Dijalankan dengan `caffeinate -dims`, SSH keepalive, dan Monitor per langkah (aturan insiden 29 Nov). Approval 7e6fa2f ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

**Isi (tinjauan isi Pemilik 29 Nov 2026: "c kerjakan semua nya"):** cek gratis kelas 4 yang BARU dimulai kini 20 soal (5 materi x 4 tingkat); cek yang sudah berjalan tetap dengan jumlah soalnya. Revisi template: satuan baku kunci/pengecoh <= 10.000 (km/kg/liter n = 1), pengecoh pecahan "mengurangkan pembilang" dan berbeda nilai, "kotak telur", "dari semua kelerengnya", nama rata-rata bergilir. Copy publik dan contoh laporan kelas 4 / 20 soal / lima materi.

**Rollback:** image 3092741 membaca sesi blueprint (dengan isi template lama bila sakelar tetap 1). Recovery `c1778a0` tidak mengenal topik `cek-blueprint`: `topics.dari_sesi` jatuh ke paket bawaan tanpa galat (dibuktikan `PROBE_RECOVERY_BLUEPRINT` di image recovery saat `prepare`), jadi label materi sesi blueprint bisa salah selama recovery. Mematikan sakelar = hapus baris `OSN_CEK_BLUEPRINT=1` dari `visual.conf` + rilis/restart terkontrol.

## Rilis gabungan: blueprint cek kelas 4 (sakelar mati) + mockup lanjutan 28 Nov — LIVE 29 November 2026 (3092741)

**Deploy:** controlled `deploy-v2` memasang **3092741** (`309274113288c27e6dc2acd6fd3e5072c8320432`) dengan recovery tetap **c1778a0**, menggantikan f5549de. Image-swap tanpa migrasi: kontrak `352c666e…` tidak bergeser, deployer tetap `1be64797…`. Push CI 46205351892, dispatch 46205412026 hijau. Kit `docs/plan/deploy-gabungan-20261129` (folder host `deploy-gabungan2-20261129`). Postcheck lulus (healthy, galat nol, `config_restored`, `history_hash_preserved`, kunci tautan orang tua terpasang di kontainer); smoke publik `/` 200, `/akun` 401, `/murid/` 303; cleanup 4 direktori. Hold situs 13.52-13.55 WIB. Approval 3092741 ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

**Isi:** (1) blueprint cek kelas 4 20 soal (tujuh jenis baru, topik `cek-blueprint`, `cek_materi`, `cek_sesi_blueprint`) di balik `OSN_CEK_BLUEPRINT` (MATI; cek tetap 15 soal sampai dinyalakan; menyalakan butuh baris di `/opt/osn/visual.conf` + rilis/restart dan ganti copy publik "15 soal"); (2) cabang `mockup-lanjutan-28nov` sesi lain atas izin Pemilik: harga tahunan Latihan Harian Rp299.000 dan batas bayar 72 jam, jalur B kelas (`/murid/paket/pilih|ringkasan|terdaftar`, ganti paket), tautan orang tua tanpa login (`/ortu/<token>`, DB `tautan-ortu.db`), catatan sesi guru (`guru-catatan.db`), kartu halaman orang tua, tugas per pertemuan dan antrean periksa guru.

**Konfigurasi host:** `TAUTAN_ORTU_KUNCI` (hex 32 byte, dibuat di host, tidak pernah dicetak) ditambahkan ke `/opt/osn/pendamping.conf` (cadangan `pendamping.conf.bak-20261129`); kunci TIDAK ikut backup DB, hilang/ganti = semua tautan orang tua mati. Tool backup host dipasang ulang (operational_backup.py, backup_harian.py, guru_catatan_bentuk.py, tautan_ortu_bentuk.py; cadangan `.bak-20261129`).

**INSIDEN percobaan pertama:** kit dijalankan 07.18 WIB dari laptop; koneksi SSH putus diam-diam saat `rehearse` (rehearsal di host sebenarnya selesai), proses lokal menunggu tanpa batas, situs tertahan 503 sekitar **07.21-13.49 WIB (±6,5 jam)**. Dipulihkan dengan `drive.py abort` (f5549de healthy, galat nol). Tanpa perubahan data (hold terjadi sebelum deploy, tanpa migrasi). Perbaikan untuk rilis berikutnya: kit kini memakai SSH `ServerAliveInterval=20`/`ServerAliveCountMax=6`, dijalankan dengan `caffeinate`, dan dipantau aktif per langkah. Folder host percobaan pertama `deploy-gabungan-20261129` dibiarkan (berisi backup), tidak di-cleanup.

**Rollback:** recovery `c1778a0` atau image f5549de membuka DB yang sama; DB baru `tautan-ortu.db`/`guru-catatan.db` dibiarkan.

## Peta B tahap 2.1 (aspek berpikir, jenis kesalahan, snapshot Peta v4, laporan v4 + cetak A4 dua halaman) — LIVE 29 November 2026 (f5549de)

**Deploy:** controlled `deploy-v2` memasang **f5549de** (`f5549de181817a4993ecca7ee9999422dfe6f4c9`, digest `sha256:7c802b9b…8a52b`) dengan recovery tetap **c1778a0**, menggantikan 1f239ec. Image-swap tanpa migrasi: sidik kontrak tidak bergeser (`352c666e…`), deployer tetap `1be64797…`, `migrate` hanya pemeriksaan skema. Kit `docs/plan/deploy-peta-b2-20261129` (lokal, gitignored; langkah `arsip-approval` untuk approval 1f239ec, probe `PETA_B2`, postcheck `snapshot_v4`). Push CI 46196452725 dan dispatch 46196512697 hijau (job `pasang` dilewati sesuai desain). Postcheck lulus: healthy, revisi cocok, galat nol, `config_restored`, `history_hash_preserved`, `snapshot_v4` true; smoke publik `/` 200, `/akun` 401, `/murid/` 303; cleanup 4 direktori. Dilakukan 05.27-05.33 WIB (jam sepi). Approval f5549de ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

**Isi (isi disetujui Pemilik 29 Nov 2026):** peta tingkat berpikir 1-4 untuk 49 template cek (`peta_aspek.py`), jenis kesalahan dari label aturan kesalahan pilihan anak (`peta_jenis_kesalahan.py`: K,T konsep; H langkah; B,E,N teliti; salah dan < 10 detik = cepat), snapshot `VERSI_ISI_V4` (butir bertingkat/berjenis, `aspek`, `kesalahan` dengan nomor soal), renderer laporan v4 (seksi Aspek berpikir dan Jenis kesalahan di halaman 2, bar berwarna, cetak tepat 2 halaman A4 untuk 15 soal tipikal; 25 soal dengan nama materi panjang 3 halaman). Nomor soal per jenis kesalahan boleh tampil di halaman orang tua yang dapat dibuka anak (keputusan Pemilik); kode diagnosis, malrule, jawaban, dan kunci tetap tidak keluar. Belum ada: pola salah per materi, prasyarat, blueprint 20 soal (lihat `docs/plan/2026-11-28-peta-b-blueprint-20-soal.md`).

**Rollback:** recovery `c1778a0` atau image 1f239ec membuka DB yang sama. Laporan Peta v4 yang sudah terbit TIDAK terbaca image lama (`periksa_isi` lama menolak versi 4): blok Peta hilang untuk laporan v4 selama rollback.

**Ukuran isi:** v4 15 soal worst case 3.862 karakter (batas kolom 8.000).

## Peta B tahap 1 (waktu per soal, ganti jawaban, snapshot Peta v3, laporan Peta v3) — LIVE 28 November 2026 (1f239ec)

**Deploy:** controlled `deploy-v2` memasang **1f239ec** (`1f239ec68c280591c6855a30e13e09f8060ff512`, digest `sha256:2bd6f6a7…ff1f`) dengan recovery tetap **c1778a0** (digest build ulang `sha256:cf5ac101…427a`), menggantikan 753af38. Image-swap tanpa migrasi: sidik kontrak tidak bergeser (`352c666e…`, manifest CI), `scripts/deploy.py` tidak berubah (deployer `1be64797…`), `migrate` hanya pemeriksaan skema. Situs ditutup ±3 menit (sebelum cron backup 21.45 WIB). Kit `docs/plan/deploy-peta-b-20261128` (lokal, gitignored, turunan kit cache domain dengan langkah `arsip-approval` untuk approval 753af38 dan probe `PETA_B`). Push CI 46154811204 dan dispatch 46154874979 hijau (job `pasang` dilewati sesuai desain). Postcheck lulus: healthy, revisi/digest cocok, galat nol, `config_restored`, `history_hash_preserved`, `snapshot_v3` true; smoke publik `/` 200, `/akun` 401, `/murid/` 303; cleanup 4 direktori. Backup lokal sebelum deploy di `mesin/cadangan/deploy-peta-b-20261128` (ignored). Approval 1f239ec ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

**Isi:** `jawaban.detik` terisi (stempel `t0` di form anak, dibatasi 600 dtk; NULL bila tak sah), tabel aditif `cek_ganti_jawaban` (dipasang lazily, tanpa menggeser sidik kontrak), snapshot Peta `VERSI_ISI_V3` (butir per nomor: detik, ganti, materi; `rata_detik_soal`, `jumlah_cepat`; laporan v1/v2 lama tetap terbaca) dan renderer v3 yang meniru mockup v2 dengan data nyata saja. TIDAK ada aspek berpikir, jenis kesalahan, pola salah, atau prasyarat (datanya belum ada; lihat `docs/plan/2026-11-28-peta-b-blueprint-20-soal.md`).

**Rollback:** recovery `c1778a0` (atau image 753af38) membuka DB yang sama; `cek_ganti_jawaban` dibiarkan (tidak dibaca image lama). Laporan Peta v3 yang sudah terbit TIDAK terbaca image lama (`periksa_isi` lama menolak versi 3): blok Peta hilang untuk laporan v3 selama rollback.

**Diketahui sebelum rilis (bukan dari perubahan ini):** `test_design_roles.py::test_aksen_terang_bukan_teks_kecuali_tercatat` dan `test_pesanan_http_hasil.py::test_renderer_tanpa_token_pesan_byte_identik_dengan_fase_2` sudah gagal di 753af38/main sebelum Peta B.

## Cache domain soal (`generator_domain`) + backup `jadwal-private.db` — LIVE 27 November 2026 (753af38)

**Deploy:** controlled `deploy-v2` memasang **753af38** (`753af3857bcc93b0fcead8ecddd6afdf31d4410d`, digest `sha256:60ba85f2…258f`) dengan recovery tetap **c1778a0** (digest build ulang `sha256:99f475cd…b80f`), menggantikan 670df0d. Image-swap tanpa migrasi: sidik kontrak tidak bergeser (`352c666e…`, manifest CI), `scripts/deploy.py` tidak berubah (deployer `1be64797…`), `migrate` hanya pemeriksaan skema. Situs ditutup ±3 menit (hold sesudah 21.44, dibuka sebelum 21.47 WIB). Kit `docs/plan/deploy-cache-domain-20261127` (lokal, gitignored, turunan kit mockup tanpa langkah `arsip-approval`). Push CI 46017773840 dan dispatch 46017871017 hijau (job `pasang` dilewati sesuai desain). Postcheck lulus: healthy, revisi/digest cocok, galat nol (Traceback/OperationalError/IntegrityError), `config_restored`, `history_hash_preserved`; smoke publik `/` 200, `/akun` 401, `/murid/` 303; cleanup 4 direktori. Backup lokal sebelum deploy di `mesin/cadangan/deploy-cache-domain-20261127` (ignored). Approval 753af38 ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya. Koreksi catatan lama: approval 670df0d TIDAK perlu diarsipkan lagi, sudah diarsipkan di host (`approval-consumed-670df0d.json` di folder kit mockup) dan `/opt/osn/rollout-approval.json` kosong saat rilis ini dimulai.

- **Isi:** optimasi murni, tanpa perubahan perilaku. `generator_domain.domain_sidik` (`lru_cache` per fungsi template, enumerator, `template_id`, level) menyimpan sidik jari dan indeks domain parameter, bukan objek `Soal`; dipakai `generator._soal_unik_per_lembar` (topik `unik_per_lembar`: matematika-awal, bilangan-dasar) dan `kurikulum_kelas_hitung._variasi_domain` (admin kurikulum). Plan lokal `docs/plan/2026-11-27-cache-domain-generator.md`. Ikut tayang commit backup `jadwal-private.db` (ad3e27c, dd6e51a); tool backup HOST sudah terpasang sebelumnya.
- **Bukti kesetaraan (seed disimpan di DB, lembar harus identik):** snapshot 1.472 kombinasi topik x level x seed (dua profil env) identik byte-per-byte sebelum/sesudah; tes baru `test_generator_domain_cache.py` (38 tes) membandingkan dengan implementasi referensi lama (hasil dan state RNG) termasuk jalur cadangan dan sidik jari kembar; 10 mutasi tertangkap; review adversarial Sonnet tanpa temuan CRITICAL/HIGH (differential 228 run terhadap HEAD, 0 beda). Probe rilis `PROBE_DOMAIN` (di image kandidat dan di container live) membandingkan `buat_lembar` dengan implementasi referensi untuk semua topik unik x level: lulus.
- **Dampak terukur:** lembar matematika-awal hangat 0,9-1,6 ms di container live (sebelumnya ±190-710 ms di laptop); lembar pertama per template/level di setiap proses membayar sekali 0,7-2,5 dtk (cache dingin; opsional: panaskan saat start). `/admin/kurikulum` hit pertama per proses ikut berbagi cache yang sama. Tambahan memori kekal terburuk ±19 MB per proses (38 entri, ±79 ribu sidik jari).
- **Celah/temuan terpisah:** `test_topic_basic_numbers_batch3.py::test_render_pg_murid_cetak_dan_guru_meng_escape_opsi` gagal juga pada dd6e51a (sebelum perubahan ini; asersi escape `&lt;` opsi PG), perlu diperiksa sendiri. Kontrak `Topik.domain_parameter` mensyaratkan hasil tuple/list (enumerator generator atau `None` kini galat `TypeError`, tidak terjangkau di produksi).
- **Rollback:** recovery `c1778a0` (atau image 670df0d) membuka DB yang sama; cache hanya di memori proses, tidak ada data/skema yang berubah.

## Mockup 27 Nov (kartu Peta A+A2, Private hibrida, daftar tunggu Mini, laporan Peta v2, .ics) — LIVE 27 November 2026 (670df0d)

**Deploy:** controlled `deploy-v2` memasang **670df0d** (`670df0de622da4b5f62bbc3bc1d43a6ad5b73002`, digest `sha256:e0790ec9…22c3`) dengan recovery tetap **c1778a0** (digest build ulang `sha256:8fac59df…f5c2`), menggantikan c25453b. Image-swap tanpa migrasi: sidik kontrak HEAD sama dengan recovery (dihitung lokal dengan `PROBE_KONTRAK`, dan oleh CI: `352c666e…`), jadi tanpa pin recovery baru; `scripts/deploy.py` tidak berubah (deployer `1be64797…`). Situs ditutup ±4 menit (hold ±20.51 sampai dibuka 20.55 WIB). Postcheck lulus: healthy, smoke `/` 200, `/akun` 401, `/murid/` 303, `/murid/paket` 303, `/contoh-peta-kemampuan` 200, `snapshot_v2` true, nol galat di log. Approval 670df0d ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya (approval c25453b sudah diarsipkan sebagai `approval-consumed-c25453b.json`).

Rentang `c25453b..670df0d` memuat juga fitur guru 3c (tugas), 2b (koreksi admin), dan 3d (jadwal tetap guru) milik sesi lain. Gerbang `GURU_TUGAS_AKTIF` dan `GURU_JADWAL_TETAP_AKTIF` tetap **mati** di kode, jadi `guru-tugas.db` dan `guru-jadwal-tetap.db` tidak dibuat; tool backup HOST belum perlu memuatnya sampai gerbang dinyalakan.

- **Isi:** kartu Peta Kemampuan di halaman orang tua (sebelum bayar kartu gelap satu tombol; setelah lunas chip, harga Private/Mini Class, satu tombol Daftar kelas); potongan deposit = `pesanan_order.rupiah` (CHECK `kelas_tagihan` tetap sebagai pengaman fail-closed, `DepositTidakSah`); kelompok Mini penuh tampil "penuh" + daftar tunggu (`tunggu_mini`); jadwal Private hibrida (2 hari + 1 jam, `private_pola_pengajuan`, persetujuan tim; tabel lewat `DDL_TAMBAHAN`, `VERSI_SKEMA` tetap 1, tabel dibuat lazy saat tulis pertama); `GET /murid/paket/kalender.ics`; laporan Peta v2 (grid benar/salah per nomor, dilewati, perkiraan waktu, saran di rumah) + cetak A4 (SKRIP_CETAK berhash CSP). Laporan otomatis baru terbit versi 2; v1 yang sudah terbit tetap terbaca. Rincian di spec.md dan context.md.
- **Review keamanan (sub-agen Sonnet, 27 Nov 2026):** tidak ada temuan dengan keyakinan >80%; modul baru dibaca penuh, diff berkas lama sebagian.
- **Dua probe usang di kit diperbaiki saat rilis (bukan bug kode):** `PROBE_HARGA_BARU` masih memakai `hitung_rincian(deposit_aktif=...)` (kini `potongan_deposit`) sehingga `prepare` gagal sebelum hold; dan asersi `reopen`/postcheck `DAFTAR_GURU harus mati` usang karena Pemilik menyalakan sakelar admin `DAFTAR_GURU` lewat DB setelah c25453b (`dari_env=False`), jadi `reopen` tertahan ±2 menit setelah deploy. Kit baru hanya menjaga env fallback (`dari_env()` False) dan tidak mengasersikan status sakelar admin. Pelajaran: asersi kit yang mengunci status sakelar admin harus dibuang atau mengikuti keadaan live.
- **Backup `jadwal-private.db` (27 Nov 2026 21.08 WIB, commit ad3e27c, lokal):** didaftarkan ke `OPSIONAL` di `scripts/operational_backup.py` dan `scripts/backup_harian.py` (+ validator skema lewat `mesin/jadwal_private_bentuk.py`, tabel aditif tidak diwajibkan). Tool host dipasang: `/opt/osn/backup-tool/scripts/operational_backup.py`, `/opt/osn/backup-harian/backup_harian.py`, dan `mesin/jadwal_private_bentuk.py`, `guru_tugas_bentuk.py`, `guru_jadwal_tetap_bentuk.py` di `/opt/osn/backup-tool/mesin/` (hash diverifikasi, cadangan `*.bak-20261127b`; validator lolos terhadap DB live). Bukti cron 21.45 dicatat terpisah.
- **Celah yang diketahui:** masa akses paket mulai saat bukti disetujui sehingga anak di daftar tunggu bisa kehilangan kelayakan sebelum kursi tersedia; tanpa notifikasi otomatis kursi kosong (email E2 belum ada); 13 teks templat saran/rekomendasi (`peta_saran_rumah.DAFTAR_TEKS_TEMPLAT`) menunggu cek Pemilik; render browser (termasuk cetak A4) belum dilihat.
- **Rollback ke c25453b:** recovery `c1778a0` membuka DB yang sama. Kartu Peta/kelas kembali ke bentuk lama; pengajuan pola Private dan entri daftar tunggu yang sudah masuk tersembunyi (tabel tetap di `jadwal-private.db`, diabaikan); laporan Peta v2 yang sudah terbit tidak terbaca renderer lama (v1 saja) sehingga blok Peta hilang untuk laporan baru sampai kandidat dipasang lagi. Data tidak berubah.

## Kode anak guru (Fase 3b) + antrean jurnal + fitur guru Fase 1/2a/3a — LIVE 27 November 2026 (c25453b)

**Deploy:** controlled `deploy-v2` memasang **c25453b** (`c25453b57cbcd1f4fd5eccccb1a9f79c7ac31383`, digest `sha256:7abb385c…4cf8`) dengan recovery **c1778a0** (digest build ulang `sha256:5cb64c03…1659`), menggantikan 8966b75. Image-swap tanpa migrasi (kontrak `352c666e…` tidak bergeser), deployer tetap `1be64797…`; `migrate` hanya pemeriksaan skema. Kit `docs/plan/deploy-kode-anak-20261127` (izin Pemilik 27 Nov 2026): approval 8966b75 diarsipkan ke `approval-consumed-8966b75.json`, `PERSIAPAN_OK`, backup lima file + riset, rehearsal C–B–C, hash backup lokal cocok, deploy, `reopen` dan postcheck hijau (galat nol, `history_hash_preserved`), cleanup 4 direktori. Push CI 45913863527 dan dispatch 45913917484 hijau (job `pasang` dilewati sesuai desain). Tool backup HOST dipasang sebelum deploy (`/opt/osn/backup-tool` dan `/opt/osn/backup-harian/backup_harian.py`; cadangan lama `py-sebelum-20261127.tgz` dan `backup_harian.py.bak-20261127`).
Rentang yang tayang `8966b75..c25453b` memuat juga fitur guru Fase 1 (Jadwal/Kelas saya), Fase 2a (kehadiran/jurnal, antrean admin) dan 3a (jadwal anak), bukan hanya kode anak. `PERTEMUAN_WAJIB_SEJAK` = `2026-11-27T17:00:00` (28 Nov 2026 00.00 WIB). `guru-tautan.db` dan `guru-pertemuan.db` dibuat lazy saat tulis pertama (belum ada saat deploy). Approval c25453b ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

Catatan rilis lokal sebelum deploy (histori):
- **Mode:** image-swap tanpa migrasi. Sidik kontrak HEAD dihitung lokal dengan `PROBE_KONTRAK` pada pohon `mesin/` HEAD dan pohon recovery `c1778a0`: keduanya **352c666e…**, jadi recovery tetap **c1778a0** dan tanpa pin baru. `scripts/deploy.py` tidak berubah sejak 8966b75 (hash `1be64797…`), jadi tanpa `install-deployer`. Dua berkas backup (`operational_backup.py`, `backup_harian.py`) berubah di `scripts/`; keduanya bukan bagian sidik kontrak.
- **DB baru:** `guru-tautan.db` dibuat lazy saat tulis pertama (0600). Tabel `kode_anak`, `kode_cabut`, `permintaan`, `putusan`, `percobaan_gagal`, append-only, hanya hash SHA-256 kode. Tanpa bump `user_version` admin; berkas `guru-pertemuan.db` (Fase 2a) juga lazy.
- **Syarat sebelum deploy:** tool backup HOST (`/opt/osn/backup-tool`, `/opt/osn/backup-harian/backup_harian.py`) sudah memuat `guru_tautan_bentuk.py` dan `guru-tautan.db` di daftar opsional; untuk 3c dan 3d (belum dirilis) juga `guru_tugas_bentuk.py` + `guru-tugas.db` dan `guru_jadwal_tetap_bentuk.py` + `guru-jadwal-tetap.db`; gerbang `GURU_TUGAS_AKTIF` dan `GURU_JADWAL_TETAP_AKTIF` dinyalakan di commit rilis itu. Gerbang `KODE_ANAK_AKTIF` dan `PERTEMUAN_WAJIB_SEJAK` dinyalakan di commit rilis; cutoff default `2026-11-27T17:00:00` (28 Nov 2026 00.00 WIB), geser bila deploy lebih lambat.
- **Kit:** `docs/plan/deploy-kode-anak-20261127` (lokal, gitignored) diturunkan dari kit `deploy-tagihan-20261126`: migrate = pemeriksaan skema saja, `PROBE_KODE_ANAK` (sandbox kandidat dan live), tanpa `install-deployer`, arsip approval 8966b75 sebelum `prepare`. Penanda `@@REV_KANDIDAT@@` dan `release-manifest.json`/`submission-pair.json` diisi setelah push dan dispatch CI membangun image kandidat.
- **Rollback:** recovery `c1778a0` membuka DB yang sama. Fitur kode anak hilang di sisi guru, orang tua, dan admin; `guru-tautan.db` tetap ada dan diabaikan; permintaan menunggu hilang dari pandangan sampai kandidat dipasang lagi. Data tidak berubah.

## Tagihan berdampingan + hapus/pulihkan tagihan (`tagihan_*`) — LIVE 26 November 2026 (8966b75)

**Deploy:** controlled `deploy-v2` memasang **8966b75** (`8966b75d80472248bb985c51c5be00f805623c28`, digest `sha256:40637a75…59f9`) dengan recovery BARU **c1778a0** (`c1778a006ec3deb055d259b3e1a38f7ce867bad5`, branch `recovery-tagihan`, digest `sha256:8174d275…98bc`), selesai ±14.47 WIB (situs ditutup ±3,5 menit: hold 14.43.52), menggantikan 8b9b30a. Kontrak BERGESER `9d20466` -> `352c666e…` (schema_tagihan_catatan, kelas_store). Deployer BARU `1be64797…a933` (cadangan lama `osn-deploy.bak-20261126T144154`, hash lama `7d1ff8a5…9018`). Approval 8b9b30a diarsipkan lebih dulu (`approval-consumed-8b9b30a.json`); `/opt/osn/rollout-approval.json` kini milik 8966b75 dan **harus diarsipkan sebelum rilis berikutnya**. Migrasi aditif `tagihan_*` nyata di dalam hold setelah backup lima berkas + riset terverifikasi dan tersalin lokal (`mesin/cadangan/deploy-tagihan-20261126/`): `tagihan_catatan` 0 baris, `user_version` tetap 9, validasi `kelas_*`+`tagihan_*` hijau, recovery c1778a0 membuka DB; rehearsal C-B-C hijau; pasangan CI `pair_verified` (`tagihan_pair_checks` 8); postcheck hijau (revision/digest cocok, healthy, 0 Traceback/OperationalError/IntegrityError, `config_restored`, `history_hash_preserved`, smoke `/` 200, `/akun` 401, `/murid/` 303 dan rute admin baru 404 anonim); cleanup 4 direktori. Kit: `docs/plan/deploy-tagihan-20261126/` (gitignored, turunan kit Peta copy + install-deployer + migrasi). `PAKET_BELAJAR` tidak diubah (sakelar DB tetap).

**Isi:** beberapa tagihan Paket Belajar terbuka berdampingan (satu per paket), hapus tagihan tanpa bukti dan pulihkan saat paket yang sama dipilih lagi dalam jendela bayar (deposit Peta tidak pernah terpotong dua kali), `/murid/paket` selalu menampilkan daftar + kartu tagihan, banner tagihan Paket Belajar dan Latihan Harian, admin "Semua pembayaran" menampilkan nama anak dan akun login, tombol kembali murid ke Halaman Ayah/Bunda, font/angka bayar, "ganti paket" dipensiunkan.

- **Rollback:** recovery c1778a0 memahami `tagihan_catatan` (membawa `kelas_store`/`kelas_status`/`kelas_batal` main); rollback ke `d91a1c5` atau lebih lama mengabaikan tabel itu, sehingga tagihan yang sudah dihapus pengguna tampak terbuka lagi sampai jendela bayar (24 jam) lewat. Data tidak berubah.
- **Belum diverifikasi:** anchor `test_pytest_shard` untuk c1778a0 (27849) diturunkan dari recovery sebelumnya tanpa collect-only (cabang recovery tidak menambah berkas tes).
- Batas yang diketahui: setelah Mini dihapus lalu Private mengambil deposit dan lunas, memilih Mini lagi ditolak sampai tagihan Mini lama habis (maks 24 jam).

## Copy Peta + antrean tanpa masa tunggu — LIVE 26 November 2026 (8b9b30a)

**Deploy:** controlled `deploy-v2` memasang **8b9b30a** (`8b9b30ab2fbb2c5bbae6d09bd9f3f14c424fd7d7`, digest `sha256:46612d26…acc7`) dengan recovery `d91a1c5` (digest build ulang `sha256:15c2ef9a…5978`), selesai 11.38 WIB (situs ditutup ±4 menit), menggantikan d420a24. Image-swap: tanpa migrasi (`migrate` = pemeriksaan skema), kontrak tetap `9d20466…`, deployer tetap `7d1ff8a5…`, `visual.conf` tidak disentuh, tanpa flag/env baru dan sakelar tidak berubah. Approval d420a24 diarsipkan lebih dulu (`approval-consumed-d420a24.json`); `/opt/osn/rollout-approval.json` kini milik 8b9b30a dan harus diarsipkan sebelum rilis berikutnya. Rehearsal C–B–C hijau, backup lima berkas + riset terverifikasi dan tersalin lokal (`mesin/cadangan/deploy-peta-copy-20261126/`), probe kandidat termasuk `PROBE_RILIS_COPY`, postcheck hijau (revision/digest cocok, healthy, 0 Traceback/OperationalError/IntegrityError, `config_restored`, `history_hash_preserved`), smoke 23 rute, cleanup 4 direktori. Kit: `docs/plan/deploy-peta-copy-20261126/` (gitignored, turunan kit Peta otomatis).

- **Isi:** copy keputusan Pemilik 26 Nov: stiker hero Peta "Langsung terbit" (sebelumnya "Laporan otomatis"), potongan voucher "kelas Jagomat", FAQ privasi cek "tim Jagomat". Antrean admin "Peta dibayar, laporan belum terbit" kini selalu tingkat **penting** tanpa masa tunggu 48 jam, dengan kalimat "Laporan belum terbit otomatis; periksa bahan cek atau terbitkan manual."
- **Terverifikasi di publik (`https://jagomat.id`):** `/`, `/paket-coba`, `/cek-kemampuan` 200; `/paket-coba` memuat "Langsung terbit" dan tidak lagi memuat "Laporan otomatis"; FAQ `/cek-kemampuan` memuat "tim Jagomat"; `/akun` 401, `/murid/` 303, rute admin anonim 404.
- **Tidak diuji di produksi:** butir antrean baru dengan order nyata (smoke tidak menyentuh data anak; bukti = tes lokal + mutasi + probe modul di postcheck).
- **Rollback ke image lama (d420a24):** recovery `d91a1c5` membuka DB yang sama (tanpa migrasi); stiker/FAQ/voucher kembali ke teks lama dan butir antrean kembali dua tingkat dengan masa tunggu 48 jam. Tidak ada data yang berubah.

## Peta otomatis — LIVE 26 November 2026 (d420a24)

**Deploy:** controlled `deploy-v2` memasang **d420a24** (`d420a24ee36d3923882ea8c682f71973a8ea9b6a`, digest `sha256:87dd526a…7ce6`) dengan recovery `d91a1c5` (digest build ulang `sha256:5900e2af…d48f`), selesai ±10.44 WIB (situs ditutup ±3 menit), menggantikan 482e80a. Image-swap tanpa migrasi (`migrate` = pemeriksaan skema), tanpa pin recovery baru, kontrak tetap `9d20466…` (manifest CI), deployer tetap `7d1ff8a5…`, `visual.conf` tidak disentuh. Approval 482e80a diarsipkan lebih dulu (`approval-consumed-482e80a.json`); `/opt/osn/rollout-approval.json` kini milik d420a24 dan harus diarsipkan sebelum rilis berikutnya. Rehearsal C–B–C hijau, backup terverifikasi dan tersalin lokal, postcheck hijau (tanpa Traceback/OperationalError/IntegrityError), cleanup dan smoke publik lulus. Kit: `docs/plan/deploy-peta-otomatis-20261126/` (gitignored, turunan kit jadwal Private; asersi copy `COPY_PEMBATALAN` diterima "tidak bisa"/"tidak dapat" dikembalikan).

Image-swap tanpa migrasi (tanpa skema baru; `peta_otomatis.py` bukan berkas store/schema/database/migrat); probe tabel `peta_laporan` tetap lulus. Order lunas yang laporannya belum terbit ikut terbit saat halaman orang tuanya dibuka (bila bahan cek masih dalam retensi 30 hari); TIDAK dipicu saat rilis (smoke tidak menyentuh data anak), jadi hasilnya belum diamati di produksi. Rollback = swap image lama; laporan otomatis yang sudah terbit tetap ada dan tampil dengan lencana "Ditinjau Guru" di image lama. **Tidak diuji di produksi:** penerbitan sungguhan (bukti = tes lokal + mutation + security review + postcheck impor modul).

**Koreksi sakelar:** `PAKET_BELAJAR` **AKTIF** sejak 25 Nov 2026 12.26 WIB (diubah admin, sengaja oleh Pemilik); semua catatan "tetap MATI" di bagian bertanggal di bawah ini mencerminkan keadaan saat rilis masing-masing, bukan keadaan sekarang.

## Jadwal Private oleh orang tua — LIVE 26 November 2026 (482e80a)

**Deploy:** controlled `deploy-v2` memasang **482e80a** (`482e80a00acaccfbd9814f9ba542f68aed042144`, digest `sha256:a7897d0b…2a18`) dengan recovery `d91a1c5` (digest build ulang `sha256:17a20b91…0b77`), selesai 05.25 WIB (situs ditutup ±3 menit), menggantikan f8be3e0. Image-swap: tanpa migrasi (`migrate` = pemeriksaan skema), tanpa pin recovery baru, kontrak tetap `9d20466…` (manifest CI), deployer tetap `7d1ff8a5…`, `visual.conf` tidak disentuh. Approval f8be3e0 diarsipkan lebih dulu (`approval-consumed-f8be3e0.json`); `/opt/osn/rollout-approval.json` kini milik 482e80a. Rehearsal C–B–C hijau, backup terverifikasi dan tersalin lokal, postcheck hijau (`/admin/kelas/private` anonim 404, `paket_belajar_mati` true, healthy), cleanup dan smoke publik lulus. Kit: `docs/plan/deploy-jadwal-private-20261126/` (gitignored, turunan kit jurnal).
- **Fitur:** admin membuka slot di `/admin/kelas/private`; orang tua (di balik sakelar `PAKET_BELAJAR`, MATI) mengajukan slot dari `/murid/paket`; admin menyetujui (`jadwal_store.tempatkan`) atau menolak. Rincian di spec.md ("Orang tua mengajukan jadwal Private"). Penyimpanan DB terpisah `/data/jadwal-private.db` (belum ada di produksi sampai admin membuat slot pertama).
- **Sakelar:** `PAKET_BELAJAR` tetap MATI, jadi sisi orang tua tidak terjangkau; sisi admin sudah bisa dipakai untuk menyiapkan slot. Nyalakan sakelar hanya setelah jadwal Private dan hal terbuka lain beres dan diputuskan Pemilik.
- **Security review (sub-agen Sonnet, 26 Nov 2026):** tidak ada CRITICAL/HIGH; empat LOW: dua diperbaiki (pembuatan berkas `O_EXCL|O_NOFOLLOW`, indeks `private_pengajuan(order_id,id)`), dua didokumentasikan (cek slot-terisi saat Setujui tidak atomik terhadap penempatan manual bersamaan; slot dapat ditahan sampai admin Tolak). Berkas jurnal status guru ikut dikeraskan.
- **Celah (P7g-2, follow-up Pemilik):** berkas contoh soal Lomba (`/data/contoh-lomba/`) dan riwayat metadata/pemetaannya (`/data/lomba-contoh.db`) tidak ikut bundle backup; skrip backup sengaja belum diubah.
- **Celah:** `jadwal-private.db` tidak ikut bundle backup harian (validasi per berkas di `scripts/operational_backup.py` dan skrip host; butuh pekerjaan terpisah). Penempatan final ada di `admin-control.db` (ikut backup).
- **Rollback ke image lama (f8be3e0):** rute `/admin/kelas/private` dan rute orang tua hilang; berkas jadwal-private.db diabaikan; penempatan yang sudah disetujui tetap sah (baris `jadwal_penempatan` biasa).
- **Tidak diuji di produksi:** alur membuat slot/mengajukan/menyetujui sungguhan (tidak membuat data nyata); bukti = tes lokal (domain, admin, orang tua, mutasi), security review, postcheck, dan probe live (baca tanpa membuat berkas). Cek setelah slot pertama dibuat: berkas muncul di `/opt/osn/data` dan halaman `/admin/kelas/private` menampilkannya.
- **Temuan terpisah:** `test_jadwal_rilis_mutation[probe-image-tanpa-foreign-key-check]` sudah gagal di `aa48946` (sebelum perubahan ini); perlu diperiksa sendiri.

## Jurnal status guru + sensor_cleanup nonaktif-admin — LIVE 26 November 2026 (f8be3e0)

**Deploy:** controlled `deploy-v2` memasang **f8be3e0** (`f8be3e03b5dabcbd45cbd7906066b9fd902d0525`, digest `sha256:6e766aaf…29c3`) dengan recovery `d91a1c5` (digest build ulang `sha256:861b5c52…0f31`), selesai 00.40 WIB (situs ditutup ±3 menit), menggantikan 7ca9ac9. Image-swap: tanpa migrasi (`migrate` = pemeriksaan skema), tanpa pin recovery baru, kontrak tetap `9d20466…` (dibuktikan manifest CI), deployer tetap `7d1ff8a5…`, `visual.conf` tidak disentuh. Approval 7ca9ac9 diarsipkan lebih dulu (`approval-consumed-7ca9ac9.json`); `/opt/osn/rollout-approval.json` kini milik f8be3e0 dan harus diarsipkan sebelum rilis berikutnya. Rehearsal C–B–C hijau, backup terverifikasi dan tersalin lokal, postcheck hijau (rute nonaktifkan/aktifkan dan `/admin?section=riwayat&sumber=guru` anonim 404, healthy), cleanup dan smoke publik lulus. Kit: `docs/plan/deploy-jurnal-guru-20261126/` (gitignored, turunan kit 7ca9ac9).
- **Jurnal status guru:** DB terpisah `/data/guru-status-jurnal.db` (env `GURU_STATUS_JURNAL_DB`), dibuat lazy saat aksi nonaktifkan/aktifkan pertama (belum ada berkas di produksi sampai itu terjadi; `/data` dimiliki uid 10001 dan rw, sama dengan `sakelar.db`). Modul `guru_status_jurnal.py` bukan berkas kontrak. Append-only, hanya id akun, tampil di tab "Status guru" Riwayat admin. Gagal tulis jurnal hanya masuk log; aksi tetap sah. **Celah:** berkas ini tidak ikut bundle backup (`scripts/backup_harian.py` `OPSIONAL` dipasang di host; menambahkan `guru-status-jurnal.db` butuh pemasangan skrip host terpisah).
- **`sensor_cleanup`:** tidak lagi menyapu data sensor akun nonaktif-admin (retensi biasa tetap berlaku); tombstone dan nonaktif tanpa marka tetap disapu. Produksi `SENSOR_KOLEKSI_SIAP=1`. Catatan rollback: image recovery `d91a1c5` tetap menyapu data akun nonaktif.
- **Rollback ke image lama (7ca9ac9):** tab "Status guru" hilang (`sumber=guru` → 404), berkas jurnal diabaikan tanpa merusak data, dan sapuan sensor kembali menghapus data akun nonaktif-admin.
- **Tidak diuji di produksi:** aksi nonaktifkan/aktifkan sungguhan (tidak membuat/mengubah akun); bukti = tes lokal + mutasi + postcheck + probe live (jurnal dibaca tanpa membuat berkas). Cek setelah aksi nonaktifkan pertama: berkas jurnal muncul di `/opt/osn/data` dan baris tampil di tab "Status guru".

## Nonaktifkan guru oleh admin — LIVE 25 November 2026 (7ca9ac9)

**Deploy:** controlled `deploy-v2` memasang **7ca9ac9** (`7ca9ac9f60ccb904cb5532e6ebdabc6208e634ac`, digest `sha256:8c9f25e8…97fe`) dengan recovery `d91a1c5` (digest build ulang `sha256:8c05fdd0…84f1`, revisi sama dengan rilis sebelumnya tetapi digest berbeda karena build tidak reproducible), selesai 21.44 WIB (situs ditutup ±3 menit). Image-swap sungguhan: tanpa migrasi (`migrate` = pemeriksaan skema `harga_*`), tanpa pin recovery baru, tanpa `install-deployer` (deployer tetap `7d1ff8a5…9018`), `visual.conf` tidak disentuh. Approval f434094 diarsipkan lebih dulu (`approval-consumed-f434094.json`). Rehearsal C–B–C hijau, backup terverifikasi dan tersalin lokal, postcheck hijau (`/admin/guru/nonaktifkan` dan `/aktifkan` anonim 404, healthy), cleanup dan smoke publik lulus. Aksi nonaktifkan/aktifkan TIDAK diuji di produksi (tidak membuat atau mengubah akun; bukti = tes lokal + postcheck). Halaman konfirmasi memperingatkan penghapusan data sensor (lihat bawah). Kit: `docs/plan/deploy-nonaktifkan-guru-20261125/` (gitignored, turunan kit harga: `migrate` jadi pemeriksaan, tanpa `install-deployer`, probe harga tidak lagi menuntut harga awal).

Jalur Kritis (auth/sesi); rincian perilaku di spec.md ("Admin menonaktifkan / mengaktifkan kembali guru"). Catatan rilis:
- **Image-swap tanpa migrasi dan tanpa pin recovery baru**, seperti rilis cf97b4d. Tidak ada skema baru dan tidak ada berkas kontrak yang berubah; sidik kontrak lokal tetap **9d204665…**, jadi `recovery_revision` tetap **d91a1c5**, langkah `migrate` hanya pemeriksaan, dan tidak perlu `install-deployer` (hash deployer sudah `7d1ff8a5…`).
- Approval f434094 sudah diarsipkan; rilis berikutnya mulai dari keadaan tanpa `/opt/osn/rollout-approval.json` (dibuat `prepare`, diarsipkan lagi sebelum rilis sesudahnya).
- **Flag `SENSOR_KOLEKSI_SIAP=1` di produksi (dicek read-only 25 Nov 2026, env container `osn-mesin`; tidak ada di `visual.conf`):** `sensor_cleanup` menghapus episode dan chat sensor akun `dinonaktifkan` pada putaran maintenance berikutnya. Hanya berdampak pada guru yang ikut consent sensor, dan penghapusan itu tidak kembali saat guru diaktifkan lagi. Perilaku ini sudah berlaku untuk semua akun nonaktif; fitur ini hanya menambah jalur admin menuju keadaan itu.
- **Rollback ke image lama:** rute `/admin/guru/*` hilang (404) dan chip "nonaktif" tidak tampil; guru yang sudah dinonaktifkan tetap terkunci (sinyal `dinonaktifkan` dan `revisi_auth` dihormati kode lama; penanda `nonaktif_admin` diabaikan), hanya tidak bisa diaktifkan kembali dari admin sampai image baru dipasang lagi.
- **Tanpa jurnal /admin/riwayat** (di rilis ini; jurnal menyusul di f8be3e0, lihat bagian atas). Cek setelah deploy: `/admin/guru/nonaktifkan` anonim 404; nonaktifkan lalu aktifkan guru sintetis dan pastikan login/cookie lama mati; koordinator lembaga ditolak.

## Perbaikan hasil uji penguji (butir QA 1-9, 12) — LIVE sejak 25 November 2026 (lihat bagian deploy di bawah)

Sepuluh commit lokal di `main` (201f585 sampai commit antrean "belum ditempatkan"; di antaranya ada commit harga sesi lain,
jadi pisahkan sebelum push). Rincian perilaku di spec.md (Paket Belajar, "Perbaikan hasil uji penguji"). Untuk rilis:
- **Tanpa migrasi, tanpa pin recovery baru.** Tidak ada berkas bernama schema/migrat/database/store yang berubah di commit
  QA (dicek dengan daftar nama dari `deploy.PROBE_KONTRAK`); modul baru `kelas_ganti`, `kelas_peserta`, `peta_hero` sengaja
  bukan berkas `*store*`. Commit harga sesi lain (skema `harga_*`) TERPISAH dan punya urusan kontrak sendiri.
- **Rollback ke image lama:** rute `/murid/paket/ganti` hilang; anak yang sudah mengganti paket punya dua tagihan terbuka
  (lama dan baru) sampai yang lama habis; image lama menampilkan paket pertama di katalog yang terbuka, bukan yang terbaru.
  Tidak ada data yang rusak; admin tetap hanya melihat tagihan yang punya bukti.
- **Balapan unggah bukti lawan ganti paket:** ditutup di dalam satu transaksi (`kelas_unggah`, bukan berkas `*store*`; tanpa pin recovery; aman multi-proses). Tindakan `/murid/paket` kini mengikuti PIN tirai (anak ber-PIN wajib membuka halaman orang tua lebih dulu). Jatah pendaftaran guru (`jatah_pendaftaran`) per proses.
- **Cek setelah deploy (uji dulu):** tombol Daftar di topbar, hero `/paket-coba` dan halaman bayar (maskot dan CSP funnel),
  tombol Tanya Ayah/Bunda, `/admin/kelas` (tabel peserta), "Perlu ditangani" (dua butir baru), ganti paket end-to-end dengan data sintetis.
- **Pilih jadwal sendiri (butir QA 4):** rute baru `POST /murid/paket/jadwal`; modul `jadwal_pilih` bukan berkas `*store*`.
  Rollback ke image lama: kartu pilih hilang, penempatan yang sudah dipilih orang tua tetap valid (baris `jadwal_penempatan` biasa,
  `dibuat_oleh` = id akun). Cek setelah deploy: kartu "Pilih jadwal kelas" muncul hanya untuk Mini aktif yang belum ditempatkan.
- **Guru mendaftar sendiri (butir QA 5):** sakelar admin baru `DAFTAR_GURU` (bawaan mati; nyalakan di /admin/sakelar hanya setelah
  Pemilik memutuskan). Tanpa migrasi terjadwal: `sakelar.db` diperlebar otomatis (CHECK nama, versi skema tetap 1) saat sakelar
  pertama kali diubah, seperti sakelar sebelumnya; `feature_switch.py` dan `guru_daftar_*` bukan berkas kontrak. Cadangkan
  `sakelar.db` sebelum perubahan sakelar pertama sesudah deploy. Mati = `/daftar?peran=guru` menampilkan "belum dibuka" dan POST
  ditolak 403. Setelah dinyalakan, cek dengan akun sintetis dan pastikan akun itu tidak muncul di lembaga mana pun.
  Butir antrean "guru baru belum masuk lembaga" hanya membaca receipt yang sudah ada (tanpa data baru). Rollback ke image lama: parameter `peran` diabaikan; DB sakelar yang sudah diperlebar tetap terbaca kode lama (baris `DAFTAR_GURU`
  diabaikan); akun guru yang sudah dibuat tetap sah.
- **Tab Akun guru di admin:** tanpa migrasi dan tanpa berkas kontrak; rute `/admin?section=guru` baru dan parameter `dari=guru` pada /admin/tinjau. Rollback ke image lama: tab hilang, `section=guru` jatuh ke Ringkasan, aksi akun lewat menu Keluarga tetap. Cek setelah deploy: tab tampil untuk admin, non-admin 404, reset sandi guru sintetis dari tab.
- Tes mutasi `test_peta_laporan_ortu_mutation` kasus M8 sudah gagal di HEAD sebelum perubahan ini.

## Tagihan Paket Belajar batal/pulih (`tagihan_*`) — kode lokal, BELUM dirilis, migrasi BELUM dijalankan (26 November 2026)

Catatan rilis lokal. Tidak ada klaim bahwa ini sudah dirilis atau sudah ada di produksi.
- Prasyarat: `tagihan_catatan` (`schema_tagihan_catatan.py`, commit 402286a) mereferensi `kelas_order`, jadi hanya dipasang di atas `kelas_*` (namespace terpisah, tanpa bump `user_version`).
- Perkakas: migrator operator `mesin/tagihan_migrasi.py --database <admin-control.db>` (exit 0 sukses, 2 ditolak tanpa mengubah apa pun; tidak pernah dipanggil startup, GET, atau rilis otomatis); `PROBE_TAGIHAN_SKEMA` (mode=ro, query_only) dan blok `PROBE_IMAGE` di `scripts/deploy.py`; pasangan `scripts/release_tagihan_pair.py` (`tagihan_pair_checks` 8, langkah orkestrator 35–37).
- Nominal refund sebagian (`nominal_*`, K1a, 5 Des 2026): kode lokal, BELUM dirilis, migrasi BELUM dijalankan. Namespace `nominal_refund` (`schema_refund_nominal.py`) di atas `pesanan_*` + `transfer_*` (tanpa bump `user_version`; baris hanya untuk refund sebagian). Migrator operator `mesin/refund_nominal_migrasi.py --database <admin-control.db>` (exit 0 sukses, 2 ditolak tanpa mengubah apa pun); `PROBE_NOMINAL_SKEMA` dan blok `PROBE_IMAGE` di `scripts/deploy.py`. Modul baru masuk sidik kontrak (stem `schema`): rilis butuh pin recovery baru (belum dibuat).
- Alasan refund (`refund_*`): LIVE 4 Des 2026 (5e00a842), migrasi `refund_alasan` dijalankan di hold rilis itu (lihat entri rilisnya di atas). Migrator operator `mesin/refund_migrasi.py --database <admin-control.db>` (prasyarat ledger pesanan + transfer; exit 0 sukses, 2 ditolak tanpa mengubah apa pun); `PROBE_REFUND_SKEMA` dan blok `PROBE_IMAGE` di `scripts/deploy.py`; pin recovery 8ff6e732.
- Hash deployer berubah (`scripts/deploy.py`): install-deployer wajib pada saat rilis nanti. Catatan hash ada di laporan kerja, bukan dijalankan di sini.
- Pin recovery tagihan disiapkan LOKAL (26 Nov 2026): branch `recovery-tagihan` = `d91a1c5` + commit `7339bfd` (delapan berkas lapisan data byte-identik dengan main `9630f0f`: `schema_tagihan_catatan.py`, `kelas_catatan.py`, `kelas_batal.py` baru; `kelas_store.py`, `kelas_status.py`, `kelas_rincian.py`, `kelas_dasar.py`, `paket_belajar_katalog.py` diubah) + commit kontrak `c1778a0` (`c1778a006ec3deb055d259b3e1a38f7ce867bad5`, kontrak `352c666e80a7454c071a4cd9bbabee037c42bf74a16434309e71d6a49816ce0b`, dihitung dengan `PROBE_KONTRAK`; sama dengan sidik main). `RECOVERY_SHA` (`deploy.yml`, dua tempat), `scripts/release-metadata.json`, dan anchor `test_pytest_shard.py` (27849, tanpa tes baru di pohon recovery; belum diverifikasi collect-only karena berat) sudah menunjuk ke pin ini; `test_kontrak_candidate_identik_dengan_recovery_pinned` hijau lokal. **Branch `recovery-tagihan` WAJIB dipush ke origin SEBELUM `main` didorong** (CI memeriksa SHA recovery); belum dipush, belum ada dispatch gate pasangan. Dasar live saat ini tetap `d91a1c5` (deploy 8b9b30a).
- Urutan langkah saat rilis (belum dijalankan): backup bundle lengkap dan rehearsal dengan `target_tagihan` pada salinan; hold (Caddy dan cron ditahan) setelah backup tersalin; probe skema ro sebelum migrasi; migrasi operator `tagihan_migrasi.py` pada DB live di dalam hold; verifikasi pasangan; baru lepas hold.
- Rollback: dasar live sekarang recovery `d91a1c5` (tidak mengenal `tagihan_catatan`); image yang tidak mengenalnya mengabaikan tabel itu, sehingga tagihan yang sudah dihapus pengguna tampak terbuka lagi sampai jendela bayarnya lewat. Pin recovery baru `c1778a0` yang sesuai kontrak membawa `kelas_store.py` main, yang mengimpor `kelas_batal.py`/`kelas_catatan.py` dan `kelas_status.py` yang sadar batal; jadi rollback KE pin baru itu justru memahami catatan batal, sedangkan rollback ke `d91a1c5` atau yang lebih lama tidak. Belum diuji pada pin nyata; tentukan sebelum rilis. Bukti hanya masuk ke tagihan yang sesuai paket. Tombol hapus tetap tersembunyi dan POST ditolak sampai tabel dipasang (lihat spec).

## Pin recovery harga (`harga_*`, harga admin) — LIVE 25 November 2026 (f434094)

**Deploy:** controlled `deploy-v2` memasang **f434094** (`f4340940fcd44121107d4c1d9a2e22e811e28a64`, digest `sha256:23fbbc40…b793`) dengan recovery `d91a1c5` (digest `sha256:79fb514a…588b`), ±20.25–20.29 WIB (situs ditutup ±3 menit). Dari `main` (memuat harga + tirai PIN + perbaikan QA). Deployer baru (hash `7d1ff8a5…9018`, cadangan lama `osn-deploy.bak-20261125T202456`), approval cf97b4d diarsipkan, migrasi `harga_*` nyata (tabel 0 baris, `user_version` tetap 9), rehearsal C–B–C, postcheck hijau (`harga_schema_valid`, `harga_awal_utuh`, `/admin/harga` anonim 404). Harga tetap bawaan kode sampai admin mengubahnya di `/admin/harga`; `PAKET_BELAJAR` dan `DAFTAR_GURU` tetap MATI.

Perkakas rilis lapisan harga (`6da1fe8`, `3e4f755`, `a16a4e1`; domain `harga*.py`, `schema_harga.py`, layar `/admin/harga`) mengikuti pola `jadwal_*`:
- **Pin recovery baru `d91a1c5`** (`d91a1c50e8a3458c17a35635542307bd43aaa5a0`, branch `recovery-harga` = `37307ed` + `harga.py`, `harga_aturan.py`, `harga_validasi.py`,
  `schema_harga.py`, `kelas_store.py`, `kelas_rincian.py`, `kelas_status.py`, `paket_belajar_katalog.py`, `pesanan_refund_aturan.py` byte-identik dengan main + commit kontrak).
  Kontrak bergeser **1bd09a6…** → **9d20466…** (`schema_harga` dan `kelas_store`). Branch wajib dipush sebelum `main`. Anchor koleksi 27.849 (tanpa tes baru di pohon recovery).
- **Probe skema live** `PROBE_HARGA_SKEMA` di `scripts/deploy.py` (mode=ro; tabel belum ada lulus; bila ada harus persis DDL) dan blok `PROBE_IMAGE` (migrasi dua kali + `foreign_key_check`).
  Deployer berubah (hash baru): dipasang atomik lewat langkah `install-deployer` kit.
- **Probe pasangan** `scripts/release_harga_pair.py` (kandidat tulis, recovery LAMA yang belum mengenal harga baca mentah, kandidat lanjut: konflik basi, Peta tidak bisa diubah, riwayat append-only) dan
  `harga_pair_checks` 8 pada bukti manifest.
- **Backup/rehearsal** opt-in `skema_harga`/`target_harga` (berdiri sendiri, tanpa kunci asing; tidak boleh turun; parsial ditolak); validator backup image lama tidak menolak bundle ber-`harga_*`.
- **Migrasi live** memakai `harga_migrasi.py` / `schema_harga.migrasikan` di dalam hold setelah backup tersalin lokal; skema aditif, tanpa bump `user_version`, tanpa seed (baris tak ada = nilai awal kode).
- **Rollback:** recovery `d91a1c5` membaca DB ber-`harga_*` dan mengabaikan tabelnya (harga kembali ke nilai awal kode); mengembalikan data ke sebelum migrasi hanya lewat bundle backup.

## Deploy perbaikan hasil uji penguji, guru mandiri, dan tab Akun guru — 25 November 2026

Controlled `deploy-v2` memasang **cf97b4d** (`cf97b4d1db0606315f705a62138dfde3999a3244`, digest `sha256:887876c3…61d0`), healthy, menggantikan
**3c3d427**, ±19.37–19.42 WIB (situs ditutup ±3 menit). **Kode live berasal dari CABANG RILIS `rilis-qa-20261125`, BUKAN `main`**: cabang itu =
`main` (3baa2c0) dikurangi tiga commit lapisan harga (`6da1fe8`, `3e4f755`, `a16a4e1`: skema `harga_*`, katalog membaca harga aktif, layar
`/admin/harga`), karena perkakas rilis harga belum ada (probe skema di `deploy.py`, `release_harga_pair.py`, opsi backup/rehearsal, pin recovery baru;
lihat plan harga bagian 11). Tanpa harga, sidik kontrak kembali **1bd09a6…** di kedua sisi: recovery tetap **37307ed**, TANPA migrasi, tanpa pin
baru, tanpa flag/env baru, deployer `9f8ce27c…` tidak berubah (dipasang ulang identik; cadangan `/opt/osn/osn-deploy.bak-20261125T193644`).

- **Isi:** ganti paket selagi belum dibayar, banner tagihan, bukti dipilih di dalam transaksi (`kelas_unggah`), tindakan `/murid/paket` mengikuti PIN tirai,
  orang tua memilih kelompok Mini sendiri (`/murid/paket/jadwal`), kartu pesanan Peta, tautan Daftar + hero Peta, "Tanya Ayah/Bunda" ke PIN, daftar peserta paket aktif
  dan butir antrean admin (belum dibayar, belum ditempatkan, guru baru belum masuk lembaga, Peta dibayar laporan belum terbit), tab admin **Akun guru**
  (`/admin?section=guru`), guru mendaftar sendiri (`/daftar?peran=guru`) dengan sakelar admin baru **`DAFTAR_GURU` — MATI** (bawaan), copy kebijakan telepon (E2-0, `249d8a5`).
- **Pair:** CI dispatch 45614815267 hijau (`pair_verified`, `provider_calls` 0, kontrak sama); recovery digest `sha256:135c41e5…cd2a` dibangun ulang dari 37307ed.
- **Kit** `docs/plan/deploy-qa-20261125` (disalin dari kit surel; asersi basi dibuang: env surel sudah di kontainer, tanpa sapuan surel awal, `NAMA_SAKELAR[-3:]`
  memuat `DAFTAR_GURU`; probe baru `PROBE_QA`): approval lama `3c3d427` diarsipkan ke `approval-consumed-3c3d427.json`, `PERSIAPAN_OK`, backup lima file + riset,
  rehearsal C–B–C, backup lokal terverifikasi hash (`mesin/cadangan/deploy-qa-20261125/`), pemeriksaan skema, `deploy-v2` exit 0, `reopen` `LIVE_ADMIN_HEALTHY`, postcheck hijau
  (0 Traceback/OperationalError/IntegrityError, `history_hash_preserved`, `config_restored`), cleanup 4 direktori.
- **Smoke publik HTTPS (`https://jagomat.id`):** `/` 200, `/akun` 401, `/murid/` 303, `/murid/paket` 303, `/cek-kemampuan` 200, `/paket-coba` 200, `/kebijakan-privasi` 200,
  `/daftar?peran=guru` 200 ("belum dibuka", tanpa form), `/admin` 404 anonim.
- **Keadaan setelah rilis:** `PAKET_BELAJAR` tetap sesuai sakelar DB (menyala); `DAFTAR_GURU` mati; `sakelar.db` baru diperlebar saat sakelar pertama diubah (cadangkan dulu).
  Approval baru `/opt/osn/rollout-approval.json` tersisa (kedaluwarsa); arsipkan sebelum rilis berikutnya.
- **Rilis berikutnya dari `main`:** `main` masih memuat tiga commit harga yang BELUM live. Rilis harga wajib melewati pekerjaan perkakas rilis di atas (pin recovery baru karena
  `schema_harga.py`/`kelas_store.py`), dan kandidatnya harus diturunkan dari `main` yang memuat cabang rilis ini sebagai leluhur atau perubahan setara (`rilis-qa-20261125` jangan dihapus).
- **Rollback:** recovery 37307ed membaca DB yang sama (tanpa migrasi); tab Akun guru, rute pilih jadwal/guru mandiri hilang; sakelar `DAFTAR_GURU` diabaikan; data tetap.

## Deploy surel E1 + copy Mini/Peta — 25 November 2026

Controlled `deploy-v2` memasang **3c3d427** (`3c3d4273a7c58073cbcf338767f8db552d31606a`, digest `sha256:2a6f00d8…e341`),
healthy, menggantikan **6e3e3ee**, ±14.48–14.53 WIB (situs ditutup ±5 menit). Isi: perapian copy Peta Kemampuan/Mini
(Mini online lewat Zoom/Meet), kolom tautan meeting kelompok Mini, dan email E1 (`surel_resend.py`,
`surel_tunggakan_admin.py`; cron `/etc/cron.d/osn-surel-tunggakan` 08.30 WIB, kirim hanya bila ada tunggakan). Kontrak
`1bd09a6…` di kedua sisi; recovery tetap **37307ed**; tanpa migrasi, tanpa pin/flag baru; deployer `9f8ce27c…` tidak berubah.
`reopen` pertama berhenti karena sakelar `PAKET_BELAJAR` ternyata sudah menyala (diubah admin 12.26 WIB, sengaja oleh Pemilik);
asersi kit dilonggarkan atas izin Pemilik, `reopen` diulang, postcheck hijau. Sakelar `PAKET_BELAJAR` kini **menyala** di produksi.
Approval `/opt/osn/rollout-approval.json` tersisa (kedaluwarsa); arsipkan sebelum rilis berikutnya.

## Pin recovery jadwal-3 (tutup pendaftaran, bentrok guru, versi lepas) — disiapkan 25 November 2026, BELUM deploy

Kode `a005c85`: pendaftaran kelompok Mini ditutup setelah dua pertemuan aktif mulai, peringatan bentrok jadwal guru
(hanya baca), dan form Lepas membawa versi penempatan (409 bila basi). Skema `jadwal_*` TIDAK berubah: tanpa migrasi,
deployer tidak berubah. **Kontrak bergeser** `50a32be…` → **`1bd09a6…`** (`jadwal_store`; sidik kandidat = sidik recovery,
dihitung dengan `deploy.PROBE_KONTRAK` lokal). Recovery baru **37307ed** (`37307ed58f93d766f90225d1075169b1b91b867e`, branch `recovery-jadwal-3` = `36eb20d` +
`jadwal_store.py` byte-identik dengan main `a005c85` + commit kontrak); branch wajib dipush sebelum `main`. Anchor koleksi 27.849.
Konstanta penutupan sengaja di `jadwal_store.py` (bukan `jadwal_dasar`) agar store itu mandiri di atas `jadwal_dasar` lama:
jalur baca (`daftar_kelompok`, `detail_kelompok`) dan "tempatkan Mini" tetap jalan di image recovery (probe pasangan memanggil
`daftar_kelompok` di recovery). Catatan rollback: `jadwal_admin_http.py` lama memanggil `lepas_penempatan` tanpa `versi`,
jadi aksi admin "Lepas" gagal di image recovery sampai maju lagi ke image baru. Sakelar `PAKET_BELAJAR` tetap MATI.

## Deploy perpanjangan jadwal + kartu jadwal orang tua — 25 November 2026

Controlled `deploy-v2` memasang **0d5d046** (`0d5d046d57a882bc98adc3ca521c586fac493911`, digest `sha256:be6480ad…bdb9`),
healthy, menggantikan **5c7849f**, ±08.25–08.40 WIB. Isi (kode `17bd0b6`): perpanjangan bulanan memensiunkan
penempatan lama anak (akses berakhir, atau menyambung dan semua pertemuan lamanya sudah lewat/dibatalkan; sesi Private
lama tetap riwayat), lepas Private hanya bila tak ada sesi aktif yang sudah mulai, dan kartu "Jadwal pertemuan"
(lokasi + 8 pertemuan WIB, tanpa guru/id) di `/murid/paket`. **Sakelar `PAKET_BELAJAR` tetap MATI**, `visual.conf` tidak
diubah. Skema `jadwal_*` TIDAK berubah: tanpa migrasi, tanpa bump `user_version`, deployer tidak berubah (`9f8ce27c…`).

- **Kontrak bergeser** `9443dac…` → **`50a32be…`** (`jadwal_store`). Recovery baru **36eb20d**
  (`36eb20d9ded0e2ef460b6ce8b6d7a0cf541e97e9`, branch `recovery-jadwal-2` = `6142611` + `jadwal_store.py` byte-identik
  dengan main `17bd0b6` + commit kontrak), digest `sha256:6f03bab8…0621`; pair ok (`jadwal_pair_checks` 8, `provider_calls`
  0). Anchor koleksi recovery 27.849 nodeid. Push CI 45503409028 dan dispatch 45514545719 hijau (job `pasang` dilewati).
  Branch `recovery-jadwal-2` dipush sebelum `main`.
- Kit `deploy-jadwal2-20261125` (izin Pemilik, salinan kit jadwal dengan langkah `migrate` = PEMERIKSAAN saja): approval
  `5c7849f` diarsipkan ke `approval-consumed-5c7849f.json`, `PERSIAPAN_OK`, backup lima file + riset (hash lokal di
  `mesin/cadangan/deploy-jadwal2-20261125/` dan induk `/opt/osn/cadangan/deploy-jadwal2-20261125/`), rehearsal C–B–C +
  `rehearsal_bundle(target_jadwal=True)`, pemeriksaan live `jadwal_*` valid dan dibuka recovery 36eb20d,
  `deploy-v2` exit 0, `reopen` `LIVE_ADMIN_HEALTHY`, postcheck hijau (0 Traceback/OperationalError/IntegrityError,
  `history_hash_preserved`, `jadwal_schema_valid`, `paket_belajar_mati`), cleanup 4 direktori.
- Smoke publik HTTPS (`https://jagomat.id`): `/` 200, `/akun` 401, `/murid/` 303, `/murid/paket` 303, `/admin/kelas`
  404 anonim, `/cek-kemampuan` 200.
- Rollback: recovery 36eb20d dan `6142611` sama-sama membuka DB ber-`jadwal_*`; recovery lama tidak punya
  perpanjangan/kartu orang tua, jadi jangan memperpanjang dari image lama.
- **Sakelar `PAKET_BELAJAR` masih jangan dinyalakan sampai:** tinjauan bertanda tangan (form lepas/ubah) tidak bisa
  diputar ulang, pendaftaran kelompok setelah pertemuan ke-1 diputuskan Pemilik, bentrok jadwal guru dicek, lokasi Mini
  Class ditetapkan, retensi berkas bukti `kelas/` dan SOP deposit kedaluwarsa tersedia. Kartu jadwal orang tua belum
  menampilkan guru (sengaja, demi privasi alias login).

## Deploy jadwal Paket Belajar (`jadwal_*`) — 25 November 2026

Controlled `deploy-v2` memasang **5c7849f** (`5c7849fcf70e398eef98f524013cb6cb4427b60a`, digest `sha256:d5d5fa52…f1b3`),
healthy, menggantikan **c2d89fe**, 05.39–±05.50 WIB. Isi: admin menyiapkan kelompok Mini Class (maks 5 anak, lokasi,
guru), penempatan Mini/Private, dan 8 pertemuan **dua kali seminggu selama empat pekan** (selesai dalam masa akses
1 bulan; pertemuan terakhir tidak boleh melewati akhir akses), tabel `jadwal_*` di `admin-control.db`. **Admin saja;
sakelar `PAKET_BELAJAR` tetap MATI**, `visual.conf` tidak diubah. Plan lokal `docs/plan/2026-11-25-rilis-jadwal.md`.

- **Kontrak bergeser** `fec2fd5…` → **`9443dac…`** (`schema_jadwal`/`jadwal_store`). Recovery baru **6142611**
  (`6142611adbc79a2a659e9adb764211856494f2ce`, branch `recovery-jadwal` = `85bbd52` + lapisan data
  `schema_jadwal`/`jadwal_dasar`/`jadwal_store` byte-identik dengan main `d50740d` + commit kontrak), digest
  `sha256:13e3f9eb…c5bd`; pair ok (`jadwal_pair_checks` 8, `provider_calls` 0). Anchor koleksi recovery 27.849 nodeid.
  Push CI 45502064516 dan dispatch 45502187808 hijau (job `pasang` dilewati sesuai desain). Branch `recovery-jadwal`
  dipush sebelum `main`.
- Probe: `PROBE_JADWAL_SKEMA` (live `mode=ro`; tabel belum ada lulus), `PROBE_IMAGE` (migrasi jadwal dua kali di atas
  kelas + `foreign_key_check`), `scripts/release_jadwal_pair.py` (jam tetap sintetis). Backup opt-in:
  `skema_jadwal` pada `validasi_bundle`, `rehearsal_bundle(target_jadwal=True)` menyeret kelas + pesanan, menolak turun
  dan parsial; tidak ada validator backup lama yang menolak `jadwal_*` (`test_jadwal_backup.py`).
- Deployer source gate dipasang atomik `770c768b…` → **`9f8ce27c…`** (cadangan `/opt/osn/osn-deploy.bak-20261125T053805`).
- Kit `deploy-jadwal-20261125` (izin Pemilik): approval `c2d89fe` diarsipkan ke `approval-consumed-c2d89fe.json`,
  `PERSIAPAN_OK`, backup lima file + riset (hash lokal di `mesin/cadangan/deploy-jadwal-20261125/` dan induk
  `/opt/osn/cadangan/deploy-jadwal-20261125/`), rehearsal C–B–C + `rehearsal_bundle(target_jadwal=True)`, migrasi live
  `jadwal_migrasi` pada `admin-control.db` (3 tabel, 0 baris, `user_version` 9 tetap; recovery 6142611 membukanya),
  `deploy-v2` exit 0, `reopen` `LIVE_ADMIN_HEALTHY`, postcheck hijau (0 Traceback/OperationalError/IntegrityError,
  `history_hash_preserved`, `jadwal_schema_valid`, `paket_belajar_mati`), cleanup 4 direktori.
- Smoke publik HTTPS (`https://jagomat.id`): `/` 200, `/akun` 401, `/murid/` 303, `/murid/paket` 303, `/admin/kelas`
  404 anonim, `/cek-kemampuan` 200, `/paket-coba` 200, `/contoh-peta-kemampuan` 200, `/kebijakan-privasi` 200.
- Rollback: recovery 6142611 membuka DB ber-`jadwal_*`; recovery `85bbd52` mengabaikannya (namespace terpisah). Data
  sebelum migrasi hanya lewat bundle backup. Setelah rollback jangan menempatkan atau menggeser jadwal dari image lama.
- Host: tool backup (`/opt/osn/backup-tool`, `backup-harian`) TIDAK diperbarui; tool lama tidak mengenal `jadwal_*`
  tetapi tidak menolaknya. Bila `admin_backup` baru dipasang di host, bawa juga `schema_jadwal.py`.
- **Sakelar `PAKET_BELAJAR` jangan dinyalakan dulu.** Terbuka: perpanjangan bulanan bentrok dengan aturan satu
  penempatan per anak (lepas Private menghapus sesi lama tanpa jejak); tinjauan bertanda tangan 15 menit masih bisa
  diputar ulang untuk form lepas/ubah; anak masih bisa masuk kelompok setelah pertemuan ke-1 lewat (harga penuh);
  bentrok jadwal guru tidak dicek; lokasi Mini Class belum ditetapkan; tampilan jadwal ke orang tua belum ada.

## Deploy Paket Belajar 1 Bulan (`kelas_*`) — 25 November 2026

Controlled `deploy-v2` memasang **c2d89fe** (digest `sha256:50603402…9350`), healthy, menggantikan
**1e61c8f**, 03.06–03.09 WIB. Isi: katalog Private/Mini Class, tagihan transfer + kode unik, bukti,
persetujuan admin `/admin/kelas`, akses + pemakaian deposit Peta atomik, diskon anak kedua lewat tautan
keluarga, dan halaman pembeli `/murid/paket`. **Sakelar `PAKET_BELAJAR` tetap MATI** (bawaan; `visual.conf`
tidak diubah): rute murid mengikuti perilaku rute murid lain yang belum aktif sampai Pemilik menyalakannya.

- **Kontrak bergeser** `7206a9f…` → **`fec2fd5…`** (`schema_kelas`/`kelas_store`). Recovery baru **85bbd52**
  (branch `recovery-kelas-paket` = `6613e5d` + lapisan data `kelas_*`, digest `sha256:ce0103df…333e`), pair ok
  (`kelas_pair_checks` 8, `provider_calls` 0). Anchor koleksi recovery 27.849 nodeid. Push CI 45474759647 dan
  dispatch 45474937228 hijau (job `pasang` dilewati sesuai desain).
- Deployer source gate dipasang atomik `3dc1a804…` → **`770c768b…`** (cadangan
  `/opt/osn/osn-deploy.bak-20261125T030104`).
- Kit `deploy-kelas-paket-20261125` (izin Pemilik): approval lama `1e61c8f` diarsipkan ke
  `approval-consumed-1e61c8f.json`, `PERSIAPAN_OK`, backup lima file + riset cutoff 03.07.04 (hash lokal di
  `mesin/cadangan/deploy-kelas-paket-20261125/` dan induk `/opt/osn/cadangan/deploy-kelas-paket-20261125/`),
  rehearsal C–B–C + `rehearsal_bundle(target_kelas=True)`, migrasi live `kelas_migrasi` pada `admin-control.db`
  (6 tabel, 0 baris, `user_version` 9 tetap), `deploy-v2` exit 0, `reopen` `LIVE_ADMIN_HEALTHY`, postcheck hijau
  (0 Traceback/OperationalError/IntegrityError, `history_hash_preserved`), cleanup 4 direktori.
- Smoke publik HTTPS (`https://jagomat.id`): `/` 200, `/akun` 401, `/murid/` 303 (`/masuk`), `/murid/paket` 303,
  `/cek-kemampuan` 200, `/paket-coba` 200, `/contoh-peta-kemampuan` 200, `/kebijakan-privasi` 200,
  `/admin/cek-topik` `/admin/sakelar` `/admin/profil-guru` `/admin/kurikulum` 404 anonim.
- Rollback: recovery 85bbd52 membuka DB ber-`kelas_*` lalu mengabaikannya (tabel/ledger dipertahankan, tidak
  dihapus). Mengembalikan data ke sebelum migrasi hanya lewat bundle backup. Setelah rollback jangan
  menyetujui/mencatat pemakaian deposit kelas dari image lama (fitur tidak ada di sana).
- Aktivasi: `/admin/sakelar` → `PAKET_BELAJAR` (baris DB menang atas env). Mematikan lewat sakelar yang sama;
  ledger dan berkas tetap.
- Belum: lokasi Mini Class, penjadwalan Guru, penegakan kuota 5, retensi berkas bukti `kelas/`, pengingat
  perpanjangan. SOP: deposit kedaluwarsa/ditahan saat bukti disetujui = admin menolak, pembeli membuat tagihan
  baru; pembeli yang sudah transfer nominal berdiskon tetapi diskonnya tidak lagi sah ditagih selisihnya manual.

## Deploy Peta Kemampuan ditulis Guru dan migrasi `purna_*` (deposit) — 24 November 2026

Controlled `deploy-v2` memasang **1e61c8f** (`1e61c8f4e11b14a1b457153f0e945e4644164029`, digest
`sha256:3eae7387…1935`), healthy, menggantikan **87d6ff4**, 19.32 WIB. Isi: laporan Peta Kemampuan ditulis dan
diterbitkan Guru (`/anak/<id>/peta`, tabel aditif `peta_laporan` + 4 trigger di `latihan.db`, penghapusan ikut
`family_deletion`), blok laporan orang tua (`peta_laporan_ortu_pages`), deposit Rp49.000 tanpa tombol minta uang
kembali (skema `purna_*` di `admin-control.db`), SLA 48 jam langsung tanpa toleransi (`JAM_TOLERANSI_TERLAMBAT=0`),
penyaring catatan Guru (`peta_laporan_store`), contoh Peta v1 di `/contoh-peta-kemampuan`, pembaruan
`/kebijakan-privasi`, dan perbaikan dua tes prakerja (`test_admin_antrean`, `test_pesanan_http_hasil`). Tanpa flag
baru; `/opt/osn/visual.conf` tidak diubah.

- **Kontrak bergeser** `464074bf…` → **`7206a9ff…`**. Recovery baru **6613e5d** (`6613e5d72404b421b84b41f1387e9aa6d39df378`,
  branch `recovery-peta-purna` = `87d6ff4` + berkas kontrak `peta_laporan`/`purna_*` + `family_deletion` + commit
  kontrak), digest `sha256:8dd5ad69…c400`; pair ok (`provider_calls` 0). Anchor koleksi `test_pytest_shard.py` 27.849
  nodeid (Python 3.9). Push CI [45388961759](https://github.com/clarinovist/jagomat/actions/runs/45388961759) dan
  dispatch [45389039468](https://github.com/clarinovist/jagomat/actions/runs/45389039468) hijau (`pasang` dilewati).
- Deployer source gate dipasang atomik `8bb44ec2…` → **`3dc1a804…`** (cadangan lama `/opt/osn/osn-deploy.bak-20261124T190851`).
- Kit `deploy-peta-purna-20261124` (izin Pemilik): approval `87d6ff4` diarsipkan ke `approval-consumed-87d6ff4.json`,
  `PERSIAPAN_OK`, hold 19.28.29–19.32.15 WIB (±3 mnt 46 dtk, Caddy 503), backup lima file + `riset-separate.db`
  (terverifikasi hash lokal di `mesin/cadangan/deploy-peta-purna-20261124-2/` dan induk
  `/opt/osn/cadangan/deploy-peta-purna-20261124-2/`), rehearsal C–B–C + `rehearsal_bundle(target_purna=True)`,
  migrasi live `purna_migrasi` pada `admin-control.db` (2 tabel, 0 baris, `user_version` 9 tetap), startup membuat
  `peta_laporan` + 4 trigger di `latihan.db`, `deploy-v2` exit 0 (approval `9fd8f3e71ea1aab02f6f74116844015c`
  terkonsumsi), `reopen` `LIVE_ADMIN_HEALTHY`, postcheck hijau (0 `Traceback`/`OperationalError`/`IntegrityError`,
  WAL, `history_hash_preserved`), cleanup 4 direktori.
- Smoke publik HTTPS (`https://jagomat.id`): `/` 200, `/akun` 401, `/murid/` 303 (`/masuk`), `/paket-coba` 200 (ada
  `Rp49.000`, tanpa `otomatis memotong`), `/contoh-peta-kemampuan` 200 (ada `<meter`, tanpa `Pola kesalahan`),
  `/kebijakan-privasi` 200 (ada `Peta Kemampuan`).

## Deploy UI anak, halaman Ayah/Bunda, dan langganan gaya landing page — 24 November 2026

Controlled `deploy-v2` memasang **1a89bb7** (digest `sha256:3d771cb1…6ba0`), healthy, menggantikan **293e2ab**, ±10.31 WIB. Hanya tampilan (lima commit
a500185..1a89bb7): komponen ceria bersama (`playful_*`), istilah Kelas menggantikan Tingkat, tampilan anak (pilih kelas, soal, umpan balik, ringkasan,
jatah habis, hero beranda), halaman Ayah/Bunda (hero, urutan blok, PIN dilipat), kartu langganan enam keadaan, pilih paket, tagihan, status.
Kontrak TIDAK bergeser (`464074bf…`); recovery tetap **3cf536c** (digest dibangun ulang `sha256:2c712566…a524`); tanpa migrasi skema dan tanpa flag
baru. Push CI 45319294790 dan dispatch 45319376765 hijau (job pasang dilewati sesuai desain), kit `deploy-ui-ceria-20261124` (agent, izin Pemilik):
approval diarsipkan, `PERSIAPAN_OK`, backup lima file + riset, rehearsal C–B–C, hash backup lokal cocok, deploy exit0, `reopen` `LIVE_ADMIN_HEALTHY`,
postcheck hijau (0 Traceback/OperationalError/IntegrityError, konfigurasi pulih), cleanup 4 direktori. Smoke publik: `/` 200, `/akun` 401, `/murid/` 303.
Rollback: recovery 3cf536c (UI lama, tanpa perubahan data). Belum diperiksa dengan akun anak/orang tua sungguhan di produksi (hanya smoke anonim dan
render sintetis lokal); tombol "lihat paket" di layar anak tetap lewat `/murid/orang-tua` (PIN tirai), tanpa perubahan akses.

## Deploy perbaikan tampilan (peringatan pindah massal, geser tabel admin, input berkas bukti) — 24 November 2026

Controlled `deploy-v2` memasang **293e2ab** (digest `sha256:5c750979…8f4d`), healthy, menggantikan **cc5c363**, ±05.28 WIB. Hanya tampilan:
pesan penolakan `/lembaga` jadi peringatan merah, petunjuk geser tabel admin di layar sempit, gaya input berkas `/murid/langganan`.
Kontrak TIDAK bergeser (`464074bf…`); recovery tetap **3cf536c** (digest dibangun ulang `sha256:b7cf4791…a50f`); tanpa migrasi skema baru
dan tanpa flag baru. Dispatch 45279041397 hijau, kit `deploy-ui-langganan-20261124`: approval diarsipkan, `PERSIAPAN_OK`, backup lima file + riset,
rehearsal C–B–C, deploy exit0, `reopen` `LIVE_ADMIN_HEALTHY` (kali ini kembali normal), postcheck hijau (0 Traceback/OperationalError/IntegrityError),
cleanup 4 direktori. Rollback: recovery 3cf536c (UI lama, tanpa perubahan data).

## Deploy tanggal + nama lomba per anak, perbaikan langganan dan pindah massal — 24 November 2026

Controlled `deploy-v2` memasang **cc5c363** (digest `sha256:530f3cfc…2fe6`), healthy, menggantikan **cf43373**, ±05.10 WIB. Isi: kolom
aditif `lomba_penugasan.tanggal_lomba`/`nama_lomba` (baris lama tetap 12 Des 2026 / Grand Final Corexis, anak baru tanpa hitung
mundur, nama hanya tampil ke Guru), jangkar tanggal perpanjangan langganan bulanan, bukti transfer yang sudah dihapus retensi
berstatus "dihapus", pindah banyak `/lembaga` per seksi guru. Tanpa flag baru; `visual.conf` tidak disentuh.

- **Kontrak bergeser** `3cf10624…` → **`464074bf…`**. Recovery baru **3cf536c** (branch `recovery-lomba-tanggal` = c1bf719 + berkas
  kontrak schema/schema_lomba/contest_assignment_store + commit kontrak); digest `sha256:cc4e0811…0921`; pair ok, `provider_calls` 0.
  Pin di `main` cc5c363 (anchor 27.556 nodeid). Dispatch 45270300918 hijau.
- Kit `deploy-lomba-tanggal-20261123` (izin Pemilik): approval kedaluwarsa diarsipkan, `PERSIAPAN_OK`, backup lima file + riset,
  rehearsal C–B–C (baris lama `lomba_penugasan` tetap 12 Des), deploy exit0, `reopen` selesai di server (`LIVE_ADMIN_HEALTHY`,
  Caddy dan cron pulih), postcheck hijau (smoke publik normal, 0 Traceback/OperationalError/IntegrityError), cleanup 4 direktori.
- Catatan: koneksi SSH lokal `reopen` tersangkut setelah operasi server selesai (`completed.json` sudah ada); proses lokal dihentikan
  dan `pasang-pascacek` + `postcheck` dijalankan manual. Pelajaran: bila `reopen` tak kembali, cek `completed.json` dan Caddy di server dulu.
- Rollback: recovery membaca kolom baru dan mempertahankan nilai per anak, tetapi UI recovery memakai 12 Des untuk semua anak.
- Backup induk `/opt/osn/cadangan/deploy-lomba-tanggal-20261123/` + salinan lokal `mesin/cadangan/...`.

## Deploy Latihan Harian + langganan (F4/F5/F6) + aktivasi `LATIHAN_HARIAN` — 23 November 2026

Controlled `deploy-v2` memasang **cf43373** (digest `sha256:3c5df63f…504a`), healthy, menggantikan **7a4d388**. Isi: Latihan
Harian per tingkat (PG 4 opsi, jawaban terkunci + pembahasan, 1 sesi gratis/hari WIB dihitung dari sesi yang dikerjakan, tanpa
batas untuk langganan/murid les), langganan Rp39.000/bulan dan Rp349.000/tahun (tabel `harian_*`, tagihan transfer kode unik,
antrean `/admin/langganan` tidak bergantung sakelar, akses menyambung, banner 3 hari), retensi bukti langganan 30 hari lewat
`pesanan_retensi.py` (cron yang sama), F6 pindah anak massal `/lembaga/pindah-banyak`, golden tes diperbarui. Dalam hold,
`LATIHAN_HARIAN=1` ditulis ke `visual.conf` (CAS); flag akun anak dan Bilangan Sekolah tetap.

- **Kontrak bergeser** `d177f0ec…` → **`3cf10624…df9c`**. Recovery baru **c1bf719** di branch `recovery-latihan-harian` = 0c17f2c +
  commit kontrak; digest `sha256:245f0437…4dac`; pair ok, `provider_calls` 0. Pin di `main` cf43373 (anchor 27.526 nodeid).
  Push CI 45185194602 dan dispatch 45185290522 hijau.
- Kit `deploy-latihan-harian-20261123` (agent, izin Pemilik): approval 7a4d388 diarsipkan, `PERSIAPAN_OK`, backup lima file + riset,
  rehearsal C–B–C, hash backup lokal cocok, `FLAG_DITULIS_CAS`, deploy exit0. **Reopen pertama gagal di probe kit** (probe akun anak
  masih mengharuskan `DAFTAR_AKUN_ANAK` sakelar terakhir; kini `LATIHAN_HARIAN`): kandidat sehat, situs tetap hold ±2 menit; probe
  diperbaiki (cukup `DAFTAR_AKUN_ANAK` ada di daftar), unggah ulang, `reopen` diulang -> `LIVE_ADMIN_HEALTHY`, postcheck hijau,
  cleanup 4 direktori. Pelajaran: probe kit tidak boleh mengunci posisi terakhir tuple sakelar.
- Verifikasi agent: env `LATIHAN_HARIAN=1`, `akses_harian.aktif()` True, mode daftar anak, smoke publik normal, rute murid baru 303 ke /masuk.
- Tindak lanjut: periksa log cron retensi pertama (`/opt/osn/log/pesanan-retensi.log`) memuat "langganan Latihan Harian selesai".
- Backup induk `/opt/osn/cadangan/deploy-latihan-harian-20261123/` + salinan lokal `mesin/cadangan/...`. Approval terkonsumsi rilis
  ini di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Deploy akun anak (F0–F3) + aktivasi pendaftaran akun anak — 23 November 2026

Controlled `deploy-v2` memasang **7a4d388** (digest `sha256:392f89c0…74ae`), healthy, menggantikan **fcfc465**. Isi: lembaga
(lepas guru mengembalikan anak, nama kembar diberi pembeda), pendaftaran publik membuat akun anak (saga mode anak,
tabel aditif `persetujuan_daftar_anak` + `pin_orang_tua`), halaman orang tua `/murid/orang-tua` dengan PIN tirai, cek
kemampuan dan pesanan Rp49.000 dari akun anak. Dalam hold yang sama `visual.conf` mendapat `OSN_LEMBAGA_ANTREAN=1` dan
`DAFTAR_AKUN_ANAK=1` (CAS), sehingga `/daftar` dan jalur cek langsung membuat akun anak (keputusan Pemilik: tanpa uji.jagomat.id).

- **Kontrak bergeser** `bf0b1398…` → **`d177f0ec…dc13`**. Recovery baru **7ab483c** di branch `recovery-akun-anak` = 1d7c104 +
  commit kontrak; digest `sha256:0208b802…6bc0`; pair ok, `provider_calls` 0. Pin di `main` 7a4d388 (metadata, `deploy.yml`,
  anchor koleksi 27.023 nodeid). Push CI 45166673204 dan dispatch 45166794320 hijau.
- Lembaga antrean: id 1 "jagomat", pemilik `koordinator-jagomat` (dibuat Pemilik lewat `/admin` sebelum rilis; `prepare`
  memverifikasi lembaga ada dan pemilik akun guru aktif).
- Kit `deploy-akun-anak-20261123` (dijalankan agent atas izin Pemilik): approval fcfc465 diarsipkan, `PERSIAPAN_OK`, backup
  lima file + riset, rehearsal C–B–C (tabel baru diizinkan, tabel lama utuh), hash backup lokal cocok, `FLAG_DITULIS_CAS`,
  deploy exit0, `LIVE_ADMIN_HEALTHY` (env + probe gerbang mode anak + tabel baru), postcheck hijau (smoke `/`200 `/akun`401
  `/murid/`303 `/cek-kemampuan`200 `/daftar?jalur=cek`200 berisi form akun anak; galat 0; histori terjaga), cleanup 4 direktori.
- Matikan cepat: sakelar "Akun anak dan halaman orang tua" (sebelum 15 Des 2026 bernama "Pendaftaran akun anak") di `/admin/sakelar` (baris DB menang atas env). Akun anak yang sudah ada tetap masuk.
- Backup induk `/opt/osn/cadangan/deploy-akun-anak-20261123/`, salinan lokal `mesin/cadangan/deploy-akun-anak-20261123/`.
  Approval terkonsumsi rilis ini ada di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Aktivasi Bilangan Sekolah (`OSN_BILANGAN_SEKOLAH=1`) — 23 November 2026

Aktivasi terkontrol di atas artifact live yang sama, **fcfc465** (digest `sha256:49b71db2…6003`), recovery
**3bd368e** (digest `sha256:55aad8e7…c4a6`), kontrak `bf0b1398…` tetap; tanpa build, push, atau skema
(preseden: aktivasi funnel 19 Nov di atas a1443b3). `OSN_BILANGAN_SEKOLAH=1` ditulis ke `/opt/osn/visual.conf`
(CAS dalam hold), lalu `deploy-v2` artifact sama dengan env baru. Lima jenis P3–P5 kini bisa dibuat Guru di
Latihan manual dan lembar cetak; tetap manual-saja.

- Syarat: (1) ulasan Mutia atas lima poin rentang/malrule disetujui (Pemilik, 23 Nov); (2) recovery 3bd368e memuat
  `926d07f` dan modul topik/templat/generator/`question_views` identik dengan fcfc465, dibuktikan di `prepare` dengan
  probe `BILSEK_MATI` (sakelar mati: pembaca kenal lima jenis, pembuatan ditolak) dan `BILSEK_AKTIF` (env flag 1:
  lembar P3–P5 berisi lima jenis ×2, kunci + penyajian terbaca, tetap di luar siklus) pada **kandidat dan recovery**;
  (3) izin rilis Pemilik.
- Kit `deploy-bilsek-aktif-20261123` (dijalankan agent atas izin Pemilik): approval fcfc465 diarsipkan; percobaan
  pertama berhenti di `prepare` sebelum hold (probe live mengharapkan tahap QRIS `rekonsiliasi`, live sudah `nonaktif`;
  asersi disesuaikan, produksi tidak berubah). Ulang: `PERSIAPAN_OK`, backup lima file + riset, rehearsal C–B–C, hash
  backup lokal cocok, `FLAG_DITULIS_CAS`, deploy exit0, reopen `LIVE_ADMIN_HEALTHY`, postcheck hijau (smoke `/`200
  `/akun`401 `/murid/`303 `/cek-kemampuan`200, galat 0, histori terjaga, config lain = hash prepare), cleanup 4 direktori.
- Verifikasi agent sesudahnya: env container `OSN_BILANGAN_SEKOLAH=1`, baris terakhir `visual.conf` = flag,
  `BILSEK_AKTIF_OK` di container live. Tahap QRIS tetap `nonaktif`, transfer tetap aktif.
- Backup induk `/opt/osn/cadangan/deploy-bilsek-aktif-20261123/`, salinan lokal
  `mesin/cadangan/deploy-bilsek-aktif-20261123/` (gitignored). Approval terkonsumsi rilis ini ada di
  `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Deploy font lokal & CSP tanpa Google — 23 November 2026

Controlled `deploy-v2` memasang **7eaaf9d** (digest `sha256:4ddac0b4…d1ad`), healthy, menggantikan **bcfe8e2**.
Isi (9439dfa + 7eaaf9d): CSP membuka host Google hanya bila halaman memuatnya, font lokal di halaman publik/pesan/
Pusat Cek anak/riset/foto lembar, halaman pesan memakai lockup topbar guru, teks soal hasil Lomba pakai token,
tombol mode Lomba dua baris. Tanpa skema: kontrak tetap `bf0b1398…`, recovery tetap **3bd368e** (digest build ini
`sha256:dbe70b9a…bbf8`). Dispatch [45075498916](https://github.com/clarinovist/jagomat/actions/runs/45075498916).
Kit `deploy-font-lokal-20261123`: approval diarsipkan, `PERSIAPAN_OK`, backup lima file + riset, rehearsal C–B–C,
`deploy-v2` exit0, `LIVE_ADMIN_HEALTHY`, postcheck exit0 (`history_hash_preserved`). Smoke publik: `/` 200,
`/akun` 401, `/murid/` 303, CSP `/masuk` `font-src 'self'` tanpa host Google. Cleanup rehearsal kit ini dan kit
`selaras-anak-20261122` dijalankan (backup tetap).

## Deploy area anak selaras design system — 22 November 2026

Controlled `deploy-v2` memasang **bcfe8e2** (digest `sha256:bfbfae09…d3e8`), healthy, menggantikan **6770f5b**.
Isi: shell murid (satu topbar, kolom 46rem), font same-origin tanpa Google di halaman anak, Simulasi grid nomor
lipat, tombol Lomba anak koral, anak tanpa kuki ke `/masuk` polos. Tanpa skema: kontrak tetap `bf0b1398…`, recovery
tetap **3bd368e** (digest build ini `sha256:ed07aae6…c93a`). Dispatch
[45033902184](https://github.com/clarinovist/jagomat/actions/runs/45033902184). Kit `deploy-selaras-anak-20261122`:
approval diarsipkan, `PERSIAPAN_OK`, backup lima file + riset, rehearsal C–B–C, `deploy-v2` exit0, `LIVE_ADMIN_HEALTHY`,
postcheck exit0 (smoke `/` 200, `/akun` 401, `/murid/` 303; `history_hash_preserved`).

## Deploy kartu Mode Lomba dihapus dari tab Perkembangan — 22 November 2026

Controlled `deploy-v2` memasang **6770f5b** (digest `sha256:9836d415…3615`), healthy, menggantikan **2b56f45**.
Isi: kartu Mode Lomba di tab Perkembangan anak dihapus (diatur dari kartu anak `/akun?section=siswa`). Tanpa skema:
kontrak tetap `bf0b1398…`, recovery tetap **3bd368e** (digest build ini `sha256:d8e10e74…3138`). Dispatch
[45027018129](https://github.com/clarinovist/jagomat/actions/runs/45027018129). Kit `deploy-kartu-lomba-20261122`:
approval diarsipkan, `PERSIAPAN_OK`, backup lima file + riset, rehearsal C–B–C, `deploy-v2` exit0, `LIVE_ADMIN_HEALTHY`,
postcheck exit0 (smoke `/` 200, `/akun` 401, `/murid/` 303; `history_hash_preserved`).

## Deploy Simulasi Lomba 35 soal + durasi per anak (pin recovery baru) — 22 November 2026

Controlled `deploy-v2` memasang **2b56f45** (digest `sha256:2ca8c057…cbb5b`), healthy, menggantikan **3667919**.
Isi: mode Simulasi Lomba 35 soal/60 menit di `/murid/lomba`, durasi Latihan/Simulasi per anak oleh Guru (5-180 menit),
target/riwayat/nilai per mode; migrasi saat start: `lomba_soal` dibangun ulang (CHECK nomor 1..35), kolom
`lomba_sesi.mode` dan `lomba_penugasan.durasi_*`. Dispatch [45025484071](https://github.com/clarinovist/jagomat/actions/runs/45025484071)
(validator workflow diperbaiki di 8c86ce3; sejak 7b299cc `release_metadata.py --check` selalu gagal).

- **Kontrak bergeser** `47a7cd9d…` → **`bf0b1398…04b3`**. Recovery baru **3bd368e** di branch `recovery-lomba-simulasi`
  = 43935bd (skema + store + perakit, UI masih Latihan) + commit kontrak; digest `sha256:6360dc40…e61d`; pair `ok`,
  `provider_calls` 0. Pin di `main` 2b56f45 (metadata, `deploy.yml`, anchor koleksi 26.509 nodeid).
- Kit `deploy-lomba-simulasi-20261122`: approval lama diarsipkan, `PERSIAPAN_OK`, backup lima file + riset, rehearsal
  C–B–C (harness `rehearsal.py` diperbaiki: kolom baru di belakang boleh, kolom lama wajib identik baris demi baris),
  `deploy-v2` exit0, `LIVE_ADMIN_HEALTHY` (probe live: `lomba_soal` lebar, kolom mode/durasi ada, FK jawaban bersih),
  postcheck exit0 (smoke `/` 200, `/akun` 401, `/murid/` 303; `history_hash_preserved`), cleanup 4 direktori.
  Backup `/opt/osn/cadangan/deploy-lomba-simulasi-20261122/` + salinan lokal `mesin/cadangan/...` (gitignored).
- Rollback ke 3bd368e/3667919: DB lebar tetap terbaca; Simulasi yang sedang berjalan tidak bisa dibuka di nomor 11-35
  (UI lama) — kumpulkan dulu sebelum rollback.

## Deploy selaras area guru (font same-origin, satu shell) — 22 November 2026

Controlled `deploy-v2` memasang **3667919** (digest `sha256:dd695a2c…22ed4`), healthy/restart0, menggantikan **deb96ef**.
Isi: font merek same-origin `/aset/font-*-v1.ttf` di semua halaman guru termasuk privat (CSP `font-src 'self'`),
satu topbar `_topbar_stitch` + `LEBAR_SHELL_GURU` 60rem, menu akun identik, aksi utama guru teal, perbaikan
Perkembangan/Latihan/laporan-ortu/lomba/tinjau sesi. Tanpa skema/store: kontrak tetap `47a7cd9d…`, recovery tetap
**1206bc9**. Dispatch `audit=false` [45018240454](https://github.com/clarinovist/jagomat/actions/runs/45018240454).
Kit `deploy-selaras-guru-20261122`: approval diarsipkan, `PERSIAPAN_OK`, backup lima file + riset, rehearsal C–B–C,
`deploy-v2` exit0, `LIVE_ADMIN_HEALTHY`, postcheck exit0 (smoke `/` 200, `/akun` 401, `/murid/` 303; aset font 200
`font/ttf`), cleanup 4 direktori.

## Deploy tombol Mode Lomba di halaman akun — 22 November 2026

Controlled `deploy-v2` memasang **deb96ef** (digest `sha256:6430fc3c…b076`), healthy/restart0, menggantikan **7982f2c**.
Isi: kartu anak di `/akun?section=siswa` menampilkan status Mode Lomba + tombol Aktifkan/Matikan (`contest_account`,
aksi `mode_lomba`, hanya `aktif`, kepemilikan `siswa_milik`/admin). Tanpa skema/store: kontrak tetap `47a7cd9d…`,
recovery tetap **1206bc9** (digest dibangun ulang). Dispatch `audit=false`
[45009539396](https://github.com/clarinovist/jagomat/actions/runs/45009539396); tes akun+Lomba terarah 196 lolos, mutation
kepemilikan merah→hijau. Kit `deploy-lomba-akun-20261122`: approval diarsipkan, `PERSIAPAN_OK`, backup lima file + riset,
rehearsal C–B–C, `deploy-v2` exit0, `LIVE_ADMIN_HEALTHY`, postcheck exit0, smoke publik sama, cleanup.

## Deploy Mode Lomba per anak (pin recovery baru) — 22 November 2026

Controlled `deploy-v2` memasang **7982f2c** (digest `sha256:31cc1c59…986b`), healthy/restart0, menggantikan **4a6b93e**.
Isi: judul anak "Mode Lomba" (tanpa nama acara), tabel aditif `lomba_penugasan` + `contest_assignment_store`, gerbang
`contest_gate.aktif_untuk` (sakelar admin = induk; anak tanpa penugasan aktif tidak melihat Lomba, rute 404 identik),
pengaturan Guru di `/anak/<id>/lomba` (POST `/anak/<id>/lomba/pengaturan`). Dispatch `audit=false`
[45005381348](https://github.com/clarinovist/jagomat/actions/runs/45005381348); tes terarah lokal 416 + metadata/kontrak 256
lolos, mutation gerbang per anak dan kepemilikan POST merah→hijau.

- **Kontrak bergeser** `4b20d8ce…` → **`47a7cd9d…c674`** (tabel baru). Recovery baru **1206bc9** di branch
  `recovery-lomba-penugasan` = 47bfc46 (skema + store saja, gerbang masih global seperti 4a6b93e) + commit kontrak;
  digest `sha256:dfff9465…cd55`; pair `ok`, `provider_calls` 0. Pin di `main` 7982f2c: metadata, `deploy.yml`
  (RECOVERY_SHA + dua checkout), anchor koleksi 26.438 nodeid.
- Kit `deploy-lomba-penugasan-20261122` (REV_OLD 4a6b93e kontrak 4b20d8ce; probe kandidat menguji `aktif_untuk`
  fail-closed pada DB sintetis /tmp). Approval consumed diarsipkan, `PERSIAPAN_OK`, backup lima file + riset, rehearsal
  C–B–C, `deploy-v2` exit0, `LIVE_ADMIN_HEALTHY`, postcheck exit0, smoke publik sama, cleanup 4 direktori. Backup
  `/opt/osn/cadangan/deploy-lomba-penugasan-20261122/` + salinan lokal `mesin/cadangan/...` (gitignored).
- Pasca-deploy: sakelar induk `OSN_LOMBA` hidup, `lomba_penugasan` 0 baris → **Mode Lomba belum tampil untuk anak mana
  pun** sampai Guru mengaktifkan. 0 sesi lomba berjalan saat swap.
- Rollback ke recovery 1206bc9 aman (tabel dikenali; gerbang kembali global). Rollback ke 4a6b93e/a8c587e: tabel diabaikan.

## Deploy UI Latihan Lomba + paket konfigurasi — 22 November 2026

Controlled `deploy-v2` memasang **4a6b93e** (digest `sha256:1dd730e1…67f1`), healthy/restart0, menggantikan
**179733f**. Isi: UI anak Latihan Lomba (tautan Beranda, Selesai sekunder, pindah otomatis ke soal kosong, konfirmasi
dengan nomor kosong, hasil ringkas + lipat, hitung mundur dan target harian dari `contest_paket`), isian bersepasi
diterima (`contest_http.buang_spasi`), halaman Guru (sesi asal kumpul dikecualikan dari agregat, riwayat kartu di HP,
label jenis). Tanpa migrasi. Dispatch `audit=false` [44996957973](https://github.com/clarinovist/jagomat/actions/runs/44996957973):
build + verifikasi pasangan tanpa suite penuh (keputusan pemilik 22 Nov); tes lomba/beranda/kontrak lokal 2.273 lolos.

- Kontrak kandidat = recovery = live = `4b20d8ce…0aa3`; recovery tetap **a8c587e**, digest dibangun ulang
  `sha256:eb69ef21…bdf7`; pair `ok`, `provider_calls` 0. `contest_store.py` sengaja identik dengan 179733f agar
  fingerprint `PROBE_KONTRAK` tidak bergeser. Kit `deploy-lomba-ui-20261122` (salinan kit matematika-awal; deployer
  `8bb44ec2…` sama; probe kandidat/live menambah asersi `contest_paket`/`buang_spasi`).
- Approval consumed pagi diarsipkan (`archive_approval.py`, dry-run lalu apply). `PERSIAPAN_OK`, backup lima file +
  riset, rehearsal C–B–C, `deploy-v2` exit0, reopen `LIVE_ADMIN_HEALTHY`, postcheck exit0 (smoke publik `/` 200,
  `/akun` 401, `/murid/` 303, `/cek-kemampuan` 200; galat 0; config dan hash histori terjaga), cleanup 4 direktori.
  Backup `/opt/osn/cadangan/deploy-lomba-ui-20261122/`, salinan lokal `mesin/cadangan/deploy-lomba-ui-20261122/`.
- **Sakelar `OSN_LOMBA` sudah HIDUP** di `sakelar.db` sejak 22 Nov 01:49 UTC (dinyalakan Pemilik setelah deploy 179733f;
  baris versi 2). Prepare pertama berhenti di probe `lomba_harus_mati` tanpa perubahan produksi; kit disesuaikan
  menjadi "sakelar tetap hidup" (0 sesi berjalan saat swap). Kunci JSON postcheck `lomba_mati` adalah nama lama;
  asersinya kini `contest_gate.aktif() is True`.
- Sisa: uji di HP anak; pengaturan paket/penugasan di DB setelah 12 Des (plan lokal `2026-11-22-lomba-paket-pengaturan.md`).

## Deploy Matematika Awal 25 jenis + Latihan Lomba (mati) — 22 November 2026

Controlled `deploy-v2` memasang **179733f** (digest `sha256:06b39be0…9c3c`), healthy/restart0, menggantikan
**63f8756**. Isi: 63 commit (topik `matematika-awal` 25 jenis, keluarga visual dan descriptor `adegan_awal`,
Latihan Lomba, metrik runtime, kencang-saat-start, Peta/retensi R1, backup off-site). Dispatch `audit=false`
(`44964143052`): build + verifikasi pasangan tanpa suite penuh (keputusan pemilik 22 Nov); suite penuh
terakhir yang selesai pada `9ccf420`/`67b7fcd` hijau selain dua tes yang sudah diperbaiki dan satu flake lama.

- Kontrak kandidat = recovery = `4b20d8ce…` (live lama `660fe235…`); recovery **a8c587e** digest
  `sha256:65130244…98bb`; pair terverifikasi, `provider_calls` 0. Kit `deploy-matematika-awal-20261122`.
- `PERSIAPAN_OK`, backup lima file + riset, rehearsal C–B–C, `deploy-v2` exit0, reopen `LIVE_ADMIN_HEALTHY`,
  postcheck exit0 (smoke `/` 200, `/akun` 401, `/murid/` 303, `/cek-kemampuan` 200, admin 404 anonim).
- **Config tidak diubah:** `/opt/osn/visual.conf` (hash `0ba411c8…`), `OSN_VISUAL_KELUARGA` tanpa
  `matematika-awal`, `OSN_LOMBA` tidak ada (mati). `OSN_MATEMATIKA_AWAL` tidak diset: bawaan kode 1, topik
  terbuka untuk guru (keputusan pemilik 22 Nov: buka langsung, sebelum ulasan Mutia).
- Sisa: ulasan Mutia (rentang, malrule hipotesis K/H); flag visual `matematika-awal` dan `OSN_LOMBA` tetap
  mati; rollback sesudah ada sesi `awal_*` butuh recovery yang mengenali ID baru (matriks di bawah).

**Pin recovery (22 Nov):** recovery **`a8c587e`** di branch `recovery-matematika-awal`
(`68c68d9` kontrak -> `82aae88` pin -> `e94244d` anchor koleksi 26.123 nodeid -> `a8c587e` perbaikan tes
lembar P6 dan pancingan; gate `9ccf420` merah di dua tes itu), dibuat dari `40d57aa`.
Kontrak kandidat = recovery = **`4b20d8ce…0aa3`** (bergeser dari `660fe235…7231`). Penyebab pergeseran:
`schema.py` + `schema_lomba.py` + `contest_store.py` (tiga tabel aditif), `serve.py` (`metrik_runtime`,
`berkas_data.kencangkan_saat_start`), `visual_contract.py` + `question_views.py` (descriptor
`adegan_awal` dan proyektor `matematika-awal`). `test_kontrak_candidate_identik_dengan_recovery_pinned`
kembali hijau (sebelumnya merah karena pin masih `4cef3ab`/`660fe235`). **Branch
`recovery-matematika-awal` wajib dipush ke origin sebelum `main`** (CI memeriksa `a8c587e`).

### Matriks rollback (kandidat -> live lama 63f8756 atau recovery)

| Perubahan | Setelah deploy | Rollback kode | Catatan |
| --- | --- | --- | --- |
| Tabel `lomba_sesi/soal/jawaban` | dibuat `IF NOT EXISTS` saat start | aman: kode lama mengabaikan tabel; `ON DELETE CASCADE` tetap jalan di SQLite | tanpa migrasi data |
| `sakelar.db` (`OSN_LOMBA`) | CHECK diperlebar hanya saat `ubah()` pertama; `VERSI_SKEMA` tetap 1 | aman: nama lama tetap sah | selama sakelar tidak diubah, DB tak disentuh |
| `kencangkan_saat_start` | mode 0600 + WAL pada DB yang sudah ada | aman: tanpa DDL, tanpa `user_version` | cadangan harian tetap menormalkan salinan |
| Metrik runtime | memori saja, dicetak ke stdout (halaman `/admin/metrik` dihapus 2 Des 2026) | aman | tanpa tabel |
| Descriptor `adegan_awal` v1 | hanya dihasilkan bila `matematika-awal` ada di `OSN_VISUAL_KELUARGA` | reader lama menolak skema ini | **flag TIDAK dinyalakan**; `/opt/osn/visual.conf` tidak diubah |
| 25 template `matematika-awal` | topik dibuka bila `OSN_MATEMATIKA_AWAL=1` (BAWAAN 1) | **tidak aman bila sudah ada sesi/bank `awal_*`**: kode lama memanggil `REGISTRI[template_id]` -> `KeyError` | mitigasi: deploy dengan `OSN_MATEMATIKA_AWAL=0` sampai ulasan Mutia selesai, lalu nyalakan; rollback sesudah ada sesi `awal_*` butuh recovery yang mengenali ID baru (kandidat/recovery ini) |

Gerbang yang tersisa setelah deploy: ulasan Mutia, keputusan menyalakan flag visual `matematika-awal` dan
`OSN_LOMBA`.

## Deploy perbaikan draf cetakan AI (thinking dimatikan) — 21 November 2026

Controlled `deploy-v2` memasang **63f8756** (digest `sha256:b504a774…2884`), healthy/restart0, menggantikan
**b512df0**. Isi: klien `cetakan_ai` mengirim `"thinking": {"type": "disabled"}` agar DeepSeek tidak menghabiskan
`max_tokens` 1500 untuk reasoning. Model, temperature, `max_tokens`, batas 8192 byte, timeout, dan kuota tidak berubah;
tanpa migrasi data. Pemilik memilih opsi ini (bukan menaikkan limit) setelah penundaan pagi ini.

- Gate dispatch [44859376175](https://github.com/clarinovist/jagomat/actions/runs/44859376175) hijau: kandidat 4/4,
  recovery 4/4, pair `ok`, `provider_calls` 0. Kontrak kandidat = recovery = live **`660fe235…7231`** (tidak bergeser);
  recovery tetap **4cef3ab**, digest dibangun ulang `sha256:43c4c50c…abfe`.
- Kit `deploy-cetakan-ai-fix-20261121` (salinan kit sebelumnya; probe kandidat dan live menambah asersi
  `thinking: disabled`; deployer tidak berubah, hash `8bb44ec2…`). `PERSIAPAN_OK`, hold mulai 10.25.08 WIB, kandidat
  mulai 10.27.01 WIB, backup empat DB + `sandi.json` + riset, rehearsal C–B–C, `deploy-v2` exit0, reopen
  `LIVE_ADMIN_HEALTHY`, postcheck exit0 (smoke publik sama dengan rilis b512df0, probe sintetis termasuk
  `cetakan_ai` lulus, galat Traceback/OperationalError/IntegrityError 0, config dan hash histori terjaga).
  Cleanup 4 direktori sementara, backup dipertahankan.
- Backup induk `/opt/osn/cadangan/deploy-cetakan-ai-fix-20261121/`, salinan lokal
  `mesin/cadangan/deploy-cetakan-ai-fix-20261121/` (gitignored).
- **Uji kunci asli (pasca-deploy, satu panggilan, kelas 2 bab 2, muatan hanya kelas/bab/aturan):** 1.745 byte,
  `finish_reason=stop`, `content` 1.187 karakter, `reasoning_content` kosong, **3 kandidat** terurai;
  usage 617 prompt + 481 completion = 1.098 token. Draf AI kini berfungsi di level klien.
- Sisa: uji UI end-to-end oleh Pemilik (butuh sandi admin; validasi mesin dan simpan draf belum dilihat lewat
  halaman); C4 tetap ditunda.

## Deploy cetakan soal berpola dan draf cetakan AI — 21 November 2026

Controlled `deploy-v2` memasang **b512df0** (digest `sha256:2b04eb27…8415`), healthy/restart0, menggantikan
**55aaa499** (WAL lima DB). Isi: halaman admin cetakan soal berpola (C2: daftar, buat, ubah, periksa, setujui,
nonaktifkan; tabel Kurikulum Merdeka dan "Buat soal" ikut menghitung cetakan aktif) dan draf cetakan dari AI
(C3: tombol di halaman cetakan bab, kuota 20 permintaan/hari WIB, klien `cetakan_ai` terpisah dari `llm.py`,
`cetakan_ai.db` opsional). Setiap kandidat divalidasi mesin; yang lolos tetap berstatus draf dan harus disetujui
Guru. Tanpa migrasi data: `cetakan.db` sudah ada sejak C1 dan `cetakan_ai.db` dibuat saat permintaan pertama.

- Gate dispatch [44834991277](https://github.com/clarinovist/jagomat/actions/runs/44834991277) hijau: kandidat
  4/4, recovery 4/4, pair terverifikasi, `provider_calls` 0. Kontrak kandidat = recovery = live
  **`660fe235…7231`**; recovery **4cef3ab** (kode C3 + anchor koleksi 20.512 nodeid, writer2), digest
  `sha256:b51080b9…6af2`. Dua gate sebelumnya ditahan: kontrak bergeser karena `cetakan_ai_store.py` ikut
  probe kontrak (diperbaiki dengan pin recovery baru), lalu anchor koleksi shard belum diukur.
- Kit `deploy-cetakan-ai-20261121`; `PERSIAPAN_OK`, hold 06.29.13–06.30.59 WIB (±1 mnt 46 dtk, Caddy 503, dua
  cron ditahan), backup empat DB + `sandi.json` + riset, rehearsal C–B–C, `deploy-v2` exit0, reopen
  `LIVE_ADMIN_HEALTHY`, postcheck exit0.
- Postcheck: revision/digest exact, `/`200 `/akun`401 `/murid/`303 `/cek-kemampuan`200 `/paket-coba`200
  `/contoh-peta-kemampuan`200, `/admin/kurikulum` dan `/admin/kurikulum/cetakan` 404 anonim; probe sintetis
  (writer2, funnel, gerbang bayar, `cetakan_ai`, WAL, level) lulus; galat
  Traceback/OperationalError/IntegrityError 0; config dan hash histori terjaga. Cleanup 4 direktori, backup
  dipertahankan.
- Backup induk `/opt/osn/cadangan/deploy-cetakan-ai-20261121/`, salinan lokal
  `mesin/cadangan/deploy-cetakan-ai-20261121/` (gitignored). Approval `55aaa499` terkonsumsi diarsipkan ke
  `approval-consumed-55aaa499.json`.
- **Uji kunci asli (pasca-deploy):** satu panggilan `cetakan_ai._kirim` dari container untuk kelas 2 bab 2
  (muatan hanya kelas/bab/aturan, tanpa data anak/akun) selesai 5.272 byte (di bawah 8 KB) tetapi
  `finish_reason=length` dan `message.content` kosong: `deepseek-flash` menghabiskan 1.500 token pada
  `reasoning_content` (`reasoning_tokens=1500`). Jalur HTTP karena itu menampilkan "Jawaban AI bukan JSON yang
  bisa dibaca." **Draf AI belum berguna dengan model/`MAKS_TOKEN` saat ini**; Pemilik memutuskan
  **menunda perbaikan** (21 November 2026). Jalur manual C2 tidak terpengaruh, tetapi setiap percobaan
  tetap memakai satu slot kuota harian dan berakhir dengan galat.
- **Backup host diperbarui sebelum rilis:** `/opt/osn/backup-tool/mesin` disalin dari source C3 (termasuk
  `cetakan_ai_store.py` dan `jurnal_wal.py`); `operational_backup.py` dan `backup_harian.py` diganti versi HEAD
  (`3512b408…`, `1df662d0…`), salinan lama `.bak-20261121`. Validasi bundle lama lulus; backup harian
  `20261121-053531` dibuat dan diperiksa (lima DB wajib + `sandi.json`; `opsional/` kosong karena berkas
  opsional belum ada).
- Sisa: uji UI end-to-end oleh Pemilik (butuh sandi admin) dan keputusan perbaikan draf AI; C4 (cetakan masuk
  latihan anak) tetap ditunda.

## Deploy WAL SQLite semua store — 20 November 2026

Controlled `deploy-v2` memasang **55aaa499** (digest `sha256:15436d66…1219`), healthy/restart0, menggantikan
**fa037344** (deploy beranda funnel pagi 20 Nov; belum ada bagian khusus di dokumen ini, revision live sebelumnya
tercatat `ac93885`). Isi: `PRAGMA journal_mode=WAL` di `siapkan()` semua store durable — `latihan.db`,
`admin-control.db`, `ai-control.db`, `pendamping.db`, dan `riset-konsumen.db` — plus helper `jurnal_wal.py`,
normalisasi salinan backup ke `DELETE`, dan perbaikan snapshot hapus-keluarga.

- Gate dispatch [44743114010](https://github.com/clarinovist/jagomat/actions/runs/44743114010) hijau: kandidat 4/4,
  recovery 4/4, pair terverifikasi, `provider_calls` 0. Kandidat dan recovery sama-sama kontrak
  `85c34051…6c52`; recovery dipin ke `bf5de20` (kode WAL, koleksi 20.042 nodeid), mode `migrasi`,
  `siap_pasang=false`, job `pasang` literal false.
- Kit `deploy-wal-20261120`; `PERSIAPAN_OK`, hold 20.38.40–20.41.40 WIB (±3 mnt, Caddy 503, dua cron ditahan),
  backup 4 DB + `sandi.json` + riset terpisah, rehearsal C–B–C dengan cek `journal_mode=wal`, `deploy-v2` exit0,
  reopen `LIVE_ADMIN_HEALTHY`, postcheck exit0.
- Postcheck: revision/digest exact, `/`200 `/akun`401 `/murid/`303 `/cek-kemampuan`200 `/paket-coba`200
  `/contoh-peta-kemampuan`200 `/admin/*`404 anonim; probe sintetis (writer2, funnel aktif, gerbang bayar,
  schema pesanan, transfer mati) lulus; lima DB `journal_mode=wal`, `integrity_check=ok`, FK bersih; galat
  Traceback/OperationalError/IntegrityError 0; config dan hash histori terjaga.
- Backup induk `/opt/osn/cadangan/deploy-wal-20261120/`, salinan lokal tidak diambil (bundle tetap di VPS;
  backup harian 21.45 + off-site R2 tetap berjalan). Backup pasca-deploy `20261120-204359` dan backup cron pertama
  `20261120-214501` sudah diuji: 5 DB `journal_mode=delete` (salinan portabel), `integrity_check=ok`, dan drill
  dari objek R2 terenkripsi lulus.
- **Catatan operator:** `pendamping.db` diaktifkan ke WAL lewat `assistant_schema.siapkan()` setelah candidate
  sehat karena startup `serve.py` belum memanggil fungsi itu; DB baru akan menjadi WAL saat `siapkan()` pertama.
  Ini bukan kegagalan deploy, tetapi kandidat berikutnya perlu memanggil `assistant_schema.siapkan()` di startup
  agar semua store konsisten sejak boot.

## Deploy sakelar admin, profil guru, label awam, dan retensi cek — 19 November 2026

Controlled `deploy-v2` memasang **ac93885** (digest `sha256:0f49d9a7…c205`), healthy, menggantikan `efe9514`.
Isi: `/admin/sakelar` (empat sakelar, DB terpisah `/data/sakelar.db` dengan env fallback), `/admin/profil-guru`
(profil guru peninjau tampil di funnel, cache 30 detik), label topik awam di ringkasan cek orang tua (hasil lama
yang tersimpan sebagai nama resmi dipetakan saat render), dan sapuan retensi cek harian lewat cron
`/etc/cron.d/osn-cek-retensi` (20.43 WIB: zona server `Asia/Jakarta`, jam cron = WIB, bukan UTC; dikoreksi 23 Nov 2026 dari log yang ditulis 20.43).

- Push `ac93885` CI cepat hijau (13.835 test). Gate dispatch [44553890532](https://github.com/clarinovist/jagomat/actions/runs/44553890532)
  hijau: kandidat 4/4, recovery 4/4, pair terverifikasi, `provider_calls` 0. Kontrak kandidat = recovery = live
  `699d79ff…5ddd2d`; recovery `7bab118` digest `sha256:f3331a1f…f103`. Job `pasang` tetap literal false.
- Kit `deploy-sakelar-retensi-20261119`; `PERSIAPAN_OK`, hold 22.39.30–22.41.32 WIB (±2 mnt 2 dtk, Caddy 503,
  dua cron lama ditahan), backup empat DB + `sandi.json` + riset, rehearsal C–B–C, `deploy-v2` exit0,
  reopen `LIVE_ADMIN_HEALTHY`, postcheck exit0.
- Cron retensi dipasang **setelah** deploy sehat; satu sapuan awal dijalankan di image live dan mencetak agregat
  (0 bahan dihapus karena tabel `cek_gratis` masih 0 baris). `cek_retensi.py` fail-closed bila daftar akun
  kosong/tidak terbaca dan hanya menghapus bahan mentah, bukan turunan skor/kategori/ringkasan.
- Migrasi aditif `profil_guru_settings.py --database /data/admin-control.db` dijalankan setelah reopen:
  tabel `profil_guru` + `profil_guru_audit` terpasang, `validasi_schema=true`, `user_version` tetap 9,
  integrity/FK bersih. Tanpa langkah ini halaman admin hanya menampilkan "Penyimpanan belum siap".
- Postcheck: revisi/digest exact, smoke `/`200 `/cek-kemampuan`200 aktif `/paket-coba`200
  `/contoh-peta-kemampuan`200 `/akun`401 `/murid/`303, `/admin/cek-topik` `/admin/sakelar` `/admin/profil-guru`
  404 anonim; probe sintetis funnel/gerbang/sakelar/profil/label awam lulus; galat 0; config dan hash histori terjaga.
- Backup induk `/opt/osn/cadangan/deploy-sakelar-retensi-20261119/`, salinan lokal
  `mesin/cadangan/deploy-sakelar-retensi-20261119/` (gitignored). Approval cutover
  `c3f842006c91bd02eaa0833f73a207f6` terkonsumsi dan diarsipkan ke
  `approval-consumed-ac93885.json` setelah kedaluwarsa.
- **Catatan operasional:** `/admin/sakelar` baru mengubah perilaku setelah admin menyimpan sakelar (sebelum itu env
  tetap fallback). Profil guru tampil di funnel hanya bila admin menambahkan profil `tampil=1`. Cron retensi
  mengikuti daftar akun di `/data/sandi.json`; backup operasional kini harus ikut menahan tiga cron writer.

## Deploy funnel Peta Kemampuan, topik cek, dan kode transfer nonaktif — 19 November 2026

Controlled `deploy-v2` memasang **efe9514** (digest `sha256:889343b5…1151a`), healthy, menggantikan
`a1443b3`. Isi sejak a1443b3: landing funnel playful v4 + `/contoh-peta-kemampuan`, topik cek gratis
mengikuti kelas anak, halaman admin baca-saja `/admin/cek-topik`, serta **kode transfer rekening**
(`schema_transfer`, panel admin, retensi) yang tetap **nonaktif**: tabel `transfer_*`/`rekening_*`
belum dimigrasikan dan `PESANAN_TRANSFER_AKTIF` tidak diisi. Pin recovery `7bab118` (digest
`sha256:a99a2ea0…dfac`), kontrak kandidat = recovery = `699d79ff…5ddd2d`; live lama a1443b3 =
`dea0cff8…9f78`.

- Push `efe9514` CI cepat hijau; gate dispatch [44533413993](https://github.com/clarinovist/jagomat/actions/runs/44533413993)
  hijau: kandidat 4/4, recovery 4/4, build & push exact digest, pair verified, `provider_calls` 0.
- Deployer source gate dipasang atomik `cdd132c9…796d2f` → **`8bb44ec2…7820`** (probe idempotensi
  skema pesanan/transfer/rekening); binary lama `/opt/osn/osn-deploy.bak-20261119T204124`.
- Kit `deploy-funnel-peta-20261119`; `PERSIAPAN_OK`, hold 20.42.29–20.47.34 WIB (±5 mnt 5 dtk, Caddy 503),
  backup empat DB + `sandi.json` + riset terpisah, rehearsal C–B–C, `deploy-v2` exit0, reopen
  `LIVE_ADMIN_HEALTHY`, postcheck exit0.
- Postcheck exact: revisi/digest, `/`200 `/akun`401 `/murid/`303 `/cek-kemampuan`200 halaman aktif
  `/paket-coba`200 `/contoh-peta-kemampuan`200 `/admin/cek-topik`404 anonim; probe sintetis writer2,
  funnel aktif, gerbang bayar terbuka, schema pesanan valid, 0 order, transfer mati; galat 0; config
  dan hash histori terjaga.
- Approval cutover `1230456f884fddd391209f61c9ba65f7` terkonsumsi dan sudah diarsipkan ke
  `approval-consumed-efe9514.json` setelah kedaluwarsa.
- Backup induk `/opt/osn/cadangan/deploy-funnel-peta-20261119/`, salinan lokal
  `mesin/cadangan/deploy-funnel-peta-20261119/` (gitignored).
- **Belum:** migrasi `transfer_*`/`rekening_*` dan aktivasi `PESANAN_TRANSFER_AKTIF` (urutan operator di
  bawah; keputusan terpisah); deliverable Fase 4 tetap menyusul/manual.

## Kandidat transfer rekening Paket Coba — urutan operator (belum dirilis, bukan snapshot)

Bagian ini bukan snapshot rilis: snapshot terbaru bagian "Deploy funnel Peta Kemampuan" di atas. Kode transfer
rekening (skema `transfer_*`, rekening `rekening_*`, panel admin, retensi) sudah ikut terpasang di produksi
sejak `efe9514` (19 Nov 2026), tetapi tabelnya belum dimigrasikan dan fiturnya **tidak aktif**:
gerbangnya fail-closed (`PESANAN_TRANSFER_AKTIF` tepat `1` + funnel + runtime produksi + rekening terisi). Perintah
operator di bawah tidak dijalankan startup, GET, atau rilis otomatis dan selalu mensyaratkan `--database` eksplisit;
jalankan lebih dulu terhadap **salinan** terverifikasi.

Urutan: (1) hold dan write hold seperti rilis migrasi biasa; (2) backup coherent empat DB + `sandi.json`. Folder bukti
tidak ikut backup (keputusan Pemilik: bukti sementara 30 hari; inventaris `admin_backup` dan bundle operasional hanya
berkas bernama tetap, jadi folder itu tidak tersapu); (3) migrasi salinan, lalu live:
`mesin/.venv/bin/python mesin/pesanan_transfer_migrasi.py --database <admin-control.db>` (idempoten; memasang
`transfer_*` dan `rekening_*` tanpa seed dan tanpa bump `user_version`; bila `pesanan_*` belum terpasang perintah
gagal keras, `--termasuk-pesanan` memasangnya lebih dulu sebagai langkah rilis tersendiri); (4) lepas hold, lalu
admin mengisi rekening di `/admin/pesanan/rekening`; (5) keputusan Pemilik 23 Nov 2026: QRIS ditutup saat transfer dibuka, jadi
admin menurunkan tahap pembayaran `checkout` -> `rekonsiliasi` di `/admin/sakelar` (callback/rekonsiliasi order Midtrans lama tetap
jalan); (6) baru menyalakan `PESANAN_TRANSFER_AKTIF` di `/admin/sakelar` (baris DB sakelar menang atas env; produksi sudah punya
barisnya dengan nilai 0, jadi `visual.conf` tidak perlu diubah). Folder bukti bawaannya `bukti-transfer` di samping
`admin-control.db` pada volume data persisten, sehingga selamat dari pergantian container; bila `OSN_DIREKTORI_BUKTI`
diubah, arahkan ke folder 0700 di volume data yang sama, bukan ke dalam filesystem container.

SOP rekening tujuan (pengganti sementara temuan #6 tinjauan 19 Nov, keputusan Pemilik 23 Nov 2026): audit `rekening_audit` hanya
menyimpan sidik, jadi setiap mengubah rekening admin wajib mengabari Pemilik dan grup tim (bank + 4 digit terakhir lama dan baru)
sebelum menyimpan; Pemilik mencocokkan rekening yang tampil di `/pesanan` setelahnya. Admin wajib mencocokkan setiap bukti dengan
mutasi bank sebelum menyetujui, terutama bila detail order memperingatkan berkas bukti identik di order lain.

Retensi 30 hari sesudah keputusan + berkas yatim > 24 jam (keputusan Pemilik 23 Nov 2026: dijadwalkan harian lewat cron yang
dipasang kit rilis pembukaan transfer; selain itu jangan memasang cron/worker tanpa izin):
`mesin/.venv/bin/python mesin/pesanan_retensi.py --database <admin-control.db> [--folder <folder-bukti>]`. `--folder`
wajib sama dengan folder bukti aplikasi (nilai `OSN_DIREKTORI_BUKTI` di container, atau default di samping DB) atau
perintah dijalankan di dalam container; folder yang tidak ada tidak menandai apa pun di ledger (dilaporkan `gagal`,
exit 1) dan `berkas sudah hilang` yang tinggi adalah tanda folder salah. Urutannya hapus berkas lalu tandai di
ledger (idempoten; berkas yang sudah hilang tidak membuat macet), dan sisa `.tmp-*` lebih tua dari satu jam dibuang.
Ringkasannya hanya angka. Bukti yang belum diputuskan tidak pernah dihapus. Perintah yang sama kini juga menyapu bukti
transfer langganan Latihan Harian (subfolder `harian/` dari `--folder`, tabel `harian_bukti` di DB belajar): DB belajar
dicari lewat `--database-belajar`, lalu env `OSN_BERKAS_DB`, lalu `latihan.db` di samping admin-control.db, dan dilewati
bila tidak ada. Tidak perlu cron baru.

## Kandidat purna (voucher/deposit, janji terbit) — sudah dimigrasikan & dirilis di `1e61c8f` (24 Nov 2026)

Catatan historis urutan operator (sudah dijalankan dan dirilis di **1e61c8f**; lihat snapshot terbaru di atas). Skema `purna_*` (`schema_purna.py`: voucher/deposit dipakai, laporan terbit; tanpa tabel pilihan pembeli) dan
domain/admin-nya kini sudah terpasang dan dimigrasikan di produksi (`purna_voucher_pakai`, `purna_laporan_terbit`). Perintah operator tidak dijalankan startup, GET, atau rilis otomatis dan selalu
mensyaratkan `--database` eksplisit; jalankan lebih dulu terhadap **salinan** terverifikasi. Store admin kandidat fail-closed:
struktur `purna_*` yang parsial/berbeda/tanpa ledger pesanan + transfer membuat store menolak dibuka, sedangkan DB tanpa
`purna_*` tetap sah (absen = sah), jadi image kandidat aman dipasang sebelum migrasi.

Urutan: (1) **prasyarat, diperiksa bukan diasumsikan:** pada salinan backup terbaru (bukan DB live) jalankan
`sqlite3 "file:<salinan>/admin-control.db?mode=ro" "SELECT name FROM sqlite_master WHERE type='table' AND (name GLOB 'pesanan_*' OR name GLOB 'transfer_*')"`;
`pesanan_*` dan `transfer_*` wajib sudah ada di live. **Observasi bertanggal (24 Nov 2026, SSH read-only, agregat saja, DB `mode=ro` + `query_only`):** keenam tabel `pesanan_*` dan `transfer_*`/`rekening_*` sudah ada di live (2 order dibuat, 0 receipt, 0 `transfer_lunas`, 0 refund); catatan "belum dimigrasikan" di bagian transfer di atas adalah snapshot lama. **Periksa ulang saat rilis, jangan mengandalkan observasi ini.** Bila belum, selesaikan dulu urutan operator transfer di atas (CLI purna menolak
dengan exit 2 dan tidak mengubah apa pun; tidak ada opsi memasang pesanan/transfer dari sana); (2) hold dan write hold seperti
rilis migrasi biasa; (3) backup coherent empat DB + `sandi.json` (inventaris `admin_backup` bukan folder bukti);
(4) **rehearsal pada SALINAN** bundle: `admin_backup.rehearsal_bundle(bundle, migrator_ai=..., target_purna=True)` harus lolos
(bundle berisi purna lolos, purna parsial ditolak, bundle lama tanpa purna tetap lolos), lalu migrasi salinan DB:
`mesin/.venv/bin/python mesin/purna_migrasi.py --database <salinan/admin-control.db>` (exit 0, jalankan dua kali untuk memastikan idempoten);
(5) migrasi live dengan perintah yang sama pada `<admin-control.db>` live (idempoten; tanpa seed, tanpa bump `user_version`; exit 2 =
ditolak tanpa mengubah apa pun, jangan lanjut sebelum penyebabnya jelas); (6) probe image kandidat (`PROBE_IMAGE` memasang
purna dua kali di data sintetis, bukan DB live) dan probe skema live mode `ro`: `purna_*` valid, `PRAGMA foreign_key_check` kosong;
(7) lepas hold dan periksa health serta smoke publik standar tanpa menyentuh data anak.

Rollback: image lama (tanpa modul purna) tetap dapat membuka DB yang sudah ber-`purna_*` karena namespace tabelnya
sendiri dan validasi lamanya tidak mengenalnya (dikunci `test_schema_purna.py`); trigger tetap tertanam di DB. Tabel `purna_*`
**tidak dihapus** saat rollback (ledger append-only, bukti transaksi); mengembalikan data ke sebelum migrasi hanya lewat
bundle backup langkah (3). Kebijakan retensi/hapus keluarga untuk `purna_*` mengikuti `pesanan_*` dan keputusan finalnya
milik Pemilik.

Catatan rollback guard refund: image lama TIDAK punya guard "refund ditolak setelah voucher dipakai". Guard itu sengaja
ada di domain (`pesanan_refund_aturan.periksa_layak_refund` lewat `purna.voucher_dipakai`), bukan trigger DB, karena
tabel refund milik namespace lain. Akibatnya setelah rollback admin TIDAK boleh mencatat refund untuk order yang
voucher-nya sudah dipakai (periksa kartu "Voucher dan laporan" di Detail order: status "Sudah dipakai"); image lama
akan menerimanya dan ledger refund bersifat append-only (tidak bisa dibatalkan).

Catatan operasional "terlambat": status terlambat dan jam terbit bergantung pada admin mencatat laporan terbit
segera setelah laporan dikirim, karena jam pencatatan = jam terbit. Pencatatan yang ditunda membuat order tampak
terlambat (informasi untuk admin dan kalimat maaf di kartu pembeli; tidak membuka pilihan apa pun bagi keluarga). Kartu Detail order menampilkan petunjuk "Catat segera
setelah laporan dikirim." tepat di atas form terbit.

Ringkasan pin recovery baru (**BELUM DIJALANKAN; butuh izin push dan deploy terpisah**): kontrak kandidat bergeser karena
berkas baru dan perubahan store, jadi (a) buat cabang `recovery-purna` dari recovery terakhir + skema/store purna saja dan commit
kontrak, (b) push `recovery-purna` ke origin **sebelum** `main` (CI memeriksa SHA recovery), (c) dispatch gate pasangan
kandidat/recovery sampai `pair_verified`, lalu (d) perbarui `scripts/release-metadata.json` dan `RECOVERY_SHA` (workflow + dua
checkout, anchor koleksi) di `main`. Sesi persiapan ini tidak mengubah metadata rilis maupun menjalankan langkah-langkah itu.

## Aktivasi funnel Cek Kemampuan dan pembayaran Paket Coba — 19 November 2026

Aktivasi terkontrol di atas artifact yang sama, **a1443b3** (digest
`sha256:484774a0…d213ca`), recovery `5b8e1d3` (digest `sha256:40e69e40…13a7e0`).
Perubahan produksi: ledger `pesanan_*` dimigrasikan (6 tabel, 0 order; aditif, tanpa
bump `user_version` 9) dan **`FUNNEL_AKTIF=1`** ditulis ke `/opt/osn/visual.conf`
(CAS `99009c6d…` → `0ba411c8…`) di dalam hold, lalu container dimulai ulang lewat
`deploy-v2` dengan env baru. Gerbang pembayaran tiga syarat kini terbuka: funnel aktif,
sakelar efektif (secret + recovery pair + callback), dan tahap `checkout`.

- Kit `deploy-funnel-aktif-20261119`; `prepare` `PERSIAPAN_OK` (live a1443b3, funnel
  mati, tahap checkout, provider/callback/recovery/kebijakan siap, schema pesanan absent,
  tabel `cek_gratis`/`kontak_akun` ada). Hold 09.47.24–09.49.31 WIB (±2 mnt 7 dtk,
  Caddy 503), backup empat DB + `sandi.json` + riset, migrasi `schema_pesanan` pada
  salinan lalu live, rehearsal C–B–C pada DB termigrasi, `deploy-v2` exit0, reopen
  `LIVE_ADMIN_HEALTHY`, postcheck exit0, cleanup 5 direktori.
- Postcheck: `/cek-kemampuan` 200 halaman funnel aktif (bukan "belum dibuka"),
  `/paket-coba` 200, `/` 200 dengan tautan funnel, `/akun` 401, `/murid/` 303; probe
  sintetis `funnel_aktif=true`, `gerbang_terbuka=true`, schema pesanan valid, 0 order;
  galat Traceback/OperationalError/IntegrityError 0; config dan hash histori terjaga.
- Approval cutover `1330cd7a928c04b6aee1164294616f90` terkonsumsi; arsipkan setelah
  kedaluwarsa. Backup induk `/opt/osn/cadangan/deploy-funnel-aktif-20261119/`.
- **Keputusan Pemilik 19 November 2026:** mengaktifkan funnel **penuh termasuk
  pembayaran** sekarang, dengan kesadaran bahwa (a) deliverable Fase 4 — laporan
  lengkap, latihan 30 hari, konsultasi terjadwal, voucher — **belum tersedia di
  aplikasi** dan halaman pembeli masih berkata "Akses laporan lengkap menyusul"
  (dilayani manual/ menyusul); (b) belum ada worker rekonsiliasi order, jadi pembeli
  atau admin harus menekan **Periksa** agar receipt terbit; (c) sapuan retensi 30 hari
  `cek_gratis_sapu` belum dijadwalkan; (d) copy refund Keputusan 17 masih berstatus DRAF.
  Risiko operasional ini diterima Pemilik, bukan dinyatakan selesai.
- **Wajib dipantau:** order dan pembayaran masuk lewat panel admin `pesanan`; jangan
  mengandalkan callback sebagai bukti bayar. Refund tetap manual. Jangan menyalakan
  penegakan (`penegakan`) atau mengubah tahap tanpa keputusan terpisah.

## Deploy pesanan Paket Coba Fase 3 + pin recovery migrasi — 19 November 2026

Controlled `deploy-v2` memasang **a1443b364646292f4909aa37cee7ae4912810bb2** (digest
`sha256:484774a0…d213ca`), healthy, menggantikan `2f546ef`. Isi: **Fase 3 pesanan Paket
Coba** (ledger aditif `pesanan_*` di admin-control, rute pelanggan di balik gerbang tiga
syarat, callback Midtrans `ord_`, panel admin pesanan, copy refund Keputusan 17), token
skala font funnel/beranda guru (`ac6fe2d`), dan pin recovery baru. **`FUNNEL_AKTIF`
tetap mati**; tabel `pesanan_*` belum dimigrasikan (absent sah), jadi pembayaran tetap
tertutup dan tidak ada order yang bisa dibuat.

- Kontrak persistensi kandidat = recovery = live baru `dea0cff8…89f78` (live lama
  `dd3e0fce…d79f`): perubahan schema ledger Fase 3 menggeser fingerprint. Recovery pin
  baru **5b8e1d3** di branch `recovery-fase3` = `40ccd72` (kandidat Fase 3 + writer
  katalog/teori 1) + self-pin; digest `sha256:40e69e40…13a7e0`. Mode source `migrasi`,
  `pair_verified=true`, `siap_pasang=false`, `requires_controlled_migration=true`.
- Deployer source gate **`cdd132c9…796d2f`** dipasang atomik (sebelumnya
  `2479470f…68c810`); binary lama di `/opt/osn/osn-deploy.bak-20261119T0535`. Versi baru
  menulis ulang `recovery-pair.json` sebelum rollback. Policy rutin masih
  `enabled:false` dan masih memuat hash deployer lama; **jangan aktifkan rutin sebelum
  policy di-review**.
- Gate dispatch [44393850489](https://github.com/clarinovist/jagomat/actions/runs/44393850489)
  hijau: kandidat 4/4, recovery 4/4, build & push, pair 6/8/8/4/4/8/8/8/8/8/8/6/8,
  `provider_calls` 0; push `a1443b3` sukses.
- Kit `deploy-fase3-pesanan-20261119`; approval `2f546ef` yang kedaluwarsa & terkonsumsi
  diarsipkan ke `approval-consumed-2f546ef.json` sebelum prepare. `prepare`
  `PERSIAPAN_OK`, hold 06.33.21–06.35.05 WIB (±1 mnt 44 dtk, Caddy 503), backup empat DB
  + `sandi.json` + riset, rehearsal C–B–C, `deploy-v2` exit0, reopen
  `LIVE_ADMIN_HEALTHY`, postcheck exit0.
- Postcheck: revisi/digest exact, smoke publik `/`200 `/akun`401 `/murid/`303
  `/cek-kemampuan`200 dengan teks "Halaman ini belum dibuka.", probe sintetis writer2/
  konteks migrated/gerbang tiga syarat/funnel mati/pesanan schema absent/copy refund,
  galat Traceback/OperationalError/IntegrityError 0, config dan hash histori terjaga.
- Cleanup menghapus 4 direktori rehearsal/probe; backup 5,1 MB dipertahankan di
  `/opt/osn/cadangan/deploy-fase3-pesanan-20261119/`. Approval cutover
  `778d5e6b3a248a23f9ede122c7a1d284` terkonsumsi; arsipkan setelah kedaluwarsa.
- Belum: migrasi schema pesanan dan aktivasi `FUNNEL_AKTIF`/gerbang pembayaran. Keduanya
  langkah terkontrol terpisah setelah keputusan Pemilik (retensi bahan sementara, PIC
  konsultasi, copy DRAF); jangan menyalakan sakelar hanya karena kode sudah live.

## Deploy ringkasan pasangan diagnostik di halaman guru — 15 November 2026

Controlled `deploy-v2` memasang **2f546ef547b60763005b26462665c8f3e18e1f09** (digest
`sha256:2d15f1fa…1ce2`), healthy, menggantikan `7b57cc7`. Isi: **ringkasan Analisis
Pasangan Diagnostik read-only** di halaman tinjauan guru (`diagnostic_summary.py` →
`teacher_session_pages.halaman_sesi_stitch`) untuk sesi Tes Diagnostik Baku yang sudah
dikirim dan peran guru/admin, berlabel awam tanpa kode/malrule/skor; dokumen `spec.md`/
`context.md` diselaraskan, status proyek dan kit 15 Nov diberi penanda akhir. Tanpa
schema/migrasi/flag baru; `database.py` tidak berubah.

- Kontrak persistensi kandidat = recovery = live `dd3e0fce…d79f`; recovery tetap
  `6a5f0ec` tetapi image di-build ulang dengan digest `sha256:ad6d6ee4…f9f5` dan diuji
  pair pada run yang sama. Live lama `7b57cc7` juga `dd3e0fce…`, jadi tidak ada migrasi
  data. Recovery pin `scripts/release-metadata.json` tidak berubah.
- Gate dispatch [43665922391](https://github.com/clarinovist/jagomat/actions/runs/43665922391)
  hijau: kandidat 4/4, recovery 4/4, build & push, pair 8/8/6, `provider_calls` 0; push
  [43662375033](https://github.com/clarinovist/jagomat/actions/runs/43662375033) sukses.
- Kit `deploy-ringkasan-diagnostik-20261115`; approval `7b57cc7` yang kedaluwarsa &
  terkonsumsi diarsipkan ke `approval-consumed-7b57cc7.json` sebelum prepare.
  `prepare` `PERSIAPAN_OK`, hold 09.15.54–09.17.26 WIB (±1 mnt 32 dtk, Caddy 503),
  backup empat DB + `sandi.json` + riset, rehearsal C–B–C, `deploy-v2` exit0, reopen
  `LIVE_ADMIN_HEALTHY`, postcheck exit0.
- Postcheck: revisi/digest exact, smoke publik `/`200 `/akun`401 `/murid/`303
  `/laporan-ortu/<token>`404, probe sintetis diagnostik/snapshot v2/SVG/landing lulus,
  galat Traceback/OperationalError/IntegrityError 0, config dan hash histori terjaga.
  Cleanup menghapus 4 direktori rehearsal; backup dipertahankan.
- Backup induk `/opt/osn/cadangan/deploy-ringkasan-diagnostik-20261115/`, salinan lokal
  `mesin/cadangan/deploy-ringkasan-diagnostik-20261115/` (gitignored). Approval cutover
  ini masih di `/opt/osn/rollout-approval.json` (kedaluwarsa, terkonsumsi); arsipkan
  sebelum `prepare` berikutnya.

## Deploy tes diagnostik tajam, berhitung sekolah, dan laporan SVG — 15 November 2026

Controlled `deploy-v2` memasang **7b57cc7240bad604dc27f9fd90d7e34433e29ed3** (digest
`sha256:2bc501d4…37b0`), healthy, menggantikan `22b52fe`. Isi sejak 22b52fe: **Tes Diagnostik
Baku berpasangan** (P1–P6, isian, triase prasyarat + minimal dua probe per sub-konsep), topik
**`berhitung-sekolah` P3–P4** (perkalian, pembagian, pecahan sederhana, nilai tempat
ratusan/ribuan), pilihan cara `hitung_kertas` + `evaluasi_pasangan_diagnostik`, snapshot
**laporan orang tua v2** dengan **SVG sebaris Zero-JS**, klaim jenjang landing **kelas 1–6 SD**,
serta default materi laporan berbasis bukti. Tanpa schema/migrasi/flag baru; `visual.conf`
tidak ditulis.

- Kontrak persistensi kandidat = recovery = `dd3e0fce…d79f` (live lama `26aa83a7…36c3`):
  `database.py` menambah `buat_sesi_diagnostik`. Recovery baru di branch
  `recovery-store-telepon`: `6f02dbf` (461c2bc + `database.py`) + `6a5f0ec` (pin mandiri),
  digest `sha256:26fa6c29…3fda8`. Job `pasang` tetap literal false.
- Gate dispatch [43655231519](https://github.com/clarinovist/jagomat/actions/runs/43655231519)
  hijau: kandidat 4/4, recovery 4/4, build & push, pair 8/8/6, `provider_calls` 0; push
  [43655196083](https://github.com/clarinovist/jagomat/actions/runs/43655196083) sukses.
- Kit `deploy-diagnostik-tajam-20261115`; prepare (PROBE_SKEMA + probe diagnostik/laporan)
  lulus sebelum hold; hold 07.04.40–07.08.29 WIB (±3 mnt 49 dtk, Caddy 503), backup empat DB +
  `sandi.json` + riset, rehearsal C–B–C, `deploy-v2` exit0, reopen `LIVE_ADMIN_HEALTHY`,
  postcheck exit0. Reopen pertama berhenti di probe kit yang masih mengunci 11 berkas pancingan
  (kini 12); probe diperbaiki lalu reopen diulang tanpa tulis data dan akses pulih 07.08.
- Postcheck: revisi/digest exact, smoke publik `/`200 `/akun`401 `/murid/`303
  `/laporan-ortu/<token>`404, probe sintetis diagnostik/snapshot v2/SVG/landing lulus, galat
  Traceback/OperationalError/IntegrityError 0, config dan hash histori terjaga.
- Konten: pancingan `berhitung-sekolah` dan tiga draf playbook P3 (perkalian, pembagian,
  pecahan) menggantikan `soal_umur`/`deret_bertingkat`/`diagram_batang_garis` pada pemetaan
  terpandu P3 — pilihan pemilik 15 Nov 2026 (opsi A). Semua konten tetap **draf belum direview
  manusia**; ulasan guru masih terbuka dan lembar ulasan P3 diselaraskan.
- Backup induk `/opt/osn/cadangan/deploy-diagnostik-tajam-20261115/`, salinan lokal
  `mesin/cadangan/deploy-diagnostik-tajam-20261115/` (gitignored). Approval terkonsumsi masih di
  `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya. Lingkungan uji
  `uji.jagomat.id` belum disamakan.

## Deploy label rentang kelas di pemilih topik Latihan — 6 November 2026

Controlled `deploy-v2` memasang **4ce333a1add9d7d1b9282002d850b18975f61bb2**, healthy,
menggantikan `d1d2f76`. Isi: nama topik di pemilih Latihan diberi rentang kelas dari
komposisi (mis. Bilangan Dasar (Kelas 1–2), Aritmetika Dasar (Kelas 5–6)) dan Gabungan
menjelaskan bahwa Bilangan Dasar dipilih lewat "Pilih satu topik" (masukan guru 6 Nov).
Tanpa flag baru, schema, atau migrasi; `visual.conf` tidak ditulis (hash = prepare).

- Push CI [42173284703](https://github.com/clarinovist/jagomat/actions/runs/42173284703);
  gate dispatch [42174019941](https://github.com/clarinovist/jagomat/actions/runs/42174019941)
  hijau: kandidat 4/4, recovery 4/4, build, pair 8/8/6, provider0. Recovery tetap
  `c58390a` (digest build ulang `sha256:d1fc04a5…433a`); kandidat `sha256:95cc6971…3182`.
- Kit `deploy-label-kelas-20261106`: prepare (mensyaratkan `OSN_DASAR_LENGKAP=1` sudah ada),
  hold, backup empat DB + `sandi.json` + riset, rehearsal C–B–C, verify, fetch, deploy exit 0,
  reopen `LIVE_ADMIN_HEALTHY`, postcheck: smoke `/`200 `/akun`401 `/murid/`303
  `/laporan-ortu/<token>`404, galat0, config dan hash histori terjaga, probe label kelas dan
  lima jenis kelas 1–2 aktif. Cleanup menghapus 4 direktori sementara.
- Backup induk `/opt/osn/cadangan/deploy-label-kelas-20261106/`, salinan lokal
  `mesin/cadangan/deploy-label-kelas-20261106/` (gitignored). Approval terkonsumsi rilis ini
  diarsipkan 6 Nov 13.46 WIB ke `approval-consumed-4ce333a.json` di folder backup induk;
  `/opt/osn/rollout-approval.json` tidak ada.

## Deploy aktivasi lima jenis Bilangan Dasar kelas 1–2 — 6 November 2026

Controlled `deploy-v2` memasang **d1d2f76a57f28ea8bbc76007aa079c69cdf36236**, healthy,
menggantikan `58a52a4`, dan **mengaktifkan `OSN_DASAR_LENGKAP=1`** lewat
`/opt/osn/visual.conf` (CAS dalam hold). Lembar P1/P2 kini berisi campuran lima jenis,
dua soal per jenis. Kode aplikasi = `57817a5` (dua perbaikan teks jenis baru); tanpa
schema/migrasi; kontrak kandidat = recovery = live `7b3c7835…`; job `pasang` literal false.

- Kandidat `sha256:5223b324…568e`; recovery **c58390a** (57817a5 + writer katalog1/teori1,
  pembaca lima jenis) digest `sha256:f5af13f8…9587`.
- Gate [42156602321](https://github.com/clarinovist/jagomat/actions/runs/42156602321) hijau:
  kandidat 4/4, recovery 4/4, build, pair 8/8/6, provider0. Gate pin `58a52a4`
  [42154384619](https://github.com/clarinovist/jagomat/actions/runs/42154384619) merah karena
  source itu writer katalog bawaan 2; pin diganti `c58390a` yang writer1.
- Kit `deploy-dasar-aktif-20261106`; prepare memeriksa live `58a52a4`, flag belum ada, dan
  probe sakelar mati/hidup pada kedua image. `deploy` menulis flag setelah backup, rehearsal
  C–B–C, hash backup lokal, dan approval siap. Approval `58a52a4` sudah diarsipkan sebelumnya.
- Postcheck: revisi/digest exact, env `OSN_DASAR_LENGKAP=1`, lembar 10 soal berisi lima jenis
  dua soal per jenis, PG tepat tiga opsi, smoke `/`200 `/akun`401 `/murid/`303,
  `/laporan-ortu/<token>`404, galat0, config dan hash histori terjaga.
- Backup induk `/opt/osn/cadangan/deploy-dasar-aktif-20261106/`, salinan lokal
  `mesin/cadangan/deploy-dasar-aktif-20261106/` (gitignored). Approval terkonsumsi rilis ini
  diarsipkan 6 Nov 11.06 WIB (`archive_approval.py`, dry-run lalu apply) ke
  `approval-consumed-d1d2f76.json` di folder backup induk; `/opt/osn/rollout-approval.json` tidak ada.
- **Dasar aktivasi:** self-review pemilik atas 2.275 butir (bukan ulasan guru independen).
  K=0 dipertahankan; bank dan versi katalog tidak diubah. Lembar ulasan guru
  `/terkunci/dasarlengkap` sudah tersedia tetapi tidak diisi; hasilnya bukan syarat aktivasi
  ini. Untuk soal membandingkan, kelas 1–2 dianjurkan memakai PG daripada mengetik `<`/`>`.

## Deploy empat jenis soal kelas 1–2 (sakelar mati) — 6 November 2026

Controlled `deploy-v2` memasang **58a52a4adff3697c1156c34c99c5bc914b45c68d**, healthy,
menggantikan `b412b42`. Delta: `kurang_dasar`, `bilangan_hilang`, `nilai_tempat`,
`bandingkan_bilangan` (PG simbol) di balik **`OSN_DASAR_LENGKAP` bawaan 0**; tanpa
schema/migrasi; lembar produksi tetap 10 soal `tambah_dasar` (dibuktikan probe live).
Kontrak kandidat = recovery = `7b3c7835…`; mode `migrasi`, `pair_verified=true`,
`siap_pasang=false`; job `pasang` literal false.

- Kandidat `sha256:bba684c1…7564a`; recovery `68a262c` digest `sha256:63cad3c3…186fd`.
- Push [42140283488](https://github.com/clarinovist/jagomat/actions/runs/42140283488) dan
  dispatch gate [42142023160](https://github.com/clarinovist/jagomat/actions/runs/42142023160)
  sukses (delapan shard, pair 8/8/6, provider0).
- Kit `deploy-dasar-lengkap-20261106` (salinan kit lembaga; `deploy.py` identik byte,
  probe `PROBE_DASAR_LENGKAP` ditambah). Approval `b412b42` diarsipkan
  (`approval-consumed-b412b42.json`), prepare, hold, backup empat DB + `sandi.json` + riset,
  rehearsal C–B–C, hash backup lokal cocok, deploy exit0, reopen, postcheck.
- Postcheck: revisi/digest exact, `OSN_DASAR_LENGKAP` tidak ada di env, writer
  10× `tambah_dasar`, empat template ada di registry, galat0, smoke publik
  `/`200 `/akun`401 `/murid/`303, `/laporan-ortu/<token>`404, config/hash histori terjaga.
- Backup induk `/opt/osn/cadangan/deploy-dasar-lengkap-20261106/`, salinan lokal
  `mesin/cadangan/deploy-dasar-lengkap-20261106/` (gitignored). Approval terkonsumsi rilis
  ini masih di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.
- **Batas:** recovery 68a262c belum mengenal empat jenis baru; karena sakelar mati,
  tidak ada sesi jenis baru di produksi. Aktivasi menunggu pasangan recovery baru +
  ulasan guru. K=0 (5+5, jumlah 10) tetap terbuka sebagai keputusan desain pengecoh/bank.

## Deploy pancingan per template, pemakaian guru, pemilik les — 6 November 2026

Controlled `deploy-v2` memasang **b412b427099cfc25f13753447bd9407e5fd456ca**, healthy
(started `2026-11-05T23:47Z`), menggantikan `3e89bb1`. Delta: pancingan "Belum yakin" per
template (98, draf), `/admin/pemakaian`, lembaga les (`/lembaga`, `/admin/lembaga`).
**Skema aditif:** tabel `lembaga`, `anggota_lembaga`, `pindah_siswa` (0 baris setelah deploy);
tanpa ALTER/rebuild tabel lama, flag tidak berubah. Smoke publik `jagomat.id`: `/` 200,
`/akun` 401, `/lembaga` anonim 401, `/murid/` 303, `/admin/pemakaian` anonim 404.

- Kandidat `sha256:0757224c…`; recovery **68a262c** (`68a262c0a7391c8e95f409cf704703de4b90cea9`,
  branch `recovery-lembaga` = `cb3c5f5` + schema/store lembaga, writer1) digest `sha256:e8f937c5…`.
  Kontrak kandidat = recovery `7b3c7835…` (live lama `d79a79ca…`); mode `migrasi`,
  `pair_verified=true`, `siap_pasang=false`. Branch `recovery-lembaga` wajib dipertahankan di origin
  (pin dan checkout CI). Gate [42128230342](https://github.com/clarinovist/jagomat/actions/runs/42128230342)
  hijau (kandidat 4/4, recovery 4/4, build). Gate `8de87d7` sebelumnya merah di `test_type_scale`
  (ukuran huruf literal), diperbaiki `b412b42`.
- Kit `deploy-lembaga-20261106` (salinan kit sesihp, `deploy.py` identik byte; probe pancingan/tabel
  lembaga ditambah, asersi tiga tabel baru kosong setelah deploy). Approval `3e89bb1` diarsipkan
  (`approval-consumed-3e89bb1.json`); prepare, hold-backup, rehearsal C–B–C, verify-backup, fetch,
  deploy, reopen, pasang-pascacek, postcheck exit0; hold ±1 menit (06.46–06.47 WIB). Postcheck:
  error 0, writer 2, config dipulihkan, hash histori terjaga. Approval rilis ini kini di server dan
  harus diarsipkan sebelum rilis berikutnya. Uji (`uji.jagomat.id`) juga di `b412b42`.

## Deploy sesi HP anak (QR) dan soal tidak dikerjakan — 6 November 2026

Controlled `deploy-v2` memasang **3e89bb1133a65d299c25e83224c0df2a7a4ac21f** (started
`2026-11-05T22:13Z`), menggantikan `7a363cf`: tombol "Mulai di HP anak" + kode QR server-side,
tautan 12 jam, centang "Anak tidak mengerjakan soal ini" (soal kosong dilewati). Tanpa schema.
Kandidat `sha256:c51cec5f…`; recovery `cb3c5f5`; kontrak `d79a79ca…` identik. Gate
[42043815443](https://github.com/clarinovist/jagomat/actions/runs/42043815443) hijau. Kit
`deploy-sesihp-20261106`, approval `7a363cf` diarsipkan sebelum prepare.

## Deploy alur guru (tandai benar, pancingan, bahasa tinjauan) — 5 November 2026

Controlled `deploy-v2` memasang **7a363cfbedd5d4bf54cdbc354090676829edc58e**, healthy
(started `2026-11-05T12:21Z`), menggantikan `efb9a03`. Delta: centang "jawaban anak benar"
di halaman isi dari lembar (jawaban = kunci, diagnosis manual berpenanda `answer_marks`),
pertanyaan pancingan saat "Belum yakin", bahasa halaman tinjauan untuk guru, tautan tab
Perkembangan setelah konfirmasi. Tanpa schema, migrasi, atau flag baru. Smoke publik
`jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`.

- Kandidat `sha256:d032ecd2…`; recovery `cb3c5f53…` digest `sha256:7f96abcc…` (rebuild).
  Kontrak `d79a79ca…` identik pada kandidat, recovery, dan live; mode `migrasi`,
  `compatible=true`, `pair_verified=true`, `siap_pasang=false`. Dispatch gate
  [42024124044](https://github.com/clarinovist/jagomat/actions/runs/42024124044) hijau
  (kandidat 4/4, recovery 4/4, build).
- Gate pertama [42021447158](https://github.com/clarinovist/jagomat/actions/runs/42021447158)
  pada `635ed82` merah di `test_kontrak_candidate_identik_dengan_recovery_pinned`: perubahan
  `review_store.py` (berkas kontrak, nama `*store*`) menggeser sidik kontrak. Diperbaiki
  `7a363cf` dengan memindah logika ke `answer_marks.py`; pin recovery tidak diubah.
- Kit `deploy-gurualur-20261105` (salinan kit laporan, `deploy.py` identik byte; langkah arsip
  approval dibuang karena approval efb9a03 sudah diarsipkan; asersi tabel laporan kosong
  dibuang karena laporan live sejak efb9a03; probe alur guru ditambahkan). Pemilik menjalankan
  `jalankan-rilis.py`: prepare, hold, backup empat DB + `sandi.json` + riset, rehearsal C–B–C,
  hash backup lokal cocok, `deploy` exit0, `reopen` `LIVE_ADMIN_HEALTHY`, **postcheck lulus
  penuh** (Traceback0, config pulih, hash histori tetap). Cleanup menghapus 4 direktori turunan.
- Backup induk `/opt/osn/cadangan/deploy-gurualur-20261105/`, salinan lokal
  `mesin/cadangan/deploy-gurualur-20261105/` (gitignored). Uji (`uji.jagomat.id`) disamakan
  ke digest yang sama pada 5 Nov (flag materi dasar + cetak ringkas tetap); `verifikasi_uji.py` lulus.

## Deploy laporan guru → orang tua (G3) — 5 November 2026

Controlled `deploy-v2` memasang **efb9a03f6bf1dbd38f87ba86890767317c07913b**, healthy
(started `2026-11-04T21:51Z`). Delta sejak `5245656`: rute baca-saja
`/laporan-ortu/<token>`, rute guru, dan dua tabel aditif `laporan_ortu`/`tautan_laporan`.
Tanpa flag baru. Smoke publik `jagomat.id`: `/` 200, `/akun` 401, `/murid/` 303,
`/laporan-ortu/<token tak sah>` 404 (sebelum rilis 401).

- Kandidat `sha256:a4911193…`; recovery `cb3c5f53…` digest `sha256:e5a39f25…`.
- Percobaan pertama berhenti di `rehearse`: kedua image belum di-pull dan sandbox memakai
  `--pull never`. `abort` memulihkan akses tanpa migrasi atau tulis data. Pesan "SSH gagal"
  di `drive.py` generik; sebab asli ada di `last-error.log`. `drive.py pull` kini wajib
  sebelum `jalankan-rilis.py`.
- Percobaan kedua: `prepare`, hold, backup empat DB + `sandi.json` + riset, rehearsal C–B–C,
  hash backup lokal cocok, `deploy` exit0, `reopen` `LIVE_ADMIN_HEALTHY`. **`postcheck` tidak
  lulus penuh:** semua asersi lolos (smoke, 404 identik, hash config) kecuali hitungan
  `Traceback`=1, yaitu `BrokenPipeError` di `web.py` `_lolos_sandi` (klien memutus koneksi
  saat respons 401). Dinilai jinak, bukan dari kode baru; gate belum hijau secara formal.
  Cleanup menghapus 4 direktori turunan.
- Backup induk `/opt/osn/cadangan/deploy-laporan2-20261104/`, salinan lokal
  `mesin/cadangan/deploy-laporan2-20261104/` (gitignored). Direktori lama
  `deploy-laporan-20261104/` hanya berisi hold percobaan pertama yang sudah di-`abort`.

## Deploy tata letak cetak PG ringkas — 4 November 2026

Controlled `deploy-v2` memasang **5245656b1b216c6683f085798068eee4ccc74df9**, healthy;
**`OSN_CETAK_RINGKAS=1` diaktifkan** lewat `/opt/osn/visual.conf` (CAS dalam hold, pola
sama dengan `OSN_MATERI_DASAR`). `OSN_MATERI_DASAR=1` tetap. Delta sejak `7dee2ed`: lembar
cetak PG memakai opsi dua kolom dan jarak kertas (8 soal: 4 → 3 halaman; ruang Caraku
tidak dikecilkan). Dengan flag mati keluaran identik byte-per-byte dengan `7dee2ed`
(dibuktikan 6 lembar), sehingga pasangan rilis tetap lulus. Tanpa perubahan schema.

- Kandidat `sha256:795c4d77…`; recovery `39fcfa7c…` digest `sha256:4b2c7542…`. Kontrak
  `c2aa0f02…` identik; `pair_verified=true`, `siap_pasang=false`; job `pasang` literal false.
- Push [41827118997](https://github.com/clarinovist/jagomat/actions/runs/41827118997) dan
  dispatch gate [41827138927](https://github.com/clarinovist/jagomat/actions/runs/41827138927)
  sukses (delapan shard, pair 8/8/6, provider0).
- Approval `7dee2ed` diarsipkan, `prepare`, hold, backup empat DB + `sandi.json` + riset,
  rehearsal C–B–C, hash backup lokal cocok, `deploy-v2` exit0, reopen, postcheck
  (flag `1`, probe sintetis, galat0, smoke `/`200 `/akun`401 `/murid/`303, histori terjaga).
  Cleanup 4 direktori turunan. Uji disamakan (digest sama, kedua flag aktif); sesi PG
  sintetis di uji memakai gaya ringkas.
- Backup induk `/opt/osn/cadangan/deploy-cetak-20261104/`, salinan lokal
  `mesin/cadangan/deploy-cetak-20261104/` (gitignored). Approval terkonsumsi masih di
  `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.

## Deploy pembahasan Bilangan Dasar dan aktivasi `OSN_MATERI_DASAR` — 4 November 2026

Controlled `deploy-v2` memasang **7dee2ed27e9bd763058d9cf44dd32116eeb3e5db**;
container started `2026-11-04T12:04:05Z`, healthy. Delta sejak `ac87170`: pembahasan
Bilangan Dasar P2 ditulis ulang (soal/kunci/malrule/PG identik pada 190 pasangan) dan
**`OSN_MATERI_DASAR=1` diaktifkan** lewat satu baris di `/opt/osn/visual.conf`
(CAS dalam hold, seperti aktivasi bank kalimat 21 Okt; deployer tetap hash `2479470f…`).
**Aktivasi dilakukan atas keputusan pemilik, bukan persetujuan ulasan:** ulasan Materi
Dasar 4 Nov berbunyi "ubah dulu" dan pembahasan baru belum diulas ulang. Tanpa perubahan
schema atau persistensi; pembahasan dibangun ulang saat dibaca, jadi rollback aman.

- Kandidat `sha256:3795c1b0…`; recovery `39fcfa7c…` digest `sha256:760a8604…`. Kontrak
  `c2aa0f02…` identik pada kandidat, recovery, dan live; `pair_verified=true`,
  `siap_pasang=false`; job `pasang` tetap literal false.
- Push [41820601449](https://github.com/clarinovist/jagomat/actions/runs/41820601449) dan
  dispatch gate [41822920066](https://github.com/clarinovist/jagomat/actions/runs/41822920066)
  sukses (delapan shard, pair 8/8/6, provider0). Lebih dulu dicoba di uji
  (`uji.jagomat.id`, flag aktif, digest sama).
- Approval terkonsumsi `ac87170` diarsipkan (dry-run lalu apply), `prepare` lulus, hold,
  backup empat DB + `sandi.json` + riset terpisah, rehearsal C–B–C, hash backup lokal
  cocok, `deploy-v2` exit0, reopen. Probe flag pada kandidat dan recovery lulus.
- Postcheck: digest/revision exact, flag `1` di container, probe sintetis, log galat0,
  smoke publik `/`200 `/akun`401 `/murid/`303, histori terjaga. Cleanup 4 direktori turunan.
- Backup induk `/opt/osn/cadangan/deploy-materidasar-20261104/`, salinan lokal
  `mesin/cadangan/deploy-materidasar-20261104/` (gitignored). Approval terkonsumsi rilis ini
  masih di `/opt/osn/rollout-approval.json`; arsipkan sebelum `prepare` berikutnya.
  Rollback flag: hapus baris dari `visual.conf` lewat rilis terkontrol berikutnya.

## Deploy pecahan bertumpuk dan pengerasan keamanan — 3 November 2026

Controlled `deploy-v2` memasang **ac87170b0ea0bdada34f9d90fd83275caf37d256**;
container started `2026-11-03T08:45:57Z` (15.45 WIB), healthy. Delta sejak `3d5c215`
mencakup tampilan pecahan bertumpuk di layar (`a903f32` + perbaikan `ac87170`) dan
lima commit pengerasan keamanan yang sudah ada di `main` tetapi belum live
(`b9345b2`, `834f929`, `7d18e34`, `c663b08`, `521f73b`), plus test isolasi pembatas
laju. Tanpa perubahan schema/persistensi atau aktivasi fitur.

- Kandidat `sha256:afecd753…`; recovery `39fcfa7c…` digest `sha256:f311e45a…`
  (rebuild). Kontrak `c2aa0f02…` identik pada kandidat, recovery, dan live; mode
  `migrasi`, `compatible=true`, `pair_verified=true`, `siap_pasang=false`. Job
  `pasang` tetap literal false.
- Gate [41595651322](https://github.com/clarinovist/jagomat/actions/runs/41595651322)
  (dispatch; push [41595637709](https://github.com/clarinovist/jagomat/actions/runs/41595637709))
  sukses: delapan shard, build/probe dua image, pair 8/8/6, provider0.
- Gate pertama `a903f32` merah pada test pasangan: CSS pecahan ikut mengubah hash
  bank cetak kandidat sehingga berbeda dari recovery. Perbaikan `ac87170`
  memisahkan CSS/pecahan layar (`GAYA_STITCH`/`GAYA_GURU`) dari gaya `cetak`;
  lembar cetak tetap menampilkan `5/6` mendatar.
- Approval terkonsumsi `3d5c215` diarsipkan lebih dulu (dry-run lalu apply, receipt
  exact) ke `deploy-pecahan-20261103/approval-consumed-3d5c215.json` sebelum `prepare`.
- Hold `08.42.38–08.46.22Z` (±3 menit 44 detik, Caddy 503): backup empat DB +
  `sandi.json` + riset terpisah, rehearsal C–B–C, hash backup lokal cocok,
  `deploy-v2` exit0, reopen.
- Postcheck: digest/revision exact, probe `pecahan_layar`, banner offline, beranda
  guru, persiapan sesi, level P1–P6, smoke publik `/`200 `/akun`401 `/murid/`303,
  log galat0, histori terjaga. Cleanup 4 direktori turunan; backup preserved.
- Approval terkonsumsi rilis ini masih di `/opt/osn/rollout-approval.json`; arsipkan
  sebelum `prepare` berikutnya. Backup induk remote
  `/opt/osn/cadangan/deploy-pecahan-20261103/`; salinan lokal
  `mesin/cadangan/deploy-pecahan-20261103/` (gitignored). `uji.jagomat.id` belum
  disamakan.

## Deploy banner offline dan petunjuk beranda — 2 November 2026

Controlled `deploy-v2` memasang **3d5c215f49da3e28300c2e91f08ef1984087076e**;
container started `2026-11-02T13:11:04Z`, healthy. Delta sejak `38a5e5b` hanya UI/teks: banner
sinyal offline berhash CSP (`offline_browser.py`, hanya event `offline`/`online`),
petunjuk tiga langkah dan panduan guru baru di beranda `/guru`, serta pesan nama
pengguna tanpa spasi di `/daftar`; plus test isolasi chat privat. Tanpa perubahan
schema/persistensi atau aktivasi fitur.

- Kandidat `sha256:8d891d8e…`; recovery `39fcfa7c…` digest `sha256:5df374e4…`
  (rebuild); kontrak `c2aa0f02…` identik pada kandidat, recovery, dan live; mode
  `migrasi`, `compatible=true`, `pair_verified=true`, `siap_pasang=false`. Job
  `pasang` tetap literal false.
- Push pertama `9a12ac6` merah pada lima test lama yang belum mengikuti perilaku baru;
  diselaraskan di `3d5c215` (test saja). Push
  [41447817215](https://github.com/clarinovist/jagomat/actions/runs/41447817215) dan
  dispatch gate [41448073407](https://github.com/clarinovist/jagomat/actions/runs/41448073407)
  sukses: delapan shard kandidat/recovery, build/probe dua image, pair 8/8/6, provider0.
- Approval terkonsumsi rilis `38a5e5b` diarsipkan lebih dulu (dry-run lalu apply, receipt
  exact). `prepare` (preflight read-only) lulus sebelum hold; hold, backup empat DB +
  `sandi.json` + riset terpisah, rehearsal C–B–C, hash backup lokal cocok, `deploy-v2`
  exit0, reopen. Urutan: reopen → postcheck → cleanup.
- Postcheck: digest/revision exact, probe sintetis (banner offline, beranda guru,
  writer2, level P1–P6, pil Cetak, tautan persiapan), log galat0, smoke publik
  `/`200 `/akun`401 `/murid/`303. Konfigurasi dipulihkan, histori terjaga.
- Approval terkonsumsi rilis ini masih di `/opt/osn/rollout-approval.json`; arsipkan
  sebelum `prepare` berikutnya. Bukti privat `docs/plan/deploy-banner-20261102/`; backup
  induk remote `/opt/osn/cadangan/deploy-banner-20261102/`. `uji.jagomat.id` belum disamakan.

## Deploy label dan tautan persiapan — 2 November 2026

Controlled `deploy-v2` memasang **38a5e5b339a7b16a429d2bbbf48c474020b98ec5**;
container started `2026-11-02T05:29:28Z` (12.29 WIB), healthy/restart0. Delta sejak
`53d1e63` hanya UI guru: label tautan lembar persiapan menjadi "Cetak catatan persiapan
guru" (satu konstanta) dan tautan itu juga tampil pada kartu Pendampingan (pilot) aktif,
hanya peran guru. Tanpa perubahan schema/persistensi atau aktivasi fitur.

- Kandidat `sha256:1814686d…`; recovery `39fcfa7c…` digest `sha256:9bf9d05d…`
  (rebuild; bukti pair run lama tidak dipinjam); kontrak `c2aa0f02…` identik pada
  kandidat, recovery, dan live; mode `migrasi`, `compatible=true`, `pair_verified=true`,
  `siap_pasang=false`. Job `pasang` tetap literal false.
- Push [41392986086](https://github.com/clarinovist/jagomat/actions/runs/41392986086) dan
  dispatch gate [41392992387](https://github.com/clarinovist/jagomat/actions/runs/41392992387)
  sukses: delapan shard kandidat/recovery, build/probe dua image, pair 8/8/6, provider0.
- Approval terkonsumsi rilis `53d1e63` diarsipkan lebih dulu (dry-run lalu apply, receipt
  exact) ke `/opt/osn/cadangan/deploy-persiapan-20261102/approval-consumed-navcetak.json`.
  Preflight `PROBE_SKEMA` pada salinan metadata live lulus untuk kedua image.
- Hold 05.28–05.30 UTC (±1,75 menit, Caddy 503): backup empat DB + `sandi.json` + riset
  terpisah, rehearsal C–B–C, hash backup lokal cocok, `deploy-v2` exit0, reopen
  hash-identik. Histori dan jumlah tabel terjaga.
- Urutan operator nyata: **reopen → postcheck → cleanup**. Postcheck: digest/revision exact,
  probe sintetis (writer2, level P1–P6, pil Cetak, label/tautan persiapan pada image live),
  log galat0, smoke publik `/`200 `/akun`401 `/murid/`303.
- Approval terkonsumsi rilis ini masih di `/opt/osn/rollout-approval.json`; arsipkan
  (`archive_approval.py`) sebelum `prepare` berikutnya. Bukti privat
  `docs/plan/deploy-persiapan-20261102/`; backup induk remote
  `/opt/osn/cadangan/deploy-persiapan-20261102/`. `uji.jagomat.id` belum disamakan.

## Deploy navigasi Cetak sesi — 2 November 2026

Controlled `deploy-v2` memasang **53d1e633a564b20e1866780340bc35edf6be0959**;
container started `2026-11-02T04:58:27Z` (11.58 WIB), healthy/restart0. Delta sejak
`a9977f8` hanya UI: pil **Cetak** kembali di navigasi sesi (Koreksi · Cetak · Lampiran)
supaya lembar soal/kunci terjangkau dari UI. Tanpa perubahan schema/persistensi,
tanpa aktivasi fitur.

- Kandidat `sha256:8871ec62…`; recovery `39fcfa7c…` digest `sha256:8adc7cd2…`
  (rebuild; bukti pair run lama tidak dipinjam); kontrak `c2aa0f02…` identik pada
  kandidat, recovery, dan live; mode `migrasi`, `compatible=true`,
  `pair_verified=true`, `siap_pasang=false`. Job `pasang` tetap literal false.
- Push [41389568740](https://github.com/clarinovist/jagomat/actions/runs/41389568740)
  dan dispatch gate [41390157441](https://github.com/clarinovist/jagomat/actions/runs/41390157441)
  sukses: delapan shard kandidat/recovery, build/probe dua image, pair 8/8/6, provider0.
- Preflight `PROBE_SKEMA` pada salinan metadata live lulus untuk kedua image sebelum
  hold. Hold 04.56–04.59 UTC (±2,5 menit, Caddy 503): backup empat DB + `sandi.json`
  + riset terpisah, rehearsal C–B–C, hash backup lokal cocok, `deploy-v2` exit0, reopen
  hash-identik. Histori dan jumlah tabel terjaga.
- Postcheck: digest/revision exact, probe sintetis (writer2, level P1–P6, pil Cetak
  pada image live), log galat0, smoke publik `/`200 `/akun`401 `/murid/`303.
- Catatan operator: `postcheck.py` membaca `completed.json` yang ditulis `reopen`, jadi
  urutan nyata **reopen → postcheck → cleanup** (plan lama menulis postcheck dulu).
  Approval terkonsumsi masih di `/opt/osn/rollout-approval.json`; arsipkan
  (`archive_approval.py`) sebelum `prepare` berikutnya. Bukti privat
  `docs/plan/deploy-navcetak-20261102/`; backup induk remote
  `/opt/osn/cadangan/deploy-navcetak-20261102/`. Lingkungan uji `uji.jagomat.id`
  belum disamakan ke `53d1e63`.

## Deploy migrasi P1/P2 — 2 November 2026

Controlled `deploy-v2` memasang **a9977f8c01f240ba65ab801c124eb828e975d59c**;
container started `2026-11-01T22:26:53Z` (2 Nov 05.26 WIB), healthy/restart0.
Rilis membawa `context_migration.rebuild_konteks_butir` (CHECK `profil_parameter`
P1–P6), level P1/P2, materi dasar tetap nonaktif, dan lembar persiapan sesi cetak
per anak.

- Kandidat `sha256:756e23d6…`; recovery `39fcfa7c…` digest `sha256:460dd2d9…`;
  kontrak persistensi `c2aa0f02…` identik pada kedua image; mode `migrasi`,
  `compatible=true`, `pair_verified=true`, `siap_pasang=false`.
- Dispatch [41355603056](https://github.com/clarinovist/jagomat/actions/runs/41355603056)
  sukses: empat shard kandidat dan empat shard recovery hijau, build/probe dua
  image, `verify_submission_pair` lulus; anotasi hanya notice runner. Job `pasang`
  tetap literal false.
- Preflight `PROBE_SKEMA` pada salinan konsisten metadata live (backup API;
  `latihan.db` WAL) lulus untuk kedua image sebelum hold; probe katalog writer 2
  kandidat / 1 recovery.
- Hold 22.25–22.27 UTC (±2 menit): Caddy 503 dan dua cron ditahan, container
  dihentikan, nol writer, backup empat DB + `sandi.json` + riset terpisah,
  rehearsal C–B–C+validator (preservasi baris, integrity/FK, DDL `konteks_butir`
  P1–P6, `tabel_baru=[]`). Backup induk remote
  `/opt/osn/cadangan/deploy-p1p2-20261102/`, salinan lokal hash cocok.
- Approval sekali pakai TTL 600 dtk; `deploy-v2` exit0; reopen memulihkan
  Caddy/cron hash-identik. Histori dan jumlah tabel terjaga; tidak ada aktivasi
  `OSN_MATERI_DASAR`, `OSN_PENILAIAN_REVISI`, atau `OSN_KATALOG_LANJUTAN`.
- Postcheck: digest/revision exact, probe sintetis lulus (writer2, level P1–P6,
  `konteks_butir` termigrasi, modul persiapan + rute), log galat0, smoke publik
  `/`200 `/akun`401 `/murid/`303 menuju `/masuk`.
- Bukti privat `docs/plan/deploy-p1p2-20261102/`; approval terkonsumsi masih di
  `/opt/osn/rollout-approval.json` (arsipkan sebelum `prepare` berikutnya).
  Safari/perangkat fisik/screen reader belum diuji.

## Penyiapan recovery P1/P2 — 1 November 2026

Rangkaian 30 Okt (level P1/P2, rebuild CHECK `konteks_butir` lewat `context_migration`,
topik `bilangan-dasar`, Variasi Dasar) menggeser fingerprint persistensi kandidat dari
`7a924b19…` (recovery `edd323c` dan live `f65bc78`) ke
`c2aa0f021eb147e191bd0fb9bddb0cd7ef01dcbb809ff4716a3c6ce3d40d68fe`, sehingga gate kontrak merah
sejak `b3ec8f2` (dispatch 41247367893). Bukan regresi desain: test identik gagal di `b3ec8f2`.

- `9b0c3df` (mode persiapan, tanpa kode) lulus dispatch 41250372576, tetapi **bukan recovery
  sah**: writer2 diwarisi HEAD, sedangkan `release_question_pair` mewajibkan recovery writer
  katalog1/komposisi1. Tidak dipatok.
- Baseline **39fcfa7c5558444f014fd88a6d562847b4d132cc**: writer katalog1/komposisi1, test
  recovery writer1, mode persiapan; 9.240 test terdampak lulus lokal; koleksi 15.083 nodeid dari
  arsip. Kontrak sama dengan kandidat. Baseline bukan target deploy.
- Kandidat berikutnya mematok baseline ini (env + dua checkout, metadata), writer kembali 2,
  mode **migrasi** karena membawa rebuild `konteks_butir` terhadap DB produksi.
- Deploy tidak termasuk: perlu izin terpisah, preflight `PROBE_SKEMA` mode=ro pada DB live,
  backup bundle empat DB+auth, writehold, rehearsal C–B–C, approval sekali pakai, `deploy-v2`.
  Job pasang tetap literal false.

## Deploy komponen keluarga — 26 Oktober 2026

Controlled `deploy-v2` memasang **f65bc7881d5a7f4ccdf69b2b5afef115e281cf97**; container
started `2026-10-26T04:50:30Z`, healthy/restart0. Cakupan sejak `54f1903`: tombol keluarga
radius 10px dan tab Akun/Alat sesi berpola Tab (`f65bc78`), dokumen rilis (`2825ab9`).
Lembar latihan tidak berubah (hash sintetis identik).

- Kandidat `sha256:b6ace2f29e225981f6ce2fba0f9ad02d61d6b2df3e9228ad4dccd8fafda669fd`.
- Recovery edd323c, digest `sha256:0548b93d7b4d44fa84814abc9e041c5b44277d2f73b9df69ae61ad9dd38c0cd0`
  (build ulang gate ini); kontrak `7a924b19…` sama, hash katalog `6522bc48` identik.
- Dispatch [40269634837](https://github.com/clarinovist/jagomat/actions/runs/40269634837)
  sukses: 14.667 test kandidat exact, empat shard recovery, build/probe/pair; anotasi hanya
  notice runner. Push [40268757871](https://github.com/clarinovist/jagomat/actions/runs/40268757871)
  sukses. Auto-pasang tetap skipped/literal false.
- Approval 54f1903 diarsipkan setelah kedaluwarsa + receipt consumed exact. `prepare` lulus
  sebelum hold. Hold 04.47–04.51 UTC: backup empat DB+auth dan riset, transfer lokal hash
  cocok, rehearsal C–B–C, `deploy-v2` exit0, reopen. Histori/config identik; tanpa migrasi,
  rotasi secret, atau aktivasi fitur. Postcheck `keluarga_komponen`, galat0; smoke publik
  `/`200 `/akun`401 `/murid/`303 menuju `/masuk`.

Bukti privat `docs/plan/deploy-drift-keluarga-20261026/`; backup induk remote dan lokal
dipertahankan. Approval rilis ini terkonsumsi dan masih di `/opt/osn/rollout-approval.json`
(arsipkan sebelum `prepare` berikutnya). Safari/perangkat fisik/screen reader belum diuji.

## Deploy komponen admin — 26 Oktober 2026

Controlled `deploy-v2` memasang **54f1903a6676e368ea759b762a70528bda5b668b**; container
started `2026-10-26T02:52:52Z`, healthy/restart0. Cakupan sejak `5ae9b00`: fondasi desain
admin bersama (`acce9ea`), acuan komponen admin (`54f1903`), keterbacaan lintas halaman
(`bdd9ffc`), scope CSS/navigasi admin (`10a48a7`), CI (`c7492d0`, `e3da17a`) dan dokumen.
[Temuan dan verifikasi UI](admin-ui-audit.md#penuntasan-audit-lanjutan--26-oktober-2026).

- Kandidat `sha256:4b6e3416b6cae352f0012ab7a2d636977fd8c70dc295b5ae25d2c00d1d257641`.
- Recovery edd323c, digest `sha256:bea67475eb238af106cffda9b8bedbdb4a784057281304a886a2afc3198f7047`;
  kontrak `7a924b19…` sama dengan kandidat, hash katalog `6522bc48` identik dengan yang disetujui.
- Dispatch [40246782318](https://github.com/clarinovist/jagomat/actions/runs/40246782318)
  sukses: 14.663 test kandidat exact, empat shard recovery, build/probe/pair; anotasi hanya
  notice runner. Push [40245707374](https://github.com/clarinovist/jagomat/actions/runs/40245707374)
  sukses. Auto-pasang tetap skipped/literal false.
- Approval 25 Okt diarsipkan hanya setelah kedaluwarsa dan receipt consumed exact; approval
  baru exclusive. `prepare` (PROBE_SKEMA dan probe katalog kedua image, read-only) lulus
  sebelum hold. Hold 02.49–02.53 UTC: backup empat DB+auth dan riset terpisah, transfer
  lokal hash cocok, rehearsal C–B–C+validator, `deploy-v2` exit0, reopen.
- Histori hash dan jumlah tabel terjaga; Caddy/cron/config/env/secret identik. Tidak ada
  migrasi, rotasi secret, atau aktivasi fitur. Postcheck probe UI sintetis dalam memori,
  marker galat0. Smoke publik `/`200 `/akun`401 `/murid/`303 menuju `/masuk`.

Bukti privat `docs/plan/deploy-admin-komponen-20261026/`; backup induk remote dan lokal
dipertahankan, empat turunan rehearsal dibersihkan. Tidak memakai akun/data keluarga untuk
uji visual live; Safari/perangkat fisik/screen reader belum diuji.

## Deploy sistem desain — 25 Oktober 2026

Controlled `deploy-v2` memasang **5ae9b006c1f2f73cc28095f040d1c4396023ab04**;
container terverifikasi healthy/restart0. Cakupan: token/peran visual, kontras,
skala tipe, tinggi kontrol, katalog desain luring dan dokumentasi keputusan.

- Kandidat `sha256:1cc053e5074b074b362612237474f3b96a3a0ee632240da84471185c47af94e1`.
- Recovery edd323c, digest `sha256:44ac7e6ff8060aa7e8eb938eb22f239ba1b6de3b8035ffc7e33a4a6498ed0b3a`.
- Dispatch [40150679801](https://github.com/clarinovist/jagomat/actions/runs/40150679801)
  sukses: 14.495 test kandidat exact, empat shard recovery, build/probe/pair.
  Anotasi CI hanya notice perubahan runner; tidak ada warning/failure. Auto-pasang tetap off.
- Preflight sebelum hold; backup empat DB+auth dan riset terpisah; rehearsal C–B–C,
  hash transfer privat, approval baru exclusive, swap/reopen dan postcheck lulus.
  Approval lama diarsipkan hanya setelah receipt exact membuktikan sudah dikonsumsi.
- Histori dan jumlah tabel terjaga; Caddy/cron/config kembali identik. Tidak ada
  migrasi, rotasi secret, atau aktivasi fitur. Smoke publik `/`200 `/akun`401 `/murid/`303.

Bukti privat `docs/plan/deploy-desain-claude-20261025/`; backup induk dipertahankan,
empat turunan rehearsal dibersihkan. Safari/perangkat fisik/screen reader belum diuji.

## Deploy audit UI admin — 25 Oktober 2026

Controlled `deploy-v2` memasang **7695cf9a5450029a71d8e88d9a351439155233cf**;
container started `2026-10-24T23:30:29Z` (25Oktober06.30WIB), healthy/restart0.
Isi: penyelarasan komponen admin, target sentuh/fokus, state nonaktif/read-only,
kontras batas kontrol, menu seluler, konfirmasi profil kosong dan tema cetak.
[Cakupan audit51state dan batas perangkat](admin-ui-audit.md).

- Kandidat digest `sha256:ee9858fe5644d02b2d3f74db08f8403d62b7efaecb1f3543f41dabde4f18ae52`.
- Recovery `edd323c4822347f6d584bb0f311e76cac4962e40`, digest
  `sha256:9c6d71aa67efcda4b52608898cc49efbfcc19a8f7554b35c08d0c58668fc2ffb`.
- Dispatch [40142093633](https://github.com/clarinovist/jagomat/actions/runs/40142093633)
  sukses:14.341 tes kandidat exact-once, empat shard recovery, build/probe/pair.
  Auto-pasang skipped/literal false. Push40142083070 dibatalkan oleh push dokumentasi
  sesi backup; bukan test gagal, dan tidak membatalkan gate dispatch exact.
- Kontrak/deployer dan hash katalog6522bc48 tetap identik; revisi penilaian/katalog
  lanjutan nonaktif,15 playbook tetap draf. Tidak ada migrasi, config atau aktivasi fitur.

Lokal638 tes lulus47,24s, compile8, palang957; review diff mandiri tanpa subagent.
510 render sintetis pada320/375/768/1024/1440px dua tema tanpa overflow dokumen;
keyboard, pointer, POST privat, fallback no-JS, tema/cetak dan text stress200% diperiksa.

Produksi awal ab3234d healthy → pull exact → PROBE_SKEMA live read-only sebelum hold →
backup coherent4DB+auth dan riset terpisah → rehearsal C2–B2–C2/validator → transfer/hash
privat → approval sekali pakai → swap exit0 → reopen. Hash10 tabel histori dan seluruh
jumlah tabel terjaga; Caddy/dua cron/config kembali identik. Probe UI murni dalam memori
container lulus; marker Traceback/OperationalError/IntegrityError0. Smoke publik
jagomat.id `/`200, `/akun`401, `/murid/`303 menuju `/masuk`.

Empat turunan rehearsal dibersihkan, probe0. Backup induk/receipt privat ID
`deploy-admin-audit-20261025` dipertahankan; bukti ignored pada
`docs/plan/deploy-admin-audit-20261025/`. Tidak memakai akun/data keluarga untuk
pengujian visual live; Safari/perangkat fisik/screen reader belum diuji.

## Deploy state UI lanjutan — 25 Oktober 2026

Controlled `deploy-v2` memasang **ab3234d02db81aadc44b1092dad3ed375c63a789**;
container started `2026-10-24T22:37:24Z` (25Oktober05.37WIB), healthy, restart0.
Isi: perbaikan detail Pengelola, filter pencarian privat, recovery refleksi/upload,
feedback foto terlihat, peringatan retry AI, region tabel tambahan dan kontras.
[Cakupan/batas](ui-consistency-audit.md#putaran-tambahan--25-oktober-2026).
Tidak ada schema, konfigurasi, aktivasi fitur/penilaian atau perubahan reducer.

- Kandidat digest `sha256:69d900d0a0347a7effa8e7027308b227ba7c0cbec0d39180e68066bf9bdbfa19`.
- Recovery `edd323c4822347f6d584bb0f311e76cac4962e40`, digest
  `sha256:467df9c22728f673de444ad7d091693af837b846f57aeff040bc3039c61d6eef`.
- Dispatch [40138480199](https://github.com/clarinovist/jagomat/actions/runs/40138480199)
  sukses:14.285 tes kandidat exact-once, empat shard recovery, build/probe/pair.
  Auto-pasang tetap skipped/literal false.
- Push40138479698 menemukan flake existing `test_lampiran_asing_404_identik_tanpa_efek_samping`:
  hanya header Date berbeda satu detik, body/status/header lain sama. Test yang sama
  lulus pada full dispatch exact. Commit test-only86409de mengunci perbedaan waktu
  secara deterministik dan tetap membandingkan body/status/semua header selain Date;
  tidak mengubah aplikasi yang sudah dirilis.
- Kontrak dan deployer hash tetap sama dengan rilis sebelumnya, katalog aktif hash6522bc48
  identik dengan persetujuan; revisi penilaian/katalog lanjutan tetap nonaktif.

Lokal297 tes terkait lulus (7,05s), compile14, palang950,9 regression merah pada snapshot
HEAD lama lalu hijau. Tambahan50 tes foto/state UI lulus setelah stabilisasi tes Date.
Scout+reviewer read-only: OK with notes. Snapshot21state×4viewport320–1280px tanpa
page overflow; HTTP browser membuktikan detail Pengelola tanpa aksi mutasi admin,
filter tetap POST/nama tidak di URL, feedback foto langsung terlihat dan retry
memerlukan konfirmasi native tanpa menyimpan jawaban. Tidak ada provider/data anak
nyata untuk pengujian.

Current223eb35 healthy → pull exact → schema preflight live read-only sebelum hold →
backup coherent4DB+auth,riset terpisah → rehearsal C2–B2–C2/validator/hash lokal →
approval sekali pakai → swap exit0 → reopen. Hash10 tabel histori dan konfigurasi
terjaga; Caddy/dua cron dipulihkan identik. Probe murni dalam memori membuktikan patch
UI pada container; marker Traceback/OperationalError/IntegrityError0. Smoke publik
jagomat.id `/`200, `/akun`401, `/murid/`303 ke `/masuk`.

Empat turunan rehearsal dibersihkan; backup/receipt privat ID `deploy-ui-states-20261025`
dipertahankan, bukti ignored `docs/plan/deploy-ui-states-20261025/`. WIP backup operasional
sesi lain tidak masuk commit/image UI ini. Safari/perangkat fisik tetap belum diuji.

## Deploy audit konsistensi UI lintas halaman — 24 Oktober 2026

Controlled `deploy-v2` memasang **223eb358aeeff7989c2d7b1a6d9d2e373060b5dc**;
container started `2026-10-24T14:51:16Z` (21.51 WIB), healthy, restart0. Patch
aplikasi86e4bae mencakup16 kelompok perbaikan presentasi, diikuti dua commit
penyesuaian tes markup lama tanpa perubahan aplikasi. [Audit/cakupan UI](ui-consistency-audit.md).
Tidak ada schema, konfigurasi, aktivasi paket/penilaian, atau perubahan data belajar.

- Kandidat digest `sha256:349962c591227ffcfe102daa01c8adecc7bf15c8f5e2db8207b28fdf4064e68d`.
- Recovery `edd323c4822347f6d584bb0f311e76cac4962e40`, digest
  `sha256:5921919695ee2a64e3c4a61dfef188c1cf8bac5061162c14ce4a9acef9967751`.
- Dispatch [40103390129](https://github.com/clarinovist/jagomat/actions/runs/40103390129)
  sukses:14.267 tes kandidat exact-once, empat shard recovery, build/probe/pair.
  Push40103349416 sukses. Auto-pasang tetap skipped/literal false.
- Run awal40102690595 gagal pada dua assertion markup lama (summary beratribut dan
  shell laporan); diperbaiki tanpa meniadakan pemeriksaan nama/akses/lebar. Run antara
  b579788 dibatalkan karena sudah digantikan223eb35; bukan bukti rilis.
- Kontrak kedua image tetap `7a924b190298c326efcedc6f8a1eb0c7bd57579c346b691440984dee069bdae8`;
  hash deployer host tetap `2479470f927627ab00d7af26876d6525bef897e52cff77c413ac5656b168c810`.
  Hash katalog6522bc48 identik dengan persetujuan sebelumnya; revisi penilaian dan
  katalog lanjutan tetap nonaktif,15 playbook tetap draf.

Lokal:362 tes terkait lulus (7,38s), tambahan65 tes navigasi/laporan/regresi lulus
setelah koreksi assertion CI, compile24 berkas, palang949 berkas.14 regression
merah pada salinan HEAD sebelum fix, hijau setelah fix. Dua scout read-only dan
reviewer menutup temuan CSS rincian, import font, dan cascade print; verdict OK.
Browser sintetis320–1280px, interaksi keyboard/pointer, fallback tanpa JS, tema admin,
CSSOM print/font dan pembesaran relatif200% diperiksa; batas perangkat di dokumen audit.

Produksi awal c335ce5 healthy. Pull kedua digest → preflight schema live read-only
sebelum hold → backup coherent empat DB+auth dan riset terpisah → rehearsal C2–B2–C2
serta validator → transfer backup/hash lokal → approval sekali pakai → swap exit0 →
reopen. Hash10 tabel histori terjaga; Caddy, dua cron dan konfigurasi dipulihkan identik.
Smoke loopback/publik jagomat.id `/`200, `/akun`401, `/murid/`303 ke `/masuk`.
Marker Traceback/OperationalError/IntegrityError nol. Probe UI murni dalam memori pada
container membuktikan patch tersedia; tidak menggunakan akun/hasil anak untuk smoke.

Empat turunan rehearsal dibersihkan, probe container0. Backup induk/receipt privat
ID `deploy-ui-consistency-20261024` dipertahankan. Bukti rilis ignored di
`docs/plan/deploy-ui-consistency-20261024/`; bukti UI sintetis dipertahankan terpisah.

**`OSN_MATERI_DASAR` tetap nonaktif (bawaan `0`).** Aktivasi perlu review guru,
pasangan recovery yang mengenali topik dasar, dan izin rilis; sakelar tidak menutup pembacaan sesi dasar yang sudah ada.

## Deploy fondasi katalog lanjutan nonaktif — 24 Oktober 2026

Controlled `deploy-v2` memasang **c335ce5c4ffc2297321badf0218ec5e3a8a2cd70**;
container started `2026-10-24T14:17:11Z` (21.17 WIB), healthy. Isi: audit lanjutan,
reader/draf revisi2 untuk kuantitas/rata-rata/arsiran, tes dan exporter review.
**`OSN_KATALOG_LANJUTAN` dan `OSN_PENILAIAN_REVISI` tetap nonaktif.** Tidak ada
pengesahan manusia baru, aktivasi penilaian, migrasi/backfill atau perubahan config.
Temuan pada konten live yang memerlukan review tetap terbuka; lihat
[hasil audit dan batas](catalog-followup.md).

- Kandidat digest `sha256:05d67c6de9d35ec940190a06d8b60174ca15bc303c59d9dd2aa7d4b030b77340`.
- Recovery `edd323c4822347f6d584bb0f311e76cac4962e40`, digest
  `sha256:ea15b60b72110c81e70b2848172dee01b9d8fb5c63d81dc4adecd8037dec7fa9`.
- Dispatch [40100808120](https://github.com/clarinovist/jagomat/actions/runs/40100808120)
  sukses:14.237 tes kandidat exact-once, empat shard recovery, build/probe/pair.
  Push40100808060 juga sukses. Auto-pasang tetap skipped/literal false.
- Kontrak kedua image `7a924b190298c326efcedc6f8a1eb0c7bd57579c346b691440984dee069bdae8`;
  hash deployer host `2479470f927627ab00d7af26876d6525bef897e52cff77c413ac5656b168c810`.
  Katalog aktif hash6522bc48 tetap identik dengan persetujuan sebelumnya; bukan
  persetujuan draf2 hash589780b3.

Lokal final:1.403 tes terkait lolos (32,53s), compile12 berkas, palang947 berkas,
mutation terisolasi. 5.100 keluaran bawaan identik dengan HEAD awal; 5.100 keluaran
opt-in deterministik antarproses. Reviewer read-only: OK with notes **fondasi
nonaktif saja**; guard enum cabang diperbaiki dan dimutasi sebelum commit.

Produksi awal fb7f64b healthy. Pull dua digest → preflight exact-image schema
read-only dan writer0 sebelum maintenance → backup coherent empat DB+auth,
riset terpisah → rehearsal C2–B2–C2 dan validator → hash backup lokal/remote →
approval sekali pakai → deploy exit0 → reopen. Hash10 tabel histori tetap, config,
Caddy dan dua cron kembali identik. Smoke publik jagomat.id `/`200, `/akun`401,
`/murid/`303 ke `/masuk`; marker galat0. Probe in-memory pada container membuktikan
kedua revisi penilaian nonaktif; tidak menggunakan akun/hasil anak untuk test.

Empat turunan rehearsal dibersihkan; backup/receipt privat dipertahankan dengan
ID `deploy-catalog-followup-20261024`. Bukti lokal di folder ignored
`docs/plan/deploy-catalog-followup-20261024/`; paket34 contoh review exact di
`docs/plan/catalog-followup-review-exact-c335ce5/`. WIP UI sesi lain tidak masuk
commit/image ini. Recovery belum mendukung marker2: aktivasi berikutnya tetap
wajib review manusia, reader recovery dan pair konten baru.

## Deploy filter instan Ruang guru — 22 Oktober 2026

Controlled `deploy-v2` berhasil memasang **fb7f64bbb83a199190e88dda640793ea72f7bb93**
pada 22.18 WIB (container started `2026-10-22T15:18:01Z`). Perubahan: filter instan chip
langkah di `/guru` (JS berhash CSP `guru_browser.py`, disetujui pemilik 22 Oktober; hanya
menyembunyikan/menampilkan kartu yang sudah dirender server, tanpa network/storage/eval,
fallback tautan GET utuh). CSP beranda guru kini memuat tiga hash skrip dan tetap tanpa
`connect-src`. Tidak ada perubahan schema, data, atau config.

- Candidate digest `sha256:d6440a99420b02d36098ff766fa2067a0538f74bd4ac7daeb37fbe209b403f6f`.
- Recovery **edd323c4822347f6d584bb0f311e76cac4962e40**, digest
  `sha256:a7aea9b2c8acd4c613879b64052819d7193add32c387404d7775ec4ce61b206b`.
- Dispatch gate [39800524048](https://github.com/clarinovist/jagomat/actions/runs/39800524048):
  seluruh job sukses (empat shard kandidat, empat shard recovery, build, Status CI), manifest
  pair terverifikasi, 14.189 tes kandidat exact-once tanpa kegagalan, katalog identik dengan
  yang disetujui. Snapshot API sempat telat memperbarui status job recovery; hasil akhir
  dibaca ulang eksplisit sebelum cutover.
- Kontrak kedua image tetap `7a924b190298c326efcedc6f8a1eb0c7bd57579c346b691440984dee069bdae8`;
  deployer host tetap `2479470f927627ab00d7af26876d6525bef897e52cff77c413ac5656b168c810`.

Produksi awal `2a86eba` healthy. Prosedur sama dengan rilis sebelumnya: kedua digest ditarik,
preflight read-only, backup coherent empat DB+auth dan riset terpisah (hash remote/lokal
cocok), rehearsal C2–B2–C2, approval exact-pair sekali pakai, cutover exit 0, histori 10 tabel
terjaga, Caddy/dua cron/config dipulihkan hash-identik. Smoke eksternal `https://jagomat.id`:
`/`200, `/akun`401, `/guru` anonim 401, `/murid/`303. Marker galat nol. Perilaku filter
diverifikasi di Chrome headless dengan data sintetis lokal (klik chip, hitungan, `aria-current`,
form pencarian, klik modifier); **belum** diuji pada halaman live berdata keluarga. Bila skrip
diblokir, chip tetap tautan biasa. Esc menutup menu akun belum disetujui/dikerjakan.

Backup induk/receipt tetap privat dengan ID `deploy-guru-fb7f64b-20261022`; bukti ignored di
`docs/plan/deploy-guru-fb7f64b/`. Mode migrasi/job pasang otomatis tetap false.

## Deploy Ruang guru selaras mockup — 22 Oktober 2026

Controlled `deploy-v2` berhasil memasang **2a86ebad563359b40d6c6e83b1b6b0b414c4cc9c**
pada 21.48 WIB (container started `2026-10-22T14:48:05Z`). Perubahan hanya tampilan `/guru`:
kartu anak dengan satu tombol aksi, chip kelompok berhitungan (tautan GET tanpa JS), pencarian
bersyarat, penjelasan daftar sebagai teks terlihat, dan modul render `guru_beranda_pages.py`.

- Candidate digest `sha256:f67ebac4a2b55b0812c5511a15d54fc99f4d6def438e0bcf60e728425e54ed73`.
- Recovery **edd323c4822347f6d584bb0f311e76cac4962e40**, digest
  `sha256:b8efde239265105a7fdb48ea519041b42d10b10e02163963d7e5bcae236b4479`.
- Dispatch gate [39795907908](https://github.com/clarinovist/jagomat/actions/runs/39795907908):
  manifest pair terverifikasi, empat shard kandidat exit 0, 14.179 tes terpilih tepat sekali
  tanpa kegagalan, katalog identik dengan yang disetujui. CI push 39794999922 sukses.
  **Catatan:** API GitHub sempat menampilkan beberapa job (kandidat 1/4, agregat, build) tanpa
  hasil padahal run berstatus sukses dan artifact manifest/shard sudah terbit; keputusan memakai
  artifact exact di atas, bukan status job itu.
- Kontrak kedua image tetap `7a924b190298c326efcedc6f8a1eb0c7bd57579c346b691440984dee069bdae8`;
  deployer host tetap `2479470f927627ab00d7af26876d6525bef897e52cff77c413ac5656b168c810`.

Produksi awal `250b875` healthy. Kedua digest ditarik; revision, kontrak, config dan
`PROBE_SKEMA` live read-only lulus sebelum maintenance. Backup coherent empat DB+auth dan riset
terpisah diverifikasi hash remote/lokal. Rehearsal preservasi C2–B2–C2, validator bundle,
integrity/FK lulus. Tidak ada migrasi, koreksi data, atau perubahan izin/retensi/config.
Cutover exit 0, kandidat healthy, restart 0; jumlah baris dan hash 10 tabel histori terjaga,
Caddy/dua cron/config dipulihkan hash-identik. Smoke eksternal `https://jagomat.id`: `/`200,
`/akun`401, `/guru` anonim 401, `/murid/`303 ke `/masuk`; domain lama mengalihkan 308. Marker
Traceback/OperationalError/IntegrityError nol. Probe sintetis dalam container memastikan modul
dan CSS Ruang guru terbaru. Tidak ada walkthrough akun keluarga atau klaim penerimaan visual live.

Lokal: 278 tes yang menyentuh markup guru lama, 134 tes ulang akhir, 9 tes mutasi pencarian/akses,
dan helper/probe sintetis lulus. Empat turunan rehearsal dibersihkan; backup induk/receipt tetap
privat dengan ID `deploy-guru-2a86eba-20261022`. Bukti ignored di `docs/plan/deploy-guru-2a86eba/`.
Mode migrasi/job pasang otomatis tetap false.

## Deploy selaras mockup akun — 22 Oktober 2026

Controlled `deploy-v2` berhasil memasang **250b875e018e8f6f9ed0596dbca9553a3bafe9db**
pada 15.10 WIB (container started `2026-10-22T08:10:34Z`). Perubahan hanya tampilan:
label/placeholder form sandi, status Kesepakatan satu baris, catatan Langganan berikon,
kolom 46rem untuk Persetujuan (tinjau) dan Data Pendamping, serta CSS HP.

- Candidate digest `sha256:78c300dc25fd688ca34ee2a75f297cd97d03bf144b42e2adcbd50834e3048bda`.
- Recovery **edd323c4822347f6d584bb0f311e76cac4962e40**, digest
  `sha256:b6960349378ef8e6aeab50be03ebf9c82e8d58dc8306a2345261da241515b47f`.
- [CI lengkap 39738942147](https://github.com/clarinovist/jagomat/actions/runs/39738942147)
  sukses: 14.156 tes kandidat exact-once, seluruh shard recovery, palang/kompilasi,
  build/probe/pair exact. CI push 39737174869 hanya jalur ringan, bukan gate rilis.
- Kontrak kedua image tetap `7a924b190298c326efcedc6f8a1eb0c7bd57579c346b691440984dee069bdae8`;
  deployer host tetap `2479470f927627ab00d7af26876d6525bef897e52cff77c413ac5656b168c810`.

Produksi awal `f610d09` healthy. Kedua digest ditarik; revision, kontrak, config dan
`PROBE_SKEMA` live read-only lulus sebelum maintenance. Backup coherent empat DB+auth
dan riset terpisah diverifikasi hash remote/lokal. Rehearsal preservasi C2–B2–C2,
validator bundle, integrity/FK lulus. Tidak ada migrasi, koreksi data, atau perubahan
izin/retensi/config. Cutover exit 0, kandidat healthy; histori 10 tabel terjaga,
Caddy/dua cron/config dipulihkan hash-identik. Smoke eksternal `https://jagomat.id`:
`/`200, `/akun`401, `/murid/`303 ke `/masuk`; loopback sama; marker galat nol. Probe
sintetis dalam container memastikan modul akun terbaru. Tidak ada walkthrough akun
keluarga atau klaim penerimaan visual live.

Lokal: 594 tes deployer/release, 161 tes akun/sensor/pendamping, helper dan probe
sintetis lulus. Empat turunan rehearsal dibersihkan; backup induk/receipt tetap privat
dengan ID `deploy-akun-250b875-20261022`. Bukti ignored di `docs/plan/deploy-akun-250b875/`.
Mode migrasi/job pasang otomatis tetap false.

## Deploy redesain akun — 22 Oktober 2026

Controlled `deploy-v2` berhasil memasang **f610d09b35dade259339b9b349a6c6e2ddca9d1a**
pada 13.08 WIB (container started `2026-10-22T06:08:48Z`), mencakup seluruh
commit aplikasi `origin/main` saat fetch akhir operasi:

- Candidate digest `sha256:f2b8644ca847f125c0f36f2adcc41d5cab83bb769f794af037b5cd199699e37e`.
- Recovery **edd323c4822347f6d584bb0f311e76cac4962e40**, digest
  `sha256:72b531841665a76467eb936e7360f9effafa3661d4d88cabb8eca5d1763ecf43`.
- [CI lengkap 39730859671](https://github.com/clarinovist/jagomat/actions/runs/39730859671)
  sukses: 14.148 tes kandidat exact-once, seluruh shard recovery, palang/kompilasi,
  build/probe/pair exact. CI push 39729799769 sukses, bukan pengganti gate rilis.
- Kontrak kedua image tetap `7a924b190298c326efcedc6f8a1eb0c7bd57579c346b691440984dee069bdae8`;
  deployer host tetap `2479470f927627ab00d7af26876d6525bef897e52cff77c413ac5656b168c810`.

Produksi awal `ccb8906` healthy. Kedua digest ditarik; revision, kontrak, config
dan `PROBE_SKEMA` live read-only lulus sebelum maintenance. Backup coherent empat
DB+auth serta riset terpisah diverifikasi hash remote/lokal. Rehearsal preservasi
startup C2–B2–C2 pada turunan, validator bundle, integrity/FK lulus. Tidak ada
migrasi, koreksi data historis, perubahan izin/retensi, atau request provider uji.

Cutover exit0; kandidat healthy. Sebelum membuka akses, jumlah baris dan hash
10 tabel histori terjaga. Caddy/dua cron/config dipulihkan hash-identik. Smoke
eksternal `https://jagomat.id`: `/`200, `/akun`401, `/murid/`303 ke `/masuk`; loopback
sama. Marker Traceback/OperationalError/IntegrityError nol. Probe sintetis dalam
container memastikan modul redesain akun, langganan, persetujuan dan Data Pendamping.
Bank kalimat tetap aktif; revisi penilaian baru tetap nonaktif. Tidak melakukan
walkthrough memakai akun/data keluarga atau mengklaim penerimaan visual live.

Lokal: 345 tes helper/deployer, 33 tes redesain akun, kompilasi helper dan probe
sintetis lulus. Empat direktori turunan rehearsal/validation dibersihkan; backup
induk/receipt tetap privat dengan ID `deploy-akun-f610d09-20261022`. Bukti ignored
di `docs/plan/deploy-akun-f610d09/`. Mode migrasi/job pasang otomatis tetap false.
Commit catatan sesudah operasi tidak mengubah revision image.

## Deploy seluruh commit terbaru — 22 Oktober 2026

Controlled `deploy-v2` berhasil memasang **ccb8906e7475b804a1eac1c267ce4352e8bebf94**
pada 09.44 WIB (container started `2026-10-22T02:44:24Z`):

- Candidate digest `sha256:7519b1372474a509930dd1cabe3d0143e95c81c019ee094156fc61bc1126e1e7`.
- Recovery **edd323c4822347f6d584bb0f311e76cac4962e40**, digest
  `sha256:45c9afae3fd9391bfdae3e48e0e30d89659f57e8fcc1a2bc31fb99457606a54c`.
- [CI lengkap 39711789044](https://github.com/clarinovist/jagomat/actions/runs/39711789044)
  sukses: 14.115 tes kandidat exact-once, seluruh shard recovery, palang/kompilasi,
  build/probe/pair exact. CI push 39710075550 sukses, bukan pengganti gate rilis.
- Kontrak kedua image `7a924b190298c326efcedc6f8a1eb0c7bd57579c346b691440984dee069bdae8`;
  deployer host tetap `2479470f927627ab00d7af26876d6525bef897e52cff77c413ac5656b168c810`.

Produksi awal `1472f8c` tertinggal 34 commit. Kedua image ditarik, revision/kontrak/config
dan `PROBE_SKEMA` live read-only lulus **sebelum maintenance**. Bundle coherent
empat DB+auth dan riset terpisah diverifikasi hash remote/lokal. Rehearsal startup
idempoten/preservasi C2–B2–C2, validator bundle, integrity/FK lulus. Tidak ada migrasi
atau koreksi data historis. Approval exact-pair diterbitkan setelah seluruh syarat.

Cutover exit 0, candidate healthy. Sebelum akses dibuka: jumlah baris dan hash 10
tabel histori terjaga; Caddy/dua cron/config dipulihkan hash-identik. Smoke eksternal
`https://jagomat.id`: `/`200, `/akun`401, `/murid/`303 ke `/masuk`; loopback sama.
Marker Traceback/OperationalError/IntegrityError nol pada pemeriksaan pascarilis.
Probe sintetis memastikan katalog writer2/pilot, 15 draf playbook dan modul UI terbaru;
`OSN_BANK_KALIMAT=1` tetap, **revisi penilaian baru nonaktif**. Hash contoh katalog
aktif identik dengan persetujuan sebelumnya, bukan pengesahan pilot/draf baru.

Fetch akhir saat operasi: `origin/main=ccb8906`, tidak ada commit aplikasi tertinggal.
Commit dokumentasi sesudahnya tidak mengubah revision image dan tidak memerlukan
restart/build aplikasi. Mode tetap migrasi; job pasang otomatis tetap false. Tidak ada
walkthrough akun keluarga, request provider uji, atau klaim efektivitas pedagogis.

Empat turunan rehearsal/validation dibersihkan; backup induk/receipt dipertahankan
privat dengan ID `deploy-terbaru-ccb8906-20261022`. Bukti lokal di
`docs/plan/deploy-terbaru-ccb8906/` (ignored); isi data/backup tidak masuk dokumentasi.

## Aktivasi katalog A–C — 21 Oktober 2026

Controlled deploy-v2 berhasil memasang **1472f8c2255f4f9d2c5b552fc71f61a30d194808**,
digest `sha256:c5e70b0fd4c7546c95d0f40f0c277b7c1e115a1460ae0951335952326a488f05`;
recovery **edd323c4822347f6d584bb0f311e76cac4962e40**, digest
`sha256:dea0dcb8a106e57fd6c0aa7104f6b3fc7daa2d8fac68517125b4c5616ee9abdd`.
CI lengkap39610870417 dan push39610870119 sukses. Full kandidat/recovery empat
shard, build/probe dan C→B→C katalog2/pilot lulus. Persetujuan manusia eksplisit
terikat hash konten6522bc48bc9cce2c8edcf354fa1a50adf7b317ea8c6a9a2c83c1097d039e32bc.

Aktivasi awal49a372c ditahan CI karena validator pilot kisi belum memahami marker
katalog2. Reader diperbaiki, regression/mutation ditambahkan, baselineedd323c
(writer katalog1/komposisi1) dibekukan dan diuji CI39609036312 sebelum dipatok.
Koleksi13.896 tes recovery identik arsip exact dan manifest CI. Kandidat final
writer katalog2; tidak memasang env bersama yang mengaktifkan writer recovery.

Preflight dua digest dan metadata skema live read-only lulus sebelum maintenance.
Bundle `deploy-katalog-1472f8c-20261021` empat DB+auth dan riset terpisah diverifikasi
hash remote/lokal. Rehearsal startup/preservasi C–B–C serta validator bundle lulus.
Tanpa migrasi atau koreksi historis: hash sepuluh tabel soal, malrule, jawaban,
diagnosis, snapshot/konfirmasi/konteks tetap sebelum membuka akses.

Cutover exit0, kandidat healthy. Caddy/dua cron/config dipulihkan hash-identik;
probe sintetis dalam memori membuktikan writer2, umur Ari/Bima dan selector pilot.
Smoke publik dari luar VPS `/`200, `/akun`401, `/murid/`303 ke `/masuk`; loopback
sama. Request domain publik dari VPS sempat403 (bukan hasil smoke eksternal);
marker Traceback/OperationalError/IntegrityError nol. Tidak memakai akun/data anak
untuk walkthrough. Empat turunan rehearsal dibersihkan, backup induk/receipt tetap.
Deployer2479470f… tidak diubah; job pasang otomatis tetap false.

## Penyiapan recovery katalog A–C — 21 Oktober 2026

Batch A–C `251d50e` lulus CI39567283483 tetapi writer katalog masih1;
itu bukan bukti aktivasi perbaikan. Baseline berikutnya mempertahankan reader
katalog2 dan marker konteks umur Ari/Bima, dengan writer katalog1 serta komposisi
teori-bilangan1. Mode **persiapan** untuk pembekuan reader, bukan pelemahan gate
rilis: manifest persiapan tidak mengklaim pair teruji atau siap pasang.
Baseline baru **542dcd94132c4b91bca78004643c8eb2c82686d7** lulus full CI39596225447
beserta build/probe digest `sha256:a0be7b3f52679ce8f2ab72997755d1530be37c011a18a2be079457a0952bfac9`.
Fingerprint persistensi tetap7a924b190298c326efcedc6f8a1eb0c7bd57579c346b691440984dee069bdae8;
manifest persiapan tidak mengklaim pair teruji. Kandidat sekarang mematok baseline
ini dan kembali mode migrasi/komposisi2. Probe wajib exercise writer katalog2
meski default aplikasi1, untuk membuktikan C→B→C exact sebelum aktivasi.
Koleksi recovery exact **13.859 nodeid** identik dengan empat manifest CI baseline
(lintas Python3.9/3.12, hash himpunan83c2010d…). Gate kandidat b92ec91 sempat menolak
anchor yang belum terdaftar; jumlah diukur dari arsip immutable sebelum dicatat,
bukan menurunkan guard. Job pasang tetap false, tidak ada deploy.
Contoh tinjauan26 template kini menjadi artefak `catalog-review` terikat SHA/hash;
review manusia belum dinyatakan selesai. Detail [koreksi katalog](catalog-corrections.md).

## Deploy foto opsional dan konfirmasi ringkas — 21 Oktober 2026

Controlled `deploy-v2` berhasil memasang kandidat
`de7c971d9f5c1280f96fc3ad90bcd34be9be644c`, digest
`sha256:91d828ea9e8c6db798a3489032afade7ee0bcfa9c1e5e19a2e2f8f58456789d1`;
recovery `c228749faef8acf29b7d6895173ead6aa5bc9e66`, digest
`sha256:b31048a3149fcc3ef899734b195a01d42ab0b2c9eb9ee90bca65fce4c0d7cde7`.
CI lengkap `39551837740` lulus 13.628 tes kandidat exact-once, seluruh shard
recovery, kompilasi, build/probe/pair; CI push `39551836769` sukses.

P3 menyembunyikan upload PG tanpa lampiran; P2 memakai lipatan native dengan
preview bacaan awal dan Terapkan eksplisit; P1 Tahap 1 memberi tautan foto pada
kategori tinjauan yang sesuai dan tujuan upload tersedia, bukan sesi dibatalkan.
Upload lewat tautan anak tetap tertutup; handler, kuota dan skema tidak berubah.
Lokal 172 tes terkait termasuk mutation lulus; browser sintetis 390/1024px
membuktikan field terlipat tetap masuk FormData, keyboard bekerja dan tidak ada
overflow. Ini bukan bukti empiris pengurangan beban orang tua.

Produksi awal `1406079` healthy; kedua image exact ditarik dan probe metadata live
read-only lulus sebelum hold. Bundle `deploy-foto-de7c971-20261021` empat DB+auth
serta riset terpisah terverifikasi hash remote/lokal. Rehearsal preservasi startup
C2–B2–C2, validator bundle, integrity/FK lulus; tanpa migrasi atau request provider.

Cutover exit0, kandidat healthy; schema dan jumlah baris terjaga sebelum membuka
akses. Caddy/cron/config dipulihkan hash-identik, bank kalimat tetap aktif. Marker
source foto ditemukan pada container live; smoke `/`200, `/akun`401,
`/murid/`303 ke `/masuk` lulus. Marker Traceback/OperationalError/IntegrityError nol.
Backup induk dan receipt dipertahankan, turunan rehearsal/helper remote dibersihkan.
Deployer tetap `2479470f…`; job pasang otomatis tetap nonaktif. Tidak melakukan
walkthrough memakai akun/data keluarga atau memperluas kapabilitas tautan anak.

## Rilis bantuan non-AI dan kendali data Pendamping — 21 Oktober 2026

Controlled `deploy-v2` berhasil memasang kandidat
`1406079e9b805450c42604d7ac2864804a9de034`, digest
`sha256:57b84789b98a102adb2d6b29124e20d5b64d7067ee5bc65be54eb336b689bb7a`;
recovery `c228749faef8acf29b7d6895173ead6aa5bc9e66`, digest
`sha256:a139936994ad67dff880d3feb77516dd5c27f9bab4c93c36d5910b9f1c884a02`.
CI lengkap `39545456250` lulus 13.593 tes kandidat exact-once, seluruh shard
recovery, build/probe/pair. Kontrak kedua image
`7a924b190298c326efcedc6f8a1eb0c7bd57579c346b691440984dee069bdae8`.

Pemeriksaan live sebelum rilis menunjukkan `34f596e` sehat: bantuan non-AI sudah
tercakup pada deployment Fase 4 tersebut; rilis ini menambahkan kendali data
Pendamping tanpa menurunkan versi atau memasukkan WIP foto dari sesi lain.

Kedua image ditarik dan probe schema metadata read-only lulus sebelum maintenance.
Bundle `deploy-pendamping-1406079-20261021` empat DB + auth, serta backup riset
terpisah, diverifikasi hash remote/lokal. Rehearsal preservasi C2–B2–C2 dan
validator bundle lulus. Tidak ada migrasi, perubahan retensi, pencabutan izin,
penghapusan data pengguna, atau request provider dalam operasi rilis.

Cutover exit 0; kandidat healthy, jumlah baris/schema terjaga sebelum membuka
akses. Caddy/cron/config dipulihkan hash-identik; `OSN_BANK_KALIMAT=1` tetap aktif.
Marker source kedua paket ditemukan dalam container yang berjalan. Smoke publik
`/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`, serta `/pendamping/kelola` 401
anonim lulus. Marker Traceback/OperationalError/IntegrityError nol. Alur pengguna
hapus/cabut tidak diuji memakai data keluarga; bukti fungsional berasal dari
fixture dan preview sintetis yang lulus sebelum rilis, bukan walkthrough manusia.

Backup induk dan receipt dipertahankan; turunan rehearsal/helper remote tugas
sudah dibersihkan. Deployer tetap hash `2479470f…`, tanpa build di VPS atau
aktivasi auto-deploy. Prompt AI kandidat hasil eksperimen tidak dipasang.

## Deploy Fase 4 dan aktivasi bank kalimat — 21 Oktober 2026

Controlled `deploy-v2` memasang kandidat
`34f596ea38f791d48d51e70b9139c47c8b77c230`, digest
`sha256:c43c8a5fac02c0a63588da1d3fd4ffe148b96f58d6bb512e17c205c9d15f0f33`;
recovery `c228749faef8acf29b7d6895173ead6aa5bc9e66`, digest
`sha256:d4c5a9dd129c20a7ae0379659147aad466109036fd10bcc2db8414ffa5cb169b`.
CI lengkap `39541440130` sukses (13.572 kandidat exact-once, seluruh recovery,
build/probe/pair), push `39541438305` sukses; isi disetujui manusia sebelum aktivasi.

Preflight metadata live read-only dan probe bank1→off pada kedua image tanpa
volume/provider lulus sebelum maintenance. Bundle
`deploy-fase4-34f596e-20261021T043000Z` empat DB+auth, riset terpisah dan config
asal disimpan; hash backup remote/lokal terverifikasi. Rehearsal pada salinan dengan
bank1 serta validator kanonis lulus. CAS menambah tepat `OSN_BANK_KALIMAT=1` di
`/opt/osn/visual.conf`; byte config lain dipertahankan. Tidak ada migrasi/ubah riwayat.

Cutover exit0, kandidat healthy dan bank aktif terverifikasi memakai contoh
sintetis tanpa menyimpan sesi. Helper reopen sempat berhenti karena membandingkan
Caddy/cron yang sedang held dengan hash sebelum hold; diperbaiki terbatas agar
membandingkan hash held untuk maintenance, hash aktivasi untuk env. Setelahnya
semua pemeriksaan lulus dan akses dibuka; tidak ada rollback image/data.
Smoke `/`200, `/akun`401, `/murid/`303 lulus, marker galat teknis0.
Caddy/cron dipulihkan hash-identik; perubahan env hanya flag bank yang disetujui.
Backup induk dipertahankan, turunan rehearsal/helper tugas dibersihkan.
Deployer tetap `2479470f…`; auto-deploy tetap nonaktif. Paket tantangan tetap
file cetak terpisah, bukan menu/sesi/diagnosis baru.

### Kontrak bank kalimat dan recovery

Bank kalimat statis opt-in default0 memerlukan fingerprint penyajian baru
`7a924b190298c326efcedc6f8a1eb0c7bd57579c346b691440984dee069bdae8`.
Schema snapshot tetapv1; teks lama dan kunci/malrule tidak ditulis ulang.
Cache B2 bersnapshot kini diikat fingerprint sumber agar tidak memakai cerita
sumber lain. Baseline recovery Fase4 memuat hook/cache/bank sama tetapi writer
teori-bilangan default1; kandidat default2. Tidak memetakan hash baru ke hash lama.
Baseline **`c228749faef8acf29b7d6895173ead6aa5bc9e66`** dibekukan dalam mode
persiapan untuk mencatat mismatch anchor historis. Kandidat kembali migrasi dengan
pin/fingerprint B exact; koleksi B 13.572 tes diverifikasi dari git archive.
Seluruh gate pasangan image exact tersebut telah lulus pada CI di atas.

Probe soal C→B→C mencakup snapshot bank, cache dua sumber tanpa provider, konteks,
konfirmasi, PG dan cetak; artifact rilis memuat manifest bank18 bingkai dan paket
cetak6 tantangan kelas5. Paket cetak tidak punya sesi/DB/diagnosis/penguasaan.
`OSN_BANK_KALIMAT=1` aktif pada deployment di atas setelah tinjauan manusia Fase4.
Default source tetap0; perubahan bank berikutnya memerlukan review/gate baru.

## Deploy kualitas soal Fase 1–3 — 21 Oktober 2026

Controlled `deploy-v2` berhasil memasang kandidat
`690a9801652be4151d1ca3e85ec41d46eb06246c`, digest
`sha256:2bcf11e05ba2ec0fa4069835aee68bca479557e0d6b5eed116263665e70a2616`;
recovery `ff6acb158985f78ef0287ec18fb045d273921bdc`, digest
`sha256:a5e4f45d6d7b763b581638e58142d65f7eb885540d60cdbdaad4c4c3fae4bf1b`.
CI manual `39517155836` lulus 13.507 tes kandidat exact-once dan seluruh shard
recovery, build/probe serta pair exact dengan `question_pair_checks=8`.
CI push `39517155432` juga sukses. Tinjauan manusia dinyatakan lulus pemilik.

Preflight metadata live read-only, kontrak dan hash deployer lulus sebelum hold.
Bundle `deploy-soal-690a980-20261020T234700Z` empat DB + auth dan backup riset
terpisah terverifikasi remote/lokal. Rehearsal startup/preservasi C–B–C pada salinan
backup dan validator kanonis lulus. Tidak ada migrasi atau koreksi data historis.

Cutover exit0; kandidat healthy. P4 tujuh jenis/P5 sepuluh jenis, writer2 dan
reader baru terverifikasi live tanpa membuka data anak. Smoke `/`200, `/akun`401,
`/murid/`303 ke `/masuk` lulus; marker traceback/OperationalError/IntegrityError nol.
Caddy/cron/config dipulihkan hash-identik, helper/turunan rehearsal tugas dibersihkan,
backup induk tetap disimpan. Deployer tetap hash `2479470f…`; mode migrasi dan
job pasang otomatis tetap false. Catatan penyiapan di bawah menjelaskan batas recovery lama.

### Penyiapan dan kontrak recovery soal

Patch keterbagian/modus 20 Oktober 2026 membutuhkan reader cetak yang memakai
kunci/malrule bank tersimpan. Recovery pinned `c71038bb3b8ceedf10e469eb94766aed7c4c8472`
masih merekonstruksi malrule dari template: pada bank baru ia dapat mencetak aturan
yang berbeda dari diagnosis. **Jangan deploy kandidat ini dengan recovery tersebut**,
meskipun gate struktur/persistensi umum lulus. Tidak ada migrasi atau koreksi riwayat.

Recovery yang didukung harus mempertahankan reader cetak bank ketika mengembalikan
generator/template. Tes `test_question_history.py` membuktikan kontrak source ini,
bukan kompatibilitas image pinned. Penyiapan baseline recovery, pembaruan pin/kontrak,
serta gate dan rehearsal pasangan exact telah dituntaskan untuk pasangan di atas.
Batch Fase 3 menambah ID `banyak_kelipatan`, `sisa_operasi`, `banyak_prima` dan
`jumlah_kelipatan`: reader recovery harus mengenal fungsi-fungsi ini untuk
memuat/cetak riwayat soal baru, walaupun writer komposisinya dikembalikan.
Tinjauan manusia sudah dinyatakan lulus oleh pemilik. Baseline recovery baru
memuat reader seluruh jenis dan fix Fase1, tetapi `number_theory_versions.py`
memilih komposisi lama secara default (1); kandidat memilih batch baru (2).
Override `OSN_TEORI_BILANGAN_VERSI` tervalidasi hanya mengatur komposisi writer,
bukan registry reader: `Topik.komposisi` tetap inventaris historis, override
`komposisi_writer` hanya digunakan generator termasuk gabungan. Konteks butir,
katalog laporan dan konfirmasi hasil tetap mengenali ID baru pada B.
Tes domain secara eksplisit memakai2, tes default/image
membuktikan perilaku recovery1 dan kandidat2 secara terpisah.

Gate `release_question_pair.py` menguji C→B→C atas bank/PG sintetis, cetak,
diagnosis, konteks dan arsip tanpa write ulang; termasuk konfirmasi yang dibuat C,
draft C yang dikonfirmasi B, serta pembacaan bukti B→C. Manifest wajib
`question_pair_checks=8`.
Pin baru **`ff6acb158985f78ef0287ec18fb045d273921bdc`** dibekukan setelah scoped test
(269 lulus); kandidat default2 memakai pin tersebut. Koleksi recovery 13.507 tes
terverifikasi dari git archive, fingerprint tetap `8e10d0fc…` tanpa perubahan
skema/deployer. Kedua image exact lulus gate di atas. Mode tetap migrasi/job pasang false;
deployer host tidak diubah.

## Deploy Pendamping konteks dan panel — 20 Oktober 2026

Controlled `deploy-v2` memasang revision
`c7c18fb858c0f2b57f2732a5f1a7a501ecf12b7e`, digest
`sha256:deb6fc258f019b228ac16e904b2e50a9dd786173ad47783a3d19fab1a6844f5c`;
recovery `c71038bb3b8ceedf10e469eb94766aed7c4c8472`, digest
`sha256:ce439ef45768f02051c9484f1a83dcd1bdf4b7dcfc080989d6950022db7276d8`.
Kontrak sama `8e10d0fc114df780918916f923868b567dd4ef1af34797b7b755837301c6aa89`.
Gate manual CI `39410734621` lulus 13.396 tes kandidat exact-once, 13.126 tes
recovery, build/probe, dan pair exact; push `39410726564` juga hijau.

Preflight image/config dan `PROBE_SKEMA` metadata live read-only lulus sebelum hold.
Bundle `deploy-pendamping-c7c18fb-20261020T120000Z` empat DB + auth dan backup riset
terpisah diverifikasi, termasuk hash salinan privat lokal; rehearsal C2–B2–C2,
validator kanonis, preservasi, integrity/FK lulus. Deployer tetap hash `2479470f…`.
Tidak ada migrasi skema, perubahan konfigurasi fitur, atau pemanggilan provider uji.

Cutover exit 0; kandidat healthy, metadata/baris terjaga, Caddy dan kedua cron
pulih byte-identik. Marker konteks profil v2, alias lokal, log aksesibel dan sheet
HP terkonfirmasi dalam source image live tanpa membuka profil keluarga. Smoke
publik `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk` lulus; marker traceback,
OperationalError dan IntegrityError nol. Turunan rehearsal dibersihkan; backup
induk tetap disimpan tanpa prune. Mode migrasi/job pasang otomatis tetap false.
Uji percakapan provider nyata dan keyboard HP fisik tidak termasuk smoke ini.

## Deploy header halaman anak — 20 Oktober 2026

Controlled `deploy-v2` memasang revision
`004858f81992a6a465b00ea644fa35f3192acfdd`, digest
`sha256:c920ee9e64c2d223c5f37f38d1fc2536d21b174f142c0e7deb8022ea821c3af3`;
recovery `c71038bb3b8ceedf10e469eb94766aed7c4c8472`, digest
`sha256:b11d453f0172615c07c81a2402ac184143492b800e61a1ce06c0c3b98427b13b`.
Kontrak sama `8e10d0fc114df780918916f923868b567dd4ef1af34797b7b755837301c6aa89`.
Gate manual CI `39375457567` lulus kandidat/recovery, build, probe, dan pair exact.
Uji lokal terkait header 388 lulus; render sintetis 974/390/320px memverifikasi
konten pertama y185/y181/y181, tab sticky, target sentuh, menu, dan binding form.

Preflight image/config serta `PROBE_SKEMA` read-only lulus sebelum hold. Bundle
`deploy-header-004858f-20261020T060000Z` empat DB + auth, backup riset terpisah,
validator kanonis, rehearsal exact C2–B2–C2, integrity/FK dan preservasi lulus;
salinan backup privat lokal diverifikasi hash. Tidak ada migrasi skema atau
perubahan konfigurasi fitur. Deployer tetap hash `2479470f…`.

Cutover exit 0, kandidat healthy; metadata/baris terjaga dan Caddy/dua cron pulih
byte-identik. Marker header scoped dan sticky terkonfirmasi dalam image live,
tanpa membuka profil keluarga. Smoke publik `/` 200, `/akun` 401, `/murid/` 303 ke
`/masuk` lulus; marker traceback/OperationalError/IntegrityError nol. Turunan
rehearsal dibersihkan, backup induk dipertahankan tanpa prune. Mode tetap migrasi
dan job pasang otomatis tetap false.

## Deploy pemilih tema admin — 20 Oktober 2026

Controlled `deploy-v2` memasang revision
`babcdb5d6386a1cf1db32a81b3bcd7cc97ebaac8`, digest
`sha256:23cf2cdbde860b061fbc4ec13b62c78771dd935b1147e8908adf9d5bf7a163b7`;
recovery `c71038bb3b8ceedf10e469eb94766aed7c4c8472`, digest
`sha256:c7658cb027605f325bd5c3811ea3fab99585ba7b865104fd4ba5d15f057ecca9`.
Kontrak sama `8e10d0fc114df780918916f923868b567dd4ef1af34797b7b755837301c6aa89`.
Gate manual final CI `39359933527` lulus seluruh shard kandidat/recovery, build,
probe, dan pair exact. Dispatch awal `39358936623` gagal karena baseline test form
belum mengecualikan kontrak form tema yang memang baru; kontrak test diperbaiki
secara terarah pada commit final, bukan dilewati.

Preflight image dan snapshot metadata read-only lulus sebelum hold. Bundle
`deploy-admin-theme-babcdb5-20261020T024723Z` berisi empat DB + auth; riset
dicadangkan terpisah pada cutoff yang sama. Rehearsal validator dan C2–B2–C2 exact
image menjaga integrity/FK serta metadata/baris. Approval exact-pair sekali pakai
diterbitkan sesudah hold, backup, dan rehearsal; deployer terpasang tetap hash
`2479470f…`. Cutover exit 0, candidate healthy, Caddy dan dua cron pulih
byte-identik. Image live memuat kontrol Sistem/Terang/Gelap serta penerapan
server-side; smoke publik `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk` lulus,
marker galat teknis nol. Bundle induk dipertahankan tanpa prune dan helper sementara
dibersihkan. Mode tetap migrasi, job pasang CI tetap false.

## Deploy dark mode admin — 20 Oktober 2026

Controlled `deploy-v2` memasang revision
`f94619afa6a5a336d441251f1e5f35da26e7c24a`, digest
`sha256:0439b1bed24871e83223bd0b7b721eb9451d216322c6718777ce842b40e93a32`;
recovery `c71038bb3b8ceedf10e469eb94766aed7c4c8472`, digest
`sha256:1645c72658cc9ae733f7cb522692932394fb0811a732932edbd5c89b10dc1557`.
Kontrak sama `8e10d0fc114df780918916f923868b567dd4ef1af34797b7b755837301c6aa89`.
Gate manual CI `39342489319` lulus seluruh shard kandidat/recovery, build, probe,
dan pair exact tanpa provider call. Mode tetap migrasi dan job pasang CI tetap false.

Preflight image/metadata read-only lulus sebelum hold. Bundle
`deploy-admin-dark-f94619a-20261019T234729Z` berisi empat DB + auth; backup riset
terpisah pada cutoff yang sama. Rehearsal validator dan C2–B2–C2 exact image menjaga
integrity/FK serta metadata/baris. Attempt awal setelah hold berhenti sebelum approval,
migrasi, atau swap karena modul operator rehearsal tidak tersedia di host; current
sudah ditahan dan bundle tetap utuh. Modul source exact dipakai privat untuk melanjutkan
rehearsal, lalu dibersihkan sebelum approval sekali pakai diterbitkan.

Deployer terpasang cocok source (`2479470f…`); cutover exit 0 dan candidate healthy.
Caddy serta dua cron dipulihkan byte-identik. Container live memuat media query dark
mode dan chevron bertema; smoke publik `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`
lulus. Marker galat teknis pascarilis nol. Bundle induk dan bukti operasi dipertahankan
tanpa prune; helper/probe sementara dibersihkan.

## Deploy persetujuan awal terpadu — 18 Oktober 2026

Kandidat `5ee3b844001074a601a564f945a0c833dfe6fd78`, digest
`sha256:0a37f88915619476e487d17758185cdf11c12240a936a79ad61cc6efa32c15f9`;
recovery `c71038bb3b8ceedf10e469eb94766aed7c4c8472`, digest
`sha256:6fd46ec45fbe50e8e22b48fe67a4d4c597694b65396f439a82f535decf5bfa03`.
Kontrak sama `8e10d0fc114df780918916f923868b567dd4ef1af34797b7b755837301c6aa89`.
CI `39127519019` lulus seluruh kandidat/recovery, build, probe dan pair policy6/sensor8.
Kegagalan CSS scope pada run awal diperbaiki, bukan dilewati.

Preflight read-only lulus sebelum hold. Bundle `deploy-policy-20261018T140000Z`
empat DB+auth serta backup riset terpisah diverifikasi; rehearsal C2–B2–C2,
migrasi policy opt-in, integrity/FK dan preservasi tabel lama lulus. Deployer teruji
dipasang atomik. Epoch consent eksternal dikonfigurasi sekali di host, tidak di dalam
bundle DB: restart normal mempertahankan izin, **restore wajib rotasi epoch dan
recreate proses**, bukan docker restart. Lihat [kontrak persetujuan](persetujuan-awal.md).

Controlled deploy-v2 exit0, image sehat; Caddy/cron dipulihkan hash-identik. Tidak
ada receipt/peserta policy dibuat otomatis. Smoke `/`, `/syarat-penggunaan`,
`/kebijakan-privasi`200, `/akun`401, `/murid/`303 lulus. Marker galat teknis pascarilis
nol. Turunan rehearsal dibersihkan; kedua backup dipertahankan. Mode tetap migrasi,
job pasang otomatis tetap false. Persetujuan provider AI dan KPI lama tidak disatukan.

## Deploy sensor perbaikan internal — 18 Oktober 2026

Controlled `deploy-v2` kandidat `bd2c6c6783687c2f1661d128f2f2900b1148c761`,
digest `sha256:ddede3b3ccbeb9feb39a583f905d9d9b9f3855e387c789b69f119ac72a2bdf3a`;
recovery `b76c15a5c2b464c17d6343324bfdfa978818bfc2`, digest
`sha256:df90b4650dee9cac2d93d53366217d6ab8e12cfe7fd55ba0478c82bb26a0623b`.
Kontrak keduanya `af2ff2122f78bf6d80a041ef9436dc01075e10354a8ac918ca8def0018189395`.
CI dispatch `39122534114` lulus seluruh shard kandidat/recovery, build, probe image,
dan pair termasuk sensor (provider calls 0). Mode tetap migrasi; job pasang false.

Preflight metadata live sebelum hold lulus. Attempt awal dibatalkan sebelum migrasi
karena helper pemeriksaan belum menutup handle SQLite; layanan segera dipulihkan,
helper diperbaiki dengan regression, dan backup final diambil ulang. Bundle final
`deploy-sensor-20261018T100000Z` coherent empat DB+auth, rehearsal C2–B2–C2,
preservasi/integrity/FK serta hash backup lulus. Namespace sensor dipasang opt-in,
admin versi9 tidak berubah; tidak ada backfill atau enrollment otomatis.

Deployer teruji dipasang atomik (hash `b4d9ab64fd8423a7fbcb4cb1658c3ce21141a2333f9ea6e4f45bb54b83e3e45c`).
`SENSOR_KOLEKSI_SIAP=1` menawarkan consent di Akun, bukan izin koleksi seluruh keluarga;
KPI lama tetap OFF. Cutover exit0, kandidat healthy, Caddy/cron dipulihkan hash-identik,
tabel lama terjaga. Smoke publik `/`200, `/akun`401, `/murid/`303 ke `/masuk` lulus;
marker galat teknis pada log pascarilis nol. Turunan rehearsal dibersihkan, induk
backup dipertahankan. Feature riset existing yang belum live ikut terpasang dan
startup membuat DB riset kosong terpisah. Kontrak [sensor](sensor-perbaikan.md).

## Deploy riwayat mockup-v2 — 4 Oktober 2026

Cutover terkontrol `deploy-40c55ba-20261004T133000Z` untuk revision
`40c55bab32f4f20f0a590465079178b7ec512606` (section riwayat: filter terbuka +
search, pil status berhitungan, 4 kartu stat + rentetan, rel timeline, CTA
kontekstual, primer semua viewport; tanpa schema/migrasi, kontrak persistensi
identik `fc68c8bc…`). Kandidat digest `sha256:2ce151bd…`, recovery `1f056352…`
digest `sha256:0aebb63b…` (pair proof CI, provider_calls 0). Gate dispatch
`37204841596` (delapan shard kandidat+recovery + build + uji pair) lulus; push
`37204693271` hijau; mode tetap `migrasi`, job `pasang` CI tetap literal false.

`PROBE_SKEMA` implisit via prepare (label revisi + kontrak kedua image, env
identik, integrity/FK, tanpa pending) lulus sebelum hold. Bundle backup
`deploy-40c55ba-20261004T133000Z` (empat DB + auth `sandi.json`, SQLite backup
API, tanpa prune) + rehearsal preservasi C2–B2–C2 (siapkan idempoten, baris
identik) + validasi bundle kanonis lulus. Temuan: bundle live perlu
rekonsiliasi jurnal (normal, tanpa assert seperti template Oct-01); biner
deployer terukur `b9403116…` (berubah sejak pin Oct-01 `94ab137b…`, tidak diubah
sesi ini, dicatat). Approval exact-pair sekali pakai (TTL 600 detik) dan
deployer exit 0. Jendela hold: blok Caddy Jagomat → 503, dua cron `osn-*`
dipause; tumpukan polyflow tidak tersentuh.

Pasca-swap: container sehat rev `40c55ba`, integritas/FK bersih, baris
identik baseline, Caddy + kedua cron dipulihkan byte-identik. Smoke publik
`/` 200, `/akun` 401, `/murid/` 303 ke `/masuk` lulus. Bundle induk
dipertahankan tanpa prune.

## Deploy riwayat kartu timeline — 4 Oktober 2026

Cutover terkontrol `deploy-v2` untuk revision `b08a00935ab44d65c060989daae8b8f099d466c4`
(riwayat tabel menjadi kartu timeline grup tanggal + preset rentang cepat + sidebar
lipat admin; dua assert kontrak test diselaraskan tanpa mengubah runtime).
Kandidat digest `sha256:9e050502…`, recovery `1f056352…` digest `sha256:627104ba…`,
kontrak persistensi identik `fc68c8bc…` (pair proof CI). Gate dispatch `37199029709`
(delapan shard kandidat+recovery + build + uji pair) lulus; push `37198922110` hijau
setelah selaras kontrak; mode tetap `migrasi`, job `pasang` CI tetap literal false.

`PROBE_SKEMA` ringan kandidat terhadap metadata DB live (`mode=ro`/`query_only`,
tanpa network, migrasi, atau import startup) lulus sebelum hold: label revisi image
`b08a009` cocok digest exact, agregat live sesi 37/siswa 8. Bundle backup
`deploy-b08a009-20261004T114300Z` (empat DB + auth `sandi.json`, SQLite backup API,
tanpa prune, manifest integritas/FK/preservasi) lolos: latihan 7227, pendamping 44,
admin-control 2288, ai-control 22. Rehearsal kandidat pada turunan identik: healthy,
smoke loopback `/` 200 dan `/akun` 401 lulus, sesi 37 identik; turunan dibersihkan.
Approval exact-pair sekali pakai (TTL 600 detik) dan deployer exit 0.
Jendela hold: blok Caddy Jagomat → 503 (polyflow tidak tersentuh; tidak ada cron
`osn-*` aktif); Caddy dipulihkan byte-identik (`7a1485b6…`).

Pasca-swap: container sehat rev `b08a009`, smoke publik `/` 200, `/akun` 401,
`/murid/` 303 ke `/masuk` lulus. Bundle induk dipertahankan tanpa prune.

## Deploy sembunyi-cetak + gerak modern — 4 Oktober 2026

Cutover terkontrol `deploy-v2` untuk revision `f542b704c665b760c8da24cea11eecc3859221ed`
(CTA cetak disembunyikan dari pil sesi guru dan halaman murid; token `DURASI_*` +
blok animasi CSS-only Zero-JS; kontrak navigasi `aria-current` halaman cetak diselaraskan).
Kandidat digest `sha256:612301d0…`, recovery `1f056352…` digest `sha256:c40d547d…`,
kontrak persistensi identik (pair proof CI). Gate dispatch `37189431272` (delapan shard
kandidat+recovery + build + uji pair) lulus; mode tetap `migrasi`, job `pasang` CI
tetap literal false. Push `4f19962` sempat merah satu test navigasi lalu hijau kembali
pada `f542b70` setelah kontrak test diselaraskan dengan keputusan sembunyi.

`PROBE_SKEMA` ringan kandidat terhadap metadata DB live (`mode=ro`, tanpa network,
migrasi, atau import startup) lulus sebelum hold: label revisi image `f542b70` cocok
digest exact, agregat live 7215/44/2252/22 baris. Bundle backup
`deploy-opsi1-f542b70-20261004T084727Z` (empat DB + auth `sandi.json`,
SQLite backup API, tanpa prune) lolos integritas/FK/preservasi baris. Rehearsal kandidat
pada turunan identik: healthy, smoke loopback `/` 200 dan `/akun` 401 lulus; turunan
dibersihkan. Approval exact-pair sekali pakai (TTL 600 detik) dan deployer exit 0.
Jendela hold: blok Caddy Jagomat → 503, dua cron `osn-*` dipause; site polyflow
pada Caddyfile yang sama tidak tersentuh.

Pasca-swap: container sehat rev `f542b70`, Caddy dipulihkan byte-identik
(`7a1485b6…`) serta cron 2/2 tanpa sisa pause, smoke publik `/` 200, `/akun` 401,
`/murid/` 303 ke `/masuk` lulus. Workdir rehearsal dan log sementara dibersihkan;
bundle induk dipertahankan tanpa prune.

## Deploy scope laporan + tipografi dewasa — 4 Oktober 2026

Cutover terkontrol `deploy-v2` untuk revision `ce5216f619b6f10ab0f0256bc01855704a8442f8`
(scope CSS `laporan-editorial-st` di tab Perkembangan yang memperbaiki kata menempel,
penyeragaman font body/heading dewasa ke token, tokenisasi ukuran teks kecil,
breakpoint admin ke `LEBAR_LANDING`, plus regression test scope laporan).
Kandidat digest `sha256:4a3e98b7…`, recovery `1f056352…` digest `sha256:ea0d290a…`,
kontrak persistensi identik `fc68c8bc…`. Gate dispatch `37185889774` (delapan shard
kandidat+recovery + build + uji pair) lulus; mode tetap `migrasi`, job `pasang` CI
tetap literal false.

`PROBE_SKEMA` kandidat terhadap metadata DB live (koneksi `mode=ro`/`query_only`,
tanpa network, migrasi, atau import startup) lulus sebelum Caddy/cron ditahan.
Bundle backup `deploy-ce5216f-20261004T074233Z` (empat DB + auth `sandi.json`,
SQLite backup API, tanpa prune) lolos integritas/FK/preservasi baris (agregat
2240/22/7215/44 baris). Rehearsal C–B–C pada turunan identik. Approval exact-pair
sekali pakai (TTL 600 detik) dan deployer exit 0. Jendela hold: blok Caddy Jagomat
→ 503, dua cron `osn-*`, dan writer; tumpukan polyflow tidak tersentuh.

Pasca-swap: container sehat rev `ce5216f`, Caddy dipulihkan byte-identik
(`7a1485b6…`) serta cron 2/2, smoke anonim `/` 200, `/akun` 401, `/murid/` 303
ke `/masuk` lulus. Workdir rehearsal, container probe, dan log sementara
dibersihkan; bundle induk dan salinan lokal dipertahankan.

## Deploy produksi satu halaman Perkembangan — 4 Oktober 2026

Cutover terkontrol `deploy-v2` untuk revision `26c3912b2375c1b40ab651a65f3773a5cbd6f655`
(tiga bagian Perkembangan disatukan menjadi satu halaman anchor `#progres`, `#materi`,
`#perjalanan`; hero kartu dan sub-nav dihapus, sub-view lama menjadi disclosure, dan
`?section=` lama tetap diterima sebagai alias anchor). Kandidat digest
`sha256:6a7e0901…`, recovery `1f056352…` digest `sha256:a98ff9ac…`, kontrak persistensi
identik `fc68c8bc…`. Gate dispatch `37161920076` (empat shard kandidat + empat shard
recovery + build + uji pair) lulus; mode tetap `migrasi` dan `siap_pasang=false`, job
`pasang` CI tetap literal false.

`PROBE_SKEMA` kandidat terhadap metadata DB live (koneksi `mode=ro`/`query_only`, tanpa
network, migrasi, atau import startup) lulus sebelum Caddy/cron ditahan. Bundle backup
`deploy-perkembangan-26c3912-20261004T001647Z` (empat DB + auth `sandi.json`, SQLite
backup API, jurnal `delete`, tanpa prune) lolos integritas/FK/preservasi baris. Rehearsal
C–B–C pada turunan berjalan healthy dengan baris identik baseline, lalu approval
exact-pair sekali pakai `.approval-consumed-246ac599…` (TTL 600 s) dan deployer exit 0.
Jendela penahan cron `osn-*` + Caddy sekitar 5 menit; Caddy melayani juga site
polyflow.uk pada Caddyfile yang sama, sehingga site itu ikut tidak terjangkau pada
jendela tersebut.

Pasca-swap: container sehat rev `26c3912` (kode live memuat `ANGKOR_LAPORAN` dan tidak
memuat CSS hero), Caddy serta cron `osn-*` dipulihkan, artefak pasangan tertulis dengan
mode `migrasi`, smoke anonim `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk` lulus.
Backup induk tetap tersimpan di `/opt/osn/cadangan/` tanpa prune dan hash-nya cocok
manifest; turunan rehearsal dihapus. Policy rutin host dan job `pasang` CI tidak diubah.

## Deploy produksi UI profil & Perjalanan — 3 Oktober 2026

Cutover terkontrol `deploy-v2` untuk revision `2c40ffaff6f017acdd02527b44c26c273eb98215`:
kandidat digest `sha256:6f66e515…`, recovery `1f056352…` digest `sha256:974b0bf9…`,
kontrak persistensi identik `fc68c8bc…`. Gate dispatch `37126100523` (empat shard
kandidat + empat shard recovery + build + uji pair) lulus; mode tetap `migrasi`
dan `siap_pasang=false`, job `pasang` CI tetap literal false.

Bundle backup `deploy-profil-ui-2c40ffa-20261003` (empat DB + auth `sandi.json`),
rehearsal C2–B2–C2, readiness schema tanpa migrasi, approval exact-pair, deployer
exit 0, lalu reopen. Pasca-swap: container sehat rev `2c40ffa`, Caddy dan cron
dipulihkan ke hash semula, artefak pasangan tertulis, smoke anonim `/` 200,
`/akun` 401, `/murid/` 303 ke `/masuk` lulus. Marker kode baru terbukti ada di
image live (`profil-kembali-st`, `perjalanan-titik-st`) dan `_ringkasan_setelah`
sudah tidak ada. Policy rutin host tetap `enabled=false`; tidak diubah.

## Kandidat soft launch nonkomersial — 1 Oktober 2026

Recovery source dipatok pada `1f056352075578d01caad4d80de382b04aef028f`,
baseline soft launch yang memuat copy akses awal, review privasi, guard verifikasi
reset, primitive penghapusan keluarga, bukti onboarding sintetis, serta gate CI
portable. Baseline ini membekukan tanggal fixture pemulihan pilot agar suite exact
tidak kedaluwarsa setelah hari berganti, tanpa mengubah source runtime. Fingerprint
kontrak persistensinya `fc68c8bc9280663443718bc1c73764cb0c1034e5d0b733deeb36f5994940aba3`.
Pin ini berada di branch recovery immutable `recovery/soft-launch-clock-20261002`.

Mode tetap **migrasi** dan job `pasang` literal false. Kandidat berikutnya wajib
membangun image recovery dan candidate pada run yang sama, menjalankan seluruh shard,
probe, serta pair exact. Pembaruan anchor ini bukan deploy dan tidak menjalankan
primitive terhadap data produksi. Cutover tetap membutuhkan backup coherent empat DB
+ auth, rehearsal, approval exact pair, health, dan smoke anonim.

## Kandidat konfigurasi dukungan — 30 September 2026

Konfigurasi WhatsApp Business, jam layanan, dan SLA memakai schema dukungan
aditif **tanpa bump `user_version` admin9**. Pemasangan hanya melalui migrator
operator `mesin/.venv/bin/python mesin/support_settings.py --database <salinan-terverifikasi>`
atau API `support_settings.migrasikan`; startup/GET tidak memigrasi dan reader publik
fail-closed bila schema/nilai hilang atau rusak. Baseline recovery
`6621f46c2d1d155c9e607441608407a244d185e0` adalah source pertama yang memahami
schema dukungan, dipatok dengan fingerprint
`b972ca3d2aa7b47c8ec85b09ca183d06ab791d1668014f91d50d147e996cbdc7`.
Kandidat rilis wajib membangun ulang B dan C dalam run yang sama serta membuktikan
probe image dan C→B→C `support_pair_checks=8` pada digest exact.

Sebelum cutover: bundle coherent empat DB + `sandi.json`, rehearsal opt-in
`target_dukungan=True` dua kali dengan preservasi state lama, integrity/FK,
backup induk tetap byte-identik, approval exact-pair, dan health. Mode rilis
`migrasi` dengan job `pasang` tetap literal false; cutover hanya melalui
`deploy-v2`, bukan membuka gate CI. Setelah migrasi,
smoke anonim tetap `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk`, lalu verifikasi
halaman publik dan panel memakai fixture sintetis. Runbook operator:
[support-operations.md](support-operations.md).

## Rilis registrasi tanpa variasi dan UX orang tua — 29 September 2026

Recovery source dipatok ke **`634e077830938dbd3ae20d17e5ac019004e97fc2`**:
registrasi menerima variasi belum dipilih dan dapat melanjutkan intent/receipt
kosong, dengan UI sebelum penyederhanaan Pendamping/kartu/header. Fingerprint
candidate/recovery source sama: `05196a2ff3072afa50ec8015235e11dec30b25aaa177ce787ee0121f50a15680`.
Baseline dibekukan pada branch recovery; seluruh suite serta image B dan C diuji
bersama pada run final, bukan klaim baseline pernah lolos CI terpisah.

Mode tetap **migrasi**, job `pasang` literal false. Pair registrasi kini mencakup
enam registrasi sintetis: variasi eksplisit dan kosong, selesai/pending setelah
intent/pending setelah DB, dilanjutkan recovery lalu replay kandidat tanpa
duplikasi. Delapan kelompok gate registrasi existing tetap; tidak melewati gate
untuk memperbarui pin. Recovery lama dc79c82 tetap tes negatif historis.

Tidak ada perubahan schema/migrasi data pengguna dalam rilis ini. Cutover tetap
memerlukan pasangan image exact teruji, backup CURRENT4DB+auth, rehearsal
preservasi C→B→C, approval exact dan health. Jangan mengulang migrasi penutupan
atau mengasumsikan tabel penutupan kosong: data produksi yang ada harus utuh.
Status CI/deployment dicatat berdasarkan pemeriksaan aktual, bukan keberadaan pin.

## Kandidat controlled release panel/admin8 — 27 September 2026

Baseline recovery **`6a18cc745b79d31aa6112270732fbbb5a63cbc27`** mempunyai UI
sebelum panel samping, dispatcher pembayaran v1/v2 dan fencing final worker.
Image baseline tersedia dari [CI36288247714](https://github.com/clarinovist/jagomat/actions/runs/36288247714),
fingerprint `9db53ff1ce3980558e4eb6247996316bdbdd582717efbfc97ab83dc19df66a7e`.
Source kini mematok baseline ini dalam mode **migrasi**, pasang tetap literal false.
Digest baseline terdahulu bukan digest recovery rilis: kedua image harus dibangun
serta diverifikasi bersama pada run final yang sama.

Gate baru `package_pair_checks=8` mencakup kelompok bukti: migrasi admin7→8
idempoten/preservasi; histori invoice/receipt/grant v1; snapshot paket/kalender v2;
replay tanpa duplikasi; fencing final worker; intent dilanjutkan recovery tanpa
charge baru; empat DB/auth/Pendamping4 context-consent-operation; dan pembacaan ulang
candidate atas write recovery. Probe image wajib `package_checks=8` dan
`admin_package_schema=8`, selain gate existing. Probe HTTP juga memeriksa fallback
draf manual/binding panel bila ada dan penolakan murid pada permukaan guru.
Seluruh state probe sintetis, jaringan provider tidak dipanggil.

Deployer source wajib dapat memigrasikan fixture ke admin8, tetapi readiness
read-only menerima admin7 utuh atau admin8 dengan metadata paket lengkap; admin7
parsial bertabel paket ditolak. Marker kini `OSN_IMAGE_ADMIN8_AI2_OK` dan
`OSN_SCHEMA_ADMIN8_AI2_OK`. Ini bukan instalasi deployer VPS atau aktivasi v2:
startup biasa tetap7, paket_v2 eksplisit, entitlement/kuota/trial/refund tetap belum aktif.

**Belum deployment.** Manifest mode migrasi tetap `siap_pasang=false` karena flag
itu eligibility CI rutin. Permintaan operasi yang melarang cutover ketika flag
false harus diklarifikasi sebelum hold/migrasi/deploy-v2; jangan mengubah makna flag
atau membuka auto-routine demi melewati syarat. Backup coherent4DB+auth, rehearsal
exact C→B→C pada turunan, approval teknis/policy/deployer dan health tetap wajib.
Status CI/live akhir dicatat setelah verifikasi, bukan disimpulkan dari pin source.

## Target paket v2 — 27 September 2026

**Checkpoint D1:** ledger admin8 opt-in dan dispatcher v1/v2 sudah di source.
CI `36284376723` pada `8f6fba7` menolak kontrak kandidat `9db53ff1ce3980558e4eb6247996316bdbdd582717efbfc97ab83dc19df66a7e`
yang berbeda dari recovery admin7 `36b6ac95c83d177e8385167dc983ae5bf34ec051289cb61dd02742e199521891`.
Mode source dipindahkan ke **persiapan (build-only)** untuk menyiapkan baseline
recovery berikutnya. Pin recovery admin7 tetap anchor historis; mismatch harus
terlihat, `pair_verified=false` dan `siap_pasang=false`. Semua suite kandidat/recovery
serta build/probe tetap wajib; bukan izin memasang admin8 dengan recovery7.
Job `pasang` tetap literal false. Tidak ada migrasi/deploy produksi pada checkpoint.

[Kontrak Jago/Jago Pro](subscription-packages.md) disetujui untuk penawaran baru.
Katalog/domain dan landing rencana tidak mengaktifkan checkout, trial, promo atau
kuota v2. Ledger v1 dan invoice/grant lama harus tetap identik; pengubahan tarif v1
in-place bukan migrasi yang sah. Penawaran baru memerlukan snapshot paket/periode,
kuota, refund7hari dan transisi eksplisit sebelum aktivasi.

Jika persistensi berubah: bekukan baseline recovery yang dapat membaca/menulis
kedua versi, verifikasi validator/backup/probe/pair pada exact image, baru ubah pin
melalui perubahan rilis terpisah yang direview. Jangan memasang schema baru dengan
recovery781fbcd yang hanya memahami v1. Persiapan tidak memenuhi gate rilis migrasi;
backup coherent4DB+auth, rehearsal idempoten/FK, preflight dan
approvalexact tetap wajib. Tanggal kampanye dan operasi transisi akun lama bukan
side effect dari landing atau migrasi schema.

## Integrasi terisolasi langganan — 24 September 2026

Baseline service `4c88dc956b33ae6246b6f7b15f54e87e6c8f172a` lulus
[CI35995276357](https://github.com/clarinovist/jagomat/actions/runs/35995276357),
11.708 test kandidat, build/probe admin6. Fingerprint persistensi terukur
`608cd64b1b4a4600eceb2c10b87c37e73c7c6a2300201d54fafe7ab7c65802cd`.
Kandidat mematok B ini dan mode `migrasi` untuk mewajibkan pair exact image,
bukan aktivasi rilis. Pasang tetap literal false, semua switch OFF.

Delta C: wrapper registrasi terisolasi (belum caller web); B tetap bisa sinkron
receipt registrasi committed dan melanjutkan query intent pembayaran dari C.
Pair mencakup alur tersebut selain pengiriman/PG/pilot. Tidak ada perubahan schema
baru sesudah admin6, tidak ada migrasi/backfill data pengguna, transaksi provider,
paywall atau deploy. Source/pair teruji tetap bukan klaim produksi telah berubah.

## Riwayat fondasi langganan — source build-only, 24 September 2026

[Kontrak fondasi](subscription-foundation.md) menambah ledger additive admin6,
verifier/probe dan backup/rehearsal. Seluruh switch OFF, tanpa pembayaran/paywall
atau enrollment akun nyata. Metadata kini `persiapan`, pin recovery admin5 tetap;
mismatch persistensi harus dilaporkan, bukan dianggap compatible. Kandidat wajib
`subscription_checks=4`; pair berikutnya wajib `subscription_pair_checks=4` selain
kontrak pengiriman/PG/pilot. Reader admin5 tidak sah untuk ledger admin6.

Tidak ada deploy pada fase ini. Job `pasang` tetap literal false. Keberhasilan CI
build-only bukan bukti pasangan recovery siap rilis atau keadaan live. Snapshot
produksi dan prosedur di bawah tetap historis; tidak dilakukan ulang oleh fondasi.

## Riwayat runtime produksi (source saja) — 25 September 2026

Runtime produksi Midtrans, callback durable, dan pekerja rekonsiliasi ditambahkan sebagai
source + tes ([kontrak](pembayaran-produksi.md)) tanpa tabel/schema baru, jadi kontrak
persistensi dan pair recovery admin7 tidak berubah. Readiness `kebijakan` sengaja false
selama D8/D9 belum diputuskan, tier Admin tetap `nonaktif`, tidak ada secret terpasang,
tanpa pemanggilan Midtrans, dan job `pasang` tetap literal false.

## Aktivasi infrastruktur pembayaran — 26 September 2026

Keputusan D8/D9 pengguna diambil 26 Sep 2026 (ringkasan keputusan:
`docs/plan/2026-09-26-aktivasi-pembayaran.md`, lokal — bukan artefak rilis). Source
aktivasi pada commit ini: entry worker kanonis `mesin/rekonsiliasi_langganan.py` (ikut
wildcard image; `scripts/rekonsiliasi_langganan.py` tetap pembungkus dev/test), installer
runtime produksi sekali per proses di dispatch `web.py` (fail-closed; tanpa secret sah
seluruh sakelar tetap OFF dan situs lain tidak terpengaruh), `KEBIJAKAN_D8_D9 = True`
dengan keputusan tercatat, dan `scripts/deploy.py` membawa mount read-only
`/opt/osn/midtrans` → `/run/secrets/midtrans` di kedua jalur `docker run` (utama dan
recovery) serta menulis artefak `recovery-pair.json` SEBELUM swap (uid 10001, mode 0400) —
gagal tulis = preflight ditolak, container lama tidak disentuh. Validasi host baru:
`/opt/osn/midtrans` wajib ada, root-controlled, tanpa bit tulis group/other, dengan
other-exec agar uid 10001 dapat traversal membaca berkasnya.

Status **setelah cutover terkontrol 26 Sep 2026 (~06:35–06:37 WIB)**: produksi kini
menjalankan revision `1ba7669` (digest kandidat `sha256:39adf0cf…`), container sehat,
mount read-only `/opt/osn/midtrans` → `/run/secrets/midtrans` aktif di container berjalan,
artefak pair `recovery-pair.json` tertulis (uid 10001, 0400), schema admin-control naik
5→7 lewat rehearsal copy backup (migrasi ×2, integrity/FK, preservasi, uji baca image
recovery), dan smoke kanonis lulus (200/401/303). Semua sakelar pembayaran TETAP OFF:
belum ada secret; readiness panel all-false; callback publik menjawab fail-closed (GET 404,
form 415, JSON 503). Cron worker terpasang (`/etc/cron.d/osn-rekonsiliasi-langganan`,
tiap 10 menit; sebelum secret ada, exit 2 "konfigurasi produksi tidak sah" — fail-closed,
terbukti pada tick pertama). Policy rutin ditulis ulang dengan hash terukur dan
`enabled:false` (izin host rutin tetap dicabut eksplisit); mode tetap `migrasi`, recovery
pin `781fbcd`, job `pasang` tetap literal false.

**Pembaruan 26 Sep 2026 (~07:05 WIB) — deploy surface checkout produksi guru:**
cutover terkontrol kedua (revision `6c8e3d6`, digest `sha256:23208048…`): backup bundle
`aktivasi-20260926T000440Z` (4 DB + sandi, root0700), rehearsal idempoten pada salinan
(versi 7/2/4/2, integrity+FK, preservasi 9 tabel) + uji baca image recovery, approval
exact-pair (receipt `.approval-consumed-44981933…`), deployer exit 0. Pasca-swap:
container sehat (rev `6c8e3d6`), mount secret tetap, artefak pasangan diperbarui, modul
`subscription_produksi_http`/`_pages` ada di image, smoke 200/401/303 lulus,
`/langganan` anon 404 (rute butuh sesi guru), callback tetap fail-closed 404/503.
Tier Admin masih `nonaktif`; kenaikan mengikuti keputusan (rekonsiliasi saat secret
aktif, checkout setelah surface + uji pembayaran nyata, tanpa penegakan tanpa keputusan
terpisah). Gap yang dicatat: alur checkout butuh akun ter-enroll — sinkronisasi
enrollment registrasi publik/cutoff dan jalur `transisi` akun lama = keputusan user
terpisah (tidak dikerjakan).

**Pembaruan 26 Sep 2026 (~12:45–12:49 WIB) — cutover ketiga (jalur transisi + buat ulang QR):**
keputusan user: jalur transisi akun lama dulu, sinkron registrasi publik (default OFF)
menyusul, tombol "buat ulang QR" setelah kedaluwarsa terkonfirmasi, guard kunci
ditunda. Source `32c9ef4`/`1922a31`/`ae8f0ce` (CI run `36221351289` SUCCESS); kontrak
pair tetap `36b6ac95…`. Cutover terkontrol (revision `ae8f0ce`, digest
`sha256:988a21b5…`, recovery `781fbcd` digest `sha256:44529507…`): backup bundle
`aktivasi-20260926T054553Z` (4 DB + sandi, integritas ok), rehearsal idempoten pada
salinan untuk KEDUA image (integritas+FK bersih, preservasi seluruh tabel, tanpa tabel
baru), approval exact-pair (receipt `.approval-consumed-dd5b7536…`, TTL 600 s),
deployer exit 0. Pasca-swap: container sehat rev `ae8f0ce`, mount secret tetap (ro),
artefak pasangan diperbarui, modul `aktifkan_transisi`/`daftar_web`/`buat_ulang_qr` ada
di image, RAHASIA-OK, smoke 200/401/303, `/langganan` anon 404, callback fail-closed
404/403. Tier Admin masih `nonaktif`.

**Pembaruan 26 Sep 2026 (~14:08 & 16:55 WIB) — kenaikan tahap rekonsiliasi + perbaikan worker (cutover keempat):**
pemilik menaikkan tahap Admin `nonaktif → rekonsiliasi` (14:08 WIB; sakelar efektif
fondasi/rekonsiliasi true, buat_pembayaran/penegakan false). Tick worker pertama
(14:10) gagal `putaran rekonsiliasi gagal (ValueError)`: CLI meneruskan jam
`time.time()` (float) ke validasi waktu langganan yang hanya menerima int — seluruh
test CLI lama menyuntik `--sekarang` int sehingga jalur cron tak pernah teruji; tabel
langganan produksi kosong (0 invoice) sehingga tanpa efek data. Perbaikan `a51fc0a`
(koersi int + regression merah→hijau + mutation pengunci) lolos CI `36226140631`.
Cutover keempat (candidate `a51fc0a` digest `sha256:c80f2cb9…`, recovery `781fbcd`
digest `sha256:50bc3e6d…`, kontrak tetap `36b6ac95…`): backup bundle
`aktivasi-20260926T095232Z` (4 DB + sandi, integritas ok), rehearsal idempoten pada
salinan untuk kedua image (integritas/FK/preservasi bersih), approval exact-pair
(receipt `.approval-consumed-ec6fd663…`, TTL 600 s), deployer exit 0. Pasca-swap:
container sehat rev `a51fc0a`, RAHASIA-OK, artefak pasangan diperbarui, smoke
200/401/303; worker manual sekali exit 0 dan tick cron natural 17:00 keluar satu baris
JSON agregat `{"kandidat":0,"lunas":0,"menunggu":0,"perlu_diperiksa":0,"dilewati":0,`
`"kesiapan":{...true}}`. Catatan: sesi desain juga men-deploy `f930085` (~14:25 WIB)
sebelum cutover ini.

**Pembaruan 26 Sep 2026 (~17:04–17:31 WIB) — fix jalur transisi akun legacy (cutover kelima):**
percobaan aktivasi oleh pemilik gagal 400 "Isian layanan tidak sah." — direproduksi
terisolasi dari salinan bundle: validator jalur transisi mensyaratkan revisi target >= 1
padahal akun legacy produksi berevisi 0 (`auth.revisi_auth`: "akun legacy tanpa field
bernilai nol"). Fix `0a5c18a` (batas >= 0 di service + handler; regression domain + HTTP
merah→hijau dengan pesan 400 identik produksi; mutation pengunci) lolos CI
`36234991342`. Fix diverifikasi pada salinan data produksi dengan image baru: keenam
akun guru legacy "diaktifkan" (SEMUA OK). Cutover kelima (candidate
`sha256:cd3b730d…`, recovery `781fbcd` digest `sha256:a1327d14…`): bundle
`aktivasi-20260926T102251Z`, rehearsal kedua image bersih, approval exact-pair
`.approval-consumed-265ca7f0…`, deployer exit 0; pasca-swap rev `0a5c18a` healthy,
smoke 200/401/303, worker tick 17:30 exit 0 dengan JSON agregat. **Aktivasi akun uji
oleh pemilik lewat panel BERHASIL**: enrollment tepat 1 baris `asal='transisi'`, tanpa
efek invoice/receipt/grant; tier tetap `rekonsiliasi`.

**Pembaruan 26 Sep 2026 (~19:43–20:10 WIB) — tahap checkout + uji pembayaran pertama menemukan kanal QRIS belum aktif:**
pemilik menaikkan tahap Admin `rekonsiliasi → checkout` (revisi 3, 19:43:45 WIB; sakelar
efektif `buat_pembayaran=true`, kesiapan all-true, tick cron 19:50 exit 0). Uji 1
pembayaran oleh pemilik: tagihan 1 profil Rp35.000 (enrollment `transisi`, tarif
lanjutan), "Buat QRIS" mencatat intent tetapi create ditolak provider **402 "Payment
channel is not activated."** — kanal QRIS belum aktif pada merchant M822252555 (kunci
valid: query status dijawab normal; tidak ada transaksi, tanpa dana tertahan). Tiga
cacat permukaan ditemukan dan diperbaiki di `23728db` (CI `36246316081` SUCCESS; full
suite 12138 lulus `-W error`; palang bersih): (1) judul tagihan menghitung panjang
string `profil_json` — tampil "3 profil" untuk 1 profil; (2) sentinel 404 "Transaction
doesn't exist." dianggap tak dikenal sehingga retry create tidak pernah terjadi — kini
`tanpa_transaksi` fail-closed + retry create ber-kunci idempoten KANONIS invoice (replay
aman menurut kontrak Midtrans, tanpa charge kedua); (3) copy "Kode pembayaran
sebelumnya tidak lagi berlaku" menyesatkan saat tidak ada kode yang pernah diterbitkan
— pesan netral baru. Deployment fix menunggu cutover keenam setelah pemilik mengaktifkan
QRIS di dashboard Midtrans.

Terbuka dan menunggu aksi pengguna: (1) aktivasi kanal QRIS di dashboard Midtrans
merchant M822252555 (tanpa itu create selalu ditolak 402); (2) cutover keenam membawa
fix `23728db`; (3) ulangi uji pembayaran lalu verifikasi receipt+grant agregat oleh
agent. Sinkron enrollment registrasi publik sudah ter-wire dengan `CUTOFF_AKTIVASI =
None` (default OFF) — pengaktifan sinkron menunggu keputusan pembukaan publik.
`penegakan` tanpa keputusan terpisah.

## Snapshot sebelumnya — 22 September 2026

Pisahkan source, artefak CI, dan produksi; bagian bertanggal lebih lama di bawah
adalah histori, bukan perintah menjalankan ulang cutover.

- Kandidat kode `7ac63da51046b6523ac57e520ed83109c4202ce4` dan recovery
  `e206563468afb805af9612711f3c4d0f9ec81539` lolos
  [run CI 35668660016](https://github.com/clarinovist/jagomat/actions/runs/35668660016):
  **11.429 tes kandidat, 11.425 tes recovery**, build/probe kedua image dan uji pair.
  Perbaikan kalender dijelaskan di [kontrak WIB](domain-clock-release.md).
- Manifest run tersebut: `compatible=true`, `pair_verified=true`, `mode=migrasi`,
  `requires_controlled_migration=true`, **`siap_pasang=false`**. Job `pasang` dilewati.
  Pin/mode aktual tetap bersumber dari `scripts/release-metadata.json` dan workflow,
  bukan menyalin digest atau status dari dokumen historis.
- Snapshot SSH read-only setelah CI tersebut: container `osn-mesin` masih
  **`18bb974684cc0c4cc843b0c6810ef90b4af5d50d` running/healthy**; smoke anonim
  `/` 200, `/akun` 401, `/murid/` 303 ke `/masuk` lulus. Perbaikan kalender,
  penilaian, dan variasi soal belum dinyatakan live.
- Tidak ada backup CURRENT/rehearsal baru atau perubahan policy host dalam tugas
  koreksi CI/dokumentasi ini. Kekurangan penutupan recovery pada snapshot operasi
  berikut tetap belum ditutup oleh keberhasilan build. Verifikasi ulang sebelum
  pemasangan; jangan mengulang migrasi pilot untuk memperbaiki catatan historis.

### Izin operasi dan palang teknis

Push, deploy, SSH, dan migrasi rutin dalam scope mengikuti
izin tetap workspace, tanpa meminta izin
ulang per koneksi. Kata **approval** pada protokol deploy di dokumen ini berarti
artefak teknis root-controlled yang terikat digest/TTL/preflight; izin tetap tidak
membuat artefak itu sah tanpa bukti prasyarat. Gate yang gagal tetap menahan rilis.
Restore data, penghapusan/destruksi, pelemahan keamanan, atau perubahan di luar
scope tetap memerlukan keputusan spesifik. Perubahan gate/policy tidak dilakukan
hanya untuk membuat pemasangan lolos.

## Koreksi operasi pilot — snapshot 21 September 2026, 08.26 UTC

**Pembaruan terbatas 21 September 2026, 09.05 UTC:** setelah approval baru,
image B exact di bawah berhasil di-pull ulang dan digest/revision/image ID cocok.
Container C/start time/health serta hash Caddy, cron, deployer dan policy tetap.
Ini memulihkan ketersediaan image, **bukan** menjalankan fallback atau menutup gap
backup CURRENT/rehearsal. Penyebab penghapusan historis belum teridentifikasi;
policy/cleanup host tidak diubah. Detail historis berikut tetap dipertahankan.

Bagian prosedur di bawah adalah persyaratan, bukan bukti bahwa operasi terdahulu
memenuhinya. Pilot **sudah live**; jangan mengulang rollout/cutover untuk menutup
catatan. Pemeriksaan read-only menemukan container revision
`18bb974684cc0c4cc843b0c6810ef90b4af5d50d` healthy, image exact C
`sha256:079adc5a9823d3fa70732a5b82d1a8c56a9fc7bb563270b35a5796b19408c500`,
admin5/Pendamping4/AI2/transient2 serta metadata pilot lengkap, integrity/FK lulus,
dan smoke publik 200/401/303. Ini snapshot waktu pemeriksaan, bukan jaminan live
selamanya atau bukti alur pilot/receipt berdata; tabel pilot dan receipt admin
masih kosong pada inspeksi.

[CI exact pair run 35569317083](https://github.com/clarinovist/jagomat/actions/runs/35569317083)
lulus: kandidat 11.368/recovery 11.344 tes, kedua image/probe/pair; deploy skipped.
Ada warning deprecation artifact/Node20 dan notice ubuntu-latest. Manifest tetap
`mode=migrasi`, `pair_verified=true`, `requires_controlled_migration=true`,
`siap_pasang=false`; tidak diubah menjadi izin rutin.

**Penutupan recovery belum lengkap:**

- Backup awal hanya empat DB, dibuat melalui `shutil.copy2` ketika container
  berhenti; **auth `sandi.json` tidak tercakup**, bukan SQLite backup API/bundle
  kanonis. Salinan privat luar Git baru hash-terverifikasi pada sesi post-live.
  Jangan menggabungkan auth current ke backup itu sebagai snapshot pramigrasi.
- Migrasi produksi mendahului verifikasi salinan lokal dan rehearsal lengkap.
  Rehearsal historis hanya `database.siapkan(latihan.db)` C2×/B2×, bukan pembuktian
  admin4→5/revisi/receipt lintas DB+auth. Preservasi tabel/baris lama empat DB kini
  terverifikasi read-only, tetapi tidak menghapus penyimpangan urutan tersebut.
- Backup **CURRENT lengkap** belum dibuat pada sesi penutupan. Bundle kanonis
  adalah empat DB+sandi.json; sesi login dan transient memang dikecualikan.
- Image B exact dari run yang sama
  `sha256:d280f80c7434998e69eb715d3ee3cc57f96460d272c15ae51066a903b9110faf`
  tersedia pukul 08.17 UTC, lalu event Docker mencatat untag/delete 08.20.41 UTC. Penyebab
  belum teridentifikasi; rehearsal ditahan, tidak pull/deploy/restart otomatis.
  Bukti CI B tetap sah, tetapi B tidak tersedia lokal pada pemeriksaan berikutnya.
- Maintenance historis mengganti seluruh Caddyfile dengan komentar, bukan blok
  Jagomat 503 terarah; ada potensi dampak lintas layanan, besarnya tidak diukur.
  Caddy/cron kembali ke hash awal. Container lama telah dihapus saat swap, bukan
  retained. Fallback hanya B compatible, bukan binary lama atau restore DB otomatis.
- **Policy host masih `enabled=true` dengan tuple lama** (deployer `2afe564e`,
  kontrak `a65060`, recovery `e38e2e`). Deployer kini `b7eb3ff1` dan kontrak pilot
  `0cf42d`; mismatch menahan preflight rutin, berbeda dari `enabled=false` eksplisit.
  Job pasang literal false juga berbeda dari pencabutan izin host.

Bukti historis tidak dihapus; artefak koreksi lokal terpisah di
`docs/plan/pilot-postlive-evidence-20260921-0817Z/`. Backup privat tidak masuk Git.
Operasi lanjutan dalam scope mengikuti izin tetap dan preflight teknis di atas.
Restore/destruksi atau perubahan policy/cleanup di luar scope tetap memerlukan
keputusan spesifik. Tidak ada klaim “blocker0” hanya karena halaman publik sehat.

## Riwayat migrasi pilot awal (21 September 2026)

Pada tahap ini kandidat C memakai **migrasi**, bukan izin deploy rutin. Recovery B
`175d8fb2d340c0c56d2f0ace5b6a1145792b8097` memahami admin5/profil/konteks/pilot;
build-only B sukses run35558003458. Fingerprint persistensi B:
`0cf42df6d86263c56f03547e8179eca750e23d3dd26c45cde11201bb2043ce53`.
Ini baseline, bukan bukti C sudah live. Delta C: materi terbimbing mengikuti
intervensi fokus sebelum event sesi dibuat, bukan pendekatan terbaru. Persistensi
B/C tetap sama; sesi campuran v2 nonaktif.

Job `pasang` tetap literal `if: ${{ false }}`. Full test, build/probe dan uji pair
wajib; hasil migrasi yang lolos: `compatible=true`, `pair_verified=true`,
`requires_controlled_migration=true`, **`siap_pasang=false`**. Jangan memaksa true.
Digest B/C wajib dari run CI pasangan yang sama, bukan digest B terdahulu.

Probe isian/PG tetap. `learning_pair_checks=8` berarti delapan kelompok assertion
wajib sebelum marker sukses, bukan jumlah test atau attestasi operator:
1. Migrasi ulang/preservasi ID, isi tabel, tanggal sesi, soal dan arsip konteks.
2. Kelas sekolah/revisi terpisah dari profil parameter.
3. Empat sumber konfirmasi tawaran balik, kontrak dan variasi tervalidasi.
4. Status langsung/kisi terbukti, balik belum dinilai; tuntutan tidak disatukan.
5. Recovery menyelesaikan draft dan replay konfirmasi identik tanpa duplikasi.
6. Pemilik asing ditolak tanpa efek; arsip immutable serta FK/integrity utuh.
7. Receipt admin5 sah setelah crash: replay dua kali, revisi/jurnal/receipt tetap;
   receipt rusak pada fixture terpisah ditolak.
8. Fokus snapshot dilanjutkan recovery; pencabutan sumber menahan alur; pemulihan
   wajib persetujuan, retry idempoten dan histori tidak dihapus.

Proof terikat revision DAN digest kedua image. Field hilang, tipe/nilai salah
menolak rilis. Tes probe nyata memakai C dan arsip B, plus mutation. Image pair CI
dan rehearsal backup privat tetap wajib, bukan digantikan fingerprint/test lokal.

Cutover hanya satu kali: backup quiescent no-prune, salinan lokal terverifikasi,
rehearsal C2×/B2×, migrasi aditif, approval exact pair TTL≤900detik. Sesudah migrasi
hanya B kompatibel; tidak downgrade/restore DB otomatis atau start binary lama.
Job auto-deploy CI tertahan literal false. Policy host bukan disabled: snapshot
post-live di atas masih enabled=true dengan tuple lama yang tidak cocok.
Status live dan kelengkapan recovery dilaporkan terpisah.

### Probe kandidat admin5 dan recovery historis

Deployer source kini mensyaratkan **admin5, Pendamping4, AI2, transient2** beserta
metadata `profil_belajar`, receipt `operasi_admin_profil`, tabel/trigger konteks,
serta seluruh tabel, kolom inti dan trigger immutable/sumber pilot.
Marker probe menjadi `OSN_IMAGE_ADMIN5_AI2_OK` / `OSN_SCHEMA_ADMIN5_AI2_OK`.
`schema_target=4` pada approval/policy tetap menunjuk kontrak Pendamping existing,
bukan versi admin; menaikkan angka itu tidak mengaktifkan dukungan admin5.
Readiness hanya membaca metadata schema/registry dengan SQLite `mode=ro` dan
`query_only`; tidak mengimpor aplikasi atau memigrasikan data keluarga.

Verifier CI mengirim probe tambahan dari `scripts/release_profile_probe.py` lewat
stdin (tanpa mount source host): migrasi admin4→5 berulang/preservasi, commit/replay
receipt kelas, konflik revisi, histori/konteks tetap, arsip immutable/hilang dan
receipt rusak. Kandidat wajib melaporkan `profil_checks=6`, `admin_schema=5` setelah
pemeriksaan selesai. Recovery lama dalam allow-list `RECOVERY_TANPA_PROFIL`
diuji sesuai kontrak historisnya: `profil_checks=0`, `admin_schema=null`; itu
**tidak** membuktikan dukungan admin5. Pin aktif `e206563` tidak termasuk pengecualian
tersebut: ia wajib `profil_checks=6`, `admin_schema=5`, sama seperti kandidat.

Artefak deployer VPS tetap satu berkas mandiri. Source saja tidak memasang
`/usr/local/bin/osn-deploy` atau memperbarui policy/approval. Operasi pilot kemudian
memasang hash `b7eb3ff1`; policy lama tetap, sebagaimana snapshot koreksi di atas.
Kedua jalur run utama/rollback tetap utuh; semua preflight kontrak, izin dan digest tetap wajib.

## Riwayat kandidat migrasi PG (16 September 2026)

Metadata pada tahap tersebut mematok baseline recovery PG
`e38e2e150c514c54db5470820561e69654c699bf`, kontrak persistensi
`a65060bc3ae65e4c78011499137508f6a873a6d19b0f77395efa0a7936424acf`, mode
**migrasi**, dan `pasang: if false`. Baseline tersebut telah lolos build-only
[run 35106204469](https://github.com/clarinovist/osn-mesin-latihan/actions/runs/35106204469).
Kandidat meniadakan overlay toolbar pada PG agar opsi bawah tidak tertutup;
recovery mempertahankan tampilan sebelumnya dengan persistensi yang sama.

Uji pasangan migrasi/rutin wajib mencakup isian **dan PG**: opsi 3/4/5, draft yang
dilanjutkan recovery, arsip/konfirmasi immutable, revisi tab, dan penolakan opt-in
pemetaan. Bukti tanpa `pilihan_pair_checks=8` ditolak. Pin sendiri bukan bukti live;
cutover tetap backup/rehearsal/migrasi `deploy-v2` exact digest yang lolos CI.
Auto-deploy permanen tidak diaktifkan oleh perubahan ini.

## Riwayat baseline pengiriman (15 September 2026)

Pada rilis pengiriman sebelumnya, metadata menetapkan baseline
recovery B `0ee93109f7950fb6fd86ae93fb63ffbd69bcb10c` dan kontrak
`18bbd4f57675cf28900a39c96f8af13cee785ce74d5f6198529b7760bd266b4d`.
Anchor ini cocok antara probe source B dan manifest image CI B
[run 34988722784](https://github.com/clarinovist/osn-mesin-latihan/actions/runs/34988722784).
Run B selesai sukses: seluruh test kandidat/recovery dan build/probe image lulus,
job pasang dilewati sesuai mode persiapan. Image B yang diperiksa mempunyai digest
`sha256:6e5d101ed69012c48dcf27f94f2a98b8d2c0b732b9cf6ebe7a582e389187162f`.
Build recovery berikutnya boleh menghasilkan digest berbeda; wajib diverifikasi
lagi dan memakai digest output build pasangan C/B yang sama, bukan meminjam bukti B.

Job `pasang` tetap **`if: ${{ false }}` secara literal**. Push/main maupun dispatch
dan `OSN_DEPLOY_RUTIN_SIAP=1` tidak dapat mengaktifkannya. Semua test kandidat dan
recovery serta build/probe kedua image tetap dijalankan. Pada mode migrasi,
**kontrak kandidat wajib identik dengan B dan uji lintas image wajib lulus**.
Pin source ini belum membuktikan image pasangan C/B atau deployment produksi.
Cutover tetap menunggu pasangan exact, backup/rehearsal, dan persetujuan spesifik.

Pada tahap persiapan B sebelumnya, mismatch terhadap recovery historis33e241
tercatat jujur (`compatible=false`, `pair_verified=false`, `siap_pasang=false`).
Tidak ada klaim recovery historis cocok dengan schema baru.

## Halaman galat Caddy (503 tertahan, 502/504)

Halaman statis menggantikan respon kosong Caddy: `503.html` saat situs ditahan rilis, dan `502.html` (juga untuk 504) saat app mati di luar tahan. Keduanya dibuat oleh `scripts/halaman_galat.py` ke `scripts/halaman_galat/`; `python3 scripts/halaman_galat.py --periksa` memastikan berkas yang di-commit sama dengan hasil generator. Snippet `scripts/halaman_galat/caddy-handle-errors.caddy` ditempel di dalam blok `jagomat.id`.

Pemasangan adalah langkah satu kali **di antara rilis, bukan di dalam rilis**: `buka` dan reopen membandingkan hash Caddy, jadi mengubah Caddyfile di tengah hold merusak pemulihan. Perlu izin pemilik. Di VPS, sebagai root:

1. Salin `503.html` dan `502.html` ke `/opt/osn/halaman-galat/` (folder `root:root` 0755, berkas `root:root` 0644).
2. Cadangkan `/etc/caddy/Caddyfile` ke berkas bertanggal.
3. Tempel isi `caddy-handle-errors.caddy` di dalam blok `jagomat.id` (indentasi tab), lalu `caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile`.
4. `systemctl reload caddy`, lalu `curl -sI https://jagomat.id/` harus tetap 200.
5. Pada hold rilis berikutnya, `curl -sI https://jagomat.id/` harus 503 dengan `Retry-After: 60` dan `Cache-Control: no-store`. Di luar hold, app mati harus memberi halaman 502/504, bukan body kosong.

Asumsi Caddy v2.11.4 yang **belum diverifikasi** (cek saat pemasangan lewat `caddy validate` dan respon `curl`): `handle_errors` dengan daftar status (`503`, lalu `502 504`); `file_server { status ... }` dengan placeholder `{err.status_code}`; `header` di dalam rute error; direktif `error 503` yang dipakai hold. Juga cek bahwa respon 503 dari app sendiri (halaman yang memang mengembalikan 503) tidak tertimpa halaman statis. Caddy tidak terpasang di Mac, jadi validasi hanya bisa dilakukan di VPS.

`scripts/tahan_akses.py` memilih otomatis: bila Caddyfile memuat penanda `# jagomat-halaman-galat v1`, proxy diganti `error 503`; tanpa penanda tetap respon 503 lama. Rollback: pulihkan Caddyfile cadangan, `caddy validate`, `systemctl reload caddy`; hold berikutnya kembali ke respon lama otomatis. Rollback juga hanya di antara rilis.

**Untuk pemilik kit rilis berikutnya:** kit `operations.py` punya `HOLD` sendiri dan menulis `caddy.held` di fungsi tahan. Kit juga membawa salinan `tahan_akses.py` sendiri; salin ulang dari `scripts/`, kalau tidak hold lewat kit tetap memakai respon lama. Kit harus memakai aturan yang sama (penanda → `\terror 503`, selain itu `HOLD` lama), dan `uji_kit` wajib menguji kedua cabang.

## Kontrak mode dan bootstrap

`scripts/release_metadata.py` memvalidasi konfigurasi JSON tertutup, pin workflow,
gate pasang, identitas image, dan fingerprint dari **PROBE_KONTRAK yang sama dengan
deployer** terhadap anchor B yang sudah terukur.

| Mode | Kontrak pasangan | Job pasang rutin | Manifest |
|---|---|---|---|
| `persiapan` | Diukur; mismatch tidak disamarkan | Literal false | `siap_pasang=false`, `pair_verified=false`, kompatibilitas sebenarnya |
| `migrasi` | Wajib identik dan uji lintas image lulus | Literal false | Pasangan teruji, `requires_controlled_migration=true`, belum izin rutin |
| `rutin` | Wajib identik dan uji lintas image lulus | Memerlukan readiness output **dan** variable exact1 **dan** main | Tetap menjalani preflight policy/current VPS |

Mode CI saat ini tetap `migrasi` (auto-pasang mati). Pemasangan rutin manual lewat `scripts/rilis_rutin.py` memakai manifest
yang sama dan hanya mensyaratkan `compatible` + `pair_verified`; policy host dan deployer yang menegakkan sisanya.

Mode hilang/tidak dikenal/duplikat ditolak, bukan default ke rutin. Manifest hanya
terbit setelah identitas revision/digest dan fingerprint kedua image diverifikasi.
Pada migrasi/rutin, `verify_submission_pair.py` terlebih dahulu menguji kandidat
menulis pengiriman/tinjauan sintetis lalu recovery membaca/menulis dengan arsip dan
palang bukti tetap. Bukti pair terikat **revision dan digest exact kedua image**;
rebuild revision yang sama tidak boleh meminjam bukti image lain. Bukti hilang,
invalid, atau pair gagal menahan penerbitan manifest/upload/deploy.

Manifest mencatat candidate/recovery revision, digest, contract, mode, kompatibilitas,
`pair_verified`, `siap_pasang`, dan kebutuhan migrasi terkontrol. Boolean diturunkan
oleh helper, bukan input dispatch. Manifest lama tidak ditimpa/dipakai ulang.
`siap_pasang` hanya eligibility CI rutin; **bukan approval migrasi atau izin mengubah
policy VPS**. Equality preflight deployer tetap berlaku pada rutin dan `deploy-v2`.

Urutan bootstrap:
1. Freeze baseline B yang fungsional penuh dan aman untuk schema baru. Review,
   scoped test, kompilasi, dan palang lokal; full suite/build lewat CI sesuai
   kebijakan resource. Commit/push B hanya oleh koordinator.
2. Setelah CI dan image B terverifikasi, kandidat C mematok SHA B dan fingerprint
   terukurnya. B dan C punya persistensi sama, dengan delta aplikasi nyata yang
   menyediakan recovery bermakna; bukan beda label/cosmetic untuk dua digest.
3. Mode migrasi tetap literal false untuk auto-routine. Kedua image, schema upgrade,
   dan uji pair harus lulus. Jalankan cutover `deploy-v2` dengan approval exact pair,
   backup/drain/rehearsal dan recovery sesuai runbook di bawah.
4. Setelah current sehat dan policy terverifikasi, pengaktifan mode/gate rutin
   adalah perubahan tersendiri yang direview. Jangan mengaktifkan variable saja.

Pada koreksi kalender 22 September, bug pada recovery lama menahan build B jika
pipeline lama dijalankan apa adanya. B dibekukan sebagai commit immutable setelah
regresi lokal, lalu **seluruh suite serta image B dan C diuji bersama pada run final
yang sama**. Tidak ada klaim image B pernah lolos run terpisah. Semua gate kandidat,
recovery, probe dan pair tetap wajib; rincian/buktinya ada di [kontrak WIB](domain-clock-release.md).

Suite recovery B membaca mode/pin historis dari source B sendiri; itu bukan
izin menggunakan recovery historis33e241 untuk schema baru. Seluruh pengujian
aplikasi tetap berjalan; mode persiapan bukan skip test atau pelemahan probe.

Bagian berikut merekam kontrak dan prosedur rutin/migrasi existing. Deskripsi
eligibility rutin berlaku **setelah** aktivasi mode rutin; mode source sekarang
masih migrasi dengan job pasang tertutup.

Status inspeksi **13 September 2026 sekitar 09.50 WIB**: produksi masih sehat
di revision `4d5618d5fbb162f72c9a88397976c353ee62b88e`. Deploy kandidat
`90c1aa128c2d124e4056c5f99a1407729fcd55fa` ditolak pada preflight karena
menambah kontrak persistensi `ai-control.db`; container lama tidak disentuh.
Repository variable deploy rutin sudah dinonaktifkan selama rollout terkontrol.
Snapshot ini bukan jaminan keadaan live setelah tanggal tersebut.
Panduan CLAUDE.md, [kontrak runtime](pendamping-runtime.md), dan
izin operasi produksi tetap berlaku. Data keluarga/credential tidak masuk repo.

## Mengapa rilis ini perlu pengaman

Inspeksi read-only 12 September 2026 menemukan image produksi revision
`7830b6d3eff11b7a5df41d84260b9b65cd7823ef`, manifest digest
`sha256:0129ea4779dd455c900c16435a4e772a342df53d6be836d3813ebe46db302569`.
Pendamping memakai schema v3. Commit `be4ab003f926382238ea9e7153f063b9c50e9e75`
menambah schema v4 dan catatan eksekusi di DB belajar; binary v3 menolak v4.
Ini snapshot inspeksi, bukan jaminan keadaan live setelah tanggal tersebut.

Deployer lama kembali ke image sebelumnya dan hanya memeriksa halaman publik.
Kegagalan `docker run` langsung dapat keluar sebelum bagian rollback. Karena
itu, keberhasilan uji UI tidak mengizinkan mengganti container tanpa recovery
kompatibel. Menurunkan user_version atau menghapus catatan eksekusi bukan solusi.

## Jalur CI yang dijaga

Workflow **CI Hybrid** selalu diawali `periksa`: palang repo, klasifikasi dokumen,
test kontrak CI, dan kompilasi. Setelah itu event menentukan scope:

1. **Push `main`:** dokumen allow-list berhenti setelah pemeriksaan awal. Push kode
   menjalankan satu job `uji_cepat` yang berisi smoke tetap (auth, database,
   diagnosis, generator, reducer siklus, palang murid, dispatch web), berkas test
   yang berubah, `test_<modul>*`, serta test reverse-import transitif yang sesuai
   delta. Push tidak
   membangun image, tidak mengetes recovery, dan bukan bukti kelayakan rilis.
2. **Schedule Senin 03.00 WIB:** empat shard `uji_kandidat` menjalankan seluruh
   test kandidat pada runner Ubuntu/Python 3.12 terisolasi. Job agregat `uji`
   membuktikan revision/koleksi sama, pembagian hash tepat, dan setiap nodeid lulus
   tepat sekali termasuk setup/call/teardown. Artifact manifest berisi identitas
   test sintetis dan status, bukan data keluarga, dan disimpan tujuh hari. Audit
   mingguan tidak menjalankan recovery atau build image.
3. **Dispatch manual:** menjalankan full kandidat di atas plus empat shard
   `uji_recovery` dari full SHA pinned dalam cwd terpisah, canary lokasi import,
   lalu `bangun`. Build/publish candidate serta recovery berdasarkan digest output
   run yang sama, probe kedua image, uji pasangan exact, dan terbitkan manifest.
   Dispatch pada SHA target ini adalah gate rilis; hasil schedule lama tidak dapat
   menggantikannya.
4. **Pasang saat mode rutin:** hanya setelah build/readiness pada gate rilis jika
   output `siap_pasang` persis `true`, variable `OSN_DEPLOY_RUTIN_SIAP` persis `1`,
   dan ref `main`. Pada mode migrasi sekarang job tetap literal false, termasuk
   dispatch. CI memanggil `deploy-rutin-v1 <candidate-digest> <recovery-digest>`
   hanya bila seluruh syarat mode rutin kelak diaktifkan melalui review terpisah.

Test dalam tiap shard tetap serial agar server HTTP tidak berkompetisi socket;
`--durations=20` mencatat fase lambat. Push baru membatalkan push lama pada ref yang
sama, sementara schedule dan dispatch berbagi antrean release dan tidak dibatalkan.
**Status CI** menolak kombinasi event/job, pembatalan, atau skip yang tidak sah.
Detail seleksi dan cara menjalankan dispatch: [CI hybrid](ci-selective.md).

Paralelisme antar-runner memperpendek waktu tunggu, bukan menit komputasi. Penghematan
utama berasal dari memindahkan delapan runner suite dan build pasangan image keluar
dari setiap push. Tidak ada cache hasil test atau `xdist` dalam satu runner.

Publikasi tidak mengganti `latest`. Identitas kedua image selalu digest output
build yang sama dengan verifikasi dan artifact manifest, bukan tag berubah.
Recovery revision tetap pinned; rebuild revision itu boleh menghasilkan digest
baru, tetapi harus lolos seluruh verifikasi image dan kontrak policy VPS.
Variable diaktifkan sesudah job skip tidak otomatis melanjutkan job tersebut.

Smoke memakai `scripts/smoke_public.py`: request anonim tanpa proxy/redirect/
cookie/body, User-Agent eksplisit `curl/8.7.1` yang lolos inspeksi edge. Python UA
bawaan mendapat 403 saat inspeksi walau curl 200/401/303; tidak menganggap 403 sukses.
Redirect murid boleh `/masuk?galat=...`, tetapi host lain/fragment/header ganda
ditolak. Smoke edge gagal membuat CI gagal, bukan otomatis restore DB.

## Deploy rutin vs migrasi

- **Rutin:** policy tetap root0600, kontrak persistensi current/candidate/recovery
  identik, current sehat dengan schema 4 sebelum swap. Tanpa migrasi baru, tidak
  membuat backup/writehold palsu, tidak menyentuh cron/proxy. Ada downtime singkat
  saat restart (terukur ±1 menit, 14 Des 2026). Dijalankan lewat `scripts/rilis_rutin.py`, yang menambah backup
  online sebelum swap. Kedua image siap dahulu; candidate gagal → recovery exact digest
  terverifikasi, tetap exit 1. Cleanup/recovery gagal → exit 2/intervensi operator.
- **Migrasi:** protokol `deploy-v2` tetap memerlukan approval sekali pakai dengan
  TTL ≤15 menit, pasangan digest exact, hash deployer, backup pasangan, writehold,
  pause maintenance dan rehearsal. Persetujuan lama consumed tidak boleh dipakai
  ulang. Tidak dilakukan otomatis hanya karena push.

Fingerprint rutin memproyeksikan AST operasi/guard persistensi dari modul
schema/startup/persistensi yang tercantum pada `PROBE_KONTRAK` di
`scripts/deploy.py`, termasuk inventaris modul baru bernama
schema/migrat/database/store. Probe network-none tidak membaca volume produksi
atau mengimpor aplikasi. Komentar, format, nama variabel lokal, pemindahan murni,
dan wrapper delegasi murni tidak mengubah fingerprint; perubahan struktur SQL,
guard, transaksi, atau state tetap mengubahnya. Proyeksi semantik yang sudah
dibuktikan identik boleh memakai ID kontrak recovery immutable yang dipetakan
secara eksplisit; ID/pin tidak diganti hanya agar gate hijau. **Fingerprint bukan
analisis semantik semua Python**: penulis data baru, kontrak JSON/provenance atau
perubahan runtime berisiko tetap memerlukan review kritis dan pair exact. Jangan
menghapus operasi dari proyeksi atau mengganti hash policy sekadar agar deploy hijau.

### Bootstrap rutin — sekali, dalam scope aktivasi yang disetujui

1. Review/gate source; commit/push mengikuti izin tetap. CI membangun/verifikasi
   pasangan image; variable tetap off. Tidak build di VPS.
2. Inspeksi ulang live/operasi saingan. Pasang `scripts/deploy.py` secara atomik
   root0755 di `/usr/local/bin/osn-deploy`, simpan versi lama secara terproteksi.
   Verifikasi hash source serta forced-command/wrapper sudo yang melewatkan tepat
   satu argumen. Binary lama tidak mengerti protokol rutin.
3. Dari image yang teruji, operator menghitung fingerprint `PROBE_KONTRAK` pada
   current/candidate/recovery tanpa mount/secret. Ketiganya harus identik.
   Buat `/opt/osn/routine-policy.json` regular root0600 satu hardlink dengan tepat
   field berikut (nilai ilustrasi **bukan policy siap pakai**):

   ```json
   {
     "enabled": true,
     "schema_target": 4,
     "deployer_sha256": "<sha256-byte-script-yang-dipasang>",
     "contract_sha256": "<fingerprint-identik-ketiga-image>",
     "recovery_revision": "bc9c973b50eb1fb04edd37df62f71ba0123f29c6"
   }
   ```

   Policy tidak ditulis oleh SSH caller/CI dan tidak memuat data keluarga.
   Policy hash mengikat deployer yang dipasang; perubahan deployer berikutnya
   memerlukan review/instalasi dan pembaruan policy, bukan auto-update root dari CI.
4. Aktifkan `OSN_DEPLOY_RUTIN_SIAP=1` **setelah izin auto-deploy**. Push main atau
   dispatch berikutnya dapat mengganti aplikasi produksi. Uji pertama dengan
   digest terverifikasi, pantau CI sampai selesai dan smoke publik. Jangan
   mengklaim tahap ini sudah selesai hanya karena source tersedia.
5. Matikan variable untuk menahan CI; set `enabled:false` pada policy untuk
   mencabut izin host di bawah lock deploy (menghentikan kelayakan baru, bukan
   membatalkan swap yang sudah berjalan). Tidak menghapus receipt/backup lama.

Recovery historis yang dipatok untuk rollout pengendali AI adalah
`33e241c18024190f41ebca1986e35af26c0397fd`, baseline pertama yang memahami
`ai-control.db`. Setiap pembaruan recovery harus diuji dan direview; label revision
sendiri bukan bukti kompatibilitas. Preflight kontrak/live readiness tetap wajib.
Deploy rutin tidak menyediakan restore data atau zero-downtime.

Pada rollout pengendali AI tersebut, jalur `deploy-v2` mensyaratkan backup DB
belajar dan Pendamping sebelum startup membuat DB AI. Backup tiga DB sesudahnya
juga merupakan inventaris historis, **bukan bundle lengkap admin5 sekarang**.
Bundle durable saat ini mencakup empat DB + auth `sandi.json`; sesi login dan
transient dikecualikan. Database riset konsumen (`riset-konsumen.db`) memiliki
retensi dan jalur backup terpisah sehingga tidak ikut bundle kampanye; readiness
memperlakukannya optional-absent sebelum rollout pertama dan exact setelah file ada,
sehingga preflight tidak menuntut file yang baru dibuat startup candidate.
Backup/restore riset memakai `research_backup.py` pada salinan di bawah write-hold. Prinsipnya dijelaskan di [runbook admin](admin-control-release.md),
tetapi langkah migrasi admin4 di sana tidak boleh dijalankan mentah pada admin5.

## Recovery berbeda dari candidate

Recovery historis rollout Pendamping v4 dibangun dari commit backend
`bc9c973b50eb1fb04edd37df62f71ba0123f29c6`: UI sebelum redesign, guard
tinjauan server, catatan eksekusi dan idempotensi tahan crash, ditambah perbaikan
penutupan transport HTTP yang sama dengan kandidat.
Recovery historis itu bukan image produksi lama, bukan perubahan konstanta
schema saja, dan bukan memilih kembali candidate yang sama ketika gagal.
**Baseline B pengiriman pada tahap itu adalah
`0ee93109f7950fb6fd86ae93fb63ffbd69bcb10c`**, yang juga memahami arsip pengiriman dan
provenance tinjauan. Pin PG `e38e2e1` dan pilot awal `175d8fb` tersebut historis;
source pada tahap kalender memakai `e206563`; pin aktif sekarang mengikuti
metadata dan snapshot terbaru di atas, bukan baseline historis pada paragraf ini.
Recovery pengendali AI33e241 dan Pendampingbc9c973 di atas merupakan histori,
bukan fallback schema pengiriman baru. Baseline B pengiriman menyediakan
seluruh kartu koreksi; kandidat C menambah navigasi antrean tinjauan server-side.
Delta navigasi tidak boleh mengubah persistensi atau guard B. Kompatibilitas
source tetap harus dibuktikan kembali pada image pasangan C/B dan recovery data
hasil kandidat sebelum meminta approval cutover.

`verify_release_image.py` menjalankan probe stdlib lewat stdin ke image digest
tertentu, non-root, filesystem read-only, tmpfs sintetis dan `--network none`.
Tidak bind-mount source host, Docker socket, atau volume produksi. Uji meliputi
startup skema Pendamping dari v4 pra-DROP ke v5 tanpa tabel tahap C (startup
ulang harus idempoten), migrasi additive dan provenance pengiriman pada data
sintetis, HTTP (termasuk `/pendamping` yang harus identik dengan jalur tak
dikenal), dan aset. Output hanya ringkasan teknis.
Lolos probe sintetis bukan pengganti rehearsal backup keluarga saat B2.

## Artefak deployer dan kontrak jalur migrasi

Deployer berada di `scripts/deploy.py` dan diuji oleh
`mesin/__tests__/test_deployer.py` serta `test_routine_deployment.py`.
Keberadaan source tidak otomatis mengizinkan instalasi atau eksekusi: artefak
terpasang harus cocok hash source yang lolos gate. Untuk **jalur migrasi B2**,
approval dibuat untuk tepat satu pasangan digest setelah backup dan write hold
benar-benar aktif. Jalur rutin memakai policy berbeda seperti dijelaskan di atas.
Kontrak yang wajib dipenuhi: forced-command/registry/path terbatas, approval
root-controlled sekali pakai dan lock sebelum perubahan container, kedua image
siap sebelum swap, konfigurasi sama pada run utama/recovery, serta health
`/akun` anonim 401 dan kesiapan schema read-only—bukan sekadar `/` 200.

- Preflight ditolak: container lama tidak disentuh.
- Rilis gagal, recovery sehat: tetap lapor kegagalan rilis, bukan sukses.
- Stop/remove/cleanup/recovery gagal: tahan pemeliharaan dan eskalasi; jangan
  membuat dua writer pada volume yang sama atau terus menghapus container.
- Tidak auto-restore DB, downgrade schema, menghapus backup, membuka write hold
  atau mengaktifkan kembali cron melalui cleanup tanpa pemeriksaan operator.

Kontrak approval dan instalasi detail harus dicocokkan dengan source final,
hash artefak, user forced-command dan permission host yang nyata. Path/boolean
approval bukan bukti backup/drain; operator hanya menerbitkannya setelah kondisi
tersebut benar-benar diverifikasi. File yang tidak memenuhi precondition wajib
menolak, bukan di-chmod/chown otomatis oleh deployer.

## B2 — urutan historis rollout Pendamping v4

Rollout v4 telah dilakukan sesuai snapshot di atas. Urutan dua DB ini disimpan
sebagai histori, **bukan prosedur siap-eksekusi untuk admin5 atau perintah mengulang
migrasi v4**. Migrasi berikutnya harus mencakup seluruh state durable saat itu
(empat DB + auth untuk admin5), bukan menyalin inventaris lama. Dalam scope operasi
yang disetujui, lengkapi runbook dan bukti preflight dengan
**digest candidate/recovery nyata, hash deployer, jendela waktu/timezone,
batas durasi/dampak, mekanisme drain, backup dan recovery**.

Urutan minimum:

1. Periksa lagi revision/config/schema dan operasi lain. Pastikan image siap
   sebelum menghentikan layanan. Tidak build di VPS.
2. Pasang deployer yang disetujui secara atomik, simpan script sebelumnya secara
   terproteksi; rollback script bukan izin menjalankan binary v3 pada DB v4.
3. Tahan ingress dan seluruh writer kedua DB, drain request in-flight serta
   pause maintenance. GET/cron juga dapat menulis. Socket count nol sesaat bukan
   bukti semua writer telah berhenti. Cron terkait yang ditemukan `17 20 * * *`;
   timezone/CRON_TZ harus dikonfirmasi sebelum menjadwalkan.
4. Buat backup **pasangan** DB pada keadaan quiescent memakai SQLite backup API,
   temp unik, `umask 077`, transfer terenkripsi ke penyimpanan lokal ignored.
   Catat cutoff/manifest pasangan; hapus hanya temp milik operasi ini.
   **Tidak prune backup lama.** `mesin/cadangkan.sh` existing memakai temp tetap
   dan prune >30 hari, jadi jangan menjalankannya apa adanya sambil mengklaim
   prosedur no-prune. Helper final perlu review dan izin sesuai efek sebenarnya.
5. Rehearsal pada turunan backup, bukan backup induk. Migrasi aktual dua kali,
   integrity/FK serta invariant lintas DB. Tanpa provider/AI atau log isi keluarga.
   Jika write hold sempat dilepas, ambil backup pasangan final baru.
6. Migrasi terkontrol saat write hold sebelum readiness v4; jangan memanggil
   migrator dari pemeriksaan yang diklaim read-only. Pasang digest candidate
   yang sama dengan approval/verifikasi; fallback hanya recovery v4 yang diuji.
7. Periksa schema/integritas/revision/digest aktual. Smoke publik kanonis:
   `https://jagomat.id/` 200, `/akun` 401 anonim, `/murid/` 303 ke `/masuk`.
   Smoke fitur memakai lingkungan sintetis terisolasi, bukan akun keluarga.
8. Buka writer dan resume cron hanya setelah keadaan aman. Recovery gagal
   berarti tetap pemeliharaan dan lapor; jangan restore backup otomatis.

Restore DB memerlukan izin pemulihan data khusus dengan pasangan/cutoff/RPO
serta potensi kehilangan data dan rekonsiliasi. Izin push tidak mencakupnya.

## Syarat sebelum `OSN_BILANGAN_SEKOLAH=1`

> Riwayat. Di kode sejak 15 Des 2026 sakelar ini dan `OSN_MATEMATIKA_AWAL` (bagian berikut) [pensiun](katalog-sakelar.md#sakelar-pensiun):
> topiknya selalu tersedia dan nilai env-nya diabaikan. Syarat pin recovery yang mengenali template tetap berlaku.

Source topik `bilangan-sekolah` (lima jenis P3–P5, manual-saja) boleh dirilis dengan flag 0:
perilaku identik dengan sebelumnya (dibuktikan baseline beku di `baseline_bilangan_sekolah.py`).
Flag 1 di produksi baru boleh setelah: (1) rentang bilangan dan malrule diulas Guru; (2) pin
recovery baru yang mengenali kelima template dan `Topik.hanya_manual` (tanpa itu `question_views`
melempar `KeyError` dan `topics.dari_sesi` jatuh diam-diam ke topik bawaan untuk sesi
`bilangan-sekolah`), dibuktikan pair exact-image yang membaca sesi dan bank topik ini;
(3) izin rilis; flag dipasang lewat `visual.conf`/`jalankan-rilis.py`, bukan registri `/admin/sakelar`.
**Status 23 Nov 2026: ketiga syarat terpenuhi dan flag 1 aktif** (lihat "Aktivasi Bilangan Sekolah" di atas).

## Syarat sebelum deploy kode `matematika-awal`

Beda dari `bilangan-sekolah` (bawaan 0), sakelar `OSN_MATEMATIKA_AWAL` bawaan **1** (keputusan pemilik
21 Nov 2026): image yang memuat kode ini langsung menawarkan topik di Latihan manual dan membuat soalnya,
tanpa flag tambahan; mematikan perlu `OSN_MATEMATIKA_AWAL=0` lewat `visual.conf`/`jalankan-rilis.py`
(bukan registri `/admin/sakelar`). Karena itu, SEBELUM izin deploy: (1) Mutia mengulas rentang angka, malrule,
dan fakta bangun datar (`bandingkan_ciri_bangun` memakai definisi inklusif dengan nama berkualifikasi);
(2) pin recovery baru yang mengenali 19 template (`kenali_bentuk`, `ukur_satuan_tak_baku`,
`baca_diagram_gambar`, `bilang_benda_awal`, `tambah_kurang_20`, `pola_posisi`, `pecahan_setengah`,
`waktu_berat_awal`, `turus_gambar_awal`, `tambah_kurang_100`, `ukur_konversi_awal`, `unsur_bangun_datar`,
`pecahan_senilai_desimal`, `luas_petak_volume_kubus`, `ciri_komposisi_bangun`, `bandingkan_ciri_bangun`,
`keliling_gabungan`, `peluang_dasar`, `pecahan_bilangan_asli_desimal`, `pecahan_campur_awal`, `kenali_bangun_awal`, `baca_jam_awal`, `ukur_sudut_awal`, `tampak_kubus_awal`, `piktogram_lima_awal`) dan `Topik.hanya_manual`, dibuktikan pair
exact-image yang membaca sesi dan bank topik ini (tanpa itu rollback gagal membaca bank baru dan
`topics.dari_sesi` jatuh diam-diam ke topik bawaan); (3) izin rilis terpisah. Halaman live
`jagomat.id/admin/kurikulum` baru berubah setelah push, deploy, dan pemasangan (40 ada, 0 sebagian,
0 belum di kode lokal).
K1 B4, K1 B7, K1 B8, K2 B3, K2 B6, K2 B8, K5 B6, K5 B8, dan K6 B3 "ada" mengandaikan flag `OSN_VISUAL_KELUARGA` memuat `matematika-awal` (descriptor `adegan_awal` v1 = skema
baru; reader/recovery lama menolaknya, jadi flag itu menunggu pin recovery yang membaca skema + matriks rollback,
dan 29 ikon `aset/ikon-*-v1.webp` ikut image). Tanpa flag soalnya tetap teks. `/opt/osn/visual.conf` tidak diubah. Ulasan Mutia juga mencakup fakta jenis gelombang 1 (`unsur_bangun_datar`,
`ciri_komposisi_bangun`: pilihan nama bangun berkualifikasi; `keliling_gabungan`: bangun L dan gabungan;
`luas_petak_volume_kubus`: soal teks tersusun baris, kolom, lapis). K3 B5 dan K4 B6 kini "ada":
tiap template pelatih `statistika` (`tabel_turus`, `piktogram`, `diagram_batang_garis`) `wajib_visual` di
inventaris dan dipetakan proyektor statistika, dan render dengan flag memberi satu `<svg>` dan
`status_visual=siap`. Flag visual menyala di produksi per `/opt/osn/visual.conf` (dibaca read-only 21 Nov 2026, berkas bertanggal 19 Nov): `OSN_VISUAL_KELUARGA=statistika,geometri-datar,geometri-ruang,pengukuran,kombinatorik,pola-bilangan`. Keterbatasan: status "ada" kedua bab ini bergantung pada flag visual menyala; tanpa flag soalnya berupa teks (tes `test_bab_data_ada_bergantung_pada_flag_visual_soal_tanpa_flag_berupa_teks`).

## Latihan Lomba (sakelar `OSN_LOMBA`)

Fitur segmen khusus; mati secara bawaan dan dinyalakan Pemilik dari `/admin/sakelar` (tidak perlu mengubah env atau restart).
- **Migrasi `sakelar.db`**: tabel `sakelar` punya `CHECK` daftar nama. Perubahan sakelar pertama sesudah rilis ini membangun ulang tabel dengan daftar lima nama dalam SATU transaksi
  (baris, revisi, dan audit disalin apa adanya; baris rusak ikut disalin). `VERSI_SKEMA` tetap 1, jadi **rollback kode aman**: kode lama masih membaca dan menulis DB yang sudah diperlebar. Membaca tidak pernah memigrasi.
- **Sebelum rilis**: salin `/data/sakelar.db` (tabelnya ikut cadangan opsional operasional; salinan manual tetap dianjurkan sebelum perubahan sakelar pertama).
- **Tabel baru** `lomba_sesi`, `lomba_soal`, `lomba_jawaban` ditambahkan aditif ke `latihan.db` saat `siapkan` (tanpa kenaikan versi, ikut cadangan, ikut terhapus saat penghapusan keluarga).
- **Menyalakan**: setelah rilis, pastikan akun murid anak terhubung ke data siswa, lalu nyalakan sakelar di admin. Menyalakan/mematikan tidak mengubah data; mati = semua alamat `/murid/lomba`, `/anak/<id>/lomba` kembali 404.
- Tanpa uji.jagomat.id (keputusan Pemilik); izin push dan deploy tetap diminta terpisah, dan CI hijau bukan bukti deployment.

## Pelaporan jujur

Source teruji, image terverifikasi, pemasangan live, dan auto-deploy aktif adalah
empat klaim berbeda. Job skip karena variable belum aktif harus dilaporkan
tertahan bootstrap. Policy ditolak sebelum swap tidak berarti aplikasi baru
terpasang. Recovery sehat tetap kegagalan rilis. Tidak ada klaim deployment hanya
karena push/build berhasil; inspeksi digest aktual dan smoke tetap diperlukan.
