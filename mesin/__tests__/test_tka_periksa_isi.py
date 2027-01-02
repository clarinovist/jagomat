"""Pemeriksa soal TKA independen: soal baik lolos, soal yang dirusak tertangkap.

Perusak di bawah membuat salinan rusak dari cuplikan soal sintetis; tiap cara merusak satu
kolom dengan satu jenis cacat yang mungkin terjadi pada pembuat soal.
"""

import copy
import json
import random
import re
from fractions import Fraction
from pathlib import Path

import pytest

from tka_periksa_ejaan import salah_ketik
from tka_periksa_isi import periksa
from tka_periksa_judul import judul_sesuai
from tka_periksa_sumber import operand_sah

DATA = Path(__file__).with_name("data_tka_periksa.json")
CUPLIKAN = tuple(json.loads(DATA.read_text(encoding="utf-8")))
AMBANG_TANGKAP = 0.99
ANGKA = re.compile(r"\d+")


def _salin(butir, **ganti):
    return {**copy.deepcopy(butir), **ganti}


def _salah(butir):
    return [i for i in range(len(butir["opsi"])) if i not in butir["kunci"]]


def _naikkan(teks, rng, tambah=1, posisi=None):
    """Ubah satu angka dalam teks; None bila tidak ada angka."""
    cocok = list(ANGKA.finditer(teks))
    if not cocok:
        return None
    m = cocok[posisi] if posisi is not None else rng.choice(cocok)
    return teks[:m.start()] + str(int(m.group()) + tambah) + teks[m.end():]


def _ganti_opsi(butir, i, teks):
    if teks is None or teks == butir["opsi"][i]:
        return None
    return _salin(butir, opsi=[teks if j == i else o for j, o in enumerate(butir["opsi"])])


# ---- kunci ----

def kunci_pindah(b, rng):
    if b["bentuk"] == "pg":
        return _salin(b, kunci=[rng.choice(_salah(b))])
    i = rng.randrange(len(b["opsi"]))
    return _salin(b, kunci=sorted(set(b["kunci"]) ^ {i}))


def kunci_ganda(b, rng):
    if not _salah(b):
        return None
    return _salin(b, kunci=sorted(b["kunci"] + [rng.choice(_salah(b))]))


def kunci_berkurang(b, rng):
    if not b["kunci"]:
        return None
    buang = rng.choice(b["kunci"])
    return _salin(b, kunci=[i for i in b["kunci"] if i != buang])


def kunci_di_luar(b, rng):
    return _salin(b, kunci=b["kunci"][:-1] + [len(b["opsi"])])


# ---- opsi ----

def opsi_benar_berubah(b, rng):
    if not b["kunci"]:
        return None
    i = rng.choice(b["kunci"])
    return _ganti_opsi(b, i, _naikkan(b["opsi"][i], rng, rng.choice((1, 2, 10)), posisi=0))


def opsi_kembar(b, rng):
    i, j = rng.sample(range(len(b["opsi"])), 2)
    return _ganti_opsi(b, i, b["opsi"][j])


def opsi_senilai(b, rng):
    """Pengecoh diganti bentuk lain yang senilai dengan jawaban benar."""
    if b["bentuk"] != "pg":
        return None
    benar = b["opsi"][b["kunci"][0]]
    pecah = re.fullmatch(r"(\d+)/(\d+)(.*)", benar)
    if pecah:
        teks = "%d/%d%s" % (2 * int(pecah[1]), 2 * int(pecah[2]), pecah[3])
    elif re.search(r"\d+ cm$", benar):
        teks = re.sub(r"(\d+) cm$", lambda m: "%d mm" % (10 * int(m[1])), benar)
    else:
        teks = re.sub(r"^(\d+)(?![\d.,/])", r"\1,0", benar)
    return _ganti_opsi(b, rng.choice(_salah(b)), teks)


