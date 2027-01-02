"""Nama login yang sama menurut pembaca berkas tidak boleh pernah tertulis.

Pembaca `sandi.json` menolak SELURUH berkas bila dua nama sama menurut `casefold()`. Selama penulis hanya
membandingkan `lower()`, satu akun guru bisa membuat login anak berejaan Unicode mirip di samping "siska" dan
semua orang, termasuk pengelola, tidak bisa masuk lagi.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import account_pages  # noqa: E402
import auth  # noqa: E402
import database  # noqa: E402

SANDI = "sandi-uji-12345"
SISKA_MIRIP = "\N{LATIN SMALL LETTER LONG S}iska"
STRASSE_MIRIP = "stra\N{LATIN SMALL LETTER SHARP S}e"
PASANGAN_KEMBAR = [("siska", SISKA_MIRIP), ("strasse", STRASSE_MIRIP), ("Siska", "sISKA")]


@pytest.fixture()
def siap(tmp_path, monkeypatch):
    db = tmp_path / "uji.db"
    berkas = tmp_path / "sandi.json"
    database.siapkan(db)
    monkeypatch.setattr(database, "BAWAAN", db)
    monkeypatch.setattr(auth, "BERKAS_SANDI", berkas)
    auth.simpan_sandi(SANDI, "guru", berkas)
    return db


def _jumlah_siswa(db) -> int:
    with database.buka(db) as kon:
        return kon.execute("SELECT COUNT(*) FROM siswa").fetchone()[0]


@pytest.mark.parametrize("lama, kembar", PASANGAN_KEMBAR)
def test_tambah_akun_menolak_nama_kembar_dan_berkas_utuh(siap, lama, kembar):
    auth.tambah_akun(lama, SANDI, "murid")
    sebelum = auth.BERKAS_SANDI.read_bytes()

    with pytest.raises(ValueError, match="sudah dipakai"):
        auth.tambah_akun(kembar, SANDI, "murid")

    assert auth.BERKAS_SANDI.read_bytes() == sebelum
    assert auth.autentikasi("guru", SANDI) is not None
    assert auth.autentikasi(lama, SANDI) is not None


@pytest.mark.parametrize("lama, kembar", PASANGAN_KEMBAR)
def test_ganti_login_murid_menolak_nama_kembar(siap, lama, kembar):
    auth.tambah_akun(lama, SANDI, "murid")
    lain = auth.tambah_akun_dan_principal("budi", SANDI, "murid")
    sebelum = auth.BERKAS_SANDI.read_bytes()

    with pytest.raises(ValueError, match="sudah dipakai"):
        auth.setel_login_murid(lain.id_akun, kembar, SANDI)

    assert auth.BERKAS_SANDI.read_bytes() == sebelum


def test_ganti_login_ke_ejaan_lain_milik_sendiri_boleh(siap):
    akun = auth.tambah_akun_dan_principal("siska", SANDI, "murid")

    assert auth.setel_login_murid(akun.id_akun, "SISKA", SANDI).pengguna == "SISKA"
    assert auth.autentikasi("siska", SANDI) is not None


@pytest.mark.parametrize("lama, kembar", PASANGAN_KEMBAR)
def test_cari_akun_sepakat_dengan_login(siap, lama, kembar):
    auth.tambah_akun(lama, SANDI, "murid")

    assert auth.cari_akun(kembar)["pengguna"] == lama
    assert auth.autentikasi(kembar, SANDI).pengguna == lama


@pytest.mark.parametrize("lama, kembar", PASANGAN_KEMBAR)
def test_form_anak_baru_menolak_tanpa_anak_yatim(siap, lama, kembar):
    auth.tambah_akun(lama, SANDI, "murid")
    jumlah = _jumlah_siswa(siap)

    with database.buka(siap) as kon:
        pesan, galat = account_pages.proses_akun(kon, {
            "aksi": "anak_baru", "nama": "Anak Uji", "nama_akun": kembar,
            "profil_parameter": "P4", "sandi_anak": SANDI,
        }, "guru")

    assert not pesan
    assert "sudah dipakai" in galat
    assert _jumlah_siswa(siap) == jumlah
    assert auth.autentikasi("guru", SANDI) is not None


@pytest.mark.parametrize("lama, kembar", PASANGAN_KEMBAR)
def test_form_tambah_akun_murid_menolak_nama_kembar(siap, lama, kembar):
    auth.tambah_akun(lama, SANDI, "murid")
    with database.buka(siap) as kon:
        siswa_id = database.tambah_siswa(kon, "Anak Uji", "P4", pemilik="guru")
        pesan, galat = account_pages.proses_akun(kon, {
            "aksi": "akun_murid_tambah", "siswa_id": str(siswa_id),
            "nama_akun": kembar, "nama": kembar, "sandi": SANDI,
        }, "guru")

    assert not pesan
    assert "sudah dipakai" in galat
    assert auth.autentikasi("guru", SANDI) is not None


@pytest.mark.parametrize("rusak", [
    {"akun": [{"pengguna": "siska", "peran": "murid"}, {"pengguna": SISKA_MIRIP, "peran": "murid"}]},
    {"akun": [{"pengguna": "siska"}]},
    {"akun": [{"pengguna": "  ", "peran": "murid"}]},
    {"akun": "bukan daftar"},
    {},
])
def test_penulis_menolak_data_yang_akan_ditolak_pembaca(siap, rusak):
    """Lapis kedua: berlaku untuk semua penulis berkas akun, termasuk admin dan pendaftaran."""
    sebelum = auth.BERKAS_SANDI.read_bytes()

    with pytest.raises(ValueError, match="tidak sah"):
        auth._tulis_akun_atomik(rusak, auth.BERKAS_SANDI)

    assert auth.BERKAS_SANDI.read_bytes() == sebelum
    assert auth.autentikasi("guru", SANDI) is not None
