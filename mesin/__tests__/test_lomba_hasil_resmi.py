"""Tabel `lomba_hasil_resmi` (7f): bentuk, CHECK, FK, upsert, urutan baca, dan migrasi DB lama lewat `database.siapkan`.

DB lama dibuat dengan membuang tabel dari DB baru (seperti basis sebelum 7f). Data sepenuhnya sintetis di tmp_path.
"""
import datetime
import sqlite3

import pytest

import database
import lomba_hasil_resmi as hasil_resmi

ID_EVENT = "corexis_l1_matematika"
ID_EVENT_LAMA = "lomba_uji_lama"
SEKARANG = 1_800_000_000
KOLOM_HASIL = {"id", "event_id", "siswa_id", "hasil", "catatan", "dicatat_oleh", "dicatat_epoch"}
INSERT_MENTAH = ("INSERT INTO lomba_hasil_resmi(event_id, siswa_id, hasil, catatan, dicatat_oleh, dicatat_epoch) "
                 "VALUES (?, ?, ?, ?, ?, ?)")


def _siswa(kon, nama="Anak Sintetis"):
    return database.tambah_siswa(kon, nama, pemilik="guru")


def _kolom(kon):
    return {baris["name"] for baris in kon.execute("PRAGMA table_info(lomba_hasil_resmi)")}


def _tambah_event_lama(kon):
    kon.execute(
        "INSERT INTO lomba_event(id, nama, nama_pendek, tanggal, status, kelas_min, kelas_maks, jumlah_soal, "
        "jumlah_isian, isian_simulasi, durasi_latihan_detik, durasi_simulasi_detik, target_harian, "
        "tampil_hitung_mundur, bank_id, diubah_epoch, diubah_oleh) "
        "VALUES (?, 'Lomba Uji Lama 2026', 'Uji Lama', '2026-10-01', 'arsip', 1, 2, 10, 2, 5, 900, 3600, 2, 1, NULL, 0, 'uji')",
        (ID_EVENT_LAMA,))


def test_db_baru_punya_kolom_hasil_resmi_sesuai_spesifikasi(tmp_path):
    database.siapkan(tmp_path / "baru.db")

    with database.buka(tmp_path / "baru.db") as kon:
        assert _kolom(kon) == KOLOM_HASIL


def test_db_lama_mendapat_tabel_lewat_siapkan_dan_berulang_tanpa_menyentuh_tabel_lain(tmp_path):
    jalur = tmp_path / "lama.db"
    database.siapkan(jalur)
    with database.buka(jalur) as kon:
        siswa = _siswa(kon)
        kon.execute("INSERT INTO lomba_penugasan(siswa_id, paket_id, aktif, diubah_epoch, diubah_oleh) "
                    "VALUES (?, ?, 1, 1, 'guru')", (siswa, ID_EVENT))
        kon.execute("DROP TABLE lomba_hasil_resmi")
    with database.buka(jalur) as kon:
        penugasan_sebelum = [tuple(b) for b in kon.execute("SELECT * FROM lomba_penugasan ORDER BY siswa_id")]

    database.siapkan(jalur)
    database.siapkan(jalur)

    with database.buka(jalur) as kon:
        assert _kolom(kon) == KOLOM_HASIL
        assert [tuple(b) for b in kon.execute("SELECT * FROM lomba_penugasan ORDER BY siswa_id")] == penugasan_sebelum


def test_catat_mengganti_hasil_satu_anak_tanpa_menggandakan_baris(tmp_path):
    database.siapkan(tmp_path / "uji.db")
    with database.buka(tmp_path / "uji.db") as kon:
        siswa = _siswa(kon)
        hasil_resmi.catat(kon, ID_EVENT, siswa, "perak", "Bagus sekali", "guru-sintetis", SEKARANG)
        id_awal = kon.execute("SELECT id FROM lomba_hasil_resmi").fetchone()[0]

        hasil_resmi.catat(kon, ID_EVENT, siswa, "emas", None, "guru-lain", SEKARANG + 60)

        baris = kon.execute("SELECT id, hasil, catatan, dicatat_oleh, dicatat_epoch FROM lomba_hasil_resmi").fetchall()
        assert [tuple(b) for b in baris] == [(id_awal, "emas", None, "guru-lain", SEKARANG + 60)]


def test_check_menolak_hasil_di_luar_daftar_catatan_di_atas_200_dan_oleh_di_atas_64(tmp_path):
    database.siapkan(tmp_path / "uji.db")
    with database.buka(tmp_path / "uji.db") as kon:
        siswa = _siswa(kon)
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute(INSERT_MENTAH, (ID_EVENT, siswa, "juara", None, "g", SEKARANG))
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute(INSERT_MENTAH, (ID_EVENT, siswa, "perak", "x" * 201, "g", SEKARANG))
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute(INSERT_MENTAH, (ID_EVENT, siswa, "perak", None, "o" * 65, SEKARANG))
        kon.execute(INSERT_MENTAH, (ID_EVENT, siswa, "perak", "x" * 200, "g", SEKARANG))
        assert kon.execute("SELECT COUNT(*) FROM lomba_hasil_resmi").fetchone()[0] == 1


