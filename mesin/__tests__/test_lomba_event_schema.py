"""Skema event Lomba (7a): tabel `lomba_event`, PK `lomba_penugasan` (siswa_id, paket_id), dan migrasi dari DB 23 Nov 2026.

DB lama dibuat dari DDL beku (lomba_penugasan dengan PK siswa_id, tanpa lomba_event), bukan impor modul, supaya tes
tetap menggambarkan DB produksi lama walau skema kode berubah lagi. Semua data sintetis di tmp_path.
"""
import re
import sqlite3

import pytest

import contest_assignment_store as AS
import contest_paket as PK
import database
import schema_lomba

DDL_LAMA_23_NOV = """
DROP TABLE IF EXISTS lomba_event;
DROP TABLE lomba_penugasan;
CREATE TABLE lomba_penugasan (
    siswa_id              INTEGER PRIMARY KEY REFERENCES siswa(id) ON DELETE CASCADE,
    paket_id              TEXT    NOT NULL CHECK (length(paket_id) BETWEEN 1 AND 64),
    aktif                 INTEGER NOT NULL CHECK (aktif IN (0, 1)),
    target_harian         INTEGER CHECK (target_harian IS NULL OR target_harian BETWEEN 0 AND 5),
    tampil_hitung_mundur  INTEGER CHECK (tampil_hitung_mundur IS NULL OR tampil_hitung_mundur IN (0, 1)),
    diubah_epoch          INTEGER NOT NULL,
    diubah_oleh           TEXT    NOT NULL DEFAULT '' CHECK (length(diubah_oleh) <= 64),
    durasi_latihan_detik  INTEGER CHECK (durasi_latihan_detik IS NULL OR durasi_latihan_detik BETWEEN 300 AND 10800),
    durasi_simulasi_detik INTEGER CHECK (durasi_simulasi_detik IS NULL OR durasi_simulasi_detik BETWEEN 300 AND 10800),
    tanggal_lomba         TEXT    DEFAULT '2026-12-12' CHECK (tanggal_lomba IS NULL OR (length(tanggal_lomba) = 10 AND tanggal_lomba GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' AND date(tanggal_lomba) IS tanggal_lomba)),
    nama_lomba            TEXT    DEFAULT 'Grand Final Corexis' CHECK (nama_lomba IS NULL OR length(nama_lomba) BETWEEN 1 AND 60)
);
"""
KOLOM_PENUGASAN = (
    "siswa_id, paket_id, aktif, target_harian, tampil_hitung_mundur, diubah_epoch, diubah_oleh, "
    "durasi_latihan_detik, durasi_simulasi_detik, tanggal_lomba, nama_lomba"
)
KOLOM_EVENT_UJI = (
    "id, nama, nama_pendek, tanggal, status, kelas_min, kelas_maks, jumlah_soal, jumlah_isian, isian_simulasi, "
    "durasi_latihan_detik, durasi_simulasi_detik, target_harian, tampil_hitung_mundur, diubah_epoch, diubah_oleh"
)
ID_COREXIS = PK.COREXIS_2026_L1.id
PAKET_TAK_DIKENAL = "paket_lama_tak_dikenal"
SEKARANG = 1_800_000_000


def _buat_db_lama(path):
    """DB versi sekarang, lalu penugasan diganti bentuk 23 Nov (tanpa lomba_event) berisi tiga baris sintetis."""
    database.siapkan(path)
    kon = sqlite3.connect(str(path))
    kon.row_factory = sqlite3.Row
    kon.execute("PRAGMA foreign_keys = OFF")
    kon.executescript(DDL_LAMA_23_NOV)
    kon.execute("PRAGMA foreign_keys = ON")
    for nama in ("Anak A", "Anak B", "Anak C"):
        kon.execute("INSERT INTO siswa(nama, pemilik) VALUES (?, 'guru')", (nama,))
    a, b, c = (r[0] for r in kon.execute("SELECT id FROM siswa ORDER BY id"))
    kon.executemany(
        f"INSERT INTO lomba_penugasan({KOLOM_PENUGASAN}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (a, ID_COREXIS, 1, 3, 0, 1000, "guru-a", 1200, 2400, "2027-02-01", "Lomba A"),
            (b, ID_COREXIS, 0, None, None, 2000, "", None, None, None, None),
            (c, PAKET_TAK_DIKENAL, 1, 4, 1, 3000, "guru-c", 600, 1800, None, "Lomba C"),
        ],
    )
    kon.commit()
    kon.close()
    return a, b, c


