"""Fase 3 Panel Guru v2: tabel Murid Private (K3, K7, K11 CSP, filter, paginasi) & profil 5 tab (K10, mutation)."""
from __future__ import annotations

import re

import pytest

import admin_store
import auth
import guru_catatan_dasar as cat_dasar
import guru_izin
import guru_murid_baca
import guru_murid_http
import guru_panel_http
import guru_panel_v2_browser as browser_v2
import guru_pertemuan_dasar as dasar
import jadwal_private_dasar as dsr
import jadwal_store as js
import kode_murid
import schema_jadwal
import schema_tagihan_catatan
from cek_http_kit import AKUN_A, AKUN_ADMIN, AKUN_B, server  # noqa: F401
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
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)


def _ganti_guru_order(order_id: str, login: str) -> None:
    """Ganti guru permanen admin untuk semua pertemuan order (cara `ganti_guru`, sama dengan tes guard akses)."""
    with js.buka(admin_store.BAWAAN) as kon:
        pertemuan = [int(b[0]) for b in kon.execute(
            "SELECT id FROM jadwal_pertemuan WHERE order_id=? ORDER BY mulai", (order_id,))]
    guru_izin.tetapkan_banyak(pertemuan, cara=guru_izin.CARA_GANTI_GURU, guru_id=auth.cari_akun(login)["id_akun"],
                              oleh=auth.cari_akun(AKUN_ADMIN[0])["id_akun"], kini="2026-11-24T01:55:00")


def test_ganti_guru_permanen_lepas_murid_dari_guru_asal(server, jadwal, jam, v2_murid_hidup):
    jam.nilai = "2026-11-24T01:55:00"
    ord_beta, ord_delta = jadwal["ord_beta"], jadwal["ord_delta"]
    kontrol = server.minta("/guru/murid", auth=AKUN_B)
    assert kontrol[0] == 200 and "Anak Sintetis Delta" in kontrol[1]  # kontrol: sebelum ganti, Delta di guru B
    _ganti_guru_order(ord_delta, AKUN_A[0])
    tak_ada = server.minta("/guru/tidak-ada", auth=AKUN_B)[:2]
    asing = server.minta("/guru/murid/%s?tab=hadir" % ord_beta, auth=AKUN_B)[:2]  # order guru A, asing bagi B
    assert asing == tak_ada
    with server.buka() as kon:
        sid_delta = kon.execute("SELECT id FROM siswa WHERE nama='Anak Sintetis Delta'").fetchone()[0]
    kode, isi, _ = server.minta("/guru/murid", auth=AKUN_B)
    assert kode == 200 and 'href="/guru/murid/%s"' % ord_delta not in isi  # lepas dari tabel Private guru asal
    assert 'href="/guru/anak/%d"' % sid_delta in isi  # pemilik keluarga tetap melihat anak di tabel Murid (K2)
    assert server.minta("/guru/anak/%d" % sid_delta, auth=AKUN_B)[0] == 200  # pemilik tetap berakses
    assert server.minta("/guru/murid/%s?tab=hadir" % ord_delta, auth=AKUN_B)[:2] == tak_ada
    kode_baru, isi_baru, _ = server.minta("/guru/murid", auth=AKUN_A)
    assert kode_baru == 200 and "Anak Sintetis Delta" in isi_baru  # guru baru melihat anak itu
    assert server.minta("/guru/murid/%s?tab=hadir" % ord_delta, auth=AKUN_A)[0] == 200


def test_tabel_murid_v2_kolom_k3_k7_dan_csp_tanpa_connect(server, jadwal, jam, v2_murid_hidup):
    jam.nilai = "2026-11-24T01:55:00"
    with server.buka() as kon:
        sid = kon.execute("SELECT id FROM siswa WHERE nama='Anak Sintetis Beta'").fetchone()[0]
        kode = kode_murid.pastikan(kon, sid, "2026-11-24T01:55:00")
        kon.commit()

    k, isi, hdr = server.minta("/guru/murid", auth=AKUN_A)
    assert k == 200
    assert "data-tabel-murid-v2" in isi and kode in isi and "Anak Sintetis Beta" in isi
    assert "Sesi diagnostik terakhir" in isi  # kolom diagnosis di tabel satu (T4a-6)
    assert "Anak Sintetis Gamma" not in isi
    # K3: sekolah/kurikulum/tanggal lahir/bahasa tidak tampil
    for terlarang in ("Kurikulum", "Sekolah", "Tanggal lahir", "Bahasa pengantar"):
        assert terlarang not in isi
    csp = hdr.get("Content-Security-Policy", "")
    assert browser_v2.HASH_FILTER_MURID in csp
    # K5 (2 Des 2026): bilah cari hadir di semua halaman v2; skrip cari memakai
    # fetch same-origin, jadi CSP memuat connect-src 'self' — bukan connect-src bebas.
    assert browser_v2.HASH_CARI_MURID in csp
    assert "connect-src 'self'" in csp


def test_profil_enam_tab_k10_dan_404_guru_lain(server, jadwal, jam, v2_murid_hidup):
    jam.nilai = "2026-11-24T01:55:00"
    ord_beta = jadwal["ord_beta"]
    for tab, harap in (
        ("ringkasan", "Penguasaan per topik"),
        ("profil", "Riwayat program"),
        ("hadir", "Guru pelaksana"),
        ("riwayat", "Riwayat belajar"),
        ("tugas", "Belum ada tugas dari Anda."),
        ("diagnosis", "Latihan &amp; Diagnosis"),
    ):
        k, isi, _ = server.minta("/guru/murid/%s?tab=%s" % (ord_beta, tab), auth=AKUN_A)
        assert k == 200 and harap in isi, tab
        assert "mengubah urutannya" not in isi
        assert not re.search(r"(?<![0-9a-fA-F])\+?628\d{6,}", isi)  # tanpa kontak (bukan potongan token hex)

    acuan = server.minta("/guru/tidak-ada", auth=AKUN_B)
    for tab in ("ringkasan", "profil", "hadir", "riwayat", "tugas", "diagnosis"):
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


