"""P8d: GET `/anak/<sid>` oleh guru dengan Panel Guru v2 hidup → 303 ke `/guru/anak/<sid>?tab=diagnosis`.

Guard lama tetap di depan: guru lain, pengganti izin, dan id tak ada tetap 404 identik tanpa efek; admin dan v2 mati
tetap halaman lama. Data sintetis dari fixture `dunia` (`test_guru_anak_v2`).
"""
from __future__ import annotations

import pytest

import guru_panel_http
from cek_http_kit import AKUN_A, AKUN_ADMIN, AKUN_B, jumlah, minta_mentah, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_guru_anak_v2 import (  # noqa: F401
    AKUN_C, ID_TIDAK_ADA, _pengganti_izin, _pertemuan_order, berkas_ekstra, dunia, v2_hidup,
)


def _get(server, jalur: str, akun):
    return minta_mentah(server, jalur, akun)


def _lokasi(hasil) -> str:
    return hasil[2].get("Location", "")


@pytest.mark.parametrize("nama", ["rumah", "titipan"])
def test_guru_pemilik_atau_penugasan_dialihkan_ke_profil_v2(server, dunia, nama):
    sid = getattr(dunia, nama)
    sebelum = jumlah(server, "sesi")

    hasil = _get(server, "/anak/%d" % sid, AKUN_A)

    assert hasil[0] == 303
    assert _lokasi(hasil) == "/guru/anak/%d?tab=diagnosis" % sid
    assert jumlah(server, "sesi") == sebelum


def test_pesan_dan_sorot_dibawa_nilai_cacat_dibuang(server, dunia):
    hasil = _get(server, "/anak/%d?pesan=Sesi+dibuat&sorot=12&lain=x" % dunia.rumah, AKUN_A)
    assert _lokasi(hasil) == "/guru/anak/%d?tab=diagnosis&pesan=Sesi+dibuat&sorot=12" % dunia.rumah
    cacat = _get(server, "/anak/%d?sorot=-1" % dunia.rumah, AKUN_A)
    assert _lokasi(cacat) == "/guru/anak/%d?tab=diagnosis" % dunia.rumah


def test_guru_lain_dan_tak_ada_tetap_404_identik_tanpa_alih(server, dunia):
    lain = _get(server, "/anak/%d" % dunia.delta, AKUN_A)
    tak_ada = _get(server, "/anak/%d" % ID_TIDAK_ADA, AKUN_A)
    assert lain[0] == 404 and "Location" not in lain[2]
    assert lain[1] == tak_ada[1]


def test_pengganti_izin_tetap_404(server, dunia):
    _pengganti_izin(_pertemuan_order(dunia.ord_beta)[0], AKUN_C[0])
    hasil = _get(server, "/anak/%d" % dunia.beta, AKUN_C)
    assert hasil[0] == 404 and "Location" not in hasil[2]


def test_admin_tetap_halaman_lama(server, dunia):
    hasil = _get(server, "/anak/%d" % dunia.rumah, AKUN_ADMIN)
    assert hasil[0] == 200 and "Location" not in hasil[2]


def test_v2_mati_guru_tetap_halaman_lama(server, dunia, monkeypatch):
    monkeypatch.setattr(guru_panel_http, "v2_aktif", lambda: False)
    hasil = _get(server, "/anak/%d" % dunia.rumah, AKUN_A)
    assert hasil[0] == 200 and "Location" not in hasil[2]


def test_subhalaman_anak_tidak_dialihkan(server, dunia):
    hasil = _get(server, "/anak/%d/persiapan" % dunia.rumah, AKUN_A)
    assert not _lokasi(hasil).startswith("/guru/anak/")
