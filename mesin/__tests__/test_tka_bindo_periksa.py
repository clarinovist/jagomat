"""Aturan `tka_bindo_soal.periksa` satu per satu, sakelar tayang, dan proyeksi tanpa kunci. Data sintetis."""
from __future__ import annotations

import json
import sys
import types
from dataclasses import replace

import pytest

import tka_bindo_kit as kit
import tka_bindo_soal as B

TEKS, SOAL = kit.paket()


def _teks(urut: int, **ganti) -> tuple:
    return tuple(replace(t, **ganti) if n == urut else t for n, t in enumerate(TEKS))


def _soal(urut: int, **ganti) -> tuple:
    return tuple(replace(s, **ganti) if n == urut else s for n, s in enumerate(SOAL))


def test_paket_sintetis_sah():
    assert B.periksa(TEKS, SOAL) == ()


@pytest.mark.parametrize("teks,pesan", (
    (_teks(0, jenis="drama"), "jenis bacaan tidak dikenal"),
    (_teks(0, isi=("Bacaan nomor 1 ini sintetis.",)), "panjang bacaan"),
    (_teks(0, isi=TEKS[0].isi * 2), "panjang bacaan"),
    (_teks(0, judul="  "), "judul atau paragraf kosong"),
    (_teks(0, isi=TEKS[0].isi + ("  ",)), "judul atau paragraf kosong"),
    (_teks(0, rujukan=" "), "tanpa rujukan"),
    (_teks(0, judul="<b>Judul</b>"), "bacaan memuat tag HTML"),
))
def test_aturan_bacaan(teks, pesan):
    assert any(pesan in m for m in B.periksa(teks, SOAL))


@pytest.mark.parametrize("soal,pesan", (
    (_soal(0, bentuk="isian"), "bentuk soal tidak dikenal"),
    (_soal(0, opsi=SOAL[0].opsi[:3]), "pilihan kurang, kosong, atau kembar"),
    (_soal(0, opsi=("",) + SOAL[0].opsi[1:]), "pilihan kurang, kosong, atau kembar"),
    (_soal(0, opsi=(SOAL[0].opsi[1],) + SOAL[0].opsi[1:]), "pilihan kurang, kosong, atau kembar"),
    (_soal(18, kunci=(0, 9)), "menunjuk pilihan yang tidak ada"),
    (_soal(0, kunci=(0, 0)), "menunjuk pilihan yang tidak ada atau berulang"),
    (_soal(0, kunci=(0, 1)), "jumlah kunci tidak cocok"),
    (_soal(0, pengecoh={}), "alasan pengecoh tidak lengkap"),
    (_soal(0, kelompok=B.KELOMPOK[2]), "materi dan kelompok tidak cocok"),
    (_soal(0, tanya=" "), "pertanyaan atau pembahasan kosong"),
    (_soal(0, bahas=""), "pertanyaan atau pembahasan kosong"),
    (_soal(0, tanya="<i>Apa?</i>"), "memuat tag HTML"),
    (_soal(0, teks="t99"), "bacaan tidak ada"),
    (_soal(0, bukti=("kalimat karangan",)), "bukti tidak dikutip persis"),
    (_soal(0, bukti=()), "bukti tidak dikutip persis"),
    (_soal(0, no=2), "berurutan"),
    (_soal(0, teks="t2"), "tiap bacaan harus diikuti 3 soal"),
    (_soal(0, kelompok=B.KELOMPOK[1], materi=next(m for m, k in B.MATERI.items() if k == B.KELOMPOK[1])),
     "sebaran kompetensi"),
    (_soal(18, bentuk="pg", kunci=(0,), pengecoh={1: "x", 2: "x", 3: "x"}), "sebaran bentuk"),
))
def test_aturan_soal(soal, pesan):
    masalah = B.periksa(TEKS, soal)
    assert any(pesan in m for m in masalah), masalah


def test_semua_subkompetensi_harus_ditanyakan():
    hilang, pengganti = [m for m, k in B.MATERI.items() if k == B.KELOMPOK[0]][:2]
    soal = tuple(replace(s, materi=pengganti) if s.materi == hilang else s for s in SOAL)
    assert "ada subkompetensi yang belum ditanyakan" in B.periksa(TEKS, soal)


def test_susunan_jenis_bacaan():
    assert "bacaan harus 5 informasi, 4 cerita, dan 1 puisi" in B.periksa(_teks(5, jenis="informasi", rujukan="x"), SOAL)


def test_kunci_terlalu_sering_terpanjang():
    soal = tuple(replace(s, opsi=tuple(o + (" yang jauh lebih panjang" if i in s.kunci else "")
                                       for i, o in enumerate(s.opsi))) if s.no <= 8 else s for s in SOAL)
    assert any("pilihan terpanjang" in m for m in B.periksa(TEKS, soal))


def test_letak_kunci_harus_merata():
    soal = tuple(replace(s, kunci=(0,), pengecoh={1: "x", 2: "x", 3: "x"}) if s.bentuk == "pg" else s for s in SOAL)
    assert "letak kunci tidak merata" in B.periksa(TEKS, soal)


# --- sakelar dan proyeksi ------------------------------------------------------

def test_terbuka_bawaan_dan_env_selain_satu_menutup(monkeypatch):
    kit.pasang(monkeypatch)
    monkeypatch.delenv(B.ENV_TAYANG, raising=False)
    assert B.terbuka() is True
    for nilai in ("0", "", "true"):
        monkeypatch.setenv(B.ENV_TAYANG, nilai)
        assert B.terbuka() is False
    monkeypatch.setenv(B.ENV_TAYANG, "1")
    assert B.terbuka() is True
    monkeypatch.setitem(sys.modules, "tka_bindo_data_3", None)
    assert B.terbuka() is False


def test_kunci_pg_di_luar_pilihan_tetap_menutup_tayang(monkeypatch):
    """`periksa` sendiri melempar IndexError di sini; `_paket` menangkapnya, jadi paket tetap ditolak."""
    kit.buka(monkeypatch)
    rusak = types.SimpleNamespace(TEKS=TEKS, SOAL=_soal(0, kunci=(9,)))
    monkeypatch.setitem(sys.modules, "tka_bindo_data_2", rusak)
    assert B.terbuka() is False


def test_publik_dan_bacaan_tanpa_kunci_bahas_bukti_pengecoh_rujukan(monkeypatch):
    kit.pasang(monkeypatch)
    isi = json.dumps([B.publik(1), B.bacaan(1)])
    for rahasia in ("RAHASIA", '"kunci"', '"bahas"', '"bukti"', '"pengecoh"', '"rujukan"'):
        assert rahasia not in isi, rahasia
    assert set(B.kunci(1)) == {"kunci", "bahas"}
