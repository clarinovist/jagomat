"""Panel Guru baru (/guru, sakelar panel_guru_aktif) lewat HTTP nyata: sakelar mati = beranda lama, hidup = beranda
mockup tanpa data guru lain. Data sintetis dari test_guru_jadwal_http (jam AWAL 23 Nov 2026 10.00 WIB)."""
from __future__ import annotations

import pytest

import admin_store
import guru_panel_http
import guru_pertemuan_dasar as dasar
import schema_jadwal
import schema_tagihan_catatan
from cek_http_kit import AKUN_A, AKUN_ADMIN, AKUN_B, minta_mentah, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from kelas_http_kit import pasang_skema
from test_guru_jadwal_http import LOKASI_MEET, _isi_contoh

PENANDA_LAMA = "tumbuh bersama"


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
def hidup(monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)


def test_sakelar_mati_beranda_lama(server, jadwal):
    kode, isi, _ = server.minta("/guru", auth=AKUN_A)
    assert kode == 200 and PENANDA_LAMA in isi and "pg-tata" not in isi


def test_sakelar_hidup_beranda_baru_tanpa_data_guru_lain(server, jadwal, jam, hidup):
    jam.nilai = "2026-11-24T01:55:00"  # Selasa 08.55 WIB, Mini Alfa mulai 09.00
    kode, isi, _ = server.minta("/guru", auth=AKUN_A)
    assert kode == 200 and PENANDA_LAMA not in isi
    for bagian in ("Halo,", "Jadwal hari ini", "Minggu ini", "Perlu kamu kerjakan"):
        assert bagian in isi, bagian
    assert "Mini Alfa · Mini Class" in isi and "5 mnt lagi" in isi and LOKASI_MEET in isi
    assert "Isi laporan sesi Mini Alfa" in isi  # pertemuan 21 Nov sudah lewat, belum ada jurnal
    assert "Mini Beta" not in isi and "Anak Sintetis Delta" not in isi and "Anak Sintetis Gamma" not in isi
    assert "kor_" not in isi and "siswa_id" not in isi

    kode, isi_b, _ = server.minta("/guru", auth=AKUN_B)
    assert kode == 200 and LOKASI_MEET not in isi_b and "Mini Alfa" not in isi_b


def test_masuk_kelas_tidak_tampil_di_luar_jendela(server, jadwal, jam, hidup):
    jam.nilai = "2026-11-24T00:30:00"  # 07.30 WIB: jendela 10 menit belum buka
    _, isi, _ = server.minta("/guru", auth=AKUN_A)
    assert "Mini Alfa · Mini Class" in isi and LOKASI_MEET not in isi and "Masuk kelas mulai 08.50" in isi


def test_tampilan_latihan_dan_admin_tetap_lama(server, jadwal, hidup):
    kode, _, hdr = minta_mentah(server, "/guru?tampilan=latihan", akun=AKUN_A)
    assert kode == 303 and hdr.get("Location") == "/guru"
    _, isi_admin, _ = server.minta("/guru", auth=AKUN_ADMIN)  # dialihkan ke /admin seperti sebelumnya
    assert "pg-tata" not in isi_admin and "Halo," not in isi_admin


@pytest.fixture()
def profil_hidup(monkeypatch):
    import guru_murid_http
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: True)


def test_laporan_murid_404_saat_panel_mati_walau_profil_hidup(server, jadwal, profil_hidup):
    acuan = server.minta("/guru/tidak-ada", auth=AKUN_A)
    kode, isi, _ = server.minta("/guru/murid/" + jadwal["ord_beta"] + "/laporan", auth=AKUN_A)
    assert (kode, isi) == acuan[:2]
    _, profil, _ = server.minta("/guru/murid/" + jadwal["ord_beta"], auth=AKUN_A)
    assert "/laporan" not in profil and "pg-tata" not in profil


