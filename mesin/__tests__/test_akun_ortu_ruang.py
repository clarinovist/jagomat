"""Ruang anak: halaman orang tua dan pembelian lama lewat akun orang tua, kepemilikan tiap rute, dan penutupan sisi murid."""
import json
import re
from pathlib import Path

import pytest

import admin_store
import akses_harian
import akun_ortu_ruang as ruang
import akun_ortu_store as ortu
import auth
import cek_ulang_aturan
import contest_gate
import daftar_anak_gate
import database
import funnel_flag
import guru_tugas_aturan
import guru_tugas_dasar
import orang_tua_http
import orang_tua_kartu_les as kartu_les
import orang_tua_kartu_lomba as kartu_lomba
import orang_tua_pages
import paket_belajar_gate
import perjalanan_les_kartu
import pesanan_alur
import pin_orang_tua_store
import sessions
from akun_ortu_kit import KINI, SANDI, WA_LAIN, daftarkan, mulai
from harian_kit import jam, pasang_rekening  # noqa: F401  (jam = fixture)
from harian_mutasi_kit import uji_mutasi
from kelas_http_kit import pasang_skema
from test_akun_ortu_http import (SANDI_ADMIN, akun_anak, keadaan, keluarga, kuki_baru, minta, server,  # noqa: F401
                                 token_ortu)

SANDI_MURID = "sandi-murid-sintetis-123"
KUNCI = (303, "/orang-tua/kunci")
# Tiap keluarga rute lama; "" = halaman orang tua anak itu.
RUTE_GET = ("", "/ruang/murid/orang-tua", "/ruang/pembayaran?produk=langganan", "/ruang/pembayaran?produk=peta",
            "/ruang/murid/pesanan", "/ruang/murid/langganan", "/ruang/murid/paket", "/ruang/murid/paket/pilih",
            "/ruang/murid/paket/kalender.ics", "/ruang/murid/paket-lomba", "/ruang/murid/orang-tua/peta",
            "/ruang/murid/orang-tua/peta/pdf")
RUTE_POST = ("", "/ruang/murid/langganan/buat", "/ruang/murid/langganan/bukti", "/ruang/murid/pesanan/pesan",
             "/ruang/murid/pesanan/buat", "/ruang/murid/paket/buat", "/ruang/murid/paket/hapus",
             "/ruang/murid/paket-lomba/buat", "/ruang/murid/orang-tua/kode", "/ruang/murid/orang-tua/tautan")
# Rute lama sisi murid yang ditutup bagi anak berwali.
LAMA_GET = ("/murid/orang-tua", "/murid/orang-tua/peta", "/murid/orang-tua/peta/pdf", "/pembayaran?produk=langganan",
            "/murid/pesanan", "/murid/langganan", "/murid/paket", "/murid/paket/pilih", "/murid/paket-lomba")
LAMA_POST = ("/murid/orang-tua/pin", "/murid/orang-tua/pin/atur", "/murid/orang-tua/pin/hapus", "/murid/orang-tua/kode",
             "/murid/langganan/buat", "/murid/langganan/bukti", "/murid/pesanan/pesan", "/murid/paket/buat",
             "/murid/paket-lomba/buat")
DI_LUAR = ("/ruang/murid", "/ruang/murid/sesi/1", "/ruang/murid/harian", "/ruang/murid/paket-selesai", "/ruang/guru",
           "/ruang/admin", "/ruang/akun", "/ruang/murid/orang-tua/pin", "/ruang/murid/orang-tua/pin/atur",
           "/ruang/murid/paket/../../guru", "/ruang/murid/paket/%2e%2e/sesi", "/ruang//murid/paket", "/ruang", "/lain")


@pytest.fixture
def les(server, monkeypatch, jam, tmp_path):  # noqa: F811
    """Semua produk hidup, dengan rekening dan jam sintetis."""
    monkeypatch.setenv("OSN_DIREKTORI_BUKTI", str(tmp_path / "bukti-uji"))
    for modul in (daftar_anak_gate, paket_belajar_gate, akses_harian):
        monkeypatch.setattr(modul, "aktif", lambda *_: True)
    pasang_skema(admin_store.BAWAAN)
    pasang_rekening()
    return server


