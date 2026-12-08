"""Beranda les tanpa sesi mendatang (mockup ruang-anak 5b/5c/5d, 8 Des 2026): keadaan, kartu tunggu, dan topbar.

Data sintetis di DB admin sementara (kelas_kit + jadwal_store). Pembaca hanya SELECT; kartu tanpa id/lokasi/tautan meeting.
"""
from __future__ import annotations

import pytest

import admin_store
import jadwal_anak_baca as baca
import jadwal_anak_kartu as kartu
import jadwal_store as js
import kelas_kit
import paket_belajar_gate
import schema_jadwal
import schema_tagihan_catatan
from pesanan_kit import AKUN_A, AKUN_B

ADMIN = "admin_sintetis"
GURU = "akun_" + "9" * 32
KINI = kelas_kit.KINI
SEKARANG = kelas_kit.SESUDAH_UPLOAD
JAUH = "2027-03-01T00:00:00"               # semua pertemuan paket pertama sudah lewat


@pytest.fixture()
def db(tmp_path):
    path = kelas_kit.siapkan_db_kelas(tmp_path)
    schema_jadwal.migrasikan(path)
    schema_tagihan_catatan.migrasikan(path)
    return path


@pytest.fixture()
def kon(db):
    with js.buka(db, tulis_data=True) as koneksi:
        yield koneksi


def _privat(kon, order_id):
    return js.tempatkan(kon, ADMIN, order_id, guru_id=GURU, tanggal="2026-11-23", jam="16:30", sekarang=SEKARANG)


def _mini(kon, order_id):
    kid = js.buat_kelompok(kon, ADMIN, nama="Mini A", lokasi="Ruang Rahasia", guru_id=GURU, kuota=5,
                           tanggal="2026-11-21", jam="09:00", sekarang=KINI)
    js.tempatkan(kon, ADMIN, order_id, kelompok_id=kid, sekarang=SEKARANG)
    return kid


def _keadaan(kon, *, akun=AKUN_A, siswa=1, kini=KINI):
    return baca.keadaan_tanpa_sesi(kon, akun, siswa, kini)


# --- pembaca ----------------------------------------------------------------------------------------

def test_tanpa_order_aktif_tanpa_keadaan(kon):
    assert _keadaan(kon) is None
    kelas_kit.tagih(kon, 1, "private")                       # belum bayar
    assert _keadaan(kon) is None


def test_lunas_belum_ditempatkan_menunggu_penempatan(kon):
    kelas_kit.lunas(kon, 1, "private")
    assert _keadaan(kon) == {"keadaan": baca.KEADAAN_TUNGGU_PENEMPATAN, "paket": "private", "guru_id": None}


def test_mini_lunas_belum_ditempatkan_membawa_kode_mini(kon):
    kelas_kit.lunas(kon, 1, "mini")
    assert _keadaan(kon)["paket"] == "mini"


def test_ada_sesi_mendatang_tanpa_keadaan(kon):
    order = kelas_kit.lunas(kon, 1, "private")
    _privat(kon, order.order_id)
    assert _keadaan(kon) is None


def test_semua_pertemuan_lewat_termasuk_ke_8_paket_selesai(kon):
    order = kelas_kit.lunas(kon, 1, "private")
    _privat(kon, order.order_id)
    assert _keadaan(kon, kini=JAUH) == {"keadaan": baca.KEADAAN_SELESAI, "paket": "private", "guru_id": GURU}


def test_mini_selesai_memakai_guru_kelompok(kon):
    order = kelas_kit.lunas(kon, 1, "mini")
    _mini(kon, order.order_id)
    assert _keadaan(kon, kini=JAUH) == {"keadaan": baca.KEADAAN_SELESAI, "paket": "mini", "guru_id": GURU}


def test_ditempatkan_tanpa_pertemuan_ke_8_menunggu_jadwal(kon):
    order = kelas_kit.lunas(kon, 1, "private")
    _privat(kon, order.order_id)
    kon.execute("UPDATE jadwal_pertemuan SET dibatalkan=1 WHERE order_id=? AND ke=8", (order.order_id,))
    assert _keadaan(kon, kini=JAUH) == {"keadaan": baca.KEADAAN_TUNGGU_JADWAL, "paket": "private", "guru_id": GURU}


def test_akun_atau_anak_lain_tidak_membaca_order_ini(kon):
    kelas_kit.lunas(kon, 1, "private")
    assert _keadaan(kon, akun=AKUN_B) is None
    assert _keadaan(kon, siswa=2) is None


