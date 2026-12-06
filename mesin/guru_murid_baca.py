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
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional, Tuple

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
MAKS_ANAK_AKUN = 100  # daftar anak akun (K2): baris paling banyak per halaman
BARU_HARI = 14  # order paket ke-1 yang akses pertamanya mulai < BARU_HARI hari lalu berstatus Baru
MAKS_SISA_HAMPIR = 2  # sisa sesi <= ini berstatus Hampir selesai
PAKET_TABEL = ("private", "mini")  # paket yang tampil di tabel Murid v2 (Mini sejak 7 Des 2026)
URUT_SESI = "sesi"  # satu-satunya kolom urut tabel Murid (?urut=)
ARAH_NAIK = "naik"
ARAH_TURUN = "turun"
_FORMAT_WAKTU = "%Y-%m-%dT%H:%M:%S"
_POTONG_IN = 500  # id per kueri IN, di bawah batas variabel SQLite lama
_SQL_MURID = (
    "SELECT p.order_id, p.kelompok_id, p.guru_id AS guru_p, k.guru_id AS guru_k, k.nama AS nama_kelompok, "
    "o.akun_id, o.siswa_id, o.paket FROM jadwal_penempatan p JOIN kelas_order o ON o.id = p.order_id "
    "LEFT JOIN jadwal_kelompok k ON k.id = p.kelompok_id"
)


def _guru_ganti_per_order(kon_jadwal) -> Optional[dict]:
    """{order_id: guru hasil ganti guru TERAKHIR} (keputusan 2 Des: guru asal kehilangan akses penugasan).

    Galat baca riwayat ganti guru -> None (pemanggil fail-closed: pemegang order tidak bisa dipastikan).
    """
    try:
        ganti = guru_izin.ganti_guru_terbaru()
    except (dsr.GalatJadwalPrivate, OSError) as galat:
        _log.warning("riwayat ganti guru tidak terbaca: %s", type(galat).__name__)
        return None
    if not ganti:
        return {}
    tanda = ",".join("?" * len(ganti))
    terakhir = {}
    for pid, order_id in kon_jadwal.execute(
            "SELECT id, order_id FROM jadwal_pertemuan WHERE order_id IS NOT NULL AND id IN (%s)" % tanda,
            sorted(ganti)):
        kunci = ganti[pid][0]
        if order_id not in terakhir or kunci > terakhir[order_id][0]:
            terakhir[order_id] = (kunci, ganti[pid][1])
    return {order_id: guru for order_id, (_, guru) in terakhir.items()}


guru_ganti_per_order = _guru_ganti_per_order  # alias publik (serah-terima guru nonaktif)


def _aktif(kon, order_id: str, kini: str) -> bool:
    order = ks.baris_order(kon, order_id)
    return order is not None and ks.status_dari(order, ks.fakta_order(kon, order_id), kini) == kd.STATUS_AKTIF


def murid_saya(kon_jadwal, guru_id: str, kini) -> List[dict]:
    """Semua murid (order aktif berpenempatan) milik guru ini.

    Guru efektif order = guru hasil ganti guru admin TERAKHIR bila ada; selain itu guru penempatan/kelompok. Guru asal
    yang digantikan permanen tidak lagi memegang order itu (keputusan 2 Des 2026); pengganti izin tidak dihitung.
    """
    waktu = kd.ke_baku(kini)
    ganti = _guru_ganti_per_order(kon_jadwal)
    if ganti is None:
        return []
    hasil = []
    for b in kon_jadwal.execute(_SQL_MURID + " ORDER BY p.dibuat DESC").fetchall():
        if b["order_id"] in ganti:
            milik = ganti[b["order_id"]] == guru_id
        else:
            milik = b["guru_p"] == guru_id or b["guru_k"] == guru_id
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


_SQL_ANAK_AKUN = "SELECT id, nama FROM siswa WHERE pemilik = ? ORDER BY nama COLLATE NOCASE, id"


def _rinci_anak(kon, siswa_id: int, nama: str) -> dict:
    import guru_murid_profil
    kode = kode_murid.ambil_banyak(kon, [siswa_id]).get(siswa_id)
    return {"siswa_id": siswa_id, "nama": nama, "kode": kode or "Belum ada kode",
            "kelas": guru_murid_profil.kelas_sekolah(kon, siswa_id) or "–"}


