"""Cek ulang gratis setelah paket + Laporan Perkembangan (Fase 2). Data sintetis, DB temp."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path

import pytest

import cek_ulang
import cek_ulang_aturan
import database
import domain_clock
import funnel_flag
import guru_catatan_dasar as catatan
import guru_tugas_aturan as aturan
import guru_tugas_dasar as dasar
import laporan_perkembangan as lp
import learning_profile
import paket_belajar_gate
import perjalanan_les_kartu as pk
import pesanan_alur
import student_http
from http_test_kit import SANDI_MURID, ServerUji

ORDER = "kor_" + "1" * 32
ORDER_2 = "kor_" + "2" * 32
AKUN = "akun_" + "b" * 32
KINI = "2026-12-31T00:00:00"
PAKET = {"hadir": 8, "jumlah": 8, "tugas": 2, "tugas_terkirim": 2, "bintang": 5, "lencana": ["rajin"],
         "topik": ["Pecahan"]}


@pytest.fixture(autouse=True)
def berkas_sintetis(tmp_path, monkeypatch):
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-tugas.db"))
    monkeypatch.setenv(catatan.ENV_DB, str(tmp_path / "guru-catatan.db"))
    monkeypatch.setattr(domain_clock, "hari_wib", lambda: date(2026, 12, 31))


@pytest.fixture()
def db(tmp_path):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    return jalur


def _anak(kon, nama="Anak Alfa", *, pembanding=True):
    s = database.tambah_siswa(kon, nama, tingkat="P4", pemilik="guru")
    learning_profile.simpan_kelas(kon, s, 4, revisi=0, pemilik="guru")
    if pembanding:
        kon.execute("INSERT INTO cek_gratis (siswa_id, id_akun, sesi_id, setuju_pada, versi_notice, dibuat, selesai_pada, "
                    "skor, kategori, ringkasan, jumlah_soal) VALUES (?, ?, NULL, ?, 'v', ?, ?, 50, 'Perlu penguatan', ?, 15)",
                    (s, AKUN, "2026-11-01T00:00:00", "2026-11-01T00:00:00", "2026-11-01T01:00:00",
                     json.dumps({"kuat": ["Penjumlahan"], "perlu": ["Pecahan", "Pengukuran"]})))
    return s


def _jawab_semua_lalu_kumpul(kon, sesi_id, *, benar=True):
    for b in database.isi_sesi(kon, sesi_id):
        kon.execute("INSERT OR REPLACE INTO jawaban (sesi_soal_id, jawaban) VALUES (?, ?)",
                    (b["sesi_soal_id"], b["kunci"] if benar else "zzz"))
    database.tandai_selesai(kon, sesi_id)


def _hash(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# --- domain -----------------------------------------------------------------------------------

def test_tanpa_pembanding_ditolak_tanpa_tulis(db):
    with database.buka(db) as kon:
        s = _anak(kon, pembanding=False)
        jumlah_sesi = kon.execute("SELECT COUNT(*) FROM sesi").fetchone()[0]
        with pytest.raises(cek_ulang.CekUlangDitolak):
            cek_ulang.mulai(kon, s, ORDER, PAKET, KINI, seed=5)
        assert not cek_ulang.ada(kon) and kon.execute("SELECT COUNT(*) FROM sesi").fetchone()[0] == jumlah_sesi
        with pytest.raises(cek_ulang.CekUlangDitolak):
            cek_ulang.mulai(kon, s, "ord_x", PAKET, KINI)


def test_satu_cek_ulang_per_paket_dan_idempoten(db):
    with database.buka(db) as kon:
        s = _anak(kon)
        satu = cek_ulang.mulai(kon, s, ORDER, PAKET, KINI, seed=5)
        lagi = cek_ulang.mulai(kon, s, ORDER, PAKET, KINI, seed=6)
        assert satu["baru"] and not lagi["baru"] and lagi["sesi_id"] == satu["sesi_id"]
        assert cek_ulang.status(kon, s, ORDER) == cek_ulang.BERJALAN
        kedua = cek_ulang.mulai(kon, s, ORDER_2, PAKET, KINI, seed=7)
        assert kedua["baru"] and kedua["sesi_id"] != satu["sesi_id"]
        assert kon.execute("SELECT COUNT(*) FROM cek_ulang WHERE siswa_id=?", (s,)).fetchone()[0] == 2
        sesi = kon.execute("SELECT tujuan, format_jawaban FROM sesi WHERE id=?", (satu["sesi_id"],)).fetchone()
        assert tuple(sesi) == ("bebas", "pilihan_ganda")
        with pytest.raises(ValueError):
            cek_ulang.mulai(kon, s, "kor_" + "3" * 32, {"hadir": 1}, KINI)


def test_dinilai_setelah_dikumpulkan_dan_laporan_membandingkan(db):
    with database.buka(db) as kon:
        s = _anak(kon)
        sesi = cek_ulang.mulai(kon, s, ORDER, PAKET, KINI, seed=5)["sesi_id"]
        assert not cek_ulang.selesaikan_jika_siap(kon, s) and cek_ulang.laporan(kon, s) is None
        _jawab_semua_lalu_kumpul(kon, sesi)
        assert cek_ulang.selesaikan_jika_siap(kon, s)
        assert not cek_ulang.selesaikan_jika_siap(kon, s)
        data = cek_ulang.laporan(kon, s)
        assert cek_ulang.status(kon, s, ORDER) == cek_ulang.SELESAI
        assert cek_ulang.sesi_cek_ulang(kon, s) == frozenset({sesi})
    assert data["awal"]["skor"] == 50 and data["akhir"]["skor"] == 100 and data["paket"] == PAKET
    isi = lp.kartu_html(data, "Alfa <b>")
    assert "Laporan Perkembangan" in isi and "Naik 50 poin" in isi and "Alfa &lt;b&gt;" in isi
    assert "Jagoan Rajin" in isi and "Pecahan" in isi and "kunci" not in isi.lower()


def test_kelompok_materi_dan_selisih():
    awal = {"kuat": ["A"], "perlu": ["B", "C"]}
    akhir = {"kuat": ["A", "B"], "perlu": ["C"]}
    assert lp.kelompok_materi(awal, akhir) == {"naik": ["B"], "masih": ["C"], "kuat": ["A"]}
    assert lp.teks_selisih(70, 60).startswith("Turun 10") and lp.teks_selisih(5, 5).startswith("Sama")
    assert lp.kartu_html(None, "x") == ""


def test_penghapusan_keluarga_membuang_cek_ulang(db):
    import family_deletion
    with database.buka(db) as kon:
        s = _anak(kon)
        cek_ulang.mulai(kon, s, ORDER, PAKET, KINI, seed=5)
    family_deletion._ubah_belajar(db, "guru", "akun_" + "d" * 32, "pseudonim-uji")
    with database.buka(db) as kon:
        assert kon.execute("SELECT COUNT(*) FROM cek_ulang").fetchone()[0] == 0


def test_halaman_orang_tua_tautan_baca_saja_tidak_menilai(db, monkeypatch):
    import orang_tua_http
    monkeypatch.setattr(cek_ulang_aturan, "CEK_ULANG_AKTIF", True)
    monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", True)
    monkeypatch.setattr(paket_belajar_gate, "aktif", lambda: True)
    monkeypatch.setattr(funnel_flag, "funnel_aktif", lambda: True)
    with database.buka(db) as kon:
        s = _anak(kon)
        sesi = cek_ulang.mulai(kon, s, ORDER, PAKET, KINI, seed=5)["sesi_id"]
        _jawab_semua_lalu_kumpul(kon, sesi)
    sebelum = _hash(db)
    with database.buka(db) as kon:
        assert orang_tua_http._perkembangan(kon, orang_tua_http.konteks_tautan(AKUN, s), True) is None
    assert _hash(db) == sebelum
    with database.buka(db) as kon:
        data = orang_tua_http._perkembangan(kon, orang_tua_http.konteks_tautan(AKUN, s), False)
    assert data["akhir"]["skor"] == 100
    monkeypatch.setattr(cek_ulang_aturan, "CEK_ULANG_AKTIF", False)
    with database.buka(db) as kon:
        assert orang_tua_http._perkembangan(kon, orang_tua_http.konteks_tautan(AKUN, s), False) is None


# --- HTTP murid -------------------------------------------------------------------------------

def _titik(selesai=True):
    return [{"ke": k, "mulai": f"2026-12-{k + 1:02d}T09:00:00", "menit": 90, "sudah_mulai": selesai or k < 8,
             "hadir": "hadir", "topik": "Pecahan" if k == 1 else None} for k in range(1, 9)]


def _server(tmp_path, monkeypatch, *, gerbang=True, selesai=True):
    import share_http
    monkeypatch.setattr(cek_ulang_aturan, "CEK_ULANG_AKTIF", gerbang)
    monkeypatch.setattr(funnel_flag, "funnel_aktif", lambda: True)
    monkeypatch.setattr(share_http, "funnel_aktif", lambda: True)   # diimpor dengan from-import
    monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", True)
    monkeypatch.setattr(paket_belajar_gate, "aktif", lambda: True)
    monkeypatch.setattr(pesanan_alur, "waktu_sekarang", lambda: KINI)
    monkeypatch.setattr(student_http, "_id_akun", lambda pengguna: AKUN)
    monkeypatch.setattr(pk, "paket_anak", lambda a, s, k: {"order_id": ORDER, "id_awal": ORDER, "titik": _titik(selesai)})
    return ServerUji(tmp_path, monkeypatch)


def _minta(server, jalur, data=None):
    return server.minta(jalur, auth=("feby", SANDI_MURID), data=data)


def _siapkan(server, *, pembanding=True):
    with server.buka() as kon:
        return _anak(kon, "feby", pembanding=pembanding)


def _jumlah_cek_ulang(server):
    with server.buka() as kon:
        return kon.execute("SELECT COUNT(*) FROM cek_ulang").fetchone()[0] if cek_ulang.ada(kon) else 0


def test_gerbang_mati_rute_404_identik_tanpa_tombol_dan_tanpa_tulis(tmp_path, monkeypatch):
    server = _server(tmp_path, monkeypatch, gerbang=False)
    try:
        _siapkan(server)
        acuan = _minta(server, "/murid/tidak-ada")
        get = _minta(server, "/murid/cek-ulang")
        post = _minta(server, "/murid/cek-ulang/mulai", data={})
        acuan_post = _minta(server, "/murid/tidak-ada-post", data={})
        paket = _minta(server, "/murid/paket-selesai")
        jumlah = _jumlah_cek_ulang(server)
    finally:
        server.berhenti()
    assert get[0] == acuan[0] == 404 and get[1] == acuan[1]
    assert post[0] == acuan_post[0] and post[1] == acuan_post[1]
    assert paket[0] == 200 and "cek-ulang" not in paket[1] and jumlah == 0


def test_mulai_cek_ulang_mengalihkan_ke_layar_cek_dan_satu_per_paket(tmp_path, monkeypatch):
    server = _server(tmp_path, monkeypatch)
    try:
        _siapkan(server)
        paket = _minta(server, "/murid/paket-selesai")
        ajakan = _minta(server, "/murid/cek-ulang")
        satu = _minta(server, "/murid/cek-ulang/mulai", data={})
        dua = _minta(server, "/murid/cek-ulang/mulai", data={})
        lanjut = _minta(server, "/murid/cek-ulang")
        jumlah = _jumlah_cek_ulang(server)
        isian = _minta(server, "/murid/cek-ulang/mulai", data={"x": "1"})
        jumlah_setelah_isian = _jumlah_cek_ulang(server)
    finally:
        server.berhenti()
    assert "/murid/cek-ulang" in paket[1] and "Ikut cek kemampuan ulang" in paket[1]
    assert "Ayo mulai!" in satu[1] and "Aku si Jago" in satu[1]     # layar cek anak yang sama dengan cek gratis
    assert ajakan[0] == 200 and "Mulai cek ulang" in ajakan[1]
    assert "Soalnya mirip, angkanya baru." in ajakan[1] and "Kerjakan sendiri tanpa bantuan, supaya hasilnya jujur." in ajakan[1]
    assert re.search(r"\d+ soal · sekitar \d+ menit", ajakan[1]) and "Cek pertama " in ajakan[1]
    assert "Soalnya mirip cek pertamamu" not in ajakan[1] and "Jawab sebisamu" not in ajakan[1]
    assert jumlah == 1 and "Lanjutkan cek ulang" in lanjut[1]
    assert isian[0] == 400 and jumlah_setelah_isian == 1
    assert satu[0] != 404 and dua[0] != 404


def test_paket_belum_selesai_atau_tanpa_pembanding_404_tanpa_tulis(tmp_path, monkeypatch):
    server = _server(tmp_path, monkeypatch, selesai=False)
    try:
        _siapkan(server)
        acuan = _minta(server, "/murid/tidak-ada")
        get = _minta(server, "/murid/cek-ulang")
        post = _minta(server, "/murid/cek-ulang/mulai", data={})
        jumlah = _jumlah_cek_ulang(server)
    finally:
        server.berhenti()
    assert get[0] == post[0] == 404 and get[1] == post[1] == acuan[1] and jumlah == 0


def test_tanpa_cek_pertama_berskor_404(tmp_path, monkeypatch):
    server = _server(tmp_path, monkeypatch)
    try:
        _siapkan(server, pembanding=False)
        get = _minta(server, "/murid/cek-ulang")
        post = _minta(server, "/murid/cek-ulang/mulai", data={})
        paket = _minta(server, "/murid/paket-selesai")
        jumlah = _jumlah_cek_ulang(server)
    finally:
        server.berhenti()
    assert get[0] == post[0] == 404 and jumlah == 0 and "cek-ulang" not in paket[1]


def test_layar_cek_anak_dipakai_dan_kumpul_langsung_menilai_tanpa_skor_di_sisi_anak(db, monkeypatch):
    import cek_anak_http
    with database.buka(db) as kon:
        s = _anak(kon)
        sesi = cek_ulang.mulai(kon, s, ORDER, PAKET, KINI, seed=5)["sesi_id"]
        monkeypatch.setattr(cek_ulang_aturan, "CEK_ULANG_AKTIF", False)
        assert not cek_anak_http.adalah_sesi_cek(kon, sesi)         # gerbang mati: jalur lama
        monkeypatch.setattr(cek_ulang_aturan, "CEK_ULANG_AKTIF", True)
        monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", True)
        monkeypatch.setattr(paket_belajar_gate, "aktif", lambda: True)
        monkeypatch.setattr(funnel_flag, "funnel_aktif", lambda: True)
        assert cek_anak_http.adalah_sesi_cek(kon, sesi)
        _jawab_semua_lalu_kumpul(kon, sesi)
        cek_anak_http._nilai_cek_saat_kumpul(kon, sesi)
        assert cek_ulang.laporan(kon, s)["akhir"]["skor"] == 100
    from cek_ulang_http import _halaman_status
    selesai = _halaman_status(cek_ulang.SELESAI).decode().split("<main", 1)[1]
    assert "Cek ulang selesai" in selesai and "100" not in selesai and "skor" not in selesai.lower()


def test_perkiraan_menit_dari_jumlah_soal_dan_ajakan_tanpa_info_tidak_menebak():
    import cek_ulang_http as h
    assert h._perkiraan_menit(20) == 30 and h._perkiraan_menit(15) == 25
    kosong = h._halaman_status(cek_ulang.BELUM, {}).decode().split("<main", 1)[1]
    assert "Mulai cek ulang" in kosong and "soal · sekitar" not in kosong and "Cek pertama" not in kosong
    penuh = h._halaman_status(cek_ulang.BELUM, {"jumlah": 20, "menit": 30, "pertama": "5 Okt"}).decode()
    assert "20 soal · sekitar 30 menit" in penuh and "Cek pertama 5 Okt" in penuh
