# Jagomat — Konteks teknis ringkas

Peta orientasi; detail di [referensi arsitektur](architecture-reference.md), kontrak
produk di [spec.md](spec.md), palang kerja di CLAUDE.md.
Status deployment/eksperimen: [status proyek](status-proyek.md).

## Arsitektur

**Monolit Python stdlib, HTML server-side, SQLite.** Nama modul berikut relatif
terhadap `mesin/`. Alur: topik/generator → penyajian tersimpan → tinjauan/diagnosis
→ bukti terkonfirmasi → reducer siklus → rekomendasi/laporan.

| Lapisan | Sumber utama |
| --- | --- |
| HTTP | `serve.py`, `web.py`, router `*_http.py`; murid/share dipisahkan dari guru/admin |
| Metrik runtime | `metrik_runtime.py` (di memori, label rute daftar putih tanpa path mentah; p95 per rute, `locked`, CPU); dipasang di `do_GET`/`do_POST`, terlihat lewat satu baris stdout per 600 detik bila ada request (halaman JSON `/admin/metrik` dihapus 2 Des 2026 karena tak dipakai) |
| Identitas | `auth.py`, `sessions.py`, `students.py`; guard principal/kepemilikan server-side |
| Soal | `topics.py`, `topic_*.py`, `templates.py`, `generator.py`, `generator_domain.py` (cache sidik jari domain per template/level, dipakai generator topik `unik_per_lembar` dan admin kurikulum; hasil seed→lembar harus identik; papan Kurikulum hanya menghitung variasi kelas yang dibuka, dan `kurikulum_panas.py` memanaskan cache-nya di utas daemon saat start, dipanggil satu baris dari `serve.py` karena `serve.py` ikut sidik kontrak rilis; bisa dimatikan dengan `OSN_PANASKAN_KURIKULUM=0`); parameter dan versi deterministik |
| Penyajian | `question_views.py`, `render.py`, `worksheets.py`, `*_pages.py`, `*_ui.py` |
| Persistensi | `database.py`/`schema.py` sebagai façade; `*_store.py`, `*_schema.py` menjaga transaksi/provenance; `berkas_data.py` saat start: DB durable + sidecar 0600 dan WAL pulih bila berkas ada (tanpa DDL) |
| Belajar/laporan | `diagnosis.py` (satuan di belakang jawaban: `satuan_jawaban.py`; penulisan jam: `jam_jawaban.py`); `learning_cycle.py` reducer murni tunggal; service/sessions mengorkestrasi; `reports.py`, `mastery_*`, `report_*` memproyeksi bukti |
| Layanan | `assistant_*`/`ai_*`, `subscription_*`/`midtrans_*`, `admin_*`, `support_settings.py` |

## Struktur dan data

