# Dokumentasi teknis

Folder ini berisi spesifikasi aktif, keputusan desain, dan prosedur verifikasi
codebase. Kode dan tes di `../mesin/` membuktikan perilaku yang tersedia;
`../CLAUDE.md` menetapkan palang arsitektur, privasi, dan pengujian.

## Mulai dari sini

1. [Status proyek](status-proyek.md): keadaan sekarang, pekerjaan terbuka, dan yang dibatalkan.
2. [spec.md](spec.md): ringkasan tujuan, cakupan dan perlindungan produk.
3. [context.md](context.md): ringkasan arsitektur dan workflow.
4. [Referensi produk](product-reference.md), [arsitektur](architecture-reference.md),
   [cakupan fitur rinci](cakupan-rinci.md) dan [konvensi dan modul rinci](arsitektur-rinci.md):
   rincian yang dipindahkan dari ringkasan, bukan kontrak baru.
5. [Rilis produksi](production-release.md): snapshot exact image, CI, backup dan health.

## Peta untuk pengembangan

Indeks yang menautkan mockup Ruang Kerja ke kode. Perbarui di commit yang sama dengan perubahan fiturnya.

| Dokumen | Isi |
| --- | --- |
| [Peta layar](peta-layar.md) | Layar mockup → rute → modul → sakelar → status, per peran |
| [Katalog sakelar](katalog-sakelar.md) | Semua sakelar: konstanta kode, bawaan, nilai produksi, fungsinya |
| [Matriks akses](matriks-akses.md) | Siapa boleh melihat apa (kunci, diagnosis, kontak, laporan, PIN tirai) |
| [Alur status](alur-status.md) | Diagram status pesanan, tagihan, paket, tugas, izin, pengganti, Private, cetakan |
| [Glosarium](glosarium.md) | Istilah produk; bahasa untuk guru di [glosarium guru](glosarium-guru.md) |
| [Skema data](skema-data.md) | DB, tabel, modul pemilik, mana yang append-only |
| [Design system](design-system.md#padanan-token-mockup--kode) | Termasuk padanan variabel CSS mockup ↔ token `T.*` |

Ringkasan bukan tempat menumpuk changelog. Kontrak domain tetap di dokumen terkait;
status bertanggal tidak membuktikan keadaan live selamanya. Source, tes, artifact,
deployment dan efektivitas produk adalah klaim berbeda. `docs/plan/` adalah histori
kerja lokal; label “belum push/deploy” di sana dapat telah digantikan rilis berikutnya.

## Keputusan pembatalan pengembangan — 18 September 2026

Keputusan pengguna pada 18 September membatalkan pekerjaan terbuka dari
pemeriksaan dokumen yang tercantum di bawah. Statusnya **DIBATALKAN (cancelled)**,
bukan tertunda atau antrean untuk dilanjutkan otomatis. Keputusan ini tidak
membatalkan tugas baru yang disetujui setelah tanggal tersebut:

| Pekerjaan | Status |
| --- | --- |
| Sisa alur kerjakan di kertas, jawab lewat HP | DIBATALKAN |
| Demo video produk di landing, termasuk demo lanjutan | DIBATALKAN |
| Penyempurnaan kendali Pendamping: UI hapus chat/cabut izin, pengelolaan saat provider tidak dikonfigurasi, dan pesan editor memori | DIBATALKAN |
| Penerimaan soal visual pada HP/printer fisik serta walkthrough pengguna, Safari/keyboard HP, dan aksesibilitas Pendamping | DIBATALKAN |
| Pengembangan/penerimaan representasi nonvisual K4 untuk pembaca layar | DIBATALKAN |
| Evaluasi lanjutan mutu penjelasan matematika Pendamping | DIBATALKAN |
| Ringkasan perkembangan AI v1 yang sebelumnya ditahan | DIBATALKAN |

Fitur yang sudah diimplementasikan tetap utuh. Pembatalan tidak mengubah kode,
konfigurasi, data, atau produksi; tidak menyatakan pengujian yang belum dilakukan
sudah lulus dan tidak melemahkan gerbang aktivasi maupun batas klaim. Pekerjaan
tersebut hanya dapat dibuka kembali lewat keputusan baru pengguna. Checklist lama
tetap menjadi histori, bukan backlog aktif atau bukti kelulusan.

### Pembukaan kembali Pendamping — 20 Oktober 2026

Keputusan terbaru membuka uji sintetis dua kegunaan Pendamping dengan pembanding
non-AI serta implementasi kendali hapus/cabut dan penyederhanaan **bersyarat uji
awal lulus**. Tabel 18 September tetap histori, bukan status terbaru scope ini.
Editor memori lebih luas, K4, dan pekerjaan lain dalam tabel tidak ikut dibuka.

Batch awal 20 kasus dan satu retest 20 kasus selesai; perbaikan terarah disertai
regresi, kedua kandidat belum memenuhi seluruh rubrik. Iterasi otomatis dihentikan;
implementasi luas dan pilot tetap ditahan. Review manusia ditunda sampai sebelum
pilot hanya untuk batch sintetis berizin, bukan diganti AI untuk penerimaan penggunaan nyata.
Walkthrough/perangkat tidak dinyatakan selesai. Detail hasil agregat dan batasnya
ada di [evaluasi sintetis Pendamping](pendamping-runtime.md#evaluasi-kandidat-sempit--20-oktober-2026).
Tidak ada perubahan runtime atau aktivasi komersial dari keputusan eksperimen ini.

Keputusan terpisah 21 Oktober membuka paket **kendali data existing** tanpa
menunggu P2 lulus: halaman kelola, hapus satu chat, cabut izin/snapshot, dan akses
pengelolaan saat provider mati. Editor memori lebih luas tetap di luar scope.
Kontrak source dan batas retensi/race ada di [kendali data Pendamping](pendamping-runtime.md#kendali-data-existing--21-oktober-2026). Paket ini telah dipasang dan tetap tercakup
rilis 22 Oktober; bukti exact di [runbook](production-release.md). Pembukaan terbatas
ini tidak menghidupkan editor memori atau seluruh eksperimen AI yang ditahan.

## Acuan teknis dan historis

- [Paket Jago dan Jago Pro v2](subscription-packages.md): keputusan aktif harga
  normal/promo bulanan/tahunan, trial30hari, cakupan profil, kuotaAI dan refundtahunan7hari;
  implementasi/aktivasi terpisah dari persetujuan produk.
- [Fondasi langganan v1](subscription-foundation.md): kontrak ledger historis yang
  tetap dilestarikan saat penawaran v2 diterapkan.
- [Pembayaran produksi](pembayaran-produksi.md): runtime, checkout, rekonsiliasi,
  keputusan operasional dan riwayat aktivasi.

- [Siklus belajar terpandu](siklus-belajar-terpandu.md): kontrak alur belajar,
  bukti terkonfirmasi, fokus, intervensi, evaluasi, dan checkpoint.
- [Ringkasan perkembangan berbasis bukti](ringkasan-perkembangan.md): baseline
  dashboard deterministik tetap tersedia; pengembangan AI v1 dibatalkan setelah
  sebelumnya ditahan oleh hasil spike sintetis.
- [Design system](design-system.md): rujukan desain tunggal — permukaan, token,
  kontras, tipografi, ukuran kontrol, komponen dan workflow UI yang berlaku kini;
  [riwayatnya](design-system-history.md) menyimpan catatan bertanggal.
- [Runtime Pendamping](pendamping-runtime.md): kontrak implementasi inline yang
  tersedia; histori pembatalan, pembukaan kembali bersyarat, dan hasil uji kandidat dijelaskan terpisah.
- [Pendamping Jagomat](pendamping-jagomat.md): spesifikasi awal/historis; arah
  halaman chat terpisah sudah digantikan oleh Pendamping inline.
- [Referensi workflow](workflow-reference.md): prosedur soal/malrule, test/mutation,
  preview sintetis, dan batas klaim produk; jalur risiko/gate tetap di `../CLAUDE.md`.
- [CI selektif](ci-selective.md): daftar dokumen aman, pemeriksaan ringan,
  jalur lengkap/manual, dan check Status CI tanpa melemahkan gate rilis.
- [Rilis produksi](production-release.md): status source/CI dan snapshot live
  terpisah, gate pemasangan, backup/recovery, serta histori operasi.
- [Koreksi kalender WIB](domain-clock-release.md): penyebab CI gagal, kontrak
  tanggal belajar, dan pasangan recovery yang memperbaikinya.
- [Rilis pusat kendali admin](admin-control-release.md): runbook historis admin4,
  prinsip bundle backup, batas helper, dan rujukan koreksi admin5; bukan prosedur
  siap-eksekusi untuk produksi sekarang.
- [Verifikasi siklus belajar](verifikasi-siklus-belajar.md).
- [Verifikasi penyajian soal](verifikasi-penyajian-soal.md).
- [Verifikasi soal visual](verifikasi-soal-visual.md).
- [Verifikasi statistika visual](verifikasi-statistika-visual.md).
- [Keputusan cleanup dead code](dead-code-cleanup.md): bukti penghapusan,
  migrasi assertion ke jalur aktif, dan kandidat yang sengaja dipertahankan.

## Acuan tambahan dan klasifikasi

| Dokumen | Peran / batas |
| --- | --- |
| [Playbook guru](playbook-guru.md), [ulasan P3](playbook-ulasan-p3.md) | Kontrak aktif dan antrean review manusia; draf bukan pengesahan |
| [Koreksi katalog](catalog-corrections.md), [pilot bank](catalog-pilot.md) | Pisahkan katalog aktif dari revisi eksperimen nonaktif |
| [Bank kalimat](story-frames.md), [riwayat kualitas soal](question-quality-history.md) | Kontrak aktif dan catatan eksperimen historis |
| [Tuntutan keterampilan](skill-demand-proposal.md) | Pilot homogen aktif; katalog luas/usulan v2 tidak otomatis aktif |
| [Pilihan ganda](multiple-choice.md) | Kontrak manual, bukan bukti penguasaan terpandu |
| [Persetujuan awal](persetujuan-awal.md), [sensor](sensor-perbaikan.md) | Consent, retensi dan batas proyeksi |
| [Dukungan](support-operations.md) | Runbook manusia, verifikasi identitas/hak data |
| [Panel layanan](admin-service-launch.md) | Kontrak panel dan snapshot tahap layanan; bukan launch komersial |
| [Rencana](redesign-plan.md), [keputusan](redesign-decisions.md), [verifikasi redesain](redesign-verification.md) | Histori desain yang sudah diintegrasikan; status baru tercantum di bagian pembuka |
| [Penamaan repo](repository-naming.md) | Identitas kanonis, kompatibilitas dan histori rename |

Dokumen verifikasi merekam scope pada tanggal pengujian; kegagalan/ketiadaan uji
perangkat tidak berubah menjadi lulus karena rilis berikutnya. Runbook historis
admin4/PG/pilot tidak boleh dieksekusi mentah pada skema produksi kini. Aturan
operasional workspace dan `CLAUDE.md` mengungguli larangan operasional lama, tanpa
melemahkan guard domain atau izin data. Mockup HTML/JSON di `mockup/` adalah
referensi desain, bukan implementasi atau daftar pekerjaan baru.

## Berkas lokal

`plan/` menyimpan rencana bertanggal dan alat preview kerja, serta tetap
gitignored. Rincian implementasi siklus ada di
`plan/2026-09-06-siklus-belajar-terpandu.md`; berkas lokal ini tidak dijamin
tersedia pada clone lain. Kontrak permanen tidak boleh hanya tinggal di plan.

Riset kurikulum dan pasar, materi, mockup, serta keputusan bisnis historis
berada di folder saudara lokal `../../riset/referensi/`, bukan di codebase.
Arsip tidak diperlukan untuk tes atau build, dan tidak menggantikan
spesifikasi aktif di folder ini.
