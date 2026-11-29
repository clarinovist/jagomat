"""Ganti paket berstatus (Fase 6, K-E): permintaan terbuka menahan tagihan; ditutup sekali oleh admin."""
from __future__ import annotations

import pytest

import ganti_paket as gp
import jadwal_dasar as jd

AKUN = "akun_" + "a" * 32
AKUN_LAIN = "akun_" + "b" * 32
KINI = "2026-12-01T03:00:00"


@pytest.fixture()
def hidup(tmp_path, monkeypatch):
    monkeypatch.setenv("JADWAL_PRIVATE_DB", str(tmp_path / "jadwal-private.db"))
    monkeypatch.setattr(gp, "aktif", lambda: True)
    return tmp_path


def test_permintaan_menahan_sampai_admin_menutup(hidup):
    assert gp.ditahan(AKUN, 1) is False
    assert gp.catat(AKUN, 1, "mini", "biaya", KINI) is True
    assert gp.ditahan(AKUN, 1) is True
    assert gp.ditahan(AKUN, 2) is False and gp.ditahan(AKUN_LAIN, 1) is False
    assert gp.catat(AKUN, 1, "jeda", None, KINI) is False          # satu terbuka per anak
    pid = gp.terbuka_anak(AKUN, 1).id
    gp.tutup(pid, "selesai", oleh="admin", kini=KINI)
    assert gp.ditahan(AKUN, 1) is False
    with pytest.raises(jd.JadwalTidakDitemukan):
        gp.tutup(pid, "batal", oleh="admin", kini=KINI)


def test_sakelar_mati_tidak_menahan(hidup, monkeypatch):
    gp.catat(AKUN, 1, "mini", None, KINI)
    monkeypatch.setattr(gp, "aktif", lambda: False)
    assert gp.ditahan(AKUN, 1) is False


@pytest.mark.parametrize("tujuan,alasan", [("naik", None), ("mini", "x" * 41), ("mini", 5)])
def test_isian_tidak_sah_tanpa_tulis(hidup, tujuan, alasan):
    with pytest.raises(jd.JadwalTidakSah):
        gp.catat(AKUN, 1, tujuan, alasan, KINI)
    assert not (hidup / "jadwal-private.db").exists()
