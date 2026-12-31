"""Router HTTP: Penangan(BaseHTTPRequestHandler) + palang peran/kepemilikan.

Stdlib saja, tanpa framework. Alasan tanpa framework: satu-satunya pengguna
adalah guru di jaringan rumah/VPS sendiri, kuerinya sedikit, dan tiap
dependensi tambahan adalah satu hal lagi yang bisa gagal saat deploy.

Halaman-halamannya tinggal di modul sendiri (dipecah 31 Aug 2026):
    teacher_pages.py   dashboard, sesi, konfirmasi hapus, lembar
    reports.py         laporan per anak + diagnosa
    account_pages.py   akun guru & admin
Aturan lama tetap: modul ini tidak boleh mengimpor students di atas file.
Permukaan murid didelegasikan ke student_http dengan impor terlambat.
"""

from __future__ import annotations

import json
import os
import random
import re
import socket
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler

import attachments as lampiran_mod
import auth
import batas_id
import brand
import database
import metrik_runtime
import sessions
import akun_ortu_ruang
import panel_session
from account_pages import (
    PETA_SECTION_AKUN,
    halaman_akun,
    proses_akun,
)
from reports import halaman_laporan
from support_pages import halaman_pesan as _halaman
from support_pages import JUDUL_GALAT_500, isi_galat_500, isi_isian_ditolak
from teacher_pages import (
    buat_sesi_seed_baru,
    halaman_konfirmasi_hapus,
    halaman_anak,
    halaman_lembar,
    halaman_sesi_cetak,
    halaman_sesi_stitch,
    halaman_utama_stitch,
    simpan_sesi,
)
from topics import TOPIK_BAWAAN, daftar_topik

# ---------------------------------------------------------------------------
# Tabel akses rute — DOKUMENTASI, bukan penggerak dispatch.
#
# `_rute_get`/`_rute_post` memanggil handler berurutan, dan urutan itu sendiri
# adalah batas auth. `/murid` ditangani sebelum palang `_lolos_sandi` karena
# permukaan anak memegang pengalihan 303 sendiri; `/admin` (termasuk `/admin/...`)
# dijawab `admin_http` sebelum palang guru, jadi anonim dan guru menerima 404
# yang sama alih-alih 401; siklus `/sesi/` memegang guard asalnya sendiri
# sehingga palang asal POST melewati prefix itu. Menyisipkan modul baru di
# posisi yang salah tidak membuat test lama merah — karena itu tabel ini diuji
# terhadap perilaku nyata (bukan dibaca ulang) oleh
# `__tests__/test_route_access_matrix.py`, dan setiap entri di sini wajib punya
# probe di sana.
#
# Tingkat: "publik" (tanpa identitas), "murid", "guru" (guru atau admin),
# "admin" (pengelola saja), "orang_tua" (akun orang tua; anonim 303 /masuk, peran lain 404. `/orang-tua/kunci`
# dilayani untuk sesi kuki murid: jalan kembali dari mode anak). Urutan entri mengikuti urutan pemeriksaan handler
# pertama di dispatcher. Permukaan yang statusnya ditentukan flag/langganan
# (tautan bearer `/mulai/<token>`, `/langganan`) sengaja tidak dicatat: statusnya
# bukan fungsi tingkat peran. Rute `/pendamping*` sudah dilepas (P10 Fase 4 tahap A).
# Tautan bearer dari email `/surel/{konfirmasi,berhenti}/<token>` (`surel_ortu_http`; publik, GET tanpa efek, POST
# tanpa cek asal seperti `/mulai/`, respons seperti `/ortu/<token>`) juga tidak dicatat.
# `/tka*` (`tka_http`) juga tidak dicatat: statusnya fungsi kelengkapan bahan TKA; selama tertutup semuanya
# berperilaku seperti rute tak dikenal.
AKSES_RUTE_GET: tuple[tuple[str, str], ...] = (
    ("/admin", "admin"),  # `/admin` dan `/admin/...`: 404 untuk anonim & guru
    ("/admin/pesanan", "admin"),  # Fase 3c-4: daftar order admin; sudah tercakup prefix `/admin`
    ("/admin/pesanan/verifikasi", "admin"),  # transfer rekening (tahap 3): detail, pratinjau bukti, rekening
    ("/admin/pesanan/bukti", "admin"),
    ("/admin/pesanan/order", "admin"),  # Fase C: detail order (periksa/refund pindah ke sini; POST tetap di rute lama)
    ("/admin/pesanan/rekening", "admin"),
    ("/admin/harga", "admin"),  # Harga admin: GET tampilan; 404 identik untuk non-admin
    ("/admin/lomba", "admin"),  # Event Lomba (7c): GET daftar, buat, dan ubah; 404 identik untuk non-admin
    ("/admin/sakelar", "admin"),  # sakelar fitur: empat sakelar admin; sudah tercakup prefix `/admin`
    ("/admin/email", "admin"),  # pantauan email orang tua (baca-saja); 404 identik untuk non-admin
    ("/admin/langganan", "admin"),  # F5: antrean bukti langganan Latihan Harian (+ /verifikasi, /bukti); sakelar mati = 404 rute tak dikenal
    ("/admin/pembayaran", "admin"),  # Semua pembayaran: daftar baca-saja Peta + Latihan Harian + Paket Belajar
    ("/admin/bukti-lomba", "admin"),  # Paket Lomba: /verifikasi dan /bukti; terbuka walau sakelar Lomba mati
    ("/admin/kelas", "admin"),  # Paket Belajar: antrean bukti (+ /verifikasi, /bukti); admin tetap terbuka walau sakelar mati
    ("/admin/kelas/kelompok", "admin"),  # Jadwal: detail kelompok Mini Class (GET) dan buat/ubah (POST)
    ("/admin/kelas/private", "admin"),  # Jadwal Private: halaman slot dan pengajuan orang tua (GET)
    ("/admin/jadwal/pengganti", "admin"),  # Panel Guru v2 Fase 5: kelola tawaran guru pengganti (GET)
    ("/admin/honor", "admin"),  # Panel Guru v2 Fase 5b: aturan & rekap honor guru (GET)
    ("/admin/honor/csv", "admin"),  # Panel Guru v2 Fase 5b: ekspor CSV honor guru (GET)
    ("/admin/kelas/serah-terima", "admin"),  # Panel Guru v2 Fase 6 K8: ringkasan serah terima murid (GET)
    ("/admin/kurikulum", "admin"),  # Kurikulum Merdeka: tabel materi per kelas (exact; tanpa query)
    ("/admin/kurikulum/cp-detail", "admin"),  # Detail CP: ringkasan CP, celah, per fase, per topik (exact)
    ("/admin/kurikulum/buat", "admin"),  # Buat soal per bab (`?kelas=&bab=&jumlah=&seed=`); tidak menulis DB
    ("/admin/kurikulum/cp", "admin"),  # Peta kurikulum 3c: halaman ubah pemetaan CP per grup (`?grup=`)
    ("/admin/kurikulum/label", "admin"),  # Peta kurikulum 3d: halaman ubah label awam per topik (`?topik=`)
    ("/admin/kurikulum/cetakan", "admin"),  # Cetakan C2: daftar cetakan per bab (`?kelas=&bab=`); tidak menulis DB
    ("/admin/kurikulum/cetakan/baru", "admin"),  # Cetakan C2: form cetakan baru (`?kelas=&bab=`)
    ("/admin/kurikulum/cetakan/periksa", "admin"),  # Cetakan C2: pola, 10 contoh, kelayakan, riwayat (`?id=`)
    ("/", "publik"),  # landing; guru/admin melihat berandanya sendiri
    ("/admin/masuk", "publik"),
    ("/guru/masuk", "publik"),
    ("/masuk", "publik"),
    ("/daftar", "publik"),
    ("/cek-kemampuan", "publik"),  # funnel: 200 "belum dibuka" bila FUNNEL_AKTIF mati
    ("/paket-coba", "publik"),  # idem; tidak ada handler POST
    ("/contoh-peta-kemampuan", "publik"),  # idem; contoh laporan sintetis
    ("/contoh-peta-kemampuan/lembar", "publik"),  # idem; lembar 1 halaman A4 sintetis (exact, bukan prefix)
    ("/contoh-laporan-perkembangan", "publik"),  # contoh Laporan Perkembangan sintetis (exact); tanpa sakelar dan DB
    ("/aset/", "publik"),
    ("/guru", "guru"),
    ("/ortu", "guru"),  # alias lama beranda guru
    ("/orang-tua", "orang_tua"),  # beranda akun orang tua (exact)
    ("/orang-tua/pin", "orang_tua"),  # buat/ganti PIN (exact); murid mode anak = 303 ke kunci
    ("/orang-tua/selesai-daftar", "orang_tua"),  # sesudah daftar dari iklan (exact); akses sama dengan PIN
    ("/orang-tua/kunci", "orang_tua"),  # kembali dari mode anak (exact): sesi kuki murid
    ("/orang-tua/sandi", "orang_tua"),  # ganti sandi akun (exact)
    ("/orang-tua/email", "orang_tua"),  # alamat email orang tua (exact, `surel_ortu_http`); murid mode anak = 303 ke kunci
    ("/orang-tua/anak/tambah", "orang_tua"),  # tambah anak (exact); gerbang pendaftaran anak
    ("/orang-tua/anak/", "orang_tua"),  # halaman satu anak + `/ruang/<rute lama>` (akun_ortu_ruang); bukan miliknya = 404
    ("/pembayaran", "murid"),  # Satu alamat Pembayaran semua produk (`?produk=`); sakelar produk tetap menutup isinya
    ("/murid", "murid"),  # sebelum palang sandi: 303 ke /masuk tanpa sesi murid
    ("/murid/orang-tua", "murid"),  # F3 halaman orang tua (exact); sakelar DAFTAR_AKUN_ANAK mati = identik rute tak dikenal
    ("/murid/orang-tua/peta", "murid"),  # Laporan Peta Kemampuan lengkap (exact); sakelar DAFTAR_AKUN_ANAK mati = identik rute tak dikenal
    ("/murid/orang-tua/peta/pdf", "murid"),  # Unduhan PDF vektor (exact); tirai PIN dan kepemilikan sama seperti halaman Peta
    # F2c: pesanan Peta Kemampuan dari akun anak (prefix; GET /murid/pesanan, /qr, /pesan). Sakelar
    # DAFTAR_AKUN_ANAK mati = jatuh ke penangan murid biasa (anonim 303 /masuk).
    ("/murid/pesanan", "murid"),
    ("/murid/langganan", "murid"),  # F5: langganan Latihan Harian (exact + /buat /bukti); sakelar LATIHAN_HARIAN mati = jalur murid asing
    ("/murid/latihan-harian", "murid"),  # F4 Latihan Harian (prefix: beranda, /sesi/<id>, /sesi/<id>/ringkasan); sakelar LATIHAN_HARIAN mati = identik rute tak dikenal
    ("/murid/paket", "murid"),  # Paket Belajar 1 Bulan (exact, selalu daftar paket); sakelar PAKET_BELAJAR mati = jalur murid asing
    ("/murid/paket/tagihan", "murid"),  # Paket Belajar: halaman tagihan per kode (?kode=); sakelar mati = jalur murid asing
    ("/murid/paket/hapus", "murid"),  # Paket Belajar: konfirmasi hapus tagihan (?kode=); sakelar mati = jalur murid asing
    ("/murid/paket/kalender.ics", "murid"),  # Paket Belajar: unduh jadwal pertemuan anak (.ics); tanpa jadwal = 404 murid
    ("/murid/paket/pilih", "murid"),  # Jalur B: pilih jadwal (exact); sakelar mati = jalur murid asing
    ("/murid/paket/ringkasan", "murid"),  # Jalur B: ringkasan sebelum bayar (?kode=); sakelar mati = jalur murid asing
    ("/murid/paket/terdaftar", "murid"),  # Jalur B: halaman sudah terdaftar (?kode=); sakelar mati = jalur murid asing
    ("/murid/paket-lomba", "murid"),  # Paket Lomba: halaman Pembayaran (exact); sakelar OSN_LOMBA mati = jalur murid asing
    ("/lembaga", "guru"),  # hanya pemilik les; selain itu 404 identik rute tak dikenal
    ("/sesi/", "guru"),
    ("/lampiran/", "guru"),
    ("/lembar/", "guru"),
    ("/akun", "guru"),
    ("/akun/kontak", "guru"),  # hanya peran guru; admin 404 identik rute tak dikenal
    ("/guru/jadwal", "guru"),  # Jadwal saya (exact, baca-saja): hanya peran guru; admin 404 identik rute tak dikenal
    ("/guru/kelas", "guru"),  # Kelas saya (exact, baca-saja): hanya peran guru; admin 404 identik rute tak dikenal
    ("/guru/kelas/", "guru"),  # detail kelompok `/guru/kelas/<klp_id>`: id cacat/tak ada/milik lain = 404 identik
    ("/guru/pertemuan/", "guru"),  # catat kehadiran & jurnal (GET/POST): hanya peran guru; selain pemilik = 404 identik
    ("/guru/tugas", "guru"),  # Tugas untuk anak (exact, daftar anak): gerbang mati = 404 identik rute tak dikenal
    ("/guru/tugas/", "guru"),  # Tugas untuk anak (GET halaman anak): gerbang mati / selain guru tertaut = 404 identik
    ("/guru/periksa", "guru"),  # Antrean periksa tugas (exact): gerbang mati = 404 identik rute tak dikenal
    ("/guru/periksa/", "guru"),  # Periksa satu tugas (GET): gerbang mati / bukan guru pemilik = 404 identik
    ("/guru/tugas-penilaian", "guru"),  # Panel Guru v2: hub Tugas & Penilaian (3 tab); sakelar v2 mati / selain guru = 404 identik
    ("/guru/lomba", "guru"),  # Panel Guru v2: Lomba (ringkasan, daftar, panel anak); gerbang mati / bukan guru / tanpa anak ditugaskan = 404 identik
    ("/guru/jadwal-tetap", "guru"),  # Usulan jadwal tetap (exact): gerbang mati / selain guru = 404 identik rute tak dikenal
    ("/guru/murid", "guru"),  # Murid saya (exact, baca-saja): sakelar mati / selain guru = 404 identik rute tak dikenal
    ("/guru/murid/", "guru"),  # Profil murid `/guru/murid/<order>`: bukan murid guru ini = 404 identik
    ("/guru/anak/", "guru"),  # Profil anak K2 `/guru/anak/<siswa_id>`: pemilik atau penugasan aktif; selain itu = 404 identik
    ("/guru/cari", "guru"),  # Panel Guru v2: cari murid milik guru (`?q=`); sakelar v2 mati / bukan guru = 404 identik
    ("/guru/jadwal-mengajar", "guru"),  # Panel Guru v2: kalender Jadwal Mengajar; sakelar v2 mati / bukan guru = 404 identik
    ("/guru/notifikasi", "guru"),  # P8a: daftar notifikasi guru (lonceng v2); sakelar v2/notifikasi mati / bukan guru = 404 identik
    ("/guru/honor", "guru"),  # Panel Guru v2 Fase 5b: Riwayat & Honor guru; sakelar mati / bukan guru = 404 identik
    ("/guru/catatan-akhir/", "guru"),  # Catatan akhir paket (K-F): bukan muridnya / paket belum selesai = 404 identik
    # Funnel Fase 2b (setelah palang sandi). `/cek-kemampuan` exact di atas tetap publik;
    # dua rute ini exact, bukan prefix. Sakelar mati: 200 "belum dibuka" (GET).
    ("/cek-kemampuan/mulai", "guru"),
    ("/cek-kemampuan/hasil", "guru"),
    # Funnel Fase 3c-3: status pesanan Paket Coba (exact). Gerbang pembayaran tertutup:
    # `/pesanan` = halaman status jujur, `/pesanan/qr` = 404. `/paket-coba` exact tetap publik.
    ("/pesanan", "guru"),
    ("/pesanan/qr", "guru"),
    # GET `/paket-coba/pesan` (rute POST): gerbang tertutup = halaman status jujur, terbuka =
    # 303 ke `/pesanan`; admin 404 identik. Bukan prefix dari `/paket-coba` publik.
    ("/paket-coba/pesan", "guru"),
    ("/anak/", "guru"),
    ("/laporan/", "guru"),
)

