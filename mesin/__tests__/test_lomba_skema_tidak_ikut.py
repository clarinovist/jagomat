"""Migrasi tahap D Lomba (4 Des 2026): `lomba_hasil_resmi` menerima 'tidak_ikut' dan `lomba_event.keterangan`.

DB lama dibuat dari DDL beku (bentuk sebelum tahap D), bukan dari modul, supaya tes tetap menggambarkan DB produksi
lama walau skema kode berubah lagi. Semua data sintetis di tmp_path; jalur migrasi lewat `database.siapkan`.
"""
import re
import sqlite3

import pytest

import database
import lomba_hasil_resmi as hasil_resmi
import schema_lomba

ID_COREXIS = "corexis_l1_matematika"
ID_ARSIP = "lomba_uji_lama"
SEKARANG = 1_800_000_000
KETERANGAN_CORE = "Penyelenggara Corexis"

DDL_EVENT_LAMA = """
CREATE TABLE lomba_event (
    id                    TEXT    PRIMARY KEY CHECK (length(id) BETWEEN 1 AND 64),
    nama                  TEXT    NOT NULL CHECK (length(nama) BETWEEN 1 AND 80),
    nama_pendek           TEXT    NOT NULL CHECK (length(nama_pendek) BETWEEN 1 AND 40),
    tanggal               TEXT    CHECK (tanggal IS NULL OR (length(tanggal) = 10 AND tanggal GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND date(tanggal) IS tanggal)),
    status                TEXT    NOT NULL CHECK (status IN ('draf', 'aktif', 'arsip')),
    kelas_min             INTEGER NOT NULL CHECK (kelas_min BETWEEN 1 AND 9),
    kelas_maks            INTEGER NOT NULL CHECK (kelas_maks BETWEEN 1 AND 9),
    jumlah_soal           INTEGER NOT NULL CHECK (jumlah_soal = 10),
    jumlah_isian          INTEGER NOT NULL CHECK (jumlah_isian BETWEEN 0 AND 3),
    isian_simulasi        INTEGER NOT NULL CHECK (isian_simulasi BETWEEN 3 AND 5),
    durasi_latihan_detik  INTEGER NOT NULL CHECK (durasi_latihan_detik BETWEEN 300 AND 10800),
    durasi_simulasi_detik INTEGER NOT NULL CHECK (durasi_simulasi_detik BETWEEN 300 AND 10800),
    target_harian         INTEGER NOT NULL CHECK (target_harian BETWEEN 0 AND 5),
    tampil_hitung_mundur  INTEGER NOT NULL CHECK (tampil_hitung_mundur IN (0, 1)),
    bank_id               TEXT    CHECK (bank_id IS NULL OR length(bank_id) BETWEEN 1 AND 64),
    diubah_epoch          INTEGER NOT NULL,
    diubah_oleh           TEXT    NOT NULL DEFAULT '' CHECK (length(diubah_oleh) <= 64),
    CHECK (kelas_min <= kelas_maks)
);
"""
DDL_HASIL_LAMA = """
CREATE TABLE lomba_hasil_resmi (
    id            INTEGER PRIMARY KEY,
    event_id      TEXT    NOT NULL REFERENCES lomba_event(id),
    siswa_id      INTEGER NOT NULL REFERENCES siswa(id) ON DELETE CASCADE,
    hasil         TEXT    NOT NULL CHECK (hasil IN ('emas', 'perak', 'perunggu', 'peserta')),
    catatan       TEXT    CHECK (catatan IS NULL OR length(catatan) <= 200),
    dicatat_oleh  TEXT    NOT NULL DEFAULT '' CHECK (length(dicatat_oleh) <= 64),
    dicatat_epoch INTEGER NOT NULL,
    UNIQUE (event_id, siswa_id)
);
CREATE INDEX IF NOT EXISTS idx_lomba_hasil_resmi_siswa ON lomba_hasil_resmi(siswa_id);
"""
KOLOM_EVENT_LAMA = (
    "id, nama, nama_pendek, tanggal, status, kelas_min, kelas_maks, jumlah_soal, jumlah_isian, isian_simulasi, "
    "durasi_latihan_detik, durasi_simulasi_detik, target_harian, tampil_hitung_mundur, bank_id, diubah_epoch, "
    "diubah_oleh"
)
INSERT_HASIL = ("INSERT INTO lomba_hasil_resmi(id, event_id, siswa_id, hasil, catatan, dicatat_oleh, dicatat_epoch) "
                "VALUES (?, ?, ?, ?, ?, 'guru', ?)")
