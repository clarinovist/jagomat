"""Markup kartu "Akun orang tua" di detail anak admin (plan 24 Des 2026, F5b). Tanpa I/O.

`hidden(nama_aksi)` memberi field csrf dan tinjauan yang terikat aksi itu; dibuat pemanggil. Nomor yang diterima
modul ini sudah tersamar.
"""
from __future__ import annotations

from typing import Callable, NamedTuple

import admin_akses_dialog
import admin_komponen
import admin_verifikasi_pages as vp
from admin_komponen import e

RUTE_DASAR = "/admin/siswa/ortu/"
MAKS_ALASAN = 200
KELAS_TOMBOL = "admin-tombol admin-tombol-sekunder"

_INGAT_LOGIN_ANAK = "Kalau orang tua itu tahu sandi anak, setel ulang sandi login anak di tab Login."
PESAN = {
    "ortu-sambung": "Anak tersambung ke akun orang tua.",
    "ortu-lepas": "Sambungan akun orang tua dilepas. Anak keluar dari semua perangkat. " + _INGAT_LOGIN_ANAK,
    "ortu-nomor": "Nomor WhatsApp akun orang tua diganti.",
    "ortu-hapus": "Akun orang tua dihapus. Data belajar dan akun anak tetap. " + _INGAT_LOGIN_ANAK,
}
KABAR_SANDI = "Sandi akun orang tua %s sudah disetel ulang."
KABAR_SAMBUNG_SANDI = "Anak tersambung. Sandi akun orang tua %s disetel ulang. Kirim sandi baru ke nomor itu."
PERINGATAN_TANPA_MURID = ("Anak ini belum punya login murid aktif, jadi belum akan tampil di akun orang tua. "
                          "Buat login murid di tab Login.")
PERINGATAN_SANDI_SAMBUNG = ("Sandi akun ini akan disetel ulang, karena belum pasti pendaftarnya pemilik nomor itu. "
                            "Kirim sandi baru hanya ke nomor WhatsApp yang sudah Anda cocokkan.")
KONFIRMASI_LEPAS = ("Lepas %s dari akun orang tua %s? Anak ini tidak lagi tampil di akun itu dan halaman orang tua "
                    "di akun anak terbuka lagi. Anak keluar dari semua perangkat. Data belajar, pesanan, dan sandi login "
                    "anak tidak berubah.")
KONFIRMASI_SANDI = ("Setel ulang sandi akun orang tua %s? Sandi lama langsung tidak berlaku dan sesi masuk orang tua "
                    "di akun itu keluar. Sandi baru tampil sekali.")
KONFIRMASI_HAPUS = ("Hapus akun orang tua %s? %d anak dilepas dari akun ini, nomor login dan PIN dihapus, dan orang "
                    "tua tidak bisa masuk lagi. Anak keluar dari semua perangkat; data belajar, pesanan, dan akun murid "
                    "tetap. "
                    "Tidak bisa dibatalkan.")
PENERIMA = admin_akses_dialog.Penerima(
    "Salin pesan untuk orang tua", "Akun", "Halo Ayah/Bunda, ini sandi baru akun orang tua Jagomat.",
    "Masuk memakai nomor WhatsApp Ayah/Bunda. Simpan baik-baik; admin tidak bisa melihat sandi ini lagi.",
    "Pesan untuk orang tua sudah disalin. Tempel di WhatsApp orang tua.")


class Sambungan(NamedTuple):
    """Keadaan akun orang tua yang tersambung ke anak yang sedang dibuka."""
    nama_anak: str
    nomor_samar: str
    sejak: str
    jumlah_anak: int


def _rincian(baris) -> str:
    return '<dl class="admin-rincian">%s</dl>' % "".join(
        "<dt>%s</dt><dd>%s</dd>" % (e(label), e(nilai)) for label, nilai in baris)


def _alasan() -> str:
    return ('<label>Alasan (wajib)<input name="alasan" type="text" required maxlength="%d" autocomplete="off">'
            '</label>' % MAKS_ALASAN)


def _isian_nomor(label: str) -> str:
    return ('<label>%s<input name="wa" type="tel" inputmode="tel" required maxlength="20" autocomplete="off" '
            'placeholder="08… atau +628…"></label>' % e(label))


def _form(nama_aksi: str, hidden: Callable[[str], str], isi: str, tombol: str, *, konfirmasi: str = "",
          kelas: str = KELAS_TOMBOL) -> str:
    atribut = ' data-konfirmasi="%s"' % e(konfirmasi) if konfirmasi else ""
    return ('<form method="post" action="%s%s"%s>%s%s<button class="%s" type="submit">%s</button></form>'
            % (RUTE_DASAR, nama_aksi, atribut, hidden(nama_aksi), isi, kelas, e(tombol)))


