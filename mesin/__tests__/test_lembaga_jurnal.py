"""Jurnal aksi lembaga (F1): tiap aksi lembaga menulis tepat satu baris append-only di transaksi yang sama.

Data sintetis. Galat jurnal membatalkan aksinya; penolakan validasi tidak menulis baris; penghapusan
keluarga memseudonimkan id guru; riwayat tampil di kartu admin tanpa nama anak.
"""
from __future__ import annotations

import re
import sqlite3
import sys
import urllib.parse
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_lembaga_pages as ui  # noqa: E402
import auth  # noqa: E402
import database  # noqa: E402
import family_deletion  # noqa: E402
import lembaga_jurnal as J  # noqa: E402
from test_admin_http_c import SANDI_ADMIN, _hidden, _minta, server  # noqa: E402,F401
from test_admin_lembaga import (  # noqa: E402,F401
    ANGGOTA, BUAT, BUBARKAN, LEPAS, _halaman, _post as _post_aksi, _sah, data, siap,
)

ID_GURU = "akun_" + "1" * 32
ID_LAIN = "akun_" + "3" * 32
ID_ADMIN_UJI = "akun_" + "2" * 32
KOLOM_JURNAL = ["id", "aksi", "lembaga_id", "guru_akun", "oleh", "jumlah_anak", "dibuat"]


@pytest.fixture()
def basis_db(tmp_path):
    jalur = tmp_path / "latihan.db"
    database.siapkan(jalur)
    return jalur


def _id(nama):
    return auth.cari_akun(nama)["id_akun"]


def _anak(server, nama, pemilik):
    with server.buka() as kon:
        return database.tambah_siswa(kon, nama, "P3", pemilik=pemilik)


def _jurnal(server):
    with server.buka() as kon:
        return [tuple(r) for r in kon.execute(
            "SELECT aksi, lembaga_id, guru_akun, oleh, jumlah_anak FROM lembaga_jurnal ORDER BY id")]


def _keadaan_lembaga(server):
    """Isi tabel yang disentuh aksi lembaga, termasuk jurnal, untuk membuktikan tidak ada efek samping."""
    with server.buka() as kon:
        return tuple(tuple(tuple(r) for r in kon.execute(sql)) for sql in (
            "SELECT id,nama,pemilik FROM lembaga ORDER BY id",
            "SELECT lembaga_id,guru FROM anggota_lembaga ORDER BY lembaga_id,guru",
            "SELECT id,pemilik,nama FROM siswa ORDER BY id",
            "SELECT siswa_id,lembaga_id,dari,ke,oleh FROM pindah_siswa ORDER BY id",
            "SELECT * FROM lembaga_jurnal ORDER BY id",
        ))


def _kirim_koordinator(server, lid, calon, **ubah):
    _, isi, _ = _minta(server, "/admin/lembaga?" + urllib.parse.urlencode({
        "tinjau_koordinator": "1", "lembaga_id": str(lid), "calon": calon,
    }), cookie=server.token)
    form = {
        "lembaga_id": str(lid), "guru_baru": calon,
        "csrf": _hidden(isi, "csrf"), "tinjauan": _hidden(isi, "tinjauan"),
        "reauth": SANDI_ADMIN, **ubah,
    }
    return _minta(server, ui.RUTE_GANTI_KOORDINATOR, cookie=server.token, data=form,
                  headers={"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"})


def _galat_catat(*_args, **_kwargs):
    raise sqlite3.OperationalError("uji: galat tulis jurnal")


# --- skema dan domain (tanpa HTTP) ---------------------------------------------------------

def test_skema_jurnal_hanya_memuat_kolom_tanpa_nama_atau_kontak(basis_db):
    with database.buka(basis_db) as kon:
        kolom = [r[1] for r in kon.execute("PRAGMA table_info(lembaga_jurnal)")]
    assert kolom == KOLOM_JURNAL


def test_siapkan_memasang_jurnal_pada_basis_lama_tanpa_ubah_user_version(basis_db):
    with database.buka(basis_db) as kon:
        kon.execute("DROP TABLE lembaga_jurnal")
    database.siapkan(basis_db)
    with database.buka(basis_db) as kon:
        ada = kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='lembaga_jurnal'").fetchone()
        versi = kon.execute("PRAGMA user_version").fetchone()[0]
    assert ada is not None
    assert versi == 0


