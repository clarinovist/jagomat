"""Fase 1 Panel Guru v2: sakelar panel_guru_v2_aktif, menu v2, 5 angka ringkas, dan /guru/cari (HTML + JSON + K11 CSP)."""
from __future__ import annotations

import json
import pytest

import admin_store
import guru_cari
import guru_murid_baca
import guru_panel_http
import guru_panel_v2_browser as browser_v2
import guru_pertemuan_dasar as dasar
import kode_murid
import schema_jadwal
import schema_tagihan_catatan
from cek_http_kit import AKUN_A, AKUN_B, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from kelas_http_kit import pasang_skema
from test_guru_jadwal_http import _isi_contoh


@pytest.fixture(autouse=True)
def berkas_catatan(tmp_path, monkeypatch):
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-pertemuan-uji.db"))


@pytest.fixture()
def jadwal(server, jam):  # noqa: F811
    pasang_skema(admin_store.BAWAAN)
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    schema_tagihan_catatan.migrasikan(admin_store.BAWAAN)
    return _isi_contoh(server)


@pytest.fixture()
def v1_hidup(monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)


@pytest.fixture()
def v2_hidup(monkeypatch, v1_hidup):
    import guru_murid_http
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: True)


def test_sakelar_mati_cari_404_identik(server, jadwal, v1_hidup, monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: False)
    acuan = server.minta("/guru/tidak-ada", auth=AKUN_A)
    cari = server.minta("/guru/cari?q=Alfa", auth=AKUN_A)
    assert cari[:2] == acuan[:2]

def test_v2_hidup_menu_beranda_lima_angka_dan_csp_cari(server, jadwal, jam, v2_hidup):
    jam.nilai = "2026-11-24T01:55:00"
    kode, isi, hdr = server.minta("/guru", auth=AKUN_A)
    assert kode == 200
    for label in ("Jadwal Mengajar", ">Murid<", "Mini Class", "Tugas &amp; Penilaian", "Ketersediaan"):
        assert label in isi, label
    for angka in ("kelas hari ini", "murid aktif", "kelas pengganti", "tugas perlu diperiksa", "sesi selesai bulan ini"):
        assert angka in isi, angka
    assert "data-cari-murid-v2" in isi
    csp = hdr.get("Content-Security-Policy", "")
    assert browser_v2.HASH_CARI_MURID in csp
    assert "connect-src 'self'" in csp


def test_cari_murid_nama_dan_kode_tanpa_bocor_guru_lain(server, jadwal, jam, v2_hidup):
    jam.nilai = "2026-11-24T01:55:00"
    with server.buka() as kon:
        sid_beta = kon.execute("SELECT id FROM siswa WHERE nama='Anak Sintetis Beta'").fetchone()[0]
        kode_beta = kode_murid.pastikan(kon, sid_beta, "2026-11-24T01:55:00")
        kon.commit()

    k1, h1, _ = server.minta("/guru/cari?q=Beta", auth=AKUN_A)
    assert k1 == 200 and "Anak Sintetis Beta" in h1 and kode_beta in h1
    assert "Anak Sintetis Gamma" not in h1

    k2, j2, _ = server.minta("/guru/cari?format=json&q=" + kode_beta, auth=AKUN_A)
    assert k2 == 200
    data = json.loads(j2)
    assert len(data["hasil"]) == 1 and data["hasil"][0]["nama"] == "Anak Sintetis Beta"

    # Murid guru B tidak pernah muncul di guru A; respons identik dengan tidak ada
    _, j_lain, _ = server.minta("/guru/cari?format=json&q=Gamma", auth=AKUN_A)
    _, j_nihil, _ = server.minta("/guru/cari?format=json&q=TidakAdaSamaSekali", auth=AKUN_A)
    assert json.loads(j_lain) == json.loads(j_nihil) == {"hasil": []}

    _, h_lain, _ = server.minta("/guru/cari?q=Gamma", auth=AKUN_A)
    _, h_nihil, _ = server.minta("/guru/cari?q=TidakAdaSamaSekali", auth=AKUN_A)
    assert "Anak Sintetis Gamma" not in h_lain and "Tidak ada murid yang cocok." in h_lain
    assert "Tidak ada murid yang cocok." in h_nihil


