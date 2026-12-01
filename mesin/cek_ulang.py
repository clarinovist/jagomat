"""Cek ulang gratis setelah paket selesai (Fase 2, P4): satu kali per paket, dibandingkan dengan cek gratis pertama.

Tabel aditif `cek_ulang` di latihan.db, dipasang lazily di transaksi tulis (pola `tugas_ragu`/`lencana_anak`):
`schema_cek.py` dan UNIQUE(siswa_id) milik `cek_gratis` TIDAK disentuh, sidik recovery tidak bergeser. Sesi cek ulang
disusun persis seperti cek gratis lewat helper `cek_gratis` yang sudah ada (kelas, ketersediaan, blueprint 20 soal atau
15 soal, post-kondisi komposisi PG) dan dinilai dengan `cek_gratis._hitung_dari_sesi`; modul Peta B tidak diubah.

Satu baris per (anak, paket): UNIQUE(siswa_id, order_id). `ringkas_paket` = snapshot ringkasan paket saat mulai (hadir,
tugas, bintang, lencana, topik jurnal), jadi laporan tidak berubah walau paket diperpanjang. Hasil hanya skor, kategori,
dan ringkasan nama materi; kunci, jawaban, dan data per soal tidak pernah keluar dari modul ini. Semua fungsi di koneksi
pemanggil, tanpa commit. `siswa_id` dan `order_id` dari sesi server pemanggil.
"""
from __future__ import annotations

import json
import random
import re
import sqlite3
from typing import Optional

import cek_gratis
import paket_guru_baca
from cek_gratis_skor import (hitung_skor, jumlah_soal_untuk_kelas, kategori_dari_skor, level_untuk_kelas, ringkas,
                             waktu_teks)

TABEL = "cek_ulang"
BELUM = "belum"
BERJALAN = "berjalan"
SELESAI = "selesai"
_SEED_MAKS = 9_999_999
_SAVEPOINT = "cek_ulang_mulai"
_POLA_ORDER = re.compile(r"kor_[0-9a-f]{32}")
_KUNCI_PAKET = ("hadir", "jumlah", "tugas", "tugas_terkirim", "bintang", "lencana", "topik")
_KUNCI_SESI_TOPIK = "sesi_topik"  # opsional sejak 30 Nov 2026 (Fase C sisa mockup)
DDL = (
    "CREATE TABLE IF NOT EXISTS cek_ulang (\n"
    "    id INTEGER PRIMARY KEY AUTOINCREMENT,\n"
    "    siswa_id INTEGER NOT NULL REFERENCES siswa(id) ON DELETE CASCADE,\n"
    "    order_id TEXT NOT NULL CHECK(length(order_id) = 36 AND order_id GLOB 'kor_*'),\n"
    "    sesi_id INTEGER REFERENCES sesi(id) ON DELETE SET NULL,\n"
    "    dibuat TEXT NOT NULL,\n"
    "    selesai_pada TEXT,\n"
    "    skor INTEGER CHECK (skor IS NULL OR skor BETWEEN 0 AND 100),\n"
    "    kategori TEXT,\n"
    "    ringkasan TEXT,\n"
    "    jumlah_soal INTEGER NOT NULL CHECK (jumlah_soal > 0),\n"
    "    ringkas_paket TEXT NOT NULL,\n"
    "    UNIQUE (siswa_id, order_id),\n"
    "    CHECK ((skor IS NULL AND kategori IS NULL AND ringkasan IS NULL AND selesai_pada IS NULL)\n"
    "        OR (skor IS NOT NULL AND kategori IS NOT NULL AND ringkasan IS NOT NULL AND selesai_pada IS NOT NULL))\n"
    ")"
)


class CekUlangDitolak(LookupError):
    """Syarat cek ulang tidak terpenuhi (tanpa pembanding, id tidak sah); pesan sengaja tetap, tanpa tulis."""


def ada(kon) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (TABEL,)).fetchone() is not None


def _periksa(siswa_id, order_id) -> None:
    if type(siswa_id) is not int or siswa_id < 1:
        raise CekUlangDitolak("Cek ulang tidak tersedia.")
    if type(order_id) is not str or _POLA_ORDER.fullmatch(order_id) is None:
        raise CekUlangDitolak("Cek ulang tidak tersedia.")


