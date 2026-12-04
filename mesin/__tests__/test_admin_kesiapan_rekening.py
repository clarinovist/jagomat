"""Baris Rekening transfer di Kesiapan layanan: hanya bank dan nomor tersamar; galat baca tanpa kartu alert (sintetis)."""
from __future__ import annotations

import re
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_launch_pages as launch  # noqa: E402
import admin_rekening_http as rekening_http  # noqa: E402
import admin_rekening_pages as rekening  # noqa: E402
import admin_style  # noqa: E402
import design_tokens as T  # noqa: E402

NOMOR_SINTETIS = "1234567890129"
BANK_SINTETIS = "Bank Contoh"
ATAS_NAMA_SINTETIS = "Pemilik Contoh"


def _terisi():
    return {"status": rekening.KEADAAN_TERISI, "nama_bank": BANK_SINTETIS, "atas_nama": ATAS_NAMA_SINTETIS,
            "nomor": NOMOR_SINTETIS, "revisi": 2, "diperbarui": 0, "actor": "admin-contoh", "sidik": "sidik"}


def test_subjudul_rekening_hanya_bank_dan_empat_digit_terakhir():
    penting, subjudul = rekening.ringkas_kesiapan(_terisi())

    assert penting is False
    assert subjudul == "Bank Contoh · " + rekening.topeng_nomor(NOMOR_SINTETIS)
    assert subjudul.endswith("0129") and "1234567890" not in subjudul and ATAS_NAMA_SINTETIS not in subjudul


def test_rekening_kosong_dan_belum_dipasang_menjadi_penting():
    assert rekening.ringkas_kesiapan({"status": rekening.KEADAAN_KOSONG}) == (True, rekening.COPY_BELUM_SINGKAT)
    assert rekening.ringkas_kesiapan({"status": rekening.KEADAAN_BELUM_DIPASANG})[0] is True


def test_galat_baca_rekening_jadi_baris_penting_tanpa_kartu_alert(monkeypatch):
    def gagal(_path):
        raise sqlite3.Error("sintetis")

    monkeypatch.setattr(rekening_http, "_keadaan", gagal)

    kesiapan = rekening_http.kesiapan_rekening()
    html = launch._baris_rekening(kesiapan)[0]

    assert kesiapan == rekening.KESIAPAN_GALAT
    assert 'role="alert"' not in html and 'id="rekening"' not in html and "admin-galat" not in html
    assert '<span class="admin-pri perhatian">● Penting</span>' in html


def test_umur_telat_memakai_aturan_yang_menang_di_atas_umur_biasa():
    aturan = re.search(r"\.admin-umur\.admin-umur-telat \{([^}]*)\}", admin_style.GAYA_ADMIN)

    assert aturan and T.ADMIN_URGEN_TEKS in aturan.group(1) and "font-weight: 600" in aturan.group(1)
    assert re.search(r"(?m)^\.admin-umur-telat \{", admin_style.GAYA_ADMIN) is None
