"""Pembaca metrik Bintang guru (KP-32): sumber izin, pengganti, dan lanjut paket; sumber mati/gagal = tidak tersedia."""
from __future__ import annotations

import sqlite3
from contextlib import closing

import pytest

import admin_store
import bintang_guru as B
import bintang_guru_baca as R
import guru_izin
import guru_izin_aturan
import guru_pengganti_tawar as tawar
import jadwal_store as js
import kelas_kit as kk
import schema_jadwal
from kelas_kit import db_kelas  # noqa: F401

GURU_A = "akun_" + "a" * 32
GURU_B = "akun_" + "b" * 32
ADMIN = "admin_sintetis_a"
KINI = "2026-12-20T03:00:00"          # 10.00 WIB, Desember 2026
SEBELUM = "2026-11-01T00:00:00"
GURU = (GURU_A, GURU_B)


@pytest.fixture()
def siap(db_kelas, tmp_path, monkeypatch):  # noqa: F811
    schema_jadwal.migrasikan(db_kelas)
    monkeypatch.setenv("JADWAL_PRIVATE_DB", str(tmp_path / "jadwal-private.db"))
    monkeypatch.setenv("GURU_PENGGANTI_DB", str(tmp_path / "guru-pengganti.db"))
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)
    monkeypatch.setattr(tawar, "aktif", lambda: True)
    return db_kelas


def _baca(db, kini=KINI, guru=GURU):
    return R.baca(guru, kini, path_admin=db)


def _izin(guru, tanggal, putusan="disetujui", jadwal_ulang=(), pengganti=()):
    nomor = guru_izin.ajukan(guru, tanggal, "alasan sintetis", kini=SEBELUM, hari_minimal=0)
    if putusan:
        guru_izin.putus(nomor, putusan, oleh=ADMIN, kini=SEBELUM)
    for pertemuan in jadwal_ulang:
        guru_izin.tetapkan_pengganti(pertemuan, izin_id=nomor, cara="jadwal_ulang", guru_id=None, oleh=ADMIN, kini=SEBELUM)
    for pertemuan in pengganti:
        guru_izin.tetapkan_pengganti(pertemuan, izin_id=nomor, cara="pengganti", guru_id=GURU_B, oleh=ADMIN, kini=SEBELUM)
    return nomor


# --- bulan ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("kini,label,awal_wib,akhir_wib,awal_utc,akhir_utc", [
    ("2026-12-02T18:00:00", "Desember 2026", "2026-12-01", "2026-12-31", "2026-11-30T17:00:00", "2026-12-31T17:00:00"),
    ("2026-12-31T17:00:00", "Januari 2027", "2027-01-01", "2027-01-31", "2026-12-31T17:00:00", "2027-01-31T17:00:00"),
    ("2026-11-30T16:59:59", "November 2026", "2026-11-01", "2026-11-30", "2026-10-31T17:00:00", "2026-11-30T17:00:00"),
    ("2028-02-10T00:00:00", "Februari 2028", "2028-02-01", "2028-02-29", "2028-01-31T17:00:00", "2028-02-29T17:00:00"),
])
def test_bulan_wib_memuat_waktu_baku(kini, label, awal_wib, akhir_wib, awal_utc, akhir_utc):
    bulan = R.bulan_dari(kini)
    assert (bulan.label, bulan.awal_wib, bulan.akhir_wib, bulan.awal_utc, bulan.akhir_utc) == (
        label, awal_wib, akhir_wib, awal_utc, akhir_utc)


def test_waktu_tak_sah_ditolak():
    with pytest.raises(ValueError):
        R.bulan_dari("kemarin")


# --- izin dan ganti jadwal ---------------------------------------------------------------------------------

def test_tanpa_data_apa_pun_izin_dan_pengganti_nol_lanjut_belum_ada(siap):
    hasil = _baca(siap)
    assert hasil.gagal == ()
    assert hasil.metrik[GURU_A] == B.Metrik(izin=0, ubah=0, pengganti=(0, 0), lanjut=(0, 0))
    assert not B.hitung(hasil.metrik[GURU_A]).tampil