TUKAR_SATUAN = (("cm²", "m²"), ("cm³", "dm³"), ("cm", "m"), ("km", "m"), ("kg", "g"),
                ("mL", "L"), ("menit", "jam"), ("Rp", ""), ("%", ""), ("liter", "mL"),
                ("meter", "cm"), (" g", " mg"), (" m", " cm"), (" L", " mL"))


def _tukar_satuan(teks):
    for lama, baru in TUKAR_SATUAN:
        pola = re.escape(lama) + (r"(?![A-Za-z²³])" if lama[-1].isalpha() else "")
        if re.search(pola, teks):
            return re.sub(pola, baru, teks, count=1)
    return None


def opsi_satuan_tertukar(b, rng):
    i = rng.randrange(len(b["opsi"]))
    return _ganti_opsi(b, i, _tukar_satuan(b["opsi"][i]))


def opsi_satuan_hilang(b, rng):
    baru = [re.sub(r"^Rp|(?<=\d) ?(?:%|cm²|cm³|m²|cm|km|m|kg|g|mL|L|menit|buah)$", "", o)
            for o in b["opsi"]]
    return None if baru == b["opsi"] else _salin(b, opsi=baru)


def opsi_dibuang(b, rng):
    i = rng.randrange(len(b["opsi"]))
    return _salin(b, opsi=[o for j, o in enumerate(b["opsi"]) if j != i])


def opsi_ditukar_tanpa_kunci(b, rng):
    if not b["kunci"] or not _salah(b):
        return None
    i, j = rng.choice(b["kunci"]), rng.choice(_salah(b))
    opsi = list(b["opsi"])
    opsi[i], opsi[j] = opsi[j], opsi[i]
    return _salin(b, opsi=opsi)


# ---- teks soal ----

def tanya_data_hilang(b, rng):
    kalimat = re.split(r"(?<=[.?]) ", b["tanya"])
    berangka = [i for i, k in enumerate(kalimat) if ANGKA.search(k)] or [0]
    if len(kalimat) < 2:
        return None
    i = rng.choice(berangka)
    return _salin(b, tanya=" ".join(k for j, k in enumerate(kalimat) if j != i))


def tanya_angka_hilang(b, rng):
    cocok = list(ANGKA.finditer(b["tanya"]))
    if not cocok:
        return None
    m = rng.choice(cocok)
    return _salin(b, tanya=b["tanya"][:m.start()] + "beberapa" + b["tanya"][m.end():])


def tanya_negasi(b, rng):
    kata = b["tanya"].split(" ")
    i = rng.randrange(1, len(kata))
    sisip = rng.choice(("tidak", "bukan", "kira-kira", "belum"))
    return _salin(b, tanya=" ".join(kata[:i] + [sisip] + kata[i:]))


BALIK_ARTI = (("paling sedikit", "paling banyak"), ("paling banyak", "paling sedikit"),
              ("lebih dari", "kurang dari"), ("kurang dari", "lebih dari"),
              ("selisih", "jumlah"), ("Selisih", "Jumlah"), ("luas", "keliling"),
              ("keliling", "luas"), ("yang benar", "yang salah"), ("belum", "sudah"),
              ("tersisa", "dipakai"), ("Paling lambat", "Paling cepat"),
              ("rata-rata", "tertinggi"), ("Berapa", "Kira-kira berapa"))


def tanya_arti_berubah(b, rng):
    ada = [(x, y) for x, y in BALIK_ARTI if x in b["tanya"]]
    if not ada:
        return None
    x, y = rng.choice(ada)
    return _salin(b, tanya=b["tanya"].replace(x, y, 1))


def tanya_satuan_tertukar(b, rng):
    teks = _tukar_satuan(b["tanya"])
    return None if teks is None else _salin(b, tanya=teks)


