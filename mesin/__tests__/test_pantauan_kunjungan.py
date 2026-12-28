"""Hitungan kunjungan halaman depan dan daftar: penyaring bot, tanggal WIB, galat ditelan, dan lewat HTTP nyata.

Data sintetis di tmp_path; `PANTAUAN_DB` sementara dipasang conftest. UA bawaan urllib memuat "Python" sehingga tes
lain tidak ikut terhitung.
"""
import os
import sqlite3
import time
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

import pantauan_dasar
import pantauan_kunjungan
from harian_mutasi_kit import uji_mutasi
from http_test_kit import SANDI_MURID
from test_registration_ortu_http import _form, _post, mode_ortu, server  # noqa: F401

PERAMBAN = "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36"
DALAM_APLIKASI = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Instagram 302.0.0.23",
    "Mozilla/5.0 (iPhone) AppleWebKit/605.1.15 Mobile/15E148 [FBAN/FBIOS;FBAV/440.0.0.33;FBBV/1]",
    "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 musical_ly_32.1.0 ByteLocale/id BytedanceWebview/d8a21c6",
    "Mozilla/5.0 (Linux; Android 10; CUBOT NOTE 20) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36",
)
BOT = (
    "", "   ", "WhatsApp/2.23.20.0 A", "facebookexternalhit/1.1", "TelegramBot (like TwitterBot)",
    "Slackbot-LinkExpanding 1.0", "Mozilla/5.0 (compatible; Googlebot/2.1)", "AdsBot-Google",
    "Mozilla/5.0 (compatible; Bytespider)", "SkypeUriPreview/0.5", "curl/8.4.0", "Python-urllib/3.9",
    "Mozilla/5.0 HeadlessChrome/130.0", "UptimeRobot/2.0", "SemrushBot/7", "SomeCrawler 1.0",
)


def _kunjungan():
    """Sengaja bukan `buka_baca`: SQLite bawaan macOS memberi "disk I/O error" ke penulis saat dibaca `mode=ro`."""
    berkas = Path(os.environ["PANTAUAN_DB"])
    if not berkas.exists():
        return {}
    with closing(sqlite3.connect(str(berkas))) as kon:
        if kon.execute("PRAGMA user_version").fetchone()[0] != pantauan_dasar.VERSI_SKEMA:
            return {}
        return {(b[0], b[1]): b[2] for b in kon.execute(
            "SELECT halaman, sumber, SUM(jumlah) FROM kunjungan GROUP BY halaman, sumber")}


def _tunggu(harap, batas=3.0):
    """Hitungan naik sesudah respons terkirim, jadi dibaca berulang sampai cocok."""
    akhir = time.monotonic() + batas
    while True:
        isi = _kunjungan()
        if isi == harap or time.monotonic() > akhir:
            return isi
        time.sleep(0.02)


def _penangan(agen=PERAMBAN, path="/", command="GET"):
    return SimpleNamespace(command=command, path=path, headers={"User-Agent": agen})


def _buka(server, jalur, agen=PERAMBAN):
    return server.minta(jalur, headers={"User-Agent": agen})


# --- penyaring -------------------------------------------------------------------

@pytest.mark.parametrize("agen", BOT)
def test_bot_dan_pratinjau_tautan_dilewati(agen):
    pantauan_kunjungan.catat(_penangan(agen), "landing")
    assert _kunjungan() == {}


@pytest.mark.parametrize("agen", (PERAMBAN,) + DALAM_APLIKASI)
def test_peramban_termasuk_dalam_aplikasi_dihitung(agen):
    pantauan_kunjungan.catat(_penangan(agen), "landing")
    assert _kunjungan() == {("landing", "langsung"): 1}


def test_head_dan_tanpa_header_ua_dilewati():
    pantauan_kunjungan.catat(_penangan(command="HEAD"), "landing")
    pantauan_kunjungan.catat(SimpleNamespace(command="GET", path="/", headers={}), "landing")
    assert _kunjungan() == {}


# --- catat -----------------------------------------------------------------------

def test_naik_per_hari_halaman_dan_sumber():
    for jalur in ("/?dari=ig", "/?dari=ig", "/?dari=ngawur"):
        pantauan_kunjungan.catat(_penangan(path=jalur), "landing")
    pantauan_kunjungan.catat(_penangan(path="/daftar?dari=ig"), "daftar")
    assert _kunjungan() == {("landing", "ig"): 2, ("landing", "lain"): 1, ("daftar", "ig"): 1}


def test_tanggal_memakai_wib(monkeypatch):
    monkeypatch.setattr(pantauan_kunjungan, "_sekarang_utc", lambda: datetime(2026, 12, 27, 18, 0, tzinfo=timezone.utc))
    pantauan_kunjungan.catat(_penangan(), "landing")
    with pantauan_dasar.buka_baca() as kon:
        assert [b[0] for b in kon.execute("SELECT tanggal FROM kunjungan")] == ["2026-12-28"]


