"""Gaya Panel Guru mengikuti mockup 28 Nov: menu berikon, sesi berikutnya amber, daftar Perlu berikon, dua kolom."""
from __future__ import annotations

import re
from pathlib import Path

import guru_panel_pages as halaman

MENU = [{"href": "/guru", "label": "Beranda"}, {"href": "/guru/murid", "label": "Murid"},
        {"href": "/guru/jadwal", "label": "Setelah sesi", "lencana": 2}]
SESI = {"mulai": "2026-12-10T09:00:00", "judul": "Raka · Private", "jenis": "privat", "ke": 4, "total": 8,
        "menit_lagi": 8, "masuk": "https://contoh.invalid/k", "lihat_href": "/guru/murid/x", "lihat_label": "Lihat Raka"}
DATA = {"nama": "Kak Mutia", "kini": "2026-12-10T01:50:00", "sesi": [SESI], "menu": MENU, "jumlah_anak": 0,
        "minggu": {"sesi": 9, "hadir": 94, "tugas": 80, "tugas_tampil": True},
        "perlu": [{"judul": "Isi catatan", "meta": "Private", "href": "/guru/pertemuan/1", "aksi": "Isi"},
                  {"judul": "Periksa tugas", "meta": "Pertemuan 3", "href": "/guru/periksa/2", "aksi": "Periksa"},
                  {"judul": "Bima jauh", "meta": "Mini", "href": "/guru/kelas/3", "aksi": "Lihat"}]}


def _isi() -> str:
    return halaman.halaman_beranda(None, DATA).decode("utf-8")


def test_menu_tiap_item_berikon_dekoratif():
    isi = halaman.menu("/guru", MENU)
    assert isi.count("<svg") == 3 and isi.count('aria-hidden="true"') == 3
    assert 'aria-current="page"' in isi and '<span class="pg-lencana">2</span>' in isi


def test_sesi_berikutnya_amber_dengan_tombol_masuk_berikon():
    isi = _isi()
    assert "pg-sesi-kini" in isi
    assert re.search(r'class="pg-tombol pg-tombol-amber"[^>]*>\s*<svg[^>]*aria-hidden="true"', isi)


def test_sesi_nanti_tidak_amber():
    nanti = dict(SESI, menit_lagi=None, masuk=None)
    assert "pg-sesi-kini" not in halaman._kartu_sesi(nanti)


def test_daftar_perlu_berubin_ikon_per_jenis_dan_tautan_teks():
    isi = _isi()
    assert "pg-ik-koral" in isi and "pg-ik-teal" in isi and "pg-ik-amber" in isi
    assert isi.count('class="pg-lnk"') == 3 and "pg-tombol-garis" in isi  # garis tetap dipakai tombol Lihat Raka


def test_beranda_dua_kolom_jadwal_dan_minggu_di_kiri_perlu_di_kanan():
    isi = _isi()
    kolom = isi.index('class="pg-grid2"')
    assert kolom < isi.index('id="pg-jadwal"') < isi.index('id="pg-minggu"') < isi.index('id="pg-perlu"')
    assert isi.index('id="pg-minggu"') < isi.index('</div>', isi.index('id="pg-minggu"')) < isi.index('id="pg-perlu"')


def test_gaya_tanpa_inline_style_dan_tanpa_hex_di_modul_ikon():
    isi = _isi()
    assert "style=" not in isi[isi.index('<main class="pg-isi"'):isi.index("</main>")]
    import guru_panel_ikon
    kode = Path(guru_panel_ikon.__file__).read_text(encoding="utf-8")
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", kode)
