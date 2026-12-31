# Matriks akses per peran

Per 3 Des 2026, kode = rilis live 93b21f35 (sejak itu `mesin/` hanya berubah di test/skrip rilis).

Dokumen ini meringkas **siapa boleh melihat apa** supaya mudah dicari. Sumber yang mengikat tetap:
[CLAUDE.md](../CLAUDE.md) §5 (palang domain, termasuk pengecualian bertanggal) dan
`mesin/__tests__/test_route_access_matrix.py` (tingkat setiap rute diuji terhadap perilaku nyata). Bila ada beda,
kedua sumber itu yang benar dan dokumen ini yang diperbaiki.

## Peran

| Peran | Siapa | Masuk lewat |
| --- | --- | --- |
| Anak | Murid, akun anak | `/murid…` (sesi murid; `siswa_id` hanya dari sesi) |
| Orang tua | Akun orang tua (sakelar `akun_orang_tua_aktif`, hidup di produksi), atau tanpa akun | `/orang-tua…` dengan nomor WhatsApp; tanpa akun: halaman orang tua di akun anak (`/murid/orang-tua`) atau tautan WhatsApp `/ortu/<token>` |
| Guru | Guru les | `/guru…`, `/anak/…`, `/sesi/…` |
| Guru pengganti | Guru yang ditetapkan untuk sesi tertentu | Hanya sesi itu |
| Pemilik les | Guru pemilik lembaga | `/lembaga` |
| Admin | Pengelola | `/admin…` |
| Publik | Tanpa akun | Landing, cek gratis, `/mulai/<token>` |

## Siapa melihat apa

✓ = boleh · ✗ = tidak · *sendiri* = hanya data miliknya

| Data | Anak | Orang tua | Guru | Pengganti | Admin |
| --- | --- | --- | --- | --- | --- |
| Soal yang sedang dikerjakan | ✓ | — | ✓ | sesi itu | ✓ |
| Kunci jawaban, jawaban benar, malrule | ✗ | ✗ | ✓ *sendiri* | ✗ | ✓ |
| Kode diagnosis B/K/H/E/T/N, label kelemahan | ✗ (hanya tahap netral) | ✗ | ✓ *sendiri* | ✗ | ✓ |
| Pembahasan soal yang akan dikerjakan | ✗ | ✗ | ✓ | ✗ | ✓ |
| Hasil cek / Peta Kemampuan, nilai | ✓ lewat halaman orang tua | ✓ | ✓ *sendiri* | ✗ | ✓ |
| Laporan Guru yang sudah terbit, Laporan Perkembangan | ✓ lewat halaman orang tua | ✓ | ✓ *sendiri* | ✗ | ✓ |
| Tagihan, kehadiran, jurnal pertemuan | ✓ lewat halaman orang tua | ✓ | ✓ *sendiri* | jurnal sesi itu | ✓ |
| Tugas guru: belum dikirim | jumlah soal terisi saja | — | ✓ | — | ✓ |
| Tugas guru: sudah dikirim | skor benar/total, bintang, nomor soal yang dibahas | status dan skor | ✓ | — | ✓ |
| Komentar guru pada soal "Bahas di kelas" | ✓ setelah guru selesai memeriksa | — | ✓ | — | ✓ |
| Lomba "Sering salah" + contoh soal baru (jawaban dan langkah) | ✓ lewat halaman orang tua | ✓ | — | — | — |
| Kontak orang tua (WhatsApp, email) | ✗ (termasuk di halaman orang tua) | — | ✗ | ✗ | ✓ |
| Nomor WhatsApp guru | ✗ | ✗ | ✓ miliknya sendiri | ✗ | ✓ |
| Profil murid di Panel Guru | ✗ | ✗ | ✓ *sendiri* | ✗ (tanpa profil) | ✓ |
| Akun dan sandi sesama pengelola | ✗ | ✗ | ✗ | ✗ | ✗ |

Catatan:

- **Halaman orang tua bisa dibuka dari akun anak** (keputusan Pemilik 23 Nov 2026), baca-saja, kecuali orang tua
  memasang **PIN tirai**. PIN tirai menutup halaman itu dari anak, tetapi **bukan batas keamanan data**.
- **Akun orang tua** (keputusan Pemilik 24 Des 2026) hanya membuka anak yang tersambung aktif (`wali_anak`); selain itu 404
  identik. Untuk anak yang tersambung, halaman orang tua dan semua rute pembelian di sesi murid tertutup (GET ke layar PIN,
  POST 404), jadi baris "✓ lewat halaman orang tua" di kolom Anak hanya berlaku bagi anak tanpa wali. PIN akun orang tua
  hanya berlaku di sesi mode anak yang dibukanya sendiri; login anak di HP lain wajib sandi orang tua.
