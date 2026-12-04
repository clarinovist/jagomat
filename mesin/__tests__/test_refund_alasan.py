"""Alasan refund tulis sendiri (K5b): normalisasi, domain `catat_refund`, skema `refund_alasan`, baca untuk detail admin.

DB admin sintetis (pesanan + transfer + purna + refund_*) dari `purna_kit`; tanpa data nyata. Sasaran mutation di
test_refund_alasan_mutation.py.
"""
from __future__ import annotations

import sqlite3

import pytest

import pesanan
import pesanan_admin_order as po
import pesanan_dasar as d
import pesanan_refund_alasan as ra
import pesanan_transfer as tf
import schema_pesanan
import schema_purna
import schema_refund
import schema_transfer
from purna_kit import (PELAKU, SEKARANG, hitung, operasi, order_qris_lunas, order_transfer_lunas,  # noqa: F401
                       siapkan_db_purna)
from transfer_kit import siapkan_db_transfer

SESUDAH = "2026-11-19T10:00:00"
TEKS = "Kelas dibatalkan karena jadwal guru bentrok"


@pytest.fixture
def db(tmp_path):
    path = siapkan_db_purna(tmp_path)
    schema_refund.migrasikan(path)
    return path


@pytest.fixture
def kon(db):
    with pesanan.buka(db, tulis_data=True) as koneksi:
        yield koneksi


@pytest.fixture
def kon_tanpa_refund(tmp_path):
    with pesanan.buka(siapkan_db_purna(tmp_path), tulis_data=True) as koneksi:
        yield koneksi


def refund(kon, oid, kode="lainnya", keterangan=None, n=2):
    return pesanan.catat_refund(kon, oid, operasi(n), PELAKU, kode, SESUDAH, keterangan=keterangan)


def alasan(kon):
    return [tuple(r) for r in kon.execute("SELECT operasi_id,order_id,teks FROM refund_alasan ORDER BY rowid")]


def jumlah_refund(kon):
    return hitung(kon, "pesanan_refund") + hitung(kon, "transfer_refund")


# --- normalisasi ------------------------------------------------------------------------

def test_normalisasi_merapatkan_spasi_dan_menerima_batas_panjang():
    assert ra.normalisasi("  Kelas   dibatalkan\n guru  ") == "Kelas dibatalkan guru"
    assert ra.normalisasi("abc") == "abc"
    assert ra.normalisasi("a" * ra.TEKS_MAKS) == "a" * ra.TEKS_MAKS
    assert ra.normalisasi("Deposit Rp49.000 dikembalikan, order 2026") == "Deposit Rp49.000 dikembalikan, order 2026"


@pytest.mark.parametrize("teks", [None, 7, "", "   ", "ab", " a \n ", "a" * (ra.TEKS_MAKS + 1)])
def test_normalisasi_menolak_bukan_teks_atau_panjang_di_luar_batas(teks):
    with pytest.raises(ra.AlasanTidakSah):
        ra.normalisasi(teks)


@pytest.mark.parametrize("teks", ["hubungi ortu@contoh.id ya", "Kontak: 081234567890", "wa +62 812-3456-7890",
                                  "nomor 62 812 3456 789 minta", "telp 0812.3456.7890"])
def test_normalisasi_menolak_email_dan_nomor_hp(teks):
    with pytest.raises(ra.AlasanTidakSah, match="kontak"):
        ra.normalisasi(teks)


def test_normalisasi_menolak_karakter_kontrol():
    with pytest.raises(ra.AlasanTidakSah, match="kontrol"):
        ra.normalisasi("alasan\x00 sah")


# --- domain catat_refund ------------------------------------------------------------------

@pytest.mark.parametrize("buat_order", [order_qris_lunas, order_transfer_lunas], ids=["qris", "transfer"])
def test_lainnya_dengan_teks_menulis_refund_dan_alasan_di_transaksi_yang_sama(kon, buat_order):
    oid = buat_order(kon, 1)
    hasil = refund(kon, oid, keterangan="  " + TEKS + "  ")
    assert hasil["baru"] is True and hasil["status"] == d.STATUS_DIREFUND
    assert alasan(kon) == [(operasi(2), oid, TEKS)]
    assert jumlah_refund(kon) == 1 and not kon.in_transaction


