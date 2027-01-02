"""Rute Tryout TKA Bahasa Indonesia lewat HTTP nyata: tertutup = rute tak dikenal, akses per peran, kunci hanya lewat
GET, pintu di halaman depan dan bahan, serah terima mode anak, dan mutation guard. Data sintetis."""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

import pytest

import sessions
import tka_bindo_kit as kit
import tka_bindo_soal
import tka_soal
from akun_ortu_kit import daftarkan
from harian_mutasi_kit import uji_mutasi
from test_akun_ortu_http import (  # noqa: F401
    RUTE_MULAI, _identitas, keadaan, keluarga, kuki_baru, minta, server, token_ortu)
from test_pantauan_kunjungan import PERAMBAN, _kunjungan
from test_tka_soal import buka_tka

PERAN = ("anonim", "ortu", "murid", "mode_anak", "guru", "admin")
TRYOUT = tuple("/tka/bahasa/tryout/%d" % n for n in (1, 2, 3))
KUNCI = tuple("/tka/bahasa/kunci/%d" % n for n in (1, 2, 3))
ASING = ("/tka/bahasa", "/tka/bahasa/", "/tka/bahasa/tryout", "/tka/bahasa/tryout/0", "/tka/bahasa/tryout/4",
         "/tka/bahasa/tryout/1/x", "/tka/bahasa/kunci/4", "/tka/bahasa/bahan")
KE_DAFTAR = "/daftar?untuk=tka"
_POLA_DATA = re.compile(r'<script type="application/json" id="tka-data">(.*?)</script>', re.S)


@pytest.fixture(autouse=True)
def lingkungan(monkeypatch, tmp_path):
    for nama in ("FUNNEL_AKTIF", tka_soal.ENV_PRATINJAU):
        monkeypatch.delenv(nama, raising=False)
    monkeypatch.setenv(tka_bindo_soal.ENV_TAYANG, "0")
    buka_tka(monkeypatch, tmp_path)
    kit.pasang(monkeypatch)


@pytest.fixture
def tayang(monkeypatch):
    monkeypatch.setenv(tka_bindo_soal.ENV_TAYANG, "1")


def _ambil(server, jalur, identitas=None, data=None):
    """(kode, isi, header tanpa Date) tanpa mengikuti pengalihan."""
    kode, isi, header = minta(server, jalur, data=data, header={"User-Agent": PERAMBAN}, **(identitas or {}))
    return kode, isi, {k: v for k, v in header.items() if k != "Date"}


def _dengan_sidik(jalur):
    return "%s?s=%s" % (jalur, tka_bindo_soal.sidik(int(jalur[-1]))) if "/kunci/" in jalur else jalur


# --- tertutup ------------------------------------------------------------------

@pytest.mark.parametrize("peran", PERAN)
def test_tertutup_sama_dengan_rute_tak_dikenal(server, keluarga, peran):
    identitas = _identitas(keluarga, peran)
    acuan = _ambil(server, "/rute-tidak-ada", identitas)
    for jalur in TRYOUT + KUNCI + ASING:
        assert _ambil(server, jalur, identitas) == acuan, jalur
    time.sleep(0.2)
    assert _kunjungan() == {}


def test_env_menyala_tetapi_paket_belum_lengkap_tetap_tertutup(server, tayang, monkeypatch):
    monkeypatch.setitem(sys.modules, "tka_bindo_data_3", None)
    acuan = _ambil(server, "/rute-tidak-ada")
    assert _ambil(server, TRYOUT[0]) == acuan and _ambil(server, KUNCI[0]) == acuan
    assert "/tka/bahasa" not in _ambil(server, "/tka")[1]


def test_tertutup_halaman_depan_dan_bahan_tanpa_pintu(server, keluarga):
    for isi in (_ambil(server, "/tka")[1], _ambil(server, "/tka/bahan", _identitas(keluarga, "guru"))[1],
                _ambil(server, "/tka/bahan", _identitas(keluarga, "ortu"))[1]):
        assert "/tka/bahasa" not in isi and "tka-bindo" not in isi
        assert "Matematika + Bahasa Indonesia" not in isi
    assert "Bahasa Indonesia menyusul" in _ambil(server, "/tka")[1]


def test_tertutup_serah_terima_bahasa_ditolak_tanpa_efek(server, keluarga):
    token = token_ortu(keluarga)
    awal = keadaan(server)
    kode, _isi, header = minta(server, RUTE_MULAI.format(keluarga.siswa_id), token=token, data={"ke": "tka-bindo-1"})
    assert kode == 400 and "Set-Cookie" not in header and keadaan(server) == awal