def test_izin_disetujui_dalam_bulan_dihitung_per_guru(siap):
    _izin(GURU_A, "2026-12-22")
    _izin(GURU_A, "2026-12-29")
    _izin(GURU_B, "2026-12-23")
    hasil = _baca(siap).metrik
    assert (hasil[GURU_A].izin, hasil[GURU_B].izin) == (2, 1)


def test_izin_ditolak_menunggu_dibatalkan_dan_bulan_lain_tidak_dihitung(siap):
    _izin(GURU_A, "2026-12-22", putusan="ditolak")
    _izin(GURU_A, "2026-12-23", putusan=None)
    _izin(GURU_A, "2026-12-24", putusan="dibatalkan")
    _izin(GURU_A, "2027-01-05")
    _izin(GURU_A, "2026-11-30")
    assert _baca(siap).metrik[GURU_A].izin == 0


def test_batas_bulan_tanggal_pertama_dan_terakhir_ikut(siap):
    _izin(GURU_A, "2026-12-01")
    _izin(GURU_A, "2026-12-31")
    assert _baca(siap).metrik[GURU_A].izin == 2


def test_ubah_hanya_izin_yang_penanganan_terbarunya_jadwal_ulang(siap):
    _izin(GURU_A, "2026-12-22", jadwal_ulang=(101,))
    _izin(GURU_A, "2026-12-23", pengganti=(102,))
    _izin(GURU_A, "2026-12-24")
    hasil = _baca(siap).metrik[GURU_A]
    assert (hasil.izin, hasil.ubah) == (3, 1)


def test_satu_izin_dua_pertemuan_jadwal_ulang_dihitung_sekali(siap):
    _izin(GURU_A, "2026-12-22", jadwal_ulang=(101, 102))
    assert _baca(siap).metrik[GURU_A].ubah == 1


def test_jadwal_ulang_yang_kemudian_diganti_pengganti_tidak_dihitung(siap):
    nomor = _izin(GURU_A, "2026-12-22", jadwal_ulang=(101,))
    guru_izin.tetapkan_pengganti(101, izin_id=nomor, cara="pengganti", guru_id=GURU_B, oleh=ADMIN, kini=SEBELUM)
    assert _baca(siap).metrik[GURU_A].ubah == 0


def test_ganti_guru_admin_bukan_ubah_milik_guru(siap):
    guru_izin.tetapkan_pengganti(101, izin_id=None, cara="ganti_guru", guru_id=GURU_B, oleh=ADMIN, kini=SEBELUM)
    _izin(GURU_A, "2026-12-22")
    assert _baca(siap).metrik[GURU_A].ubah == 0


def test_izin_milik_guru_di_luar_daftar_tidak_masuk_hasil(siap):
    _izin(GURU_A, "2026-12-22")
    assert set(_baca(siap, guru=(GURU_B,)).metrik) == {GURU_B}


def test_fitur_izin_mati_izin_tidak_tersedia_bukan_nol(siap, monkeypatch):
    _izin(GURU_A, "2026-12-22")
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: False)
    hasil = _baca(siap)
    assert (hasil.metrik[GURU_A].izin, hasil.metrik[GURU_A].ubah) == (None, None)
    assert hasil.gagal == ()


def test_berkas_izin_rusak_izin_tidak_tersedia_dan_dicatat(siap, tmp_path):
    (tmp_path / "jadwal-private.db").write_bytes(b"bukan sqlite " * 50)
    hasil = _baca(siap)
    # Berkas yang sama memuat riwayat ganti guru, jadi pemegang murid (metrik lanjut) juga tidak bisa dipastikan.
    assert hasil.gagal == (R.SUMBER_IZIN, R.SUMBER_LANJUT)
    assert hasil.metrik[GURU_A].izin is None and hasil.metrik[GURU_A].lanjut is None
    assert hasil.metrik[GURU_A].pengganti == (0, 0)


# --- mau jadi pengganti ----------------------------------------------------------------------------------

def _tawar(guru, terima=None, *, kini="2026-12-10T03:00:00", pertemuan=1):
    nomor = tawar.tawarkan(pertemuan, None, GURU_B if guru == GURU_A else GURU_A, guru, ADMIN, kini)
    if terima is not None:
        tawar.respons_guru(nomor, guru, terima, kini)
    return nomor


