# Panel layanan dan KPI — kontrak dan histori

**Status 22 Oktober 2026:** panel telah diintegrasikan, diredesain dan tercakup
[rilis terbaru](production-release.md). Runtime/callback/checkout v1 sudah ada;
skema admin9 dan sensor/policy telah diverifikasi. Launch paket v2 dan KPI
eksperimen lama tidak otomatis aktif. Bagian admin7 berikut merekam checkpoint
awal; gunakan [status proyek](status-proyek.md) untuk pekerjaan tersisa.

**Target baru 27 September 2026:** panel layanan akan mengikuti
[paket Jago/Jago Pro v2](subscription-packages.md). Perlu menampilkan versi kontrak,
paket, periode, promo terpakai, trial, kuota AI bersama, nominal/tanggal invoice dan
permintaan refund tahunan7hari secara terpisah. Panel v1 tidak boleh menafsirkan
invoice lama dengan harga baru. Refund harus melalui bukti/jurnal dan pencabutan hak
invoice terkait, bukan tombol 'lunas' atau edit ledger. Belum diklaim terintegrasi.

## Sensor perbaikan — tambahan 18 Oktober 2026

[Sensor internal](sensor-perbaikan.md) memakai namespace/consent terpisah untuk
keluarga lama dan baru, termasuk opsi turunan hasil/chat. KPI v1 dan notice di bawah
tetap hanya berlaku bagi eksperimen lama. Penambahan ini tidak memperluas izin lama,
tidak menyalin teks/jawaban mentah, dan tidak mengaktifkan cohort secara otomatis.

## Empat bagian

- **Langganan**: pencarian keluarga enrolled (nama dicari lewat POST, hasil
  berpaginasi tanpa nama di URL), masa coba/grant, cakupan dan sisa promo, invoice
  serta receipt. Pembayaran dan akses ditampilkan terpisah. Query provider hanya
  lewat POST cookie admin+reauth+token signed, intent existing, order sama,
  pemeriksaan owner/principal sebelum-sesudah jaringan, journal dan deduplikasi;
  jam penyelesaian dipakai setelah network agar settlement terlambat dinilai benar.
  Runtime produksi kini mempunyai adapter/callback dan checkout v1; readiness serta
  tahap tetap fail-closed. Ini bukan UI paket v2 lengkap atau bukti pembayaran berhasil.
  Jangan menafsirkan ledger v1 dengan harga v2; lihat [kontrak pembayaran](pembayaran-produksi.md).
  Akun yang sudah memakai paket v2 tampil baca-saja: catatan v1 tetap terlihat, status akses v1 tidak dihitung,
  dan tombol periksa/tutup tagihan tidak ditawarkan.
- **Perlu ditangani**: halaman antrean berpaginasi untuk journal admin, pemeriksaan
  pembayaran, invoice bermasalah. Tautan menuju sumber. Operasi admin lama yang
  tidak mempunyai perintah/receipt lengkap tetap memerlukan operator teknis;
  panel tidak mengarang perintah recovery atau memaksa sukses.
- **Operasional**: kesiapan DB/config, AI efektif, jumlah kegagalan/tak pasti 24 jam,
  dan validitas bundle backup bila operator menyediakan referensi lokal tepercaya.
  Tidak ada SSH/Docker/provider saat GET. Default backup belum terverifikasi;
  keberadaan panel bukan jadwal backup/off-site/rehearsal. Tidak ada tombol restore.
- **KPI Uji Coba**: halaman dimatikan (plan matikan-kpi-dan-ai, Fase 4 butir 1–2). Menu dan input biaya bulanan
  sudah dihapus; `POST /admin/layanan/biaya` dan `/admin/layanan/eksperimen` kini 404 sama dengan jalur tak dikenal.
  `/admin?section=kpi` hanya menampilkan dasbor sensor sampai tempat dasbor itu diputuskan. Tabel `kpi_*` belum dibuang;
  pembuangannya lewat migrasi resmi.

