"""Keluarga yang datang dari Tryout TKA: penanda `untuk=tka` sampai bahan TKA, kartu beranda anak, tanda ragu di hasil.

Data sintetis di tmp_path; modul data tryout disuntikkan lewat `sys.modules`. Tanpa jaringan keluar.
"""
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

import akun_ortu_pages
import database
import pantauan_asal
import sessions
import student_pages
import tka_asal
import tka_kartu_anak
import tka_tryout_pages
from akun_ortu_kit import PIN, daftarkan, mulai, pasang_pin
from harian_mutasi_kit import uji_mutasi
from pixel_kit import pasang_pixel
from test_akun_ortu_http import keadaan, minta, token_ortu
from test_registration_ortu_http import (  # noqa: F401
    _TanpaIkut, _form, _jejak, _post, _tanpa_efek, _tanpa_value, mode_ortu, server)
from test_tka_soal import buka_tka, soal_sintetis, tutup_tka
from tka_tryout_browser import SKRIP_TRYOUT
from tka_tryout_style import GAYA_TRYOUT

PIN_TKA = "/orang-tua/pin?untuk=tka"
SELESAI = "/orang-tua/selesai-daftar"
TOMBOL_BAHAN = "Simpan, buka bahan TKA"
JUDUL_TKA = "Buat akun, lanjut tryout TKA"
JUDUL_BIASA = "Buat akun, lalu anak cek gratis"
BIDANG = '<input type="hidden" name="untuk" value="tka">'
ISIAN_PIN = {"pin": PIN, "pin_ulang": PIN, "aksi": "mulai"}


@pytest.fixture
def terbuka(monkeypatch, tmp_path):
    buka_tka(monkeypatch, tmp_path)


@pytest.fixture
def tertutup(monkeypatch, tmp_path):
    tutup_tka(monkeypatch, tmp_path)


def _tersembunyi(isi: str) -> dict:
    return dict(re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)">', isi))


def _ambil(server, jalur, token=None, data=None):
    kode, isi, header = minta(server, jalur, token=token, data=data)
    return kode, isi, header


def _kirim(server, jalur, data=None, header=None) -> tuple:
    """(kode, Location, semua Set-Cookie berurutan); `minta` hanya menyimpan satu nilai per nama header."""
    isi = None if data is None else urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(server.alamat + jalur, data=isi, headers=header or {})
    if isi is not None:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
    try:
        with urllib.request.build_opener(_TanpaIkut).open(req, timeout=10) as r:
            return r.status, r.headers.get("Location"), r.headers.get_all("Set-Cookie") or []
    except urllib.error.HTTPError as galat:
        return galat.code, galat.headers.get("Location"), galat.headers.get_all("Set-Cookie") or []


def _token_sesi(kuki: list) -> str:
    assert kuki[-1].startswith("osn_sesi=")  # kuki sesi tetap Set-Cookie terakhir
    return kuki[-1].split(";")[0].split("=", 1)[1]


def _daftar_baru(server, kelas=5):
    hasil = daftarkan(server.lembaga_id, kelas_sekolah=kelas)
    return hasil, token_ortu(hasil)


# --- penanda -------------------------------------------------------------------

@pytest.mark.parametrize("jalur,harap", [
    ("/daftar?untuk=tka", True), ("/daftar?dari=iklan&untuk=tka", True), ("/daftar", False),
    ("/daftar?untuk=TKA", False), ("/daftar?untuk=", False), ("/daftar?untuk=%2Fadmin", False),
    ("/daftar?untuk=tka&untuk=tka", False), ("/daftar?untuk=tka&untuk=", False),
])
def test_dari_jalur_hanya_nilai_tunggal_tka(terbuka, jalur, harap):
    assert tka_asal.dari_jalur(jalur) is harap


def test_penanda_diabaikan_saat_tertutup(tertutup):
    assert tka_asal.dari_jalur("/daftar?untuk=tka") is False
    assert tka_asal.dari_form({"untuk": "tka"}) is False


