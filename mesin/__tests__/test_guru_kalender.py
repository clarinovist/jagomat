"""Fase 2 Panel Guru v2: /guru/jadwal-mengajar (minggu/bulan, filter, detail sesi, pengganti, 404 identik, mutation) & dampak izin."""
from __future__ import annotations

import pytest

import admin_store
import auth
import guru_izin
import guru_izin_aturan
import guru_kalender_baca
import guru_panel_http
import guru_pertemuan_dasar as dasar
import jadwal_private_dasar as dsr
import schema_jadwal
import schema_tagihan_catatan
from cek_http_kit import AKUN_A, AKUN_B, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from kelas_http_kit import pasang_skema
from test_guru_jadwal_http import _isi_contoh


@pytest.fixture(autouse=True)
def berkas_ekstra(tmp_path, monkeypatch):
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-pertemuan-uji.db"))
    monkeypatch.setenv(dsr.ENV_BERKAS_DB, str(tmp_path / "jadwal-private-uji.db"))


@pytest.fixture()
def jadwal(server, jam):  # noqa: F811
    pasang_skema(admin_store.BAWAAN)
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    schema_tagihan_catatan.migrasikan(admin_store.BAWAAN)
    return _isi_contoh(server)


@pytest.fixture()
def v2_hidup(monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)


def test_sakelar_v2_mati_kalender_404_identik(server, jadwal):
    acuan = server.minta("/guru/tidak-ada", auth=AKUN_A)
    kode, isi, _ = server.minta("/guru/jadwal-mengajar", auth=AKUN_A)
    assert (kode, isi) == acuan[:2]


def test_kalender_minggu_bulan_filter_dan_sesi_asing_404(server, jadwal, jam, v2_hidup):
    jam.nilai = "2026-11-24T01:55:00"
    k, isi, _ = server.minta("/guru/jadwal-mengajar?minggu=2026-W48&tampil=minggu&f=semua", auth=AKUN_A)
    assert k == 200 and "Jadwal Mengajar" in isi and "Mini Alfa" in isi and "Anak Sintetis Beta" in isi
    assert "Mini Beta" not in isi and "Anak Sintetis Gamma" not in isi

    k_m, isi_m, _ = server.minta("/guru/jadwal-mengajar?bulan=2026-11&tampil=bulan&f=private", auth=AKUN_A)
    assert k_m == 200 and "Anak Sintetis Beta" in isi_m and "Mini Alfa" not in isi_m

    with server.buka() as kon:
        pass
    import jadwal_store as js
    with js.buka(admin_store.BAWAAN) as kon:
        pid_a = kon.execute("SELECT id FROM jadwal_pertemuan WHERE order_id=?", (jadwal["ord_beta"],)).fetchone()[0]
        pid_b = kon.execute("SELECT id FROM jadwal_pertemuan WHERE kelompok_id=?", (jadwal["kid_b"],)).fetchone()[0]

    k_d, isi_d, _ = server.minta("/guru/jadwal-mengajar?minggu=2026-W48&sesi=%d" % pid_a, auth=AKUN_A)
    assert k_d == 200 and "Detail sesi" in isi_d and ("/guru/pertemuan/%d" % pid_a in isi_d or "Private: Anak Sintetis Beta" in isi_d)

    acuan = server.minta("/guru/tidak-ada", auth=AKUN_A)
    for bad in (pid_b, 999999, "abc"):
        kode_b, isi_b, _ = server.minta("/guru/jadwal-mengajar?sesi=%s" % bad, auth=AKUN_A)
        assert (kode_b, isi_b) == acuan[:2]


def test_pengganti_tampil_di_pelaksana_tanpa_profil_dan_hilang_dari_asal(server, jadwal, jam, v2_hidup, monkeypatch):
    jam.nilai = "2026-11-24T01:55:00"
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)
    import jadwal_store as js
    with js.buka(admin_store.BAWAAN) as kon:
        pid_beta = kon.execute("SELECT id FROM jadwal_pertemuan WHERE order_id=? ORDER BY ke LIMIT 1",
                               (jadwal["ord_beta"],)).fetchone()[0]
    guru_a_id = auth.cari_akun(AKUN_A[0])["id_akun"]
    guru_b_id = auth.cari_akun(AKUN_B[0])["id_akun"]
    izin_id = guru_izin.ajukan(guru_a_id, "2026-11-28", "Acara keluarga", kini="2026-11-24T01:55:00", hari_minimal=1)
    guru_izin.putus(izin_id, guru_izin.PUTUSAN_SETUJU, oleh="admin", kini="2026-11-24T02:00:00")
    guru_izin.tetapkan_pengganti(pid_beta, izin_id=izin_id, cara=guru_izin.CARA_PENGGANTI,
                                 guru_id=guru_b_id, oleh="admin", kini="2026-11-24T02:05:00")

    # Di pelaksana (guru B): sesi pengganti tampil di kalender & detail, tetapi TANPA tautan profil
    k_b, isi_b, _ = server.minta("/guru/jadwal-mengajar?minggu=2026-W48&f=pengganti&sesi=%d" % pid_beta, auth=AKUN_B)
    assert k_b == 200 and "Kamu pengganti" in isi_b and "/guru/murid/" not in isi_b

    # Di guru asal (guru A): tidak lagi boleh membuka detail sesi itu
    acuan = server.minta("/guru/tidak-ada", auth=AKUN_A)
    k_a, isi_a, _ = server.minta("/guru/jadwal-mengajar?sesi=%d" % pid_beta, auth=AKUN_A)
    assert (k_a, isi_a) == acuan[:2]