@pytest.fixture
def lain(server):  # noqa: F811
    return daftarkan(server.lembaga, 2, wa=WA_LAIN, nama_anak="Nadia Sintetis", kelas_sekolah=2)


def induk(hasil) -> str:
    return "/orang-tua/anak/%d" % hasil.siswa_id


def sambung_juga(keluarga, lain) -> None:  # noqa: F811
    """Anak kedua dipindah admin ke akun orang tua pertama."""
    with database.buka() as kon:
        ortu.cabut(kon, lain.principal.id_akun, lain.siswa_id, "admin", "uji", KINI)
        ortu.sambungkan(kon, keluarga.principal.id_akun, lain.siswa_id, "admin", "uji", KINI)


def form(isi: str, aksi: str) -> dict:
    """Isian tersembunyi form pertama yang menuju `aksi`."""
    badan = re.search(r'(?s)<form[^>]*action="%s"[^>]*>(.*?)</form>' % re.escape(aksi), isi)
    assert badan, aksi
    return dict(re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)"', badan.group(1)))


def order(server) -> list:  # noqa: F811
    with server.buka() as kon:
        return [tuple(b) for b in kon.execute("SELECT siswa_id, paket FROM harian_order ORDER BY siswa_id")]


# --- isi ---------------------------------------------------------------------------------------------------

def test_halaman_anak_tampil_dan_semua_tautan_tetap_di_ruang(les, keluarga):  # noqa: F811
    token, terbuka = token_ortu(keluarga), 0
    for rute in RUTE_GET:
        kode, isi, _ = minta(les, induk(keluarga) + rute, token=token)
        assert kode in (200, 404), rute
        terbuka += kode == 200
        for alamat in re.findall(r'\s(?:href|action|formaction|src)="(/[^"]*)"', isi):
            assert not alamat.startswith(("/murid", "/pembayaran")), (rute, alamat)
        assert akun_anak(keluarga).pengguna not in isi and "anak_" not in isi, rute
    assert terbuka >= 8


def test_halaman_anak_tanpa_blok_pin_lama(les, keluarga):  # noqa: F811
    _, isi, tajuk = minta(les, induk(keluarga), token=token_ortu(keluarga))
    assert "Raka Sintetis" in isi and 'id="ortu-pin"' not in isi and "PIN" not in isi.rsplit("</style>", 1)[-1]
    assert "Dibuka dari akun" not in isi and "no-store" in tajuk["Cache-Control"]


def test_pin_tirai_lama_anak_tidak_menghalangi_orang_tua(les, keluarga):  # noqa: F811
    with database.buka() as kon:
        pin_orang_tua_store.simpan(kon, keluarga.siswa_id, "9753", KINI)
    kode, isi, _ = minta(les, induk(keluarga), token=token_ortu(keluarga))
    assert kode == 200 and "Ringkasan belajar Raka Sintetis" in isi and "Masukkan PIN" not in isi


# --- pembelian ---------------------------------------------------------------------------------------------

def test_beli_langganan_tercatat_atas_anak_itu(les, keluarga, lain):  # noqa: F811
    sambung_juga(keluarga, lain)
    token, aksi = token_ortu(keluarga), induk(keluarga) + "/ruang/murid/langganan/buat"
    _, isi, _ = minta(les, induk(keluarga) + "/ruang/murid/langganan", token=token)
    kode, _, tajuk = minta(les, aksi, token=token, data=form(isi, aksi))
    assert (kode, tajuk["Location"]) == (303, induk(keluarga) + "/ruang/murid/langganan")
    assert order(les) == [(keluarga.siswa_id, "bulanan")]
    assert "Unggah bukti" in minta(les, tajuk["Location"], token=token)[1]
    assert "Unggah bukti" not in minta(les, induk(lain) + "/ruang/murid/langganan", token=token)[1]


