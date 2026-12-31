"""Renderer halaman admin "Email orang tua" (`/admin/email`): murni, baca-saja, tanpa form dan tombol pengubah.

Isinya: baris status pengiriman, kartu angka, rincian gagal per jenis, dan dua daftar akun (nomor disamarkan).
"""
from __future__ import annotations

import html
from typing import Optional

import admin_pola
from admin_surel_ortu import Angka, AkunBaris, DaftarAkun, Pantauan

RUTE = "/admin/email"
SECTION = "sakelar"  # tanpa butir menu sendiri; menyorot Sakelar fitur tempat tautannya berada
JUDUL = "Email orang tua"
SUBJUDUL = "Pengiriman email ke orang tua: jatah hari ini, antrean, kegagalan, dan alamat."
JEJAK = (("Sakelar fitur", "/admin/sakelar"), (JUDUL, None))

STATUS_JALAN = "Pengiriman berjalan"
STATUS_TANPA_KUNCI = "Pengiriman mati: kunci Resend belum dipasang"
STATUS_JATAH_HABIS = "Jatah hari ini habis"
STATUS_TAK_TERBACA = "Keadaan pengiriman belum terbaca"
KETERANGAN_TERKIRIM = ("Terkirim berarti diterima layanan email. Alamat yang salah ketik tetap terhitung terkirim, "
                       "jadi lihat juga daftar belum dikonfirmasi.")
KETERANGAN_BELUM = ("Mungkin alamatnya salah atau emailnya masuk Spam. Minta orang tua membuka Email di halaman "
                    "orang tua, lalu Kirim ulang atau ganti alamat.")
JUDUL_GALAT = "Angka email belum terbaca"
KALIMAT_GALAT = ("Data email sedang tidak bisa dibuka. Angka tidak ditampilkan supaya tidak muncul nol yang keliru. "
                 "Coba muat ulang sebentar lagi.")
JUDUL_GAGAL = "Gagal 7 hari terakhir per jenis"
KOSONG_GAGAL = "Tidak ada email gagal dalam 7 hari terakhir."
JUDUL_BELUM = "Belum dikonfirmasi lebih dari 24 jam"
KOSONG_BELUM = "Tidak ada akun yang menunggu konfirmasi lebih dari 24 jam."
JUDUL_AKUN_GAGAL = "Akun dengan email gagal dalam 7 hari"
KOSONG_AKUN_GAGAL = "Tidak ada akun dengan email gagal dalam 7 hari terakhir."
CATATAN_KONTAK = "Nomor dan data anak belum terbaca, jadi belum bisa ditampilkan."
NOMOR_TAK_ADA = "Nomor tidak diketahui"
ANAK_TAK_ADA = "Belum tersambung ke anak"


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _status(pantauan: Pantauan):
    """(kalimat, label chip, nada chip). Kunci kosong diperiksa lebih dulu karena diketahui walau DB rusak."""
    if not pantauan.kunci_terpasang:
        return STATUS_TANPA_KUNCI, "Mati", "bahaya"
    if pantauan.angka is None:
        return STATUS_TAK_TERBACA, "Belum terbaca", "perhatian"
    if pantauan.angka.jatah_habis:
        return STATUS_JATAH_HABIS, "Jatah habis", "perhatian"
    return STATUS_JALAN, "Berjalan", "baik"


def _baris_status(pantauan: Pantauan) -> str:
    kalimat, label, nada = _status(pantauan)
    return ('<section class="admin-kartu admin-status-baris" aria-label="Status pengiriman"><h2>%s</h2>%s</section>'
            % (_e(kalimat), admin_pola.chip(label, nada)))


def _kartu_angka(judul: str, nilai: str, keterangan: str = "") -> str:
    ket = '<span>%s</span>' % _e(keterangan) if keterangan else ""
    return ('<article class="admin-kartu admin-stat"><h2>%s</h2><div><strong>%s</strong>%s</div></article>'
            % (_e(judul), _e(nilai), ket))


def _kartu(angka: Angka) -> str:
    isi = (
        _kartu_angka("Terkirim 24 jam", "%d / %d" % (angka.terkirim, angka.batas), "semua email, dibanding jatah")
        + _kartu_angka("Konfirmasi terkirim", "%d / %d" % (angka.terkirim_konfirmasi, angka.batas_konfirmasi),
                       "24 jam terakhir")
        + _kartu_angka("Ganti sandi terkirim", "%d / %d" % (angka.terkirim_sandi, angka.batas_sandi),
                       "24 jam terakhir")
        + _kartu_angka("Antre sekarang", str(angka.antre), "menunggu dikirim")
        + _kartu_angka("Gagal 7 hari", str(angka.gagal_pekan))
        + _kartu_angka("Alamat aktif", str(angka.alamat_aktif), "%d belum dikonfirmasi · %d berhenti"
                       % (angka.alamat_menunggu, angka.alamat_berhenti))
    )
    return ('<section class="admin-hari-angka" aria-label="Angka email">%s</section>'
            '<p class="admin-meta">%s</p>' % (isi, _e(KETERANGAN_TERKIRIM)))