def test_fk_menolak_siswa_dan_event_yang_tidak_ada(tmp_path):
    database.siapkan(tmp_path / "uji.db")
    with database.buka(tmp_path / "uji.db") as kon:
        siswa = _siswa(kon)
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute(INSERT_MENTAH, (ID_EVENT, 999_999, "perak", None, "g", SEKARANG))
        with pytest.raises(sqlite3.IntegrityError):
            kon.execute(INSERT_MENTAH, ("event-tidak-ada", siswa, "perak", None, "g", SEKARANG))


def test_untuk_siswa_terbaru_dulu_dan_membawa_nama_serta_tanggal_event(tmp_path):
    database.siapkan(tmp_path / "uji.db")
    with database.buka(tmp_path / "uji.db") as kon:
        _tambah_event_lama(kon)
        siswa = _siswa(kon)
        hasil_resmi.catat(kon, ID_EVENT_LAMA, siswa, "peserta", None, "guru", SEKARANG)
        hasil_resmi.catat(kon, ID_EVENT, siswa, "perak", "Pertahankan", "guru", SEKARANG)

        hasil = hasil_resmi.untuk_siswa(kon, siswa)

    assert [h.event_id for h in hasil] == [ID_EVENT, ID_EVENT_LAMA]
    assert hasil[0].nama_pendek == "Grand Final Corexis" and hasil[0].tanggal == datetime.date(2026, 12, 12)
    assert hasil[0].hasil == "perak" and hasil[0].catatan == "Pertahankan"
    assert hasil[1].catatan is None and hasil[1].tanggal == datetime.date(2026, 10, 1)


def test_untuk_siswa_dan_untuk_event_hanya_mengembalikan_milik_yang_diminta(tmp_path):
    database.siapkan(tmp_path / "uji.db")
    with database.buka(tmp_path / "uji.db") as kon:
        dicari, lain = _siswa(kon, "Anak A"), _siswa(kon, "Anak B")
        hasil_resmi.catat(kon, ID_EVENT, dicari, "emas", None, "guru", SEKARANG)
        hasil_resmi.catat(kon, ID_EVENT, lain, "perunggu", None, "guru", SEKARANG)

        per_siswa = hasil_resmi.untuk_siswa(kon, dicari)
        per_event = hasil_resmi.untuk_event(kon, ID_EVENT)

    assert [h.siswa_id for h in per_siswa] == [dicari]
    assert sorted(per_event) == sorted([dicari, lain]) and per_event[lain].hasil == "perunggu"


def test_tabel_belum_ada_dibaca_sebagai_kosong_bukan_galat(tmp_path):
    jalur = tmp_path / "tanpa-tabel.db"
    database.siapkan(jalur)
    with database.buka(jalur) as kon:
        siswa = _siswa(kon)
        kon.execute("DROP TABLE lomba_hasil_resmi")

        assert hasil_resmi.untuk_siswa(kon, siswa) == ()
        assert hasil_resmi.untuk_event(kon, ID_EVENT) == {}


@pytest.mark.parametrize("mentah,diterima", [
    ("emas", True), ("perak", True), ("perunggu", True), ("peserta", True), ("tidak_ikut", True),
    ("juara", False), ("Emas", False), ("", False), ("Tidak ikut", False),
])
def test_periksa_hasil_hanya_menerima_lima_nilai_resmi(mentah, diterima):
    if diterima:
        assert hasil_resmi.periksa_hasil(mentah) == mentah
    else:
        with pytest.raises(ValueError):
            hasil_resmi.periksa_hasil(mentah)


def test_bersihkan_catatan_memangkas_spasi_kosongkan_dan_menolak_aturan():
    assert hasil_resmi.bersihkan_catatan("  Bagus  ") == "Bagus"
    assert hasil_resmi.bersihkan_catatan("   ") is None
    assert hasil_resmi.bersihkan_catatan("x" * 200) == "x" * 200
    with pytest.raises(ValueError):
        hasil_resmi.bersihkan_catatan("x" * 201)
    with pytest.raises(ValueError):
        hasil_resmi.bersihkan_catatan("baris satu\nbaris dua")


def test_untuk_siswa_menyaring_tidak_ikut_dan_untuk_event_tetap_memuatnya(tmp_path):
    database.siapkan(tmp_path / "uji.db")
    with database.buka(tmp_path / "uji.db") as kon:
        _tambah_event_lama(kon)
        siswa = _siswa(kon)
        hasil_resmi.catat(kon, ID_EVENT, siswa, "tidak_ikut", "Berhalangan", "guru", SEKARANG)
        hasil_resmi.catat(kon, ID_EVENT_LAMA, siswa, "peserta", None, "guru", SEKARANG)

        untuk_anak = hasil_resmi.untuk_siswa(kon, siswa)
        untuk_guru = hasil_resmi.untuk_event(kon, ID_EVENT)

    assert [h.event_id for h in untuk_anak] == [ID_EVENT_LAMA]
    assert untuk_guru[siswa].hasil == "tidak_ikut" and untuk_guru[siswa].catatan == "Berhalangan"


def test_label_hasil_berurutan_dan_tidak_ikut_berlabel_tidak_ikut():
    assert list(hasil_resmi.LABEL_HASIL) == ["emas", "perak", "perunggu", "peserta", "tidak_ikut"]
    assert hasil_resmi.LABEL_HASIL["tidak_ikut"] == "Tidak ikut"