def test_profil_tombol_beri_tugas_dan_persentase_hadir(server, jadwal, jam, v2_murid_hidup, monkeypatch):
    import guru_pertemuan_aturan as aturan_p
    import guru_tugas_aturan
    monkeypatch.setattr(guru_tugas_aturan, "guru_tugas_aktif", lambda: True)
    jam.nilai = "2026-11-24T01:55:00"
    ord_beta = jadwal["ord_beta"]
    k, isi, _ = server.minta("/guru/murid/%s?tab=ringkasan" % ord_beta, auth=AKUN_A)
    assert k == 200
    assert f"/guru/tugas-penilaian?tab=buat&amp;untuk=privat:{ord_beta}" in isi
    assert "Beri tugas" in isi

    import jadwal_store as js
    with js.buka(admin_store.BAWAAN) as kon:
        row = kon.execute(
            "SELECT id, ke, mulai FROM jadwal_pertemuan WHERE order_id=? ORDER BY mulai LIMIT 1",
            (ord_beta,),
        ).fetchone()
    dasar.catat(
        kunci=aturan_p.kunci_pertemuan(ord_beta, int(row["ke"])),
        pertemuan_id=int(row["id"]),
        mulai=row["mulai"],
        topik=next(iter(aturan_p.daftar_topik_jurnal())),
        hadir={ord_beta: "tidak_hadir"},
        oleh=auth.cari_akun(AKUN_A[0])["id_akun"],
        peran="guru",
        pada=jam.nilai,
    )

    jam.nilai = "2026-11-25T11:00:00"
    k2, isi2, _ = server.minta("/guru/murid/%s?tab=hadir" % ord_beta, auth=AKUN_A)
    assert k2 == 200
    assert "Kehadiran paket:" in isi2
    assert "Tidak hadir (Tanpa kabar)" in isi2

    k_klp, isi_klp, _ = server.minta("/guru/kelas/" + jadwal["kid_a"], auth=AKUN_A)
    assert k_klp == 200
    assert f"/guru/tugas-penilaian?tab=buat&amp;untuk=kelompok:{jadwal['kid_a']}" in isi_klp


def test_anak_mini_milik_guru_ikut_tabel_murid_dengan_chip_mini(server, jadwal, jam, v2_murid_hidup):
    """Keputusan Pemilik 7 Des 2026 (menggantikan BUG-4/K1): anak Mini Class milik guru ini tampil di tabel Murid
    (chip Mini Class) di samping Private; chip "Private" dan "Mini Class" menyaring per paket."""
    jam.nilai = "2026-11-24T01:55:00"
    kode, isi, _ = server.minta("/guru/murid", auth=AKUN_A)
    assert kode == 200 and "Anak Sintetis Beta" in isi
    assert 'href="/guru/murid/%s"' % jadwal["ord_alfa"] in isi and "Mini Class" in isi
    _, isi_mini, _ = server.minta("/guru/murid?jenis=mini", auth=AKUN_A)
    assert 'href="/guru/murid/%s"' % jadwal["ord_alfa"] in isi_mini
    assert 'href="/guru/murid/%s"' % jadwal["ord_beta"] not in isi_mini
    _, isi_priv, _ = server.minta("/guru/murid?jenis=private", auth=AKUN_A)
    assert 'href="/guru/murid/%s"' % jadwal["ord_alfa"] not in isi_priv
    k_prof, isi_prof, _ = server.minta("/guru/murid/" + jadwal["ord_alfa"], auth=AKUN_A)
    assert k_prof == 200 and "Anak Sintetis Alfa" in isi_prof


def test_anak_mini_guru_lain_tidak_tampil_di_tabel_murid(server, jadwal, jam, v2_murid_hidup):
    """Kepemilikan tetap `murid_saya`: Mini guru lain tidak ada di tabel (semua chip) dan profilnya 404."""
    jam.nilai = "2026-11-24T01:55:00"
    for q in ("", "?jenis=mini", "?jenis=private"):
        _, isi_b, _ = server.minta("/guru/murid" + q, auth=AKUN_B)
        assert 'href="/guru/murid/%s"' % jadwal["ord_alfa"] not in isi_b
    assert server.minta("/guru/murid/" + jadwal["ord_alfa"], auth=AKUN_B)[0] == 404


def test_daftar_murid_v2_id_order_hanya_di_tautan_tanpa_anak_guru_lain(server, jadwal, v2_murid_hidup):
    """Port asersi kebocoran dari test kartu murid v1 (P8c): id order hanya boleh ada di href profil."""
    import re as _re
    k, isi, _ = server.minta("/guru/murid", auth=AKUN_A)
    main = isi.split("<main", 1)[1].split("</main>", 1)[0] if "<main" in isi else isi
    assert k == 200 and 'href="/guru/murid/%s' % jadwal["ord_beta"] in main  # kontrol: id memang dipakai di tautan
    tanpa_href = _re.sub(r'href="[^"]*"', "", main)
    assert "kor_" not in tanpa_href and "siswa_id" not in tanpa_href
    assert "Anak Sintetis Gamma" not in isi and "Anak Sintetis Delta" not in isi
