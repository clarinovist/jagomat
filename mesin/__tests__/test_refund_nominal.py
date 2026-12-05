"""Nominal refund sebagian (K1a): periksa nominal, domain `catat_refund`, skema `nominal_refund`, baca untuk detail admin.

DB admin sintetis (pesanan + transfer + purna) dari `purna_kit`; tanpa data nyata. Sasaran mutasi di
test_refund_nominal_mutation.py.
"""
from __future__ import annotations

import sqlite3

import pytest

import admin_store_core
import pesanan
import pesanan_admin_order as po
import pesanan_dasar as d
import pesanan_refund_nominal as rn
import schema_pesanan
import schema_purna
import schema_refund
import schema_refund_nominal as srn
import schema_transfer
from pesanan_kit import siapkan_db
from purna_kit import (PELAKU, hitung, operasi, order_qris_lunas, order_transfer_lunas,  # noqa: F401
                       siapkan_db_purna)

SESUDAH = "2026-11-19T10:00:00"
SELISIH_SEBAGIAN = 1000


@pytest.fixture
def db(tmp_path):
    path = siapkan_db_purna(tmp_path)
    srn.migrasikan(path)
    return path


@pytest.fixture
def kon(db):
    with pesanan.buka(db, tulis_data=True) as koneksi:
        yield koneksi


@pytest.fixture
def kon_tanpa_nominal(tmp_path):
    with pesanan.buka(siapkan_db_purna(tmp_path), tulis_data=True) as koneksi:
        yield koneksi


def tagihan(kon, oid):
    return kon.execute("SELECT rupiah FROM pesanan_order WHERE order_id=?", (oid,)).fetchone()[0]


def refund(kon, oid, nominal=None, kode="kebijakan", n=2, keterangan=None):
    return pesanan.catat_refund(kon, oid, operasi(n), PELAKU, kode, SESUDAH, keterangan=keterangan, nominal=nominal)


def nominal_baris(kon):
    return [tuple(r) for r in kon.execute("SELECT operasi_id,order_id,nominal FROM nominal_refund ORDER BY rowid")]


def jumlah_refund(kon):
    return hitung(kon, "pesanan_refund") + hitung(kon, "transfer_refund")


def _sisip_nominal(kon, oid, nominal, n=2):
    kon.execute("INSERT INTO nominal_refund(operasi_id,order_id,nominal,dibuat) VALUES(?,?,?,?)",
                (operasi(n), oid, nominal, SESUDAH))


def _refund_induk_mentah(kon, oid, tabel="pesanan_refund", n=2):
    kon.execute("INSERT INTO %s(operasi_id,order_id,dicatat_oleh,catatan_kode,dibuat) VALUES(?,?,?,?,?)" % tabel,
                (operasi(n), oid, PELAKU, "kebijakan", SESUDAH))


# --- periksa (tanpa DB) -----------------------------------------------------------------

def test_periksa_penuh_bila_kosong_atau_sama_dengan_tagihan():
    assert rn.periksa(None, 49000) is None
    assert rn.periksa(49000, 49000) is None


def test_periksa_sebagian_bilangan_bulat_kurang_dari_tagihan():
    assert rn.periksa(1, 49000) == 1
    assert rn.periksa(48999, 49000) == 48999


@pytest.mark.parametrize("nilai", [0, -1, 49001, "5000", 5000.0, True])
def test_periksa_menolak_nominal_tidak_sah(nilai):
    with pytest.raises(d.PesananDataTidakSah):
        rn.periksa(nilai, 49000)


# --- domain catat_refund ------------------------------------------------------------------

@pytest.mark.parametrize("buat_order", [order_qris_lunas, order_transfer_lunas], ids=["qris", "transfer"])
def test_refund_sebagian_tertulis_dan_status_direfund(kon, buat_order):
    oid = buat_order(kon, 1)
    sebagian = tagihan(kon, oid) - SELISIH_SEBAGIAN
    hasil = refund(kon, oid, nominal=sebagian)
    assert hasil == {"status": d.STATUS_DIREFUND, "baru": True}
    assert nominal_baris(kon) == [(operasi(2), oid, sebagian)]
    assert jumlah_refund(kon) == 1 and not kon.in_transaction


def test_refund_penuh_tidak_menulis_baris_nominal(kon):
    oid = order_qris_lunas(kon, 1)
    assert refund(kon, oid, nominal=tagihan(kon, oid))["baru"] is True
    assert nominal_baris(kon) == [] and jumlah_refund(kon) == 1