- `mesin/`: aplikasi, `__tests__/`, aset, `publik/`, konten internal `konten/`, Dockerfile.
- Pilihan tampilan anak (Ikut HP/Terang/Gelap): kuki `jagomat_tema`, bukan DB. `tema_anak.py` murni; `web.terapkan_tema_anak_ke_respons` dipanggil `_kirim`/`_kirim_privat` hanya untuk jalur `/murid` (admin/guru tak tersentuh); rute `POST /murid/tampilan` di `student_http.py` berpenjaga sesi murid sama dengan rute murid lain.
- Unduhan PDF Peta Kemampuan: `peta_pdf.py` (titik masuk) dan `peta_pdf_*.py` (stdlib: kanvas, objek PDF, PNG, tata letak; font merek dari `mesin/aset/` disematkan utuh sebagai TrueType WinAnsi lewat `peta_pdf_ttf.py`: Be Vietnam Pro 400/700 untuk badan, Plus Jakarta Sans 800 untuk judul (gaya `JUDUL`), jadi berkas sekitar 200 KB). Teks dan urutan bagian memakai helper serta konstanta `COPY_*` laporan web yang sama (`peta_laporan_ortu_v3`, `peta_v3_*`, `peta_v4_*`); laporan versi 1-2 tidak punya butir soal, jadi bagian proses tidak digambar (`peta_pdf_proses.py`). Biasanya dua halaman; baris yang tidak muat (catatan Guru panjang, materi jalur cadangan) mengalir ke halaman berikut lewat `peta_pdf_alur.halaman_berbaris`, tidak dipotong.
- Email transaksional E1 (25 Nov 2026, belum dipasang): `mesin/surel_resend.py` (pengirim Resend stdlib; gagal tertutup bila env `RESEND_API_KEY` kosong, `SUREL_PENGIRIM` opsional) dan `mesin/surel_tunggakan_admin.py` (CLI `--database`, ringkasan agregat tunggakan kelas ke env `SUREL_ADMIN`, DB dibuka baca-saja). E1 tanpa DB atau tabel baru; pemasangan env di server dan baris cron host adalah tindakan terpisah.
- Email orang tua (31 Des 2026, tanpa sakelar): DB terpisah `surel-ortu.db` (`surel_ortu_dasar`, `_bentuk`, tanpa migrasi kontrak rilis). `surel_ortu_alamat` (alamat, konfirmasi, berhenti), `surel_ortu_momen`/`_momen_bayar` (momen diturunkan baca-saja dari ledger dan pembaca `wa_antrean`), `surel_ortu_teks`, `surel_ortu_kirim` (antrean idempoten, umur antre 72 jam, wali anak diperiksa sebelum kirim), `surel_ortu_batas` (jatah 24 jam: env `SUREL_BATAS_HARIAN`, bawaan 90; konfirmasi dan sandi masing-masing maks sepertiganya), `surel_ortu_sapu` (retensi dan yatim), `surel_ortu_http`/`_pages` (`/orang-tua/email`, `/surel/{konfirmasi,berhenti}/<token>`; GET tanpa efek), `surel_ortu_sandi`/`_sandi_http` (lupa sandi; token utuh hanya selama antre, terikat `revisi_auth` dan alamat aktif, tidak menulis jejak `reset_sandi` karena jejak itu dibaca sebagai bukti nomor), `admin_surel_ortu*` (pantauan baca-saja tanpa alamat). `admin_ortu_layanan` menghapus alamat sebelum dan sesudah menyetel sandi, dan `simpan(revisi=...)` menolak sandi yang sudah berganti: pendaftar dengan nomor orang lain tidak bisa merebut lagi akun lewat emailnya. Titik sambung: `registration_ortu_http` (simpan di luar saga), `auth_http` (aktivitas), `admin_ortu_http` (hapus), `admin_maintenance` (putaran latar). Semuanya fail-open: galat email tidak menggagalkan alur utama.
- `scripts/`: palang repo, shard CI, build/probe/pair/deployer, katalog desain luring, ekspor token untuk alat desain, dan eksperimen sintetis. Modul `release_*_pair.py` adalah data probe; bentuknya (konstanta wajib + penanda unik) dijaga `release_pair_common.py` dan test kontrak, bukan disalin manual.
- `docs/`: kontrak permanen; `docs/plan/` lokal/gitignored, bukan satu-satunya sumber keputusan.
  Aturan penempatan fitur admin baru (tujuh titik sambung, grup Laporan, hak akses per grup, pohon
  keputusan): [admin-penempatan-fitur.md](admin-penempatan-fitur.md).
