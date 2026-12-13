"""Template SASMO Aritmetika & Bilangan (id `sasmo_p<kelas>_<nama>`): keterbagian, kelipatan, digit terakhir, teleskopik.

Bagian b (barisan, hitung trik, digit halaman) ada di `contest_templates_sasmo_aritmetika_b`.

Setiap keluarga punya verifikator independen (enumerasi angka/bilangan), bukan rumus `bangun`.
"""
from __future__ import annotations

import math
from fractions import Fraction
from typing import Dict, Mapping

import contest_core as C
import contest_sasmo_dasar as D

TOPIK = "aritmetika"
KOTAK = "□"


# --- digit_hilang: satu angka tersembunyi agar habis dibagi (PG) ----------------------------
# P3: habis dibagi 9, angka tunggal. P4: habis dibagi 3, angka terbesar. P5: habis dibagi 6 (satuan genap),
# angka terbesar. P6: habis dibagi 45 (satuan 5), angka tunggal.

_DIGIT_ATURAN = {3: (9, 4, "tunggal"), 4: (3, 4, "terbesar"), 5: (6, 5, "terbesar"), 6: (45, 5, "tunggal")}


def _bilangan(p: Mapping, d: int) -> int:
    angka = list(p["angka"])
    angka[p["posisi"]] = d
    return int("".join(map(str, angka)))


def _cocok(p: Mapping) -> list:
    return [d for d in range(10) if _bilangan(p, d) % p["pembagi"] == 0]


def _sampler_digit_hilang(rng, kelas: int) -> Dict:
    pembagi, panjang, tanya = _DIGIT_ATURAN[kelas]
    angka = [rng.randint(1, 9)] + [rng.randint(0, 9) for _ in range(panjang - 1)]
    if pembagi == 6:
        angka[-1] = rng.choice((0, 2, 4, 6, 8))
    if pembagi == 45:
        angka[-1] = 5
    posisi = rng.randint(1, panjang - 2)
    angka[posisi] = 0
    p = {"kelas": kelas, "angka": angka, "posisi": posisi, "pembagi": pembagi, "tanya": tanya}
    cocok = _cocok(p)
    if not cocok or (tanya == "tunggal" and len(cocok) != 1) or (tanya == "terbesar" and len(cocok) < 2):
        raise C.ParameterTidakSah("banyak angka cocok tidak sesuai jenis pertanyaan")
    return p


def _tampil(p: Mapping) -> str:
    return "".join(KOTAK if i == p["posisi"] else str(a) for i, a in enumerate(p["angka"]))


def _bangun_digit_hilang(p: Mapping) -> C.SoalLomba:
    pembagi = p["pembagi"]
    cocok = [d for d in range(10) if _bilangan(p, d) % pembagi == 0]
    kunci_d = cocok[0] if p["tanya"] == "tunggal" else max(cocok)
    jumlah_lain = sum(a for i, a in enumerate(p["angka"]) if i != p["posisi"])
    syarat = {9: "habis dibagi 9", 3: "habis dibagi 3", 6: "habis dibagi 6", 45: "habis dibagi 45"}[pembagi]
    tanya = ("Angka berapa yang mengisi kotak?" if p["tanya"] == "tunggal"
             else "Berapa angka terbesar yang bisa mengisi kotak?")
    teks = f"Kotak pada bilangan {_tampil(p)} diganti satu angka (0 sampai 9) sehingga bilangannya {syarat}. {tanya}"
    sisa9 = [d for d in range(10) if (jumlah_lain + d) % 9 == 0]
    kandidat = [
        C.Pengecoh(str(min(cocok)), "memilih angka terkecil yang cocok, padahal ditanya yang terbesar"),
        C.Pengecoh(str((9 - jumlah_lain % 9) % 9 if pembagi != 9 else (3 - jumlah_lain % 3) % 3),
                   "memakai aturan keterbagian yang salah (9 tertukar dengan 3)"),
        C.Pengecoh(str(9 - kunci_d), "mengurangkan dari 9 dengan cara yang keliru"),
        C.Pengecoh(str(jumlah_lain % 10), "menuliskan angka satuan dari jumlah angka lain"),
        C.Pengecoh(str((kunci_d + 3) % 10), "salah menjumlah angka-angka bilangan"),
        C.Pengecoh(str((kunci_d + 1) % 10), "salah hitung satu"),
        C.Pengecoh(str((kunci_d + 6) % 10), "salah menjumlah angka-angka bilangan"),
    ]
    if sisa9 and pembagi in (3, 6):
        kandidat.insert(0, C.Pengecoh(str(sisa9[0]), "membuat jumlah angka habis dibagi 9, padahal cukup 3"))
    if pembagi == 6:
        kandidat.insert(0, C.Pengecoh(str(max(d for d in range(10) if (jumlah_lain + d) % 3 == 0)),
                                      "hanya mengecek habis dibagi 3, lupa syarat genap") )
    pengecoh = D.ambil_pengecoh(str(kunci_d), kandidat)
    langkah = [f"Jumlah angka yang terlihat: {jumlah_lain}."]
    if pembagi == 45:
        langkah.append("45 = 5 × 9. Satuannya 5, jadi sudah habis dibagi 5; tinggal syarat habis dibagi 9.")
    if pembagi == 6:
        langkah.append("6 = 2 × 3. Satuannya genap, jadi sudah habis dibagi 2; tinggal syarat habis dibagi 3.")
    dasar = 3 if pembagi in (3, 6) else 9
    langkah.append(f"Habis dibagi {dasar} berarti jumlah semua angka harus kelipatan {dasar}.")
    langkah.append("Angka yang cocok: " + ", ".join(map(str, cocok)) + ".")
    langkah.append(f"Jawabannya {kunci_d}: bilangannya {_bilangan(p, kunci_d)}.")
    return D.soal("digit_hilang", p, TOPIK, C.JENIS_PG, 2, teks, str(kunci_d), pengecoh, langkah)