def test_db_rusak_ditelan_dan_dicatat_nama_tipe(monkeypatch, tmp_path, caplog):
    berkas = tmp_path / "rusak.db"
    berkas.write_bytes(b"bukan sqlite sama sekali " * 64)
    monkeypatch.setenv("PANTAUAN_DB", str(berkas))
    pantauan_kunjungan.catat(_penangan(), "landing")
    assert "kunjungan tidak tercatat: GalatPantauan" in caplog.text
    assert PERAMBAN not in caplog.text


# --- HTTP ------------------------------------------------------------------------

def test_beranda_dan_cek_kemampuan_dihitung_saat_funnel_hidup(server, monkeypatch):
    monkeypatch.setenv("FUNNEL_AKTIF", "1")
    assert _buka(server, "/")[0] == 200
    assert _buka(server, "/cek-kemampuan?dari=ig")[0] == 200
    assert _buka(server, "/paket-coba")[0] == 200
    assert _buka(server, "/contoh-peta-kemampuan")[0] == 200
    harap = {("landing", "langsung"): 1, ("landing", "ig"): 1}
    assert _tunggu(harap) == harap


def test_bot_dan_head_tidak_menaikkan_hitungan_http(server, monkeypatch):
    monkeypatch.setenv("FUNNEL_AKTIF", "1")
    _buka(server, "/", "WhatsApp/2.23.20.0 A")
    server.minta("/", method="HEAD", headers={"User-Agent": PERAMBAN})
    _buka(server, "/?dari=wa")
    harap = {("landing", "wa"): 1}
    assert _tunggu(harap) == harap


def test_beranda_keluarga_yang_sudah_masuk_tidak_dihitung(mode_ortu, monkeypatch):
    kode, _, header = _post(mode_ortu, _form(mode_ortu))
    assert kode == 303
    monkeypatch.setenv("FUNNEL_AKTIF", "1")
    kepala = {"User-Agent": PERAMBAN}
    mode_ortu.minta("/", cookie=header["Set-Cookie"].split(";")[0].split("=", 1)[1], headers=kepala)
    mode_ortu.minta("/", auth=("feby", SANDI_MURID), headers=kepala)
    _buka(mode_ortu, "/?dari=wa")
    harap = {("landing", "wa"): 1}
    assert _tunggu(harap) == harap


def test_funnel_mati_tidak_dihitung(server):
    assert _buka(server, "/")[0] == 200
    assert _buka(server, "/cek-kemampuan")[0] == 200
    time.sleep(0.2)
    assert _kunjungan() == {}


def test_form_daftar_orang_tua_dihitung_tetapi_kirim_ulang_tidak(mode_ortu):
    assert _buka(mode_ortu, "/daftar?dari=tiktok")[0] == 200
    harap = {("daftar", "tiktok"): 1}
    assert _tunggu(harap) == harap
    _post(mode_ortu, _form(mode_ortu, setuju="0"), headers={"User-Agent": PERAMBAN})
    time.sleep(0.2)
    assert _kunjungan() == harap


def test_daftar_belum_siap_tidak_dihitung(server, monkeypatch):
    from akun_ortu_gate import KUNCI
    import pengaturan_les
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    with server.buka() as kon:
        pengaturan_les.simpan(kon, {KUNCI: "1"}, "admin-sintetis", "2026-12-24T00:00:00")
    assert _buka(server, "/daftar")[0] == 503
    time.sleep(0.2)
    assert _kunjungan() == {}


def test_halaman_tetap_terkirim_saat_pantauan_rusak(server, monkeypatch, tmp_path):
    berkas = tmp_path / "rusak.db"
    berkas.write_bytes(b"bukan sqlite sama sekali " * 64)
    monkeypatch.setenv("PANTAUAN_DB", str(berkas))
    monkeypatch.setenv("FUNNEL_AKTIF", "1")
    kode, isi, _ = _buka(server, "/")
    assert kode == 200 and "</html>" in isi


# --- mutation ------------------------------------------------------------------

TES = Path(__file__).name
SALIN = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + (
    "conftest.py", "test_registration_ortu_http.py", TES)


@pytest.mark.parametrize("ganti,tes", [
    ([("or bool(_POLA_BOT.search(agen))", "or False")], "test_bot_dan_pratinjau"),
    ([("(_sekarang_utc() + pantauan_dasar.SELISIH_WIB)", "(_sekarang_utc())")], "test_tanggal_memakai_wib"),
    ([("except (pantauan_dasar.GalatPantauan, sqlite3.Error, OSError) as galat:",
       "except ZeroDivisionError as galat:")], "test_db_rusak"),
], ids=["bot", "wib", "telan_galat"])
def test_guard_merah_saat_dimatikan(tmp_path, ganti, tes):
    uji_mutasi(tmp_path, "pantauan_kunjungan.py", ganti, TES, tes, SALIN)


def test_guard_hanya_anonim_merah_saat_dimatikan(tmp_path):
    uji_mutasi(tmp_path, "funnel_http.py", [("if penangan._identitas() is None:", "if True:")], TES,
               "test_beranda_keluarga_yang_sudah_masuk", SALIN)
