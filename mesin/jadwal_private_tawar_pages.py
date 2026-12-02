"""Render admin "Tawarkan jam lain" (Private): pilih guru + chip jam kosong, lalu kartu pesan WhatsApp siap kirim.

Murni render, semua nilai di-escape. Nomor orang tua hanya dirender sebagai `href` wa.me di halaman respons admin (pola
antrean WA); tidak pernah di query, redirect, atau teks lain. Tanpa nama atau kontak orang tua selain itu.
"""
from __future__ import annotations

import html
from typing import Mapping, Optional, Sequence

import admin_verifikasi_pages as vp
from jadwal_private_pola_aturan import teks_pola
from jadwal_private_tawar import Chip, tanggal_teks

RUTE = "/admin/kelas/private/tawar"
RUTE_KEMBALI = "/admin/kelas/private"
JUDUL = "Tawarkan jam lain"
SUBJUDUL = "Pilih jam kosong guru, lalu kirim tawaran ke orang tua lewat WhatsApp."
COPY_TOMBOL = "Tawarkan jam lain"
COPY_PILIH_GURU = "Pilih guru"
COPY_LIHAT = "Lihat jam kosong"
COPY_TANPA_CHIP = ("Tidak ada jam kosong untuk guru ini pada dua hari pilihan orang tua (bentrok dengan jadwal guru, "
                   "di luar jam tetap guru, atau melewati masa akses paket). Coba guru lain atau tolak pola ini.")
COPY_CATATAN = ("Tidak ada yang disimpan: pesan hanya disiapkan. Orang tua membalas dengan mengajukan pola baru di "
                "halaman orang tua.")
COPY_TANPA_WA = "Orang tua belum punya nomor WhatsApp tersimpan; pesan tidak bisa dibuka di WhatsApp."
COPY_TANPA_URL = "Anak ini belum punya tautan orang tua aktif: buat tautan dulu; pesan tidak bisa dibuka di WhatsApp."
COPY_BUKA_WA = "Buka WhatsApp"


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _hidden(token: Mapping) -> str:
    return vp._hidden(token["csrf"], token["tinjauan"])


def _opsi_guru(guru: Mapping[str, str], terpilih: str) -> str:
    opsi = ['<option value="">%s</option>' % _e(COPY_PILIH_GURU)]
    for akun, nama in sorted(guru.items(), key=lambda x: x[1].casefold()):
        opsi.append('<option value="%s"%s>%s</option>' % (_e(akun), " selected" if akun == terpilih else "", _e(nama)))
    return "".join(opsi)


def _ringkas(pola, label_anak: str) -> str:
    return ('<section class="admin-kartu"><h2>%s</h2><p>Pola yang diajukan: %s</p>'
            '<p class="admin-meta"><a class="admin-tautan" href="%s">Kembali ke Jadwal Private</a></p></section>'
            % (_e(label_anak), _e(teks_pola(pola.hari_a, pola.hari_b, pola.jam)), RUTE_KEMBALI))


def _form_chip(pola_id: int, guru_id: str, chip: Chip, token: Mapping) -> str:
    return ('<form method="post" action="%s" class="admin-form-baris">%s'
            '<input type="hidden" name="id" value="%d"><input type="hidden" name="guru_id" value="%s">'
            '<input type="hidden" name="jam" value="%s">'
            '<button class="admin-chip" type="submit">%s WIB · mulai %s</button></form>'
            % (RUTE, _hidden(token), pola_id, _e(guru_id), _e(chip.jam), _e(chip.jam.replace(":", ".")),
               _e(tanggal_teks(chip.tanggal_mulai))))


def halaman_pilih(pola, label_anak: str, guru: Mapping[str, str], guru_id: str, chip: Optional[Sequence[Chip]],
                  token: Mapping) -> str:
    """`chip` None = guru belum dipilih; kosong = tidak ada jam kosong."""
    pilih = ('<section class="admin-kartu admin-form-pendek"><form method="get" action="%s">'
             '<input type="hidden" name="id" value="%d">'
             '<label>Guru<select name="guru" required>%s</select></label>'
             '<button class="admin-tombol" type="submit">%s</button></form></section>'
             % (RUTE, pola.id, _opsi_guru(guru, guru_id), _e(COPY_LIHAT)))
    if chip is None:
        hasil = ""
    elif not chip:
        hasil = '<p class="admin-kartu admin-catatan" role="note">%s</p>' % _e(COPY_TANPA_CHIP)
    else:
        hasil = ('<section class="admin-kartu"><h2>Jam kosong</h2><div class="admin-chip-baris">%s</div>'
                 '<p class="admin-meta">%s</p></section>'
                 % ("".join(_form_chip(pola.id, guru_id, c, token) for c in chip), _e(COPY_CATATAN)))
    return _ringkas(pola, label_anak) + pilih + hasil


def halaman_pesan(pola, label_anak: str, chip: Chip, teks: str, tautan_wa: Optional[str], ada_wa: bool,
                  ada_url: bool) -> str:
    """Kartu pesan siap kirim. Tombol WhatsApp hanya bila `tautan_wa` ada; selain itu sebabnya disebut."""
    if tautan_wa:
        aksi = ('<a class="admin-tombol" href="%s" target="_blank" rel="noopener noreferrer">%s</a>'
                % (_e(tautan_wa), _e(COPY_BUKA_WA)))
    else:
        aksi = '<p class="admin-meta">%s</p>' % _e(COPY_TANPA_WA if not ada_wa else COPY_TANPA_URL)
    kartu = ('<section class="admin-kartu"><h2>Pesan tawaran</h2>'
             '<p>Jam tawaran: %s WIB, mulai %s.</p><blockquote class="admin-pesan">%s</blockquote>%s'
             '<p class="admin-meta">%s</p>'
             '<p class="admin-meta"><a class="admin-tautan" href="%s">Kembali ke Jadwal Private</a></p></section>'
             % (_e(chip.jam.replace(":", ".")), _e(tanggal_teks(chip.tanggal_mulai)), _e(teks), aksi, _e(COPY_CATATAN),
                RUTE_KEMBALI))
    return _ringkas(pola, label_anak) + kartu
