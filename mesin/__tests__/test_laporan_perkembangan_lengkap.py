"""Laporan Perkembangan lengkap (Fase 7, K-F/K-F2): riwayat skor, catatan guru akhir paket, render halaman 2."""
from __future__ import annotations

import sqlite3

import pytest

import catatan_akhir_paket as cap
import cek_ulang
import database
import guru_catatan_dasar as catatan
import laporan_perkembangan as lp
import laporan_perkembangan_data as lpd
import paket_guru_baca
from test_cek_ulang import AKUN, KINI, ORDER, PAKET, _anak, _jawab_semua_lalu_kumpul  # noqa: F401

GURU = "akun_" + "c" * 32


@pytest.fixture(autouse=True)
def berkas(tmp_path, monkeypatch):
    monkeypatch.setenv(catatan.ENV_DB, str(tmp_path / "guru-catatan.db"))


@pytest.fixture()
def db(tmp_path):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    return jalur


def test_catatan_akhir_append_only_terbaru_menang(tmp_path):
    cap.simpan(ORDER, 1, GURU, "Rajin dan teliti.", KINI)
    cap.simpan(ORDER, 1, GURU, "Rajin, teliti, perlu latihan pecahan.", KINI)
    assert cap.terbaru(ORDER)["teks"].endswith("pecahan.")
    assert cap.sudah_ada([ORDER, "kor_" + "9" * 32]) == {ORDER: True, "kor_" + "9" * 32: False}
    kon = sqlite3.connect(tmp_path / "guru-catatan.db")
    with pytest.raises(sqlite3.IntegrityError):
        kon.execute("UPDATE catatan_akhir_paket SET teks='x'")
    kon.close()


@pytest.mark.parametrize("teks", ["", "  ", "x" * 601, None, "a\x00b"])
def test_catatan_tidak_sah_tanpa_tulis(tmp_path, teks):
    with pytest.raises(ValueError):
        cap.simpan(ORDER, 1, GURU, teks, KINI)
    assert not (tmp_path / "guru-catatan.db").exists()


def test_riwayat_skor_dan_render_halaman_dua(db):
    with database.buka(db) as kon:
        s = _anak(kon)
        sesi = cek_ulang.mulai(kon, s, ORDER, PAKET, KINI, seed=5)["sesi_id"]
        _jawab_semua_lalu_kumpul(kon, sesi)
        cek_ulang.selesaikan_jika_siap(kon, s)
        cap.simpan(ORDER, s, GURU, "Sudah percaya diri <b>pecahan</b>.", KINI)
        data = {**cek_ulang.laporan(kon, s), "lengkap": lpd.lengkap(kon, s)}
    assert [r["skor"] for r in data["lengkap"]["riwayat"]] == [50, 100]
    isi = lp.kartu_html(data, "Alfa")
    assert 'class="lp-grafik"' in isi and "Riwayat skor" in isi and "Cek ulang 1" not in isi.split("</style>", 1)[1]
    assert "Catatan guru" in isi and "&lt;b&gt;pecahan&lt;/b&gt;" in isi
    assert 'class="lp-hal2"' in isi and "break-before: page" in isi
    assert "kunci" not in isi.lower()


def test_laporan_menampilkan_guru_paket(db, monkeypatch):
    monkeypatch.setattr(paket_guru_baca, "nama_guru_order", lambda order_id: "Bu Guru")
    with database.buka(db) as kon:
        s = _anak(kon)
        sesi = cek_ulang.mulai(kon, s, ORDER, PAKET, KINI, seed=5)["sesi_id"]
        _jawab_semua_lalu_kumpul(kon, sesi)
        cek_ulang.selesaikan_jika_siap(kon, s)
        data = cek_ulang.laporan(kon, s)
    assert data["guru"] == "Bu Guru"
    isi = lp.kartu_html(data, "Alfa")
    assert '<span class="lp-avatar" aria-hidden="true">G</span>' in isi and "<b>Bu Guru</b>" in isi
    assert 'class="lp-guru-id"' not in lp.kartu_html({**data, "guru": None}, "Alfa")


