"""Panel admin Riset konsumen dicabut (Keputusan Pemilik 5 Des 2026, K3 tahap 1).

Rute admin riset menjawab 404 (GET dan POST, termasuk POST dengan token sah yang tidak menulis
wawancara), menu admin tidak memuat butir riset, dan halaman publik /riset tetap 200.
Data sintetis; DB riset sementara di tmp_path, tidak menyentuh DB live.
"""
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_http  # noqa: E402
import admin_security  # noqa: E402
import auth  # noqa: E402
import research_store  # noqa: E402
from admin_transfer_kit import login_admin, minta_admin  # noqa: E402
from cek_http_kit import AKUN_ADMIN  # noqa: E402
from pesanan_transfer_http_kit import (  # noqa: E402,F401
    jam, keluarga, minta_mentah, server, tertutup, transfer,
)

RUTE_RISET_GET = (
    "/admin/riset",
    "/admin/riset/matriks",
    "/admin/riset/wawancara?id=sintetis",
    "/admin/riset/isi?id=sintetis&q=Q1",
)
RUTE_RISET_POST = (
    "/admin/riset/buat",
    "/admin/riset/jawaban",
    "/admin/riset/finalisasi",
    "/admin/riset/koreksi",
    "/admin/riset/redaksi",
    "/admin/riset/tarik",
    "/admin/riset/ekspor",
)


def _data_buat(cookie):
    """Form buat wawancara dengan csrf dan tinjauan yang sah untuk sesi admin ini."""
    akun = auth.cari_akun(AKUN_ADMIN[0])
    return {
        "csrf": admin_http._csrf(akun, cookie),
        "tinjauan": admin_security.buat_tinjauan(akun, cookie, "riset_buat", {"section": "riset"}),
        "kode_responden": "R90",
        "sumber": "internal",
        "diwawancarai": "2026-12-01T09:00",
        "consent_wawancara": "1",
    }


@pytest.mark.parametrize("jalur", RUTE_RISET_GET)
def test_rute_riset_admin_menjawab_404(transfer, jalur):
    cookie = login_admin(transfer)

    kode, _isi, _tajuk = minta_admin(transfer, jalur, cookie)

    assert kode == 404


@pytest.mark.parametrize("jalur", RUTE_RISET_POST)
def test_rute_riset_admin_post_menjawab_404(transfer, jalur):
    cookie = login_admin(transfer)

    kode, _isi, _tajuk = minta_admin(transfer, jalur, cookie, {})

    assert kode == 404


def test_post_buat_wawancara_dengan_token_sah_tetap_404_dan_tidak_menulis(transfer, monkeypatch, tmp_path):
    db = tmp_path / "riset-konsumen.db"
    research_store.siapkan(db, sekarang=1)
    monkeypatch.setattr(research_store, "BAWAAN", db)
    cookie = login_admin(transfer)

    kode, _isi, _tajuk = minta_admin(transfer, "/admin/riset/buat", cookie, _data_buat(cookie))

    assert kode == 404
    with sqlite3.connect(db) as kon:
        assert kon.execute("SELECT COUNT(*) FROM wawancara_riset").fetchone()[0] == 0


def test_rute_riset_admin_404_sama_dengan_rute_tak_dikenal(transfer):
    cookie = login_admin(transfer)

    riset = minta_admin(transfer, "/admin/riset", cookie)[:2]
    tak_dikenal = minta_admin(transfer, "/admin/tidak-ada", cookie)[:2]

    assert riset == tak_dikenal


def test_menu_admin_tanpa_butir_dan_tautan_riset_konsumen(transfer):
    cookie = login_admin(transfer)

    kode, isi, _tajuk = minta_admin(transfer, "/admin", cookie)

    assert kode == 200
    assert "Riset konsumen" not in isi
    assert 'href="/admin/riset' not in isi


def test_halaman_publik_riset_tetap_200(server):
    kode, _isi, _tajuk = minta_mentah(server, "/riset", None)

    assert kode == 200
