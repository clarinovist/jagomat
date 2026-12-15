"""Sakelar fitur dalam SATU form: satu sandi, satu tombol simpan, semua perubahan atomik (KP-36, P9-5).

Data SINTETIS. DB sakelar diarahkan ke tmp_path; kiriman dibangun dari HTML yang benar-benar dirender
(round trip), sehingga centang yang dikirim sama persis dengan yang dilihat admin.
"""
from __future__ import annotations

import re
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_http  # noqa: E402
import admin_security  # noqa: E402
import admin_sakelar_pages as sak  # noqa: E402
import admin_store  # noqa: E402
import auth  # noqa: E402
import feature_switch as fs  # noqa: E402
import pengaturan_les as pl  # noqa: E402
import pesanan_rekening  # noqa: E402
import sakelar_registry  # noqa: E402
from admin_transfer_kit import (  # noqa: E402
    LINTAS_SITUS, TAK_ADA, login_admin, minta_admin,
)
from cek_http_kit import AKUN_ADMIN, SANDI_ADMIN  # noqa: E402
from pesanan_transfer_http_kit import (  # noqa: E402,F401
    isi_rekening, jam, keluarga, minta_mentah, server, tertutup,
)

SAKELAR = "/admin/sakelar"
KALIMAT, DAFTAR_GURU = "OSN_BANK_KALIMAT", "DAFTAR_GURU"
TRANSFER = "PESANAN_TRANSFER_AKTIF"
FUNNEL = "FUNNEL_AKTIF"
LES_BOOL = "honor_guru_aktif"
SANDI_SALAH = "sandi-salah-sintetis"
POLA_FORM = re.compile(r'<form id="form-sakelar"[^>]*>(.*?)</form>', re.S)
POLA_HIDDEN = re.compile(r'<input type="hidden" name="(\w+)" value="([^"]*)"')
POLA_CENTANG = re.compile(r'<input type="checkbox" name="(\w+)" value="1"( checked)?')


@pytest.fixture(autouse=True)
def _db_sakelar_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv(fs.ENV_BERKAS_DB, str(tmp_path / "sakelar.db"))
    for nama in fs.NAMA_SAKELAR:
        monkeypatch.delenv(nama, raising=False)
    fs.bersihkan_cache()
    yield
    fs.bersihkan_cache()


@pytest.fixture()
def admin(tertutup):
    return login_admin(tertutup)


def _db() -> Path:
    return Path(fs._path_db(None))


def _audit() -> list:
    """Baris riwayat sakelar fitur; kosong bila berkas belum ada."""
    if not _db().exists():
        return []
    with sqlite3.connect(_db()) as kon:
        kon.row_factory = sqlite3.Row
        return [dict(r) for r in kon.execute("SELECT nama, baru FROM audit_sakelar ORDER BY id")]


def _baris_les() -> int:
    """Jumlah baris riwayat Pengaturan les (append-only); tabel belum ada = 0."""
    if not pl._path().exists():
        return 0
    with sqlite3.connect(pl._path()) as kon:
        ada = kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (pl.TABEL,)).fetchone()
        return 0 if ada is None else int(kon.execute("SELECT COUNT(*) FROM pengaturan_les").fetchone()[0])


def _keadaan(nama: str) -> bool:
    return next(s for s in fs.daftar(seed=sakelar_registry.seed_env()) if s.nama == nama).aktif


def _form(isi: str):
    """(hidden, centang) dari form tunggal: hidden = csrf/tinjauan; centang = {nama: dicentang}."""
    cocok = POLA_FORM.search(isi)
    assert cocok is not None, "form tunggal #form-sakelar tidak dirender"
    tubuh = cocok.group(1)
    centang = {nama: bool(ada) for nama, ada in POLA_CENTANG.findall(tubuh)}
    return dict(POLA_HIDDEN.findall(tubuh)), centang


def _kirim(server_, cookie, ubah=None, *, sandi=SANDI_ADMIN, ganti=None, hapus=(), tambah=None, headers=None):
    """Render halaman, baca centang yang benar-benar ada di form, ubah sesuai `ubah`, lalu POST."""
    _kode, isi, _t = minta_admin(server_, SAKELAR, cookie)
    hidden, centang = _form(isi)
    akhir = {nama: (ubah or {}).get(nama, aktif) for nama, aktif in centang.items()}
    data = {**hidden, "reauth": sandi, **{nama: "1" for nama, nyala in akhir.items() if nyala}}
    data.update(tambah or {})
    data.update(ganti or {})
    for kunci in hapus:
        data.pop(kunci, None)
    return minta_mentah(server_, SAKELAR, None, data, {"Cookie": "osn_sesi=" + cookie, **(headers or {})})


