"""Asal pendaftaran orang tua (tujuan dan `?dari=`): normalisasi, simpan, penerusan tautan, dan lewat HTTP nyata.

Data sintetis di tmp_path; `PANTAUAN_DB` sementara dipasang conftest.
"""
import logging
import re
import sqlite3
from pathlib import Path

import pytest

import akun_ortu_layanan as layanan
import funnel_http
import pantauan_asal
import pantauan_dasar
import sessions
from harian_mutasi_kit import uji_mutasi
from test_registration_ortu_http import (  # noqa: F401
    NAMA_ANAK, WA_LAIN, _akun_ortu, _form, _hitung, _jejak, _post, _tanpa_efek, mode_ortu, server,
)

ID = "akun_" + "a" * 32
WAKTU = "2026-12-28T03:00:00"


def _asal():
    with pantauan_dasar.buka_baca() as kon:
        if kon is None:
            return []
        return [tuple(b) for b in kon.execute("SELECT id_akun, tujuan, sumber FROM asal_daftar")]


def _rusakkan(monkeypatch, tmp_path):
    berkas = tmp_path / "rusak.db"
    berkas.write_bytes(b"bukan sqlite sama sekali " * 64)
    monkeypatch.setenv("PANTAUAN_DB", str(berkas))


# --- normalisasi ---------------------------------------------------------------

@pytest.mark.parametrize("nilai,harap", [
    (None, "langsung"), ("", "langsung"), ("   ", "langsung"), ("ig", "ig"), (" IG ", "ig"), ("guru", "guru"),
    ("langsung", "langsung"), ("facebook", "lain"), ('"><script>', "lain"), ("x" * 500, "lain"), (7, "langsung"),
])
def test_sumber_dinormalisasi(nilai, harap):
    assert pantauan_asal.normalisasi_sumber(nilai) == harap


@pytest.mark.parametrize("jalur,harap", [
    ("/daftar", "langsung"), ("/daftar?dari=", "langsung"), ("/daftar?jalur=cek&dari=tiktok", "tiktok"),
    ("/?dari=yt&fbclid=abc", "yt"), ("/daftar?dari=apa%20saja", "lain"),
])
def test_sumber_dari_jalur(jalur, harap):
    assert pantauan_asal.sumber_dari_jalur(jalur) == harap


def test_form_dinormalisasi_menjadi_allowlist():
    assert pantauan_asal.dari_form({}) == pantauan_asal.Asal(None, "langsung")
    assert pantauan_asal.dari_form({"tujuan": "lomba", "dari": "wa"}) == pantauan_asal.Asal("lomba", "wa")
    assert pantauan_asal.dari_form({"tujuan": "asing", "dari": "<b>"}) == pantauan_asal.Asal(None, "lain")


# --- simpan --------------------------------------------------------------------

def test_simpan_sekali_saja_dan_tujuan_boleh_kosong():
    assert pantauan_asal.simpan(ID, None, "ig", WAKTU) is True
    assert pantauan_asal.simpan(ID, "nilai", "yt", WAKTU) is False
    assert _asal() == [(ID, None, "ig")]


@pytest.mark.parametrize("ubah", [
    dict(id_akun="akun_pendek"), dict(tujuan="asing"), dict(sumber="facebook"), dict(waktu_utc="kemarin"),
])
def test_nilai_tidak_sah_tidak_tersimpan_dan_tercatat_di_log(caplog, ubah):
    isian = {"id_akun": ID, "tujuan": "nilai", "sumber": "ig", "waktu_utc": WAKTU, **ubah}
    assert pantauan_asal.simpan(**isian) is False
    assert _asal() == []
    assert "tidak tersimpan" in caplog.text and isian["id_akun"] not in caplog.text


def test_db_rusak_ditelan_dan_log_tanpa_id_akun(monkeypatch, tmp_path, caplog):
    _rusakkan(monkeypatch, tmp_path)
    assert pantauan_asal.simpan(ID, "nilai", "ig", WAKTU) is False
    assert "tidak tersimpan: GalatPantauan" in caplog.text and ID not in caplog.text


# --- penerusan tautan ----------------------------------------------------------

