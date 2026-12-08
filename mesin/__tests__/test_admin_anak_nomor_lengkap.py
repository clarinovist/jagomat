"""Nomor WA lengkap hanya di detail anak untuk admin (keputusan 8 Des, paket K1, Kritis).

Data SINTETIS. Daftar anak dan kolom Orang tua tetap disamarkan 4 digit akhir; detail admin yang boleh aksi
menampilkan nomor lengkap + tombol Salin; detail baca-saja tetap disamarkan. Mutasi guard di admin_anak_pages.py
harus membuat tes merah (uji_mutasi: hijau awal -> mutan merah -> pulih hijau).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_anak_baca as B  # noqa: E402
import admin_anak_pages as P  # noqa: E402
from harian_mutasi_kit import uji_mutasi  # noqa: E402

WA_SINTETIS = "6281112223344"
WA_LENGKAP = "+" + WA_SINTETIS
SALIN_ATRIBUT = 'data-salin="%s"' % WA_LENGKAP
BERKAS = "admin_anak_pages.py"
TES = "test_admin_anak_nomor_lengkap.py"
KIT = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py")))
SALIN_TES = KIT + ("conftest.py", TES)


def _detail(boleh_aksi: bool) -> str:
    data = SimpleNamespace(
        anak=SimpleNamespace(id=7, nama="Anak Uji", login_id=None), wa=WA_SINTETIS, nama_ortu="Ibu Uji",
        tautan_dibuat="2026-11-23T10:00:00", pin_terpasang=False, pin_dihapus_terakhir=None,
        tagihan=(), sesi=(), masa=(), tagihan_daftar=(), status_paket=B.PAKET_TANPA, paket_nama=None,
        paket_berakhir=None, sisa_hari=None, kode="JM-K7P-4QX", guru=None, belajar=None,
    )
    return P.render_detail(data, tab="orang_tua", boleh_aksi=boleh_aksi)


def _daftar() -> str:
    baris = B.BarisAnak(
        id=7, nama="Anak Uji", kode="JM-K7P-4QX", kelas_sekolah=4, tingkat="4", pemilik="murid",
        jumlah_sesi=2, status_paket=B.PAKET_AKTIF, paket_kode=None, paket_nama="Private 8 sesi",
        paket_berakhir=None, sisa_hari=3, guru="Guru Uji", wa=WA_SINTETIS, tautan_dibuat="2026-11-23",
        nama_ortu="Ibu Uji",
    )
    halaman = B.HalamanAnak(
        item=(baris,), total=1, halaman=1, per_halaman=10, jumlah_halaman=1, cari="", filter="semua",
        jumlah_filter=(), akun_lama=(), akun_lama_total=0, akun_lama_halaman=1, akun_lama_jumlah_halaman=1,
    )
    return P.render_daftar(halaman)


def _angka(teks: str) -> str:
    return re.sub(r"\D", "", teks)


def test_detail_admin_tampil_nomor_lengkap_dan_tombol_salin():
    # Arrange
    isi = _detail(boleh_aksi=True)

    # Act / Assert
    assert WA_LENGKAP in isi
    assert SALIN_ATRIBUT in isi
    assert "(disamarkan)" not in isi


def test_detail_baca_saja_tetap_disamarkan_tanpa_nomor_lengkap():
    # Arrange
    isi = _detail(boleh_aksi=False)

    # Act / Assert
    assert WA_LENGKAP not in isi and SALIN_ATRIBUT not in isi
    assert "3344" in isi and "Ibu Uji" in isi


def test_daftar_anak_tidak_memuat_nomor_lengkap_dalam_bentuk_apa_pun():
    # Arrange
    isi = _daftar()

    # Act / Assert
    assert WA_SINTETIS not in isi and WA_LENGKAP not in isi
    assert "11122" not in _angka(isi)
    assert "3344" in isi


def test_kode_murid_di_detail_punya_tombol_salin():
    # Arrange / Act
    isi = P._kode_html("JM-K7P-4QX")

    # Assert
    assert "<code>JM-K7P-4QX</code>" in isi and 'data-salin="JM-K7P-4QX"' in isi


def test_skrip_salin_hanya_memakai_atribut_data_salin():
    assert "[data-salin]" in P.SKRIP_SALIN
    assert "<script" not in P.SKRIP_SALIN


def test_daftar_anak_tidak_memuat_nomor_lengkap_mutasi_guard(tmp_path):
    uji_mutasi(tmp_path, BERKAS,
               [('e(tampil_wa(item.nama_ortu, item.wa))', 'e(item.wa)')],
               TES, "dalam_bentuk_apa_pun", SALIN_TES)


@pytest.mark.parametrize("ganti,tes", [
    ([('    if boleh_aksi:\n        return "<b>', '    if False:\n        return "<b>')],
     "nomor_lengkap_dan_tombol_salin"),
    ([('    if boleh_aksi:\n        return "<b>', '    if True:\n        return "<b>')],
     "baca_saja_tetap_disamarkan"),
], ids=["nomor_lengkap_dimatikan_untuk_admin", "nomor_lengkap_bocor_ke_baca_saja"])
def test_guard_nomor_lengkap_merah_saat_dimatikan(tmp_path, ganti, tes):
    uji_mutasi(tmp_path, BERKAS, ganti, TES, tes, SALIN_TES)
