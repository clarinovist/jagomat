"""Pembantu tes tingkat kesulitan tugas guru (keputusan Pemilik 3 Des 2026): POST Buat tugas v2 dan keadaan sintetis.

Dipakai oleh `test_guru_tugas_kesulitan.py` dan `test_guru_tugas_kesulitan_anak.py`. Semua data sintetis.
"""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path

import admin_store
import database
import guru_tugas_aturan as aturan
import guru_tugas_dasar as tugas_dasar
import topics
from cek_http_kit import AKUN_A

RUTE_TAB_BUAT = "/guru/tugas-penilaian?tab=buat"
RUTE_BUAT = "/guru/tugas-penilaian/buat"
POLA_TOKEN = re.compile(r'name="token" value="([^"]+)"')


def token_buat(server, akun=AKUN_A) -> str:
    kode, isi, _ = server.minta(RUTE_TAB_BUAT, auth=akun)
    assert kode == 200, kode
    return POLA_TOKEN.search(isi).group(1)


def kirim_buat(server, token: str, isian: dict, akun=AKUN_A):
    data = {"token": token, "tenggat": "", **isian}
    return server.minta(RUTE_BUAT, auth=akun, data=data,
                        headers={"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"})


def set_tingkat(server, siswa_id: int, tingkat: str) -> None:
    with server.buka() as kon:
        kon.execute("UPDATE siswa SET tingkat=? WHERE id=?", (tingkat, siswa_id))
        kon.commit()


def _topik_tugas_memenuhi(cocok) -> list:
    return [id_topik for id_topik, _label in aturan.daftar_topik_tugas() if cocok(topics.ambil(id_topik).komposisi)]


def topik_dengan(*levels: str) -> str:
    """Topik dalam daftar tugas yang punya soal untuk semua `levels`. Dipilih dinamis, bukan dikunci."""
    kandidat = _topik_tugas_memenuhi(lambda komposisi: all(lv in komposisi for lv in levels))
    assert kandidat, f"tidak ada topik tugas untuk {levels}"
    return kandidat[0]


def topik_tanpa(level: str) -> str:
    kandidat = _topik_tugas_memenuhi(lambda komposisi: level not in komposisi)
    assert kandidat, f"semua topik tugas punya {level}"
    return kandidat[0]


def sesi_anak(server, siswa_id: int) -> list:
    """[(sesi_id, level)] milik anak, urut id."""
    with server.buka() as kon:
        return kon.execute("SELECT id, level FROM sesi WHERE siswa_id=? ORDER BY id", (siswa_id,)).fetchall()


def jumlah_soal(server, sesi_id: int) -> int:
    with server.buka() as kon:
        return kon.execute("SELECT COUNT(*) FROM sesi_soal WHERE sesi_id=?", (sesi_id,)).fetchone()[0]


def _hash(path) -> str | None:
    berkas = Path(path)
    return hashlib.sha256(berkas.read_bytes()).hexdigest() if berkas.exists() else None


def keadaan() -> tuple:
    """Hash jadwal admin, latihan.db, dan guru-tugas.db (berkas tes dari fixture `berkas_ekstra`)."""
    return tuple(_hash(p) for p in (admin_store.BAWAAN, database.BAWAAN, os.environ[tugas_dasar.ENV_DB]))
