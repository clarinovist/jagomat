"""Metadata contoh Lomba (P7g-2): DB terpisah lazy 0600, append-only, sidik unik, dan CHECK di tingkat DB."""
import sqlite3
import stat

import pytest

import lomba_contoh_bentuk as B
import lomba_contoh_dasar as dasar

ID_A = "a" * 32
ID_B = "b" * 32


@pytest.fixture()
def db_uji(tmp_path, monkeypatch):
    lokasi = tmp_path / "lomba-contoh.db"
    monkeypatch.setenv(B.ENV_DB, str(lokasi))
    return lokasi


def _baris(berkas_id, sha, diunggah="2026-12-03T01:00:00+00:00"):
    return {
        "id": berkas_id, "nama_tampil": "OMK 2025.pdf", "mime": "application/pdf", "ukuran": 1234,
        "sha256": sha, "sumber": "OSN 2025", "kelas_sasaran": "3-4", "bank_tujuan": "lomba_level_1",
        "format_beda": 0, "format_lomba": None, "diunggah": diunggah, "oleh": "admin",
    }


def test_baca_dari_berkas_belum_ada_kosong_tanpa_membuat_berkas(db_uji):
    # Arrange / Act / Assert
    assert dasar.daftar() == []
    assert dasar.ambil(ID_A) is None
    assert dasar.sha_ada(["c" * 64]) == set()
    assert not db_uji.exists()


def test_simpan_banyak_lalu_daftar_terbaru_dulu_dan_berkas_0600(db_uji):
    # Arrange
    lama = _baris(ID_A, "1" * 64, "2026-12-01T01:00:00+00:00")
    baru = _baris(ID_B, "2" * 64, "2026-12-03T01:00:00+00:00")

    # Act
    dasar.simpan_banyak([lama, baru])

    # Assert
    assert [b["id"] for b in dasar.daftar()] == [ID_B, ID_A]
    assert dasar.ambil(ID_A)["sha256"] == "1" * 64
    assert stat.S_IMODE(db_uji.stat().st_mode) == 0o600
    assert dasar.sha_ada(["1" * 64, "9" * 64]) == {"1" * 64}


def test_sha_ganda_di_db_menolak_seluruh_kiriman_tanpa_tulis(db_uji):
    # Arrange
    dasar.simpan_banyak([_baris(ID_A, "1" * 64)])

    # Act / Assert
    with pytest.raises(dasar.SudahAda):
        dasar.simpan_banyak([_baris(ID_B, "2" * 64), _baris("c" * 32, "1" * 64)])
    assert [b["id"] for b in dasar.daftar()] == [ID_A]


def test_tandai_hapus_menyembunyikan_berkas_dan_idempoten(db_uji):
    # Arrange
    dasar.simpan_banyak([_baris(ID_A, "1" * 64)])

    # Act
    pertama = dasar.tandai_hapus(ID_A, "admin", "admin", 1767400000)
    kedua = dasar.tandai_hapus(ID_A, "admin", "admin", 1767400001)

    # Assert
    assert pertama is True and kedua is False
    assert dasar.daftar() == []
    assert dasar.ambil(ID_A) is None


def test_tabel_append_only_menolak_ubah_dan_hapus(db_uji):
    # Arrange
    dasar.simpan_banyak([_baris(ID_A, "1" * 64)])
    kon = sqlite3.connect(db_uji)

    # Act / Assert
    try:
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute("UPDATE contoh_berkas SET oleh = 'x'")
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute("DELETE FROM contoh_berkas")
    finally:
        kon.close()


@pytest.mark.parametrize("ubah", [
    {"mime": "text/html"},
    {"kelas_sasaran": "1-2"},
    {"format_beda": 2},
    {"format_lomba": "x" * (B.MAKS_FORMAT_LOMBA + 1)},
    {"ukuran": 0},
    {"id": "A" * 32},
])
def test_check_db_menolak_nilai_di_luar_bentuk(db_uji, ubah):
    # Arrange
    baris = {**_baris(ID_A, "1" * 64), **ubah}

    # Act / Assert
    with pytest.raises(sqlite3.IntegrityError):
        dasar.simpan_banyak([baris])


def test_contoh_hapus_wajib_merujuk_berkas_yang_ada(db_uji):
    # Arrange
    dasar.simpan_banyak([_baris(ID_A, "1" * 64)])
    kon = sqlite3.connect(db_uji)

    # Act / Assert
    try:
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute("PRAGMA foreign_keys = ON")
            kon.execute("INSERT INTO contoh_hapus VALUES ('d' * 32, 'x', 'admin', 'admin')")
    finally:
        kon.close()


