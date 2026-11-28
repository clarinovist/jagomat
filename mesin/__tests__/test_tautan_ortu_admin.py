"""Putar tautan orang tua oleh admin: hanya admin, token form terikat anak, konfirmasi, dan 404 seragam (data sintetis)."""

import email.message
import re
import types

import pytest

import admin_http as h
import admin_security
import auth
import database
import form_token
import tautan_ortu_admin as adm
import tautan_ortu_dasar as dasar
import tautan_ortu_token as tok

KUNCI_AKUN = "ab" * 32
SESI = "sesi-uji-admin"
ADMIN = types.SimpleNamespace(id_akun="akun_" + "2" * 32, pengguna="admin-uji", peran="admin", revisi_auth=1)
POLA_TOKEN_DI_BADAN = re.compile(r"/ortu/([0-9a-f]{32}\.[0-9a-f]{32})")
WAJIB_COOKIE_ASLI = h._wajib_cookie  # dicatat sebelum fixture menggantinya dengan sesi uji


@pytest.fixture
def anak(tmp_path, monkeypatch):
    monkeypatch.setenv(tok.ENV_KUNCI, "cd" * 32)
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "tautan-ortu.db"))
    utama = tmp_path / "utama.db"
    database.siapkan(utama)
    monkeypatch.setattr(database, "BAWAAN", utama)
    with database.buka(utama) as kon:
        siswa = database.tambah_siswa(kon, "Raka Sintetis", pemilik="guru-uji")
    monkeypatch.setattr(auth, "cari_akun", lambda pengguna, path=None: {"kunci": KUNCI_AKUN})
    monkeypatch.setattr(h, "_wajib_cookie", lambda penangan, principal: SESI)
    monkeypatch.setattr(h, "_halaman_admin", lambda principal, section, isi, **kw: isi.encode("utf-8")
                        if isinstance(isi, str) else isi)
    return siswa


@pytest.fixture
def respons(monkeypatch):
    catatan = []

    def catat(penangan, isi, kode=200, **kw):
        catatan.append((kode, isi))

    monkeypatch.setattr(h, "_kirim_privat", catat)
    return catatan


def _form(siswa_id, principal=ADMIN, konfirmasi="1", token=None):
    token_form = token or form_token.buat_token(principal, SESI, domain=adm.DOMAIN_TOKEN,
                                                aksi=adm._aksi(siswa_id))
    data = {"siswa_id": str(siswa_id), "token": token_form}
    if konfirmasi is not None:
        data["konfirmasi"] = konfirmasi
    return data


def _penangan():
    return types.SimpleNamespace(headers=email.message.Message(), client_address=("203.0.113.9", 4000))


def _kirim(monkeypatch, principal, data):
    monkeypatch.setattr(h, "_principal_admin", lambda penangan: principal)
    monkeypatch.setattr(admin_security, "baca_form", lambda penangan, **kw: dict(data))
    return adm.tangani_post(_penangan(), adm.RUTE)


def test_putar_oleh_admin_membuat_tautan_baru_dan_mematikan_yang_lama(anak, respons, monkeypatch):
    # Arrange
    lama = dasar.pastikan_tautan(anak, "sistem", kini="2026-11-28T10:00:00")

    # Act
    diproses = _kirim(monkeypatch, ADMIN, _form(anak))

    # Assert
    assert diproses is True
    kode, isi = respons[-1]
    assert kode == 200
    baru = POLA_TOKEN_DI_BADAN.search(isi.decode("utf-8")).group(1)
    assert baru != lama
    assert dasar.siswa_dari_token(lama) is None
    assert dasar.siswa_dari_token(baru) == anak


def test_non_admin_menjawab_404_tanpa_putar(anak, respons, monkeypatch):
    # Arrange
    lama = dasar.pastikan_tautan(anak, "sistem", kini="2026-11-28T10:00:00")
    monkeypatch.setattr(h, "_principal_admin", lambda penangan: None)

    # Act
    _kirim(monkeypatch, None, _form(anak))

    # Assert
    assert respons[-1][0] == 404
    assert dasar.siswa_dari_token(lama) == anak


def test_token_form_tidak_sah_menjawab_403_tanpa_putar(anak, respons, monkeypatch):
    # Arrange
    lama = dasar.pastikan_tautan(anak, "sistem", kini="2026-11-28T10:00:00")

    # Act
    _kirim(monkeypatch, ADMIN, _form(anak, token="salah.token"))

    # Assert
    assert respons[-1][0] == 403
    assert dasar.siswa_dari_token(lama) == anak