def _kepala(judul: str) -> str:
    return '<div class="admin-kartu-kepala"><h2>%s</h2></div>' % _e(judul)


def _catatan(kalimat: str) -> str:
    return '<p class="admin-meta admin-kartu-catatan">%s</p>' % _e(kalimat)


def _tabel(judul: str, kolom: tuple, baris: str) -> str:
    kepala = "".join('<th scope="col">%s</th>' % _e(nama) for nama in kolom)
    return ('<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="%s">'
            '<table class="admin-tabel admin-tabel-kartu"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
            % (_e(judul), kepala, baris))


def _bagian(judul: str, isi: str) -> str:
    return ('<section class="admin-kartu admin-kartu-tabel" aria-label="%s">%s%s</section>'
            % (_e(judul), _kepala(judul), isi))


def _gagal_per_jenis(angka: Angka) -> str:
    if not angka.gagal_per_jenis:
        return _bagian(JUDUL_GAGAL, _catatan(KOSONG_GAGAL))
    baris = "".join('<tr><td data-l="Jenis">%s</td><td data-l="Gagal">%d</td></tr>' % (_e(label), jumlah)
                    for label, jumlah in angka.gagal_per_jenis)
    return _bagian(JUDUL_GAGAL, _tabel(JUDUL_GAGAL, ("Jenis", "Gagal"), baris))


def _tanggal(baku: str) -> str:
    return admin_pola.tanggal_wib(baku + "Z")  # waktu email = UTC naif; tanpa "Z" dibaca sebagai WIB


def _tautan_anak(siswa_id: Optional[int]) -> str:
    if siswa_id is None:
        return _e(ANAK_TAK_ADA)
    return admin_pola.tombol_baris("Buka data anak", "/admin?section=siswa&id=%d&tab=orang_tua" % siswa_id)


def _baris_akun(akun: AkunBaris, label_waktu: str) -> str:
    return ('<tr><td data-l="Nomor WhatsApp">%s</td><td data-l="%s">%s</td><td data-l="Anak">%s</td></tr>'
            % (_e(akun.nomor_samar or NOMOR_TAK_ADA), _e(label_waktu), _e(_tanggal(akun.waktu)),
               _tautan_anak(akun.siswa_id)))


def _daftar_akun(judul: str, daftar: DaftarAkun, *, label_waktu: str, kosong: str, catatan: str = "") -> str:
    judul_jumlah = "%s (%d)" % (judul, daftar.total)
    isi = _catatan(catatan) if catatan else ""
    if not daftar.baris:
        return _bagian(judul_jumlah, isi + _catatan(kosong))
    baris = "".join(_baris_akun(akun, label_waktu) for akun in daftar.baris)
    isi += _tabel(judul, ("Nomor WhatsApp", label_waktu, "Anak"), baris)
    if daftar.total > len(daftar.baris):
        isi += _catatan("Menampilkan %d dari %d akun." % (len(daftar.baris), daftar.total))
    return _bagian(judul_jumlah, isi)


def _isi(pantauan: Pantauan) -> str:
    kontak = "" if pantauan.kontak_terbaca else _catatan(CATATAN_KONTAK)
    return (
        _kartu(pantauan.angka)
        + _gagal_per_jenis(pantauan.angka)
        + kontak
        + _daftar_akun(JUDUL_BELUM, pantauan.belum_konfirmasi, label_waktu="Email terkirim", kosong=KOSONG_BELUM,
                       catatan=KETERANGAN_BELUM)
        + _daftar_akun(JUDUL_AKUN_GAGAL, pantauan.gagal_dikirim, label_waktu="Gagal pada", kosong=KOSONG_AKUN_GAGAL)
    )


def halaman(pantauan: Pantauan) -> str:
    """Isi <main> halaman pantauan."""
    if pantauan.angka is None:
        isi = admin_pola.galat_kartu(JUDUL_GALAT, KALIMAT_GALAT, RUTE)
    else:
        isi = _isi(pantauan)
    return '<div class="admin-surel-ortu admin-ringkasan">%s%s</div>' % (_baris_status(pantauan), isi)


def tautan_pengaturan() -> str:
    """Tautan dari halaman Sakelar fitur ke halaman pantauan."""
    return ('<p class="admin-meta">Email ke orang tua: <a class="admin-tautan-teks" href="%s">'
            'lihat pengiriman dan alamat</a>.</p>' % RUTE)