def test_berkas_db_tanpa_skema_dibaca_kosong_tanpa_membuat_tabel(db_uji):
    # Arrange: berkas db ada tetapi belum punya tabel (jendela tulis pertama)
    sqlite3.connect(db_uji).close()

    # Act
    hasil = (dasar.daftar(), dasar.ambil(ID_A), dasar.sha_ada(["1" * 64]))

    # Assert
    assert hasil == ([], None, set())
    kon = sqlite3.connect(db_uji)
    try:
        assert kon.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()[0] == 0
    finally:
        kon.close()


def test_sidik_berkas_yang_sudah_dihapus_boleh_diunggah_ulang(db_uji):
    # Arrange
    dasar.simpan_banyak([_baris(ID_A, "1" * 64)])
    dasar.tandai_hapus(ID_A, "admin", "admin", 1767400000)

    # Act
    sebelum = dasar.sha_ada(["1" * 64])
    dasar.simpan_banyak([_baris(ID_B, "1" * 64)])

    # Assert
    assert sebelum == set()
    assert [b["id"] for b in dasar.daftar()] == [ID_B]
    assert dasar.sha_ada(["1" * 64]) == {"1" * 64}
    with pytest.raises(dasar.SudahAda):
        dasar.simpan_banyak([_baris("c" * 32, "1" * 64)])


SKEMA_V1_SIDIK = """CREATE TABLE contoh_berkas(id TEXT PRIMARY KEY, nama_tampil TEXT, mime TEXT, ukuran INTEGER,
    sha256 TEXT NOT NULL UNIQUE, sumber TEXT, kelas_sasaran TEXT, bank_tujuan TEXT, format_beda INTEGER,
    diunggah TEXT, oleh TEXT)"""


def test_db_versi_1_ditolak_untuk_tulis_dan_dibaca_kosong(db_uji):
    # Arrange: bentuk 7g-2 (sidik UNIQUE, user_version 1)
    kon = sqlite3.connect(db_uji)
    kon.execute(SKEMA_V1_SIDIK)
    kon.execute("PRAGMA user_version = 1")
    kon.commit()
    kon.close()

    # Act / Assert
    with pytest.raises(dasar.SkemaTidakCocok):
        dasar.simpan_banyak([_baris(ID_A, "1" * 64)])
    assert dasar.daftar() == []
    kon = sqlite3.connect(db_uji)
    try:
        assert kon.execute("SELECT COUNT(*) FROM contoh_berkas").fetchone()[0] == 0
        assert kon.execute("PRAGMA user_version").fetchone()[0] == 1
    finally:
        kon.close()

SKEMA_V3_TANPA_FORMAT = """CREATE TABLE contoh_berkas(
    id TEXT PRIMARY KEY, nama_tampil TEXT NOT NULL, mime TEXT NOT NULL, ukuran INTEGER NOT NULL,
    sha256 TEXT NOT NULL, sumber TEXT NOT NULL, kelas_sasaran TEXT NOT NULL, bank_tujuan TEXT NOT NULL,
    format_beda INTEGER NOT NULL, diunggah TEXT NOT NULL, oleh TEXT NOT NULL);
CREATE TABLE contoh_hapus(
    berkas_id TEXT PRIMARY KEY REFERENCES contoh_berkas(id), dihapus TEXT NOT NULL, oleh TEXT NOT NULL,
    alasan TEXT NOT NULL);
"""


def test_format_lomba_tersimpan_dan_terbaca_kembali(db_uji):
    # Arrange
    baris = {**_baris(ID_A, "1" * 64), "format_lomba": "25 soal · 90 menit", "format_beda": 1}

    # Act
    dasar.simpan_banyak([baris])

    # Assert
    assert dasar.ambil(ID_A)["format_lomba"] == "25 soal · 90 menit"


def test_db_v3_tanpa_kolom_format_dibaca_null_lalu_tulis_menambah_kolom_sekali(db_uji):
    # Arrange: DB yang belum pernah ditulis sejak kolom format_lomba ada
    kon = sqlite3.connect(db_uji)
    kon.executescript(SKEMA_V3_TANPA_FORMAT)
    kon.execute("INSERT INTO contoh_berkas VALUES (?, 'lama.pdf', 'application/pdf', 1234, ?, 'OSN', '3-4', "
                "'lomba_level_1', 0, '2026-12-03T01:00:00+00:00', 'admin')", (ID_A, "2" * 64))
    kon.execute("PRAGMA user_version = 3")
    kon.commit()
    kon.close()

    # Act
    dibaca = dasar.daftar()
    dasar.simpan_banyak([_baris(ID_B, "3" * 64)])
    dasar.simpan_banyak([_baris("c" * 32, "4" * 64)])

    # Assert
    assert [b["format_lomba"] for b in dibaca] == [None]
    kolom = [k[1] for k in sqlite3.connect(db_uji).execute("PRAGMA table_info(contoh_berkas)")]
    assert kolom.count("format_lomba") == 1
    assert len(dasar.daftar()) == 3