- **Alat admin akun orang tua** (tab Orang tua di detail anak, POST `/admin/siswa/ortu/…`): sambung, lepas, setel ulang sandi,
  ganti nomor, hapus akun. Hanya akun berperan `orang_tua`; wajib alasan dan sandi admin, nomor tampil tersamar, berjejak.
  Sambungan pertama ke nomor yang belum terbukti menyetel ulang sandi akun itu (pendaftaran tidak memeriksa pemilik nomor);
  sandi baru dikirim ke nomornya. Lepas dan hapus akun mengeluarkan anak dari semua perangkat; sandi login anak tetap.
- **Halaman selesai daftar** (`/orang-tua/selesai-daftar`, dari iklan): aksesnya sama dengan `/orang-tua/pin`; tanpa data
  keluarga. Pixel mati atau akun tidak tercatat daftar dari iklan = dialihkan ke PIN; PIN sudah ada = ke beranda.
  Satu-satunya halaman akun yang memuat Meta (`connect-src` tanpa 'self').
- **ID Meta Pixel** (kartu di `/admin/sakelar`, POST `/admin/iklan/pixel`, tanpa GET): admin saja, sesi berkuki dan sandi
  ulang; peran lain 404 identik tanpa efek.
- Tautan `/ortu/<token>` membuka halaman baca-saja yang sama; bila PIN tirai terpasang, tautan meminta PIN.
- **Contoh soal "Sering salah"** (keputusan Pemilik 7 Des 2026) di kartu Persiapan lomba: soal BARU per jenis yang
  sering salah (seed SHA-256 per anak, jenis, dan hari WIB), lengkap dengan jawaban dan langkah. Ini satu-satunya
  kunci/pembahasan yang terlihat dari halaman orang tua; soal yang tersimpan di sesi anak tetap tidak ditampilkan,
  dan tanda contoh hari itu dilarang masuk Latihan Fokus. Tautan "Mulai Latihan Fokus" di bawah daftar itu (keputusan
  Pemilik 17 Des 2026) hanya tampil di halaman orang tua dari akun anak dan hanya bila Latihan Fokus tersedia untuk anak
  itu (gerbang sama dengan rute anak: `contest_anak.fokus_tersedia`); jalur tautan tanpa login tidak memuatnya.
- **Belajar jenis soal** (keputusan Pemilik 16 Des 2026; sakelar `lomba_belajar_aktif`, bawaan mati, di bawah `OSN_LOMBA`;
  `/murid/lomba/belajar...`): **pengecualian palang murid**. Di sisi anak tampil contoh berjawaban, lalu untuk soal Belajar
  kunci, jawaban benar, dan langkah pembahasan sesudah anak menjawab. Batasnya: soal dan contoh itu dibuat server dan tidak pernah
  bertanda tangan sama dengan soal tersimpan anak (semua sesi, termasuk yang berjalan) atau contoh hari itu; Belajar ditolak selama
  ada sesi Latihan/Simulasi/Fokus berjalan; tidak ada baris di `lomba_sesi`/`lomba_soal`. Label kesalahan pengecoh, malrule, kode
  diagnosis, dan kontak tetap tidak tampil. `siswa_id` hanya dari sesi murid; anak tanpa hak, event tidak aktif, sakelar mati,
  atau jenis di luar bank event = 404 identik tanpa tulis. Keterbatasan diterima: sesi Latihan/Simulasi sesudahnya tidak memeriksa
  soal Belajar.
- **Tombol "Bantu jelaskan dengan AI"** (keputusan Pemilik 14 Des 2026; sakelar `ortu_bantu_ai_aktif`, bawaan mati)
  di bawah jawaban contoh itu hanya **menyalin** sebuah pertanyaan ke papan klip perangkat: jenis soal, topik, contoh
  soal, langkah, jawaban contoh, kelas anak, dan kalimat "Anak sering salah di jenis soal ini". Tanpa nama, id,
  jawaban anak, angka salah, malrule, atau kode diagnosis; aplikasi tidak memanggil AI dan tidak mengirim apa pun.
  Tombol tampil sama di akun anak dan di tautan `/ortu/<token>`; ia hanya `type="button"` (tanpa form, tanpa tulis),
  jadi jalur tautan tetap baca-saja. Tidak ada informasi baru di sisi anak: semua isi pertanyaan sudah tampil di blok
  contoh.
- **Pengecualian hasil anak: tombol "Salin pertanyaan untuk AI"** (keputusan Pemilik 17 Des 2026; sakelar yang sama,
  `ortu_bantu_ai_aktif`, tanpa sakelar baru). Di halaman hasil Latihan, Simulasi, dan Fokus (`/murid/lomba/hasil/<id>`,
  hanya sesi yang sudah selesai; sesi berjalan tetap dialihkan ke soal) tiap soal **salah atau kosong** yang punya pembahasan
  mendapat tombol di bawah pembahasan; soal benar, soal tanpa pembahasan, dan soal berpilihan gambar tidak. Tombol hanya
  **menyalin** pertanyaan ke papan klip: topik, kelas anak (bila diisi), teks soal, pilihan, jawaban benar, dan langkah
  pembahasan. Isi itu sudah tampil di kartu soal yang sama, jadi tidak ada informasi baru di sisi anak. Batas: tanpa nama,
  id, templat, nomor soal, jawaban anak, label kesalahan pengecoh, malrule, kode diagnosis, kontak, atau nama aplikasi AI;
  kalimatnya sama untuk salah dan kosong. `type="button"` tanpa form dan tanpa tulis; skrip yang sama dengan halaman
  orang tua (hash CSP otomatis di jalur tautan), tanpa JavaScript tombol tidak tampil. Halaman guru tidak pernah memuat
  tombol ini. Sakelar mati atau galat baca = halaman persis seperti sebelumnya.