# --- tampilan: satu form, satu sandi, satu tombol --------------------------------------

def test_halaman_memuat_tepat_satu_form_dengan_satu_sandi_dan_satu_tombol(tertutup, admin):
    isi = minta_admin(tertutup, SAKELAR, admin)[1]
    assert len(re.findall(r'<form[^>]*action="/admin/sakelar"', isi)) == 1
    tubuh = POLA_FORM.search(isi).group(1)
    assert tubuh.count('name="reauth"') == 1
    assert tubuh.count(">Simpan perubahan</button>") == 1
    assert 'name="aksi"' not in tubuh


def test_centang_mencakup_semua_sakelar_fitur_kecuali_prasyarat_belum_dan_semua_les(tertutup, admin):
    isi = minta_admin(tertutup, SAKELAR, admin)[1]
    _hidden, centang = _form(isi)
    assert set(fs.NAMA_SAKELAR) - {TRANSFER} <= set(centang)
    assert set(sak.KUNCI_LES) <= set(centang)
    assert centang[KALIMAT] == _keadaan(KALIMAT)


def test_sakelar_hidup_dicentang_dan_akibat_mati_ada_di_data_attribute(tertutup, admin, monkeypatch):
    monkeypatch.setenv(KALIMAT, "1")
    isi = minta_admin(tertutup, SAKELAR, admin)[1]
    assert re.search(r'name="%s" value="1" checked data-akibat="' % KALIMAT, isi)


def test_prasyarat_transfer_belum_terpenuhi_tidak_dirender_sebagai_centang(tertutup, admin):
    isi = minta_admin(tertutup, SAKELAR, admin)[1]
    _hidden, centang = _form(isi)
    assert TRANSFER not in centang
    assert "disabled" in isi


# --- round trip dan perubahan ----------------------------------------------------------

def test_kirim_tanpa_perubahan_tidak_menulis_apa_pun(tertutup, admin):
    kode, _isi, tajuk = _kirim(tertutup, admin)
    assert (kode, tajuk["Location"]) == (303, sak.RUTE + "?hasil=tetap")
    assert _audit() == []


def test_dua_sakelar_di_dua_area_satu_submit_keduanya_berubah_dan_dua_baris_riwayat(tertutup, admin):
    kode, _isi, tajuk = _kirim(tertutup, admin, {KALIMAT: True, DAFTAR_GURU: True})
    assert (kode, tajuk["Location"]) == (303, sak.RUTE + "?hasil=tersimpan")
    assert _keadaan(KALIMAT) and _keadaan(DAFTAR_GURU)
    audit = _audit()
    assert [(a["nama"], a["baru"]) for a in audit] == [(KALIMAT, 1), (DAFTAR_GURU, 1)]


def test_sakelar_fitur_dan_les_satu_submit_satu_baris_riwayat_masing_masing(tertutup, admin):
    les_awal = pl.semua()
    kode, _isi, _tajuk = _kirim(tertutup, admin, {KALIMAT: True, LES_BOOL: not les_awal[LES_BOOL]})
    assert kode == 303
    assert [(a["nama"], a["baru"]) for a in _audit()] == [(KALIMAT, 1)]
    assert pl.semua()[LES_BOOL] is (not les_awal[LES_BOOL])
    assert _baris_les() == 1


def test_mematikan_sakelar_hidup_tercatat_sebagai_satu_baris_riwayat(tertutup, admin, monkeypatch):
    monkeypatch.setenv(KALIMAT, "1")
    kode, _isi, _tajuk = _kirim(tertutup, admin, {KALIMAT: False})
    assert kode == 303
    assert [(a["nama"], a["baru"]) for a in _audit()] == [(KALIMAT, 0)]


def test_semua_centang_dikirim_sekaligus_tidak_kena_batas_field(tertutup, admin):
    # Semua centang yang dirender + TRANSFER (prasyarat belum) = seluruh sakelar; tiga field lain = token dan sandi.
    kode, _isi, _tajuk = _kirim(tertutup, admin, {nama: True for nama in sak.URUTAN}, tambah={TRANSFER: "1"})
    assert kode == 409  # bukan 400: batas field tidak terlampaui, prasyarat transfer yang menolak
    assert _audit() == []


# --- atomik: nol perubahan saat ditolak -----------------------------------------------

