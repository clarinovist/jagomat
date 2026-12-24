"""Input sampah lewat HTTP nyata tidak menghasilkan 500 (audit 24 Des 2026, L1). Data sintetis.

Id raksasa (di atas batas INTEGER SQLite), id bukan angka, dan digit non-ASCII dijawab persis seperti id yang tidak
ada: kode dan badan yang sama, untuk guru maupun admin.
"""
from __future__ import annotations

import pytest

import database
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import AKUN_A, minta_mentah, server, tambah_anak  # noqa: F401

TIDAK_ADA = "999999"
RAKSASA = "999999999999999999999"
NEGATIF_RAKSASA = "-999999999999999999999"
BUKAN_ANGKA = ("abc", "%C2%B2")
JALUR_GET = (
    "/anak/{}", "/anak/{}?section=rencana", "/anak/{}/persiapan", "/laporan/{}", "/sesi/{}", "/sesi/{}/cetak",
    "/sesi/{}/hapus", "/sesi/{}/lampiran", "/lembar/{}", "/lembar/{}/penilaian", "/lampiran/{}",
    "/lampiran/berkas/{}",
)
JALUR_POST = (
    "/sesi/{}", "/sesi/{}/hapus", "/sesi/{}/bagikan", "/sesi/{}/konfirmasi", "/sesi/{}/tinjauan",
    "/sesi/{}/batalkan", "/sesi-baru/{}", "/sesi-diagnostik/{}", "/lampiran/{}", "/lampiran/{}/baca-ulang",
    "/lampiran/{}/terapkan",
)


def _guru(server, jalur, data=None):
    return minta_mentah(server, jalur, AKUN_A, data)[:2]


def _admin(server, cookie):
    return lambda jalur, data=None: minta_admin(server, jalur, cookie, data)[:2]


def _peminta(server, peran):
    if peran == "guru":
        return lambda jalur, data=None: _guru(server, jalur, data)
    return _admin(server, login_admin(server))


@pytest.mark.parametrize("peran", ["guru", "admin"])
def test_get_id_raksasa_sama_dengan_id_tidak_ada(server, peran):  # noqa: F811
    minta = _peminta(server, peran)
    for pola in JALUR_GET:
        acuan = minta(pola.format(TIDAK_ADA))
        assert acuan[0] == 404, pola
        for nilai in (RAKSASA, NEGATIF_RAKSASA):
            assert minta(pola.format(nilai)) == acuan, (pola, nilai)


@pytest.mark.parametrize("peran", ["guru", "admin"])
def test_post_id_raksasa_sama_dengan_id_tidak_ada(server, peran):  # noqa: F811
    minta = _peminta(server, peran)
    with server.buka() as kon:
        sebelum = kon.execute("SELECT COUNT(*) FROM sesi").fetchone()[0]
    for pola in JALUR_POST:
        acuan = minta(pola.format(TIDAK_ADA), {"a": "1"})
        assert acuan[0] < 500, pola
        assert minta(pola.format(RAKSASA), {"a": "1"}) == acuan, pola
    with server.buka() as kon:
        assert kon.execute("SELECT COUNT(*) FROM sesi").fetchone()[0] == sebelum


@pytest.mark.parametrize("peran", ["guru", "admin"])
def test_post_simpan_sesi_bukan_angka_sama_dengan_id_tidak_ada(server, peran):  # noqa: F811
    minta = _peminta(server, peran)
    acuan = minta("/sesi/" + TIDAK_ADA, {"a": "1"})
    assert acuan[0] == 404
    for nilai in BUKAN_ANGKA:
        assert minta("/sesi/" + nilai, {"a": "1"}) == acuan, nilai


def test_admin_tes_diagnostik_untuk_anak_tidak_ada_404_tanpa_sesi(server):  # noqa: F811
    minta = _peminta(server, "admin")
    assert minta("/sesi-diagnostik/" + TIDAK_ADA, {"level": "P3"})[0] == 404
    with server.buka() as kon:
        assert kon.execute("SELECT COUNT(*) FROM sesi").fetchone()[0] == 0


def test_admin_detail_siswa_id_raksasa_sama_dengan_id_tidak_ada(server):  # noqa: F811
    minta = _peminta(server, "admin")
    acuan = minta("/admin?section=siswa&id=" + TIDAK_ADA)
    assert acuan[0] == 404
    assert minta("/admin?section=siswa&id=" + RAKSASA) == acuan


def test_id_sah_tetap_terbuka(server):  # noqa: F811
    siswa = tambah_anak(server, "Anak Sintetis Sah", AKUN_A[0], 4)
    with server.buka() as kon:
        sesi = database.buat_sesi(kon, siswa, seed=3)
        kon.commit()
    admin = _peminta(server, "admin")
    assert _guru(server, "/anak/%d" % siswa)[0] in (200, 303)  # guru panel v2 mengalihkan ke profil baru
    assert _guru(server, "/sesi/%d" % sesi)[0] == 200
    assert admin("/admin?section=siswa&id=%d" % siswa)[0] == 200


def test_hari_kalender_bukan_angka_diabaikan(server):  # noqa: F811
    dasar = "/guru/jadwal-mengajar?minggu=2026-W48&hari="
    acuan = _guru(server, dasar + "abc")
    assert acuan[0] == 200
    assert _guru(server, dasar + "%C2%B2")[0] == 200


@pytest.mark.parametrize("minggu", ["0001-W01", "9999-W52"])
def test_minggu_kalender_di_luar_jangkauan_diabaikan(server, minggu):  # noqa: F811
    assert _guru(server, "/guru/jadwal-mengajar?minggu=" + minggu)[0] == 200
