"""Nama orang tua (admin saja): validasi, skema, ikut hapus kontak, sapuan, tampilan samar, dan palang privasi.

Data SINTETIS: nama dan nomor fiksi. Nama uji "Zelvarindo Qumastra" cukup unik untuk membuktikan tidak bocor.
"""
from __future__ import annotations

import logging
import sqlite3
from contextlib import closing
from pathlib import Path
import re

import pytest

import admin_anak_kontak_http as kontak
import database
import family_deletion
import guru_kontak_jurnal
import kontak_akun
import kontak_nama
import schema_contact
from test_admin_anak_kontak_http import (  # noqa: F401
    NOMOR, NOMOR_NORMAL, ORIGIN, SANDI_MURID, _detail, _jumlah_kontak, _kirim, _kontak, _muat_form, anak,
)
from test_admin_http_c import SANDI_ADMIN, _login, _minta, server  # noqa: F401

NAMA = "Zelvarindo Qumastra"
NAMA_TAMPIL_AKHIR = NAMA + " · ••••7890"
WAKTU = "2026-11-18T09:00:00"
WAKTU_LAMA = "2024-01-01T00:00:00"
SEKARANG_SAPU = "2026-12-01T00:00:00"
AKUN_CONTOH = "akun_" + "c3" * 16
AKUN_LAIN = "akun_" + "d4" * 16
MESIN = Path(kontak_nama.__file__).resolve().parent
IZIN_SEBUT_KONTAK_NAMA = frozenset({
    "kontak_nama", "schema_contact", "kontak_akun", "admin_anak_kontak_http", "admin_anak_baca",
    "admin_anak_pages", "penempatan_baca", "admin_penempatan_http",
})
_POLA_SEBUT = re.compile(r"\bkontak_nama\b")


@pytest.fixture()
def kon(tmp_path):
    jalur = tmp_path / "nama.db"
    database.siapkan(jalur)
    with database.buka(jalur) as koneksi:
        yield koneksi


def _isi(koneksi, id_akun=AKUN_CONTOH, nama=NAMA, waktu=WAKTU):
    koneksi.execute("BEGIN IMMEDIATE")
    kontak_akun.simpan(koneksi, id_akun, NOMOR_NORMAL, waktu)
    kontak_nama.simpan(koneksi, id_akun, nama, waktu)
    koneksi.commit()


# --- validasi nama ---------------------------------------------------------------------------

@pytest.mark.parametrize("mentah,hasil", [
    ("Ibu Sintetis", "Ibu Sintetis"),
    ("  Bapak Uji  ", "Bapak Uji"),
    ("Ny. Ana-Uji", "Ny. Ana-Uji"),
    ("AB", "AB"),
    ("x" * 60, "x" * 60),
    ("Ibu Ani 12345", "Ibu Ani 12345"),
])
def test_nama_sah_merapikan_nama_wajar(mentah, hasil):
    assert kontak_nama.nama_sah(mentah) == hasil


@pytest.mark.parametrize("mentah", [
    None, 7, "", "   ", "A", "x" * 61, "Ibu@contoh.test", "Nomor 081234", "Ibu 0812-3456-7890",
    "Ibu 08 12 34", "Ibu 0812.345", "Ibu 123456", "Ibu" + chr(10) + "Dua",
    chr(0x200E) + "Ibu", "Ibu" + chr(0x202E) + "Uji", "Ibu" + chr(0x2066) + "Uji", "Ibu" + chr(7) + "Uji",
])
def test_nama_sah_menolak_isian_tidak_wajar(mentah):
    with pytest.raises(ValueError):
        kontak_nama.nama_sah(mentah)


def test_skema_kontak_nama_menolak_panjang_di_luar_batas(kon):
    kon.execute("BEGIN IMMEDIATE")
    with pytest.raises(sqlite3.Error):
        kon.execute("INSERT INTO kontak_nama(id_akun, nama, dibuat, diperbarui) VALUES (?, ?, ?, ?)",
                    (AKUN_CONTOH, "A", WAKTU, WAKTU))
    kon.rollback()