# --- kartu ------------------------------------------------------------------------------------------

def _k(keadaan, paket="private", guru=None):
    return kartu.kartu_tunggu_html({"keadaan": keadaan, "paket": paket, "guru_id": None}, guru)


def test_kartu_menunggu_penempatan_private_dan_mini():
    privat = _k(baca.KEADAAN_TUNGGU_PENEMPATAN)
    assert "Les privat" in privat and "Jadwal les sedang disiapkan" in privat
    assert "mencarikan guru dan jam les untukmu" in privat and "bersama" not in privat
    mini = _k(baca.KEADAAN_TUNGGU_PENEMPATAN, paket="mini")
    assert "Mini Class" in mini and "mencarikan kelompok dan jadwal les untukmu" in mini


def test_kartu_menunggu_jadwal_menyebut_sapaan_guru():
    isi = _k(baca.KEADAAN_TUNGGU_JADWAL, guru="mutia")
    assert "Les privat · bersama Kak mutia" in isi and "Jadwal pertemuan sedang disusun" in isi
    assert "Kak mutia sedang menyusun jadwal pertemuanmu" in isi
    assert "jadwal kelompokmu" in _k(baca.KEADAAN_TUNGGU_JADWAL, paket="mini", guru="mutia")


def test_kartu_selesai_ajak_perpanjang_lewat_ayah_bunda_tanpa_tombol():
    isi = _k(baca.KEADAAN_SELESAI, guru="mutia")
    assert "Paket lesmu sudah selesai" in isi and "8 dari 8 pertemuan selesai" in isi
    assert "Minta Ayah/Bunda memperpanjang paketnya" in isi
    assert "href" not in isi   # tautan Paket selesai hanya di kartu Perjalanan les (satu aksi satu pintu)


def test_kartu_tunggu_tanpa_masuk_kelas_dan_meng_escape_nama_guru():
    isi = _k(baca.KEADAAN_TUNGGU_JADWAL, guru="<b>x</b>")
    assert "<b>x</b>" not in isi and "&lt;b&gt;x&lt;/b&gt;" in isi
    for keadaan in (baca.KEADAAN_TUNGGU_PENEMPATAN, baca.KEADAAN_TUNGGU_JADWAL, baca.KEADAAN_SELESAI):
        assert "<a " not in _k(keadaan) and "/murid/kelas/masuk" not in _k(keadaan)


# --- jalur kartu beranda dan topbar dari DB ---------------------------------------------------------

@pytest.fixture()
def hidup(db, monkeypatch):
    monkeypatch.setattr(admin_store, "BAWAAN", db)
    monkeypatch.setattr(paket_belajar_gate, "aktif", lambda: True)
    monkeypatch.setattr(kartu, "_nama_guru", lambda guru_id: "mutia" if guru_id == GURU else None)
    return db


def test_beranda_menunggu_penempatan_kartu_dan_topbar_jenis_saja(kon, hidup):
    kelas_kit.lunas(kon, 1, "private")
    kon.commit()
    isi, buka = kartu.kartu_beranda_dan_buka(AKUN_A, 1, sekarang=KINI)
    assert "Jadwal les sedang disiapkan" in isi and buka is False
    assert kartu.info_paket_topbar(AKUN_A, 1, sekarang=KINI) == "Private"
    assert kartu.kartu_beranda_dan_buka(AKUN_B, 1, sekarang=KINI) == ("", False)


def test_beranda_paket_selesai_kartu_tautan_dan_topbar(kon, hidup):
    order = kelas_kit.lunas(kon, 1, "private")
    _privat(kon, order.order_id)
    kon.commit()
    isi, _buka = kartu.kartu_beranda_dan_buka(AKUN_A, 1, sekarang=JAUH)
    assert "Paket lesmu sudah selesai" in isi and "Les privat · bersama Kak mutia" in isi
    assert "Ruang" not in isi and "kor_" not in isi
    assert kartu.info_paket_topbar(AKUN_A, 1, sekarang=JAUH) == "Private · paket selesai"


def test_beranda_ada_sesi_tetap_les_berikutnya_dan_topbar_guru(kon, hidup):
    order = kelas_kit.lunas(kon, 1, "private")
    _privat(kon, order.order_id)
    kon.commit()
    isi, _buka = kartu.kartu_beranda_dan_buka(AKUN_A, 1, sekarang=KINI)
    assert "Les berikutnya" in isi and "sedang disiapkan" not in isi
    assert kartu.info_paket_topbar(AKUN_A, 1, sekarang=KINI) == "Private · Kak mutia"