AKSES_RUTE_POST: tuple[tuple[str, str], ...] = (
    ("/admin", "admin"),
    ("/admin/pesanan/periksa", "admin"),  # Fase 3c-4: periksa/refund order; tercakup prefix `/admin`
    ("/admin/pesanan/refund", "admin"),
    ("/admin/pesanan/voucher", "admin"),  # V3 purna: catat voucher dipakai; tinjauan bertanda tangan + sandi ulang
    ("/admin/pesanan/setujui", "admin"),  # transfer rekening (tahap 3): keputusan verifikasi dan rekening
    ("/admin/pesanan/tolak", "admin"),
    ("/admin/pesanan/rekening", "admin"),
    ("/admin/harga", "admin"),  # Harga admin: POST ubah; tinjauan bertanda tangan + sandi ulang
    ("/admin/lomba", "admin"),  # Event Lomba (7c): POST buat, ubah, dan ubah status; token form terikat aksi
    ("/admin/sakelar", "admin"),  # ubah sakelar fitur; tinjauan bertanda tangan + sandi ulang
    ("/admin/iklan/pixel", "admin"),  # ID Meta Pixel: tinjauan bertanda tangan + sandi ulang; tanpa GET
    ("/admin/langganan", "admin"),  # F5: POST /setujui dan /tolak langganan; tinjauan bertanda tangan + sandi ulang
    ("/admin/bukti-lomba", "admin"),  # Paket Lomba: POST /setujui dan /tolak; tinjauan bertanda tangan + sandi ulang
    ("/admin/kelas", "admin"),  # Paket Belajar: POST /setujui, /tolak; tinjauan bertanda tangan + sandi ulang
    ("/admin/kelas/kelompok", "admin"),  # Jadwal: buat kelompok Mini (+ 8 pertemuan)
    ("/admin/kelas/kelompok/ubah", "admin"),  # Jadwal: ubah nama/lokasi/guru/kuota kelompok
    ("/admin/kelas/kelompok/tunggu/hapus", "admin"),  # Daftar tunggu Mini (F2c): hapus entri antre (tinjauan + CSRF; id dari tinjauan)
    ("/admin/kelas/penempatan", "admin"),  # Jadwal: tempatkan order aktif (kelompok/private)
    ("/admin/kelas/penempatan/lepas", "admin"),  # Jadwal: lepas penempatan + sesi private
    ("/admin/kelas/penempatan/pindah", "admin"),  # Jadwal: pindah anggota Mini ke kelompok lain (tinjauan + CSRF, versi penempatan)
    ("/admin/kelas/pertemuan", "admin"),  # Jadwal: ubah tanggal/jam satu pertemuan
    ("/admin/kelas/pertemuan/batal", "admin"),  # Jadwal: batalkan/aktifkan satu pertemuan
    ("/admin/kelas/private/slot", "admin"),  # Jadwal Private: buat slot (tinjauan + CSRF, tanpa sandi ulang)
    ("/admin/kelas/private/slot/batal", "admin"),  # Jadwal Private: batalkan slot (id dari tinjauan)
    ("/admin/kelas/private/setujui", "admin"),  # Jadwal Private: setujui pengajuan (id dari tinjauan)
    ("/admin/kelas/private/tolak", "admin"),  # Jadwal Private: tolak pengajuan (id dari tinjauan)
    ("/admin/kelas/private/pola/setujui", "admin"),  # Jadwal Private pola: setujui (guru + tanggal; id dari tinjauan)
    ("/admin/kelas/private/pola/tolak", "admin"),  # Jadwal Private pola: tolak (id dari tinjauan)
    ("/admin/kelas/private/tawar", "admin"),  # Jadwal Private: tawarkan jam lain (GET pilih guru+chip; POST siapkan pesan WA, tanpa tulis DB)
    ("/admin/kelas/kode-anak", "admin"),  # 3b-5: kode anak (buat/ganti/cabut) di detail order Paket Belajar; token + cookie, tanpa sandi ulang
    ("/admin/guru/kontak", "admin"),  # Fase 0b: admin sunting/hapus nomor WA guru (tinjauan + CSRF + sandi ulang)
    ("/admin/guru/penghargaan", "admin"),  # Penghargaan Guru bintang: admin beri ke Guru terbaik bulan berjalan (tinjauan + CSRF + sandi ulang)
    ("/admin/jadwal/pengganti/tawar", "admin"),  # Panel Guru v2 Fase 5: tawar sesi ke guru pengganti
    ("/admin/jadwal/pengganti/konfirmasi", "admin"),  # Panel Guru v2 Fase 5: konfirmasi tawaran diterima
    ("/admin/jadwal/pengganti/batal", "admin"),  # Panel Guru v2 Fase 5: batalkan penawaran / pengalihan guru pengganti
    ("/admin/honor/aturan", "admin"),  # Panel Guru v2 Fase 5b: simpan aturan persentase & tanggal bayar honor
    ("/admin/honor/bayar", "admin"),  # Panel Guru v2 Fase 5b: tandai honor guru periode tertentu dibayar
    ("/admin/guru/rekening", "admin"),  # Panel Guru v2 Fase 5b: sunting/hapus rekening honor guru
    ("/admin/kelas/pesan-wa/guru", "admin"),  # Panel Guru v2 Fase 6 K9: tandai WA admin->guru terkirim
    ("/admin/kelas/serah-terima", "admin"),  # Panel Guru v2 Fase 6 K8: simpan/terbitkan ringkasan serah terima
    ("/admin/tautan-ortu/putar", "admin"),  # Tautan orang tua: putar tautan anak (tinjauan konfirmasi + token form terikat aksi); tanpa GET
    ("/admin/siswa/pin-hapus", "admin"),  # PIN tirai: admin hapus PIN anak (token form terikat aksi + centang + sandi ulang); tanpa GET
    ("/admin/siswa/kontak", "admin"),  # KP-34: admin sunting nomor WA orang tua anak (tinjauan terikat anak + CSRF + sandi ulang); tanpa GET
    ("/admin/siswa/ortu", "admin"),  # Akun orang tua: sambung, lepas, sandi, nomor, hapus (tinjauan + CSRF + sandi ulang); tanpa GET
    ("/admin/siswa/akses-lomba", "admin"),  # Lomba berbayar: admin beri/cabut akses gratis (alasan wajib; tinjauan terikat anak + CSRF + sandi ulang); tanpa GET
    ("/admin/kurikulum/cp", "admin"),  # ubah pemetaan CP per grup; tinjauan bertanda tangan + sandi ulang
    ("/admin/kurikulum/cp/kembalikan", "admin"),  # kembalikan pemetaan CP ke bawaan kode (aksi dan tinjauan sendiri)
    ("/admin/kurikulum/label", "admin"),  # ubah label awam topik; tinjauan bertanda tangan + sandi ulang
    ("/admin/kurikulum/label/kembalikan", "admin"),  # kembalikan label awam ke bawaan kode (aksi dan tinjauan sendiri)
    ("/admin/kurikulum/cetakan/baru", "admin"),  # Cetakan C2: simpan draf baru; tinjauan (kelas, bab) + sandi ulang
    ("/admin/kurikulum/cetakan/baru/pratinjau", "admin"),  # Cetakan C2: 3 contoh dari isian form baru; tanpa tulis DB
    ("/admin/kurikulum/cetakan/baru/pratinjau-fragmen", "admin"),  # Cetakan N1c: panel 3 contoh untuk pratinjau langsung; tanpa tulis DB
    ("/admin/kurikulum/cetakan/ubah", "admin"),  # ubah draf; tinjauan (id, revisi) + sandi ulang
    ("/admin/kurikulum/cetakan/setujui", "admin"),  # draf -> aktif; uji kelayakan + sandi ulang
    ("/admin/kurikulum/cetakan/nonaktifkan", "admin"),  # aktif -> nonaktif; sandi ulang
    ("/admin/kurikulum/cetakan/aktifkan", "admin"),  # nonaktif -> aktif; uji kelayakan + sandi ulang
    ("/admin/kurikulum/cetakan/draf-ai", "admin"),  # Cetakan C3: minta draf ke AI; tinjauan (kelas, bab) + sandi ulang + kuota
    ("/admin/masuk", "publik"),
    ("/guru/masuk", "publik"),
    ("/masuk", "publik"),  # form publik: dikecualikan dari palang asal
    ("/daftar", "publik"),
    ("/orang-tua/pin", "orang_tua"),  # buat/ganti PIN; guard asal dispatcher
    ("/orang-tua/sandi", "orang_tua"),  # sandi lama + baru; sesi lama mati
    ("/orang-tua/email", "orang_tua"),  # simpan/kirim ulang/berhenti; akun dari sesi, guard asal dispatcher
    ("/orang-tua/anak/tambah", "orang_tua"),  # tambah anak (exact); idempoten menurut token form
    ("/orang-tua/anak/", "orang_tua"),  # `<id>/mulai`: serah terima ke mode anak; `<id>/ruang/...`: rute lama anak itu
    ("/orang-tua/kunci", "orang_tua"),  # PIN atau sandi untuk kembali dari mode anak
    ("/murid/", "murid"),
    ("/murid/orang-tua/pin", "murid"),  # F3: buka tirai dengan PIN; sakelar mati = identik rute tak dikenal
    ("/murid/orang-tua/pin/atur", "murid"),  # F3: pasang/ganti PIN (hanya tirai terbuka atau tanpa PIN)
    ("/murid/orang-tua/pin/hapus", "murid"),  # F3: hapus PIN (tirai terbuka + konfirmasi)
    ("/murid/orang-tua/kode", "murid"),  # 3b-3B: buat/ganti/cabut kode anak; sakelar, PIN, tirai, token di server; mati = jalur murid asing
    ("/murid/orang-tua/tautan", "murid"),  # 3b-3C: setuju/tolak permintaan guru; sakelar, PIN, tirai, token di server; mati = jalur murid asing
    ("/murid/cek/mulai", "murid"),  # F2b: mulai cek dari sesi anak (exact); DAFTAR_AKUN_ANAK + funnel mati = jalur murid asing
    ("/murid/paket-lomba", "murid"),  # Paket Lomba: POST /buat dan /bukti; sakelar OSN_LOMBA mati = jalur murid asing
    ("/murid/pesanan", "murid"),  # F2c: POST pesan/periksa/ulang/buat/tagihan/bukti; anonim 401 (palang sandi)
    ("/murid/langganan", "murid"),  # F5: POST buat tagihan / unggah bukti langganan; sakelar mati = jalur murid asing
    ("/murid/latihan-harian", "murid"),  # F4: POST /mulai dan /sesi/<id>/jawab; sakelar LATIHAN_HARIAN mati = identik rute tak dikenal
    ("/murid/paket", "murid"),  # Paket Belajar: POST buat tagihan / unggah bukti (?kode=); sakelar PAKET_BELAJAR mati = jalur murid asing
    ("/murid/paket/hapus", "murid"),  # Paket Belajar: POST hapus tagihan belum bayar tanpa bukti; sakelar mati = jalur murid asing
    ("/murid/paket/jadwal-private/ajukan", "murid"),  # Jadwal Private: POST ajukan slot (token + slot); sakelar mati = jalur murid asing
    ("/murid/paket/jadwal-private/batal", "murid"),  # Jadwal Private: POST batal pengajuan (token); sakelar mati = jalur murid asing
    ("/murid/paket/jadwal-private/pola", "murid"),  # Jadwal Private pola: POST 2 hari + 1 jam (token); sakelar mati = jalur murid asing
    ("/murid/paket/jadwal-private/pola/batal", "murid"),  # Jadwal Private pola: POST batal pilihan (token); sakelar mati = jalur murid asing
    ("/murid/paket/jadwal-private/otomatis", "murid"),  # Jadwal Private otomatis (K-A): POST kunci 2 hari + jam (token); sakelar mati = 404 murid
    ("/murid/paket/tunggu", "murid"),  # Daftar tunggu Mini (F2c): POST masuk (token + kelompok); sakelar mati = jalur murid asing
    ("/murid/paket/tunggu/keluar", "murid"),  # Daftar tunggu Mini (F2c): POST keluar (token); sakelar mati = jalur murid asing
    ("/lembaga", "guru"),  # `/lembaga/pindah`: pemilik les; guard asal dispatcher
    ("/sesi/", "guru"),  # siklus memegang guard asal sendiri (_baca_form)
    ("/akun", "guru"),
    ("/akun/kontak", "guru"),  # guard asal dispatcher + token form; admin 404
    ("/guru/pertemuan/", "guru"),  # POST catat kehadiran & jurnal: guard asal + token per pertemuan; selain pemilik = 404 identik
    ("/guru/tugas/", "guru"),  # POST tugas untuk anak: guard asal + token per anak; gerbang mati / selain tertaut = 404 identik
    ("/guru/periksa/", "guru"),
    ("/guru/tugas-penilaian/buat", "guru"),  # Panel Guru v2: buat tugas minimal K1; sakelar v2 mati / selain guru = 404 identik  # POST tinjauan tugas: guard asal + token per tugas; gerbang mati / bukan pemilik = 404 identik
    ("/guru/jadwal-tetap", "guru"),  # POST usulan jadwal tetap: guard asal + token; gerbang mati / selain guru = 404 identik
    ("/guru/lomba/hasil", "guru"),  # POST Catat hasil resmi Lomba (7f): guard asal + token; anak bukan milik guru = 404 identik tanpa tulis
    ("/guru/izin", "guru"),  # POST ajukan izin guru (exact): guard asal + token; sakelar izin mati / selain guru = 404 identik
    ("/guru/izin/batal", "guru"),  # POST batal izin milik sendiri (exact): token per izin; milik lain = 404 identik
    ("/guru/pengganti/terima", "guru"),  # Panel Guru v2 Fase 5: guru terima tawaran pengganti
    ("/guru/pengganti/tolak", "guru"),  # Panel Guru v2 Fase 5: guru tolak tawaran pengganti
    ("/guru/notifikasi/baca", "guru"),  # Panel Guru v2 Fase 6: tandai notifikasi guru dibaca
    ("/guru/serah-terima/baca", "guru"),  # Panel Guru v2 Fase 6 K8: tandai ringkasan serah terima dibaca
    ("/guru/murid/kunci-tingkat", "guru"),  # Fase 7-1: guru pasang/lepas kunci tingkat Latihan Harian
    ("/guru/anak/", "guru"),  # P3 3c: POST sesi tab Latihan & Diagnosis; guard guru_akses + token; selain itu 404 identik
    ("/guru/catatan-akhir/", "guru"),  # POST catatan akhir paket: token per order; bukan muridnya = 404 identik
    ("/guru/kelas/", "guru"),  # POST usul pindah (`/guru/kelas/<klp_id>/usul-pindah`): guard asal + token; selain pemilik = 404 identik
    # Funnel Fase 2b: sakelar mati = tak berefek, 404 rute tak dikenal.
    ("/cek-kemampuan/mulai", "guru"),
    ("/cek-kemampuan/tautan", "guru"),
    # Funnel Fase 3c-3: gerbang pembayaran tertutup = tak berefek, 404 rute tak dikenal.
    # `/paket-coba/pesan` juga dilayani GET (lihat AKSES_RUTE_GET); bukan prefix dari `/paket-coba`.
    ("/paket-coba/pesan", "guru"),
    ("/pesanan/periksa", "guru"),
    ("/pesanan/ulang", "guru"),
    ("/pesanan/buat", "guru"),
    # Jalur transfer rekening (tahap 2): gerbang transfer tertutup = tak berefek, 404 rute tak dikenal.
    ("/pesanan/tagihan", "guru"),
    ("/pesanan/bukti", "guru"),  # multipart; body berbatas 5 MiB + overhead
    ("/pesanan/tagihan/ulang", "guru"),  # jendela bayar baru lewat transfer (hanya bila Midtrans tertutup)
)