def test_simpan_ambil_dan_ubah_nama_tanpa_menyentuh_kontak(kon):
    kon.execute("BEGIN IMMEDIATE")
    kontak_nama.simpan(kon, AKUN_CONTOH, NAMA, WAKTU)
    kon.commit()
    assert kontak_nama.ambil(kon, AKUN_CONTOH) == NAMA
    kon.execute("BEGIN IMMEDIATE")
    kontak_nama.simpan(kon, AKUN_CONTOH, "Ibu Sintetis Dua", "2026-11-19T09:00:00")
    kon.commit()
    assert kontak_nama.ambil(kon, AKUN_CONTOH) == "Ibu Sintetis Dua"
    assert kontak_akun.ambil(kon, AKUN_CONTOH) is None


def test_skema_dipasang_startup_tanpa_mengubah_user_version(tmp_path):
    jalur = tmp_path / "lama.db"
    with closing(sqlite3.connect(str(jalur))) as lama:
        lama.executescript(schema_contact.SKEMA_KONTAK_AKUN)
        lama.commit()
        versi = lama.execute("PRAGMA user_version").fetchone()[0]
    database.siapkan(jalur)
    with closing(sqlite3.connect(str(jalur))) as sesudah:
        tabel = sesudah.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='kontak_nama'").fetchone()
        versi_sesudah = sesudah.execute("PRAGMA user_version").fetchone()[0]
    assert tabel is not None
    assert versi_sesudah == versi


# --- ikut hapus kontak ------------------------------------------------------------------------

def test_hapus_kontak_akun_ikut_menghapus_nama(kon):
    _isi(kon)
    kon.execute("BEGIN IMMEDIATE")
    terhapus = kontak_akun.hapus(kon, AKUN_CONTOH)
    kon.commit()
    assert terhapus is True
    assert kontak_nama.ambil(kon, AKUN_CONTOH) is None
    assert kontak_akun.ambil(kon, AKUN_CONTOH) is None


def test_hapus_gagal_di_tengah_menyisakan_kontak_dan_nama_utuh(kon):
    _isi(kon)
    kon.execute("CREATE TRIGGER gagal_hapus_nama BEFORE DELETE ON kontak_nama "
                "BEGIN SELECT RAISE(ABORT, 'gagal sengaja'); END")
    kon.execute("BEGIN IMMEDIATE")
    with pytest.raises(sqlite3.Error):
        kontak_akun.hapus(kon, AKUN_CONTOH)
    kon.rollback()
    assert kontak_akun.ambil(kon, AKUN_CONTOH) is not None
    assert kontak_nama.ambil(kon, AKUN_CONTOH) == NAMA


def test_hapus_bila_ada_tanpa_tabel_nama_tetap_berjalan(tmp_path):
    jalur = tmp_path / "tanpa-nama.db"
    with closing(sqlite3.connect(str(jalur))) as lama:
        lama.executescript(schema_contact.SKEMA_KONTAK_AKUN)
        lama.execute("BEGIN IMMEDIATE")
        kontak_akun.simpan(lama, AKUN_CONTOH, NOMOR_NORMAL, WAKTU)
        lama.commit()
        lama.execute("BEGIN IMMEDIATE")
        assert kontak_akun.hapus_bila_ada(lama, AKUN_CONTOH) is True
        lama.commit()
        assert kontak_nama.hapus(lama, AKUN_CONTOH) is False


def test_family_deletion_ikut_menghapus_nama(kon):
    _isi(kon)
    kon.execute("BEGIN IMMEDIATE")
    family_deletion._hapus_kontak(kon, AKUN_CONTOH)
    kon.commit()
    assert kontak_nama.ambil(kon, AKUN_CONTOH) is None
    assert kontak_akun.ambil(kon, AKUN_CONTOH) is None


# --- sapuan terjadwal --------------------------------------------------------------------------

def test_sapu_kedaluwarsa_ikut_menghapus_nama(kon):
    _isi(kon, AKUN_CONTOH, waktu=WAKTU_LAMA)
    _isi(kon, AKUN_LAIN, waktu=WAKTU)
    kon.execute("BEGIN IMMEDIATE")
    hasil = kontak_akun.sapu_kontak(kon, frozenset({AKUN_CONTOH, AKUN_LAIN}), SEKARANG_SAPU)
    kon.commit()
    assert hasil == {"kedaluwarsa": 1, "yatim": 0}
    assert kontak_nama.ambil(kon, AKUN_CONTOH) is None
    assert kontak_nama.ambil(kon, AKUN_LAIN) == NAMA


def test_sapu_yatim_ikut_menghapus_nama(kon):
    _isi(kon, AKUN_CONTOH, waktu=WAKTU)
    kon.execute("BEGIN IMMEDIATE")
    hasil = kontak_akun.sapu_kontak(kon, frozenset({AKUN_LAIN}), SEKARANG_SAPU)
    kon.commit()
    assert hasil["yatim"] == 1
    assert kontak_nama.ambil(kon, AKUN_CONTOH) is None