INSERT_HASIL_BARU = ("INSERT INTO lomba_hasil_resmi(event_id, siswa_id, hasil, catatan, dicatat_oleh, dicatat_epoch) "
                     "VALUES (?, ?, ?, ?, 'guru', ?)")


def _tambah_event_lama(kon, id_event, nama, status):
    kon.execute(
        f"INSERT INTO lomba_event({KOLOM_EVENT_LAMA}) "
        "VALUES (?, ?, ?, '2026-12-12', ?, 1, 2, 10, 2, 5, 900, 3600, 2, 1, NULL, 0, 'migrasi')",
        (id_event, nama, nama[:40], status))


def _buat_db_lama(path):
    """DB sesudah `siapkan`, lalu `lomba_event` dan `lomba_hasil_resmi` dikembalikan ke bentuk sebelum tahap D."""
    database.siapkan(path)
    kon = sqlite3.connect(str(path))
    kon.row_factory = sqlite3.Row
    kon.execute("PRAGMA foreign_keys = OFF")
    kon.executescript("DROP TABLE lomba_hasil_resmi; DROP TABLE lomba_event;" + DDL_EVENT_LAMA + DDL_HASIL_LAMA)
    _tambah_event_lama(kon, ID_COREXIS, "Grand Final Corexis 2026 · Matematika Level 1", "aktif")
    _tambah_event_lama(kon, ID_ARSIP, "Lomba Uji Lama 2026", "arsip")
    kon.executemany("INSERT INTO siswa(nama, pemilik) VALUES (?, 'guru')", [("Anak A",), ("Anak B",)])
    anak_a, anak_b = [r[0] for r in kon.execute("SELECT id FROM siswa ORDER BY id")]
    kon.executemany(INSERT_HASIL, [
        (7, ID_COREXIS, anak_a, "emas", "Bagus", SEKARANG),
        (9, ID_ARSIP, anak_b, "peserta", None, SEKARANG),
    ])
    kon.commit()
    kon.close()
    return anak_a, anak_b


def _ambil_hasil(path):
    with database.buka(path) as kon:
        return [tuple(r) for r in kon.execute("SELECT * FROM lomba_hasil_resmi ORDER BY id")]


def _bentuk_hasil(kon):
    """Kolom, FK, indeks non-autoindex, dan badan DDL ternormalisasi `lomba_hasil_resmi`."""
    kolom = [tuple(r) for r in kon.execute("PRAGMA table_xinfo(lomba_hasil_resmi)")]
    fk = [tuple(r) for r in kon.execute("PRAGMA foreign_key_list(lomba_hasil_resmi)")]
    indeks = sorted(r[1] for r in kon.execute("PRAGMA index_list(lomba_hasil_resmi)")
                    if not r[1].startswith("sqlite_autoindex"))
    sql = kon.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'lomba_hasil_resmi'").fetchone()[0]
    return kolom, fk, indeks, re.sub(r"\s+", " ", sql[sql.index("("):]).strip()


def _panggil_perlebar_hasil(path):
    """Jalankan `perlebar_hasil_resmi` di transaksi dengan FK nonaktif, seperti `database.siapkan`."""
    with database.buka(path) as kon:
        kon.execute("PRAGMA foreign_keys = OFF")
        kon.execute("BEGIN IMMEDIATE")
        hasil = schema_lomba.perlebar_hasil_resmi(kon)
        kon.execute("COMMIT")
    return hasil


