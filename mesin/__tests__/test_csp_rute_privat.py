"""CSP untuk GET rute guru, murid, dan admin: setiap respons text/html 200 wajib punya CSP berhash.

Fixture menyalakan sakelar yang dibutuhkan rute murid dan Panel Guru v2. Rute yang di fixture ini masih
404 (sakelar Honor, Notifikasi, atau Lomba belum aktif; lembaga belum dimiliki guru uji) tidak dicakup
di sini dan dilaporkan terpisah.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import auth  # noqa: E402
import database  # noqa: E402
import guru_murid_http  # noqa: E402
import guru_panel_http  # noqa: E402
from csp_test_kit import assert_skrip_inline_berhash, assert_tanpa_handler_inline  # noqa: E402
from http_test_kit import SANDI_GURU, SANDI_MURID, ServerUji  # noqa: E402

SANDI_ADMIN = "sandi-pengelola-9999"
SAKELAR_MURID = ("LATIHAN_HARIAN", "DAFTAR_AKUN_ANAK", "PAKET_BELAJAR")
KREDENSIAL = {
    "guru": ("guru", SANDI_GURU),
    "murid": ("feby", SANDI_MURID),
    "admin": ("pengelola", SANDI_ADMIN),
}
RUTE_GURU = (
    "/guru", "/guru/periksa", "/guru/jadwal", "/guru/kelas", "/guru/tugas",
    "/guru/jadwal-tetap", "/guru/jadwal-mengajar", "/guru/cari?q=Anak",
    "/akun", "/akun/kontak", "/ortu", "/anak/{siswa}",
    "/sesi/{sesi}", "/sesi/{sesi}/cetak", "/sesi/{sesi}/lampiran", "/lembar/{sesi}",
)
RUTE_MURID = (
    "/murid", "/murid/paket", "/murid/paket/pilih", "/murid/orang-tua", "/murid/orang-tua/peta",
    "/murid/pesanan", "/murid/langganan", "/murid/latihan-harian",
)
RUTE_ADMIN = (
    "/admin", "/admin/lomba", "/admin/pembayaran", "/admin/lembaga", "/admin/profil-guru",
    "/admin/langganan", "/admin/pesanan", "/admin/kelas/pengaturan-les",
)
DAFTAR_RUTE = (
    [("guru", rute) for rute in RUTE_GURU]
    + [("murid", rute) for rute in RUTE_MURID]
    + [("admin", rute) for rute in RUTE_ADMIN]
)


@pytest.fixture()
def dunia(tmp_path, monkeypatch):
    for sakelar in SAKELAR_MURID:
        monkeypatch.setenv(sakelar, "1")
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: True)
    s = ServerUji(tmp_path, monkeypatch)
    with s.buka() as kon:
        siswa = database.tambah_siswa(kon, "Anak Guru", pemilik="guru")
        sesi = database.buat_sesi(kon, siswa, seed=7, jumlah_soal=3)
        kon.execute("UPDATE sesi SET selesai = datetime('now') WHERE id = ?", (sesi,))
        database.tambah_siswa(kon, "feby", pemilik="guru")
        kon.commit()
    auth.tambah_akun("pengelola", SANDI_ADMIN, "admin", path=auth.BERKAS_SANDI)
    yield s, siswa, sesi
    s.berhenti()


@pytest.mark.parametrize("peran,rute", DAFTAR_RUTE)
def test_rute_200_html_memuat_csp_berhash(dunia, peran, rute):
    s, siswa, sesi = dunia
    jalur = rute.format(siswa=siswa, sesi=sesi)

    kode, isi, header = s.minta(jalur, auth=KREDENSIAL[peran])

    assert kode == 200, f"{peran} {jalur}: status {kode}"
    assert header["Content-Type"].startswith("text/html"), f"{peran} {jalur}: bukan text/html"
    assert_skrip_inline_berhash(header, isi)
    assert_tanpa_handler_inline(isi)
