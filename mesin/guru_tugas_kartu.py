"""Kartu tugas guru di beranda anak (`/murid`): "Tugas pertemuan N" dengan tenggat, progres, dan hasil setelah terkirim.

Gerbang `guru_tugas_aturan.guru_tugas_aktif()`. Gerbang mati, tanpa tugas yang tampil, atau galat baca -> "" (beranda
tidak berubah). Tugas dibaca hanya untuk `siswa_id` dari sesi murid lewat `tugas_anak_baca`.

Palang murid: tugas yang BELUM dikirim hanya menampilkan jumlah soal yang sudah diisi, tanpa skor. Skor benar/total dan
nomor soal yang dibahas guru hanya untuk tugas yang SUDAH dikirim (keputusan Pemilik O1, 29 Nov 2026). Kunci, malrule,
dan kode diagnosis tidak pernah dibaca. Tugas yang sesinya tidak ada atau dibatalkan dibuang sebelum batas jumlah tampil.
"""
from __future__ import annotations

import html
import logging
import sqlite3
from datetime import date
from typing import FrozenSet, List, Optional, Tuple

import format_tanggal
import guru_catatan_dasar as catatan
import guru_tugas_aturan as aturan
import guru_tugas_dasar as dasar
import les_anak_style
import les_anak_teks as teks
import perjalanan_les_kartu
import tugas_anak_baca as tab

_log = logging.getLogger(__name__)

GALAT_BACA = (dasar.GalatTugas, catatan.GalatCatatanSesi, sqlite3.Error, ValueError, OSError)
JUDUL = "Tugas dari Guru"
ID_JUDUL = "judul-tugas-guru"
TEKS_TERKIRIM = "Terkirim"
TEKS_LEWAT = "Masih bisa dikerjakan, nanti ditandai terlambat."
TEKS_KERJAKAN = "Kerjakan sekarang"
TEKS_LANJUTKAN = "Lanjutkan tugas"
TEKS_LIHAT_HASIL = "Lihat hasil"
COPY_KHUSUS = "Disiapkan khusus untuk %s"
JALUR_KERJAKAN = "/murid/kerjakan/{}"
JALUR_TERKIRIM = "/murid/tugas/{}/terkirim"
BATAS_BELUM_SELESAI = 5
BATAS_SELESAI = 3
SEMBUNYI_KOSONG: FrozenSet[int] = frozenset()


def judul_tugas(item: dict) -> str:
    """'Tugas pertemuan N' bila tertaut ke pertemuan; selain itu 'Tugas dari <sapaan guru>' diisi pemanggil."""
    return "Tugas" if item["pertemuan_ke"] is None else f"Tugas pertemuan {int(item['pertemuan_ke'])}"


def teks_tenggat(item: dict) -> str:
    """'Sampai Kamis, 3 Des pukul 15.00' dari tenggat pertemuan; tanggal saja untuk tugas tanpa pertemuan."""
    if item["tenggat_waktu"] is not None:
        return "Sampai " + teks.hari_jam_wib(item["tenggat_waktu"])
    if item["tenggat_tanggal"] is not None:
        return "Sampai " + format_tanggal.tanggal_dari_teks(item["tenggat_tanggal"])
    return ""


def teks_dibahas(nomor: Tuple[int, ...], sapaan: str) -> str:
    """'Soal nomor 2 dan 5 akan dibahas Kak X di les berikutnya.' Kosong bila semua tepat."""
    if not nomor:
        return ""
    angka = [str(n) for n in nomor]
    daftar = angka[0] if len(angka) == 1 else ", ".join(angka[:-1]) + " dan " + angka[-1]
    return f"Soal nomor {daftar} akan dibahas {sapaan} di les berikutnya."


def _pilih(daftar: List[dict]) -> List[dict]:
    """Belum selesai dulu (terbaru dulu, paling banyak BATAS_BELUM_SELESAI), lalu selesai (paling banyak BATAS_SELESAI)."""
    belum = [t for t in daftar if not t["selesai"]][:BATAS_BELUM_SELESAI]
    sudah = [t for t in daftar if t["selesai"]][:BATAS_SELESAI]
    return belum + sudah


def _alis(item: dict, sapaan: str, keterangan: str) -> str:
    judul = judul_tugas(item)
    if item["pertemuan_ke"] is None:
        judul = f"Tugas dari {sapaan}"
    ket = f'<span class="la-tenggat">{html.escape(keterangan)}</span>' if keterangan else ""
    return f'<p class="la-alis"><span>{html.escape(judul)}</span>{ket}</p>'


def _baris_topik(item: dict) -> str:
    return (f'<p class="la-judul">{html.escape(item["label"])}</p>'
            f'<p class="la-redup">{int(item["jumlah"])} soal</p>')


def _nama_anak(kon, siswa_id: int) -> str:
    """Nama anak untuk kalimat khusus; galat baca = "" (kalimat tidak ditampilkan, kartu tetap)."""
    try:
        baris = kon.execute("SELECT nama FROM siswa WHERE id=?", (siswa_id,)).fetchone()
        return "" if baris is None else str(baris[0])
    except sqlite3.Error:
        return ""


def _khusus(item: dict, nama_anak: str) -> str:
    """Kalimat "Disiapkan khusus" hanya untuk tugas ber-asal `peta`; bank/None tidak pernah diklaim Peta."""
    if item.get("sumber") != "peta" or not nama_anak:
        return ""
    return f'<p class="la-redup">{html.escape(COPY_KHUSUS % nama_anak)}</p>'