def test_dari_form_dan_isian_sah(terbuka):
    assert tka_asal.dari_form({"untuk": "tka"}) is True
    assert tka_asal.dari_form({}) is False and tka_asal.dari_form({"untuk": "lain"}) is False
    assert tka_asal.isian_sah({}) and tka_asal.isian_sah({"untuk": "tka"})
    for nilai in ("", "lain", "TKA", "/admin"):
        assert not tka_asal.isian_sah({"untuk": nilai}), nilai


def test_tandai_menambah_query():
    assert tka_asal.tandai("/daftar") == "/daftar?untuk=tka"
    assert tka_asal.tandai("/daftar?jalur=cek") == "/daftar?jalur=cek&untuk=tka"
    assert tka_asal.bidang() == BIDANG


# --- titik awal: hasil tryout dan alihan ---------------------------------------

def test_ajakan_hasil_membawa_penanda_dan_sumber(terbuka):
    butir = [{"no": s.no, "materi": s.materi, "kelompok": s.kelompok, "bentuk": s.bentuk, "tanya": s.tanya,
              "opsi": list(s.opsi), "gambar": ""} for s in soal_sintetis()]
    isi = tka_tryout_pages.halaman(1, butir, sidik="abc", sumber="langsung", contoh=False, punya_akun=False)
    assert b'href="/daftar?untuk=tka">Daftar gratis untuk lanjut' in isi
    assert b'href="/daftar?untuk=tka&amp;dari=iklan"' in pantauan_asal.teruskan_sumber(isi, "iklan")


@pytest.mark.parametrize("query,tujuan", [
    ("", "/daftar?untuk=tka"), ("?dari=iklan", "/daftar?untuk=tka&dari=iklan"),
    ("?dari=%22%3E", "/daftar?untuk=tka&dari=lain")])
def test_alihan_tryout_dua_membawa_penanda(mode_ortu, terbuka, query, tujuan):
    kode, _isi, header = _ambil(mode_ortu, "/tka/tryout/2" + query)
    assert (kode, header["Location"]) == (303, tujuan)


# --- /daftar -------------------------------------------------------------------

def test_form_daftar_bertanda_berjudul_tka_tanpa_memilih_kelas(mode_ortu, terbuka):
    kode, isi, _ = _ambil(mode_ortu, "/daftar?untuk=tka")
    assert kode == 200 and JUDUL_TKA in isi and JUDUL_BIASA not in isi
    assert isi.count(BIDANG) == 1 and "checked" not in isi.split('name="kelas_sekolah"', 1)[1].split("</fieldset>")[0]


@pytest.mark.parametrize("query", ["?untuk=lain", "?untuk=tka&untuk=tka"])
def test_form_daftar_nilai_asing_sama_dengan_form_biasa(mode_ortu, terbuka, query):
    biasa = _tanpa_value(_ambil(mode_ortu, "/daftar")[1])
    assert _tanpa_value(_ambil(mode_ortu, "/daftar" + query)[1]) == biasa


def test_form_daftar_tertutup_byte_identik(mode_ortu, tertutup):
    biasa = _tanpa_value(_ambil(mode_ortu, "/daftar")[1])
    assert _tanpa_value(_ambil(mode_ortu, "/daftar?untuk=tka")[1]) == biasa and JUDUL_BIASA in biasa


def test_daftar_bertanda_ke_pin_bertanda(mode_ortu, terbuka):
    kode, tujuan, kuki = _kirim(mode_ortu, "/daftar", _form(mode_ortu, untuk="tka"))
    assert (kode, tujuan) == (303, PIN_TKA) and _token_sesi(kuki)


def test_daftar_bertanda_saat_tertutup_alur_lama(mode_ortu, tertutup):
    kode, _isi, header = _post(mode_ortu, _form(mode_ortu, untuk="tka"))
    assert (kode, header["Location"]) == (303, "/orang-tua/pin")


