"""Titik Pendamping yang dilepas (P10 Fase 4 tahap A, unwire saja).

Setiap titik yang diputus harus 404 (atau diabaikan) tanpa efek pada DB Pendamping:
- rute `/pendamping*` (GET dan POST) identik dengan jalur tak dikenal;
- `/akun?section=arsip-pendamping` menjadi galat parameter;
- `?bantuan=` di halaman sesi/anak tidak lagi memunculkan panel Pendamping;
- pemicu Tanya tidak dirender di halaman guru;
- fallback tujuan login tidak pernah mengarah ke `/pendamping` atau luar situs.

Data sepenuhnya sintetis; DB Pendamping diarahkan ke tmp_path dan diperiksa tidak pernah dibuat.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import assistant_schema  # noqa: E402
import auth_http  # noqa: E402
import database  # noqa: E402
import funnel_flag  # noqa: E402
from http_test_kit import SANDI_GURU, ServerUji  # noqa: E402

NAMA_ANAK = "Anak Sintetis Dilepas"
JALUR_TAK_DIKENAL = "/rute-uji-tidak-ada-zz"
RUTE_PENDAMPING = (
    "/pendamping",
    "/pendamping/riwayat",
    "/pendamping/chat-baru",
    "/pendamping/inline/sesi/1",
)
GURU = ("guru", SANDI_GURU)
PEMICU_TANYA = 'class="pendamping-pemicu'


@pytest.fixture()
def uji(tmp_path, monkeypatch):
    server = ServerUji(tmp_path, monkeypatch)
    db_pendamping = tmp_path / "pendamping.db"
    monkeypatch.setattr(assistant_schema, "BAWAAN", db_pendamping)
    try:
        with server.buka() as kon:
            anak = database.tambah_siswa(kon, NAMA_ANAK, "P3", pemilik="guru")
            server.sesi = database.buat_sesi(kon, anak, 7)
        server.anak = anak
        yield server, db_pendamping
    finally:
        server.berhenti()


@pytest.mark.parametrize("jalur", RUTE_PENDAMPING)
def test_get_pendamping_sama_dengan_jalur_tak_dikenal_tanpa_efek(uji, jalur):
    server, db = uji
    kode_asing, isi_asing, _ = server.minta(JALUR_TAK_DIKENAL, auth=GURU)
    kode, isi, _ = server.minta(jalur, auth=GURU)

    assert kode == kode_asing == 404
    assert isi == isi_asing
    assert not db.exists()


@pytest.mark.parametrize("jalur", RUTE_PENDAMPING)
def test_post_pendamping_sama_dengan_jalur_tak_dikenal_tanpa_efek(uji, jalur):
    server, db = uji
    kode_asing, _, _ = server.minta(JALUR_TAK_DIKENAL, data={"aksi": "chat-baru"}, auth=GURU)
    kode, _, _ = server.minta(jalur, data={"aksi": "chat-baru"}, auth=GURU)

    assert kode == kode_asing
    assert kode not in (200, 201, 303)
    assert not db.exists()


def test_arsip_pendamping_di_akun_menjadi_galat_parameter_tanpa_efek(uji):
    server, db = uji
    kode, _, _ = server.minta("/akun?section=arsip-pendamping", auth=GURU)

    assert kode == 404
    assert not db.exists()


def test_bantuan_query_diabaikan_di_halaman_sesi_tanpa_panel_atau_efek(uji):
    server, db = uji
    kode, isi, _ = server.minta(
        f"/sesi/{server.sesi}?bantuan=sesi:{server.sesi}", auth=GURU,
    )

    assert kode == 200
    assert PEMICU_TANYA not in isi
    assert not db.exists()


def test_bantuan_query_di_halaman_anak_ditolak_404_tanpa_efek(uji):
    # Kunci `bantuan` asing bagi filter profil -> galat parameter (404), seperti jalur tak dikenal.
    server, db = uji
    kode, _, _ = server.minta(
        f"/anak/{server.anak}?section=latihan&bantuan=anak:{server.anak}", auth=GURU,
    )

    assert kode == 404
    assert not db.exists()


@pytest.mark.parametrize("jalur", ("/sesi/{sesi}", "/anak/{anak}?section=latihan"))
def test_halaman_guru_tidak_merender_pemicu_tanya(uji, jalur):
    server, db = uji
    kode, isi, _ = server.minta(jalur.format(sesi=server.sesi, anak=server.anak), auth=GURU)

    assert kode == 200
    assert PEMICU_TANYA not in isi
    assert not db.exists()


@pytest.mark.parametrize(
    "nilai",
    ("/pendamping", "/pendamping/konteks/sesi/1", "/pendamping/konteks/soal/2:1",
     "https://evil.example/", "//evil.example", "/guru"),
)
def test_tujuan_lanjut_tidak_pernah_mengarah_ke_pendamping_atau_luar(monkeypatch, nilai):
    monkeypatch.setattr(funnel_flag, "funnel_aktif", lambda: True)

    assert auth_http.tujuan_lanjut(nilai) == ""


@pytest.mark.parametrize("nilai", ("/cek-kemampuan/mulai", "/cek-kemampuan/hasil"))
def test_tujuan_cek_tetap_berlaku_saat_funnel_hidup(monkeypatch, nilai):
    monkeypatch.setattr(funnel_flag, "funnel_aktif", lambda: True)

    assert auth_http.tujuan_lanjut(nilai) == nilai


def test_tujuan_cek_ditolak_saat_funnel_mati(monkeypatch):
    monkeypatch.setattr(funnel_flag, "funnel_aktif", lambda: False)

    assert auth_http.tujuan_lanjut("/cek-kemampuan/mulai") == ""
