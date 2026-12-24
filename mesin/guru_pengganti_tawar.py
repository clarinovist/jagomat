"""Alur kelas pengganti v2 (Fase 5): tawar -> terima/tolak -> konfirmasi + akses terbatas K5.

DB terpisah `/data/guru-pengganti.db` (env `GURU_PENGGANTI_DB`, lazy 0600, `user_version=1`, tanpa WAL).
Nama modul bebas `*store*/*schema*/*migrat*/database*` agar kontrak recovery tidak bergeser.

Invarian K5:
- Kepemilikan efektif (`guru_pengganti.peta()`) hanya berubah saat admin KONFIRMASI tawaran.
- Akses terbatas pengganti (target sesi, nama anak, ringkasan lemah Peta, catatan persiapan guru utama)
  berakhir otomatis saat laporan sesi terkirim (`catatan_sesi.status == 'terkirim'`).
"""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timedelta
import logging
import os
from pathlib import Path
import sqlite3
from typing import Dict, List, Optional

import auth
import guru_catatan_dasar as catatan_sesi
import guru_izin
import guru_pengganti
import guru_pertemuan_aturan as aturan_p
import jadwal_dasar as jd

_log = logging.getLogger(__name__)
ENV_BERKAS_DB = "GURU_PENGGANTI_DB"
BERKAS_BAWAAN = "/data/guru-pengganti.db"
VERSI_SKEMA = 1
TIMEOUT_DETIK = 5.0
SAKELAR = "pengganti_tawar_aktif"

STATUS_DITAWARKAN = "ditawarkan"
STATUS_DITERIMA = "diterima"
STATUS_DITOLAK = "ditolak"
STATUS_DIKONFIRMASI = "dikonfirmasi"
STATUS_BATAL = "batal"
STATUS_SAH = (STATUS_DITAWARKAN, STATUS_DITERIMA, STATUS_DITOLAK, STATUS_DIKONFIRMASI, STATUS_BATAL)
CATATAN_MAKS = 500

_DDL = (
    "CREATE TABLE IF NOT EXISTS pengganti_tawaran (\n"
    "    id INTEGER PRIMARY KEY AUTOINCREMENT,\n"
    "    pertemuan_id INTEGER NOT NULL,\n"
    "    izin_id INTEGER,\n"
    "    guru_asal TEXT NOT NULL,\n"
    "    guru_id TEXT NOT NULL,\n"
    "    status TEXT NOT NULL CHECK(status IN ('ditawarkan','diterima','ditolak','dikonfirmasi','batal')),\n"
    "    ditawarkan_pada TEXT NOT NULL,\n"
    "    direspons_pada TEXT,\n"
    "    dikonfirmasi_pada TEXT,\n"
    "    dibatal_pada TEXT,\n"
    "    oleh TEXT NOT NULL\n"
    ")",
    "CREATE TABLE IF NOT EXISTS sesi_persiapan (\n"
    "    id INTEGER PRIMARY KEY AUTOINCREMENT,\n"
    "    pertemuan_id INTEGER NOT NULL,\n"
    "    guru_id TEXT NOT NULL,\n"
    "    catatan TEXT NOT NULL CHECK(length(catatan) BETWEEN 1 AND 500),\n"
    "    dibuat TEXT NOT NULL\n"
    ")",
)


class GalatTawaran(Exception):
    """Berkas tawaran pengganti tidak bisa dibaca/ditulis."""


def aktif() -> bool:
    import pengaturan_les
    return pengaturan_les.nilai(SAKELAR) is True


def _path_db(path) -> Path:
    if path is not None:
        return Path(path)
    return Path(os.environ.get(ENV_BERKAS_DB, BERKAS_BAWAAN))