def _penugasan(path):
    with database.buka(path) as kon:
        return [tuple(r) for r in kon.execute(
            f"SELECT {KOLOM_PENUGASAN} FROM lomba_penugasan ORDER BY siswa_id, paket_id")]


def _bentuk(kon, tabel):
    """Bentuk tabel yang dibandingkan: kolom, FK (termasuk on_delete), indeks tanpa nama, dan badan DDL ternormalisasi."""
    kolom = [tuple(r) for r in kon.execute(f"PRAGMA table_xinfo({tabel})")]
    fk = [tuple(r) for r in kon.execute(f"PRAGMA foreign_key_list({tabel})")]
    indeks = sorted(
        (r[2], r[3], r[4], tuple(k[2] for k in kon.execute(f"PRAGMA index_info({r[1]})")))
        for r in kon.execute(f"PRAGMA index_list({tabel})")
    )
    sql = kon.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?", (tabel,)).fetchone()[0]
    badan = re.sub(r"\s+", " ", sql[sql.index("("):]).strip()
    return kolom, fk, indeks, badan


def _tambah_event(kon, id_event, status):
    kon.execute(
        f"INSERT INTO lomba_event({KOLOM_EVENT_UJI}) VALUES (?, 'Event uji', 'Uji', NULL, ?, 1, 9, 10, 2, 5, "
        "900, 3600, 2, 1, 0, 'uji')",
        (id_event, status),
    )


def _panggil_perlebar(path):
    """Jalankan fungsi migrasi di transaksi dengan FK nonaktif, seperti `database.siapkan`."""
    with database.buka(path) as kon:
        kon.execute("PRAGMA foreign_keys = OFF")
        kon.execute("BEGIN IMMEDIATE")
        hasil = schema_lomba.perlebar_penugasan_event(kon)
        kon.execute("COMMIT")
    return hasil


def test_db_baru_dan_db_hasil_migrasi_punya_bentuk_lomba_event_dan_penugasan_yang_sama(tmp_path):
    baru = tmp_path / "baru.db"
    lama = tmp_path / "lama.db"
    database.siapkan(baru)
    _buat_db_lama(lama)
    database.siapkan(lama)

    with database.buka(baru) as kon_baru, database.buka(lama) as kon_lama:
        for tabel in ("lomba_event", "lomba_penugasan"):
            assert _bentuk(kon_lama, tabel) == _bentuk(kon_baru, tabel)


def test_db_baru_tidak_membangun_ulang_penugasan_dan_langsung_punya_pk_komposit(tmp_path):
    path = tmp_path / "baru.db"
    database.siapkan(path)

    assert _panggil_perlebar(path) is False
    with database.buka(path) as kon:
        pk = [r["name"] for r in kon.execute("PRAGMA table_info(lomba_penugasan)") if r["pk"]]
    assert pk == ["siswa_id", "paket_id"]


def test_migrasi_membawa_semua_baris_dan_setiap_kolomnya_tanpa_berubah(tmp_path):
    path = tmp_path / "lama.db"
    _buat_db_lama(path)
    with database.buka(path) as kon:
        sebelum = [tuple(r) for r in kon.execute(
            f"SELECT {KOLOM_PENUGASAN} FROM lomba_penugasan ORDER BY siswa_id, paket_id")]

    database.siapkan(path)

    assert len(sebelum) == 3
    assert _penugasan(path) == sebelum