def anak_akun_v2(pengguna: str, kecuali_siswa_ids=()) -> Tuple[List[dict], int]:
    """Anak yang terdaftar langsung di akun guru (`siswa.pemilik`), di luar murid Private yang sudah tampil.

    Kembali (daftar paling banyak `MAKS_ANAK_AKUN`, total sebelum dipotong). Baca-saja dari DB belajar; DB tidak ada
    atau tak terbaca -> ([], 0) dan galat dicatat.
    """
    if not pengguna or not Path(database.BAWAAN).exists():
        return [], 0
    kecuali = {int(i) for i in kecuali_siswa_ids}
    try:
        with closing(_belajar_ro()) as kon:
            sisa = [b for b in kon.execute(_SQL_ANAK_AKUN, (pengguna,)).fetchall() if int(b["id"]) not in kecuali]
            tampil = [_rinci_anak(kon, int(b["id"]), b["nama"]) for b in sisa[:MAKS_ANAK_AKUN]]
    except sqlite3.Error as galat:
        _log.warning("anak akun guru tidak terbaca: %s", type(galat).__name__)
        return [], 0
    return tampil, len(sisa)


def anak_profil(kon, siswa_id: int) -> Optional[dict]:
    """Identitas satu anak untuk profil berbasis anak (K2); None bila anak tidak ada. Tanpa tulis."""
    baris = kon.execute("SELECT nama FROM siswa WHERE id=?", (siswa_id,)).fetchone()
    return None if baris is None else _rinci_anak(kon, siswa_id, baris["nama"])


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


def _paket_ke(kon_jadwal, akun_id: str, siswa_id: int, paket: str, order_id: str) -> int:
    """Urutan order lunas anak ini pada `paket` sampai `order_id`."""
    baris = kon_jadwal.execute(
        "SELECT o.id FROM kelas_order o JOIN kelas_verifikasi v ON v.order_id=o.id "
        "WHERE o.akun_id=? AND o.siswa_id=? AND o.paket=? AND v.keputusan='setuju' "
        "ORDER BY o.dibuat, o.id",
        (akun_id, siswa_id, paket),
    ).fetchall()
    for idx, b in enumerate(baris, 1):
        if b["id"] == order_id:
            return idx
    return 1


def _baru_pindahan(kon_jadwal, guru_id: str, order_id: str, kini: str) -> bool:
    try:
        tangan = guru_izin.penanganan()
    except (dsr.GalatJadwalPrivate, OSError):
        return False
    pids = [pid for pid, v in tangan.items()
            if v["cara"] == guru_izin.CARA_GANTI_GURU and v["guru_id"] == guru_id]
    if not pids:
        return False
    rows = kon_jadwal.execute(
        "SELECT id FROM jadwal_pertemuan WHERE order_id=? AND id IN (%s)" % ",".join("?" * len(pids)),
        [order_id] + pids,
    ).fetchall()
    if not rows:
        return False
    kini_dt = datetime.strptime(kini, "%Y-%m-%dT%H:%M:%S")
    for r in rows:
        dibuat = tangan[int(r[0])].get("dibuat")
        if dibuat:
            try:
                if (kini_dt - datetime.strptime(dibuat, "%Y-%m-%dT%H:%M:%S")) < timedelta(days=14):
                    return True
            except ValueError:
                pass
    return False


def _order_baru(kon_jadwal, order_id: str, kini: str) -> bool:
    """Akses pertama order mulai kurang dari BARU_HARI hari lalu (`kelas_akses.mulai`); tanpa akses = tidak baru."""
    baris = kon_jadwal.execute("SELECT mulai FROM kelas_akses WHERE order_id=?", (order_id,)).fetchone()
    if baris is None:
        return False
    try:
        umur = datetime.strptime(kini, _FORMAT_WAKTU) - datetime.strptime(baris["mulai"], _FORMAT_WAKTU)
    except ValueError:
        _log.warning("tanggal mulai akses order tidak terbaca")
        return False
    return timedelta(0) <= umur < timedelta(days=BARU_HARI)


def tentukan_status(baru: bool, sisa: int, total: int) -> str:
    """Status murid dari data: Baru/pindahan, lalu Hampir selesai (sisa sesi kecil), lalu Aktif."""
    if baru:
        return "baru_pindahan"
    if total > 0 and sisa <= MAKS_SISA_HAMPIR:
        return "hampir_selesai"
    return "aktif"