LUAR_KISI = ("Perhatikan diagram lingkaran berikut. ", "Suhu mula-mula −3 derajat. ",
             "Sebuah tabung berjari-jari 7 cm. ", "Jika x + 3 = 10, tentukan x. ",
             "Sebuah dadu dilempar, tentukan peluangnya. ")


def tanya_luar_kisi(b, rng):
    return _salin(b, tanya=rng.choice(LUAR_KISI) + b["tanya"])


def tanya_kalimat_tambahan(b, rng):
    tambah = rng.choice((" Bulatkan ke puluhan terdekat.", " Jawab dalam meter.",
                         " Separuhnya sudah terpakai.", " Lalu tambahkan 5."))
    return _salin(b, tanya=b["tanya"] + tambah)


def tanya_salah_ketik(b, rng):
    kata = [m for m in re.finditer(r"[a-z]{5,}", b["tanya"])]
    m = rng.choice(kata)
    x = m.group()
    return _salin(b, tanya=b["tanya"][:m.start()] + x[0] + x[2] + x[1] + x[3:] + b["tanya"][m.end():])


# ---- label soal ----

def materi_salah(b, rng):
    lain = sorted({x["materi"] for x in CUPLIKAN} - {b["materi"]})
    return _salin(b, materi=rng.choice(lain))


def kelompok_salah(b, rng):
    lain = sorted({"Bilangan", "Data", "Geometri dan pengukuran", "Aljabar"} - {b["kelompok"]})
    return _salin(b, kelompok=rng.choice(lain))


def bentuk_salah(b, rng):
    lain = sorted({"pg", "bs", "banyak", "isian"} - {b["bentuk"]})
    return _salin(b, bentuk=rng.choice(lain))


# ---- pembahasan ----

def _isi_langkah(b, i):
    x = b["langkah"][i]
    return x[1] if isinstance(x, list) else x


def _ganti_langkah(b, i, teks):
    if teks is None:
        return None
    langkah = copy.deepcopy(b["langkah"])
    langkah[i] = [langkah[i][0], teks] if isinstance(langkah[i], list) else teks
    return _salin(b, langkah=langkah)


def langkah_hasil_salah(b, rng):
    """Hasil hitungan (angka terakhir setelah '=') digeser."""
    calon = [i for i in range(len(b["langkah"])) if "=" in _isi_langkah(b, i)]
    if not calon:
        return None
    i = rng.choice(calon)
    kiri, _, kanan = _isi_langkah(b, i).rpartition("=")
    baru = _naikkan(kanan, rng, rng.choice((1, 3, 10)), posisi=0)
    return None if baru is None else _ganti_langkah(b, i, kiri + "=" + baru)


def langkah_operand_salah(b, rng):
    calon = [i for i in range(len(b["langkah"])) if "=" in _isi_langkah(b, i)]
    if not calon:
        return None
    i = rng.choice(calon)
    kiri, _, kanan = _isi_langkah(b, i).partition("=")
    baru = _naikkan(kiri, rng, 7)
    return None if baru is None else _ganti_langkah(b, i, baru + "=" + kanan)


def langkah_akhir_dibuang(b, rng):
    if b["bentuk"] == "pg" and len(b["langkah"]) < 2:
        return None
    return _salin(b, langkah=b["langkah"][:-1])


def langkah_akhir_ngawur(b, rng):
    """Langkah terakhir diganti hitungan benar yang tidak menuju kunci."""
    return _ganti_langkah(b, len(b["langkah"]) - 1, "2 + 2 = 4" if b["kunci"] else None)


def langkah_tertukar(b, rng):
    if len(b["langkah"]) < 2:
        return None
    i, j = rng.sample(range(len(b["langkah"])), 2)
    if b["bentuk"] == "pg":
        i, j = 0, len(b["langkah"]) - 1
    langkah = copy.deepcopy(b["langkah"])
    langkah[i], langkah[j] = langkah[j], langkah[i]
    return None if langkah == b["langkah"] else _salin(b, langkah=langkah)


