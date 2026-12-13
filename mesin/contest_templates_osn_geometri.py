"""Template OSN topik Geometri (bank `osn`): keliling susunan persegi, segitiga di dalam persegi panjang, kubus
dicat, sudut segitiga berperbandingan, luas arsiran lingkaran, dan kenaikan air.

Pola soal dari riset OSN-K/OSN-P 2022-2026; teks buatan Jagomat (gambar dijelaskan dengan kata/koordinat sisi).
Verifikator menghitung ulang lewat grid sel, rumus koordinat (shoelace), atau enumerasi kubus satuan.
"""
from __future__ import annotations

from fractions import Fraction
from typing import Dict, List, Mapping, Set, Tuple

import contest_core as C
from contest_templates_osn_dasar import Inti, angka, daftar, nama_anak, pengecoh_angka

TOPIK = "geometri"


# --- osn_geo_keliling_susun: keliling susunan persegi identik ------------------------------------

def _sel(p: Mapping) -> Set[Tuple[int, int]]:
    if p["bentuk"] == "jajar":
        return {(i, 0) for i in range(p["n"])}
    if p["bentuk"] == "tambah":
        return {(1, 0), (0, 1), (1, 1), (2, 1), (1, 2)}
    return {(0, j) for j in range(p["n"])} | {(i, 0) for i in range(p["m"])}


def _sampler_keliling_susun(rng) -> Dict:
    bentuk = rng.choice(("jajar", "tambah", "siku"))
    return {"bentuk": bentuk, "s": rng.randint(2, 12), "n": rng.randint(3, 8), "m": rng.randint(2, 6)}


def _inti_keliling_susun(p: Mapping) -> Inti:
    s, n, m = p["s"], p["n"], p["m"]
    if p["bentuk"] == "jajar":
        banyak, ruas = n, 2 * n + 2
        gambar = f"{n} persegi identik disusun berjajar dalam satu baris"
    elif p["bentuk"] == "tambah":
        banyak, ruas = 5, 12
        gambar = "5 persegi identik disusun membentuk tanda tambah (satu di tengah, empat menempel di tiap sisinya)"
    else:
        banyak, ruas = n + m - 1, 2 * (n + m)
        gambar = (f"{n + m - 1} persegi identik disusun membentuk huruf L: {n} persegi bertumpuk tegak dan "
                  f"{m - 1} persegi lagi berjajar ke kanan dari persegi paling bawah")
    keliling = ruas * s
    teks = f"Sebanyak {gambar}. Luas setiap persegi {s * s} cm persegi. Berapa cm keliling bangun gabungan itu?"
    pengecoh = pengecoh_angka([
        (banyak * 4 * s, "menjumlah keliling semua persegi tanpa mengurangi sisi yang berimpit"),
        (ruas * s * s, "memakai luas sebagai panjang sisi"),
        (keliling - 2 * s, "kurang menghitung dua ruas sisi"),
        (keliling + 2 * s, "menghitung dua ruas sisi berimpit sebagai tepi"),
        (banyak * s * s, "menghitung luas, bukan keliling"),
    ])
    langkah = [
        f"Sisi tiap persegi = {s} cm karena {s} x {s} = {s * s}.",
        f"Tepi luar bangun terdiri atas {ruas} ruas sisi persegi.",
        f"Keliling = {ruas} x {s} = {keliling} cm.",
    ]
    return Inti(teks, str(keliling), pengecoh, langkah)


def _verifikator_keliling_susun(p: Mapping) -> str:
    sel = _sel(p)
    tepi = 0
    for x, y in sel:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in sel:
                tepi += 1
    return str(tepi * p["s"])


daftar("geo_keliling_susun", TOPIK, 1, _sampler_keliling_susun, _inti_keliling_susun, _verifikator_keliling_susun)


# --- osn_geo_segitiga_dalam: luas segitiga PQR di dalam persegi panjang ABCD ----------------------

def _sampler_segitiga_dalam(rng) -> Dict:
    p_ab, p_bc = rng.choice((6, 8, 9, 10, 12, 15, 16, 18, 20)), rng.choice((4, 6, 8, 9, 10, 12, 14))
    ap = rng.randint(1, p_ab - 1)
    bq = rng.randint(1, p_bc - 1)
    dr = rng.randint(1, p_ab - 1)
    return {"ab": p_ab, "bc": p_bc, "ap": ap, "bq": bq, "dr": dr}


