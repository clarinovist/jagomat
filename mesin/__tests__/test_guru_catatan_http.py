"""Form catatan sesi guru lewat HTTP (D1): draf, kirim, validasi, kepemilikan, Mini, dan gerbang tugas.

Memakai fixture dan helper tes pertemuan (`test_guru_pertemuan_http`). Semua data sintetis; DB catatan sesi dan
DB jurnal pertemuan berada di tmp_path. Lihat `berkas_catatan` di sana: keduanya sudah diarahkan ke tmp_path.
"""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pytest

import admin_store
import auth
import database
import guru_catatan_dasar as catatan_dasar
import guru_catatan_ortu as ortu
import guru_pertemuan_aturan as aturan
import guru_pertemuan_http as gph
import guru_tugas_aturan as gta
import guru_tugas_buat as gtb
import guru_tugas_dasar as gtd
import guru_tautan_anak as tautan_anak
import guru_tugas_pertemuan as gtp
import jadwal_store as js
from cek_http_kit import AKUN_A, AKUN_B, server  # noqa: F401
from harian_kit import jam  # noqa: F401
from test_guru_tugas_http import berkas_tugas  # noqa: F401  (fixture guru-tugas.db sementara)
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


# --- D2a: bagian Tugas pertemuan N pada form Setelah sesi --------------------------------------

TOPIK_TUGAS = "geometri-datar"          # punya soal untuk P3 (tingkat anak sintetis), sama dengan tes tugas
TOPIK_BUKAN_P3 = "aritmatika-lanjut"    # hanya P5 dan P6
SANDI_ANAK_UJI = "sandi-anak-sintetis-123"
PESAN_TERKIRIM_UJI = "?pesan=terkirim"
PESAN_TERSIMPAN_UJI = "?pesan=tersimpan"
JUDUL_TUGAS_BELUM = "Tugas belum tersimpan"


@pytest.fixture()
def gerbang_tugas_menyala(monkeypatch, berkas_tugas):
    monkeypatch.setattr(gta, "GURU_TUGAS_AKTIF", True)
    return berkas_tugas


@pytest.fixture()
def privat_berakun(jadwal, monkeypatch):
    """Invarian F (anak masih ada) dibuat lolos untuk anak Private; order ledger tidak diubah (append-only).

    Sama seperti tes tugas HTTP: keadaan akun murid tidak dimodelkan di sini, hanya gerbang keberadaan anak.
    """
    monkeypatch.setattr(tautan_anak, "anak_masih_ada", lambda *_a, **_k: True)
    return jadwal["anak"]["beta"]


def _tenggat_tanggal(jadwal) -> str:
    """Tanggal WIB tenggat otomatis: sehari sebelum pertemuan ke-2 Private (dari jadwal, bukan tanggal tetap)."""
    with js.buka(admin_store.BAWAAN) as kon:
        mulai = kon.execute("SELECT mulai FROM jadwal_pertemuan WHERE order_id=? AND ke=2",
                            (jadwal["ord_beta"],)).fetchone()[0]
    return ((datetime.strptime(mulai, "%Y-%m-%dT%H:%M:%S") + timedelta(hours=7)) - timedelta(days=1)).date().isoformat()


def _minta_halaman_uji(server, pertemuan_id):
    return server.minta(_jalur(pertemuan_id), auth=AKUN_A)


def _form_tugas(isi, topik=TOPIK_TUGAS, aksi="kirim", kelompok=None):
    data = _form_catatan(isi, aksi=aksi, materi=MATERI, catatan=CATATAN, kelompok=kelompok)
    data["tugas_topik"] = topik
    return data


def _sesi_aktif_anak(siswa_id) -> list:
    kon = sqlite3.connect(Path(database.BAWAAN).resolve().as_uri() + "?mode=ro", uri=True)
    try:
        return [b[0] for b in kon.execute(
            "SELECT id FROM sesi WHERE siswa_id=? AND dibatalkan IS NULL", (siswa_id,)).fetchall()]
    finally:
        kon.close()


