"""Langkah 1-2 audit Panel Guru (1 Des 2026): Setelah sesi, Periksa tugas, Ketersediaan, dan daftar Murid memakai panel +
menu samping yang sama dengan beranda, dengan lencana hitungan. Sakelar mati = halaman lama tanpa pg-tata."""
from __future__ import annotations

import re

import pytest

import admin_store
import guru_panel_http
import guru_jadwal_tetap_dasar as tetap
import guru_pertemuan_dasar as dasar
import schema_jadwal
import schema_tagihan_catatan
from cek_http_kit import AKUN_A, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from kelas_http_kit import pasang_skema
from test_guru_jadwal_http import _isi_contoh


@pytest.fixture(autouse=True)
def berkas_catatan(tmp_path, monkeypatch):
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-pertemuan-uji.db"))
    monkeypatch.setenv(tetap.ENV_DB, str(tmp_path / "guru-jadwal-tetap-uji.db"))


@pytest.fixture()
def jadwal(server, jam):  # noqa: F811
    pasang_skema(admin_store.BAWAAN)
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    schema_tagihan_catatan.migrasikan(admin_store.BAWAAN)
    return _isi_contoh(server)


@pytest.fixture()
def hidup(monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    import guru_murid_http
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: True)


def _aktif(isi: str) -> str:
    cocok = re.search(r'<a href="([^"]+)" aria-current="page">', isi)
    return cocok.group(1) if cocok else ""


HALAMAN = (("/guru/periksa", "/guru/periksa"), ("/guru/jadwal-tetap", "/guru/jadwal-tetap"),
           ("/guru/murid", "/guru/murid"))


@pytest.mark.parametrize("jalur,menu_aktif", HALAMAN)
def test_sakelar_mati_halaman_lama_tanpa_panel(server, jadwal, jalur, menu_aktif):
    kode, isi, _ = server.minta(jalur, auth=AKUN_A)
    assert kode in (200, 404) and "pg-tata" not in isi and "Menu Panel Guru" not in isi


@pytest.mark.parametrize("jalur,menu_aktif", HALAMAN)
def test_sakelar_hidup_halaman_memakai_panel_dan_menu(server, jadwal, hidup, jalur, menu_aktif):
    kode, isi, _ = server.minta(jalur, auth=AKUN_A)
    assert kode == 200 and 'class="pg-tata"' in isi and "Menu Panel Guru" in isi
    assert _aktif(isi) == menu_aktif


def test_setelah_sesi_memakai_panel_dan_lencana_catatan(server, jadwal, jam, hidup):
    jam.nilai = "2026-11-24T01:55:00"  # pertemuan 21 Nov sudah lewat dan belum dicatat
    _, beranda, _ = server.minta("/guru", auth=AKUN_A)
    pid = re.findall(r"/guru/pertemuan/(\d+)", beranda)[0]
    kode, isi, _ = server.minta("/guru/pertemuan/" + pid, auth=AKUN_A)
    assert kode == 200 and 'class="pg-tata"' in isi and _aktif(isi) == "/guru/jadwal"
    assert 'class="pg-lencana">1<' in isi
    assert 'name="token"' in isi and 'name="aksi" value="kirim"' in isi  # form tetap utuh


def test_lencana_tak_muncul_bila_tidak_ada_antrean(server, jadwal, jam, hidup):
    jam.nilai = "2026-11-20T01:55:00"  # sebelum pertemuan pertama: belum ada catatan yang tertunggak
    _, isi, _ = server.minta("/guru/periksa", auth=AKUN_A)
    assert 'class="pg-lencana"' not in isi


def _halaman_pertemuan(server, jam, jadwal, auth=AKUN_A) -> str:
    jam.nilai = "2026-11-24T01:55:00"
    _, kelas, _ = server.minta("/guru/kelas/" + jadwal["kid_a"], auth=auth)
    pid = re.findall(r"/guru/pertemuan/(\d+)", kelas)[0]
    return server.minta("/guru/pertemuan/" + pid, auth=auth)[1]


def test_setelah_sesi_dua_kolom_pratinjau_terbuka_di_samping(server, jadwal, jam, hidup):
    isi = _halaman_pertemuan(server, jam, jadwal)
    form, samping = isi.split('<aside class="pertemuan-samping-st"', 1)
    assert 'class="pertemuan-dua-st"' in form and 'name="aksi" value="draf"' in form
    assert '<details class="pertemuan-pratinjau-st" open>' in samping and "Yang dilihat orang tua" in samping
    assert "pertemuan-pratinjau-st" not in form.split('<div class="pertemuan-dua-st">', 1)[1]  # tidak ganda di kartu form


def test_setelah_sesi_sakelar_mati_tanpa_dua_kolom(server, jadwal, jam):
    isi = _halaman_pertemuan(server, jam, jadwal)
    assert 'class="pertemuan-dua-st"' not in isi and "pertemuan-samping-st\"" not in isi.split("</style>", 1)[-1]
    assert '<details class="pertemuan-pratinjau-st"><summary>' in isi


def test_mini_class_tabel_titik_chip_meter_dan_tanpa_data_lain(server, jadwal, jam, hidup):
    jam.nilai = "2026-11-24T01:55:00"
    kode, isi, _ = server.minta("/guru/kelas/" + jadwal["kid_a"], auth=AKUN_A)
    tabel = isi.split('aria-label="Anak di kelompok ini"', 1)[1].split("</table>", 1)[0]
    assert kode == 200 and 'class="jadwal-titik-baris-st"' in tabel and 'class="jadwal-sr-st">0 dari 1<' in tabel
    assert 'class="jadwal-chip-st' in tabel and 'class="jadwal-avatar-st"' in tabel
    assert 'jadwal-titik-belum-st' in tabel  # sesi 21 Nov sudah mulai tetapi belum dicatat
    assert tabel.count('class="jadwal-titik-st jadwal-titik-depan-st"') == 7  # 8 pertemuan, 1 sudah berlangsung
    assert "kor_" not in isi and "Anak Sintetis Gamma" not in isi
    assert "jadwal-tombol-amber-st" in isi and "Masuk kelas" in isi


def test_profil_murid_dua_kolom_hanya_saat_panel_hidup(server, jadwal, hidup, monkeypatch):
    jalur = "/guru/murid/" + jadwal["ord_beta"]
    _, isi, _ = server.minta(jalur, auth=AKUN_A)
    assert 'class="mg-dua mg-dua-kolom"' in isi and isi.count('class="mg-kolom"') == 2
    kiri, kanan = isi.split('class="mg-kolom"')[1:3]
    assert "Peta Kemampuan" in kiri and "Tugas" in kiri and "Kehadiran" in kanan and "Latihan Harian" in kanan
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: False)
    _, mati, _ = server.minta(jalur, auth=AKUN_A)
    assert "mg-dua-kolom" not in mati and "pg-tata" not in mati


def test_daftar_murid_panel_berupa_kartu_dengan_tautan_profil(server, jadwal, hidup):
    _, isi, _ = server.minta("/guru/murid", auth=AKUN_A)
    bagian = isi.split('<main class="mg-st">', 1)[1].split("</main>", 1)[0]
    assert 'class="mg-daftar-kartu"' in bagian and "2 murid aktif" in bagian
    assert bagian.count('class="mg-murid-st"') == 2 and 'href="/guru/murid/%s"' % jadwal["ord_beta"] in bagian
    assert "Anak Sintetis Beta" in bagian and "tanpa kode" in bagian and "Private" in bagian
    assert "kor_" not in bagian.replace(jadwal["ord_beta"], "").replace(jadwal["ord_alfa"], "")
