"""Template OSN topik Bilangan gelombang 2 (bank `osn`): barisan aritmetika, jumlah deret, huruf berulang,
hari ke-n, kuadrat terkecil, nol di akhir, akar dari luas, banyak angka yang ditulis, deret teleskopik,
operasi baru, dan pola batang korek api.

Celah cakupan terhadap 908 soal OSN-K/OSN-P/kecamatan 2016-2026 (riset 13 Des 2026). Teks buatan Jagomat.
Verifikator menghitung ulang dengan iterasi, enumerasi, atau perhitungan langsung yang berbeda dari rumus inti.
"""
from __future__ import annotations

from fractions import Fraction
from math import isqrt
from typing import Dict, Mapping, Set, Tuple

import contest_core as C
from contest_templates_osn_dasar import Inti, angka, daftar, nama_anak, pengecoh_angka

TOPIK = "bilangan"
HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")


# --- osn_bil_suku_ke: suku ke-n barisan aritmetika (dari dua suku diketahui) ---------------------

def _sampler_suku_ke(rng) -> Dict:
    p, q = sorted(rng.sample(range(2, 15), 2))
    return {"a": rng.randint(1, 30), "d": rng.randint(2, 12), "p": p, "q": q, "n": rng.randint(20, 120)}


def _inti_suku_ke(p: Mapping) -> Inti:
    a, d, sp, sq, n = p["a"], p["d"], p["p"], p["q"], p["n"]
    up, uq, un = a + (sp - 1) * d, a + (sq - 1) * d, a + (n - 1) * d
    teks = (f"Pada sebuah barisan aritmetika, suku ke-{sp} adalah {up} dan suku ke-{sq} adalah {uq}. "
            f"Berapakah suku ke-{n}?")
    pengecoh = pengecoh_angka([
        (a + n * d, "memakai n x beda, bukan (n - 1) x beda"),
        (n * d, "lupa suku pertama"),
        (un - d, "salah satu suku"),
        (up + (n - sp) * (uq - up), "menganggap beda = selisih kedua suku tanpa membagi jarak"),
        (un + a, "menambah suku pertama dua kali"),
    ])
    langkah = [
        f"Beda = ({uq} - {up}) : ({sq} - {sp}) = {d}.",
        f"Suku pertama = {up} - ({sp} - 1) x {d} = {a}.",
        f"Suku ke-{n} = {a} + ({n} - 1) x {d} = {un}.",
    ]
    return Inti(teks, str(un), pengecoh, langkah)


def _verifikator_suku_ke(p: Mapping) -> str:
    suku = [p["a"]]
    while len(suku) < p["n"]:
        suku.append(suku[-1] + p["d"])
    return str(suku[p["n"] - 1])


daftar("bil_suku_ke", TOPIK, 2, _sampler_suku_ke, _inti_suku_ke, _verifikator_suku_ke)


# --- osn_bil_jumlah_deret: jumlah barisan aritmetika dari suku pertama sampai suku terakhir --------

def _sampler_jumlah_deret(rng) -> Dict:
    return {"a": rng.randint(1, 20), "d": rng.randint(1, 7), "n": rng.randint(10, 60)}