def test_tawaran_diterima_dan_ditolak_dihitung_per_guru(siap):
    _tawar(GURU_A, True, pertemuan=1)
    _tawar(GURU_A, False, pertemuan=2)
    _tawar(GURU_A, True, pertemuan=3)
    _tawar(GURU_B, False, pertemuan=4)
    hasil = _baca(siap).metrik
    assert hasil[GURU_A].pengganti == (2, 3) and hasil[GURU_B].pengganti == (0, 1)


def test_tawaran_belum_dijawab_tidak_dihitung_sebagai_penolakan(siap):
    _tawar(GURU_A, None)
    assert _baca(siap).metrik[GURU_A].pengganti == (0, 0)


def test_tawaran_diterima_lalu_dibatalkan_admin_tetap_diterima(siap):
    nomor = _tawar(GURU_A, True)
    tawar.batalkan_admin(nomor, ADMIN, "2026-12-11T03:00:00")
    assert _baca(siap).metrik[GURU_A].pengganti == (1, 1)


def test_tawaran_dibatalkan_sebelum_dijawab_tidak_dihitung(siap):
    nomor = _tawar(GURU_A, None)
    tawar.batalkan_admin(nomor, ADMIN, "2026-12-11T03:00:00")
    assert _baca(siap).metrik[GURU_A].pengganti == (0, 0)


def test_tawaran_bulan_lain_tidak_dihitung(siap):
    _tawar(GURU_A, False, kini="2026-11-29T03:00:00")
    _tawar(GURU_A, True, kini="2026-12-31T17:30:00", pertemuan=2)       # 1 Jan 2027 WIB
    assert _baca(siap).metrik[GURU_A].pengganti == (0, 0)


def test_sakelar_pengganti_mati_tidak_tersedia(siap, monkeypatch):
    _tawar(GURU_A, True)
    monkeypatch.setattr(tawar, "aktif", lambda: False)
    assert _baca(siap).metrik[GURU_A].pengganti is None


def test_berkas_tawaran_rusak_tidak_tersedia_dan_dicatat(siap, tmp_path):
    (tmp_path / "guru-pengganti.db").write_bytes(b"bukan sqlite " * 50)
    hasil = _baca(siap)
    assert hasil.gagal == (R.SUMBER_PENGGANTI,) and hasil.metrik[GURU_A].pengganti is None


# --- murid lanjut paket ------------------------------------------------------------------------------------

def _akses(db, n, siswa, paket, mulai, berakhir, guru=GURU_A, kelompok_guru=None):
    with js.buka(db, tulis_data=True) as kon:
        ada = kon.execute("SELECT 1 FROM jadwal_penempatan p JOIN kelas_order o ON o.id=p.order_id WHERE o.siswa_id=?",
                          (siswa,)).fetchone()
        kelompok = None
        if kelompok_guru and ada is None:
            kelompok = js.buat_kelompok(kon, ADMIN, nama="Mini %d" % n, lokasi="https://zoom.us/j/123456789",
                                        guru_id=kelompok_guru, kuota=5, tanggal="2026-12-25", jam="09:00", sekarang=kk.KINI)
        oid = kk.sisip_order(kon, n, siswa=siswa, paket=paket)
        kk.sisip_tagihan(kon, oid)
        verifikasi = kk.sisip_verifikasi(kon, oid, kk.sisip_bukti(kon, oid, n))
        kon.execute("INSERT INTO kelas_akses(order_id,siswa_id,verifikasi_id,mulai,berakhir,dibuat) VALUES(?,?,?,?,?,?)",
                    (oid, siswa, verifikasi, mulai, berakhir, mulai))
        if ada is None:                          # satu penempatan per anak; order perpanjangan tidak ditempatkan ulang
            kon.execute("INSERT INTO jadwal_penempatan(order_id,kelompok_id,guru_id,lokasi,dibuat,diubah,dibuat_oleh,"
                        "diubah_oleh) VALUES(?,?,?,?,?,?,?,?)",
                        (oid, kelompok, None if kelompok else guru, None if kelompok else "https://zoom.us/j/123456789",
                         mulai, mulai, ADMIN, ADMIN))
        kon.commit()
    return oid


