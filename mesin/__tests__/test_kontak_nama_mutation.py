"""Mutation guard nama orang tua (kontak_nama): tiap guard dimatikan -> tes terkait merah, lalu hijau lagi.

Memakai harian_mutasi_kit.uji_mutasi: salinan source terisolasi di tmp_path; workspace asli tidak disentuh.
"""
from pathlib import Path

import pytest

from harian_mutasi_kit import uji_mutasi

KIT = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py")))
SALIN_UMUM = KIT + ("conftest.py", "test_kontak_nama.py", "test_admin_anak_kontak_http.py", "test_admin_http_c.py")
SALIN_PENEMPATAN = KIT + ("conftest.py", "test_kontak_nama_penempatan.py", "test_sisa_mockup_admin_http.py")

KASUS = (
    ("nama_tidak_ikut_hapus_kontak", "kontak_akun.py",
     [("    kontak_nama.hapus(kon, id_akun)\n    return terhapus\n", "    return terhapus\n")],
     "test_kontak_nama.py", "test_family_deletion_ikut_menghapus_nama", SALIN_UMUM),
    ("nama_tidak_ikut_sapuan", "kontak_akun.py",
     [("        kontak_nama.hapus_tanpa_kontak(kon)\n", "        pass\n")],
     "test_kontak_nama.py", "test_sapu_yatim_ikut_menghapus_nama", SALIN_UMUM),
    ("validasi_kontrol_bidi_dimatikan", "kontak_nama.py",
     [("    return nama.isprintable() and not any(c in _KARAKTER_ARAH_KONTROL for c in nama)\n", "    return True\n")],
     "test_kontak_nama.py", "test_nama_sah_menolak_isian_tidak_wajar", SALIN_UMUM),
    ("nama_diimpor_panel_guru", "guru_panel_http.py",
     [("import guru_panel_baca as baca\n", "import guru_panel_baca as baca\nimport kontak_nama\n")],
     "test_kontak_nama.py", "test_hanya_modul_admin_yang_menyebut_kontak_nama", SALIN_UMUM),
    ("nama_ikut_csv_penempatan", "admin_penempatan_http.py",
     [('[x["dibuat"], ident.get(x["siswa_id"], {}).get("kode") or "",',
       '[x["dibuat"], ident.get(x["siswa_id"], {}).get("kode") or "", (pb.nama_ortu([x["akun_id"]]).get(x["akun_id"]) or ""),')],
     "test_kontak_nama_penempatan.py", "test_nama_tampil_samar_di_penempatan", SALIN_PENEMPATAN),
)


@pytest.mark.parametrize("berkas,ganti,berkas_tes,tes,salin", [k[1:] for k in KASUS], ids=[k[0] for k in KASUS])
def test_guard_nama_ortu_merah_saat_dimatikan(tmp_path, berkas, ganti, berkas_tes, tes, salin):
    uji_mutasi(tmp_path, berkas, ganti, berkas_tes, tes, salin)
