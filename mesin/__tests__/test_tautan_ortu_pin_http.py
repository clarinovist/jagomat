"""PIN tirai pada tautan `/ortu/<token>` tanpa login: form, POST PIN, cookie tirai, laju, token form, admin, origin.

Data SINTETIS. Penangan palsu memakai `rfile`, `Content-Length`, `_baca_tubuh` dan `_kirim_tautan` asli dari
`web.Penangan`, sehingga respons diuji seperti di server. `isi_halaman` dipalsukan di tes penangan palsu karena yang
diuji gerbang tirai, bukan isi halaman (isi halaman sudah diuji `test_tautan_ortu_http`). Tes cookie sungguhan dan
origin memakai server loopback dari `harian_kit`. Spy mencatat pemanggilan dan membiarkan fungsi asli berjalan;
tidak ada spy yang melempar, karena penangan tautan menelan semua galat menjadi 404.
"""

import contextlib
import email.message
import io
import os
import re
import types
import urllib.parse
from pathlib import Path

import pytest

import admin_http as h
import auth
import daftar_anak_gate
import database
import form_token
import laju_masuk
import orang_tua_data
import orang_tua_http
import orang_tua_pages as halaman_ortu
import pin_admin_http as pin_adm
import pin_orang_tua_store as pin_store
import support_pages
import tautan_ortu_dasar as dasar
import tautan_ortu_http as http
import tautan_ortu_laju as laju
import tautan_ortu_token as tok
import tirai_tautan
import web
from harian_kit import buat_murid, minta_mentah, server  # noqa: F401

KUNCI_HEX = "ab" * 32
OLEH = "akun_" + "0" * 32
KINI = "2026-11-28T10:00:00"
KINI_PUTAR = "2026-11-28T11:00:00"
T0 = 1_800_000_000  # kelipatan 60 detik
MENIT = 60
PIN_BENAR = "4821"
PIN_SALAH = "0000"
PIN_BARU = "1357"
IP = "203.0.113.9"
AWALAN = "/ortu/"
TOKEN_NGAWUR = "0" * 32 + "." + "0" * 32
HALAMAN_TIDAK_ADA = support_pages.halaman_pesan("404", "<h1>Halaman tidak ada</h1>")
HALAMAN_LAJU = support_pages.halaman_pesan("429", "<h1>Coba lagi beberapa menit lagi</h1>")
ISI_ANAK = "Halaman anak sintetis"
COPY_FORM_KEDALUWARSA = "Form sudah kedaluwarsa. Masukkan PIN lagi, ya."
POLA_TOKEN_FORM = re.compile(r'name="token" value="([^"]+)"')
AWALAN_TULIS = ("INSERT", "UPDATE", "DELETE", "REPLACE", "CREATE", "ALTER", "DROP", "BEGIN IMMEDIATE")

SESI_ADMIN = "sesi-admin-sintetis-tautan"
SANDI_ADMIN = "sandi-admin-sintetis-benar"
AKUN_ADMIN = "akun_" + "2" * 32
HOST_UJI = "uji.local"
ALAMAT_KLIEN = ("203.0.113.9", 4000)
ADMIN = types.SimpleNamespace(id_akun=AKUN_ADMIN, pengguna="admin-uji", peran="admin",
                              revisi_auth=1, metode="cookie")


class PenanganFalsu:
    """Penangan minimal dengan `_kirim_tautan` asli dari `web.Penangan`; tanpa sesi dan tanpa cookie sesi."""

    def __init__(self, path, *, ip=IP, https=False, cookie=None):
        self.path = path
        self.headers = email.message.Message()
        self.client_address = (ip, 4000)
        self.wfile = io.BytesIO()
        self.rfile = io.BytesIO(b"")
        self.kode = None
        self.header_terkirim = []
        self._https = https
        if cookie is not None:
            self.headers["Cookie"] = "%s=%s" % (tirai_tautan.NAMA_COOKIE, cookie)

    def send_response(self, kode):
        self.kode = kode

    def send_header(self, nama, nilai):
        self.header_terkirim.append((nama, nilai))

    def end_headers(self):
        return None

    def _kirim_tautan(self, isi, kode=200, csp=None):
        web.Penangan._kirim_tautan(self, isi, kode, csp)

    def _di_https(self):
        return self._https

    def _principal(self):
        raise AssertionError("tautan orang tua tidak boleh membaca sesi")

    def isi(self):
        return self.wfile.getvalue()

    def teks(self):
        return self.isi().decode("utf-8")

    def header(self, nama):
        return [nilai for n, nilai in self.header_terkirim if n == nama]


