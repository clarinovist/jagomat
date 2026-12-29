"""Pembaca kalender Jadwal Mengajar (Fase 2 Panel Guru v2) & hitung sesi terdampak izin.

Hanya SELECT / baca mode ro. Kepemilikan ketat: guru dari sesi (`principal.id_akun`), memakai
`guru_jadwal_baca` dan `guru_pengganti`. Sesi pengganti tampil di guru pelaksana dan tidak di guru asal.
Pengganti izin tidak pernah mendapat tautan profil murid atau ringkasan Peta.
"""
from __future__ import annotations

import logging
import sqlite3
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple

import admin_store
import admin_store_core
import auth
import guru_izin
import guru_jadwal_baca as jb
import guru_pengganti
import guru_pertemuan_aturan as aturan
import guru_pertemuan_dasar as catatan
import jadwal_dasar as jd
import jadwal_private_dasar as dsr
import jadwal_store as js
import kelas_dasar as dasar
import penempatan_riwayat as riwayat

_log = logging.getLogger(__name__)
FORMAT_BAKU = "%Y-%m-%dT%H:%M:%S"
JAM_WIB = timedelta(hours=7)
FILTER_SAH = ("semua", "private", "mini", "pengganti", "ubah")
_GALAT_JADWAL = (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError)


def ke_wib(baku: str) -> datetime:
    return datetime.strptime(baku, FORMAT_BAKU) + JAM_WIB


def _baku(wib: datetime) -> str:
    return (wib - JAM_WIB).strftime(FORMAT_BAKU)


def rentang_minggu(senin: date) -> Tuple[str, str]:
    awal = datetime.combine(senin, datetime.min.time())
    return _baku(awal), _baku(awal + timedelta(days=7))


def rentang_bulan(tahun: int, bulan: int) -> Tuple[str, str]:
    awal = datetime(tahun, bulan, 1)
    if bulan == 12:
        akhir = datetime(tahun + 1, 1, 1)
    else:
        akhir = datetime(tahun, bulan + 1, 1)
    return _baku(awal), _baku(akhir)


def _peta_nama_guru() -> Dict[str, str]:
    try:
        return {a["id_akun"]: a.get("pengguna", "Guru") for a in auth.muat_akun() if a.get("id_akun")}
    except Exception:  # noqa: BLE001
        return {}


def _status_sesi(mulai: str, menit: int, dibatalkan: bool, jadwal_ulang: bool, kini: str) -> str:
    if dibatalkan:
        return "dibatalkan"
    if jadwal_ulang:
        return "jadwal_ulang"
    selesai = _baku(ke_wib(mulai) + timedelta(minutes=menit))
    if mulai <= kini < selesai:
        return "berlangsung"
    if selesai <= kini:
        return "selesai"
    return "mendatang"


def _muat_mentah_guru(kon, guru_id: str, awal: str, akhir: str, kini: str, sumber) -> List[dict]:
    """Pertemuan Mini + Private milik `guru_id` pada rentang `[awal, akhir)` UTC baku."""
    mini = kon.execute(
        "SELECT s.id, k.id AS kelompok_id, k.nama AS nama_kelompok, NULL AS order_id, NULL AS siswa_id, "
        "s.ke, s.mulai, s.menit, s.dibatalkan FROM jadwal_pertemuan s "
        "JOIN jadwal_kelompok k ON k.id=s.kelompok_id "
        "WHERE k.guru_id=? AND s.mulai>=? AND s.mulai<?",
        (guru_id, awal, akhir),
    ).fetchall()
    hasil = [{
        "id": int(b["id"]), "jenis": "mini", "kelompok_id": b["kelompok_id"],
        "nama_kelompok": b["nama_kelompok"], "order_id": None, "siswa_id": None,
        "ke": int(b["ke"]), "mulai": b["mulai"], "menit": int(b["menit"]),
        "dibatalkan": bool(b["dibatalkan"]),
    } for b in mini]

    cte, isi = sumber
    privat = kon.execute(
        cte + "SELECT s.id, s.order_id, o.siswa_id, s.ke, s.mulai, s.menit, s.dibatalkan "
        "FROM jadwal_pertemuan s JOIN riwayat p ON p.order_id=s.order_id "
        "JOIN kelas_order o ON o.id=s.order_id "
        "WHERE p.guru_id=? AND p.kelompok_id IS NULL AND s.kelompok_id IS NULL AND s.mulai>=? AND s.mulai<? "
        "AND " + riwayat.SESI_SEBELUM_SAMPAI,
        (*isi, guru_id, awal, akhir),
    ).fetchall()
    aktif = jb._order_aktif_ids(kon, (b["order_id"] for b in privat), kini)
    for b in privat:
        if b["order_id"] in aktif:
            hasil.append({
                "id": int(b["id"]), "jenis": "private", "kelompok_id": None,
                "nama_kelompok": None, "order_id": b["order_id"], "siswa_id": int(b["siswa_id"]),
                "ke": int(b["ke"]), "mulai": b["mulai"], "menit": int(b["menit"]),
                "dibatalkan": bool(b["dibatalkan"]),
            })
    return hasil


