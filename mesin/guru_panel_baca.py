"""Data Panel Guru (beranda mockup 28 Nov): jadwal hari ini, angka Minggu ini, dan daftar Perlu kamu kerjakan.

Hanya SELECT / baca mode ro. Guru selalu dari sesi (disuntik pemanggil). Kepemilikan memakai pembaca yang sudah ada
(`guru_pengganti` untuk jadwal + pengganti, `guru_periksa_baca.antrean`, `guru_catatan_akhir_http.perlu_diisi`).
Tiap sumber gagal baca = bagiannya kosong, beranda tetap tampil. Keluaran tanpa kontak, kunci, malrule, atau kode
diagnosis; siswa_id/order_id hanya dipakai untuk href milik guru ini (profil murid) dan tidak dirender sebagai teks.

Rumus Minggu ini (Senin 00.00 s.d. Minggu 24.00 WIB), hanya pertemuan guru ini sendiri (bukan pengganti):
- sesi mengajar = pertemuan tak dibatalkan di minggu ini;
- kehadiran = jumlah status "hadir" / semua status tercatat di jurnal pertemuan minggu ini yang sudah mulai;
- tugas tepat waktu = tugas guru bertenggat minggu ini s.d. hari ini yang dikirim anak paling lambat hari tenggat
  (WIB) / semua tugas itu. Tanpa data = None (tampil "–").
"""
from __future__ import annotations

import logging
import sqlite3
from datetime import date, datetime, timedelta
from typing import Dict, Iterable, List, Optional, Tuple

import admin_store
import admin_store_core
import guru_izin
import guru_jadwal_baca as jb
import guru_pengganti
import guru_pertemuan_aturan as aturan_pertemuan
import guru_pertemuan_dasar as catatan
import jadwal_private_dasar as dsr
import jadwal_store as js
import penempatan_riwayat as riwayat

_log = logging.getLogger(__name__)
FORMAT_BAKU = "%Y-%m-%dT%H:%M:%S"
JAM_WIB = timedelta(hours=7)
_GALAT_JADWAL = (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError, dsr.GalatJadwalPrivate)
_SQL_MINGGU = (
    "SELECT s.id, s.ke, s.mulai, k.id AS id_awal FROM jadwal_pertemuan s JOIN jadwal_kelompok k ON k.id=s.kelompok_id "
    "WHERE k.guru_id=? AND s.dibatalkan=0 AND s.mulai>=? AND s.mulai<? "
    "UNION SELECT s.id, s.ke, s.mulai, s.order_id AS id_awal FROM jadwal_pertemuan s "
    "JOIN jadwal_penempatan p ON p.order_id=s.order_id "
    "WHERE p.guru_id=? AND p.kelompok_id IS NULL AND s.kelompok_id IS NULL AND s.dibatalkan=0 "
    "AND s.mulai>=? AND s.mulai<?"
)
_SQL_GANTI_MASUK = (
    "SELECT s.id, s.ke, s.mulai, s.menit, s.order_id AS id_awal FROM jadwal_pertemuan s "
    "WHERE s.order_id IS NOT NULL AND s.kelompok_id IS NULL AND s.dibatalkan=0 AND s.id IN (%s)"
)


def ke_wib(baku: str) -> datetime:
    return datetime.strptime(baku, FORMAT_BAKU) + JAM_WIB


def _baku(wib: datetime) -> str:
    return (wib - JAM_WIB).strftime(FORMAT_BAKU)


def batas_hari(kini: str) -> Tuple[str, str]:
    """(awal, akhir) hari WIB yang memuat `kini`, dalam waktu baku UTC."""
    awal = datetime.combine(ke_wib(kini).date(), datetime.min.time())
    return _baku(awal), _baku(awal + timedelta(days=1))


def batas_minggu(kini: str) -> Tuple[str, str]:
    """(Senin 00.00, Senin berikut 00.00) WIB minggu yang memuat `kini`, dalam waktu baku UTC."""
    hari = ke_wib(kini).date()
    senin = datetime.combine(hari - timedelta(days=hari.weekday()), datetime.min.time())
    return _baku(senin), _baku(senin + timedelta(days=7))


def _baca_jadwal(fungsi, bawaan):
    try:
        with js.buka(admin_store.BAWAAN) as kon:
            return fungsi(kon)
    except _GALAT_JADWAL as galat:
        _log.warning("panel guru: jadwal tidak terbaca: %s", type(galat).__name__)
        return bawaan


