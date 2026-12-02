"""Mutation guard BARU akses guru (`guru_akses`, P3 tahap 3a): tiap cabang penugasan yang dimatikan harus membuat tes merah.

Tes terarah pada salinan source terisolasi (lihat `harian_mutasi_kit`). Merah karena ImportError/SyntaxError tidak sah.
"""
from pathlib import Path

import pytest

from harian_mutasi_kit import uji_mutasi

TES = "test_guru_akses.py"
KIT = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py")))
SALIN_TES = KIT + ("conftest.py", TES)
AKSES = "guru_akses.py"

KASUS = (
    ("cabang_penugasan_dihapus", AKSES, [
        ("    return _siswa_ditugaskan(principal.id_akun, siswa_id, kini)\n", "    return False\n"),
    ], TES, "test_guru_private_nonpemilik_diizinkan_lewat_penugasan"),
    ("penugasan_selalu_benar", AKSES, [
        ("            return any(not _akses_habis(kon, order_id, waktu) for order_id in order)", "            return True"),
    ], TES, "test_guru_lain_tanpa_penugasan_ditolak"),
    ("jadwal_tak_terbaca_dianggap_terbuka", AKSES, [
        ('        _log.warning("guard akses guru: jadwal tidak terbaca: %s", type(galat).__name__)\n        return False\n', '        _log.warning("guard akses guru: jadwal tidak terbaca: %s", type(galat).__name__)\n        return True\n'),
    ], TES, "test_jadwal_tak_terbaca_tetap_menolak_penugasan"),
    ("masa_akses_diabaikan", AKSES, [
        ("    return berakhir is not None and berakhir <= kelas_dasar.ke_baku(kini)", "    return False"),
    ], TES, "test_masa_akses_lewat_mencabut_penugasan"),
)


@pytest.mark.parametrize("nama,berkas,ganti,berkas_tes,tes", KASUS, ids=[k[0] for k in KASUS])
def test_guard_akses_guru_merah_saat_dimatikan(tmp_path, nama, berkas, ganti, berkas_tes, tes):
    uji_mutasi(tmp_path, berkas, ganti, berkas_tes, tes, SALIN_TES)