# --- tayang ----------------------------------------------------------------------

@pytest.mark.parametrize("peran", PERAN)
@pytest.mark.parametrize("jalur", TRYOUT + KUNCI)
def test_matriks_akses(server, keluarga, tayang, jalur, peran):
    kode, _isi, header = _ambil(server, _dengan_sidik(jalur), _identitas(keluarga, peran))
    publik = jalur.endswith("/1")
    harap = (200, None)
    if peran == "anonim" and not publik:
        harap = (303, KE_DAFTAR)
    if peran == "ortu" and jalur in TRYOUT and (publik or peran != "anonim"):
        harap = (303, "/tka/bahan")
    assert (kode, header.get("Location")) == harap


@pytest.mark.parametrize("jalur", ASING)
def test_jalur_asing_saat_tayang_tetap_tak_dikenal(server, tayang, jalur):
    assert _ambil(server, jalur) == _ambil(server, "/rute-tidak-ada")


def test_pengalihan_daftar_membawa_sumber(server, tayang):
    kode, _isi, header = _ambil(server, "/tka/bahasa/tryout/2?dari=iklan")
    assert (kode, header["Location"]) == (303, KE_DAFTAR + "&dari=iklan")


@pytest.mark.parametrize("nomor", (1, 2, 3))
def test_html_tryout_memuat_bacaan_tanpa_rahasia(server, keluarga, tayang, nomor):
    kode, isi, _header = _ambil(server, "/tka/bahasa/tryout/%d" % nomor, _identitas(keluarga, "mode_anak"))
    assert kode == 200 and "Tanya-BINDO%d-1" % nomor in isi and "Judul bacaan 1" in isi
    for rahasia in ("RAHASIA", '"kunci":', '"bahas":', '"bukti":', '"pengecoh":', '"rujukan":'):
        assert rahasia not in isi, rahasia
    data = json.loads(_POLA_DATA.search(isi).group(1))
    assert set(data["butir"][0]) == {"no", "teks", "materi", "kelompok", "bentuk", "tanya", "opsi", "gambar"}
    assert set(data["bacaan"][0]) == {"kode", "jenis", "judul", "isi"} and len(data["bacaan"]) == 10
    assert data["bagian"] == [12, 9, 9]
    assert 'data-kunci="%s"' % _dengan_sidik("/tka/bahasa/kunci/%d" % nomor) in isi
    assert 'data-simpan="jagomat_tka_bindo_%d_%s"' % (nomor, tka_bindo_soal.sidik(nomor)) in isi
    assert all(n.startswith("jagomat_tka_bindo_") for n in data["lain"]) and len(data["lain"]) == 2


def test_halaman_tryout_menyebut_mapel_dan_bagian_yang_benar(server, tayang):
    isi = _ambil(server, TRYOUT[0])[1]
    assert "<small>Bahasa Indonesia</small>" in isi and "Perkiraan nilai TKA Bahasa Indonesia" in isi
    assert "Rata-rata nasional 2026: 60,14" in isi and "43,41" not in isi
    for teks in ("Soal 1 sampai 12, sekitar 30 menit", "Soal 13 sampai 21, sekitar 23 menit",
                 "Soal 22 sampai 30, sekitar 23 menit"):
        assert teks in isi, teks
    assert "ringkasan materi" not in isi and "Mini Class" not in isi and "Peta Kemampuan" not in isi


def test_kunci_json_tanpa_cache(server, tayang):
    kode, isi, header = _ambil(server, _dengan_sidik(KUNCI[0]))
    assert kode == 200 and header["Cache-Control"] == "no-store"
    assert json.loads(isi) == tka_bindo_soal.kunci(1)


def test_tidak_dihitung_di_pantauan(server, tayang):
    _ambil(server, TRYOUT[0])
    assert _ambil(server, _dengan_sidik(KUNCI[0]))[0] == 200
    time.sleep(0.2)
    assert _kunjungan() == {}


@pytest.mark.parametrize("jalur", (TRYOUT[0], KUNCI[0]))
def test_tidak_ada_rute_post(server, keluarga, tayang, jalur):
    identitas = _identitas(keluarga, "guru")
    assert _ambil(server, jalur, identitas, data={"a": "1"}) == _ambil(
        server, "/rute-tidak-ada", identitas, data={"a": "1"})


# --- pintu dan serah terima -----------------------------------------------------