def test_migrasi_hasil_membawa_semua_baris_dengan_id_dan_isi_yang_sama(tmp_path):
    path = tmp_path / "lama.db"
    _buat_db_lama(path)
    sebelum = _ambil_hasil(path)

    database.siapkan(path)

    assert len(sebelum) == 2
    assert _ambil_hasil(path) == sebelum


def test_migrasi_hasil_idempoten_dan_panggilan_kedua_tidak_membangun_ulang(tmp_path):
    path = tmp_path / "lama.db"
    _buat_db_lama(path)
    database.siapkan(path)
    sekali = _ambil_hasil(path)

    database.siapkan(path)

    assert _ambil_hasil(path) == sekali
    assert _panggil_perlebar_hasil(path) is False
    with database.buka(path) as kon:
        assert kon.execute("PRAGMA foreign_key_check").fetchall() == []
        assert "idx_lomba_hasil_resmi_siswa" in [r[1] for r in kon.execute("PRAGMA index_list(lomba_hasil_resmi)")]


def test_check_setelah_migrasi_menerima_tidak_ikut_dan_menolak_nilai_asing(tmp_path):
    path = tmp_path / "lama.db"
    anak_a, _ = _buat_db_lama(path)
    database.siapkan(path)

    with database.buka(path) as kon:
        for nilai in ("juara", "Tidak_ikut"):
            with pytest.raises(sqlite3.IntegrityError):
                kon.execute(INSERT_HASIL_BARU, (ID_ARSIP, anak_a, nilai, None, SEKARANG))
        kon.execute(INSERT_HASIL_BARU, (ID_ARSIP, anak_a, "tidak_ikut", "Berhalangan", SEKARANG))
        jumlah = kon.execute("SELECT COUNT(*) FROM lomba_hasil_resmi WHERE hasil = 'tidak_ikut'").fetchone()[0]
    assert jumlah == 1


def test_db_baru_dan_db_migrasi_punya_bentuk_lomba_hasil_resmi_yang_sama(tmp_path):
    baru, lama = tmp_path / "baru.db", tmp_path / "lama.db"
    database.siapkan(baru)
    _buat_db_lama(lama)
    database.siapkan(lama)

    with database.buka(baru) as kon_baru, database.buka(lama) as kon_lama:
        assert _bentuk_hasil(kon_lama) == _bentuk_hasil(kon_baru)


def test_perlebar_hasil_menolak_bila_foreign_key_hidup_dan_di_luar_transaksi(tmp_path):
    path = tmp_path / "lama.db"
    _buat_db_lama(path)
    with database.buka(path) as kon:
        kon.execute("BEGIN IMMEDIATE")
        with pytest.raises(sqlite3.IntegrityError):
            schema_lomba.perlebar_hasil_resmi(kon)
        kon.execute("ROLLBACK")
    with database.buka(path) as kon:
        kon.execute("PRAGMA foreign_keys = OFF")
        with pytest.raises(sqlite3.IntegrityError):
            schema_lomba.perlebar_hasil_resmi(kon)
        assert schema_lomba.hasil_menerima_tidak_ikut(kon) is False


def test_catat_tidak_ikut_di_basis_belum_migrasi_ditolak_tanpa_tulis(tmp_path):
    path = tmp_path / "lama.db"
    anak_a, _ = _buat_db_lama(path)
    sebelum = _ambil_hasil(path)

    with database.buka(path) as kon:
        with pytest.raises(hasil_resmi.HasilBelumSiap):
            hasil_resmi.catat(kon, ID_COREXIS, anak_a, "tidak_ikut", None, "guru", SEKARANG)
        hasil_resmi.catat(kon, ID_COREXIS, anak_a, "perak", None, "guru", SEKARANG)

    assert issubclass(hasil_resmi.HasilBelumSiap, sqlite3.IntegrityError)
    assert [r[3] for r in _ambil_hasil(path)] == ["perak", "peserta"]
    assert len(sebelum) == 2


