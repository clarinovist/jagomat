"""Pembaca halaman admin Penempatan Murid (Fase 3 sisa mockup): murid berpaket, antrean Perlu admin, log, cari, dan
angka bulan ini.

Hanya SELECT: admin-control (`jadwal_store.buka` ro), latihan.db (nama anak, kode murid, kontak WA hanya untuk dicocokkan
4 digit terakhir; nomor TIDAK dikembalikan), jadwal-private.db (permintaan admin, riwayat ganti guru). Order dibatasi
`HARI_ORDER` terakhir supaya bacaan tetap kecil. Asal penempatan diturunkan dari `dibuat_oleh`: sama dengan akun pemesan
= dipilih orang tua (otomatis), selain itu oleh admin.
"""
from __future__ import annotations

import logging
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Optional

import admin_store
import database
import guru_izin
import guru_kelas
import jadwal_private_dasar as dsr
import jadwal_private_otomatis as oto
import jadwal_private_pola_aturan as pola
import jadwal_store as js
import kelas_dasar as kd
import kelas_status as ks
import kode_murid

_log = logging.getLogger(__name__)
HARI_ORDER = 400
MAKS_HASIL_CARI = 20
MAKS_LOG = 40
SEMUA_BARIS = -1  # LIMIT -1 di SQLite = tanpa batas
BATAS_IN = 500
JUMLAH_PERTEMUAN_TAMPIL = 2
WIB_JAM = 7
FORMAT = "%Y-%m-%dT%H:%M:%S"
ASAL_ORANG_TUA = "Otomatis (pilihan orang tua)"
ASAL_ADMIN = "Oleh admin"
ASAL_SEMUA = "semua"
ASAL_OTOMATIS = "otomatis"
ASAL_OLEH_ADMIN = "admin"
ASAL_TAB = (ASAL_SEMUA, ASAL_OTOMATIS, ASAL_OLEH_ADMIN)
JENIS_JAM_PENUH = "jam_penuh"
JENIS_BELUM = "belum_berjadwal"
JENIS_USUL = "usul_pindah"
_KLAUSA_ASAL = {
    ASAL_OTOMATIS: "p.dibuat_oleh = o.akun_id",
    ASAL_OLEH_ADMIN: "p.dibuat_oleh IS NOT o.akun_id",
}


def _batas(kini: str) -> str:
    return (datetime.strptime(kini, FORMAT) - timedelta(days=HARI_ORDER)).strftime(FORMAT)


def _belajar_ro():
    path = Path(database.BAWAAN)
    kon = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)
    kon.execute("PRAGMA query_only = ON")
    return kon


def _potong(nilai: Iterable) -> Iterator[list]:
    daftar = list(nilai)
    for awal in range(0, len(daftar), BATAS_IN):
        yield daftar[awal:awal + BATAS_IN]


def _tanda(potong: list) -> str:
    return ",".join("?" * len(potong))


def awal_bulan_utc(kini: str) -> str:
    """Awal bulan kalender WIB sebagai baku UTC naif: 00.00 WIB tanggal 1 = 17.00 UTC hari terakhir bulan sebelumnya."""
    wib = datetime.strptime(kini, FORMAT) + timedelta(hours=WIB_JAM)
    awal = wib.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return (awal - timedelta(hours=WIB_JAM)).strftime(FORMAT)


def persen_otomatis(otomatis: int, total: int) -> int:
    """Persen penempatan otomatis (0-100, dibulatkan). Tanpa penempatan = 0, tanpa bagi nol."""
    if total <= 0:
        return 0
    return round(100 * otomatis / total)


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
                      "paket": order["paket"], "dibuat": order["dibuat"],
                      "penempatan": None if p is None else dict(p)})
    return hasil


def identitas(siswa_ids) -> Dict[int, dict]:
    """{siswa_id: {nama, kode, kelas}} dari latihan.db (ro). Berkas tidak ada = kosong; kelas None bila belum diisi."""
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
    kelas = guru_kelas.kelas_siswa(ids)
    return {i: {"nama": nama.get(i, "Anak"), "kode": kode.get(i), "kelas": kelas.get(i)} for i in ids}