def langkah_kalimat_salah(b, rng):
    teks = rng.choice(("Kalikan saja semuanya", "Tebak jawaban yang paling besar"))
    langkah = copy.deepcopy(b["langkah"])
    if b["bentuk"] == "pg":
        langkah[0][0] = teks
    else:
        langkah[rng.randrange(len(langkah))] = teks
    return _salin(b, langkah=langkah)


# ---- keliru ----

def _ganti_keliru(b, **isi):
    return _salin(b, keliru={**copy.deepcopy(b["keliru"]), **isi})


def keliru_hitungan_salah(b, rng):
    calon = [k for k, v in b["keliru"].items() if "=" in v[1]]
    if not calon:
        return None
    k = rng.choice(sorted(calon))
    judul, isi = b["keliru"][k]
    kiri, _, kanan = isi.rpartition("=")
    baru = _naikkan(kanan, rng, 5, posisi=0)
    return None if baru is None else _ganti_keliru(b, **{k: [judul, kiri + "=" + baru]})


def keliru_tertukar(b, rng):
    """Dua catatan keliru bertukar tempat (semua bentuk)."""
    if len(b["keliru"]) < 2:
        return None
    x, y = rng.sample(sorted(b["keliru"]), 2)
    return _ganti_keliru(b, **{x: b["keliru"][y], y: b["keliru"][x]})


def keliru_di_pilihan_benar(b, rng):
    if not b["kunci"] or not b["keliru"]:
        return None
    k = rng.choice(sorted(b["keliru"]))
    isi = {x: v for x, v in b["keliru"].items() if x != k}
    return _salin(b, keliru={**isi, str(rng.choice(b["kunci"])): b["keliru"][k]})


def keliru_hilang(b, rng):
    if not b["keliru"]:
        return None
    k = rng.choice(sorted(b["keliru"]))
    return _salin(b, keliru={x: v for x, v in b["keliru"].items() if x != k})


def keliru_kosong(b, rng):
    if not b["keliru"]:
        return None
    k = rng.choice(sorted(b["keliru"]))
    return _ganti_keliru(b, **{k: [b["keliru"][k][0], ""]})


def _ganti_isi(b, rng, ubah, syarat=lambda isi: True):
    """Ganti hitungan satu catatan keliru; None bila tidak ada yang bisa diubah."""
    calon = sorted(k for k, v in b["keliru"].items() if syarat(v[1]))
    if not calon:
        return None
    k = rng.choice(calon)
    judul, isi = b["keliru"][k]
    baru = ubah(isi)
    return None if baru is None else _ganti_keliru(b, **{k: [judul, baru]})


HASIL_BULAT = re.compile(r"(?<= = )(\d+)(?![\d.,/])")


def _akhir_bulat(teks):
    """Bagian sebelum dan hasil bulat terakhir 'kiri = R ekor', atau None."""
    cocok = list(HASIL_BULAT.finditer(teks))
    if not cocok or teks.count("=") != 1:
        return None
    m = cocok[-1]
    return teks[:m.start() - 3], int(m.group()), teks[m.end():]


def keliru_klaim_meleset(b, rng):
    """Hitungan tetap benar tetapi hasilnya bukan lagi nilai pilihannya."""
    def ubah(isi):
        pecah = _akhir_bulat(isi)
        return None if pecah is None else "%s + 1 = %d%s" % (pecah[0], pecah[1] + 1, pecah[2])

    return _ganti_isi(b, rng, ubah)


def _karangan(isi, awal):
    """'a + b = R' yang hasilnya pas tetapi angkanya dikarang."""
    pecah = _akhir_bulat(isi)
    if pecah is None or pecah[1] <= awal:
        return None
    return "%d + %d = %d%s" % (awal, pecah[1] - awal, pecah[1], pecah[2])


def keliru_angka_karangan(b, rng):
    return _ganti_isi(b, rng, lambda isi: _karangan(isi, rng.randrange(13, 97)))


