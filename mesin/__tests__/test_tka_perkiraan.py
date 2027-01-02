"""Perkiraan nilai TKA sebagai rentang: hitungannya (`tka_perkiraan`), tabel di halaman, dan layar hasil di Node."""
from __future__ import annotations

import json
import math
import re
import types

import pytest

import pantauan_kunjungan
import tka_http
import tka_perkiraan as K
import tka_soal
import tka_tryout_pages
from test_tka_hasil_browser import BILANGAN, BUTIR, DATA, GEOMETRI, SIDIK, _jalan, _kunci, _simpanan
from tka_dom_kit import NODE, jalankan
from tka_tryout_browser import SKRIP_TRYOUT

butuh_node = pytest.mark.skipif(NODE is None, reason="Node tidak terpasang")
_POLA_DATA = re.compile(rb'<script type="application/json" id="tka-data">(.*?)</script>', re.S)
PESAN_BELUM = "Perkiraan nilai muncul kalau soal kosong paling banyak 3."


def _data(isi: bytes) -> dict:
    return json.loads(_POLA_DATA.search(isi).group(1))


# --- hitungan --------------------------------------------------------------------

def test_konstanta():
    assert (K.RERATA_NASIONAL, K.KEKUATAN_AWAL, K.GOYANG_HARI, K.ISI_RENTANG, K.SOAL_UJIAN) == (
        0.4341, 5.0, 0.06, 0.8, 30)
    assert K.SOAL_PER_TRYOUT == tka_soal.JUMLAH_SOAL


@pytest.mark.parametrize("k", (1, 2, 3))
def test_bobot_jumlah_soal_efektif(k):
    assert K.bobot(k) == pytest.approx(1 / (1 / (30 * k) + 4 * 0.06 ** 2 * (1 + 1 / k)))
    assert 0 < K.bobot(k) < 30 * k


def _acuan(benar: int, k: int) -> tuple:
    """Hitung ulang dengan cara lain: peluang beruntun beta-binomial, bukan lgamma."""
    n_eff, q = K.bobot(k), benar / (30 * k)
    a = 5.0 * 0.4341 + q * n_eff
    b = 5.0 * (1 - 0.4341) + (1 - q) * n_eff
    mentah = [1.0]
    for y in range(30):
        mentah.append(mentah[y] * (30 - y) / (y + 1) * (y + a) / (30 - y - 1 + b))
    total = sum(mentah)
    kumulatif, jalan = [], 0.0
    for p in mentah:
        jalan += p / total
        kumulatif.append(jalan)
    kuantil = lambda batas: next(y for y, c in enumerate(kumulatif) if c >= batas)
    return (round(kuantil(0.1) / 30 * 100), round(a / (a + b) * 100), round(kuantil(0.9) / 30 * 100))


@pytest.mark.parametrize("k", (1, 2, 3))
def test_tabel_cocok_dengan_hitungan_acuan_naik_dan_dalam_batas(k):
    tabel = K.tabel(k)
    assert isinstance(tabel, tuple) and len(tabel) == 30 * k + 1
    assert list(tabel) == [_acuan(x, k) for x in range(30 * k + 1)]
    for bawah, tengah, atas in tabel:
        assert 0 <= bawah <= tengah <= atas <= 100
        assert all(type(n) is int for n in (bawah, tengah, atas))
    for kolom in zip(*tabel):
        assert list(kolom) == sorted(kolom)


def test_rentang_menyempit_bila_tryout_bertambah():
    lebar = [K.tabel(k)[20 * k][2] - K.tabel(k)[20 * k][0] for k in (1, 2, 3)]
    assert lebar == sorted(lebar, reverse=True) and lebar[0] > lebar[2]


@pytest.mark.parametrize("k", (0, -1, 1.5, True))
def test_jumlah_tryout_tidak_sah_ditolak(k):
    with pytest.raises(ValueError):
        K.tabel(k)


# --- halaman ---------------------------------------------------------------------

