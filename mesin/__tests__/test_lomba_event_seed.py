"""Tabel `lomba_event` + seed Corexis (7a-i): aditif, tanpa mengubah `lomba_penugasan` (PK tetap siswa_id).

DB lama dibuat dari DDL beku (tanpa lomba_event, penugasan bentuk 23 Nov 2026), bukan impor modul. Tes juga
menjaga image lama tetap bisa membaca dan menulis penugasan di DB hasil 7a-i: SQL upsert lama memakai
`ON CONFLICT(siswa_id)`, jadi bentuk PK harus tetap satu kolom. Data sintetis di tmp_path.
"""
import re
import sqlite3

import pytest

import contest_assignment_store as AS
import contest_paket as PK
import database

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
# Upsert persis seperti image lama (contest_assignment_store sebelum 7a) menulis penugasan.
UPSERT_LAMA = (
    "INSERT INTO lomba_penugasan(siswa_id, paket_id, aktif, diubah_epoch, diubah_oleh) VALUES (?, ?, ?, 1, 'guru') "
    "ON CONFLICT(siswa_id) DO UPDATE SET paket_id = excluded.paket_id, aktif = excluded.aktif"
)


def _buat_db_lama(path):
    """DB versi sekarang, lalu lomba_event dihapus (seperti DB 23 Nov) dan tiga penugasan sintetis ditanam."""
    database.siapkan(path)
    kon = sqlite3.connect(str(path))
    kon.row_factory = sqlite3.Row
    kon.execute("DROP TABLE lomba_event")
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
    """Bentuk tabel: kolom, FK (termasuk on_delete), indeks tanpa nama, dan badan DDL ternormalisasi."""
    kolom = [tuple(r) for r in kon.execute(f"PRAGMA table_xinfo({tabel})")]
    fk = [tuple(r) for r in kon.execute(f"PRAGMA foreign_key_list({tabel})")]
    indeks = sorted(
        (r[2], r[3], r[4], tuple(k[2] for k in kon.execute(f"PRAGMA index_info({r[1]})")))
        for r in kon.execute(f"PRAGMA index_list({tabel})")
    )
    sql = kon.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?", (tabel,)).fetchone()[0]
    badan = re.sub(r"\s+", " ", sql[sql.index("("):]).strip()
    return kolom, fk, indeks, badan


def _event(path, id_event):
    with database.buka(path) as kon:
        return kon.execute("SELECT * FROM lomba_event WHERE id = ?", (id_event,)).fetchone()


def test_db_baru_punya_event_corexis_sesuai_paket_aktif_kode(tmp_path):
    path = tmp_path / "baru.db"

    database.siapkan(path)

    baris = _event(path, ID_COREXIS)
    paket = PK.COREXIS_2026_L1
    assert (baris["nama"], baris["nama_pendek"], baris["tanggal"]) == (
        paket.nama, paket.nama_pendek, paket.tanggal_lomba.isoformat())
    assert (baris["status"], baris["kelas_min"], baris["kelas_maks"]) == ("aktif", 1, 2)
    assert (baris["durasi_latihan_detik"], baris["durasi_simulasi_detik"], baris["target_harian"]) == (
        paket.durasi_detik, paket.durasi_simulasi_detik, paket.target_harian)
    assert (baris["jumlah_soal"], baris["jumlah_isian"], baris["isian_simulasi"], baris["tampil_hitung_mundur"]) == (
        paket.jumlah_soal, paket.jumlah_isian, paket.jumlah_isian_simulasi, int(paket.tampil_hitung_mundur))


def test_siapkan_berulang_tidak_menggandakan_seed_dan_tidak_menimpa_status_admin(tmp_path):
    path = tmp_path / "baru.db"
    database.siapkan(path)
    with database.buka(path) as kon:
        kon.execute("UPDATE lomba_event SET status = 'arsip' WHERE id = ?", (ID_COREXIS,))

    database.siapkan(path)
    database.siapkan(path)

    with database.buka(path) as kon:
        jumlah, status = kon.execute(
            "SELECT COUNT(*), MAX(status) FROM lomba_event WHERE id = ?", (ID_COREXIS,)).fetchone()
    assert (jumlah, status) == (1, "arsip")


