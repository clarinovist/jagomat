"""Halaman Periksa tugas di Panel Guru: tugas yang belum dikirim, coretan asli, waktu kumpul, dan pesan hasil simpan.

Semua kasus di sini pernah rusak di Panel Guru karena renderer baru tidak membawa isi halaman lama: galat 500 untuk
tugas yang belum dikirim anak, ikon kosong sebagai ganti coretan, "dikumpulkan –" untuk semua tugas, dan pesan "Tanda
tersimpan." yang tidak pernah tampil. Server HTTP sungguhan, data sintetis.
"""
from __future__ import annotations

import sqlite3

import pytest

import database
import guru_periksa_dasar as tinjauan_dasar
from cek_http_kit import AKUN_A, server  # noqa: F401
from form_serial_kit import serialisasi_form
from guru_periksa_pages import COPY_BELUM_SELESAI
from harian_kit import jam  # noqa: F401
from test_guru_periksa_http import (  # noqa: F401  (fixture dan helper dari tes rute periksa)
    KOMENTAR,
    RUTE,
    _badan,
    _halaman_periksa,
    _isian,
    _jawab,
    _kirim,
    _tandai_selesai,
    _token_halaman,
    _tugas_pertemuan,
    db_catatan_periksa,
    lampiran_periksa,
    periksa,
)
from test_guru_tugas_http import berkas_tugas, tugas  # noqa: F401

PESAN = '<span class="v2-chip v2-c-hijau v2-chip-bungkus" role="status">%s</span>'


def _catat_selesai(sesi_id: int, waktu: str) -> None:
    kon = sqlite3.connect(str(database.BAWAAN))
    try:
        kon.execute("UPDATE sesi SET selesai=? WHERE id=?", (waktu, sesi_id))
        kon.commit()
    finally:
        kon.close()


def _simpan(server, sesi: int, aksi: str, **isian):
    kode, _isi, tajuk = _kirim(server, sesi, _isian(_token_halaman(server, sesi), sesi, aksi, **isian))
    assert kode == 303
    kode, isi, _ = server.minta(tajuk["Location"], auth=AKUN_A)
    assert kode == 200
    return isi


def _tugas_mini_selesai(periksa) -> int:
    sesi = _tugas_pertemuan(periksa, "alfa", "kelompok")
    _jawab(sesi)
    _tandai_selesai(sesi)
    return sesi


def test_tugas_belum_dikirim_hanya_keterangan_dan_antrean(server, periksa):
    sesi = _tugas_pertemuan(periksa, "alfa", "kelompok")

    kode, isi, _ = _halaman_periksa(server, sesi)

    badan = _badan(isi)
    assert kode == 200
    assert COPY_BELUM_SELESAI in badan and "belum dikumpulkan" in badan
    assert "Antrean periksa" in badan and "Anak Sintetis Beta" in badan
    for terlarang in ('name="token"', "Bahas di kelas", "Selesai diperiksa", "Kunci ", "Setelah selesai diperiksa"):
        assert terlarang not in badan, terlarang


def test_waktu_kumpul_memakai_jam_wib_yang_tercatat(server, periksa):
    _catat_selesai(periksa["sesi"], "2026-12-09 19:40:00")

    _kode, isi, _ = _halaman_periksa(server, periksa["sesi"])

    assert "Tugas pertemuan 1 · Private · dikumpulkan Rabu, 9 Des 19.40" in isi


def test_soal_tanpa_coretan_diberi_keterangan_dan_soal_bercoretan_memuat_gambarnya(server, lampiran_periksa):
    sesi = lampiran_periksa["sesi"]

    _kode, isi, _ = _halaman_periksa(server, sesi)

    alamat = "%s/%d/lampiran/%d" % (RUTE, sesi, lampiran_periksa["coretan"])
    assert ('<a href="%s" target="_blank" rel="noopener noreferrer"><img src="%s" alt="Coretan soal 1"' % (alamat, alamat)) in isi
    assert "<h3>Foto kertas</h3>" in isi
    assert "Tanpa coretan" in isi


def test_tanpa_foto_kertas_tidak_ada_kartu_foto(server, periksa):
    _kode, isi, _ = _halaman_periksa(server, periksa["sesi"])

    assert "Foto kertas" not in isi


@pytest.mark.parametrize("aksi,pesan", [("simpan", "Tanda tersimpan."), ("selesai", "Soal ditandai selesai diperiksa.")])
def test_pesan_hasil_simpan_tampil_setelah_dialihkan(server, periksa, aksi, pesan):
    assert PESAN % pesan in _simpan(server, periksa["sesi"], aksi)


def test_kode_pesan_asing_tidak_menampilkan_pesan(server, periksa):
    _kode, isi, _ = server.minta("%s/%d?pesan=bebas" % (RUTE, periksa["sesi"]), auth=AKUN_A)

    assert 'role="status"' not in _badan(isi)


def test_kartu_akibat_hanya_menyebut_soal_yang_dicentang(server, periksa):
    sesi = periksa["sesi"]
    _kode, awal, _ = _halaman_periksa(server, sesi)

    sesudah = _simpan(server, sesi, "simpan", bahas=(1, 4))

    assert "Soal yang kamu centang diberi tanda" in awal
    assert "Soal 1, 4 diberi tanda" in sesudah and "Soal 1, 4 masuk materi yang dibahas." in sesudah


def test_laporan_sesi_terisi_otomatis_hanya_dijanjikan_untuk_private(server, periksa):
    """Komentar periksa tidak pernah masuk materi Mini Class, sebab materi itu tampil ke semua orang tua kelompok."""
    _kode, private, _ = _halaman_periksa(server, periksa["sesi"])
    _kode, mini, _ = _halaman_periksa(server, _tugas_mini_selesai(periksa))

    assert "Laporan sesi berikutnya" in private
    assert "Tugas pertemuan 1 · Mini Class" in mini and "Laporan sesi berikutnya" not in mini


def test_komentar_soal_yang_tidak_tampil_tidak_terhapus_saat_disimpan_ulang(server, periksa):
    """Soal benar tanpa coretan dan tanpa centang disembunyikan; komentarnya tetap ikut form ala peramban."""
    sesi = periksa["sesi"]
    isi = _simpan(server, sesi, "simpan", bahas=(), komentar=KOMENTAR)
    badan = _badan(isi)
    assert 'name="bahas_1"' not in badan

    form = badan[badan.index('<form method="post" action="%s/%d"' % (RUTE, sesi)):]
    data = dict(serialisasi_form(form[:form.index("</form>")]), aksi="simpan")
    assert _kirim(server, sesi, data)[0] == 303

    assert tinjauan_dasar.terkini(sesi)[1]["komentar"] == KOMENTAR


def test_sesudah_selesai_diperiksa_tombol_selesai_hilang_dan_tanda_tetap_bisa_diperbaiki(server, periksa):
    """Temuan uji C11 29 Des 2026: tombol "Selesai diperiksa" masih tampil setelah tugas ditandai selesai."""
    sesi = _tugas_mini_selesai(periksa)
    assert 'value="selesai"' in _simpan(server, sesi, "simpan")

    isi = _simpan(server, sesi, "selesai")

    assert 'value="selesai"' not in isi and "Sudah ditandai selesai diperiksa." in isi
    assert "Simpan perubahan" in isi and 'value="selesai"' not in _simpan(server, sesi, "simpan")
