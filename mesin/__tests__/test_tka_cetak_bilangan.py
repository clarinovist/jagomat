"""Cetakan TKA kelompok Bilangan: tiap cetakan dibuat dari banyak benih, lalu teks dan hitungannya diperiksa."""
import ast
import operator
import re
from fractions import Fraction
from xml.dom import minidom

import pytest

import tka_cetak as C
import tka_cetak_bilangan
import tka_cetak_bilangan_b
import tka_cetak_bilangan_c
import tka_soal

CETAKAN = tka_cetak_bilangan.CETAKAN + tka_cetak_bilangan_b.CETAKAN + tka_cetak_bilangan_c.CETAKAN
BENIH = 40
VARIASI_MINIMAL = 25
MATERI_BILANGAN = tuple(m for m, kelompok in tka_soal.MATERI.items() if kelompok == tka_soal.KELOMPOK[0])

# Hitungan yang hanya berisi angka dan lambang; yang memuat kata tidak bisa diperiksa mesin.
_MURNI = re.compile(r"^[\d.,%/()+−×÷= ]+$")
_ANGKA = re.compile(r"\d+(?:\.\d{3})*(?:,\d+)?%?")
_OPSI_ANGKA = re.compile(r"^(?:Rp)?(\d+(?:\.\d{3})*(?:,\d+)?(?:/\d+)?%?)(?: [A-Za-z ]+)?$")
_PERSEN_SAH = re.compile(r"\d%(?![A-Za-z%])")
_OPERASI = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def _literal(cocok) -> str:
    teks = cocok.group(0)
    persen = teks.endswith("%")
    angka = Fraction(teks.rstrip("%").replace(".", "").replace(",", "."))
    nilai = angka / 100 if persen else angka
    return "(%d:%d)" % (nilai.numerator, nilai.denominator)


def _telusuri(simpul) -> Fraction:
    if isinstance(simpul, ast.Constant):
        return Fraction(simpul.value)
    assert isinstance(simpul, ast.BinOp), ast.dump(simpul)
    return _OPERASI[type(simpul.op)](_telusuri(simpul.left), _telusuri(simpul.right))


def _nilai(ekspresi: str) -> Fraction:
    """Nilai eksak satu ekspresi bergaya buku SD. "a/b" dibaca sebagai a dibagi b dari kiri ke kanan."""
    teks = _ANGKA.sub(lambda c: _literal(c), ekspresi)
    teks = teks.replace("×", "*").replace("÷", "/").replace("−", "-")
    # Tiap angka menjadi pecahan utuh "(a/b)"; garis pecahan tulisan asli tetap berupa pembagian biasa.
    teks = re.sub(r"\((\d+):1\)", r"\1", teks).replace(":", "/")
    return _telusuri(ast.parse(teks.strip(), mode="eval").body)


def _periksa_persamaan(hitungan: str):
    """Nilai ruas terakhir bila hitungan murni berbentuk persamaan (semua ruas harus sama); selain itu None."""
    if "=" not in hitungan or not _MURNI.match(hitungan) or ", " in hitungan:
        return None
    ruas = tuple(_nilai(r) for r in hitungan.split("="))
    assert len(set(ruas)) == 1, "hitungan salah: %s" % hitungan
    return ruas[-1]


def _angka_opsi(teks: str):
    cocok = _OPSI_ANGKA.match(teks)
    return _nilai(cocok.group(1)) if cocok else None


def _semua_soal(cetakan):
    return tuple(C.buat(cetakan, benih) for benih in range(BENIH))


def _teks_butir(butir) -> tuple:
    langkah = tuple(x if isinstance(x, str) else " | ".join(x) for x in butir.langkah)
    keliru = tuple(" | ".join(k) for k in butir.keliru.values())
    return (butir.tanya, butir.alt) + butir.opsi + langkah + keliru


def _id(cetakan):
    return cetakan.id


