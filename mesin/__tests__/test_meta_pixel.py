"""Meta Pixel untuk pengunjung dari iklan: format ID, halaman yang boleh memuat, halaman antara, dan kebijakan.

Data sintetis di tmp_path; ID Pixel contoh. Tidak ada jaringan keluar: skrip Meta hanya diperiksa sebagai teks.
"""
import base64
import hashlib
import logging
import os
import re
from pathlib import Path

import pytest

import funnel_http
import landing
import meta_pixel
import pantauan_asal
import sessions
import web
from akun_ortu_kit import daftarkan, pasang_pin
from harian_mutasi_kit import uji_mutasi
from pixel_kit import PIXEL, catat_asal_iklan, pasang_pixel, tanam_mentah
from test_akun_ortu_http import _identitas, keadaan, minta
from test_registration_ortu_http import (  # noqa: F401
    NAMA_ANAK, SANDI, WA, WA_NORMAL, _form, _post, _token_kuki, mode_ortu, server,
)

SELESAI = "/orang-tua/selesai-daftar"
PEMUAT = "https://connect.facebook.net/en_US/fbevents.js"
JEJAK_META = ("facebook", "fbq(", "fbevents")
ANGKA_ARAB = chr(0x661) * 15
ANGKA_LEBAR = chr(0xff11) * 15


@pytest.fixture
def pixel(mode_ortu):
    """ID tersimpan di DB sementara milik server uji."""
    pasang_pixel()


@pytest.fixture
def funnel(mode_ortu, monkeypatch):
    monkeypatch.setenv("FUNNEL_AKTIF", "1")
    return mode_ortu


def _ambil(server, jalur, **identitas):
    """(kode, isi, header) tanpa mengikuti pengalihan."""
    return minta(server, jalur, **identitas)


def _bebas_meta(isi, header):
    csp = header.get("Content-Security-Policy", "")
    for jejak in JEJAK_META:
        assert jejak not in isi and jejak not in csp, jejak


def _arahan(csp) -> dict:
    return dict((b.split(" ", 1) + [""])[:2] for b in (s.strip() for s in csp.split(";")) if b)


def _skrip(isi) -> list:
    return re.findall(r"<script>(.*?)</script>", isi, re.S)


def _hash_cocok(isi, csp):
    for skrip in _skrip(isi):
        nilai = base64.b64encode(hashlib.sha256(skrip.encode("utf-8")).digest()).decode("ascii")
        assert "'sha256-%s'" % nilai in _arahan(csp)["script-src"], skrip[:60]


def _polos(jalur_funnel: str, sumber: str) -> bytes:
    """Byte halaman funnel seperti sebelum ada Pixel."""
    return pantauan_asal.teruskan_sumber(funnel_http._halaman(jalur_funnel, funnel_http._dukungan()), sumber)


# --- format ID -----------------------------------------------------------------

@pytest.mark.parametrize("nilai", [
    "mati", "   ", "123456789", "1" * 21, "12345678901234a", " " + PIXEL, PIXEL + " ", PIXEL + "\n", "-" + PIXEL,
    ANGKA_ARAB, ANGKA_LEBAR, "1234567890');alert(1)//", '"><script>x()</script>',
])
def test_id_tidak_sah_mematikan_pixel(nilai):
    tanam_mentah(nilai)
    assert meta_pixel.id_pixel() is None
    assert meta_pixel.aktif() is False and meta_pixel.aktif_untuk("iklan") is False


@pytest.mark.parametrize("nilai", ["1234567890", "1" * 20, PIXEL])
def test_id_sah_menyalakan_hanya_untuk_iklan(nilai):
    pasang_pixel(nilai)
    assert meta_pixel.id_pixel() == nilai and meta_pixel.aktif_untuk("iklan") is True
    for sumber in ("ig", "langsung", "lain", "wa", "", "IKLAN"):
        assert meta_pixel.aktif_untuk(sumber) is False, sumber


def test_id_tidak_sah_dicatat_tanpa_nilai(caplog):
    tanam_mentah("rahasia-salah-tempel")
    with caplog.at_level(logging.WARNING):
        assert meta_pixel.id_pixel() is None
    assert "Meta Pixel" in caplog.text and "rahasia-salah-tempel" not in caplog.text