def status_murid(kon_jadwal, murid: dict, guru_id: str, kini: str, titik: list, paket_ke: int) -> str:
    """Satu sumber status untuk daftar Murid dan kepala profil: pindahan (ganti guru) atau order paket ke-1 yang baru mulai."""
    sesi_total = len(titik)
    sesi_selesai = sum(1 for t in titik if t["sudah_mulai"])
    baru = _baru_pindahan(kon_jadwal, guru_id, murid["order_id"], kini) or (
        paket_ke == 1 and _order_baru(kon_jadwal, murid["order_id"], kini))
    return tentukan_status(bool(baru), max(0, sesi_total - sesi_selesai), sesi_total)


def _progress_fokus(tugas: list) -> Optional[int]:
    selesai = [t for t in tugas if t.get("selesai") and t.get("jumlah") and t.get("benar") is not None]
    if not selesai:
        return None
    total = sum(int(t["jumlah"]) for t in selesai)
    if total <= 0:
        return None
    return round(100 * sum(int(t["benar"]) for t in selesai) / total)


def daftar_tabel_v2(kon_jadwal, guru_id: str, kini) -> List[dict]:
    """Murid Private dan Mini Class guru ini untuk tabel Murid v2, terurut sesi berikutnya terdekat (tanpa sesi
    berikutnya di akhir). Anak Mini ikut sejak keputusan Pemilik 7 Des 2026; kepemilikan tetap `murid_saya`."""
    waktu = kd.ke_baku(kini)
    murid = [m for m in murid_saya(kon_jadwal, guru_id, waktu) if m.get("paket") in PAKET_TABEL]
    if not murid:
        return []
    identitas = nama_dan_kode(m["siswa_id"] for m in murid)
    kon_b = _belajar_ro() if Path(database.BAWAAN).exists() else None
    try:
        hasil = [_baris_private(kon_jadwal, kon_b, m, identitas, guru_id, waktu) for m in murid]
    finally:
        if kon_b is not None:
            kon_b.close()
    return sorted(hasil, key=lambda r: (r["sesi_berikutnya"] or "9999-99-99T99:99:99", r["nama"].casefold()))


def _baris_private(kon_jadwal, kon_b, m: dict, identitas: dict, guru_id: str, waktu: str) -> dict:
    import guru_murid_profil
    sid = int(m["siswa_id"])
    info = identitas.get(sid, {})
    try:
        titik = ortu.perjalanan_untuk_anak(kon_jadwal, m["akun_id"], sid, waktu)
    except Exception:  # noqa: BLE001
        titik = []
    berikut = guru_murid_profil._sesi_berikut(kon_jadwal, m, waktu)
    tugas = _tugas(kon_b, sid, guru_id) if kon_b is not None else []
    kelas = guru_murid_profil.kelas_sekolah(kon_b, sid) if kon_b is not None else None
    paket_ke = _paket_ke(kon_jadwal, m["akun_id"], sid, m["paket"], m["order_id"])
    return {
        "order_id": m["order_id"],
        "paket": m["paket"],
        "nama_kelompok": m.get("nama_kelompok"),
        "siswa_id": sid,
        "nama": info.get("nama", "Anak"),
        "kode": info.get("kode") or "Belum ada kode",
        "kelas": kelas or "–",
        "jadwal": guru_murid_profil.jadwal_ringkas(titik) or "Belum dijadwal",
        "sesi_selesai": sum(1 for t in titik if t["sudah_mulai"]),
        "sesi_total": len(titik),
        "paket_ke": paket_ke,
        "sesi_berikutnya": berikut["mulai"] if berikut else None,
        "progress_fokus": _progress_fokus(tugas),
        "status": status_murid(kon_jadwal, m, guru_id, waktu, titik, paket_ke),
    }


def urut_sah(urut: str, arah: str) -> Tuple[str, str]:
    """Kolom dan arah urut dari query. Hanya `sesi` yang dikenal; nilai lain = bawaan (naik), tanpa galat."""
    if urut != URUT_SESI:
        return "", ARAH_NAIK
    return URUT_SESI, ARAH_TURUN if arah == ARAH_TURUN else ARAH_NAIK


def urutkan_baris(baris: List[dict], arah: str) -> List[dict]:
    """Baris berurut sesi berikutnya (naik/turun); baris tanpa sesi berikutnya selalu di akhir, berurut nama."""
    per_nama = sorted(baris, key=lambda b: b["nama"].casefold())
    ada = [b for b in per_nama if b.get("sesi_berikutnya")]
    tanpa = [b for b in per_nama if not b.get("sesi_berikutnya")]
    return sorted(ada, key=lambda b: b["sesi_berikutnya"], reverse=arah == ARAH_TURUN) + tanpa


