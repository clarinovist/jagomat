"""Renderer murni kartu "Meta Pixel" di Pengaturan layanan (tanpa I/O, tanpa JS baru).

ID Pixel tampil penuh: bukan rahasia, memang terlihat di kode halaman. Semua nilai dinamis di-escape; waktu tampil WIB.
"""
from __future__ import annotations

from typing import Mapping, Optional, Tuple

import admin_labels as L
import nama_akun
from admin_komponen import badge_aktif, baris_aksi, e, kartu_baris, teks_meta

RUTE = "/admin/iklan/pixel"
ID_KARTU = "pixel-iklan"
AKSI_SIMPAN = "simpan_pixel"
FIELD_ID = "pixel_id"
PANJANG_ID_MAKS = 20
ZONA_UTC = "+00:00"  # waktu tersimpan UTC tanpa zona; `L.tanggal` menganggap yang tanpa zona sebagai WIB
HASIL_TERSIMPAN = "pixel_tersimpan"
COPY_TERSIMPAN = "Pengaturan Meta Pixel tersimpan."

JUDUL = "Meta Pixel (iklan Facebook dan Instagram)"
JUDUL_BARIS = "Di mana Pixel berjalan"
COPY_MATI = "Belum diisi, jadi Meta belum menerima apa pun dari jagomat.id."
COPY_KETERANGAN = ("Hanya berjalan untuk pengunjung yang datang dari tautan iklan (?dari=iklan), di halaman depan dan "
                   "sesudah berhasil daftar. Tidak pernah dipasang di halaman anak.")
COPY_PETUNJUK = ("Angka 10 sampai 20 digit dari Meta Events Manager, bagian Setelan. Kosongkan lalu simpan untuk "
                 "mematikan. Jangan isi token atau kunci akses di sini.")
COPY_TANPA_SESI = "Tampilan baca-saja. Masuk melalui formulir untuk mengubah ID Pixel."
COPY_GALAT_BACA = ("Pengaturan Meta Pixel sedang tidak bisa dibaca, jadi belum bisa diubah dari sini. "
                   "Minta operator memeriksa server.")
COPY_GALAT_ISIAN = "ID Pixel harus 10 sampai 20 angka, tanpa huruf. Tidak ada yang diubah."
COPY_GALAT_KONFLIK = ("ID Pixel sudah diubah sejak halaman ini dibuka. Buka ulang Pengaturan layanan lalu coba lagi. "
                      "Tidak ada yang diubah.")
COPY_GALAT_LAYANAN = ("Pengaturan Meta Pixel sedang tidak bisa disimpan. Tidak ada yang diubah. "
                      "Minta operator memeriksa server.")

Token = Tuple[str, str]


def _form(pixel: Optional[str], token: Token) -> str:
    csrf, tinjauan = token
    return (
        '<form class="admin-form-bagian admin-form-pendek" method="post" action="%s">'
        '<input type="hidden" name="csrf" value="%s"><input type="hidden" name="tinjauan" value="%s">'
        '<label>ID Pixel<input type="text" name="%s" inputmode="numeric" pattern="[0-9]*" maxlength="%d" '
        'autocomplete="off" value="%s"></label><p class="admin-meta">%s</p>'
        '<label>Sandi admin<input type="password" name="reauth" required autocomplete="current-password"></label>'
        '<button class="admin-tombol" type="submit">Simpan ID Pixel</button></form>'
        % (RUTE, e(csrf), e(tinjauan), FIELD_ID, PANJANG_ID_MAKS, e(pixel or ""), e(COPY_PETUNJUK))
    )


def _ringkasan(keadaan, peta_nama: Mapping[str, str]) -> str:
    if keadaan.pixel is None:
        return COPY_MATI
    return "ID %s. Diperbarui %s oleh %s." % (
        keadaan.pixel, L.tanggal("%s%s" % (keadaan.diperbarui, ZONA_UTC)), nama_akun.nama(keadaan.oleh, peta_nama))


def _baris(pixel: Optional[str], token: Optional[Token]) -> str:
    if token is None:
        return baris_aksi(JUDUL_BARIS, teks_meta(COPY_KETERANGAN) + teks_meta(COPY_TANPA_SESI), "", "")
    return baris_aksi(JUDUL_BARIS, teks_meta(COPY_KETERANGAN), "Ubah ID" if pixel else "Isi ID", _form(pixel, token))


def kartu(keadaan, token: Optional[Token], *, peta_nama: Optional[Mapping[str, str]] = None) -> str:
    """Kartu dari `meta_pixel_atur.Keadaan`. `token` = (csrf, tinjauan); None = baca-saja tanpa form."""
    return kartu_baris(ID_KARTU, JUDUL, badge_aktif(keadaan.pixel is not None, "Aktif", "Mati"),
                       _baris(keadaan.pixel, token), isi_atas=teks_meta(_ringkasan(keadaan, peta_nama or {})))


def kartu_galat() -> str:
    """Pengganti kartu saat penyimpanan tak terbaca; bagian lain halaman tetap tampil."""
    return ('<section class="admin-kartu admin-galat" id="%s" role="alert"><h2>Meta Pixel: belum bisa dibaca</h2>'
            '<p>%s</p></section>' % (ID_KARTU, e(COPY_GALAT_BACA)))
