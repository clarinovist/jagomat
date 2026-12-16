"""Tombol pilih kelompok/jadwal di kartu paket halaman orang tua (F4, temuan uji 03 Des 2026).

Paket lunas yang belum berpenempatan: satu kalimat status dan SATU tombol ke pilih kelompok (Mini) atau pilih jadwal
(Private). Paket aktif walau Peta belum dibeli: ajakan beli kelas tidak tampil, diganti kartu kelas aktif yang sama.
Data sintetis; DB admin sementara lewat `kelas_kit`. Tanpa jaringan dan tanpa DB nyata.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import admin_store
import database
import guru_catatan_dasar
import jadwal_store as js
import kelas_kit
import kelas_masa as km
import orang_tua_data as data_modul
import orang_tua_http
import orang_tua_kartu_les_baca as baca_modul
import orang_tua_pages as halaman
import pesanan_pages
import pytest
import schema_jadwal
import schema_tagihan_catatan
from pesanan_kit import AKUN_A, AKUN_B

ADMIN = "admin_sintetis"
GURU = "akun_" + "9" * 32
KINI = kelas_kit.KINI
SEKARANG = kelas_kit.SESUDAH_UPLOAD
TANGGAL_MINI = "2026-11-21"
NAMA_ANAK = "Anak Sintetis"
HARGA = {"private": 640000, "mini": 300000}
RUTE_PAKET_BELAJAR = "/murid/paket"
TOMBOL_KELOMPOK = 'href="%s">Pilih kelompok</a>' % RUTE_PAKET_BELAJAR
TOMBOL_JADWAL = 'href="%s">Pilih jadwal</a>' % RUTE_PAKET_BELAJAR
KALIMAT_KELOMPOK = "Pilih kelompok belajar untuk %s." % NAMA_ANAK
KALIMAT_JADWAL = "Pilih jadwal belajar untuk %s." % NAMA_ANAK
MASA_MINI_AKTIF = (km.MasaPaket("mini", "Mini Class", "2026-12-30T17:00:00", 27, km.STATUS_AKTIF),)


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


def _kelompok(kon):
    return js.buat_kelompok(kon, ADMIN, nama="Kelompok Bilangan", lokasi="Ruang 1", guru_id=GURU, kuota=5,
                            tanggal=TANGGAL_MINI, jam="09:00", sekarang=KINI)


def _hash_berkas(path) -> bytes:
    return hashlib.sha256(Path(path).read_bytes()).digest()


def _data(status=pesanan_pages.STATUS_SUDAH_DIBAYAR):
    return data_modul.DataOrangTua(NAMA_ANAK, {"status": "belum_mulai"}, None, status)


def _les_mini():
    return baca_modul.Les(paket_kode="mini", paket_nama="Mini Class", mode="online", sesi_selesai=3, total=8,
                          jadwal_rutin="Selasa & Kamis, 16.00", kelompok="Kelompok Bilangan", berikutnya=None)


def _halaman(*, status=pesanan_pages.STATUS_SUDAH_DIBAYAR, **kwargs) -> str:
    return halaman.halaman_isi(_data(status), False, tautan_paket=True, harga_kelas=HARGA, **kwargs).decode()


# --- paket lunas, render -----------------------------------------------------------------------------------

def test_lunas_mini_belum_ditempatkan_menampilkan_kalimat_dan_satu_tombol_pilih_kelompok():
    html = _halaman(belum_pilih="mini")
    assert KALIMAT_KELOMPOK in html
    assert html.count(TOMBOL_KELOMPOK) == 1
    assert "Pilih jadwal" not in html


def test_lunas_private_belum_dijadwalkan_menampilkan_kalimat_dan_satu_tombol_pilih_jadwal():
    html = _halaman(belum_pilih="private")
    assert KALIMAT_JADWAL in html
    assert html.count(TOMBOL_JADWAL) == 1
    assert "Pilih kelompok" not in html


def test_lunas_sudah_ditempatkan_tanpa_kalimat_dan_tombol_pilih():
    html = _halaman(les=_les_mini())
    assert "Paket Mini Class" in html
    assert "Pilih kelompok belajar untuk" not in html
    assert TOMBOL_KELOMPOK not in html


def test_lunas_tanpa_info_penempatan_fail_closed_tanpa_tombol_pilih():
    html = _halaman(masa_paket=MASA_MINI_AKTIF)
    assert "Paket Mini Class" in html
    assert "Pilih kelompok" not in html and "Pilih jadwal" not in html


def test_lunas_belum_ditempatkan_jalur_tautan_tanpa_tautan_ke_pilih_kelompok():
    html = _halaman(belum_pilih="mini", baca_saja=True)
    assert KALIMAT_KELOMPOK in html
    assert 'href="%s"' % RUTE_PAKET_BELAJAR not in html
    assert ">Pilih kelompok</a>" not in html


def test_lunas_belum_ditempatkan_jalur_tautan_dengan_wa_admin_tanpa_rute_tulis():
    nomor = "https://wa.me/6200000000000"
    html = _halaman(belum_pilih="mini", baca_saja=True, nomor_wa=nomor)
    assert 'href="%s?text=' % nomor in html
    assert 'href="%s"' % RUTE_PAKET_BELAJAR not in html


# --- paket aktif sebelum Peta dibeli ------------------------------------------------------------------------

def test_paket_aktif_sebelum_peta_tanpa_ajakan_beli_kelas_diganti_kartu_kelas_aktif():
    html = _halaman(status=None, masa_paket=MASA_MINI_AKTIF)
    assert "Lihat kelas" not in html
    assert 'id="ortu-paket"' not in html
    assert 'id="ortu-belajar-guru"' in html and "Paket Mini Class" in html
    seksi = html[html.index('id="ortu-belajar-guru"'):]
    assert "ortu-jalur-st" not in seksi[:seksi.index("</section>")]  # sebelum bayar: jalur hanya di kartu Peta


def test_paket_aktif_sebelum_peta_belum_ditempatkan_menampilkan_satu_tombol_pilih_kelompok():
    html = _halaman(status=None, masa_paket=MASA_MINI_AKTIF, belum_pilih="mini")
    assert "Lihat kelas" not in html
    assert KALIMAT_KELOMPOK in html
    assert html.count(TOMBOL_KELOMPOK) == 1


def test_tanpa_paket_aktif_sebelum_peta_tetap_ajakan_kelas_kecil():
    html = _halaman(status=None)
    assert 'id="ortu-paket"' in html and "Lihat kelas" in html
    assert 'id="ortu-belajar-guru"' not in html


# --- pembaca order belum berpenempatan (baca-saja) ----------------------------------------------------------

def test_order_lunas_belum_berpenempatan_dibaca_sebagai_mini(db, kon):
    kelas_kit.lunas(kon, 1, "mini", akun=AKUN_A)
    assert baca_modul.baca_belum_ditempatkan(AKUN_A, 1, SEKARANG, path=db) == "mini"


def test_order_private_belum_dijadwalkan_dibaca_sebagai_private(db, kon):
    kelas_kit.lunas(kon, 1, "private", akun=AKUN_A)
    assert baca_modul.baca_belum_ditempatkan(AKUN_A, 1, SEKARANG, path=db) == "private"


def test_order_yang_sudah_berpenempatan_tidak_dibaca_sebagai_belum(db, kon):
    oid = kelas_kit.lunas(kon, 1, "mini", akun=AKUN_A).order_id
    js.tempatkan(kon, ADMIN, oid, kelompok_id=_kelompok(kon), sekarang=SEKARANG)
    assert baca_modul.baca_belum_ditempatkan(AKUN_A, 1, SEKARANG, path=db) is None


def test_order_lunas_yang_masa_paketnya_lewat_tidak_dibaca_sebagai_belum(db, kon):
    oid = kelas_kit.lunas(kon, 1, "mini", akun=AKUN_A).order_id
    berakhir = kon.execute("SELECT MAX(berakhir) FROM kelas_akses WHERE order_id=?", (oid,)).fetchone()[0]
    assert berakhir is not None
    assert baca_modul.baca_belum_ditempatkan(AKUN_A, 1, SEKARANG, path=db) == "mini"
    assert baca_modul.baca_belum_ditempatkan(AKUN_A, 1, berakhir, path=db) is None


def test_akun_atau_anak_lain_tidak_membaca_order_belum_berpenempatan(db, kon):
    kelas_kit.lunas(kon, 1, "mini", akun=AKUN_A)
    assert baca_modul.baca_belum_ditempatkan(AKUN_B, 1, SEKARANG, path=db) is None
    assert baca_modul.baca_belum_ditempatkan(AKUN_A, 2, SEKARANG, path=db) is None


def test_berkas_belum_ada_atau_rusak_menjadi_tanpa_tombol(tmp_path):
    assert baca_modul.baca_belum_ditempatkan(AKUN_A, 1, SEKARANG, path=tmp_path / "tidak-ada.db") is None
    rusak = tmp_path / "rusak.db"
    rusak.write_bytes(b"bukan basis data sqlite")
    assert baca_modul.baca_belum_ditempatkan(AKUN_A, 1, SEKARANG, path=rusak) is None


def test_pembaca_belum_berpenempatan_tidak_mengubah_db_admin(db, kon):
    kelas_kit.lunas(kon, 1, "mini", akun=AKUN_A)
    sebelum = _hash_berkas(db)
    baca_modul.baca_belum_ditempatkan(AKUN_A, 1, SEKARANG, path=db)
    assert _hash_berkas(db) == sebelum


# --- sambungan ke halaman (jalur tautan, baca-saja) --------------------------------------------------------

def test_isi_halaman_jalur_tautan_menampilkan_pilih_jadwal_untuk_private_belum_dijadwalkan(
        tmp_path, monkeypatch, db, kon):
    utama = tmp_path / "utama.db"
    database.siapkan(utama)
    with database.buka(utama) as kon_utama:
        siswa = database.tambah_siswa(kon_utama, "Raka Sintetis", pemilik="guru-uji")
    kelas_kit.lunas(kon, siswa, "private", akun=AKUN_A)
    monkeypatch.setattr(admin_store, "BAWAAN", db)
    monkeypatch.setattr(orang_tua_http.paket_belajar_gate, "aktif", lambda: True)
    monkeypatch.setattr(orang_tua_http.alur, "waktu_sekarang", lambda: SEKARANG)
    monkeypatch.setenv(guru_catatan_dasar.ENV_DB, str(tmp_path / "catatan-belum-ada.db"))
    with database.buka(utama) as kon_utama:
        ctx = orang_tua_http.konteks_tautan(AKUN_A, siswa)
        isi = orang_tua_http.isi_halaman(kon_utama, ctx, ada_pin=False, baca_saja=True).decode()
    assert "Pilih jadwal belajar untuk Raka Sintetis." in isi
    assert 'href="%s"' % RUTE_PAKET_BELAJAR not in isi


def test_lunas_belum_ditempatkan_mempertahankan_tanggal_masa_paket():
    html = _halaman(belum_pilih="mini", masa_paket=MASA_MINI_AKTIF)
    assert "Aktif sampai " in html and KALIMAT_KELOMPOK in html
    assert html.count(TOMBOL_KELOMPOK) == 1


def test_anak_sudah_berpenempatan_tanpa_tombol_walau_ada_pilihan_belum_dan_ringkasan_les_tetap():
    html = _halaman(les=_les_mini(), belum_pilih="mini")
    assert TOMBOL_KELOMPOK not in html and KALIMAT_KELOMPOK not in html
    assert "3 dari 8 sesi selesai" in html and "Paket Mini Class" in html


def test_order_private_yang_sudah_dijadwalkan_tidak_dibaca_sebagai_belum(db, kon):
    oid = kelas_kit.lunas(kon, 1, "private", akun=AKUN_A).order_id
    js.tempatkan(kon, ADMIN, oid, guru_id=GURU, tanggal="2026-11-23", jam="16:30", sekarang=SEKARANG)
    assert baca_modul.baca_belum_ditempatkan(AKUN_A, 1, SEKARANG, path=db) is None


# --- dua paket lunas tampil keduanya (temuan uji 9 Des 2026) ------------------------------------------------

MASA_PRIVATE_AKTIF = (km.MasaPaket("private", "Private", "2026-12-30T17:00:00", 27, km.STATUS_AKTIF),)


def test_dua_paket_lunas_belum_ditempatkan_keduanya_tampil_dengan_tombol_masing_masing():
    html = _halaman(belum_pilih=("private", "mini"), masa_paket=MASA_MINI_AKTIF + MASA_PRIVATE_AKTIF)
    assert "Paket Mini Class" in html and "Paket Private" in html
    assert html.count(TOMBOL_JADWAL) == 1 and html.count(TOMBOL_KELOMPOK) == 1


def test_dua_masa_paket_aktif_tanpa_les_keduanya_tampil():
    html = _halaman(masa_paket=MASA_MINI_AKTIF + MASA_PRIVATE_AKTIF)
    assert "Paket Mini Class" in html and "Paket Private" in html


def test_satu_paket_berpenempatan_paket_lain_belum_tetap_tampil_dengan_tombol_pilih_jadwal():
    html = _halaman(les=_les_mini(), belum_pilih=("private",), masa_paket=MASA_MINI_AKTIF + MASA_PRIVATE_AKTIF)
    assert "3 dari 8 sesi selesai" in html  # kartu les paket Mini
    assert "Paket Private" in html and KALIMAT_JADWAL in html and html.count(TOMBOL_JADWAL) == 1
    assert TOMBOL_KELOMPOK not in html


def test_pembaca_semua_belum_berpenempatan_mengembalikan_kedua_paket(db, kon):
    kelas_kit.lunas(kon, 1, "mini", akun=AKUN_A)
    kelas_kit.lunas(kon, 1, "private", 2, akun=AKUN_A)
    assert set(baca_modul.baca_semua_belum_ditempatkan(AKUN_A, 1, SEKARANG, path=db)) == {"mini", "private"}
    assert baca_modul.baca_semua_belum_ditempatkan(AKUN_B, 1, SEKARANG, path=db) == ()


def test_pembaca_semua_berkas_belum_ada_menjadi_kosong(tmp_path):
    assert baca_modul.baca_semua_belum_ditempatkan(AKUN_A, 1, SEKARANG, path=tmp_path / "tidak-ada.db") == ()
