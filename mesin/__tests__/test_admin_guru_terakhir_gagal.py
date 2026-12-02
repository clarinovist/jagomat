"""Daftar Guru saat jadwal belum terbaca: kolom "Terakhir mengajar" jujur (tidak terbaca), bukan "Belum pernah"."""
import admin_guru_rumah_pages as pages
from test_admin_guru_akun_http import GURU_BARU, SANDI_ADMIN, _login, _minta, isi_guru, server  # noqa: F401


def test_jadwal_tidak_terbaca_menampilkan_strip_bukan_belum_pernah(isi_guru):
    token = _login(isi_guru, "Admin-C", SANDI_ADMIN)
    kode, isi, _ = _minta(isi_guru, "/admin?section=guru", cookie=token)
    assert kode == 200 and GURU_BARU in isi
    sel = isi.split('data-l="Terakhir mengajar">', 1)[1].split("</td>", 1)[0]
    assert pages.COPY_TANPA_TERAKHIR in sel and "Belum pernah" not in sel