def test_refund_sebagian_saat_tabel_absen_ditolak_tanpa_refund(kon_tanpa_nominal):
    oid = order_qris_lunas(kon_tanpa_nominal, 1)
    with pytest.raises(d.PesananError, match="belum dipasang"):
        refund(kon_tanpa_nominal, oid, nominal=tagihan(kon_tanpa_nominal, oid) - SELISIH_SEBAGIAN)
    assert jumlah_refund(kon_tanpa_nominal) == 0 and not kon_tanpa_nominal.in_transaction
    assert refund(kon_tanpa_nominal, oid, nominal=None)["baru"] is True  # refund penuh tetap jalan


@pytest.mark.parametrize("nilai", [0, -1, "5000", True, 5000.0])
def test_nominal_tidak_sah_ditolak_tanpa_tulis(kon, nilai):
    oid = order_qris_lunas(kon, 1)
    with pytest.raises(d.PesananDataTidakSah):
        refund(kon, oid, nominal=nilai)
    assert jumlah_refund(kon) == 0 and nominal_baris(kon) == []


def test_nominal_melebihi_tagihan_ditolak_tanpa_tulis(kon):
    oid = order_qris_lunas(kon, 1)
    with pytest.raises(d.PesananDataTidakSah):
        refund(kon, oid, nominal=tagihan(kon, oid) + 1)
    assert jumlah_refund(kon) == 0 and nominal_baris(kon) == []


def test_replay_nominal_sama_no_op(kon):
    oid = order_qris_lunas(kon, 1)
    sebagian = tagihan(kon, oid) - SELISIH_SEBAGIAN
    refund(kon, oid, nominal=sebagian)
    assert refund(kon, oid, nominal=sebagian)["baru"] is False
    assert nominal_baris(kon) == [(operasi(2), oid, sebagian)] and jumlah_refund(kon) == 1


@pytest.mark.parametrize("replay", ["beda", "penuh"])
def test_replay_sebagian_dengan_nominal_lain_atau_penuh_konflik(kon, replay):
    oid = order_qris_lunas(kon, 1)
    sebagian = tagihan(kon, oid) - SELISIH_SEBAGIAN
    refund(kon, oid, nominal=sebagian)
    nominal_replay = sebagian - 1 if replay == "beda" else None
    with pytest.raises(d.PesananKonflik, match="nominal refund berbeda"):
        refund(kon, oid, nominal=nominal_replay)
    assert nominal_baris(kon) == [(operasi(2), oid, sebagian)]


def test_replay_penuh_lalu_sebagian_konflik_tanpa_tulis(kon):
    oid = order_qris_lunas(kon, 1)
    refund(kon, oid, nominal=None)
    with pytest.raises(d.PesananKonflik, match="nominal refund berbeda"):
        refund(kon, oid, nominal=tagihan(kon, oid) - SELISIH_SEBAGIAN)
    assert nominal_baris(kon) == []


# --- baca / detail ------------------------------------------------------------------------

def test_detail_order_memuat_nominal_sebagian_dan_none_untuk_penuh(kon):
    sebagian_oid, penuh_oid, belum = order_qris_lunas(kon, 1), order_transfer_lunas(kon, 3), order_qris_lunas(kon, 5)
    refund(kon, sebagian_oid, nominal=tagihan(kon, sebagian_oid) - SELISIH_SEBAGIAN)
    refund(kon, penuh_oid, nominal=None, n=4)
    assert po.detail_order(kon, sebagian_oid, SESUDAH)["refund_nominal"] == tagihan(kon, sebagian_oid) - SELISIH_SEBAGIAN
    assert po.detail_order(kon, penuh_oid, SESUDAH)["refund_nominal"] is None
    assert po.detail_order(kon, belum, SESUDAH)["refund_nominal"] is None
    assert rn.baca(kon, belum) is None


def test_baca_tanpa_tabel_nominal_none(kon_tanpa_nominal):
    oid = order_qris_lunas(kon_tanpa_nominal, 1)
    refund(kon_tanpa_nominal, oid, kode="kebijakan")
    assert rn.baca(kon_tanpa_nominal, oid) is None


# --- skema --------------------------------------------------------------------------------

def test_validasi_absen_sah_lengkap_true_parsial_ditolak(tmp_path):
    path = siapkan_db_purna(tmp_path)
    with sqlite3.connect(path) as k:
        assert srn.validasi(k) is False
    srn.migrasikan(path)
    srn.migrasikan(path)  # idempoten
    k = sqlite3.connect(path)
    try:
        assert srn.validasi(k) is True
    finally:
        k.close()