@pytest.mark.parametrize("nilai", ["", "lain", "/admin", "https://contoh.test"])
def test_daftar_nilai_asing_400_tanpa_efek(mode_ortu, terbuka, nilai):
    data = _form(mode_ortu, untuk=nilai)
    sebelum = _jejak(mode_ortu)
    kode, isi, header = _post(mode_ortu, data)
    assert kode == 400 and "Set-Cookie" not in header and "Location" not in header and BIDANG not in isi
    _tanpa_efek(mode_ortu, sebelum)


def test_galat_form_dan_nomor_terdaftar_mempertahankan_penanda(mode_ortu, terbuka):
    kode, isi, _ = _post(mode_ortu, _form(mode_ortu, untuk="tka", sandi="pendek"))
    assert kode == 200 and isi.count(BIDANG) == 1 and JUDUL_TKA in isi
    assert _post(mode_ortu, _form(mode_ortu, untuk="tka"))[0] == 303
    kode, isi, _ = _post(mode_ortu, _form(mode_ortu, untuk="tka"))
    assert kode == 200 and "Belum bisa didaftarkan" in isi and isi.count(BIDANG) == 1


# --- rantai penuh --------------------------------------------------------------

def test_kelas_5_dari_tka_sampai_bahan_tanpa_mode_anak(mode_ortu, terbuka):
    _kode, _isi, header = _ambil(mode_ortu, "/tka/tryout/2")
    kode, isi, _ = _ambil(mode_ortu, header["Location"])
    assert kode == 200
    data = _form(mode_ortu, kelas_sekolah="5", **_tersembunyi_tanpa_token(isi))
    kode, tujuan, kuki = _kirim(mode_ortu, "/daftar", data)
    assert (kode, tujuan) == (303, PIN_TKA)
    token = _token_sesi(kuki)

    kode, isi, _ = _ambil(mode_ortu, tujuan, token)
    assert kode == 200 and TOMBOL_BAHAN in isi and _tersembunyi(isi) == {"untuk": "tka"}
    kode, _isi, header = _ambil(mode_ortu, "/orang-tua/pin", token, {**ISIAN_PIN, **_tersembunyi(isi)})
    assert (kode, header["Location"]) == (303, "/tka/bahan") and "Set-Cookie" not in header
    assert sessions.asal_mode_anak(token) is None
    kode, isi, _ = _ambil(mode_ortu, "/tka/bahan", token)
    assert kode == 200 and 'name="ke" value="tka-1"' in isi


def _tersembunyi_tanpa_token(isi: str) -> dict:
    return {nama: nilai for nama, nilai in _tersembunyi(isi).items() if nama != "token_form"}


def test_jalur_iklan_lewat_halaman_antara_tetap_bertanda(mode_ortu, terbuka, monkeypatch):
    monkeypatch.setenv("FUNNEL_AKTIF", "1")
    pasang_pixel()
    kode, tujuan, kuki = _kirim(mode_ortu, "/daftar", _form(mode_ortu, untuk="tka", dari="iklan"))
    assert (kode, tujuan) == (303, SELESAI + "?untuk=tka")
    kode, isi, _ = _ambil(mode_ortu, tujuan, _token_sesi(kuki))
    assert kode == 200
    assert re.search(r'<a [^>]*href="/orang-tua/pin\?untuk=tka">Buat PIN</a>', isi)
    assert "location.replace('/orang-tua/pin?untuk=tka')" in isi


def test_halaman_antara_tanpa_pixel_meneruskan_penanda(mode_ortu, terbuka):
    _hasil, token = _daftar_baru(mode_ortu)
    kode, _isi, header = _ambil(mode_ortu, SELESAI + "?untuk=tka", token)
    assert (kode, header["Location"]) == (303, PIN_TKA)
    kode, _isi, header = _ambil(mode_ortu, SELESAI, token)
    assert (kode, header["Location"]) == (303, "/orang-tua/pin")