- Empat DB durable inti: belajar, Pendamping (sejak tahap C skema v5: tabel dihapus, berkas tetap ada tanpa tabel), kontrol AI, kontrol admin; auth
  `sandi.json` ikut bundle backup. Riset konsumen dicabut seluruhnya (5 Des 2026; K3 tahap 2 menghapus kodenya); berkas `riset-konsumen.db` sisa di volume sudah dihapus (5 Des 2026, izin Pemilik) dan tidak lagi dicadangkan.
  Sesi/transient bukan pengganti state durable; detail inventaris di runbook.
  Pantauan (`pantauan.db` terpisah, `pantauan_dasar`/`pantauan_harian`) diisi `cek_retensi` sebelum sapuan; galatnya
  tidak menahan sapuan. Dipisah supaya tidak mengubah berkas kontrak rilis. Tujuan dan sumber tautan pendaftaran
  orang tua ditulis `pantauan_asal` sesudah pendaftaran sukses (di luar saga); `funnel_http` meneruskan `?dari=` ke
  tautan funnel. Sumber baru di `SUMBER_SAH` memperluas CHECK di tempat saat tulis pertama (`_perluas_sumber`, satu
  transaksi) tanpa menaikkan `user_version`, supaya cadangan lama tetap sah. `meta_pixel_atur` menyimpan ID Pixel di
  `pengaturan_les` (kunci `meta_pixel_id`, sengaja di luar `DEFINISI` supaya tanpa perubahan skema, tidak ikut Aturan
  les, dan image lama mengabaikannya; format diperiksa saat simpan dan baca), diisi lewat `admin_pixel_http`/
  `admin_pixel_pages`. `meta_pixel` menjaga skrip dan
  kelonggaran CSP; Pixel mati = respons dan CSP halaman tidak berubah, dan host Meta hanya ada di respons yang memuatnya. `pantauan_kunjungan` menghitung kunjungan halaman sesudah respons terkirim; `pantauan_corong` +
  `pantauan_pages` membacanya untuk `/admin/laporan` (galat hanya menjatuhkan kartunya).
  `scripts/operational_backup.py` menambahkan envelope core+lampiran
  (+ `sakelar.db`/`kurikulum.db`/`cetakan.db` opsional, manifest v2) saat quiescent dan transfer privat tervalidasi; `mesin/cadangkan.sh` fetch-only, tanpa prune.
  Off-site dari VPS (terpasang 21 Nov 2026): `scripts/backup_offsite_vps.py` (enkripsi hibrida kunci publik, klien SigV4 `r2_s3.py`, format `offsite_kripto.py`, retensi/penanda/tar `offsite_retensi.py`, `offsite_penanda.py`, `offsite_kerja.py`) dan `scripts/pulihkan_offsite.py` (Mac, kunci privat); kunci dekripsi tidak pernah di VPS. Monitor kesehatannya jalan di Mac: `scripts/pantau_offsite_vps.py` (job Hermes pagi, alert Telegram).
- Riset/materi historis di `../riset/referensi/`; bukan dependency runtime.
  DB, credential, `.venv`, cache, backup dan artefak privat tidak dilacak Git.

## Konvensi dan keputusan teknis

- Jurnal tetap mencatat satu topik utama. `guru_pertemuan_http` menyimpan hingga dua label tambahan sebagai baris terakhir materi bertanda «Topik tambahan · » agar pembaca laporan lama tetap berfungsi. Bila diisi, tersisa empat baris materi bebas.

- Tryout TKA (30 Des 2026): `tka_soal` (bank soal, pemeriksaan, sakelar `terbuka()` = tiga modul data sah dan semua PDF
  `aset/tka/`, atau env `TKA_PRATINJAU=1` untuk pratinjau dengan soal contoh `tka_contoh`). Soal asli ada di
  `tka_data_<n>.py` hasil `scripts/tka_impor.py` dari lembar guru (ditolak bila kunci beda dengan jawaban guru). Langkah pembahasan ditulis tangan di
  `tka_langkah_<n>.py` (dimuat `tka_langkah`), terpisah dari hasil impor dan terikat `SIDIK` soalnya; tidak cocok = kembali ke
  teks `bahas`. Langkah tidak ikut `tka_soal.sidik`, supaya jawaban yang tersimpan di HP tidak hilang saat kalimatnya
  diperbaiki. `tka_hitung_kit` (tes) menghitung ulang semua angkanya. Skrip layar hasil ada di `tka_hasil_browser` dan
  `tka_saran_browser`, tiga bagian di `tka_bagian_browser`. Simpanan HP bertambah `mode` dan `tuntas`; simpanan lama tanpa
  keduanya yang sudah dimulai dibaca sebagai mode ujian supaya jawaban dan waktunya tidak hilang. Kuis 5 soal
  halaman depan (soal, kunci, langkah, gambar) dan contoh pembahasannya ada di `tka_kuis`; kuncinya memang ikut di halaman karena bukan soal tryout. Gambar soal berupa SVG statis di
  `tka_gambar` (registry) dan `tka_gambar_bentuk` (pembangun berskala). Rute di
  `tka_http` (GET saja, sebelum palang guru; False = rute tak dikenal); sesi orang tua tidak mendapat tryout, melainkan form serah
  terima ke mode anak di `/tka/bahan` (`ke=tka-<n>`, `akun_ortu_http`). Sakelarnya kelengkapan
  bahan, bukan `feature_switch`, supaya soal contoh tidak bisa tayang tak sengaja; menutup lagi = hapus satu modul data.
  Penanda asal `untuk=tka` diurus `tka_asal` (query dan kolom tersembunyi dari hasil tryout sampai PIN pertama, tanpa DB;
  nilai lain ditolak di POST). Supaya bertahan tanpa skema baru, daftar dari tryout juga mengirim kuki fungsional
  `jagomat_tka=1` yang hanya dibaca beranda orang tua dan form PIN untuk memilih tautan, bukan akses. Kartu beranda anak ada di `tka_kartu_anak` (CSS-nya hanya dimuat bila tampil).
  Halaman bahan: `tka_bahan_pages` (markup), `tka_bahan_browser` (skrip, hash CSP di `web._kirim_privat`), `tka_bahan_style`. Layar
  hasil tryout menulis ringkasan `<nama simpanan>_hasil` (jumlah tepat/keliru per kelompok dan materi saran, tanpa jawaban) di
  `localStorage`; "Ulangi" ikut menghapusnya. Syarat server tawaran Mini Class di `tka_tawaran` (baca-saja, galat = tanpa tawaran),
  tampilannya di `tka_tawaran_pages`. `tka_bahan.RINGKASAN_MATERI` hanya memuat materi yang benar-benar dibahas PDF-nya.
  Pintu dari halaman publik (menu dan pita beranda) ada di `tka_pintu`, kosong selama `terbuka()` False. Tata letak layar lebar
  (mulai 60rem) ada di bagian `_LEBAR` tiap modul gaya; lebar isi halaman depan dan bahan diatur `--tka-lebar`.
  Hitungan `tka*` memperluas CHECK `kunjungan.halaman` dengan mekanisme `_perluas_sumber`.
