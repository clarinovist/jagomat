"""Izin guru per tanggal + sesi pengganti (Fase 2 sisa mockup, keputusan Pemilik K-D 29 Nov 2026).

Tabel aditif append-only di `jadwal-private.db` lewat `jadwal_private_dasar.DDL_TAMBAHAN` (VERSI_SKEMA tidak naik, berkas
lama tetap sah, validator backup cukup subset). Modul sengaja bukan berkas `*store*` (kontrak recovery tidak bergeser).

- `guru_izin`: guru mengajukan izin seharian untuk satu tanggal WIB (alasan <= 200 karakter, tanpa data anak). Paling
  lambat H-2: tanggal izin harus >= tanggal WIB hari ini + `HARI_MINIMAL` (angka dari Pengaturan les).
- `guru_izin_putusan`: admin menyetujui/menolak, atau guru membatalkan selama masih menunggu. Satu putusan per izin.
- `sesi_pengganti`: admin memilih guru pengganti per pertemuan terdampak (baris terbaru per pertemuan berlaku;
  `guru_id` NULL = dikembalikan ke guru asal). Pengganti hanya mengajar dan mencatat sesi itu; tidak memberi akses
  profil murid. Penanganan "jadwal ulang dengan orang tua" dicatat dengan `cara`='jadwal_ulang' (guru NULL).
- `pertemuan_dilepas` (ditulis `jadwal_lepas`): penempatan Private dilepas; baris `sesi_pengganti` pertemuan itu sampai
  `batas_pengganti` diabaikan, karena id pertemuannya bisa terpakai ulang untuk anak lain.
Status izin: menunggu (tanpa putusan), disetujui, ditolak, dibatalkan.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Dict, FrozenSet, List, Optional, Tuple

import auth
import jadwal_dasar as jd
import jadwal_private_dasar as dsr

TABEL_IZIN = "guru_izin"
TABEL_PUTUSAN = "guru_izin_putusan"
TABEL_PENGGANTI = "sesi_pengganti"
TABEL_DILEPAS = "pertemuan_dilepas"
ALASAN_MAKS = 200
HARI_MINIMAL_BAWAAN = 2
MAKS_HARI_MAJU = 90
MAKS_MENUNGGU_PER_GURU = 10
STATUS_MENUNGGU = "menunggu"
PUTUSAN_SETUJU = "disetujui"
PUTUSAN_TOLAK = "ditolak"
PUTUSAN_BATAL = "dibatalkan"
PUTUSAN_SAH = (PUTUSAN_SETUJU, PUTUSAN_TOLAK, PUTUSAN_BATAL)
CARA_PENGGANTI = "pengganti"
CARA_JADWAL_ULANG = "jadwal_ulang"
CARA_GANTI_GURU = "ganti_guru"
CARA_SAH = (CARA_PENGGANTI, CARA_JADWAL_ULANG, CARA_GANTI_GURU)
CARA_BERGURU = (CARA_PENGGANTI, CARA_GANTI_GURU)
PESAN_TANGGAL = "Tanggal izin paling cepat H-%d dan paling jauh 90 hari lagi."
PESAN_ALASAN = "Alasan wajib diisi, paling banyak 200 karakter."
PESAN_SUDAH_ADA = "Sudah ada izin untuk tanggal itu."
PESAN_SUDAH_DIPUTUS = "Izin ini sudah diputuskan."
PESAN_BATAS = "Terlalu banyak izin menunggu keputusan."
_POLA_TANGGAL = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")

DDL = dsr.DDL_IZIN_GURU


@dataclass(frozen=True)
class Izin:
    id: int
    guru_id: str
    tanggal: str
    alasan: str
    dibuat: str
    status: str


def _periksa_akun(nilai, nama: str) -> str:
    if not auth.id_akun_sah(nilai):
        raise jd.JadwalTidakSah("%s tidak sah" % nama)
    return nilai


def _periksa_oleh(oleh) -> str:
    if type(oleh) is not str or not 1 <= len(oleh) <= 64:
        raise jd.JadwalTidakSah("pelaku tidak sah")
    return oleh


def periksa_tanggal(tanggal, kini_baku: str, hari_minimal: int) -> str:
    """Tanggal WIB `YYYY-MM-DD` yang >= hari ini + `hari_minimal` dan <= 90 hari lagi. Selain itu JadwalTidakSah."""
    if type(tanggal) is not str or _POLA_TANGGAL.fullmatch(tanggal) is None:
        raise jd.JadwalTidakSah(PESAN_TANGGAL % hari_minimal)
    try:
        tgl = date.fromisoformat(tanggal)
    except ValueError:
        raise jd.JadwalTidakSah(PESAN_TANGGAL % hari_minimal) from None
    hari_ini = jd.tanggal_wib(kini_baku)
    if not hari_ini + timedelta(days=hari_minimal) <= tgl <= hari_ini + timedelta(days=MAKS_HARI_MAJU):
        raise jd.JadwalTidakSah(PESAN_TANGGAL % hari_minimal)
    return tanggal


def periksa_alasan(alasan) -> str:
    if type(alasan) is not str:
        raise jd.JadwalTidakSah(PESAN_ALASAN)
    bersih = " ".join(alasan.split())
    if not 1 <= len(bersih) <= ALASAN_MAKS or any(ord(c) < 32 for c in bersih):
        raise jd.JadwalTidakSah(PESAN_ALASAN)
    return bersih


_SQL_IZIN = ("SELECT i.id, i.guru_id, i.tanggal, i.alasan, i.dibuat, COALESCE(p.putusan, 'menunggu') AS status "
             "FROM guru_izin i LEFT JOIN guru_izin_putusan p ON p.izin_id = i.id")


def _izin(baris) -> Izin:
    return Izin(int(baris["id"]), baris["guru_id"], baris["tanggal"], baris["alasan"], baris["dibuat"], baris["status"])


def ajukan(guru_id: str, tanggal, alasan, *, kini: str, hari_minimal: int = HARI_MINIMAL_BAWAAN, path=None) -> int:
    """Guru mengajukan izin seharian. Tanggal yang sudah punya izin menunggu/disetujui = JadwalKonflik."""
    guru = _periksa_akun(guru_id, "guru")
    tgl = periksa_tanggal(tanggal, kini, hari_minimal)
    teks = periksa_alasan(alasan)
    with dsr.dengan_tulis(path, buat=True) as kon:
        ada = kon.execute(_SQL_IZIN + " WHERE i.guru_id=? AND i.tanggal=? AND COALESCE(p.putusan,'menunggu') IN "
                          "('menunggu','disetujui')", (guru, tgl)).fetchone()
        if ada is not None:
            raise jd.JadwalKonflik(PESAN_SUDAH_ADA)
        menunggu = kon.execute("SELECT COUNT(*) FROM guru_izin i LEFT JOIN guru_izin_putusan p ON p.izin_id=i.id "
                               "WHERE i.guru_id=? AND p.id IS NULL", (guru,)).fetchone()[0]
        if menunggu >= MAKS_MENUNGGU_PER_GURU:
            raise jd.JadwalKonflik(PESAN_BATAS)
        return kon.execute("INSERT INTO guru_izin (guru_id, tanggal, alasan, dibuat) VALUES (?,?,?,?)",
                           (guru, tgl, teks, kini)).lastrowid


def putus(izin_id: int, putusan: str, *, oleh: str, kini: str, guru_pemilik: Optional[str] = None, path=None) -> Izin:
    """Putuskan izin menunggu. `guru_pemilik` diisi = guru membatalkan miliknya sendiri (hanya 'dibatalkan'); izin
    milik guru lain diperlakukan tidak ada (JadwalTidakDitemukan) tanpa tulis."""
    if type(izin_id) is not int or izin_id < 1 or putusan not in PUTUSAN_SAH:
        raise jd.JadwalTidakSah("putusan tidak sah")
    if guru_pemilik is not None and putusan != PUTUSAN_BATAL:
        raise jd.JadwalTidakSah("putusan tidak sah")
    aktor = _periksa_oleh(oleh)
    with dsr.dengan_tulis(path, buat=True) as kon:
        baris = kon.execute(_SQL_IZIN + " WHERE i.id=?", (izin_id,)).fetchone()
        if baris is None or (guru_pemilik is not None and baris["guru_id"] != guru_pemilik):
            raise jd.JadwalTidakDitemukan()
        if baris["status"] != STATUS_MENUNGGU:
            raise jd.JadwalKonflik(PESAN_SUDAH_DIPUTUS)
        kon.execute("INSERT INTO guru_izin_putusan (izin_id, putusan, oleh, dibuat) VALUES (?,?,?,?)",
                    (izin_id, putusan, aktor, kini))
        return Izin(*(_izin(baris).__dict__[k] for k in ("id", "guru_id", "tanggal", "alasan", "dibuat")), putusan)


def tetapkan_pengganti(pertemuan_id: int, *, izin_id: Optional[int], cara: str, guru_id: Optional[str], oleh: str,
                       kini: str, path=None) -> None:
    """Catat penanganan satu pertemuan terdampak (pemanggil sudah memeriksa guru kosong dan cocok)."""
    if type(pertemuan_id) is not int or pertemuan_id < 1 or cara not in CARA_SAH:
        raise jd.JadwalTidakSah("pertemuan tidak sah")
    guru = _periksa_akun(guru_id, "guru") if cara in CARA_BERGURU else None
    if cara == CARA_JADWAL_ULANG and guru_id is not None:
        raise jd.JadwalTidakSah("pertemuan tidak sah")
    aktor = _periksa_oleh(oleh)
    with dsr.dengan_tulis(path, buat=True) as kon:
        if izin_id is not None and kon.execute("SELECT 1 FROM guru_izin WHERE id=?", (izin_id,)).fetchone() is None:
            raise jd.JadwalTidakDitemukan()
        kon.execute("INSERT INTO sesi_pengganti (pertemuan_id, izin_id, cara, guru_id, oleh, dibuat) VALUES "
                    "(?,?,?,?,?,?)", (pertemuan_id, izin_id, cara, guru, aktor, kini))


def _baca(path, fungsi, kosong):
    def _jalan(kon):
        if not dsr.ada_tabel(kon, TABEL_IZIN):
            return kosong
        return fungsi(kon)
    return dsr.dengan_baca(path, _jalan, kosong)


def izin_guru(guru_id: str, *, batas: int = 20, path=None) -> List[Izin]:
    guru = _periksa_akun(guru_id, "guru")
    return _baca(path, lambda kon: [_izin(b) for b in kon.execute(
        _SQL_IZIN + " WHERE i.guru_id=? ORDER BY i.tanggal DESC, i.id DESC LIMIT ?", (guru, batas))], [])


def izin_menunggu(*, path=None) -> List[Izin]:
    return _baca(path, lambda kon: [_izin(b) for b in kon.execute(
        _SQL_IZIN + " WHERE p.id IS NULL ORDER BY i.tanggal, i.id")], [])


def izin_disetujui_sejak(tanggal_awal: str, *, path=None) -> List[Izin]:
    return _baca(path, lambda kon: [_izin(b) for b in kon.execute(
        _SQL_IZIN + " WHERE p.putusan='disetujui' AND i.tanggal>=? ORDER BY i.tanggal, i.id", (tanggal_awal,))], [])


def ambil(izin_id: int, *, path=None) -> Optional[Izin]:
    if type(izin_id) is not int or izin_id < 1:
        return None
    return _baca(path, lambda kon: next((_izin(b) for b in kon.execute(_SQL_IZIN + " WHERE i.id=?", (izin_id,))),
                                        None), None)


def hari_izin(tanggal_awal: str, tanggal_akhir: str, *, path=None) -> FrozenSet[Tuple[str, date]]:
    """(guru, tanggal) izin DISETUJUI dalam rentang tanggal WIB inklusif, untuk `kapasitas`."""
    def _f(kon):
        return frozenset((b["guru_id"], date.fromisoformat(b["tanggal"])) for b in kon.execute(
            _SQL_IZIN + " WHERE p.putusan='disetujui' AND i.tanggal BETWEEN ? AND ?", (tanggal_awal, tanggal_akhir)))
    return _baca(path, _f, frozenset())


def _cte_berlaku(kon) -> str:
    """CTE `pengganti_berlaku`: baris `sesi_pengganti` yang belum dipadamkan pelepasan pertemuannya.

    Berkas lama tanpa tabel `pertemuan_dilepas` belum pernah melepas apa pun: semua baris berlaku.
    """
    saring = ""
    if dsr.ada_tabel(kon, TABEL_DILEPAS):
        saring = (" WHERE id > COALESCE((SELECT MAX(d.batas_pengganti) FROM pertemuan_dilepas d "
                  "WHERE d.pertemuan_id = sesi_pengganti.pertemuan_id), 0)")
    return "WITH pengganti_berlaku AS (SELECT * FROM sesi_pengganti%s) " % saring


def penanganan(*, path=None) -> Dict[int, dict]:
    """{pertemuan_id: {cara, guru_id, izin_id, dibuat}} baris TERBARU per pertemuan."""
    def _f(kon):
        if not dsr.ada_tabel(kon, TABEL_PENGGANTI):
            return {}
        return {int(b["pertemuan_id"]): {"cara": b["cara"], "guru_id": b["guru_id"], "izin_id": b["izin_id"],
                                         "dibuat": b["dibuat"]}
                for b in kon.execute(_cte_berlaku(kon) +
                                     "SELECT s.* FROM pengganti_berlaku s JOIN (SELECT pertemuan_id, MAX(id) AS id "
                                     "FROM pengganti_berlaku GROUP BY pertemuan_id) t ON t.id = s.id")}
    return _baca(path, _f, {})


def ganti_guru_terbaru(*, path=None) -> Dict[int, Tuple[int, str]]:
    """{pertemuan_id: (id baris, guru baru)} baris ganti guru admin TERBARU per pertemuan.

    Hanya baris cara ganti_guru: izin/jadwal ulang sesudahnya tidak menutupi pemegang order (keputusan 2 Des 2026).
    """
    def _f(kon):
        if not dsr.ada_tabel(kon, TABEL_PENGGANTI):
            return {}
        return {int(b[0]): (int(b[1]), b[2]) for b in kon.execute(
            _cte_berlaku(kon) +
            "SELECT s.pertemuan_id, s.id, s.guru_id FROM pengganti_berlaku s JOIN (SELECT pertemuan_id, MAX(id) AS id "
            "FROM pengganti_berlaku WHERE cara=? GROUP BY pertemuan_id) t ON t.id = s.id WHERE s.guru_id IS NOT NULL",
            (CARA_GANTI_GURU,))}
    return _baca(path, _f, {})


def ganti_guru_sejak(batas: str, *, path=None) -> List[Tuple[int, int, str, str]]:
    """Semua baris ganti guru admin dengan `dibuat` >= batas, urut id: (id, pertemuan_id, guru_id, dibuat).

    Berbeda dari `ganti_guru_terbaru`, SETIAP baris dikembalikan: satu batch (satu transaksi `tetapkan_banyak`)
    adalah beberapa baris dengan `dibuat` sama, satu per pertemuan.
    """
    def _f(kon):
        if not dsr.ada_tabel(kon, TABEL_PENGGANTI):
            return []
        return [(int(b[0]), int(b[1]), b[2], b[3]) for b in kon.execute(
            _cte_berlaku(kon) +
            "SELECT id, pertemuan_id, guru_id, dibuat FROM pengganti_berlaku WHERE cara=? AND guru_id IS NOT NULL "
            "AND dibuat>=? ORDER BY id", (CARA_GANTI_GURU, batas))]
    return dsr.dengan_baca(path, _f, [])


def pengganti_aktif(*, path=None) -> Dict[int, str]:
    """{pertemuan_id: guru efektif} untuk penanganan terbaru bercara 'pengganti' (izin) atau 'ganti_guru' (admin)."""
    return {pid: v["guru_id"] for pid, v in penanganan(path=path).items()
            if v["cara"] in CARA_BERGURU and v["guru_id"]}


def tetapkan_banyak(pertemuan_ids, *, cara: str, guru_id: str, oleh: str, kini: str, path=None) -> int:
    """Satu transaksi: guru efektif baru untuk beberapa pertemuan sekaligus (ganti guru mulai sesi berikutnya)."""
    if cara != CARA_GANTI_GURU or not pertemuan_ids:
        raise jd.JadwalTidakSah("pertemuan tidak sah")
    guru = _periksa_akun(guru_id, "guru")
    aktor = _periksa_oleh(oleh)
    ids = [int(p) for p in pertemuan_ids]
    if any(p < 1 for p in ids):
        raise jd.JadwalTidakSah("pertemuan tidak sah")
    with dsr.dengan_tulis(path, buat=True) as kon:
        for pid in ids:
            kon.execute("INSERT INTO sesi_pengganti (pertemuan_id, izin_id, cara, guru_id, oleh, dibuat) VALUES "
                        "(?,NULL,?,?,?,?)", (pid, cara, guru, aktor, kini))
    return len(ids)
