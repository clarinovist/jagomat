"""Fase 4 Panel Guru v2: Mini Class v2, Hub Tugas & Penilaian (/guru/tugas-penilaian, buat 5/8/10, mutation), Laporan sesi v2, K2 WA tenggat."""
from __future__ import annotations

import re

import pytest

import admin_store
import auth
import guru_catatan_dasar as cat_dasar
import guru_panel_http
import guru_pertemuan_dasar as dasar
import guru_tugas_aturan as aturan
import guru_tugas_buat as gtb
import guru_tugas_dasar as tugas_dasar
import guru_tugas_penilaian_http as tp_http
import kode_murid
import schema_jadwal
import schema_tagihan_catatan
import wa_antrean
from cek_http_kit import AKUN_A, AKUN_B, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from kelas_http_kit import pasang_skema
from test_guru_tugas_http import KINI_AWAL, _isi_contoh


def _hidden(isi: str, nama: str) -> str:
    m = re.search(r'name="%s"\s+value="([^"]*)"' % re.escape(nama), isi)
    assert m is not None, f"hidden {nama} tidak ditemukan"
    return m.group(1)


@pytest.fixture(autouse=True)
def berkas_ekstra(tmp_path, monkeypatch):
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-pertemuan-uji.db"))
    monkeypatch.setenv(cat_dasar.ENV_DB, str(tmp_path / "guru-catatan-uji.db"))
    monkeypatch.setenv(tugas_dasar.ENV_DB, str(tmp_path / "guru-tugas-uji.db"))


@pytest.fixture()
def jadwal(server, jam):  # noqa: F811
    pasang_skema(admin_store.BAWAAN)
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    schema_tagihan_catatan.migrasikan(admin_store.BAWAAN)
    jam.nilai = KINI_AWAL
    return _isi_contoh(server)


@pytest.fixture()
def v1_hidup(monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    monkeypatch.setattr(aturan, "guru_tugas_aktif", lambda: True)


@pytest.fixture()
def v2_hidup(monkeypatch, v1_hidup):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)


def test_sakelar_v2_mati_hub_404_dan_rute_lama_tetap_hidup(server, jadwal, v1_hidup, monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: False)
    acuan = server.minta("/guru/tidak-ada", auth=AKUN_A)
    assert server.minta("/guru/tugas-penilaian", auth=AKUN_A)[:2] == acuan[:2]
    assert server.minta("/guru/tugas", auth=AKUN_A)[0] == 200
    assert server.minta("/guru/tugas/" + jadwal["ord_beta"], auth=AKUN_A)[0] == 200


def test_mini_class_v2_kartu_target_dan_kolom_kode(server, jadwal, jam, v2_hidup):
    jam.nilai = "2026-11-24T01:55:00"
    with server.buka() as kon:
        sid = kon.execute("SELECT id FROM siswa WHERE nama='Anak Sintetis Alfa'").fetchone()[0]
        kode = kode_murid.pastikan(kon, sid, "2026-11-24T01:55:00")
        kon.commit()
    k1, isi1, _ = server.minta("/guru/kelas", auth=AKUN_A)
    assert k1 == 200 and "Mini Alfa" in isi1 and "Kursi" in isi1
    k2, isi2, _ = server.minta("/guru/kelas/" + jadwal["kid_a"], auth=AKUN_A)
    assert k2 == 200 and "<h3>Target kelompok</h3>" in isi2 and kode in isi2  # judul tanpa titik dua (c7d90be0)