_POLA_SKRIP_INLINE = re.compile(rb"<script>(.*?)</script>", re.S)

_GAYA_FONT_LOKAL = "style-src 'unsafe-inline'; font-src 'self'; "
_GAYA_FONT_GOOGLE = ("style-src 'unsafe-inline' https://fonts.googleapis.com; "
                     "font-src 'self' https://fonts.gstatic.com; ")


def izin_gaya_font(isi: bytes) -> str:
    """`style-src`/`font-src` dari isi respons: host Google hanya bila halaman memuatnya.

    Semua halaman memakai font merek same-origin (`font_lokal`); host Google tinggal untuk
    Material Symbols di halaman guru nonprivat. Halaman yang tidak memuatnya mendapat
    `style-src`/`font-src` tanpa host pihak ketiga.
    """
    return _GAYA_FONT_GOOGLE if b"fonts.googleapis.com" in isi else _GAYA_FONT_LOKAL


def izin_video(isi: bytes) -> str:
    """Arahan CSP pemutar video "Tonton caranya", menurut markup tombol sungguhan di respons.

    Tombol YouTube menambah `frame-src` (hanya `youtube-nocookie.com`), tombol video sendiri menambah `media-src` (hanya
    `video.jagomat.id`), tanpa tombol kosong: CSP byte-identik dengan sebelum fitur ini (`default-src 'none'` memblokir).
    """
    from lomba_video import ASAL_VIDEO
    from lomba_video_pemutar import HOST_PEMUTAR, ada_tombol_sendiri, ada_tombol_youtube
    frame = f"frame-src {HOST_PEMUTAR}; " if ada_tombol_youtube(isi) else ""
    media = f"media-src {ASAL_VIDEO}; " if ada_tombol_sendiri(isi) else ""
    return frame + media