# --- form PIN ------------------------------------------------------------------

def test_form_pin_bertanda_dan_tanpa_penanda(mode_ortu, terbuka):
    _hasil, token = _daftar_baru(mode_ortu)
    bertanda = _ambil(mode_ortu, PIN_TKA, token)[1]
    assert TOMBOL_BAHAN in bertanda and bertanda.count(BIDANG) == 1
    polos = _ambil(mode_ortu, "/orang-tua/pin", token)[1]
    assert "Simpan, mulai cek " in polos and 'name="untuk"' not in polos


def test_form_pin_tertutup_byte_identik_dan_tetap_mode_anak(mode_ortu, tertutup):
    _hasil, token = _daftar_baru(mode_ortu)
    assert _ambil(mode_ortu, PIN_TKA, token) [1] == _ambil(mode_ortu, "/orang-tua/pin", token)[1]
    kode, _isi, header = _ambil(mode_ortu, "/orang-tua/pin", token, {**ISIAN_PIN, "untuk": "tka"})
    assert (kode, header["Location"]) == (303, "/murid") and "Set-Cookie" in header


def test_pin_salah_mempertahankan_penanda(mode_ortu, terbuka):
    _hasil, token = _daftar_baru(mode_ortu)
    data = {**ISIAN_PIN, "pin_ulang": "0000", "untuk": "tka"}
    kode, isi, _ = _ambil(mode_ortu, "/orang-tua/pin", token, data)
    assert kode == 400 and isi.count(BIDANG) == 1 and TOMBOL_BAHAN in isi


def test_lihat_beranda_dulu_tetap_ke_beranda(mode_ortu, terbuka):
    _hasil, token = _daftar_baru(mode_ortu)
    data = {"pin": PIN, "pin_ulang": PIN, "untuk": "tka"}
    kode, _isi, header = _ambil(mode_ortu, "/orang-tua/pin", token, data)
    assert (kode, header["Location"]) == (303, "/orang-tua")


@pytest.mark.parametrize("nilai", ["", "lain", "/admin"])
def test_pin_nilai_asing_400_tanpa_efek(mode_ortu, terbuka, nilai):
    _hasil, token = _daftar_baru(mode_ortu)
    sebelum = keadaan(mode_ortu)
    kode, _isi, header = _ambil(mode_ortu, "/orang-tua/pin", token, {**ISIAN_PIN, "untuk": nilai})
    assert kode == 400 and "Set-Cookie" not in header and keadaan(mode_ortu) == sebelum


def test_ganti_pin_menolak_penanda_tanpa_efek(mode_ortu, terbuka):
    hasil, token = _daftar_baru(mode_ortu)
    pasang_pin(hasil)
    assert 'name="untuk"' not in _ambil(mode_ortu, PIN_TKA, token)[1]
    sebelum = keadaan(mode_ortu)
    data = {"pin": "1357", "pin_ulang": "1357", "sandi": "sandi-ortu-sintetis", "untuk": "tka"}
    assert _ambil(mode_ortu, "/orang-tua/pin", token, data)[0] == 400
    assert keadaan(mode_ortu) == sebelum


# --- kuki: kartu bertahan di beranda orang tua ---------------------------------

KUKI = "jagomat_tka=1"
ATRIBUT_KUKI = "; Path=/orang-tua; Max-Age=15552000; HttpOnly; SameSite=Lax"
KARTU_ORTU = 'href="/tka/bahan">Bahan TKA kelas 6</a>'


def test_header_kuki_tanpa_data_pribadi_dan_secure_hanya_https():
    assert tka_asal.header_kuki(False) == KUKI + ATRIBUT_KUKI
    assert tka_asal.header_kuki(True) == KUKI + ATRIBUT_KUKI + "; Secure"


