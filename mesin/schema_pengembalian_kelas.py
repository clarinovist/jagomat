"""Pengembalian dana Paket Belajar (kelas, order `kor_`): tabel `pengembalian_kelas` (append-only) di admin-control.db.

Namespace `pengembalian_*` SENGAJA terpisah dari `kelas_*`: validasi `schema_kelas` membandingkan semua objek `kelas_*`
persis dengan DDL acuannya, jadi objek baru di sana membuat store pada image lama ditolak (rollback putus). Tabel ini
bergantung pada ledger kelas (`kelas_order`, `kelas_tagihan`, `kelas_verifikasi`) yang ada di DB yang sama, sehingga
catatan refund dan efek jadwal dapat ditulis atomik dalam satu transaksi.

Pola sama dengan `schema_refund_nominal`: tanpa bump `user_version`, absen sah (belum dimigrasikan), parsial/berbeda
ditolak (ValueError), migrasi hanya lewat :func:`migrasikan` eksplisit. Tabel belum terpasang = domain menolak (fail-closed).

Satu baris = satu refund untuk satu order kelas (kolom `nominal` NULL = penuh, 1 sampai tagihan - 1 = sebagian).
Status `direfund` diturunkan dari baris ini (`kelas_status`), tidak disimpan di tabel lain.
Kolom snapshot `kelompok_id` (Mini) dan `guru_id` menyimpan penempatan order SAAT refund dicatat, karena baris
`jadwal_penempatan` dihapus dalam transaksi yang sama; honor pertemuan lampau membacanya dari sini. NULL bila order
belum ditempatkan. Tanpa FK ke `jadwal_kelompok`: ledger append-only dengan RESTRICT akan memblokir penghapusan
kelompok selamanya, dan ledger tidak boleh bergantung pada skema jadwal. `guru_id` adalah id akun, bukan baris DB.
Aturan lapis kedua (BEFORE INSERT): order harus sudah lunas, nominal kurang dari tagihan, dan satu order hanya
satu refund; keterangan wajib untuk kode `lainnya` dan dilarang untuk kode lain (sama dengan refund Peta).
"""
import sqlite3

import schema_kelas as sk
import schema_pesanan as sp
import schema_transfer as st

TABEL = "pengembalian_kelas"
KETERANGAN_MIN = 3
KETERANGAN_MAKS = 200
_PESAN_UBAH = "pengembalian kelas immutable"
_PESAN_DUPLIKAT = "pengembalian kelas duplikat"
_PESAN_BELUM_LUNAS = "pengembalian kelas ditolak: order belum lunas"
_PESAN_PENUH = "pengembalian kelas ditolak: nominal harus kurang dari tagihan"

# Kondisi pemicu (fragmen SQL). Nama konstanta dipakai juga oleh tes mutasi; ubah dengan hati-hati.
_SUDAH_ADA = ("EXISTS(SELECT 1 FROM pengembalian_kelas WHERE operasi_id=NEW.operasi_id "
              "OR order_id=NEW.order_id)")
_BELUM_LUNAS = ("NOT EXISTS(SELECT 1 FROM kelas_verifikasi WHERE order_id=NEW.order_id "
                "AND keputusan='setuju')")
_TIDAK_SEBAGIAN = ("NEW.nominal IS NOT NULL AND NEW.nominal >= "
                   "(SELECT nominal FROM kelas_tagihan WHERE order_id=NEW.order_id)")