def test_bagian_tugas_tampil_untuk_privat_saat_gerbang_menyala(server, jadwal, gerbang_tugas_menyala, privat_berakun,
                                                              jam):
    _mulai_privat(jam)

    isi = _halaman(server, jadwal["privat_a1"])

    assert "Tugas pertemuan 1" in isi
    assert 'name="tugas_topik"' in isi
    assert "Tenggat otomatis" in isi
    assert f'value="{TOPIK_TUGAS}"' in isi


def test_bagian_tugas_tidak_tampil_untuk_mini_tanpa_anggota_tertaut(server, jadwal, gerbang_tugas_menyala, jam):
    isi = _halaman(server, jadwal["mini_a1"])

    assert 'name="tugas_topik"' not in isi


def test_kirim_dengan_tugas_membuat_sesi_tugas_dan_tautan(server, jadwal, gerbang_tugas_menyala, privat_berakun,
                                                         db_catatan, jam):
    _mulai_privat(jam)
    siswa = jadwal["anak"]["beta"]

    kode, _isi, tajuk = _kirim(server, jadwal["privat_a1"], _form_tugas(_halaman(server, jadwal["privat_a1"])))

    assert kode == 303
    assert tajuk["Location"] == _jalur(jadwal["privat_a1"]) + PESAN_TERKIRIM_UJI
    tugas_siswa = gtd.daftar_siswa(siswa)
    assert [(t["topik"], t["tenggat"]) for t in tugas_siswa] == [(TOPIK_TUGAS, _tenggat_tanggal(jadwal))]
    tautan = gtb.tautan_pertemuan(aturan.kunci_pertemuan(jadwal["ord_beta"], 1), jadwal["privat_a1_mulai"], siswa)
    assert tautan is not None and tautan["sesi_id"] == tugas_siswa[0]["sesi_id"]


def test_draf_dengan_tugas_tidak_membuat_tugas(server, jadwal, gerbang_tugas_menyala, privat_berakun, db_catatan,
                                              jam):
    _mulai_privat(jam)
    siswa = jadwal["anak"]["beta"]

    kode, _isi, tajuk = _kirim(server, jadwal["privat_a1"],
                               _form_tugas(_halaman(server, jadwal["privat_a1"]), aksi="draf"))

    assert kode == 303
    assert tajuk["Location"] == _jalur(jadwal["privat_a1"]) + PESAN_TERSIMPAN_UJI
    assert gtd.daftar_siswa(siswa) == []
    assert _sesi_aktif_anak(siswa) == []


def test_topik_di_luar_tingkat_anak_400_tanpa_tulis(server, jadwal, gerbang_tugas_menyala, privat_berakun, db_catatan,
                                                    jam):
    _mulai_privat(jam)
    siswa = jadwal["anak"]["beta"]

    kode, _isi, _ = _kirim(server, jadwal["privat_a1"],
                           _form_tugas(_halaman(server, jadwal["privat_a1"]), topik=TOPIK_BUKAN_P3))

    assert kode == 400
    assert not db_catatan.exists()
    assert gtd.daftar_siswa(siswa) == []


def test_tugas_untuk_mini_tanpa_anggota_tertaut_400_tanpa_tulis(server, jadwal, gerbang_tugas_menyala, db_catatan,
                                                               jam):
    _mulai_privat(jam)
    isi = _halaman(server, jadwal["mini_a1"])

    kode, _isi, _ = _kirim(server, jadwal["mini_a1"], _form_tugas(isi, kelompok=KELOMPOK), akun=AKUN_A)

    assert kode == 400
    assert not db_catatan.exists()
    # kontrol: form Mini yang sama tanpa tugas_topik diterima, jadi 400 di atas karena kunci tugas
    kode, _isi, _ = _kirim(server, jadwal["mini_a1"], _form_catatan(isi, aksi="kirim", kelompok=KELOMPOK),
                           akun=AKUN_A)
    assert kode == 303