def test_buat_tugas_v2_jumlah_30_sah_dan_12_ditolak(server, jadwal, jam, v2_hidup):
    """Pilihan jumlah soal ikut mockup (5/8/10/15/20/30): 30 membuat tepat 30 soal, 12 tetap 400 tanpa sesi."""
    jam.nilai = "2026-11-24T01:55:00"
    k, isi, _ = server.minta("/guru/tugas-penilaian?tab=buat", auth=AKUN_A)
    assert k == 200
    for n in (15, 20, 30):
        assert 'name="jumlah" value="%d"' % n in isi
    token = _hidden(isi, "token")
    topik = gtb.opsi_topik(gtb.tingkat_anak(jadwal["beta"]))[0][0]
    asal = {"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"}
    data = {"token": token, "untuk": "privat:" + jadwal["ord_beta"], "topik": topik, "tenggat": ""}
    k_bad, _, _ = server.minta("/guru/tugas-penilaian/buat", auth=AKUN_A, data={**data, "jumlah": "12"}, headers=asal)
    assert k_bad == 400
    with server.buka() as kon:
        assert kon.execute("SELECT COUNT(*) FROM sesi").fetchone()[0] == 0
    k_ok, isi_ok, _ = server.minta("/guru/tugas-penilaian/buat", auth=AKUN_A, data={**data, "jumlah": "30"}, headers=asal)
    assert k_ok == 200 and "Tugas berhasil dibuat." in isi_ok
    with server.buka() as kon:
        sesi_id = kon.execute("SELECT MAX(id) FROM sesi").fetchone()[0]
        assert kon.execute("SELECT COUNT(*) FROM sesi_soal WHERE sesi_id=?", (sesi_id,)).fetchone()[0] == 30


def test_hub_tugas_buat_5_8_10_dan_tolak_jumlah_lain(server, jadwal, jam, v2_hidup):
    jam.nilai = "2026-11-24T01:55:00"
    k, isi, _ = server.minta("/guru/tugas-penilaian?tab=buat", auth=AKUN_A)
    assert k == 200 and "dikirim otomatis oleh sistem" not in isi
    token = _hidden(isi, "token")
    topik = gtb.opsi_topik(gtb.tingkat_anak(jadwal["beta"]))[0][0]

    # Jumlah tidak sah (7) ditolak 400 tanpa sesi terbuat
    k_bad, _, _ = server.minta(
        "/guru/tugas-penilaian/buat", auth=AKUN_A,
        data={"token": token, "untuk": "privat:" + jadwal["ord_beta"], "topik": topik, "jumlah": "7", "tenggat": ""},
        headers={"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"},
    )
    assert k_bad == 400
    with server.buka() as kon:
        assert kon.execute("SELECT COUNT(*) FROM sesi").fetchone()[0] == 0

    # Jumlah sah (5) membuat sesi tepat 5 soal (303 diikuti ke ?tab=semua&pesan=dibuat -> 200)
    k_ok, isi_ok, _ = server.minta(
        "/guru/tugas-penilaian/buat", auth=AKUN_A,
        data={"token": token, "untuk": "privat:" + jadwal["ord_beta"], "topik": topik, "jumlah": "5", "tenggat": ""},
        headers={"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"},
    )
    assert k_ok == 200 and "Tugas berhasil dibuat." in isi_ok
    with server.buka() as kon:
        sesi_id = kon.execute("SELECT MAX(id) FROM sesi").fetchone()[0]
        assert kon.execute("SELECT COUNT(*) FROM sesi_soal WHERE sesi_id=?", (sesi_id,)).fetchone()[0] == 5

    # Muncul di tab Perlu diperiksa (Belum mengumpulkan) dan Semua tugas
    k_p, isi_p, _ = server.minta("/guru/tugas-penilaian?tab=perlu", auth=AKUN_A)
    assert k_p == 200 and "Belum mengumpulkan" in isi_p and "Anak Sintetis Beta" in isi_p
    k_s, isi_s, _ = server.minta("/guru/tugas-penilaian?tab=semua", auth=AKUN_A)
    assert k_s == 200 and "Anak Sintetis Beta" in isi_s and "Draf</span>" not in isi_s  # chip Draf dari server; teks di skrip klien tidak dihitung


