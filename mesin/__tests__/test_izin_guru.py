"""Izin guru + guru pengganti (Fase 2 sisa mockup): aturan H-2, kepemilikan batal, dan sesi pengganti (Kritis).

Data sintetis (akun_ buatan, anak nomor urut). DB jadwal private dialihkan ke tmp_path lewat env.
"""
from __future__ import annotations

import sqlite3

import pytest

import guru_izin
import guru_izin_aturan
import guru_jadwal_baca as gb
import guru_pengganti
import jadwal_dasar as jd
import jadwal_store as js
import kelas_kit
import schema_jadwal
import schema_tagihan_catatan

ADMIN = "admin_sintetis"
GURU_A = "akun_" + "a" * 32
GURU_B = "akun_" + "b" * 32
GURU_C = "akun_" + "c" * 32
KINI = "2026-12-01T03:00:00"   # Selasa 1 Des 10.00 WIB


@pytest.fixture()
def priv(tmp_path, monkeypatch):
    path = tmp_path / "jadwal-private.db"
    monkeypatch.setenv("JADWAL_PRIVATE_DB", str(path))
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)
    return path


def test_izin_ditolak_bila_kurang_dari_h_minimal(priv):
    with pytest.raises(jd.JadwalTidakSah):
        guru_izin.ajukan(GURU_A, "2026-12-02", "Sakit", kini=KINI, hari_minimal=2)
    assert not priv.exists()
    assert guru_izin.ajukan(GURU_A, "2026-12-03", "Acara keluarga", kini=KINI, hari_minimal=2) >= 1


@pytest.mark.parametrize("alasan", ["", "   ", "x" * 201, None])
def test_alasan_wajib_dan_dibatasi(priv, alasan):
    with pytest.raises(jd.JadwalTidakSah):
        guru_izin.ajukan(GURU_A, "2026-12-05", alasan, kini=KINI)


def test_tanggal_sama_dua_kali_konflik_dan_batal_membuka_lagi(priv):
    pertama = guru_izin.ajukan(GURU_A, "2026-12-05", "Acara", kini=KINI)
    with pytest.raises(jd.JadwalKonflik):
        guru_izin.ajukan(GURU_A, "2026-12-05", "Acara lagi", kini=KINI)
    guru_izin.putus(pertama, guru_izin.PUTUSAN_BATAL, oleh=GURU_A, kini=KINI, guru_pemilik=GURU_A)
    assert guru_izin.ajukan(GURU_A, "2026-12-05", "Acara lagi", kini=KINI) > pertama


def test_guru_lain_tidak_bisa_membatalkan_tanpa_efek(priv):
    izin_id = guru_izin.ajukan(GURU_A, "2026-12-05", "Acara", kini=KINI)
    with pytest.raises(jd.JadwalTidakDitemukan):
        guru_izin.putus(izin_id, guru_izin.PUTUSAN_BATAL, oleh=GURU_B, kini=KINI, guru_pemilik=GURU_B)
    assert guru_izin.ambil(izin_id).status == guru_izin.STATUS_MENUNGGU


def test_guru_hanya_boleh_membatalkan_bukan_menyetujui(priv):
    izin_id = guru_izin.ajukan(GURU_A, "2026-12-05", "Acara", kini=KINI)
    with pytest.raises(jd.JadwalTidakSah):
        guru_izin.putus(izin_id, guru_izin.PUTUSAN_SETUJU, oleh=GURU_A, kini=KINI, guru_pemilik=GURU_A)


def test_izin_disetujui_masuk_hari_izin_kapasitas(priv):
    izin_id = guru_izin.ajukan(GURU_A, "2026-12-05", "Acara", kini=KINI)
    assert guru_izin.hari_izin("2026-12-01", "2026-12-31") == frozenset()
    guru_izin.putus(izin_id, guru_izin.PUTUSAN_SETUJU, oleh=ADMIN, kini=KINI)
    hari = guru_izin.hari_izin("2026-12-01", "2026-12-31")
    assert {(g, t.isoformat()) for g, t in hari} == {(GURU_A, "2026-12-05")}


def test_tabel_izin_append_only(priv):
    izin_id = guru_izin.ajukan(GURU_A, "2026-12-05", "Acara", kini=KINI)
    kon = sqlite3.connect(priv)
    try:
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute("UPDATE guru_izin SET tanggal='2026-12-06' WHERE id=?", (izin_id,))
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute("DELETE FROM guru_izin WHERE id=?", (izin_id,))
    finally:
        kon.close()


# --- sesi pengganti: kepemilikan ------------------------------------------------------------

