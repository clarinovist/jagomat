"""Mutation guard P8d: tiap guard yang dimatikan harus membuat tes merah (salinan terisolasi, `harian_mutasi_kit`)."""
from pathlib import Path

import pytest

from harian_mutasi_kit import uji_mutasi

TES = "test_guru_anak_alih.py"
KIT = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py")))
SALIN_TES = KIT + ("conftest.py", "test_guru_anak_v2.py", TES)

KASUS = (
    ("alih_sebelum_guard_lama", "teacher_http.py", [
        ("                if not penangan._bisa_lihat_siswa(kon, anak_id):\n                    penangan._kirim(",
         "                import guru_anak_alih as _ga\n"
         "                _a = _ga.tujuan(penangan._principal(), jalur, jalur_penuh)\n"
         "                if _a is not None:\n"
         "                    import lembaga_http as _lh\n"
         "                    _lh._alihkan(penangan, _a)\n"
         "                    return True\n"
         "                if not penangan._bisa_lihat_siswa(kon, anak_id):\n                    penangan._kirim("),
    ], "test_guru_lain_dan_tak_ada_tetap_404_identik_tanpa_alih"),
    ("admin_ikut_dialihkan", "guru_anak_alih.py", [
        ('getattr(principal, "peran", None) != PERAN_GURU', 'getattr(principal, "peran", None) not in (PERAN_GURU, "admin")'),
    ], "test_admin_tetap_halaman_lama"),
    ("tanpa_cek_v2", "guru_anak_alih.py", [
        ("or not _v2_hidup():", ":"),
    ], "test_v2_mati_guru_tetap_halaman_lama"),
)


@pytest.mark.parametrize("nama,berkas,ganti,tes", KASUS, ids=[k[0] for k in KASUS])
def test_guard_alih_anak_merah_saat_dimatikan(tmp_path, nama, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN_TES)
