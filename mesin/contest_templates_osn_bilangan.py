"""Template OSN topik Bilangan (bank `osn`): keterbagian, FPB/KPK, angka satuan, digit ke-n, sisa, banyak faktor.

Pola soal dari riset OSN-K/OSN-P 2022-2026 (riset/referensi/docs/riset-soal-osn-10-tahun.md), teks buatan Jagomat.
Verifikator menghitung ulang dengan perulangan/enumerasi, bukan rumus inti.
"""
from __future__ import annotations

import math
from typing import Dict, Mapping

import contest_core as C
from contest_templates_osn_dasar import Inti, angka, daftar, nama_anak, pengecoh_angka

TOPIK = "bilangan"


# --- osn_bil_bagi_rentang: habis dibagi a tetapi tidak habis dibagi b dalam rentang -----------

def _banyak_kelipatan(n: int, a: int) -> int:
    return n // a


def _sampler_bagi_rentang(rng) -> Dict:
    a = rng.choice((3, 4, 5, 6))
    return {"awal": rng.randint(10, 60), "akhir": rng.randint(150, 400), "a": a, "k": rng.choice((2, 3, 4))}


def _inti_bagi_rentang(p: Mapping) -> Inti:
    awal, akhir, a = p["awal"], p["akhir"], p["a"]
    b = a * p["k"]
    kel_a = _banyak_kelipatan(akhir, a) - _banyak_kelipatan(awal - 1, a)
    kel_b = _banyak_kelipatan(akhir, b) - _banyak_kelipatan(awal - 1, b)
    kunci = kel_a - kel_b
    teks = (f"Ada berapa bilangan dari {awal} sampai {akhir} yang habis dibagi {a} "
            f"tetapi tidak habis dibagi {b}?")
    pengecoh = pengecoh_angka([
        (kel_a, f"menghitung semua kelipatan {a}, lupa membuang kelipatan {b}"),
        (_banyak_kelipatan(akhir, a) - _banyak_kelipatan(akhir, b), f"menghitung dari 1, lupa batas awal {awal}"),
        (kunci + 1, "salah menghitung ujung rentang (lebih satu)"),
        (kel_b, f"hanya menghitung kelipatan {b}"),
        (kunci - 1, "salah menghitung ujung rentang (kurang satu)"),
    ])
    langkah = [
        f"Kelipatan {a} dari {awal} sampai {akhir}: {akhir} : {a} = {akhir // a} (dibulatkan ke bawah), "
        f"dikurangi kelipatan {a} di bawah {awal} yaitu {(awal - 1) // a}, jadi {kel_a}.",
        f"Setiap kelipatan {b} juga kelipatan {a}. Kelipatan {b} dalam rentang: {akhir // b} - {(awal - 1) // b} = {kel_b}.",
        f"Yang habis dibagi {a} tetapi tidak habis dibagi {b}: {kel_a} - {kel_b} = {kunci}.",
    ]
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_bagi_rentang(p: Mapping) -> str:
    b = p["a"] * p["k"]
    return str(sum(1 for x in range(p["awal"], p["akhir"] + 1) if x % p["a"] == 0 and x % b != 0))


daftar("bil_bagi_rentang", TOPIK, 1, _sampler_bagi_rentang, _inti_bagi_rentang, _verifikator_bagi_rentang)


# --- osn_bil_fpb_kpk: kantong sama isi (FPB) atau lampu berkedip bersama (KPK) ------------------

def _sampler_fpb_kpk(rng) -> Dict:
    if rng.random() < 0.5:
        while True:
            m, n = rng.sample(range(2, 10), 2)
            if math.gcd(m, n) == 1:
                return {"cerita": "fpb", "nama": rng.randrange(len(C.NAMA_ANAK)), "g": rng.randint(3, 15), "m": m, "n": n}
    while True:
        a, b = sorted(rng.sample(range(4, 31), 2))
        if b % a and a * b // math.gcd(a, b) <= 600:
            return {"cerita": "kpk", "a": a, "b": b}