@pytest.mark.parametrize("header,harap", [
    (KUKI, True), ("osn_sesi=abc; " + KUKI, True), (None, False), ("", False), ("jagomat_tka=2", False),
    ("jagomat_tka=10", False), ("jagomat_tka=", False), ("jagomat_tka", False), ('jagomat_tka="1"', False),
    ("xjagomat_tka=1", False),
])
def test_dari_kuki_hanya_nilai_persis(terbuka, header, harap):
    assert tka_asal.dari_kuki(header) is harap


def test_dari_kuki_diabaikan_saat_tertutup(tertutup):
    assert tka_asal.dari_kuki(KUKI) is False


@pytest.mark.parametrize("https", [False, True])
def test_daftar_dari_tryout_mengirim_kuki_sebelum_kuki_sesi(mode_ortu, terbuka, https):
    header = {"X-Forwarded-Proto": "https"} if https else {}
    kode, _tujuan, kuki = _kirim(mode_ortu, "/daftar", _form(mode_ortu, untuk="tka"), header)
    assert kode == 303 and kuki[:-1] == [tka_asal.header_kuki(https)] and _token_sesi(kuki)


def test_daftar_tanpa_penanda_atau_tertutup_hanya_kuki_sesi(mode_ortu, monkeypatch, tmp_path):
    buka_tka(monkeypatch, tmp_path)
    kode, _tujuan, kuki = _kirim(mode_ortu, "/daftar", _form(mode_ortu))
    assert kode == 303 and len(kuki) == 1 and _token_sesi(kuki)
    tutup_tka(monkeypatch, tmp_path)
    kode, _tujuan, kuki = _kirim(mode_ortu, "/daftar", _form(mode_ortu, untuk="tka", wa="0812-0000-0012"))
    assert kode == 303 and len(kuki) == 1 and _token_sesi(kuki)


def test_daftar_gagal_tanpa_kuki(mode_ortu, terbuka, monkeypatch):
    for ubah in (dict(sandi="pendek"), dict(setuju="0"), dict(token_form="palsu")):
        assert _kirim(mode_ortu, "/daftar", _form(mode_ortu, untuk="tka", **ubah))[2] == [], ubah
    assert _kirim(mode_ortu, "/daftar", _form(mode_ortu, untuk="lain"))[2] == []
    monkeypatch.setattr(sessions, "buat_dari_principal", lambda _principal: None)
    kode, _tujuan, kuki = _kirim(mode_ortu, "/daftar", _form(mode_ortu, untuk="tka"))
    assert kode == 409 and kuki == []


def _buka(server, jalur, token=None, kuki=None):
    """(kode, isi, Location) dengan kuki sesi dan/atau kuki lain di peramban yang sama."""
    bagian = (["osn_sesi=" + token] if token else []) + ([kuki] if kuki else [])
    header = {"Cookie": "; ".join(bagian)} if bagian else {}
    kode, isi, tajuk = minta(server, jalur, header=header)
    return kode, isi, tajuk.get("Location")


@pytest.mark.parametrize("aksi,tujuan", [({"aksi": "mulai"}, "/tka/bahan"), ({}, "/orang-tua")])
def test_kelas_5_dari_tryout_tetap_melihat_kartu_di_peramban_yang_sama(mode_ortu, terbuka, aksi, tujuan):
    data = _form(mode_ortu, untuk="tka", kelas_sekolah="5")
    _kode, _tujuan, kuki = _kirim(mode_ortu, "/daftar", data)
    token, kuki_tka = _token_sesi(kuki), kuki[0].split(";")[0]
    isian = {"pin": PIN, "pin_ulang": PIN, "untuk": "tka", **aksi}
    assert _ambil(mode_ortu, "/orang-tua/pin", token, isian)[2]["Location"] == tujuan
    assert KARTU_ORTU in _buka(mode_ortu, "/orang-tua", token, kuki_tka)[1]
    masuk_lagi = sessions.buat_dari_principal(sessions.ambil_principal(token))
    assert KARTU_ORTU in _buka(mode_ortu, "/orang-tua", masuk_lagi, kuki_tka)[1]