class PenanganPost(PenanganFalsu):
    """Penangan POST: body dibaca `web.Penangan._baca_tubuh` asli, jadi Content-Length dan batas isian ikut diuji."""

    _baca_tubuh = web.Penangan._baca_tubuh

    def __init__(self, path, data, *, ip=IP, https=False, cookie=None):
        super().__init__(path, ip=ip, https=https, cookie=cookie)
        tubuh = urllib.parse.urlencode(data).encode("utf-8")
        self.rfile = io.BytesIO(tubuh)
        self.headers["Content-Type"] = "application/x-www-form-urlencoded"
        self.headers["Content-Length"] = str(len(tubuh))


def _get(token, *, cookie=None, ip=IP):
    jalur = AWALAN + token
    penangan = PenanganFalsu(jalur, ip=ip, cookie=cookie)
    http.tangani_get(penangan, jalur)
    return penangan


def _post(token, data, *, cookie=None, ip=IP, https=False):
    jalur = AWALAN + token
    penangan = PenanganPost(jalur, data, ip=ip, https=https, cookie=cookie)
    http.tangani_post(penangan, jalur)
    return penangan


def _isian(token, siswa_id, pin):
    """Isian form PIN sah: token form dibuat untuk tautan + anak ini, seperti yang disisipkan halaman form."""
    return {"token": tirai_tautan.buat_token_form(token, siswa_id), "pin": pin}


def _token_rusak(teks):
    return teks[:-1] + ("0" if teks[-1] != "0" else "1")


def _cookie_tirai(token, siswa_id):
    """Nilai cookie `ortu_tirai` dari POST PIN benar; tes gagal bila respons bukan 303 dengan Set-Cookie."""
    penangan = _post(token, _isian(token, siswa_id, PIN_BENAR))
    assert penangan.kode == 303, penangan.kode
    return penangan.header("Set-Cookie")[0].split(";")[0].split("=", 1)[1]


def _reset_semua():
    laju._reset()
    laju_masuk._reset()
    tirai_tautan._reset()


@pytest.fixture
def jam(monkeypatch):
    """Jam token form dan tirai yang bisa dimajukan tes; mulai di T0 (kelipatan 60 detik)."""
    waktu = [T0]
    monkeypatch.setattr(tirai_tautan, "_jam", lambda: waktu[0])
    return waktu


@pytest.fixture
def utama(tmp_path, monkeypatch):
    berkas = tmp_path / "utama.db"
    database.siapkan(berkas)
    monkeypatch.setattr(database, "BAWAAN", berkas)
    return berkas


@pytest.fixture(autouse=True)
def lingkungan(tmp_path, monkeypatch, utama, jam):
    _reset_semua()
    monkeypatch.setenv(tok.ENV_KUNCI, KUNCI_HEX)
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "tautan-ortu.db"))
    monkeypatch.setattr(daftar_anak_gate, "aktif", lambda: True)
    yield
    _reset_semua()


@pytest.fixture
def anak(utama):
    with database.buka(utama) as kon:
        a = database.tambah_siswa(kon, "Raka Sintetis", pemilik="guru-uji")
        b = database.tambah_siswa(kon, "Sari Sintetis", pemilik="guru-uji")
        polos = database.tambah_siswa(kon, "Dimas Sintetis", pemilik="guru-uji")
        pin_store.simpan(kon, a, PIN_BENAR, T0)
        pin_store.simpan(kon, b, PIN_BENAR, T0)
    return types.SimpleNamespace(a=a, b=b, polos=polos)


@pytest.fixture
def tautan(anak):
    return types.SimpleNamespace(
        a=dasar.pastikan_tautan(anak.a, OLEH, kini=KINI),
        b=dasar.pastikan_tautan(anak.b, OLEH, kini=KINI),
        polos=dasar.pastikan_tautan(anak.polos, OLEH, kini=KINI),
    )