- Tryout TKA, tambahan 2 Jan 2027. Keterangan pilihan salah ada di `tka_keliru_<n>.py` (dimuat `tka_keliru`, terikat `SIDIK` seperti
  langkah) dan hanya dikirim lewat GET kunci. Perkiraan nilai: `tka_perkiraan` (beta-binomial, rata-rata awal = rata-rata nasional
  2026) dihitung server sebagai tabel, dipilih skrip di HP; `scripts/tka_uji_perkiraan.py` mengunci perkiraan dan membandingkannya
  dengan nilai asli. `tka_mapel.Mapel` memuat semua beda antar mata ujian (jalur, awalan simpanan, bagian, rata-rata), jadi rute, halaman,
  dan skripnya satu. Bahasa Indonesia: `tka_bindo_soal` (model, `periksa`, `terbuka()` = env `TKA_BINDO=1` DAN ketiga paket sah) dan
  `tka_bindo_data_<n>.py` (soal aslinya ditahan di branch lokal `tka-bindo-soal` karena repo ini publik; tanpa berkas itu tertutup);
  kunci, bahas, bukti, pengecoh, dan rujukan tidak pernah masuk HTML.
  GET kunci wajib membawa `s=<sidik>` dari halaman; beda atau kosong = 409, supaya halaman lama yang masih terbuka saat rilis
  tidak dinilai dengan kunci soal baru. Nilai tryout lain di HP tidak digabung bila walinya punya lebih dari satu anak.
  Pembuat soal Matematika ("cetakan"): `tka_cetak` dan `tka_cetak_*` mengambil angka, menghitung jawaban dengan dua cara, lalu
  membuang angka yang membuat cara salah menghasilkan jawaban benar atau dua pilihan bernilai sama. `tka_periksa_isi.periksa`
  menilai soal dari isinya saja dan tidak mengimpor cetakan. Keduanya alat kerja, tidak diimpor rute mana pun.
  `scripts/tka_lembar_guru.py` membuat lembar periksa guru. Riwayat soal yang diubah: `docs/tka-perubahan-soal.md`.
- `panel_session.py` membatasi kuki khusus ke jalur admin atau guru. Layanan bersama lewat `/<peran>/ruang/…` dipetakan ke router asli dengan validasi peran, tanpa fallback ke sesi umum. Pintu umum tetap memakai `osn_sesi`.
- Transfer Peta mandiri memakai `OSN_TRANSFER_PRODUKSI=1` dari konfigurasi server, skema pesanan dan transfer yang sah, sakelar dan rekening. Merchant internal `transfer_manual` tidak memberi akses Midtrans. Jalur produksi Midtrans lama tetap didukung.

