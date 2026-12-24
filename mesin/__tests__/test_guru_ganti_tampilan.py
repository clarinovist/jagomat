"""Nama guru dan angka panel sesudah ganti guru permanen (audit 24 Des 2026, P5). Data sintetis.

Sumber tunggal pemegang order Private = `guru_murid_baca.guru_ganti_per_order`. Riwayat tak terbaca = tanpa nama
guru (bukan nama yang mungkin salah). Kelompok Mini tidak berubah.
"""
from __future__ import annotations

import pytest

import admin_anak_baca
import admin_guru_baca
import admin_store
import auth
import guru_izin
import guru_panel_baca as panel
import guru_tugas_dasar as tugas_dasar
import jadwal_anak_baca
import jadwal_anak_kartu
import jadwal_store as js
import kelas_alur_baca
import orang_tua_kartu_les_baca
import paket_guru_baca
from cek_http_kit import AKUN_A, AKUN_B, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_guru_akses import (KINI_AKTIF, KINI_GANTI_KEDUA, LOGIN_C, _ganti_guru_permanen, _ganti_guru_pertemuan,
                             _id_akun, _pertemuan_order, berkas_ekstra, dunia)  # noqa: F401

LOGIN_B = AKUN_B[0]
KINI_LEWAT_SEMUA = "2027-01-30T02:00:00"


@pytest.fixture(autouse=True)
def lingkungan(tmp_path, monkeypatch):
    monkeypatch.setenv(tugas_dasar.ENV_DB, str(tmp_path / "guru-tugas-uji.db"))
    monkeypatch.setenv("PAKET_BELAJAR", "1")


def _akun_siswa(order_id: str) -> tuple:
    with js.buka(admin_store.BAWAAN) as kon:
        baris = kon.execute("SELECT akun_id, siswa_id FROM kelas_order WHERE id=?", (order_id,)).fetchone()
    return baris["akun_id"], int(baris["siswa_id"])


def _nama_di_layar(order_id: str) -> dict:
    """Nama guru (atau None) yang dipakai tiap permukaan anak dan orang tua untuk order ini."""
    akun, siswa = _akun_siswa(order_id)
    with js.buka(admin_store.BAWAAN) as kon:
        sesi = jadwal_anak_baca.sesi_berikutnya_murid(kon, akun, siswa, KINI_AKTIF)
        penempatan = jadwal_anak_baca.penempatan_terbaru(kon, akun, siswa, KINI_AKTIF)
        les = orang_tua_kartu_les_baca.baca_les(kon, akun, siswa, KINI_AKTIF)
    return {"kartu_anak": kelas_alur_baca.nama_guru(sesi["guru_id"]),
            "topbar": kelas_alur_baca.nama_guru(penempatan["guru_id"]),
            "orang_tua": les.guru,
            "cek_ulang": paket_guru_baca.nama_guru_order(order_id)}


def _semua(nama) -> dict:
    return dict.fromkeys(("kartu_anak", "topbar", "orang_tua", "cek_ulang"), nama)


def _riwayat_rusak(monkeypatch) -> None:
    def _gagal(*_a, **_k):
        raise OSError("uji")
    monkeypatch.setattr(guru_izin, "ganti_guru_terbaru", _gagal)


def test_nama_guru_mengikuti_pemegang_sekarang(server, dunia):  # noqa: F811
    assert _nama_di_layar(dunia.order_ganti) == _semua(LOGIN_B)  # kontrol: guru awal
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    assert _nama_di_layar(dunia.order_ganti) == _semua(LOGIN_C)


def test_kembali_ke_guru_awal_menampilkan_guru_awal(server, dunia):  # noqa: F811
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_B, kini=KINI_GANTI_KEDUA)
    assert _nama_di_layar(dunia.order_ganti) == _semua(LOGIN_B)


def test_riwayat_tak_terbaca_tanpa_nama_guru(server, dunia, monkeypatch):  # noqa: F811
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    _riwayat_rusak(monkeypatch)
    assert _nama_di_layar(dunia.order_ganti) == _semua(None)


def test_kelompok_mini_tidak_berubah_walau_riwayat_rusak(server, dunia, monkeypatch):  # noqa: F811
    with js.buka(admin_store.BAWAAN) as kon:
        order_mini = kon.execute("SELECT order_id FROM jadwal_penempatan WHERE kelompok_id IS NOT NULL").fetchone()[0]
    _riwayat_rusak(monkeypatch)
    assert paket_guru_baca.nama_guru_order(order_mini) == AKUN_A[0]