def _buka_tulis(path: Path) -> sqlite3.Connection:
    baru = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    kon = sqlite3.connect(str(path), timeout=TIMEOUT_DETIK, isolation_level=None)
    try:
        if baru:
            os.chmod(path, 0o600)
        kon.row_factory = sqlite3.Row
        kon.execute("PRAGMA busy_timeout = 5000")
        versi = kon.execute("PRAGMA user_version").fetchone()[0]
        if versi not in (0, VERSI_SKEMA):
            raise GalatTawaran("Versi skema pengganti tidak dikenal.")
        ada = kon.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='pengganti_tawaran'"
        ).fetchone()
        if ada is None:
            kon.execute("BEGIN IMMEDIATE")
            for ddl in _DDL:
                kon.execute(ddl)
            kon.execute(f"PRAGMA user_version = {VERSI_SKEMA}")
            kon.execute("COMMIT")
        return kon
    except sqlite3.Error as galat:
        kon.close()
        raise GalatTawaran("DB pengganti tidak bisa dibuka.") from galat


def _baca(path, fungsi, kosong):
    tujuan = _path_db(path)
    if not tujuan.exists():
        return kosong
    try:
        uri = tujuan.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True, timeout=TIMEOUT_DETIK)) as kon:
            kon.row_factory = sqlite3.Row
            kon.execute("PRAGMA query_only = ON")
            ada = kon.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='pengganti_tawaran'"
            ).fetchone()
            if ada is None:
                return kosong
            return fungsi(kon)
    except sqlite3.Error:
        return kosong


def tawarkan(pertemuan_id: int, izin_id: Optional[int], guru_asal: str, guru_id: str,
             oleh: str, kini: str, *, path=None) -> int:
    if type(pertemuan_id) is not int or pertemuan_id < 1:
        raise jd.JadwalTidakSah("pertemuan tidak sah")
    if not auth.id_akun_sah(guru_asal) or not auth.id_akun_sah(guru_id) or guru_asal == guru_id:
        raise jd.JadwalTidakSah("guru tidak sah")
    with closing(_buka_tulis(_path_db(path))) as kon:
        kon.execute("BEGIN IMMEDIATE")
        ada = kon.execute(
            "SELECT 1 FROM pengganti_tawaran WHERE pertemuan_id=? AND guru_id=? "
            "AND status IN ('ditawarkan','diterima','dikonfirmasi')",
            (pertemuan_id, guru_id),
        ).fetchone()
        if ada is not None:
            kon.execute("ROLLBACK")
            raise jd.JadwalKonflik("Guru ini sudah punya tawaran aktif untuk sesi tersebut.")
        konf = kon.execute(
            "SELECT 1 FROM pengganti_tawaran WHERE pertemuan_id=? AND status='dikonfirmasi'",
            (pertemuan_id,),
        ).fetchone()
        if konf is not None:
            kon.execute("ROLLBACK")
            raise jd.JadwalKonflik("Sesi ini sudah punya guru pengganti terkonfirmasi.")
        tid = kon.execute(
            "INSERT INTO pengganti_tawaran (pertemuan_id, izin_id, guru_asal, guru_id, status, ditawarkan_pada, oleh) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (pertemuan_id, izin_id, guru_asal, guru_id, STATUS_DITAWARKAN, kini, oleh),
        ).lastrowid
        kon.execute("COMMIT")
        return int(tid)


def _pemeriksa_bawaan(pertemuan_id, izin_id, guru_id, path_izin=None) -> None:
    import pengganti_cek
    pengganti_cek.periksa_menggantikan(pertemuan_id, izin_id, guru_id, path_izin=path_izin)