def test_migrasi_idempoten_dua_kali_dan_panggilan_kedua_tidak_membangun_ulang(tmp_path):
    path = tmp_path / "lama.db"
    _buat_db_lama(path)
    database.siapkan(path)
    sekali = _penugasan(path)

    database.siapkan(path)

    assert _penugasan(path) == sekali
    assert _panggil_perlebar(path) is False
    with database.buka(path) as kon:
        assert kon.execute("PRAGMA foreign_key_check").fetchall() == []
        assert kon.execute("SELECT COUNT(*) FROM lomba_event").fetchone()[0] == 2


def test_paket_tak_dikenal_menjadi_event_arsip_placeholder_dan_corexis_ter_seed(tmp_path):
    path = tmp_path / "lama.db"
    _buat_db_lama(path)

    database.siapkan(path)

    with database.buka(path) as kon:
        arsip = kon.execute("SELECT * FROM lomba_event WHERE id = ?", (PAKET_TAK_DIKENAL,)).fetchone()
        corexis = kon.execute("SELECT status, kelas_min, kelas_maks FROM lomba_event WHERE id = ?",
                              (ID_COREXIS,)).fetchone()
    assert (arsip["nama"], arsip["nama_pendek"], arsip["status"], arsip["tanggal"]) == (
        PAKET_TAK_DIKENAL, PAKET_TAK_DIKENAL, "arsip", None)
    assert (corexis["status"], corexis["kelas_min"], corexis["kelas_maks"]) == ("aktif", 1, 2)


def test_seed_corexis_sama_dengan_paket_aktif_kode(tmp_path):
    path = tmp_path / "baru.db"
    database.siapkan(path)

    with database.buka(path) as kon:
        baris = kon.execute("SELECT * FROM lomba_event WHERE id = ?", (ID_COREXIS,)).fetchone()
    paket = PK.COREXIS_2026_L1
    assert (baris["nama"], baris["nama_pendek"], baris["tanggal"]) == (
        paket.nama, paket.nama_pendek, paket.tanggal_lomba.isoformat())
    assert (baris["durasi_latihan_detik"], baris["durasi_simulasi_detik"], baris["target_harian"]) == (
        paket.durasi_detik, paket.durasi_simulasi_detik, paket.target_harian)
    assert (baris["jumlah_soal"], baris["jumlah_isian"], baris["isian_simulasi"], baris["tampil_hitung_mundur"]) == (
        paket.jumlah_soal, paket.jumlah_isian, paket.jumlah_isian_simulasi, int(paket.tampil_hitung_mundur))


def test_seed_tidak_menimpa_perubahan_admin_pada_siapkan_berikutnya(tmp_path):
    path = tmp_path / "baru.db"
    database.siapkan(path)
    with database.buka(path) as kon:
        kon.execute("UPDATE lomba_event SET status = 'arsip' WHERE id = ?", (ID_COREXIS,))

    database.siapkan(path)

    with database.buka(path) as kon:
        assert kon.execute("SELECT status FROM lomba_event WHERE id = ?", (ID_COREXIS,)).fetchone()[0] == "arsip"


def test_hapus_event_yang_masih_dirujuk_penugasan_ditolak(tmp_path):
    path = tmp_path / "lama.db"
    _buat_db_lama(path)
    database.siapkan(path)

    with pytest.raises(sqlite3.IntegrityError):
        with database.buka(path) as kon:
            kon.execute("DELETE FROM lomba_event WHERE id = ?", (ID_COREXIS,))


def test_hapus_siswa_ikut_menghapus_penugasan_di_semua_event(tmp_path):
    path = tmp_path / "baru.db"
    database.siapkan(path)
    with database.buka(path) as kon:
        _tambah_event(kon, "event_uji_dua", "arsip")
        siswa = kon.execute("INSERT INTO siswa(nama, pemilik) VALUES ('Anak D', 'guru')").lastrowid
        kon.executemany(
            f"INSERT INTO lomba_penugasan({KOLOM_PENUGASAN}) VALUES (?, ?, 1, NULL, NULL, 1, '', NULL, NULL, NULL, NULL)",
            [(siswa, ID_COREXIS), (siswa, "event_uji_dua")],
        )

    with database.buka(path) as kon:
        kon.execute("DELETE FROM siswa WHERE id = ?", (siswa,))
        sisa = kon.execute("SELECT COUNT(*) FROM lomba_penugasan WHERE siswa_id = ?", (siswa,)).fetchone()[0]
    assert sisa == 0


