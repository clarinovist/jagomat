"""Ulangi soal salah Latihan Harian (Fase E sisa mockup, keputusan Pemilik 30 Nov 2026, P2): penyimpanan.

Tabel aditif di latihan.db, dipasang lazily di transaksi tulis (pola `lencana_anak`): `schema.py` dan tabel
`harian_*` tidak berubah, sidik kontrak recovery tidak bergeser. Nama modul sengaja bukan stem store/schema.

- Antrean "menunggu" = jawaban SALAH Latihan Harian anak itu sendiri (`harian_jawaban.benar=0` pada `harian_sesi`
  miliknya) yang belum pernah dijawab BENAR di sesi ulangi. Tidak mengambil soal cek kemampuan atau tugas guru.
- Sesi ulangi = maks `MAKS_SOAL` soal dari salah terbaru. Isinya ANGKA BARU (keputusan Pemilik 2 Des 2026, KP-1; P5 5e):
  tiap butir antrean dirakit ulang dari templat/topik/level yang sama dengan seed baru yang deterministik (RNG berbasis
  string, bukan `hash()`; seed bergantung pada anak, butir sumber, dan id sesi ulangi) lewat `harian_pg.buat_soal_pg`,
  dan disimpan beku di `harian_ulangi_baru` (penyajian, opsi, kunci, pembahasan). Soal baru wajib bertanda tangan
  berbeda dari soal asal. Bila tak ada seed yang menghasilkan PG sah dalam `MAKS_COBA_SEED` percobaan, butir itu
  FALLBACK ke snapshot `harian_soal` lama (tanpa baris di `harian_ulangi_baru`; `angka_baru()` = False). Tiap nomor
  tetap merujuk butir sumber (`harian_ulangi_soal`) sehingga jawaban benar pada soal baru mengeluarkan butir asal dari antrean.
- Aturan sama dengan Latihan Harian: satu sesi ulangi berjalan per anak, soal terbuka berurutan, jawab sekali
  (PRIMARY KEY), kunci/pembahasan dibaca HANYA setelah soal terjawab.
- Kepemilikan: semua bacaan memakai `siswa_id` dari sesi server; sesi anak lain = `HarianTidakDitemukan` (404 identik).
Penghapusan akun: `family_deletion` memanggil `hapus_siswa`. Wajib di dalam transaksi tulis pemanggil; tanpa commit.
"""
from __future__ import annotations

import json
import random
import sqlite3
from dataclasses import dataclass
from typing import Optional, Tuple

import harian_latihan_store as hs
import harian_pg
import harian_rakit
import visual_contract

MAKS_SOAL = 10
MAKS_COBA_SEED = 40  # percobaan seed per butir sebelum fallback ke snapshot
JENDELA_HARI = 30  # KP-8: antrean hanya soal salah 30 hari terakhir (mockup 2 Des tidak mengatur; rekomendasi audit)
DETIK_PER_HARI = 86400
TABEL = ("harian_ulangi_sesi", "harian_ulangi_soal", "harian_ulangi_jawaban", "harian_ulangi_baru")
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
    "CREATE TABLE IF NOT EXISTS harian_ulangi_baru (\n"
    "    sesi_id INTEGER NOT NULL REFERENCES harian_ulangi_sesi(id) ON DELETE CASCADE,\n"
    "    nomor INTEGER NOT NULL CHECK(nomor BETWEEN 1 AND 10),\n"
    "    template_id TEXT NOT NULL,\n"
    "    topik_id TEXT NOT NULL,\n"
    "    level TEXT NOT NULL,\n"
    "    seed INTEGER NOT NULL,\n"
    "    tanda_tangan TEXT NOT NULL,\n"
    "    penyajian_json TEXT NOT NULL,\n"
    "    opsi_json TEXT NOT NULL,\n"
    "    kunci_indeks INTEGER NOT NULL CHECK(kunci_indeks BETWEEN 0 AND 3),\n"
    "    pembahasan TEXT NOT NULL,\n"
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
    terpakai = set()
    for nomor, (sumber, sumber_nomor) in enumerate(antre, start=1):
        kon.execute("INSERT INTO harian_ulangi_soal (sesi_id, nomor, sumber_sesi, sumber_nomor) VALUES (?, ?, ?, ?)",
                    (sesi_id, nomor, sumber, sumber_nomor))
        _simpan_angka_baru(kon, siswa_id, sesi_id, nomor, sumber, sumber_nomor, terpakai)
    return ambil_sesi(kon, siswa_id, sesi_id), True


