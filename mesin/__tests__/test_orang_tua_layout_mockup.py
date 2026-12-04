"""Halaman orang tua (mockup 4 Des 2026): lebar kolom, label topbar, dan kartu Laporan kosong. Render murni, tanpa DB."""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import funnel_style_alur  # noqa: E402
import orang_tua_pages  # noqa: E402
import orang_tua_style  # noqa: E402
import orang_tua_style_mockup  # noqa: E402
import peta_style_laporan_v3  # noqa: E402

ATURAN_LEBAR = ".murid-kanvas-st .funnel-alur-st { max-width: none; }"
ATURAN_PETA_V3 = f".funnel-alur-st:has(> .ortu-peta-v3-st) {{ max-width: {peta_style_laporan_v3.LEBAR_LAYAR_LEBAR}; }}"


def _html_pin(**kw) -> str:
    return orang_tua_pages.halaman_pin(**kw).decode("utf-8")


def _topbar(html: str) -> str:
    return re.search(r'<header class="murid-topbar-st">.*?</header>', html, re.S).group(0)


def _aturan(css: str, selektor: str) -> str:
    cocok = re.search(re.escape(selektor) + r" \{([^}]*)\}", css)
    assert cocok, selektor
    return cocok.group(1)


def test_kolom_orang_tua_selebar_main_tanpa_mengubah_funnel_publik():
    assert ATURAN_LEBAR in _html_pin()
    assert ".funnel-alur-st { max-width: 30rem;" in funnel_style_alur.GAYA_ALUR
    assert "murid-kanvas" not in funnel_style_alur.GAYA_ALUR


def test_override_lebar_dimuat_sebelum_aturan_peta_v3_agar_peta_tetap_melebar():
    html = _html_pin()
    assert ATURAN_PETA_V3 in html
    assert html.index(ATURAN_LEBAR) < html.index(ATURAN_PETA_V3)


def test_topbar_halaman_orang_tua_memuat_label_dan_kembali():
    topbar = _topbar(_html_pin())
    assert '<span class="murid-topbar-label-st">Halaman orang tua</span>' in topbar
    assert 'href="/murid"' in topbar and "Kembali</a></span>" in topbar  # tautan di dalam slot bertumpuk


def test_topbar_jalur_tanpa_kembali_hanya_menampilkan_label():
    topbar = _topbar(_html_pin(kembali=False))
    assert "Halaman orang tua" in topbar and "<a " not in topbar and "Kembali" not in topbar


def test_slot_topbar_bertumpuk_rata_kanan_dan_tautan_tetap_bergaya_aksi():
    import murid_shell
    assert "display: grid; justify-items: end;" in _aturan(murid_shell.GAYA_SHELL_MURID,
                                                           ".murid-topbar-st > .murid-topbar-tumpuk-st")
    assert ".murid-topbar-st > .murid-topbar-tumpuk-st > a" in murid_shell.AKSI_TOPBAR


def test_kartu_laporan_kosong_rata_kiri_dengan_bingkai_solid():
    regra = _aturan(orang_tua_style.GAYA_ORTU, ".ortu-kosong-st")
    assert "text-align: left" in regra and "justify-items: start" in regra
    assert "dashed" not in regra and "center" not in regra
    assert "solid" in _aturan(orang_tua_style.GAYA_ORTU, ".ortu-kartu-st")


def test_kartu_sambutan_cek_tetap_rata_tengah_keputusan_k4():
    regra = _aturan(orang_tua_style_mockup.GAYA_ORTU_MOCKUP, ".ortu-sambutan-st")
    assert "text-align: center" in regra and "justify-items: center" in regra


def _data_ortu(**kw):
    import orang_tua_data
    return orang_tua_data.DataOrangTua("Anak Sintetis", {"status": "belum_mulai"}, None, None, **kw)


def test_topbar_sub_halaman_peta_kembali_tanpa_judul_ganda():
    topbar = _topbar(orang_tua_pages.halaman_peta(_data_ortu()).decode("utf-8"))
    assert "Halaman orang tua" in topbar and "Kembali</a></span>" in topbar
    assert "Ayah/Bunda" not in topbar  # mockup: "Halaman orang tua" + "← Kembali", bukan dua nama halaman


def test_topbar_jalur_tautan_menampilkan_nama_dan_kelas_tanpa_tautan():
    topbar = _topbar(orang_tua_pages.halaman_isi(_data_ortu(kelas=4), ada_pin=False, baca_saja=True).decode("utf-8"))
    assert '<span class="murid-topbar-sub-st">Anak Sintetis · Kelas 4</span>' in topbar and "<a " not in topbar


def test_topbar_jalur_tautan_tanpa_kelas_hanya_nama_dan_akun_tetap_kembali():
    tanpa_kelas = _topbar(orang_tua_pages.halaman_isi(_data_ortu(), ada_pin=False, baca_saja=True).decode("utf-8"))
    assert '<span class="murid-topbar-sub-st">Anak Sintetis</span>' in tanpa_kelas
    akun = _topbar(orang_tua_pages.halaman_isi(_data_ortu(kelas=4), ada_pin=False).decode("utf-8"))
    assert "Kembali</a></span>" in akun and "murid-topbar-sub-st" not in akun


def test_topbar_pin_jalur_tautan_tanpa_data_anak():
    assert "murid-topbar-sub-st" not in _topbar(_html_pin(kembali=False))