_SQL_TERAKHIR = "SELECT siswa_id, MAX(tanggal) FROM sesi WHERE siswa_id IN ({tanda}) GROUP BY siswa_id"
_SQL_PERLU_DEPAN = "SELECT s.siswa_id, COUNT(*) FROM sesi s WHERE s.siswa_id IN ({tanda}) AND ("
_SQL_PERLU_BELAKANG = ") IN ('belum_ditinjau','dibuka','draf','ulang') GROUP BY s.siswa_id"


def _sql_perlu() -> str:
    """Definisi perlu ditinjau yang sama dengan `profile_history.halaman_riwayat` (sumber status sesi tunggal)."""
    import profile_history
    return _SQL_PERLU_DEPAN + profile_history._STATUS + _SQL_PERLU_BELAKANG


def _per_anak(kon, ids: List[int], sql: str) -> dict:
    """Kolom 2 per siswa_id (kolom 1) untuk `sql`, dipotong per _POTONG_IN id."""
    hasil = {}
    for awal in range(0, len(ids), _POTONG_IN):
        potong = ids[awal:awal + _POTONG_IN]
        baris = kon.execute(sql.replace("{tanda}", ",".join("?" * len(potong))), potong).fetchall()
        hasil.update({int(b[0]): b[1] for b in baris})
    return hasil


def ringkasan_diagnosis(siswa_ids) -> dict:
    """{siswa_id: {'terakhir': tanggal sesi terbaru | None, 'perlu': jumlah sesi perlu ditinjau}} dalam dua kueri.

    Sama dengan `guru_diagnosis_baca.sesi_terbaru` dan `jumlah_perlu_tinjauan`. Galat baca dicatat -> {} (kolom "–").
    """
    ids = sorted({int(i) for i in siswa_ids})
    if not ids or not Path(database.BAWAAN).exists():
        return {}
    try:
        with closing(_belajar_ro()) as kon:
            terakhir = _per_anak(kon, ids, _SQL_TERAKHIR)
            perlu = _per_anak(kon, ids, _sql_perlu())
    except sqlite3.Error as galat:
        _log.warning("ringkasan diagnosis murid tidak terbaca: %s", type(galat).__name__)
        return {}
    return {sid: {"terakhir": terakhir.get(sid), "perlu": int(perlu.get(sid, 0))} for sid in ids}


def _penguasaan_topik(tugas: list) -> Optional[List[dict]]:
    """K7: persentase benar per topik dari tugas selesai guru ini; None bila belum ada tugas selesai."""
    kelompok = {}
    for t in tugas:
        if not t.get("selesai") or not t.get("jumlah") or t.get("benar") is None:
            continue
        kunci = t.get("label") or t.get("topik")
        if not kunci:
            continue
        b = kelompok.setdefault(kunci, {"topik": kunci, "benar": 0, "total": 0})
        b["benar"] += int(t["benar"])
        b["total"] += int(t["jumlah"])
    if not kelompok:
        return None
    return [
        {"topik": v["topik"], "persen": round(100 * v["benar"] / v["total"]) if v["total"] else 0,
         "benar": v["benar"], "total": v["total"]}
        for v in sorted(kelompok.values(), key=lambda x: x["topik"])
    ]


def _riwayat_program(kon_jadwal, akun_id: str, siswa_id: int) -> List[dict]:
    baris = kon_jadwal.execute(
        "SELECT o.paket, o.dibuat, MAX(a.berakhir) AS berakhir FROM kelas_order o "
        "JOIN kelas_verifikasi v ON v.order_id=o.id LEFT JOIN kelas_akses a ON a.order_id=o.id "
        "WHERE o.akun_id=? AND o.siswa_id=? AND v.keputusan='setuju' GROUP BY o.id ORDER BY o.dibuat DESC",
        (akun_id, siswa_id),
    ).fetchall()
    return [{"paket": b["paket"], "dibuat": b["dibuat"], "berakhir": b["berakhir"]} for b in baris]


