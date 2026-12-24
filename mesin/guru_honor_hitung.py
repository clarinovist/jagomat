"""Perhitungan honor guru per periode (Fase 5b).

Aturan dari `docs/plan/2026-12-01-panel-guru-v2.md`:
- Dasar hitung = `nominal + potongan_deposit` (harga paket dikurangi diskon saja) dibagi 8 sesi standar.
  Uang muka Peta Kemampuan yang dipotong dari tagihan tetap dihitung karena klien sudah membayarnya
  (keputusan Pemilik 1 Des 2026, opsi B); diskon promo tetap mengurangi honor; kode unik tidak dihitung.
- Private: hanya dihitung bila anak `hadir` DAN laporan sesi `terkirim`.
- Mini Class: tiap anak yang `hadir` pada sesi berlaporan `terkirim` dihitung `tarif_per_sesi * persen_mini // 100`.
- Pengganti: dibayar sekali ke guru pelaksana efektif (`guru_pengganti.peta()`), bukan dobel ke guru utama.
- Guru sesi (rincian honor): pengganti (`guru_pengganti.peta()`) menang, lalu penulis catatan `terkirim` terkini
  (id terbesar bila beberapa anak beda penulis), lalu guru kelompok/penempatan sekarang. Ubah kelompok tidak menggeser
  honor sesi yang sudah ditulis guru lama; pindah anak antarkelompok tetap menggeser honor anak itu.
"""
from __future__ import annotations

from datetime import datetime, timedelta
import sqlite3
from typing import Dict, List, Optional, Tuple

import admin_store
import admin_store_core
import auth
import guru_catatan_dasar as catatan_sesi
import guru_honor_dasar as hd
import guru_pengganti
import guru_pertemuan_aturan as aturan_p
import guru_pertemuan_dasar as hadir_db
import kelas_store
import penempatan_riwayat as riwayat
import pengaturan_les as pl

JUMLAH_SESI_PAKET = 8
_WIB = timedelta(hours=7)


def mini_izin_dihitung() -> bool:
    """Kenop admin: anak Mini Class yang izin tetap dihitung honornya (bawaan Tidak). Dibaca sekali per hitung.

    Gagal baca ditangani `pengaturan_les.semua`: jatuh ke bawaan dan dicatat di log.
    """
    return pl.nilai(pl.KUNCI_HONOR_MINI_IZIN) is True


def _kehadiran_dihitung(status: Optional[str], jenis: str, kenop_mini_izin: bool) -> Optional[str]:
    """'hadir' bila dihitung, 'izin' bila izin Mini Class yang dihitung kenop, None bila tidak dihitung."""
    if status == "hadir":
        return "hadir"
    if status == "izin" and jenis == "mini" and kenop_mini_izin:
        return "izin"
    return None


def _honor_sesi(anggota: List[dict], hadir_map: Dict[str, str], persen: int, jenis: str,
                kenop_mini_izin: bool) -> Tuple[int, int, int]:
    """(total rupiah, jumlah anak hadir, jumlah anak izin yang dihitung) untuk satu sesi."""
    total = hadir = izin = 0
    for a in anggota:
        kehadiran = _kehadiran_dihitung(hadir_map.get(a["order_id"]), jenis, kenop_mini_izin)
        if kehadiran is None:
            continue
        if kehadiran == "hadir":
            hadir += 1
        else:
            izin += 1
        tarif_sesi = int(a.get("nominal") or 0) // JUMLAH_SESI_PAKET
        total += (tarif_sesi * persen) // 100
    return total, hadir, izin


def _periode_wib(mulai_utc: str) -> str:
    dt = datetime.strptime(mulai_utc, "%Y-%m-%dT%H:%M:%S") + _WIB
    return dt.strftime("%Y-%m")


def _tanggal_wib_teks(mulai_utc: str) -> str:
    dt = datetime.strptime(mulai_utc, "%Y-%m-%dT%H:%M:%S") + _WIB
    return dt.strftime("%Y-%m-%d %H:%M WIB")


def periode_kini(kini_utc: str) -> str:
    return _periode_wib(kini_utc)


def _peta_order(kon_kelas) -> Dict[str, dict]:
    """{order_id: {'nominal': int, 'siswa_id': int}}; nominal = dasar honor (deposit Peta ikut)."""
    try:
        rows = kon_kelas.execute(
            "SELECT o.id AS order_id, o.siswa_id, "
            "COALESCE(t.nominal + t.potongan_deposit, 0) AS nominal "
            "FROM kelas_order o LEFT JOIN kelas_tagihan t ON t.order_id = o.id"
        ).fetchall()
        return {
            r["order_id"]: {"siswa_id": int(r["siswa_id"]), "nominal": int(r["nominal"])}
            for r in rows
        }
    except sqlite3.Error:
        return {}