def test_setelah_migrasi_catat_tidak_ikut_diterima_dan_menyaring_dari_pembaca_anak(tmp_path):
    path = tmp_path / "lama.db"
    anak_a, _ = _buat_db_lama(path)
    database.siapkan(path)

    with database.buka(path) as kon:
        hasil_resmi.catat(kon, ID_COREXIS, anak_a, "tidak_ikut", "Berhalangan", "guru", SEKARANG)
        assert hasil_resmi.menerima_tidak_ikut(kon) is True
        assert [h.hasil for h in hasil_resmi.untuk_event(kon, ID_COREXIS).values()] == ["tidak_ikut"]
        assert hasil_resmi.untuk_siswa(kon, anak_a) == ()


def test_migrasi_keterangan_menambah_kolom_dan_baris_lama_tetap_null(tmp_path):
    path = tmp_path / "lama.db"
    _buat_db_lama(path)
    with database.buka(path) as kon:
        assert "keterangan" not in [r[1] for r in kon.execute("PRAGMA table_info(lomba_event)")]

    database.siapkan(path)

    with database.buka(path) as kon:
        kolom = [r[1] for r in kon.execute("PRAGMA table_info(lomba_event)")]
        keterangan = dict(kon.execute("SELECT id, keterangan FROM lomba_event").fetchall())
    assert kolom[-1] == "keterangan"
    assert keterangan == {ID_COREXIS: None, ID_ARSIP: None}


def test_check_keterangan_menolak_kosong_dan_lebih_dari_80_karakter(tmp_path):
    path = tmp_path / "baru.db"
    database.siapkan(path)

    with database.buka(path) as kon:
        for nilai in ("", "x" * 81):
            with pytest.raises(sqlite3.IntegrityError):
                kon.execute("UPDATE lomba_event SET keterangan = ? WHERE id = ?", (nilai, ID_COREXIS))
        kon.execute("UPDATE lomba_event SET keterangan = ? WHERE id = ?", ("x" * 80, ID_COREXIS))


def test_migrasi_keterangan_idempoten_dan_seed_tidak_menimpa_isi_admin(tmp_path):
    path = tmp_path / "lama.db"
    _buat_db_lama(path)
    database.siapkan(path)
    with database.buka(path) as kon:
        kon.execute("UPDATE lomba_event SET keterangan = 'Catatan admin' WHERE id = ?", (ID_COREXIS,))

    database.siapkan(path)

    with database.buka(path) as kon:
        kolom = [r[1] for r in kon.execute("PRAGMA table_info(lomba_event)") if r[1] == "keterangan"]
        keterangan = kon.execute("SELECT keterangan FROM lomba_event WHERE id = ?", (ID_COREXIS,)).fetchone()[0]
    assert kolom == ["keterangan"] and keterangan == "Catatan admin"


def test_db_baru_seed_corexis_membawa_keterangan_penyelenggara(tmp_path):
    path = tmp_path / "baru.db"
    database.siapkan(path)

    with database.buka(path) as kon:
        keterangan = kon.execute("SELECT keterangan FROM lomba_event WHERE id = ?", (ID_COREXIS,)).fetchone()[0]
    assert keterangan == KETERANGAN_CORE


def test_tabel_lomba_event_db_baru_dan_migrasi_punya_kolom_yang_sama(tmp_path):
    baru, lama = tmp_path / "baru.db", tmp_path / "lama.db"
    database.siapkan(baru)
    _buat_db_lama(lama)
    database.siapkan(lama)

    with database.buka(baru) as kon_baru, database.buka(lama) as kon_lama:
        kolom_baru = [tuple(r) for r in kon_baru.execute("PRAGMA table_xinfo(lomba_event)")]
        kolom_lama = [tuple(r) for r in kon_lama.execute("PRAGMA table_xinfo(lomba_event)")]
    assert kolom_baru == kolom_lama