@pytest.fixture
def akun_dan_isi_palsu(monkeypatch):
    """Akun murid per anak (`akun_` + id) dan `isi_halaman` palsu; kembalian = daftar anak yang halamannya dibentuk."""
    dibentuk = []

    def isi_palsu(kon, ctx, **_kwargs):
        dibentuk.append(ctx.siswa_id)
        return (http.JANGKAR_MAIN + "<p>" + ISI_ANAK + "</p>" + http.BLOK_PIN + "</main>").encode("utf-8")

    monkeypatch.setattr(http, "_id_akun_murid", lambda kon, siswa_id: "akun_" + format(siswa_id, "032x"))
    monkeypatch.setattr(orang_tua_http, "isi_halaman", isi_palsu)
    return dibentuk


@pytest.fixture
def kumpulkan_dicatat(monkeypatch):
    dicatat = []

    def catat(*args, **kwargs):
        dicatat.append((args, kwargs))
        return None

    monkeypatch.setattr(orang_tua_data, "kumpulkan", catat)
    return dicatat


@pytest.fixture
def periksa_dicatat(monkeypatch):
    """Pembungkus `periksa_pin` asli: mencatat setiap anak yang PIN-nya diperiksa."""
    dicatat = []
    asli = pin_store.periksa_pin

    def bungkus(kon, siswa_id, pin):
        dicatat.append(siswa_id)
        return asli(kon, siswa_id, pin)

    monkeypatch.setattr(pin_store, "periksa_pin", bungkus)
    return dicatat


@pytest.fixture
def gagal_dicatat(monkeypatch):
    """Pembungkus `laju_masuk.catat_gagal` asli: mencatat setiap kegagalan PIN yang dihitung."""
    dicatat = []
    asli = laju_masuk.catat_gagal

    def bungkus(*args, **kwargs):
        dicatat.append(args)
        return asli(*args, **kwargs)

    monkeypatch.setattr(laju_masuk, "catat_gagal", bungkus)
    return dicatat


@pytest.fixture
def jejak_sql(monkeypatch):
    """`database.buka` yang mencatat pernyataan SQL setelah koneksi siap (pola baca_saja): bukti tanpa tulisan."""
    jejak = []
    asli = database.buka

    @contextlib.contextmanager
    def terjejak(path=None):
        with asli(path) as kon:
            kon.set_trace_callback(jejak.append)
            try:
                yield kon
            finally:
                kon.set_trace_callback(None)

    monkeypatch.setattr(database, "buka", terjejak)
    return jejak


def _potret_berkas(utama):
    """Isi byte DB utama dan DB tautan; perubahan yang tidak lewat trace (mis. WAL) tetap ketahuan."""
    return utama.read_bytes(), Path(os.environ[dasar.ENV_DB]).read_bytes()


def _token_form_salah(bentuk, anak, tautan, jam):
    if bentuk == "mac_rusak":
        return _token_rusak(tirai_tautan.buat_token_form(tautan.a, anak.a))
    if bentuk == "anak_lain":
        return tirai_tautan.buat_token_form(tautan.a, anak.b)
    if bentuk == "tautan_lain":
        return tirai_tautan.buat_token_form(tautan.b, anak.a)
    token = tirai_tautan.buat_token_form(tautan.a, anak.a, sekarang=T0)
    jam[0] = T0 + tirai_tautan.UMUR_FORM_DETIK + MENIT  # dibuat di T0, dikirim lewat 15 menit
    return token


# --- GET: form PIN tanpa data anak ----------------------------------------------------------------

def test_get_anak_ber_pin_tanpa_cookie_hanya_form_pin_tanpa_data(anak, tautan, akun_dan_isi_palsu, kumpulkan_dicatat):
    # Arrange: anak punya PIN, tidak ada cookie tirai

    # Act
    penangan = _get(tautan.a)

    # Assert
    assert penangan.kode == 200
    isi = penangan.teks()
    assert '<form method="post" action="/ortu/%s">' % tautan.a in isi
    assert 'name="pin"' in isi
    assert "Raka Sintetis" not in isi and ISI_ANAK not in isi
    assert akun_dan_isi_palsu == [] and kumpulkan_dicatat == []
    assert penangan.header("Set-Cookie") == []
    assert penangan.header("Cache-Control") == ["no-store"]