def respons_guru(tawaran_id: int, guru_id: str, terima: bool, kini: str, *, path=None, path_izin=None,
                 pemeriksa=None) -> dict:
    """Guru penerima merespons tawaran `ditawarkan`. Milik guru lain = JadwalTidakDitemukan (404).

    Terima = langsung terjadwal (P9-3): di bawah satu kunci tulis DB tawaran, status jadi `diterima`, server MENGHITUNG
    ULANG (`pemeriksa`: izin masih disetujui, sesi belum ditangani cara lain, guru aktif + kosong + cocok kelas), baru
    `guru_izin.tetapkan_pengganti`, baru `dikonfirmasi` (tawaran lain pada sesi itu dibatalkan). Pemeriksaan atau
    penetapan gagal APA PUN alasannya (termasuk berkas tak terbaca) = status tetap `diterima`, tanpa penanganan ditulis,
    dan Konfirmasi admin menjadi jalur ulang. Penetapan sukses tetapi penandaan `dikonfirmasi` gagal = tetap `diterima`
    (bukan kembali `ditawarkan`); Konfirmasi admin lalu cukup menandai, tanpa menulis penetapan ganda. Tolak tidak
    menyentuh kepemilikan."""
    if type(tawaran_id) is not int or tawaran_id < 1 or not auth.id_akun_sah(guru_id):
        raise jd.JadwalTidakDitemukan()
    status_baru = STATUS_DITERIMA if terima else STATUS_DITOLAK
    periksa = _pemeriksa_bawaan if pemeriksa is None else pemeriksa
    with closing(_buka_tulis(_path_db(path))) as kon:
        kon.execute("BEGIN IMMEDIATE")
        try:
            b = kon.execute("SELECT * FROM pengganti_tawaran WHERE id=?", (tawaran_id,)).fetchone()
            if b is None or b["guru_id"] != guru_id:
                raise jd.JadwalTidakDitemukan()
            if b["status"] != STATUS_DITAWARKAN:
                raise jd.JadwalKonflik("Tawaran ini sudah direspons.")
            kon.execute(
                "UPDATE pengganti_tawaran SET status=?, direspons_pada=? WHERE id=?",
                (status_baru, kini, tawaran_id),
            )
            if terima and _terapkan_terima(kon, dict(b), guru_id, kini, periksa, path_izin):
                _tandai_aman(kon, dict(b), guru_id, kini)
            b2 = dict(kon.execute("SELECT * FROM pengganti_tawaran WHERE id=?", (tawaran_id,)).fetchone())
        except BaseException:
            kon.execute("ROLLBACK")
            raise
        kon.execute("COMMIT")
        return b2


def _sudah_diterapkan(b: dict, path_izin) -> bool:
    """Penanganan TERBARU sesi ini sudah `pengganti` untuk guru dan izin tawaran ini: sisa kegagalan tepat setelah
    penetapan (penetapan ada di DB jadwal, penandaan tawaran di DB lain, jadi tidak bisa satu transaksi)."""
    baris = guru_izin.penanganan(path=path_izin).get(int(b["pertemuan_id"]))
    return (baris is not None and baris["cara"] == guru_izin.CARA_PENGGANTI and baris["guru_id"] == b["guru_id"]
            and b["izin_id"] is not None and baris["izin_id"] == b["izin_id"])


def _terapkan(b: dict, pelaku: str, kini: str, periksa, path_izin) -> None:
    """Periksa ulang lalu tetapkan pengganti, kecuali sudah diterapkan (pemulihan, tidak ditulis ganda).
    Dipanggil di dalam kunci tulis DB tawaran; pengecualian apa pun merambat ke pemanggil."""
    if _sudah_diterapkan(b, path_izin):
        return
    if periksa is not None:
        periksa(int(b["pertemuan_id"]), b["izin_id"], b["guru_id"], path_izin)
    guru_izin.tetapkan_pengganti(
        int(b["pertemuan_id"]), izin_id=b["izin_id"], cara=guru_izin.CARA_PENGGANTI,
        guru_id=b["guru_id"], oleh=pelaku, kini=kini, path=path_izin,
    )


