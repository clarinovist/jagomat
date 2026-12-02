"""Token form PIN dan penanda tirai tautan orang tua (`tirai_tautan`): unit tanpa HTTP, data SINTETIS.

Waktu uji memakai menit penuh (kelipatan 60 detik) supaya batas 15 menit dan 30 menit tepat sasaran.
"""

import email.message

import pytest

import tautan_ortu_token as tok
import tirai_tautan as tt

KUNCI_HEX = "ab" * 32
TOKEN_A = "1" * 32 + "." + "a" * 32
TOKEN_B = "2" * 32 + "." + "b" * 32
JALUR_A = "/ortu/" + TOKEN_A
SISWA = 7
SISWA_LAIN = 8
T0 = 1_800_000_000  # kelipatan 60 detik
MENIT = 60


@pytest.fixture(autouse=True)
def kunci_dan_penanda_bersih(monkeypatch):
    monkeypatch.setenv(tok.ENV_KUNCI, KUNCI_HEX)
    tt._reset()
    yield
    tt._reset()


def _ganti_karakter_akhir(teks):
    return teks[:-1] + ("0" if teks[-1] != "0" else "1")


def _header_cookie(nilai):
    pesan = email.message.Message()
    if nilai is not None:
        pesan["Cookie"] = nilai
    return pesan


# --- token form PIN ---------------------------------------------------------------------------------

def test_token_form_sah_untuk_tautan_dan_anak_yang_sama():
    # Arrange
    token = tt.buat_token_form(TOKEN_A, SISWA, sekarang=T0)

    # Act / Assert
    assert tt.token_form_sah(token, TOKEN_A, SISWA, sekarang=T0) is True


def test_token_form_masih_sah_tepat_lima_belas_menit_lalu_ditolak():
    # Arrange
    token = tt.buat_token_form(TOKEN_A, SISWA, sekarang=T0)

    # Act / Assert
    assert tt.token_form_sah(token, TOKEN_A, SISWA, sekarang=T0 + tt.UMUR_FORM_DETIK) is True
    assert tt.token_form_sah(token, TOKEN_A, SISWA, sekarang=T0 + tt.UMUR_FORM_DETIK + MENIT) is False


def test_token_form_ditolak_untuk_tautan_lain():
    # Arrange
    token = tt.buat_token_form(TOKEN_A, SISWA, sekarang=T0)

    # Act / Assert
    assert tt.token_form_sah(token, TOKEN_B, SISWA, sekarang=T0) is False


def test_token_form_ditolak_untuk_anak_lain():
    # Arrange
    token = tt.buat_token_form(TOKEN_A, SISWA, sekarang=T0)

    # Act / Assert
    assert tt.token_form_sah(token, TOKEN_A, SISWA_LAIN, sekarang=T0) is False


def test_token_form_dari_menit_masa_depan_ditolak():
    # Arrange
    token = tt.buat_token_form(TOKEN_A, SISWA, sekarang=T0 + 2 * MENIT)

    # Act / Assert
    assert tt.token_form_sah(token, TOKEN_A, SISWA, sekarang=T0) is False


def test_token_form_dengan_mac_diubah_ditolak():
    # Arrange
    token = tt.buat_token_form(TOKEN_A, SISWA, sekarang=T0)

    # Act / Assert
    assert tt.token_form_sah(_ganti_karakter_akhir(token), TOKEN_A, SISWA, sekarang=T0) is False


@pytest.mark.parametrize(
    "token",
    ["", "tanpa-titik", "1.2.3", ".abc", "abc.def", "123.", "9" * 13 + ".ab", None, 12345, b"1800.ab"],
    ids=["kosong", "tanpa_titik", "dua_titik", "menit_kosong", "menit_bukan_digit", "mac_kosong",
         "menit_terlalu_panjang", "none", "bukan_teks", "bytes"],
)
def test_token_form_bentuk_rusak_ditolak(token):
    # Act / Assert
    assert tt.token_form_sah(token, TOKEN_A, SISWA, sekarang=T0) is False


def test_tanpa_kunci_server_buat_token_melempar_dan_verifikasi_menolak(monkeypatch):
    # Arrange
    token = tt.buat_token_form(TOKEN_A, SISWA, sekarang=T0)
    monkeypatch.delenv(tok.ENV_KUNCI)

    # Act / Assert
    with pytest.raises(tok.KunciTidakAda):
        tt.buat_token_form(TOKEN_A, SISWA, sekarang=T0)
    assert tt.token_form_sah(token, TOKEN_A, SISWA, sekarang=T0) is False


# --- penanda tirai terbuka --------------------------------------------------------------------------