def _daftar_hadir_v2(kon_jadwal, murid: dict, guru_id: str, waktu: str) -> List[dict]:
    import auth
    import guru_catatan_dasar as catatan_sesi
    import guru_pengganti
    import guru_pertemuan_aturan as aturan_p
    import guru_pertemuan_dasar as cat_dasar
    nama_guru = {a["id_akun"]: a.get("pengguna", "Guru") for a in auth.muat_akun() if a.get("id_akun")}
    ganti = guru_pengganti.peta()
    penanganan = {}
    try:
        penanganan = guru_izin.penanganan()
    except (dsr.GalatJadwalPrivate, OSError):
        pass

    if murid.get("kelompok_id"):
        rows = kon_jadwal.execute(
            "SELECT id, ke, mulai, menit, dibatalkan FROM jadwal_pertemuan WHERE kelompok_id=? ORDER BY ke, id",
            (murid["kelompok_id"],),
        ).fetchall()
        id_awal = murid["kelompok_id"]
    else:
        rows = kon_jadwal.execute(
            "SELECT id, ke, mulai, menit, dibatalkan FROM jadwal_pertemuan WHERE order_id=? ORDER BY ke, id",
            (murid["order_id"],),
        ).fetchall()
        id_awal = murid["order_id"]

    hasil = []
    for r in rows:
        pid = int(r["id"])
        ke = int(r["ke"])
        mulai = r["mulai"]
        dibatalkan = bool(r["dibatalkan"])
        pelaksana_id = ganti.get(pid, guru_id)
        jd_ulang = penanganan.get(pid, {}).get("cara") == guru_izin.CARA_JADWAL_ULANG
        kunci = aturan_p.kunci_pertemuan(id_awal, ke)
        status_hadir = None
        topik_label = None
        materi = []
        status_laporan = "belum"
        if mulai <= waktu and not dibatalkan:
            try:
                terkini = cat_dasar.terkini(kunci, mulai)
                status_hadir = terkini["hadir"].get(murid["order_id"])
                if terkini.get("topik"):
                    topik_label = aturan_p.label_topik(terkini["topik"])
            except (cat_dasar.GalatCatatan, ValueError, OSError, sqlite3.Error):
                pass
            try:
                cs = catatan_sesi.terkini_per_siswa(kunci, mulai, [int(murid["siswa_id"])])
                info_cs = cs.get(int(murid["siswa_id"]))
                if info_cs:
                    status_laporan = info_cs["status"]
                    materi = list(info_cs.get("materi") or [])
            except (catatan_sesi.GalatCatatanSesi, ValueError, OSError, sqlite3.Error):
                pass
        boleh_catat = aturan_p.boleh_catat(mulai, int(r["menit"]), dibatalkan, waktu) is None
        hasil.append({
            "pertemuan_id": pid,
            "ke": ke,
            "mulai": mulai,
            "dibatalkan": dibatalkan,
            "jadwal_ulang": jd_ulang,
            "sudah_mulai": mulai <= waktu,
            "status_hadir": status_hadir,
            "guru_pelaksana": nama_guru.get(pelaksana_id, "Guru"),
            "topik": topik_label,
            "materi": materi,
            "status_laporan": status_laporan,
            "pertemuan_href": "/guru/pertemuan/%d" % pid if boleh_catat else None,
        })
    return hasil


def data_tab_v2(kon_jadwal, murid: dict, guru_id: str, kini) -> dict:
    """Data lengkap untuk 5 tab profil murid v2 (order sudah diverifikasi milik `guru_id`) dan kepala profil."""
    waktu = kd.ke_baku(kini)
    dasar_profil = profil(kon_jadwal, murid, guru_id, waktu)
    import guru_serah_terima as st_mod
    serah = st_mod.untuk_guru_order(guru_id, murid["order_id"])
    dasar_profil["serah_terima"] = serah
    sesi_list = _daftar_hadir_v2(kon_jadwal, murid, guru_id, waktu)
    program = _riwayat_program(kon_jadwal, murid["akun_id"], int(murid["siswa_id"]))
    paket_ke = _paket_ke(kon_jadwal, murid["akun_id"], int(murid["siswa_id"]), murid["paket"], murid["order_id"])
    return {
        **dasar_profil,
        "siswa_id": int(murid["siswa_id"]),
        "penguasaan_topik": _penguasaan_topik(dasar_profil["tugas"]),
        "riwayat_program": program,
        "sesi_hadir": sesi_list,
        "status": status_murid(kon_jadwal, murid, guru_id, waktu, dasar_profil["titik"], paket_ke),
        "mulai_ikut": min((r["dibuat"] for r in program), default=None),
    }
