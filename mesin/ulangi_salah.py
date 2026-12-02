"""Ulangi soal salah Latihan Harian (Fase E sisa mockup, keputusan Pemilik 30 Nov 2026, P2): penyimpanan.

Tabel aditif di latihan.db, dipasang lazily di transaksi tulis (pola `lencana_anak`): `schema.py` dan tabel
`harian_*` tidak berubah, sidik kontrak recovery tidak bergeser. Nama modul sengaja bukan stem store/schema.

- Antrean "menunggu" = jawaban SALAH Latihan Harian anak itu sendiri (`harian_jawaban.benar=0` pada `harian_sesi`
  miliknya) yang belum pernah dijawab BENAR di sesi ulangi. Tidak mengambil soal cek kemampuan atau tugas guru.
- Sesi ulangi = maks `MAKS_SOAL` soal dari salah terbaru. Soal TIDAK dirakit ulang: tiap nomor merujuk snapshot
  `harian_soal` lama (penyajian, opsi, kunci, pembahasan beku), jadi isinya sama persis.
- Aturan sama dengan Latihan Harian: satu sesi ulangi berjalan per anak, soal terbuka berurutan, jawab sekali
  (PRIMARY KEY), kunci/pembahasan dibaca HANYA setelah soal terjawab.
- Kepemilikan: semua bacaan memakai `siswa_id` dari sesi server; sesi anak lain = `HarianTidakDitemukan` (404 identik).
Penghapusan akun: `family_deletion` memanggil `hapus_siswa`. Wajib di dalam transaksi tulis pemanggil; tanpa commit.
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from typing import Optional, Tuple

import harian_latihan_store as hs
import visual_contract

MAKS_SOAL = 10
JENDELA_HARI = 30  # KP-8: antrean hanya soal salah 30 hari terakhir (mockup 2 Des tidak mengatur; rekomendasi audit)
DETIK_PER_HARI = 86400
TABEL = ("harian_ulangi_sesi", "harian_ulangi_soal", "harian_ulangi_jawaban")
DDL = (
    "CREATE TABLE IF NOT EXISTS harian_ulangi_sesi (\n"
    "    id INTEGER PRIMARY KEY AUTOINCREMENT,\n"
    "    siswa_id INTEGER NOT NULL REFERENCES siswa(id) ON DELETE CASCADE,\n"
    "    jumlah_soal INTEGER NOT NULL CHECK(jumlah_soal BETWEEN 1 AND 10),\n"
    "    mulai_epoch INTEGER NOT NULL,\n"
    "    selesai_epoch INTEGER,\n"
    "    status TEXT NOT NULL CHECK(status IN ('berjalan','selesai'))\n"
    ")",
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_harian_ulangi_berjalan ON harian_ulangi_sesi(siswa_id) "
    "WHERE status = 'berjalan'",
    "CREATE TABLE IF NOT EXISTS harian_ulangi_soal (\n"
    "    sesi_id INTEGER NOT NULL REFERENCES harian_ulangi_sesi(id) ON DELETE CASCADE,\n"
    "    nomor INTEGER NOT NULL CHECK(nomor BETWEEN 1 AND 10),\n"
    "    sumber_sesi INTEGER NOT NULL,\n"
    "    sumber_nomor INTEGER NOT NULL,\n"
    "    PRIMARY KEY (sesi_id, nomor)\n"
    ")",
    "CREATE TABLE IF NOT EXISTS harian_ulangi_jawaban (\n"
    "    sesi_id INTEGER NOT NULL REFERENCES harian_ulangi_sesi(id) ON DELETE CASCADE,\n"
    "    nomor INTEGER NOT NULL,\n"
    "    pilihan INTEGER NOT NULL CHECK(pilihan BETWEEN 0 AND 3),\n"
    "    benar INTEGER NOT NULL CHECK(benar IN (0,1)),\n"
    "    dijawab_epoch INTEGER NOT NULL,\n"
    "    PRIMARY KEY (sesi_id, nomor)\n"
    ")",
)
# Salah milik anak yang belum pernah benar di ulangi (anak yang sama), terbaru dulu.
_SQL_MENUNGGU = (
    "SELECT j.sesi_id, j.nomor FROM harian_jawaban j JOIN harian_sesi s ON s.id = j.sesi_id "
    "WHERE s.siswa_id = :s AND j.benar = 0 {jendela} {saring} ORDER BY j.dijawab_epoch DESC, j.sesi_id DESC, j.nomor DESC")
_SARING_BENAR = (
    "AND NOT EXISTS (SELECT 1 FROM harian_ulangi_soal u JOIN harian_ulangi_sesi us ON us.id = u.sesi_id "
    "JOIN harian_ulangi_jawaban a ON a.sesi_id = u.sesi_id AND a.nomor = u.nomor "
    "WHERE us.siswa_id = :s AND u.sumber_sesi = j.sesi_id AND u.sumber_nomor = j.nomor AND a.benar = 1)")


@dataclass(frozen=True)
class SesiUlangi:
    id: int
    status: str
    jumlah_soal: int
    terjawab: int

    @property
    def berjalan(self) -> bool:
        return self.status == hs.STATUS_BERJALAN

    @property
    def nomor_berikut(self) -> int:
        return min(self.terjawab + 1, self.jumlah_soal)


def ada(kon) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='harian_ulangi_jawaban'").fetchone() \
        is not None


def _ada_harian(kon) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='harian_jawaban'").fetchone() is not None


def _pasang(kon) -> None:
    for ddl in DDL:
        kon.execute(ddl)


def menunggu(kon, siswa_id: int, sekarang: Optional[int] = None) -> Tuple[Tuple[int, int], ...]:
    """(sesi harian, nomor) salah anak ini yang masih menunggu, terbaru dulu. Hanya membaca.

    `sekarang` (epoch detik) diisi = hanya salah dalam `JENDELA_HARI` hari terakhir; None = tanpa batas waktu.
    """
    if not _ada_harian(kon):
        return ()
    saring = _SARING_BENAR if ada(kon) else ""
    jendela = "" if sekarang is None else "AND j.dijawab_epoch >= :batas"
    param = {"s": siswa_id}
    if sekarang is not None:
        param["batas"] = int(sekarang) - JENDELA_HARI * DETIK_PER_HARI
    return tuple((int(a), int(b)) for a, b in kon.execute(_SQL_MENUNGGU.format(saring=saring, jendela=jendela), param))


def jumlah_menunggu(kon, siswa_id: int, sekarang: Optional[int] = None) -> int:
    return len(menunggu(kon, siswa_id, sekarang))


_SELECT_SESI = ("SELECT s.id, s.status, s.jumlah_soal, (SELECT COUNT(*) FROM harian_ulangi_jawaban j "
                "WHERE j.sesi_id = s.id) AS terjawab FROM harian_ulangi_sesi s ")


def _ke_sesi(baris) -> SesiUlangi:
    return SesiUlangi(int(baris[0]), baris[1], int(baris[2]), int(baris[3]))


def sesi_berjalan(kon, siswa_id: int) -> Optional[SesiUlangi]:
    if not ada(kon):
        return None
    baris = kon.execute(_SELECT_SESI + "WHERE s.siswa_id = ? AND s.status = 'berjalan'", (siswa_id,)).fetchone()
    return None if baris is None else _ke_sesi(baris)


def ambil_sesi(kon, siswa_id: int, sesi_id: int) -> SesiUlangi:
    """Sesi ulangi milik anak ini; selain itu `HarianTidakDitemukan` (identik untuk id asing dan id tak ada)."""
    baris = kon.execute(_SELECT_SESI + "WHERE s.id = ? AND s.siswa_id = ?", (sesi_id, siswa_id)).fetchone() \
        if ada(kon) else None
    if baris is None:
        raise hs.HarianTidakDitemukan(sesi_id)
    return _ke_sesi(baris)


def mulai(kon, siswa_id: int, sekarang: int) -> Optional[Tuple[SesiUlangi, bool]]:
    """Lanjutkan sesi ulangi berjalan, atau buat baru dari maks 10 salah terbaru: (sesi, baru). None = tidak ada antrean.

    Gerbang langganan ditegakkan pemanggil SEBELUM fungsi ini (`ulangi_http`).
    """
    hs._wajib_transaksi(kon)
    berjalan = sesi_berjalan(kon, siswa_id)
    if berjalan is not None:
        return berjalan, False
    antre = menunggu(kon, siswa_id, sekarang)[:MAKS_SOAL]
    if not antre:
        return None
    _pasang(kon)
    sesi_id = kon.execute("INSERT INTO harian_ulangi_sesi (siswa_id, jumlah_soal, mulai_epoch, status) "
                          "VALUES (?, ?, ?, 'berjalan')", (siswa_id, len(antre), sekarang)).lastrowid
    for nomor, (sumber, sumber_nomor) in enumerate(antre, start=1):
        kon.execute("INSERT INTO harian_ulangi_soal (sesi_id, nomor, sumber_sesi, sumber_nomor) VALUES (?, ?, ?, ?)",
                    (sesi_id, nomor, sumber, sumber_nomor))
    return ambil_sesi(kon, siswa_id, sesi_id), True


def _cek_giliran(sesi: SesiUlangi, nomor) -> None:
    if type(nomor) is not int or not 1 <= nomor <= sesi.jumlah_soal or nomor > sesi.terjawab + 1:
        raise hs.HarianTidakDitemukan(nomor)


def _sumber(kon, siswa_id: int, sesi_id: int, nomor: int):
    """Baris snapshot `harian_soal` untuk nomor ini, hanya bila sumbernya sesi harian anak yang sama."""
    baris = kon.execute(
        "SELECT h.sesi_id, h.nomor FROM harian_ulangi_soal u JOIN harian_soal h "
        "ON h.sesi_id = u.sumber_sesi AND h.nomor = u.sumber_nomor JOIN harian_sesi s ON s.id = h.sesi_id "
        "WHERE u.sesi_id = ? AND u.nomor = ? AND s.siswa_id = ?", (sesi_id, nomor, siswa_id)).fetchone()
    if baris is None:
        raise hs.HarianTidakDitemukan(nomor)
    return int(baris[0]), int(baris[1])


def muat_soal(kon, siswa_id: int, sesi_id: int, nomor: int) -> Tuple[hs.SoalAnak, Optional[hs.UmpanBalik]]:
    """(soal aman, umpan balik atau None). Kunci/pembahasan dibaca hanya bila nomor ini sudah terjawab di ulangi."""
    sesi = ambil_sesi(kon, siswa_id, sesi_id)
    _cek_giliran(sesi, nomor)
    sumber, sumber_nomor = _sumber(kon, siswa_id, sesi_id, nomor)
    aman = kon.execute("SELECT penyajian_json, opsi_json FROM harian_soal WHERE sesi_id = ? AND nomor = ?",
                       (sumber, sumber_nomor)).fetchone()
    soal = hs.SoalAnak(nomor, sesi.jumlah_soal, visual_contract.deserialisasi_penyajian(aman[0]),
                       tuple(json.loads(aman[1])))
    jawaban = kon.execute("SELECT pilihan, benar FROM harian_ulangi_jawaban WHERE sesi_id = ? AND nomor = ?",
                          (sesi_id, nomor)).fetchone()
    if jawaban is None:
        return soal, None
    kunci = kon.execute("SELECT kunci_indeks, pembahasan FROM harian_soal WHERE sesi_id = ? AND nomor = ?",
                        (sumber, sumber_nomor)).fetchone()
    return soal, hs.UmpanBalik(int(jawaban[0]), bool(jawaban[1]), int(kunci[0]), kunci[1])


def jawab(kon, siswa_id: int, sesi_id: int, nomor: int, huruf, sekarang: int) -> hs.HasilJawab:
    """Kunci jawaban nomor ini; jawaban kedua ditolak (`diterima=False`) tanpa efek. Benar = keluar dari antrean."""
    hs._wajib_transaksi(kon)
    if huruf not in hs.HURUF_PILIHAN:
        raise hs.PilihanTidakSah(str(huruf)[:10])
    sesi = ambil_sesi(kon, siswa_id, sesi_id)
    if type(nomor) is not int or not 1 <= nomor <= sesi.jumlah_soal:
        raise hs.HarianTidakDitemukan(nomor)
    if nomor <= sesi.terjawab:
        return hs.HasilJawab(False, None, False)
    _cek_giliran(sesi, nomor)
    sumber, sumber_nomor = _sumber(kon, siswa_id, sesi_id, nomor)
    kunci = kon.execute("SELECT kunci_indeks FROM harian_soal WHERE sesi_id = ? AND nomor = ?",
                        (sumber, sumber_nomor)).fetchone()[0]
    pilihan = hs.HURUF_PILIHAN.index(huruf)
    benar = pilihan == kunci
    try:
        kon.execute("INSERT INTO harian_ulangi_jawaban (sesi_id, nomor, pilihan, benar, dijawab_epoch) "
                    "VALUES (?, ?, ?, ?, ?)", (sesi_id, nomor, pilihan, int(benar), sekarang))
    except sqlite3.IntegrityError:
        return hs.HasilJawab(False, None, False)
    selesai = nomor == sesi.jumlah_soal
    if selesai:
        kon.execute("UPDATE harian_ulangi_sesi SET status = 'selesai', selesai_epoch = ? WHERE id = ? "
                    "AND status = 'berjalan'", (sekarang, sesi_id))
    return hs.HasilJawab(True, benar, selesai)


def ringkasan(kon, siswa_id: int, sesi_id: int) -> Optional[Tuple[int, int]]:
    """(benar, jumlah) sesi ulangi yang sudah selesai; None bila masih berjalan."""
    sesi = ambil_sesi(kon, siswa_id, sesi_id)
    if sesi.berjalan:
        return None
    benar = kon.execute("SELECT COALESCE(SUM(benar), 0) FROM harian_ulangi_jawaban WHERE sesi_id = ?",
                        (sesi_id,)).fetchone()[0]
    return int(benar), sesi.jumlah_soal


def jumlah_benar(kon, siswa_id: int) -> int:
    """Jawaban benar anak ini di sesi ulangi (untuk XP). Tabel belum ada = 0."""
    if not ada(kon):
        return 0
    return int(kon.execute("SELECT COUNT(*) FROM harian_ulangi_jawaban a JOIN harian_ulangi_sesi s ON s.id = a.sesi_id "
                           "WHERE s.siswa_id = ? AND a.benar = 1", (siswa_id,)).fetchone()[0])


def hapus_siswa(kon, siswa_ids) -> None:
    """Penghapusan akun keluarga: buang semua data ulangi anak-anak ini (anak ke induk). Tabel belum ada = tanpa efek."""
    ids = list(siswa_ids)
    if not ids or not ada(kon):
        return
    q = ",".join("?" for _ in ids)
    sesi = "(SELECT id FROM harian_ulangi_sesi WHERE siswa_id IN (%s))" % q
    kon.execute("DELETE FROM harian_ulangi_jawaban WHERE sesi_id IN " + sesi, ids)
    kon.execute("DELETE FROM harian_ulangi_soal WHERE sesi_id IN " + sesi, ids)
    kon.execute("DELETE FROM harian_ulangi_sesi WHERE siswa_id IN (%s)" % q, ids)
