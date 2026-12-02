"""Tanda "Aku masih ragu" Latihan Lomba (store): nyala/mati, kepemilikan, sesi selesai, dan penghapusan keluarga."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contest_assignment_store as AS  # noqa: E402
import contest_paket as PK  # noqa: E402
import contest_ragu as CR  # noqa: E402
import contest_store as K  # noqa: E402
import database  # noqa: E402

SEKARANG = 1_795_000_000
NOMOR = 3


@pytest.fixture
def kon(tmp_path):
    jalur = tmp_path / "ragu.db"
    database.siapkan(jalur)
    with database.buka(jalur) as k:
        yield k


def _tugaskan(kon, siswa):
    AS.atur(kon, siswa, aktif=True, target_harian=None, tampil_hitung_mundur=None, durasi_latihan_detik=None,
            durasi_simulasi_detik=None, tanggal_lomba=PK.PAKET_AKTIF.tanggal_lomba, nama_lomba=None,
            sekarang=SEKARANG, oleh="guru-uji")
    return siswa


@pytest.fixture
def anak(kon):
    return _tugaskan(kon, database.tambah_siswa(kon, "Anak Sintetis Satu", pemilik="guru"))


@pytest.fixture
def anak_lain(kon):
    return _tugaskan(kon, database.tambah_siswa(kon, "Anak Sintetis Dua", pemilik="guru"))


@pytest.fixture
def sesi(kon, anak):
    return K.mulai_atau_lanjut(kon, anak, SEKARANG, seed=7)


def _jumlah_baris(kon):
    return kon.execute("SELECT COUNT(*) FROM lomba_ragu").fetchone()[0] if CR.ada(kon) else 0


def test_baca_tanda_ragu_tanpa_tabel_tidak_membuat_tabel(kon, anak, sesi):
    hasil = CR.ragu_untuk_sesi(kon, anak, sesi.id)

    assert hasil == frozenset() and not CR.ada(kon)


def test_nyalakan_lalu_matikan_tanda_ragu_satu_soal(kon, anak, sesi):
    CR.atur_ragu(kon, anak, sesi.id, NOMOR, True, SEKARANG)
    nyala = CR.ragu_untuk_sesi(kon, anak, sesi.id)
    CR.atur_ragu(kon, anak, sesi.id, NOMOR, False, SEKARANG + 5)
    mati = CR.ragu_untuk_sesi(kon, anak, sesi.id)

    assert nyala == frozenset({NOMOR}) and mati == frozenset()
    assert _jumlah_baris(kon) == 1


def test_nyalakan_dua_kali_tetap_satu_baris_idempoten(kon, anak, sesi):
    CR.atur_ragu(kon, anak, sesi.id, NOMOR, True, SEKARANG)
    CR.atur_ragu(kon, anak, sesi.id, NOMOR, True, SEKARANG + 1)

    assert CR.ragu_untuk_sesi(kon, anak, sesi.id) == frozenset({NOMOR}) and _jumlah_baris(kon) == 1


def test_tanda_ragu_sesi_anak_lain_ditolak_tanpa_baris(kon, anak, anak_lain, sesi):
    with pytest.raises(K.SesiTidakDitemukan):
        CR.atur_ragu(kon, anak_lain, sesi.id, NOMOR, True, SEKARANG)

    assert _jumlah_baris(kon) == 0
    assert CR.ragu_untuk_sesi(kon, anak_lain, sesi.id) == frozenset()


def test_tanda_ragu_sesi_yang_sudah_dikumpul_ditolak_tanpa_baris(kon, anak, sesi):
    K.kumpulkan(kon, anak, sesi.id, SEKARANG + 60)

    with pytest.raises(K.SesiSelesai):
        CR.atur_ragu(kon, anak, sesi.id, NOMOR, True, SEKARANG + 61)

    assert _jumlah_baris(kon) == 0


@pytest.mark.parametrize("nomor", [0, K.NOMOR_TERAKHIR + 1, 36])
def test_nomor_di_luar_soal_sesi_ditolak_tanpa_baris(kon, anak, sesi, nomor):
    with pytest.raises(K.SesiTidakDitemukan):
        CR.atur_ragu(kon, anak, sesi.id, nomor, True, SEKARANG)

    assert _jumlah_baris(kon) == 0


def test_hapus_siswa_membuang_tanda_ragu_sebelum_sesi_ikut_dihapus(kon, anak, sesi):
    CR.atur_ragu(kon, anak, sesi.id, NOMOR, True, SEKARANG)

    CR.hapus_siswa(kon, [anak])

    assert _jumlah_baris(kon) == 0
    assert kon.execute("SELECT COUNT(*) FROM lomba_sesi WHERE siswa_id=?", (anak,)).fetchone()[0] == 1


def test_hapus_siswa_tidak_menyentuh_tanda_ragu_anak_lain(kon, anak, anak_lain, sesi):
    sesi_lain = K.mulai_atau_lanjut(kon, anak_lain, SEKARANG, seed=9)
    CR.atur_ragu(kon, anak, sesi.id, NOMOR, True, SEKARANG)
    CR.atur_ragu(kon, anak_lain, sesi_lain.id, NOMOR, True, SEKARANG)

    CR.hapus_siswa(kon, [anak])

    assert _jumlah_baris(kon) == 1
    assert CR.ragu_untuk_sesi(kon, anak_lain, sesi_lain.id) == frozenset({NOMOR})


def test_hapus_siswa_tanpa_tabel_ragu_dilewati(kon, anak):
    CR.hapus_siswa(kon, [anak])

    assert not CR.ada(kon)