def _hash_skrip(teks: str) -> str:
    """Sumber CSP `'sha256-…'` untuk isi `<script>` polos (sama dengan hash yang dihitung browser)."""
    import base64
    import hashlib

    return "'sha256-" + base64.b64encode(hashlib.sha256(teks.encode()).digest()).decode("ascii") + "'"


_PEMBUKA_SKRIP = "<script>"
_PENUTUP_SKRIP = "</script>"


def _isi_skrip(markup: str) -> str:
    """Teks di antara `<script>` dan `</script>`: hanya bagian ini yang di-hash browser untuk CSP.

    Gagal keras bila markup bukan satu blok skrip polos, supaya hash tidak diam-diam salah.
    """
    if not (markup.startswith(_PEMBUKA_SKRIP) and markup.endswith(_PENUTUP_SKRIP)):
        raise ValueError("markup skrip harus satu blok <script> polos")
    return markup[len(_PEMBUKA_SKRIP):-len(_PENUTUP_SKRIP)]


def csp_tautan(isi: bytes) -> str:
    """CSP untuk halaman bearer `/mulai/<token>` (anak tanpa login).

    Hash dihitung dari skrip inline yang **benar-benar** ada di respons, karena
    sebagian skrip halaman murid memuat angka sesi/timer (tidak bisa di-hash
    dari konstanta statis). Skrip dengan atribut sengaja tidak dihash: perilaku
    itu fail-closed (skrip diblokir, terlihat saat uji), bukan diam-diam
    diizinkan.
    """
    import base64
    import hashlib

    hash_skrip = [
        base64.b64encode(hashlib.sha256(cocok.group(1)).digest()).decode("ascii")
        for cocok in _POLA_SKRIP_INLINE.finditer(isi)
    ]
    izin_skrip = (
        "script-src " + " ".join("'sha256-" + h + "'" for h in hash_skrip)
        if hash_skrip else "script-src 'none'"
    )
    return (
        "default-src 'none'; img-src 'self' data:; manifest-src 'self'; "
        + izin_gaya_font(isi) + izin_skrip + "; "
        + izin_video(isi) + "connect-src 'self'; form-action 'self'; base-uri 'none'; "
        "frame-ancestors 'none'"
    )


def _permukaan_murid(jalur_mentah: str) -> bool:
    """Benar untuk beranda murid dan semua halaman di bawah `/murid/`; guru, admin, dan publik bukan permukaan murid."""
    jalur = urllib.parse.urlparse(jalur_mentah).path
    return jalur == "/murid" or jalur.startswith("/murid/")


def terapkan_tema_anak_ke_respons(jalur_mentah: str, headers, isi: bytes) -> bytes:
    """Terapkan pilihan tampilan anak (kuki `jagomat_tema`) ke respons halaman murid; permukaan lain dikembalikan apa adanya.

    Titik tunggal untuk kelima permukaan CSS gelap anak (beranda, Latihan Harian/Ulangi, lembar tugas, Latihan Lomba,
    hasil lomba): semuanya dikirim lewat `Penangan._kirim`/`_kirim_privat`. Halaman guru dan admin memuat literal media
    gelap yang sama (`admin_style_theme`) tetapi tidak berjalur `/murid`, jadi tidak pernah tersentuh.
    """
    if not _permukaan_murid(jalur_mentah):
        return isi
    import tema_anak
    return tema_anak.terapkan(isi, tema_anak.baca(headers.get("Cookie", "") if headers is not None else ""))


