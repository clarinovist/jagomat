"""Pemeliharaan retensi DB Pendamping yang aman dijalankan berkala.

Sejak tahap C (VERSI_SKEMA 5) tabel Pendamping di-DROP saat startup. Setelah itu
retensi menjadi no-op, supaya cron lama `osn-pendamping-retensi` tetap exit 0
sampai cron itu dicabut saat rilis. Pemeliharaan tidak pernah menjalankan DROP
atau membuat berkas baru.
"""

from __future__ import annotations

import argparse
import contextlib
import sqlite3
import time
from pathlib import Path

import assistant_schema
import assistant_store

PESAN_TABEL_DIHAPUS = "Retensi Pendamping dilewati: tabel sudah dihapus."


def sudah_dihapus(path: Path) -> bool:
    """Benar bila berkas tidak ada atau skemanya sudah VERSI_SKEMA (DROP tahap C)."""
    berkas = Path(path)
    if not berkas.exists():
        return True
    uri = berkas.resolve().as_uri() + "?mode=ro"
    with contextlib.closing(sqlite3.connect(uri, uri=True)) as kon:
        versi = kon.execute("PRAGMA user_version").fetchone()[0]
    return versi >= assistant_schema.VERSI_SKEMA


def jalankan(*, sekarang: int | None = None) -> tuple[int, int, int] | None:
    """Jadwalkan dan purge data; None bila tabel Pendamping sudah dihapus."""
    if sudah_dihapus(assistant_schema.BAWAAN):
        return None
    kini = int(time.time()) if sekarang is None else int(sekarang)
    with assistant_schema.buka() as kon:
        dijadwalkan = assistant_store.jadwalkan_retensi_chat(
            kon, sekarang=kini
        )
        chat = assistant_store.purge(kon, sekarang=kini)
        operasi = assistant_store.purge_operasi(kon, sekarang=kini)
    return dijadwalkan, chat, operasi


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Jalankan retensi Pendamping tanpa mencetak isi privat."
    )
    parser.parse_args()
    hasil = jalankan()
    if hasil is None:
        print(PESAN_TABEL_DIHAPUS)
        return
    dijadwalkan, chat, operasi = hasil
    print(
        "Retensi Pendamping selesai: "
        f"{dijadwalkan} chat dijadwalkan, {chat} chat dipurge, "
        f"{operasi} operasi dipurge."
    )


if __name__ == "__main__":
    main()
