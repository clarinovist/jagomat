"""Halaman admin baca-saja `/admin/cek-topik` (topik Cek Kemampuan per kelas). Data sintetis."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_cek_topik_pages as ui  # noqa: E402
import admin_pages  # noqa: E402
import auth  # noqa: E402
import blueprint_versions  # noqa: E402
import cek_gratis_skor as skor  # noqa: E402
import question_context  # noqa: E402
import topics  # noqa: E402
import topik_awam  # noqa: E402
from test_admin_http_c import (  # noqa: E402
    SANDI_ADMIN, SANDI_ORANG_TUA, _login, _minta, server,  # noqa: F401
)
from http_test_kit import SANDI_MURID  # noqa: E402

RUTE = "/admin/cek-topik"


def _baris_tabel(isi: str):
    """Semua <tr> di badan tabel: satu baris per kelas, seperti mockup `L.topik`."""
    tbody = isi[isi.index("<tbody>"):isi.index("</tbody>")]
    return re.findall(r"<tr>.*?</tr>", tbody, re.S)


def _baris_kelas(isi: str, kelas: int) -> str:
    return next(b for b in _baris_tabel(isi) if '<td data-l="Kelas">Kelas %d' % kelas in b)


def _sel(baris: str, kolom: str) -> str:
    """Isi satu sel (`data-l` = kolom), termasuk rincian yang terlipat di dalamnya."""
    return re.search(r'<td data-l="%s"[^>]*>(.*?)</td>' % re.escape(kolom), baris, re.S).group(1)


def test_admin_melihat_topik_per_kelas_dengan_nama_ramah_dan_id_di_rincian(server):
    token = _login(server, "Admin-C", SANDI_ADMIN)
    kode, isi, header = _minta(server, RUTE, cookie=token)
    assert kode == 200 and "<script" not in isi
    assert header["Cache-Control"] == "no-store"
    assert "Topik per kelas" in isi                       # frasa kontrak postcheck produksi (label tabel)
    assert 'class="admin-tabel admin-tabel-kartu"' in isi
    for kelas in ui.KELAS_CEK:
        baris = _baris_kelas(isi, kelas)
        daftar = ui.topik_kelas(kelas)
        assert _sel(baris, "Topik") == " · ".join(topik_awam.nama(t) for t in daftar)
        for topik_id in daftar:
            assert "<code>%s</code>" % topik_id in isi            # id ada di rincian teknis (di bawah tabel)
            assert "<code>%s</code>" % topik_id not in _sel(baris, "Topik")
            assert topics.ambil(topik_id).nama in isi             # nama resmi tetap tersedia
        assert _sel(baris, "Soal") == str(skor.jumlah_soal_untuk_kelas(kelas))
    assert "Topik diubah lewat rilis; label yang dilihat orang tua bisa diubah di sini." in isi
    assert "Soal, jumlah soal, dan topik per kelas diubah lewat rilis." in isi
    # Tab kurikulum lama dipindah: halaman ini hanya menautkan ke Kurikulum di catatan.
    assert '<a class="admin-tautan admin-tautan-kecil" href="/admin/kurikulum">Buka Kurikulum</a>' in isi
    assert 'class="admin-tab-baris"' not in isi


def test_satu_tabel_satu_baris_per_kelas_dengan_label_dan_tanpa_kartu_ringkasan(server):
    token = _login(server, "Admin-C", SANDI_ADMIN)
    isi = _minta(server, RUTE, cookie=token)[1]
    assert len(_baris_tabel(isi)) == len(ui.KELAS_CEK)
    for kelas in ui.KELAS_CEK:
        assert _baris_kelas(isi, kelas).count('class="admin-topik-blok"') == len(ui.topik_kelas(kelas))
    assert '<li class="admin-topik-ringkas">' not in isi      # kartu ringkasan lama dibuang


def test_nama_topik_tidak_dikarang_dan_jatuh_ke_nama_resmi_lalu_id(monkeypatch):
    for kelas in ui.KELAS_CEK:
        for topik_id in ui.topik_kelas(kelas):
            assert ui.nama_ramah(topik_id) == topik_awam.NAMA_AWAM[topik_id]
    monkeypatch.delitem(topik_awam.NAMA_AWAM, "statistika")
    assert ui.nama_ramah("statistika") == topics.ambil("statistika").nama
    assert ui.nama_ramah("topik-tak-dikenal") == "topik-tak-dikenal"


def test_mengubah_konstanta_mengubah_halaman(server, monkeypatch):
    baru = dict(skor.TOPIK_PER_KELAS)
    baru[4] = ("statistika",)
    monkeypatch.setattr(skor, "TOPIK_PER_KELAS", baru)
    token = _login(server, "Admin-C", SANDI_ADMIN)
    isi = _minta(server, RUTE, cookie=token)[1]
    assert _sel(_baris_kelas(isi, 4), "Topik") == topik_awam.nama("statistika")
    assert topik_awam.nama("pengukuran") not in isi
    assert len(_baris_tabel(isi)) == len(ui.KELAS_CEK)


def test_contoh_jenis_soal_milik_topik_di_level_kelas():
    contoh = ui.contoh_template("pengukuran", 4)
    assert 0 < len(contoh) <= ui.MAKS_CONTOH_PER_TOPIK
    assert len(set(contoh)) == len(contoh)
    assert set(contoh) <= set(topics.ambil("pengukuran").templates)
    assert ui.contoh_template("pengukuran", 1) == ()


@pytest.mark.parametrize("aktif", [True, False])
def test_kelas_dasar_bertanda_belum_tersedia_hanya_saat_sakelar_mati(server, monkeypatch, aktif):
    monkeypatch.setattr(question_context, "materi_dasar_aktif", lambda: aktif)
    token = _login(server, "Admin-C", SANDI_ADMIN)
    isi = _minta(server, RUTE, cookie=token)[1]
    for kelas in (1, 2):
        assert (ui.LABEL_BELUM_TERSEDIA in _sel(_baris_kelas(isi, kelas), "Kelas")) is (not aktif)
    assert ui.LABEL_BELUM_TERSEDIA not in _baris_kelas(isi, 3)


@pytest.mark.parametrize("blueprint", [True, False])
def test_soal_per_kelas_mengikuti_sakelar_blueprint(server, monkeypatch, blueprint):
    monkeypatch.setattr(blueprint_versions, "blueprint_aktif", lambda: blueprint)
    token = _login(server, "Admin-C", SANDI_ADMIN)
    isi = _minta(server, RUTE, cookie=token)[1]
    tujuan = str(skor.JUMLAH_SOAL_BLUEPRINT if blueprint else skor.JUMLAH_SOAL)
    assert all(_sel(_baris_kelas(isi, k), "Soal") == tujuan for k in ui.KELAS_CEK)


def test_ubah_membuka_form_per_topik_hanya_di_baris_kelas_yang_dipilih(server):
    token = _login(server, "Admin-C", SANDI_ADMIN)
    isi = _minta(server, "%s?ubah=1" % RUTE, cookie=token)[1]
    assert _baris_kelas(isi, 1).count('action="/admin/kurikulum/label"') == len(ui.topik_kelas(1))
    assert 'action="/admin/kurikulum/label"' not in _baris_kelas(isi, 2)
    assert "Ubah label" not in _baris_kelas(isi, 1)  # tombol kelas disembunyikan saat baris terbuka


def test_404_identik_untuk_anonim_guru_dan_murid_tanpa_efek_samping(server):
    acuan = _minta(server, "/admin/tidak-ada")[:2]
    assert acuan[0] == 404
    anonim = _minta(server, RUTE)[:2]
    guru = _minta(server, RUTE, auth_basic=("Ortu-C", SANDI_ORANG_TUA))[:2]
    murid = _minta(server, RUTE, auth_basic=("feby", SANDI_MURID))[:2]
    assert anonim == guru == murid == acuan
    token = _login(server, "Admin-C", SANDI_ADMIN)
    with server.buka() as kon:
        sebelum = tuple(kon.iterdump())
    sandi = auth.BERKAS_SANDI.read_bytes()
    assert _minta(server, RUTE, cookie=token)[0] == 200
    with server.buka() as kon:
        assert tuple(kon.iterdump()) == sebelum
    assert auth.BERKAS_SANDI.read_bytes() == sandi


def test_query_asing_404(server):
    token = _login(server, "Admin-C", SANDI_ADMIN)
    assert _minta(server, RUTE + "?x=1", cookie=token)[0] == 404


def test_menu_memuat_entri_di_grup_konten(server):
    assert ("cek-topik", "Topik Cek Kemampuan", "/admin/cek-topik") in admin_pages.SECTION
    assert "cek-topik" in dict(admin_pages.GRUP_SECTION)["Konten"]
    token = _login(server, "Admin-C", SANDI_ADMIN)
    assert 'href="/admin/cek-topik"' in _minta(server, "/admin", cookie=token)[1]


def test_subjudul_topik_cek_kemampuan_menyebut_jumlah_soal():
    # Arrange
    kalimat_wajib = "Topik soal cek gratis per kelas (15–20 soal)."

    # Act
    kepala = ui.COPY_KEPALA

    # Assert
    assert kepala.startswith(kalimat_wajib)


def test_data_topik_tak_terbaca_menampilkan_kartu_galat_bukan_daftar_kosong(server, monkeypatch):
    import sqlite3
    import kurikulum_override

    def rusak():
        raise sqlite3.DatabaseError("basis data rusak")

    monkeypatch.setattr(kurikulum_override, "daftar_label", rusak)
    token = _login(server, "Admin-C", SANDI_ADMIN)
    kode, isi, _header = _minta(server, RUTE, cookie=token)
    assert kode == 200 and "Topik tidak bisa dimuat" in isi and 'role="alert"' in isi
    assert 'class="admin-tabel admin-tabel-kartu"' not in isi