- **Video "Tonton caranya"** (keputusan Pemilik 17 Des 2026, Tahap 2; tanpa sakelar baru: tombol hanya muncul bila admin
  menempelkan video untuk jenisnya). Admin menempel link YouTube atau `https://video.jagomat.id/NNN-vVV.mp4` per jenis soal
  di Admin > Lomba > Video (`/admin/lomba/video-soal`; non-admin 404 identik; tulis berkuki dan bertoken, tambah-saja). Tombol tampil di hasil anak
  (hanya soal salah/kosong, sesudah pembahasan), di contoh Belajar jenis soal, dan di contoh "Sering salah" halaman orang tua
  (akun anak dan `/ortu/<token>`, tetap baca-saja; PIN tirai tetap menutup). Tidak pernah di halaman guru atau soal benar.
  Yang disimpan hanya ID 11 karakter; pemutar (`youtube-nocookie.com` atau `<video>` dari `video.jagomat.id`, penyimpanan
  Jagomat di Cloudflare) dirakit dari ID dan baru dimuat setelah tombol ditekan (tanpa permintaan ke Google atau penyimpanan
  video sebelumnya); CSP `frame-src`/`media-src` hanya ada pada respons yang memuat tombol jenis itu. Tanpa nama, id, atau
  jawaban anak yang dikirim ke YouTube atau penyimpanan video; kebijakan privasi diperbarui bersamaan.
- "*sendiri*" untuk guru = anak miliknya (pemilik keluarga) atau penugasan aktif. Guru pengganti hanya memegang sesi
  yang ditetapkan, tanpa profil murid.
- Admin membaca/menulis data murid semua keluarga lewat permukaan pengelola dan bisa menghapus PIN tirai, tetapi
  tidak bisa mengubah akun/sandi sesama pengelola.

## Aturan jawaban saat ditolak

| Situasi | Jawaban |
| --- | --- |
| Guru membuka data bukan miliknya | **404** dengan body identik rute tak dikenal, tanpa efek samping |
| Bukan admin membuka `/admin…` | 404 identik (anonim dan guru sama) |
| Fitur dengan sakelar mati | Umumnya 404 identik rute tak dikenal; halaman publik funnel menampilkan "belum dibuka" |
| Anonim membuka `/murid…` | 303 ke `/masuk` |
| Anonim membuka permukaan guru | 401 |

## Kontak dan data pribadi

- Kontak (WhatsApp, email) hanya untuk orang dewasa pembayar, terpisah dari data belajar, dan tidak pernah tampil di
  sisi murid. Kontak anak tidak disimpan.
- **Email orang tua** (keputusan 25 Nov 2026, dibangun 31 Des 2026): disimpan di `surel-ortu.db`. `/orang-tua/email`
  hanya untuk peran `orang_tua` lewat kuki (akun dari sesi; anonim 303 ke `/masuk`, mode anak ke layar PIN, peran lain
  404). `/surel/{konfirmasi,berhenti}/<token>` tanpa login: token = izinnya, GET tanpa efek, token salah/kedaluwarsa
  dijawab sama, `no-store`/`no-referrer`. POST `/surel/...` tanpa cek asal-sama (seperti `/mulai/`; peramban lama
  mengirim `Origin: null`), batas tubuh tetap; POST `/orang-tua/email` tetap wajib lolos cek asal. Alamat tidak tampil di
  akun anak, tautan `/ortu/`, halaman guru, URL, atau log. Kabar anak hanya dikirim bila akunnya masih wali saat kirim.
- **Lupa sandi akun orang tua:** POST `/surel/lupa-sandi` dan `/surel/sandi/<token>` tanpa login dan tanpa cek asal-sama. Tautan
  hanya ke alamat aktif, 1 jam, sekali pakai, mati bila sandi atau alamat berubah; jawaban permintaan sama untuk nomor apa pun; batas per
  IP, akun, dan kotak surat. Mengisi atau mengganti alamat wajib sandi akun. Sandi yang disetel admin menghapus alamatnya.
- **`/admin/email`:** admin saja (lain 404 identik), baca-saja, nomor disamarkan, tanpa alamat email atau token.
- Kode murid `JM-XXX-XXX` bukan rahasia dan boleh tampil di halaman orang tua, Panel Guru, dan admin. **Kode anak**
  untuk penautan guru bersifat rahasia (lihat [glosarium](glosarium.md)).