def test_sandi_salah_nol_perubahan_pada_semua_sakelar(tertutup, admin):
    kode, _isi, _tajuk = _kirim(tertutup, admin, {KALIMAT: True, DAFTAR_GURU: True}, sandi=SANDI_SALAH)
    assert kode == 403
    assert _audit() == []
    assert not _keadaan(KALIMAT) and not _keadaan(DAFTAR_GURU)


@pytest.mark.parametrize("ganti,hapus", [
    ({"csrf": "token-salah"}, ()), ({}, ("csrf",)),
    ({"tinjauan": "tidak.sah"}, ()), ({}, ("tinjauan",)), ({"tinjauan": ""}, ()),
    ({"reauth": SANDI_SALAH}, ()), ({}, ("reauth",)),
], ids=["csrf_salah", "tanpa_csrf", "tinjauan_palsu", "tanpa_tinjauan", "tinjauan_kosong",
        "reauth_salah", "tanpa_reauth"])
def test_token_atau_sandi_cacat_403_nol_perubahan(tertutup, admin, ganti, hapus):
    kode, _isi, _tajuk = _kirim(tertutup, admin, {KALIMAT: True, DAFTAR_GURU: True}, ganti=ganti, hapus=hapus)
    assert kode == 403
    assert _audit() == []
    assert not _keadaan(KALIMAT) and not _keadaan(DAFTAR_GURU)


def test_prasyarat_transfer_belum_terpenuhi_menolak_seluruh_kiriman(tertutup, admin):
    kode, _isi, _tajuk = _kirim(tertutup, admin, {KALIMAT: True}, tambah={TRANSFER: "1"})
    assert kode == 409
    assert _audit() == []
    assert not _keadaan(KALIMAT) and not _keadaan(TRANSFER)


def test_field_asing_ditolak_400_tanpa_efek(tertutup, admin):
    kode, _isi, _tajuk = _kirim(tertutup, admin, {KALIMAT: True}, tambah={"FUNNEL_AKTIF_X": "1"})
    assert kode == 400
    assert _audit() == []


def test_nilai_centang_selain_satu_ditolak_400(tertutup, admin):
    kode, _isi, _tajuk = _kirim(tertutup, admin, {KALIMAT: True}, tambah={DAFTAR_GURU: "0"})
    assert kode == 400
    assert _audit() == []


def test_revisi_berubah_sejak_halaman_dibuka_konflik_409_tanpa_menimpa(tertutup, admin):
    _kode, isi_lama, _t = minta_admin(tertutup, SAKELAR, admin)
    hidden_lama, _c = _form(isi_lama)
    # Admin lain menyalakan KALIMAT lebih dulu; form lama tidak boleh menimpanya.
    assert _kirim(tertutup, admin, {KALIMAT: True})[0] == 303
    data = {**hidden_lama, "reauth": SANDI_ADMIN, DAFTAR_GURU: "1"}
    kode, _isi, _tajuk = minta_mentah(tertutup, SAKELAR, None, data, {"Cookie": "osn_sesi=" + admin})
    assert kode == 409
    assert not _keadaan(DAFTAR_GURU)
    assert len(_audit()) == 1


# --- akses ----------------------------------------------------------------------------

@pytest.mark.parametrize("akun", [None, ("guru", "sandi-guru-sintetis"), ("feby", "sandi-murid-sintetis")],
                         ids=["anonim", "guru", "murid"])
def test_nonadmin_404_identik_tanpa_menyentuh_db(tertutup, admin, akun, monkeypatch):
    acuan_get = minta_mentah(tertutup, TAK_ADA, akun)
    acuan_post = minta_mentah(tertutup, TAK_ADA, akun, {"x": "1"})

    def gagal(*_a, **_k):
        raise AssertionError("DB sakelar tidak boleh disentuh")

    with monkeypatch.context() as ctx:
        ctx.setattr(fs, "daftar", gagal)
        ctx.setattr(fs, "ubah", gagal)
        assert minta_mentah(tertutup, SAKELAR, akun)[:2] == acuan_get[:2]
        assert minta_mentah(tertutup, SAKELAR, akun, {"reauth": SANDI_ADMIN})[:2] == acuan_post[:2]
    assert _audit() == []


def test_permintaan_lintas_situs_403_tanpa_efek(tertutup, admin):
    assert _kirim(tertutup, admin, {KALIMAT: True}, headers=LINTAS_SITUS)[0] == 403
    assert _audit() == []


