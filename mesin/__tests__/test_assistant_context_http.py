"""HTTP konteks Pendamping: owner, consent, payload minimum, dan invalidasi."""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import assistant_context  # noqa: E402
import assistant_policy  # noqa: E402
import assistant_schema  # noqa: E402
import assistant_service  # noqa: E402
import assistant_store  # noqa: E402
import auth  # noqa: E402
import database  # noqa: E402
import sessions  # noqa: E402
from http_test_kit import ServerUji  # noqa: E402
from test_assistant_runtime import ProviderPalsu, _consent, _token_guru  # noqa: E402


@pytest.fixture()
def server(tmp_path, monkeypatch):
    monkeypatch.setenv("PENDAMPING_AKTIF", "1")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "kunci-sintetis")
    monkeypatch.setenv("DEEPSEEK_MODEL", "deepseek-flash")
    monkeypatch.setattr(sessions, "BERKAS_SESI", tmp_path / "sesi.json")
    monkeypatch.setattr(assistant_schema, "BAWAAN", tmp_path / "pendamping.db")
    palsu = ProviderPalsu()
    monkeypatch.setattr(assistant_service, "panggil_provider_default", palsu)
    s = ServerUji(tmp_path, monkeypatch)
    with s.buka() as kon:
        anak = database.tambah_siswa(kon, "Anak Konteks", "P3", pemilik="guru")
        sesi = database.buat_sesi(kon, anak, seed=42)
        asing = database.tambah_siswa(kon, "Anak Asing", "P3", pemilik="ortu-b")
        sesi_asing = database.buat_sesi(kon, asing, seed=43)
        database.tandai_selesai(kon, sesi)
    s.konteks_ids = (anak, sesi, asing, sesi_asing)
    s.provider = palsu
    yield s
    s.berhenti()


def _origin(server):
    return {"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"}


def test_http_admin_tidak_mendapat_jalur_konteks(server):
    anak, _, _, _ = server.konteks_ids
    akun = auth.cari_akun("guru")
    token_admin = sessions.buat(
        akun["pengguna"], "admin", id_akun=akun["id_akun"],
        revisi_auth=akun["revisi_auth"],
    )
    sebelum = len(server.provider.panggilan)
    kode, isi, _ = server.minta(
        f"/pendamping/konteks/anak/{anak}", cookie=token_admin
    )
    assert kode == 401
    assert "Pilih konteks" not in isi
    assert len(server.provider.panggilan) == sebelum


















def test_http_context_tidak_ada_di_permukaan_murid(server):
    anak, sesi, _, _ = server.konteks_ids
    akun = auth.cari_akun("feby")
    token = sessions.buat(
        akun["pengguna"], "murid", id_akun=akun["id_akun"],
        revisi_auth=akun["revisi_auth"],
    )
    for jalur in (
        f"/pendamping/konteks/anak/{anak}",
        f"/pendamping/konteks/sesi/{sesi}",
        f"/pendamping/konteks/soal/{sesi}:1",
    ):
        kode, isi, _ = server.minta(jalur, cookie=token)
        assert kode == 401
        assert "Pilih konteks" not in isi


