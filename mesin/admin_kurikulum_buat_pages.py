"""Renderer HTML halaman admin "Pratinjau soal" per bab Kurikulum Merdeka (tanpa JS; soal tidak disimpan).

Dulu bernama "Buat soal"; rute `/admin/kurikulum/buat` tetap sama supaya bookmark lama tidak putus.
Badan soal memakai renderer lembar cetak yang ada (`render._badan_soal`), bukan renderer baru.
Jejak, subjudul, dan tombol Buat ulang dibangun di sini untuk kepala halaman (mockup `L.pratinjau`).
"""
from __future__ import annotations

from typing import Optional
from urllib.parse import urlencode

import admin_pola
import kurikulum_buat_soal as buat
import kurikulum_kelas as kk
from admin_komponen import e, opsi
from admin_kurikulum_cetakan_pages import baris_soal
from admin_kurikulum_tab import TAB_KURIKULUM, tab_kurikulum
from render import _badan_soal
from template_labels import nama_tipe_soal

RUTE = "/admin/kurikulum/buat"
RUTE_UTAMA = "/admin/kurikulum"
JUDUL_JEJAK = "Pratinjau soal"
KALIMAT_SUBJUDUL = "contoh acak, tidak disimpan. Untuk dipakai anak, guru membuatnya lewat Tugas."
JUDUL_SUB_MATERI = "Sub-materi bab ini"
LABEL_BUAT_ULANG = "Buat ulang dengan soal lain"
LABEL_TAUTAN_TETAP = "Tautan tetap soal ini"
CATATAN_CETAK = "Untuk mencetak halaman ini, gunakan Cetak di browser."
LABEL_KUNCI = "Kunci:"  # mockup Pratinjau soal; halaman cetakan periksa tetap "Kunci jawaban:"
PESAN_TANPA_PELATIH = "Bab ini belum punya jenis soal di kelas %d."
PESAN_TERTUTUP = "Jenis soal bab ini sudah ada di kode, tetapi belum dinyalakan di server ini, jadi belum bisa dibuatkan contoh."


def url_buat(kelas: int, bab: int, jumlah: int, seed: Optional[int] = None) -> str:
    kueri = {"kelas": kelas, "bab": bab, "jumlah": jumlah}
    if seed is not None:
        kueri["seed"] = seed
    return "%s?%s" % (RUTE, urlencode(kueri))


def subjudul(bab: kk.Bab) -> str:
    """Subjudul kepala: nama bab, lalu keterangan bahwa contoh ini acak dan tidak disimpan (mockup)."""
    return "%s · %s" % (bab.judul, KALIMAT_SUBJUDUL)


def jejak() -> str:
    """Jejak di atas judul: Kurikulum › Pratinjau soal (butir terakhir tebal, tanpa tautan)."""
    return admin_pola.jejak([("Kurikulum", RUTE_UTAMA), (JUDUL_JEJAK, None)])


def aksi_kepala(kelas: int, bab: int, jumlah: int) -> str:
    """Tombol utama "Buat ulang dengan soal lain" di kepala halaman: seed baru, jumlah yang sama."""
    return '<a class="admin-tombol" href="%s">%s</a>' % (e(url_buat(kelas, bab, jumlah)), e(LABEL_BUAT_ULANG))


def _form(kelas: int, bab: int, jumlah: int, seed: int) -> str:
    pilihan = "".join(opsi(str(j), str(j), str(jumlah)) for j in buat.JUMLAH_PILIHAN)
    return (
        '<form method="get" action="%s" class="admin-form-cari kur-layar">'
        '<input type="hidden" name="kelas" value="%d"><input type="hidden" name="bab" value="%d">'
        '<input type="hidden" name="seed" value="%d">'
        '<label>Jumlah soal<select name="jumlah">%s</select></label>'
        '<button class="admin-tombol" type="submit">Tampilkan</button></form>'
    ) % (RUTE, kelas, bab, seed, pilihan)


def _pil_nomor(nomor: int) -> str:
    return admin_pola.chip("Soal %d" % nomor)


def _baris_cetakan(item: buat.ItemSoalCetakan) -> str:
    return "<li>%s<p class=\"admin-meta\">%s</p>%s</li>" % (
        _pil_nomor(item.nomor), e("Cetakan: %s" % item.judul), baris_soal(item.soal, LABEL_KUNCI))


def _baris_item(item: buat.Item) -> str:
    if isinstance(item, buat.ItemSoalCetakan):
        return _baris_cetakan(item)
    s = item.soal
    return ('<li>%s<div class="kur-soal">%s</div>'
            '<p class="kur-kunci"><strong>%s</strong> %s</p></li>'
            % (_pil_nomor(item.nomor), _badan_soal(s, item.paket, "buat-%d" % item.nomor),
               e(LABEL_KUNCI), e(s.kunci)))


def _isi_soal(kelas: int, hasil: buat.HasilBuat) -> str:
    if not hasil.ada_pelatih:
        return '<p class="admin-kartu admin-catatan" role="note">%s</p>' % e(PESAN_TANPA_PELATIH % kelas)
    if not hasil.bisa_dibuat:
        return '<p class="admin-kartu admin-catatan" role="note">%s</p>' % e(PESAN_TERTUTUP)
    kurang = ""
    if len(hasil.item) < hasil.jumlah_diminta:
        kurang = '<p class="admin-meta">Hanya %d dari %d soal yang berhasil dibuat tanpa kembar: variasi bab ini sudah habis.</p>' % (
            len(hasil.item), hasil.jumlah_diminta)
    tutup = ""
    if hasil.template_tertutup:
        tutup = '<p class="admin-meta">Belum dinyalakan, tidak ikut dibuat: %s.</p>' % e(
            ", ".join(nama_tipe_soal(t) for t in hasil.template_tertutup))
    tampil = '<p class="admin-meta">Menampilkan %d soal contoh</p>' % len(hasil.item)
    return '<section class="admin-kartu">%s%s%s<ol class="kur-soal-daftar">%s</ol></section>' % (
        tampil, kurang, tutup, "".join(_baris_item(i) for i in hasil.item))


def _aksi_kartu(kelas: int, bab: int, jumlah: int, seed: int) -> str:
    """Seed dan tautan tetap soal ini (tombol kecil); Buat ulang ada di kepala halaman."""
    return '<div class="kur-aksi-baris kur-layar"><span class="admin-meta">Seed %d</span>%s</div>' % (
        seed, admin_pola.tombol_baris(LABEL_TAUTAN_TETAP, url_buat(kelas, bab, jumlah, seed)))


def halaman(kelas: int, bab: kk.Bab, hasil: buat.HasilBuat, jumlah: int, seed: int) -> str:
    """Isi halaman Pratinjau soal untuk satu bab; `seed` sudah final (diundi pemanggil bila tak diberikan)."""
    sub = "".join("<li>%s</li>" % e(x) for x in bab.sub_materi)
    return (
        tab_kurikulum(TAB_KURIKULUM)
        + ('<section class="admin-kartu kur-pratinjau-sub"><p><strong>%s</strong></p><ul>%s</ul>%s%s'
           '<p class="admin-meta kur-layar">%s</p></section>' % (
               JUDUL_SUB_MATERI, sub, _form(kelas, bab.nomor, jumlah, seed),
               _aksi_kartu(kelas, bab.nomor, jumlah, seed), e(CATATAN_CETAK)))
        + _isi_soal(kelas, hasil)
    )