def test_form_pin_memuat_token_form_yang_terikat_tautan_dan_anak(anak, tautan, akun_dan_isi_palsu):
    # Arrange / Act
    isi = _get(tautan.a).teks()

    # Assert
    token_form = POLA_TOKEN_FORM.search(isi).group(1)
    assert tirai_tautan.token_form_sah(token_form, tautan.a, anak.a) is True
    assert tirai_tautan.token_form_sah(token_form, tautan.b, anak.b) is False


# --- POST PIN: sukses, salah, dan laju ------------------------------------------------------------

def test_pin_benar_menjawab_303_dengan_cookie_tirai_yang_terikat_tautan(anak, tautan, akun_dan_isi_palsu, periksa_dicatat):
    # Arrange / Act
    penangan = _post(tautan.a, _isian(tautan.a, anak.a, PIN_BENAR))

    # Assert
    assert penangan.kode == 303
    assert penangan.header("Location") == [AWALAN + tautan.a]
    cookie = penangan.header("Set-Cookie")
    assert len(cookie) == 1
    atribut = cookie[0].split("; ")
    assert atribut[0].startswith("ortu_tirai=")
    assert sorted(atribut[1:]) == sorted(["Path=/ortu/" + tautan.a, "Max-Age=1800", "HttpOnly", "SameSite=Strict"])
    assert periksa_dicatat == [anak.a]


def test_cookie_dari_pin_benar_membuka_halaman_anak_tanpa_form(anak, tautan, akun_dan_isi_palsu):
    # Arrange
    cookie = _cookie_tirai(tautan.a, anak.a)

    # Act
    penangan = _get(tautan.a, cookie=cookie)

    # Assert
    assert penangan.kode == 200
    assert ISI_ANAK in penangan.teks() and 'name="pin"' not in penangan.teks()
    assert akun_dan_isi_palsu == [anak.a]


def test_pin_salah_menjawab_200_form_pesan_generik_tanpa_cookie(anak, tautan, akun_dan_isi_palsu, gagal_dicatat):
    # Arrange / Act
    penangan = _post(tautan.a, _isian(tautan.a, anak.a, PIN_SALAH))

    # Assert
    assert penangan.kode == 200
    assert halaman_ortu.COPY_PIN_SALAH in penangan.teks()
    assert penangan.header("Set-Cookie") == []
    assert gagal_dicatat == [orang_tua_http._kunci_laju(PenanganFalsu("/murid/orang-tua/pin"), anak.a)]


def test_pin_salah_lima_kali_lalu_percobaan_keenam_429_tanpa_periksa_pin(anak, tautan, akun_dan_isi_palsu, periksa_dicatat):
    # Arrange: lima PIN salah lewat tautan (BATAS_GAGAL = 5 per anak + IP, 15 menit)
    for _ in range(laju_masuk.BATAS_GAGAL):
        penangan = _post(tautan.a, _isian(tautan.a, anak.a, PIN_SALAH))
        assert penangan.kode == 200 and halaman_ortu.COPY_PIN_SALAH in penangan.teks()
    assert periksa_dicatat == [anak.a] * laju_masuk.BATAS_GAGAL

    # Act: percobaan keenam memakai PIN BENAR pun tetap diblokir
    penangan = _post(tautan.a, _isian(tautan.a, anak.a, PIN_BENAR))

    # Assert
    assert penangan.kode == 429
    assert halaman_ortu.COPY_PIN_DIBLOKIR in penangan.teks()
    assert penangan.header("Set-Cookie") == []
    assert periksa_dicatat == [anak.a] * laju_masuk.BATAS_GAGAL


def test_lima_pin_salah_lewat_tautan_menutup_kunci_laju_akun_anak_yang_sama(anak, tautan, akun_dan_isi_palsu):
    # Arrange
    for _ in range(laju_masuk.BATAS_GAGAL):
        _post(tautan.a, _isian(tautan.a, anak.a, PIN_SALAH))

    # Act: kunci yang dipakai rute akun murid untuk IP yang sama
    kunci_akun = orang_tua_http._kunci_laju(PenanganFalsu("/murid/orang-tua/pin"), anak.a)

    # Assert
    assert laju_masuk.sedang_diblokir(*kunci_akun) is True


# --- token form salah: 403 tanpa memeriksa PIN, walau PIN benar -------------------------------------

