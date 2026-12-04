"""Kontrak visual dropdown native dengan chevron yang konsisten."""

import design_tokens as T
from admin_style import GAYA_ADMIN
from form_style import GAYA_SELECT
from style_stitch import GAYA_STITCH
from teacher_style import GAYA_GURU


def test_chevron_select_punya_ruang_kanan_dan_posisi_konsisten():
    aturan = GAYA_SELECT.split(
        "select:not([multiple]):not([size]) {", 1
    )[1].split("}", 1)[0]
    assert "-webkit-appearance: none !important" in aturan
    assert "appearance: none !important" in aturan
    assert f"padding-inline-end: {T.SP_7} !important" in aturan
    assert f"right {T.SP_5} center" in aturan
    assert f"right {T.SP_4} center" in aturan
    assert f"background-size: {T.SP_2} {T.SP_2}, {T.SP_2} {T.SP_2}" in aturan
    assert T.TEKS_VARIAN in aturan


def test_select_multiple_dan_size_tidak_diganti_chevronnya():
    assert "select:not([multiple]):not([size])" in GAYA_SELECT
    assert "select {" not in GAYA_SELECT


def test_mode_kontras_paksa_memulihkan_indikator_native():
    fallback = GAYA_SELECT.split("@media (forced-colors: active)", 1)[1]
    assert "appearance: auto !important" in fallback
    assert "background-image: none !important" in fallback


def test_admin_mewarnai_chevron_select_sesuai_tema():
    blok = GAYA_ADMIN.split('@media screen and (prefers-color-scheme: dark)', 1)[1]
    aturan = blok.split('select:not([multiple]):not([size]) {', 1)[1].split('}', 1)[0]
    assert 'var(--admin-chevron-select)' in aturan
    assert '--admin-chevron-select: ' + T.ADMIN_REDUP_GELAP in blok


def _aturan_dasar():
    return GAYA_SELECT.split(
        ":where(select:not([multiple]):not([size])) {", 1
    )[1].split("}", 1)[0]


def test_wujud_dasar_select_berspecificity_nol_dan_tinggi_sentuh():
    aturan = _aturan_dasar()
    assert f"min-height: {T.TARGET_SENTUH}" in aturan
    assert f"border-radius: {T.RADIUS_SEDANG}" in aturan
    assert f"var(--select-garis, {T.BORDER_KONTROL})" in aturan
    assert f"background-color: var(--select-latar, {T.LATAR_KARTU})" in aturan
    # Shorthand background akan menghapus chevron (background-image).
    assert "background:" not in aturan
    assert "!important" not in aturan


def test_select_punya_fokus_terlihat_dan_status_nonaktif():
    assert ":where(select:not([multiple]):not([size])):focus-visible" in GAYA_SELECT
    fokus = GAYA_SELECT.split(":focus-visible {", 1)[1].split("}", 1)[0]
    assert f"var(--select-fokus, {T.FOKUS_AKSEN})" in fokus
    nonaktif = GAYA_SELECT.split(":disabled {", 1)[1].split("}", 1)[0]
    assert "cursor: not-allowed" in nonaktif


def test_admin_memetakan_warna_select_ke_variabel_tema():
    aturan = GAYA_ADMIN.split("select {", 1)[1].split("}", 1)[0]
    assert "--select-latar: var(--admin-permukaan)" in aturan
    assert "--select-teks: var(--admin-teks)" in aturan
    assert "--select-garis: var(--admin-border-kuat)" in aturan


def test_semua_bingkai_memuat_wujud_dasar_select():
    for gaya in (GAYA_ADMIN, GAYA_STITCH, GAYA_GURU):
        assert ":where(select:not([multiple]):not([size]))" in gaya
