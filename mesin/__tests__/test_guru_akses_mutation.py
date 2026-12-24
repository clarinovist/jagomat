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
MURID = "guru_murid_baca.py"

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
    ("guru_asal_tetap_milik", MURID, [
        ('            milik = ganti[b["order_id"]] == guru_id\n',
         '            milik = ganti[b["order_id"]] == guru_id or b["guru_p"] == guru_id or b["guru_k"] == guru_id\n'),
    ], TES, "test_guru_asal_kehilangan_penugasan_setelah_ganti_guru_permanen"),
    ("ganti_guru_pertama_menang", MURID, [
        ("        if order_id not in terakhir or kunci > terakhir[order_id][0]:",
         "        if order_id not in terakhir:"),
    ], TES, "test_ganti_guru_terakhir_menentukan_pemegang"),
    ("riwayat_ganti_tak_terbaca_dianggap_kosong", MURID, [
        ("        return None\n    if not ganti:\n", "        return {}\n    if not ganti:\n"),
    ], TES, "test_riwayat_ganti_guru_tak_terbaca_menutup_semua_penugasan"),
    ("izin_menutupi_ganti_guru", "guru_izin.py", [
        ('"FROM pengganti_berlaku WHERE cara=? GROUP BY pertemuan_id) t ON t.id = s.id WHERE s.guru_id IS NOT NULL",\n'
         '            (CARA_GANTI_GURU,))',
         '"FROM pengganti_berlaku GROUP BY pertemuan_id) t ON t.id = s.id WHERE s.guru_id IS NOT NULL AND s.cara=?",\n'
         '            (CARA_GANTI_GURU,))'),
    ], TES, "test_izin_sesudah_ganti_guru_tidak_mengembalikan_guru_asal"),
)


@pytest.mark.parametrize("nama,berkas,ganti,berkas_tes,tes", KASUS, ids=[k[0] for k in KASUS])
def test_guard_akses_guru_merah_saat_dimatikan(tmp_path, nama, berkas, ganti, berkas_tes, tes):
    uji_mutasi(tmp_path, berkas, ganti, berkas_tes, tes, SALIN_TES)
