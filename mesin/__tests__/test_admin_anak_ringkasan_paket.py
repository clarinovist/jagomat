"""Ringkasan, Paket, dan Orang tua detail anak ikut mockup (8 Des 2026): guru sebagai tombol, perpanjangan, nomor.

Data SINTETIS. Guru dan penempatan dibaca dari SQLite memori dengan tabel minimal yang sama bentuknya.
"""
import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_anak_baca as B  # noqa: E402
import admin_anak_pages as P  # noqa: E402

WA = "6281234567890"


def _data_ringkasan(**ubah):
    dasar = dict(
        anak=SimpleNamespace(id=7, kelas_sekolah=4, tingkat="P4", jumlah_sesi=3),
        kode="JM-K7P-4QX", guru="Guru Uji", guru_id="akun_guru_uji", status_paket=B.PAKET_AKTIF,
        paket_nama="Private 8 sesi", paket_berakhir="2026-12-31T00:00:00",
    )
    return SimpleNamespace(**{**dasar, **ubah})


def _akun_guru(id_akun, pengguna, peran="guru"):
    return {"id_akun": id_akun, "pengguna": pengguna, "peran": peran}


def _db_penempatan():
    kon = sqlite3.connect(":memory:")
    kon.row_factory = sqlite3.Row
    kon.executescript(
        "CREATE TABLE kelas_order (id INTEGER PRIMARY KEY, siswa_id INTEGER);"
        "CREATE TABLE jadwal_kelompok (id INTEGER PRIMARY KEY, nama TEXT);"
        "CREATE TABLE jadwal_penempatan (order_id INTEGER, guru_id TEXT, kelompok_id INTEGER, dibuat TEXT);"
        "INSERT INTO kelas_order VALUES (1, 7), (2, 8), (3, 9);"
        "INSERT INTO jadwal_kelompok VALUES (5, 'Kelompok A');"
        "INSERT INTO jadwal_penempatan VALUES (1, 'akun_guru_uji', NULL, '2026-11-01');"
        "INSERT INTO jadwal_penempatan VALUES (2, NULL, 5, '2026-11-02');"
        "INSERT INTO jadwal_penempatan VALUES (3, 'akun_hilang', NULL, '2026-11-03');"
    )
    return kon


def test_guru_ref_mengembalikan_id_guru_yang_akunnya_ada():
    # Arrange
    kon = _db_penempatan()
    akun = [_akun_guru("akun_guru_uji", "Guru Uji")]

    # Act
    hasil = B._guru_ref_semua(kon, [7], akun)

    # Assert
    assert hasil == {7: ("Guru Uji", "akun_guru_uji")}


def test_guru_ref_kelompok_mini_dan_guru_tak_aktif_tanpa_id():
    # Arrange
    kon = _db_penempatan()
    akun = [_akun_guru("akun_guru_uji", "Guru Uji")]

    # Act
    hasil = B._guru_ref_semua(kon, [8, 9], akun)

    # Assert
    assert hasil == {8: ("Mini: Kelompok A", None), 9: ("Guru tidak aktif", None)}


def test_guru_semua_tetap_mengembalikan_label_saja():
    # Arrange
    kon = _db_penempatan()

    # Act
    hasil = B._guru_semua(kon, [7, 8], [_akun_guru("akun_guru_uji", "Guru Uji")])

    # Assert
    assert hasil == {7: "Guru Uji", 8: "Mini: Kelompok A"}


def test_identitas_guru_menjadi_tombol_ke_detail_guru_bila_akunnya_ada():
    # Arrange
    data = _data_ringkasan()

    # Act
    isi = P._identitas(data, "", True)

    # Assert
    assert 'href="/admin?section=guru&amp;id=akun_guru_uji"' in isi
    assert ">Guru Uji</a>" in isi


def test_identitas_guru_tanpa_id_tampil_sebagai_teks_dan_strip_tanpa_guru():
    # Arrange
    teks = _data_ringkasan(guru_id=None)
    kosong = _data_ringkasan(guru=None, guru_id=None)

    # Act
    isi_teks = P._identitas(teks, "", True)
    isi_kosong = P._identitas(kosong, "", True)

    # Assert
    assert "section=guru" not in isi_teks and "Guru Uji" in isi_teks
    assert "Belum ditempatkan" in isi_kosong


def test_perpanjangan_mengingatkan_hanya_bila_paket_dalam_batas_pengingat():
    # Arrange / Act / Assert
    assert P._perpanjangan_teks(3) == P.COPY_PERPANJANGAN_PENGINGAT
    assert P._perpanjangan_teks(B.HARI_PENGINGAT) == P.COPY_PERPANJANGAN_PENGINGAT
    assert P._perpanjangan_teks(20) == P.COPY_PERPANJANGAN_BELUM
    assert P._perpanjangan_teks(None) == P.COPY_PERPANJANGAN_BELUM


def test_paket_menampilkan_baris_sesi_perpanjangan_dan_tagihan_ke_detail():
    # Arrange
    masa = SimpleNamespace(nama="Private 8 sesi", berakhir="2026-12-31T00:00:00", sisa_hari=3)
    tagihan = SimpleNamespace(order_id="ord-uji-1", paket_nama="Private 8 sesi", nominal=100000, status="menunggu")
    data = SimpleNamespace(masa=(masa,), tagihan=(tagihan,))

    # Act
    isi = P._paket(data)

    # Assert
    assert "<dt>Sesi</dt><dd>" + P.COPY_SESI_BELUM + "</dd>" in isi
    assert "<dt>Perpanjangan</dt><dd>" + P.COPY_PERPANJANGAN_PENGINGAT + "</dd>" in isi
    assert 'href="/admin/pesanan/tagihan?kode=ord-uji-1"' in isi


def test_orang_tua_untuk_admin_memuat_nomor_lengkap_dan_catatan_daftar():
    # Arrange
    data = SimpleNamespace(wa=WA, nama_ortu="Bu Uji", tautan_dibuat=None, pin_terpasang=False, pin_dihapus_terakhir=None)

    # Act
    isi = P._orang_tua(data, "", True)

    # Assert
    assert "+" + WA in isi
    assert "<dt>Pesan terakhir</dt><dd>" + P.COPY_PESAN_BELUM + "</dd>" in isi
    assert P.COPY_NOMOR_DAFTAR in isi


def test_orang_tua_baca_saja_tetap_disamarkan_tanpa_catatan_nomor():
    # Arrange
    data = SimpleNamespace(wa=WA, nama_ortu="Bu Uji", tautan_dibuat=None, pin_terpasang=False, pin_dihapus_terakhir=None)

    # Act
    isi = P._orang_tua(data, "", False)

    # Assert
    assert WA not in isi and "+" + WA not in isi
    assert P.COPY_NOMOR_DAFTAR not in isi
