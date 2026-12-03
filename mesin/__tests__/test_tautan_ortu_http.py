"""Halaman tautan orang tua tanpa login: alias lama, bentuk kanonis, 404/429 seragam, laju gagal, header, log, PIN, form (data sintetis)."""

import email.message
import io
import logging
import time

import pytest

import daftar_anak_gate
import database
import harian_langganan_ringkas as ringkas
import orang_tua_data
import orang_tua_pages as halaman_ortu
import pin_orang_tua_store as pin_store
import support_pages
import tautan_ortu_dasar as dasar
import tautan_ortu_http as http
import tautan_ortu_laju as laju
import tautan_ortu_token as tok
import web

KUNCI_HEX = "ab" * 32
SISWA = 7
OLEH = "akun_" + "0" * 32
KINI = "2026-11-28T10:00:00"
HALAMAN_TIDAK_ADA = support_pages.halaman_pesan("404", "<h1>Halaman tidak ada</h1>")
TOKEN_SALAH = "0" * 32 + "." + "0" * 32


class PenanganFalsu:
    """Penangan minimal yang memakai `_kirim_tautan` ASLI dari `web.Penangan`; tanpa sesi atau cookie."""

    def __init__(self, path, ip="203.0.113.9"):
        self.path = path
        self.headers = email.message.Message()
        self.client_address = (ip, 4000)
        self.wfile = io.BytesIO()
        self.kode = None
        self.header_terkirim = []

    def send_response(self, kode):
        self.kode = kode

    def send_header(self, nama, nilai):
        self.header_terkirim.append((nama, nilai))

    def end_headers(self):
        return None

    def _kirim_tautan(self, isi, kode=200, csp=None):
        web.Penangan._kirim_tautan(self, isi, kode, csp)

    def _principal(self):
        raise AssertionError("tautan orang tua tidak boleh membaca sesi")

    def isi(self):
        return self.wfile.getvalue()

    def header(self, nama):
        return [nilai for n, nilai in self.header_terkirim if n == nama]


@pytest.fixture(autouse=True)
def lingkungan(tmp_path, monkeypatch):
    laju._reset()
    monkeypatch.setenv(tok.ENV_KUNCI, KUNCI_HEX)
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "tautan-ortu.db"))
    monkeypatch.setattr(daftar_anak_gate, "aktif", lambda: True)
    yield
    laju._reset()


def _token_aktif():
    return dasar.pastikan_tautan(SISWA, OLEH, kini=KINI)


def _tanpa_halaman(monkeypatch):
    def gagal(siswa_id, *_):
        raise AssertionError("halaman tidak boleh dibentuk untuk tautan tak sah")
    monkeypatch.setattr(http, "_halaman_anak", gagal)


def _pastikan_header_privasi(penangan):
    assert penangan.header("Cache-Control") == ["no-store"]
    assert penangan.header("Referrer-Policy") == ["no-referrer"]
    assert penangan.header("X-Robots-Tag") == ["noindex, nofollow"]
    assert penangan.header("Set-Cookie") == []


def test_token_valid_membuka_halaman_anak_yang_benar_dengan_header_privasi(monkeypatch):
    # Arrange
    token = _token_aktif()
    dipanggil = []
    monkeypatch.setattr(http, "_halaman_anak", lambda siswa_id, *_: dipanggil.append(siswa_id) or b"<html>ok</html>")
    penangan = PenanganFalsu("/ortu/" + token)

    # Act
    diproses = http.tangani_get(penangan, "/ortu/" + token)

    # Assert
    assert diproses is True
    assert dipanggil == [SISWA]
    assert penangan.kode == 200
    assert penangan.isi() == b"<html>ok</html>"
    _pastikan_header_privasi(penangan)


def test_tautan_tak_sah_selalu_404_dengan_isi_identik(monkeypatch):
    # Arrange
    token = _token_aktif()
    handle, mac = tok.pecah_token(token)
    mac_rusak = mac[:-1] + ("0" if mac[-1] != "0" else "1")
    handle_salah = ("0" if handle[0] != "0" else "1") + handle[1:]
    kandidat = [
        "/ortu/" + handle + "." + mac_rusak,
        "/ortu/" + handle_salah + "." + mac,
        "/ortu/" + token[:-1],
        "/ortu/" + token + "x",
        "/ortu/" + token.replace(".", "_"),
        "/ortu/" + token + ";x",
        "/ortu/" + TOKEN_SALAH,
        "/ortu/x",
    ]
    _tanpa_halaman(monkeypatch)

    for jalur in kandidat:
        penangan = PenanganFalsu(jalur)

        # Act
        http.tangani_get(penangan, jalur)

        # Assert
        assert penangan.kode == 404, jalur
        assert penangan.isi() == HALAMAN_TIDAK_ADA, jalur
        assert penangan.header("Cache-Control") == ["no-store"], jalur