def test_kirim_ulang_dengan_tugas_tidak_membuat_sesi_kedua(server, jadwal, gerbang_tugas_menyala, privat_berakun,
                                                          db_catatan, jam):
    _mulai_privat(jam)
    siswa = jadwal["anak"]["beta"]
    isi = _halaman(server, jadwal["privat_a1"])
    _kirim(server, jadwal["privat_a1"], _form_tugas(isi))
    sesi_sebelum = _sesi_aktif_anak(siswa)

    kode, _isi, _tajuk = _kirim(server, jadwal["privat_a1"], _form_tugas(isi))

    assert kode == 303
    assert _sesi_aktif_anak(siswa) == sesi_sebelum
    assert len(gtd.daftar_siswa(siswa)) == 1


def test_gagal_tautan_503_dan_catatan_tetap_tersimpan_sesi_dibatalkan(server, jadwal, gerbang_tugas_menyala,
                                                                     privat_berakun, db_catatan, jam, monkeypatch):
    _mulai_privat(jam)
    siswa = jadwal["anak"]["beta"]

    def _gagal(*_args, **_kwargs):
        raise catatan_dasar.GalatCatatanSesi("Catatan sesi guru tidak bisa ditulis.")
    monkeypatch.setattr(gtp, "tautkan", _gagal)

    kode, isi, _ = _kirim(server, jadwal["privat_a1"], _form_tugas(_halaman(server, jadwal["privat_a1"])))

    assert kode == 503
    assert JUDUL_TUGAS_BELUM in isi
    assert [status for _s, status, _c, _k in _baris(db_catatan)] == ["terkirim"]
    assert _sesi_aktif_anak(siswa) == []


def test_tenggat_sudah_lewat_tampil_catatan_tanpa_pilihan_tugas(server, jadwal, gerbang_tugas_menyala, privat_berakun,
                                                              jam):
    """Tenggat otomatis pertemuan 1 (sehari sebelum pertemuan 2) sudah lewat: halaman tetap tampil, tanpa pilihan."""
    jam.nilai = "2026-11-28T03:00:00"  # 28 Nov pukul 10.00 WIB, masih dalam jendela pencatatan

    kode, isi, _ = _minta_halaman_uji(server, jadwal["privat_a1"])

    assert kode == 200
    assert "sudah lewat" in isi
    assert 'name="tugas_topik"' not in isi
    assert _tenggat_tanggal(jadwal) == "2026-11-27"


# --- tugas Mini Class: satu tugas untuk semua anggota, sesi per anak (keputusan Pemilik O4) ------------------

@pytest.fixture()
def mini_berakun(jadwal, monkeypatch):
    """Invarian F dibuat lolos untuk semua anak; Mini Alfa diberi empat anggota tambahan (lima anak)."""
    monkeypatch.setattr(tautan_anak, "anak_masih_ada", lambda *_a, **_k: True)


def _siswa_mini_a(server, jadwal) -> list:
    with js.buka(admin_store.BAWAAN) as kon:
        return [int(b[0]) for b in kon.execute(
            "SELECT o.siswa_id FROM jadwal_penempatan p JOIN kelas_order o ON o.id=p.order_id WHERE p.kelompok_id=? "
            "ORDER BY o.siswa_id", (jadwal["kid_a"],)).fetchall()]


def test_bagian_tugas_tampil_untuk_mini_dengan_anggota_tertaut(server, jadwal, gerbang_tugas_menyala, mini_berakun,
                                                               jam):
    isi = _halaman(server, jadwal["mini_a1"])

    assert "Tugas pertemuan 1" in isi
    assert 'name="tugas_topik"' in isi and f'value="{TOPIK_TUGAS}"' in isi


