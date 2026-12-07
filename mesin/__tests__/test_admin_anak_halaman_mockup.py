"""Daftar dan detail Anak & orang tua: tampilan ikut mockup admin (10 baris per halaman, zona bahaya)."""

import inspect
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_anak_baca as B  # noqa: E402
import admin_anak_pages as P  # noqa: E402

BARIS_PER_HALAMAN_MOCKUP = 10


def test_daftar_anak_tampil_sepuluh_baris_per_halaman_bawaan():
    # Arrange
    bawaan = inspect.signature(B.baca_daftar).parameters["per_halaman"].default

    # Act / Assert
    assert bawaan == BARIS_PER_HALAMAN_MOCKUP
    assert B.BATAS_BARIS == BARIS_PER_HALAMAN_MOCKUP


def test_zona_hapus_anak_tampil_nonaktif_saat_profil_tidak_boleh_dihapus():
    # Arrange
    data = SimpleNamespace(anak=SimpleNamespace(login_id="akun_a", id=7))

    # Act
    isi = P._zona_bahaya(data, True, False)

    # Assert
    assert "disabled>Hapus anak" in isi
    assert "/admin/tinjau?aksi=student_delete" not in isi
    assert "riwayat atau referensi terlindungi" in isi


def test_zona_hapus_anak_tautan_tinjau_saat_boleh_dihapus():
    # Arrange
    data = SimpleNamespace(anak=SimpleNamespace(login_id=None, id=7))

    # Act
    isi = P._zona_bahaya(data, True, True)

    # Assert
    assert 'href="/admin/tinjau?aksi=student_delete&amp;id=7"' in isi
    assert "disabled" not in isi


def test_zona_bahaya_kosong_untuk_baca_saja():
    data = SimpleNamespace(anak=SimpleNamespace(login_id="akun_a", id=7))
    assert P._zona_bahaya(data, False, True) == ""