def test_token_form_kakak_tidak_berlaku_untuk_adik(les, keluarga, lain):  # noqa: F811
    sambung_juga(keluarga, lain)
    token = token_ortu(keluarga)
    _, isi, _ = minta(les, induk(keluarga) + "/ruang/murid/langganan", token=token)
    data = form(isi, induk(keluarga) + "/ruang/murid/langganan/buat")
    assert minta(les, induk(lain) + "/ruang/murid/langganan/buat", token=token, data=data)[0] == 403
    assert order(les) == []


def test_post_lintas_situs_ditolak_tanpa_efek(les, keluarga):  # noqa: F811
    token, aksi = token_ortu(keluarga), induk(keluarga) + "/ruang/murid/langganan/buat"
    _, isi, _ = minta(les, induk(keluarga) + "/ruang/murid/langganan", token=token)
    kode, *_ = minta(les, aksi, token=token, data=form(isi, aksi), header={"Sec-Fetch-Site": "cross-site"})
    assert kode == 403 and order(les) == []


# --- kepemilikan -------------------------------------------------------------------------------------------

def test_anak_keluarga_lain_404_identik_tanpa_efek(les, keluarga, lain):  # noqa: F811
    token = token_ortu(keluarga)
    awal = keadaan(les)
    for data, rute_uji in ((None, RUTE_GET), ({"token": "x"}, RUTE_POST)):
        acuan = minta(les, "/orang-tua/anak/999999", token=token, data=data)[:2]
        assert acuan[0] == 404
        for rute in rute_uji:
            assert minta(les, induk(lain) + rute, token=token, data=data)[:2] == acuan, rute
    assert keadaan(les) == awal


def test_rute_di_luar_ruang_404_tanpa_efek(les, keluarga):  # noqa: F811
    token = token_ortu(keluarga)
    awal = keadaan(les)
    for rute in DI_LUAR:
        for data in (None, {"pin": "1234", "pin_ulang": "1234"}):
            assert minta(les, induk(keluarga) + rute, token=token, data=data)[0] == 404, (rute, data)
    assert keadaan(les) == awal


@pytest.mark.parametrize("peran,harap_get,harap_post", [
    ("anonim", (303, "/masuk"), (303, "/masuk")), ("basic", (404, None), (404, None)),
    ("murid", (404, None), (404, None)), ("mode_anak", KUNCI, (404, None)),
    ("guru", (404, None), (404, None)), ("admin", (404, None), (404, None)),
])
def test_peran_lain_tidak_masuk_ruang(les, keluarga, peran, harap_get, harap_post):  # noqa: F811
    identitas = {
        "anonim": dict, "basic": lambda: {"basic": (keluarga.principal.pengguna, SANDI)},
        "murid": lambda: {"token": sessions.buat_dari_principal(akun_anak(keluarga))},
        "mode_anak": lambda: {"token": mulai(keluarga)[1]},
        "guru": lambda: {"token": sessions.buat_dari_principal(auth.autentikasi("koordinator-jagomat",
                                                                                "sandi-koordinator-sintetis"))},
        "admin": lambda: {"token": sessions.buat_dari_principal(auth.autentikasi("admin-sintetis", SANDI_ADMIN))},
    }[peran]()
    awal = keadaan(les)
    for rute in RUTE_GET:
        kode, isi, tajuk = minta(les, induk(keluarga) + rute, **identitas)
        assert (kode, tajuk.get("Location")) == harap_get and "Raka" not in isi, rute
    for rute in RUTE_POST:
        kode, _, tajuk = minta(les, induk(keluarga) + rute, data={"token": "x"}, **identitas)
        assert (kode, tajuk.get("Location")) == harap_post, rute
    assert keadaan(les) == awal


def test_sambungan_dicabut_langsung_menutup_ruang(les, keluarga):  # noqa: F811
    token = token_ortu(keluarga)
    assert minta(les, induk(keluarga), token=token)[0] == 200
    with database.buka() as kon:
        ortu.cabut(kon, keluarga.principal.id_akun, keluarga.siswa_id, "admin", "uji", KINI)
    for rute in RUTE_GET:
        assert minta(les, induk(keluarga) + rute, token=token)[0] == 404, rute


