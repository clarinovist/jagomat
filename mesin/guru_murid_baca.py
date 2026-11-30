"""Profil murid di Panel Guru (Fase 5 sisa mockup): kepemilikan + data baca-saja per murid.

Murid = penempatan (order kelas AKTIF) milik guru: Private lewat `jadwal_penempatan.guru_id`, Mini lewat
`jadwal_kelompok.guru_id`, atau guru baru hasil "ganti guru" admin (`sesi_pengganti` cara ganti_guru) untuk order
itu. Guru pengganti karena izin TIDAK mendapat akses profil (keputusan plan Fase 2/5). Bukan murid guru ini = None
(pemanggil menjawab 404 identik), tanpa membaca DB belajar. Isi: ringkasan Peta TERBIT (skor, kategori, materi, urutan
latihan), tugas guru (status, skor terkirim), kehadiran 1-8 + topik jurnal, Latihan Harian 7 hari. Tanpa kontak orang
tua, kunci, malrule, atau kode diagnosis.
"""
from __future__ import annotations

import logging
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import database
import guru_izin
import guru_pertemuan_ortu as ortu
import jadwal_private_dasar as dsr
import kelas_dasar as kd
import kelas_status as ks
import kode_murid
import peta_laporan_store
import tugas_anak_baca

_log = logging.getLogger(__name__)
MAKS_MATERI = 5
_SQL_MURID = (
    "SELECT p.order_id, p.kelompok_id, p.guru_id AS guru_p, k.guru_id AS guru_k, k.nama AS nama_kelompok, "
    "o.akun_id, o.siswa_id, o.paket FROM jadwal_penempatan p JOIN kelas_order o ON o.id = p.order_id "
    "LEFT JOIN jadwal_kelompok k ON k.id = p.kelompok_id"
)


def _ganti_guru(guru_id: str) -> set:
    """Pertemuan yang dialihkan admin ke guru ini lewat ganti guru (bukan izin)."""
    try:
        return {pid for pid, v in guru_izin.penanganan().items()
                if v["cara"] == guru_izin.CARA_GANTI_GURU and v["guru_id"] == guru_id}
    except (dsr.GalatJadwalPrivate, OSError):
        return set()


def _aktif(kon, order_id: str, kini: str) -> bool:
    order = ks.baris_order(kon, order_id)
    return order is not None and ks.status_dari(order, ks.fakta_order(kon, order_id), kini) == kd.STATUS_AKTIF


def murid_saya(kon_jadwal, guru_id: str, kini) -> List[dict]:
    """Semua murid (order aktif berpenempatan) milik guru ini."""
    waktu = kd.ke_baku(kini)
    dialihkan = _ganti_guru(guru_id)
    order_dialihkan = set()
    if dialihkan:
        tanda = ",".join("?" * len(dialihkan))
        order_dialihkan = {b[0] for b in kon_jadwal.execute(
            "SELECT DISTINCT order_id FROM jadwal_pertemuan WHERE order_id IS NOT NULL AND id IN (%s)" % tanda,
            sorted(dialihkan))}
    hasil = []
    for b in kon_jadwal.execute(_SQL_MURID + " ORDER BY p.dibuat DESC").fetchall():
        milik = b["guru_p"] == guru_id or b["guru_k"] == guru_id or b["order_id"] in order_dialihkan
        if milik and _aktif(kon_jadwal, b["order_id"], waktu):
            hasil.append(dict(b))
    return hasil


def murid_milik(kon_jadwal, guru_id: str, order_id, kini) -> Optional[dict]:
    if type(order_id) is not str:
        return None
    try:
        kd.periksa_order_id(order_id)
    except Exception:  # noqa: BLE001 - id cacat = tidak ada
        return None
    return next((m for m in murid_saya(kon_jadwal, guru_id, kini) if m["order_id"] == order_id), None)


def _belajar_ro():
    path = Path(database.BAWAAN)
    kon = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)
    kon.row_factory = sqlite3.Row
    kon.execute("PRAGMA query_only = ON")
    return kon


