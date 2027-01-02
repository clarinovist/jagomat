"""Cetakan kelompok Satuan: tiap cetakan membuat soal bervariasi, dan hitungan yang tertulis benar."""
import re
import xml.etree.ElementTree as ET
from fractions import Fraction

import pytest

import tka_cetak as C
import tka_cetak_satuan
import tka_cetak_satuan_b
import tka_cetak_satuan_c
import tka_soal

CETAKAN = tka_cetak_satuan.CETAKAN + tka_cetak_satuan_b.CETAKAN + tka_cetak_satuan_c.CETAKAN
BANYAK_BENIH = 40
MINIMAL_BERBEDA = 25
HURUF_MINIMAL = 13
_ANGKA = re.compile(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?")
_EKSPRESI = re.compile(r"[\d.,\s×÷+−()]+")
_PILIHAN_ANGKA = re.compile(r"[\d.,]+( \D+)?")
_MATERI_SATUAN = (
    "Panjang benda dengan satuan baku", "Hubungan satuan panjang (mm sampai km)",
    "Volume benda dengan satuan baku", "Hubungan satuan volume (ml sampai kl)", "Berat benda dengan satuan baku",
    "Hubungan satuan berat (mg sampai kg)", "Waktu", "Hubungan satuan waktu", "Kecepatan")


def _angka(teks):
    return Fraction(teks.replace(".", "").replace(",", "."))


def _nilai_ekspresi(teks):
    python = _ANGKA.sub(lambda m: "F('%s')" % _angka(m.group()), teks)
    python = python.replace("×", "*").replace("÷", "//" if "sisa" in teks else "/").replace("−", "-")
    return eval(python, {"__builtins__": {}, "F": Fraction})  # hanya angka dan operator yang sudah disaring


def _periksa_hitungan(hitungan):
    """Hasil hitungan bila berbentuk "ekspresi = hasil"; None bila bukan aritmetika murni."""
    kiri, tanda, kanan = hitungan.partition(" = ")
    if not tanda or not _EKSPRESI.fullmatch(kiri):
        return None
    hasil = _angka(_ANGKA.match(kanan).group())
    sisa = re.search(r"sisa (\S+)", kanan)
    if sisa:
        pembagi = _angka(kiri.rsplit("÷", 1)[1].strip())
        dibagi = _nilai_ekspresi(kiri.rsplit("÷", 1)[0])
        tersisa = _angka(_ANGKA.match(sisa.group(1)).group())
        assert hasil * pembagi + tersisa == dibagi and tersisa < pembagi, hitungan
    else:
        assert _nilai_ekspresi(kiri) == hasil, hitungan
    return hasil


def _soal(cetakan):
    return tuple(C.buat(cetakan, benih) for benih in range(BANYAK_BENIH))


def _teks_soal(butir):
    keliru = tuple(x for pasangan in butir.keliru.values() for x in pasangan)
    langkah = butir.langkah if butir.bentuk != "pg" else tuple(x for pasangan in butir.langkah for x in pasangan)
    return (butir.tanya, butir.alt) + butir.opsi + keliru + langkah


def _parameter(cetakan, benih):
    import random
    rng = random.Random(benih)
    for _ in range(C.MAKS_PERCOBAAN):
        try:
            p = cetakan.sampel(rng)
            return p, cetakan.bangun(p)
        except C.ParameterTidakSah:
            continue
    raise AssertionError("tidak ada parameter sah")


def test_daftar_cetakan_lengkap():
    ident = [c.id for c in CETAKAN]
    assert len(ident) >= 20 and len(set(ident)) == len(ident)
    assert all(re.fullmatch(r"tka_[a-z_]+", x) for x in ident)
    materi = [c.materi for c in CETAKAN]
    assert set(materi) == set(_MATERI_SATUAN)
    assert all(materi.count(m) >= 2 for m in _MATERI_SATUAN)
    bentuk = [c.bentuk for c in CETAKAN]
    assert all(bentuk.count(b) >= len(CETAKAN) // 5 for b in tka_soal.BENTUK)


@pytest.mark.parametrize("cetakan", CETAKAN, ids=lambda c: c.id)
def test_soal_bervariasi_dan_teks_bersih(cetakan):
    soal = _soal(cetakan)
    assert len({(s.tanya, tuple(sorted(s.opsi)), s.alt) for s in soal}) >= MINIMAL_BERBEDA
    for butir in soal:
        for teks in _teks_soal(butir):
            assert not any(x in teks for x in ("None", "{", "%", "/")), (cetakan.id, teks)


@pytest.mark.parametrize("cetakan", CETAKAN, ids=lambda c: c.id)
def test_hitungan_benar_dan_cocok_dengan_pilihan(cetakan):
    for benih in range(BANYAK_BENIH):
        _, bahan = _parameter(cetakan, benih)
        for pilihan in bahan.pilihan:
            if pilihan.cara:
                _periksa_hitungan(pilihan.cara)
            if not pilihan.keliru:
                continue
            hasil = _periksa_hitungan(pilihan.keliru[1])
            angka = isinstance(pilihan.nilai, (int, Fraction)) and _PILIHAN_ANGKA.fullmatch(pilihan.teks)
            assert not angka or hasil == pilihan.nilai, (cetakan.id, pilihan.teks, pilihan.keliru)
        for _, hitungan in bahan.langkah:
            _periksa_hitungan(hitungan)


@pytest.mark.parametrize("cetakan", CETAKAN, ids=lambda c: c.id)
def test_keterangan_ringkas(cetakan):
    for butir in _soal(cetakan):
        for ket, _ in butir.keliru.values():
            assert 2 <= len(ket.split()) <= 6, ket
        if butir.bentuk == "pg":
            assert all(2 <= len(ket.split()) <= 5 for ket, _ in butir.langkah), butir.langkah


@pytest.mark.parametrize("cetakan", CETAKAN, ids=lambda c: c.id)
def test_cara_salah_cukup_banyak(cetakan):
    p, _ = _parameter(cetakan, 1)
    jawaban = [j for _, j in cetakan.jebakan(p)]
    assert len(jawaban) >= (4 if cetakan.bentuk == "pg" else 3)


@pytest.mark.parametrize("cetakan", CETAKAN, ids=lambda c: c.id)
def test_gambar_rapi(cetakan):
    for butir in _soal(cetakan):
        if not butir.gambar:
            continue
        akar = ET.fromstring(butir.gambar)
        assert akar.get("class") == "tka-gambar" and akar.get("viewBox").split()[2] == "320"
        assert akar.get("role") == "img"
        assert not any(x in butir.gambar for x in ("#", "style=", " id="))
        ukuran = [float(e.get("font-size")) for e in akar.iter() if e.get("font-size")]
        assert ukuran and min(ukuran) >= HURUF_MINIMAL