def _total_pertemuan(kon, p: dict) -> Optional[int]:
    if p.get("kelompok_id"):
        baris = kon.execute("SELECT COUNT(*) FROM jadwal_pertemuan WHERE kelompok_id=?", (p["kelompok_id"],)).fetchone()
    else:
        baris = kon.execute("SELECT COUNT(*) FROM jadwal_pertemuan WHERE order_id=(SELECT order_id FROM "
                            "jadwal_pertemuan WHERE id=?)", (p["id"],)).fetchone()
    return int(baris[0]) if baris and baris[0] else None


def _lengkapi(kon, p: dict) -> dict:
    """Tambah `order_id` (Private), `lokasi` (Mini), `kelompok_id`, dan total pertemuan paket."""
    baris = kon.execute("SELECT s.order_id, s.kelompok_id, k.lokasi FROM jadwal_pertemuan s "
                        "LEFT JOIN jadwal_kelompok k ON k.id=s.kelompok_id WHERE s.id=?", (p["id"],)).fetchone()
    tambahan = {"order_id": baris["order_id"], "kelompok_id": baris["kelompok_id"], "lokasi": baris["lokasi"]} \
        if baris else {"order_id": None, "kelompok_id": p.get("kelompok_id"), "lokasi": None}
    hasil = {**p, **tambahan}
    return {**hasil, "total": _total_pertemuan(kon, hasil)}


def jadwal_hari_ini(guru_id: str, kini: str) -> List[dict]:
    """Pertemuan guru ini (termasuk sebagai pengganti) yang mulai hari ini WIB dan belum selesai, urut waktu."""
    awal, akhir = batas_hari(kini)

    def _muat(kon) -> List[dict]:
        calon = {p["id"]: p for p in guru_pengganti.pertemuan_dalam_jendela(kon, guru_id, kini)}
        calon.update({p["id"]: p for p in guru_pengganti.pertemuan_mendatang(kon, guru_id, kini)})
        hasil = []
        for p in calon.values():
            selesai = _baku(ke_wib(p["mulai"]) + timedelta(minutes=int(p["menit"])))
            if awal <= p["mulai"] < akhir and selesai > kini and not p.get("dibatalkan"):
                hasil.append(_lengkapi(kon, p))
        return sorted(hasil, key=lambda p: (p["mulai"], p["id"]))
    return _baca_jadwal(_muat, [])


def _ikut_ganti_guru(kon, guru_id: str, sendiri: List[dict]) -> List[dict]:
    """Terapkan ganti guru admin per pertemuan Private: yang pindah ke guru lain keluar, yang pindah ke guru ini masuk
    (tanpa batas waktu: pemanggil menyaring jendelanya). Riwayat tak terbaca = galat, jadi angkanya kosong."""
    ganti = {pid: guru for pid, (_, guru) in guru_izin.ganti_guru_terbaru().items()}
    tetap = [b for b in sendiri if ganti.get(b["id"], guru_id) == guru_id]
    ada = {b["id"] for b in tetap}
    masuk = sorted(pid for pid, guru in ganti.items() if guru == guru_id and pid not in ada)
    if not masuk:
        return tetap
    sql = _SQL_GANTI_MASUK % ",".join("?" * len(masuk))
    return tetap + [dict(b) for b in kon.execute(sql, masuk).fetchall()]


def _pertemuan_minggu(guru_id: str, kini: str) -> List[dict]:
    awal, akhir = batas_minggu(kini)

    def _muat(kon) -> List[dict]:
        sendiri = [dict(b) for b in kon.execute(_SQL_MINGGU, (guru_id, awal, akhir, guru_id, awal, akhir)).fetchall()]
        return [p for p in _ikut_ganti_guru(kon, guru_id, sendiri) if awal <= p["mulai"] < akhir]
    return _baca_jadwal(_muat, [])


def _persen(bagian: int, total: int) -> Optional[int]:
    return round(100 * bagian / total) if total else None


def _kehadiran(pertemuan: Iterable[dict], kini: str) -> Optional[int]:
    hadir = semua = 0
    for p in pertemuan:
        if p["mulai"] > kini:
            continue
        try:
            status = catatan.terkini(aturan_pertemuan.kunci_pertemuan(p["id_awal"], int(p["ke"])), p["mulai"])["hadir"]
        except (catatan.GalatCatatan, ValueError, OSError, sqlite3.Error):
            continue
        semua += len(status)
        hadir += sum(1 for s in status.values() if s == "hadir")
    return _persen(hadir, semua)