def pembanding(kon, siswa_id: int):
    """Cek gratis pertama anak ini yang SUDAH berskor (baris), atau None."""
    return kon.execute("SELECT skor, kategori, ringkasan, jumlah_soal, selesai_pada FROM cek_gratis "
                       "WHERE siswa_id = ? AND skor IS NOT NULL", (siswa_id,)).fetchone()


def baris_paket(kon, siswa_id: int, order_id: str):
    if not ada(kon):
        return None
    return kon.execute("SELECT c.id, c.sesi_id, c.skor, s.selesai, s.dibatalkan FROM cek_ulang c "
                       "LEFT JOIN sesi s ON s.id = c.sesi_id WHERE c.siswa_id = ? AND c.order_id = ?",
                       (siswa_id, order_id)).fetchone()


def status(kon, siswa_id: int, order_id: str) -> str:
    """BELUM / BERJALAN / SELESAI cek ulang paket ini. Hanya membaca."""
    baris = baris_paket(kon, siswa_id, order_id)
    if baris is None:
        return BELUM
    if baris["skor"] is not None or baris["sesi_id"] is None or baris["selesai"] is not None \
            or baris["dibatalkan"] is not None:
        return SELESAI
    return BERJALAN


def _sesi_topik_sah(nilai) -> bool:
    """[[ke 1..8, id topik teks], ...]: snapshot nomor pertemuan + topik jurnal (opsional; baris lama tanpa kunci ini)."""
    return isinstance(nilai, list) and all(
        isinstance(x, list) and len(x) == 2 and type(x[0]) is int and 1 <= x[0] <= 8 and isinstance(x[1], str)
        and 0 < len(x[1]) <= 64 for x in nilai)


def _snapshot(ringkas_paket: dict) -> str:
    if not isinstance(ringkas_paket, dict):
        raise ValueError("Ringkasan paket tidak sah.")
    kunci = set(ringkas_paket)
    opsional = kunci - set(_KUNCI_PAKET)
    if not set(_KUNCI_PAKET) <= kunci or opsional - {_KUNCI_SESI_TOPIK} or (
            _KUNCI_SESI_TOPIK in kunci and not _sesi_topik_sah(ringkas_paket[_KUNCI_SESI_TOPIK])):
        raise ValueError("Ringkasan paket tidak sah.")
    return json.dumps(ringkas_paket, ensure_ascii=False, sort_keys=True)


def mulai(kon, siswa_id: int, order_id: str, ringkas_paket: dict, sekarang: str, *, seed=None) -> dict:
    """Mulai atau lanjutkan cek ulang paket ini; `{"sesi_id", "baru"}`. Idempoten per (anak, paket).

    Guard sebelum menulis: id sah, cek gratis pembanding berskor ada, kelas tersedia (`cek_gratis.CekBelumTersedia`).
    Sesi + baris dalam satu SAVEPOINT. Syarat paket SELESAI ditegakkan pemanggil (detektor `lencana_les`).
    """
    _periksa(siswa_id, order_id)
    waktu = waktu_teks(sekarang)
    if pembanding(kon, siswa_id) is None:
        raise CekUlangDitolak("Cek ulang tidak tersedia.")
    lama = baris_paket(kon, siswa_id, order_id)
    if lama is not None:
        return {"sesi_id": lama["sesi_id"], "baru": False}
    snapshot = _snapshot(ringkas_paket)
    kelas = cek_gratis._kelas_siswa(kon, siswa_id)
    level = level_untuk_kelas(kelas)
    cek_gratis._periksa_tersedia(level, kelas)
    seed_efektif = random.randint(1, _SEED_MAKS) if seed is None else seed
    kon.execute("SAVEPOINT " + _SAVEPOINT)
    try:
        jumlah = jumlah_soal_untuk_kelas(kelas)
        sesi_id = cek_gratis._buat_sesi(kon, siswa_id, kelas, level, seed_efektif)
        cek_gratis._periksa_sesi_baru(kon, sesi_id, level, jumlah)
        kon.execute(DDL)
        kon.execute("INSERT INTO cek_ulang (siswa_id, order_id, sesi_id, dibuat, jumlah_soal, ringkas_paket) "
                    "VALUES (?, ?, ?, ?, ?, ?)", (siswa_id, order_id, sesi_id, waktu, jumlah, snapshot))
    except Exception:
        kon.execute("ROLLBACK TO " + _SAVEPOINT)
        kon.execute("RELEASE " + _SAVEPOINT)
        raise
    kon.execute("RELEASE " + _SAVEPOINT)
    return {"sesi_id": sesi_id, "baru": True}