def _penanganan_izin() -> Dict[int, dict]:
    try:
        return guru_izin.penanganan()
    except (dsr.GalatJadwalPrivate, OSError):
        return {}


def daftar_sesi(kon, guru_id: str, awal: str, akhir: str, kini: str, *, saring: str = "semua") -> List[dict]:
    """Daftar pertemuan untuk kalender guru (termasuk sesi pengganti, tanpa sesi yang sudah digantikan)."""
    if saring not in FILTER_SAH:
        saring = "semua"
    ganti = guru_pengganti.peta()
    penanganan = _penanganan_izin()
    nama_guru = _peta_nama_guru()

    sendiri = []
    sumber = riwayat.cte()
    for p in _muat_mentah_guru(kon, guru_id, awal, akhir, kini, sumber):
        if p["id"] in ganti and ganti[p["id"]] != guru_id:
            continue
        sendiri.append({**p, "pengganti": False, "guru_utama": nama_guru.get(guru_id, "Guru")})

    tambahan = []
    for pid, pelaksana in sorted(ganti.items()):
        if pelaksana != guru_id:
            continue
        asal = guru_pengganti.guru_asal(kon, pid, sumber=sumber)
        if asal is None or asal == guru_id:
            continue
        for p in _muat_mentah_guru(kon, asal, awal, akhir, kini, sumber):
            if p["id"] == pid:
                tambahan.append({**p, "pengganti": True, "guru_utama": nama_guru.get(asal, "Guru")})

    semua = sendiri + tambahan
    siswa_ids = [p["siswa_id"] for p in semua if p.get("siswa_id") is not None]
    import guru_jadwal_http
    nama_siswa = guru_jadwal_http._nama_anak(siswa_ids)

    hasil = []
    for p in semua:
        jd_ulang = penanganan.get(p["id"], {}).get("cara") == guru_izin.CARA_JADWAL_ULANG
        status = _status_sesi(p["mulai"], p["menit"], p["dibatalkan"], jd_ulang, kini)
        judul = (
            "Mini Class: %s" % (p["nama_kelompok"] or "Kelompok")
            if p["jenis"] == "mini"
            else "Private: %s" % nama_siswa.get(p["siswa_id"], jb.PLACEHOLDER_NAMA)
        )
        item = {
            **p,
            "judul": judul,
            "jadwal_ulang": jd_ulang,
            "status": status,
            "wib": ke_wib(p["mulai"]),
        }
        if _cocok_filter(item, saring):
            hasil.append(item)
    return sorted(hasil, key=lambda s: (s["mulai"], s["id"]))


def _cocok_filter(s: dict, saring: str) -> bool:
    if saring == "semua":
        return True
    if saring == "private":
        return s["jenis"] == "private"
    if saring == "mini":
        return s["jenis"] == "mini"
    if saring == "pengganti":
        return bool(s["pengganti"])
    if saring == "ubah":
        return bool(s["dibatalkan"] or s["jadwal_ulang"])
    return True


