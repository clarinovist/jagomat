"""Mutation guard F5b: palang admin, peran sasaran, pencabutan saat hapus keluarga, dan `ortu_jejak` append-only.

Memakai harian_mutasi_kit.uji_mutasi: salinan source terisolasi, hijau awal -> mutan merah -> pulih hijau.
"""
from pathlib import Path

import pytest

from harian_mutasi_kit import uji_mutasi

TES_HTTP = "test_admin_ortu_http.py"
TES_HAPUS = "test_admin_ortu_hapus.py"
KIT = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py")))
SALIN_TES = KIT + ("conftest.py", TES_HTTP, TES_HAPUS, "test_family_deletion.py", "test_admin_backup.py")

_PANGGIL_LEPAS = (
    "        admin_ortu_layanan.lepas_anak(kon, siswa_ids, OLEH_HAPUS_KELUARGA, ALASAN_HAPUS_KELUARGA,\n"
    "                                      int(time.time()) if sekarang is None else sekarang)\n")


def _trigger(kejadian: str) -> tuple:
    awal = "BEFORE %s ON ortu_jejak BEGIN\n    " % kejadian
    return (awal + "SELECT RAISE(ABORT, 'ortu_jejak hanya boleh ditambah');", awal + "SELECT 1;")


KASUS = (
    ("palang_admin_post", "admin_ortu_http.py",
     [("    if principal is None:\n        h._tidak_ada(penangan)", "    if False:\n        h._tidak_ada(penangan)")],
     TES_HTTP, "peran_lain"),
    ("peran_sasaran_aksi", "admin_ortu_layanan.py",
     [("    akun = auth.cari_akun_id(id_akun, auth.PERAN_ORANG_TUA)\n",
       '    akun = next((a for a in auth.muat_akun() if a.get("id_akun") == id_akun), None)\n')],
     TES_HTTP, "target_bukan_orang_tua"),
    ("peran_sasaran_nomor", "admin_ortu_layanan.py",
     [("if id_akun is None or auth.cari_akun_id(id_akun, auth.PERAN_ORANG_TUA) is None:",
       "if id_akun is None:")],
     TES_HTTP, "bukan_orang_tua_tidak_bisa_disambung"),
    ("sesi_anak_dimatikan_saat_dilepas", "admin_ortu_layanan.py",
     [("        auth.naikkan_revisi_auth(id_murid)\n", "        pass\n")], TES_HTTP, "mematikan_sesi_anak"),
    ("bukti_nomor_saat_sambung", "admin_ortu_layanan.py",
     [("    if ortu.nomor_terbukti(kon, id_akun):\n", "    if True:\n")], TES_HTTP, "belum_terbukti"),
    ("cabut_saat_hapus_keluarga", "family_deletion.py", [(_PANGGIL_LEPAS, "        pass\n")],
     TES_HAPUS, "tanpa_anak_lain or anak_lain_tetap"),
    ("akun_dengan_anak_lain_dipertahankan", "admin_ortu_layanan.py",
     [("    if ortu.anak_dari(kon, id_akun):\n        return\n", "")], TES_HAPUS, "anak_lain_tetap"),
    ("jejak_tolak_ubah", "schema_akun_ortu.py", [_trigger("UPDATE")], TES_HAPUS, "tidak_bisa_diubah"),
    ("jejak_tolak_hapus", "schema_akun_ortu.py", [_trigger("DELETE")], TES_HAPUS, "tidak_bisa_diubah"),
)


@pytest.mark.parametrize("berkas, ganti, berkas_tes, tes", [k[1:] for k in KASUS], ids=[k[0] for k in KASUS])
def test_guard_admin_ortu_menangkap_mutasi(tmp_path, berkas, ganti, berkas_tes, tes):
    uji_mutasi(tmp_path, berkas, ganti, berkas_tes, tes, SALIN_TES)