def _peta_per_akun(akun_ids, ambil) -> Dict[str, str]:
    """{id_akun: nilai} dari `ambil(kon, id_akun)` pada DB belajar (baca-saja). Galat/kosong = tanpa entri."""
    ids = sorted({str(a) for a in akun_ids if isinstance(a, str) and a})
    if not ids or not Path(database.BAWAAN).exists():
        return {}
    hasil = {}
    try:
        with closing(_belajar_ro()) as kon:
            for akun in ids:
                try:
                    nilai = ambil(kon, akun)
                except (ValueError, sqlite3.Error):
                    continue
                if nilai:
                    hasil[akun] = nilai
    except sqlite3.Error:
        return {}
    return hasil


def kontak_wa(akun_ids) -> Dict[str, str]:
    """{id_akun: nomor WhatsApp orang tua} dari kontak_akun (DB belajar, baca-saja). Galat/absen = tanpa entri."""
    import kontak_akun
    return _peta_per_akun(akun_ids, lambda kon, akun: (kontak_akun.ambil(kon, akun) or {}).get("wa"))


def nama_ortu(akun_ids) -> Dict[str, str]:
    """{id_akun: nama orang tua} dari kontak_nama (DB belajar, baca-saja, admin saja). Galat/absen = tanpa entri."""
    import kontak_nama
    return _peta_per_akun(akun_ids, kontak_nama.ambil)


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


def _cari_kode(kon, teks: str) -> Optional[int]:
    kode = kode_murid.normal(teks)
    return None if kode is None else kode_murid.cari(kon, kode)


def cari(teks: str, orders: List[dict]) -> List[int]:
    """siswa_id yang cocok: kode murid (bentuk bebas), 4 digit terakhir WA orang tua (hanya akun pemesan), atau potongan
    nama (>= 2 huruf). Kode yang tidak ada TIDAK menghentikan pencarian nama (nama bisa berbentuk kode, mis. "Rendra").
    Paling banyak MAKS_HASIL_CARI. Isian tidak pernah digemakan pemanggil kecuali sudah di-escape."""
    teks = (teks or "").strip()[:40]
    if not teks or not Path(database.BAWAAN).exists():
        return []
    with closing(_belajar_ro()) as kon:
        sid = _cari_kode(kon, teks)
        if sid is not None:
            return [sid]
        if len(teks) == 4 and teks.isdigit():
            akun = _wa_cocok(kon, {o["akun_id"] for o in orders}, teks)
            return sorted({o["siswa_id"] for o in orders if o["akun_id"] in akun})[:MAKS_HASIL_CARI]
        if len(teks) < 2:
            return []
        pola_nama = "%" + teks.replace("%", "").replace("_", "") + "%"
        return [int(b[0]) for b in kon.execute("SELECT id FROM siswa WHERE nama LIKE ? AND nama NOT LIKE 'Dihapus-%' "
                                               "ORDER BY nama, id LIMIT ?", (pola_nama, MAKS_HASIL_CARI))]


def log_penempatan(kon, kini: str) -> List[dict]:
    """Penempatan terbaru (yang masih ada), dengan asalnya. Dipakai CSV umum (tanpa filter bulan)."""
    baris = kon.execute(
        "SELECT p.order_id, p.kelompok_id, p.guru_id, p.dibuat, p.dibuat_oleh, o.akun_id, o.siswa_id, o.paket, "
        "k.nama AS nama_kelompok FROM jadwal_penempatan p JOIN kelas_order o ON o.id = p.order_id "
        "LEFT JOIN jadwal_kelompok k ON k.id = p.kelompok_id ORDER BY p.dibuat DESC, p.order_id LIMIT ?",
        (MAKS_LOG,)).fetchall()
    return [{**dict(b), "asal": ASAL_ORANG_TUA if b["dibuat_oleh"] == b["akun_id"] else ASAL_ADMIN} for b in baris]


def _klausa_asal(asal: str) -> str:
    if asal == ASAL_SEMUA:
        return ""
    return " AND " + _KLAUSA_ASAL[asal]


def jumlah_bulan(kon, kini: str, asal: str = ASAL_SEMUA) -> int:
    """COUNT penempatan sejak awal bulan WIB, sesuai tab asal (tanpa batas MAKS_LOG)."""
    baris = kon.execute("SELECT COUNT(*) FROM jadwal_penempatan p JOIN kelas_order o ON o.id = p.order_id "
                        "WHERE p.dibuat >= ?" + _klausa_asal(asal), (awal_bulan_utc(kini),)).fetchone()
    return int(baris[0])