def selesaikan_jika_siap(kon, siswa_id: int) -> bool:
    """Simpan skor/kategori/ringkasan cek ulang anak ini yang sesinya sudah dikumpulkan. Idempoten."""
    if not ada(kon):
        return False
    siap = kon.execute("SELECT c.id, c.sesi_id, c.jumlah_soal, s.selesai FROM cek_ulang c JOIN sesi s ON s.id=c.sesi_id "
                       "WHERE c.siswa_id = ? AND c.skor IS NULL AND s.selesai IS NOT NULL AND s.dibatalkan IS NULL",
                       (siswa_id,)).fetchall()
    for baris in siap:
        benar, per_kelompok, nama = cek_gratis._hitung_dari_sesi(kon, baris["sesi_id"], baris["jumlah_soal"])
        skor = hitung_skor(benar, baris["jumlah_soal"])
        kon.execute("UPDATE cek_ulang SET selesai_pada=?, skor=?, kategori=?, ringkasan=? WHERE id=? AND skor IS NULL",
                    (waktu_teks(baris["selesai"]), skor, kategori_dari_skor(skor),
                     json.dumps(ringkas(per_kelompok, nama), ensure_ascii=False, sort_keys=True), baris["id"]))
    return bool(siap)


def _urai(teks) -> dict:
    return cek_gratis._urai_ringkasan(teks)


def laporan(kon, siswa_id: int) -> Optional[dict]:
    """Data Laporan Perkembangan dari cek ulang berskor TERBARU + cek gratis pembanding, atau None. Hanya membaca."""
    if not ada(kon):
        return None
    akhir = kon.execute("SELECT skor, kategori, ringkasan, jumlah_soal, selesai_pada, ringkas_paket, order_id "
                        "FROM cek_ulang WHERE siswa_id = ? AND skor IS NOT NULL ORDER BY id DESC LIMIT 1",
                        (siswa_id,)).fetchone()
    awal = pembanding(kon, siswa_id)
    if akhir is None or awal is None:
        return None
    return {
        "awal": {"skor": awal["skor"], "kategori": awal["kategori"], "ringkasan": _urai(awal["ringkasan"]),
                 "selesai_pada": awal["selesai_pada"]},
        "akhir": {"skor": akhir["skor"], "kategori": akhir["kategori"], "ringkasan": _urai(akhir["ringkasan"]),
                  "selesai_pada": akhir["selesai_pada"]},
        "paket": json.loads(akhir["ringkas_paket"]),
        "guru": paket_guru_baca.nama_guru_order(akhir["order_id"]),
    }


def adalah_sesi(kon, sesi_id: int) -> bool:
    """Sesi ini sesi cek ulang (layar cek anak `/mulai/<token>` dipakai untuknya). Tabel belum ada = False."""
    return ada(kon) and kon.execute("SELECT 1 FROM cek_ulang WHERE sesi_id = ?", (sesi_id,)).fetchone() is not None


def selesaikan_sesi(kon, sesi_id: int) -> bool:
    """Nilai cek ulang pemilik sesi ini (dipanggil saat anak mengumpulkan); bukan sesi cek ulang = False."""
    if not ada(kon):
        return False
    baris = kon.execute("SELECT siswa_id FROM cek_ulang WHERE sesi_id = ?", (sesi_id,)).fetchone()
    return False if baris is None else selesaikan_jika_siap(kon, int(baris[0]))


def sesi_cek_ulang(kon, siswa_id: int) -> frozenset:
    """Id sesi cek ulang anak ini (disembunyikan dari daftar latihan biasa di beranda)."""
    if not ada(kon):
        return frozenset()
    return frozenset(int(b[0]) for b in kon.execute(
        "SELECT sesi_id FROM cek_ulang WHERE siswa_id = ? AND sesi_id IS NOT NULL", (siswa_id,)))


def hapus_siswa(kon, siswa_ids) -> None:
    """Penghapusan akun keluarga: buang baris cek ulang anak-anak ini (sesinya ikut alur sesi biasa)."""
    if not siswa_ids or not ada(kon):
        return
    kon.execute("DELETE FROM cek_ulang WHERE siswa_id IN (%s)" % ",".join("?" for _ in siswa_ids), tuple(siswa_ids))
