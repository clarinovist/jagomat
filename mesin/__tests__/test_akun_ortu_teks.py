"""Teks publik akun orang tua: tetap teks lama sampai akunnya dikenal, lalu jujur soal nomor, PIN, dan mode anak."""
import re

import pytest

import akun_ortu_gate
import akun_ortu_store as ortu
import database
import funnel_pages
import landing
import pengaturan_les
import policy_terms
from akun_ortu_kit import KINI, WA
from http_test_kit import ServerUji
from test_akun_ortu_http import minta

ID_ORTU = "akun_" + "a" * 32
HALAMAN = {
    "/kebijakan-privasi": "PIN 4 angka untuk kembali dari mode anak",
    "/syarat-penggunaan": "Akun Ayah/Bunda dipakai satu keluarga",
    "/lupa-sandi": "Untuk akun Ayah/Bunda",
    "/masuk": "Nomor WhatsApp atau nama login",
}


@pytest.fixture
def server(tmp_path, monkeypatch):
    uji = ServerUji(tmp_path, monkeypatch)
    try:
        yield uji
    finally:
        uji.berhenti()


def sakelar(monkeypatch, hidup: bool) -> None:
    asli = pengaturan_les.nilai
    monkeypatch.setattr(pengaturan_les, "nilai", lambda k: hidup if k == akun_ortu_gate.KUNCI else asli(k))


def teks(isi) -> str:
    return re.sub(r"\s+", " ", isi.decode() if isinstance(isi, bytes) else isi)


def buat_login() -> None:
    with database.buka() as kon:
        ortu.daftarkan_login(kon, ID_ORTU, WA, KINI)


@pytest.mark.parametrize("hidup,ada_akun,harap", [
    (False, False, False), (True, False, True), (False, True, True), (True, True, True)])
def test_dikenal_bila_sakelar_hidup_atau_akun_sudah_ada(server, monkeypatch, hidup, ada_akun, harap):
    sakelar(monkeypatch, hidup)
    if ada_akun:
        buat_login()
    assert akun_ortu_gate.dikenal() is harap


def test_tak_terbaca_memakai_teks_lama(monkeypatch):
    def _rusak(_kunci):
        raise OSError("rahasia-internal")
    monkeypatch.setattr(pengaturan_les, "nilai", _rusak)
    assert akun_ortu_gate.dikenal() is False


@pytest.mark.parametrize("jalur", HALAMAN)
def test_halaman_publik_ikut_keadaan_akun(server, monkeypatch, jalur):
    sakelar(monkeypatch, False)
    assert HALAMAN[jalur] not in teks(minta(server, jalur)[1])
    buat_login()  # sakelar mati, tetapi orang tua yang sudah punya akun tetap dilayani
    assert HALAMAN[jalur] in teks(minta(server, jalur)[1])


def test_kebijakan_jujur_soal_nomor_untuk_masuk():
    lama, baru = teks(landing.halaman_kebijakan()), teks(landing.halaman_kebijakan(akun_ortu=True))
    assert "disimpan untuk penagihan dan dukungan, tidak tampil ke anak" in lama and "mode anak" not in lama
    assert "dipakai untuk masuk ke akun, penagihan, dan dukungan" in baru
    assert "Nomor WhatsApp orang tua tidak tampil ke anak dan tidak dipakai untuk iklan" in baru
    assert "disimpan untuk penagihan dan dukungan, tidak tampil" not in baru
    assert "anak tidak pernah mendaftar sendiri" in lama and "Anak tidak pernah mendaftar sendiri" in baru
    assert "dihapus saat akunnya dihapus" in baru and "12 bulan sejak aktivitas terakhir" in baru


def test_landing_menyebut_akun_orang_tua_hanya_saat_pendaftarannya_aktif():
    lama, baru = teks(funnel_pages.halaman_cek_kemampuan()), teks(funnel_pages.halaman_cek_kemampuan(akun_ortu=True))
    assert "buat nama login dan sandi untuk anak" in lama and "tertutup PIN" not in lama
    assert "Isi nomor WhatsApp dan sandi Bunda" in baru and "halaman Bunda tertutup PIN" in baru
    assert "buat nama login dan sandi untuk anak" not in baru and "Pasang PIN bila" not in baru


def test_syarat_dan_lupa_sandi_menambah_bagian_tanpa_menghapus_yang_lama():
    for buat in (policy_terms.halaman, landing.halaman_lupa_sandi):
        lama, baru = teks(buat()), teks(buat(akun_ortu=True))
        assert "Ayah/Bunda dipakai" not in lama and len(baru) > len(lama)
    assert "Untuk akun anak" in teks(landing.halaman_lupa_sandi(akun_ortu=True))