def nama_dan_kode(siswa_ids) -> dict:
    ids = sorted({int(i) for i in siswa_ids})
    if not ids or not Path(database.BAWAAN).exists():
        return {}
    with closing(_belajar_ro()) as kon:
        nama = {int(r[0]): r[1] for r in kon.execute(
            "SELECT id, nama FROM siswa WHERE id IN (%s)" % ",".join("?" * len(ids)), ids)}
        kode = kode_murid.ambil_banyak(kon, ids)
    return {i: {"nama": nama.get(i, "Anak"), "kode": kode.get(i)} for i in ids}


def _peta(kon, siswa_id: int) -> Optional[dict]:
    try:
        terbit = peta_laporan_store.terbit_terakhir(kon, siswa_id)
    except (ValueError, sqlite3.Error) as galat:
        _log.warning("peta murid tidak terbaca: %s", type(galat).__name__)
        return None
    if terbit is None:
        return None
    isi = terbit["isi"]
    materi = sorted(isi["per_materi"], key=lambda m: (m["benar"] / m["total"] if m["total"] else 1, m["materi"]))
    import guru_murid_profil
    return {"skor": isi["skor"], "kategori": isi["kategori"], "tanggal": isi["tanggal_cek"],
            "materi": materi[:MAKS_MATERI], "urutan": list(isi["perlu_dilatih"]), "kuat": list(isi["kuat"]),
            "pola": guru_murid_profil.pola_salah(isi)}


def _harian(kon, siswa_id: int, kini: str):
    import harian_latihan_store
    try:
        detik = int(datetime.strptime(kini, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp())
        return harian_latihan_store.ringkasan_harian(kon, siswa_id, detik)
    except (sqlite3.Error, ValueError) as galat:
        _log.warning("latihan harian murid tidak terbaca: %s", type(galat).__name__)
        return None


def _tugas(kon, siswa_id: int, guru_id: str) -> list:
    try:
        return [t for t in tugas_anak_baca.tugas_anak(kon, siswa_id) if t["guru_akun"] == guru_id]
    except Exception as galat:  # noqa: BLE001 - bagian tugas hilang, profil tetap tampil
        _log.warning("tugas murid tidak terbaca: %s", type(galat).__name__)
        return []


def profil(kon_jadwal, murid: dict, guru_id: str, kini) -> dict:
    waktu = kd.ke_baku(kini)
    try:
        titik = ortu.perjalanan_untuk_anak(kon_jadwal, murid["akun_id"], int(murid["siswa_id"]), waktu)
    except Exception as galat:  # noqa: BLE001 - kehadiran hilang, profil tetap tampil
        _log.warning("kehadiran murid tidak terbaca: %s", type(galat).__name__)
        titik = []
    import guru_murid_profil
    hasil = {"nama": "Anak", "kode": None, "paket": murid["paket"], "kelompok": murid.get("nama_kelompok"),
             "peta": None, "tugas": [], "titik": titik, "harian": None, "order_id": murid["order_id"],
             "jadwal": guru_murid_profil.jadwal_ringkas(titik), "kelas": None,
             "masuk": guru_murid_profil.masuk_kelas(kon_jadwal, murid, guru_id, waktu), "diperiksa": set()}
    if not Path(database.BAWAAN).exists():
        return hasil
    with closing(_belajar_ro()) as kon:
        sid = int(murid["siswa_id"])
        baris = kon.execute("SELECT nama FROM siswa WHERE id=?", (sid,)).fetchone()
        tugas = _tugas(kon, sid, guru_id)
        return {**hasil, "nama": baris[0] if baris else "Anak", "kode": kode_murid.ambil(kon, sid),
                "peta": _peta(kon, sid), "tugas": tugas, "harian": _harian(kon, sid, waktu),
                "kelas": guru_murid_profil.kelas_sekolah(kon, sid),
                "diperiksa": guru_murid_profil.sudah_diperiksa(t["sesi_id"] for t in tugas if t["selesai"])}
