"""Skema ledger pengembalian kelas: append-only, satu refund per order dan per operasi, lunas, dan nominal.

Setiap guard diuji lewat SQL mentah (melewati domain) supaya lapisan kedua di DB benar-benar menahan.
"""
from __future__ import annotations

import sqlite3

import pytest

import admin_store_core
import pesanan
import schema_pengembalian_kelas as spk
from kelas_kit import ADMIN, lunas, siapkan_db_kelas, sisip_order, sisip_tagihan
from pengembalian_kelas_kit import OPERASI, REFUND, baris_tabel, db_refund, kon_refund, nominal_tagihan
from purna_kit import siapkan_db_purna

TRIGGER_SKEMA = {
    "pengembalian_kelas_tolak_update",
    "pengembalian_kelas_tolak_delete",
    "pengembalian_kelas_tolak_replace",
    "pengembalian_kelas_wajib_lunas",
    "pengembalian_kelas_tolak_penuh",
}


def sisip_refund(kon, oid, *, operasi=OPERASI, kode="kebijakan", keterangan=None, nominal=None, berlaku=REFUND):
    kon.execute(
        "INSERT INTO pengembalian_kelas(operasi_id,order_id,catatan_kode,keterangan,nominal,berlaku,"
        "dicatat_oleh,dibuat) VALUES(?,?,?,?,?,?,?,?)",
        (operasi, oid, kode, keterangan, nominal, berlaku, ADMIN, berlaku))


def struktur_dari(path):
    with pesanan.buka(path, tulis_data=True) as kon:
        return spk.struktur(kon)


def test_ddl_memasang_tabel_dan_lima_trigger(db_refund):
    objek = struktur_dari(db_refund)

    assert {r[1] for r in objek if r[0] == "table"} == {"pengembalian_kelas"}
    assert {r[1] for r in objek if r[0] == "trigger"} == TRIGGER_SKEMA


def test_validasi_absen_sebelum_migrasi_dan_terpasang_sesudahnya(tmp_path):
    path = siapkan_db_kelas(tmp_path)
    with pesanan.buka(path, tulis_data=True) as kon:
        assert spk.validasi(kon) is False
    spk.migrasikan(path)
    with pesanan.buka(path, tulis_data=True) as kon:
        assert spk.validasi(kon) is True


def test_validasi_menolak_trigger_yang_hilang(db_refund):
    with pesanan.buka(db_refund, tulis_data=True) as kon:
        kon.execute("DROP TRIGGER pengembalian_kelas_tolak_delete")
        with pytest.raises(ValueError):
            spk.validasi(kon)


def test_ubah_dan_hapus_ditolak_append_only(kon_refund):
    oid = lunas(kon_refund).order_id
    sisip_refund(kon_refund, oid)

    with pytest.raises(sqlite3.DatabaseError, match="pengembalian kelas immutable"):
        kon_refund.execute("UPDATE pengembalian_kelas SET catatan_kode='lainnya', keterangan='diubah'")
    with pytest.raises(sqlite3.DatabaseError, match="pengembalian kelas immutable"):
        kon_refund.execute("DELETE FROM pengembalian_kelas")
    assert len(baris_tabel(kon_refund, "pengembalian_kelas")) == 1


def test_satu_refund_per_order(kon_refund):
    oid = lunas(kon_refund, siswa=1).order_id
    sisip_refund(kon_refund, oid, operasi="op-sintetis-0001")

    with pytest.raises(sqlite3.DatabaseError, match="pengembalian kelas duplikat"):
        sisip_refund(kon_refund, oid, operasi="op-sintetis-0002")


def test_operasi_unik_lintas_order(kon_refund):
    pertama = lunas(kon_refund, siswa=1).order_id
    kedua = lunas(kon_refund, siswa=2, n=2).order_id
    sisip_refund(kon_refund, pertama, operasi="op-sintetis-0001")

    with pytest.raises(sqlite3.DatabaseError, match="pengembalian kelas duplikat"):
        sisip_refund(kon_refund, kedua, operasi="op-sintetis-0001")


def test_wajib_lunas_menolak_order_belum_bayar(kon_refund):
    oid = sisip_order(kon_refund, 3)
    sisip_tagihan(kon_refund, oid)

    with pytest.raises(sqlite3.DatabaseError, match="order belum lunas"):
        sisip_refund(kon_refund, oid)


def test_nominal_positif_dan_kurang_dari_tagihan(kon_refund):
    oid = lunas(kon_refund).order_id
    tagihan = nominal_tagihan(kon_refund, oid)

    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        sisip_refund(kon_refund, oid, nominal=0)
    with pytest.raises(sqlite3.DatabaseError, match="nominal harus kurang dari tagihan"):
        sisip_refund(kon_refund, oid, nominal=tagihan)
    with pytest.raises(sqlite3.DatabaseError, match="nominal harus kurang dari tagihan"):
        sisip_refund(kon_refund, oid, nominal=tagihan + 1)
    sisip_refund(kon_refund, oid, nominal=tagihan - 1)
    assert baris_tabel(kon_refund, "pengembalian_kelas")[0][4] == tagihan - 1


def test_keterangan_wajib_hanya_untuk_kode_lainnya(kon_refund):
    oid = lunas(kon_refund).order_id

    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        sisip_refund(kon_refund, oid, kode="lainnya")
    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        sisip_refund(kon_refund, oid, kode="kebijakan", keterangan="tidak boleh ada")


@pytest.mark.parametrize("teks", ["ab", " alasan "], ids=["terlalu-pendek", "spasi-tepi"])
def test_keterangan_dibatasi_panjang_dan_tanpa_spasi_tepi(kon_refund, teks):
    oid = lunas(kon_refund).order_id

    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        sisip_refund(kon_refund, oid, kode="lainnya", keterangan=teks)


@pytest.mark.parametrize("kode,berlaku", [("lain", REFUND), ("kebijakan", "2026-11-23 00:00:00")],
                         ids=["kode-tidak-dikenal", "format-waktu-salah"])
def test_kode_catatan_dan_format_waktu_dibatasi(kon_refund, kode, berlaku):
    oid = lunas(kon_refund).order_id

    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        sisip_refund(kon_refund, oid, kode=kode, berlaku=berlaku)


def test_migrasikan_menolak_tanpa_ledger_kelas(tmp_path):
    path = siapkan_db_purna(tmp_path)

    with pytest.raises(admin_store_core.StoreBelumSiap):
        spk.migrasikan(path)


def test_migrasikan_idempoten(tmp_path):
    path = siapkan_db_kelas(tmp_path)
    spk.migrasikan(path)
    pertama = struktur_dari(path)

    spk.migrasikan(path)

    assert struktur_dari(path) == pertama