def test_token_form_untuk_anak_lain_ditolak_403(anak, respons, monkeypatch):
    # Arrange
    token_anak_lain = form_token.buat_token(ADMIN, SESI, domain=adm.DOMAIN_TOKEN, aksi=adm._aksi(anak + 1))

    # Act
    _kirim(monkeypatch, ADMIN, _form(anak, token=token_anak_lain))

    # Assert
    assert respons[-1][0] == 403


def test_konfirmasi_wajib_400_tanpa_putar(anak, respons, monkeypatch):
    # Arrange
    lama = dasar.pastikan_tautan(anak, "sistem", kini="2026-11-28T10:00:00")

    # Act
    _kirim(monkeypatch, ADMIN, _form(anak, konfirmasi=None))

    # Assert
    assert respons[-1][0] == 400
    assert dasar.siswa_dari_token(lama) == anak


@pytest.mark.parametrize("siswa_id", ["", "0", "07", "abc", " 7", "-1", "9" * 19])
def test_siswa_id_tidak_kanonis_menjawab_400(anak, respons, monkeypatch, siswa_id):
    # Arrange
    data = {"siswa_id": siswa_id, "token": "x", "konfirmasi": "1"}

    # Act
    _kirim(monkeypatch, ADMIN, data)

    # Assert
    assert respons[-1][0] == 400


def test_anak_tidak_ada_menjawab_404(anak, respons, monkeypatch):
    # Arrange
    tidak_ada = anak + 999

    # Act
    _kirim(monkeypatch, ADMIN, _form(tidak_ada))

    # Assert
    assert respons[-1][0] == 404
    assert dasar.tautan_aktif(tidak_ada) is None


def test_kunci_server_hilang_menjawab_503_tanpa_perubahan(anak, respons, monkeypatch):
    # Arrange
    lama = dasar.pastikan_tautan(anak, "sistem", kini="2026-11-28T10:00:00")
    monkeypatch.delenv(tok.ENV_KUNCI)

    # Act
    _kirim(monkeypatch, ADMIN, _form(anak))

    # Assert
    assert respons[-1][0] == 503
    monkeypatch.setenv(tok.ENV_KUNCI, "cd" * 32)
    assert dasar.siswa_dari_token(lama) == anak


def test_jalur_lain_tidak_diklaim(respons):
    # Act / Assert
    assert adm.tangani_post(object(), "/admin/lain") is False
    assert respons == []


def test_form_putar_memuat_token_terikat_anak_dan_konfirmasi_wajib(anak):
    # Act
    formulir = adm.form_putar(ADMIN, SESI, anak)

    # Assert
    assert f'action="{adm.RUTE}"' in formulir
    assert f'name="siswa_id" value="{anak}"' in formulir
    assert 'name="token"' in formulir
    assert 'name="konfirmasi"' in formulir and "required" in formulir
    assert re.search(r'name="token" value="\d+\.[0-9a-f]+"', formulir)


def test_putar_dengan_basic_auth_ditolak_403_tanpa_perubahan(anak, respons, monkeypatch):
    # Arrange: principal Basic tidak punya cookie sesi, jadi `_wajib_cookie` asli harus menolak
    lama = dasar.pastikan_tautan(anak, "sistem", kini="2026-11-28T10:00:00")
    basic = types.SimpleNamespace(id_akun=ADMIN.id_akun, pengguna=ADMIN.pengguna, peran="admin",
                                  revisi_auth=1, metode="basic")
    monkeypatch.setattr(h, "_wajib_cookie", WAJIB_COOKIE_ASLI)

    # Act
    _kirim(monkeypatch, basic, _form(anak))

    # Assert
    assert respons[-1][0] == 403
    assert dasar.siswa_dari_token(lama) == anak


def test_hasil_putar_memuat_peringatan_jangan_muat_ulang(anak, respons, monkeypatch):
    # Arrange
    dasar.pastikan_tautan(anak, "sistem", kini="2026-11-28T10:00:00")

    # Act
    _kirim(monkeypatch, ADMIN, _form(anak))

    # Assert
    isi = respons[-1][1].decode("utf-8")
    assert adm.COPY_PERINGATAN in isi
    assert "memutar tautan" in isi
