"""Form catatan sesi guru lewat HTTP (D1): draf, kirim, validasi, kepemilikan, Mini, dan gerbang tugas.

Memakai fixture dan helper tes pertemuan (`test_guru_pertemuan_http`). Semua data sintetis; DB catatan sesi dan
DB jurnal pertemuan berada di tmp_path. Lihat `berkas_catatan` di sana: keduanya sudah diarahkan ke tmp_path.
"""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import pytest

import guru_catatan_dasar as catatan_dasar
import guru_catatan_ortu as ortu
import guru_pertemuan_aturan as aturan
import guru_pertemuan_http as gph
from cek_http_kit import AKUN_A, AKUN_B, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_guru_pertemuan_http import (  # noqa: F401  (fixture dan helper dari tes pertemuan)
    KINI_AWAL,
    POLA_HANDLE,
    POLA_ID_MENTAH,
    TOPIK,
    _form_dari_halaman,
    _halaman,
    _jalur,
    _kirim,
    _principal,
    _tambah_empat_anak,
    _terkini_mini_a1,
    _token_sah,
    berkas_catatan,
    jadwal,
)

MATERI = "Membandingkan bilangan 4 angka"
CATATAN = "Sudah bisa membandingkan dengan melihat ribuan dulu."
KELOMPOK = "Materi kelompok: nilai tempat ribuan."
TEKS_DRAF = "Draf, belum terkirim ke orang tua"
TEKS_TERKIRIM = "Sudah terkirim ke orang tua"
TEKS_TERKIRIM_PESAN = "Catatan terkirim ke orang tua."
MULAI_PRIVAT = "2026-11-26T05:00:00"
PESAN_TOLAK_UBAH = "hanya boleh ditambah"


@pytest.fixture()
def db_catatan(berkas_catatan):
    """Berkas DB catatan sesi (belum ada sampai tulis pertama)."""
    return Path(os.environ[catatan_dasar.ENV_DB])


def _form_catatan(isi, aksi="kirim", materi=MATERI, catatan=CATATAN, kelompok=None):
    """Isian seperti peramban: isian dasar lalu tombol aksi, materi, dan catatan per anak (dan kelompok bila ada)."""
    data = _form_dari_halaman(isi)
    data["aksi"] = aksi
    data["materi"] = materi
    for handle in sorted(set(POLA_HANDLE.findall(isi))):
        data["catatan_" + handle] = catatan
    if kelompok is not None:
        data["catatan_kelompok"] = kelompok
    return data


