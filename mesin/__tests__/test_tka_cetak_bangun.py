"""Cetakan TKA kelompok bangun, keliling-luas, volume, dan sudut: 40 benih per cetakan."""
import ast
import re

import pytest

import tka_cetak as C
import tka_cetak_bangun
import tka_cetak_bangun_b
import tka_cetak_bangun_c
import tka_soal

SEMUA = tka_cetak_bangun.CETAKAN + tka_cetak_bangun_b.CETAKAN + tka_cetak_bangun_c.CETAKAN
BENIH = range(40)
MIN_BEDA = 25
MIN_JEBAKAN_PG = 4
MIN_POLA = 3
MATERI_WAJIB = (
    "Bentuk segitiga, segiempat, segi banyak", "Bangun ruang dilihat dari atas, depan, samping",
    "Keliling dan luas bangun datar", "Volume kubus, balok, dan gabungannya", "Besar sudut", "Menaksir ukuran",
)
_HITUNGAN = re.compile(r"^(?P<eks>[0-9.,()+−×÷ ]+?) = (?P<hasil>[0-9.]+(?:,[0-9]+)?)(?: [^0-9=]*)?$")
_ANGKA_OPSI = re.compile(r"^(?:Rp)?([0-9.]+(?:,[0-9]+)?)(?!\d)")
_OPERATOR = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
             ast.Div: lambda a, b: a / b}


def _angka(teks):
    return float(teks.replace(".", "").replace(",", "."))


def _nilai(simpul):
    if isinstance(simpul, ast.Constant):
        return float(simpul.value)
    return _OPERATOR[type(simpul.op)](_nilai(simpul.left), _nilai(simpul.right))


def _hitung_teks(eks):
    bersih = eks.replace(".", "").replace(",", ".").replace("×", "*").replace("÷", "/").replace("−", "-")
    return _nilai(ast.parse(bersih, mode="eval").body)


def _butir(cetakan):
    return [C.buat(cetakan, benih) for benih in BENIH]


def test_cakupan_materi_dan_bentuk():
    assert len(SEMUA) >= 16
    assert len({c.id for c in SEMUA}) == len(SEMUA)
    assert all(re.fullmatch(r"tka_[a-z_]+", c.id) for c in SEMUA)
    for materi in MATERI_WAJIB:
        assert materi in tka_soal.MATERI
        assert sum(c.materi == materi for c in SEMUA) >= 2, materi
    assert {c.bentuk for c in SEMUA} == set(tka_soal.BENTUK)


@pytest.mark.parametrize("cetakan", SEMUA, ids=lambda c: c.id)
def test_empat_puluh_benih_sah_dan_beragam(cetakan):
    butir = _butir(cetakan)
    assert len({(b.tanya, frozenset(b.opsi), b.gambar) for b in butir}) >= MIN_BEDA
    for b in butir:
        teks = (b.tanya, b.alt) + b.opsi + tuple(str(x) for x in b.langkah) + tuple(str(x) for x in b.keliru.values())
        assert not any(salah in t for t in teks for salah in ("None", "{", "%")), teks
        assert bool(b.gambar) == bool(b.alt)


@pytest.mark.parametrize("cetakan", SEMUA, ids=lambda c: c.id)
def test_salah_langkah_benar_secara_hitungan(cetakan):
    for b in _butir(cetakan):
        for indeks, (_, hitungan) in b.keliru.items():
            cocok = _HITUNGAN.match(hitungan)
            if not cocok:
                continue
            assert _hitung_teks(cocok["eks"]) == pytest.approx(_angka(cocok["hasil"])), hitungan
            opsi = _ANGKA_OPSI.match(b.opsi[indeks])
            if b.bentuk == "pg" and opsi:
                assert _angka(opsi[1]) == pytest.approx(_angka(cocok["hasil"])), (b.opsi[indeks], hitungan)


@pytest.mark.parametrize("cetakan", SEMUA, ids=lambda c: c.id)
def test_langkah_dan_cara_benar_secara_hitungan(cetakan):
    for b in _butir(cetakan):
        baris = [h for _, h in b.langkah] if b.bentuk == "pg" else list(b.langkah)
        for teks in baris:
            cocok = _HITUNGAN.match(teks.replace("°", ""))
            if cocok:
                assert _hitung_teks(cocok["eks"]) == pytest.approx(_angka(cocok["hasil"])), teks


@pytest.mark.parametrize("cetakan", SEMUA, ids=lambda c: c.id)
def test_daftar_cara_salah_cukup_lengkap(cetakan, monkeypatch):
    dipakai = []
    saring_asli = C.saring

    def catat(c, p, bahan):
        saring_asli(c, p, bahan)
        dipakai.append(p)

    monkeypatch.setattr(C, "saring", catat)
    _butir(cetakan)
    for p in dipakai:
        jawaban = [j for _, j in cetakan.jebakan(p)]
        if cetakan.bentuk == "pg":
            assert len(jawaban) >= MIN_JEBAKAN_PG
        else:
            assert len(set(jawaban)) >= MIN_POLA, p
