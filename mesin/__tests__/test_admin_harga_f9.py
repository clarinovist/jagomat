"""F9 — Harga & rekening jadi satu papan (P5): satu tabel semua produk, ubah inline, penjaga harga, rekening.

Data SINTETIS (DB temp dari `ServerUji`, nomor rekening contoh). Yang dijaga:
- tabel memuat semua produk (Private, Mini, Latihan Harian Bulanan/Tahunan, Peta baca-saja) dan form ubah tiap
  baris sama dengan form handler lamanya (action, field, CSRF/tinjauan, sandi per aksi),
- penjaga harga: lonjakan > 2x atau < 1/2 harga berlaku ditolak tanpa centang `yakin=1`, tanpa efek samping
  (tidak ada tulis, tidak ada riwayat); rentang Rp10.000-Rp9.000.000 dan kelipatan Rp1.000 tetap berlaku,
- harga Latihan Harian pindah dari Pengaturan les ke halaman ini (form/handler yang sama),
- kartu rekening memakai form yang sama dengan copy baru (tanpa "Paket Coba", nama env, "bagi guru").
"""
from __future__ import annotations

import re
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_store  # noqa: E402
import database  # noqa: E402
import laju_masuk  # noqa: E402
import pengaturan_les as pl  # noqa: E402
import pesanan_rekening  # noqa: E402
import schema_harga  # noqa: E402
from admin_pesanan_kit import login_admin, minta_admin  # noqa: E402
from cek_http_kit import SANDI_ADMIN  # noqa: E402
from kelas_kit import siapkan_db_kelas, tagih  # noqa: E402,F401  (dipakai tes efek tagihan)
from pesanan_transfer_http_kit import (  # noqa: E402,F401
    ATAS_NAMA, BANK, NOMOR, jam, keluarga, minta_mentah, server, tertutup, transfer,
)

RUTE = "/admin/harga"
RUTE_HARIAN = "/admin/kelas/pengaturan-les"
HARGA_TERSIMPAN = "/admin/harga?hasil=tersimpan"
RUTE_REKENING = "/admin/pesanan/rekening"
PRIVATE_AWAL, MINI_AWAL = 640_000, 300_000
BULANAN_AWAL, TAHUNAN_AWAL = 39_000, 299_000
NOMOR_BARU = "9876543210"
POLA_FORM = re.compile(r'<form\b[^>]*action="([^"]+)"[^>]*>(.*?)</form>', re.S)
POLA_TAG_INPUT = re.compile(r'<input\b[^>]*>')
POLA_NAMA = re.compile(r'\bname="([^"]+)"')
POLA_NILAI = re.compile(r'\bvalue="([^"]*)"')
POLA_TIPE = re.compile(r'\btype="([^"]+)"')


@pytest.fixture(autouse=True)
def _laju_bersih():
    laju_masuk._reset()
    yield
    laju_masuk._reset()


@pytest.fixture()
def siap(tertutup):
    """DB admin sintetis dengan tabel harga_* terpasang (rekening belum)."""
    schema_harga.migrasikan(admin_store.BAWAAN)
    return tertutup


@pytest.fixture()
def lengkap(transfer):
    """DB dengan tabel harga_* DAN rekening terisi (gerbang transfer hidup)."""
    schema_harga.migrasikan(admin_store.BAWAAN)
    return transfer


@pytest.fixture()
def admin(siap):
    return login_admin(siap)


# --- pembaca form dan keadaan ---------------------------------------------------------------

def _forms(isi: str):
    """Daftar form halaman: action dan {nama: (nilai, tipe)} untuk setiap <input> bername."""
    hasil = []
    for action, badan in POLA_FORM.findall(isi):
        isian = {}
        for tag in POLA_TAG_INPUT.findall(badan):
            nama = POLA_NAMA.search(tag)
            if nama is None:
                continue
            nilai = POLA_NILAI.search(tag)
            tipe = POLA_TIPE.search(tag)
            isian[nama.group(1)] = (nilai.group(1) if nilai else "", tipe.group(1) if tipe else "text")
        hasil.append({"action": action, "isian": isian})
    return hasil


def _nilai(form) -> dict:
    return {nama: nilai for nama, (nilai, _tipe) in form["isian"].items()}


def _form_produk(isi: str, kode: str):
    return next(f for f in _forms(isi) if f["action"] == RUTE and f["isian"].get("kode", ("",))[0] == kode)