@pytest.mark.parametrize("keadaan_awal", ["belum_diisi", "dimatikan"])
def test_id_kosong_tidak_dicatat(caplog, keadaan_awal):
    if keadaan_awal == "dimatikan":
        pasang_pixel()
        pasang_pixel("")
    with caplog.at_level(logging.WARNING):
        assert meta_pixel.id_pixel() is None
    assert "Meta Pixel" not in caplog.text


def test_env_lama_tidak_menyalakan_pixel(monkeypatch):
    monkeypatch.setenv("META_PIXEL_ID", PIXEL)
    assert meta_pixel.id_pixel() is None


# --- fungsi penyisip dan CSP ---------------------------------------------------

def test_sisipkan_tanpa_penutup_badan_membiarkan_utuh():
    pasang_pixel()
    isi = b"<html><p>tanpa penutup</p>"
    assert meta_pixel.sisipkan_pageview(isi) == isi


def test_sisipkan_saat_mati_membiarkan_utuh():
    isi = b"<html><body></body></html>"
    assert meta_pixel.sisipkan_pageview(isi) == isi


def test_longgarkan_csp_menambah_tepat_tiga_arahan():
    dasar = web.csp_tautan(b"<html><body><script>a()</script></body></html>")
    lama, baru = _arahan(dasar), _arahan(meta_pixel.longgarkan_csp(dasar))
    assert set(lama) == set(baru)
    assert baru["script-src"] == lama["script-src"] + " https://connect.facebook.net"
    assert baru["img-src"] == lama["img-src"] + " https://www.facebook.com"
    assert baru["connect-src"] == "'self' https://www.facebook.com"
    assert sorted(k for k in lama if lama[k] != baru[k]) == ["connect-src", "img-src", "script-src"]
    tanpa_sendiri = _arahan(meta_pixel.longgarkan_csp(dasar, koneksi_sendiri=False))
    assert tanpa_sendiri["connect-src"] == "https://www.facebook.com"


@pytest.mark.parametrize("hilang", ["script-src", "img-src", "connect-src"])
def test_longgarkan_csp_gagal_terlihat_bila_arahan_hilang(hilang):
    csp = "; ".join("%s 'self'" % n for n in ("script-src", "img-src", "connect-src") if n != hilang)
    with pytest.raises(ValueError):
        meta_pixel.longgarkan_csp(csp)


# --- halaman depan -------------------------------------------------------------

@pytest.mark.parametrize("jalur", ["/", "/cek-kemampuan"])
def test_pengunjung_iklan_dimuati_pageview(funnel, pixel, jalur):
    kode, isi, header = _ambil(funnel, jalur + "?dari=iklan")
    csp = header["Content-Security-Policy"]
    assert kode == 200 and PEMUAT in isi and "<noscript" not in isi and "<form" not in isi
    urutan = [isi.index(t) for t in (
        "fbq('set','autoConfig',false,'%s');" % PIXEL, "fbq('init','%s');" % PIXEL, "fbq('track','PageView');")]
    assert urutan == sorted(urutan)
    assert isi.count("fbq('init'") == 1 and isi.count("fbq('track'") == 1 and "CompleteRegistration" not in isi
    assert int(header["Content-Length"]) == len(isi.encode("utf-8"))
    assert "https://connect.facebook.net" in _arahan(csp)["script-src"]
    assert _arahan(csp)["img-src"].endswith("https://www.facebook.com")
    assert _arahan(csp)["connect-src"] == "'self' https://www.facebook.com"
    _hash_cocok(isi, csp)
    sisipan = "<script>%s</script>" % [s for s in _skrip(isi) if "fbevents" in s][0]
    assert isi.replace(sisipan, "").encode("utf-8") == _polos("/cek-kemampuan", "iklan")


