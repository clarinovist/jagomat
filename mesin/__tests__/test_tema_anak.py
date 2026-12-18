"""Pilihan tampilan anak (Ikut HP / Terang / Gelap): kuki, penerapan ke CSS gelap, kontrol di beranda, dan rute POST.

Data sintetis; tanpa DB asli. Rute memakai server HTTP sungguhan (kit cek_http_kit); halaman admin/guru dibuktikan tidak ikut berubah.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

import database
import design_tokens as T
import gelap_dasar
import student_pages
import tema_anak
from cek_http_kit import minta_mentah, server  # noqa: E402,F401
from harian_kit import SANDI, buat_murid, hidup, jam, mati  # noqa: E402,F401

MEDIA = gelap_dasar.MEDIA_GELAP
KUKI_GELAP = {"Cookie": "jagomat_tema=gelap"}
KUKI_TERANG = {"Cookie": "jagomat_tema=terang"}
PREFERENSI = "prefers-color-scheme"
POLA_KONTROL = re.compile(r'<form class="murid-tampilan-st".*?</form>', re.S)


def _head(isi: str) -> str:
    return isi.split("</head>", 1)[0]


def _body(isi: str) -> str:
    return isi.split("</head>", 1)[1]


# --- baca -------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("header", ["", "a=b", "jagomat_tema=ungu", "jagomat_tema=", "jagomat_tema=SISTEM", ";;==;", "\x00\xff"])
def test_baca_tanpa_kuki_nilai_asing_atau_header_rusak_jatuh_ke_sistem(header):
    assert tema_anak.baca(header) == "sistem"


@pytest.mark.parametrize("nilai", ["terang", "gelap"])
def test_baca_mengenali_terang_dan_gelap_di_antara_kuki_lain(nilai):
    assert tema_anak.baca(f"osn_sesi=abc; jagomat_tema={nilai}; lain=1") == nilai


def test_baca_nilai_sistem_di_kuki_dianggap_sistem():
    assert tema_anak.baca("jagomat_tema=sistem") == "sistem"


# --- header_cookie ----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("tema", ["terang", "gelap"])
def test_header_cookie_memasang_kuki_setahun_tanpa_secure_di_http(tema):
    header = tema_anak.header_cookie(tema, https=False)

    assert header == f"jagomat_tema={tema}; Path=/; Max-Age=31536000; HttpOnly; SameSite=Lax"


def test_header_cookie_menambah_secure_di_https():
    assert tema_anak.header_cookie("gelap", https=True).endswith("; Secure")


def test_header_cookie_sistem_menghapus_kuki():
    header = tema_anak.header_cookie("sistem", https=False)

    assert header.startswith("jagomat_tema=;") and "Max-Age=0" in header and "Path=/" in header


@pytest.mark.parametrize("tema", ["", "ungu", "Gelap", None])
def test_header_cookie_menolak_nilai_di_luar_pilihan(tema):
    with pytest.raises(ValueError):
        tema_anak.header_cookie(tema, https=False)


# --- terapkan ---------------------------------------------------------------------------------------------------

def _halaman_uji(css_dalam_head: str = None, body: str = "<p>isi</p>"):
    css = css_dalam_head if css_dalam_head is not None else f"{MEDIA} {{ body {{ color: red; }} }}"
    return f"<html><head><style>{css}</style></head><body>{body}</body></html>"


@pytest.mark.parametrize("bentuk", [str, bytes])
def test_terapkan_sistem_mengembalikan_objek_yang_sama(bentuk):
    isi = bentuk(_halaman_uji()) if bentuk is str else _halaman_uji().encode()

    assert tema_anak.terapkan(isi, "sistem") is isi


def test_terapkan_gelap_membuat_aturan_gelap_selalu_berlaku_di_layar():
    hasil = tema_anak.terapkan(_halaman_uji(), "gelap")

    assert PREFERENSI not in _head(hasil)
    assert "@media screen { body { color: red; } }" in _head(hasil)


def test_terapkan_terang_mematikan_aturan_gelap():
    hasil = tema_anak.terapkan(_halaman_uji(), "terang")

    assert PREFERENSI not in _head(hasil) and "@media not all { body" in _head(hasil)


def test_terapkan_mengganti_setiap_kemunculan_di_head():
    css = f"{MEDIA} {{ a {{ b: c; }} }} {MEDIA} {{ d {{ e: f; }} }}"

    hasil = tema_anak.terapkan(_halaman_uji(css), "gelap")

    assert hasil.count("@media screen {") == 2 and PREFERENSI not in hasil


@pytest.mark.parametrize("tema", ["gelap", "terang"])
def test_terapkan_tidak_menyentuh_body_termasuk_teks_yang_mirip_media_gelap(tema):
    body = f"<p>Tulis {MEDIA} di buku</p>"
    isi = _halaman_uji(body=body)

    hasil = tema_anak.terapkan(isi, tema)

    assert _body(hasil) == _body(isi) and MEDIA in _body(hasil)


def test_terapkan_mengikuti_tipe_bytes_pengirim():
    hasil = tema_anak.terapkan(_halaman_uji().encode(), "gelap")

    assert isinstance(hasil, bytes) and b"@media screen {" in hasil and PREFERENSI.encode() not in hasil


def test_terapkan_tanpa_penutup_head_tidak_mengubah_apa_pun():
    potongan = f"<p>{MEDIA}</p>"

    assert tema_anak.terapkan(potongan, "gelap") == potongan


def test_terapkan_hanya_sampai_penutup_head_pertama():
    isi = f"<head><style>{MEDIA} {{}}</style></head><body>{MEDIA}</body></head>{MEDIA}"

    hasil = tema_anak.terapkan(isi, "terang")

    assert hasil.count(MEDIA) == 2 and hasil.count("@media not all") == 1


def test_terapkan_tema_asing_tidak_mengubah_halaman():
    isi = _halaman_uji()

    assert tema_anak.terapkan(isi, "ungu") is isi


# --- kontrol di beranda -----------------------------------------------------------------------------------------

@pytest.fixture()
def db(tmp_path, monkeypatch):
    jalur = tmp_path / "tema.db"
    database.siapkan(jalur)
    monkeypatch.setattr(database, "BAWAAN", jalur)
    return jalur


def _beranda(tema="sistem", **kw) -> str:
    with database.buka() as kon:
        siswa = database.tambah_siswa(kon, "Anak Demo", tingkat="P4", pemilik="guru")
        return student_pages.halaman_daftar_sesi_baru(kon, siswa, "Anak Demo", tema=tema, **kw).decode()


def _tombol(isi: str) -> dict:
    kontrol = POLA_KONTROL.search(isi).group(0)
    return {nilai: tag for tag, nilai in re.findall(r'(<button [^>]*value="(\w+)"[^>]*>)', kontrol)}


def test_kontrol_ada_sekali_dengan_tiga_tombol_berlabel(db):
    isi = _beranda()
    kontrol = POLA_KONTROL.findall(isi)

    assert len(kontrol) == 1 and isi.count("murid-tampilan-st\"") == 1
    assert 'method="post" action="/murid/tampilan"' in kontrol[0] and "Tampilan" in kontrol[0]
    for nilai, label in (("sistem", "Ikut HP"), ("terang", "Terang"), ("gelap", "Gelap")):
        assert f'name="tema" value="{nilai}"' in kontrol[0] and label in kontrol[0]
    assert kontrol[0].count("<svg") == 3 and kontrol[0].count('aria-hidden="true"') >= 3


@pytest.mark.parametrize("tema", tema_anak.PILIHAN)
def test_hanya_tombol_tema_aktif_bertanda_pressed(db, tema):
    tombol = _tombol(_beranda(tema=tema))

    assert set(tombol) == set(tema_anak.PILIHAN)
    assert [n for n, tag in tombol.items() if 'aria-pressed="true"' in tag] == [tema]
    assert all('aria-pressed="false"' in tag for n, tag in tombol.items() if n != tema)


def test_kontrol_di_bawah_semua_kartu_dan_sebelum_kaki(db):
    isi = _beranda()

    assert isi.index("murid-tampilan-st\"") < isi.index("<footer")
    assert isi.index("murid-tampilan-st\"") > isi.index("murid-grid-st")


def test_kontrol_muncul_juga_di_beranda_dengan_paket_les(db):
    isi = _beranda(ada_paket=True, info_les="Les Senin")

    assert len(POLA_KONTROL.findall(isi)) == 1


def test_kontrol_hanya_di_beranda_bukan_di_lembar_tugas_atau_harian():
    import harian_pages
    import tugas_anak_pages

    lembar = tugas_anak_pages.bungkus_halaman("Uji", "<p>isi</p>", kembali="/murid", label_kembali="Beranda").decode()

    assert "murid-tampilan-st" not in lembar and "murid-tampilan-st" not in harian_pages.halaman_gagal_siapkan().decode()


def test_gaya_kontrol_memakai_token_dan_pasangan_gelapnya_lewat_media_dasar():
    terang, gelap = tema_anak.GAYA_KONTROL, tema_anak.GAYA_KONTROL_GELAP

    assert T.TARGET_SENTUH in terang and T.RADIUS_PIL in terang and "grid-template-columns: repeat(3, minmax(0, 1fr))" in terang
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", Path(tema_anak.__file__).read_text(encoding="utf-8"))
    assert gelap.count(MEDIA) == 1 and gelap.count("@media") == 1
    for token in (T.MALAM_KARTU, T.MALAM_BATAS_PILIHAN, T.MALAM_TEKS, T.MALAM_AKSEN_LATAR, T.MALAM_AKSEN):
        assert token in gelap


def test_beranda_memuat_gaya_kontrol_sekali(db):
    isi = _beranda()

    assert isi.count(tema_anak.GAYA_KONTROL) == 1 and isi.count(tema_anak.GAYA_KONTROL_GELAP) == 1


# --- rute POST /murid/tampilan ----------------------------------------------------------------------------------

@pytest.fixture()
def murid(server):
    return buat_murid(server, "murid-tema", "Anak Tema")


def _kirim(server, akun, data, headers=None):
    return minta_mentah(server, tema_anak.ALAMAT, akun, data, headers)


@pytest.mark.parametrize("tema", ["gelap", "terang"])
def test_post_sah_mengalihkan_ke_beranda_dan_memasang_kuki(server, murid, tema):
    kode, _isi, tajuk = _kirim(server, murid.akun, {"tema": tema})

    assert kode == 303 and tajuk["Location"] == "/murid"
    assert tajuk["Set-Cookie"] == tema_anak.header_cookie(tema, https=False)


def test_post_sistem_menghapus_kuki(server, murid):
    kode, _isi, tajuk = _kirim(server, murid.akun, {"tema": "sistem"})

    assert kode == 303 and "Max-Age=0" in tajuk["Set-Cookie"] and tajuk["Set-Cookie"].startswith("jagomat_tema=;")


def test_post_lewat_https_proxy_menambah_secure(server, murid):
    _kode, _isi, tajuk = _kirim(server, murid.akun, {"tema": "gelap"}, {"X-Forwarded-Proto": "https"})

    assert tajuk["Set-Cookie"].endswith("; Secure")


@pytest.mark.parametrize("data", [
    {"tema": "ungu"}, {"tema": ""}, {"tema": "GELAP"}, {}, {"lain": "gelap"}, {"tema": "gelap", "lebih": "1"},
])
def test_post_tidak_sah_ditolak_400_tanpa_kuki(server, murid, data):
    kode, _isi, tajuk = _kirim(server, murid.akun, data)

    assert kode == 400 and "Set-Cookie" not in tajuk


def test_post_tema_ganda_ditolak_tanpa_kuki(server, murid):
    kode, _isi, tajuk = _kirim(server, murid.akun, {"tema": ["gelap", "terang"]})

    assert kode == 400 and "Set-Cookie" not in tajuk


def test_post_tanpa_sesi_ditolak_seperti_rute_murid_lain_tanpa_kuki(server, murid):
    kode, _isi, tajuk = _kirim(server, None, {"tema": "gelap"})
    kode_tetangga, _i, _t = minta_mentah(server, "/murid/kerjakan/1", None, {"aksi": "simpan"})

    assert kode == kode_tetangga == 401 and "Set-Cookie" not in tajuk


def test_post_dari_peran_guru_ditolak_tanpa_kuki(server, murid):
    from http_test_kit import SANDI_GURU

    kode, _isi, tajuk = _kirim(server, ("guru", SANDI_GURU), {"tema": "gelap"})

    assert kode == 401 and "Set-Cookie" not in tajuk


def test_post_lintas_situs_ditolak_tanpa_kuki(server, murid):
    kode, _isi, tajuk = _kirim(server, murid.akun, {"tema": "gelap"}, {"Sec-Fetch-Site": "cross-site"})

    assert kode == 403 and "Set-Cookie" not in tajuk


def test_post_tidak_menulis_tabel_belajar(server, murid):
    def hitung():
        with server.buka() as kon:
            return tuple(kon.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("siswa", "sesi", "sesi_soal"))

    sebelum = hitung()

    _kirim(server, murid.akun, {"tema": "gelap"})

    assert hitung() == sebelum


# --- GET /murid mengikuti kuki ----------------------------------------------------------------------------------

def _beranda_http(server, murid, headers=None) -> str:
    kode, isi, _t = minta_mentah(server, "/murid", murid.akun, None, headers)
    assert kode == 200
    return isi


def test_beranda_kuki_gelap_membuat_css_gelap_selalu_berlaku(server, murid):
    isi = _beranda_http(server, murid, KUKI_GELAP)

    assert PREFERENSI not in _head(isi) and "@media screen {" in _head(isi)
    assert _tombol(isi)["gelap"].count('aria-pressed="true"') == 1


def test_beranda_kuki_terang_mematikan_css_gelap(server, murid):
    isi = _beranda_http(server, murid, KUKI_TERANG)

    assert PREFERENSI not in _head(isi) and "@media not all {" in _head(isi)
    assert _tombol(isi)["terang"].count('aria-pressed="true"') == 1


@pytest.mark.parametrize("headers", [None, {"Cookie": "jagomat_tema=ungu"}, {"Cookie": "jagomat_tema=sistem"}])
def test_beranda_tanpa_kuki_sah_ikut_perangkat_dan_byte_identik(server, murid, headers):
    dasar = _beranda_http(server, murid)

    isi = _beranda_http(server, murid, headers)

    assert isi == dasar and MEDIA in _head(isi) and _tombol(isi)["sistem"].count('aria-pressed="true"') == 1


def test_beranda_gelap_hanya_beda_di_media_head_dan_tanda_pressed(server, murid):
    sistem, gelap = _beranda_http(server, murid), _beranda_http(server, murid, KUKI_GELAP)

    assert _head(gelap) == _head(sistem).replace(MEDIA, "@media screen")
    assert POLA_KONTROL.sub("", _body(gelap)) == POLA_KONTROL.sub("", _body(sistem))


def test_latihan_harian_lewat_http_ikut_kuki_tema(hidup, murid):
    jalur = "/murid/latihan-harian"
    tanpa = minta_mentah(hidup, jalur, murid.akun)
    gelap = minta_mentah(hidup, jalur, murid.akun, None, KUKI_GELAP)
    terang = minta_mentah(hidup, jalur, murid.akun, None, KUKI_TERANG)

    assert tanpa[0] == gelap[0] == terang[0] == 200 and MEDIA in _head(tanpa[1])
    assert PREFERENSI not in _head(gelap[1]) and "@media screen {" in _head(gelap[1])
    assert PREFERENSI not in _head(terang[1]) and "@media not all {" in _head(terang[1])
    assert _body(gelap[1]) == _body(tanpa[1])


class _PenanganTiruan:
    """`web.Penangan._kirim` tanpa soket: hanya mencatat badan yang ditulis dan Content-Length."""

    def __init__(self, path: str, cookie: str):
        import io
        import web

        self.path, self.headers, self.wfile, self.panjang = path, {"Cookie": cookie}, io.BytesIO(), None
        self._kirim = web.Penangan._kirim.__get__(self)
        self._jalur_kredensial = lambda: False
        self.send_response = lambda kode, pesan=None: None
        self.end_headers = lambda: None

    def send_header(self, nama, nilai):
        if nama == "Content-Length":
            self.panjang = int(nilai)


def _kirim_biasa(jalur: str, cookie: str, isi: bytes) -> bytes:
    penangan = _PenanganTiruan(jalur, cookie)
    penangan._kirim(isi)
    badan = penangan.wfile.getvalue()
    assert penangan.panjang == len(badan)
    return badan


@pytest.mark.parametrize("jalur", ["/murid/tugas/1/kirim", "/murid/lomba/uji", "/murid/paket-selesai"])
def test_pengirim_biasa_menerapkan_tema_pada_lembar_tugas_dan_latihan_lomba(jalur):
    import contest_pages
    from tugas_anak_pages import bungkus_halaman

    halaman = (bungkus_halaman("Uji", "<p>isi</p>", kembali="/murid", label_kembali="Beranda"),
               contest_pages.dokumen("Uji", "<p>isi</p>"))
    for isi in halaman:
        gelap = _kirim_biasa(jalur + "?x=1", "jagomat_tema=gelap", isi).decode()
        terang = _kirim_biasa(jalur, "jagomat_tema=terang", isi).decode()
        sistem = _kirim_biasa(jalur, "", isi).decode()

        assert PREFERENSI in _head(sistem) and PREFERENSI not in _head(gelap) and PREFERENSI not in _head(terang)
        assert "@media screen {" in _head(gelap) and "@media not all {" in _head(terang)


def test_pengirim_biasa_tidak_menyentuh_halaman_di_luar_permukaan_murid():
    from tugas_anak_pages import bungkus_halaman

    isi = bungkus_halaman("Uji", "<p>isi</p>", kembali="/murid", label_kembali="Beranda")

    for jalur in ("/admin", "/guru", "/akun", "/murid-lain", "/pembayaran", "/"):
        assert _kirim_biasa(jalur, "jagomat_tema=gelap", isi) == isi, jalur


def test_halaman_murid_lain_dengan_css_gelap_ikut_kuki(server, murid):
    """Harian, lembar tugas, dan Latihan Lomba lewat pengirim bersama yang sama; cukup satu permukaan lain sebagai bukti."""
    from tugas_anak_pages import bungkus_halaman

    isi = bungkus_halaman("Uji", "<p>isi</p>", kembali="/murid", label_kembali="Beranda")

    assert MEDIA.encode() in isi
    import web
    diterapkan = web.terapkan_tema_anak_ke_respons("/murid/tugas/1", {"Cookie": "jagomat_tema=gelap"}, isi)
    assert PREFERENSI.encode() not in diterapkan.split(b"</head>")[0]


# --- permukaan guru/admin tidak boleh berubah -------------------------------------------------------------------

@pytest.mark.parametrize("jalur", ["/akun", "/guru", "/"])
def test_halaman_guru_dan_admin_dengan_kuki_tema_byte_identik_dengan_tanpa_kuki(server, murid, jalur):
    from cek_http_kit import AKUN_ADMIN, AKUN_A

    for akun in (AKUN_A, AKUN_ADMIN):
        tanpa = minta_mentah(server, jalur, akun)
        for headers in (KUKI_GELAP, KUKI_TERANG):
            dengan = minta_mentah(server, jalur, akun, None, headers)
            assert dengan[0] == tanpa[0] and dengan[1] == tanpa[1], (jalur, akun[0])


@pytest.mark.parametrize("jalur", ["/admin", "/admin/pesanan"])
@pytest.mark.parametrize("headers", [KUKI_GELAP, KUKI_TERANG])
def test_halaman_admin_memuat_media_gelap_dan_tetap_tak_berubah_dengan_kuki(server, jalur, headers):
    from cek_http_kit import AKUN_ADMIN

    tanpa = minta_mentah(server, jalur, AKUN_ADMIN)
    dengan = minta_mentah(server, jalur, AKUN_ADMIN, None, headers)

    assert tanpa[0] == 200 and MEDIA in tanpa[1] and dengan[1] == tanpa[1]


def test_literal_media_admin_tidak_tersentuh_oleh_pengirim_bersama(server):
    import admin_style_theme

    isi = ("<html><head><style>" + admin_style_theme.gaya_tema(T) + "</style></head></html>").encode()
    assert PREFERENSI.encode() in isi
    import web

    for jalur in ("/admin", "/admin/anak", "/akun", "/guru", "/masuk", "/pembayaran", "/"):
        assert web.terapkan_tema_anak_ke_respons(jalur, {"Cookie": "jagomat_tema=gelap"}, isi) is isi, jalur