def test_tautan_yang_sudah_diputar_menjawab_404_sama(monkeypatch):
    # Arrange
    lama = _token_aktif()
    dasar.putar_tautan(SISWA, OLEH, kini="2026-11-28T11:00:00")
    _tanpa_halaman(monkeypatch)
    penangan = PenanganFalsu("/ortu/" + lama)

    # Act
    http.tangani_get(penangan, "/ortu/" + lama)

    # Assert
    assert penangan.kode == 404
    assert penangan.isi() == HALAMAN_TIDAK_ADA


def test_gerbang_mati_menjawab_404_tanpa_membaca_token(monkeypatch):
    # Arrange
    token = _token_aktif()
    monkeypatch.setattr(daftar_anak_gate, "aktif", lambda: False)
    _tanpa_halaman(monkeypatch)
    penangan = PenanganFalsu("/ortu/" + token)

    # Act
    http.tangani_get(penangan, "/ortu/" + token)

    # Assert
    assert penangan.kode == 404
    assert penangan.isi() == HALAMAN_TIDAK_ADA


def test_kunci_hilang_menjawab_404_tanpa_halaman_dan_tanpa_hitungan(monkeypatch):
    # Arrange
    token = _token_aktif()
    monkeypatch.delenv(tok.ENV_KUNCI)
    _tanpa_halaman(monkeypatch)
    dicatat = []
    monkeypatch.setattr(laju, "catat_gagal", lambda ip, **kw: dicatat.append(ip))
    penangan = PenanganFalsu("/ortu/" + token)

    # Act
    http.tangani_get(penangan, "/ortu/" + token)

    # Assert
    assert penangan.kode == 404
    assert penangan.isi() == HALAMAN_TIDAK_ADA
    assert dicatat == []


def test_gagal_berulang_dari_satu_ip_memblokir_dengan_429(monkeypatch):
    # Arrange
    _tanpa_halaman(monkeypatch)
    for _ in range(laju.BATAS_GAGAL):
        http.tangani_get(PenanganFalsu("/ortu/" + TOKEN_SALAH), "/ortu/" + TOKEN_SALAH)
    penangan = PenanganFalsu("/ortu/" + TOKEN_SALAH)

    # Act
    http.tangani_get(penangan, "/ortu/" + TOKEN_SALAH)

    # Assert
    assert penangan.kode == 429
    assert penangan.isi() == http.HALAMAN_LAJU
    _pastikan_header_privasi(penangan)


def test_token_sah_tidak_kena_429_dari_ip_yang_sudah_diblokir(monkeypatch):
    # Arrange
    token = _token_aktif()
    monkeypatch.setattr(http, "_halaman_anak", lambda siswa_id, *_: b"ok")
    for _ in range(laju.BATAS_GAGAL):
        http.tangani_get(PenanganFalsu("/ortu/" + TOKEN_SALAH), "/ortu/" + TOKEN_SALAH)
    sah = PenanganFalsu("/ortu/" + token)

    # Act
    http.tangani_get(sah, "/ortu/" + token)

    # Assert
    assert sah.kode == 200
    assert sah.isi() == b"ok"


def test_ip_lain_tidak_ikut_terblokir(monkeypatch):
    # Arrange
    token = _token_aktif()
    monkeypatch.setattr(http, "_halaman_anak", lambda siswa_id, *_: b"ok")
    for _ in range(laju.BATAS_GAGAL):
        http.tangani_get(PenanganFalsu("/ortu/x"), "/ortu/x")
    penangan = PenanganFalsu("/ortu/" + token, ip="198.51.100.4")

    # Act
    http.tangani_get(penangan, "/ortu/" + token)

    # Assert
    assert penangan.kode == 200


def test_jalur_selain_ortu_tidak_diklaim():
    # Arrange
    penangan = PenanganFalsu("/murid/orang-tua")

    # Act / Assert
    assert http.tangani_get(penangan, "/murid/orang-tua") is False
    assert penangan.kode is None


def test_alias_ortu_dan_ortu_slash_tidak_diklaim_dan_tidak_dihitung(monkeypatch):
    # Arrange: `/ortu` dan `/ortu/` tetap dilayani alias lama (beranda guru)
    dicatat = []
    monkeypatch.setattr(laju, "catat_gagal", lambda ip, **kw: dicatat.append(ip))
    _tanpa_halaman(monkeypatch)

    for jalur in ("/ortu", "/ortu/"):
        penangan = PenanganFalsu(jalur)

        # Act
        diklaim = http.tangani_get(penangan, jalur)

        # Assert
        assert diklaim is False, jalur
        assert penangan.kode is None, jalur
    assert dicatat == []