def test_halaman_depan_menampilkan_pintu_dan_dua_mapel(server, tayang):
    isi = _ambil(server, "/tka")[1]
    assert 'href="/tka/bahasa/tryout/1"' in isi and "Matematika + Bahasa Indonesia" in isi
    assert "Bahasa Indonesia menyusul" not in isi


def test_bahan_murid_menautkan_tiga_tryout(server, keluarga, tayang):
    isi = _ambil(server, "/tka/bahan", _identitas(keluarga, "mode_anak"))[1]
    assert all('href="%s"' % jalur in isi for jalur in TRYOUT)


def test_bahan_orang_tua_lewat_form_mode_anak(server, tayang):
    hasil = daftarkan(server.lembaga, kelas_sekolah=6)
    isi = _ambil(server, "/tka/bahan", {"token": token_ortu(hasil)})[1]
    assert isi.count('name="ke" value="tka-bindo-') == 3 and "/tka/bahasa/tryout" not in isi


def test_orang_tua_masuk_mode_anak_ke_tryout_bahasa(server, keluarga, tayang):
    token = token_ortu(keluarga)
    kode, _isi, header = minta(server, RUTE_MULAI.format(keluarga.siswa_id), token=token, data={"ke": "tka-bindo-2"})
    assert (kode, header["Location"]) == (303, "/tka/bahasa/tryout/2")
    anak = kuki_baru(header)
    assert sessions.asal_mode_anak(anak) == keluarga.principal.id_akun
    assert sessions.ambil_principal(token) is None
    assert minta(server, "/tka/bahasa/tryout/2", token=anak)[0] == 200


# --- penjaga dimatikan harus membuat tes merah -------------------------------------

TES = Path(__file__).name
SALIN = ("conftest.py", "akun_ortu_kit.py", "harian_mutasi_kit.py", "http_test_kit.py", "pixel_kit.py",
         "tka_bindo_kit.py", "test_akun_ortu_http.py", "test_pantauan_kunjungan.py",
         "test_registration_ortu_http.py", "test_tka_soal.py", TES)


_KOLOM = "[{kolom: soal[kolom] for kolom in mapel.kolom_publik} for soal in butir]"


def _bocor(medan: str, nilai: str) -> list:
    """Mutasi: tiap butir di HTML ikut membawa `medan` dari bank soal."""
    return [(_KOLOM, "[dict({kolom: soal[kolom] for kolom in mapel.kolom_publik}, %s=%s) for soal in butir]"
             % (medan, nilai))]


@pytest.mark.parametrize("berkas,ganti,tes", [
    ("tka_tryout_pages.py", _bocor("kunci", "list(mapel.bank._isi(1)[1][0].kunci)"),
     "test_html_tryout_memuat_bacaan_tanpa_rahasia"),
    ("tka_tryout_pages.py", _bocor("bukti", "list(mapel.bank._isi(1)[1][0].bukti)"),
     "test_html_tryout_memuat_bacaan_tanpa_rahasia"),
    ("tka_tryout_pages.py", _bocor("pengecoh", "list(mapel.bank._isi(1)[1][0].pengecoh.values())"),
     "test_html_tryout_memuat_bacaan_tanpa_rahasia"),
    ("tka_http.py", [("cocok is not None and tka_mapel.BAHASA_INDONESIA.terbuka():", "cocok is not None:")],
     "test_tertutup_sama_dengan_rute_tak_dikenal"),
    ("akun_ortu_http.py", [('[data["ke"]] if tayang else None', '[data["ke"]]')],
     "test_tertutup_serah_terima_bahasa"),
    ("tka_tryout_pages.py", _bocor("bahas", "mapel.bank.kunci(1)['bahas'][0]"),
     "test_html_tryout_memuat_bacaan_tanpa_rahasia"),
    ("tka_bindo_soal.py", [('"judul": t.judul, "isi": list(t.isi)}', '"judul": t.judul, "isi": list(t.isi) + [t.rujukan]}')],
     "test_html_tryout_memuat_bacaan_tanpa_rahasia"),
    ("tka_http.py", [("    if mapel.dipantau and nomor == TRYOUT_PUBLIK and not",
                      "    if nomor == TRYOUT_PUBLIK and not")], "test_tidak_dihitung_di_pantauan"),
], ids=["kunci_di_html", "bukti_di_html", "pengecoh_di_html", "tertutup", "serah_saat_tertutup", "bahas_di_html",
        "rujukan_di_html", "pantauan"])
def test_guard_merah_saat_dimatikan(tmp_path, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN)
