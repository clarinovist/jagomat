"""Halaman admin baca-saja `/admin/cek-topik` (isi cek kemampuan per kelas). Data sintetis."""
from __future__ import annotations

import html
import re
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_cek_topik_pages as ui  # noqa: E402
import admin_pages  # noqa: E402
import auth  # noqa: E402
import cek_gratis_skor as skor  # noqa: E402
import cek_materi  # noqa: E402
import kurikulum_override  # noqa: E402
import template_labels  # noqa: E402
from test_admin_http_c import (  # noqa: E402
    SANDI_ADMIN, SANDI_ORANG_TUA, _login, _minta, server,  # noqa: F401
)
from http_test_kit import SANDI_MURID  # noqa: E402

RUTE = "/admin/cek-topik"
KELAS = cek_materi.kelas_blueprint()


def _tabel(isi: str, label: str) -> str:
    return isi.split('aria-label="%s"' % label, 1)[1].split("</table>", 1)[0]


def _baris(tabel: str):
    """Semua <tr> di badan tabel."""
    return re.findall(r"<tr>.*?</tr>", tabel.split("<tbody>", 1)[1], re.S)


def _sel(baris: str):
    """Isi tiap sel satu baris, urut kolom."""
    return [html.unescape(re.sub(r"<[^>]+>", "", s)) for s in re.findall(r"<td[^>]*>(.*?)</td>", baris, re.S)]


@pytest.fixture()
def halaman(server):
    """(kode, isi, header) halaman Topik Cek untuk admin."""
    return _minta(server, RUTE, cookie=_login(server, "Admin-C", SANDI_ADMIN))


def test_admin_melihat_satu_baris_per_kelas_dengan_materi_cek_yang_dipakai(halaman):
    kode, isi, header = halaman
    assert kode == 200 and "<script" not in isi and header["Cache-Control"] == "no-store"
    assert "Topik per kelas" in isi and 'class="admin-tabel admin-tabel-kartu"' in isi  # frasa postcheck produksi
    baris = _baris(_tabel(isi, "Topik per kelas"))
    assert [_sel(b) for b in baris] == [
        ["Kelas %d" % k, " · ".join(cek_materi.NAMA_MATERI[m] for m in cek_materi.urutan_materi(k)),
         str(skor.jumlah_soal_untuk_kelas(k))] for k in KELAS]
    # Tab kurikulum lama dipindah: halaman ini hanya menautkan ke Kurikulum di catatan.
    assert '<a class="admin-tautan admin-tautan-kecil" href="/admin/kurikulum">Buka Kurikulum</a>' in isi
    assert 'class="admin-tab-baris"' not in isi


def test_isi_cek_tiap_kelas_terlihat_menurut_materi_dan_tingkat_tanpa_id_kode(halaman):
    isi = halaman[1]
    for kelas in KELAS:
        tampil = [_sel(b) for b in _baris(_tabel(isi, "Jenis soal kelas %d" % kelas))]
        assert tampil == [
            [cek_materi.NAMA_MATERI[m]] + [
                template_labels.nama_tipe_soal(t) for tingkat in ui.TINGKAT
                for tk, materi, t in cek_materi.BLUEPRINT[kelas] if (tk, materi) == (tingkat, m)]
            for m in cek_materi.urutan_materi(kelas)]
        assert sum(len(b) - 1 for b in tampil) == skor.jumlah_soal_untuk_kelas(kelas)
        for _tingkat, _materi, template in cek_materi.BLUEPRINT[kelas]:
            assert ">%s<" % template not in isi


def test_setiap_jenis_soal_cek_punya_nama_tertulis_dan_tidak_kembar_per_kelas():
    """Tanpa nama tertulis, guru dan admin melihat nama turunan kode seperti "Data jumlah selisih p3"."""
    for kelas in KELAS:
        jenis = [t for _tingkat, _materi, t in cek_materi.BLUEPRINT[kelas]]
        assert [t for t in jenis if t not in template_labels.NAMA_TIPE_SOAL] == []
        nama = [template_labels.nama_tipe_soal(t) for t in jenis]
        assert len(set(nama)) == len(nama), kelas


def test_mengubah_susunan_cek_mengubah_halaman(monkeypatch):
    susunan = tuple((tk, m, "rata_rata" if (tk, m) == (1, "bilangan") else t)
                    for tk, m, t in cek_materi.BLUEPRINT[3])
    monkeypatch.setitem(cek_materi.BLUEPRINT, 3, susunan)
    tampil = [_sel(b) for b in _baris(_tabel(ui.halaman(), "Jenis soal kelas 3"))]
    assert tampil[0][1] == "Rata-rata"


def test_halaman_baca_saja_dan_tidak_bergantung_pada_label_topik_lama(server, monkeypatch):
    def rusak():
        raise sqlite3.DatabaseError("basis data rusak")

    monkeypatch.setattr(kurikulum_override, "daftar_label", rusak)
    kode, isi, _header = _minta(server, RUTE, cookie=_login(server, "Admin-C", SANDI_ADMIN))
    utama = isi.split('id="judul-admin"', 1)[1]
    assert kode == 200 and "Topik per kelas" in utama
    assert "<form" not in utama and "Ubah label" not in utama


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


@pytest.mark.parametrize("query", ["?x=1", "?ubah=1", "?x=1&x=2"])
def test_query_apa_pun_404(server, query):
    token = _login(server, "Admin-C", SANDI_ADMIN)
    acuan = _minta(server, "/admin/tidak-ada", cookie=token)[:2]
    assert _minta(server, RUTE + query, cookie=token)[:2] == acuan and acuan[0] == 404


def test_menu_memuat_entri_di_grup_konten(server):
    assert ("cek-topik", "Topik Cek Kemampuan", "/admin/cek-topik") in admin_pages.SECTION
    assert "cek-topik" in dict(admin_pages.GRUP_SECTION)["Konten"]
    token = _login(server, "Admin-C", SANDI_ADMIN)
    assert 'href="/admin/cek-topik"' in _minta(server, "/admin", cookie=token)[1]


def test_subjudul_menyebut_jumlah_soal_yang_sama_dengan_tabel():
    assert ui.COPY_KEPALA.startswith("Topik soal cek gratis per kelas (20 soal).")
    assert {skor.jumlah_soal_untuk_kelas(k) for k in KELAS} == {20}