def _tugas_tepat(guru_id: str, kini: str) -> Optional[int]:
    import guru_periksa_baca as periksa
    import guru_tugas_buat as gtb
    awal = ke_wib(batas_minggu(kini)[0]).date()
    hari_ini = ke_wib(kini).date()
    try:
        tugas = [t for t in periksa._tugas_guru_tertaut(guru_id, kini)
                 if t.get("tenggat") and awal <= date.fromisoformat(t["tenggat"]) <= hari_ini]
        if not tugas:
            return None
        skor = gtb.skor_sesi(tugas)
        waktu = periksa._waktu_selesai([t["sesi_id"] for t in tugas])
    except Exception as galat:  # noqa: BLE001 - angka hilang, beranda tetap tampil
        _log.warning("panel guru: tugas tidak terbaca: %s", type(galat).__name__)
        return None
    tepat = sum(1 for t in tugas if skor.get(t["sesi_id"], {}).get("selesai") and waktu.get(t["sesi_id"])
                and ke_wib(waktu[t["sesi_id"]]).date() <= date.fromisoformat(t["tenggat"]))
    return _persen(tepat, len(tugas))


def minggu_ini(guru_id: str, kini: str, *, tugas_aktif: bool) -> Dict[str, Optional[int]]:
    pertemuan = _pertemuan_minggu(guru_id, kini)
    return {"sesi": len(pertemuan), "hadir": _kehadiran(pertemuan, kini),
            "tugas": _tugas_tepat(guru_id, kini) if tugas_aktif else None}


def catatan_belum_diisi(guru_id: str, kini: str) -> List[dict]:
    """Pertemuan dalam jendela catat (sudah mulai) yang belum punya jurnal, terbaru dulu."""
    berlangsung = _baca_jadwal(lambda kon: guru_pengganti.pertemuan_dalam_jendela(kon, guru_id, kini), [])
    if not berlangsung:
        return []
    try:
        sudah = catatan.punya_jurnal([(p["kunci"], p["mulai"]) for p in berlangsung])
    except (catatan.GalatCatatan, OSError, sqlite3.Error) as galat:
        _log.warning("panel guru: jurnal tidak terbaca: %s", type(galat).__name__)
        return []
    return [p for p in berlangsung if (p["kunci"], p["mulai"]) not in sudah]


def antrean_periksa(guru_id: str, kini: str) -> List[dict]:
    import guru_periksa_baca as periksa
    try:
        return periksa.antrean(guru_id, kini)
    except Exception as galat:  # noqa: BLE001 - antrean hilang, beranda tetap tampil
        _log.warning("panel guru: antrean periksa tidak terbaca: %s", type(galat).__name__)
        return []


def catatan_akhir(guru_id: str, kini: str) -> List[dict]:
    import guru_catatan_akhir_http as akhir
    if not akhir.aktif():
        return []
    try:
        return akhir.perlu_diisi(guru_id, kini)
    except Exception as galat:  # noqa: BLE001
        _log.warning("panel guru: catatan akhir tidak terbaca: %s", type(galat).__name__)
        return []


def peta_perlu_terbit(guru_id: str, kini: str) -> List[dict]:
    """Murid guru ini yang drafnya Peta Kemampuan belum diterbitkan (6d): [{"siswa_id", "nama"}], urut nama.

    Kepemilikan = murid_saya (sumber yang sama dengan daftar Murid); hanya id dan nama, tanpa isi draf.
    """
    import guru_murid_baca
    import peta_laporan_store
    murid = _baca_jadwal(lambda kon: guru_murid_baca.murid_saya(kon, guru_id, kini), [])
    ids = {int(m["siswa_id"]) for m in murid}
    if not ids:
        return []
    try:
        import database
        with database.buka() as kon:
            draf = peta_laporan_store.siswa_dengan_draf(kon, ids)
    except (sqlite3.Error, ValueError, OSError) as galat:
        _log.warning("panel guru: draf Peta tidak terbaca: %s", type(galat).__name__)
        return []
    nama = nama_anak(draf)
    return sorted(({"siswa_id": i, "nama": nama.get(i, jb.PLACEHOLDER_NAMA)} for i in draf), key=lambda d: (d["nama"], d["siswa_id"]))


def nama_anak(ids) -> Dict[int, str]:
    import guru_jadwal_http
    return guru_jadwal_http._nama_anak(ids)


def _batas_bulan(kini: str) -> Tuple[str, str]:
    """(tanggal 1 pukul 00.00 WIB bulan ini, `kini`) dalam UTC baku."""
    hari = ke_wib(kini).date()
    awal = datetime(hari.year, hari.month, 1)
    return _baku(awal), kini