def test_dicabut_di_tengah_permintaan_menghilangkan_identitas(server, keluarga):  # noqa: F811
    class Penangan:
        path = induk(keluarga) + "/ruang/murid/paket"
        kuki = token_ortu(keluarga)

        def _ambil_token(self):
            return self.kuki

    penangan = Penangan()
    ruang.siapkan(penangan)
    assert penangan.path == "/murid/paket" and ruang.principal(penangan).id_akun == akun_anak(keluarga).id_akun
    with database.buka() as kon:
        ortu.cabut(kon, keluarga.principal.id_akun, keluarga.siswa_id, "admin", "uji", KINI)
    assert ruang.principal(penangan) is None


# --- sisi murid --------------------------------------------------------------------------------------------

@pytest.mark.parametrize("mode", [True, False], ids=["mode_anak", "login_anak"])
def test_halaman_orang_tua_tertutup_dari_sesi_anak_berwali(les, keluarga, mode):  # noqa: F811
    token = mulai(keluarga)[1] if mode else sessions.buat_dari_principal(akun_anak(keluarga))
    awal = keadaan(les)
    for rute in LAMA_GET:
        kode, isi, tajuk = minta(les, rute, token=token)
        assert (kode, tajuk.get("Location")) == KUNCI and "Rp" not in isi, rute
    for rute in LAMA_POST:
        assert minta(les, rute, token=token, data={"token": "x", "pin": "1234"})[0] == 404, rute
    assert keadaan(les) == awal
    assert minta(les, "/murid", token=token)[0] == 200


def test_murid_tanpa_wali_memakai_alur_lama(les, keluarga):  # noqa: F811
    token = sessions.buat_dari_principal(akun_anak(keluarga))
    with database.buka() as kon:
        ortu.cabut(kon, keluarga.principal.id_akun, keluarga.siswa_id, "admin", "uji", KINI)
    for rute in ("/murid/orang-tua", "/murid/langganan", "/murid/paket"):
        assert minta(les, rute, token=token)[0] == 200, rute
    isi = minta(les, "/murid/orang-tua", token=token)[1]
    assert 'id="ortu-pin"' in isi and "/orang-tua/anak/" not in isi


# --- unit --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("url,harap", [
    ("/murid/orang-tua?pesan=x#a", "/orang-tua/anak/7?pesan=x#a"), ("/murid/orang-tua", "/orang-tua/anak/7"),
    ("/pembayaran?produk=peta", "/orang-tua/anak/7/ruang/pembayaran?produk=peta"),
    ("/murid/paket/buat", "/orang-tua/anak/7/ruang/murid/paket/buat"), ("/murid", "/orang-tua"),
    ("/murid/sesi/3", "/orang-tua"), ("/murid/orang-tua/pin", "/orang-tua"), ("/aset/a.png", "/aset/a.png"),
    ("//murid/paket", "//murid/paket"), ("https://wa.me/1", "https://wa.me/1"), ("#a", "#a"),
])
def test_alamat(url, harap):
    assert ruang.alamat(ruang.RuangAnak(7), url) == harap
    assert ruang.alamat(None, url) == url


# --- tombol menuju sisi anak -------------------------------------------------------------------------------

TEKS_TOMBOL = (orang_tua_pages.COPY_CEK_MULAI, orang_tua_pages.COPY_CEK_LANJUT, kartu_lomba.COPY_MULAI_FOKUS,
               kartu_les.LABEL_CEK_ULANG)


def tombol_mulai(isi: str, teks: str) -> tuple:
    """(aksi, kode `ke`, kelas) form tombol berteks `teks`."""
    cocok = re.search(
        r'<form method="post" action="([^"]+)" class="ortu-mulai-form"><input type="hidden" name="ke" value="([^"]+)">'
        r'<button type="submit" class="([^"]*)">%s</button></form>' % re.escape(teks), isi)
    assert cocok, teks
    return cocok.groups()


def tanpa_tautan_buntu(isi: str) -> None:
    for alamat_tautan, teks in re.findall(r'(?s)<a\b[^>]*\shref="([^"]*)"[^>]*>(.*?)</a>', isi):
        assert not (teks in TEKS_TOMBOL and alamat_tautan.startswith("/orang-tua")), (alamat_tautan, teks)
    assert not re.search(r"(?s)<p\b[^>]*>(?:(?!</p>).)*<form", isi)


