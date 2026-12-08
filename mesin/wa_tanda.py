"""Penanda "pesan WhatsApp sudah dikirim" (Fase 3): tabel aditif append-only `wa_terkirim` di latihan.db.

Antrean sendiri DITURUNKAN dari data yang sudah ada (pendaftaran, catatan les, tagihan, paket selesai, keputusan bukti
transfer); tabel ini hanya mencatat kunci momen yang sudah ditandai terkirim oleh admin (INSERT OR IGNORE, tidak pernah
diubah). Kunci bukti berbentuk `bukti:<order>:<setuju|tolak>`. Tanpa nomor HP, tanpa isi pesan, tanpa token. Dipasang
lazily di transaksi tulis (schema.py tidak berubah). Penghapusan akun keluarga membuang penanda anak itu
(`hapus_siswa`).
"""
from __future__ import annotations

import re
from typing import Iterable, Set

TABEL = "wa_terkirim"
POLA_KUNCI = re.compile(
    r"(?:(?:daftar|catatan|tagihan|paket|ganti|ulang|bukti):[A-Za-z0-9_]{1,40}(?::(?:setuju|tolak))?"
    r"|tenggat:[0-9]{1,20}:[0-9]{1,20}|tawar_jam:[0-9]{1,20}|kursi:[0-9]{1,20}"
    r"|guru_baru:[0-9]{1,20}_[0-9]{1,20}|kelompok:[0-9]{1,20}_[0-9]{1,20})")
DDL = (
    "CREATE TABLE IF NOT EXISTS wa_terkirim (\n"
    "    kunci TEXT PRIMARY KEY CHECK(length(kunci) BETWEEN 3 AND 60),\n"
    "    siswa_id INTEGER NOT NULL REFERENCES siswa(id) ON DELETE CASCADE,\n"
    "    ditandai TEXT NOT NULL,\n"
    "    oleh TEXT NOT NULL CHECK(length(oleh) BETWEEN 1 AND 64)\n"
    ")"
)


def ada(kon) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (TABEL,)).fetchone() is not None


def kunci_sah(kunci) -> bool:
    return type(kunci) is str and POLA_KUNCI.fullmatch(kunci) is not None


def tandai(kon, kunci: str, siswa_id: int, oleh: str, kini: str) -> bool:
    """Catat satu momen terkirim; True bila baris baru. Kunci/anak tidak sah = ValueError tanpa tulis."""
    if not kunci_sah(kunci) or type(siswa_id) is not int or siswa_id < 1:
        raise ValueError("Penanda tidak sah.")
    kon.execute(DDL)
    return kon.execute("INSERT OR IGNORE INTO wa_terkirim (kunci, siswa_id, ditandai, oleh) VALUES (?, ?, ?, ?)",
                       (kunci, siswa_id, kini, oleh)).rowcount == 1


def sudah(kon, kuncis: Iterable[str]) -> Set[str]:
    daftar = list(kuncis)
    if not daftar or not ada(kon):
        return set()
    tanda = ",".join("?" for _ in daftar)
    return {b[0] for b in kon.execute("SELECT kunci FROM wa_terkirim WHERE kunci IN (%s)" % tanda, daftar)}


def hapus_siswa(kon, siswa_ids) -> None:
    if not siswa_ids or not ada(kon):
        return
    kon.execute("DELETE FROM wa_terkirim WHERE siswa_id IN (%s)" % ",".join("?" for _ in siswa_ids), tuple(siswa_ids))


def riwayat(kon, batas_iso: str, batas: int = 200) -> list:
    """Penanda terkirim sejak ``batas_iso`` (UTC naif), terbaru dulu; maksimal ``batas`` baris.

    Baca-saja dan hanya kunci/waktu/oleh: tanpa nomor, isi pesan, atau token. Tabel belum ada = kosong.
    """
    if not ada(kon):
        return []
    try:
        batas = max(1, int(batas))
    except (TypeError, ValueError):
        batas = 200
    return [{"kunci": b[0], "siswa_id": int(b[1]), "ditandai": b[2], "oleh": b[3]}
            for b in kon.execute("SELECT kunci, siswa_id, ditandai, oleh FROM wa_terkirim "
                                 "WHERE ditandai >= ? ORDER BY ditandai DESC, kunci ASC LIMIT ?",
                                 (str(batas_iso), batas))]