def _anggota_sesi(kon_jadwal, order_map: Dict[str, dict], row, sumber) -> List[dict]:
    """Order pada sesi `row`: penempatan hidup, atau arsip bila sesinya mulai sebelum penempatan dipensiunkan."""
    kolom = "kelompok_id" if row["kelompok_id"] else "order_id"
    if not row[kolom]:
        return []
    cte, isi = sumber
    rows = kon_jadwal.execute(
        cte + "SELECT p.order_id FROM riwayat p JOIN jadwal_pertemuan s ON s.id=? "
        "WHERE p.%s=? AND %s" % (kolom, riwayat.SESI_SEBELUM_SAMPAI),
        (*isi, row["id"], row[kolom]),
    ).fetchall()
    hasil = []
    for r in rows:
        oid = r["order_id"]
        info = order_map.get(oid) or {}
        hasil.append({"order_id": oid, "siswa_id": info.get("siswa_id"), "nominal": info.get("nominal", 0)})
    return hasil


def _penulis_terkirim(cat_map: Dict[int, dict]) -> Optional[str]:
    """Guru penulis catatan `terkirim` terkini; bila beberapa anak beda penulis, catatan dengan id terbesar menang."""
    terkirim = [keadaan for keadaan in cat_map.values() if keadaan.get("status") == "terkirim"]
    if not terkirim:
        return None
    return max(terkirim, key=lambda keadaan: keadaan["id"])["guru_akun"]


def _guru_efektif(peta_pg: Dict[int, str], pertemuan_id: int, penulis: Optional[str],
                  guru_sekarang: Optional[str]) -> Tuple[Optional[str], bool]:
    """(guru, dari_pengganti): pengganti menang, lalu penulis catatan terkirim, lalu guru kelompok/penempatan."""
    pengganti = peta_pg.get(pertemuan_id)
    if pengganti:
        return pengganti, True
    return (penulis or guru_sekarang), False