def test_halaman_memuat_tabel_dan_simpanan_tryout_lain():
    isi = tka_tryout_pages.halaman(2, BUTIR, sidik=SIDIK, sumber="langsung", contoh=False, punya_akun=True,
                                   sidik_lain={1: "aaa111", 3: "ccc333"})
    data = _data(isi)
    assert data["lain"] == ["jagomat_tka_1_aaa111_hasil", "jagomat_tka_3_ccc333_hasil"]
    assert data["perkiraan"] == {str(k): [list(b) for b in K.tabel(k)] for k in (1, 2, 3)}
    assert "Rata-rata nasional 2026: 43,41".encode() in isi


def test_tanpa_sidik_lain_daftarnya_kosong():
    isi = tka_tryout_pages.halaman(1, BUTIR, sidik=SIDIK, sumber="langsung", contoh=False, punya_akun=False)
    assert _data(isi)["lain"] == []


@pytest.mark.parametrize("nomor", tka_soal.NOMOR_TRYOUT)
def test_rute_mengirim_sidik_tryout_lain(monkeypatch, nomor):
    kirim = []
    monkeypatch.setattr(tka_http.funnel_http, "_kirim_funnel", lambda penangan, isi: kirim.append(isi))
    monkeypatch.setattr(pantauan_kunjungan, "catat", lambda *a: None)
    penangan = types.SimpleNamespace(path="/tka/tryout/%d" % nomor, _identitas=lambda: (1, "murid"), _principal=lambda: None)
    assert tka_http._tryout(penangan, nomor) is True
    assert _data(kirim[0])["lain"] == [
        "jagomat_tka_%d_%s_hasil" % (n, tka_soal.sidik(n)) for n in tka_soal.NOMOR_TRYOUT if n != nomor]


# --- layar hasil -----------------------------------------------------------------

LAIN = ("jagomat_tka_2_aaa111_hasil", "jagomat_tka_3_ccc333_hasil")
_KIRA = """
return {tampak: !$('tka-kira').hidden, rentang: teks($('tka-kira-rentang')), ket: teks($('tka-kira-ket')),
  mentah: teks($('tka-kira-mentah'))};"""


def _ringkas(benar: int, keliru: int, **tambahan) -> dict:
    return {"kelompok": [[BILANGAN, benar, keliru, 11], [GEOMETRI, 0, 0, 17], [DATA, 0, 0, 2]], "saran": [],
            **tambahan}


def _penuh(benar: int, keliru: int, **tambahan) -> dict:
    """Ringkasan 30 soal; sisanya (30 - benar - keliru) kosong."""
    b1, k1 = min(benar, 11), min(keliru, 11 - min(benar, 11))
    b2, k2 = min(benar - b1, 17), min(keliru - k1, 17 - min(benar - b1, 17))
    return {"kelompok": [[BILANGAN, b1, k1, 11], [GEOMETRI, b2, k2, 17], [DATA, benar - b1 - b2, keliru - k1 - k2, 2]],
            "saran": [], **tambahan}


def _kira(tmp_path, simpanan, lain=None):
    isi = tka_tryout_pages.halaman(1, BUTIR, sidik=SIDIK, sumber="langsung", contoh=False, punya_akun=False,
                                   sidik_lain={2: "aaa111", 3: "ccc333"})
    return jalankan(tmp_path, isi, SKRIP_TRYOUT, _KIRA, simpanan={**simpanan, **(lain or {})}, kunci=_kunci())


def _rentang(k: int, benar: int) -> str:
    bawah, _, atas = K.tabel(k)[benar]
    return "%d sampai %d" % (bawah, atas)


def _ket(k: int) -> str:
    return "Perkiraan dari %d tryout (%d soal). Nilai ujian bisa berbeda." % (k, 30 * k)


@butuh_node
def test_satu_tryout(tmp_path):
    hasil = _kira(tmp_path, _simpanan(meleset=tuple(range(1, 11))))
    assert hasil == {"tampak": True, "rentang": _rentang(1, 20), "ket": _ket(1), "mentah": "Nilai tryout ini 67"}