@pytest.mark.parametrize("simpanan", ["belum_diisi", "dimatikan", "salah"])
@pytest.mark.parametrize("jalur", ["/", "/cek-kemampuan"])
def test_pixel_mati_byte_dan_csp_identik(funnel, simpanan, jalur):
    if simpanan == "dimatikan":
        pasang_pixel()
        pasang_pixel("")
    elif simpanan == "salah":
        tanam_mentah("salah")
    kode, isi, header = funnel.minta(jalur + "?dari=iklan", biner=True)
    harap = _polos("/cek-kemampuan", "iklan")
    assert kode == 200 and isi == harap
    assert header["Content-Security-Policy"] == web.csp_tautan(harap)


@pytest.mark.parametrize("query", ["", "?dari=ig", "?dari=facebookads", "?dari=wa&x=abc"])
@pytest.mark.parametrize("jalur", ["/", "/cek-kemampuan"])
def test_sumber_lain_tidak_dimuati(funnel, pixel, jalur, query):
    kode, isi, header = _ambil(funnel, jalur + query)
    assert kode == 200
    _bebas_meta(isi, header)


@pytest.mark.parametrize("peran", ["ortu", "murid", "mode_anak", "guru", "admin"])
@pytest.mark.parametrize("jalur", ["/", "/cek-kemampuan"])
def test_pengunjung_masuk_tidak_dimuati(funnel, pixel, jalur, peran):
    hasil = daftarkan(funnel.lembaga_id)
    pasang_pin(hasil)
    _, isi, header = _ambil(funnel, jalur + "?dari=iklan", **_identitas(hasil, peran))
    _bebas_meta(isi, header)


@pytest.mark.parametrize("jalur", [
    "/paket-coba", "/contoh-peta-kemampuan", "/contoh-peta-kemampuan/lembar", "/contoh-laporan-perkembangan",
    "/masuk", "/rute-tidak-ada",
])
def test_halaman_publik_lain_tidak_dimuati(funnel, pixel, jalur):
    _, isi, header = _ambil(funnel, jalur + "?dari=iklan")
    _bebas_meta(isi, header)


@pytest.mark.parametrize("jalur", ["/", "/cek-kemampuan"])
def test_funnel_mati_tidak_dimuati(mode_ortu, pixel, jalur):
    _, isi, header = _ambil(mode_ortu, jalur + "?dari=iklan")
    _bebas_meta(isi, header)


# --- formulir, PIN, dan halaman anak -------------------------------------------

def test_formulir_daftar_tidak_pernah_memuat_meta(funnel, pixel):
    kode, isi, header = _ambil(funnel, "/daftar?dari=iklan")
    assert kode == 200 and 'name="dari" value="iklan"' in isi
    _bebas_meta(isi, header)
    for ubah in (dict(sandi="pendek"), dict(setuju="0"), dict(token_form="palsu"), dict(asing="1")):
        _, isi, header = _post(funnel, _form(funnel, **{"dari": "iklan", **ubah}), "/daftar?dari=iklan")
        assert "Location" not in header, ubah
        _bebas_meta(isi, header)


def test_formulir_nomor_terdaftar_tidak_memuat_meta(funnel, pixel):
    assert _post(funnel, _form(funnel, dari="iklan"))[0] == 303
    kode, isi, header = _post(funnel, _form(funnel, dari="iklan"))
    assert kode == 200 and "Set-Cookie" not in header
    _bebas_meta(isi, header)


@pytest.mark.parametrize("peran,jalur", [
    ("ortu", "/orang-tua/pin"), ("ortu", "/orang-tua"), ("mode_anak", "/orang-tua/kunci"), ("murid", "/murid"),
    ("mode_anak", "/murid"), ("guru", "/guru"),
])
def test_halaman_akun_dan_anak_tidak_memuat_meta(funnel, pixel, peran, jalur):
    hasil = daftarkan(funnel.lembaga_id)
    pasang_pin(hasil)
    kode, isi, header = _ambil(funnel, jalur + "?dari=iklan", **_identitas(hasil, peran))
    assert kode in (200, 303, 404)
    _bebas_meta(isi, header)


# --- sesudah daftar ------------------------------------------------------------