def test_form_pin_dari_kuki_bertanda_dan_membuka_bahan(mode_ortu, terbuka):
    _hasil, token = _daftar_baru(mode_ortu)
    isi = _buka(mode_ortu, "/orang-tua/pin", token, KUKI)[1]
    assert TOMBOL_BAHAN in isi and _tersembunyi(isi) == {"untuk": "tka"}
    kode, _isi, header = _ambil(mode_ortu, "/orang-tua/pin", token, {**ISIAN_PIN, **_tersembunyi(isi)})
    assert (kode, header["Location"]) == (303, "/tka/bahan")


def test_beranda_tanpa_kuki_atau_kuki_asing_sama_seperti_tanpa_fitur(mode_ortu, terbuka):
    hasil, token = _daftar_baru(mode_ortu)
    pasang_pin(hasil)
    polos = _buka(mode_ortu, "/orang-tua", token)[1]
    assert "TKA" not in polos
    assert _buka(mode_ortu, "/orang-tua", token, "jagomat_tka=2")[1] == polos
    bertanda = _buka(mode_ortu, "/orang-tua", token, KUKI)[1]
    assert bertanda.count(KARTU_ORTU) == 1 and bertanda.replace(akun_ortu_pages._kartu_tka(), "") == polos


def test_tertutup_kuki_diabaikan(mode_ortu, tertutup):
    hasil, token = _daftar_baru(mode_ortu)
    pin = _buka(mode_ortu, "/orang-tua/pin", token)
    assert _buka(mode_ortu, "/orang-tua/pin", token, KUKI) == pin
    pasang_pin(hasil)
    beranda = _buka(mode_ortu, "/orang-tua", token)
    assert _buka(mode_ortu, "/orang-tua", token, KUKI) == beranda and "TKA" not in beranda[1]


@pytest.mark.parametrize("peran", ["anonim", "mode_anak"])
def test_kuki_tidak_memberi_akses(mode_ortu, terbuka, peran):
    token = _anak(mode_ortu, 5)[1] if peran == "mode_anak" else None
    for jalur in ("/orang-tua", "/orang-tua/pin", "/tka/bahan", "/tka/tryout/2"):
        assert _buka(mode_ortu, jalur, token, KUKI) == _buka(mode_ortu, jalur, token), jalur


# --- kartu beranda anak --------------------------------------------------------

def _anak(server, kelas):
    hasil = daftarkan(server.lembaga_id, kelas_sekolah=kelas)
    pasang_pin(hasil)
    return hasil, mulai(hasil)[1]


def _murid(server, token) -> str:
    kode, isi, _ = _ambil(server, "/murid", token)
    assert kode == 200
    return isi


def test_kartu_kelas_6_satu_tautan_ke_bahan(mode_ortu, terbuka):
    _hasil, token = _anak(mode_ortu, 6)
    isi = _murid(mode_ortu, token)
    assert isi.count('href="/tka/bahan"') == 1 and "Buka tryout TKA</a>" in isi
    assert ">Tryout TKA</h2>" in isi and "3 tryout, masing-masing 30 soal." in isi


def test_kartu_tanpa_kunci_nilai_atau_kata_kelemahan(mode_ortu, terbuka):
    hasil, _token = _anak(mode_ortu, 6)
    with database.buka() as kon:
        kartu = tka_kartu_anak.kartu_beranda(kon, hasil.siswa_id)
    assert kartu and "<form" not in kartu and "<script" not in kartu
    for kata in ("kunci", "nilai", "skor", "lemah", "gagal", "diagnos"):
        assert kata not in kartu.lower(), kata


