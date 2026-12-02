"""Memori lintas chat harus eksplisit, terbatas, dan dikendalikan orang tua."""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import assistant_policy  # noqa: E402
import assistant_schema  # noqa: E402
import assistant_service  # noqa: E402
import assistant_store  # noqa: E402
import auth  # noqa: E402
import sessions  # noqa: E402
from http_test_kit import ServerUji  # noqa: E402
from test_assistant_runtime import ProviderPalsu, _consent, _token_guru  # noqa: E402

AKUN = "akun_" + "a" * 32


@pytest.fixture()
def kon(tmp_path):
    path = tmp_path / "pendamping.db"
    assistant_schema.siapkan(path)
    with assistant_schema.buka(path) as koneksi:
        yield koneksi


@pytest.fixture()
def server(tmp_path, monkeypatch):
    monkeypatch.setenv("PENDAMPING_AKTIF", "1")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "kunci-sintetis")
    monkeypatch.setenv("DEEPSEEK_MODEL", "deepseek-flash")
    monkeypatch.setattr(sessions, "BERKAS_SESI", tmp_path / "sesi.json")
    monkeypatch.setattr(assistant_schema, "BAWAAN", tmp_path / "pendamping.db")
    palsu = ProviderPalsu(respons={
        "jawaban": "Baik, saya akan menjawab lebih ringkas.",
        "draft_memori": {
            "lingkup": "preferensi_orang_tua",
            "isi": "Jelaskan secara ringkas dengan satu contoh konkret.",
        },
        "usulan_latihan": None,
        "butuh_klarifikasi": False,
    })
    monkeypatch.setattr(assistant_service, "panggil_provider_default", palsu)
    s = ServerUji(tmp_path, monkeypatch)
    s.provider = palsu
    yield s
    s.berhenti()


def test_policy_draft_hanya_preferensi_orang_tua():
    draft = assistant_policy.validasi_draft_memori({
        "lingkup": "preferensi_orang_tua",
        "isi": "Jelaskan secara ringkas dan gunakan satu contoh konkret.",
    })
    assert draft.lingkup == "preferensi_orang_tua"
    for rusak in (
        {"lingkup": "profil_anak", "isi": "Simpan ini."},
        {"lingkup": "preferensi_orang_tua", "isi": "Anak saya malas."},
        {"lingkup": "preferensi_orang_tua", "isi": "Hubungi orang@example.test"},
        {"lingkup": "preferensi_orang_tua", "isi": "<b>Jawab singkat</b>"},
    ):
        with pytest.raises(ValueError):
            assistant_policy.validasi_draft_memori(rusak)