@pytest.mark.parametrize("trigger", ["nominal_refund_wajib_induk", "nominal_refund_tolak_penuh",
                                     "nominal_refund_tolak_update"])
def test_validasi_trigger_hilang_ditolak(db, trigger):
    k = sqlite3.connect(db)
    try:
        k.execute("DROP TRIGGER " + trigger)
        with pytest.raises(ValueError):
            srn.validasi(k)
    finally:
        k.close()


def test_migrasi_ditolak_tanpa_ledger_transfer(tmp_path):
    path = siapkan_db(tmp_path)
    with pytest.raises(admin_store_core.StoreBelumSiap, match="transfer belum dipasang"):
        srn.migrasikan(path)
    with sqlite3.connect(path) as k:
        assert srn.struktur(k) == ()


@pytest.mark.parametrize("buat_order,tabel", [(order_qris_lunas, "pesanan_refund"),
                                              (order_transfer_lunas, "transfer_refund")],
                         ids=["induk-pesanan", "induk-transfer"])
def test_trigger_menerima_nominal_dengan_refund_induk(kon, buat_order, tabel):
    oid = buat_order(kon, 1)
    _refund_induk_mentah(kon, oid, tabel=tabel)
    _sisip_nominal(kon, oid, tagihan(kon, oid) - SELISIH_SEBAGIAN)
    kon.commit()
    assert nominal_baris(kon) == [(operasi(2), oid, tagihan(kon, oid) - SELISIH_SEBAGIAN)]


def test_trigger_menolak_nominal_tanpa_refund_induk(kon):
    oid = order_qris_lunas(kon, 1)
    with pytest.raises(sqlite3.IntegrityError, match="tidak ada refund induk"):
        _sisip_nominal(kon, oid, tagihan(kon, oid) - SELISIH_SEBAGIAN)
    kon.rollback()
    assert nominal_baris(kon) == []


@pytest.mark.parametrize("selisih", [0, 1])
def test_trigger_menolak_nominal_sama_atau_melebihi_tagihan(kon, selisih):
    oid = order_qris_lunas(kon, 1)
    _refund_induk_mentah(kon, oid)
    with pytest.raises(sqlite3.IntegrityError, match="harus kurang dari tagihan"):
        _sisip_nominal(kon, oid, tagihan(kon, oid) + selisih)
    kon.rollback()
    assert nominal_baris(kon) == []


@pytest.mark.parametrize("nilai", [0, -5])
def test_check_nominal_harus_positif(kon, nilai):
    oid = order_qris_lunas(kon, 1)
    _refund_induk_mentah(kon, oid)
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        _sisip_nominal(kon, oid, nilai)
    kon.rollback()


def test_tabel_nominal_append_only_dan_tanpa_duplikat(kon):
    oid = order_qris_lunas(kon, 1)
    sebagian = tagihan(kon, oid) - SELISIH_SEBAGIAN
    refund(kon, oid, nominal=sebagian)
    for sql in ("UPDATE nominal_refund SET nominal=1", "DELETE FROM nominal_refund"):
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            kon.execute(sql)
    with pytest.raises(sqlite3.IntegrityError, match="duplikat"):
        kon.execute("INSERT OR REPLACE INTO nominal_refund(operasi_id,order_id,nominal,dibuat) VALUES(?,?,?,?)",
                    (operasi(2), oid, 7, SESUDAH))
    kon.rollback()
    assert nominal_baris(kon) == [(operasi(2), oid, sebagian)]


def test_rollback_validator_namespace_lama_tetap_lulus_dengan_nominal_terpasang(db):
    schema_refund.migrasikan(db)
    with sqlite3.connect(db) as k:
        assert schema_pesanan.validasi(k) and schema_transfer.validasi(k) and schema_purna.validasi(k)
        assert schema_refund.validasi(k) is True  # validator image lama (refund_*) tidak melihat nominal_*
        assert srn.validasi(k) is True


def test_validator_refund_lama_lulus_setelah_refund_sebagian_tertulis(db):
    schema_refund.migrasikan(db)
    with pesanan.buka(db, tulis_data=True) as kon:
        oid = order_qris_lunas(kon, 1)
        refund(kon, oid, nominal=tagihan(kon, oid) - SELISIH_SEBAGIAN)
    with sqlite3.connect(db) as k:
        assert schema_refund.validasi(k) is True
        assert srn.validasi(k) is True