def keliru_tetapan_pas(b, rng):
    return _ganti_isi(b, rng, lambda isi: _karangan(isi, 2))


JUDUL_LAWAN = (("×", "Ukuran dijumlah, bukan dikali"), ("−", "Belum dikurangkan dari 1"),
               ("÷", "Lupa dibagi dua"), ("+", "Pembagian dikerjakan sebagai kali"))


def keliru_judul_berlawanan(b, rng):
    """Judul menyebut operasi yang berlawanan dengan hitungannya."""
    calon = [
        (k, judul) for k, v in sorted(b["keliru"].items()) if " = " in v[1]
        for tanda, judul in JUDUL_LAWAN
        if tanda in v[1] and (tanda != "×" or ("+" not in v[1] and v[1].count("−") < 2))
        and (tanda != "+" or "×" not in v[1])
    ]
    if not calon:
        return None
    k, judul = rng.choice(calon)
    return _ganti_keliru(b, **{k: [judul, b["keliru"][k][1]]})


def keliru_satuan_hasil(b, rng):
    """Satuan hasil keliru berbeda dengan satuan pilihan."""
    if b["bentuk"] != "pg":
        return None
    lain = rng.choice([s for s in ("mm", "kg", "jam", "L") if not b["opsi"][0].endswith(" " + s)])
    def ubah(isi):
        pecah = _akhir_bulat(isi)
        return None if pecah is None else "%s = %d %s" % (pecah[0], pecah[1], lain)

    return _ganti_isi(b, rng, ubah)


def langkah_karangan(b, rng):
    """Satu langkah diganti hitungan yang hasilnya pas tetapi angkanya dikarang."""
    i = len(b["langkah"]) - 1 if b["bentuk"] == "pg" else rng.randrange(len(b["langkah"]))
    baru = _karangan(_isi_langkah(b, i), rng.choice((2, rng.randrange(13, 97))))
    return _ganti_langkah(b, i, baru)


# ---- gambar dan alt ----

ELEMEN = re.compile(r"<(?:rect|polygon|line|circle|polyline|path)\b[^>]*/>")
TULISAN = re.compile(r"(<text\b[^>]*>)([^<]*)(</text>)")


def _bergambar(fungsi):
    def bungkus(b, rng):
        return fungsi(b, rng) if b["gambar"] else None

    bungkus.__name__ = fungsi.__name__
    return bungkus


@_bergambar
def gambar_label_berubah(b, rng):
    calon = [m for m in TULISAN.finditer(b["gambar"]) if ANGKA.search(m[2])]
    if not calon:
        return None
    m = rng.choice(calon)
    teks = _naikkan(m[2], rng, 1)
    return _salin(b, gambar=b["gambar"][:m.start(2)] + teks + b["gambar"][m.end(2):])


@_bergambar
def gambar_label_hilang(b, rng):
    calon = list(TULISAN.finditer(b["gambar"]))
    if not calon:
        return None
    m = rng.choice(calon)
    return _salin(b, gambar=b["gambar"][:m.start()] + b["gambar"][m.end():])


def _bentuk_bermakna(b):
    return [m for m in ELEMEN.finditer(b["gambar"]) if 'class="hiasan"' not in m[0]]


@_bergambar
def gambar_elemen_hilang(b, rng):
    calon = _bentuk_bermakna(b)
    m = rng.choice(calon)
    return _salin(b, gambar=b["gambar"][:m.start()] + b["gambar"][m.end():])


def _geser(elemen, jarak):
    def tambah(m):
        return '%s="%.1f"' % (m[1], float(m[2]) + jarak)

    def titik(m):
        pasang = [p.split(",") for p in m[1].split()]
        return 'points="%s"' % " ".join("%.1f,%s" % (float(x) + jarak, y) for x, y in pasang)

    baru = re.sub(r'\b(x|x1|x2|cx)="([\d.]+)"', tambah, elemen)
    return re.sub(r'points="([^"]*)"', titik, baru)


