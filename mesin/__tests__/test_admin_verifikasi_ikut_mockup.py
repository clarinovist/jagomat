"""Periksa bukti ikut mockup (8 Des 2026): riwayat keputusan sebagai garis waktu dan spanduk nominal kembar
sebagai catatan. Data SINTETIS."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_verifikasi_pages as verif  # noqa: E402

KEPUTUSAN = (
    {"keputusan": "tolak", "alasan": "Nominal tidak cocok", "dibuat": "2026-11-25T08:00:00"},
    {"keputusan": "setuju", "alasan": None, "dibuat": "2026-11-26T08:00:00"},
)


def test_riwayat_keputusan_tampil_sebagai_garis_waktu_bukan_tabel():
    isi = verif._riwayat(KEPUTUSAN)
    assert "<table" not in isi and '<ol class="admin-perjalanan">' in isi
    assert 'class="admin-langkah-merah"' in isi and "Nominal tidak cocok" in isi
    assert isi.index("Disetujui") < isi.index("Ditolak")  # terbaru di atas, seperti mockup


def test_riwayat_kosong_memakai_kalimat_belum_ada_keputusan():
    isi = verif._riwayat(())
    assert "Belum ada keputusan." in isi and "<table" not in isi


def test_spanduk_nominal_kembar_memakai_catatan_bukan_kartu_galat():
    isi = verif.spanduk_nominal_kembar(True)
    assert "<b>Periksa nominal kembar</b>" in isi and 'class="admin-kartu admin-catatan"' in isi
    assert "admin-galat" not in isi and "<h2>" not in isi
    assert verif.spanduk_nominal_kembar(False) == ""