- Akun orang tua (24 Des 2026, sakelar `akun_orang_tua_aktif`, bawaan mati, hidup di produksi): `auth.PERAN` mengenal `orang_tua`, sesi murid boleh bertanda `mode_anak_oleh`,
  dan `akun_ortu_store`/`schema_akun_ortu` menyimpan nomor login, PIN, dan sambungan wali-anak. `admin_registration.ModeAnak(wali=...)`
  menyambungkan anak ke wali di transaksi yang sama dengan baris siswa. Tiap anak tetap punya akun `murid` (internal bernama
  `anak_<hex>`), karena order dan riwayat terikat ke akun itu.
  Aturan akses di `akun_ortu_layanan`; rute di `akun_ortu_http` dan `akun_ortu_kelola_http`; pendaftaran di `registration_ortu_http`.
  `akun_ortu_ruang` memetakan `/orang-tua/anak/<id>/ruang/<rute lama>` ke router lama dengan identitas akun murid anak itu, setelah
  memeriksa sambungan; tautan dan `Location` ditulis ulang di `web.py`. Karena itu modul pembelian tidak punya cabang orang tua.
  Tombol yang tujuannya milik sisi anak (cek, Latihan Fokus, cek ulang) menjadi form "mulai mode anak" dengan kode tujuan tetap
  (`akun_ortu_ruang.TOMBOL_ANAK`), bukan tautan.
  `akun_ortu_gate.dikenal` mengatur teks publik (`akun_ortu_teks`).
  Jangan kembali ke image sebelum c18430fe (kecuali recovery ea13bc8f): image lama menolak seluruh `sandi.json` yang
  berisi `orang_tua`, jadi semua login mati.
  Sambungan hanya eksplisit, tidak pernah dari kecocokan nomor WhatsApp (nomor belum diverifikasi).
- `jadwal_pertemuan.id` bisa terpakai ulang sesudah penempatan Private dilepas. Melepas lewat `jadwal_lepas.lepas`, bukan langsung
  `jadwal_store.lepas_penempatan`: ia memadamkan izin ganti guru lama (`pertemuan_dilepas`). Perpanjangan menghapus penempatan lama;
  pembaca pertemuan LAMPAU memakai arsipnya lewat `penempatan_riwayat.cte`, sedangkan daftar murid, tugas, dan profil anak tidak.
- `jadwal_penempatan.guru_id` = guru AWAL order Private. Guru yang memegangnya sekarang dibaca lewat `paket_guru_baca.guru_pemegang`
  atau `guru_murid_baca.guru_ganti_per_order`; riwayat ganti guru tak terbaca = tanpa nama, bukan nama awal.
  Per pertemuan: cek bentrok dan jam sibuk memakai guru efektif dari `kapasitas_baca.sesi_dari_kon` (`guru`), izin memakai `pemegang`,
  dan tanda bentrok `jadwal_store` ditimpa `jadwal_bentrok_baca` (`jadwal_store` terikat kontrak rilis).
- Level soal tugas dan "Buat sesi" guru dibaca lewat `tingkat_soal.efektif`: `siswa.tingkat` bila terisi, selain itu kelas sekolah di profil
  (kelas n = Pn, keputusan Pemilik 28 Des 2026). `siswa.tingkat` anak pendaftar sengaja tetap kosong: siklus belajar memakainya
  sebagai tanda pemetaan pertama belum disiapkan, jadi jangan diisi dari pendaftaran atau tugas.
- Id angka dari URL wajib ASCII dan muat di SQLite (`batas_id.di_luar_jangkauan`), supaya isian aneh berakhir 404/400, bukan 500.

Peta modul per fitur dan keputusan bertanggal ada di [konvensi dan modul rinci](arsitektur-rinci.md);
tabel dan DB di [skema data](skema-data.md); layar → rute → modul di [peta layar](peta-layar.md).

- Pola permukaan: `*_baca.py` membaca (SELECT saja) → `*_pages.py` merender murni →
  `*_http.py` menangani rute dan palang. Domain dan aturan di modul tersendiri, bukan di HTTP.
