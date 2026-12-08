"""Kelas & jadwal ikut mockup (Q2): slot Private kosong dan form Buat slot dengan satu label Mulai (WIB)."""

import jadwal_private_admin_pages as ui_private


def test_kartu_slot_kosong_memakai_satu_kalimat_tanpa_keadaan_bermaskot():
    # Arrange
    judul = "Slot pekan ini · 8-14 Des"

    # Act
    html = ui_private._kartu_slot_kosong(judul)

    # Assert
    assert '<p class="admin-meta">Belum ada slot.</p>' in html
    assert "admin-kosong" not in html


def test_form_buat_slot_memakai_satu_label_mulai_wib_tanpa_judul_tambahan():
    # Arrange
    guru = {"akun_ani": "Guru Contoh Ani"}

    # Act
    html = ui_private._form_buat_slot(guru, {"csrf": "csrf-uji", "tinjauan": "tinjau-uji"})

    # Assert
    assert "<legend>Mulai (WIB)</legend>" in html
    assert 'name="tanggal"' in html and 'name="jam"' in html
    assert "<h2>" not in html
