"""Pembaca halaman admin Penempatan Murid (Fase 3 sisa mockup): murid berpaket, antrean Perlu admin, log, dan cari.

Hanya SELECT: admin-control (`jadwal_store.buka` ro), latihan.db (nama anak, kode murid, kontak WA hanya untuk dicocokkan
4 digit terakhir; nomor TIDAK dikembalikan), jadwal-private.db (permintaan admin, ganti guru). Order dibatasi
`HARI_ORDER` terakhir supaya bacaan tetap kecil. Asal penempatan diturunkan dari `dibuat_oleh`: sama dengan akun pemesan
= dipilih orang tua (otomatis), selain itu oleh admin.
"""
from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

import admin_store
import database
import jadwal_private_otomatis as oto
import jadwal_store as js
import kelas_dasar as kd
import kelas_status as ks
import kode_murid

HARI_ORDER = 400
MAKS_HASIL_CARI = 20
MAKS_LOG = 40
FORMAT = "%Y-%m-%dT%H:%M:%S"
ASAL_ORANG_TUA = "Otomatis (pilihan orang tua)"
ASAL_ADMIN = "Oleh admin"


def _batas(kini: str) -> str:
    return (datetime.strptime(kini, FORMAT) - timedelta(days=HARI_ORDER)).strftime(FORMAT)


def _belajar_ro():
    path = Path(database.BAWAAN)
    kon = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)
    kon.execute("PRAGMA query_only = ON")
    return kon


def order_aktif(kon, kini: str) -> List[dict]:
    """Order paket kelas AKTIF (lunas, dalam masa akses) beserta penempatannya (atau None)."""
    hasil = []
    for order in kon.execute("SELECT %s FROM kelas_order WHERE dibuat >= ? ORDER BY dibuat DESC, id DESC"
                             % ks.KOLOM_ORDER, (_batas(kini),)).fetchall():
        if ks.status_dari(order, ks.fakta_order(kon, order["id"]), kini) != kd.STATUS_AKTIF:
            continue
        p = kon.execute("SELECT kelompok_id, guru_id, dibuat, dibuat_oleh FROM jadwal_penempatan WHERE order_id=?",
                        (order["id"],)).fetchone()
        hasil.append({"order_id": order["id"], "akun_id": order["akun_id"], "siswa_id": int(order["siswa_id"]),
                      "paket": order["paket"], "penempatan": None if p is None else dict(p)})
    return hasil


def identitas(siswa_ids) -> Dict[int, dict]:
    """{siswa_id: {nama, kode}} dari latihan.db (ro). Berkas tidak ada = kosong."""
    ids = sorted({int(i) for i in siswa_ids})
    if not ids or not Path(database.BAWAAN).exists():
        return {}
    with closing(_belajar_ro()) as kon:
        nama = {}
        for awal in range(0, len(ids), 500):
            potong = ids[awal:awal + 500]
            nama.update({int(i): n for i, n in kon.execute(
                "SELECT id, nama FROM siswa WHERE id IN (%s)" % ",".join("?" * len(potong)), potong)})
        kode = kode_murid.ambil_banyak(kon, ids)
    return {i: {"nama": nama.get(i, "Anak"), "kode": kode.get(i)} for i in ids}


def _wa_cocok(kon_belajar, akun_ids, empat: str) -> set:
    import kontak_akun
    cocok = set()
    for akun in akun_ids:
        try:
            kontak = kontak_akun.ambil(kon_belajar, akun)
        except (ValueError, sqlite3.Error):
            continue
        if kontak and isinstance(kontak.get("wa"), str) and kontak["wa"].endswith(empat):
            cocok.add(akun)
    return cocok