@_bergambar
def gambar_elemen_dobel(b, rng):
    m = rng.choice(_bentuk_bermakna(b))
    return _salin(b, gambar=b["gambar"][:m.end()] + _geser(m[0], 11) + b["gambar"][m.end():])


@_bergambar
def gambar_hilang(b, rng):
    return _salin(b, gambar="", alt=rng.choice((b["alt"], "")))


@_bergambar
def gambar_soal_lain(b, rng):
    lain = [x for x in CUPLIKAN if x["gambar"] and x["gambar"] != b["gambar"]]
    x = rng.choice(lain)
    return _salin(b, gambar=x["gambar"], alt=x["alt"])


@_bergambar
def alt_angka_berubah(b, rng):
    teks = _naikkan(b["alt"], rng, 1)
    return None if teks is None else _salin(b, alt=teks)


@_bergambar
def alt_dan_judul_berubah(b, rng):
    """alt dan <title> diubah bersama; isi gambar tetap."""
    teks = _naikkan(b["alt"], rng, 2)
    if teks is None:
        return None
    return _salin(b, alt=teks, gambar=b["gambar"].replace(b["alt"], teks))


def sisa_format(b, rng):
    kolom = rng.choice(("tanya", "alt" if b["alt"] else "tanya"))
    ekor = rng.choice(("  ", " {n}", " **", " None", " <br>", " %d"))
    return _salin(b, **{kolom: b[kolom] + ekor})


PERUSAK = (
    kunci_pindah, kunci_ganda, kunci_berkurang, kunci_di_luar,
    opsi_benar_berubah, opsi_kembar, opsi_senilai, opsi_satuan_tertukar, opsi_satuan_hilang,
    opsi_dibuang, opsi_ditukar_tanpa_kunci,
    tanya_data_hilang, tanya_angka_hilang, tanya_negasi, tanya_arti_berubah,
    tanya_satuan_tertukar, tanya_luar_kisi, tanya_kalimat_tambahan, tanya_salah_ketik,
    materi_salah, kelompok_salah, bentuk_salah,
    langkah_hasil_salah, langkah_operand_salah, langkah_akhir_dibuang, langkah_akhir_ngawur,
    langkah_tertukar, langkah_kalimat_salah,
    keliru_hitungan_salah, keliru_tertukar, keliru_di_pilihan_benar, keliru_hilang, keliru_kosong,
    keliru_klaim_meleset, keliru_angka_karangan, keliru_tetapan_pas, keliru_judul_berlawanan,
    keliru_satuan_hasil, langkah_karangan,
    gambar_label_berubah, gambar_label_hilang, gambar_elemen_hilang, gambar_elemen_dobel,
    gambar_hilang, gambar_soal_lain, alt_angka_berubah, alt_dan_judul_berubah, sisa_format,
)


def ukur_tangkapan(butir_baik, benih=7):
    """-> {nama perusak: (tertangkap, dibuat, indeks soal yang lolos)}."""
    hasil = {}
    for perusak in PERUSAK:
        rng = random.Random("%s-%d" % (perusak.__name__, benih))
        dibuat, lolos = 0, []
        for i, butir in enumerate(butir_baik):
            rusak = perusak(butir, rng)
            if rusak is None or rusak == butir:
                continue
            dibuat += 1
            if not periksa(rusak):
                lolos.append(i)
        hasil[perusak.__name__] = (dibuat - len(lolos), dibuat, tuple(lolos))
    return hasil


def test_cuplikan_kecil_dan_beragam():
    assert 40 <= len(CUPLIKAN) <= 80
    assert {b["bentuk"] for b in CUPLIKAN} == {"pg", "bs", "banyak"}
    assert len({b["materi"] for b in CUPLIKAN}) == 24


