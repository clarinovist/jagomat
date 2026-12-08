"""Pratinjau 3 soal di form cetakan baru (`POST /admin/kurikulum/cetakan/baru/pratinjau`, KP-39).

Data SINTETIS. DB cetakan diarahkan ke tmp_path. Pratinjau wajib nol tulis: baris dan audit cetakan, serta
keberadaan berkas DB, tidak boleh berubah; `store.buat_draf` dijadikan jebakan untuk membuktikannya.
"""
from __future__ import annotations

from pathlib import Path
import re
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_kurikulum_cetakan_form as form  # noqa: E402
import admin_kurikulum_cetakan_pages as ui  # noqa: E402
import cetakan_store as store  # noqa: E402
from admin_transfer_kit import login_admin, minta_admin  # noqa: E402
from cetakan_admin_kit import (  # noqa: E402
    BAB_ADA, BAB_BELUM, TAK_ADA, buat_langsung, isi_sah, kirim, stempel,
)
from pesanan_transfer_http_kit import jam, keluarga, minta_mentah, server, tertutup  # noqa: E402,F401

BAB_SASARAN = "%d/%d" % BAB_BELUM
POLA_SOAL = re.compile(r'<div class="kur-soal"><p>')
TOMBOL_PRATINJAU = ('<button class="admin-tombol admin-tombol-sekunder" type="submit" '
                    'formaction="/admin/kurikulum/cetakan/baru/pratinjau">Pratinjau 3 soal</button>')


@pytest.fixture(autouse=True)
def _db_cetakan_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv(store.ENV_BERKAS_DB, str(tmp_path / "cetakan.db"))
    store.bersihkan_cache()
    yield
    store.bersihkan_cache()


@pytest.fixture()
def admin(tertutup):
    return login_admin(tertutup)


def _db() -> Path:
    return store._path_db(None)


def _pratinjau(server, cookie, isi=None, **kw):
    return kirim(server, cookie, ui.AKSI_BUAT, BAB_SASARAN, 0, isi_sah() if isi is None else isi,
                 jalur=ui.RUTE_PRATINJAU, **kw)


def _form_baru(server, cookie):
    return minta_admin(server, "%s?kelas=%d&bab=%d" % (ui.RUTE_BARU, *BAB_BELUM), cookie)


def test_pratinjau_isi_sah_menampilkan_tiga_contoh_dari_isian_tanpa_menyimpan(tertutup, admin):
    # Arrange
    buat_langsung(bab=BAB_ADA)
    sebelum = stempel(_db())

    # Act
    kode, isi, _ = _pratinjau(tertutup, admin)

    # Assert
    assert kode == 200
    assert "Pratinjau 3 soal dari cetakan ini" in isi and "belum disimpan" in isi
    assert len(POLA_SOAL.findall(isi)) == 3
    assert "<strong>Kunci</strong>" in isi
    assert stempel(_db()) == sebelum


def test_pratinjau_tanpa_berkas_db_tidak_membuat_berkas(tertutup, admin):
    # Arrange
    assert not _db().exists()

    # Act
    kode, _, _ = _pratinjau(tertutup, admin)

    # Assert
    assert kode == 200
    assert not _db().exists()


def test_pratinjau_tidak_memanggil_penulisan_store(tertutup, admin, monkeypatch):
    # Arrange: jebakan; pratinjau yang menulis akan gagal di sini
    def _jebakan(*_args, **_kwargs):
        raise AssertionError("pratinjau tidak boleh menulis cetakan")

    monkeypatch.setattr(store, "buat_draf", _jebakan)
    monkeypatch.setattr(store, "ubah_draf", _jebakan)

    # Act
    kode, isi, _ = _pratinjau(tertutup, admin)

    # Assert
    assert kode == 200 and len(POLA_SOAL.findall(isi)) == 3


def test_pratinjau_isian_tak_lengkap_400_dan_tetap_tanpa_tulis(tertutup, admin):
    # Arrange
    buat_langsung(bab=BAB_ADA)
    sebelum = stempel(_db())

    # Act: baris variabel setengah terisi = galat bentuk form, sama seperti simpan
    kode, isi, _ = _pratinjau(tertutup, admin, isi_sah(var_1_max=""))

    # Assert
    assert kode == 400
    assert "Variabel baris 1 belum lengkap" in isi
    assert POLA_SOAL.search(isi) is None
    assert stempel(_db()) == sebelum


def test_pratinjau_token_salah_ditolak_tanpa_tulis(tertutup, admin):
    # Arrange
    buat_langsung(bab=BAB_ADA)
    sebelum = stempel(_db())

    # Act: tinjauan milik aksi lain, lalu tinjauan rusak
    kode_aksi, _, _ = _pratinjau(tertutup, admin, token_aksi="ubah_cetakan_soal")
    kode_rusak, _, _ = _pratinjau(tertutup, admin, ganti={"tinjauan": "bukan-tinjauan"})

    # Assert
    assert kode_aksi == 403 and kode_rusak == 403
    assert stempel(_db()) == sebelum


def test_pratinjau_anonim_404_identik_rute_tak_dikenal(tertutup):
    # Arrange and Act
    tak_dikenal = minta_mentah(tertutup, TAK_ADA, None, {})[0:2]
    anonim = minta_mentah(tertutup, ui.RUTE_PRATINJAU, None, {})[0:2]

    # Assert
    assert anonim == tak_dikenal and anonim[0] == 404


def test_form_baru_menampilkan_pratinjau_sebagai_tombol_sekunder_setelah_simpan(tertutup, admin):
    # Arrange and Act
    kode, isi, _ = _form_baru(tertutup, admin)

    # Assert
    assert kode == 200
    assert isi.count(TOMBOL_PRATINJAU) == 1
    assert isi.index("Simpan sebagai draf") < isi.index("Pratinjau 3 soal")


def test_form_ubah_tidak_memakai_rute_pratinjau():
    # Arrange and Act
    isi = ui._form_isi(ui.RUTE_UBAH, ("csrf-uji", "tinjauan-uji"), form.kosong(), "Simpan perubahan")

    # Assert
    assert ui.RUTE_PRATINJAU not in isi and "formaction" not in isi


def test_pratinjau_escape_teks_isian(tertutup, admin):
    # Arrange: validasi cetakan menolak < dan >, jadi kutip dan ampersand yang diuji
    kutipan = isi_sah(judul='Judul & "kutip"',
                      teks='Teks & "kutip" {nama} punya {a} dan {b} kelereng. Berapa kelereng {nama}?')

    # Act
    kode, isi, _ = _pratinjau(tertutup, admin, kutipan)

    # Assert
    assert kode == 200 and len(POLA_SOAL.findall(isi)) == 3
    assert '"kutip"' not in isi and "&quot;kutip&quot;" in isi
