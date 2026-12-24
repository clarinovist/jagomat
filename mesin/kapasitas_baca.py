"""Pembaca data kapasitas guru (Fase 1/2 sisa mockup): guru aktif, jadwal tetap aktif, sesi terisi, izin, pengganti.

Hanya SELECT: DB admin lewat `jadwal_store.buka` (ro), jadwal tetap lewat `guru_jadwal_tetap_dasar` (baca tidak membuat
berkas), izin/pengganti lewat `guru_izin` (jadwal-private.db, baca tidak membuat berkas). Guru efektif sesi = guru
pengganti bila admin menetapkannya, selain itu pemegang: guru hasil ganti guru, atau guru kelompok (Mini) / guru
penempatan (Private). Sesi riwayat Private yang penempatannya sudah dipensiunkan (guru NULL) tidak dihitung, kecuali
pernah ganti guru. Teks jadwal tetap rusak = guru itu dilewati (dicatat).
"""
from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Dict, List, Optional, Tuple

import admin_store
import auth
import guru_izin
import guru_jadwal_tetap_aturan as aturan
import guru_jadwal_tetap_dasar as tetap
import jadwal_dasar as jd
import jadwal_private_dasar as dsr
import jadwal_store as js
import kapasitas

_log = logging.getLogger(__name__)

# Batas teks waktu baku yang memuat semua sesi.
AWAL_SEMUA = "0000-01-01T00:00:00"
AKHIR_SEMUA = "9999-12-31T23:59:59"

_SQL_SESI = (
    "SELECT s.id AS id, s.mulai AS mulai, s.menit AS menit, s.kelompok_id AS kelompok_id, s.order_id AS order_id, "
    "COALESCE(k.guru_id, p.guru_id) AS guru, k.nama AS nama_kelompok, s.ke AS ke FROM jadwal_pertemuan s "
    "LEFT JOIN jadwal_kelompok k ON k.id = s.kelompok_id "
    "LEFT JOIN jadwal_penempatan p ON p.order_id = s.order_id "
    "WHERE s.dibatalkan = 0 AND s.mulai >= ? AND s.mulai < ? ORDER BY s.mulai, s.id"
)


def guru_aktif() -> Dict[str, str]:
    """{id akun: nama pengguna} guru aktif (peran guru, tidak dinonaktifkan)."""
    return {a["id_akun"]: a.get("pengguna") or "Guru" for a in auth.muat_akun()
            if a.get("peran") == "guru" and not a.get("dinonaktifkan") and a.get("id_akun")}


def linimasa_guru(guru_ids) -> Dict[str, tuple]:
    """{guru: linimasa} semua jadwal tetap yang disetujui (`aturan.linimasa`) untuk guru yang diminta. Tanpa jadwal atau
    teks rusak = tidak ada (dicatat tanpa data)."""
    semua = tetap.versi_semua()
    hasil = {}
    for guru in guru_ids:
        baris = semua.get(guru)
        if not baris:
            continue
        try:
            hasil[guru] = aturan.linimasa(baris)
        except ValueError:
            _log.warning("jadwal tetap guru rusak dilewati")
    return hasil


def blok_guru(guru_ids, tanggal: Optional[date] = None) -> Dict[str, tuple]:
    """{guru: blok} jadwal tetap yang berlaku pada `tanggal` (bawaan: hari ini WIB) untuk guru yang diminta."""
    acuan = hari_ini() if tanggal is None else tanggal
    hasil = {}
    for guru, lini in linimasa_guru(guru_ids).items():
        blok = aturan.berlaku_pada(lini, acuan)
        if blok is not None:
            hasil[guru] = blok
    return hasil


def _ganti_guru() -> Dict[int, Tuple[int, str]]:
    """Baris ganti guru terbaru per pertemuan; tak terbaca = kosong (guru asal, sama dengan `guru_pengganti.peta`)."""
    try:
        return guru_izin.ganti_guru_terbaru()
    except (dsr.GalatJadwalPrivate, OSError) as galat:
        _log.warning("riwayat ganti guru tidak terbaca: %s", type(galat).__name__)
        return {}


def sesi_dari_kon(kon, awal_baku: str, akhir_baku: str) -> List[dict]:
    """Sesi aktif dalam [awal, akhir) pada koneksi admin yang diberi (boleh di dalam transaksi tulis pemanggil), dengan
    guru efektif (pengganti/ganti guru diterapkan). Kunci: id, mulai, menit, guru, guru_asal, pemegang (tanpa pengganti
    izin), kelompok_id, order_id, nama_kelompok, ke."""
    import guru_pengganti
    baris = [dict(b) for b in kon.execute(_SQL_SESI, (awal_baku, akhir_baku)).fetchall()]
    ganti = guru_pengganti.peta()
    pemegang = {pid: guru for pid, (_, guru) in _ganti_guru().items()}
    return [{**b, "guru_asal": b["guru"], "pemegang": pemegang.get(b["id"], b["guru"]),
             "guru": ganti.get(b["id"], b["guru"])} for b in baris]


def sesi_semua(kon) -> List[dict]:
    """Semua sesi aktif (tanpa batas waktu), bentuk sama dengan `sesi_dari_kon`."""
    return sesi_dari_kon(kon, AWAL_SEMUA, AKHIR_SEMUA)


def sesi_jendela(awal_baku: str, akhir_baku: str) -> List[dict]:
    with js.buka(admin_store.BAWAAN) as kon:
        return sesi_dari_kon(kon, awal_baku, akhir_baku)


def _rentang_baku(awal: date, akhir: date) -> Tuple[str, str]:
    return kapasitas.ke_baku_wib(awal, 0), kapasitas.ke_baku_wib(akhir, 0)


def baca(awal: date, akhir: date, *, sesi: Optional[List[dict]] = None, kon=None):
    """(Peta, guru_map, sesi) untuk tanggal WIB [awal, akhir). Jendela sesi diperlebar sehari di kedua sisi supaya sesi
    yang melintas tengah malam tetap terhitung."""
    guru_map = guru_aktif()
    if sesi is None:
        a, b = _rentang_baku(awal - timedelta(days=1), akhir + timedelta(days=1))
        sesi = sesi_jendela(a, b) if kon is None else sesi_dari_kon(kon, a, b)
    izin = guru_izin.hari_izin(awal.isoformat(), akhir.isoformat())
    versi = linimasa_guru(guru_map)
    # `blok` hanya penanda guru berjadwal (dipakai untuk iterasi); blok per tanggal dari `versi` lewat `blok_pada`.
    penanda = {g: aturan.berlaku_pada(lini, awal) or lini[-1][1] for g, lini in versi.items()}
    peta = kapasitas.bangun(penanda, ((s["guru"], s["mulai"], s["menit"]) for s in sesi), izin, versi)
    return peta, guru_map, sesi


def baca_pekan(senin: date):
    return baca(senin, senin + timedelta(days=kapasitas.HARI_PEKAN))


def hari_ini() -> date:
    import kelas_dasar as kd
    import pesanan_alur as alur
    return jd.tanggal_wib(kd.ke_baku(alur.waktu_sekarang()))