def hitung_semua(kon_jadwal, kon_kelas, periode: str, *,
                 path_honor=None, path_hadir=None, path_catatan=None) -> Dict[str, dict]:
    """Kembalikan `{guru_id: ringkasan_dan_rincian}` untuk seluruh guru pada `periode` (`YYYY-MM`)."""
    aturan = hd.aturan_aktif(path=path_honor)
    p_priv = int(aturan["persen_private"])
    p_mini = int(aturan["persen_mini"])
    tgl_bayar = int(aturan["tanggal_bayar"])
    order_map = _peta_order(kon_kelas)
    peta_pg = guru_pengganti.peta()
    rekening_map = hd.semua_rekening(path=path_honor)
    bayar_map = hd.status_bayar_periode(periode, path=path_honor)
    mini_izin = mini_izin_dihitung()

    nama_guru = {a["id_akun"]: a.get("pengguna", "Guru") for a in auth.muat_akun() if a.get("id_akun")}
    hasil: Dict[str, dict] = {}

    def _wadah(gid: str) -> dict:
        if gid not in hasil:
            rek = rekening_map.get(gid)
            byr = bayar_map.get(gid)
            hasil[gid] = {
                "guru_id": gid,
                "nama_guru": nama_guru.get(gid, "Guru"),
                "periode": periode,
                "tanggal_bayar": tgl_bayar,
                "jumlah_sesi": 0,
                "total_rupiah": 0,
                "status": byr["status"] if byr else "dihitung",
                "dibayar_pada": byr["dibayar_pada"] if byr else None,
                "rekening_bank": rek["bank"] if rek else None,
                "rekening_nomor": rek["nomor_rekening"] if rek else None,
                "rekening_samar": hd.masking(rek["nomor_rekening"]) if rek else None,
                "rekening_pemilik": rek["nama_pemilik"] if rek else None,
                "rincian": [],
            }
        return hasil[gid]

    for a in auth.muat_akun():
        if a.get("peran") == "guru" and not a.get("dinonaktifkan") and a.get("id_akun"):
            _wadah(a["id_akun"])

    sumber = riwayat.cte()
    sesi_rows = kon_jadwal.execute(
        sumber[0] + "SELECT s.id, s.kelompok_id, s.order_id, s.mulai, s.ke, s.dibatalkan, "
        "k.guru_id AS k_guru, k.nama AS k_nama, p.guru_id AS p_guru "
        "FROM jadwal_pertemuan s "
        "LEFT JOIN jadwal_kelompok k ON k.id = s.kelompok_id "
        "LEFT JOIN riwayat p ON p.order_id = s.order_id AND " + riwayat.SESI_SEBELUM_SAMPAI + " "
        "WHERE s.dibatalkan = 0 "
        "ORDER BY s.mulai DESC",
        sumber[1],
    ).fetchall()

    for s in sesi_rows:
        if _periode_wib(s["mulai"]) != periode:
            continue
        jenis = "mini" if s["kelompok_id"] else "private"
        id_awal = s["kelompok_id"] if s["kelompok_id"] else s["order_id"]
        if not id_awal:
            continue
        kunci = aturan_p.kunci_pertemuan(id_awal, int(s["ke"]))
        anggota = _anggota_sesi(kon_jadwal, order_map, s, sumber)
        if not anggota:
            continue

        try:
            jurnal = hadir_db.terkini(kunci, s["mulai"], path=path_hadir)
        except Exception:  # noqa: BLE001
            jurnal = {"hadir": {}}
        hadir_map = jurnal.get("hadir") or {}

        siswa_ids = [int(a["siswa_id"]) for a in anggota if a.get("siswa_id")]
        try:
            cat_map = catatan_sesi.terkini_per_siswa(kunci, s["mulai"], siswa_ids, path=path_catatan)
        except Exception:  # noqa: BLE001
            cat_map = {}

        if not any(v.get("status") == "terkirim" for v in cat_map.values()):
            continue
        guru_sekarang = s["k_guru"] or s["p_guru"]
        guru_efektif, dari_pengganti = _guru_efektif(
            peta_pg, int(s["id"]), _penulis_terkirim(cat_map), guru_sekarang)
        if not guru_efektif:
            continue

        persen = p_mini if jenis == "mini" else p_priv
        total_sesi, hadir_count, izin_dihitung = _honor_sesi(anggota, hadir_map, persen, jenis, mini_izin)
        if hadir_count + izin_dihitung == 0:
            continue

        w = _wadah(guru_efektif)
        w["jumlah_sesi"] += 1
        w["total_rupiah"] += total_sesi
        w["rincian"].append({
            "pertemuan_id": int(s["id"]),
            "waktu": _tanggal_wib_teks(s["mulai"]),
            "jenis": "Mini Class" if jenis == "mini" else "Private",
            "label": (s["k_nama"] or "Mini Class") if jenis == "mini" else "Private",
            "ke": int(s["ke"]),
            "hadir_count": hadir_count,
            "izin_dihitung": izin_dihitung,
            "persen": persen,
            "nominal": total_sesi,
            "pengganti": dari_pengganti and guru_efektif != guru_sekarang,
        })

    return hasil


def hitung_guru(kon_jadwal, kon_kelas, guru_id: str, periode: str, *,
                path_honor=None, path_hadir=None, path_catatan=None) -> dict:
    """Kembalikan data honor untuk satu `guru_id` saja dengan nomor rekening tersamar (untuk Panel Guru)."""
    semua = hitung_semua(
        kon_jadwal, kon_kelas, periode,
        path_honor=path_honor, path_hadir=path_hadir, path_catatan=path_catatan,
    )
    data = semua.get(guru_id)
    if data is None:
        aturan = hd.aturan_aktif(path=path_honor)
        rek = hd.ambil_rekening(guru_id, path=path_honor)
        byr = hd.status_bayar_periode(periode, path=path_honor).get(guru_id)
        data = {
            "guru_id": guru_id,
            "nama_guru": "Guru",
            "periode": periode,
            "tanggal_bayar": int(aturan["tanggal_bayar"]),
            "jumlah_sesi": 0,
            "total_rupiah": 0,
            "status": byr["status"] if byr else "dihitung",
            "dibayar_pada": byr["dibayar_pada"] if byr else None,
            "rekening_bank": rek["bank"] if rek else None,
            "rekening_nomor": None,
            "rekening_samar": hd.masking(rek["nomor_rekening"]) if rek else None,
            "rekening_pemilik": None,
            "rincian": [],
        }
    else:
        data = {**data, "rekening_nomor": None, "rekening_pemilik": None}
    return data