def test_jurnal_menolak_hapus_dan_ubah_kolom_inti(basis_db):
    with database.buka(basis_db) as kon:
        J.catat(kon, aksi="buat", lembaga_id=1, guru_akun=ID_GURU, oleh=ID_ADMIN_UJI, jumlah_anak=0)
    with database.buka(basis_db) as kon:
        for sql in ("DELETE FROM lembaga_jurnal",
                    "UPDATE lembaga_jurnal SET aksi='lepas'",
                    "UPDATE lembaga_jurnal SET lembaga_id=2",
                    "UPDATE lembaga_jurnal SET jumlah_anak=5",
                    "UPDATE lembaga_jurnal SET dibuat='2001-01-01 00:00:00'"):
            with pytest.raises(sqlite3.DatabaseError, match="append-only"):
                kon.execute(sql)


def test_jurnal_membolehkan_pseudonim_kolom_identitas(basis_db):
    with database.buka(basis_db) as kon:
        J.catat(kon, aksi="tambah", lembaga_id=1, guru_akun=ID_GURU, oleh=ID_ADMIN_UJI, jumlah_anak=0)
    with database.buka(basis_db) as kon:
        kon.execute("UPDATE lembaga_jurnal SET guru_akun=?, oleh=?", ("keluarga_dihapus_uji", "keluarga_dihapus_uji"))
        baris = kon.execute("SELECT guru_akun, oleh FROM lembaga_jurnal").fetchone()
    assert tuple(baris) == ("keluarga_dihapus_uji", "keluarga_dihapus_uji")


@pytest.mark.parametrize("ubah", [
    {"aksi": "hapus"},
    {"lembaga_id": 0},
    {"lembaga_id": True},
    {"guru_akun": "bukan-id"},
    {"oleh": "admin-x"},
    {"jumlah_anak": -1},
    {"jumlah_anak": True},
])
def test_catat_menolak_isian_tak_sah_tanpa_baris(basis_db, ubah):
    isian = {"aksi": "buat", "lembaga_id": 1, "guru_akun": ID_GURU,
             "oleh": ID_ADMIN_UJI, "jumlah_anak": 0, **ubah}
    with database.buka(basis_db) as kon:
        with pytest.raises(ValueError):
            J.catat(kon, **isian)
    with database.buka(basis_db) as kon:
        assert kon.execute("SELECT COUNT(*) FROM lembaga_jurnal").fetchone()[0] == 0


def test_terbaru_memberi_dua_puluh_aksi_terakhir_terbaru_dulu(basis_db):
    with database.buka(basis_db) as kon:
        for jumlah in range(25):
            J.catat(kon, aksi="tambah", lembaga_id=7, guru_akun=ID_GURU, oleh=ID_ADMIN_UJI, jumlah_anak=jumlah)
        J.catat(kon, aksi="buat", lembaga_id=8, guru_akun=ID_LAIN, oleh=ID_ADMIN_UJI, jumlah_anak=0)
    with database.buka(basis_db) as kon:
        baris = J.terbaru(kon, 7)
    assert len(baris) == J.BATAS_RIWAYAT == 20
    assert [b.jumlah_anak for b in baris] == list(range(24, 4, -1))


def test_hapus_keluarga_memseudonimkan_id_guru_di_jurnal(basis_db):
    with database.buka(basis_db) as kon:
        J.catat(kon, aksi="tambah", lembaga_id=1, guru_akun=ID_GURU, oleh=ID_ADMIN_UJI, jumlah_anak=0)
        J.catat(kon, aksi="buat", lembaga_id=1, guru_akun=ID_LAIN, oleh=ID_ADMIN_UJI, jumlah_anak=0)
    family_deletion._ubah_belajar(basis_db, "keluarga-target", ID_GURU, "keluarga_dihapus_uji")
    with database.buka(basis_db) as kon:
        guru = [r[0] for r in kon.execute("SELECT guru_akun FROM lembaga_jurnal ORDER BY id")]
    assert guru == ["keluarga_dihapus_uji", ID_LAIN]