def test_sapu_ditahan_tidak_menghapus_nama_maupun_kontak(kon):
    _isi(kon, AKUN_CONTOH, waktu=WAKTU)
    kon.execute("BEGIN IMMEDIATE")
    with pytest.raises(kontak_akun.SapuanDitahan):
        kontak_akun.sapu_kontak(kon, frozenset({AKUN_LAIN}), SEKARANG_SAPU, batas_yatim=(0, 0, 0))
    kon.rollback()
    assert kontak_akun.ambil(kon, AKUN_CONTOH) is not None
    assert kontak_nama.ambil(kon, AKUN_CONTOH) == NAMA


# --- form admin (HTTP) -------------------------------------------------------------------------

def _form_admin(anak):
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)
    return cookie, _muat_form(anak, cookie, anak.siswa_c)


def _nama_di_db(anak):
    with anak.buka() as koneksi:
        return kontak_nama.ambil(koneksi, anak.akun_c)


def test_form_menyimpan_nama_bersama_nomor_tanpa_bocor_ke_lokasi(anak, caplog):
    caplog.set_level(logging.DEBUG)
    cookie, form = _form_admin(anak)

    kode, _, hdr = _kirim(anak, cookie, form, anak.siswa_c, ubah={"nama_ortu": NAMA})

    assert kode == 303
    assert _nama_di_db(anak) == NAMA
    assert _kontak(anak, anak.akun_c)["wa"] == NOMOR_NORMAL
    assert NAMA not in hdr["Location"] and NOMOR_NORMAL not in hdr["Location"]
    assert NAMA not in caplog.text and NOMOR_NORMAL not in caplog.text


def test_nama_kosong_menghapus_nama_dan_nomor_tetap(anak):
    cookie, form = _form_admin(anak)
    _kirim(anak, cookie, form, anak.siswa_c, ubah={"nama_ortu": NAMA})
    form = _muat_form(anak, cookie, anak.siswa_c)

    kode, _, _ = _kirim(anak, cookie, form, anak.siswa_c, ubah={"nama_ortu": "   "})

    assert kode == 303
    assert _nama_di_db(anak) is None
    assert _kontak(anak, anak.akun_c)["wa"] == NOMOR_NORMAL


def test_nama_tidak_dikirim_tidak_mengubah_nama(anak):
    cookie, form = _form_admin(anak)
    _kirim(anak, cookie, form, anak.siswa_c, ubah={"nama_ortu": NAMA})
    form = _muat_form(anak, cookie, anak.siswa_c)

    kode, _, _ = _kirim(anak, cookie, form, anak.siswa_c)

    assert kode == 303
    assert _nama_di_db(anak) == NAMA


@pytest.mark.parametrize("nama", ["A", "Ibu@contoh.test", "Nomor 081234", chr(0x202E) + "Ibu", "x" * 61])
def test_nama_tidak_sah_ditolak_tanpa_efek_tulis(anak, nama):
    cookie, form = _form_admin(anak)

    kode, _, _ = _kirim(anak, cookie, form, anak.siswa_c, ubah={"nama_ortu": nama})

    assert kode == 400
    assert _jumlah_kontak(anak) == 0
    assert _nama_di_db(anak) is None


def test_form_menampilkan_nama_tersimpan_dengan_escape(anak):
    cookie, form = _form_admin(anak)
    _kirim(anak, cookie, form, anak.siswa_c, ubah={"nama_ortu": "Ibu <Uji> Dua"})

    form = _muat_form(anak, cookie, anak.siswa_c)

    assert 'value="Ibu &lt;Uji&gt; Dua"' in form


def test_detail_orang_tua_menampilkan_nomor_lengkap_hanya_di_detail(anak):
    """Keputusan 8 Des no.2: nomor lengkap + Salin hanya di detail (tab Orang tua); daftar tetap disamarkan."""
    cookie, form = _form_admin(anak)
    _kirim(anak, cookie, form, anak.siswa_c, ubah={"nama_ortu": NAMA})

    kode, isi, _ = _detail(anak, cookie, anak.siswa_c)

    assert kode == 200
    assert NAMA in isi
    assert NAMA_TAMPIL_AKHIR not in isi
    assert 'data-salin="+%s"' % NOMOR_NORMAL in isi


