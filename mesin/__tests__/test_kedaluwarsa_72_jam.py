"""Jendela bayar 72 jam: satu konstanta (pesanan_dasar.KEDALUWARSA_JAM) dipakai kelas dan Latihan Harian.

Tes kunci: nilai dan tagihan baru dibandingkan dengan tanggal literal, bukan dengan konstanta itu sendiri.
Data sintetis; DB kelas dari fixture kelas_kit, DB langganan sementara di tmp_path.
"""
import database
import harian_langganan_dasar as harian
import harian_langganan_store as store
import kelas_dasar
import pesanan_dasar as d
import pytest
from kelas_kit import AKUN_A, KINI, db_kelas, kon_kelas, peta_lunas, tagih  # noqa: F401

T0_HARIAN = "2026-11-23T03:00:00"


@pytest.fixture
def kon_harian(tmp_path):
    jalur = tmp_path / "langganan.db"
    database.siapkan(jalur)
    with database.buka(jalur) as k:
        yield k


def _anak(kon):
    siswa = kon.execute("INSERT INTO siswa(nama, tingkat, pemilik) VALUES (?, 'P3', 'guru')", ("Anak Uji",)).lastrowid
    kon.commit()
    return siswa


def test_tagihan_kelas_dan_langganan_baru_kedaluwarsa_tepat_72_jam_sesudah_dibuat(kon_kelas, kon_harian):
    # Arrange
    peta_lunas(kon_kelas, 1)
    siswa = _anak(kon_harian)

    # Act
    tagihan_kelas = tagih(kon_kelas, 1, "mini", sekarang=KINI)
    tagihan_harian = store.buat_tagihan(kon_harian, siswa, "bulanan", T0_HARIAN)

    # Assert
    assert d.KEDALUWARSA_JAM == 72
    assert kelas_dasar.KEDALUWARSA_JAM == 72 and harian.KEDALUWARSA_JAM == 72
    assert tagihan_kelas.kedaluwarsa == "2026-11-23T09:00:00"   # KINI 20 Nov 09.00 + 72 jam
    assert tagihan_harian["kedaluwarsa"] == "2026-11-26T03:00:00"   # T0 23 Nov 03.00 + 72 jam