def test_paket_berakhir_bulan_ini_dengan_lanjut_dihitung(siap):
    _akses(siap, 1, 1, "private", "2026-11-10T03:00:00", "2026-12-10T03:00:00")
    _akses(siap, 2, 1, "private", "2026-12-12T03:00:00", "2027-01-12T03:00:00")        # mulai 2 hari sesudahnya
    assert _baca(siap).metrik[GURU_A].lanjut == (1, 1)


def test_tidak_lanjut_dan_jendela_sudah_lewat_dihitung_gagal(siap):
    _akses(siap, 1, 1, "private", "2026-11-10T03:00:00", "2026-12-10T03:00:00")        # tidak ada lanjutan
    assert _baca(siap).metrik[GURU_A].lanjut == (0, 1)


def test_tidak_lanjut_tapi_jendela_tujuh_hari_belum_lewat_belum_dinilai(siap):
    _akses(siap, 1, 1, "private", "2026-11-15T03:00:00", "2026-12-15T03:00:00")        # berakhir 5 hari lalu
    assert _baca(siap).metrik[GURU_A].lanjut == (0, 0)


def test_batas_tepat_tujuh_hari_sudah_dinilai(siap):
    _akses(siap, 1, 1, "private", "2026-11-13T03:00:00", "2026-12-13T03:00:00")        # tepat 7 hari lalu
    assert _baca(siap).metrik[GURU_A].lanjut == (0, 1)


def test_lanjutan_yang_mulai_lebih_dari_tujuh_hari_kemudian_bukan_lanjut(siap):
    _akses(siap, 1, 1, "private", "2026-11-10T03:00:00", "2026-12-01T03:00:00")
    _akses(siap, 2, 1, "private", "2026-12-09T03:00:00", "2027-01-09T03:00:00")        # 8 hari sesudah berakhir
    assert _baca(siap).metrik[GURU_A].lanjut == (0, 1)


def test_batas_mulai_tepat_tujuh_hari_masih_lanjut(siap):
    _akses(siap, 1, 1, "private", "2026-11-10T03:00:00", "2026-12-01T03:00:00")
    _akses(siap, 2, 1, "private", "2026-12-08T03:00:00", "2027-01-08T03:00:00")
    assert _baca(siap).metrik[GURU_A].lanjut == (1, 1)


def test_paket_lain_bersamaan_bukan_perpanjangan(siap):
    _akses(siap, 1, 1, "private", "2026-11-10T03:00:00", "2026-12-01T03:00:00")
    _akses(siap, 2, 1, "mini", "2026-11-20T03:00:00", "2027-01-20T03:00:00")
    assert _baca(siap).metrik[GURU_A].lanjut == (0, 1)


def test_anak_lain_tidak_dihitung_lanjut(siap):
    _akses(siap, 1, 1, "private", "2026-11-10T03:00:00", "2026-12-01T03:00:00")
    _akses(siap, 2, 2, "private", "2026-12-02T03:00:00", "2027-01-02T03:00:00")
    assert _baca(siap).metrik[GURU_A].lanjut == (0, 1)


def test_paket_berakhir_di_luar_bulan_atau_di_masa_depan_tidak_masuk_kohort(siap):
    _akses(siap, 1, 1, "private", "2026-10-01T03:00:00", "2026-11-30T16:59:00")        # 30 Nov WIB, November
    _akses(siap, 2, 2, "private", "2026-12-10T03:00:00", "2026-12-28T03:00:00")        # belum berakhir
    assert _baca(siap).metrik[GURU_A].lanjut == (0, 0)


def test_guru_mini_adalah_guru_kelompok(siap):
    _akses(siap, 1, 1, "mini", "2026-11-10T03:00:00", "2026-12-01T03:00:00", kelompok_guru=GURU_B)
    hasil = _baca(siap).metrik
    assert hasil[GURU_B].lanjut == (0, 1) and hasil[GURU_A].lanjut == (0, 0)