def _lembaga_sintetis(basis_db):
    """Guru target memiliki lembaga 'Les Target' (berisi guru-anggota) dan menjadi anggota 'Les Lain'."""
    with database.buka(basis_db) as kon:
        milik = kon.execute("INSERT INTO lembaga (nama, pemilik) VALUES ('Les Target', 'guru-target')").lastrowid
        lain = kon.execute("INSERT INTO lembaga (nama, pemilik) VALUES ('Les Lain', 'guru-pemilik-lain')").lastrowid
        kon.execute("INSERT INTO anggota_lembaga (lembaga_id, guru) VALUES (?, 'guru-anggota')", (milik,))
        kon.execute("INSERT INTO anggota_lembaga (lembaga_id, guru) VALUES (?, 'guru-target')", (lain,))
        for nama in ("Anak Sintetis Satu", "Anak Sintetis Dua"):
            database.tambah_siswa(kon, nama, "P3", pemilik="guru-target")
    return milik, lain


def test_hapus_keluarga_menjurnal_bubarkan_dan_lepas_dengan_pseudonim(basis_db):
    milik, lain = _lembaga_sintetis(basis_db)
    family_deletion._ubah_belajar(basis_db, "guru-target", ID_GURU, "keluarga_dihapus_uji")
    with database.buka(basis_db) as kon:
        jurnal = [tuple(r) for r in kon.execute(
            "SELECT aksi, lembaga_id, guru_akun, oleh, jumlah_anak FROM lembaga_jurnal ORDER BY id")]
        sisa = [r[0] for r in kon.execute("SELECT id FROM lembaga ORDER BY id")]
    assert jurnal == [
        ("bubarkan", milik, "keluarga_dihapus_uji", family_deletion.OLEH_HAPUS_KELUARGA, 2),
        ("lepas", lain, "keluarga_dihapus_uji", family_deletion.OLEH_HAPUS_KELUARGA, 2),
    ]
    assert sisa == [lain]


def test_hapus_keluarga_tanpa_lembaga_tidak_menulis_jurnal(basis_db):
    with database.buka(basis_db) as kon:
        database.tambah_siswa(kon, "Anak Sintetis Tunggal", "P3", pemilik="guru-target")
    family_deletion._ubah_belajar(basis_db, "guru-target", ID_GURU, "keluarga_dihapus_uji")
    with database.buka(basis_db) as kon:
        assert kon.execute("SELECT COUNT(*) FROM lembaga_jurnal").fetchone()[0] == 0


def test_hapus_keluarga_gagal_tidak_meninggalkan_jurnal_atau_membubarkan(basis_db, monkeypatch):
    milik, lain = _lembaga_sintetis(basis_db)

    def gagal(*_a, **_k):
        raise sqlite3.OperationalError("uji: langkah sesudah jurnal gagal")

    monkeypatch.setattr(family_deletion, "_hapus_kontak", gagal)
    with pytest.raises(sqlite3.OperationalError):
        family_deletion._ubah_belajar(basis_db, "guru-target", ID_GURU, "keluarga_dihapus_uji")
    with database.buka(basis_db) as kon:
        assert kon.execute("SELECT COUNT(*) FROM lembaga_jurnal").fetchone()[0] == 0
        assert [r[0] for r in kon.execute("SELECT id FROM lembaga ORDER BY id")] == [milik, lain]


def test_matriks_retensi_menyebut_jurnal_lembaga():
    assert any("jurnal aksi lembaga" in uraian and aksi == "anonimkan"
               for uraian, aksi in family_deletion.MATRIS_RETENSI)


# --- aksi lewat HTTP -----------------------------------------------------------------------

def test_buat_lembaga_menulis_satu_baris_jurnal(data):
    _anak(data, "Anak Buat Satu", "pemilik-x")
    _anak(data, "Anak Buat Dua", "pemilik-x")
    kode, _, _ = _post_aksi(data, BUAT, _sah(data, BUAT, nama="Les Jurnal", pemilik="pemilik-x"))
    assert kode == 303
    with data.buka() as kon:
        lid = kon.execute("SELECT id FROM lembaga WHERE nama='Les Jurnal'").fetchone()[0]
    assert _jurnal(data) == [("buat", lid, _id("pemilik-x"), _id("Admin-C"), 2)]


def test_tambah_anggota_menulis_satu_baris_jurnal(siap):
    kode, _, _ = _post_aksi(siap, ANGGOTA, _sah(siap, ANGGOTA, lid=siap.satu, guru="guru-bebas"))
    assert kode == 303
    assert _jurnal(siap) == [("tambah", siap.satu, _id("guru-bebas"), _id("Admin-C"), 0)]