def _tandai_aman(kon, b: dict, guru_id: str, kini: str) -> None:
    """Penandaan di dalam savepoint: gagal = tidak ada setengah penandaan, status tetap `diterima` (penetapan sudah
    tertulis; Konfirmasi admin memulihkan)."""
    kon.execute("SAVEPOINT tandai")
    try:
        _tandai_dikonfirmasi(kon, b, guru_id, kini)
    except Exception as galat:  # noqa: BLE001
        kon.execute("ROLLBACK TO tandai")
        kon.execute("RELEASE tandai")
        _log.warning("penandaan dikonfirmasi gagal setelah penetapan (%s); Konfirmasi admin memulihkan",
                     type(galat).__name__)
        return
    kon.execute("RELEASE tandai")


def _terapkan_terima(kon, b: dict, guru_id: str, kini: str, periksa, path_izin) -> bool:
    """True bila sesi sudah ditetapkan ke guru ini. Gagal apa pun = False (status tetap `diterima`)."""
    try:
        _terapkan(b, guru_id, kini, periksa, path_izin)
    except Exception as galat:  # noqa: BLE001 - fail-safe: jalur ulang = Konfirmasi admin
        _log.warning("terima tawaran pengganti tidak otomatis terjadwal (%s); menunggu konfirmasi admin",
                     type(galat).__name__)
        return False
    return True


def _tandai_dikonfirmasi(kon, b: dict, guru_id: str, kini: str) -> None:
    kon.execute(
        "UPDATE pengganti_tawaran SET status=?, dikonfirmasi_pada=?, oleh=? WHERE id=?",
        (STATUS_DIKONFIRMASI, kini, guru_id, b["id"]),
    )
    kon.execute(
        "UPDATE pengganti_tawaran SET status=?, dibatal_pada=? WHERE pertemuan_id=? AND id!=? "
        "AND status IN ('ditawarkan','diterima')",
        (STATUS_BATAL, kini, int(b["pertemuan_id"]), b["id"]),
    )


def konfirmasi_admin(tawaran_id: int, oleh: str, kini: str, *, path=None, path_izin=None, pemeriksa=None) -> dict:
    """Admin mengonfirmasi tawaran `diterima` -> mengubah `guru_pengganti` efektif.

    Atomik terhadap penetapan: di bawah satu kunci tulis DB tawaran, (pemeriksa bila ada) -> `tetapkan_pengganti` ->
    `dikonfirmasi` + tawaran lain batal -> COMMIT. Syarat tidak terpenuhi = JadwalKonflik; kegagalan apa pun sebelum
    COMMIT = rollback, status tetap `diterima` dan penanganan tidak ditulis. Bila penetapan sempat tertulis tetapi
    COMMIT gagal, ulangan menandai saja (penetapan yang sama tidak ditulis dua kali)."""
    if type(tawaran_id) is not int or tawaran_id < 1:
        raise jd.JadwalTidakDitemukan()
    with closing(_buka_tulis(_path_db(path))) as kon:
        kon.execute("BEGIN IMMEDIATE")
        try:
            b = kon.execute("SELECT * FROM pengganti_tawaran WHERE id=?", (tawaran_id,)).fetchone()
            if b is None:
                raise jd.JadwalTidakDitemukan()
            if b["status"] != STATUS_DITERIMA:
                raise jd.JadwalKonflik("Tawaran harus berstatus diterima sebelum dikonfirmasi.")
            try:
                _terapkan(dict(b), oleh, kini, pemeriksa, path_izin)
            except (LookupError, jd.JadwalKonflik) as galat:
                raise jd.JadwalKonflik("Syarat pengganti tidak lagi terpenuhi.") from galat
            _tandai_dikonfirmasi(kon, dict(b), oleh, kini)
            b2 = dict(kon.execute("SELECT * FROM pengganti_tawaran WHERE id=?", (tawaran_id,)).fetchone())
        except BaseException:
            kon.execute("ROLLBACK")
            raise
        kon.execute("COMMIT")
        return b2