@pytest.mark.parametrize("nomor", range(len(CUPLIKAN)))
def test_soal_baik_lolos(nomor):
    assert periksa(CUPLIKAN[nomor]) == ()


def test_masukan_tidak_diubah():
    butir = copy.deepcopy(CUPLIKAN[0])
    periksa(butir)
    assert butir == CUPLIKAN[0]


@pytest.mark.parametrize("masukan", [None, {}, {"materi": 1}, [], "soal"])
def test_masukan_rusak_ditolak_tanpa_meledak(masukan):
    assert periksa(masukan)


def test_kalimat_asing_ditolak_tidak_dikenali():
    butir = copy.deepcopy(CUPLIKAN[0])
    asing = {**butir, "tanya": butir["tanya"] + " Jelaskan alasanmu."}
    assert periksa(asing)[0].startswith("tidak dikenali")


def test_kunci_salah_disebut_dalam_pesan():
    butir = next(b for b in CUPLIKAN if b["bentuk"] == "pg")
    salah = {**copy.deepcopy(butir), "kunci": [_salah(butir)[0]]}
    assert periksa(salah)[0].startswith("kunci salah")


def test_soal_rusak_tertangkap():
    hasil = ukur_tangkapan(CUPLIKAN)
    tangkap = sum(t for t, _, _ in hasil.values())
    dibuat = sum(d for _, d, _ in hasil.values())
    assert len(hasil) >= 25 and dibuat >= 300
    assert tangkap / dibuat > AMBANG_TANGKAP, {k: v for k, v in hasil.items() if v[0] < v[1]}


def _catatan_pernyataan():
    """(soal bs/banyak, [pilihan salah]) yang punya dua catatan keliru berbeda."""
    for butir in CUPLIKAN:
        kunci = sorted(butir["keliru"])
        if butir["bentuk"] != "pg" and len(kunci) > 1:
            yield butir, kunci[0], kunci[1]


def test_keliru_tertukar_antar_pernyataan_tertangkap():
    lolos = []
    for butir, x, y in _catatan_pernyataan():
        tukar = {x: butir["keliru"][y], y: butir["keliru"][x]}
        if tukar[x] != tukar[y] and not periksa(_ganti_keliru(butir, **tukar)):
            lolos.append(butir["tanya"])
    assert not lolos


@pytest.mark.parametrize("judul, isi", [
    ("Ukuran ditambah, bukan dikali", "4 × 5 = 20"),
    ("Lupa dikurangi", "20 − 4 = 16"),
    ("Lupa ditambahkan", "4 + 5 = 9"),
])
def test_judul_yang_berlawanan_dengan_hitungan_ditolak(judul, isi):
    assert not judul_sesuai(judul, isi)


@pytest.mark.parametrize("isi, operand, sah", [
    ("48 + 25 = 73", (48, 25), True),
    ("2 + 46 = 48", (2, 46), False),
    ("23 + 25 = 48", (23, 25), False),
])
def test_angka_karangan_pada_jumlah_ditolak(isi, operand, sah):
    dasar = frozenset(map(Fraction, (48, 25)))
    assert operand_sah("susun_batang", map(Fraction, operand), dasar, teks=isi) is sah


def test_satuan_hasil_keliru_harus_sama_dengan_pilihan():
    rng = random.Random(3)
    rusak = [r for b in CUPLIKAN for r in [keliru_satuan_hasil(b, rng)] if r and r != b]
    assert rusak and all(periksa(r) for r in rusak)


@pytest.mark.parametrize("teks, kata", [
    ("Setiap bingkisan berisi 24 bnugkus teh.", "bnugkus"),
    ("Dinding mrual dibagi 8 kotak.", "mrual"),
    ("Bu Ratna membeli 3 bungkus keripik.", None),
])
def test_salah_ketik_pada_nama_benda(teks, kata):
    assert salah_ketik(teks) == kata