@pytest.mark.parametrize("asli,harap", [
    ('href="/daftar"', 'href="/daftar?dari=ig"'),
    ('href="/daftar?jalur=cek"', 'href="/daftar?jalur=cek&amp;dari=ig"'),
    ('href="/cek-kemampuan#harga"', 'href="/cek-kemampuan?dari=ig#harga"'),
    ('href="/paket-coba?a=1#b"', 'href="/paket-coba?a=1&amp;dari=ig#b"'),
    ('href="/contoh-peta-kemampuan"', 'href="/contoh-peta-kemampuan?dari=ig"'),
    ('href="/daftar?dari=yt"', 'href="/daftar?dari=yt"'),
    ('href="/daftar?jalur=cek&amp;dari=yt"', 'href="/daftar?jalur=cek&amp;dari=yt"'),
    ('href="/contoh-peta-kemampuan/lembar"', 'href="/contoh-peta-kemampuan/lembar"'),
    ('href="/daftar-lain"', 'href="/daftar-lain"'),
    ('href="/masuk"', 'href="/masuk"'),
    ('href="#tanya"', 'href="#tanya"'),
])
def test_tautan_diteruskan_hanya_ke_jalur_yang_dikenal(asli, harap):
    assert pantauan_asal.teruskan_sumber(asli.encode(), "ig") == harap.encode()


def test_tanpa_sumber_isi_tidak_berubah():
    isi = b'<a href="/daftar">Daftar</a>'
    assert pantauan_asal.teruskan_sumber(isi, "langsung") == isi


# --- HTTP: halaman daftar ------------------------------------------------------

def test_form_memuat_tiga_tujuan_wajib_tanpa_field_dari(mode_ortu):
    kode, isi, _ = mode_ortu.minta("/daftar")
    assert kode == 200 and "Apa yang paling ingin dibantu?" in isi
    for kode_tujuan, label in (("nilai", "Nilai sekolah"), ("lomba", "Persiapan lomba"),
                               ("kebiasaan", "Kebiasaan latihan")):
        assert re.search(r'name="tujuan" value="%s" required>' % kode_tujuan, isi), kode_tujuan
        assert label in isi
    assert isi.index('name="kelas_sekolah"') < isi.index('name="tujuan"') < isi.index('name="setuju"')
    assert 'name="dari"' not in isi


@pytest.mark.parametrize("query,harap", [("?dari=ig", "ig"), ("?dari=%22%3E%3Cscript%3E", "lain")])
def test_field_tersembunyi_dari_hanya_kode_ternormalisasi(mode_ortu, query, harap):
    kode, isi, _ = mode_ortu.minta("/daftar" + query)
    assert kode == 200 and '<input type="hidden" name="dari" value="%s">' % harap in isi
    assert '"><script>' not in isi


def test_sukses_menyimpan_tujuan_dan_sumber(mode_ortu):
    kode, _, header = _post(mode_ortu, _form(mode_ortu, tujuan="lomba", dari="tiktok"))
    assert kode == 303
    principal = sessions.ambil_principal(header["Set-Cookie"].split(";")[0].split("=", 1)[1])
    assert _asal() == [(principal.id_akun, "lomba", "tiktok")]


def test_form_lama_tanpa_tujuan_tetap_sukses(mode_ortu):
    assert _post(mode_ortu, _form(mode_ortu))[0] == 303
    assert [b[1:] for b in _asal()] == [(None, "langsung")]


@pytest.mark.parametrize("asing", ["asing", "", "NILAI"])
def test_tujuan_asing_400_tanpa_tulis(mode_ortu, asing):
    data = _form(mode_ortu, tujuan=asing, dari="ig")
    sebelum = _jejak(mode_ortu)
    kode, isi, header = _post(mode_ortu, data)
    assert kode == 400 and "Set-Cookie" not in header
    assert '<input type="hidden" name="dari" value="ig">' in isi
    _tanpa_efek(mode_ortu, sebelum)
    assert _asal() == []


def test_dari_asing_tidak_menolak_dan_tidak_dipantulkan(mode_ortu):
    kode, _, _ = _post(mode_ortu, _form(mode_ortu, tujuan="nilai", dari='"><script>alert(1)</script>'))
    assert kode == 303 and [b[2] for b in _asal()] == ["lain"]
    _, isi, _ = _post(mode_ortu, _form(mode_ortu, setuju="0", dari='"><script>alert(1)</script>'))
    assert "<script>alert(1)" not in isi and '<input type="hidden" name="dari" value="lain">' in isi


def test_db_pantauan_rusak_pendaftaran_tetap_303(mode_ortu, monkeypatch, tmp_path):
    _rusakkan(monkeypatch, tmp_path)
    kode, _, header = _post(mode_ortu, _form(mode_ortu, tujuan="nilai", dari="ig"))
    assert kode == 303 and "osn_sesi=" in header["Set-Cookie"]
    assert _hitung(mode_ortu)["ortu_login"] == 1


