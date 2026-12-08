"""Tombol "Tolak bukti…" di halaman verifikasi: aktif setelah sandi Setujui terisi (JS), markup server tetap tanpa disabled."""
from __future__ import annotations

import shutil
import subprocess

import pytest

import admin_verifikasi_browser as browser
import admin_verifikasi_pages as V

TOKEN = ("csrf-uji", "tinjauan-uji")


def test_markup_tolak_tanpa_skrip_tidak_disabled_agar_jalur_tanpa_js_tetap_sama():
    isi = V._form_tolak(TOKEN)

    assert 'data-buka-tolak aria-expanded="false"' in isi
    assert "disabled" not in isi


def test_skrip_mengunci_tombol_tolak_sampai_sandi_setujui_atau_jendela_terisi():
    skrip = browser.SKRIP_KUNCI_SETUJU

    for penanda in ("sandiSetujui", "tombol.disabled = !siapSandi()", "closest('.admin-form-tolak')", "[data-jendela]"):
        assert penanda in skrip


def test_skrip_menyalin_sandi_setujui_ke_form_tolak_lalu_memicu_input():
    skrip = browser.SKRIP_KUNCI_SETUJU

    assert "sandiTolak.value = sandiSetujui.value" in skrip
    assert "new Event('input', { bubbles: true })" in skrip


def test_skrip_kunci_setujui_lolos_pemeriksaan_sintaks_javascript(tmp_path):
    node = shutil.which("node")
    if node is None:
        pytest.skip("node tidak ada di PATH; sintaks JS tidak diperiksa")
    berkas = tmp_path / "kunci.js"
    berkas.write_text(browser.SKRIP_KUNCI_SETUJU, encoding="utf-8")

    hasil = subprocess.run([node, "--check", str(berkas)], capture_output=True, text=True, timeout=30)

    assert hasil.returncode == 0, hasil.stderr