class Penangan(BaseHTTPRequestHandler):
    # Batas tunggu socket: klien lambat tidak boleh menahan thread tanpa akhir.
    timeout = 15
    # Jangan bocorkan versi interpreter; identitas server tidak perlu publik.
    server_version = "jagomat"
    sys_version = ""

    def finish(self) -> None:
        """Akhiri respons sebelum menguras sisa input secara terbatas.

        POST dapat ditolak sebelum body tiba: menutup socket langsung dapat
        mengirim RST Linux dan memotong respons 401 yang sebenarnya sudah benar.
        FIN sisi tulis memberi klien respons utuh, lalu sisa input dibuang,
        bukan diproses. Jangan percaya Content-Length atau menunggu tanpa batas.
        """
        try:
            super().finish()
        finally:
            try:
                self.connection.shutdown(socket.SHUT_WR)
                tenggat = time.monotonic() + 0.2
                sisa = 64 * 1024
                while sisa > 0:
                    waktu = tenggat - time.monotonic()
                    if waktu <= 0:
                        break
                    self.connection.settimeout(waktu)
                    bagian = self.connection.recv(min(sisa, 8192))
                    if not bagian:
                        break
                    sisa -= len(bagian)
            except OSError:
                # Klien putus/timeout tetap berakhir di cleanup SocketServer.
                pass

    def _kirim(self, isi: bytes, kode: int = 200) -> None:
        import assistant_browser
        from practice_browser import memiliki_latihan
        if (memiliki_latihan(isi) or assistant_browser.memiliki_panel(isi) or assistant_browser.memiliki_bagikan(isi)
                or assistant_browser.memiliki_tinjauan(isi)):
            return self._kirim_privat(isi, kode)
        isi = terapkan_tema_anak_ke_respons(self.path, getattr(self, "headers", None), isi)
        if assistant_browser.memiliki_pilihan_isi(isi):
            isi, _izin_skrip = assistant_browser.lengkapi_respons(isi)
        isi = akun_ortu_ruang.tautan(self, panel_session.tautan(self, isi))
        self.send_response(kode)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(isi)))
        if self._jalur_kredensial():
            self._header_csp_kredensial(isi)
        self.end_headers()
        self.wfile.write(isi)

    def _kirim_privat(self, isi: bytes, kode: int = 200, *, beranda_guru: bool = False,
                      skrip_sandi: bool = False, skrip_cetak: bool = False,
                      skrip_cegah: bool = False) -> None:
        """Respons privat; enhancement terdaftar berhash dengan izin koneksi terbatas.

        `skrip_sandi` (opt-in, halaman murid dengan input PIN) ikut mengizinkan hash `SKRIP_MATA_SANDI`
        yang sudah disetujui, supaya toggle mata tetap jalan di bawah CSP ketat ini. `skrip_cegah` (opt-in,
        halaman cetak sesi guru) mengizinkan hash `SKRIP_CEGAH_KIRIM_GANDA`. `skrip_cetak` (opt-in,
        blok Peta versi 2 di halaman orang tua) mengizinkan hash `SKRIP_CETAK` yang sudah disetujui.
        `SKRIP_BERKAS` (formulir unggah bukti Pembayaran, sudah inline di HTML) diizinkan otomatis, tetapi
        hanya bila markup persisnya ada di respons; tanpa itu hash tidak ditambahkan.
        `SKRIP_BANTU_AI` (tombol salin pertanyaan di halaman orang tua, sudah inline di HTML) diizinkan otomatis
        hanya bila markup persisnya ada di respons. `SKRIP_VIDEO` (tombol "Tonton caranya") sama, dan
        `frame-src`/`media-src` ditambahkan hanya menurut markup tombolnya (`izin_video`).
        """
        import assistant_browser
        from offline_browser import HASH_OFFLINE
        isi = terapkan_tema_anak_ke_respons(self.path, getattr(self, "headers", None), isi)
        isi, izin_skrip = assistant_browser.lengkapi_respons(
            akun_ortu_ruang.tautan(self, panel_session.tautan(self, isi)))
        izin_offline = "'sha256-" + HASH_OFFLINE + "'"
        if izin_skrip.startswith("script-src "):
            izin_skrip = izin_skrip.replace(
                "script-src ", "script-src " + izin_offline + " ", 1)
        else:
            izin_skrip = "script-src " + izin_offline + "; " + izin_skrip
        if skrip_sandi:
            import base64
            import hashlib
            from teacher_style import SKRIP_MATA_SANDI
            hash_sandi = "'sha256-" + base64.b64encode(hashlib.sha256(SKRIP_MATA_SANDI.encode()).digest()).decode() + "'"
            izin_skrip = izin_skrip.replace("script-src ", "script-src " + hash_sandi + " ", 1)
        if skrip_cegah:
            from teacher_style import SKRIP_CEGAH_KIRIM_GANDA
            izin_skrip = izin_skrip.replace(
                "script-src ", "script-src " + _hash_skrip(SKRIP_CEGAH_KIRIM_GANDA) + " ", 1)
        if skrip_cetak:
            from peta_browser import SKRIP_CETAK
            izin_skrip = izin_skrip.replace("script-src ", "script-src " + _hash_skrip(SKRIP_CETAK) + " ", 1)
        from pembayaran_pages import SKRIP_BERKAS
        if SKRIP_BERKAS.encode() in isi:
            izin_skrip = izin_skrip.replace(
                "script-src ", "script-src " + _hash_skrip(_isi_skrip(SKRIP_BERKAS)) + " ", 1)
        from kelas_pilih_komponen import SKRIP_PILIH_JADWAL
        if SKRIP_PILIH_JADWAL.encode() in isi:
            izin_skrip = izin_skrip.replace(
                "script-src ", "script-src " + _hash_skrip(_isi_skrip(SKRIP_PILIH_JADWAL)) + " ", 1)
        from orang_tua_bantu_ai import SKRIP_BANTU_AI
        if SKRIP_BANTU_AI.encode() in isi:
            izin_skrip = izin_skrip.replace(
                "script-src ", "script-src " + _hash_skrip(_isi_skrip(SKRIP_BANTU_AI)) + " ", 1)
        from tka_bahan_browser import SKRIP_BAHAN
        if SKRIP_BAHAN.encode() in isi:
            izin_skrip = izin_skrip.replace(
                "script-src ", "script-src " + _hash_skrip(_isi_skrip(SKRIP_BAHAN)) + " ", 1)
        from lomba_video_pemutar import SKRIP_VIDEO
        if SKRIP_VIDEO.encode() in isi:
            izin_skrip = izin_skrip.replace(
                "script-src ", "script-src " + _hash_skrip(_isi_skrip(SKRIP_VIDEO)) + " ", 1)
        # Halaman privat: tanpa host pihak ketiga; font merek dan manifes aplikasi same-origin.
        izin_gaya = "style-src 'unsafe-inline'; font-src 'self'; manifest-src 'self'; "
        if beranda_guru:
            # Dua skrip shell existing + filter instan chip (disetujui 22 Okt 2026), semuanya
            # berhash; tanpa connect-src karena skrip filter tidak memakai jaringan.
            import base64
            import hashlib
            from guru_browser import HASH_FILTER_GURU
            from teacher_style import SKRIP_MATA_SANDI, SKRIP_CEGAH_KIRIM_GANDA
            hashes = [HASH_FILTER_GURU, HASH_OFFLINE] + [
                base64.b64encode(hashlib.sha256(s.encode()).digest()).decode()
                for s in (SKRIP_MATA_SANDI, SKRIP_CEGAH_KIRIM_GANDA)]
            hash_guru = ' '.join("'sha256-" + h + "'" for h in hashes)
            # Gabungkan, jangan timpa: enhancement beranda membawa hash sendiri
            # dan `connect-src` yang wajib tetap ada. Dedupe perlu karena hash
            # offline sudah disisipkan lebih awal di jalur ini.
            if izin_skrip.startswith("script-src "):
                isi_skrip, _, lain = izin_skrip[len("script-src "):].partition("; ")
                gabung = dict.fromkeys(
                    isi_skrip.split() + ["'sha256-" + h + "'" for h in hashes]
                )
                izin_skrip = ("script-src " + " ".join(gabung)
                              + "; " + (lain.strip() + " " if lain.strip() else ""))
            elif izin_skrip:
                izin_skrip = "script-src " + hash_guru + "; " + izin_skrip
            else:
                izin_skrip = "script-src " + hash_guru + "; "
            izin_gaya = ("style-src 'unsafe-inline' https://fonts.googleapis.com; "
                         "font-src 'self' https://fonts.gstatic.com; manifest-src 'self'; ")
        self.send_response(kode)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(isi)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Robots-Tag", "noindex, nofollow")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; img-src 'self'; " + izin_gaya
            + izin_skrip + izin_video(isi) + "form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
        )
        self.end_headers()
        self.wfile.write(isi)

    def _kirim_json(self, data: dict, kode: int = 200) -> None:
        """Kirim JSON privat untuk aksi halaman yang tidak bernavigasi."""
        isi = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(kode)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(isi)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Robots-Tag", "noindex, nofollow")
        self.end_headers()
        self.wfile.write(isi)

    def _kirim_tautan(self, isi: bytes, kode: int = 200, csp: str | None = None) -> None:
        """Respons tautan bearer: jangan simpan, indeks, atau bocorkan URL.

        `csp` opsional untuk permukaan yang lebih sempit dari halaman murid
        (laporan orang tua); `/mulai/` tidak memakainya dan perilakunya tetap.
        """
        self.send_response(kode)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(isi)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Robots-Tag", "noindex, nofollow")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", csp if csp is not None else csp_tautan(isi))
        self.end_headers()
        self.wfile.write(isi)

    def end_headers(self) -> None:
        """Satu titik penanda "respons sudah keluar" dan header aman default.

        Ditaruh di sini, bukan di tiap rute: ada 17 tempat yang menutup
        header sendiri (redirect 303, berkas lampiran, halaman cetak), dan
        menandai satu per satu pasti terlewat saat rute baru ditambahkan.
        Dipakai `_galat_500` untuk tahu kapan ia harus diam.
        """
        terkirim = getattr(self, "_header_terkirim", set())
        if "x-content-type-options" not in terkirim:
            self.send_header("X-Content-Type-Options", "nosniff")
        if "x-frame-options" not in terkirim:
            self.send_header("X-Frame-Options", "DENY")
        if "referrer-policy" not in terkirim:
            self.send_header("Referrer-Policy", "no-referrer")
        self._sudah_menjawab = True
        super().end_headers()

    def _beranda_saya(self) -> str:
        """Tujuan "Kembali ke beranda" menurut peran; dipakai jalur galat, jadi tidak boleh melempar lagi."""
        import traceback

        try:
            import auth_http
            return auth_http.beranda_peran(self._peran_saya())
        except Exception:
            traceback.print_exc()
            return "/"

    def _galat_500(self) -> None:
        """Respons 500 yang UTUH untuk exception tak terduga.

        Tanpa ini, exception di handler membuat BaseHTTPRequestHandler
        memutus koneksi tanpa menulis apa pun — dan Caddy di depannya
        menerjemahkannya jadi **502 Bad Gateway**: halaman kosong, tanpa
        penjelasan, dan menyesatkan saat diinvestigasi (502 berarti
        "aplikasi mati", padahal aplikasinya hidup dan cuma satu rute yang
        salah). Insiden 3 Sep 2026: KeyError di sesi remedial.

        Traceback TIDAK ikut ke layar — jalur galat sering memegang nama
        anak dan detail internal. Yang teknis dicetak ke log server, satu-
        satunya tempat yang aman untuk itu.
        """
        import traceback

        traceback.print_exc()
        if getattr(self, "_sudah_menjawab", False):
            # Respons sudah keluar: menulis yang kedua merusak yang valid.
            return
        isi = _halaman(JUDUL_GALAT_500, isi_galat_500(self._beranda_saya()))
        try:
            self._kirim(isi, 500)
        except Exception:  # socket sudah putus — tidak ada lagi yang bisa
            traceback.print_exc()  # dilakukan selain mencatatnya

    def handle_one_request(self) -> None:
        """Reset penanda respons tiap permintaan (koneksi bisa keep-alive)."""
        self._sudah_menjawab = False
        self._header_terkirim = set()
        self.ruang_anak = None
        super().handle_one_request()

    def send_header(self, keyword, value) -> None:  # noqa: N802
        """Catat nama header agar `end_headers` menambah default tanpa duplikat."""
        terkirim = getattr(self, "_header_terkirim", None)
        if terkirim is None:
            terkirim = self._header_terkirim = set()
        terkirim.add(str(keyword).lower())
        if keyword.lower() == "location":
            value = akun_ortu_ruang.alamat(
                getattr(self, "ruang_anak", None), panel_session.alamat(getattr(self, "panel", ""), value))
        super().send_header(keyword, value)

    def _baca_tubuh(self, batas: int) -> bytes | None:
        """Baca body POST berbatas ketat; `None` berarti permintaan harus ditolak.

        `Content-Length` negatif, raksasa, ganda, atau `Transfer-Encoding`
        bukan isian sah. Tanpa batas ini `rfile.read(-1)` membaca sampai EOF
        dan klien anonim bisa menahan thread serta memori tanpa akhir.
        """
        headers = self.headers
        if headers.get("Transfer-Encoding"):
            return None
        nilai = headers.get_all("Content-Length", [])
        if len(nilai) != 1:
            return None
        teks = nilai[0].strip()
        if not teks.isascii() or not teks.isdigit():
            return None
        panjang = int(teks)
        if panjang > batas:
            return None
        isi = self.rfile.read(panjang)
        return isi if len(isi) == panjang else None

    def _tolak_isian(self, kode: int = 400) -> None:
        """Balasan generik untuk isian tidak sah; tidak memantulkan nilai klien."""
        judul, isi = isi_isian_ditolak(kode, self._beranda_saya())
        self._kirim(_halaman(judul, isi), kode)

    def _jalur_kredensial(self) -> bool:
        """Halaman yang memuat isian sandi: CSP ketat wajib, termasuk anti-frame."""
        return urllib.parse.urlparse(self.path).path.rstrip("/") in ("/masuk", "/daftar", *panel_session.PINTU)

    def _header_csp_kredensial(self, isi: bytes) -> None:
        """CSP halaman kredensial; hash dihitung dari skrip yang dipakai halaman."""
        import base64
        import hashlib

        from offline_browser import SKRIP_OFFLINE
        from teacher_style import SKRIP_CEGAH_KIRIM_GANDA, SKRIP_MATA_SANDI

        hash_skrip = [
            base64.b64encode(hashlib.sha256(skrip.encode()).digest()).decode()
            for skrip in (SKRIP_OFFLINE, SKRIP_MATA_SANDI, SKRIP_CEGAH_KIRIM_GANDA)
        ]
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; img-src 'self' data:; manifest-src 'self'; "
            + izin_gaya_font(isi)
            + "script-src " + " ".join("'sha256-" + h + "'" for h in hash_skrip)
            + "; form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
        )

    def _asal_sama_post(self) -> bool:
        """Tolak POST lintas situs untuk permukaan non-pembayaran.

        Callback pembayaran dibuktikan tanda tangan penyedia dan sudah ditangani
        sebelum titik ini. `_asal_sama` mengizinkan permintaan tanpa `Origin`
        (form native lama) tetapi menolak `Sec-Fetch-Site: cross-site`;
        token admin tetap diverifikasi terpisah di `admin_http`.
        """
        import admin_security

        headers = getattr(self, "headers", None)
        if headers is None:
            # Shim unit-test dispatch tanpa header; runtime selalu punya headers.
            return True
        try:
            admin_security._asal_sama(headers)
        except PermissionError:
            isi = _halaman("Akses ditolak", "<h1>Permintaan ditolak</h1>")
            self.send_response(403)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(isi)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(isi)
            return False
        return True

    def _ambil_token(self) -> str | None:
        import http.cookies

        raw = self.headers.get("Cookie", "") or ""
        try:
            c = http.cookies.SimpleCookie(raw)
            m = c.get("osn_" + (getattr(self, "panel", "") or "sesi"))
            return m.value if m else None
        except Exception:
            return None

    def _set_cookie(self, token: str | None) -> str:
        import http.cookies

        panel = getattr(self, "panel", "")
        nama = "osn_" + (panel or "sesi")
        if token is None:
            return f"{nama}=; Path=/{panel}; Max-Age=0; HttpOnly; SameSite=Lax"
        c = http.cookies.SimpleCookie()
        c[nama] = token
        c[nama]["path"] = "/" + panel
        c[nama]["httponly"] = True
        c[nama]["samesite"] = "Lax"
        if self._di_https():
            c[nama]["secure"] = True
        c[nama]["max-age"] = str(sessions.TTL_DETIK)
        return c.output(header="").strip()

    def _di_https(self) -> bool:
        """Benar bila permintaan ini memang lewat HTTPS.

        Diputus dari petunjuk yang benar-benar menandai HTTPS —
        X-Forwarded-Proto dari proxy (Caddy di VPS) atau env OSN_HTTPS=1 —
        bukan dari nama host. Dulu Secure dipasang untuk semua host
        non-localhost: di mode LAN (serve.py --jaringan, host 192.168.x.x
        lewat HTTP biasa) peramban anak diam-diam membuang kuki Secure itu,
        sehingga setiap muat-ulang tiba tanpa identitas dan halaman murid
        jadi polos sampai masuk ulang (bug lapangan 1 Sep 2026).
        """
        if os.environ.get("OSN_HTTPS") == "1":
            return True
        return (self.headers.get("X-Forwarded-Proto") or "").strip().lower() == "https"

    def _kredensial(self):
        return auth.dari_header(self.headers.get("Authorization"))

    def _principal(self):
        """Principal cookie atau Basic yang telah divalidasi dan dikanonkan."""
        if not auth.wajib_sandi():
            return None
        if getattr(self, "ruang_anak", None) is not None:
            return akun_ortu_ruang.principal(self)
        principal = sessions.ambil_principal(self._ambil_token())
        panel = getattr(self, "panel", "")
        if panel:
            return principal if principal and principal.peran == panel else None
        if principal is not None:
            return principal
        kred = self._kredensial()
        return sessions.principal_basic(*kred) if kred else None

    def _sesi_atau_basic(self, peran_wajib: str | None = None):
        """Adapter tuple untuk rute murid dari principal bersama."""
        principal = self._principal()
        if principal is None or (
            peran_wajib is not None and principal.peran != peran_wajib
        ):
            return None
        return principal.pengguna, principal.peran

    def _identitas(self) -> tuple[str, str] | None:
        """(pengguna kanonik, peran), atau identitas guru mode lokal."""
        if not auth.wajib_sandi():
            return ("guru", "guru")
        principal = self._principal()
        if principal is None:
            return None
        return principal.pengguna, principal.peran

    def _peran_saya(self) -> str | None:
        ident = self._identitas()
        return ident[1] if ident else None

    def _lolos_sandi(self) -> bool:
        """Palang pengelola (guru/admin). Dilewati kalau berkas sandi tidak ada."""
        if self._peran_saya() in ("guru", "admin"):
            return True

        pesan = _halaman(
            "Perlu masuk",
            '<h1>Perlu masuk</h1><p><a href="/masuk">Masuk</a> untuk melanjutkan.</p>',
        )
        self.send_response(401)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(pesan)))
        self.end_headers()
        self.wfile.write(pesan)
        return False

    def _bisa_lihat_sesi(self, kon, sesi_id: int) -> bool:
        """Akses sesi: admin, pemilik keluarga, atau guru dengan penugasan aktif (`guru_akses`, K1 2 Des 2026).

        Tolakan rute memakai 404, bukan 403 — keberadaan id orang lain
        bukan informasi yang boleh bocor.
        """
        ident = self._identitas()
        if not ident:
            return False
        import guru_akses
        return guru_akses.boleh_sesi(kon, self._principal(), sesi_id, pengguna=ident[0], peran=ident[1])

    def _bisa_lihat_siswa(self, kon, siswa_id: int) -> bool:
        ident = self._identitas()
        if not ident:
            return False
        import guru_akses
        return guru_akses.boleh_siswa(kon, self._principal(), siswa_id, pengguna=ident[0], peran=ident[1])

    def _bisa_lihat_lampiran(self, kon, lampiran_id: int) -> bool:
        if batas_id.di_luar_jangkauan(lampiran_id):
            return False
        lamp = database.ambil_lampiran(kon, lampiran_id)
        if not lamp:
            return False
        return self._bisa_lihat_sesi(kon, int(lamp["sesi_id"]))

    def _proses_foto_terjaga(self, sesi_id, **kwargs):
        """Provider tanpa koneksi belajar route; service memegang fencing final."""
        import sqlite3
        try:
            return lampiran_mod.proses_foto_terjaga(
                database.BAWAAN, sesi_id, principal=self._principal(),
                periksa_principal=self._principal, **kwargs)
        except LookupError:
            return None, 'not_found'
        except (ValueError, RuntimeError, OSError, sqlite3.Error):
            return None, lampiran_mod.PESAN_FOTO_TERTAHAN

    def _kirim_aset(self, nama: str) -> None:
        """Berkas brand statis dari allow-list brand.ASET.

        Nama diperiksa lewat dict, bukan digabung ke path — traversal `../`
        mustahil secara konstruksi. Nama tak dikenal dijawab 404 dengan body
        yang sama seperti halaman lain, jadi rute ini bukan oracle untuk
        menebak isi filesystem.
        """
        got = brand.berkas(nama)
        if got is None:
            return self._kirim(_halaman("404", "<h1>Halaman tidak ada</h1>"), 404)
        isi, mime = got
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(isi)))
        # Berkasnya tidak pernah berubah tanpa berganti nama.
        self.send_header("Cache-Control", "public, max-age=31536000, immutable")
        self.end_headers()
        self.wfile.write(isi)

    def send_response(self, code, message=None) -> None:
        """Satu titik untuk menangkap kode status bagi metrik runtime."""
        self._status_metrik = code
        super().send_response(code, message)

    def do_GET(self) -> None:  # noqa: N802
        """Pembungkus jaring pengaman — rutenya di _rute_get."""
        awal = self._mulai_metrik()
        try:
            try:
                self._rute_get()
            except Exception as exc:
                metrik_runtime.catat_galat_sqlite(exc)
                self._galat_500()
        finally:
            metrik_runtime.selesai_ukur(awal, "GET", self.path, self._status_metrik)

    def do_POST(self) -> None:  # noqa: N802
        """Pembungkus jaring pengaman — rutenya di _rute_post."""
        awal = self._mulai_metrik()
        try:
            try:
                self._rute_post()
            except Exception as exc:
                metrik_runtime.catat_galat_sqlite(exc)
                self._galat_500()
        finally:
            metrik_runtime.selesai_ukur(awal, "POST", self.path, self._status_metrik)

    def _mulai_metrik(self) -> float:
        """Reset status (handler dipakai ulang oleh keep-alive) lalu mulai stopwatch."""
        self._status_metrik = 0
        return metrik_runtime.mulai_ukur()

    def do_HEAD(self) -> None:  # noqa: N802
        """HEAD dijawab eksplisit: monitor tidak perlu 501, isi tetap tidak dikirim."""
        self.send_response(405)
        self.send_header("Allow", "GET, POST")
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _rute_get(self) -> None:
        panel_session.siapkan(self)
        akun_ortu_ruang.siapkan(self)
        jalur = urllib.parse.urlparse(self.path).path.rstrip("/") or "/"
        if jalur in panel_session.PINTU:
            import auth_http
            return auth_http.tangani_get(self, "/masuk")
        # Runtime pembayaran produksi (fail-closed) dicoba sekali per server sebelum
        # permukaan pembayaran mana pun; tanpa secret sah, seluruh sakelar tetap OFF.
        import subscription_produksi
        subscription_produksi.pastikan_terpasang(self.server)
        import subscription_callback
        if subscription_callback.tangani_get(self, jalur):
            return
        import subscription_produksi_http
        if subscription_produksi_http.tangani_get(self, jalur):
            return
        import subscription_http
        if subscription_http.tangani_get(self, jalur):
            return
        import admin_http
        import ai_http

        if admin_http.tangani_get(self, jalur):
            return
        if jalur == "/akun" and admin_http.tangani_akun_admin(self):
            return
        if ai_http.tangani_get(self, jalur):
            return
        if jalur == "/admin" or jalur.startswith("/admin/"):
            return admin_http.tidak_ada(self)
        import share_http
        if share_http.tangani_tautan_get(self, jalur):
            return
        import tautan_ortu_http  # `/ortu/<token>` tanpa login (sebelum palang); `/ortu` tetap alias guru
        if tautan_ortu_http.tangani_get(self, jalur):
            return
        import surel_ortu_http  # `/surel/...` publik dan `/orang-tua/email`; sebelum akun_ortu_http dan palang login
        if surel_ortu_http.tangani_get(self, jalur):
            return
        import funnel_http
        if funnel_http.tangani_get(self, jalur):
            return
        import tka_http  # Tryout TKA: publik sebagian; tertutup atau jalur asing = False (rute tak dikenal)
        if tka_http.tangani_get(self, jalur):
            return
        import public_http
        if public_http.tangani_get(self, jalur):
            return
        import auth_http
        if auth_http.tangani_get(self, jalur):
            return
        import registration_http
        if registration_http.tangani_get(self, jalur):
            return
        import policy_http
        if policy_http.tangani_get(self, jalur):
            return
        import teacher_http
        if teacher_http.tangani_beranda_get(
            self, jalur, self.path, halaman_utama=halaman_utama_stitch
        ):
            return
        import akun_ortu_http  # akun orang tua: sebelum palang guru, tidak bergantung sakelar pendaftaran
        if akun_ortu_http.tangani_get(self, jalur):
            return
        if jalur == "/murid" or jalur.startswith("/murid/") or jalur == "/pembayaran":
            if akun_ortu_ruang.tertutup_untuk_murid(self, jalur):  # anak berwali: halaman ini milik akun orang tua
                return akun_ortu_http.ke_layar_kunci(self)
            import pembayaran_http  # Satu alamat Pembayaran semua produk (keputusan Pemilik 30 Nov 2026)
            if pembayaran_http.tangani_get(self, jalur, self.path):
                return
            import contest_http  # Latihan Lomba: harus sebelum student_http (yang menjawab 404 sisanya)
            if contest_http.tangani_get(self, jalur, self.path):
                return
            import pesanan_murid_http  # F2c: pesanan Peta Kemampuan dari akun anak (di balik sakelar)
            if pesanan_murid_http.tangani_get(self, jalur, self.path):
                return
            import harian_langganan_murid_http  # F5: langganan Latihan Harian (di balik sakelar LATIHAN_HARIAN)
            if harian_langganan_murid_http.tangani_get(self, jalur, self.path):
                return
            import lomba_paket_murid_http  # Paket Lomba (di balik sakelar OSN_LOMBA); mati = False
            if lomba_paket_murid_http.tangani_get(self, jalur, self.path):
                return
            import harian_http  # F4: Latihan Harian (di balik sakelar LATIHAN_HARIAN); mati = False
            if harian_http.tangani_get(self, jalur, self.path):
                return
            import kelas_murid_http  # Paket Belajar 1 Bulan (di balik sakelar PAKET_BELAJAR); mati = False
            if kelas_murid_http.tangani_get(self, jalur, self.path):
                return
            import student_http
            student_http.tangani_get(self, jalur, self.path)
            return
        if not self._lolos_sandi():
            return
        import kontak_http
        if kontak_http.tangani_get(self, jalur):
            return
        import cek_http
        if cek_http.tangani_get(self, jalur):
            return
        import pesanan_http
        if pesanan_http.tangani_get(self, jalur):
            return
        import lembaga_http
        if lembaga_http.tangani_get(self, jalur):
            return
        import guru_jadwal_http  # Jadwal dan Kelas saya (baca-saja, peran guru); selain guru = 404 identik
        if guru_jadwal_http.tangani_get(self, jalur):
            return
        import guru_pertemuan_http  # Catat kehadiran & jurnal pertemuan (peran guru); selain pemilik = 404 identik
        if guru_pertemuan_http.tangani_get(self, jalur):
            return
        import guru_tugas_http  # Tugas untuk anak (peran guru); gerbang mati / selain guru tertaut = 404 identik
        if guru_tugas_http.tangani_get(self, jalur):
            return
        import guru_murid_http  # Murid saya + profil murid (peran guru); sakelar mati / bukan muridnya = 404 identik
        if guru_murid_http.tangani_get(self, jalur):
            return
        import guru_cari  # Panel Guru v2: cari murid milik guru; sakelar v2 mati / selain guru = 404 identik
        if guru_cari.tangani_get(self, jalur):
            return
        import guru_panel_http  # Panel Guru v2: kalender Jadwal Mengajar; sakelar v2 mati / selain guru = 404 identik
        if guru_panel_http.tangani_kalender_get(self, jalur):
            return
        import guru_honor_http  # Panel Guru v2 Fase 5b: Riwayat & Honor guru; sakelar mati / selain guru = 404 identik
        if guru_honor_http.tangani_get(self, jalur):
            return
        import guru_notifikasi_http  # P8a: layar Notifikasi (lonceng v2); sakelar mati / selain guru = 404 identik
        if guru_notifikasi_http.tangani_get(self, jalur):
            return
        import guru_catatan_akhir_http  # Catatan akhir paket (K-F); sakelar mati / bukan muridnya = 404 identik
        if guru_catatan_akhir_http.tangani_get(self, jalur):
            return
        import guru_jadwal_tetap_http  # Usulan jadwal tetap (peran guru); gerbang mati / selain guru = 404 identik
        if guru_jadwal_tetap_http.tangani_get(self, jalur):
            return
        import guru_lomba_http  # Panel Guru v2: Lomba (GET /guru/lomba); gerbang mati / bukan guru = 404 identik
        if guru_lomba_http.tangani_get(self, jalur, self.path):
            return
        import peta_laporan_guru_http  # D1-2: laporan Peta untuk orang tua ditulis Guru; sebelum penangkap /anak/
        if peta_laporan_guru_http.tangani_get(self, jalur):
            return
        import contest_guru_http  # Latihan Lomba (riwayat anak untuk guru/admin): sebelum penangkap /anak/
        if contest_guru_http.tangani_get(self, jalur, self.path):
            return
        import session_prep
        if teacher_http.tangani_persiapan_get(
            self, jalur, halaman_persiapan=session_prep.halaman_persiapan
        ):
            return
        import attachment_http
        if attachment_http.tangani_get(self, jalur):
            return
        import session_http
        if session_http.tangani_hapus_get(
            self, jalur, halaman_konfirmasi=halaman_konfirmasi_hapus
        ):
            return
        if session_http.tangani_get(
            self,
            jalur,
            self.path,
            halaman_cetak=halaman_sesi_cetak,
            halaman_sesi=halaman_sesi_stitch,
        ):
            return
        if session_http.tangani_lembar_get(
            self, jalur, halaman_lembar=halaman_lembar
        ):
            return
        import account_http
        if account_http.tangani_get(
            self, jalur, self.path, halaman=halaman_akun
        ):
            return
        if teacher_http.tangani_profil_get(
            self,
            jalur,
            self.path,
            halaman_anak=halaman_anak,
            halaman_laporan=halaman_laporan,
        ):
            return
        self._kirim(_halaman("404", "<h1>Halaman tidak ada</h1>"), 404)

    def _halaman_masuk_stitch(self, galat: str = "", *, lanjut: str = "") -> bytes:
        """Façade kompatibel untuk renderer login milik ``auth_http``."""
        import auth_http
        return auth_http.halaman_masuk(galat, lanjut=lanjut, panel=getattr(self, "panel", ""))

    def _handle_masuk(self, data: dict) -> None:
        """Façade kompatibel untuk login yang kini dimiliki ``auth_http``."""
        import auth_http
        auth_http.proses_masuk(self, data)

    def _rute_post(self) -> None:
        panel_session.siapkan(self)
        akun_ortu_ruang.siapkan(self)
        jalur = urllib.parse.urlparse(self.path).path.rstrip("/")
        if jalur in panel_session.PINTU:
            import auth_http
            if self._asal_sama_post():
                auth_http.tangani_post(self, "/masuk")
            return
        import subscription_produksi
        subscription_produksi.pastikan_terpasang(self.server)
        import subscription_callback
        if subscription_callback.tangani_post(self, jalur):
            return
        import subscription_produksi_http
        if subscription_produksi_http.tangani_post(self, jalur):
            return
        import subscription_http
        if subscription_http.tangani_post(self, jalur):
            return
        # Callback pembayaran sudah ditangani di atas dengan tanda tangan penyedia.
        # Form publik (masuk/daftar/tautan bearer, termasuk `/surel/...` dari email) punya pembatas laju/token sendiri
        # dan sebagian peramban lama mengirim `Origin: null` tanpa Fetch Metadata;
        # permukaan guru/admin/murid di bawah ini wajib lolos cek asal yang sama.
        # Siklus belajar punya guard asalnya sendiri (`learning_cycle_http._baca_form`);
        # jangan mendahuluinya supaya status/pesan kontraknya tetap utuh.
        siklus = jalur.startswith("/sesi/") or jalur.startswith("/siklus/")
        publik = jalur in ("/masuk", "/daftar") or jalur.startswith(("/mulai/", "/surel/"))
        if not (publik or siklus) and not self._asal_sama_post():
            return
        import admin_http
        import ai_http

        if admin_http.tangani_post(self, jalur):
            return
        if ai_http.tangani_post(self, jalur):
            return
        if jalur == "/admin" or jalur.startswith("/admin/"):
            return admin_http.tidak_ada(self)
        import policy_http
        if policy_http.tangani_post(self, jalur):
            return
        import sensor_http
        if sensor_http.tangani_post(self, jalur):
            return
        import product_analytics_http as analitik
        if analitik.tangani_post(self, jalur):
            return
        import share_http
        if share_http.tangani_tautan_post(self, jalur):
            return
        import tautan_ortu_http  # POST `/ortu/<token>`: PIN tirai tautan orang tua; setelah _asal_sama_post
        if tautan_ortu_http.tangani_post(self, jalur):
            return
        import surel_ortu_http  # POST `/surel/...` (publik) dan `/orang-tua/email` (setelah _asal_sama_post)
        if surel_ortu_http.tangani_post(self, jalur):
            return
        import akun_ortu_http  # akun orang tua dan layar kunci; setelah _asal_sama_post
        if akun_ortu_ruang.tertutup_untuk_murid(self, jalur):
            return akun_ortu_http.tidak_ada_post(self)
        import contest_http  # setelah _asal_sama_post; sebelum student_http
        if contest_http.tangani_post(self, jalur):
            return
        import cek_murid_http  # F2b: cek kemampuan dari sesi anak; sebelum _lolos_sandi, gerbang mati = False
        if cek_murid_http.tangani_post(self, jalur):
            return
        import pesanan_murid_http  # F2c: POST pesanan dari akun anak; setelah _asal_sama_post
        if pesanan_murid_http.tangani_post(self, jalur):
            return
        import harian_langganan_murid_http  # F5: POST langganan dari akun anak; setelah _asal_sama_post
        if harian_langganan_murid_http.tangani_post(self, jalur):
            return
        import lomba_paket_murid_http  # Paket Lomba: POST dari akun anak; setelah _asal_sama_post, mati = False
        if lomba_paket_murid_http.tangani_post(self, jalur):
            return
        import harian_http  # F4: POST Latihan Harian; setelah _asal_sama_post, mati = False
        if harian_http.tangani_post(self, jalur):
            return
        import kelas_murid_http  # Paket Belajar: POST dari akun anak; setelah _asal_sama_post, mati = False
        if kelas_murid_http.tangani_post(self, jalur):
            return
        if akun_ortu_http.tangani_post(self, jalur):
            return
        import student_http
        if student_http.tangani_post(self, jalur):
            return
        import auth_http
        if auth_http.tangani_post(self, jalur):
            return
        import registration_http
        if registration_http.tangani_post(self, jalur):
            return
        if not self._lolos_sandi():
            return

        import kontak_http
        if kontak_http.tangani_post(self, jalur):
            return
        import cek_http
        if cek_http.tangani_post(self, jalur):
            return
        import pesanan_http
        if pesanan_http.tangani_post(self, jalur):
            return
        import pesanan_transfer_http
        if pesanan_transfer_http.tangani_post(self, jalur):
            return
        import lembaga_http
        if lembaga_http.tangani_post(self, jalur):
            return
        import guru_pengganti_http  # Panel Guru v2 Fase 5: terima/tolak tawaran & simpan persiapan (sebelum guru_pertemuan_http)
        if guru_pengganti_http.tangani_post(self, jalur):
            return
        import guru_notifikasi_http  # Panel Guru v2 Fase 6: tandai notifikasi & serah terima dibaca
        if guru_notifikasi_http.tangani_post(self, jalur):
            return
        import guru_harian_kunci_http  # Fase 7-1: pasang/lepas kunci tingkat Latihan Harian
        if guru_harian_kunci_http.tangani_post(self, jalur):
            return
        import guru_sesi_v2_http  # P3 3c: POST sesi tab Latihan & Diagnosis (`/guru/anak/<sid>/sesi`)
        if guru_sesi_v2_http.tangani_post(self, jalur):
            return
        import guru_pertemuan_http  # POST catat kehadiran & jurnal; setelah _lolos_sandi dan guard asal
        if guru_pertemuan_http.tangani_post(self, jalur):
            return
        import guru_tugas_http  # POST tugas untuk anak; setelah _lolos_sandi dan guard asal
        if guru_tugas_http.tangani_post(self, jalur):
            return
        import guru_jadwal_tetap_http  # POST usulan jadwal tetap; setelah _lolos_sandi dan guard asal
        if guru_jadwal_tetap_http.tangani_post(self, jalur):
            return
        import guru_lomba_http  # POST Catat hasil Lomba; setelah _lolos_sandi dan guard asal
        if guru_lomba_http.tangani_post(self, jalur):
            return
        import guru_izin_http  # POST ajukan/batal izin guru; setelah _lolos_sandi dan guard asal
        if guru_izin_http.tangani_post(self, jalur):
            return
        import guru_catatan_akhir_http  # POST catatan akhir paket (K-F); setelah _lolos_sandi dan guard asal
        if guru_catatan_akhir_http.tangani_post(self, jalur):
            return
        import guru_usul_pindah  # POST usul pindah kelompok Mini (Panel Guru); sakelar mati / bukan pemilik = 404 identik
        if guru_usul_pindah.tangani_post(self, jalur):
            return

        if share_http.tangani_guru_post(self, jalur):
            return
        import peta_laporan_guru_http  # D1-2: POST buat/catatan/terbitkan/hapus; hanya peran guru
        if peta_laporan_guru_http.tangani_post(self, jalur):
            return
        import contest_guru_http  # Mode Lomba per anak (pengaturan Guru): setelah _lolos_sandi dan _asal_sama_post
        if contest_guru_http.tangani_post(self, jalur):
            return

        import account_http
        if account_http.tangani_post(
            self,
            jalur,
            proses=proses_akun,
            halaman=halaman_akun,
            peta_section=PETA_SECTION_AKUN,
        ):
            return

        import session_http
        if (
            jalur.startswith("/siklus/")
            or (jalur.startswith("/sesi/")
                and jalur.endswith(("/konfirmasi", "/tinjauan", "/batalkan")))
        ):
            import learning_cycle_http

            return learning_cycle_http.tangani(self, jalur, _halaman)

        if session_http.tangani_pembuatan_diagnostik(
            self,
            jalur,
            acak_seed=random.randint,
        ):
            return

        if session_http.tangani_pembuatan_biasa(
            self,
            jalur,
            buat_sesi=buat_sesi_seed_baru,
            topik_bawaan=TOPIK_BAWAAN,
            daftar_topik=daftar_topik,
        ):
            return

        import attachment_http
        if attachment_http.tangani_post(self, jalur):
            return

        if session_http.tangani_hapus_post(
            self,
            jalur,
            halaman_konfirmasi=halaman_konfirmasi_hapus,
            bersihkan_berkas=lampiran_mod.bersihkan_berkas,
        ):
            return

        if session_http.tangani_review_post(
            self,
            jalur,
            simpan_review=simpan_sesi,
            halaman_sesi=halaman_sesi_stitch,
        ):
            return
        return self._kirim(_halaman("404", "<h1>Tidak ada</h1>"), 404)

    def log_message(self, *a) -> None:  # senyapkan log akses
        pass