# --- prasyarat transfer dan mati selalu boleh ------------------------------------------

def _funnel(monkeypatch, nyala: bool):
    if nyala:
        monkeypatch.setenv(FUNNEL, "1")
    else:
        monkeypatch.delenv(FUNNEL, raising=False)


def _rekening(terisi: bool):
    pesanan_rekening.migrasikan(admin_store.BAWAAN, sekarang=10)
    if terisi:
        isi_rekening(admin_store.BAWAAN)


def test_transfer_menyala_saat_funnel_dan_rekening_terpenuhi_satu_baris_riwayat(tertutup, admin, monkeypatch):
    _funnel(monkeypatch, True)
    _rekening(True)
    kode, _isi, _tajuk = _kirim(tertutup, admin, {TRANSFER: True})
    assert kode == 303
    assert [(a["nama"], a["baru"]) for a in _audit()] == [(TRANSFER, 1)]


@pytest.mark.parametrize("funnel,rekening", [(False, True), (True, False)], ids=["funnel_mati", "rekening_kosong"])
def test_transfer_ditolak_409_saat_prasyarat_belum_terpenuhi_tanpa_perubahan(tertutup, admin, monkeypatch,
                                                                             funnel, rekening):
    _funnel(monkeypatch, funnel)
    _rekening(rekening)
    kode, _isi, _tajuk = _kirim(tertutup, admin, {KALIMAT: True}, tambah={TRANSFER: "1"})
    assert kode == 409
    assert _audit() == [] and not _keadaan(KALIMAT)


def test_mati_selalu_boleh_walau_funnel_mati_dan_rekening_kosong(tertutup, admin, monkeypatch):
    _funnel(monkeypatch, True)
    _rekening(True)
    assert _kirim(tertutup, admin, {TRANSFER: True})[0] == 303
    _funnel(monkeypatch, False)
    _rekening(False)
    kode, _isi, _tajuk = _kirim(tertutup, admin, {TRANSFER: False})
    assert kode == 303
    assert not _keadaan(TRANSFER)
    assert [(a["nama"], a["baru"]) for a in _audit()][-1] == (TRANSFER, 0)


def test_db_rusak_post_503_tanpa_path_dan_tanpa_efek(tertutup, admin, tmp_path):
    hidden, _centang = _form(minta_admin(tertutup, SAKELAR, admin)[1])  # token diambil sebelum DB rusak
    _db().write_bytes(b"bukan sqlite")
    data = {**hidden, "reauth": SANDI_ADMIN, KALIMAT: "1"}
    kode, isi, _tajuk = minta_mentah(tertutup, SAKELAR, None, data, {"Cookie": "osn_sesi=" + admin})
    assert kode == 503 and str(tmp_path) not in isi and "sakelar.db" not in isi
    assert _db().read_bytes() == b"bukan sqlite"


def test_galat_tulis_fitur_saat_simpan_503_tanpa_500_dan_tanpa_riwayat(tertutup, admin, monkeypatch):
    def gagal(*_a, **_k):
        raise OSError("berkas sakelar tidak bisa ditulis")

    monkeypatch.setattr(fs, "ubah", gagal)
    kode, isi, _tajuk = _kirim(tertutup, admin, {KALIMAT: True})
    assert kode == 503 and "Traceback" not in isi
    assert _audit() == [] and not _keadaan(KALIMAT)


@pytest.mark.parametrize("item_ids", ["PENDAMPING_AKTIF:1:1", f"{KALIMAT}:1:2", f"{KALIMAT}:-1:1",
                                      f"{KALIMAT}:1:1,{KALIMAT}:1:0", f"{KALIMAT}:1", ""],
                         ids=["nama_asing", "aktif_bukan_0_1", "revisi_negatif", "duplikat", "kurang_bagian", "kosong"])
def test_daftar_bertanda_tangan_tak_sah_400_tanpa_efek(tertutup, admin, item_ids):
    akun = auth.cari_akun(AKUN_ADMIN[0])
    tinjauan = admin_security.buat_tinjauan(akun, admin, sak.AKSI_SIMPAN,
                                            {"section": sak.AKSI_SIMPAN, "item_ids": item_ids})
    data = {"csrf": admin_http._csrf(akun, admin), "reauth": SANDI_ADMIN, "tinjauan": tinjauan, KALIMAT: "1"}
    assert minta_mentah(tertutup, SAKELAR, None, data, {"Cookie": "osn_sesi=" + admin})[0] == 400
    assert _audit() == []