@pytest.mark.parametrize("kelas", [1, 5])
def test_kelas_lain_tanpa_kartu_dan_byte_identik(mode_ortu, monkeypatch, tmp_path, kelas):
    _hasil, token = _anak(mode_ortu, kelas)
    tutup_tka(monkeypatch, tmp_path)
    tutup = _murid(mode_ortu, token)
    buka_tka(monkeypatch, tmp_path)
    assert _murid(mode_ortu, token) == tutup and "TKA" not in tutup


def test_tertutup_kelas_6_tanpa_kartu_dan_sisanya_byte_identik(mode_ortu, monkeypatch, tmp_path):
    hasil, token = _anak(mode_ortu, 6)
    tutup_tka(monkeypatch, tmp_path)
    tutup = _murid(mode_ortu, token)
    assert "/tka" not in tutup and "TKA" not in tutup
    buka_tka(monkeypatch, tmp_path)
    with database.buka() as kon:
        kartu = tka_kartu_anak.kartu_beranda(kon, hasil.siswa_id)
    assert kartu and _murid(mode_ortu, token).replace(kartu, "").replace(tka_kartu_anak.GAYA_KARTU, "") == tutup


TANDA = {nama: '<section id="uji-%s"></section>' % nama for nama in ("tka", "cek", "jadwal", "tugas", "harian")}


def _susunan(server, ada_paket: bool) -> str:
    with server.buka() as kon:
        siswa = database.tambah_siswa(kon, "Anak Sintetis", "P6", pemilik="guru")
        database.buat_sesi(kon, siswa, 1, level="P6")
        return student_pages.halaman_daftar_sesi_baru(
            kon, siswa, "Anak Sintetis", ada_paket=ada_paket, kartu_tka=TANDA["tka"], kartu_cek=TANDA["cek"],
            kartu_jadwal=TANDA["jadwal"], kartu_tugas=TANDA["tugas"], kartu_harian=TANDA["harian"]).decode()


def _urutan(isi: str) -> list:
    return sorted(TANDA, key=lambda nama: isi.index('id="uji-%s"' % nama))


def test_tanpa_paket_kartu_tka_paling_atas(server):
    isi = _susunan(server, ada_paket=False)
    assert isi.count('id="uji-tka"') == 1 and _urutan(isi)[0] == "tka"
    badan = isi.split("<main", 1)[1]
    assert badan.index('id="uji-tka"') < badan.index("st-kartu-baris")


def test_dengan_paket_kartu_tka_sesudah_jadwal_dan_tugas(server):
    isi = _susunan(server, ada_paket=True)
    assert isi.count('id="uji-tka"') == 1 and _urutan(isi)[:3] == ["jadwal", "tugas", "tka"]


# --- tanda ragu ----------------------------------------------------------------

def test_keterangan_ragu_terhubung_ke_kotak_centang(terbuka):
    isi = tka_tryout_pages._layar_kerja()
    assert '<input type="checkbox" id="tka-ragu" aria-describedby="tka-ragu-ket">' in isi
    assert re.search(r'<p id="tka-ragu-ket" class="[^"]+">Jawabanmu tetap dinilai\.</p>', isi)


def test_pembahasan_memberi_label_tadi_ragu():
    fungsi = SKRIP_TRYOUT.split("function pembahasan(")[1].split("function tampilHasil")[0]
    assert "keadaan.ragu[i]" in fungsi and "'Tadi ragu-ragu'" in fungsi and "tka-t-tadi-ragu" in fungsi
    penilaian = SKRIP_TRYOUT.split("function nilai(")[1].split("function batangKelompok")[0]
    assert "ragu" not in penilaian
    assert ".tka-t-tanda.tka-t-tadi-ragu{" in GAYA_TRYOUT


# --- benar/salah terisi sebagian ----------------------------------------------

def _fungsi(nama: str) -> str:
    return SKRIP_TRYOUT.split("function %s(" % nama)[1].split("\n  }\n")[0]


