"""Status les untuk Paket Lomba (`lomba_paket_les`): penuh, upgrade, atau tunggu Mini. DB kelas sintetis."""
from __future__ import annotations

import pytest

import jadwal_store as js
import kelas_kit
import lomba_paket_les as les
import schema_jadwal

GURU = "akun_" + "9" * 32
KINI = kelas_kit.SESUDAH_UPLOAD


@pytest.fixture()
def db(tmp_path):
    path = kelas_kit.siapkan_db_kelas(tmp_path)
    schema_jadwal.migrasikan(path)
    return path


@pytest.fixture()
def kon(db):
    with js.buka(db, tulis_data=True) as koneksi:
        yield koneksi


def _private(kon):
    order_id = kelas_kit.lunas(kon, 1, "private").order_id
    js.tempatkan(kon, "admin_sintetis", order_id, guru_id=GURU, tanggal="2026-11-23", jam="16:30", sekarang=KINI)
    return order_id


def test_tanpa_les_atau_tagihan_belum_lunas_penuh(kon):
    assert les.baca_dari(kon, 1, KINI).jenis == "penuh"
    kelas_kit.menunggu(kon, 1, "private")
    assert les.baca_dari(kon, 1, KINI).jenis == "penuh"


def test_private_berjalan_upgrade_dengan_guru_dan_sisa(kon):
    order_id = _private(kon)
    assert les.baca_dari(kon, 1, KINI) == les.StatusLes("upgrade", order_id, GURU, 8)
    pertemuan = kon.execute("SELECT id,mulai FROM jadwal_pertemuan WHERE order_id=? ORDER BY mulai", (order_id,)).fetchall()
    sesudah_dua = pertemuan[2]["mulai"]
    assert les.baca_dari(kon, 1, sesudah_dua).sisa == 6
    kon.execute("UPDATE jadwal_pertemuan SET dibatalkan=1 WHERE id=?", (pertemuan[0]["id"],))
    assert les.baca_dari(kon, 1, sesudah_dua).sisa == 7  # yang dibatalkan tidak memakan sisa


def test_private_belum_ditempatkan_tetap_upgrade_tanpa_guru(kon):
    order_id = kelas_kit.lunas(kon, 1, "private").order_id
    assert les.baca_dari(kon, 1, KINI) == les.StatusLes("upgrade", order_id, None, 8)


def test_private_yang_habis_masanya_penuh_lagi(kon):
    _private(kon)
    assert les.baca_dari(kon, 1, "2027-06-01T00:00:00").jenis == "penuh"


def test_mini_menunggu_masa_selesai_dan_anak_lain_tidak_terpengaruh(kon):
    kelas_kit.lunas(kon, 1, "mini")
    assert les.baca_dari(kon, 1, KINI) == les.StatusLes(les.TUNGGU_MINI)
    assert les.baca_dari(kon, 2, KINI).jenis == "penuh"
    assert les.baca_dari(kon, 1, "2027-06-01T00:00:00").jenis == "penuh"


def test_db_kelas_tak_terbaca_tidak_menebak(tmp_path):
    with pytest.raises(les.GALAT_BACA):
        les.baca(1, KINI, tmp_path / "tidak-ada.db")