def _rakit_angka_baru(siswa_id: int, sesi_id: int, sumber: int, sumber_nomor: int, asal, terpakai) -> Optional[Tuple[int, harian_pg.SoalPg]]:
    """(seed, soal PG baru) dari templat/topik/level asal dengan seed baru yang deterministik, atau None (fallback snapshot).

    `asal` = (topik_id, template_id, level, tanda_tangan) soal lama. RNG berbasis string (bukan `hash()`); id sesi ulangi
    ikut seed sehingga putaran berikutnya untuk butir yang sama memberi angka lain. Tanda tangan wajib berbeda dari soal
    asal dan dari soal lain di sesi ini (`terpakai`).
    """
    topik_id, template_id, level, tanda_asal = asal
    rng = random.Random("ulangi-v1|%d|%d|%d|%d" % (siswa_id, sumber, sumber_nomor, sesi_id))
    for _ in range(MAKS_COBA_SEED):
        seed = rng.randrange(harian_rakit.SEED_MIN, harian_rakit.SEED_MAKS + 1)
        try:
            soal = harian_pg.buat_soal_pg(topik_id, template_id, level, seed)
        except harian_pg.SoalTidakLayak:
            continue
        if soal.tanda_tangan != tanda_asal and soal.tanda_tangan not in terpakai:
            return seed, soal
    return None


def _simpan_angka_baru(kon, siswa_id: int, sesi_id: int, nomor: int, sumber: int, sumber_nomor: int, terpakai) -> None:
    asal = kon.execute("SELECT topik_id, template_id, level, tanda_tangan FROM harian_soal WHERE sesi_id = ? AND nomor = ?",
                       (sumber, sumber_nomor)).fetchone()
    if asal is None:
        return
    baru = _rakit_angka_baru(siswa_id, sesi_id, sumber, sumber_nomor, tuple(asal), terpakai)
    if baru is None:
        return  # fallback: snapshot lama dipakai apa adanya
    seed, soal = baru
    terpakai.add(soal.tanda_tangan)
    kon.execute("INSERT INTO harian_ulangi_baru (sesi_id, nomor, template_id, topik_id, level, seed, tanda_tangan, "
                "penyajian_json, opsi_json, kunci_indeks, pembahasan) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (sesi_id, nomor, soal.template_id, soal.topik_id, soal.level, seed, soal.tanda_tangan, soal.penyajian_json,
                 json.dumps(list(soal.opsi), ensure_ascii=False), soal.kunci_indeks, soal.pembahasan))


def _ada_baru(kon) -> bool:
    return kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='harian_ulangi_baru'").fetchone() is not None


def angka_baru(kon, siswa_id: int, sesi_id: int, nomor: int) -> bool:
    """True bila nomor ini berisi soal angka baru; False = fallback snapshot soal lama. Sesi bukan milik anak = 404 identik."""
    ambil_sesi(kon, siswa_id, sesi_id)
    return _ada_baru(kon) and kon.execute("SELECT 1 FROM harian_ulangi_baru WHERE sesi_id = ? AND nomor = ?",
                                          (sesi_id, nomor)).fetchone() is not None


def _isi_soal(kon, siswa_id: int, sesi_id: int, nomor: int):
    """(penyajian_json, opsi_json, kunci_indeks, pembahasan) nomor ini: soal angka baru bila ada, selain itu snapshot lama.

    Kepemilikan: sumber wajib sesi harian anak yang sama (`_sumber`), juga untuk soal angka baru.
    """
    sumber, sumber_nomor = _sumber(kon, siswa_id, sesi_id, nomor)
    if _ada_baru(kon):
        baru = kon.execute("SELECT penyajian_json, opsi_json, kunci_indeks, pembahasan FROM harian_ulangi_baru "
                           "WHERE sesi_id = ? AND nomor = ?", (sesi_id, nomor)).fetchone()
        if baru is not None:
            return tuple(baru)
    return tuple(kon.execute("SELECT penyajian_json, opsi_json, kunci_indeks, pembahasan FROM harian_soal "
                             "WHERE sesi_id = ? AND nomor = ?", (sumber, sumber_nomor)).fetchone())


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
    penyajian, opsi, kunci_indeks, pembahasan = _isi_soal(kon, siswa_id, sesi_id, nomor)
    soal = hs.SoalAnak(nomor, sesi.jumlah_soal, visual_contract.deserialisasi_penyajian(penyajian),
                       tuple(json.loads(opsi)))
    jawaban = kon.execute("SELECT pilihan, benar FROM harian_ulangi_jawaban WHERE sesi_id = ? AND nomor = ?",
                          (sesi_id, nomor)).fetchone()
    if jawaban is None:
        return soal, None
    return soal, hs.UmpanBalik(int(jawaban[0]), bool(jawaban[1]), int(kunci_indeks), pembahasan)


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
    kunci = _isi_soal(kon, siswa_id, sesi_id, nomor)[2]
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
    if _ada_baru(kon):
        kon.execute("DELETE FROM harian_ulangi_baru WHERE sesi_id IN " + sesi, ids)
    kon.execute("DELETE FROM harian_ulangi_soal WHERE sesi_id IN " + sesi, ids)
    kon.execute("DELETE FROM harian_ulangi_sesi WHERE siswa_id IN (%s)" % q, ids)