def _form_harian(isi: str, kode_paket: str):
    medan = pl.KUNCI_HARGA_HARIAN[kode_paket]
    return next(f for f in _forms(isi)
                if f["action"] == RUTE_HARIAN and f["isian"].get(medan, ("", "text"))[1] != "hidden")


def _produk():
    kon = sqlite3.connect(admin_store.BAWAAN)
    try:
        return kon.execute("SELECT kode, rupiah, diubah FROM harga_produk ORDER BY kode").fetchall()
    finally:
        kon.close()


def _riwayat():
    kon = sqlite3.connect(admin_store.BAWAAN)
    try:
        return kon.execute("SELECT id, kode, lama, baru, oleh FROM harga_riwayat ORDER BY id").fetchall()
    finally:
        kon.close()


def _jumlah_harian() -> int:
    kon = sqlite3.connect(database.BAWAAN)
    try:
        ada = kon.execute("SELECT 1 FROM sqlite_master WHERE name='pengaturan_les'").fetchone()
        return kon.execute("SELECT COUNT(*) FROM pengaturan_les").fetchone()[0] if ada else 0
    finally:
        kon.close()


def _kirim(server, cookie, kode_produk: str, baru, *, yakin=None, reauth=SANDI_ADMIN):
    """Kirim form yang benar-benar dirender halaman (token/sandi asli), dengan isian yang diganti."""
    form = _form_produk(minta_admin(server, RUTE, cookie)[1], kode_produk)
    data = {**_nilai(form), "harga_baru": str(baru), "reauth": reauth}
    if yakin is None:
        data.pop("yakin", None)
    else:
        data["yakin"] = yakin
    return minta_mentah(server, RUTE, None, data, {"Cookie": "osn_sesi=" + cookie})


def _kirim_harian(server, cookie, kode_paket: str, baru, *, yakin=None, reauth=SANDI_ADMIN):
    form = _form_harian(minta_admin(server, RUTE, cookie)[1], kode_paket)
    data = {**_nilai(form), pl.KUNCI_HARGA_HARIAN[kode_paket]: str(baru)}
    if reauth is None:
        data.pop("reauth", None)
    else:
        data["reauth"] = reauth
    if yakin is None:
        data.pop("yakin", None)
    else:
        data["yakin"] = yakin
    return minta_mentah(server, RUTE_HARIAN, None, data, {"Cookie": "osn_sesi=" + cookie})


# --- tampilan: satu tabel semua produk ---------------------------------------------------------

def test_satu_tabel_memuat_semua_produk_dan_kolom_baru(siap, admin):
    kode, isi, tajuk = minta_admin(siap, RUTE, admin)
    assert kode == 200 and tajuk["Cache-Control"] == "no-store"
    for teks in ("Private", "Mini Class", "Latihan Harian · Bulanan", "Latihan Harian · Tahunan",
                 "Peta Kemampuan", "Rp640.000", "Rp300.000", "Rp39.000", "Rp299.000", "Rp49.000"):
        assert teks in isi, teks
    for kolom in ("<th>Produk</th>", '<th data-angka>Harga aktif</th>', "<th>Diubah</th>", "<th>Aksi</th>"):
        assert kolom in isi, kolom
    # Empat baris bisa diubah (2 produk kelas + 2 paket Latihan Harian); Peta tetap baca-saja.
    assert isi.count('href="#ubah-') == 4
    assert 'value="peta"' not in isi and "belum bisa diatur dari admin" in isi
    assert 'type="number"' not in isi


def test_form_ubah_produk_identik_dengan_handler_lama_tanpa_centang_yakin(siap, admin):
    isi = minta_admin(siap, RUTE, admin)[1]
    form = [f for f in _forms(isi) if f["action"] == RUTE]
    assert len(form) == 2
    assert {_nilai(f)["kode"] for f in form} == {"private", "mini"}
    for f in form:
        assert set(_nilai(f)) == {"csrf", "tinjauan", "kode", "harga_baru", "reauth"}
        assert f["isian"]["reauth"][1] == "password"
    assert 'inputmode="numeric"' in isi and 'type="number"' not in isi


def test_form_dari_halaman_dikirim_apa_adanya_dan_tersimpan(siap, admin):
    assert _kirim(siap, admin, "private", 700_000)[0] == 303
    assert dict((k, r) for k, r, _d in _produk())["private"] == 700_000