def test_perilaku_menghitung_ganti_dan_durasi():
    soal = [{"dijawab": True, "detik": 10, "ganti": 1, "jenis": None},
            {"dijawab": False, "detik": None, "ganti": 0, "jenis": None},
            {"dijawab": True, "detik": 20, "ganti": 2, "jenis": "cepat"}]
    assert lpd._perilaku(soal, 900) == {
        "dilewati": 1, "jumlah": 3, "rata_detik": 15, "cepat": 1,
        "ganti": 3, "maks_ganti": 2, "durasi_detik": 900,
    }


def test_aspek_berpikir_tampil_sebagai_dumbbell_dengan_tabel_sr():
    aspek = ([{"tingkat": 4, "benar": 1, "total": 2}, {"tingkat": 3, "benar": 2, "total": 2}],
             [{"tingkat": 4, "benar": 2, "total": 2}, {"tingkat": 3, "benar": 2, "total": 2}])
    data = {**_data_dua_cek(), "lengkap": {"riwayat": [], "aspek": aspek, "perilaku": None, "catatan": None}}
    html = lp.kartu_html(data, "Raka")
    assert 'class="lp-materi lp-aspek-daftar"' in html and "lp-jalur-awal" in html and "lp-jalur-akhir" in html
    assert 'class="lp-tabel lp-sr-only"' in html and "<thead><tr><th>Aspek</th>" in html
    assert "<td>1/2</td><td>2/2</td>" in html and "<td>2/2</td><td>2/2</td>" in html


def test_render_perilaku_memuat_periksa_ulang_dan_total_waktu():
    perilaku = (
        {"dilewati": 1, "rata_detik": 20, "cepat": 2, "ganti": 1, "maks_ganti": 1, "durasi_detik": 600},
        {"dilewati": 0, "rata_detik": 25, "cepat": 1, "ganti": 3, "maks_ganti": 2, "durasi_detik": 750},
    )
    data = {**_data_dua_cek(), "lengkap": {"riwayat": [], "aspek": None, "perilaku": perilaku, "catatan": None}}
    html = lp.kartu_html(data, "Raka")
    assert "Memeriksa ulang jawaban" in html and "<s>1</s> → <em>3 kali</em>" in html
    assert "Total waktu" in html and "<s>10</s> → <em>13 menit</em>" in html
    assert "Mulai mengecek sebelum menyimpan jawaban." in html


def test_tanpa_lengkap_tampilan_lama_tetap(db):
    with database.buka(db) as kon:
        s = _anak(kon)
        sesi = cek_ulang.mulai(kon, s, ORDER, PAKET, KINI, seed=5)["sesi_id"]
        _jawab_semua_lalu_kumpul(kon, sesi)
        cek_ulang.selesaikan_jika_siap(kon, s)
        data = cek_ulang.laporan(kon, s)
    badan = lp.kartu_html(data, "Alfa").split("</style>", 1)[1]
    # Tanpa sakelar lengkap: aspek/perilaku/catatan tidak ada; kartu guru (kehadiran) dan urutan tetap tampil.
    assert "lp-aspek" not in badan and "lp-perilaku" not in badan and "lp-catatan" not in badan
    assert 'class="lp-hal2"' in badan and "Kehadiran" in badan and "Urutan belajar berikutnya" in badan


def test_perilaku_dibandingkan_bila_kedua_sesi_ada(db):
    with database.buka(db) as kon:
        s = _anak(kon)
        sesi = cek_ulang.mulai(kon, s, ORDER, PAKET, KINI, seed=5)["sesi_id"]
        _jawab_semua_lalu_kumpul(kon, sesi)
        cek_ulang.selesaikan_jika_siap(kon, s)
        kon.execute("UPDATE cek_gratis SET sesi_id=? WHERE siswa_id=?", (sesi, s))
        lengkap = lpd.lengkap(kon, s)
    awal, akhir = lengkap["perilaku"]
    assert awal["dilewati"] == 0 and akhir["jumlah"] >= 1
    isi = lp.kartu_html({**{"awal": {"skor": 1, "kategori": "x", "ringkasan": {"kuat": [], "perlu": []}},
                            "akhir": {"skor": 2, "kategori": "y", "ringkasan": {"kuat": [], "perlu": []}},
                            "paket": PAKET}, "lengkap": lengkap}, "Alfa")
    assert 'id="lp-h-perilaku">Perilaku belajar<' in isi


