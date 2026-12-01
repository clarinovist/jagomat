"""Fase 3 Panel Guru v2: tabel Murid Private (K3, K7, K11 CSP, filter, paginasi) & profil 5 tab (K10, mutation)."""
from __future__ import annotations

import pytest

import admin_store
import auth
import guru_catatan_dasar as cat_dasar
import guru_murid_baca
import guru_murid_http
import guru_panel_http
import guru_panel_v2_browser as browser_v2
import guru_pertemuan_dasar as dasar
import jadwal_private_dasar as dsr
import kode_murid
import schema_jadwal
import schema_tagihan_catatan
from cek_http_kit import AKUN_A, AKUN_B, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from kelas_http_kit import pasang_skema
from test_guru_jadwal_http import _isi_contoh


@pytest.fixture(autouse=True)
def berkas_ekstra(tmp_path, monkeypatch):
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-pertemuan-uji.db"))
    monkeypatch.setenv(cat_dasar.ENV_DB, str(tmp_path / "guru-catatan-uji.db"))
    monkeypatch.setenv(dsr.ENV_DB_PRIVATE if hasattr(dsr, "ENV_DB_PRIVATE") else dsr.ENV_BERKAS_DB,
                       str(tmp_path / "jadwal-private-uji.db"))


@pytest.fixture()
def jadwal(server, jam):  # noqa: F811
    pasang_skema(admin_store.BAWAAN)
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    schema_tagihan_catatan.migrasikan(admin_store.BAWAAN)
    return _isi_contoh(server)


@pytest.fixture()
def v1_murid_hidup(monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: True)


@pytest.fixture()
def v2_murid_hidup(monkeypatch, v1_murid_hidup):
    monkeypatch.setattr(guru_panel_http, "v2_aktif", lambda: True)


def test_sakelar_v2_mati_murid_identik_v1(server, jadwal, v1_murid_hidup):
    k, isi, _ = server.minta("/guru/murid", auth=AKUN_A)
    assert k == 200 and "data-tabel-murid-v2" not in isi and "Murid saya" in isi
    k2, isi2, _ = server.minta("/guru/murid/" + jadwal["ord_beta"], auth=AKUN_A)
    assert k2 == 200 and "?tab=ringkasan" not in isi2


def test_tabel_murid_v2_kolom_k3_k7_dan_csp_tanpa_connect(server, jadwal, jam, v2_murid_hidup):
    jam.nilai = "2026-11-24T01:55:00"
    with server.buka() as kon:
        sid = kon.execute("SELECT id FROM siswa WHERE nama='Anak Sintetis Beta'").fetchone()[0]
        kode = kode_murid.pastikan(kon, sid, "2026-11-24T01:55:00")
        kon.commit()

    k, isi, hdr = server.minta("/guru/murid", auth=AKUN_A)
    assert k == 200
    assert "data-tabel-murid-v2" in isi and kode in isi and "Anak Sintetis Beta" in isi
    assert "Belum ada data" in isi
    assert "Anak Sintetis Gamma" not in isi
    # K3: sekolah/kurikulum/tanggal lahir/bahasa tidak tampil
    for terlarang in ("Kurikulum", "Sekolah", "Tanggal lahir", "Bahasa pengantar"):
        assert terlarang not in isi
    csp = hdr.get("Content-Security-Policy", "")
    assert browser_v2.HASH_FILTER_MURID in csp
    assert "connect-src" not in csp


def test_profil_lima_tab_k10_dan_404_guru_lain(server, jadwal, jam, v2_murid_hidup):
    jam.nilai = "2026-11-24T01:55:00"
    ord_beta = jadwal["ord_beta"]
    for tab, harap in (
        ("ringkasan", "Penguasaan per topik"),
        ("profil", "Riwayat program"),
        ("hadir", "Guru pelaksana"),
        ("riwayat", "Riwayat belajar"),
        ("tugas", "Belum ada tugas dari Anda."),
    ):
        k, isi, _ = server.minta("/guru/murid/%s?tab=%s" % (ord_beta, tab), auth=AKUN_A)
        assert k == 200 and harap in isi, tab
        assert "mengubah urutannya" not in isi
        assert "628" not in isi  # tanpa kontak

    acuan = server.minta("/guru/tidak-ada", auth=AKUN_B)
    for tab in ("ringkasan", "profil", "hadir", "riwayat", "tugas"):
        assert server.minta("/guru/murid/%s?tab=%s" % (ord_beta, tab), auth=AKUN_B)[:2] == acuan[:2]


def test_mutation_guard_murid_milik_di_tab(server, jadwal, jam, v2_murid_hidup, monkeypatch):
    """Mutation test: matikan guard kepemilikan murid_milik -> guru B bisa membaca tab profil murid guru A."""
    jam.nilai = "2026-11-24T01:55:00"
    acuan = server.minta("/guru/tidak-ada", auth=AKUN_B)
    assert server.minta("/guru/murid/%s?tab=hadir" % jadwal["ord_beta"], auth=AKUN_B)[:2] == acuan[:2]

    asli = guru_murid_baca.murid_milik
    guru_a_id = auth.cari_akun(AKUN_A[0])["id_akun"]
    monkeypatch.setattr(guru_murid_http.baca, "murid_milik",
                        lambda kon, gid, oid, kini: asli(kon, guru_a_id, oid, kini))
    kode_mutan, _, _ = server.minta("/guru/murid/%s?tab=hadir" % jadwal["ord_beta"], auth=AKUN_B)
    assert kode_mutan == 200