def test_form_harian_memakai_handler_pengaturan_les_yang_sama(siap, admin):
    isi = minta_admin(siap, RUTE, admin)[1]
    form = [f for f in _forms(isi) if f["action"] == RUTE_HARIAN]
    assert len(form) == 2
    # Isian harus persis kunci DEFINISI + token + centang + sandi: handler menolak isian yang kurang/asing.
    for f in form:
        assert set(_nilai(f)) == set(pl.DEFINISI) | {"csrf", "tinjauan", "reauth"}
    assert _kirim_harian(siap, admin, "bulanan", 45_000)[0] == 303
    assert pl.semua()["harga_harian_bulanan"] == 45_000
    assert pl.semua()["harga_harian_tahunan"] == TAHUNAN_AWAL


def test_harga_harian_tampil_berlaku_sejak_dari_catatan_pengaturan(siap, admin):
    assert _kirim_harian(siap, admin, "bulanan", 45_000)[0] == 303
    baris = _baris_tabel(minta_admin(siap, RUTE, admin)[1], "Latihan Harian · Bulanan")
    assert '<time datetime="' in baris


def _baris_tabel(isi: str, label: str) -> str:
    return next(b for b in isi.split("<tr>") if "<b>%s</b>" % label in b)


# --- penjaga harga: lonjakan > 2x atau < 1/2 harga berlaku ---------------------------------------

@pytest.mark.parametrize("baru", [1_290_000, 310_000], ids=["lebih-2x", "kurang-separuh"])
def test_lonjakan_tanpa_yakin_ditolak_tanpa_tulis_dan_tanpa_riwayat(siap, admin, baru):
    sebelum, riwayat = _produk(), _riwayat()
    kode, isi, _tajuk = _kirim(siap, admin, "private", baru)
    assert kode == 400 and "konfirmasi" in isi.lower() and "Tidak ada yang diubah" in isi
    assert _produk() == sebelum and _riwayat() == riwayat


def test_lonjakan_dengan_yakin_tersimpan(siap, admin):
    assert _kirim(siap, admin, "private", 1_290_000, yakin="1")[0] == 303
    assert dict((k, r) for k, r, _d in _produk())["private"] == 1_290_000
    assert [r[3] for r in _riwayat()] == [1_290_000]


@pytest.mark.parametrize("baru", [1_280_000, 320_000], ids=["tepat-2x", "tepat-separuh"])
def test_tepat_dua_kali_atau_tepat_separuh_diterima_tanpa_yakin(siap, admin, baru):
    assert _kirim(siap, admin, "private", baru)[0] == 303
    assert dict((k, r) for k, r, _d in _produk())["private"] == baru


@pytest.mark.parametrize("baru", ["700500", "9000", "9001000"],
                         ids=["bukan-kelipatan-1000", "di-bawah-10000", "di-atas-9000000"])
def test_di_luar_rentang_atau_bukan_kelipatan_ditolak_tanpa_tulis(siap, admin, baru):
    sebelum, riwayat = _produk(), _riwayat()
    kode, _isi, _tajuk = _kirim(siap, admin, "private", baru)
    assert kode == 400
    assert _produk() == sebelum and _riwayat() == riwayat


def test_sandi_salah_ditolak_lebih_dulu_daripada_penjaga(siap, admin):
    sebelum, riwayat = _produk(), _riwayat()
    assert _kirim(siap, admin, "private", 1_290_000, yakin="1", reauth="sandi-salah")[0] == 403
    assert _produk() == sebelum and _riwayat() == riwayat


@pytest.mark.parametrize("nilai", ["0", "on", "", "YA"])
def test_nilai_yakin_selain_1_ditolak(siap, admin, nilai):
    sebelum = _produk()
    assert _kirim(siap, admin, "private", 1_290_000, yakin=nilai)[0] == 400
    assert _produk() == sebelum


def test_harga_baru_berlaku_untuk_tagihan_baru_saja(siap, admin):
    siapkan_db_kelas(admin_store.BAWAAN.parent)
    import pesanan
    with pesanan.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        lama = tagih(kon, 1, "private")
    assert lama.rincian.harga_dasar == PRIVATE_AWAL
    assert _kirim(siap, admin, "private", 700_000)[0] == 303
    with pesanan.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        baru = tagih(kon, 2, "private")
        tetap = tagih(kon, 1, "private")
    assert baru.rincian.harga_dasar == 700_000 and tetap.rincian.harga_dasar == PRIVATE_AWAL


# --- penjaga harga Latihan Harian (handler Pengaturan les) --------------------------------------