def test_profil_dan_laporan_murid_milik_sendiri(server, jadwal, profil_hidup, hidup):
    jalur = "/guru/murid/" + jadwal["ord_beta"]
    kode, isi, _ = server.minta(jalur, auth=AKUN_A)
    assert kode == 200 and "Anak Sintetis Beta" in isi and "Menu Panel Guru" in isi
    assert "Kehadiran" in isi and "Tugas" in isi and "Buka laporan Peta Kemampuan" in isi
    kode, isi, _ = server.minta(jalur + "/laporan", auth=AKUN_A)
    assert kode == 200 and "Kembali ke profil Anak Sintetis Beta" in isi and "belum terbit" in isi


def test_laporan_murid_guru_lain_404_identik_tanpa_bocor(server, jadwal, profil_hidup, hidup):
    acuan = server.minta("/guru/tidak-ada", auth=AKUN_B)
    assert acuan[0] == 404
    for jalur in ("/guru/murid/" + jadwal["ord_beta"] + "/laporan", "/guru/murid/" + jadwal["ord_beta"],
                  "/guru/murid/kor_" + "0" * 32 + "/laporan", "/guru/murid/bukan/laporan",
                  "/guru/murid/" + jadwal["ord_beta"] + "/laporan/x"):
        kode, isi, _ = server.minta(jalur, auth=AKUN_B)
        assert (kode, isi) == acuan[:2], jalur
        assert "Anak Sintetis Beta" not in isi


def test_laporan_murid_saat_sakelar_profil_mati_404(server, jadwal):
    acuan = server.minta("/guru/tidak-ada", auth=AKUN_A)
    kode, isi, _ = server.minta("/guru/murid/" + jadwal["ord_beta"] + "/laporan", auth=AKUN_A)
    assert (kode, isi) == acuan[:2]


def test_detail_mini_class_tabel_anak_hanya_saat_panel_hidup(server, jadwal, jam, monkeypatch):
    jalur = "/guru/kelas/" + jadwal["kid_a"]
    _, mati, _ = server.minta(jalur, auth=AKUN_A)
    assert "Anak di kelompok ini" not in mati and "pg-tata" not in mati
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    jam.nilai = "2026-11-24T01:55:00"  # 5 menit sebelum pertemuan 24 Nov 09.00 WIB
    kode, isi, _ = server.minta(jalur, auth=AKUN_A)
    assert kode == 200 and "Anak di kelompok ini" in isi and "Anak Sintetis Alfa" in isi
    assert "Isi laporan kelompok" in isi and ">Masuk kelas<" in isi and "Menu Panel Guru" in isi
    assert "Anak Sintetis Gamma" not in isi and "kor_" not in re.sub(r'href="[^"]*"', "", isi)  # id hanya di tautan
    kode_b, isi_b, _ = server.minta(jalur, auth=AKUN_B)
    assert kode_b == 404 and "Anak Sintetis Alfa" not in isi_b


# --- Setelah sesi: soal "Bahas di kelas" -> materi pertemuan berikut (hanya isi form, tanpa tulis) -------------

from test_guru_periksa_http import _isian, _kirim, _token_halaman, db_catatan_periksa, periksa  # noqa: E402,F401
from test_guru_tugas_http import berkas_tugas, tugas  # noqa: E402,F401


def _pertemuan_berikut(periksa, ke=2):
    import guru_pertemuan_aturan as aturan
    return {"kunci": aturan.kunci_pertemuan(periksa["ord_beta"], ke), "ke": ke, "jenis": "privat",
            "anggota": [{"siswa_id": periksa["beta"], "order_id": periksa["ord_beta"]}]}


