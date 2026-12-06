"""Panel Guru v2, T4d: laci Lainnya di HP, kalender Jadwal sebagai tautan, dan butir kecil Ketersediaan/Beranda.

Render dan pembaca murni; data sintetis, tanpa DB dan tanpa HTTP.
"""
from __future__ import annotations

import calendar
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import guru_honor_dasar  # noqa: E402
import guru_ketersediaan_v2  # noqa: E402
import guru_notifikasi_dasar  # noqa: E402
import guru_panel_http as panel  # noqa: E402
import guru_v2_pages as v2  # noqa: E402
import guru_v2_shell as S  # noqa: E402

GERBANG_PENUH = {"tugas": True, "murid": True, "tetap": True, "lomba": True, "lembaga": True}
BILAH_HP = ("/guru", "/guru/jadwal-mengajar", "/guru/murid", "/guru/tugas-penilaian")
HANYA_DI_LACI = ("/guru/kelas", "/guru/lomba", "/guru/jadwal-tetap", "/guru/honor", "/lembaga")


def _menu(monkeypatch, *, honor: bool = True, **gerbang_ubah) -> list:
    """Daftar item menu seperti di Panel Guru; honor dimatikan lewat sakelar, gerbang lain lewat argumen."""
    monkeypatch.setattr(guru_honor_dasar, "aktif", lambda: honor)
    return panel.item_menu({**GERBANG_PENUH, **gerbang_ubah})


def _data_bulan() -> dict:
    return {"senin": date(2026, 11, 30), "tahun": 2026, "bulan": 12, "sesi": [],
            "hari_ini": date(2026, 12, 3)}


def test_laci_lainnya_memuat_item_di_luar_bilah_dan_akun(monkeypatch):
    # Arrange
    item = _menu(monkeypatch)

    # Act
    laci = S.laci_lainnya(item, "/guru", nama="Ani")

    # Assert
    for href in HANYA_DI_LACI + (S.RUTE_AKUN,):
        assert 'href="%s"' % href in laci


def test_laci_lainnya_tidak_memuat_butir_bilah_hp(monkeypatch):
    # Arrange
    item = _menu(monkeypatch)

    # Act
    laci = S.laci_lainnya(item, "/guru", nama="Ani")

    # Assert
    for href in BILAH_HP:
        assert 'href="%s"' % href not in laci


def test_item_mati_tidak_tampil_di_laci_maupun_sidebar(monkeypatch):
    # Arrange
    item = _menu(monkeypatch, honor=False, tetap=False, lomba=False, lembaga=False)

    # Act
    laci = S.laci_lainnya(item, "/guru", nama="Ani")
    sidebar = S.samping("/guru", item, nama="Ani")

    # Assert
    for href in ("/guru/jadwal-tetap", "/guru/honor", "/guru/lomba", "/lembaga"):
        assert 'href="%s"' % href not in laci
        assert 'href="%s"' % href not in sidebar
    assert 'href="/guru/kelas"' in laci


def test_laci_dan_sidebar_memakai_daftar_item_yang_sama(monkeypatch):
    # Arrange
    item = _menu(monkeypatch)

    # Act
    sidebar = S.samping("/guru", item, nama="Ani")

    # Assert
    for butir in item:
        assert 'href="%s"' % butir["href"] in sidebar


def test_laci_lainnya_menandai_butir_aktif_dan_tombolnya(monkeypatch):
    # Arrange
    item = _menu(monkeypatch)

    # Act
    laci = S.laci_lainnya(item, "/guru/kelas", nama="Ani")

    # Assert
    assert 'href="/guru/kelas" aria-current="page"' in laci
    assert 'class="v2-lainnya-tombol aktif"' in laci


def test_butir_di_luar_bilah_diberi_penanda_kelas_untuk_css_hp(monkeypatch):
    # Arrange
    item = _menu(monkeypatch)

    # Act
    sidebar = S.samping("/guru", item, nama="Ani")

    # Assert
    assert 'href="/guru/kelas" class="v2-hp-lainnya"' in sidebar
    assert 'href="/guru/murid" class="v2-hp-lainnya"' not in sidebar