@pytest.mark.parametrize("paket", ["bulanan", "tahunan"])
def test_lonjakan_harga_harian_tanpa_yakin_ditolak_tanpa_tulis(siap, admin, paket):
    assert _jumlah_harian() == 0
    kode, isi, _tajuk = _kirim_harian(siap, admin, paket, 100_000)
    assert kode == 400 and "konfirmasi" in isi.lower() and "Tidak ada yang diubah" in isi
    assert _jumlah_harian() == 0
    assert pl.semua()["harga_harian_bulanan"] == BULANAN_AWAL


def test_lonjakan_harga_harian_dengan_yakin_tersimpan(siap, admin):
    assert _kirim_harian(siap, admin, "tahunan", 100_000, yakin="1")[0] == 303
    assert pl.semua()["harga_harian_tahunan"] == 100_000


def test_harga_harian_tepat_dua_kali_diterima_tanpa_yakin(siap, admin):
    assert _kirim_harian(siap, admin, "bulanan", BULANAN_AWAL * 2)[0] == 303
    assert pl.semua()["harga_harian_bulanan"] == BULANAN_AWAL * 2


def test_simpan_harian_dari_halaman_harga_kembali_ke_halaman_harga(siap, admin):
    kode, _isi, tajuk = _kirim_harian(siap, admin, "bulanan", BULANAN_AWAL * 2)
    assert (kode, tajuk["Location"]) == (303, HARGA_TERSIMPAN)


@pytest.mark.parametrize("baru", ["45500", "9000"], ids=["bukan-kelipatan-1000", "di-bawah-10000"])
def test_harga_harian_di_luar_aturan_ditolak_tanpa_tulis(siap, admin, baru):
    assert _kirim_harian(siap, admin, "bulanan", baru)[0] == 400
    assert _jumlah_harian() == 0


def test_pengaturan_les_tidak_lagi_mengubah_harga_harian_dan_menautkan_halaman_harga(siap, admin):
    isi = minta_admin(siap, RUTE_HARIAN, admin)[1]
    for kunci in pl.KUNCI_HARGA_HARIAN.values():
        tag = re.search(r'<input\b[^>]*name="%s"[^>]*>' % kunci, isi).group(0)
        assert 'type="hidden"' in tag, tag
    assert 'href="%s"' % RUTE in isi and ">Harga &amp; rekening</a>" in isi  # tombol kecil catatan kaki ikut mockup (d1f911e8)


def test_form_harian_memuat_kolom_sandi_admin(siap, admin):
    form = [f for f in _forms(minta_admin(siap, RUTE, admin)[1]) if f["action"] == RUTE_HARIAN]
    assert len(form) == 2
    for f in form:
        assert f["isian"]["reauth"][1] == "password"


@pytest.mark.parametrize("reauth", [None, "", "sandi-salah"], ids=["tanpa-kolom", "kosong", "salah"])
def test_harga_harian_tanpa_sandi_benar_ditolak_tanpa_tulis(siap, admin, reauth):
    revisi = pl.revisi()
    kode, _isi, _tajuk = _kirim_harian(siap, admin, "bulanan", 45_000, reauth=reauth)
    assert kode == 403
    assert _jumlah_harian() == 0 and pl.revisi() == revisi
    assert pl.semua()["harga_harian_bulanan"] == BULANAN_AWAL


# --- rekening dalam kartu sendiri ---------------------------------------------------------------

def test_kartu_rekening_harga_memuat_chip_status_transfer(lengkap, admin, monkeypatch):
    monkeypatch.setenv("PESANAN_TRANSFER_AKTIF", "1")
    assert "Transfer hidup</span>" in minta_admin(lengkap, RUTE, admin)[1]
    monkeypatch.delenv("PESANAN_TRANSFER_AKTIF")
    assert "Transfer tertutup</span>" in minta_admin(lengkap, RUTE, admin)[1]


def test_kartu_rekening_memakai_form_lama_dengan_copy_baru(lengkap, admin):
    isi = minta_admin(lengkap, RUTE, admin)[1]
    form = [f for f in _forms(isi) if f["action"] == RUTE_REKENING]
    assert len(form) == 1
    assert set(_nilai(form[0])) == {"csrf", "tinjauan", "nama_bank", "nomor_rekening", "nomor_rekening_ulang",
                                    "atas_nama", "reauth"}
    assert BANK in isi and ATAS_NAMA in isi and re.search(r"\*{6}7890", isi)
    assert NOMOR not in isi
    for lama in ("Paket Coba", "PESANAN_TRANSFER_AKTIF", "bagi guru"):
        assert lama not in isi, lama