def test_lepas_anggota_menulis_jumlah_anak_yang_tetap(siap):
    _anak(siap, "Anak Lepas Satu", "guru-x1")
    _anak(siap, "Anak Lepas Dua", "guru-x1")
    kode, _, _ = _post_aksi(siap, LEPAS, _sah(siap, LEPAS, lid=siap.satu, guru="guru-x1"))
    assert kode == 303
    assert _jurnal(siap) == [("lepas", siap.satu, _id("guru-x1"), _id("Admin-C"), 2)]


def test_bubarkan_menulis_satu_baris_jurnal(siap):
    _anak(siap, "Anak Bubar Satu", "guru-x2")
    kode, _, _ = _post_aksi(siap, BUBARKAN, _sah(siap, BUBARKAN, lid=siap.dua))
    assert kode == 303
    assert _jurnal(siap) == [("bubarkan", siap.dua, _id("guru-x2"), _id("Admin-C"), 1)]


def test_ganti_koordinator_menulis_jumlah_anak_yang_dipindah(siap):
    _anak(siap, "Anak Pindah Satu", "pemilik-x")
    _anak(siap, "Anak Pindah Dua", "pemilik-x")
    kode, _, _ = _kirim_koordinator(siap, siap.satu, "guru-x1")
    assert kode == 303
    assert _jurnal(siap) == [("koordinator_ganti", siap.satu, _id("guru-x1"), _id("Admin-C"), 2)]


def test_penolakan_validasi_tidak_menulis_aksi_maupun_jurnal(siap):
    sebelum = _keadaan_lembaga(siap)
    kode_terikat, _, _ = _post_aksi(siap, ANGGOTA, _sah(siap, ANGGOTA, lid=siap.satu, guru="guru-x2"))
    kode_nama, _, _ = _post_aksi(siap, BUBARKAN, _sah(siap, BUBARKAN, lid=siap.dua, nama_konfirmasi="salah"))
    assert kode_terikat == 409
    assert kode_nama == 400
    assert _keadaan_lembaga(siap) == sebelum


@pytest.mark.parametrize("aksi", ["buat", "tambah", "lepas", "bubarkan", "koordinator"])
def test_galat_jurnal_membatalkan_seluruh_aksi(siap, monkeypatch, aksi):
    _anak(siap, "Anak Atomik Satu", "pemilik-x")
    _anak(siap, "Anak Atomik Dua", "guru-x1")
    sebelum = _keadaan_lembaga(siap)
    monkeypatch.setattr(J, "catat", _galat_catat)
    if aksi == "buat":
        kode, _, _ = _post_aksi(siap, BUAT, _sah(siap, BUAT, nama="Les Gagal", pemilik="guru-bebas"))
    elif aksi == "tambah":
        kode, _, _ = _post_aksi(siap, ANGGOTA, _sah(siap, ANGGOTA, lid=siap.satu, guru="guru-bebas"))
    elif aksi == "lepas":
        kode, _, _ = _post_aksi(siap, LEPAS, _sah(siap, LEPAS, lid=siap.satu, guru="guru-x1"))
    elif aksi == "bubarkan":
        kode, _, _ = _post_aksi(siap, BUBARKAN, _sah(siap, BUBARKAN, lid=siap.dua))
    else:
        kode, _, _ = _kirim_koordinator(siap, siap.satu, "guru-x1")
    assert kode == 503
    assert _keadaan_lembaga(siap) == sebelum


# --- tampilan riwayat ----------------------------------------------------------------------

def test_kartu_riwayat_kosong_sebelum_ada_aksi(siap):
    assert "Belum ada aksi tercatat." in _halaman(siap)


def test_kartu_riwayat_menampilkan_aksi_tanpa_nama_anak(siap):
    _anak(siap, "ANAK-RAHASIA-JURNAL", "guru-bebas")
    _post_aksi(siap, ANGGOTA, _sah(siap, ANGGOTA, lid=siap.satu, guru="guru-bebas"))
    isi = _halaman(siap)
    bagian = re.search(r"<summary>Riwayat aksi</summary>(.*?)</table>", isi, re.S)
    assert bagian is not None
    assert "Tambah anggota" in bagian.group(1)
    assert "guru-bebas" in bagian.group(1)
    assert "Admin-C" in bagian.group(1)
    assert "ANAK-RAHASIA-JURNAL" not in isi


def test_anonim_tidak_melihat_riwayat(siap):
    kode, isi, _ = _minta(siap, "/admin/lembaga")
    assert kode == 404
    assert "Riwayat aksi" not in isi