def test_penempatan_order_lama_dihapus_saat_perpanjangan_guru_tetap_terbaca_dari_anak(siap):
    _akses(siap, 1, 1, "private", "2026-11-10T03:00:00", "2026-12-01T03:00:00", guru=GURU_A)
    _akses(siap, 2, 1, "private", "2026-12-03T03:00:00", "2027-01-03T03:00:00")
    with js.buka(siap, tulis_data=True) as kon:       # meniru pensiun penempatan lama (jadwal_store)
        kon.execute("DELETE FROM jadwal_penempatan WHERE order_id=?", (kk.kor(1),))
        kon.execute("INSERT INTO jadwal_penempatan(order_id,kelompok_id,guru_id,lokasi,dibuat,diubah,dibuat_oleh,"
                    "diubah_oleh) VALUES(?,NULL,?,?,?,?,?,?)", (kk.kor(2), GURU_A, "https://zoom.us/j/123456789",
                                                                 KINI, KINI, ADMIN, ADMIN))
        kon.commit()
    assert _baca(siap).metrik[GURU_A].lanjut == (1, 1)


def test_kohort_dipisah_per_guru(siap):
    _akses(siap, 1, 1, "private", "2026-11-10T03:00:00", "2026-12-01T03:00:00", guru=GURU_A)
    _akses(siap, 2, 1, "private", "2026-12-03T03:00:00", "2027-01-03T03:00:00", guru=GURU_A)
    _akses(siap, 3, 2, "private", "2026-11-10T03:00:00", "2026-12-01T03:00:00", guru=GURU_B)
    hasil = _baca(siap).metrik
    assert (hasil[GURU_A].lanjut, hasil[GURU_B].lanjut) == ((1, 1), (0, 1))


def test_db_admin_belum_dipasang_lanjut_tidak_tersedia(tmp_path, monkeypatch):
    monkeypatch.setenv("JADWAL_PRIVATE_DB", str(tmp_path / "jadwal-private.db"))
    monkeypatch.setenv("GURU_PENGGANTI_DB", str(tmp_path / "guru-pengganti.db"))
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)
    monkeypatch.setattr(tawar, "aktif", lambda: True)
    hasil = R.baca(GURU, KINI, path_admin=str(tmp_path / "tidak-ada.db"))
    assert R.SUMBER_LANJUT in hasil.gagal and hasil.metrik[GURU_A].lanjut is None


# --- gabungan dan baca-saja ----------------------------------------------------------------------------------

def test_bintang_dari_tiga_sumber_tampil_dan_hadir_lapor_keluhan_tidak_pernah_terisi(siap):
    _akses(siap, 1, 1, "private", "2026-11-10T03:00:00", "2026-12-01T03:00:00")
    _akses(siap, 2, 1, "private", "2026-12-03T03:00:00", "2027-01-03T03:00:00")
    _tawar(GURU_A, True)
    hasil = _baca(siap).metrik[GURU_A]
    assert (hasil.hadir, hasil.lapor, hasil.keluhan) == (None, None, None)
    bintang = B.hitung(hasil)
    assert bintang.tampil and bintang.nilai == 5.0 and bintang.belum == (B.HADIR, B.KELUHAN, B.LAPOR)


def test_pembacaan_tidak_menulis_berkas_mana_pun(siap, tmp_path):
    _izin(GURU_A, "2026-12-22", jadwal_ulang=(101,))
    _tawar(GURU_A, True)
    _akses(siap, 1, 1, "private", "2026-11-10T03:00:00", "2026-12-01T03:00:00")
    berkas = [tmp_path / "jadwal-private.db", tmp_path / "guru-pengganti.db"]
    sebelum = [b.read_bytes() for b in berkas]
    with closing(sqlite3.connect(str(siap))) as kon:
        baris_sebelum = {t: kon.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0]
                         for t in ("kelas_order", "kelas_akses", "jadwal_penempatan")}
    _baca(siap)
    assert [b.read_bytes() for b in berkas] == sebelum
    with closing(sqlite3.connect(str(siap))) as kon:
        assert baris_sebelum == {t: kon.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in baris_sebelum}