def test_kirim_mini_membuat_satu_sesi_tugas_per_anggota(server, jadwal, gerbang_tugas_menyala, mini_berakun,
                                                        db_catatan, jam):
    _tambah_empat_anak(server, jadwal)
    anggota = _siswa_mini_a(server, jadwal)
    isi = _halaman(server, jadwal["mini_a1"])

    kode, _isi, _ = _kirim(server, jadwal["mini_a1"], _form_tugas(isi, kelompok=KELOMPOK))

    assert kode == 303
    kunci = aturan.kunci_pertemuan(jadwal["kid_a"], 1)
    sesi = set()
    for siswa in anggota:
        tugas_anak = gtd.daftar_siswa(siswa)
        assert [t["topik"] for t in tugas_anak] == [TOPIK_TUGAS]
        tautan = gtb.tautan_pertemuan(kunci, jadwal["mini_a1_mulai"], siswa)
        assert tautan is not None and tautan["sesi_id"] == tugas_anak[0]["sesi_id"]
        assert _sesi_aktif_anak(siswa) == [tautan["sesi_id"]]
        sesi.add(tautan["sesi_id"])
    assert len(sesi) == len(anggota) == 5
    halaman_lagi = _halaman(server, jadwal["mini_a1"])
    assert "sudah dibuat untuk semua anak di kelompok ini" in halaman_lagi


def test_kirim_ulang_mini_hanya_membuat_untuk_anak_yang_belum(server, jadwal, gerbang_tugas_menyala, mini_berakun,
                                                             db_catatan, jam, monkeypatch):
    _tambah_empat_anak(server, jadwal)
    anggota = _siswa_mini_a(server, jadwal)
    isi = _halaman(server, jadwal["mini_a1"])
    asli = gtb.buat_untuk_pertemuan
    gagal_untuk = anggota[2]

    def _gagal_satu(guru, siswa, *args, **kwargs):
        if siswa == gagal_untuk:
            raise gtb.GalatBuat(gtb.KODE_SIMPAN)
        return asli(guru, siswa, *args, **kwargs)

    monkeypatch.setattr(gtb, "buat_untuk_pertemuan", _gagal_satu)
    kode, _isi, _ = _kirim(server, jadwal["mini_a1"], _form_tugas(isi, kelompok=KELOMPOK))
    assert kode == 503
    sudah = {s for s in anggota if gtd.daftar_siswa(s)}
    assert gagal_untuk not in sudah  # anak yang sudah dibuat sebelum galat (bergantung urutan form) tetap bertugas

    monkeypatch.setattr(gtb, "buat_untuk_pertemuan", asli)
    pid = jadwal["mini_a1"]
    assert "Edit laporan" in _halaman(server, pid)
    kode_edit, edit, _ = server.minta(_jalur(pid) + "?edit=1", auth=AKUN_A)
    assert kode_edit == 200
    kode, _isi, _ = _kirim(server, pid, _form_tugas(edit, kelompok=KELOMPOK))
    assert kode == 303
    for siswa in anggota:
        assert len(gtd.daftar_siswa(siswa)) == 1 and len(_sesi_aktif_anak(siswa)) == 1


def test_mini_batas_aktif_satu_anak_penuh_tanpa_tulis_untuk_siapa_pun(server, jadwal, gerbang_tugas_menyala,
                                                                     mini_berakun, db_catatan, jam, monkeypatch):
    _tambah_empat_anak(server, jadwal)
    anggota = _siswa_mini_a(server, jadwal)
    isi = _halaman(server, jadwal["mini_a1"])
    asli = gtb.cek_batas
    panggilan = []

    def _penuh(guru, siswa, *args, **kwargs):
        """Anak pertama yang diperiksa lolos, anak berikutnya penuh: tanpa pra-periksa, anak pertama sudah ditulis."""
        panggilan.append(siswa)
        if len(panggilan) > 1:
            raise gtb.GalatBuat(gtb.KODE_BATAS)
        return asli(guru, siswa, *args, **kwargs)

    monkeypatch.setattr(gtb, "cek_batas", _penuh)
    kode, _isi, _ = _kirim(server, jadwal["mini_a1"], _form_tugas(isi, kelompok=KELOMPOK))

    assert kode == 503
    for siswa in anggota:
        assert gtd.daftar_siswa(siswa) == [] and _sesi_aktif_anak(siswa) == []
