"""Jatah harian email orang tua: bawaan, env sah, dan env tidak sah (= bawaan)."""
import pytest

import surel_ortu_batas as batas


def test_bawaan_tanpa_env(monkeypatch):
    monkeypatch.delenv(batas.ENV_BATAS, raising=False)
    assert (batas.harian(), batas.konfirmasi(), batas.sandi()) == (90, 30, 30)


@pytest.mark.parametrize("teks, harian, bagian", [("300", 300, 100), (" 3000 ", 3000, 1000), ("2", 2, 1),
                                                  ("50000", 50000, 16666)])
def test_env_sah(monkeypatch, teks, harian, bagian):
    monkeypatch.setenv(batas.ENV_BATAS, teks)
    assert (batas.harian(), batas.konfirmasi(), batas.sandi()) == (harian, bagian, bagian)


@pytest.mark.parametrize("teks", ["", "   ", "0", "-1", "abc", "1.5", "0100", "50001", "1000000", "90 kirim"])
def test_env_tidak_sah_memakai_bawaan(monkeypatch, teks):
    monkeypatch.setenv(batas.ENV_BATAS, teks)
    assert (batas.harian(), batas.konfirmasi(), batas.sandi()) == (90, 30, 30)