def test_bentuk_tidak_kanonis_404_walau_token_valid(monkeypatch):
    # Arrange: dispatcher memberi jalur yang sudah di-rstrip dan tanpa `;params`, tetapi path mentah berbeda
    token = _token_aktif()
    _tanpa_halaman(monkeypatch)
    for path_mentah in ("/ortu/" + token + "/", "/ortu/" + token + ";x"):
        penangan = PenanganFalsu(path_mentah)

        # Act
        http.tangani_get(penangan, "/ortu/" + token)

        # Assert
        assert penangan.kode == 404, path_mentah
        assert penangan.isi() == HALAMAN_TIDAK_ADA, path_mentah


def test_header_privasi_ada_pada_404_dan_429(monkeypatch):
    # Arrange
    _tanpa_halaman(monkeypatch)
    tidak_ada = PenanganFalsu("/ortu/" + TOKEN_SALAH)

    # Act: 404 pada percobaan pertama, lalu IP diblokir dan dapat 429
    http.tangani_get(tidak_ada, "/ortu/" + TOKEN_SALAH)
    for _ in range(laju.BATAS_GAGAL - 1):
        http.tangani_get(PenanganFalsu("/ortu/" + TOKEN_SALAH), "/ortu/" + TOKEN_SALAH)
    diblokir = PenanganFalsu("/ortu/" + TOKEN_SALAH)
    http.tangani_get(diblokir, "/ortu/" + TOKEN_SALAH)

    # Assert
    assert tidak_ada.kode == 404
    _pastikan_header_privasi(tidak_ada)
    assert diblokir.kode == 429
    _pastikan_header_privasi(diblokir)


def test_log_tidak_memuat_token(caplog, monkeypatch):
    # Arrange: galat tak terduga yang pesannya memuat token; log hanya boleh memuat nama jenis galat
    token = _token_aktif()
    handle, mac = tok.pecah_token(token)
    caplog.set_level(logging.DEBUG)

    def galat_berisi_token(siswa_id, *_):
        raise ValueError(token)
    monkeypatch.setattr(http, "_halaman_anak", galat_berisi_token)
    penangan = PenanganFalsu("/ortu/" + token)

    # Act
    http.tangani_get(penangan, "/ortu/" + token)

    # Assert
    assert penangan.kode == 404
    assert token not in caplog.text
    assert handle not in caplog.text
    assert mac not in caplog.text
    assert "ValueError" in caplog.text


def test_mac_rusak_tidak_pernah_membuka_basis_data(monkeypatch):
    # Arrange
    token = _token_aktif()
    handle, mac = tok.pecah_token(token)
    rusak = handle + "." + ("0" if mac[0] != "0" else "1") + mac[1:]
    dipanggil = []
    monkeypatch.setattr(dasar, "_buka_baca", lambda path=None: dipanggil.append(path))
    _tanpa_halaman(monkeypatch)
    penangan = PenanganFalsu("/ortu/" + rusak)

    # Act
    http.tangani_get(penangan, "/ortu/" + rusak)

    # Assert
    assert penangan.kode == 404
    assert dipanggil == []


def test_anak_ber_pin_lewat_tautan_hanya_mendapat_form_pin_tanpa_data(tmp_path, monkeypatch):
    # Arrange: anak punya PIN tirai, tirai tautan tertutup; isi data (kumpulkan) tidak boleh tersentuh sama sekali
    utama = tmp_path / "utama.db"
    database.siapkan(utama)
    monkeypatch.setattr(database, "BAWAAN", utama)
    with database.buka(utama) as kon:
        siswa = database.tambah_siswa(kon, "Raka Sintetis", pemilik="guru-uji")
        pin_store.simpan(kon, siswa, "1234", int(time.time()))
    monkeypatch.setattr(http, "_id_akun_murid", lambda kon, siswa_id: "akun_" + "1" * 32)

    def tidak_boleh(*args, **kwargs):
        raise AssertionError("data anak ber-PIN tidak boleh dibaca lewat tautan")
    monkeypatch.setattr(orang_tua_data, "kumpulkan", tidak_boleh)
    token = dasar.pastikan_tautan(siswa, OLEH, kini=KINI)
    penangan = PenanganFalsu("/ortu/" + token)

    # Act
    http.tangani_get(penangan, "/ortu/" + token)

    # Assert
    assert penangan.kode == 200
    isi = penangan.isi().decode("utf-8")
    assert '<form method="post" action="/ortu/%s">' % token in isi
    assert 'name="token"' in isi and 'name="pin"' in isi
    assert "Admin bisa menghapus PIN, lalu Ayah/Bunda memasang PIN baru." in isi
    assert "Raka Sintetis" not in isi
    assert http.BLOK_PIN not in isi


