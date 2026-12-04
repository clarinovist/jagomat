"""Schema alasan refund tulis sendiri (K5b): tabel `refund_alasan` (append-only) di admin-control.db.

Namespace `refund_*` SENGAJA terpisah dari `pesanan_*`/`transfer_*`/`purna_*`: validasi namespace itu membandingkan semua
objeknya persis dengan DDL acuan, jadi objek baru di sana membuat store pada image lama ditolak. DDL tabel refund
(`pesanan_refund`, `transfer_refund`) tidak diubah; image lama tetap dapat membuka DB yang sudah bertabel `refund_*`.

Pola sama dengan `schema_purna`: tanpa bump `user_version`, absen sah (belum dimigrasikan), parsial/berbeda ditolak
(ValueError), migrasi hanya lewat :func:`migrasikan` eksplisit, mensyaratkan ledger pesanan dan transfer.

Satu baris = teks alasan untuk satu catatan refund berkode `lainnya` (satu per order). Aturan lapis kedua (BEFORE INSERT):
baris hanya boleh ada bila refund `lainnya` dengan `operasi_id` dan `order_id` yang sama sudah ada di `pesanan_refund`
atau `transfer_refund` (domain menulis keduanya dalam satu transaksi). Teks disimpan sudah dinormalisasi domain
(`pesanan_refund_alasan`); CHECK di sini hanya batas panjang dan tanpa spasi tepi.
"""
import sqlite3

import schema_pesanan as sp
import schema_transfer as st

KODE_TEKS = "lainnya"
TEKS_MIN = 3
TEKS_MAKS = 200
TABEL = "refund_alasan"
_PESAN_UBAH = "alasan refund immutable"
_PESAN_DUPLIKAT = "alasan refund duplikat"
_PESAN_TANPA_REFUND = "alasan refund ditolak: tidak ada refund lainnya"

# Kondisi pemicu (fragmen SQL). Nama konstanta dipakai juga oleh tes mutasi; ubah dengan hati-hati.
_TANPA_REFUND_LAINNYA = (
    "NOT EXISTS(SELECT 1 FROM pesanan_refund WHERE operasi_id=NEW.operasi_id AND order_id=NEW.order_id "
    "AND catatan_kode='{k}') AND NOT EXISTS(SELECT 1 FROM transfer_refund WHERE operasi_id=NEW.operasi_id "
    "AND order_id=NEW.order_id AND catatan_kode='{k}')").format(k=KODE_TEKS)
_SUDAH_ADA = "EXISTS(SELECT 1 FROM refund_alasan WHERE operasi_id=NEW.operasi_id OR order_id=NEW.order_id)"

DDL = """
CREATE TABLE refund_alasan (
    operasi_id TEXT PRIMARY KEY CHECK(length(operasi_id) BETWEEN 8 AND 64 AND operasi_id {id}),
    order_id TEXT NOT NULL UNIQUE REFERENCES pesanan_order(order_id) ON DELETE RESTRICT,
    teks TEXT NOT NULL CHECK(length(teks) BETWEEN {minimum} AND {maksimum} AND teks=trim(teks)),
    dibuat TEXT NOT NULL CHECK(dibuat GLOB {waktu})
);
CREATE TRIGGER refund_alasan_tolak_update BEFORE UPDATE ON refund_alasan
BEGIN SELECT RAISE(ABORT, '{ubah}'); END;
CREATE TRIGGER refund_alasan_tolak_delete BEFORE DELETE ON refund_alasan
BEGIN SELECT RAISE(ABORT, '{ubah}'); END;
CREATE TRIGGER refund_alasan_tolak_replace BEFORE INSERT ON refund_alasan
WHEN {sudah_ada}
BEGIN SELECT RAISE(ABORT, '{duplikat}'); END;
CREATE TRIGGER refund_alasan_wajib_refund BEFORE INSERT ON refund_alasan
WHEN {tanpa_refund}
BEGIN SELECT RAISE(ABORT, '{tanpa_refund_pesan}'); END;
""".format(id=sp._ID, waktu=sp._WAKTU, minimum=TEKS_MIN, maksimum=TEKS_MAKS, ubah=_PESAN_UBAH,
           duplikat=_PESAN_DUPLIKAT, sudah_ada=_SUDAH_ADA, tanpa_refund=_TANPA_REFUND_LAINNYA,
           tanpa_refund_pesan=_PESAN_TANPA_REFUND)


def struktur(kon):
    return tuple(tuple(r) for r in kon.execute(
        "SELECT type,name,tbl_name,sql FROM sqlite_master "
        "WHERE tbl_name GLOB 'refund_*' ORDER BY type,name"))


def terpasang(kon):
    """True bila tabel alasan sudah dimigrasikan (cek ringan, bukan validasi; sama dengan `purna.terpasang`)."""
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (TABEL,)).fetchone() is not None


def _acuan():
    """DB acuan dalam memori: ledger pesanan, transfer, lalu alasan refund (trigger butuh tabel refund keduanya)."""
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
        raise ValueError("refund_alasan tanpa ledger pesanan")
    if not st.validasi(kon):
        raise ValueError("refund_alasan tanpa ledger transfer")
    acuan = _acuan()
    try:
        if aktual != struktur(acuan):
            raise ValueError("struktur refund_alasan tidak lengkap atau berbeda")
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
            raise ValueError("integritas refund_alasan gagal")