def tekan(les, token: str, isi: str, teks: str, keluarga, kode_ke: str, tujuan: str) -> str:  # noqa: F811
    """Tekan tombol di halaman anak: 303 ke tujuan dalam mode anak, dan tujuan itu terbuka 200. Mengembalikan isinya."""
    tanpa_tautan_buntu(isi)
    aksi, ke, _ = tombol_mulai(isi, teks)
    assert (aksi, ke) == (induk(keluarga) + "/mulai", kode_ke)
    kode, _, tajuk = minta(les, aksi, token=token, data={"ke": ke})
    assert (kode, tajuk["Location"]) == (303, tujuan)
    baru = kuki_baru(tajuk)
    assert sessions.asal_mode_anak(baru) == keluarga.principal.id_akun
    kode, halaman_tujuan, _ = minta(les, tujuan, token=baru)
    assert kode == 200
    return halaman_tujuan


def test_tombol_mulai_cek_membuka_beranda_anak(les, keluarga, monkeypatch):  # noqa: F811
    monkeypatch.setattr(funnel_flag, "funnel_aktif", lambda: True)   # kartu cek di beranda anak
    token = token_ortu(keluarga)
    isi = minta(les, induk(keluarga), token=token)[1]
    tujuan = tekan(les, token, isi, orang_tua_pages.COPY_CEK_MULAI, keluarga, "cek", "/murid#judul-cek-murid")
    assert 'id="judul-cek-murid"' in tujuan


def test_tombol_fokus_membuka_latihan_fokus(les, keluarga, monkeypatch):  # noqa: F811
    from test_orang_tua_kartu_lomba import SEKARANG, _nyalakan_fokus, _skenario, _tugaskan
    monkeypatch.setenv("OSN_LOMBA", "1")
    monkeypatch.setattr(contest_gate, "aktif", lambda: True)
    monkeypatch.setattr(contest_gate, "_sekarang", lambda: SEKARANG)
    monkeypatch.setattr(kartu_lomba, "waktu_kini", lambda: SEKARANG)
    with database.buka() as kon:
        _tugaskan(kon, keluarga.siswa_id)
        _skenario(kon, keluarga.siswa_id)
        _nyalakan_fokus(kon)
    token = token_ortu(keluarga)
    isi = minta(les, induk(keluarga), token=token)[1]
    tekan(les, token, isi, kartu_lomba.COPY_MULAI_FOKUS, keluarga, "fokus", "/murid/lomba/fokus")
    assert tombol_mulai(isi, kartu_lomba.COPY_MULAI_FOKUS)[2] == "ortu-tombol-st ortu-fokus-mulai"
    assert ".ortu-mulai-form .ortu-fokus-mulai" in isi


def test_tombol_cek_ulang_membuka_cek_ulang(les, keluarga, monkeypatch, tmp_path):  # noqa: F811
    from test_cek_ulang import KINI as KINI_CEK, ORDER as ORDER_CEK, _titik
    from test_orang_tua_kartu_les import _les_privat
    monkeypatch.setenv(guru_tugas_dasar.ENV_DB, str(tmp_path / "guru-tugas.db"))
    monkeypatch.setattr(cek_ulang_aturan, "CEK_ULANG_AKTIF", True)
    monkeypatch.setattr(funnel_flag, "funnel_aktif", lambda: True)
    monkeypatch.setattr(guru_tugas_aturan, "GURU_TUGAS_AKTIF", True)
    monkeypatch.setattr(pesanan_alur, "waktu_sekarang", lambda: KINI_CEK)
    monkeypatch.setattr(perjalanan_les_kartu, "paket_anak",
                        lambda a, s, k: {"order_id": ORDER_CEK, "id_awal": ORDER_CEK, "titik": _titik()})
    monkeypatch.setattr(orang_tua_http, "_les_anak", lambda ctx: _les_privat(sesi_selesai=8, berikutnya=None))
    with database.buka() as kon:
        kon.execute("INSERT OR REPLACE INTO cek_gratis (siswa_id, id_akun, sesi_id, setuju_pada, versi_notice, dibuat, "
                    "selesai_pada, skor, kategori, ringkasan, jumlah_soal) VALUES (?, ?, NULL, ?, 'v', ?, ?, 50, "
                    "'Perlu penguatan', ?, 15)",
                    (keluarga.siswa_id, akun_anak(keluarga).id_akun, KINI_CEK, KINI_CEK, KINI_CEK,
                     json.dumps({"kuat": ["Penjumlahan"], "perlu": ["Pecahan"]})))
    token = token_ortu(keluarga)
    isi = minta(les, induk(keluarga), token=token)[1]
    tujuan = tekan(les, token, isi, kartu_les.LABEL_CEK_ULANG, keluarga, "cek-ulang", "/murid/cek-ulang")
    assert "Mulai cek ulang" in tujuan


