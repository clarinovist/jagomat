"""Id event penugasan (7b): `atur` menulis `paket_id` event, dan tidak pindah event saat hanya target/aktif diubah.

Data sintetis di tmp_path. Melengkapi `test_contest_assignment_store.py` yang menguji kolom lain.
"""
import datetime

import pytest

import contest_assignment_store as A
import contest_paket as PK
import database

ID_UJI = "uji_lain"


@pytest.fixture
def kon(tmp_path):
    jalur = tmp_path / "penugasan-event.db"
    database.siapkan(jalur)
    with database.buka(jalur) as k:
        yield k


@pytest.fixture
def anak(kon):
    return database.tambah_siswa(kon, "Anak Sintetis Event", pemilik="guru")


def _atur(kon, siswa_id, *, aktif=True, paket_id=None):
    return A.atur(kon, siswa_id, aktif=aktif, target_harian=None, tampil_hitung_mundur=None,
                  durasi_latihan_detik=None, durasi_simulasi_detik=None,
                  tanggal_lomba=datetime.date(2026, 12, 12), nama_lomba=None, sekarang=1_800_000_000,
                  oleh="guru-uji", paket_id=paket_id)


def _tambah_event_uji(kon):
    kon.execute(
        "INSERT INTO lomba_event(id, nama, nama_pendek, tanggal, status, kelas_min, kelas_maks, jumlah_soal, "
        "jumlah_isian, isian_simulasi, durasi_latihan_detik, durasi_simulasi_detik, target_harian, "
        "tampil_hitung_mundur, bank_id, diubah_epoch, diubah_oleh) "
        "VALUES (?, 'Lomba Uji', 'Uji', '2026-11-28', 'aktif', 1, 3, 10, 2, 5, 900, 3600, 2, 1, NULL, 1, 'uji')",
        (ID_UJI,))


def test_atur_tanpa_paket_id_memakai_event_bawaan(kon, anak):
    hasil = _atur(kon, anak)

    assert hasil.paket_id == PK.PAKET_AKTIF.id


def test_atur_menyimpan_paket_id_yang_diberikan(kon, anak):
    _tambah_event_uji(kon)

    hasil = _atur(kon, anak, paket_id=ID_UJI)

    assert hasil.paket_id == ID_UJI


def test_atur_ulang_dengan_paket_id_lama_tidak_memindahkan_event(kon, anak):
    _tambah_event_uji(kon)
    _atur(kon, anak, paket_id=ID_UJI)

    hasil = _atur(kon, anak, aktif=False, paket_id=ID_UJI)

    assert (hasil.paket_id, hasil.aktif) == (ID_UJI, False)


def test_atur_menolak_id_event_kosong(kon, anak):
    with pytest.raises(ValueError):
        _atur(kon, anak, paket_id="")