def _verifikator_digit_hilang(p: Mapping) -> str:
    cocok = []
    for d in range(10):
        n = _bilangan(p, d)
        if n - (n // p["pembagi"]) * p["pembagi"] == 0:
            cocok.append(d)
    if p["tanya"] == "tunggal":
        if len(cocok) != 1:
            raise ValueError(f"angka cocok tidak tunggal: {cocok}")
        return str(cocok[0])
    return str(sorted(cocok)[-1])


# --- kelipatan_hitung: banyak bilangan dari a sampai b (termasuk a dan b) yang habis dibagi (PG) ---
# P2-P4: habis dibagi m. P5: habis dibagi m atau n. P6: habis dibagi m, tetapi tidak habis dibagi n.

_KELIPATAN_TINGKAT = {2: 2, 3: 1, 4: 1, 5: 1, 6: 1}
_KELIPATAN_A_MAKS = 50
_KELIPATAN_KUNCI_MIN = 2
# kelas: (mode, rentang m/n, rentang batas atas b)
_KELIPATAN_ATURAN = {
    2: ("m", (2, 5), (51, 100)),
    3: ("m", (2, 9), (60, 200)),
    4: ("m", (3, 12), (100, 500)),
    5: ("atau", (3, 12), (100, 500)),
    6: ("bukan", (2, 9), (100, 500)),
}


def _sampler_kelipatan_hitung(rng, kelas: int) -> Dict:
    mode, (lo, hi), (b_lo, b_hi) = _KELIPATAN_ATURAN[kelas]
    p = {"kelas": kelas, "mode": mode, "a": rng.randint(1, _KELIPATAN_A_MAKS),
         "b": rng.randint(b_lo, b_hi), "m": rng.randint(lo, hi)}
    if mode != "m":
        p["n"] = rng.randint(lo, hi)
        if p["n"] == p["m"]:
            raise C.ParameterTidakSah("m dan n sama")
    return p


def _dalam_rentang(p: Mapping, pembagi: int) -> int:
    """Banyak kelipatan `pembagi` dari a sampai b, lewat selisih dua hitungan dari 1."""
    return p["b"] // pembagi - (p["a"] - 1) // pembagi


def _kpk(p: Mapping) -> int:
    return p["m"] * p["n"] // math.gcd(p["m"], p["n"])


def _bagian_kelipatan(p: Mapping) -> Dict[str, int]:
    bagian = {"m": _dalam_rentang(p, p["m"])}
    if p["mode"] != "m":
        bagian.update(n=_dalam_rentang(p, p["n"]), kpk=_dalam_rentang(p, _kpk(p)))
    return bagian


def _kunci_kelipatan(p: Mapping, bagian: Mapping) -> int:
    if p["mode"] == "m":
        return bagian["m"]
    if p["mode"] == "atau":
        return bagian["m"] + bagian["n"] - bagian["kpk"]
    return bagian["m"] - bagian["kpk"]


def _lolos_kelipatan(p: Mapping, x: int) -> bool:
    habis_m = x % p["m"] == 0
    if p["mode"] == "m":
        return habis_m
    habis_n = x % p["n"] == 0
    if p["mode"] == "atau":
        return habis_m or habis_n
    return habis_m and not habis_n


def _verifikator_kelipatan_hitung(p: Mapping) -> str:
    return str(sum(1 for x in range(p["a"], p["b"] + 1) if _lolos_kelipatan(p, x)))


def _teks_kelipatan(p: Mapping) -> str:
    rentang = f"dari {p['a']} sampai {p['b']} (termasuk {p['a']} dan {p['b']})"
    if p["mode"] == "m":
        syarat = f"habis dibagi {p['m']}"
    elif p["mode"] == "atau":
        syarat = f"habis dibagi {p['m']} atau habis dibagi {p['n']}"
    else:
        syarat = f"habis dibagi {p['m']}, tetapi tidak habis dibagi {p['n']}"
    return f"Berapa banyak bilangan {rentang} yang {syarat}?"


def _kandidat_kelipatan(p: Mapping, kunci: int, bagian: Mapping) -> list:
    a, b, m = p["a"], p["b"], p["m"]
    if p["mode"] == "m":
        return [
            C.Pengecoh(str(b // m), "lupa mengurangi kelipatan sebelum a"),
            C.Pengecoh(str((b - a) // m), "salah batas: a dan b tidak ikut dihitung"),
            C.Pengecoh(str((b - a + 1) // m), "membagi banyaknya bilangan, bukan kelipatannya"),
            C.Pengecoh(str(kunci + m), "satu kelipatan terlewat"),
            C.Pengecoh(str(kunci + 1), "menghitung satu bilangan lebih"),
            C.Pengecoh(str(kunci - 1), "kurang satu kelipatan"),
        ]
    cm, cn, cl = bagian["m"], bagian["n"], bagian["kpk"]
    if p["mode"] == "atau":
        return [
            C.Pengecoh(str(cm + cn), "lupa mengurangi kelipatan yang dihitung dua kali"),
            C.Pengecoh(str(cm), "hanya memperhitungkan kelipatan m"),
            C.Pengecoh(str(cn), "hanya memperhitungkan kelipatan n"),
            C.Pengecoh(str(cm + cn - 2 * cl), "mengurangi kelipatan persekutuan dua kali"),
            C.Pengecoh(str(_dalam_rentang(p, m * p["n"])), "memakai hasil kali m dan n sebagai KPK"),
            C.Pengecoh(str(kunci + 1), "menghitung satu bilangan lebih"),
            C.Pengecoh(str(kunci - 1), "kurang satu bilangan"),
        ]
    return [
        C.Pengecoh(str(cm), "tidak membuang kelipatan m yang juga habis dibagi n"),
        C.Pengecoh(str(cm + cl), "menambahkan kelipatan persekutuan, bukan membuangnya"),
        C.Pengecoh(str(cm - cn), "mengurangi banyak kelipatan n, bukan kelipatan persekutuan"),
        C.Pengecoh(str(cn), "menghitung kelipatan n, bukan kelipatan m"),
        C.Pengecoh(str(cl), "hanya menghitung kelipatan persekutuan"),
        C.Pengecoh(str(kunci + 1), "menghitung satu bilangan lebih"),
        C.Pengecoh(str(kunci - 1), "kurang satu bilangan"),
    ]


def _pembahasan_kelipatan(p: Mapping, bagian: Mapping, kunci: int) -> list:
    a, b, m = p["a"], p["b"], p["m"]
    if p["mode"] == "m":
        return [
            f"Dari 1 sampai {b} ada {b // m} kelipatan {m}.",
            f"Dari 1 sampai {a - 1} ada {(a - 1) // m} kelipatan {m}.",
            f"Jadi dari {a} sampai {b} ada {b // m} − {(a - 1) // m} = {kunci} bilangan.",
        ]
    n = p["n"]
    langkah = [
        f"Kelipatan {m} dari {a} sampai {b} ada {bagian['m']} bilangan.",
        f"Kelipatan {n} dari {a} sampai {b} ada {bagian['n']} bilangan.",
        f"Kelipatan keduanya (KPK {m} dan {n} adalah {_kpk(p)}) ada {bagian['kpk']} bilangan.",
    ]
    if p["mode"] == "atau":
        langkah.append(f"Habis dibagi {m} atau {n}: {bagian['m']} + {bagian['n']} − {bagian['kpk']} = {kunci}.")
    else:
        langkah.append(f"Habis dibagi {m} tetapi tidak {n}: {bagian['m']} − {bagian['kpk']} = {kunci}.")
    return langkah


def _bangun_kelipatan_hitung(p: Mapping) -> C.SoalLomba:
    bagian = _bagian_kelipatan(p)
    kunci = _kunci_kelipatan(p, bagian)
    if kunci < _KELIPATAN_KUNCI_MIN:
        raise C.ParameterTidakSah("kelipatan terlalu sedikit untuk soal")
    kandidat = _kandidat_kelipatan(p, kunci, bagian)
    return D.soal("kelipatan_hitung", p, TOPIK, C.JENIS_PG, _KELIPATAN_TINGKAT[p["kelas"]],
                  _teks_kelipatan(p), str(kunci), D.ambil_pengecoh(str(kunci), kandidat),
                  _pembahasan_kelipatan(p, bagian, kunci))


# --- digit_terakhir: angka satuan a pangkat b, atau satuan hasil kali deret (isian, P5-P6) ---
_DIGIT_TERAKHIR_TINGKAT = 2
_SATUAN_BERULANG = (2, 3, 4, 7, 8, 9)  # satuan 0, 1, 5, 6 tidak berubah oleh pangkat
_PANGKAT_B = {5: (20, 300), 6: (100, 2030)}
_DERET_C = {5: (4, 8), 6: (5, 12)}
_PERIODE_SATUAN = 4


def _sampler_digit_terakhir(rng, kelas: int) -> Dict:
    jenis = rng.choice(("pangkat", "deret"))
    if jenis == "pangkat":
        lo, hi = _PANGKAT_B[kelas]
        return {"kelas": kelas, "jenis": jenis,
                "a": rng.choice(_SATUAN_BERULANG) + 10 * rng.randint(0, 9), "b": rng.randint(lo, hi)}
    lo, hi = _DERET_C[kelas]
    return {"kelas": kelas, "jenis": jenis,
            "f": rng.choice(_SATUAN_BERULANG) + 10 * rng.randint(0, 3), "c": rng.randint(lo, hi)}


def _satuan_pangkat(a: int, b: int) -> int:
    """Satuan a^b lewat siklus: pola satuan berulang tiap 4 pangkat."""
    return pow(a % 10, (b - 1) % _PERIODE_SATUAN + 1, 10)


def _pola_satuan(satuan: int) -> str:
    return ", ".join(str(pow(satuan, k, 10)) for k in range(1, _PERIODE_SATUAN + 1))


def _soal_pangkat(p: Mapping) -> tuple:
    a, b = p["a"], p["b"]
    satuan = a % 10
    kunci = _satuan_pangkat(a, b)
    langkah = [f"Angka satuan {a} adalah {satuan}; hanya angka satuan yang menentukan angka satuan hasil pangkatnya."]
    if satuan in (0, 1, 5, 6):
        langkah.append(f"Angka satuan {satuan} pangkat berapa pun tetap {satuan}.")
    else:
        langkah.append(f"Pola angka satuan {satuan} untuk pangkat 1, 2, 3, 4 adalah {_pola_satuan(satuan)}, lalu berulang.")
        langkah.append(f"Sisa {b} − 1 dibagi 4 adalah {(b - 1) % _PERIODE_SATUAN}, jadi pangkat {b} sama dengan pola ke-{(b - 1) % _PERIODE_SATUAN + 1}.")
    langkah.append(f"Jadi angka satuan {a} pangkat {b} adalah {kunci}.")
    return kunci, f"Berapa angka satuan dari {a} pangkat {b}?", langkah


def _soal_deret(p: Mapping) -> tuple:
    f, c = p["f"], p["c"]
    satuan = f % 10
    kunci = pow(satuan, c, 10)
    terakhir = f + 10 * (c - 1)
    teks = f"Berapa angka satuan dari hasil kali {f} × {f + 10} × {f + 20} × ... × {terakhir}?"
    langkah = [
        f"Setiap faktor berakhiran {satuan}, jadi angka satuan hasil kali hanya ditentukan oleh {satuan} yang dikalikan {c} kali.",
        f"Angka satuan {satuan} pangkat {c} adalah {kunci}.",
        f"Jadi angka satuan hasil kalinya adalah {kunci}.",
    ]
    return kunci, teks, langkah


def _bangun_digit_terakhir(p: Mapping) -> C.SoalLomba:
    kunci, teks, langkah = _soal_pangkat(p) if p["jenis"] == "pangkat" else _soal_deret(p)
    return D.soal("digit_terakhir", p, TOPIK, C.JENIS_ISIAN, _DIGIT_TERAKHIR_TINGKAT, teks, str(kunci), (), langkah)


def _verifikator_digit_terakhir(p: Mapping) -> str:
    """Perkalian berulang mod 10 dengan loop (tanpa pow dan tanpa rumus siklus)."""
    faktor = [p["a"]] * p["b"] if p["jenis"] == "pangkat" else range(p["f"], p["f"] + 10 * p["c"], 10)
    hasil = 1
    for x in faktor:
        hasil = hasil * x % 10
    return str(hasil)


# --- teleskopik: N × jumlah 1/(k(k+1)) dari k = a sampai n, N = a(n+1)q (isian, kelas 6 saja) ---
_TELESKOPIK_TINGKAT = 3
_TELESKOPIK_A_MAKS = 6
_TELESKOPIK_N_MAKS = 20
_TELESKOPIK_Q_MAKS = 3


def _sampler_teleskopik(rng, kelas: int) -> Dict:
    a = rng.randint(1, _TELESKOPIK_A_MAKS)
    return {"kelas": kelas, "a": a, "n": rng.randint(a + 2, _TELESKOPIK_N_MAKS),
            "q": rng.randint(1, _TELESKOPIK_Q_MAKS)}


def _pengali_teleskopik(p: Mapping) -> int:
    """N kelipatan a × (n+1), sehingga hasilnya bulat."""
    return p["a"] * (p["n"] + 1) * p["q"]


def _bangun_teleskopik(p: Mapping) -> C.SoalLomba:
    a, n, q = p["a"], p["n"], p["q"]
    pengali = _pengali_teleskopik(p)
    kunci = q * (n + 1 - a)
    teks = (f"Hitunglah {pengali} × (1/({a}×{a + 1}) + 1/({a + 1}×{a + 2}) + ... + 1/({n}×{n + 1})). "
            "Berapa hasilnya?")
    langkah = [
        "Setiap suku 1/(k×(k+1)) sama dengan 1/k − 1/(k+1), sehingga suku-suku tengah saling meniadakan.",
        f"Jumlah dalam kurung = 1/{a} − 1/{n + 1} = {n + 1 - a}/({a}×{n + 1}).",
        f"Dikali {pengali}: {pengali} × {n + 1 - a}/({a}×{n + 1}) = {kunci}.",
    ]
    return D.soal("teleskopik", p, TOPIK, C.JENIS_ISIAN, _TELESKOPIK_TINGKAT, teks, str(kunci), (), langkah)


def _verifikator_teleskopik(p: Mapping) -> str:
    jumlah = Fraction(0)
    for k in range(p["a"], p["n"] + 1):
        jumlah += Fraction(1, k * (k + 1))
    hasil = _pengali_teleskopik(p) * jumlah
    if hasil.denominator != 1:
        raise ValueError(f"hasil tidak bulat: {hasil}")
    return str(hasil.numerator)


KELUARGA = (
    D.Keluarga("digit_hilang", TOPIK, C.JENIS_PG, 2, (3, 4, 5, 6),
               _sampler_digit_hilang, _bangun_digit_hilang, _verifikator_digit_hilang),
    D.Keluarga("kelipatan_hitung", TOPIK, C.JENIS_PG, _KELIPATAN_TINGKAT, (2, 3, 4, 5, 6),
               _sampler_kelipatan_hitung, _bangun_kelipatan_hitung, _verifikator_kelipatan_hitung),
    D.Keluarga("digit_terakhir", TOPIK, C.JENIS_ISIAN, _DIGIT_TERAKHIR_TINGKAT, (5, 6),
               _sampler_digit_terakhir, _bangun_digit_terakhir, _verifikator_digit_terakhir),
    D.Keluarga("teleskopik", TOPIK, C.JENIS_ISIAN, _TELESKOPIK_TINGKAT, (6,),
               _sampler_teleskopik, _bangun_teleskopik, _verifikator_teleskopik),
)