DDL = """
CREATE TABLE pengembalian_kelas (
    operasi_id TEXT PRIMARY KEY CHECK(length(operasi_id) BETWEEN 8 AND 64 AND operasi_id {id}),
    order_id TEXT NOT NULL UNIQUE REFERENCES kelas_order(id) ON DELETE RESTRICT,
    catatan_kode TEXT NOT NULL CHECK(catatan_kode IN ({catatan})),
    keterangan TEXT CHECK(keterangan IS NULL OR (length(keterangan) BETWEEN {minimum} AND {maksimum}
        AND keterangan=trim(keterangan))),
    nominal INTEGER CHECK(nominal IS NULL OR (typeof(nominal)='integer' AND nominal>0)),
    berlaku TEXT NOT NULL CHECK(berlaku GLOB {waktu}),
    dicatat_oleh TEXT NOT NULL CHECK(length(dicatat_oleh) BETWEEN 1 AND 64),
    dibuat TEXT NOT NULL CHECK(dibuat GLOB {waktu}),
    kelompok_id TEXT,
    guru_id TEXT,
    CHECK((catatan_kode='lainnya')=(keterangan IS NOT NULL))
);
CREATE TRIGGER pengembalian_kelas_tolak_update BEFORE UPDATE ON pengembalian_kelas
BEGIN SELECT RAISE(ABORT, '{ubah}'); END;
CREATE TRIGGER pengembalian_kelas_tolak_delete BEFORE DELETE ON pengembalian_kelas
BEGIN SELECT RAISE(ABORT, '{ubah}'); END;
CREATE TRIGGER pengembalian_kelas_tolak_replace BEFORE INSERT ON pengembalian_kelas
WHEN {sudah_ada}
BEGIN SELECT RAISE(ABORT, '{duplikat}'); END;
CREATE TRIGGER pengembalian_kelas_wajib_lunas BEFORE INSERT ON pengembalian_kelas
WHEN {belum_lunas}
BEGIN SELECT RAISE(ABORT, '{belum_lunas_pesan}'); END;
CREATE TRIGGER pengembalian_kelas_tolak_penuh BEFORE INSERT ON pengembalian_kelas
WHEN {tidak_sebagian}
BEGIN SELECT RAISE(ABORT, '{penuh_pesan}'); END;
""".format(id=sp._ID, catatan=sp._enum(sp.CATATAN_REFUND), minimum=KETERANGAN_MIN,
           maksimum=KETERANGAN_MAKS, waktu=sp._WAKTU, ubah=_PESAN_UBAH, duplikat=_PESAN_DUPLIKAT,
           sudah_ada=_SUDAH_ADA, belum_lunas=_BELUM_LUNAS, belum_lunas_pesan=_PESAN_BELUM_LUNAS,
           tidak_sebagian=_TIDAK_SEBAGIAN, penuh_pesan=_PESAN_PENUH)


def struktur(kon):
    return tuple(tuple(r) for r in kon.execute(
        "SELECT type,name,tbl_name,sql FROM sqlite_master "
        "WHERE tbl_name GLOB 'pengembalian_*' ORDER BY type,name"))


def terpasang(kon):
    """True bila tabel pengembalian kelas sudah dimigrasikan (cek ringan, bukan validasi)."""
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (TABEL,)).fetchone() is not None


def _acuan():
    """DB acuan dalam memori: ledger pesanan, transfer, kelas, lalu pengembalian kelas (trigger merujuk ledger kelas)."""
    acuan = sqlite3.connect(":memory:")
    acuan.executescript(sp.DDL)
    acuan.executescript(st.DDL)
    acuan.executescript(sk.DDL)
    acuan.executescript(DDL)
    return acuan


def validasi(kon):
    """False bila belum dimigrasikan; ValueError bila parsial, berbeda, atau tanpa ledger kelas."""
    aktual = struktur(kon)
    if not aktual:
        return False
    if not sk.validasi(kon):
        raise ValueError("pengembalian kelas tanpa ledger kelas")
    acuan = _acuan()
    try:
        if aktual != struktur(acuan):
            raise ValueError("struktur pengembalian kelas tidak lengkap atau berbeda")
    finally:
        acuan.close()
    return True


def migrasikan(path):
    """Migrasi eksplisit, atomik, idempoten; mensyaratkan ledger kelas (dan pesanan, transfer) sudah terpasang."""
    import admin_store
    import admin_store_core
    with admin_store._transaksi(path) as kon:
        if not sk.validasi(kon):
            raise admin_store_core.StoreBelumSiap("kelas belum dipasang")
        if not struktur(kon):
            admin_store_core.jalankan_ddl(kon, DDL)
        validasi(kon)
        if kon.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("integritas pengembalian kelas gagal")