@pytest.mark.parametrize("bentuk", ["mac_rusak", "anak_lain", "tautan_lain", "kedaluwarsa"])
def test_token_form_tidak_sah_menjawab_403_form_tanpa_periksa_pin(anak, tautan, jam, akun_dan_isi_palsu,
                                                                  periksa_dicatat, gagal_dicatat, bentuk):
    # Arrange: PIN BENAR dikirim bersama token form yang salah; PIN tidak boleh diperiksa
    isian = {"token": _token_form_salah(bentuk, anak, tautan, jam), "pin": PIN_BENAR}

    # Act
    penangan = _post(tautan.a, isian)

    # Assert
    assert penangan.kode == 403
    assert COPY_FORM_KEDALUWARSA in penangan.teks() and 'name="pin"' in penangan.teks()
    assert periksa_dicatat == [] and gagal_dicatat == []
    assert penangan.header("Set-Cookie") == []


# --- token tautan salah: 404 identik, dihitung laju tautan ---------------------------------------

@pytest.mark.parametrize("bentuk", ["ngawur", "dicabut"])
def test_post_token_gagal_404_identik_dan_dihitung_laju_sampai_429(anak, tautan, periksa_dicatat, gagal_dicatat, bentuk):
    # Arrange: token ngawur, atau token yang sudah diputar (dicabut)
    if bentuk == "ngawur":
        bearer = TOKEN_NGAWUR
    else:
        bearer = tautan.a
        dasar.putar_tautan(anak.a, OLEH, kini=KINI_PUTAR)
    isian = _isian(bearer, anak.a, PIN_BENAR)

    # Act / Assert: kegagalan pertama dan sisa anggaran 30 kegagalan per 10 menit per IP
    penangan = _post(bearer, isian)
    assert penangan.kode == 404 and penangan.isi() == HALAMAN_TIDAK_ADA
    assert penangan.header("Set-Cookie") == []
    for _ in range(laju.BATAS_GAGAL - 1):
        ulang = _post(bearer, isian)
        assert ulang.kode == 404 and ulang.isi() == HALAMAN_TIDAK_ADA

    # Act / Assert: kegagalan berikutnya ditolak 429 sebelum apa pun diperiksa
    terblokir = _post(bearer, isian)
    assert terblokir.kode == 429 and terblokir.isi() == HALAMAN_LAJU
    assert periksa_dicatat == [] and gagal_dicatat == []


# --- cookie tirai terikat tautan dan anak ---------------------------------------------------------

def test_cookie_tautan_a_tidak_membuka_tautan_b_anak_lain(anak, tautan, akun_dan_isi_palsu):
    # Arrange: cookie diperoleh dari PIN benar di tautan A
    cookie = _cookie_tirai(tautan.a, anak.a)

    # Act
    penangan_b = _get(tautan.b, cookie=cookie)
    penangan_a = _get(tautan.a, cookie=cookie)

    # Assert: tautan B (anak lain) tetap meminta PIN; kontrol: tautan A sendiri terbuka
    assert penangan_b.kode == 200
    assert 'name="pin"' in penangan_b.teks() and ISI_ANAK not in penangan_b.teks()
    assert ISI_ANAK in penangan_a.teks()
    assert akun_dan_isi_palsu == [anak.a]


def test_cookie_dari_tautan_lama_tidak_berlaku_setelah_putar(anak, tautan, akun_dan_isi_palsu):
    # Arrange
    cookie = _cookie_tirai(tautan.a, anak.a)
    tautan_baru = dasar.putar_tautan(anak.a, OLEH, kini=KINI_PUTAR)

    # Act
    lama = _get(tautan.a, cookie=cookie)
    baru = _get(tautan_baru, cookie=cookie)

    # Assert
    assert lama.kode == 404 and lama.isi() == HALAMAN_TIDAK_ADA
    assert baru.kode == 200 and 'name="pin"' in baru.teks() and ISI_ANAK not in baru.teks()


def test_tirai_terbuka_sampai_tiga_puluh_menit_lalu_form_pin_lagi(anak, tautan, jam, akun_dan_isi_palsu):
    # Arrange
    cookie = _cookie_tirai(tautan.a, anak.a)

    # Act / Assert: 1799 detik masih terbuka, 1800 detik sudah tertutup (batas `<=`)
    jam[0] = T0 + tirai_tautan.UMUR_TIRAI_DETIK - 1
    assert ISI_ANAK in _get(tautan.a, cookie=cookie).teks()
    jam[0] = T0 + tirai_tautan.UMUR_TIRAI_DETIK
    assert 'name="pin"' in _get(tautan.a, cookie=cookie).teks()