def test_daftar_dari_iklan_ke_halaman_antara(funnel, pixel):
    kode, _, header = _post(funnel, _form(funnel, dari="iklan"))
    assert (kode, header["Location"]) == (303, SELESAI) and "osn_sesi=" in header["Set-Cookie"]


@pytest.mark.parametrize("sumber", ["", "ig", "wa", "facebookads"])
def test_daftar_sumber_lain_langsung_ke_pin(funnel, pixel, sumber):
    kode, _, header = _post(funnel, _form(funnel, dari=sumber))
    assert (kode, header["Location"]) == (303, "/orang-tua/pin")


def test_daftar_dari_iklan_saat_pixel_mati_langsung_ke_pin(funnel):
    kode, _, header = _post(funnel, _form(funnel, dari="iklan"))
    assert (kode, header["Location"]) == (303, "/orang-tua/pin")


def _daftar_iklan(funnel) -> str:
    kode, _, header = _post(funnel, _form(funnel, dari="iklan"))
    assert kode == 303
    return _token_kuki(header)


def test_halaman_antara_isi_dan_tanpa_data_pribadi(funnel, pixel):
    token = _daftar_iklan(funnel)
    principal = sessions.ambil_principal(token)
    kode, isi, _ = _ambil(funnel, SELESAI, token=token)
    assert kode == 200 and "Akun Bunda sudah jadi" in isi
    assert "Satu langkah lagi: buat PIN supaya halaman Bunda tertutup saat anak belajar." in isi
    assert re.search(r'<a [^>]*href="/orang-tua/pin">Buat PIN</a>', isi) and "<form" not in isi
    rahasia = (NAMA_ANAK, "Raka", WA, WA_NORMAL, WA_NORMAL[2:], SANDI, principal.id_akun, principal.pengguna,
               "akun_", "ortu_", "anak_")
    for satu in rahasia:
        assert satu not in isi, satu


def test_halaman_antara_skrip_sekali_dan_lanjut_otomatis(funnel, pixel):
    _, isi, _ = _ambil(funnel, SELESAI, token=_daftar_iklan(funnel))
    meta = [s for s in _skrip(isi) if "fbq(" in s]
    lanjut = [s for s in _skrip(isi) if "location.replace('/orang-tua/pin')" in s]
    assert len(meta) == 1 and len(lanjut) == 1 and "fbq" not in lanjut[0] and "1500" in lanjut[0]
    assert "fbq('track','CompleteRegistration');" in meta[0] and "PageView" not in isi
    assert meta[0].index("'autoConfig',false") < meta[0].index("fbq('init','%s');" % PIXEL)
    urutan = [meta[0].index(t) for t in (
        "try{", "sessionStorage.getItem", "sessionStorage.setItem", "catch(e){}", "fbevents")]
    assert urutan == sorted(urutan)


def test_halaman_antara_header_dan_csp_ketat(funnel, pixel):
    kode, isi, header = _ambil(funnel, SELESAI, token=_daftar_iklan(funnel))
    assert kode == 200 and header["Cache-Control"] == "no-store"
    assert header["Referrer-Policy"] == "no-referrer" and header["X-Frame-Options"] == "DENY"
    assert "noindex" in header["X-Robots-Tag"] and int(header["Content-Length"]) == len(isi.encode("utf-8"))
    csp = _arahan(header["Content-Security-Policy"])
    assert csp["default-src"] == "'none'" and csp["connect-src"] == "https://www.facebook.com"
    assert "https://connect.facebook.net" in csp["script-src"] and "unsafe" not in csp["script-src"]
    assert "https://www.facebook.com" in csp["img-src"] and csp["frame-ancestors"] == "'none'"
    _hash_cocok(isi, header["Content-Security-Policy"])


def test_halaman_antara_mati_ke_pin(funnel):
    principal = daftarkan(funnel.lembaga_id).principal
    catat_asal_iklan(principal.id_akun)
    token = sessions.buat_dari_principal(principal)
    kode, isi, header = _ambil(funnel, SELESAI, token=token)
    assert (kode, header["Location"]) == (303, "/orang-tua/pin") and not isi


