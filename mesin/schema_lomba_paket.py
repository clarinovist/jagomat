"""Skema Paket Lomba (Lomba berbayar): tabel `lombapaket_*` aditif dan idempoten di DB belajar, tanpa migrasi.

Awalan `lombapaket_` disengaja: `paket_*` dipakai namespace langganan lama (preflight deploy menolaknya di DB belajar),
sedangkan `lomba_*` adalah data belajar anak yang dihapus bersama keluarga. Di DB belajar, bukan admin-control.db, supaya
persetujuan bayar dan `lomba_penugasan` bisa ditulis dalam SATU transaksi. Dijalankan tiap `database.siapkan`, jadi semua
objek `IF NOT EXISTS`.

* `lombapaket_katalog`  paket per event yang diisi admin: nama, jumlah pertemuan, harga penuh, harga upgrade. Baris boleh
  diubah (pembelian menyimpan salinan nilainya sendiri), tetapi tidak dihapus dan tidak pindah event; paket yang tidak
  dijual lagi diarsipkan. `revisi` naik tiap perubahan supaya form lama tidak menimpa harga baru.
"""
import harga_aturan as _harga

PERTEMUAN_MIN = 1
PERTEMUAN_MAKS = 24
NAMA_MAKS = 60
STATUS_AKTIF = "aktif"
STATUS_ARSIP = "arsip"
STATUS_SAH = (STATUS_AKTIF, STATUS_ARSIP)

_WAKTU = "'[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]'"


def _cek_harga(kolom):
    return "typeof({k})='integer' AND {k} BETWEEN {a} AND {b} AND {k} % {c} = 0".format(
        k=kolom, a=_harga.HARGA_MIN, b=_harga.HARGA_MAKS, c=_harga.KELIPATAN)


_KATALOG = """
CREATE TABLE IF NOT EXISTS lombapaket_katalog (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id      TEXT    NOT NULL REFERENCES lomba_event(id) ON DELETE RESTRICT,
    nama          TEXT    NOT NULL COLLATE NOCASE CHECK (length(nama) BETWEEN 1 AND {nama}),
    pertemuan     INTEGER NOT NULL CHECK (typeof(pertemuan)='integer' AND pertemuan BETWEEN {pmin} AND {pmaks}),
    harga         INTEGER NOT NULL CHECK ({harga}),
    harga_upgrade INTEGER NOT NULL CHECK ({upgrade}),
    status        TEXT    NOT NULL CHECK (status IN ('aktif','arsip')),
    revisi        INTEGER NOT NULL DEFAULT 1 CHECK (revisi >= 1),
    diubah        TEXT    NOT NULL CHECK (diubah GLOB {waktu}),
    diubah_oleh   TEXT    NOT NULL CHECK (length(diubah_oleh) BETWEEN 1 AND 64),
    CHECK (harga_upgrade <= harga),
    UNIQUE (event_id, nama)
);
CREATE TRIGGER IF NOT EXISTS lombapaket_katalog_tolak_delete BEFORE DELETE ON lombapaket_katalog
BEGIN SELECT RAISE(ABORT, 'paket lomba tidak dihapus; arsipkan'); END;
CREATE TRIGGER IF NOT EXISTS lombapaket_katalog_event_tetap BEFORE UPDATE OF id, event_id ON lombapaket_katalog
BEGIN SELECT RAISE(ABORT, 'paket lomba tidak pindah event'); END;
""".format(nama=NAMA_MAKS, pmin=PERTEMUAN_MIN, pmaks=PERTEMUAN_MAKS, harga=_cek_harga("harga"),
           upgrade=_cek_harga("harga_upgrade"), waktu=_WAKTU)

SKEMA_LOMBA_PAKET = _KATALOG