def test_mutation_guard_detail_sesi_kalender(server, jadwal, jam, v2_hidup, monkeypatch):
    """Mutation test: jika kepemilikan detail_sesi dimatikan, sesi guru B bocor ke guru A."""
    jam.nilai = "2026-11-24T01:55:00"
    import jadwal_store as js
    with js.buka(admin_store.BAWAAN) as kon:
        pid_b = kon.execute("SELECT id FROM jadwal_pertemuan WHERE kelompok_id=?", (jadwal["kid_b"],)).fetchone()[0]
    acuan = server.minta("/guru/tidak-ada", auth=AKUN_A)
    assert server.minta("/guru/jadwal-mengajar?sesi=%d" % pid_b, auth=AKUN_A)[:2] == acuan[:2]

    asli = guru_kalender_baca.guru_pengganti.pertemuan_milik
    guru_b_id = auth.cari_akun(AKUN_B[0])["id_akun"]
    monkeypatch.setattr(guru_kalender_baca.guru_pengganti, "pertemuan_milik",
                        lambda kon, gid, pid, kini: asli(kon, guru_b_id, pid, kini))
    kode_mutan, _, _ = server.minta("/guru/jadwal-mengajar?sesi=%d" % pid_b, auth=AKUN_A)
    assert kode_mutan == 200


def test_dampak_izin_di_ketersediaan(server, jadwal, jam, monkeypatch):
    jam.nilai = "2026-11-24T01:55:00"
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)
    import jadwal_store as js
    with js.buka(admin_store.BAWAAN) as kon:
        tgl_wib = guru_kalender_baca.ke_wib(
            kon.execute("SELECT mulai FROM jadwal_pertemuan WHERE order_id=? ORDER BY ke LIMIT 1",
                        (jadwal["ord_beta"],)).fetchone()[0]
        ).date().isoformat()
    guru_a_id = auth.cari_akun(AKUN_A[0])["id_akun"]
    guru_izin.ajukan(guru_a_id, tgl_wib, "Acara", kini="2026-11-20T01:00:00", hari_minimal=1)
    kode, isi, _ = server.minta("/guru/jadwal-tetap", auth=AKUN_A)
    assert kode == 200 and "sesi terdampak" in isi


def test_ketersediaan_v2_lewat_http_memakai_markup_mockup(server, jadwal, jam, v2_hidup, monkeypatch):
    """Jalur Panel Guru v2: kartu bergaya v2 (grid, izin, pengajuan), bukan markup v1 tanpa CSS."""
    jam.nilai = "2026-11-24T01:55:00"
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)
    guru_a_id = auth.cari_akun(AKUN_A[0])["id_akun"]
    guru_izin.ajukan(guru_a_id, "2026-11-28", "Acara", kini="2026-11-20T01:00:00", hari_minimal=1)
    kode, isi, _ = server.minta("/guru/jadwal-tetap", auth=AKUN_A)
    assert kode == 200
    badan = isi.split('<main class="v2-isi">', 1)[1]
    assert "Ketersediaan saya" in badan and 'aria-labelledby="h-pekan"' in badan
    assert 'class="v2-form-izin"' in badan and 'class="v2-ajuan-g"' in badan
    assert 'class="kt-' not in badan


def test_ketersediaan_v2_http_grid_ketuk_dengan_skrip_berhash(server, jadwal, jam, v2_hidup):
    """Fase 4 (K1): form v2 memuat grid ketuk; skrip disuntik dan hash-nya ada di CSP respons."""
    import guru_jadwal_grid_browser as gb
    jam.nilai = "2026-11-24T01:55:00"
    kode, isi, kepala = server.minta("/guru/jadwal-tetap", auth=AKUN_A)
    assert kode == 200
    assert "data-grid-jadwal" in isi and "<script>" + gb.SKRIP_GRID_JADWAL + "</script>" in isi
    csp = {k.lower(): v for k, v in kepala.items()}["content-security-policy"]
    assert "'sha256-%s'" % gb.HASH_GRID_JADWAL in csp


def test_bug3_label_periode_rentang_tanggal_bukan_kode_iso(server, jadwal, jam, v2_hidup):
    """BUG-3: navigasi minggu menampilkan rentang tanggal, bukan 'Minggu 2026-W48'."""
    jam.nilai = "2026-11-24T01:55:00"
    kode, isi, _ = server.minta("/guru/jadwal-mengajar?minggu=2026-W48", auth=AKUN_A)
    assert kode == 200
    assert "23–29 Nov 2026" in isi
    import re
    periode = re.search(r'<p>([^<]*)</p>', isi)
    assert periode and "-W" not in periode.group(1), periode.group(1) if periode else None