def test_mutation_guard_cari_tanpa_filter_guru(server, jadwal, jam, v2_hidup, monkeypatch):
    """Mutation test: jika filter guru di pembaca cari dimatikan, murid guru B bocor ke guru A."""
    jam.nilai = "2026-11-24T01:55:00"
    _, j_awal, _ = server.minta("/guru/cari?format=json&q=Gamma", auth=AKUN_A)
    assert json.loads(j_awal)["hasil"] == []

    asli = guru_murid_baca.murid_saya

    def bocor(kon_jadwal, guru_id, kini):
        return asli(kon_jadwal, guru_id, kini) + asli(kon_jadwal, AKUN_B[0] if False else _guru_b_id(), kini)

    def _guru_b_id():
        import auth
        return auth.cari_akun(AKUN_B[0])["id_akun"]

    monkeypatch.setattr(guru_cari.murid_baca, "murid_saya", bocor)
    _, j_mutan, _ = server.minta("/guru/cari?format=json&q=Gamma", auth=AKUN_A)
    assert len(json.loads(j_mutan)["hasil"]) >= 1


def test_v2_punya_tombol_keluar_di_sidebar_dan_laci_hp(server, jadwal, jam, v2_hidup):
    """Bingkai v2 tidak merender topbar lama, jadi pintu keluar harus ada di sidebar (desktop) dan laci Lainnya (HP)."""
    jam.nilai = "2026-11-24T01:55:00"
    for rute in ("/guru", "/guru/murid", "/guru/jadwal-mengajar"):
        kode, isi, _ = server.minta(rute, auth=AKUN_A)
        assert kode == 200
        laci = isi[isi.index('class="v2-lainnya-isi"'):isi.index("</details>")]
        sidebar_sisa = isi[isi.index("</details>"):isi.index("</nav>")]
        assert 'method="post" action="/keluar"' in laci, rute
        assert 'method="post" action="/keluar"' in sidebar_sisa, rute


def test_ikon_perlu_dikerjakan_pakai_ubin_berwarna(server, jadwal, jam, v2_hidup):
    jam.nilai = "2026-11-24T01:55:00"
    _, isi, _ = server.minta("/guru", auth=AKUN_A)
    assert '<span class="v2-ik-ubin v2-ik-koral">' in isi
    assert 'class="v2-t v2-ik-' not in isi


def test_profil_murid_v2_meta_tanpa_entitas_ganda_dan_kartu_berjarak(server, jadwal, jam, v2_hidup):
    import re
    jam.nilai = "2026-11-24T01:55:00"
    _, daftar, _ = server.minta("/guru/murid", auth=AKUN_A)
    profil = re.search(r'href="(/guru/murid/kor_[0-9a-f]+)"', daftar).group(1)
    _, ringkas, _ = server.minta(profil, auth=AKUN_A)
    assert "&amp;middot;" not in ringkas  # titik tengah tidak di-escape dua kali
    assert "<li>Belum ada data</li>" not in ringkas  # pesan kosong Urutan belajar bukan butir ol bernomor
    for rute in (profil + "?tab=diagnosis", "/guru/anak/1"):
        kode, isi, _ = server.minta(rute, auth=AKUN_A)
        assert kode == 200
        assert '<div class="v2-grid2"><div class="v2-kolom">' in isi, rute


def test_ringkas_murid_aktif_merinci_private_dan_mini_dari_angka_yang_sama():
    """Mockup: "20 murid aktif (9 private, 11 Mini Class)"; rincian selalu menjumlah ke total, kosong tanpa rincian."""
    import guru_v2_pages
    baris = {"kelas_hari_ini": 0, "murid_private": 9, "murid_mini": 11, "kelas_pengganti": 0,
             "perlu_periksa": 0, "sesi_selesai_bulan": 0}
    html_ringkas = guru_v2_pages._ringkas(baris)
    assert "<b>20</b><span>murid aktif (9 private, 11 Mini Class)</span>" in html_ringkas
    kosong = guru_v2_pages._ringkas({**baris, "murid_private": 0, "murid_mini": 0})
    assert "<b>0</b><span>murid aktif</span>" in kosong
