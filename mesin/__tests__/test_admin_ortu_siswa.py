"""Hapus siswa kosong yang punya wali aktif lewat jalur admin nyata (F5b). Data sintetis."""
import re

import auth
import sessions
from admin_ortu_kit import POLA_HIDDEN, SANDI_ADMIN, baris, minta
from test_admin_ortu_http import admin, dua_anak, keluarga, server  # noqa: F401  (fixture bersama)


def test_hapus_siswa_kosong_berwali_menjaga_akun_dan_anak_lain(server, admin, dua_anak):  # noqa: F811
    hasil, adik = dua_anak
    kode, isi, _ = minta(server, "/admin/tinjau?aksi=student_delete&id=%d" % adik, token=admin)
    assert kode == 200
    data = dict(POLA_HIDDEN.findall(isi[isi.index('action="/admin/siswa"'):]))
    data.update(reauth=SANDI_ADMIN, konfirmasi="1")
    assert minta(server, "/admin/siswa", token=admin, data=data)[0] == 303

    assert baris(server, "SELECT COUNT(*) FROM siswa WHERE id = ?", (adik,)) == [(0,)]
    assert baris(server, "SELECT siswa_id FROM wali_anak") == [(hasil.siswa_id,)]
    assert baris(server, "SELECT id_akun FROM ortu_login") == [(hasil.principal.id_akun,)]
    assert baris(server, "SELECT COUNT(*) FROM ortu_pin") == [(1,)]
    assert auth.cari_akun_id(hasil.principal.id_akun, auth.PERAN_ORANG_TUA) is not None
    assert auth.cari_akun("anak-adik") is None
    assert minta(server, "/orang-tua", token=sessions.buat_dari_principal(hasil.principal))[0] == 200