# --- anak tanpa PIN ------------------------------------------------------------------------------

def test_anak_tanpa_pin_post_303_tanpa_cookie_dan_tanpa_periksa_pin(anak, tautan, akun_dan_isi_palsu, periksa_dicatat):
    # Arrange: anak tanpa PIN

    # Act
    penangan = _post(tautan.polos, {"token": "tidak-dipakai", "pin": PIN_BENAR})

    # Assert
    assert penangan.kode == 303
    assert penangan.header("Location") == [AWALAN + tautan.polos]
    assert penangan.header("Set-Cookie") == []
    assert periksa_dicatat == []
    halaman = _get(tautan.polos)
    assert halaman.kode == 200 and ISI_ANAK in halaman.teks() and 'name="pin"' not in halaman.teks()


# --- tanpa tulisan basis data ---------------------------------------------------------------------

@pytest.mark.parametrize("pin, token_rusak, kode_diharapkan", [
    (PIN_BENAR, False, 303),
    (PIN_SALAH, False, 200),
    (PIN_BENAR, True, 403),
], ids=["pin_benar", "pin_salah", "token_form_rusak"])
def test_post_pin_tidak_menulis_basis_data_utama_maupun_tautan(anak, tautan, utama, akun_dan_isi_palsu, jejak_sql,
                                                              pin, token_rusak, kode_diharapkan):
    # Arrange
    isian = _isian(tautan.a, anak.a, pin)
    if token_rusak:
        isian["token"] = _token_rusak(isian["token"])
    sebelum = _potret_berkas(utama)
    jejak_sql.clear()

    # Act
    penangan = _post(tautan.a, isian)

    # Assert
    assert penangan.kode == kode_diharapkan
    assert jejak_sql, "jejak SQL harus tertangkap agar bukti tanpa tulisan bermakna"
    assert [p for p in jejak_sql if p.lstrip().upper().startswith(AWALAN_TULIS)] == []
    assert _potret_berkas(utama) == sebelum


# --- admin menghapus PIN -------------------------------------------------------------------------

def _autentikasi_admin(pengguna, sandi_diberikan, path=None):
    if pengguna != ADMIN.pengguna or sandi_diberikan != SANDI_ADMIN:
        return None
    return types.SimpleNamespace(id_akun=AKUN_ADMIN, revisi_auth=1, peran="admin")


@pytest.fixture
def admin_sintetis(monkeypatch):
    """Admin uji dengan sandi ulang sintetis; redirect admin dicatat tanpa mengirim apa pun."""
    catatan = []
    monkeypatch.setattr(auth, "cari_akun", lambda pengguna, path=None: {"kunci": "ab" * 32})
    monkeypatch.setattr(auth, "autentikasi", _autentikasi_admin)
    monkeypatch.setattr(h, "_wajib_cookie", lambda penangan, principal: SESI_ADMIN)
    monkeypatch.setattr(h, "_principal_admin", lambda penangan: ADMIN)
    monkeypatch.setattr(h, "_redirect", lambda penangan, lokasi: catatan.append(lokasi))
    return catatan


def _penangan_admin(data):
    tubuh = urllib.parse.urlencode(data).encode("utf-8")
    headers = email.message.Message()
    headers["Host"] = HOST_UJI
    headers["Content-Type"] = "application/x-www-form-urlencoded"
    headers["Content-Length"] = str(len(tubuh))
    return types.SimpleNamespace(headers=headers, rfile=io.BytesIO(tubuh), client_address=ALAMAT_KLIEN)


def _isian_hapus_admin(siswa_id):
    token = form_token.buat_token(ADMIN, SESI_ADMIN, domain=pin_adm.DOMAIN_TOKEN, aksi=pin_adm._aksi(siswa_id))
    return {"siswa_id": str(siswa_id), "token": token, "verifikasi_wa": "1", "reauth": SANDI_ADMIN}