def test_soal_dibahas_masuk_materi_pertemuan_berikut_hanya_setelah_selesai_diperiksa(server, periksa):
    import guru_panel_sesi
    from cek_http_kit import id_akun
    guru = id_akun(AKUN_A)
    sesi = periksa["sesi"]
    assert guru_panel_sesi.materi_bahas(guru, _pertemuan_berikut(periksa), {}) == []  # belum ditandai selesai
    token = _token_halaman(server, sesi)
    assert _kirim(server, sesi, _isian(token, sesi, "selesai", bahas=(1,), komentar="x"))[0] == 303
    assert guru_panel_sesi.materi_bahas(guru, _pertemuan_berikut(periksa), {}) == ["Bahas soal 1 tugas pertemuan 1"]
    assert guru_panel_sesi.materi_bahas(id_akun(AKUN_B), _pertemuan_berikut(periksa), {}) == []  # guru lain
    assert guru_panel_sesi.materi_bahas(guru, _pertemuan_berikut(periksa, ke=3), {}) == []  # bukan pertemuan sesudahnya


def test_materi_mini_class_tidak_diisi_soal_per_anak(server, periksa):
    import guru_panel_sesi
    from cek_http_kit import id_akun
    sesi = periksa["sesi"]
    token = _token_halaman(server, sesi)
    assert _kirim(server, sesi, _isian(token, sesi, "selesai", bahas=(1,), komentar="x"))[0] == 303
    kelompok = {**_pertemuan_berikut(periksa), "jenis": "kelompok"}
    assert guru_panel_sesi.materi_bahas(id_akun(AKUN_A), kelompok, {periksa["beta"]: "Anak Sintetis Beta"}) == []


# --- jauh di depan + usul pindah ke admin ---------------------------------------------------------------------

import re  # noqa: E402

import guru_kelompok_tabel  # noqa: E402


def test_jauh_di_depan_ambang_25_poin():
    baris = [{"order_id": "a", "persen": 90}, {"order_id": "b", "persen": 50}, {"order_id": "c", "persen": 55},
             {"order_id": "d", "persen": None}]
    jauh = guru_kelompok_tabel.jauh_di_depan(baris)  # rata-rata 65
    assert [(b["order_id"], b["rata"]) for b in jauh] == [("a", 65)]
    assert guru_kelompok_tabel.jauh_di_depan([{"order_id": "a", "persen": 89}, *baris[1:]]) == []  # 89-65 = 24
    assert guru_kelompok_tabel.jauh_di_depan([{"order_id": "a", "persen": 99}]) == []  # satu anak berdata