def test_buka_membuat_nilai_yang_terbuka_untuk_tautan_dan_anak_itu():
    # Arrange / Act
    nilai = tt.buka(TOKEN_A, SISWA, sekarang=T0)

    # Assert
    assert tt.terbuka(nilai, TOKEN_A, SISWA, sekarang=T0) is True


def test_cookie_benar_ditolak_untuk_tautan_lain():
    # Arrange
    nilai = tt.buka(TOKEN_A, SISWA, sekarang=T0)

    # Act / Assert
    assert tt.terbuka(nilai, TOKEN_B, SISWA, sekarang=T0) is False


def test_cookie_benar_ditolak_untuk_anak_lain():
    # Arrange
    nilai = tt.buka(TOKEN_A, SISWA, sekarang=T0)

    # Act / Assert
    assert tt.terbuka(nilai, TOKEN_A, SISWA_LAIN, sekarang=T0) is False


def test_tirai_tertutup_tepat_setelah_tiga_puluh_menit():
    # Arrange
    nilai = tt.buka(TOKEN_A, SISWA, sekarang=T0)

    # Act / Assert
    assert tt.terbuka(nilai, TOKEN_A, SISWA, sekarang=T0 + tt.UMUR_TIRAI_DETIK - 1) is True
    assert tt.terbuka(nilai, TOKEN_A, SISWA, sekarang=T0 + tt.UMUR_TIRAI_DETIK) is False


def test_tutup_siswa_menutup_semua_tirai_anak_itu_saja():
    # Arrange
    dua_tautan_anak = [tt.buka(TOKEN_A, SISWA, sekarang=T0), tt.buka(TOKEN_B, SISWA, sekarang=T0)]
    tirai_anak_lain = tt.buka(TOKEN_A, SISWA_LAIN, sekarang=T0)

    # Act
    tt.tutup_siswa(SISWA)

    # Assert
    assert tt.terbuka(dua_tautan_anak[0], TOKEN_A, SISWA, sekarang=T0) is False
    assert tt.terbuka(dua_tautan_anak[1], TOKEN_B, SISWA, sekarang=T0) is False
    assert tt.terbuka(tirai_anak_lain, TOKEN_A, SISWA_LAIN, sekarang=T0) is True


@pytest.mark.parametrize("nilai", [None, 123, b"abc", "", "x" * 257, "f" * 64],
                         ids=["none", "bukan_teks", "bytes", "kosong", "terlalu_panjang", "tak_dikenal"])
def test_nilai_cookie_bukan_teks_sah_atau_tak_dikenal_ditolak(nilai):
    # Arrange
    tt.buka(TOKEN_A, SISWA, sekarang=T0)

    # Act / Assert
    assert tt.terbuka(nilai, TOKEN_A, SISWA, sekarang=T0) is False


# --- atribut cookie dan pembacaan header ----------------------------------------------------------

def test_header_cookie_berisi_path_tepat_dan_atribut_wajib():
    # Act
    kue = tt.header_cookie("nilai-uji", JALUR_A, False)

    # Assert
    assert kue.split("; ") == [
        "ortu_tirai=nilai-uji", "Path=/ortu/" + TOKEN_A, "Max-Age=1800", "HttpOnly", "SameSite=Strict",
    ]


def test_header_cookie_menambah_secure_hanya_bila_https():
    # Act / Assert
    assert tt.header_cookie("nilai-uji", JALUR_A, True).split("; ")[-1] == "Secure"
    assert "Secure" not in tt.header_cookie("nilai-uji", JALUR_A, False).split("; ")


@pytest.mark.parametrize("header", ["ortu_tirai=abc", "a=1; ortu_tirai=abc; b=2", "ortu_tirai=abc; sesi=xyz"])
def test_baca_cookie_mengambil_nilai_tirai_dari_header_berisi_beberapa_cookie(header):
    # Act / Assert
    assert tt.baca_cookie(_header_cookie(header)) == "abc"


def test_baca_cookie_tanpa_cookie_tirai_atau_tanpa_header_mengembalikan_none():
    # Act / Assert
    assert tt.baca_cookie(_header_cookie("a=1; sesi=2")) is None
    assert tt.baca_cookie(_header_cookie(None)) is None
    assert tt.baca_cookie(None) is None


@pytest.mark.parametrize("header", ['ortu_tirai="abc', "ortu_tirai=ab\x01c"], ids=["kutip_tak_tertutup", "karakter_kendali"])
def test_baca_cookie_header_rusak_mengembalikan_none(header):
    # Act / Assert
    assert tt.baca_cookie(_header_cookie(header)) is None


def test_baca_cookie_ganda_dianggap_tidak_ada():
    headers = {"Cookie": "ortu_tirai=abc; lain=1; ortu_tirai=xyz"}
    assert tt.baca_cookie(headers) is None
