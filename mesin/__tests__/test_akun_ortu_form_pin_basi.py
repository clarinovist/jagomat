"""Tombol kembali sesudah PIN orang tua (audit 24 Des 2026, L3).

Form "Buat PIN" yang dikirim ulang sesudah PIN ada adalah formulir basi: dialihkan ke beranda orang tua tanpa aksi,
bukan dijawab "Form tidak bisa dikirim". HTTP nyata, data sintetis.
"""
from __future__ import annotations

import pytest

import laju_masuk
import sessions
from akun_ortu_kit import PIN
from test_akun_ortu_http import (  # noqa: F401  (fixture dipakai ulang)
    PIN_BARU, SANDI_SALAH, keadaan, keluarga, kuki_baru, minta, pin_cocok, server, tanpa_pin, token_ortu,
)

BASI_MULAI = {"pin": PIN, "pin_ulang": PIN, "aksi": "mulai"}
BASI_BERANDA = {"pin": PIN, "pin_ulang": PIN}


def _bolak_balik(server, hasil) -> tuple:  # noqa: F811
    """Buat PIN lalu mulai, kembali dengan PIN. (token mode anak, token orang tua yang baru)."""
    kode, _, tajuk = minta(server, "/orang-tua/pin", token=token_ortu(hasil), data=BASI_MULAI)
    assert kode == 303
    anak = kuki_baru(tajuk)
    kode, _, tajuk = minta(server, "/orang-tua/kunci", token=anak, data={"pin": PIN})
    assert (kode, tajuk["Location"]) == (303, "/orang-tua")
    return anak, kuki_baru(tajuk)


@pytest.mark.parametrize("data", [
    BASI_MULAI, BASI_BERANDA,
    {"pin": PIN_BARU, "pin_ulang": PIN_BARU, "aksi": "mulai"},
    {"pin": "12", "pin_ulang": "99"},
], ids=["mulai", "beranda_dulu", "pin_lain", "pin_tidak_sah"])
def test_form_buat_pin_basi_dialihkan_tanpa_aksi(server, tanpa_pin, data):  # noqa: F811
    _, ortu = _bolak_balik(server, tanpa_pin)
    awal = keadaan(server)
    kode, _, tajuk = minta(server, "/orang-tua/pin", token=ortu, data=data)
    assert (kode, tajuk["Location"]) == (303, "/orang-tua")
    assert "Set-Cookie" not in tajuk and tajuk["Cache-Control"] == "no-store"
    assert keadaan(server) == awal and pin_cocok(tanpa_pin, PIN)
    assert sessions.asal_mode_anak(ortu) is None and sessions.ambil_principal(ortu) is not None


@pytest.mark.parametrize("jalur", ["/murid", "/murid/paket", "/pembayaran", "/murid/lomba", "/murid/latihan-harian"])
def test_kembali_ke_halaman_anak_sesudah_pin_menuju_halaman_orang_tua(server, tanpa_pin, monkeypatch, jalur):  # noqa: F811
    """Tombol kembali membuka halaman anak dengan sesi orang tua: bukan pesan "sesi habis", dan isinya tidak terbuka."""
    monkeypatch.setenv("LATIHAN_HARIAN", "1")
    monkeypatch.setenv("OSN_LOMBA", "1")
    _, ortu = _bolak_balik(server, tanpa_pin)
    awal = keadaan(server)
    for data in (None, {"nama": "x"}):
        kode, isi, tajuk = minta(server, jalur, token=ortu, **({} if data is None else {"data": data}))
        if data is not None and kode != 303:
            assert kode in (400, 401, 403, 404)
            continue
        assert (kode, tajuk["Location"], isi) == (303, "/orang-tua", "")
        assert "Set-Cookie" not in tajuk
    assert keadaan(server) == awal and sessions.asal_mode_anak(ortu) is None


def test_sesi_orang_tua_yang_habis_tetap_diberi_tahu_di_halaman_anak(server, keluarga):  # noqa: F811
    token = token_ortu(keluarga)
    sessions.hapus(token)
    kode, _, tajuk = minta(server, "/murid", token=token)
    assert kode == 303 and tajuk["Location"].startswith("/masuk?galat=Sesi+kamu+sudah+habis")


def test_form_basi_tidak_membuka_atau_mereset_batas_tebakan_sandi(server, keluarga):  # noqa: F811
    token = token_ortu(keluarga)
    baru = {"pin": PIN_BARU, "pin_ulang": PIN_BARU}
    for _ in range(laju_masuk.BATAS_GAGAL):
        assert minta(server, "/orang-tua/pin", token=token, data={**baru, "sandi": SANDI_SALAH})[0] == 200
    assert minta(server, "/orang-tua/pin", token=token, data=baru)[0] == 303
    assert minta(server, "/orang-tua/pin", token=token, data={**baru, "sandi": SANDI_SALAH})[0] == 429
    assert pin_cocok(keluarga, PIN)


def test_sesi_yang_sudah_tidak_ada_tetap_diarahkan_masuk(server, keluarga):  # noqa: F811
    token = token_ortu(keluarga)
    sessions.hapus(token)
    awal = keadaan(server)
    kode, _, tajuk = minta(server, "/orang-tua/pin", token=token, data=BASI_MULAI)
    assert (kode, tajuk["Location"]) == (303, "/masuk") and keadaan(server) == awal


def test_form_basi_dari_mode_anak_tidak_dilayani(server, tanpa_pin):  # noqa: F811
    kode, _, tajuk = minta(server, "/orang-tua/pin", token=token_ortu(tanpa_pin), data=BASI_MULAI)
    anak = kuki_baru(tajuk)
    awal = keadaan(server)
    kode, _, tajuk = minta(server, "/orang-tua/pin", token=anak, data=BASI_MULAI)
    assert kode == 404 and "Set-Cookie" not in tajuk and keadaan(server) == awal


@pytest.mark.parametrize("data", [
    {"pin": PIN, "pin_ulang": PIN, "aksi": "lain"},
    {"pin": PIN, "pin_ulang": PIN, "asing": "1"},
    {"pin": PIN},
], ids=["aksi_asing", "kolom_asing", "kurang"])
def test_isian_cacat_tetap_ditolak_saat_pin_sudah_ada(server, keluarga, data):  # noqa: F811
    token = token_ortu(keluarga)
    awal = keadaan(server)
    assert minta(server, "/orang-tua/pin", token=token, data=data)[0] == 400
    assert keadaan(server) == awal