def _inti_segitiga_dalam(p: Mapping) -> Inti:
    ab, bc, ap, bq, dr = p["ab"], p["bc"], p["ap"], p["bq"], p["dr"]
    dua_kali = 2 * ab * bc - (ap + dr) * bc - (ab - ap) * bq - (ab - dr) * (bc - bq)
    if dua_kali % 2 or dua_kali <= 0:
        raise C.ParameterTidakSah("luas harus bilangan bulat positif")
    luas = dua_kali // 2
    teks = (f"Persegi panjang ABCD memiliki AB = {ab} cm dan BC = {bc} cm. Titik P pada AB dengan AP = {ap} cm, "
            f"titik Q pada BC dengan BQ = {bq} cm, dan titik R pada CD dengan DR = {dr} cm. "
            f"Berapa cm persegi luas segitiga PQR?")
    trapesium = Fraction((ap + dr) * bc, 2)
    pbq = Fraction((ab - ap) * bq, 2)
    qcr = Fraction((ab - dr) * (bc - bq), 2)
    pengecoh = pengecoh_angka([
        (ab * bc // 2, "mengira luas segitiga selalu setengah persegi panjang"),
        (ab * bc - luas, "menjawab luas daerah di luar segitiga"),
        (luas * 2, "lupa membagi dua"),
        (ab * bc - int(pbq) - int(qcr) if pbq.denominator == 1 and qcr.denominator == 1 else 0,
         "lupa mengurangi trapesium APRD"),
        (luas + bq, "salah menghitung satu segitiga sudut"),
    ])
    langkah = [
        f"Luas ABCD = {ab} x {bc} = {ab * bc}.",
        f"Daerah di luar PQR: trapesium APRD = ({ap} + {dr}) x {bc} : 2 = {trapesium}, "
        f"segitiga PBQ = {ab - ap} x {bq} : 2 = {pbq}, segitiga QCR = {ab - dr} x {bc - bq} : 2 = {qcr}.",
        f"Luas PQR = {ab * bc} - {trapesium} - {pbq} - {qcr} = {luas}.",
    ]
    return Inti(teks, str(luas), pengecoh, langkah)


def _verifikator_segitiga_dalam(p: Mapping) -> str:
    titik = [(p["ap"], 0), (p["ab"], p["bq"]), (p["dr"], p["bc"])]
    jumlah = 0
    for (x1, y1), (x2, y2) in zip(titik, titik[1:] + titik[:1]):
        jumlah += x1 * y2 - x2 * y1
    return str(abs(jumlah) // 2)


daftar("geo_segitiga_dalam", TOPIK, 2, _sampler_segitiga_dalam, _inti_segitiga_dalam, _verifikator_segitiga_dalam)


# --- osn_geo_kubus_cat: kubus satuan dengan tepat k sisi tercat -----------------------------------

_LABEL_CAT = {0: "tidak terkena cat sama sekali", 1: "tepat satu sisinya terkena cat",
              2: "tepat dua sisinya terkena cat"}


def _sampler_kubus_cat(rng) -> Dict:
    return {"a": rng.randint(3, 9), "b": rng.randint(3, 8), "c": rng.randint(3, 7), "k": rng.choice((0, 1, 2))}


def _hitung_cat(a: int, b: int, c: int) -> Dict[int, int]:
    x, y, z = a - 2, b - 2, c - 2
    return {0: x * y * z, 1: 2 * (x * y + x * z + y * z), 2: 4 * (x + y + z), 3: 8}


def _inti_kubus_cat(p: Mapping) -> Inti:
    a, b, c, k = p["a"], p["b"], p["c"], p["k"]
    hitung = _hitung_cat(a, b, c)
    kunci = hitung[k]
    teks = (f"Sebuah balok berukuran {a} x {b} x {c} disusun dari kubus-kubus satuan. Seluruh permukaan luar balok "
            f"dicat, lalu balok dibongkar lagi. Berapa banyak kubus satuan yang {_LABEL_CAT[k]}?")
    pengecoh = pengecoh_angka([(hitung[j], f"menghitung kubus dengan {j} sisi tercat") for j in (0, 1, 2) if j != k] + [
        (a * b * c - kunci, "menghitung kubus sisanya"),
        ((a - 1) * (b - 1) * (c - 1) if k == 0 else kunci + 8, "salah mengurangi lapisan luar"),
    ])
    langkah = {
        0: [f"Kubus tanpa cat ada di bagian dalam: ({a} - 2) x ({b} - 2) x ({c} - 2).",
            f"= {a - 2} x {b - 2} x {c - 2} = {kunci}."],
        1: [f"Kubus satu sisi tercat ada di tengah tiap sisi balok, tanpa rusuk.",
            f"2 x ({a - 2} x {b - 2} + {a - 2} x {c - 2} + {b - 2} x {c - 2}) = {kunci}."],
        2: [f"Kubus dua sisi tercat ada di rusuk, tanpa pojok; tiap ukuran punya 4 rusuk.",
            f"4 x ({a - 2} + {b - 2} + {c - 2}) = {kunci}."],
    }[k]
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_kubus_cat(p: Mapping) -> str:
    a, b, c = p["a"], p["b"], p["c"]
    banyak = 0
    for x in range(a):
        for y in range(b):
            for z in range(c):
                sisi = (x in (0, a - 1)) + (y in (0, b - 1)) + (z in (0, c - 1))
                banyak += sisi == p["k"]
    return str(banyak)


daftar("geo_kubus_cat", TOPIK, 2, _sampler_kubus_cat, _inti_kubus_cat, _verifikator_kubus_cat)


# --- osn_geo_sudut_banding: sudut segitiga berperbandingan --------------------------------------

def _sampler_sudut_banding(rng) -> Dict:
    while True:
        rasio = sorted(rng.sample(range(1, 10), 3))
        if 180 % sum(rasio) == 0:
            return {"rasio": rasio, "cari": rng.choice(("terbesar", "terkecil", "selisih"))}


def _inti_sudut_banding(p: Mapping) -> Inti:
    a, b, c = p["rasio"]
    satu = 180 // (a + b + c)
    sudut = {"terbesar": c * satu, "terkecil": a * satu, "selisih": (c - a) * satu}
    kunci = sudut[p["cari"]]
    tanya = {"terbesar": "besar sudut terbesarnya", "terkecil": "besar sudut terkecilnya",
             "selisih": "selisih sudut terbesar dan terkecilnya"}[p["cari"]]
    teks = f"Perbandingan besar ketiga sudut sebuah segitiga adalah {a} : {b} : {c}. Berapa derajat {tanya}?"
    pengecoh = pengecoh_angka([(v, f"menghitung {k}, bukan yang ditanya") for k, v in sudut.items() if k != p["cari"]] + [
        (360 * c // (a + b + c) if 360 * c % (a + b + c) == 0 else 0, "memakai jumlah sudut 360 derajat"),
        (b * satu, "menghitung sudut tengah"),
        (kunci + satu, "salah satu bagian"),
    ])
    langkah = [
        f"Jumlah sudut segitiga 180 derajat, dibagi {a} + {b} + {c} = {a + b + c} bagian.",
        f"Satu bagian = 180 : {a + b + c} = {satu} derajat.",
        f"Jadi {tanya} = {kunci} derajat.",
    ]
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_sudut_banding(p: Mapping) -> str:
    a, b, c = p["rasio"]
    for satu in range(1, 181):
        if satu * (a + b + c) == 180:
            return str({"terbesar": c, "terkecil": a, "selisih": c - a}[p["cari"]] * satu)
    raise AssertionError("tidak ditemukan")


daftar("geo_sudut_banding", TOPIK, 1, _sampler_sudut_banding, _inti_sudut_banding, _verifikator_sudut_banding)


# --- osn_geo_arsir_lingkaran: daerah di luar lingkaran (pi = 22/7) ---------------------------------

_BENTUK_ARSIR = {"dalam": (7, 105, 7), "seperempat": (14, 196, 14), "dua": (7, 70, 7)}


def _sampler_arsir_lingkaran(rng) -> Dict:
    bentuk = rng.choice(sorted(_BENTUK_ARSIR))
    return {"bentuk": bentuk, "r": rng.randrange(*_BENTUK_ARSIR[bentuk])}


def _ukuran_arsir(p: Mapping) -> "tuple[int, int, int, int]":
    """(panjang, lebar, banyak lingkaran x 4 / bagian, pembagi bagian) untuk rumus luas arsiran."""
    r = p["r"]
    return {"dalam": (2 * r, 2 * r, 1, 1), "seperempat": (r, r, 1, 4), "dua": (4 * r, 2 * r, 2, 1)}[p["bentuk"]]


def _inti_arsir_lingkaran(p: Mapping) -> Inti:
    r = p["r"]
    pj, lb, banyak, bagi = _ukuran_arsir(p)
    persegi = pj * lb
    lingkaran = 22 * r * r * banyak // (7 * bagi)
    luas = persegi - lingkaran
    nama_bangun = "persegi" if pj == lb else "persegi panjang"
    if p["bentuk"] == "dalam":
        isi = (f"Di dalam persegi bersisi {pj} cm terdapat lingkaran yang menyinggung keempat sisinya.")
        rumus = f"Luas lingkaran = 22/7 x {r} x {r} = {lingkaran}."
    elif p["bentuk"] == "seperempat":
        isi = (f"Sebuah persegi bersisi {r} cm. Dari salah satu titik sudutnya dibuat seperempat lingkaran "
               f"berjari-jari {r} cm di dalam persegi.")
        rumus = f"Luas seperempat lingkaran = 1/4 x 22/7 x {r} x {r} = {lingkaran}."
    else:
        isi = (f"Di dalam persegi panjang berukuran {pj} cm x {lb} cm terdapat dua lingkaran sama besar yang "
               f"bersinggungan dan masing-masing menyinggung tiga sisi persegi panjang.")
        rumus = f"Jari-jari tiap lingkaran {r} cm. Luas dua lingkaran = 2 x 22/7 x {r} x {r} = {lingkaran}."
    teks = (f"{isi} Daerah {nama_bangun} di luar lingkaran diarsir. Berapa cm persegi luas daerah yang diarsir? "
            f"(Gunakan pi = 22/7.)")
    pengecoh = pengecoh_angka([
        (lingkaran, "menjawab luas lingkaran, bukan daerah arsiran"),
        (persegi, f"menjawab luas {nama_bangun}"),
        (persegi - 44 * r * banyak // 7 if 44 * r * banyak % 7 == 0 else 0, "memakai keliling lingkaran, bukan luas"),
        (persegi - 22 * r * r * banyak // 7 if bagi == 4 else persegi - 11 * r * r * banyak // 7,
         "salah memakai bagian lingkaran"),
        (luas + 2 * r, "salah hitung"),
    ])
    langkah = [f"Luas {nama_bangun} = {pj} x {lb} = {persegi}.", rumus, f"Luas arsiran = {persegi} - {lingkaran} = {luas}."]
    return Inti(teks, str(luas), pengecoh, langkah)


def _verifikator_arsir_lingkaran(p: Mapping) -> str:
    pi = Fraction(22, 7)
    r = p["r"]
    if p["bentuk"] == "dalam":
        return str((2 * r) ** 2 - pi * r * r)
    if p["bentuk"] == "seperempat":
        return str(r * r - pi * r * r / 4)
    return str(4 * r * 2 * r - 2 * pi * r * r)


daftar("geo_arsir_lingkaran", TOPIK, 2, _sampler_arsir_lingkaran, _inti_arsir_lingkaran, _verifikator_arsir_lingkaran)


# --- osn_geo_air_naik: tinggi air setelah kubus dimasukkan ---------------------------------------

def _sampler_air_naik(rng) -> Dict:
    return {"p": rng.choice((20, 25, 30, 40, 50)), "l": rng.choice((10, 16, 20, 25, 30)), "h": rng.randint(5, 20),
            "s": rng.choice((4, 5, 6, 8, 10)), "n": rng.randint(1, 6)}


def _inti_air_naik(p: Mapping) -> Inti:
    pj, lb, h, s, n = p["p"], p["l"], p["h"], p["s"], p["n"]
    volume = n * s ** 3
    if volume % (pj * lb) or volume // (pj * lb) + h > 40 or s > h:
        raise C.ParameterTidakSah("kenaikan air harus bilangan bulat dan kubus tenggelam")
    naik = volume // (pj * lb)
    teks = (f"Sebuah akuarium berbentuk balok dengan alas {pj} cm x {lb} cm berisi air setinggi {h} cm. "
            f"Ke dalamnya dimasukkan {n} kubus besi bersisi {s} cm sampai tenggelam seluruhnya. "
            f"Berapa cm tinggi air sekarang?")
    pengecoh = pengecoh_angka([
        (naik, "menjawab kenaikan air saja"),
        (h + n * s, "menambah tinggi air dengan tinggi tumpukan kubus"),
        (h + s, "menambah tinggi air dengan sisi kubus"),
        (h + naik + 1, "salah membagi volume"),
        (h + 2 * naik, "menghitung volume kubus dua kali"),
    ])
    langkah = [
        f"Volume kubus = {n} x {s} x {s} x {s} = {volume} cm kubik.",
        f"Air naik = {volume} : ({pj} x {lb}) = {naik} cm.",
        f"Tinggi air sekarang = {h} + {naik} = {h + naik} cm.",
    ]
    return Inti(teks, str(h + naik), pengecoh, langkah)


def _verifikator_air_naik(p: Mapping) -> str:
    alas = p["p"] * p["l"]
    total = alas * p["h"] + p["n"] * p["s"] ** 3
    for tinggi in range(1, 200):
        if alas * tinggi == total:
            return str(tinggi)
    raise AssertionError("tidak ditemukan")


daftar("geo_air_naik", TOPIK, 2, _sampler_air_naik, _inti_air_naik, _verifikator_air_naik)