def test_kode_murid_tampil_di_laporan_bila_ada():
    data = {"awal": {"skor": 1, "kategori": "x", "ringkasan": {"kuat": [], "perlu": []}},
            "akhir": {"skor": 2, "kategori": "y", "ringkasan": {"kuat": [], "perlu": []}}, "paket": PAKET}
    assert "Kode murid: JM-K7P-4QX" in lp.kartu_html(data, "Alfa", "JM-K7P-4QX")
    assert "Kode murid" not in lp.kartu_html(data, "Alfa")


# --- Fase D mockup 28 Nov: grafik garis, legenda kategori, tanggal, cetak, penutup ----------------------

def _data_dua_cek():
    return {"awal": {"skor": 25, "kategori": "Perlu pendampingan", "ringkasan": {"kuat": [], "perlu": []},
                     "selesai_pada": "2026-11-14T02:00:00"},
            "akhir": {"skor": 60, "kategori": "Berkembang", "ringkasan": {"kuat": [], "perlu": []},
                      "selesai_pada": "2026-12-26T02:00:00"},
            "paket": {**PAKET, "jumlah": 8}}


def test_grafik_garis_svg_dan_baris_tanggal_tanpa_js():
    isi = lp.kartu_html(_data_dua_cek(), "Raka")
    assert 'class="lp-grafik"' in isi and "<polyline" in isi and "<circle" in isi
    assert 'aria-label="14 Nov skor 25; 26 Des skor 60"' in isi
    assert "Cek 14 Nov → cek ulang 26 Des · setelah 8 sesi" in isi
    assert "Riwayat skor" in isi and "Garis ini bertambah" in isi
    assert "bukan ujian menyeluruh atau tes psikologi" in isi


def test_grafik_memakai_seluruh_riwayat_bila_lengkap_ada():
    data = {**_data_dua_cek(), "lengkap": {"riwayat": [
        {"label": "Cek pertama", "skor": 25, "waktu": "2026-11-14T02:00:00"},
        {"label": "Cek ulang 1", "skor": 40, "waktu": "2026-12-01T02:00:00"},
        {"label": "Cek ulang 2", "skor": 60, "waktu": "2026-12-26T02:00:00"}], "aspek": None, "perilaku": None,
        "catatan": None}}
    isi = lp.kartu_html(data, "Raka")
    assert isi.count("<circle") == 3 and "14 Nov skor 25; 1 Des skor 40; 26 Des skor 60" in isi


def test_legenda_kategori_menghitung_awal_dan_akhir():
    baris = [{"materi": "A", "awal": 0, "akhir": 4, "total": 4, "dilatih": None, "status": "Sekarang dikuasai"},
             {"materi": "B", "awal": 2, "akhir": 2, "total": 4, "dilatih": None, "status": "Tetap"},
             {"materi": "C", "awal": 3, "akhir": 3, "total": 4, "dilatih": None, "status": "Tetap"},
             {"materi": "D", "awal": 1, "akhir": 0, "total": 4, "dilatih": None, "status": "Turun"},
             {"materi": "E", "awal": 0, "akhir": 1, "total": 4, "dilatih": None, "status": "Mulai terbentuk"}]
    isi = lp.kartu_html({**_data_dua_cek(), "per_materi": {"baris": baris, "berikutnya": "x"}}, "Raka")
    assert "Dikuasai <b>0 → 1</b>" in isi
    assert "Perlu diperkuat <b>3 → 3</b>" in isi
    assert "Belum dikuasai <b>2 → 1</b>" in isi


def test_tombol_cetak_memakai_skrip_cetak_yang_disetujui():
    isi = lp.kartu_html(_data_dua_cek(), "Raka")
    assert 'data-peta-cetak' in isi and "Unduh PDF" in isi
    assert lp.SKRIP_CETAK in isi and "<noscript>" in isi
    assert ".lp-cetak{display:none}" in isi