def _sudah_dipulihkan(b: dict, path_izin) -> bool:
    """Penanganan TERBARU sesi ini sudah `pengganti` untuk GURU ASAL pada izin tawaran ini: sisa kegagalan tepat
    setelah pemulihan ditulis (DB jadwal dan DB tawaran terpisah). Ulangan membatalkan saja, tanpa tulis ganda."""
    baris = guru_izin.penanganan(path=path_izin).get(int(b["pertemuan_id"]))
    return (baris is not None and baris["cara"] == guru_izin.CARA_PENGGANTI and baris["guru_id"] == b["guru_asal"]
            and baris["izin_id"] == b["izin_id"])


def batalkan_admin(tawaran_id: int, oleh: str, kini: str, *, path=None, path_izin=None) -> dict:
    """Batalkan tawaran; bila tadinya `dikonfirmasi`, pulihkan kepemilikan ke `guru_asal`.

    Atomik terhadap pemulihan: di bawah satu kunci tulis DB tawaran, status `batal` -> (bila tadinya terkonfirmasi)
    pemulihan ke guru asal -> COMMIT. Pemulihan gagal = rollback, tawaran tetap `dikonfirmasi` dan pengganti tetap
    terpasang (konsisten). Bila pemulihan sempat tertulis tetapi COMMIT gagal, ulangan hanya membatalkan."""
    if type(tawaran_id) is not int or tawaran_id < 1:
        raise jd.JadwalTidakDitemukan()
    with closing(_buka_tulis(_path_db(path))) as kon:
        kon.execute("BEGIN IMMEDIATE")
        try:
            b = kon.execute("SELECT * FROM pengganti_tawaran WHERE id=?", (tawaran_id,)).fetchone()
            if b is None:
                raise jd.JadwalTidakDitemukan()
            if b["status"] in (STATUS_DITOLAK, STATUS_BATAL):
                raise jd.JadwalKonflik("Tawaran sudah tidak aktif.")
            kon.execute(
                "UPDATE pengganti_tawaran SET status=?, dibatal_pada=?, oleh=? WHERE id=?",
                (STATUS_BATAL, kini, oleh, tawaran_id),
            )
            if b["status"] == STATUS_DIKONFIRMASI and not _sudah_dipulihkan(dict(b), path_izin):
                guru_izin.tetapkan_pengganti(
                    int(b["pertemuan_id"]), izin_id=b["izin_id"], cara=guru_izin.CARA_PENGGANTI,
                    guru_id=b["guru_asal"], oleh=oleh, kini=kini, path=path_izin,
                )
            b2 = dict(kon.execute("SELECT * FROM pengganti_tawaran WHERE id=?", (tawaran_id,)).fetchone())
        except BaseException:
            kon.execute("ROLLBACK")
            raise
        kon.execute("COMMIT")
        return b2


def batalkan_untuk_pertemuan(pertemuan_ids, oleh: str, kini: str, *, path=None) -> int:
    """Batalkan tawaran yang masih hidup untuk pertemuan yang penempatannya sudah dilepas; mengembalikan jumlahnya.

    Status saja, TANPA memulihkan guru asal (pertemuannya sudah tidak ada). Berkas belum ada = 0 tanpa membuat berkas.
    """
    ids = [int(p) for p in pertemuan_ids]
    tujuan = _path_db(path)
    if not ids or not tujuan.exists():
        return 0
    with closing(_buka_tulis(tujuan)) as kon:
        kon.execute("BEGIN IMMEDIATE")
        jumlah = kon.execute(
            "UPDATE pengganti_tawaran SET status=?, dibatal_pada=?, oleh=? WHERE pertemuan_id IN (%s) "
            "AND status IN ('ditawarkan','diterima','dikonfirmasi')" % ",".join("?" * len(ids)),
            (STATUS_BATAL, kini, oleh, *ids),
        ).rowcount
        kon.execute("COMMIT")
        return jumlah


