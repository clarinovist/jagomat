"""CLI operator: beri kode murid (`JM-XXX-XXX`) ke semua anak yang belum punya (K-C, backfill satu kali, idempoten).

Bawaan = PRATINJAU (tanpa tulis): hanya jumlah agregat anak tanpa kode. `--terapkan` menulis dalam SATU transaksi
`BEGIN IMMEDIATE`. Jalankan di jendela rilis SETELAH backup. Tanpa nama/id anak di keluaran.

    mesin/.venv/bin/python mesin/kode_murid_backfill.py --database /data/latihan.db [--terapkan]
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from datetime import datetime, timezone

import kode_murid


def _kini() -> str:
    return datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")


def jalankan(path: str, terapkan: bool) -> dict:
    kon = sqlite3.connect(path, timeout=10, isolation_level=None)
    try:
        kon.execute("PRAGMA foreign_keys = ON")
        kon.execute("BEGIN IMMEDIATE")
        ada = kode_murid.ada_tabel(kon)
        # Anak keluarga yang sudah dihapus (nama samaran "Dihapus-N") TIDAK diberi kode lagi.
        sql = "SELECT id FROM siswa WHERE nama NOT LIKE 'Dihapus-%'" + (
            " AND id NOT IN (SELECT siswa_id FROM kode_murid)" if ada else "")
        belum = [int(b[0]) for b in kon.execute(sql + " ORDER BY id")]
        total = kon.execute("SELECT COUNT(*) FROM siswa WHERE nama NOT LIKE 'Dihapus-%'").fetchone()[0]
        if terapkan:
            kini = _kini()
            for siswa_id in belum:
                kode_murid.pastikan(kon, siswa_id, kini)
            kon.execute("COMMIT")
        else:
            kon.execute("ROLLBACK")
        return {"anak": total, "tanpa_kode": len(belum), "ditulis": len(belum) if terapkan else 0}
    except BaseException:
        if kon.in_transaction:
            kon.execute("ROLLBACK")
        raise
    finally:
        kon.close()


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--database", required=True)
    p.add_argument("--terapkan", action="store_true")
    a = p.parse_args(argv)
    hasil = jalankan(a.database, a.terapkan)
    print("anak=%(anak)d tanpa_kode=%(tanpa_kode)d ditulis=%(ditulis)d" % hasil)
    return 0


if __name__ == "__main__":
    sys.exit(main())