def statistik_bulan(kon, kini: str) -> Dict[str, int]:
    """{total, otomatis} penempatan bulan ini."""
    return {"total": jumlah_bulan(kon, kini), "otomatis": jumlah_bulan(kon, kini, ASAL_OTOMATIS)}


def log_bulan(kon, kini: str, asal: str = ASAL_SEMUA, semua: bool = False) -> List[dict]:
    """Penempatan bulan ini, terbaru dulu, dengan asalnya (tab filter). Paling banyak MAKS_LOG kecuali `semua` (CSV)."""
    baris = kon.execute(
        "SELECT p.order_id, p.kelompok_id, p.guru_id, p.dibuat, p.dibuat_oleh, o.akun_id, o.siswa_id, o.paket, "
        "k.nama AS nama_kelompok FROM jadwal_penempatan p JOIN kelas_order o ON o.id = p.order_id "
        "LEFT JOIN jadwal_kelompok k ON k.id = p.kelompok_id WHERE p.dibuat >= ?" + _klausa_asal(asal) +
        " ORDER BY p.dibuat DESC, p.order_id LIMIT ?",
        (awal_bulan_utc(kini), SEMUA_BARIS if semua else MAKS_LOG)).fetchall()
    return [{**dict(b), "asal": ASAL_ORANG_TUA if b["dibuat_oleh"] == b["akun_id"] else ASAL_ADMIN} for b in baris]


def _pertemuan_oid(kon, kolom: str, nilai: Iterable) -> Dict[int, str]:
    """{pertemuan_id: order_id} dari jadwal_pertemuan (admin-control). kolom: 'id' atau 'order_id' (konstanta internal)."""
    hasil: Dict[int, str] = {}
    for potong in _potong(nilai):
        kueri = "SELECT id, order_id FROM jadwal_pertemuan WHERE %s IN (%s) AND order_id IS NOT NULL" % (
            kolom, _tanda(potong))
        hasil.update({int(pid): oid for pid, oid in kon.execute(kueri, potong)})
    return hasil


def _pertemuan_ganti_sejak(awal: str):
    def _f(kon) -> list:
        if not dsr.ada_tabel(kon, guru_izin.TABEL_PENGGANTI):
            return []
        return [int(b[0]) for b in kon.execute(
            "SELECT DISTINCT pertemuan_id FROM %s WHERE cara = ? AND dibuat >= ?" % guru_izin.TABEL_PENGGANTI,
            (guru_izin.CARA_GANTI_GURU, awal))]
    return _f


def ganti_guru_bulan(kon, kini: str) -> Optional[int]:
    """Order Private yang guru-nya diganti admin sejak awal bulan WIB (distinct order). None = riwayat tak terbaca.
    Riwayat di jadwal-private.db (sesi_pengganti, cara ganti_guru, per pertemuan); pemetaan ke order lewat admin-control."""
    try:
        pertemuan = dsr.dengan_baca(None, _pertemuan_ganti_sejak(awal_bulan_utc(kini)), [])
    except (dsr.GalatJadwalPrivate, sqlite3.Error) as galat:
        _log.warning("riwayat ganti guru tidak terbaca: %s", type(galat).__name__)
        return None
    return len(set(_pertemuan_oid(kon, "id", pertemuan).values()))


def _ganti_terakhir_fn(pertemuan_ids: List[int]):
    def _f(kon) -> dict:
        if not dsr.ada_tabel(kon, guru_izin.TABEL_PENGGANTI):
            return {}
        hasil: Dict[int, str] = {}
        for potong in _potong(pertemuan_ids):
            kueri = ("SELECT pertemuan_id, MAX(dibuat) FROM %s WHERE cara = ? AND pertemuan_id IN (%s) "
                     "GROUP BY pertemuan_id") % (guru_izin.TABEL_PENGGANTI, _tanda(potong))
            hasil.update({int(p): w for p, w in kon.execute(kueri, [guru_izin.CARA_GANTI_GURU] + potong)})
        return hasil
    return _f