def test_kirim_ulang_token_sama_tidak_menggandakan_baris(mode_ortu):
    data = _form(mode_ortu, tujuan="nilai", dari="ig")
    assert _post(mode_ortu, data)[0] == 303
    assert _post(mode_ortu, {**data, "tujuan": "lomba"})[0] == 303
    assert [b[1:] for b in _asal()] == [("nilai", "ig")]


# --- HTTP: pilihan bertahan di render ulang --------------------------------------

def _bertahan(isi):
    assert re.search(r'name="tujuan" value="lomba" required checked>', isi)
    assert '<input type="hidden" name="dari" value="wa">' in isi


def test_pilihan_bertahan_saat_isian_salah(mode_ortu):
    kode, isi, _ = _post(mode_ortu, _form(mode_ortu, sandi="pendek", tujuan="lomba", dari="wa"))
    assert kode == 200
    _bertahan(isi)


def test_pilihan_bertahan_saat_nomor_terdaftar_dan_diblokir(mode_ortu):
    assert _post(mode_ortu, _form(mode_ortu))[0] == 303
    for _ in range(5):
        kode, isi, _ = _post(mode_ortu, _form(mode_ortu, tujuan="lomba", dari="wa"))
        assert kode == 200
        _bertahan(isi)
    kode, isi, _ = _post(mode_ortu, _form(mode_ortu, wa=WA_LAIN, tujuan="lomba", dari="wa"))
    assert kode == 429
    _bertahan(isi)
    assert len(_asal()) == 1 and len(_akun_ortu()) == 1


def test_pilihan_bertahan_saat_layanan_gagal(mode_ortu, monkeypatch):
    data = _form(mode_ortu, tujuan="lomba", dari="wa")

    def _gagal(*_a, **_k):
        raise sqlite3.OperationalError("sintetis")

    monkeypatch.setattr(layanan, "daftar", _gagal)
    kode, isi, _ = _post(mode_ortu, data)
    assert kode == 503 and _asal() == []
    _bertahan(isi)


def test_pilihan_bertahan_saat_sesi_tidak_terbit(mode_ortu, monkeypatch):
    data = _form(mode_ortu, tujuan="lomba", dari="wa")
    monkeypatch.setattr(sessions, "buat_dari_principal", lambda *_a, **_k: None)
    kode, isi, _ = _post(mode_ortu, data)
    assert kode == 409 and [b[1:] for b in _asal()] == [("lomba", "wa")]
    _bertahan(isi)


# --- HTTP: funnel ------------------------------------------------------------

@pytest.mark.parametrize("jalur", ["/", "/cek-kemampuan"])
def test_funnel_meneruskan_dari_ke_tautan(server, monkeypatch, jalur):
    monkeypatch.setenv("FUNNEL_AKTIF", "1")
    kode, isi, header = server.minta(jalur + "?dari=ig")
    assert kode == 200 and 'href="/daftar?jalur=cek&amp;dari=ig"' in isi
    assert 'href="/daftar?jalur=cek"' not in isi
    assert int(header["Content-Length"]) == len(isi.encode("utf-8"))


def test_funnel_tanpa_dari_byte_identik(server, monkeypatch):
    monkeypatch.setenv("FUNNEL_AKTIF", "1")
    polos = server.minta("/cek-kemampuan", biner=True)[1]
    assert polos == funnel_http._halaman("/cek-kemampuan", funnel_http._dukungan())
    assert server.minta("/?fbclid=abc", biner=True)[1] == polos
    assert b"dari=" not in polos


# --- mutation ------------------------------------------------------------------

TES = Path(__file__).name
SALIN = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + (
    "conftest.py", "test_registration_ortu_http.py", TES)


@pytest.mark.parametrize("berkas,ganti,tes", [
    ("registration_ortu_http.py",
     [('if "tujuan" in data and pantauan_asal.tujuan_sah(data["tujuan"]) is None:', "if False:")],
     "test_tujuan_asing"),
    ("pantauan_asal.py",
     [("except (pantauan_dasar.GalatPantauan, sqlite3.Error, OSError) as galat:",
       "except ZeroDivisionError as galat:")],
     "test_db_pantauan_rusak"),
    ("pantauan_asal.py",
     [("return kode if kode in pantauan_dasar.SUMBER_SAH else SUMBER_LAIN", "return kode")],
     "test_field_tersembunyi_dari or test_dari_asing"),
], ids=["tujuan_asing", "telan_galat", "allowlist_sumber"])
def test_guard_merah_saat_dimatikan(tmp_path, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN)