def _lipat(judul: str, form: str) -> str:
    return admin_komponen.lipat_aksi(judul, KELAS_TOMBOL, '<div class="admin-form-pendek">%s</div>' % form)


def bungkus(isi: str, pesan: str = "", *, ada_murid: bool = True) -> str:
    """Kartu lengkap: kabar sesudah aksi (kode tak dikenal diabaikan), peringatan login murid, lalu isi."""
    kabar = '<p class="admin-kartu admin-catatan" role="status">%s</p>' % e(PESAN[pesan]) if pesan in PESAN else ""
    peringatan = "" if ada_murid else '<p class="admin-catatan">%s</p>' % e(PERINGATAN_TANPA_MURID)
    return '%s<section class="admin-kartu" id="akun-ortu"><h2>Akun orang tua</h2>%s%s</section>' % (
        kabar, peringatan, isi)


def belum_tersambung(hidden: Callable[[str], str]) -> str:
    isi = _isian_nomor("Nomor WhatsApp akun orang tua") + _alasan()
    return ('<p class="admin-meta">Belum tersambung. Orang tua harus sudah mendaftar dengan nomor itu.</p>'
            '<div class="admin-form-pendek">%s</div>' % _form("tinjau", hidden, isi, "Tinjau sambungan"))


def belum_tuntas(hidden: Callable[[str], str]) -> str:
    isi = _alasan() + vp.SANDI
    konfirmasi = "Selesaikan penghapusan akun orang tua? Akun itu dihapus dan tidak bisa dibatalkan."
    return ('<p class="admin-catatan" role="alert">Penghapusan akun orang tua sebelumnya belum tuntas.</p>'
            '<div class="admin-form-pendek">%s</div>'
            % _form("hapus", hidden, isi, "Selesaikan penghapusan", konfirmasi=konfirmasi,
                    kelas="admin-tombol admin-bahaya"))


def bermasalah() -> str:
    return ('<p class="admin-catatan" role="alert">Sambungan anak ini menunjuk akun yang bukan akun orang tua. '
            'Tidak ada aksi di sini; periksa datanya.</p>')


def tersambung(data: Sambungan, hidden: Callable[[str], str]) -> str:
    rincian = _rincian((("Status", "Tersambung"), ("Nomor WhatsApp", data.nomor_samar),
                        ("Tersambung sejak", data.sejak), ("Anak di akun ini", str(data.jumlah_anak))))
    dasar = _alasan() + vp.SANDI
    lepas = _form("lepas", hidden, dasar, "Lepas sambungan",
                  konfirmasi=KONFIRMASI_LEPAS % (data.nama_anak, data.nomor_samar))
    sandi = _form("sandi", hidden, dasar, "Setel ulang sandi", konfirmasi=KONFIRMASI_SANDI % data.nomor_samar)
    nomor = _form("nomor", hidden, _isian_nomor("Nomor WhatsApp baru") + dasar, "Ganti nomor")
    hapus = _form("hapus", hidden, dasar, "Hapus akun orang tua", kelas="admin-tombol admin-bahaya",
                  konfirmasi=KONFIRMASI_HAPUS % (data.nomor_samar, data.jumlah_anak))
    return rincian + _lipat("Lepas sambungan…", lepas) + _lipat("Setel ulang sandi…", sandi) + _lipat(
        "Ganti nomor WhatsApp…", nomor) + _lipat("Hapus akun orang tua…", hapus)


def tinjauan_sambung(nama_anak: str, nomor_samar: str, anak_lain: int, alasan: str, hidden_lengkap: str,
                     kembali: str, *, sandi_disetel: bool) -> str:
    """Langkah kedua: ringkasan sebelum menyambungkan. `hidden_lengkap` = csrf dan tinjauan aksi sambung."""
    peringatan = '<p class="admin-catatan">%s</p>' % e(PERINGATAN_SANDI_SAMBUNG) if sandi_disetel else ""
    rincian = _rincian((("Anak", nama_anak), ("Nomor akun orang tua", nomor_samar),
                        ("Sudah ada di akun itu", "%d anak lain" % anak_lain), ("Alasan", alasan)))
    return ('<section class="admin-kartu"><h2>Tinjau sambungan akun orang tua</h2>%s'
            '<p class="admin-meta">Pastikan nomor ini milik orang tua anak tersebut. Sesudah tersambung, halaman '
            'orang tua di akun anak ditutup dan dipakai dari akun orang tua.</p>%s'
            '<div class="admin-form-pendek"><form method="post" action="%ssambung">%s'
            '<input type="hidden" name="alasan" value="%s">%s'
            '<button class="admin-tombol" type="submit">Sambungkan</button></form></div>'
            '<p><a class="admin-tautan" href="%s">Batal</a></p></section>'
            % (rincian, peringatan, RUTE_DASAR, hidden_lengkap, e(alasan), vp.SANDI, e(kembali)))