- Halaman "tidak ada"/"perlu masuk" umum lewat `support_pages.halaman_pesan(_murid)`: markup lama dipetakan
  murni ke isi konstan (`isi_kanonis`), jadi 404 "tidak ada" dan "bukan milikmu" tetap identik byte per byte.
  Isi baru tidak boleh memuat apa pun per permintaan (alamat, nama, id).
- Tabel baru aditif lewat `schema_*.py`; bukti, pembayaran, dan jurnal append-only, status
  diturunkan dari baris terakhir ([alur status](alur-status.md)).
- Bukti transfer yang ditolak sesudah jendela bayar lewat membuka lanjutan 24 jam sebagai order/jendela baru di ledger yang sama
  (`pembayaran_lanjutan` baca, `pembayaran_lanjutan_buka` tulis), supaya trigger append-only tidak perlu diubah.
- Video "Tonton caranya" (17 Des 2026): tabel aditif `lomba_video` di latihan.db, tambah-saja (baris terbaru per jenis menang, `video_id=''`
  = dicabut), dibuat hanya oleh `lomba_video.simpan` dan tidak ada di `schema*.py` (pola `pengaturan_les`: jalur baca tidak pernah menulis atau membuat tabel,
  galat baca = tanpa tombol). Hanya ID 11 karakter disimpan: ID YouTube, atau `jgm.NNN.vVV` untuk berkas
  `video.jagomat.id/NNN-vVV.mp4` (25 Des 2026; titik tidak ada di alfabet YouTube, CHECK tabel tetap, image lama mengabaikannya).
  Host, pola, dan pembangun tautan satu sumber di `lomba_video`; `lomba_video_pemutar` membangun tombol, gaya, dan skrip
  (iframe YouTube atau `<video>`), dan `web.csp_tautan`, `web._kirim_privat`, `admin_security.header_privat` menambah
  `frame-src youtube-nocookie` dan/atau `media-src video.jagomat.id` HANYA menurut jenis tombol di markup (tanpa tombol,
  header byte-identik). Admin: `admin_lomba_video_pages/_http` di rute `/admin/lomba/video-soal` (segmen berhubung agar tak
  bentrok id event); skrip pemutar digabung ke skrip admin berhash.
  Kotak cari di daftarnya lintas bank (`admin_lomba_video_cari`, murni) dan mengenali nomor serta judul video dari data statis
  `lomba_video_daftar` (SASMO 1-111, OSN 201-287), karena judul video sering beda dari nama jenis di aplikasi.
- Namespace `pengembalian_*` (catatan refund kelas) SENGAJA terpisah dari `kelas_*`: validasi `schema_kelas` membandingkan semua objek `kelas_*` persis, jadi objek baru di sana menolak DB pada image lama. Pola sama dengan `nominal_*`.
- Inti soal tidak mengimpor modul di luar inti. Setiap titik masuk (server, skrip, probe image) wajib `import pasang_inti` sebelum inti dipakai, supaya pembaca sakelar dan topik cek-blueprint terpasang. `sakelar_port` melempar galat bila pembaca belum terpasang (fail-loud, tanpa fallback env).
- Variasi kalimat/nama cek (`variasi_kalimat.py`) dikaitkan di `cek_sesi_blueprint.buat_sesi`, bukan di `question_views.py`: berkas bersidik kontrak pemulihan (`PROBE_KONTRAK` di `scripts/deploy.py`) tidak berubah, jadi rilisnya tetap rutin. Nama/benda yang menjadi indeks `parameter` tidak diperpanjang di modul topik (menggeser angka dan tanda tangan bank).
- Gambar soal cek kelas 1–2 milik topik `cek-blueprint` (dan cabang pola `pola_posisi`) diproyeksikan di `topic_cek_awal_visual.py` dan ikut keluarga visual `matematika-awal` (env `OSN_VISUAL_KELUARGA`); tanpa flag soal tetap teks lama. Sub-adegannya divalidasi di `adegan_awal_tabel_data.py` dan `adegan_awal_cek_data.py`, digambar di `adegan_awal_tabel_svg.py` dan `adegan_awal_cek_*_svg.py`; ikon benda di `mesin/aset/ikon-*-v1.webp` (daftar `IKON_DIDUKUNG`).
- Fitur baru di balik sakelar: `feature_switch` (Pengaturan layanan) atau `pengaturan_les`
  (Aturan les), kadang ditambah konstanta kode; lihat [katalog sakelar](katalog-sakelar.md). Sakelar yang
  fiturnya sudah permanen dipensiunkan (contoh 15 Des 2026): nama keluar dari `NAMA_SAKELAR` tetapi tetap di CHECK
  `sakelar.db` (`_NAMA_SKEMA`), dan barisnya tidak dihapus supaya image pemulihan lama membaca nilai yang sama.
  Kunci `pengaturan_les` yang pensiun pindah dari `DEFINISI` ke `KUNCI_PENSIUN` (tidak boleh dipakai ulang); fungsi
  gerbangnya tetap ada dan hanya membaca konstanta kode.
