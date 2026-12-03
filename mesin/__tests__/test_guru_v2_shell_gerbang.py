"""Panel Guru v2, perbaikan T0: lonceng sesuai sakelar, avatar HP menuju Akun, dan copy tanpa tautan mati.

Hanya render dan konfigurasi; data sintetis, tanpa DB. Gerbang profil murid diuji lewat HTTP di
test_guru_anak_v2.py dan test_guru_akun_v2.py.
"""
from __future__ import annotations

import logging
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import assistant_browser  # noqa: E402
import guru_notifikasi_dasar  # noqa: E402
import guru_v2_shell as S  # noqa: E402
import guru_v2_style as G  # noqa: E402
import policy_pages  # noqa: E402
import share_links  # noqa: E402

LONCENG = 'href="/guru/notifikasi"'
TEKS_TANPA_BATAS = "Tidak ada hak penggunaan data tanpa batas."


def _meledak():
    raise OSError("berkas notifikasi tidak terbaca")


def _halaman_uji() -> bytes:
    return S.halaman("/guru", [], "<p>isi</p>", judul="Uji", nama="Ani")


def test_bilah_atas_tanpa_sakelar_notifikasi_tidak_merender_lonceng():
    # Arrange
    belum_notif = 3

    # Act
    html = S.bilah_atas("Ani", belum_notif)

    # Assert
    assert LONCENG not in html
    assert 'aria-label="Notifikasi"' not in html
    assert 'class="%slonceng"' % S.P not in html


def test_bilah_atas_dengan_sakelar_hidup_merender_lonceng_dan_lencana():
    html = S.bilah_atas("Ani", 3, notif_aktif=True)

    assert LONCENG in html
    assert '<span class="%sbadge">3</span>' % S.P in html


def test_halaman_sakelar_notifikasi_mati_tanpa_lonceng(monkeypatch):
    monkeypatch.setattr(guru_notifikasi_dasar, "aktif", lambda: False)

    assert LONCENG.encode("utf-8") not in _halaman_uji()


def test_halaman_sakelar_notifikasi_hidup_merender_lonceng(monkeypatch):
    monkeypatch.setattr(guru_notifikasi_dasar, "aktif", lambda: True)

    assert LONCENG.encode("utf-8") in _halaman_uji()


def test_halaman_galat_sakelar_notifikasi_aman_tanpa_lonceng_dan_dicatat(monkeypatch, caplog):
    monkeypatch.setattr(guru_notifikasi_dasar, "aktif", _meledak)

    with caplog.at_level(logging.WARNING):
        html = _halaman_uji()

    assert LONCENG.encode("utf-8") not in html
    assert any("lonceng" in rekaman.getMessage() for rekaman in caplog.records)


def test_bilah_hp_avatar_menuju_halaman_akun():
    html = S.bilah_hp("Ani <Uji>")

    assert '<a class="%sav" href="/akun" aria-label="Akun Ani &lt;Uji&gt;">A</a>' % S.P in html
    assert '<span class="%sav"' % S.P not in html


def test_css_hp_avatar_bilah_punya_target_sentuh_44px():
    blok_hp = G.GAYA.split("@container app (max-width: 44rem)", 1)[1]
    aturan = re.search(r"\.v2-bilah-hp \.v2-av \{([^}]*)\}", blok_hp)

    assert aturan, "aturan avatar bilah HP wajib ada di blok @container HP"
    assert "min-width: 44px" in aturan.group(1)
    assert "min-height: 44px" in aturan.group(1)


def test_skrip_bagikan_menyebut_masa_berlaku_sesuai_tautan():
    skrip = assistant_browser.SKRIP_BAGIKAN

    assert skrip.count("berlaku %s" % share_links.LABEL_MASA_BERLAKU) == 2
    assert "7 hari" not in skrip


def test_bidang_persetujuan_tanpa_tautan_atau_teks_pendamping():
    teks = policy_pages.bidang(revisi=0, operasi="uji")

    assert "/pendamping" not in teks
    assert "Izin penyedia AI" not in teks
    assert TEKS_TANPA_BATAS in teks