def test_halaman_antara_sudah_punya_pin_ke_beranda(funnel, pixel):
    hasil = daftarkan(funnel.lembaga_id)
    pasang_pin(hasil)
    catat_asal_iklan(hasil.principal.id_akun)
    kode, isi, header = _ambil(funnel, SELESAI, token=sessions.buat_dari_principal(hasil.principal))
    assert (kode, header["Location"]) == (303, "/orang-tua") and not isi


@pytest.mark.parametrize("sumber", ["ig", "langsung", "lain", "wa", "google", "guru"])
def test_halaman_antara_akun_sumber_lain_tanpa_jejak_meta(funnel, pixel, sumber):
    principal = daftarkan(funnel.lembaga_id).principal
    catat_asal_iklan(principal.id_akun, sumber)
    kode, isi, header = _ambil(funnel, SELESAI, token=sessions.buat_dari_principal(principal))
    assert (kode, header["Location"]) == (303, "/orang-tua/pin") and not isi
    _bebas_meta(isi, header)


def test_halaman_antara_akun_tanpa_catatan_asal_tanpa_jejak_meta(funnel, pixel):
    principal = daftarkan(funnel.lembaga_id).principal
    kode, isi, header = _ambil(funnel, SELESAI, token=sessions.buat_dari_principal(principal))
    assert (kode, header["Location"]) == (303, "/orang-tua/pin") and not isi
    _bebas_meta(isi, header)


def test_halaman_antara_pantauan_rusak_tanpa_jejak_meta(funnel, pixel, caplog):
    principal = daftarkan(funnel.lembaga_id).principal
    catat_asal_iklan(principal.id_akun)
    Path(os.environ["PANTAUAN_DB"]).write_bytes(b"bukan sqlite " * 64)
    with caplog.at_level(logging.WARNING):
        kode, isi, header = _ambil(funnel, SELESAI, token=sessions.buat_dari_principal(principal))
    assert (kode, header["Location"]) == (303, "/orang-tua/pin") and not isi
    _bebas_meta(isi, header)
    assert principal.id_akun not in caplog.text


def test_sumber_akun_baca_saja(tmp_path, monkeypatch):
    berkas = tmp_path / "belum-ada.db"
    monkeypatch.setenv("PANTAUAN_DB", str(berkas))
    id_akun = "akun_" + "a" * 32
    assert pantauan_asal.sumber_akun(id_akun) is None and not berkas.exists()
    catat_asal_iklan(id_akun)
    assert pantauan_asal.sumber_akun(id_akun) == "iklan"
    assert pantauan_asal.sumber_akun("akun_" + "b" * 32) is None


@pytest.mark.parametrize("peran", ["anonim", "ortu_basic", "murid", "mode_anak", "guru", "admin"])
@pytest.mark.parametrize("hidup", [False, True], ids=["mati", "hidup"])
def test_akses_peran_lain_sama_dengan_pin(funnel, peran, hidup):
    if hidup:
        pasang_pixel()
    hasil = daftarkan(funnel.lembaga_id)
    pasang_pin(hasil)
    catat_asal_iklan(hasil.principal.id_akun)
    identitas = _identitas(hasil, peran)
    awal = keadaan(funnel)
    pin = minta(funnel, "/orang-tua/pin", **identitas)
    antara = minta(funnel, SELESAI, **identitas)
    assert (antara[0], antara[1], antara[2].get("Location")) == (pin[0], pin[1], pin[2].get("Location"))
    assert antara[0] in (303, 404)
    _bebas_meta(antara[1], antara[2])
    assert keadaan(funnel) == awal


# --- kebijakan privasi: satu teks, tidak bergantung pada ID Pixel --------------

PENYANGKALAN_LAMA = ("penyedia AI untuk fitur tersebut dan penyedia font tampilan,",
                     "<li>Tidak ada cookie pelacak atau analitik pihak ketiga.</li>")
