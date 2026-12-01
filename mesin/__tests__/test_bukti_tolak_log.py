"""Log alasan penolakan jalur bukti (`bukti_tolak_log`): satu baris JSON, alasan dari allowlist, tak pernah melempar (data sintetis)."""
import json
import sys

import pytest

import bukti_tolak_log as log

RUTE = "/murid/paket/bukti"


def _baris_json(capsys) -> list:
    return [json.loads(baris) for baris in capsys.readouterr().out.splitlines() if baris.strip()]


class _StdoutRusak:
    def write(self, _teks):
        raise OSError("pipa putus")

    def flush(self):
        raise OSError("pipa putus")


def test_menulis_satu_baris_json_dengan_rute_kode_dan_alasan(capsys):
    # Arrange, Act
    log.catat(RUTE, 409, "duplikat")

    # Assert
    assert _baris_json(capsys) == [{"tolak_bukti": {"rute": RUTE, "kode": 409, "alasan": "duplikat"}}]


@pytest.mark.parametrize("alasan", sorted(log.ALASAN_DIKENAL))
def test_alasan_dalam_allowlist_ditulis_apa_adanya(capsys, alasan):
    log.catat(RUTE, 400, alasan)
    assert _baris_json(capsys)[0]["tolak_bukti"]["alasan"] == alasan


def test_alasan_di_luar_allowlist_menjadi_lain(capsys):
    log.catat(RUTE, 400, "budi_berkas.pdf")
    assert _baris_json(capsys)[0]["tolak_bukti"]["alasan"] == "lain"


def test_stdout_rusak_tidak_melempar_keluar(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdout", _StdoutRusak())
    log.catat(RUTE, 409, "duplikat")
    assert "bukti_tolak_log" in capsys.readouterr().err


def test_nilai_kode_tak_bisa_diserialkan_tidak_melempar(capsys):
    log.catat(RUTE, object(), "duplikat")
    assert "bukti_tolak_log" in capsys.readouterr().err
