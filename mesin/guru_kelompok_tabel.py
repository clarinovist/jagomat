"""Tabel anak di detail Mini Class untuk Panel Guru (mockup 28 Nov): hadir, tugas, dan catatan singkat per anak.

Dipanggil `guru_jadwal_http` SESUDAH `guru_jadwal_baca.detail_kelas` membuktikan kelompok milik guru dari sesi; anggota
memakai pembaca yang sama (order aktif, R4). Hanya SELECT / baca ro. Kolom persen mockup = rata-rata benar tugas guru ini
di paket kelompok ini (keputusan Pemilik 30 Nov 2026), dipakai juga untuk tanda "jauh di depan".
Catatan singkat diturunkan dari fakta: tugas pertemuan terakhir belum dikerjakan, izin/tidak hadir terakhir, selain itu
"Sesuai jadwal". Tanpa kontak, kunci, malrule, atau kode diagnosis; id hanya dipakai internal.
"""
from __future__ import annotations

import logging
import sqlite3
from contextlib import closing
from typing import Dict, List

import guru_jadwal_baca as jb
import guru_pertemuan_aturan as aturan
import guru_pertemuan_dasar as catatan

_log = logging.getLogger(__name__)
LABEL_TIDAK = {"izin": "Izin", "tidak_hadir": "Tidak hadir"}
# Keputusan Pemilik 30 Nov 2026: "jauh di depan" = persen benar tugas >= 25 poin di atas rata-rata kelompok.
AMBANG_JAUH_DI_DEPAN = 25
MIN_ANAK_BERDATA = 2  # rata-rata kelompok baru bermakna bila minimal dua anak punya data


def rata_kelompok(baris: List[dict]):
    """Rata-rata `persen` anak yang punya data; None bila kurang dari MIN_ANAK_BERDATA."""
    ada = [b["persen"] for b in baris if b["persen"] is not None]
    return round(sum(ada) / len(ada)) if len(ada) >= MIN_ANAK_BERDATA else None


def jauh_di_depan(baris: List[dict]) -> List[dict]:
    """Baris anak yang persennya >= rata-rata kelompok + AMBANG_JAUH_DI_DEPAN (rata-rata ikut dikembalikan)."""
    rata = rata_kelompok(baris)
    if rata is None:
        return []
    return [{**b, "rata": rata} for b in baris if b["persen"] is not None and b["persen"] - rata >= AMBANG_JAUH_DI_DEPAN]


def _status_hadir(kelompok_id: str, sesi: List[dict], kini: str) -> List[Dict[str, str]]:
    """Per sesi yang sudah mulai (tak batal): {order_id: status}, urut pertemuan."""
    hasil = []
    for s in sesi:
        if s["dibatalkan"] or s["mulai"] > kini:
            continue
        try:
            hasil.append((s["ke"], catatan.terkini(aturan.kunci_pertemuan(kelompok_id, s["ke"]), s["mulai"])["hadir"]))
        except (catatan.GalatCatatan, ValueError, OSError, sqlite3.Error):
            hasil.append((s["ke"], {}))
    return hasil


def _tugas_anak(siswa_id: int, guru_id: str, kelompok_id: str) -> List[dict]:
    import guru_murid_baca
    import tugas_anak_baca
    try:
        with closing(guru_murid_baca._belajar_ro()) as kon:
            return [t for t in tugas_anak_baca.tugas_anak(kon, siswa_id)
                    if t["guru_akun"] == guru_id and tugas_anak_baca.milik_paket(t, kelompok_id)]
    except Exception as galat:  # noqa: BLE001 - kolom tugas kosong saja
        _log.warning("tabel kelompok: tugas tidak terbaca: %s", type(galat).__name__)
        return []


def _catatan(order_id: str, hadir: list, tugas: List[dict]) -> str:
    belum = sorted((t["pertemuan_ke"] for t in tugas if not t["selesai"] and t.get("pertemuan_ke")), reverse=True)
    if belum:
        return "Tugas pertemuan %d belum dikerjakan" % belum[0]
    for ke, status in reversed(hadir):
        if status.get(order_id) in LABEL_TIDAK:
            return "%s pertemuan %d" % (LABEL_TIDAK[status[order_id]], ke)
    return "Sesuai jadwal"


def tabel(kon_jadwal, kelompok_id: str, detail: dict, nama: Dict[int, str], guru_id: str, kini: str) -> List[dict]:
    """Baris {nama, hadir, sudah, tugas_selesai, tugas_total, persen, catatan, riwayat, jauh} untuk anggota aktif, urut nama.

    `riwayat` = status per sesi yang sudah mulai ("hadir", "izin", "tidak_hadir", "" = belum dicatat); `jauh` = tanda
    "jauh di depan" (aturan yang sama dengan `jauh_di_depan`).

    `persen` = benar / jumlah soal semua tugas guru ini di paket kelompok ini yang sudah dikirim (None = belum ada).
    `order_id` hanya untuk pemakaian internal (usul pindah), tidak pernah dirender.
    """
    waktu = jb.dasar.ke_baku(kini)
    anggota = jb._anggota_pertemuan(kon_jadwal, kon_jadwal.execute(jb._SQL_ANGGOTA_KELOMPOK, (kelompok_id,)).fetchall(),
                                    waktu, waktu)
    hadir = _status_hadir(kelompok_id, detail["sesi"], waktu)
    import kode_murid
    import guru_murid_baca
    try:
        with closing(guru_murid_baca._belajar_ro()) as kon_b:
            kode_map = kode_murid.ambil_banyak(kon_b, [int(a["siswa_id"]) for a in anggota])
    except Exception:  # noqa: BLE001
        kode_map = {}
    baris = []
    for a in anggota:
        tugas = _tugas_anak(int(a["siswa_id"]), guru_id, kelompok_id)
        dicatat = [s for _ke, s in hadir if a["order_id"] in s]
        selesai = [t for t in tugas if t["selesai"] and t["jumlah"] and t["benar"] is not None]
        soal = sum(int(t["jumlah"]) for t in selesai)
        baris.append({"order_id": a["order_id"], "kode": kode_map.get(int(a["siswa_id"])) or "–",
                      "persen": round(100 * sum(int(t["benar"]) for t in selesai) / soal)
                      if soal else None, "nama": nama.get(a["siswa_id"], jb.PLACEHOLDER_NAMA),
                      "hadir": sum(1 for s in dicatat if s[a["order_id"]] == "hadir"), "sudah": len(hadir),
                      "tugas_selesai": sum(1 for t in tugas if t["selesai"]), "tugas_total": len(tugas),
                      "catatan": _catatan(a["order_id"], hadir, tugas),
                      "riwayat": [s.get(a["order_id"], "") for _ke, s in hadir]})
    urut = sorted(baris, key=lambda b: b["nama"].casefold())
    jauh = {b["order_id"] for b in jauh_di_depan(urut)}
    return [{**b, "jauh": b["order_id"] in jauh} for b in urut]