KALIMAT_IKLAN = (
    "<h2>Iklan Jagomat</h2>",
    "Diperbarui 31 Desember 2026 (email orang tua untuk kabar layanan; Meta Pixel untuk pengunjung dari iklan).",
    "Selain penyedia AI untuk fitur tersebut, penyedia font tampilan, dan Meta seperti dijelaskan di bagian "
    '"Iklan Jagomat", tidak ada pihak ketiga untuk iklan, pelacakan, atau analitik.',
    "Tidak ada cookie pelacak atau analitik pihak ketiga selain Meta Pixel untuk pengunjung dari iklan; "
    "tidak pernah dipasang di halaman belajar anak.",
    "halaman depan dan halaman sesudah pendaftaran berhasil dapat memuat Meta Pixel.",
    "Bila Meta Pixel dimuat, Meta menerima data teknis seperti alamat IP, jenis peramban, cookie, alamat halaman, "
    "dan tanda bahwa pendaftaran berhasil",
    "Jagomat tidak mengirim nama, nomor WhatsApp, kelas, jawaban, atau data belajar anak.",
    "Pixel tidak dipasang di formulir pendaftaran, halaman PIN, dan halaman belajar anak.",
    "Pengunjung yang tidak datang dari tautan iklan tidak dimuati Pixel.",
    "Tidak ada pihak ketiga lain yang dapat melihat data anak untuk iklan",
)


def _teks(isi: bytes) -> str:
    return " ".join(isi.decode("utf-8").split())


@pytest.mark.parametrize("akun_ortu", [False, True])
def test_kebijakan_selalu_memuat_iklan_jagomat(akun_ortu):
    teks = _teks(landing.halaman_kebijakan(akun_ortu=akun_ortu))
    for kalimat in KALIMAT_IKLAN:
        assert kalimat in teks, kalimat
    for kalimat in PENYANGKALAN_LAMA + (PEMUAT, "Diperbarui 28 Desember 2026"):
        assert kalimat not in teks, kalimat


@pytest.mark.parametrize("akun_ortu", [False, True])
def test_kebijakan_sama_dengan_atau_tanpa_pixel(akun_ortu):
    mati = landing.halaman_kebijakan(akun_ortu=akun_ortu)
    pasang_pixel()
    assert landing.halaman_kebijakan(akun_ortu=akun_ortu) == mati


def test_rute_kebijakan_tidak_memuat_pixel(funnel, pixel):
    _, isi, header = _ambil(funnel, "/kebijakan-privasi?dari=iklan")
    assert "Iklan Jagomat" in isi and "fbevents" not in isi and "fbq(" not in isi
    assert "facebook" not in header.get("Content-Security-Policy", "")


# --- mutation ------------------------------------------------------------------

TES = Path(__file__).name
SALIN = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + (
    "conftest.py", "test_registration_ortu_http.py", "test_akun_ortu_http.py", TES)


@pytest.mark.parametrize("berkas,ganti,tes", [
    ("meta_pixel.py", [("return sumber == SUMBER_IKLAN and aktif()", "return aktif()")],
     "test_sumber_lain_tidak_dimuati or test_daftar_sumber_lain"),
    ("meta_pixel_atur.py", [("if type(nilai) is str and POLA_ID.fullmatch(nilai):", "if type(nilai) is str:")],
     "test_id_tidak_sah"),
    ("akun_ortu_http.py", [("if sumber == meta_pixel.SUMBER_IKLAN else None", "if True else None")],
     "test_halaman_antara_akun_sumber_lain or test_halaman_antara_akun_tanpa_catatan"),
    ("funnel_http.py", [(" and penangan._identitas() is None:", ":")], "test_pengunjung_masuk"),
    ("funnel_http.py", [("if halaman_depan and kode == 200:", "if True:")],
     "test_halaman_publik_lain or test_funnel_mati"),
    ("akun_ortu_http.py", [("if sudah_punya_pin:", "if False:")], "test_halaman_antara_sudah_punya_pin"),
    ("akun_ortu_http.py", [("koneksi_sendiri=False", "koneksi_sendiri=True")], "test_halaman_antara_header"),
], ids=["sumber", "format_id", "sumber_akun", "anonim", "halaman_depan", "sudah_pin", "connect_src"])
def test_guard_merah_saat_dimatikan(tmp_path, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN)