@pytest.fixture()
def admin_db(tmp_path):
    path = kelas_kit.siapkan_db_kelas(tmp_path)
    schema_jadwal.migrasikan(path)
    schema_tagihan_catatan.migrasikan(path)
    with js.buka(path, tulis_data=True) as kon:
        tagihan = kelas_kit.lunas(kon, 1, "private", n=1)
        js.tempatkan(kon, ADMIN, tagihan.order_id, guru_id=GURU_A, tanggal="2026-11-23", jam="16:30",
                     sekarang=kelas_kit.SESUDAH_UPLOAD)
        pid = kon.execute("SELECT id FROM jadwal_pertemuan WHERE order_id=? AND ke=2", (tagihan.order_id,)).fetchone()[0]
    return path, pid


def _milik(path, guru, pid, kini="2026-11-26T12:00:00"):
    with js.buka(path) as kon:
        return guru_pengganti.pertemuan_milik(kon, guru, pid, kini)


def test_pengganti_mengambil_alih_satu_sesi_saja(priv, admin_db):
    path, pid = admin_db
    assert _milik(path, GURU_A, pid) is not None
    assert _milik(path, GURU_B, pid) is None
    guru_izin.tetapkan_pengganti(pid, izin_id=None, cara=guru_izin.CARA_PENGGANTI, guru_id=GURU_B, oleh=ADMIN,
                                 kini=KINI)
    assert _milik(path, GURU_B, pid)["id"] == pid
    assert _milik(path, GURU_A, pid) is None
    assert _milik(path, GURU_C, pid) is None
    assert _milik(path, GURU_B, pid + 1) is None        # sesi lain tetap milik guru asal
    assert _milik(path, GURU_A, pid + 1) is not None


def test_sakelar_izin_mati_kepemilikan_asal_berlaku(priv, admin_db, monkeypatch):
    path, pid = admin_db
    guru_izin.tetapkan_pengganti(pid, izin_id=None, cara=guru_izin.CARA_PENGGANTI, guru_id=GURU_B, oleh=ADMIN,
                                 kini=KINI)
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: False)
    assert _milik(path, GURU_B, pid) is None
    assert _milik(path, GURU_A, pid) is not None


def test_jadwal_guru_pengganti_dan_asal(priv, admin_db):
    path, pid = admin_db
    guru_izin.tetapkan_pengganti(pid, izin_id=None, cara=guru_izin.CARA_PENGGANTI, guru_id=GURU_B, oleh=ADMIN,
                                 kini=KINI)
    with js.buka(path) as kon:
        a = {p["id"] for p in guru_pengganti.pertemuan_mendatang(kon, GURU_A, "2026-11-20T00:00:00")}
        b = {p["id"] for p in guru_pengganti.pertemuan_mendatang(kon, GURU_B, "2026-11-20T00:00:00")}
        semua = {p["id"] for p in gb.pertemuan_mendatang(kon, GURU_A, "2026-11-20T00:00:00")}
    assert b == {pid}
    assert a == semua - {pid}


def test_jadwal_ulang_tidak_memberi_akses_siapa_pun(priv, admin_db):
    path, pid = admin_db
    guru_izin.tetapkan_pengganti(pid, izin_id=None, cara=guru_izin.CARA_JADWAL_ULANG, guru_id=None, oleh=ADMIN,
                                 kini=KINI)
    assert _milik(path, GURU_A, pid) is not None   # tetap milik guru asal sampai admin menggeser/membatalkan
    with pytest.raises(jd.JadwalTidakSah):
        guru_izin.tetapkan_pengganti(pid, izin_id=None, cara=guru_izin.CARA_JADWAL_ULANG, guru_id=GURU_B,
                                     oleh=ADMIN, kini=KINI)


def test_ganti_guru_admin_menautkan_tugas_ke_guru_baru_bukan_pengganti_izin(priv, admin_db):
    import guru_tugas_baca as tb
    path, pid = admin_db
    kini = "2026-11-21T00:00:00"
    with js.buka(path) as kon:
        assert tb.daftar_tertaut(kon, GURU_B, kini) == []
    guru_izin.tetapkan_pengganti(pid, izin_id=None, cara=guru_izin.CARA_PENGGANTI, guru_id=GURU_B, oleh=ADMIN,
                                 kini=KINI)
    with js.buka(path) as kon:
        assert tb.daftar_tertaut(kon, GURU_B, kini) == []          # pengganti izin: satu sesi, tanpa tugas
    guru_izin.tetapkan_banyak([pid + 1, pid + 2], cara=guru_izin.CARA_GANTI_GURU, guru_id=GURU_C, oleh=ADMIN, kini=KINI)
    with js.buka(path) as kon:
        baru = tb.daftar_tertaut(kon, GURU_C, kini)
        asal = tb.daftar_tertaut(kon, GURU_A, kini)
        assert len(baru) == 1 and tb.anak_tertaut(kon, GURU_C, baru[0]["order_id"], kini) == baru[0]["siswa_id"]
        assert [t["order_id"] for t in asal] == [baru[0]["order_id"]]   # guru penempatan tetap (tugas lama tetap bisa diperiksa)
        assert tb.daftar_tertaut(kon, GURU_B, kini) == []