def _inti_fpb_kpk(p: Mapping) -> Inti:
    if p["cerita"] == "fpb":
        g, m, n = p["g"], p["m"], p["n"]
        x, y = g * m, g * n
        teks = (f"{nama_anak(p)} punya {x} kelereng merah dan {y} kelereng biru. Semua kelereng dimasukkan ke "
                f"beberapa kantong sehingga setiap kantong berisi kelereng merah yang sama banyak dan kelereng biru "
                f"yang sama banyak, tanpa sisa. Paling banyak berapa kantong yang bisa ia pakai?")
        pengecoh = pengecoh_angka([
            (x * y // g, "memakai KPK, padahal yang dicari pembagi bersama terbesar"),
            (m + n, "menghitung isi satu kantong, bukan banyak kantong"),
            (x + y, "menjumlah semua kelereng"),
            (g * 2, "menebak kelipatan FPB"),
            (math.gcd(x, y) // 2 if g % 2 == 0 else g + 1, "salah memilih pembagi bersama"),
        ])
        langkah = [
            f"Banyak kantong harus membagi habis {x} dan {y}.",
            f"{x} = {g} x {m} dan {y} = {g} x {n}; {m} dan {n} tidak punya faktor bersama selain 1.",
            f"FPB({x}, {y}) = {g}, jadi paling banyak {g} kantong.",
        ]
        return Inti(teks, str(g), pengecoh, langkah)
    a, b = p["a"], p["b"]
    kpk = a * b // math.gcd(a, b)
    teks = (f"Lampu merah berkedip setiap {a} detik dan lampu hijau berkedip setiap {b} detik. Keduanya berkedip "
            f"bersamaan tepat saat dinyalakan. Setelah berapa detik keduanya berkedip bersamaan lagi untuk pertama kali?")
    pengecoh = pengecoh_angka([
        (a * b, "langsung mengalikan, padahal ada faktor bersama"),
        (math.gcd(a, b), "memakai FPB, padahal yang dicari kelipatan bersama terkecil"),
        (a + b, "menjumlah kedua waktu"),
        (kpk * 2, "mengambil kelipatan bersama kedua, bukan yang pertama"),
    ])
    langkah = [
        f"Waktu berkedip bersama adalah kelipatan {a} sekaligus kelipatan {b}.",
        f"FPB({a}, {b}) = {math.gcd(a, b)}, jadi KPK = {a} x {b} : {math.gcd(a, b)}.",
        f"KPK({a}, {b}) = {kpk}. Jadi setelah {kpk} detik.",
    ]
    return Inti(teks, str(kpk), pengecoh, langkah)


def _verifikator_fpb_kpk(p: Mapping) -> str:
    if p["cerita"] == "fpb":
        x, y = p["g"] * p["m"], p["g"] * p["n"]
        return str(max(k for k in range(1, min(x, y) + 1) if x % k == 0 and y % k == 0))
    t = 1
    while t % p["a"] or t % p["b"]:
        t += 1
    return str(t)


daftar("bil_fpb_kpk", TOPIK, 2, _sampler_fpb_kpk, _inti_fpb_kpk, _verifikator_fpb_kpk)


# --- osn_bil_satuan_pangkat: angka satuan dari a pangkat n --------------------------------------

def _sampler_satuan_pangkat(rng) -> Dict:
    return {"a": rng.choice((2, 3, 4, 7, 8, 9, 12, 13, 14, 17, 18, 19)), "n": rng.randint(11, 99)}


def _inti_satuan_pangkat(p: Mapping) -> Inti:
    a, n = p["a"], p["n"]
    siklus = []
    nilai = a % 10
    while nilai not in siklus:
        siklus.append(nilai)
        nilai = nilai * (a % 10) % 10
    panjang = len(siklus)
    indeks = (n - 1) % panjang
    kunci = siklus[indeks]
    teks = f"Berapakah angka satuan dari {a} pangkat {n} ({a} dikalikan dengan dirinya sendiri sebanyak {n} kali)?"
    pengecoh = pengecoh_angka([
        (siklus[(indeks + 1) % panjang], "salah menentukan posisi dalam pola (lebih satu)"),
        (siklus[(indeks - 1) % panjang], "salah menentukan posisi dalam pola (kurang satu)"),
        (a % 10, "mengira angka satuannya selalu sama dengan angka satuan bilangan pokok"),
        (a * n % 10, "mengalikan bilangan pokok dengan pangkat"),
        (n % 10, "mengambil angka satuan pangkatnya"),
    ])
    langkah = [
        f"Angka satuan pangkat {a} berulang dengan pola: {', '.join(str(s) for s in siklus)} (panjang {panjang}).",
        f"{n} dibagi {panjang} bersisa {n % panjang}" + (f", artinya posisi terakhir pola." if n % panjang == 0 else "."),
        f"Jadi angka satuannya {kunci}.",
    ]
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_satuan_pangkat(p: Mapping) -> str:
    hasil = 1
    for _ in range(p["n"]):
        hasil = hasil * p["a"] % 10
    return str(hasil)


daftar("bil_satuan_pangkat", TOPIK, 2, _sampler_satuan_pangkat, _inti_satuan_pangkat, _verifikator_satuan_pangkat)


# --- osn_bil_digit_ke: angka ke-n dari 123456789101112... ---------------------------------------

def _angka_ke(n: int) -> "tuple[int, int, int]":
    """(angka ke-n, bilangan yang memuatnya, panjang bilangan) dengan menghitung blok 1, 2, 3 angka."""
    panjang, banyak, mulai = 1, 9, 1
    while n > panjang * banyak:
        n -= panjang * banyak
        panjang, banyak, mulai = panjang + 1, banyak * 10, mulai * 10
    bilangan = mulai + (n - 1) // panjang
    return int(str(bilangan)[(n - 1) % panjang]), bilangan, panjang


def _sampler_digit_ke(rng) -> Dict:
    n = rng.randint(30, 1500)
    if _angka_ke(n)[0] == 0:
        raise C.ParameterTidakSah("angka ke-n bernilai 0")
    return {"n": n}


def _inti_digit_ke(p: Mapping) -> Inti:
    n = p["n"]
    kunci, bilangan, panjang = _angka_ke(n)
    teks = (f"Bilangan asli ditulis berurutan tanpa spasi: 12345678910111213... "
            f"Angka apakah yang berada di urutan ke-{angka(n)}?")
    sebelum = _angka_ke(n - 1)[0]
    sesudah = _angka_ke(n + 1)[0]
    pengecoh = pengecoh_angka([
        (sebelum, "salah hitung posisi (kurang satu)"),
        (sesudah, "salah hitung posisi (lebih satu)"),
        (int(str(bilangan)[0]), "mengambil angka pertama bilangannya"),
        (int(str(bilangan + 1)[(n - 1) % panjang]), "salah menentukan bilangan yang memuat angka itu"),
        (n % 10, "mengambil angka satuan dari nomor urutnya"),
    ])
    langkah = ["Angka 1-9 memakai 9 tempat; 10-99 memakai 90 x 2 = 180 tempat; 100-999 memakai 900 x 3 tempat."]
    if panjang >= 2:
        sisa = n - 9 - (180 if panjang == 3 else 0)
        langkah.append(f"Setelah blok sebelumnya, masih {sisa} tempat lagi di bilangan {panjang} angka.")
    langkah += [
        f"Tempat ke-{angka(n)} jatuh pada bilangan {bilangan}.",
        f"Angka di posisi itu adalah {kunci}.",
    ]
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_digit_ke(p: Mapping) -> str:
    deret, x = "", 1
    while len(deret) < p["n"]:
        deret += str(x)
        x += 1
    return deret[p["n"] - 1]


daftar("bil_digit_ke", TOPIK, 3, _sampler_digit_ke, _inti_digit_ke, _verifikator_digit_ke)


# --- osn_bil_sisa_dua: terkecil dengan dua syarat sisa ------------------------------------------

def _sampler_sisa_dua(rng) -> Dict:
    while True:
        a, b = sorted(rng.sample(range(3, 10), 2))
        if math.gcd(a, b) == 1:
            return {"nama": rng.randrange(len(C.NAMA_ANAK)), "a": a, "b": b,
                    "r1": rng.randrange(1, a), "r2": rng.randrange(1, b)}


def _inti_sisa_dua(p: Mapping) -> Inti:
    a, b, r1, r2 = p["a"], p["b"], p["r1"], p["r2"]
    calon = [r2 + b * k for k in range(a)]
    kunci = next(x for x in calon if x % a == r1)
    teks = (f"{nama_anak(p)} punya sejumlah kue. Jika kue dibagikan {a}-{a}, sisanya {r1}. "
            f"Jika dibagikan {b}-{b}, sisanya {r2}. Paling sedikit berapa kue {nama_anak(p)}?")
    pengecoh = pengecoh_angka([
        (a * b, "mengalikan kedua pembagi"),
        (a * b + r1, "menambah sisa pada KPK"),
        (kunci + a * b, "bukan yang terkecil (berikutnya yang memenuhi)"),
        (r1 + r2, "menjumlah kedua sisa"),
        (a * b - r2, "mengurangi KPK dengan sisa"),
    ])
    langkah = [
        f"Bilangan bersisa {r2} jika dibagi {b}: {', '.join(str(x) for x in calon[:5])}, ...",
        f"Periksa mana yang bersisa {r1} jika dibagi {a}.",
        f"{kunci} : {a} bersisa {r1} dan {kunci} : {b} bersisa {r2}. Jadi paling sedikit {kunci} kue.",
    ]
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_sisa_dua(p: Mapping) -> str:
    x = 1
    while x % p["a"] != p["r1"] or x % p["b"] != p["r2"]:
        x += 1
    return str(x)


daftar("bil_sisa_dua", TOPIK, 3, _sampler_sisa_dua, _inti_sisa_dua, _verifikator_sisa_dua)


# --- osn_bil_banyak_faktor: banyak faktor dari N lewat faktorisasi prima -------------------------

_PRIMA = (2, 3, 5, 7)


def _sampler_banyak_faktor(rng) -> Dict:
    pangkat = [rng.randint(0, 4), rng.randint(0, 3), rng.randint(0, 2), rng.randint(0, 1)]
    n = 1
    for prima, e in zip(_PRIMA, pangkat):
        n *= prima ** e
    if not 12 <= n <= 900 or sum(1 for e in pangkat if e) < 2:
        raise C.ParameterTidakSah("bilangan di luar rentang atau faktor primanya kurang")
    return {"pangkat": pangkat}


def _inti_banyak_faktor(p: Mapping) -> Inti:
    pangkat = p["pangkat"]
    bagian = [(prima, e) for prima, e in zip(_PRIMA, pangkat) if e]
    n = 1
    for prima, e in bagian:
        n *= prima ** e
    kunci = 1
    for _, e in bagian:
        kunci *= e + 1
    tulis = " x ".join(f"{prima}^{e}" if e > 1 else str(prima) for prima, e in bagian)
    teks = f"Berapa banyak faktor (pembagi) dari {n}?"
    pengecoh = pengecoh_angka([
        (kunci - 1, "lupa menghitung 1 atau bilangan itu sendiri"),
        (kunci - 2, "tidak menghitung 1 dan bilangan itu sendiri"),
        (sum(e for _, e in bagian), "menjumlah pangkat faktor prima"),
        (len(bagian), "hanya menghitung faktor prima"),
        (kunci + 1, "salah hitung pasangan faktor"),
    ])
    langkah = [
        f"Faktorisasi prima: {n} = {tulis}.",
        "Setiap faktor memilih pangkat tiap bilangan prima dari 0 sampai pangkatnya.",
        " x ".join(f"({e} + 1)" for _, e in bagian) + f" = {kunci}. Jadi banyak faktornya {kunci}.",
    ]
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_banyak_faktor(p: Mapping) -> str:
    n = 1
    for prima, e in zip(_PRIMA, p["pangkat"]):
        n *= prima ** e
    return str(sum(1 for d in range(1, n + 1) if n % d == 0))


daftar("bil_banyak_faktor", TOPIK, 2, _sampler_banyak_faktor, _inti_banyak_faktor, _verifikator_banyak_faktor)