def _baris(db_catatan):
    """Semua baris catatan (siswa_id, status, catatan, kelompok) dibaca mode ro; tanpa membuat berkas."""
    kon = sqlite3.connect(db_catatan.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        return kon.execute("SELECT siswa_id, status, catatan_anak_ortu, catatan_kelompok FROM catatan_sesi "
                           "ORDER BY id").fetchall()
    finally:
        kon.close()


def _jurnal_ada(berkas_catatan_pertemuan) -> bool:
    return Path(berkas_catatan_pertemuan).exists()


def _handle_anak(kid, ord_anak, akun=AKUN_A, ke=1):
    return gph.handle_anak(_principal(akun), aturan.kunci_pertemuan(kid, ke), ord_anak)


def _mulai_privat(jam_uji, mulai=MULAI_PRIVAT):
    """Jam uji setelah pertemuan privat mulai (25 Nov) dan sebelum jendela 7 hari tutup."""
    jam_uji.nilai = mulai


# --- GET: bentuk form ---------------------------------------------------------------------------

def test_form_memuat_materi_catatan_per_anak_dan_tombol_draf_lebih_dulu(server, jadwal):
    isi = _halaman(server, jadwal["mini_a1"])

    assert 'name="materi"' in isi
    for handle in set(POLA_HANDLE.findall(isi)):
        assert f'name="catatan_{handle}"' in isi
    assert "Simpan draf" in isi and "Simpan dan kirim" in isi
    assert isi.index('value="draf"') < isi.index('value="kirim"')
    assert POLA_ID_MENTAH.search(isi) is None


def test_gerbang_tugas_mati_tanpa_bagian_tugas_dan_kunci_tugas_ditolak(server, jadwal, db_catatan):
    isi = _halaman(server, jadwal["mini_a1"])
    data = _form_catatan(isi, kelompok=KELOMPOK)  # form Mini lengkap: hanya kunci tugas yang janggal
    data["tugas_topik"] = TOPIK

    kode, _isi, _t = _kirim(server, jadwal["mini_a1"], data)

    assert "Tugas pertemuan" not in isi
    assert kode == 400
    assert not db_catatan.exists()


# --- POST: draf dan kirim -----------------------------------------------------------------------

def test_draf_disimpan_sebagai_draf_dan_tidak_tampil_ke_orang_tua(server, jadwal, db_catatan):
    isi = _halaman(server, jadwal["mini_a1"])

    kode, _isi, tajuk = _kirim(server, jadwal["mini_a1"], _form_catatan(isi, aksi="draf", kelompok=KELOMPOK))

    assert kode == 303
    assert tajuk["Location"] == _jalur(jadwal["mini_a1"]) + "?pesan=tersimpan"
    assert [status for _s, status, _c, _k in _baris(db_catatan)] == ["draf"]
    assert ortu.catatan_terakhir(jadwal["anak"]["alfa"]) is None


def test_kirim_menyimpan_terkirim_dan_halaman_guru_menampilkan_status_serta_isi(server, jadwal, db_catatan):
    isi = _halaman(server, jadwal["mini_a1"])

    kode, _isi, tajuk = _kirim(server, jadwal["mini_a1"], _form_catatan(isi, aksi="kirim", kelompok=KELOMPOK))

    assert kode == 303
    assert tajuk["Location"] == _jalur(jadwal["mini_a1"]) + "?pesan=terkirim"
    assert [status for _s, status, _c, _k in _baris(db_catatan)] == ["terkirim"]
    halaman = _halaman(server, jadwal["mini_a1"])
    assert TEKS_TERKIRIM in halaman
    assert CATATAN in halaman
    assert ortu.catatan_terakhir(jadwal["anak"]["alfa"])["catatan"] == CATATAN


def test_kirim_tanpa_catatan_anak_ditolak_400_tanpa_tulis_di_kedua_berkas(server, jadwal, berkas_catatan, db_catatan):
    isi = _halaman(server, jadwal["mini_a1"])
    data = _form_catatan(isi, aksi="kirim", catatan="", kelompok=KELOMPOK)

    kode, _isi, _t = _kirim(server, jadwal["mini_a1"], data)

    assert kode == 400
    assert not db_catatan.exists()
    assert not _jurnal_ada(berkas_catatan)


def test_kirim_tanpa_materi_ditolak_400_tanpa_tulis(server, jadwal, berkas_catatan, db_catatan):
    isi = _halaman(server, jadwal["mini_a1"])

    kode, _isi, _t = _kirim(server, jadwal["mini_a1"], _form_catatan(isi, aksi="kirim", materi="  ", kelompok=KELOMPOK))

    assert kode == 400
    assert not db_catatan.exists()
    assert not _jurnal_ada(berkas_catatan)


def test_materi_enam_baris_ditolak_400(server, jadwal, db_catatan):
    isi = _halaman(server, jadwal["mini_a1"])
    materi = "\n".join(f"materi {nomor}" for nomor in range(6))

    kode, _isi, _t = _kirim(server, jadwal["mini_a1"],
                            _form_catatan(isi, aksi="draf", materi=materi, kelompok=KELOMPOK))

    assert kode == 400
    assert not db_catatan.exists()


def test_catatan_1001_karakter_ditolak_400(server, jadwal, db_catatan):
    isi = _halaman(server, jadwal["mini_a1"])

    kode, _isi, _t = _kirim(server, jadwal["mini_a1"],
                            _form_catatan(isi, aksi="draf", catatan="x" * 1001, kelompok=KELOMPOK))

    assert kode == 400
    assert not db_catatan.exists()


def test_karakter_nol_di_catatan_ditolak_400(server, jadwal, db_catatan):
    isi = _halaman(server, jadwal["mini_a1"])

    kode, _isi, _t = _kirim(server, jadwal["mini_a1"],
                            _form_catatan(isi, aksi="draf", catatan="ada\x00nol", kelompok=KELOMPOK))

    assert kode == 400
    assert not db_catatan.exists()


def test_aksi_asing_ditolak_400(server, jadwal, db_catatan):
    isi = _halaman(server, jadwal["mini_a1"])

    kode, _isi, _t = _kirim(server, jadwal["mini_a1"], _form_catatan(isi, aksi="hapus", kelompok=KELOMPOK))

    assert kode == 400
    assert not db_catatan.exists()


def test_catatan_tanpa_aksi_ditolak_400(server, jadwal, db_catatan):
    isi = _halaman(server, jadwal["mini_a1"])
    data = _form_catatan(isi, kelompok=KELOMPOK)
    del data["aksi"]

    kode, _isi, _t = _kirim(server, jadwal["mini_a1"], data)

    assert kode == 400
    assert not db_catatan.exists()


def test_aksi_tanpa_materi_ditolak_400(server, jadwal, db_catatan):
    isi = _halaman(server, jadwal["mini_a1"])
    data = _form_catatan(isi, aksi="draf", kelompok=KELOMPOK)
    del data["materi"]

    kode, _isi, _t = _kirim(server, jadwal["mini_a1"], data)

    assert kode == 400
    assert not db_catatan.exists()


def test_post_tanpa_aksi_seperti_sebelumnya_tidak_membuat_berkas_catatan(server, jadwal, db_catatan):
    isi = _halaman(server, jadwal["mini_a1"])

    kode, _isi, tajuk = _kirim(server, jadwal["mini_a1"], _form_dari_halaman(isi, status="hadir"))

    assert kode == 303
    assert tajuk["Location"].endswith("?pesan=tersimpan")
    assert not db_catatan.exists()


def test_kirim_ulang_identik_tidak_menambah_baris_catatan(server, jadwal, db_catatan):
    isi = _halaman(server, jadwal["mini_a1"])
    data = _form_catatan(isi, aksi="kirim", kelompok=KELOMPOK)
    _kirim(server, jadwal["mini_a1"], data)
    jumlah = len(_baris(db_catatan))

    kode, _isi, _t = _kirim(server, jadwal["mini_a1"], data)

    assert kode == 303
    assert len(_baris(db_catatan)) == jumlah == 1


def test_kunci_catatan_anak_asing_ditolak_400(server, jadwal, db_catatan):
    isi = _halaman(server, jadwal["mini_a1"])
    data = _form_catatan(isi, aksi="draf", kelompok=KELOMPOK)
    data["catatan_0000000000000000"] = "asing"

    kode, _isi, _t = _kirim(server, jadwal["mini_a1"], data)

    assert kode == 400
    assert not db_catatan.exists()


# --- Mini: satu kalimat per anak, materi kelompok bersama ---------------------------------------

def test_mini_lima_anak_mendapat_kalimat_sendiri_dan_orang_tua_hanya_melihat_miliknya(
        server, jadwal, db_catatan):
    _tambah_empat_anak(server, jadwal)
    isi = _halaman(server, jadwal["mini_a1"])
    handle = sorted(set(POLA_HANDLE.findall(isi)))
    assert len(handle) == 5
    data = _form_catatan(isi, aksi="kirim", kelompok=KELOMPOK)
    for nomor, satu in enumerate(handle):
        data["catatan_" + satu] = f"Kalimat anak {nomor}"

    kode, _isi, _t = _kirim(server, jadwal["mini_a1"], data)

    assert kode == 303
    assert len(_baris(db_catatan)) == 5
    handle_alfa = _handle_anak(jadwal["kid_a"], jadwal["ord_alfa"])
    kalimat_alfa = data["catatan_" + handle_alfa]
    hasil = ortu.catatan_terakhir(jadwal["anak"]["alfa"])
    assert hasil["catatan"] == kalimat_alfa
    assert hasil["catatan_kelompok"] == KELOMPOK
    kalimat_lain = [nilai for kunci, nilai in data.items()
                    if kunci.startswith("catatan_") and kunci != "catatan_kelompok" and nilai != kalimat_alfa]
    assert kalimat_lain and not any(kalimat in str(hasil) for kalimat in kalimat_lain)


# --- Privat: catatan kelompok tidak berlaku ----------------------------------------------------

def test_privat_kirim_tanpa_catatan_kelompok_diterima_dan_dengan_catatan_kelompok_ditolak(
        server, jadwal, db_catatan, jam):
    _mulai_privat(jam)
    isi = _halaman(server, jadwal["privat_a1"])

    kode_tolak, _i, _t = _kirim(server, jadwal["privat_a1"], _form_catatan(isi, aksi="draf", kelompok="ada"))
    kode_ok, _i2, _t2 = _kirim(server, jadwal["privat_a1"], _form_catatan(isi, aksi="kirim"))

    assert kode_tolak == 400
    assert kode_ok == 303
    assert [status for _s, status, _c, _k in _baris(db_catatan)] == ["terkirim"]


# --- kepemilikan dan galat ----------------------------------------------------------------------

def test_pengampu_lain_tidak_bisa_kirim_catatan_404_tanpa_tulis(server, jadwal, db_catatan):
    data = {"token": _token_sah(jadwal["mini_a1"], AKUN_B), "topik": TOPIK, "aksi": "kirim",
            "materi": MATERI, "catatan_0000000000000000": CATATAN}

    kode, _isi, _t = _kirim(server, jadwal["mini_a1"], data, akun=AKUN_B)

    assert kode == 404
    assert not db_catatan.exists()


def test_galat_tulis_catatan_503_dan_kehadiran_tetap_tersimpan(server, jadwal, berkas_catatan, monkeypatch, tmp_path):
    monkeypatch.setenv(catatan_dasar.ENV_DB, str(tmp_path / "tidak-ada" / "guru-catatan.db"))
    isi = _halaman(server, jadwal["mini_a1"])

    kode, _isi, _t = _kirim(server, jadwal["mini_a1"], _form_catatan(isi, aksi="kirim", kelompok=KELOMPOK))

    assert kode == 503
    assert berkas_catatan.exists()
    assert _terkini_mini_a1(jadwal)["topik"] == TOPIK


def test_pesan_terkirim_hanya_dari_kode_tetap(server, jadwal, db_catatan):
    isi = _halaman(server, jadwal["mini_a1"])
    _kirim(server, jadwal["mini_a1"], _form_catatan(isi, aksi="kirim", kelompok=KELOMPOK))

    _kode, isi_ok, _t = server.minta(_jalur(jadwal["mini_a1"]) + "?pesan=terkirim", auth=AKUN_A)
    _kode2, isi_lain, _t2 = server.minta(_jalur(jadwal["mini_a1"]) + "?pesan=bebas", auth=AKUN_A)

    assert TEKS_TERKIRIM_PESAN in isi_ok
    assert TEKS_TERKIRIM_PESAN not in isi_lain


def test_catatan_berisi_markup_di_escape_saat_ditampilkan(server, jadwal, db_catatan):
    isi = _halaman(server, jadwal["mini_a1"])
    _kirim(server, jadwal["mini_a1"],
           _form_catatan(isi, aksi="draf", catatan="<script>alert(1)</script>", kelompok=KELOMPOK))

    halaman = _halaman(server, jadwal["mini_a1"])

    assert "&lt;script&gt;" in halaman
    assert "<script>alert(1)</script>" not in halaman
