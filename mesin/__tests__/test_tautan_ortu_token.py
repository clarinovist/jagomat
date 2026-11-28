"""Token tautan orang tua: bentuk, MAC terikat kunci server, dan gagal tertutup tanpa kunci (data sintetis)."""

import pytest

import tautan_ortu_token as tok

KUNCI_HEX = "ab" * 32
KUNCI_LAIN_HEX = "cd" * 32


@pytest.fixture
def kunci(monkeypatch):
    monkeypatch.setenv(tok.ENV_KUNCI, KUNCI_HEX)
    return bytes.fromhex(KUNCI_HEX)


def test_handle_baru_32_hex_dan_tidak_berulang():
    # Arrange / Act
    handle_a = tok.handle_baru()
    handle_b = tok.handle_baru()

    # Assert
    assert len(handle_a) == 32
    assert set(handle_a) <= set("0123456789abcdef")
    assert handle_a != handle_b


def test_token_utuh_berbentuk_handle_titik_mac(kunci):
    # Arrange
    handle = tok.handle_baru()

    # Act
    token = tok.bentuk_token(kunci, handle)

    # Assert
    assert len(token) == tok.PANJANG_TOKEN == 65
    assert tok.pecah_token(token) == (handle, token.split(".")[1])


def test_mac_berubah_bila_kunci_berbeda(monkeypatch):
    # Arrange
    handle = "0" * 32
    monkeypatch.setenv(tok.ENV_KUNCI, KUNCI_HEX)
    token_a = tok.bentuk_token(tok.kunci_server(), handle)
    monkeypatch.setenv(tok.ENV_KUNCI, KUNCI_LAIN_HEX)

    # Act
    token_b = tok.bentuk_token(tok.kunci_server(), handle)

    # Assert
    assert token_a != token_b


def test_mac_sah_menerima_mac_yang_benar_dan_menolak_satu_karakter_beda(kunci):
    # Arrange
    handle = tok.handle_baru()
    _, mac = tok.pecah_token(tok.bentuk_token(kunci, handle))
    mac_rusak = ("0" if mac[0] != "0" else "1") + mac[1:]

    # Act / Assert
    assert tok.mac_sah(kunci, handle, mac) is True
    assert tok.mac_sah(kunci, handle, mac_rusak) is False


@pytest.mark.parametrize("token", [
    None,
    12345,
    "",
    "pendek",
    "a" * 64,
    "a" * 66,
    "A" * 32 + "." + "a" * 32,
    "g" * 32 + "." + "a" * 32,
    "a" * 32 + "/" + "a" * 32,
    "a" * 32 + "." + "a" * 31,
    "a" * 32 + "." + "a" * 32 + "x",
    "a" * 32 + "." + "a" * 32 + "\n",
])
def test_bentuk_token_tak_sah_ditolak_tanpa_akses_basis_data(token):
    # Act / Assert
    assert tok.pecah_token(token) is None


def test_kunci_tidak_ada_gagal_tertutup(monkeypatch):
    # Arrange
    monkeypatch.delenv(tok.ENV_KUNCI, raising=False)

    # Act / Assert
    with pytest.raises(tok.KunciTidakAda):
        tok.kunci_server()


@pytest.mark.parametrize("nilai", ["", "   ", "zz" * 32, "ab" * 31])
def test_kunci_kosong_hex_rusak_atau_terlalu_pendek_gagal_tertutup(monkeypatch, nilai):
    # Arrange
    monkeypatch.setenv(tok.ENV_KUNCI, nilai)

    # Act / Assert
    with pytest.raises(tok.KunciTidakAda):
        tok.kunci_server()


def test_kunci_dibaca_dari_env_saat_dipanggil(monkeypatch):
    # Arrange
    monkeypatch.setenv(tok.ENV_KUNCI, KUNCI_HEX)

    # Act
    kunci = tok.kunci_server()

    # Assert
    assert kunci == bytes.fromhex(KUNCI_HEX)
    assert len(kunci) >= tok.MIN_KUNCI_BYTE