def test_lainnya_tanpa_teks_ditolak_tanpa_tulis(kon):
    oid = order_qris_lunas(kon, 1)
    with pytest.raises(ra.AlasanTidakSah):
        refund(kon, oid, keterangan=None)
    assert jumlah_refund(kon) == 0 and alasan(kon) == []


def test_kode_lain_dengan_teks_ditolak_tanpa_tulis(kon):
    oid = order_qris_lunas(kon, 1)
    with pytest.raises(ra.AlasanTidakSah, match="hanya untuk kode lainnya"):
        refund(kon, oid, kode="kebijakan", keterangan=TEKS)
    assert jumlah_refund(kon) == 0 and alasan(kon) == []


def test_kode_lain_tanpa_teks_tidak_menyentuh_tabel_alasan(kon):
    oid = order_qris_lunas(kon, 1)
    assert refund(kon, oid, kode="kebijakan")["baru"] is True
    assert jumlah_refund(kon) == 1 and alasan(kon) == []


def test_lainnya_saat_tabel_alasan_belum_terpasang_ditolak_tanpa_refund(kon_tanpa_refund):
    oid = order_qris_lunas(kon_tanpa_refund, 1)
    with pytest.raises(d.PesananError, match="belum dipasang"):
        refund(kon_tanpa_refund, oid, keterangan=TEKS)
    assert jumlah_refund(kon_tanpa_refund) == 0 and not kon_tanpa_refund.in_transaction
    assert refund(kon_tanpa_refund, oid, kode="kebijakan")["baru"] is True  # kode lain tetap jalan


def test_replay_teks_sama_no_op(kon):
    oid = order_qris_lunas(kon, 1)
    refund(kon, oid, keterangan=TEKS)
    assert refund(kon, oid, keterangan=TEKS + " ")["baru"] is False
    assert alasan(kon) == [(operasi(2), oid, TEKS)] and jumlah_refund(kon) == 1


def test_replay_teks_beda_konflik_tanpa_ubah(kon):
    oid = order_qris_lunas(kon, 1)
    refund(kon, oid, keterangan=TEKS)
    with pytest.raises(d.PesananKonflik, match="alasan refund berbeda"):
        refund(kon, oid, keterangan="Alasan lain sama sekali")
    assert alasan(kon) == [(operasi(2), oid, TEKS)]


def test_refund_lainnya_lama_tanpa_teks_tidak_pernah_diisi_belakangan(kon):
    oid = order_qris_lunas(kon, 1)
    kon.execute("INSERT INTO pesanan_refund(operasi_id,order_id,dicatat_oleh,catatan_kode,dibuat) VALUES(?,?,?,?,?)",
                (operasi(2), oid, PELAKU, "lainnya", SESUDAH))
    kon.commit()
    with pytest.raises(d.PesananKonflik):
        refund(kon, oid, keterangan=TEKS)
    assert alasan(kon) == []


def test_refund_transfer_langsung_menolak_lainnya(kon):
    oid = order_transfer_lunas(kon, 1)
    with pytest.raises(d.PesananDataTidakSah):
        tf.catat_refund_transfer(kon, oid, operasi(2), PELAKU, "lainnya", SESUDAH)
    assert jumlah_refund(kon) == 0


# --- skema --------------------------------------------------------------------------------

def _sisip(kon, oid, n=2, teks=TEKS):
    kon.execute("INSERT INTO refund_alasan(operasi_id,order_id,teks,dibuat) VALUES(?,?,?,?)",
                (operasi(n), oid, teks, SESUDAH))


def _refund_mentah(kon, oid, kode, tabel="pesanan_refund", n=2):
    kon.execute("INSERT INTO %s(operasi_id,order_id,dicatat_oleh,catatan_kode,dibuat) VALUES(?,?,?,?,?)" % tabel,
                (operasi(n), oid, PELAKU, kode, SESUDAH))


def test_trigger_menolak_alasan_tanpa_refund_lainnya(kon):
    oid = order_qris_lunas(kon, 1)
    with pytest.raises(sqlite3.IntegrityError, match="tidak ada refund lainnya"):
        _sisip(kon, oid)
    _refund_mentah(kon, oid, "kebijakan")
    with pytest.raises(sqlite3.IntegrityError, match="tidak ada refund lainnya"):
        _sisip(kon, oid)
    kon.rollback()