def test_pk_komposit_mengizinkan_dua_event_untuk_satu_siswa_tetapi_menolak_duplikat(tmp_path):
    path = tmp_path / "baru.db"
    database.siapkan(path)
    with database.buka(path) as kon:
        _tambah_event(kon, "event_uji_dua", "arsip")
        siswa = kon.execute("INSERT INTO siswa(nama, pemilik) VALUES ('Anak E', 'guru')").lastrowid
        kon.execute(f"INSERT INTO lomba_penugasan({KOLOM_PENUGASAN}) VALUES (?, ?, 1, NULL, NULL, 1, '', NULL, NULL, NULL, NULL)",
                    (siswa, ID_COREXIS))
        kon.execute(f"INSERT INTO lomba_penugasan({KOLOM_PENUGASAN}) VALUES (?, ?, 0, NULL, NULL, 1, '', NULL, NULL, NULL, NULL)",
                    (siswa, "event_uji_dua"))

    with pytest.raises(sqlite3.IntegrityError):
        with database.buka(path) as kon:
            kon.execute(f"INSERT INTO lomba_penugasan({KOLOM_PENUGASAN}) VALUES (?, ?, 1, NULL, NULL, 1, '', NULL, NULL, NULL, NULL)",
                        (siswa, ID_COREXIS))


def test_atur_dan_ambil_tetap_membaca_baris_paket_aktif_walau_ada_baris_event_lain(tmp_path):
    path = tmp_path / "baru.db"
    database.siapkan(path)
    with database.buka(path) as kon:
        _tambah_event(kon, "event_uji_dua", "arsip")
        siswa = kon.execute("INSERT INTO siswa(nama, pemilik) VALUES ('Anak F', 'guru')").lastrowid
        kon.execute(f"INSERT INTO lomba_penugasan({KOLOM_PENUGASAN}) VALUES (?, 'event_uji_dua', 1, NULL, NULL, 1, '', NULL, NULL, NULL, NULL)",
                    (siswa,))

    with database.buka(path) as kon:
        hasil = AS.atur(kon, siswa, aktif=False, target_harian=2, tampil_hitung_mundur=True,
                        durasi_latihan_detik=None, durasi_simulasi_detik=None, tanggal_lomba=None,
                        nama_lomba=None, sekarang=SEKARANG, oleh="guru")
        lama = kon.execute("SELECT aktif FROM lomba_penugasan WHERE siswa_id = ? AND paket_id = 'event_uji_dua'",
                           (siswa,)).fetchone()[0]
    assert (hasil.paket_id, hasil.aktif) == (ID_COREXIS, False)
    assert lama == 1


def test_event_menolak_status_dan_tanggal_di_luar_aturan(tmp_path):
    path = tmp_path / "baru.db"
    database.siapkan(path)

    with database.buka(path) as kon:
        with pytest.raises(sqlite3.IntegrityError):
            _tambah_event(kon, "event_status_salah", "bogus")
    with database.buka(path) as kon:
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute(
                f"INSERT INTO lomba_event({KOLOM_EVENT_UJI}) VALUES ('event_tanggal_salah', 'x', 'x', '2026-02-30', "
                "'draf', 1, 9, 10, 2, 5, 900, 3600, 2, 1, 0, 'uji')")


def test_perlebar_penugasan_menolak_di_luar_transaksi(tmp_path):
    path = tmp_path / "baru.db"
    database.siapkan(path)

    with pytest.raises(sqlite3.IntegrityError):
        with database.buka(path) as kon:
            schema_lomba.perlebar_penugasan_event(kon)
