"""Render admin "Tawarkan jam lain" (Private): pilih guru + chip jam kosong (P9-5), dan form tawaran jam kosong untuk
permintaan jam penuh (F2). Tombol mencatat tawaran lalu kembali ke antrean Pesan WhatsApp; pesan dan nomor orang tua
hanya tampil di antrean admin itu.

Murni render, semua nilai di-escape.
"""
from __future__ import annotations

import html
from typing import Mapping, Optional, Sequence

import admin_verifikasi_pages as vp
import kontrol_slot
from jadwal_private_pola_aturan import teks_pola
from jadwal_private_tawar import Chip, tanggal_teks

RUTE = "/admin/kelas/private/tawar"
RUTE_MINTA = "/admin/kelas/private/tawar-minta"
RUTE_KEMBALI = "/admin/kelas/private"
AKSI_TAWAR_MINTA = "jadwal_private_tawar_minta"
JUDUL = "Tawarkan jam lain"
SUBJUDUL = "Pilih jam kosong guru, lalu catat tawaran. Pesan WhatsApp muncul di antrean Pesan WhatsApp."
COPY_TOMBOL = "Tawarkan jam lain"
COPY_TOMBOL_MINTA = "Tawarkan jam ini"
COPY_PILIH_GURU = "Pilih guru"
COPY_LIHAT = "Lihat jam kosong"
COPY_MINTA_PENUH = "Semua jam pilihan sudah penuh; tidak ada jam yang bisa ditawarkan."
COPY_TANPA_CHIP = ("Tidak ada jam kosong untuk guru ini pada dua hari pilihan orang tua (bentrok dengan jadwal guru, "
                   "di luar jam tetap guru, atau melewati masa akses paket). Coba guru lain atau tolak pola ini.")
COPY_CATATAN = ("Tawaran dicatat setelah dipilih, dan pesannya belum dikirim. Kirim dari antrean Pesan WhatsApp, lalu "
                "tandai terkirim. Orang tua membalas dengan mengajukan pola baru di halaman orang tua.")
COPY_MINTA = ("Pilih salah satu jam yang masih kosong. Tawaran dicatat dan pesannya muncul di antrean Pesan WhatsApp; "
              "tanpa nama guru. Orang tua memilih jam itu sendiri di halaman orang tua.")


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
    """chip None = guru belum dipilih; kosong = tidak ada jam kosong."""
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


def form_tawar_minta(minta_id: int, pilihan: Sequence[Mapping], token: Mapping) -> str:
    """Form tawaran jam penuh: pilih satu kode grid yang masih tidak penuh (dicek ulang di server)."""
    slot = kontrol_slot.pilih_slot("kode", pilihan, legend="Jam kosong")
    if not slot:
        return '<p class="admin-meta">%s</p>' % _e(COPY_MINTA_PENUH)
    return ('<form method="post" action="%s" class="admin-form-pendek"><p class="admin-meta">%s</p>%s'
            '<input type="hidden" name="id" value="%d">%s'
            '<button class="admin-tombol admin-tombol-sekunder" type="submit">%s</button></form>'
            % (RUTE_MINTA, _e(COPY_MINTA), _hidden(token), minta_id, slot, _e(COPY_TOMBOL_MINTA)))