@pytest.mark.parametrize("markup,kode_ke,kelas", [
    (orang_tua_pages._tautan_lanjut_cek(), "cek", "ortu-tombol-st ortu-tombol-pinggir-st ortu-tombol-garis-st"),
    (orang_tua_pages._kartu_sambutan_cek(), "cek", "ortu-tombol-st"),
    (kartu_lomba._tombol_fokus(True), "fokus", "ortu-tombol-st ortu-fokus-mulai"),
    (kartu_les._cek_ulang("/murid/cek-ulang"), "cek-ulang", "ortu-tombol-st"),
], ids=["lanjut_cek", "mulai_cek", "fokus", "cek_ulang"])
def test_tautan_anak_menjadi_form_hanya_di_ruang(markup, kode_ke, kelas):
    class Penangan:
        ruang_anak = ruang.RuangAnak(7)

    isi = ruang.tautan(Penangan(), ("<head></head>" + markup).encode()).decode()
    assert 'action="/orang-tua/anak/7/mulai"' in isi and 'value="%s"' % kode_ke in isi
    assert '<button type="submit" class="%s">' % kelas in isi and "<a " not in isi
    assert isi.count("<style>") == 1 and isi.index("<style>") < isi.index("</head>")
    Penangan.ruang_anak = None
    assert ruang.tautan(Penangan(), markup.encode()) == markup.encode()


def test_halaman_murid_tanpa_wali_tetap_memakai_tautan(les, keluarga):  # noqa: F811
    token = sessions.buat_dari_principal(akun_anak(keluarga))
    with database.buka() as kon:
        ortu.cabut(kon, keluarga.principal.id_akun, keluarga.siswa_id, "admin", "uji", KINI)
    isi = minta(les, "/murid/orang-tua", token=token)[1]
    assert 'href="/murid#judul-cek-murid">%s</a>' % orang_tua_pages.COPY_CEK_MULAI in isi
    assert "ortu-mulai-form" not in isi and "/mulai" not in isi


# --- mutation ----------------------------------------------------------------------------------------------

TES = Path(__file__).name
SALIN = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + (
    "conftest.py", "test_akun_ortu_http.py", TES)
M = "akun_ortu_ruang.py"


@pytest.mark.parametrize("berkas,ganti,tes", [
    (M, [("        anak = layanan.anak_milik(kon, pemilik.id_akun, siswa_id)\n",
          "        anak = layanan.anak_milik(kon, ortu.wali_dari(kon, siswa_id) or pemilik.id_akun, siswa_id)\n")],
     "test_anak_keluarga_lain"),
    (M, [("not _dalam_keluarga(tujuan)", "False")], "test_rute_di_luar_ruang"),
    (M, [("            return siswa_id is not None and ortu.wali_dari(kon, siswa_id) is not None\n",
          "            return False\n")], "test_halaman_orang_tua_tertutup"),
    ("web.py", [("            return akun_ortu_http.tidak_ada_post(self)\n", "            pass\n")],
     "test_halaman_orang_tua_tertutup"),
], ids=["kepemilikan", "whitelist", "tutup_murid", "tutup_post"])
def test_guard_merah_saat_dimatikan(tmp_path, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN)
