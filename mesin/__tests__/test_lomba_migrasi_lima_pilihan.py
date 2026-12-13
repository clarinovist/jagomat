"""Migrasi 5 pilihan (SASMO): CHECK posisi_kunci -1..3 -> -1..4 lewat rebuild `lomba_soal` di `database.siapkan`.

Tiga keadaan DB: (a) lama nomor-10 + posisi-3 (DDL beku `test_lomba_migrasi_simulasi`), (b) nomor-35 + posisi-3
(teks DDL PERSIS dari skema produksi 13 Des 2026, termasuk nama tabel berkutip hasil rename), (c) sudah baru.
Data sintetis; semua baris soal/jawaban dibandingkan kolom per kolom, FK check, idempoten, dan entri sqlite_master.
"""
from __future__ import annotations

import sqlite3

import pytest

import database
import schema_lomba
from test_lomba_migrasi_simulasi import _buat_db_lama

# DDL lomba_soal di produksi (backup rilis 9-10 Des 2026, dibaca read-only skema saja).
DDL_SOAL_PRODUKSI = """CREATE TABLE "lomba_soal" (
    sesi_id              INTEGER NOT NULL REFERENCES lomba_sesi(id) ON DELETE CASCADE,
    nomor                INTEGER NOT NULL CHECK (nomor BETWEEN 1 AND 35),
    template_id          TEXT    NOT NULL,
    topik                TEXT    NOT NULL,
    jenis                TEXT    NOT NULL CHECK (jenis IN ('pg', 'isian')),
    tingkat              INTEGER NOT NULL CHECK (tingkat BETWEEN 1 AND 3),
    tanda_tangan         TEXT    NOT NULL,
    parameter            TEXT    NOT NULL,
    inggris              INTEGER NOT NULL DEFAULT 0 CHECK (inggris IN (0, 1)),
    teks                 TEXT    NOT NULL,
    svg                  TEXT    NOT NULL DEFAULT '',
    kunci                TEXT    NOT NULL,
    pilihan_json         TEXT    NOT NULL DEFAULT '[]',
    gambar_pilihan_json  TEXT    NOT NULL DEFAULT '[]',
    posisi_kunci         INTEGER NOT NULL CHECK (posisi_kunci BETWEEN -1 AND 3),
    pengecoh_json        TEXT    NOT NULL DEFAULT '[]',
    pembahasan_json      TEXT    NOT NULL,
    PRIMARY KEY (sesi_id, nomor)
)"""


def _soal(sesi_id, nomor, posisi=0):
    pg = nomor % 2 == 1
    return (sesi_id, nomor, "bil_x", "bilangan", "pg" if pg else "isian", 1, f"bil_x|{sesi_id}-{nomor}", "{}", 0,
            f"Soal sintetis {nomor}", "", "7", '["7","8","9","10"]' if pg else "[]", "[]",
            posisi if pg else -1, "[]", '["langkah"]')


def _buat_db_produksi(path):
    """DB versi sekarang, lalu `lomba_soal` diganti DDL produksi (posisi -1..3) berisi 2 sesi x 35 soal + jawaban."""
    database.siapkan(path)
    kon = sqlite3.connect(str(path))
    kon.execute("PRAGMA foreign_keys = OFF")
    kon.execute("DROP TABLE lomba_jawaban")
    kon.execute("DROP TABLE lomba_soal")
    kon.execute(DDL_SOAL_PRODUKSI)
    kon.executescript(schema_lomba._ddl("lomba_jawaban"))
    kon.execute("PRAGMA foreign_keys = ON")
    siswa = kon.execute("INSERT INTO siswa(nama, pemilik) VALUES ('Anak Sintetis', 'guru')").lastrowid
    for status, selesai in (("dikumpul", 1500), ("berjalan", None)):
        sesi = kon.execute(
            "INSERT INTO lomba_sesi(siswa_id, paket_id, seed, mulai_epoch, batas_epoch, selesai_epoch, status, mode) "
            "VALUES (?, 'corexis_l1_matematika', 1, 1000, 1900, ?, ?, 'simulasi')", (siswa, selesai, status)).lastrowid
        for nomor in range(1, 36):
            kon.execute("INSERT INTO lomba_soal VALUES (" + ",".join("?" * 17) + ")", _soal(sesi, nomor, nomor % 4))
            if nomor <= 20:
                kon.execute("INSERT INTO lomba_jawaban VALUES (?, ?, ?, 1200)", (sesi, nomor, "B" if nomor % 2 else "7"))
    kon.commit()
    kon.close()