def test_jurnal_dan_riwayat_tidak_memuat_nama(anak):
    cookie, form = _form_admin(anak)
    _kirim(anak, cookie, form, anak.siswa_c, ubah={"nama_ortu": NAMA})

    jurnal = guru_kontak_jurnal.daftar(id_akun=anak.akun_c)
    _, riwayat, _ = _detail(anak, cookie, anak.siswa_c, tab="riwayat")

    assert len(jurnal) == 1 and NAMA not in repr(jurnal[0])
    assert NAMA not in riwayat


def test_murid_tidak_melihat_nama_orang_tua(anak, monkeypatch, tmp_path):
    monkeypatch.setenv("SAKELAR_BERKAS_DB", str(tmp_path / "tidak-ada-sakelar.db"))
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    cookie_admin, form = _form_admin(anak)
    _kirim(anak, cookie_admin, form, anak.siswa_c, ubah={"nama_ortu": NAMA})
    cookie_murid = _login(anak, "anak-c-m", SANDI_MURID)

    for jalur in ("/murid/orang-tua", "/murid/"):
        kode, isi, _ = _minta(anak, jalur, cookie=cookie_murid)
        assert kode == 200, jalur
        assert NAMA not in isi and NOMOR_NORMAL not in isi, jalur


# --- palang privasi ---------------------------------------------------------------------------

def test_hanya_modul_admin_yang_menyebut_kontak_nama():
    """Palang statis: modul yang menyebut `kontak_nama` (impor, SQL, atau nama tabel) hanya penyimpanan dan
    permukaan admin. Tidak menangkap pembacaan transitif lewat modul admin yang sudah diizinkan."""
    penyebut = {p.stem for p in MESIN.glob("*.py") if _POLA_SEBUT.search(p.read_text(encoding="utf-8"))}
    assert penyebut == IZIN_SEBUT_KONTAK_NAMA


def test_daftar_anak_menampilkan_nama_samar_tanpa_nomor(anak):
    cookie, form = _form_admin(anak)
    _kirim(anak, cookie, form, anak.siswa_c, ubah={"nama_ortu": NAMA})

    kode, isi, _ = _minta(anak, "/admin?section=siswa", cookie=cookie)

    assert kode == 200
    assert NAMA_TAMPIL_AKHIR in isi
    assert NOMOR_NORMAL not in isi and NOMOR not in isi


@pytest.mark.parametrize("ubah", [{"csrf": "csrf-palsu-sintetis"}, {"reauth": "sandi-salah-sintetis"}],
                         ids=["csrf_salah", "sandi_salah"])
def test_csrf_atau_sandi_salah_dengan_nama_tanpa_efek(anak, ubah):
    cookie, form = _form_admin(anak)

    kode, isi, _ = _kirim(anak, cookie, form, anak.siswa_c, ubah={**ubah, "nama_ortu": NAMA})

    assert kode == 403
    assert NAMA not in isi
    assert _jumlah_kontak(anak) == 0 and _nama_di_db(anak) is None


def test_murid_dengan_nama_mendapat_respons_identik_tanpa_efek(anak):
    cookie_murid = _login(anak, "anak-c-m", SANDI_MURID)
    tanpa_nama = {"siswa_id": str(anak.siswa_c), "wa": NOMOR, "reauth": SANDI_MURID}
    header = {"Origin": anak.alamat, **ORIGIN}
    acuan = _minta(anak, kontak.RUTE, cookie=cookie_murid, data=tanpa_nama, headers=header)

    kode, isi, _ = _minta(
        anak, kontak.RUTE, cookie=cookie_murid,
        data={**tanpa_nama, "nama_ortu": NAMA}, headers=header,
    )

    assert kode != 200
    assert (kode, isi) == acuan[:2]
    assert _jumlah_kontak(anak) == 0 and _nama_di_db(anak) is None


def test_basic_admin_tidak_bisa_menulis_nama(anak):
    kode, isi, _ = _minta(
        anak, kontak.RUTE, auth_basic=("Admin-C", SANDI_ADMIN),
        data={"siswa_id": str(anak.siswa_c), "wa": NOMOR, "nama_ortu": NAMA, "reauth": SANDI_ADMIN},
        headers={"Origin": anak.alamat, **ORIGIN},
    )

    assert kode in (403, 404)
    assert NAMA not in isi
    assert _jumlah_kontak(anak) == 0 and _nama_di_db(anak) is None
