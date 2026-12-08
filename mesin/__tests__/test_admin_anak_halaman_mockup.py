"""Daftar dan detail Anak & orang tua: tampilan ikut mockup admin (10 baris per halaman, zona bahaya)."""

import inspect
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_anak_baca as B  # noqa: E402
import admin_anak_pages as P  # noqa: E402

BARIS_PER_HALAMAN_MOCKUP = 10


def test_daftar_anak_tampil_sepuluh_baris_per_halaman_bawaan():
    # Arrange
    bawaan = inspect.signature(B.baca_daftar).parameters["per_halaman"].default

    # Act / Assert
    assert bawaan == BARIS_PER_HALAMAN_MOCKUP
    assert B.BATAS_BARIS == BARIS_PER_HALAMAN_MOCKUP


def test_zona_hapus_anak_tampil_nonaktif_saat_profil_tidak_boleh_dihapus():
    # Arrange
    data = SimpleNamespace(anak=SimpleNamespace(login_id="akun_a", id=7), tagihan=())

    # Act
    isi = P._zona_bahaya(data, True, False)

    # Assert
    assert "disabled>Hapus anak" in isi
    assert "/admin/tinjau?aksi=student_delete" not in isi
    assert "riwayat atau referensi terlindungi" in isi


def test_zona_hapus_anak_tautan_tinjau_saat_boleh_dihapus():
    # Arrange
    data = SimpleNamespace(anak=SimpleNamespace(login_id=None, id=7), tagihan=())

    # Act
    isi = P._zona_bahaya(data, True, True)

    # Assert
    assert 'href="/admin/tinjau?aksi=student_delete&amp;id=7"' in isi
    assert "disabled>Hapus anak" not in isi


def test_zona_bahaya_kosong_untuk_baca_saja():
    data = SimpleNamespace(anak=SimpleNamespace(login_id="akun_a", id=7))
    assert P._zona_bahaya(data, False, True) == ""


def test_paket_berjalan_tampil_sebagai_daftar_rincian():
    # Arrange
    masa = SimpleNamespace(nama="Private 8 sesi", berakhir="2026-12-31T00:00:00", sisa_hari=3)
    data = SimpleNamespace(masa=(masa,), tagihan=())

    # Act
    isi = P._paket(data)

    # Assert
    assert '<dl class="admin-rincian" aria-label="Paket berjalan">' in isi
    assert "<dt>Sisa</dt><dd>3 hari</dd>" in isi
    assert "<th" not in isi.split("Tagihan", 1)[0]


def test_riwayat_anak_tampil_sebagai_daftar_rincian_tanpa_tabel():
    # Arrange
    from datetime import datetime
    baris = SimpleNamespace(waktu=datetime(2026, 12, 1, 14, 0), aksi="Ganti kelas", oleh="admin-contoh")
    hasil = SimpleNamespace(gagal=False, baris=(baris,))

    # Act
    isi = P._riwayat(hasil)

    # Assert
    assert '<ol class="admin-entri-daftar" aria-label="Riwayat anak">' in isi
    assert "Ganti kelas" in isi and "admin-contoh" in isi
    assert "<table" not in isi


# Mockup 8 Des (anak & orang tua): kolom Kelas daftar berupa angka; login murid sebagai tombol; Ubah kontak terlipat.
def test_kelas_angka_daftar_hanya_angka_dan_login_murid_berbentuk_tombol():
    from types import SimpleNamespace
    import admin_anak_pages as P
    assert P._kelas_angka(4) == "4"
    anak = SimpleNamespace(login_pengguna=None, login_id=None, id=7)
    isi = P._login(SimpleNamespace(anak=anak), "", True)
    assert ('class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" '
            'href="/admin/tinjau?aksi=student_login_create&amp;id=7">Buat login murid</a>') in isi


# Mockup 8 Des (anak daftar): daftar yang gagal dibaca tampil kartu galat, bukan daftar kosong.
def test_baca_daftar_anak_gagal_ditandai_dan_tidak_kosong_diam_diam(monkeypatch):
    import sqlite3
    import admin_anak_baca as B
    import admin_anak_pages as P

    def _gagal(kon, konteks):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(B, "_identitas_anak", _gagal)
    hasil = B.baca_daftar(None, None, [], None, path_admin=None)
    isi = P.render_daftar(hasil)
    assert hasil.gagal_daftar and hasil.item == ()
    assert "Daftar anak tidak bisa dimuat" in isi and 'role="alert"' in isi
    assert "Belum ada anak" not in isi


# Mockup 8 Des (anak): pager selalu menampilkan kedua tombol, yang di ujung nonaktif; kaki memakai satuan "anak".
def test_pager_anak_selalu_tampilkan_dua_tombol_dengan_ujung_nonaktif():
    from admin_komponen import pager
    isi = pager(section="siswa", halaman=1, jumlah_halaman=3, total=25, filter_data={}, via_post=False,
                selalu_tampil=True, satuan="anak")
    assert "Halaman 1 dari 3 · 25 anak" in isi
    assert 'aria-disabled="true">‹ Sebelumnya</span>' in isi
    assert 'href="/admin?section=siswa&amp;halaman=2">Berikutnya ›</a>' in isi


def test_pager_bawaan_tetap_tanpa_tombol_nonaktif():
    from admin_komponen import pager
    isi = pager(section="siswa", halaman=1, jumlah_halaman=3, total=25, filter_data={}, via_post=False)
    assert "aria-disabled" not in isi and "Sebelumnya" not in isi.replace("Halaman", "")
    assert "Halaman 1 dari 3 · 25 hasil" in isi


# Mockup 8 Des (anakD): tab Orang tua diberi penanda "•" bila tautan orang tua belum dibuat.
def test_tab_orang_tua_diberi_penanda_bila_tautan_belum_dibuat():
    assert "Orang tua •" in P._tabs(7, "ringkasan", tautan_belum=True)
    assert "Orang tua •" not in P._tabs(7, "ringkasan", tautan_belum=False)


# Mockup 8 Des (anakD): galat detail tampil sebagai kartu galat dengan jejak kembali ke daftar.
def test_galat_detail_anak_tampil_kartu_galat_dan_jejak():
    isi = P.render_detail_galat()
    assert "Detail anak tidak bisa dimuat" in isi and 'role="alert"' in isi
    assert 'href="/admin?section=siswa"' in isi


# Mockup 8 Des (anakD): zona bahaya memakai kalimat mockup; tanpa login, tombol Hapus login tetap ada tetapi nonaktif.
def test_zona_bahaya_tanpa_login_tetap_tampilkan_hapus_login_nonaktif():
    data = SimpleNamespace(anak=SimpleNamespace(login_id=None, id=7), tagihan=(SimpleNamespace(),))
    isi = P._zona_bahaya(data, True, False)
    assert "disabled>Hapus login" in isi
    assert "punya tagihan, jadi tidak bisa dihapus" in isi