def test_hub_buat_tugas_target_guru_lain_404_tanpa_efek_dan_mutation(server, jadwal, jam, v2_hidup, monkeypatch):
    jam.nilai = "2026-11-24T01:55:00"
    _, isi, _ = server.minta("/guru/tugas-penilaian?tab=buat", auth=AKUN_A)
    token = _hidden(isi, "token")
    topik = gtb.opsi_topik(gtb.tingkat_anak(jadwal["beta"]))[0][0]
    acuan = server.minta("/guru/tidak-ada", auth=AKUN_A)

    k, body, _ = server.minta(
        "/guru/tugas-penilaian/buat", auth=AKUN_A,
        data={"token": token, "untuk": "privat:" + jadwal["ord_delta"], "topik": topik, "jumlah": "5", "tenggat": ""},
        headers={"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"},
    )
    assert (k, body) == acuan[:2]
    with server.buka() as kon:
        assert kon.execute("SELECT COUNT(*) FROM sesi").fetchone()[0] == 0

    # Mutation test: matikan guard _target_siswa -> target murid guru B bisa ditembus
    guru_b_id = auth.cari_akun(AKUN_B[0])["id_akun"]
    asli = tp_http._target_siswa
    monkeypatch.setattr(tp_http, "_target_siswa", lambda gid, u, k_now: asli(guru_b_id, u, k_now))
    k_mutan, isi_mutan, _ = server.minta(
        "/guru/tugas-penilaian/buat", auth=AKUN_A,
        data={"token": token, "untuk": "privat:" + jadwal["ord_delta"], "topik": topik, "jumlah": "5", "tenggat": ""},
        headers={"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"},
    )
    assert k_mutan == 200 and "Tugas berhasil dibuat." in isi_mutan


def test_laporan_sesi_v2_dan_wa_tenggat_privat(server, jadwal, jam, v2_hidup):
    import jadwal_store as js
    with js.buka(admin_store.BAWAAN) as kon:
        row = kon.execute("SELECT id, mulai FROM jadwal_pertemuan WHERE order_id=? ORDER BY ke LIMIT 1",
                          (jadwal["ord_beta"],)).fetchone()
        pid, mulai = int(row[0]), row[1]
    jam.nilai = mulai
    k, isi, _ = server.minta("/guru/pertemuan/%d" % pid, auth=AKUN_A)
    assert k == 200 and "Laporan sesi" in isi and "Atur sendiri di Tugas &amp; Penilaian" in isi
    assert "Laporan yang belum dikirim" in isi
    assert 'href="/guru/jadwal"' not in isi and 'href="/guru/jadwal-mengajar"' in isi  # P8a: tanpa jejak v1

    # K2: _SQL_TENGGAT di wa_antrean tidak lagi membatasi hanya klp_%
    assert "klp_%" not in wa_antrean._SQL_TENGGAT


def test_bug2_baris_antrean_perlu_punya_avatar_dan_dua_kolom(server, jadwal, jam, v2_hidup):
    """BUG-2: dua kartu antrean berdampingan; tiap baris punya avatar inisial (bukan teks di kolom ikon)."""
    jam.nilai = "2026-11-24T01:55:00"
    _, isi, _ = server.minta("/guru/tugas-penilaian?tab=perlu", auth=AKUN_A)
    assert "v2-grid2" in isi
    for blok in ("Antrean periksa", "Belum mengumpulkan"):
        assert blok in isi
    assert isi.count('class="v2-antre"') >= 1 and 'class="v2-av"' in isi


@pytest.mark.parametrize("v2, harapan", [(True, "/guru"), (False, "/guru/jadwal")])
def test_catatan_akhir_kembali_ke_beranda_v2_atau_jadwal_v1(monkeypatch, v2, harapan):
    import guru_catatan_akhir_http
    import guru_panel_http
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: v2)
    assert guru_catatan_akhir_http._tujuan_kembali()[0] == harapan