def test_pengurai_hitungan_menolak_yang_salah():
    assert _periksa_persamaan("1.000 − 2 × 250 = 500") == 500
    assert _periksa_persamaan("100% − 40% − 25% = 35%") == Fraction(35, 100)
    assert _periksa_persamaan("12/8 ÷ 3 = 1/2") == Fraction(1, 2)
    with pytest.raises(AssertionError):
        _periksa_persamaan("3 + 4 = 8")


def test_daftar_cetakan_lengkap_dan_unik():
    ids = [c.id for c in CETAKAN]
    assert len(ids) >= 16 and len(set(ids)) == len(ids)
    assert all(re.fullmatch(r"tka_[a-z_]+", i) for i in ids)
    for materi in MATERI_BILANGAN:
        assert sum(c.materi == materi for c in CETAKAN) >= 2, materi
    assert all(c.materi in MATERI_BILANGAN for c in CETAKAN)
    assert {c.bentuk for c in CETAKAN} == set(tka_soal.BENTUK)


@pytest.mark.parametrize("cetakan", CETAKAN, ids=_id)
def test_soal_jadi_bersih_dan_beragam(cetakan):
    soal = _semua_soal(cetakan)
    for butir in soal:
        for teks in _teks_butir(butir):
            assert "None" not in teks and "{" not in teks and "}" not in teks, teks
            assert "%" not in _PERSEN_SAH.sub("", teks), teks
            assert "−" not in teks[:1] and "-1" not in teks[:2], teks
        assert len(set(butir.opsi)) == len(butir.opsi)
    variasi = {(b.tanya, tuple(sorted(b.opsi)), b.alt) for b in soal}
    assert len(variasi) >= VARIASI_MINIMAL, len(variasi)


@pytest.mark.parametrize("cetakan", CETAKAN, ids=_id)
def test_hitungan_benar_dan_cocok_dengan_pilihan(cetakan):
    for butir in _semua_soal(cetakan):
        for i, (ket, hitungan) in butir.keliru.items():
            assert 2 <= len(ket.split()) <= 6, ket
            hasil = _periksa_persamaan(hitungan)
            angka = _angka_opsi(butir.opsi[i])
            if hasil is not None and angka is not None:
                assert hasil == angka, (butir.opsi[i], hitungan)
        for langkah in butir.langkah:
            _periksa_persamaan(langkah if isinstance(langkah, str) else langkah[1])


@pytest.mark.parametrize("cetakan", CETAKAN, ids=_id)
def test_cara_salah_cukup_banyak(cetakan):
    for benih in range(BENIH):
        rng_soal = _parameter(cetakan, benih)
        jebakan = cetakan.jebakan(rng_soal)
        if cetakan.bentuk == "pg":
            assert len(jebakan) >= 4
        else:
            assert len({jawaban for _, jawaban in jebakan}) >= 3, jebakan


def _parameter(cetakan, benih):
    """Parameter soal yang benar-benar dipakai `C.buat` untuk benih ini."""
    terpakai = []

    def hitung(p):
        terpakai.append(p)
        return cetakan.hitung(p)

    C.buat(C.Cetakan(cetakan.id, cetakan.materi, cetakan.bentuk, cetakan.sampel, cetakan.bangun, hitung,
                     cetakan.jebakan), benih)
    return terpakai[-1]


@pytest.mark.parametrize("cetakan", CETAKAN, ids=_id)
def test_benih_sama_soal_sama(cetakan):
    assert C.buat(cetakan, 7) == C.buat(cetakan, 7)


def test_gambar_pita_sah_dan_cocok_dengan_angka():
    cetakan = next(c for c in CETAKAN if c.id == "tka_senilai_pita")
    for benih in range(BENIH):
        p = _parameter(cetakan, benih)
        butir = C.buat(cetakan, benih)
        svg = minidom.parseString(butir.gambar).documentElement
        petak = svg.getElementsByTagName("rect")
        assert svg.getAttribute("class") == "tka-gambar" and svg.getAttribute("role") == "img"
        assert len(petak) == p["b"] * p["kali"]
        assert sum(r.getAttribute("fill-opacity") != "0" for r in petak) == p["a"] * p["kali"]
        assert "#" not in butir.gambar and "style=" not in butir.gambar and " id=" not in butir.gambar