def ganti_terakhir(kon, order_ids: Iterable[str]) -> Dict[str, str]:
    """{order_id: waktu UTC baku ganti guru admin terakhir}. Riwayat tak terbaca = kosong (dicatat di log)."""
    peta = _pertemuan_oid(kon, "order_id", sorted(set(order_ids)))
    try:
        dibuat = dsr.dengan_baca(None, _ganti_terakhir_fn(sorted(peta)), {})
    except (dsr.GalatJadwalPrivate, sqlite3.Error) as galat:
        _log.warning("riwayat ganti guru tidak terbaca: %s", type(galat).__name__)
        return {}
    terakhir: Dict[str, str] = {}
    for pid, waktu in dibuat.items():
        oid = peta.get(pid)
        if oid is not None and waktu > terakhir.get(oid, ""):
            terakhir[oid] = waktu
    return terakhir


def teks_jadwal(mulai: List[str]) -> str:
    """'Senin & Rabu pukul 16.00 WIB' dari waktu UTC baku pertemuan, hari diurut Senin dulu (teks sama dengan pilihan)."""
    if not mulai:
        return ""
    waktu = [datetime.strptime(m, FORMAT) + timedelta(hours=WIB_JAM) for m in mulai]
    hari = sorted({w.weekday() for w in waktu})
    nama = " & ".join(pola.NAMA_HARI[h] for h in hari)
    return "%s pukul %s WIB" % (nama, waktu[0].strftime("%H.%M"))


def _ringkas(pertemuan: List[tuple], kini: str) -> dict:
    awal = [mulai for ke, mulai in pertemuan if ke <= JUMLAH_PERTEMUAN_TAMPIL]
    lewat = sum(1 for _, mulai in pertemuan if mulai <= kini)
    return {"jadwal": teks_jadwal(awal), "lewat": lewat, "total": len(pertemuan)}


def ringkas_pertemuan(kon, kolom: str, nilai: Iterable, kini: str) -> Dict[str, dict]:
    """{id: {jadwal, lewat, total}} per order_id atau kelompok_id (kolom konstanta internal). Pertemuan batal diabaikan."""
    kumpul: Dict[str, list] = {}
    for potong in _potong(sorted({str(x) for x in nilai})):
        kueri = ("SELECT %s, ke, mulai FROM jadwal_pertemuan WHERE dibatalkan = 0 AND %s IN (%s) ORDER BY %s, ke"
                 % (kolom, kolom, _tanda(potong), kolom))
        for kid, ke, mulai in kon.execute(kueri, potong):
            kumpul.setdefault(kid, []).append((int(ke), mulai))
    return {kid: _ringkas(sorted(v), kini) for kid, v in kumpul.items()}


def perlu_admin(orders: List[dict], kini: str) -> List[dict]:
    """Antrean: permintaan terbuka (jam penuh, dll.) + order aktif tanpa jadwal. Satu baris per order, dengan jenisnya."""
    import guru_usul_pindah
    terbuka = oto.minta_admin_terbuka()
    minta = {m["order_id"]: m for m in terbuka if not guru_usul_pindah.adalah_usul(m)}
    usul = {m["order_id"]: m for m in terbuka if guru_usul_pindah.adalah_usul(m)}
    hasil = []
    for o in orders:
        if o["order_id"] in usul:  # usul guru pindah kelompok: anak SUDAH ditempatkan, admin memindah lalu Tandai selesai
            m = usul[o["order_id"]]
            hasil.append({**o, "alasan": m["rincian"], "minta_id": m["id"], "batas": None, "jenis": JENIS_USUL})
        if o["penempatan"] is not None:
            continue
        m = minta.get(o["order_id"])
        if m is not None:
            batas = (datetime.strptime(m["dibuat"], FORMAT) + timedelta(hours=24)).strftime(FORMAT)
            hasil.append({**o, "alasan": "Jam pilihan penuh: %s" % m["rincian"], "minta_id": m["id"], "batas": batas,
                          "jenis": JENIS_JAM_PENUH})
        else:
            alasan = "Belum pilih jadwal" if o["paket"] == "private" else "Belum pilih kelompok"
            hasil.append({**o, "alasan": alasan, "minta_id": None, "batas": None, "jenis": JENIS_BELUM})
    return sorted(hasil, key=lambda x: (x["minta_id"] is None, x["batas"] or ""))


def sesi_mendatang_order(kon, order_id: str, kini: str) -> List[dict]:
    return [dict(b) for b in kon.execute("SELECT id, ke, mulai, menit FROM jadwal_pertemuan WHERE order_id=? "
                                         "AND dibatalkan=0 AND mulai>? ORDER BY ke", (order_id, kini))]


def buka_admin():
    return js.buka(admin_store.BAWAAN)