def _potret(path):
    kon = sqlite3.connect(str(path))
    try:
        return {
            "soal": kon.execute("SELECT * FROM lomba_soal ORDER BY sesi_id, nomor").fetchall(),
            "jawaban": kon.execute("SELECT * FROM lomba_jawaban ORDER BY sesi_id, nomor").fetchall(),
            "master": sorted((r[0], r[1]) for r in kon.execute(
                "SELECT type, name FROM sqlite_master WHERE tbl_name IN ('lomba_soal', 'lomba_jawaban')")),
            "sql": kon.execute("SELECT sql FROM sqlite_master WHERE name = 'lomba_soal'").fetchone()[0],
            "fk": kon.execute("PRAGMA foreign_key_check").fetchall(),
        }
    finally:
        kon.close()


def _posisi_empat_diterima(path) -> bool:
    kon = sqlite3.connect(str(path))
    try:
        sesi = kon.execute("SELECT MIN(id) FROM lomba_sesi").fetchone()[0]
        kon.execute("DELETE FROM lomba_jawaban WHERE sesi_id = ? AND nomor = 35", (sesi,))
        kon.execute("UPDATE lomba_soal SET posisi_kunci = 4 WHERE sesi_id = ? AND nomor = 35", (sesi,))
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        kon.rollback()
        kon.close()


def test_ddl_produksi_terdeteksi_perlu_diperlebar_dan_ddl_baru_tidak():
    assert schema_lomba._soal_perlu_diperlebar(DDL_SOAL_PRODUKSI)
    assert not schema_lomba._soal_perlu_diperlebar(schema_lomba._ddl_soal("lomba_soal"))
    rapat = DDL_SOAL_PRODUKSI.replace("posisi_kunci BETWEEN -1 AND 3)", "posisi_kunci  BETWEEN  -1  AND 3 )")
    assert schema_lomba._soal_perlu_diperlebar(rapat)


def test_db_produksi_dimigrasi_tanpa_mengubah_isi_indeks_dan_idempoten(tmp_path):
    path = tmp_path / "produksi.db"
    _buat_db_produksi(path)
    sebelum = _potret(path)
    assert not _posisi_empat_diterima(path)

    database.siapkan(path)
    sesudah = _potret(path)

    assert sesudah["soal"] == sebelum["soal"] and len(sesudah["soal"]) == 70
    assert sesudah["jawaban"] == sebelum["jawaban"] and len(sesudah["jawaban"]) == 40
    assert sesudah["master"] == sebelum["master"]          # indeks (autoindex PK) tetap ada, tanpa trigger baru/hilang
    assert sesudah["fk"] == [] and "BETWEEN -1 AND 4" in sesudah["sql"]
    assert _posisi_empat_diterima(path)

    database.siapkan(path)                                  # jalan kedua: tanpa rebuild, isi sama
    assert _potret(path) == sesudah


def test_db_lama_nomor_sepuluh_langsung_ke_ddl_terbaru(tmp_path):
    path = tmp_path / "lama.db"
    _buat_db_lama(path)
    sebelum = _potret(path)
    database.siapkan(path)
    sesudah = _potret(path)
    assert sesudah["soal"] == sebelum["soal"] and sesudah["jawaban"] == sebelum["jawaban"]
    assert "BETWEEN 1 AND 35" in sesudah["sql"] and "BETWEEN -1 AND 4" in sesudah["sql"]
    assert sesudah["fk"] == []


def test_db_baru_tidak_dibangun_ulang(tmp_path):
    path = tmp_path / "baru.db"
    database.siapkan(path)
    kon = sqlite3.connect(str(path), isolation_level=None)
    try:
        kon.execute("PRAGMA foreign_keys = OFF")
        kon.execute("BEGIN")
        assert schema_lomba.perlebar_nomor_soal(kon) is False
        kon.execute("ROLLBACK")
    finally:
        kon.close()


def test_rebuild_dengan_fk_hidup_ditolak_tanpa_mengubah_tabel(tmp_path):
    path = tmp_path / "produksi.db"
    _buat_db_produksi(path)
    sebelum = _potret(path)
    kon = sqlite3.connect(str(path), isolation_level=None)
    try:
        kon.execute("PRAGMA foreign_keys = ON")
        kon.execute("BEGIN")
        with pytest.raises(sqlite3.IntegrityError):
            schema_lomba.perlebar_nomor_soal(kon)
        kon.execute("ROLLBACK")
    finally:
        kon.close()
    assert _potret(path) == sebelum