## Consent, koleksi, dan recovery

Pengumpulan KPI dimatikan di kode (plan matikan-kpi-dan-ai, Fase 4 butir 1): tidak ada form consent saat
daftar, tidak ada pencatatan aktivitas atau survei, dan `KPI_KOLEKSI_SIAP` tidak lagi dibaca. Yang masih
berlaku:

- Pencabutan oleh keluarga (`POST /analitik/cabut`, panel Akun bila mapping masih ada) menghapus mapping,
  event, dan survei aktif secara atomik; data belajar dan billing tidak berubah.
- Retensi (`admin_maintenance` memanggil `product_analytics_store.retensi`) dan penghapusan keluarga
  (`family_deletion`) tetap menghapus baris `kpi_*` selama tabelnya masih ada.
- Batas simpan: detail maksimum 90 hari sejak enrollment; agregat kelompok tanpa mapping maksimum 12 bulan
  kalender setelah rekrutmen. Kartu setelah retensi tidak menampilkan 0 palsu.

## Persistensi/rilis

Migrasi admin6→7 additive melalui `admin_store.siapkan`; tidak ada migrasi GET.
Bundle tetap empat DB+auth; versi7/struktur/linkage diverifikasi. Probe image baru
mensyaratkan admin7 dan `admin_launch_checks=4`; pair lintas image menambah
`admin_launch_pair_checks=4`, termasuk replay biaya, preservasi tahap pembayaran,
dan consent lama tertahan.

## Sakelar pembayaran

Panel **Operasional** menyimpan tahap pembayaran berversi di admin-control.db:
`nonaktif → rekonsiliasi → checkout → penegakan`. Kenaikan hanya satu tahap;
penurunan boleh langsung saat insiden. Setiap perubahan memerlukan sesi admin cookie,
CSRF, tinjauan bertanda tangan, reauth, konfirmasi, revisi optimistic, dan audit
append-only. `subscription.SAKELAR` tetap OFF; reader DB hanya menghasilkan sakelar
injeksi eksplisit. Missing/rusak kembali OFF tanpa membuat DB.

Readiness bukan checkbox admin: key/provider produksi, callback, recovery exact-pair,
dan kebijakan D8/D9 diinjeksi oleh artifact/server tepercaya. Nilai secret tidak
pernah tampil/tersimpan di panel. Sampai semua gate tersedia, panel hanya menampilkan
status “belum siap” dan menolak kenaikan tahap. Selain gate aturan tahap, sakelar
efektif runtime juga digerbangi readiness: state tersimpan hanya menghasilkan
rekonsiliasi bila provider produksi siap, checkout bila callback+recovery siap, dan
penegakan bila kebijakan siap. Kegagalan membaca config/DB kembali ke sakelar OFF. Ini menggantikan perubahan `.env`
berulang untuk operasi rutin, tetapi bukan cara melewati gate rilis.
Pada rollout admin7, baseline recovery admin6 tidak kompatibel. B7 (`781fbcd`) lolos CI
`36131909868` (11.866 test, build/probe). Kandidat saat itu mematok SHA+contract B7
pada mode `migrasi`; pin terkini mengikuti metadata/runbook, bukan B7. Pair exact
digest tetap wajib dan pasang otomatis tetap literal false.
Tidak downgrade schema, restore otomatis, atau aktivasi produksi melalui perubahan
metadata.

## Batas yang tidak disamarkan

- Pembayaran produksi/paywall, D8/D9 dan tanggal launch tetap pekerjaan terpisah.
- Antrean bukan CRM/ticketing atau editor data bebas.
- Backup operasional lengkap terjadwal tidak diselesaikan oleh panel status.
- KPI hanya peserta sukarela; bukan semua keluarga atau bukti kemampuan matematika.
- Bukti lokal/CI/visual/deploy harus dilaporkan per checkpoint, bukan dianggap selesai
  karena dokumen ini ada. Plan/evidence privat: `docs/plan/2026-09-25-admin-service-launch.md`.