def simpan_persiapan(pertemuan_id: int, guru_id: str, catatan: str, kini: str, *, path=None) -> int:
    bersih = " ".join((catatan or "").split())
    if not 1 <= len(bersih) <= CATATAN_MAKS or any(ord(c) < 32 for c in bersih):
        raise jd.JadwalTidakSah("Catatan persiapan wajib 1–500 karakter.")
    with closing(_buka_tulis(_path_db(path))) as kon:
        kon.execute("BEGIN IMMEDIATE")
        rid = kon.execute(
            "INSERT INTO sesi_persiapan (pertemuan_id, guru_id, catatan, dibuat) VALUES (?, ?, ?, ?)",
            (pertemuan_id, guru_id, bersih, kini),
        ).lastrowid
        kon.execute("COMMIT")
        return int(rid)


def ambil_persiapan(pertemuan_id: int, *, path=None) -> Optional[str]:
    def _f(kon):
        b = kon.execute(
            "SELECT catatan FROM sesi_persiapan WHERE pertemuan_id=? ORDER BY id DESC LIMIT 1",
            (pertemuan_id,),
        ).fetchone()
        return b["catatan"] if b else None
    return _baca(path, _f, None)


def tawaran_untuk_guru(guru_id: str, *, path=None) -> List[dict]:
    if not auth.id_akun_sah(guru_id):
        return []
    return _baca(path, lambda kon: [
        dict(b) for b in kon.execute(
            "SELECT * FROM pengganti_tawaran WHERE guru_id=? ORDER BY id DESC", (guru_id,)
        ).fetchall()
    ], [])


def rekap_tanggapan(awal_utc: str, akhir_utc: str, *, path=None) -> Dict[str, tuple]:
    """{guru_id: (diterima, ditanggapi)} tawaran yang DITAWARKAN pada [awal_utc, akhir_utc) (baku UTC), BACA-SAJA.

    Ditanggapi = guru sudah merespons (`direspons_pada` terisi); tawaran yang belum dijawab atau dibatalkan admin
    sebelum dijawab tidak dihitung. Diterima = bukan ditolak: tawaran yang diterima lalu dibatalkan admin tetap
    "diterima". Berkas atau tabel belum ada = {} (belum pernah ada tawaran); galat baca = GalatTawaran, TIDAK
    diam-diam kosong, supaya pemanggil tidak mengaku semua guru selalu bersedia.
    """
    tujuan = _path_db(path)
    if not tujuan.exists():
        return {}
    try:
        with closing(sqlite3.connect(tujuan.resolve().as_uri() + "?mode=ro", uri=True, timeout=TIMEOUT_DETIK)) as kon:
            kon.execute("PRAGMA query_only = ON")
            if kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='pengganti_tawaran'").fetchone() is None:
                return {}
            baris = kon.execute(
                "SELECT guru_id, SUM(status <> 'ditolak'), COUNT(*) FROM pengganti_tawaran "
                "WHERE direspons_pada IS NOT NULL AND ditawarkan_pada >= ? AND ditawarkan_pada < ? GROUP BY guru_id",
                (awal_utc, akhir_utc)).fetchall()
    except sqlite3.Error as galat:
        raise GalatTawaran("Tawaran pengganti tidak bisa dibaca.") from galat
    return {b[0]: (int(b[1]), int(b[2])) for b in baris}


def semua_tawaran(*, path=None) -> List[dict]:
    return _baca(path, lambda kon: [
        dict(b) for b in kon.execute("SELECT * FROM pengganti_tawaran ORDER BY id DESC LIMIT 200").fetchall()
    ], [])