def test_admin_hapus_pin_menutup_tirai_tautan_anak_itu_saja(anak, tautan, utama, akun_dan_isi_palsu, admin_sintetis):
    # Arrange: tirai dua anak terbuka lewat tautan masing-masing
    cookie_a = _cookie_tirai(tautan.a, anak.a)
    cookie_b = _cookie_tirai(tautan.b, anak.b)
    assert tirai_tautan.terbuka(cookie_a, tautan.a, anak.a) is True
    penangan = _penangan_admin(_isian_hapus_admin(anak.a))

    # Act
    diproses = pin_adm.tangani_post(penangan, pin_adm.RUTE)

    # Assert: sukses, redirect tercatat, tirai anak A tutup, tirai anak B tetap
    assert diproses is True
    assert len(admin_sintetis) == 1 and "pesan=pin-dihapus" in admin_sintetis[0]
    assert tirai_tautan.terbuka(cookie_a, tautan.a, anak.a) is False
    assert tirai_tautan.terbuka(cookie_b, tautan.b, anak.b) is True

    # Assert: PIN baru yang dipasang kemudian tidak dibuka oleh cookie lama
    with database.buka(utama) as kon:
        pin_store.simpan(kon, anak.a, PIN_BARU, T0)
    assert 'name="pin"' in _get(tautan.a, cookie=cookie_a).teks()


# --- origin lintas situs lewat server nyata ------------------------------------------------------

@pytest.fixture
def murid_bertautan(server):
    murid = buat_murid(server, "murid-tirai-tautan", "Raka Sintetis")
    with server.buka() as kon:
        pin_store.simpan(kon, murid.siswa_id, PIN_BENAR, T0)
    token = dasar.pastikan_tautan(murid.siswa_id, OLEH, kini=KINI)
    return types.SimpleNamespace(murid=murid, token=token, jalur=AWALAN + token)


def test_pin_benar_lewat_server_memberi_cookie_tirai_lalu_halaman_anak(server, murid_bertautan):
    # Arrange
    token, jalur, siswa_id = murid_bertautan.token, murid_bertautan.jalur, murid_bertautan.murid.siswa_id

    # Act: GET tanpa cookie, lalu POST PIN benar dari asal yang sama
    kode_form, isi_form, _tajuk = minta_mentah(server, jalur)
    kode_pin, _isi, tajuk = minta_mentah(server, jalur, None, _isian(token, siswa_id, PIN_BENAR),
                                         {"Origin": server.alamat})

    # Assert: form tanpa data, lalu 303 dengan atribut cookie sesuai tautan ini
    assert kode_form == 200 and 'name="pin"' in isi_form and "Raka Sintetis" not in isi_form
    assert kode_pin == 303 and tajuk["Location"] == jalur
    atribut = tajuk["Set-Cookie"].split("; ")
    assert sorted(atribut[1:]) == sorted(["Path=" + jalur, "Max-Age=1800", "HttpOnly", "SameSite=Strict"])

    # Act / Assert: GET dengan cookie itu menampilkan halaman anak tanpa form PIN
    nilai = atribut[0].split("=", 1)[1]
    kode_anak, isi_anak, _tajuk = minta_mentah(server, jalur, None, None, {"Cookie": "ortu_tirai=" + nilai})
    assert kode_anak == 200
    assert "Raka Sintetis" in isi_anak and 'name="pin"' not in isi_anak


@pytest.mark.parametrize("header_lintas", [{"Sec-Fetch-Site": "cross-site"}, {"Origin": "https://situs-lain.example"}],
                         ids=["fetch_metadata_lintas", "origin_lain"])
def test_post_pin_lintas_situs_403_tanpa_efek_sedangkan_asal_sama_303(server, murid_bertautan, periksa_dicatat, header_lintas):
    # Arrange: token form dan PIN benar; hanya asal yang berbeda
    token, jalur, siswa_id = murid_bertautan.token, murid_bertautan.jalur, murid_bertautan.murid.siswa_id
    isian = _isian(token, siswa_id, PIN_BENAR)

    # Act
    kode_lintas, isi_lintas, tajuk_lintas = minta_mentah(server, jalur, None, isian, header_lintas)
    kode_asal, _isi, tajuk_asal = minta_mentah(server, jalur, None, isian, {"Origin": server.alamat})

    # Assert: lintas situs ditolak sebelum tautan; kontrol asal sama dengan data identik berhasil
    assert kode_lintas == 403 and "Permintaan ditolak" in isi_lintas
    assert "Set-Cookie" not in tajuk_lintas
    assert kode_asal == 303 and "Set-Cookie" in tajuk_asal
    assert periksa_dicatat == [siswa_id]