def _item_belum(item: dict, sapaan: str, hari_ini: date, nama_anak: str = "") -> str:
    progres = ""
    if item["dijawab"]:
        progres = f'<p>{int(item["dijawab"])} dari {int(item["jumlah"])} soal sudah dijawab</p>'
    lewat = ""
    if aturan.status_tenggat(item["tenggat_tanggal"], hari_ini) == aturan.TENGGAT_LEWAT:
        lewat = f'<p class="la-redup">{TEKS_LEWAT}</p>'
    label = TEKS_LANJUTKAN if item["dijawab"] else TEKS_KERJAKAN
    tombol = f'<a class="la-tombol" href="{JALUR_KERJAKAN.format(int(item["sesi_id"]))}">{label}</a>'
    return (f'<div class="la-item tugas-guru-item">{_alis(item, sapaan, teks_tenggat(item))}'
            f'{_baris_topik(item)}{_khusus(item, nama_anak)}{progres}{lewat}{tombol}</div>')


def _item_selesai(item: dict, sapaan: str, nama_anak: str = "") -> str:
    skor = f'{TEKS_TERKIRIM} · {int(item["benar"])}/{int(item["jumlah"])}'
    dibahas = teks_dibahas(item["belum_tepat"], sapaan)
    baris_bahas = f'<p class="la-redup">{html.escape(dibahas)}</p>' if dibahas else ""
    tautan = (f'<a class="la-tombol sekunder" href="{JALUR_TERKIRIM.format(int(item["sesi_id"]))}">'
              f'{TEKS_LIHAT_HASIL}</a>')
    return (f'<div class="la-item tugas-guru-item">{_alis(item, sapaan, "")}'
            f'<p><span class="la-terkirim">{html.escape(skor)}</span></p>{_baris_topik(item)}'
            f'{_khusus(item, nama_anak)}{baris_bahas}{tautan}</div>')


def _item_html(item: dict, penama, hari_ini: date, nama_anak: str = "") -> str:
    sapaan = penama(item["guru_akun"])
    return (_item_selesai(item, sapaan, nama_anak) if item["selesai"]
            else _item_belum(item, sapaan, hari_ini, nama_anak))


def _kartu_html(tampil: List[dict], penama, hari_ini: date, nama_anak: str = "") -> str:
    isi = "".join(_item_html(t, penama, hari_ini, nama_anak) for t in tampil)
    return (f'<style>{les_anak_style.GAYA_KARTU}</style>'
            f'<section class="murid-latihan-lain-st" aria-labelledby="{ID_JUDUL}" style="margin-block-end: 1rem">'
            f'<div class="murid-kepala-bagian-st"><h2 id="{ID_JUDUL}">{JUDUL}</h2></div>'
            f'<div class="st-kartu la-kartu">{isi}</div></section>')


def _sembunyi(tampil: List[dict]) -> FrozenSet[int]:
    """Sesi yang tampil di kartu: disembunyikan dari daftar latihan biasa beranda (belum selesai saja).

    Sesi selesai tetap di daftar (menunggu diperiksa/riwayat punya tautan hasil). Sesi yang tidak tampil di
    kartu (lewat batas, yatim, dibatalkan) tidak disembunyikan, supaya tidak ada sesi yang hilang dari beranda.
    """
    return frozenset(t["sesi_id"] for t in tampil if not t["selesai"])


def _beranda_dari_db(kon, siswa_id: int, hari_ini: date, akun_id: Optional[str]) -> Tuple[str, FrozenSet[int]]:
    daftar = tab.tugas_anak(kon, siswa_id)
    tampil = _pilih(daftar)
    perjalanan = perjalanan_les_kartu.kartu_beranda_untuk(akun_id, siswa_id, daftar, kon, gaya=not tampil)
    if not tampil:
        return perjalanan, SEMBUNYI_KOSONG
    return _kartu_html(tampil, teks.PenamaGuru(), hari_ini, _nama_anak(kon, siswa_id)) + perjalanan, _sembunyi(tampil)


def tugas_beranda_untuk(kon, siswa_id: int, hari_ini: date, *,
                        akun_id: Optional[str] = None) -> Tuple[str, FrozenSet[int]]:
    """(HTML kartu tugas + perjalanan les, id sesi yang disembunyikan dari daftar latihan biasa).

    Gerbang mati, tidak ada yang tampil, atau galat baca -> ("", kosong): beranda tidak berubah dan tidak ada sesi
    yang disembunyikan. `kon` adalah koneksi DB belajar (sqlite3.Row) milik rute `/murid`; `siswa_id` dan `akun_id`
    hanya dari sesi murid (`akun_id` None = tanpa kartu perjalanan); `hari_ini` adalah tanggal WIB dari pemanggil.
    """
    if not aturan.guru_tugas_aktif():
        return "", SEMBUNYI_KOSONG
    try:
        return _beranda_dari_db(kon, siswa_id, hari_ini, akun_id)
    except GALAT_BACA as galat:
        _log.warning("kartu tugas guru dilewati: %s", type(galat).__name__)
        return "", SEMBUNYI_KOSONG


def kartu_beranda_untuk(kon, siswa_id: int, hari_ini: date) -> str:
    """Hanya HTML kartu (pembungkus `tugas_beranda_untuk` untuk pemanggil yang tidak butuh sembunyi)."""
    return tugas_beranda_untuk(kon, siswa_id, hari_ini)[0]
