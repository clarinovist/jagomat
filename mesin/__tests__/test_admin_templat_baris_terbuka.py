"""Editor Templat pesan sebagai baris terbuka (colspan) di bawah momennya, bukan lipatan di sel Aksi.

Tanpa JavaScript: tautan Ubah membuka baris lewat :target, seperti tautan Ubah di Harga. Data sintetis.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import wa_antrean_admin_http as wa_http  # noqa: E402

TOKEN = {"csrf": "csrf-uji", "tinjauan": "tinjauan-uji"}
TEKS = "Halo {nama}, lihat {url} ya, pertemuan {ke}."


def _momen_pertama() -> str:
    return wa_http._urut_momen()[0]


def test_editor_templat_terbuka_sebagai_baris_colspan_di_bawah_momen():
    # Arrange
    momen = _momen_pertama()

    # Act
    isi = wa_http._baris_templat(momen, TEKS, TOKEN)

    # Assert
    assert '<tr id="ubah-templat-%s" class="admin-ubah-baris"><td colspan="4">' % momen in isi
    assert 'href="#ubah-templat-%s">Ubah</a>' % momen in isi
    assert "<details" not in isi and 'name="teks"' in isi and 'action="%s"' % wa_http.RUTE_TEMPLAT in isi


def test_baris_terbuka_templat_punya_tautan_tutup_ke_tabel():
    # Arrange
    momen = _momen_pertama()

    # Act
    isi = wa_http._baris_templat(momen, TEKS, TOKEN)

    # Assert
    assert 'href="#%s">Tutup</a>' % wa_http.ID_TABEL_TEMPLAT in isi


def test_sesi_baca_saja_hanya_pratinjau_tanpa_form_dan_label_lihat():
    # Arrange
    momen = _momen_pertama()

    # Act
    isi = wa_http._baris_templat(momen, TEKS, None)

    # Assert
    assert ">Lihat</a>" in isi and 'name="teks"' not in isi
    assert "Pratinjau" in isi and "Anak Contoh Satu" in isi


def test_bagian_templat_memberi_satu_baris_terbuka_unik_per_momen():
    # Arrange
    templat = {m: TEKS for m in wa_http._urut_momen()}
    token = {m: TOKEN for m in wa_http._urut_momen()}

    # Act
    isi = wa_http.bagian_templat(templat, token)

    # Assert
    assert 'id="%s"' % wa_http.ID_TABEL_TEMPLAT in isi
    for momen in wa_http._urut_momen():
        assert isi.count('id="ubah-templat-%s"' % momen) == 1