def test_form_rekening_dari_halaman_harga_tersimpan(lengkap, admin):
    isi = minta_admin(lengkap, RUTE, admin)[1]
    form = next(f for f in _forms(isi) if f["action"] == RUTE_REKENING)
    data = {**_nilai(form), "nomor_rekening": NOMOR_BARU, "nomor_rekening_ulang": NOMOR_BARU, "reauth": SANDI_ADMIN}
    kode, _isi, _tajuk = minta_mentah(lengkap, RUTE_REKENING, None, data, {"Cookie": "osn_sesi=" + admin})
    assert kode == 303
    assert pesanan_rekening.baca(admin_store.BAWAAN).nomor_rekening == NOMOR_BARU


# --- centang "Saya yakin" muncul hanya setelah galat selisih besar (F6a) -----------------------------

def test_centang_yakin_tidak_tampil_di_form_produk_sebelum_galat(siap, admin):
    isi = minta_admin(siap, RUTE, admin)[1]
    assert all("yakin" not in _nilai(f) for f in _forms(isi) if f["action"] == RUTE)


def test_centang_yakin_muncul_di_form_produk_yang_kena_galat_selisih(siap, admin):
    kode, isi, _tajuk = _kirim(siap, admin, "private", 1_290_000)
    assert kode == 400 and "Permintaan tidak dapat diproses" in isi
    assert _nilai(_form_produk(isi, "private"))["yakin"] == "1"
    assert "yakin" not in _nilai(_form_produk(isi, "mini"))
    assert isi.count('class="admin-ubah-baris admin-ubah-baris-terbuka"') == 1
    assert 'href="/admin/harga#produk"' in isi


def test_centang_yakin_dari_galat_menyimpan_harga_setelah_dikirim_ulang(siap, admin):
    _kode, isi_galat, _tajuk = _kirim(siap, admin, "private", 1_290_000)
    form = _form_produk(isi_galat, "private")
    # Admin mencentang "Saya yakin" dan mengisi sandi pada form yang dirender halaman galat (tinjauan baru).
    data = {**_nilai(form), "harga_baru": "1290000", "yakin": "1", "reauth": SANDI_ADMIN}
    assert minta_mentah(siap, RUTE, None, data, {"Cookie": "osn_sesi=" + admin})[0] == 303
    assert dict((k, r) for k, r, _d in _produk())["private"] == 1_290_000


# --- centang "Saya yakin" Latihan Harian: hanya setelah galat selisih besar (mockup) -----------------

def test_centang_yakin_harian_tidak_tampil_sebelum_galat(siap, admin):
    isi = minta_admin(siap, RUTE, admin)[1]
    assert all("yakin" not in _nilai(f) for f in _forms(isi) if f["action"] == RUTE_HARIAN)


def test_galat_selisih_harian_membuka_form_harian_dengan_centang_tanpa_tulis(siap, admin):
    sebelum = pl.semua()
    kode, isi, _tajuk = _kirim_harian(siap, admin, "bulanan", BULANAN_AWAL * 3)
    assert kode == 400 and "Tidak ada yang diubah" in isi
    terbuka = [f for f in _forms(isi) if f["action"] == RUTE_HARIAN and "yakin" in _nilai(f)]
    assert len(terbuka) == 1 and _nilai(terbuka[0])["yakin"] == "1"
    assert isi.count('class="admin-ubah-baris admin-ubah-baris-terbuka"') == 1
    assert pl.semua() == sebelum


def test_centang_yakin_harian_dari_galat_menyimpan_setelah_dikirim_ulang(siap, admin):
    _kode, isi_galat, _tajuk = _kirim_harian(siap, admin, "bulanan", 90_000)
    form = next(f for f in _forms(isi_galat) if f["action"] == RUTE_HARIAN and "yakin" in _nilai(f))
    data = {**_nilai(form), pl.KUNCI_HARGA_HARIAN["bulanan"]: "90000", "yakin": "1", "reauth": SANDI_ADMIN}
    kode, _isi, tajuk = minta_mentah(siap, RUTE_HARIAN, None, data, {"Cookie": "osn_sesi=" + admin})
    assert (kode, tajuk["Location"]) == (303, HARGA_TERSIMPAN)
    assert pl.semua()["harga_harian_bulanan"] == 90_000