def cari(teks: str, orders: List[dict]) -> List[int]:
    """siswa_id yang cocok: kode murid (bentuk bebas), 4 digit terakhir WA orang tua (hanya akun pemesan), atau potongan
    nama (>= 2 huruf). Paling banyak MAKS_HASIL_CARI. Isian tidak pernah digemakan pemanggil kecuali sudah di-escape."""
    teks = (teks or "").strip()[:40]
    if not teks or not Path(database.BAWAAN).exists():
        return []
    with closing(_belajar_ro()) as kon:
        kode = kode_murid.normal(teks)
        if kode is not None:
            sid = kode_murid.cari(kon, kode)
            return [] if sid is None else [sid]
        if len(teks) == 4 and teks.isdigit():
            akun = _wa_cocok(kon, {o["akun_id"] for o in orders}, teks)
            return sorted({o["siswa_id"] for o in orders if o["akun_id"] in akun})[:MAKS_HASIL_CARI]
        if len(teks) < 2:
            return []
        pola = "%" + teks.replace("%", "").replace("_", "") + "%"
        return [int(b[0]) for b in kon.execute("SELECT id FROM siswa WHERE nama LIKE ? AND nama NOT LIKE 'Dihapus-%' "
                                               "ORDER BY nama, id LIMIT ?", (pola, MAKS_HASIL_CARI))]


def log_penempatan(kon, kini: str) -> List[dict]:
    """Penempatan terbaru (yang masih ada), dengan asalnya."""
    baris = kon.execute(
        "SELECT p.order_id, p.kelompok_id, p.guru_id, p.dibuat, p.dibuat_oleh, o.akun_id, o.siswa_id, o.paket, "
        "k.nama AS nama_kelompok FROM jadwal_penempatan p JOIN kelas_order o ON o.id = p.order_id "
        "LEFT JOIN jadwal_kelompok k ON k.id = p.kelompok_id ORDER BY p.dibuat DESC, p.order_id LIMIT ?",
        (MAKS_LOG,)).fetchall()
    return [{**dict(b), "asal": ASAL_ORANG_TUA if b["dibuat_oleh"] == b["akun_id"] else ASAL_ADMIN} for b in baris]


def perlu_admin(orders: List[dict], kini: str) -> List[dict]:
    """Antrean: permintaan terbuka (jam penuh, dll.) + order aktif tanpa jadwal. Satu baris per order."""
    import guru_usul_pindah
    terbuka = oto.minta_admin_terbuka()
    minta = {m["order_id"]: m for m in terbuka if not guru_usul_pindah.adalah_usul(m)}
    usul = {m["order_id"]: m for m in terbuka if guru_usul_pindah.adalah_usul(m)}
    hasil = []
    for o in orders:
        if o["order_id"] in usul:  # usul guru pindah kelompok: anak SUDAH ditempatkan, admin memindah lalu Tandai selesai
            m = usul[o["order_id"]]
            hasil.append({**o, "alasan": m["rincian"], "minta_id": m["id"], "batas": None})
        if o["penempatan"] is not None:
            continue
        m = minta.get(o["order_id"])
        if m is not None:
            batas = (datetime.strptime(m["dibuat"], FORMAT) + timedelta(hours=24)).strftime(FORMAT)
            hasil.append({**o, "alasan": "Jam pilihan penuh: %s" % m["rincian"], "minta_id": m["id"], "batas": batas})
        else:
            alasan = "Belum pilih jadwal" if o["paket"] == "private" else "Belum pilih kelompok"
            hasil.append({**o, "alasan": alasan, "minta_id": None, "batas": None})
    return sorted(hasil, key=lambda x: (x["minta_id"] is None, x["batas"] or ""))


def sesi_mendatang_order(kon, order_id: str, kini: str) -> List[dict]:
    return [dict(b) for b in kon.execute("SELECT id, ke, mulai, menit FROM jadwal_pertemuan WHERE order_id=? "
                                         "AND dibatalkan=0 AND mulai>? ORDER BY ke", (order_id, kini))]


def buka_admin():
    return js.buka(admin_store.BAWAAN)