def _inti_jumlah_deret(p: Mapping) -> Inti:
    a, d, n = p["a"], p["d"], p["n"]
    akhir = a + (n - 1) * d
    jumlah = n * (a + akhir) // 2
    teks = (f"Berapakah hasil {a} + {a + d} + {a + 2 * d} + {a + 3 * d} + ... + {akhir}?")
    pengecoh = pengecoh_angka([
        ((n - 1) * (a + akhir) // 2, "salah menghitung banyak suku (kurang satu)"),
        ((n + 1) * (a + akhir) // 2, "salah menghitung banyak suku (lebih satu)"),
        (n * (a + akhir), "lupa membagi dua"),
        (akhir * (akhir + 1) // 2, "menjumlah semua bilangan 1 sampai suku terakhir"),
        (jumlah + akhir, "menambah suku terakhir dua kali"),
    ])
    langkah = [
        f"Banyak suku = ({akhir} - {a}) : {d} + 1 = {n}.",
        f"Pasangkan suku pertama dan terakhir: {a} + {akhir} = {a + akhir}.",
        f"Jumlah = {n} x {a + akhir} : 2 = {jumlah}.",
    ]
    return Inti(teks, str(jumlah), pengecoh, langkah)


def _verifikator_jumlah_deret(p: Mapping) -> str:
    akhir = p["a"] + (p["n"] - 1) * p["d"]
    return str(sum(range(p["a"], akhir + 1, p["d"])))


daftar("bil_jumlah_deret", TOPIK, 1, _sampler_jumlah_deret, _inti_jumlah_deret, _verifikator_jumlah_deret)


# --- osn_bil_huruf_ke: huruf ke-n dari kata yang ditulis berulang ---------------------------------

_KATA = ("JAGOMAT", "MATEMATIKA", "OLIMPIADE", "INDONESIA", "BELAJAR", "CERDAS", "SEKOLAH", "JUARA")


def _sampler_huruf_ke(rng) -> Dict:
    return {"kata": rng.randrange(len(_KATA)), "n": rng.randint(50, 2026)}


def _inti_huruf_ke(p: Mapping) -> Inti:
    kata, n = _KATA[p["kata"]], p["n"]
    panjang = len(kata)
    sisa = n % panjang
    huruf = kata[sisa - 1]
    teks = (f"Kata {kata} ditulis berulang-ulang tanpa spasi: {kata}{kata}{kata}... "
            f"Huruf apakah yang berada pada urutan ke-{angka(n)}?")
    posisi_salah = (sisa % panjang)
    pengecoh = [
        C.Pengecoh(kata[posisi_salah], "salah menentukan posisi dari sisa (kelebihan satu)"),
        C.Pengecoh(kata[(sisa - 2) % panjang], "salah menentukan posisi dari sisa (kurang satu)"),
        C.Pengecoh(kata[-1], "menganggap sisa 0 berarti huruf terakhir padahal tidak"),
        C.Pengecoh(kata[0], "menganggap selalu kembali ke huruf pertama"),
        C.Pengecoh(kata[(n // panjang) % panjang], "memakai hasil bagi, bukan sisa"),
    ]
    langkah = [
        f"Pola berulang setiap {panjang} huruf.",
        f"{angka(n)} : {panjang} = {n // panjang} sisa {sisa}.",
        (f"Sisa {sisa} berarti huruf ke-{sisa} dari {kata}, yaitu {huruf}." if sisa
         else f"Sisa 0 berarti huruf terakhir dari {kata}, yaitu {huruf}."),
    ]
    return Inti(teks, huruf, pengecoh, langkah)


def _verifikator_huruf_ke(p: Mapping) -> str:
    kata = _KATA[p["kata"]]
    teks = kata * (p["n"] // len(kata) + 2)
    return teks[p["n"] - 1]


daftar("bil_huruf_ke", TOPIK, 1, _sampler_huruf_ke, _inti_huruf_ke, _verifikator_huruf_ke, isian=False)


# --- osn_bil_hari_ke: hari apa n hari lagi ---------------------------------------------------------

def _sampler_hari_ke(rng) -> Dict:
    return {"hari": rng.randrange(7), "n": rng.randint(30, 1000), "arah": rng.randrange(2)}


def _inti_hari_ke(p: Mapping) -> Inti:
    awal, n, maju = p["hari"], p["n"], p["arah"] == 0
    geser = n % 7
    akhir = (awal + geser) % 7 if maju else (awal - geser) % 7
    kata = f"{n} hari lagi" if maju else f"{n} hari yang lalu"
    teks = f"Hari ini hari {HARI[awal]}. Hari apakah {kata}?"
    salah = (awal - geser) % 7 if maju else (awal + geser) % 7
    pengecoh = [
        C.Pengecoh(HARI[salah], "menghitung ke arah yang salah"),
        C.Pengecoh(HARI[(akhir + 1) % 7], "kelebihan satu hari"),
        C.Pengecoh(HARI[(akhir - 1) % 7], "kurang satu hari"),
        C.Pengecoh(HARI[(awal + n // 7) % 7], "memakai hasil bagi, bukan sisa"),
        C.Pengecoh(HARI[awal], "menganggap kembali ke hari yang sama"),
    ]
    langkah = [f"Satu minggu = 7 hari, jadi hari berulang setiap 7 hari.",
               f"{n} : 7 = {n // 7} sisa {geser}.",
               f"{'Maju' if maju else 'Mundur'} {geser} hari dari {HARI[awal]} adalah {HARI[akhir]}."]
    return Inti(teks, HARI[akhir], pengecoh, langkah)


def _verifikator_hari_ke(p: Mapping) -> str:
    hari = p["hari"]
    for _ in range(p["n"]):
        hari = (hari + (1 if p["arah"] == 0 else -1)) % 7
    return HARI[hari]


daftar("bil_hari_ke", TOPIK, 1, _sampler_hari_ke, _inti_hari_ke, _verifikator_hari_ke, isian=False)


# --- osn_bil_kuadrat_terkecil: pengali terkecil agar hasil kali bilangan kuadrat ------------------

def _sampler_kuadrat_terkecil(rng) -> Dict:
    prima = rng.sample((2, 3, 5, 7, 11), 3)
    pangkat = [rng.randint(1, 4) for _ in prima]
    if all(e % 2 == 0 for e in pangkat):
        raise C.ParameterTidakSah("bilangan sudah kuadrat")
    n = 1
    for b, e in zip(prima, pangkat):
        n *= b ** e
    if n > 200000:
        raise C.ParameterTidakSah("terlalu besar")
    return {"prima": prima, "pangkat": pangkat}


def _inti_kuadrat_terkecil(p: Mapping) -> Inti:
    n, k = 1, 1
    faktor = []
    for b, e in zip(p["prima"], p["pangkat"]):
        n *= b ** e
        faktor.append(f"{b}^{e}" if e > 1 else str(b))
        if e % 2:
            k *= b
    teks = (f"Bilangan asli terkecil k membuat {angka(n)} x k menjadi bilangan kuadrat (hasil kali suatu bilangan "
            f"dengan dirinya sendiri). Berapakah k?")
    pengecoh = pengecoh_angka([
        (n, "mengalikan dengan bilangan itu sendiri"),
        (min(p["prima"]), "hanya memakai faktor prima terkecil"),
        (k * min(p["prima"]), "menambah faktor yang tidak perlu"),
        (2, "menganggap dikali 2 selalu cukup"),
        (max(p["prima"]), "hanya memakai faktor prima terbesar"),
    ])
    langkah = [
        f"Faktorisasi prima: {angka(n)} = {' x '.join(faktor)}.",
        "Bilangan kuadrat punya pangkat genap pada setiap faktor primanya.",
        f"Faktor berpangkat ganjil harus dikali sekali lagi: k = {k}.",
    ]
    return Inti(teks, str(k), pengecoh, langkah)


def _verifikator_kuadrat_terkecil(p: Mapping) -> str:
    n = 1
    for b, e in zip(p["prima"], p["pangkat"]):
        n *= b ** e
    for k in range(1, 10 ** 6):
        if isqrt(n * k) ** 2 == n * k:
            return str(k)
    raise AssertionError("tidak ditemukan")


daftar("bil_kuadrat_terkecil", TOPIK, 3, _sampler_kuadrat_terkecil, _inti_kuadrat_terkecil, _verifikator_kuadrat_terkecil)


# --- osn_bil_nol_akhir: banyak angka 0 di akhir hasil kali berpangkat -----------------------------

def _sampler_nol_akhir(rng) -> Dict:
    return {"a": rng.randint(2, 20), "b": rng.randint(2, 20), "c": rng.choice((3, 7, 9, 11, 13))}


def _inti_nol_akhir(p: Mapping) -> Inti:
    a, b, c = p["a"], p["b"], p["c"]
    nol = min(a, b)
    teks = f"Ada berapa angka 0 berurutan di ujung kanan hasil 2^{a} x 5^{b} x {c}?"
    pengecoh = pengecoh_angka([
        (max(a, b), "memakai pangkat terbesar"),
        (a + b, "menjumlah pangkat 2 dan 5"),
        (nol + 1, "menganggap faktor lain menambah satu nol"),
        (b, "hanya melihat pangkat 5") if a < b else (a, "hanya melihat pangkat 2"),
        (abs(a - b) if a != b else nol + 2, "mengurangkan pangkat"),
    ])
    langkah = [
        "Setiap pasangan 2 x 5 = 10 menghasilkan satu angka 0 di akhir.",
        f"Ada {a} faktor 2 dan {b} faktor 5, jadi pasangan 2 x 5 sebanyak {nol}.",
        f"Faktor {c} tidak mengandung 2 atau 5, jadi banyak angka 0 di akhir = {nol}.",
    ]
    return Inti(teks, str(nol), pengecoh, langkah)


def _verifikator_nol_akhir(p: Mapping) -> str:
    teks = str(2 ** p["a"] * 5 ** p["b"] * p["c"])
    return str(len(teks) - len(teks.rstrip("0")))


daftar("bil_nol_akhir", TOPIK, 2, _sampler_nol_akhir, _inti_nol_akhir, _verifikator_nol_akhir)


# --- osn_bil_akar_luas: sisi dari luas persegi, lalu keliling --------------------------------------

def _sampler_akar_luas(rng) -> Dict:
    return {"s": rng.randint(11, 99), "tanya": rng.randrange(2)}


def _inti_akar_luas(p: Mapping) -> Inti:
    s = p["s"]
    luas = s * s
    hasil = 4 * s if p["tanya"] else s
    tanya = "keliling kebun itu (dalam meter)" if p["tanya"] else "panjang sisi kebun itu (dalam meter)"
    teks = f"Sebuah kebun berbentuk persegi luasnya {angka(luas)} meter persegi. Berapakah {tanya}?"
    pengecoh = pengecoh_angka([
        (luas // 4 if luas % 4 == 0 else luas // 2, "membagi luas dengan 4"),
        (luas // 2, "membagi luas dengan 2"),
        (s if p["tanya"] else 4 * s, "menjawab besaran yang lain"),
        (hasil + (4 if p["tanya"] else 1), "salah menarik akar"),
        (hasil - (4 if p["tanya"] else 1), "salah menarik akar"),
    ])
    langkah = [f"Sisi x sisi = {angka(luas)}, jadi sisi = {s} m karena {s} x {s} = {angka(luas)}."]
    langkah.append(f"Keliling = 4 x {s} = {4 * s} m." if p["tanya"] else f"Panjang sisi = {s} m.")
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_akar_luas(p: Mapping) -> str:
    luas = p["s"] * p["s"]
    sisi = next(x for x in range(1, luas + 1) if x * x == luas)
    return str(4 * sisi if p["tanya"] else sisi)


daftar("bil_akar_luas", TOPIK, 1, _sampler_akar_luas, _inti_akar_luas, _verifikator_akar_luas)


# --- osn_bil_hitung_angka: banyak angka tertentu yang ditulis dari 1 sampai n ---------------------

def _sampler_hitung_angka(rng) -> Dict:
    return {"angka": rng.randint(1, 9), "n": rng.randint(30, 400)}


def _hitung_per_tempat(digit: int, n: int) -> Tuple[int, ...]:
    hasil = []
    tempat = 1
    while tempat <= n:
        tinggi, sekarang, rendah = n // (tempat * 10), (n // tempat) % 10, n % tempat
        jumlah = tinggi * tempat
        if sekarang > digit:
            jumlah += tempat
        elif sekarang == digit:
            jumlah += rendah + 1
        hasil.append(jumlah)
        tempat *= 10
    return tuple(hasil)


def _inti_hitung_angka(p: Mapping) -> Inti:
    d, n = p["angka"], p["n"]
    per = _hitung_per_tempat(d, n)
    total = sum(per)
    nama = nama_anak({"nama": n})
    teks = (f"{nama} menulis semua bilangan dari 1 sampai {n}. Berapa kali {nama} menulis angka {d}?")
    nama_tempat = ("satuan", "puluhan", "ratusan")
    pengecoh = pengecoh_angka([
        (per[0], "hanya menghitung di tempat satuan"),
        (n // 10, "hanya menghitung bilangan yang berakhiran angka itu"),
        (total - per[-1] if len(per) > 1 else total + 1, "lupa satu tempat nilai"),
        (total + 1, "kelebihan satu"),
        (n // 10 + 10, "menganggap tiap puluhan menyumbang tetap"),
    ])
    langkah = [f"Hitung per tempat nilai: " + ", ".join(f"{nama_tempat[i]} {per[i]} kali" for i in range(len(per))) + ".",
               f"Jumlah = {' + '.join(str(x) for x in per)} = {total}."]
    return Inti(teks, str(total), pengecoh, langkah)


def _verifikator_hitung_angka(p: Mapping) -> str:
    return str("".join(str(i) for i in range(1, p["n"] + 1)).count(str(p["angka"])))


daftar("bil_hitung_angka", TOPIK, 2, _sampler_hitung_angka, _inti_hitung_angka, _verifikator_hitung_angka)


# --- osn_bil_teleskop: 1/(1x2) + 1/(2x3) + ... = p/q, tanya p + q ---------------------------------

def _sampler_teleskop(rng) -> Dict:
    return {"k": rng.randint(1, 3), "n": rng.randint(5, 60)}


def _inti_teleskop(p: Mapping) -> Inti:
    k, n = p["k"], p["n"]
    awal = 1
    akhir = awal + (n - 1) * k
    hasil = (Fraction(1, awal) - Fraction(1, akhir + k)) / k * k
    suku = [f"{k}/({awal + i * k} x {awal + (i + 1) * k})" for i in range(2)]
    teks = (f"Hasil {suku[0]} + {suku[1]} + ... + {k}/({akhir} x {akhir + k}) dapat ditulis sebagai pecahan paling "
            f"sederhana a/b. Berapakah a + b?")
    jawab = hasil.numerator + hasil.denominator
    pengecoh = pengecoh_angka([
        (2 * n + 1, "salah menyederhanakan"),
        (akhir + k + 1, "menjumlah penyebut suku terakhir saja"),
        (jawab + k, "salah satu suku"),
        (n + akhir, "salah mencoret suku"),
        (jawab - 1, "salah hitung"),
    ])
    langkah = [
        f"Setiap suku {k}/(m x (m + {k})) = 1/m - 1/(m + {k}).",
        f"Jumlahnya saling mencoret: 1/1 - 1/{akhir + k} = {hasil.numerator}/{hasil.denominator}.",
        f"a + b = {hasil.numerator} + {hasil.denominator} = {jawab}.",
    ]
    return Inti(teks, str(jawab), pengecoh, langkah)


def _verifikator_teleskop(p: Mapping) -> str:
    k, n = p["k"], p["n"]
    total = sum(Fraction(k, (1 + i * k) * (1 + (i + 1) * k)) for i in range(n))
    return str(total.numerator + total.denominator)


daftar("bil_teleskop", TOPIK, 3, _sampler_teleskop, _inti_teleskop, _verifikator_teleskop)


# --- osn_bil_operasi_baru: operasi didefinisikan, dikerjakan bertingkat ---------------------------

_OPERASI = (("a x b + a - b", lambda a, b: a * b + a - b), ("2 x a + 3 x b", lambda a, b: 2 * a + 3 * b),
            ("a x a - b", lambda a, b: a * a - b), ("(a + b) x (a - b)", lambda a, b: (a + b) * (a - b)),
            ("a x b - a - b", lambda a, b: a * b - a - b))


def _sampler_operasi_baru(rng) -> Dict:
    i = rng.randrange(len(_OPERASI))
    x, y, z = rng.randint(2, 9), rng.randint(1, 8), rng.randint(1, 6)
    f = _OPERASI[i][1]
    dalam = f(x, y)
    if dalam <= 0 or f(dalam, z) <= 0 or f(dalam, z) > 20000:
        raise C.ParameterTidakSah("hasil harus positif dan wajar")
    return {"op": i, "x": x, "y": y, "z": z}


def _inti_operasi_baru(p: Mapping) -> Inti:
    rumus, f = _OPERASI[p["op"]]
    x, y, z = p["x"], p["y"], p["z"]
    dalam = f(x, y)
    hasil = f(dalam, z)
    teks = f"Operasi * didefinisikan a * b = {rumus}. Berapakah ({x} * {y}) * {z}?"
    pengecoh = pengecoh_angka([
        (f(x, f(y, z)) if f(y, z) > 0 else hasil + 3, "mengerjakan dari kanan"),
        (dalam, "berhenti di tanda kurung"),
        (f(z, dalam), "menukar urutan a dan b"),
        (hasil + 1, "salah hitung"),
        (dalam * z, "mengalikan biasa"),
    ])
    langkah = [f"Kerjakan dalam kurung dulu: {x} * {y} = {dalam}.", f"Lalu {dalam} * {z} = {hasil}."]
    return Inti(teks, str(hasil), pengecoh, langkah)


# Bentuk setara yang ditulis berbeda (cara hitung kedua), urut sama dengan _OPERASI.
_OPERASI_SETARA = (lambda a, b: a * (b + 1) - b, lambda a, b: a + a + b + b + b, lambda a, b: a ** 2 - b,
                   lambda a, b: a * a - b * b, lambda a, b: (a - 1) * (b - 1) - 1)


def _verifikator_operasi_baru(p: Mapping) -> str:
    f = _OPERASI_SETARA[p["op"]]
    return str(f(f(p["x"], p["y"]), p["z"]))


daftar("bil_operasi_baru", TOPIK, 1, _sampler_operasi_baru, _inti_operasi_baru, _verifikator_operasi_baru)


# --- osn_bil_korek_api: pola persegi/segitiga dari batang korek api -------------------------------

_POLA = (("persegi", "berjajar dalam satu baris", 3, 1), ("segitiga", "berjajar bergantian naik-turun", 2, 1),
         ("persegi", "membentuk dua baris (tangga 2 x n)", 5, 2))


def _sampler_korek_api(rng) -> Dict:
    return {"pola": rng.randrange(len(_POLA)), "n": rng.randint(5, 60), "tanya": rng.randrange(2)}


def _inti_korek_api(p: Mapping) -> Inti:
    bangun, susun, m, c = _POLA[p["pola"]]
    n = p["n"]
    batang = m * n + c
    if p["pola"] == 2:
        teks_n = f"persegi kecil sebanyak 2 baris dan {n} kolom"
    else:
        teks_n = f"{n} {bangun}"
    if p["tanya"]:
        teks = (f"Batang korek api disusun membentuk {bangun} {susun} (sisi yang berimpit memakai satu batang). "
                f"Ada {batang} batang korek api yang dipakai seluruhnya. Berapa {'kolom' if p['pola'] == 2 else bangun} "
                f"yang terbentuk?")
        kunci = n
    else:
        teks = (f"Batang korek api disusun membentuk {bangun} {susun} (sisi yang berimpit memakai satu batang). "
                f"Berapa batang korek api yang diperlukan untuk {teks_n}?")
        kunci = batang
    sisi = 4 if bangun == "persegi" else 3
    pengecoh = pengecoh_angka([
        ((sisi * n * (2 if p["pola"] == 2 else 1)) if not p["tanya"] else batang // sisi, "tidak memperhitungkan sisi berimpit"),
        (m * n if not p["tanya"] else (batang - c) // m + 1, "lupa batang awal"),
        (m * (n + 1) + c if not p["tanya"] else n + 1, "kelebihan satu bangun"),
        (kunci + 1, "salah hitung"),
        (kunci - 1, "salah hitung"),
    ])
    langkah = [f"Bangun pertama memerlukan {m + c} batang; setiap tambahan {'kolom' if p['pola'] == 2 else bangun} "
               f"menambah {m} batang.",
               f"Banyak batang = {m} x n + {c}."]
    langkah.append(f"Untuk n = {n}: {m} x {n} + {c} = {batang}." if not p["tanya"]
                   else f"{m} x n + {c} = {batang}, jadi n = ({batang} - {c}) : {m} = {n}.")
    return Inti(teks, str(kunci), pengecoh, langkah)


def _ruas(p: Mapping, n: int) -> Set[Tuple]:
    ruas: Set[Tuple] = set()
    if p["pola"] == 0:
        for i in range(n):
            ruas |= {((i, 0), (i + 1, 0)), ((i, 1), (i + 1, 1)), ((i, 0), (i, 1)), ((i + 1, 0), (i + 1, 1))}
    elif p["pola"] == 1:
        for i in range(n):
            a, b, c = (i, i % 2), (i + 1, (i + 1) % 2), (i + 2, i % 2)
            ruas |= {tuple(sorted((a, b))), tuple(sorted((b, c))), tuple(sorted((a, c)))}
    else:
        for i in range(n):
            for j in range(2):
                ruas |= {((i, j), (i + 1, j)), ((i, j + 1), (i + 1, j + 1)), ((i, j), (i, j + 1)),
                         ((i + 1, j), (i + 1, j + 1))}
    return ruas


def _verifikator_korek_api(p: Mapping) -> str:
    if not p["tanya"]:
        return str(len(_ruas(p, p["n"])))
    target = len(_ruas(p, p["n"]))
    for n in range(1, 500):
        if len(_ruas(p, n)) == target:
            return str(n)
    raise AssertionError("tidak ditemukan")


daftar("bil_korek_api", TOPIK, 2, _sampler_korek_api, _inti_korek_api, _verifikator_korek_api)


# --- osn_bil_barisan_kali: barisan geometri (dikali bilangan tetap) --------------------------------

def _sampler_barisan_kali(rng) -> Dict:
    r = rng.randint(2, 4)
    a = rng.randint(1, 9)
    n = rng.randint(5, 8)
    if a * r ** (n - 1) > 9999:
        raise C.ParameterTidakSah("terlalu besar")
    return {"a": a, "r": r, "n": n, "nama": rng.randrange(len(C.NAMA_ANAK))}


def _inti_barisan_kali(p: Mapping) -> Inti:
    a, r, n = p["a"], p["r"], p["n"]
    suku = [a * r ** i for i in range(n)]
    teks = (f"Barisan bilangan {', '.join(str(x) for x in suku[:4])}, ... setiap sukunya diperoleh dari suku "
            f"sebelumnya dikali bilangan yang sama. Berapakah suku ke-{n}?")
    beda = suku[3] - suku[2]
    pengecoh = pengecoh_angka([(suku[3] + beda * (n - 4), "menganggap barisan ditambah bilangan tetap"),
                               (suku[-2], f"menjawab suku ke-{n - 1}"), (a * r * n, "mengalikan rasio dengan n"),
                               (suku[-1] * r, f"menjawab suku ke-{n + 1}"), (suku[-1] + a, "salah hitung")])
    langkah = [f"Pengalinya {suku[1]} : {suku[0]} = {r}.",
               "Lanjutkan: " + ", ".join(str(x) for x in suku) + ".", f"Suku ke-{n} = {suku[-1]}."]
    return Inti(teks, str(suku[-1]), pengecoh, langkah)


def _verifikator_barisan_kali(p: Mapping) -> str:
    x = p["a"]
    for _ in range(p["n"] - 1):
        x = x + x * (p["r"] - 1)
    return str(x)


daftar("bil_barisan_kali", TOPIK, 1, _sampler_barisan_kali, _inti_barisan_kali, _verifikator_barisan_kali)