def test_bersihkan_halaman_membuang_blok_pin_dan_meng_escape_nama():
    # Arrange
    data = orang_tua_data.DataOrangTua(nama_anak="<script>x</script>", hasil_cek={"status": "belum_mulai"},
                                       laporan=None, status_pesanan=None)
    mentah = halaman_ortu.halaman_isi(data, False).decode("utf-8")
    assert http.BLOK_PIN in mentah

    # Act
    hasil = http._bersihkan(mentah, "<script>x</script>")

    # Assert
    assert hasil is not None
    assert http.BLOK_PIN not in hasil
    assert "/murid/orang-tua/pin" not in hasil
    assert "<form" not in hasil.lower()
    assert "Halaman ini khusus orang tua &lt;script&gt;x&lt;/script&gt;. Mohon tidak dibagikan ke grup." in hasil
    assert "<script>x</script>" not in hasil


def test_bersihkan_membuang_form_di_luar_blok_pin_tanpa_menggagalkan_halaman():
    # Arrange: form sakelar paket/Latihan Harian ada di luar blok PIN
    teks = ("<main id=utama class=murid-kanvas-st><div>Latihan</div>" + http.BLOK_PIN
            + '<form method="post" action="/murid/langganan/buat"><button>Mulai</button></form>'
            + "<div>Kelas</div></main>")

    # Act
    hasil = http._bersihkan(teks, "Raka")

    # Assert
    assert hasil is not None
    assert "<form" not in hasil.lower() and "</form" not in hasil.lower()
    assert "Mulai" not in hasil
    assert "Kelas" in hasil and "Latihan" in hasil
    assert "Halaman ini khusus orang tua Raka. Mohon tidak dibagikan ke grup." in hasil


def test_bersihkan_gagal_tertutup_bila_form_tak_tertutup():
    # Arrange
    teks = "<main id=utama class=murid-kanvas-st>" + http.BLOK_PIN + '<form method="post"><button>x</button></main>'

    # Act / Assert
    assert http._bersihkan(teks, "Raka") is None


def test_bersihkan_gagal_tertutup_bila_jangkar_tidak_tepat():
    # Act / Assert
    assert http._bersihkan("<p>tanpa jangkar</p>", "Raka") is None


def test_halaman_dikunci_pin_tidak_memuat_data_dan_meng_escape_nama():
    # Act
    isi = http.halaman_dikunci("<b>Raka</b>").decode("utf-8")

    # Assert
    assert "dikunci PIN" in isi
    assert "<b>Raka</b>" not in isi
    assert "&lt;b&gt;Raka&lt;/b&gt;" in isi


@pytest.mark.parametrize("akun, diharapkan", [
    ({"id_akun": "akun_" + "1" * 32, "peran": "murid", "siswa_id": SISWA}, "akun_" + "1" * 32),
    ({"id_akun": "akun_" + "1" * 32, "peran": "guru", "siswa_id": SISWA}, None),
    ({"id_akun": "akun_" + "1" * 32, "peran": "murid", "siswa_id": SISWA + 1}, None),
    ({"id_akun": "akun_" + "1" * 32, "peran": "murid", "siswa_id": SISWA, "dinonaktifkan": True}, None),
])
def test_id_akun_murid_hanya_akun_aktif_milik_anak_ini(monkeypatch, akun, diharapkan):
    # Arrange
    import auth
    import students
    monkeypatch.setattr(students, "akun_murid_dari_siswa", lambda kon, siswa_id: "raka")
    monkeypatch.setattr(auth, "cari_akun", lambda pengguna: dict(akun))

    # Act / Assert
    assert http._id_akun_murid(None, SISWA) == diharapkan


@pytest.mark.parametrize("langganan", [
    ringkas.Ringkasan("gratis", None, 0, None),
    ringkas.Ringkasan("langganan", "2026-12-23T03:00:00", 20, None, None, "Latihan 1 Bulan"),
    ringkas.Ringkasan("langganan", None, 0, "belum_dibayar", None, "Latihan 1 Bulan"),
])
def test_halaman_nyata_dengan_sakelar_paket_dan_latihan_tetap_lolos_bersihkan(langganan):
    # Arrange: komposisi halaman orang tua sungguhan dengan sakelar paket aktif dan berbagai keadaan Latihan Harian
    data = orang_tua_data.DataOrangTua(nama_anak="Raka Sintetis", hasil_cek={"status": "belum_mulai"},
                                       laporan=None, status_pesanan=None, langganan=langganan)
    mentah = halaman_ortu.halaman_isi(data, False, tautan_paket=True,
                                      harga_kelas={"private": None, "mini": None}).decode("utf-8")

    # Act
    hasil = http._bersihkan(mentah, "Raka Sintetis")

    # Assert
    assert hasil is not None
    assert http.BLOK_PIN not in hasil
    assert "<form" not in hasil.lower()
