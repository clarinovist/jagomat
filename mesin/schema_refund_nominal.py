"""Nominal refund sebagian (K1a): tabel `nominal_refund` (append-only) di admin-control.db.

Namespace `nominal_*` SENGAJA terpisah dari `refund_*`: validasi `schema_refund` membandingkan semua objek `refund_*`
persis dengan DDL acuannya, jadi tabel baru di sana membuat image lama menolak DB (rollback putus).

Pola sama dengan `schema_refund`: tanpa bump `user_version`, absen sah (belum dimigrasikan), parsial/berbeda ditolak
(ValueError), migrasi hanya lewat :func:`migrasikan` eksplisit, mensyaratkan ledger pesanan dan transfer.

Satu baris = nominal refund SEBAGIAN untuk satu order (1 sampai tagihan - 1). Refund penuh tidak punya baris.
Aturan lapis kedua (BEFORE INSERT): baris hanya boleh ada bila refund dengan `operasi_id` dan `order_id` yang sama
sudah ada di `pesanan_refund` atau `transfer_refund`, dan nominal kurang dari `pesanan_order.rupiah`.
Nominal hanya untuk pembukuan; status refund tetap `direfund`.
"""
import sqlite3

import schema_pesanan as sp
import schema_transfer as st

TABEL = "nominal_refund"
_PESAN_UBAH = "nominal refund immutable"
_PESAN_DUPLIKAT = "nominal refund duplikat"
_PESAN_TANPA_INDUK = "nominal refund ditolak: tidak ada refund induk"
_PESAN_PENUH = "nominal refund ditolak: harus kurang dari tagihan"

# Kondisi pemicu (fragmen SQL). Nama konstanta dipakai juga oleh tes mutasi; ubah dengan hati-hati.
_TANPA_INDUK = (
    "NOT EXISTS(SELECT 1 FROM pesanan_refund WHERE operasi_id=NEW.operasi_id AND order_id=NEW.order_id) "
    "AND NOT EXISTS(SELECT 1 FROM transfer_refund WHERE operasi_id=NEW.operasi_id AND order_id=NEW.order_id)")
_SUDAH_ADA = "EXISTS(SELECT 1 FROM nominal_refund WHERE operasi_id=NEW.operasi_id OR order_id=NEW.order_id)"
_TIDAK_SEBAGIAN = "NEW.nominal >= (SELECT rupiah FROM pesanan_order WHERE order_id=NEW.order_id)"

DDL = """
CREATE TABLE nominal_refund (
    operasi_id TEXT PRIMARY KEY CHECK(length(operasi_id) BETWEEN 8 AND 64 AND operasi_id {id}),
    order_id TEXT NOT NULL UNIQUE REFERENCES pesanan_order(order_id) ON DELETE RESTRICT,
    nominal INTEGER NOT NULL CHECK(typeof(nominal)='integer' AND nominal > 0),
    dibuat TEXT NOT NULL CHECK(dibuat GLOB {waktu})
);
CREATE TRIGGER nominal_refund_tolak_update BEFORE UPDATE ON nominal_refund
BEGIN SELECT RAISE(ABORT, '{ubah}'); END;
CREATE TRIGGER nominal_refund_tolak_delete BEFORE DELETE ON nominal_refund
BEGIN SELECT RAISE(ABORT, '{ubah}'); END;
CREATE TRIGGER nominal_refund_tolak_replace BEFORE INSERT ON nominal_refund
WHEN {sudah_ada}
BEGIN SELECT RAISE(ABORT, '{duplikat}'); END;
CREATE TRIGGER nominal_refund_wajib_induk BEFORE INSERT ON nominal_refund
WHEN {tanpa_induk}
BEGIN SELECT RAISE(ABORT, '{pesan_induk}'); END;
CREATE TRIGGER nominal_refund_tolak_penuh BEFORE INSERT ON nominal_refund
WHEN {tidak_sebagian}
BEGIN SELECT RAISE(ABORT, '{pesan_penuh}'); END;
""".format(id=sp._ID, waktu=sp._WAKTU, ubah=_PESAN_UBAH, duplikat=_PESAN_DUPLIKAT,
           sudah_ada=_SUDAH_ADA, tanpa_induk=_TANPA_INDUK, pesan_induk=_PESAN_TANPA_INDUK,
           tidak_sebagian=_TIDAK_SEBAGIAN, pesan_penuh=_PESAN_PENUH)


def struktur(kon):
    return tuple(tuple(r) for r in kon.execute(
        "SELECT type,name,tbl_name,sql FROM sqlite_master "
        "WHERE tbl_name GLOB 'nominal_*' ORDER BY type,name"))


def terpasang(kon):
    """True bila tabel nominal sudah dimigrasikan (cek ringan, bukan validasi; sama dengan `schema_refund.terpasang`)."""
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (TABEL,)).fetchone() is not None


def _acuan():
    """DB acuan dalam memori: ledger pesanan, transfer, lalu nominal refund (trigger butuh tabel refund keduanya)."""
    acuan = sqlite3.connect(":memory:")
    acuan.executescript(sp.DDL)
    acuan.executescript(st.DDL)
    acuan.executescript(DDL)
    return acuan


def validasi(kon):
    """False bila belum dimigrasikan; ValueError bila parsial, berbeda, atau tanpa ledger pesanan/transfer."""
    aktual = struktur(kon)
    if not aktual:
        return False
    if not sp.validasi(kon):
        raise ValueError("nominal refund tanpa ledger pesanan")
    if not st.validasi(kon):
        raise ValueError("nominal refund tanpa ledger transfer")
    acuan = _acuan()
    try:
        if aktual != struktur(acuan):
            raise ValueError("struktur nominal refund tidak lengkap atau berbeda")
    finally:
        acuan.close()
    return True


def migrasikan(path):
    """Migrasi eksplisit, atomik, idempoten; mensyaratkan ledger pesanan dan transfer sudah terpasang."""
    import admin_store
    import admin_store_core
    with admin_store._transaksi(path) as kon:
        if not sp.validasi(kon):
            raise admin_store_core.StoreBelumSiap("pesanan belum dipasang")
        if not st.validasi(kon):
            raise admin_store_core.StoreBelumSiap("transfer belum dipasang")
        if not struktur(kon):
            admin_store_core.jalankan_ddl(kon, DDL)
        validasi(kon)
        if kon.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("integritas nominal refund gagal")