- Stdlib runtime; dev dependency hanya pytest/pytest-xdist. Python lokal 3.9.6 dan
  CI/container 3.12. Nama modul Inggris; fungsi/docstring/UI/commit Bahasa Indonesia.
- JS boleh dipakai bebas sejak keputusan Pemilik 2 Des 2026 (lihat CLAUDE.md); validasi
  server tetap otoritatif dan skrip inline memakai hash CSP otomatis dari `web.py`.
- Kontrol pilihan (4 Des 2026): pilihan pendek tetap → `kontrol_pil` (pil/kartu radio), slot jadwal →
  `kontrol_slot`, daftar panjang/dinamis tetap `<select>` (gaya dasar `form_style`). Konversi select → radio wajib
  menjaga payload bawaan (satu `checked`), dibuktikan dengan `__tests__/form_serial_kit.serialisasi_form`.
- Token visual di `design_tokens.py` (`T.*`), kontrak di [design system](design-system.md);
  teks untuk guru mengikuti [glosarium guru](glosarium-guru.md).
- Hak Lomba dihitung dari ledger Paket Lomba dan akses gratis admin (`lomba_paket_akses`), lalu disalin ke `lomba_penugasan`. `serve.main` mematikan
  penugasan tanpa dasar tiap startup (hanya mematikan, idempoten), jadi rilis pertama menutup penugasan gratis lama.
- Halaman galat: `scripts/halaman_galat.py` membuat 503/502 statis di `scripts/halaman_galat/`. Di host nginx (sejak 14 Des 2026) `502.html` dipasang di `/opt/osn/halaman-galat/` lewat `error_page 502 504` (jeda swap rilis rutin). Rilis migrasi memakai halaman yang sama: container dihentikan, tanpa hold proxy. `scripts/tahan_akses.py` hanya untuk Caddy (host lama).

## Git, verifikasi dan produksi

Repo luar `/Users/nugroho/Documents/jagomat/aplikasi`, branch `main`, origin
`clarinovist/jagomat`; repo Git hanya satu di root (`mesin/.git` lama sudah dihapus). Gunakan `git -C` ke repo
luar dan jaga WIP sesi lain. Folder induk lokal `~/Documents/jagomat/` (disusun 8 Nov 2026)
berisi `aplikasi` (repo ini), `berkas`, `cek`, `tim`, `web`, dan `riset` (dulu `osn-resources`);
saudara-saudaranya bukan bagian Git repo ini. Lokal: scoped test/compile/review, bukan full suite default.
Push memberi CI cepat; dispatch rilis = palang lalu build/probe/pair (tanpa suite);
full suite kandidat/recovery empat shard mingguan atau dispatch `audit: true`. [CI hybrid](ci-selective.md).

Image tetap `ghcr.io/clarinovist/osn-mesin-latihan`; domain `https://jagomat.id`;
SSH alias `nugrohopramono` (sejak 14 Des 2026; proxy nginx bersama tenant lain). Tidak build di VPS. Auto-pasang tetap nonaktif.
Rilis tanpa perubahan kontrak skema = satu perintah `scripts/rilis_rutin.py --sha <sha> [--terapkan]` (manifest CI,
backup online, `osn-deploy deploy-rutin-v1`, fallback recovery otomatis, tanpa Caddy/hold); perubahan kontrak tetap
lewat kit migrasi (backup/rehearsal). Detail di [runbook](production-release.md), bukan disimpulkan dari CI hijau.