@pytest.fixture()
def usul(server, jadwal, jam, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setenv("JADWAL_PRIVATE_DB", str(tmp_path / "jadwal-private.db"))
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    asli = guru_kelompok_tabel.tabel

    def palsu(kon, kelompok_id, detail, nama, guru_id, kini):
        baris = asli(kon, kelompok_id, detail, nama, guru_id, kini)
        lain = [{"order_id": "kor_" + "1" * 32, "persen": 50, "nama": "Sintetis Satu"},
                {"order_id": "kor_" + "2" * 32, "persen": 55, "nama": "Sintetis Dua"}]
        return [{**b, "persen": 95} for b in baris] + [{**b, "hadir": 0, "sudah": 0, "tugas_selesai": 1,
                                                       "tugas_total": 1, "catatan": "-"} for b in lain]
    monkeypatch.setattr(guru_kelompok_tabel, "tabel", palsu)
    return jadwal


def test_rincian_usul_memuat_kelompok_tujuan_dan_sisa_kursi():
    import guru_usul_pindah as up
    assert "saran kelompok tujuan: Mini B (sisa 2 kursi)" in up.rincian(90, 60, "Mini B", 2)
    assert "saran kelompok tujuan" not in up.rincian(90, 60)


def test_usul_pindah_masuk_antrean_admin_sekali(server, usul):
    import jadwal_private_otomatis as oto
    jalur = "/guru/kelas/" + usul["kid_a"]
    _, isi, _ = server.minta(jalur, auth=AKUN_A)
    assert "Anak Sintetis Alfa sudah jauh di depan kelompok: 95% benar tugas, rata-rata kelompok 67%" in isi
    token = re.search(r'name="token" value="([^"]+)"><input type="hidden" name="anak" value="([0-9a-f]+)"', isi)
    data = {"token": token.group(1), "anak": token.group(2)}
    kode, _, _ = server.minta(jalur + "/usul-pindah", auth=AKUN_A, data=data)
    assert kode in (200, 303)
    terbuka = [m for m in oto.minta_admin_terbuka() if m["rincian"].startswith("Usul guru")]
    assert [m["order_id"] for m in terbuka] == [usul["ord_alfa"]] and "Alfa" not in terbuka[0]["rincian"]
    server.minta(jalur + "/usul-pindah", auth=AKUN_A, data=data)  # kirim ulang: tetap satu baris
    assert len([m for m in oto.minta_admin_terbuka() if m["rincian"].startswith("Usul guru")]) == 1
    _, isi, _ = server.minta(jalur, auth=AKUN_A)
    assert "Sudah diusulkan ke admin." in isi
    from admin_pesanan_kit import login_admin, minta_admin
    kode, isi_admin, _ = minta_admin(server, "/admin/kelas/penempatan-murid", login_admin(server))
    assert kode == 200 and "Usul guru: pindah kelompok (benar tugas 95%" in isi_admin and "Anak Sintetis Alfa" in isi_admin


def test_usul_pindah_guru_lain_atau_anak_palsu_tanpa_tulis(server, usul):
    import jadwal_private_otomatis as oto
    jalur = "/guru/kelas/" + usul["kid_a"]
    _, isi, _ = server.minta(jalur, auth=AKUN_A)
    token = re.search(r'action="[^"]*/usul-pindah"><input type="hidden" name="token" value="([^"]+)"', isi).group(1)
    acuan = server.minta("/guru/tidak-ada", auth=AKUN_B)
    kode, isi_b, _ = server.minta(jalur + "/usul-pindah", auth=AKUN_B, data={"token": token, "anak": "0" * 16})
    assert (kode, isi_b) == acuan[:2]
    kode, _, _ = server.minta(jalur + "/usul-pindah", auth=AKUN_A, data={"token": token, "anak": "0" * 16})
    assert kode == 400
    assert oto.minta_admin_terbuka() == []


# --- komentar guru di akun anak (keputusan Pemilik 30 Nov 2026) ------------------------------------------------

def _terkirim(siswa_id, sesi_id):
    import sqlite3
    import database
    import tugas_anak_pages
    kon = sqlite3.connect(str(database.BAWAAN))
    kon.row_factory = sqlite3.Row
    try:
        isi = tugas_anak_pages.halaman_terkirim(kon, siswa_id, sesi_id)
    finally:
        kon.close()
    return isi.decode() if isi else ""


def test_komentar_guru_tampil_di_anak_hanya_setelah_selesai_dan_sakelar_hidup(server, periksa, monkeypatch):
    import pengaturan_les
    nilai_asli = pengaturan_les.nilai
    hidup = {"v": False}
    monkeypatch.setattr(pengaturan_les, "nilai",
                        lambda k: hidup["v"] if k == "panel_guru_aktif" else nilai_asli(k))
    sesi = periksa["sesi"]
    token = _token_halaman(server, sesi)
    komentar = "<b>Tabel</b> nilai tempat & satuan"
    _kirim(server, sesi, _isian(token, sesi, "simpan", bahas=(1,), komentar=komentar))
    hidup["v"] = True
    assert "Catatan dari" not in _terkirim(periksa["beta"], sesi)  # disimpan, belum selesai diperiksa
    token = _token_halaman(server, sesi)
    _kirim(server, sesi, _isian(token, sesi, "selesai", bahas=(1,), komentar=komentar))
    isi = _terkirim(periksa["beta"], sesi)
    assert "Catatan dari" in isi and "<b>Soal 1</b>" in isi
    assert "&lt;b&gt;Tabel&lt;/b&gt; nilai tempat &amp; satuan" in isi and "<b>Tabel</b>" not in isi
    hidup["v"] = False
    assert "Catatan dari" not in _terkirim(periksa["beta"], sesi)
