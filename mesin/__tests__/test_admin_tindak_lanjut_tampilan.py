"""Follow-up tampilan admin (5 Des 2026): CSS kelas yang tak dipakai dihapus (F5) dan judul zona refund
Peta mengikuti mockup (F7a). Murni data sintetis; tanpa DB dan tanpa server."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_pesanan_detail_pages as dui  # noqa: E402
import admin_style_components as komponen  # noqa: E402
import design_tokens as T  # noqa: E402


def test_css_komponen_admin_tidak_lagi_memuat_kelas_pendaftaran_yang_tak_dipakai():
    # Arrange
    css = komponen.gaya_komponen(T)

    # Act
    ada = ".admin-pendaftaran" in css

    # Assert
    assert ada is False


def test_zona_refund_peta_memakai_judul_pengembalian_dana_seperti_mockup():
    # Act
    isi = dui.zona_refund("")

    # Assert
    assert "Pengembalian dana" in isi
    assert "Pengecualian: catat uang kembali" not in isi
