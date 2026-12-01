"""Uji `jadwal_mini_aksi` (#12): penempatan & geser pertemuan Mini Class boleh melewati `kelas_akses.berakhir`,
sedangkan guard lain (order aktif, kuota, tutup, bukan Private) tetap ditegakkan.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import jadwal_dasar as jd  # noqa: E402
import jadwal_mini_aksi as jma  # noqa: E402
import jadwal_store as js  # noqa: E402
import kelas_kit  # noqa: E402
import schema_jadwal  # noqa: E402

GURU = "akun_" + "a" * 32


@pytest.fixture()
def kon(tmp_path):
    path = kelas_kit.siapkan_db_kelas(tmp_path)
    schema_jadwal.migrasikan(path)
    with js.buka(path, tulis_data=True) as k:
        yield k


def test_tempatkan_mini_melewati_akses_diterima_dan_daftar_kelompok_memuat_rentang(kon):
    kid = js.buat_kelompok(
        kon, "admin_sintetis", nama="Minion", lokasi="https://zoom.us/j/1",
        guru_id=GURU, kuota=5, tanggal="2026-12-07", jam="16:30", sekarang=kelas_kit.KINI,
    )
    mini = kelas_kit.lunas(kon, 1, "mini")
    hasil = jma.tempatkan_mini(kon, "admin_sintetis", mini.order_id, kelompok_id=kid, sekarang=kelas_kit.SESUDAH_UPLOAD)
    assert hasil["kelompok_id"] == kid
    assert js.detail_kelompok(kon, kid)["terisi"] == 1
    daftar = jma.daftar_kelompok(kon, kelas_kit.SESUDAH_UPLOAD)
    assert len(daftar) == 1
    assert daftar[0]["mulai_awal"] == "2026-12-07T09:30:00"
    assert daftar[0]["terakhir"] == "2026-12-31T09:30:00"


def test_tempatkan_mini_menolak_paket_private_dan_kelompok_penuh(kon):
    kid = js.buat_kelompok(
        kon, "admin_sintetis", nama="Minion", lokasi="https://zoom.us/j/1",
        guru_id=GURU, kuota=1, tanggal="2026-12-07", jam="16:30", sekarang=kelas_kit.KINI,
    )
    priv = kelas_kit.lunas(kon, 1, "private")
    with pytest.raises(jd.JadwalTidakSah):
        jma.tempatkan_mini(kon, "admin_sintetis", priv.order_id, kelompok_id=kid, sekarang=kelas_kit.SESUDAH_UPLOAD)
    m1 = kelas_kit.lunas(kon, 2, "mini", n=2)
    m2 = kelas_kit.lunas(kon, 3, "mini", n=3)
    jma.tempatkan_mini(kon, "admin_sintetis", m1.order_id, kelompok_id=kid, sekarang=kelas_kit.SESUDAH_UPLOAD)
    with pytest.raises(jd.JadwalPenuh):
        jma.tempatkan_mini(kon, "admin_sintetis", m2.order_id, kelompok_id=kid, sekarang=kelas_kit.SESUDAH_UPLOAD)


def test_ubah_pertemuan_kelompok_boleh_lewat_akses_dan_menolak_sesi_private(kon):
    kid = js.buat_kelompok(
        kon, "admin_sintetis", nama="Minion", lokasi="https://zoom.us/j/1",
        guru_id=GURU, kuota=5, tanggal="2026-11-24", jam="16:30", sekarang=kelas_kit.KINI,
    )
    mini = kelas_kit.lunas(kon, 1, "mini")
    jma.tempatkan_mini(kon, "admin_sintetis", mini.order_id, kelompok_id=kid, sekarang=kelas_kit.SESUDAH_UPLOAD)
    sesi_mini = js.detail_kelompok(kon, kid)["sesi"][7]
    jma.ubah_pertemuan_kelompok(
        kon, "admin_sintetis", sesi_mini["id"], tanggal="2026-12-31", jam="16:30",
        sekarang=kelas_kit.SESUDAH_UPLOAD,
    )
    assert js.pertemuan_dari(kon, sesi_mini["id"])["mulai"] == "2026-12-31T09:30:00"

    priv = kelas_kit.lunas(kon, 2, "private", n=2)
    js.tempatkan(kon, "admin_sintetis", priv.order_id, guru_id=GURU, tanggal="2026-11-24", jam="10:00",
                 sekarang=kelas_kit.SESUDAH_UPLOAD)
    sesi_priv = js.ringkas_order(kon, priv.order_id)["sesi"][0]
    with pytest.raises(jd.JadwalTidakSah):
        jma.ubah_pertemuan_kelompok(
            kon, "admin_sintetis", sesi_priv["id"], tanggal="2026-12-01", jam="10:00",
            sekarang=kelas_kit.SESUDAH_UPLOAD,
        )