def test_db_lama_mendapat_event_corexis_tanpa_menyentuh_penugasan(tmp_path):
    path = tmp_path / "lama.db"
    _buat_db_lama(path)
    sebelum = _penugasan(path)

    database.siapkan(path)
    sekali = _penugasan(path)
    database.siapkan(path)

    assert sekali == sebelum == _penugasan(path)
    assert len(sebelum) == 3
    assert _event(path, ID_COREXIS)["status"] == "aktif"


def test_bentuk_lomba_penugasan_tetap_pk_siswa_saja_tanpa_fk_baru(tmp_path):
    baru = tmp_path / "baru.db"
    lama = tmp_path / "lama.db"
    database.siapkan(baru)
    _buat_db_lama(lama)
    database.siapkan(lama)

    with database.buka(baru) as kon_baru, database.buka(lama) as kon_lama:
        assert _bentuk(kon_lama, "lomba_penugasan") == _bentuk(kon_baru, "lomba_penugasan")
        pk = [r["name"] for r in kon_baru.execute("PRAGMA table_info(lomba_penugasan)") if r["pk"]]
        fk = kon_baru.execute("PRAGMA foreign_key_list(lomba_penugasan)").fetchall()
    assert pk == ["siswa_id"]
    assert [r["table"] for r in fk] == ["siswa"]


def test_db_baru_dan_db_lama_punya_bentuk_lomba_event_yang_sama(tmp_path):
    baru = tmp_path / "baru.db"
    lama = tmp_path / "lama.db"
    database.siapkan(baru)
    _buat_db_lama(lama)
    database.siapkan(lama)

    with database.buka(baru) as kon_baru, database.buka(lama) as kon_lama:
        assert _bentuk(kon_lama, "lomba_event") == _bentuk(kon_baru, "lomba_event")


@pytest.mark.parametrize("dibangun_dari_lama", [False, True], ids=["db_baru", "db_lama_migrasi"])
def test_image_lama_tetap_bisa_menulis_dan_membaca_penugasan_di_db_7a_i(tmp_path, dibangun_dari_lama):
    path = tmp_path / "uji.db"
    if dibangun_dari_lama:
        _, _, c = _buat_db_lama(path)
        database.siapkan(path)
    else:
        database.siapkan(path)
        with database.buka(path) as kon:
            c = kon.execute("INSERT INTO siswa(nama, pemilik) VALUES ('Anak D', 'guru')").lastrowid

    with database.buka(path) as kon:
        kon.execute(UPSERT_LAMA, (c, ID_COREXIS, 1))
        kon.execute(UPSERT_LAMA, (c, ID_COREXIS, 0))
        jumlah, aktif = kon.execute(
            "SELECT COUNT(*), MAX(aktif) FROM lomba_penugasan WHERE siswa_id = ?", (c,)).fetchone()
    assert (jumlah, aktif) == (1, 0)

    with database.buka(path) as kon:
        hasil = AS.atur(kon, c, aktif=True, target_harian=2, tampil_hitung_mundur=True,
                        durasi_latihan_detik=None, durasi_simulasi_detik=None, tanggal_lomba=None,
                        nama_lomba=None, sekarang=SEKARANG, oleh="guru")
    assert (hasil.paket_id, hasil.aktif) == (ID_COREXIS, True)


def test_event_menolak_status_dan_tanggal_di_luar_aturan(tmp_path):
    path = tmp_path / "baru.db"
    database.siapkan(path)

    with pytest.raises(sqlite3.IntegrityError):
        with database.buka(path) as kon:
            kon.execute(
                f"INSERT INTO lomba_event({KOLOM_EVENT_UJI}) VALUES ('event_status_salah', 'x', 'x', NULL, 'bogus', "
                "1, 9, 10, 2, 5, 900, 3600, 2, 1, 0, 'uji')")
    with pytest.raises(sqlite3.IntegrityError):
        with database.buka(path) as kon:
            kon.execute(
                f"INSERT INTO lomba_event({KOLOM_EVENT_UJI}) VALUES ('event_tanggal_salah', 'x', 'x', '2026-02-30', "
                "'draf', 1, 9, 10, 2, 5, 900, 3600, 2, 1, 0, 'uji')")