def detail_sesi(kon, guru_id: str, pertemuan_id: int, kini: str) -> Optional[dict]:
    """Detail satu sesi milik `guru_id` (atau pengganti aktif); None bila bukan miliknya."""
    milik = guru_pengganti.pertemuan_milik(kon, guru_id, pertemuan_id, kini)
    if milik is None:
        return None
    ganti = guru_pengganti.peta()
    pengganti = ganti.get(pertemuan_id) == guru_id and guru_pengganti.guru_asal(kon, pertemuan_id) != guru_id
    asal = guru_pengganti.guru_asal(kon, pertemuan_id) or guru_id
    nama_guru = _peta_nama_guru()
    penanganan = _penanganan_izin()
    jd_ulang = penanganan.get(pertemuan_id, {}).get("cara") == guru_izin.CARA_JADWAL_ULANG

    import guru_jadwal_http
    nama_anak = guru_jadwal_http._nama_anak(a["siswa_id"] for a in milik["anggota"])
    if milik["jenis"] == "kelompok":
        judul = "Mini Class: %s" % (milik.get("nama_kelompok") or "Kelompok")
    else:
        sid = milik["anggota"][0]["siswa_id"] if milik["anggota"] else None
        judul = "Private: %s" % nama_anak.get(sid, jb.PLACEHOLDER_NAMA)

    topik_label = None
    try:
        kunci = aturan.kunci_pertemuan(milik["id_awal"], milik["ke"])
        t_id = catatan.terkini(kunci, milik["mulai"]).get("topik")
        if t_id:
            topik_label = aturan.label_topik(t_id)
    except (catatan.GalatCatatan, ValueError, sqlite3.Error, OSError):
        pass

    import guru_murid_http
    import guru_panel_http
    from guru_pertemuan_http import _keterangan
    laporan_alasan = _keterangan(milik, kini)  # kalimat yang sama dengan halaman laporan; None = boleh diisi
    boleh_catat = laporan_alasan is None
    import masuk_kelas as mk
    keadaan = mk.keadaan(milik["mulai"], milik["menit"], kini, mk.menit_buka())
    tautan_masuk = None
    if keadaan.status == mk.STATUS_BUKA:
        baris_s = kon.execute(
            "SELECT s.kelompok_id, k.lokasi FROM jadwal_pertemuan s LEFT JOIN jadwal_kelompok k ON k.id=s.kelompok_id WHERE s.id=?",
            (pertemuan_id,),
        ).fetchone()
        tautan_masuk = guru_panel_http._tautan_masuk(dict(baris_s) if baris_s else {}, guru_id)

    profil_href = None
    peta_ringkas = None
    info_pengganti = None
    persiapan_tersimpan = None
    import guru_pengganti_tawar as gpt
    if gpt.aktif():
        if pengganti:
            info_pengganti = gpt.akses_terbatas_pengganti(kon, guru_id, pertemuan_id, kini)
        else:
            persiapan_tersimpan = gpt.ambil_persiapan(pertemuan_id)

    arsip = any(a.get("arsip") for a in milik["anggota"])  # sebelum perpanjangan: tanpa profil dan Peta anak
    if not pengganti and not arsip and milik["jenis"] != "kelompok" and guru_murid_http.aktif():
        profil_href = "/guru/murid/%s" % milik["id_awal"]
        if milik["anggota"]:
            import guru_murid_baca
            from contextlib import closing
            try:
                with closing(guru_murid_baca._belajar_ro()) as kon_b:
                    peta_ringkas = guru_murid_baca._peta(kon_b, int(milik["anggota"][0]["siswa_id"]))
            except Exception:  # noqa: BLE001
                peta_ringkas = None

    return {
        "id": milik["id"],
        "judul": judul,
        "jenis": "mini" if milik["jenis"] == "kelompok" else "private",
        "ke": milik["ke"],
        "mulai": milik["mulai"],
        "menit": milik["menit"],
        "wib": ke_wib(milik["mulai"]),
        "pengganti": pengganti,
        "guru_utama": nama_guru.get(asal, "Guru"),
        "status": _status_sesi(milik["mulai"], milik["menit"], milik["dibatalkan"], jd_ulang, kini),
        "topik": topik_label,
        "masuk": tautan_masuk,
        "laporan_href": "/guru/pertemuan/%d" % milik["id"] if boleh_catat else None,
        "laporan_alasan": laporan_alasan,
        "profil_href": profil_href,
        "peta_ringkas": peta_ringkas,
        "info_pengganti": info_pengganti,
        "persiapan_tersimpan": persiapan_tersimpan,
    }


def hitung_sesi_terdampak(guru_id: str, tanggal_iso: str, kini: Optional[str] = None) -> int:
    """Jumlah pertemuan aktif (tak dibatalkan) milik `guru_id` pada tanggal WIB `YYYY-MM-DD`."""
    try:
        tgl = date.fromisoformat(tanggal_iso)
    except ValueError:
        return 0
    awal = _baku(datetime.combine(tgl, datetime.min.time()))
    akhir = _baku(datetime.combine(tgl + timedelta(days=1), datetime.min.time()))
    waktu_kini = kini or awal
    try:
        with js.buka(admin_store.BAWAAN) as kon:
            sesi = daftar_sesi(kon, guru_id, awal, akhir, waktu_kini, saring="semua")
            return sum(1 for s in sesi if not s["dibatalkan"])
    except _GALAT_JADWAL:
        return 0