def test_trigger_menolak_operasi_atau_order_tidak_cocok(kon):
    oid, lain = order_qris_lunas(kon, 1), order_qris_lunas(kon, 3)
    _refund_mentah(kon, oid, "lainnya")
    with pytest.raises(sqlite3.IntegrityError, match="tidak ada refund lainnya"):
        _sisip(kon, lain)
    with pytest.raises(sqlite3.IntegrityError, match="tidak ada refund lainnya"):
        _sisip(kon, oid, n=9)
    kon.rollback()


def test_trigger_menerima_refund_lainnya_di_tabel_transfer(kon):
    oid = order_transfer_lunas(kon, 1)
    _refund_mentah(kon, oid, "lainnya", tabel="transfer_refund")
    _sisip(kon, oid)
    kon.commit()
    assert alasan(kon) == [(operasi(2), oid, TEKS)]


def test_tabel_alasan_append_only_dan_tanpa_duplikat(kon):
    oid = order_qris_lunas(kon, 1)
    refund(kon, oid, keterangan=TEKS)
    for sql in ("UPDATE refund_alasan SET teks='diubah saja'", "DELETE FROM refund_alasan"):
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            kon.execute(sql)
    with pytest.raises(sqlite3.IntegrityError, match="duplikat"):
        kon.execute("INSERT OR REPLACE INTO refund_alasan(operasi_id,order_id,teks,dibuat) VALUES(?,?,?,?)",
                    (operasi(2), oid, "teks pengganti", SESUDAH))
    kon.rollback()
    assert alasan(kon) == [(operasi(2), oid, TEKS)]


@pytest.mark.parametrize("teks", ["ab", " spasi tepi", "a" * 201])
def test_check_panjang_dan_spasi_tepi(kon, teks):
    oid = order_qris_lunas(kon, 1)
    _refund_mentah(kon, oid, "lainnya")
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        _sisip(kon, oid, teks=teks)
    kon.rollback()


def test_validasi_absen_sah_lengkap_true_parsial_ditolak(tmp_path):
    path = siapkan_db_purna(tmp_path)
    with sqlite3.connect(path) as k:
        assert schema_refund.validasi(k) is False
    schema_refund.migrasikan(path)
    schema_refund.migrasikan(path)  # idempoten
    k = sqlite3.connect(path)
    try:
        assert schema_refund.validasi(k) is True
        k.execute("DROP TRIGGER refund_alasan_wajib_refund")
        with pytest.raises(ValueError):
            schema_refund.validasi(k)
    finally:
        k.close()


def test_rollback_validator_namespace_lama_tetap_lulus_setelah_refund_dipasang(db):
    k = sqlite3.connect(db)
    try:
        assert schema_pesanan.validasi(k) and schema_transfer.validasi(k) and schema_purna.validasi(k)
    finally:
        k.close()


def test_migrasi_ditolak_tanpa_ledger_transfer(tmp_path):
    from pesanan_kit import siapkan_db
    path = siapkan_db(tmp_path)
    with pytest.raises(Exception, match="transfer belum dipasang"):
        schema_refund.migrasikan(path)
    with sqlite3.connect(path) as k:
        assert schema_refund.struktur(k) == ()


# --- baca / detail ------------------------------------------------------------------------

def test_baca_dan_detail_order_memuat_kode_dan_teks(kon):
    oid, lain, belum = order_qris_lunas(kon, 1), order_transfer_lunas(kon, 3), order_qris_lunas(kon, 5)
    refund(kon, oid, keterangan=TEKS)
    refund(kon, lain, kode="kesalahan_sistem", n=4)
    assert ra.baca(kon, oid) == {"kode": "lainnya", "teks": TEKS}
    assert ra.baca(kon, lain) == {"kode": "kesalahan_sistem", "teks": None}
    assert ra.baca(kon, belum) is None
    assert po.detail_order(kon, oid, SESUDAH)["refund_alasan"] == {"kode": "lainnya", "teks": TEKS}


def test_baca_tanpa_tabel_alasan_teks_none(kon_tanpa_refund):
    oid = order_qris_lunas(kon_tanpa_refund, 1)
    refund(kon_tanpa_refund, oid, kode="kebijakan")
    assert ra.baca(kon_tanpa_refund, oid) == {"kode": "kebijakan", "teks": None}


def test_baca_db_pesanan_saja_tanpa_tabel_transfer(tmp_path):
    from pesanan_kit import siapkan_db
    with pesanan.buka(siapkan_db(tmp_path), tulis_data=True) as k:
        oid = order_qris_lunas(k, 1)
        assert ra.baca(k, oid) is None