@butuh_node
@pytest.mark.parametrize("kosong,muncul", ((3, True), (4, False)))
def test_batas_soal_kosong(tmp_path, kosong, muncul):
    hasil = _kira(tmp_path, _simpanan(kosong=tuple(range(1, kosong + 1))))
    assert hasil["rentang"] == (_rentang(1, 30 - kosong) if muncul else "")
    assert hasil["ket"] == (_ket(1) if muncul else PESAN_BELUM)
    assert hasil["mentah"] == "Nilai tryout ini %d" % round((30 - kosong) / 30 * 100)


@butuh_node
def test_belum_lengkap_dihitung_kosong(tmp_path):
    hasil = _kira(tmp_path, _simpanan(kosong=(1, 2, 3), khusus={21: [1, None, None]}))
    assert hasil["rentang"] == "" and hasil["ket"] == PESAN_BELUM


@butuh_node
def test_tryout_lain_yang_selesai_digabung(tmp_path):
    satu = _kira(tmp_path, _simpanan(meleset=tuple(range(1, 11))), {LAIN[0]: _penuh(25, 5, kosong=0)})
    assert (satu["rentang"], satu["ket"], satu["mentah"]) == (_rentang(2, 45), _ket(2), "Nilai tryout ini 67")
    dua = _kira(tmp_path, _simpanan(), {LAIN[0]: _penuh(25, 5, kosong=0), LAIN[1]: _penuh(9, 18, kosong=3)})
    assert (dua["rentang"], dua["ket"]) == (_rentang(3, 64), _ket(3))


@butuh_node
def test_ringkasan_lama_tanpa_medan_kosong_dihitung_dari_datanya(tmp_path):
    hasil = _kira(tmp_path, _simpanan(), {LAIN[0]: _penuh(20, 7), LAIN[1]: _penuh(20, 6)})
    assert (hasil["rentang"], hasil["ket"]) == (_rentang(2, 50), _ket(2))


@butuh_node
@pytest.mark.parametrize("rusak", (
    _penuh(20, 6, kosong=4), _penuh(20, 6), _ringkas(9, 2), {"kelompok": [], "saran": []}, None, [],
    {"kelompok": [["x", 40, 0, 30]]}, {"kelompok": [["x", 15, 15]]}, _penuh(25, 5, kosong=-1),
))
def test_ringkasan_tidak_lengkap_atau_rusak_tidak_digabung(tmp_path, rusak):
    hasil = _kira(tmp_path, _simpanan(), {LAIN[0]: rusak})
    assert (hasil["rentang"], hasil["ket"]) == (_rentang(1, 30), _ket(1))


@butuh_node
def test_simpanan_sidik_lama_diabaikan(tmp_path):
    hasil = _kira(tmp_path, _simpanan(), {"jagomat_tka_2_usang_hasil": _penuh(1, 29, kosong=0)})
    assert hasil["ket"] == _ket(1)


@butuh_node
def test_ringkasan_menyimpan_jumlah_kosong(tmp_path):
    isi = _jalan(tmp_path, """
const nama = Array.from(dunia.simpanan.keys()).find(k => k.endsWith('_hasil'));
return JSON.parse(dunia.simpanan.get(nama));""", _simpanan(kosong=(1, 2), khusus={21: [1, None, None]}))
    assert isi["kosong"] == 3


@butuh_node
def test_perkiraan_tepat_di_bawah_skor(tmp_path):
    hasil = _jalan(tmp_path, """
const puncak = semua('.tka-t-puncak')[0];
return {anak: puncak.children.map(c => c.id || c.className), teks: teks($('tka-kira'))};""", _simpanan())
    assert hasil["anak"][-2:] == ["tka-jumlah-kosong", "tka-kira"]
    assert hasil["teks"].index("Perkiraan nilai TKA Matematika") < hasil["teks"].index("sampai")
    assert "Rata-rata nasional 2026: 43,41" in hasil["teks"]