def _sesi_selesai_bulan_ini(kon, guru_id: str, kini: str) -> int:
    awal, _ = _batas_bulan(kini)
    cte, isi = riwayat.cte()
    baris = kon.execute(
        cte + "SELECT s.id, s.mulai, s.menit FROM jadwal_pertemuan s JOIN jadwal_kelompok k ON k.id=s.kelompok_id "
        "WHERE k.guru_id=? AND s.dibatalkan=0 AND s.mulai>=? AND s.mulai<=? "
        "UNION ALL SELECT s.id, s.mulai, s.menit FROM jadwal_pertemuan s "
        "JOIN riwayat p ON p.order_id=s.order_id "
        "WHERE p.guru_id=? AND p.kelompok_id IS NULL AND s.kelompok_id IS NULL AND s.dibatalkan=0 "
        "AND s.mulai>=? AND s.mulai<=? AND " + riwayat.SESI_SEBELUM_SAMPAI,
        (*isi, guru_id, awal, kini, guru_id, awal, kini),
    ).fetchall()
    milik = _ikut_ganti_guru(kon, guru_id, [dict(b) for b in baris])
    return sum(1 for b in milik if b["mulai"] >= awal
               and _baku(ke_wib(b["mulai"]) + timedelta(minutes=int(b["menit"]))) <= kini)


def ringkasan_v2(guru_id: str, kini: str, *, tugas_aktif: bool) -> Dict[str, int]:
    """Lima angka ringkas beranda v2 dari data yang sudah ada (gagal-diam = 0)."""
    import guru_murid_baca
    kelas_hari_ini = len(jadwal_hari_ini(guru_id, kini))

    def _muat_murid_dan_bulan(kon) -> Tuple[int, int, int, int]:
        murid = guru_murid_baca.murid_saya(kon, guru_id, kini)
        privat = sum(1 for m in murid if m["paket"] == "private")
        mini = sum(1 for m in murid if m["paket"] == "mini")
        pengganti = sum(1 for p in guru_pengganti.pertemuan_mendatang(kon, guru_id, kini) if p.get("pengganti"))
        selesai = _sesi_selesai_bulan_ini(kon, guru_id, kini)
        return privat, mini, pengganti, selesai

    privat, mini, pengganti, selesai = _baca_jadwal(_muat_murid_dan_bulan, (0, 0, 0, 0))
    periksa = len(antrean_periksa(guru_id, kini)) if tugas_aktif else 0
    return {
        "kelas_hari_ini": kelas_hari_ini,
        "murid_private": privat,
        "murid_mini": mini,
        "kelas_pengganti": pengganti,
        "perlu_periksa": periksa,
        "sesi_selesai_bulan": selesai,
    }


def tugas_terakhir_untuk_sesi(guru_id: str, sesi_list: List[dict]) -> Dict[int, str]:
    """{pertemuan_id: teks ringkas tugas terakhir} untuk kartu jadwal hari ini (Private milik guru). Gagal-diam = {}."""
    import guru_pertemuan_aturan as pa
    import guru_tugas_buat as gtb
    import guru_tugas_dasar as tugas_dasar
    siswa_ids = sorted({int(s["siswa_id"]) for s in sesi_list if s.get("siswa_id") and not s.get("pengganti")})
    if not siswa_ids:
        return {}
    try:
        terbaru = {}
        for sid in siswa_ids:
            milik = [t for t in tugas_dasar.daftar_siswa(sid) if t["guru_akun"] == guru_id]
            if milik:
                terbaru[sid] = milik[0]
        if not terbaru:
            return {}
        skor = gtb.skor_sesi(list(terbaru.values()))
    except Exception as galat:  # noqa: BLE001
        _log.warning("panel guru: tugas terakhir tidak terbaca: %s", type(galat).__name__)
        return {}
    hasil = {}
    for s in sesi_list:
        sid = s.get("siswa_id")
        if not sid or s.get("pengganti") or int(sid) not in terbaru:
            continue
        t = terbaru[int(sid)]
        info = skor.get(t["sesi_id"])
        if info is None:
            continue
        label = pa.label_topik(t["topik"])
        if info["selesai"]:
            hasil[s["id"]] = "Tugas terakhir: %s (%s/%s benar)" % (label, info["benar"], info["total"])
        else:
            hasil[s["id"]] = "Tugas terakhir: %s (belum selesai)" % label
    return hasil


__all__ = ["jadwal_hari_ini", "minggu_ini", "catatan_belum_diisi", "antrean_periksa", "catatan_akhir", "nama_anak",
           "batas_hari", "batas_minggu", "ke_wib", "jb"]
