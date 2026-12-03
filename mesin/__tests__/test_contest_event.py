"""Event Lomba (`contest_event`): nama, tanggal, dan status dibaca dari `lomba_event`, bukan dari kode.

Data sintetis di tmp_path. Fallback `PAKET_AKTIF` hanya untuk id Corexis saat tabel/baris tidak ada; baris yang ada
tidak pernah ditimpa fallback.
"""
import datetime

import pytest

import contest_event as CE
import contest_paket as PK
import database

ID_COREXIS = PK.PAKET_AKTIF.id
ID_UJI = "uji_event_lain"


@pytest.fixture
def kon(tmp_path):
    path = tmp_path / "event.db"
    database.siapkan(path)
    with database.buka(path) as k:
        yield k


def _tambah_event(kon, id_event=ID_UJI, status="aktif", tanggal="2026-12-20", isian=2):
    kon.execute(
        "INSERT INTO lomba_event(id, nama, nama_pendek, tanggal, status, kelas_min, kelas_maks, jumlah_soal, "
        "jumlah_isian, isian_simulasi, durasi_latihan_detik, durasi_simulasi_detik, target_harian, "
        "tampil_hitung_mundur, bank_id, diubah_epoch, diubah_oleh) "
        "VALUES (?, 'Lomba Uji Lain 2026', 'Lomba Uji', ?, ?, 1, 3, 10, ?, 5, 600, 1800, 3, 0, NULL, 1, 'uji')",
        (id_event, tanggal, status, isian))


def test_muat_membaca_seed_corexis(kon):
    paket = CE.muat(kon, ID_COREXIS)

    assert paket.nama == PK.PAKET_AKTIF.nama
    assert paket.nama_pendek == PK.PAKET_AKTIF.nama_pendek
    assert paket.tanggal_lomba == datetime.date(2026, 12, 12)
    assert paket.durasi_detik == 900
    assert paket.target_harian == 2
    assert paket.tampil_hitung_mundur is True


def test_muat_mengikuti_nama_dan_tanggal_yang_diubah_di_db(kon):
    kon.execute("UPDATE lomba_event SET nama = 'Nama Baru Lomba', tanggal = '2026-12-20' WHERE id = ?", (ID_COREXIS,))

    paket = CE.muat(kon, ID_COREXIS)

    assert (paket.nama, paket.tanggal_lomba) == ("Nama Baru Lomba", datetime.date(2026, 12, 20))


def test_muat_tetap_membaca_event_arsip_tetapi_tidak_aktif(kon):
    _tambah_event(kon, status="arsip")

    assert CE.muat(kon, ID_UJI).nama == "Lomba Uji Lain 2026"
    assert CE.aktif(kon, ID_UJI) is False


@pytest.mark.parametrize("status", ["draf", "arsip"])
def test_event_draf_atau_arsip_tidak_aktif(kon, status):
    _tambah_event(kon, status=status)

    assert CE.aktif(kon, ID_UJI) is False


def test_event_aktif_bernilai_aktif(kon):
    _tambah_event(kon)

    assert CE.aktif(kon, ID_UJI) is True


def test_id_tak_dikenal_tanpa_baris_tidak_muat_dan_tidak_aktif(kon):
    assert CE.muat(kon, "tidak_ada") is None
    assert CE.aktif(kon, "tidak_ada") is False


def test_fallback_paket_aktif_bila_baris_corexis_hilang(kon):
    kon.execute("DELETE FROM lomba_event WHERE id = ?", (ID_COREXIS,))

    assert CE.muat(kon, ID_COREXIS) is PK.PAKET_AKTIF
    assert CE.aktif(kon, ID_COREXIS) is True


def test_fallback_paket_aktif_bila_tabel_lomba_event_tidak_ada(kon):
    kon.execute("DROP TABLE lomba_event")

    assert CE.muat(kon, ID_COREXIS) is PK.PAKET_AKTIF
    assert CE.aktif(kon, ID_COREXIS) is True


def test_tanpa_tabel_id_selain_corexis_tidak_muat(kon):
    kon.execute("DROP TABLE lomba_event")

    assert CE.muat(kon, ID_UJI) is None
    assert CE.aktif(kon, ID_UJI) is False


def test_baris_corexis_arsip_tidak_ditimpa_fallback(kon):
    kon.execute("UPDATE lomba_event SET status = 'arsip' WHERE id = ?", (ID_COREXIS,))

    assert CE.aktif(kon, ID_COREXIS) is False


def test_isian_di_luar_rentang_perakit_membuat_event_tertutup(kon):
    kon.execute("PRAGMA ignore_check_constraints = ON")   # CHECK skema menolak nilai ini; uji penjaga pembacaan
    kon.execute("UPDATE lomba_event SET jumlah_isian = 4 WHERE id = ?", (ID_COREXIS,))

    assert CE.muat(kon, ID_COREXIS) is None
    assert CE.aktif(kon, ID_COREXIS) is False


def test_isian_dalam_rentang_perakit_dibaca_sebagai_isi_event(kon):
    kon.execute("UPDATE lomba_event SET jumlah_isian = 3, isian_simulasi = 4 WHERE id = ?", (ID_COREXIS,))

    paket = CE.muat(kon, ID_COREXIS)

    assert (paket.jumlah_isian, paket.jumlah_isian_simulasi) == (3, 4)


def test_id_bawaan_memilih_event_aktif_bertanggal_paling_awal(kon):
    _tambah_event(kon, id_event="jauh", tanggal="2027-03-01")
    _tambah_event(kon, id_event="dekat", tanggal="2026-12-10")

    assert CE.id_bawaan(kon) == "dekat"


def test_id_bawaan_melewati_event_arsip(kon):
    _tambah_event(kon, id_event="arsip_dulu", status="arsip", tanggal="2026-11-01")

    assert CE.id_bawaan(kon) == ID_COREXIS


def test_id_bawaan_fallback_paket_aktif_tanpa_tabel(kon):
    kon.execute("DROP TABLE lomba_event")

    assert CE.id_bawaan(kon) == ID_COREXIS