def test_kartu_beranda_anak_menyebut_guru_baru(server, dunia):  # noqa: F811
    akun, siswa = _akun_siswa(dunia.order_ganti)
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    kartu = jadwal_anak_kartu.kartu_beranda_untuk(akun, siswa, sekarang=KINI_AKTIF)
    topbar = jadwal_anak_kartu.info_paket_topbar(akun, siswa, sekarang=KINI_AKTIF)
    assert LOGIN_C in kartu and LOGIN_B not in kartu
    assert topbar == "Private · Kak " + LOGIN_C


# --- angka Panel Guru -----------------------------------------------------------------------------------------

def _angka(login: str, kini: str) -> tuple:
    minggu = panel.minggu_ini(_id_akun(login), kini, tugas_aktif=False)["sesi"]
    bulan = panel.ringkasan_v2(_id_akun(login), kini, tugas_aktif=False)["sesi_selesai_bulan"]
    return minggu, bulan


def _waktu_pertemuan(order_id: str) -> list:
    with js.buka(admin_store.BAWAAN) as kon:
        return [b[0] for b in kon.execute("SELECT mulai FROM jadwal_pertemuan WHERE order_id=? ORDER BY mulai",
                                          (order_id,))]


def test_angka_minggu_dan_bulan_pindah_ke_guru_baru(server, dunia):  # noqa: F811
    sesudah_sesi_pertama = _waktu_pertemuan(dunia.order_ganti)[0][:10] + "T23:00:00"
    awal = _angka(LOGIN_B, sesudah_sesi_pertama)
    assert awal[0] >= 1 and awal[1] >= 1 and _angka(LOGIN_C, sesudah_sesi_pertama) == (0, 0)  # kontrol
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    assert _angka(LOGIN_C, sesudah_sesi_pertama) == awal
    assert _angka(LOGIN_B, sesudah_sesi_pertama) == (0, 0)


def test_sesi_sebelum_ganti_tetap_milik_guru_lama(server, dunia):  # noqa: F811
    pertemuan = _pertemuan_order(dunia.order_ganti)
    sesudah_sesi_pertama = _waktu_pertemuan(dunia.order_ganti)[0][:10] + "T23:00:00"
    awal = _angka(LOGIN_B, sesudah_sesi_pertama)
    _ganti_guru_pertemuan(pertemuan[1:], LOGIN_C, kini=sesudah_sesi_pertama)
    assert _angka(LOGIN_B, sesudah_sesi_pertama)[1] == awal[1] == 1
    assert _angka(LOGIN_C, sesudah_sesi_pertama)[1] == 0


def test_angka_panel_nol_bila_riwayat_tak_terbaca(server, dunia, monkeypatch):  # noqa: F811
    sesudah_sesi_pertama = _waktu_pertemuan(dunia.order_ganti)[0][:10] + "T23:00:00"
    _riwayat_rusak(monkeypatch)
    assert _angka(LOGIN_B, sesudah_sesi_pertama) == (0, 0)


# --- daftar Anak dan daftar Guru admin ------------------------------------------------------------------------

def _di_admin(order_id: str) -> tuple:
    """(label guru di daftar Anak, id guru di detail anak, login guru yang daftar muridnya memuat anak ini)."""
    _, siswa = _akun_siswa(order_id)
    akun = auth.muat_akun()
    with js.buka(admin_store.BAWAAN) as kon:
        label, guru_id = admin_anak_baca._guru_ref_semua(kon, [siswa], akun).get(siswa, (None, None))
        order = {b["id"] for b in kon.execute("SELECT id FROM kelas_order WHERE siswa_id=?", (siswa,))}
    assert order == {order_id}  # satu order per anak: pemegangnya tidak tercampur order lain
    pemegang = {g for g, anak in admin_guru_baca._penempatan(admin_store.BAWAAN).items() if siswa in anak}
    return label, guru_id, pemegang


def test_daftar_admin_menyebut_guru_pemegang(server, dunia):  # noqa: F811
    assert _di_admin(dunia.order_ganti) == (LOGIN_B, _id_akun(LOGIN_B), {_id_akun(LOGIN_B)})  # kontrol
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    assert _di_admin(dunia.order_ganti) == (LOGIN_C, _id_akun(LOGIN_C), {_id_akun(LOGIN_C)})


def test_daftar_admin_tanpa_guru_bila_riwayat_tak_terbaca(server, dunia, monkeypatch):  # noqa: F811
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    _riwayat_rusak(monkeypatch)
    assert _di_admin(dunia.order_ganti) == (None, None, set())