def test_sel_kalender_bulan_berupa_tautan_minggu_bukan_tombol():
    # Arrange
    data = _data_bulan()

    # Act
    html = v2._bulan(data)

    # Assert
    assert "<button" not in html
    assert 'href="/guru/jadwal-mengajar?tampil=minggu&amp;tgl=2026-12-10"' in html


def test_sel_tanggal_di_luar_bulan_juga_tautan():
    # Arrange
    jumlah_sel = len(list(calendar.Calendar(firstweekday=0).itermonthdates(2026, 12)))

    # Act
    html = v2._bulan(_data_bulan())

    # Assert
    assert html.count("<a ") == jumlah_sel


def _sel_untuk(html: str, tgl_iso: str) -> str:
    return next(potongan for potongan in html.split("<a ") if "tgl=%s" % tgl_iso in potongan)


def test_sel_libur_tetap_diberi_penanda_dengan_catatan_cek_ulang():
    # Arrange
    html = v2._bulan(_data_bulan())

    # Act
    sel_natal = _sel_untuk(html, "2026-12-25")
    sel_biasa = _sel_untuk(html, "2026-12-10")

    # Assert
    assert 'class="v2-libur"' in sel_natal
    assert 'title="Hari Natal · Libur nasional · cek ulang"' in sel_natal
    assert 'class="v2-libur"' not in sel_biasa


@pytest.mark.parametrize("teks", ["2026-02-30", "2026-12-7", "10-12-2026", "2026-12-10x", "1900-01-01", ""])
def test_tgl_tidak_sah_diabaikan(teks):
    # Arrange
    params = {"tgl": [teks]}

    # Act
    tgl = panel._tgl_pilihan(params)

    # Assert
    assert tgl is None


def test_tgl_sah_dipakai_tanpa_minggu():
    # Arrange
    params = {"tgl": ["2026-12-10"]}

    # Act
    tgl = panel._tgl_pilihan(params)

    # Assert
    assert tgl == date(2026, 12, 10)


def test_minggu_mengalahkan_tgl_saat_keduanya_ada():
    # Arrange
    params = {"minggu": ["2026-W49"], "tgl": ["2026-12-10"]}

    # Act
    tgl = panel._tgl_pilihan(params)

    # Assert
    assert tgl is None


def test_kartu_murid_baru_memberi_tahu_admin_bisa_melihat_pembukaan():
    # Arrange
    daftar = [{"id": 7, "nama": "Alya", "ringkasan": "Ringkasan serah terima", "dibaca": False, "token": "tok"}]

    # Act
    html = v2._murid_baru(daftar)

    # Assert
    assert "Admin bisa melihat kamu sudah membukanya." in html


def test_ketersediaan_memakai_subjudul_mockup(monkeypatch):
    # Arrange
    monkeypatch.setattr(guru_ketersediaan_v2, "kartu_tetap", lambda tampilan: "")
    monkeypatch.setattr(guru_notifikasi_dasar, "aktif", lambda: False)

    # Act
    html = v2.ketersediaan({}, {}, menu=[], nama_guru="Ani").decode("utf-8")

    # Assert
    assert ("Jadwal tetap ini disepakati bersama admin saat wawancara. "
            "Jam kosong otomatis ditawarkan ke orang tua.") in html


def test_laci_lainnya_memuat_keterangan_per_item_seperti_mockup(monkeypatch):
    # Arrange
    item = _menu(monkeypatch)

    # Act
    laci = S.laci_lainnya(item, "/guru", nama="Ani")

    # Assert: keterangan per item (keputusan Pemilik 7 Des 2026), tidak bocor ke sidebar layar lebar
    for href, ket in S.KETERANGAN_LACI.items():
        if 'href="%s"' % href in laci:
            assert '<small>%s</small>' % ket in laci, href
    assert "<small>Jam kosong untuk jadwal tetap dan pengganti</small>" in laci
    assert "<small>%s</small>" % S.SUB_AKUN_LACI in laci
