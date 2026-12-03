"""Gaya Panel Guru mengikuti mockup 28 Nov: menu berikon dan sesi nanti tanpa amber.
Markup beranda v1 (sesi amber, daftar Perlu, dua kolom) dipensiunkan: beranda hanya v2 (lihat test_panel_guru_http)."""
from __future__ import annotations

import re
from pathlib import Path

import guru_panel_pages as halaman

MENU = [{"href": "/guru", "label": "Beranda"}, {"href": "/guru/murid", "label": "Murid"},
        {"href": "/guru/jadwal", "label": "Setelah sesi", "lencana": 2}]
SESI = {"mulai": "2026-12-10T09:00:00", "judul": "Raka · Private", "jenis": "privat", "ke": 4, "total": 8,
        "menit_lagi": 8, "masuk": "https://contoh.invalid/k", "lihat_href": "/guru/murid/x", "lihat_label": "Lihat Raka"}


def test_menu_tiap_item_berikon_dekoratif():
    isi = halaman.menu("/guru", MENU).split('<details', 1)[0]
    assert isi.count("<svg") == 3 and isi.count('aria-hidden="true"') == 3
    assert 'aria-current="page"' in isi and '<span class="pg-lencana">2</span>' in isi


def test_menu_lama_item_di_luar_bilah_hp_masuk_laci_lainnya():
    # Arrange: /guru dan /guru/murid ada di bilah HP v2, /guru/jadwal tidak
    # Act
    isi = halaman.menu("/guru/jadwal", MENU)
    baris, laci = isi.split('<details class="pg-lainnya-hp">', 1)
    # Assert: baris menu menandai item non-bilah agar disembunyikan di HP; laci memuatnya plus Akun
    assert '<a href="/guru/jadwal" class="pg-hp-lainnya" aria-current="page">' in baris
    assert '<a href="/guru">' in baris and 'href="/guru" class="pg-hp-lainnya"' not in baris
    assert '<summary>' in laci and "Lainnya" in laci
    assert 'href="/guru/jadwal" aria-current="page"' in laci and 'href="/akun"' in laci
    assert 'href="/guru/murid"' not in laci and 'href="/guru"' not in laci


def test_gaya_laci_lainnya_hanya_tampil_di_hp():
    gaya = halaman.GAYA
    awal_hp = gaya.index("@media (max-width:", gaya.index(".pg-lainnya-hp { display: none; }"))
    assert ".pg-lainnya-hp { display: none; }" in gaya[:awal_hp]
    assert ".pg-menu > a.pg-hp-lainnya { display: none; }" in gaya[awal_hp:]


def test_sesi_nanti_tidak_amber():
    nanti = dict(SESI, menit_lagi=None, masuk=None)
    assert "pg-sesi-kini" not in halaman._kartu_sesi(nanti)


def test_modul_ikon_tanpa_hex():
    import guru_panel_ikon
    kode = Path(guru_panel_ikon.__file__).read_text(encoding="utf-8")
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", kode)