def test_penilaian_dan_terjawab_tidak_berubah():
    assert _fungsi("terjawab") == (
        "i) {\n    const j = keadaan.jawab[i];\n    if (j === null) return false;\n"
        "    return butir[i].bentuk === 'bs' ? j.every(v => v === 0 || v === 1) : j.length > 0;")
    assert _fungsi("nilai") == (
        "i) {\n    if (!terjawab(i)) return 'kosong';\n    const j = keadaan.jawab[i];\n"
        "    const k = kunci.kunci[i];\n    const tepat = butir[i].bentuk === 'bs'\n"
        "      ? j.every((v, n) => v === (k.indexOf(n) >= 0 ? 1 : 0))\n"
        "      : j.length === k.length && k.every(v => j.indexOf(v) >= 0);\n"
        "    return tepat ? 'benar' : 'keliru';")


def test_sebagian_dipakai_di_daftar_konfirmasi_dan_hasil():
    assert "butir[i].bentuk !== 'bs'" in _fungsi("sebagian")
    assert "tka-t-separuh" in _fungsi("tombolNomor") and "', belum lengkap'" in _fungsi("tombolNomor")
    assert "' soal belum lengkap.'" in _fungsi("kalimatSisa")
    for pemakai in ("tanyaSelesai", "tampilHasil"):
        assert "kalimatSisa(" in _fungsi(pemakai), pemakai
    assert "'Belum lengkap'" in _fungsi("pembahasan") and "belum lengkap" in _fungsi("tampilKosong")


def test_legenda_dan_gaya_belum_lengkap():
    assert '<li class="tka-t-l-separuh">Belum lengkap</li>' in tka_tryout_pages._layar_daftar_dan_yakin()
    assert ".tka-tryout button.tka-t-nomor.tka-t-separuh{" in GAYA_TRYOUT
    # aturan ragu sesudahnya: nomor yang ragu dan belum lengkap tetap amber, garisnya tetap putus-putus
    assert GAYA_TRYOUT.index("button.tka-t-nomor.tka-t-separuh{") < GAYA_TRYOUT.index("button.tka-t-nomor.tka-t-diragukan{")


# --- mutation ------------------------------------------------------------------

TES = Path(__file__).name
SALIN = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + (
    "conftest.py", "test_akun_ortu_http.py", "test_registration_ortu_http.py", "test_tka_soal.py", TES)


@pytest.mark.parametrize("berkas,ganti,tes", [
    ("tka_asal.py", [(' == [NILAI] and tka_soal.terbuka()', ' == [NILAI]')],
     "test_penanda_diabaikan_saat_tertutup or test_form_daftar_tertutup"),
    ("tka_asal.py", [('data.get(PARAMETER) == NILAI and tka_soal.terbuka()', 'data.get(PARAMETER) == NILAI')],
     "test_penanda_diabaikan_saat_tertutup or test_daftar_bertanda_saat_tertutup"),
    ("tka_kartu_anak.py", [(" or cek_gratis._kelas_siswa(kon, siswa_id) != tka_soal.KELAS_TKA", "")],
     "test_kelas_lain_tanpa_kartu"),
    ("tka_kartu_anak.py", [("not tka_soal.terbuka() or ", "")], "test_tertutup_kelas_6_tanpa_kartu"),
    ("registration_ortu_http.py", [("    if not tka_asal.isian_sah(data):\n", "    if False:\n")],
     "test_daftar_nilai_asing"),
    ("akun_ortu_http.py", [("            and tka_asal.isian_sah(data))", "            )")],
     "test_pin_nilai_asing"),
    ("tka_asal.py", [(' == NILAI_KUKI and tka_soal.terbuka()', ' == NILAI_KUKI')],
     "test_dari_kuki_diabaikan or test_tertutup_kuki_diabaikan"),
], ids=["terbuka_query", "terbuka_form", "kartu_kelas", "kartu_terbuka", "asing_daftar", "asing_pin", "terbuka_kuki"])
def test_guard_merah_saat_dimatikan(tmp_path, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN)