def calon_pengganti(kon_jadwal, pertemuan_id: int, guru_asal: str, kini: str) -> List[dict]:
    """Daftar calon pengganti: guru aktif selain `guru_asal`, tidak punya sesi beririsan, urut beban teringan."""
    baris = kon_jadwal.execute("SELECT mulai, menit FROM jadwal_pertemuan WHERE id=?", (pertemuan_id,)).fetchone()
    if baris is None:
        return []
    mulai, menit = baris["mulai"], int(baris["menit"])
    selesai = (datetime.strptime(mulai, "%Y-%m-%dT%H:%M:%S") + timedelta(minutes=menit)).strftime("%Y-%m-%dT%H:%M:%S")

    calon = []
    for a in auth.muat_akun():
        gid = a.get("id_akun")
        if a.get("peran") != "guru" or a.get("dinonaktifkan") or not gid or gid == guru_asal:
            continue
        # Cek bentrok sesi aktif guru pada jam yang sama
        semua_sesi = kon_jadwal.execute(
            "SELECT s.mulai, s.menit FROM jadwal_pertemuan s LEFT JOIN jadwal_kelompok k ON k.id=s.kelompok_id "
            "LEFT JOIN jadwal_penempatan p ON p.order_id=s.order_id "
            "WHERE (k.guru_id=? OR (p.guru_id=? AND p.kelompok_id IS NULL)) AND s.dibatalkan=0",
            (gid, gid),
        ).fetchall()
        bentrok = False
        beban = len(semua_sesi)
        for s in semua_sesi:
            s_awal = s["mulai"]
            s_akhir = (datetime.strptime(s_awal, "%Y-%m-%dT%H:%M:%S")
                       + timedelta(minutes=int(s["menit"]))).strftime("%Y-%m-%dT%H:%M:%S")
            if s_awal < selesai and mulai < s_akhir:
                bentrok = True
                break
        if not bentrok:
            calon.append({"id_akun": gid, "nama": a.get("pengguna", "Guru"), "beban": beban})
    return sorted(calon, key=lambda c: (c["beban"], c["nama"].casefold()))


def akses_terbatas_pengganti(kon_jadwal, guru_id: str, pertemuan_id: int, kini: str, *, path=None) -> Optional[dict]:
    """K5: ringkasan terbatas untuk guru pengganti terkonfirmasi, dicabut otomatis saat laporan sesi terkirim."""
    if not aktif():
        return None
    peta = guru_pengganti.peta()
    if peta.get(pertemuan_id) != guru_id:
        return None
    asal = guru_pengganti.guru_asal(kon_jadwal, pertemuan_id)
    if asal is None or asal == guru_id:
        return None
    milik = guru_pengganti.pertemuan_milik(kon_jadwal, guru_id, pertemuan_id, kini)
    if milik is None:
        return None
    kunci = aturan_p.kunci_pertemuan(milik["id_awal"], milik["ke"])
    siswa_ids = [int(a["siswa_id"]) for a in milik["anggota"]]
    arsip = {int(a["siswa_id"]) for a in milik["anggota"] if a.get("arsip")}  # tanpa Peta (sebelum perpanjangan)
    try:
        terkini = catatan_sesi.terkini_per_siswa(kunci, milik["mulai"], siswa_ids)
    except Exception:  # noqa: BLE001
        terkini = {}
    if any(v.get("status") == "terkirim" for v in terkini.values()):
        return {"terkirim": True}

    import guru_jadwal_http
    import guru_murid_baca
    nama_map = guru_jadwal_http._nama_anak(siswa_ids)
    anak_info = []
    if Path(guru_murid_baca.database.BAWAAN).exists():
        with closing(guru_murid_baca._belajar_ro()) as kon_b:
            for sid in siswa_ids:
                peta_anak = None if sid in arsip else guru_murid_baca._peta(kon_b, sid)
                lemah = list(peta_anak["urutan"])[:3] if peta_anak else []
                anak_info.append({"nama": nama_map.get(sid, "Anak"), "lemah": lemah})
    else:
        for sid in siswa_ids:
            anak_info.append({"nama": nama_map.get(sid, "Anak"), "lemah": []})

    return {
        "terkirim": False,
        "target": "Mini Class %s · Pertemuan %d" % (milik.get("nama_kelompok") or "", milik["ke"])
        if milik["jenis"] == "kelompok" else "Private · Pertemuan %d" % milik["ke"],
        "catatan_persiapan": ambil_persiapan(pertemuan_id, path=path),
        "anak": anak_info,
    }
