"""Template OSN topik Geometri gelombang 2 (bank `osn`): luas arsiran (lingkaran di sudut, jalan di sekeliling
taman, persegi di dalam persegi), persegi panjang dari keliling, kubus kecil dalam kardus, volume dari luas sisi,
roda berputar, luas permukaan, volume tabung, unsur prisma/limas, sudut berpelurus, Pythagoras, banyak persegi
pada papan, dan banyak segitiga dari garis puncak.

Celah cakupan terhadap 908 soal OSN-K/OSN-P/kecamatan 2016-2026 (riset 13 Des 2026). Teks buatan Jagomat; gambar
dijelaskan dengan kata. Verifikator menghitung ulang lewat petak satuan, enumerasi, atau pecahan eksak.
"""
from __future__ import annotations

from fractions import Fraction
from itertools import combinations
from math import isqrt
from typing import Dict, Mapping

import contest_core as C
from contest_templates_osn_dasar import Inti, angka, daftar, nama_anak, pengecoh_angka

TOPIK = "geometri"
PI = Fraction(22, 7)


# --- osn_geo_arsir_bangun: tiga bentuk luas arsiran ---------------------------------------------

def _sampler_arsir_bangun(rng) -> Dict:
    bentuk = rng.randrange(3)
    if bentuk == 0:
        return {"bentuk": 0, "r": 7 * rng.randint(1, 5)}
    if bentuk == 1:
        pj, lb = rng.randint(8, 40), rng.randint(5, 30)
        if pj == lb:
            raise C.ParameterTidakSah("persegi panjang, bukan persegi")
        return {"bentuk": 1, "p": pj, "l": lb, "x": rng.randint(1, 4)}
    return {"bentuk": 2, "s": 2 * rng.randint(3, 30)}


def _inti_arsir_bangun(p: Mapping) -> Inti:
    if p["bentuk"] == 0:
        r = p["r"]
        s = 2 * r
        lingkaran = PI * r * r
        hasil = s * s - lingkaran
        teks = (f"Sebuah persegi bersisi {s} cm. Di setiap sudutnya digambar seperempat lingkaran berjari-jari {r} cm "
                f"yang berpusat di sudut itu. Daerah di dalam persegi yang tidak tertutup seperempat lingkaran diarsir. "
                f"Berapa cm persegi luas daerah arsiran? (Gunakan pi = 22/7.)")
        kunci = int(hasil)
        pengecoh = pengecoh_angka([
            (int(lingkaran), "menjawab luas bagian lingkaran"),
            (s * s - int(lingkaran) // 4, "hanya mengurangi satu seperempat lingkaran"),
            (int(s * s - PI * s * s / 4 * 4) if s * s > PI * s * s else kunci + 14, "memakai sisi sebagai jari-jari"),
            (s * s, "lupa mengurangi lingkaran"),
            (kunci + r, "salah hitung"),
        ])
        langkah = [f"Empat seperempat lingkaran = satu lingkaran utuh berjari-jari {r} cm: 22/7 x {r} x {r} = "
                   f"{int(lingkaran)} cm persegi.",
                   f"Luas persegi = {s} x {s} = {s * s} cm persegi.",
                   f"Luas arsiran = {s * s} - {int(lingkaran)} = {kunci} cm persegi."]
        return Inti(teks, str(kunci), pengecoh, langkah)
    if p["bentuk"] == 1:
        pj, lb, x = p["p"], p["l"], p["x"]
        luar = (pj + 2 * x) * (lb + 2 * x)
        jalan = luar - pj * lb
        teks = (f"Sebuah taman berbentuk persegi panjang berukuran {pj} m x {lb} m. Di sekeliling taman dibuat jalan "
                f"selebar {x} m. Berapa meter persegi luas jalan itu?")
        pengecoh = pengecoh_angka([
            (2 * (pj + lb) * x, "lupa empat petak di sudut jalan"),
            ((pj + x) * (lb + x) - pj * lb, "menambah lebar jalan hanya di satu sisi"),
            (luar, "menjawab luas taman dan jalan"),
            (pj * lb, "menjawab luas taman"),
            (jalan + 4 * x * x, "menghitung sudut dua kali"),
        ])
        langkah = [f"Ukuran luar = ({pj} + 2 x {x}) x ({lb} + 2 x {x}) = {pj + 2 * x} x {lb + 2 * x} = {luar} m persegi.",
                   f"Luas jalan = {luar} - {pj} x {lb} = {jalan} m persegi."]
        return Inti(teks, str(jalan), pengecoh, langkah)
    s = p["s"]
    dalam = s * s // 2
    teks = (f"Sebuah persegi bersisi {s} cm. Titik tengah keempat sisinya dihubungkan sehingga terbentuk persegi di "
            f"dalamnya. Berapa cm persegi luas persegi yang di dalam?")
    pengecoh = pengecoh_angka([
        (s * s // 4, "menganggap luasnya seperempat"),
        ((s // 2) ** 2, "menganggap sisinya setengah sisi persegi besar"),
        (s * s, "menjawab luas persegi besar"),
        (2 * s, "menjawab keliling setengah"),
        (dalam + s, "salah hitung"),
    ])
    langkah = [f"Garis dari titik tengah memotong empat segitiga siku-siku di sudut, masing-masing 1/8 luas persegi.",
               f"Persegi dalam = 1/2 luas persegi besar = {s} x {s} : 2 = {dalam} cm persegi."]
    return Inti(teks, str(dalam), pengecoh, langkah)


def _verifikator_arsir_bangun(p: Mapping) -> str:
    if p["bentuk"] == 0:
        r = p["r"]
        seperempat = PI * r * r / 4
        hasil = (2 * r) ** 2 - 4 * seperempat
        assert hasil.denominator == 1
        return str(hasil.numerator)
    if p["bentuk"] == 1:
        pj, lb, x = p["p"], p["l"], p["x"]
        sel = sum(1 for i in range(pj + 2 * x) for j in range(lb + 2 * x)
                  if not (x <= i < x + pj and x <= j < x + lb))
        return str(sel)
    s = p["s"]
    h = s // 2
    titik = [(h, 0), (s, h), (h, s), (0, h)]
    dua_kali = abs(sum(titik[i][0] * titik[(i + 1) % 4][1] - titik[(i + 1) % 4][0] * titik[i][1] for i in range(4)))
    return str(dua_kali // 2)


daftar("geo_arsir_bangun", TOPIK, 2, _sampler_arsir_bangun, _inti_arsir_bangun, _verifikator_arsir_bangun)


# --- osn_geo_persegi_panjang: luas dari keliling dan selisih sisi -------------------------------

def _sampler_persegi_panjang(rng) -> Dict:
    lb = rng.randint(3, 40)
    return {"l": lb, "d": rng.randint(1, 25), "kali": rng.randrange(2)}


def _inti_persegi_panjang(p: Mapping) -> Inti:
    lb, d = p["l"], p["d"]
    if p["kali"]:
        pj = 2 * lb
        hubungan = "panjangnya dua kali lebarnya"
    else:
        pj = lb + d
        hubungan = f"panjangnya {d} cm lebih dari lebarnya"
    keliling, luas = 2 * (pj + lb), pj * lb
    teks = f"Keliling sebuah persegi panjang {keliling} cm dan {hubungan}. Berapa cm persegi luasnya?"
    pengecoh = pengecoh_angka([
        ((keliling // 4) ** 2, "menganggap bangunnya persegi"),
        (keliling * 2, "salah memakai rumus"),
        (pj + lb, "menjawab setengah keliling"),
        (luas + pj, "salah satu sisi"),
        ((pj + 1) * (lb + 1) if (pj + 1) * (lb + 1) != luas else luas + 2, "salah hitung sisi"),
    ])
    langkah = [f"Panjang + lebar = {keliling} : 2 = {pj + lb} cm.",
               f"Dengan {hubungan}: lebar = {lb} cm, panjang = {pj} cm.",
               f"Luas = {pj} x {lb} = {luas} cm persegi."]
    return Inti(teks, str(luas), pengecoh, langkah)


def _verifikator_persegi_panjang(p: Mapping) -> str:
    lb = p["l"]
    pj = 2 * lb if p["kali"] else lb + p["d"]
    keliling = 2 * (pj + lb)
    for lebar in range(1, keliling):
        panjang = keliling // 2 - lebar
        if (panjang == 2 * lebar) if p["kali"] else (panjang - lebar == p["d"]):
            return str(panjang * lebar)
    raise AssertionError("tidak ditemukan")


daftar("geo_persegi_panjang", TOPIK, 1, _sampler_persegi_panjang, _inti_persegi_panjang, _verifikator_persegi_panjang)


# --- osn_geo_kubus_kardus: berapa kubus kecil muat dalam kardus balok ----------------------------

def _sampler_kubus_kardus(rng) -> Dict:
    s = rng.randint(2, 10)
    return {"s": s, "a": rng.randint(2, 8), "b": rng.randint(2, 8), "c": rng.randint(1, 6)}


def _inti_kubus_kardus(p: Mapping) -> Inti:
    s, a, b, c = p["s"], p["a"], p["b"], p["c"]
    pj, lb, tg = a * s, b * s, c * s
    banyak = a * b * c
    teks = (f"Sebuah kardus berbentuk balok berukuran panjang {pj} cm, lebar {lb} cm, dan tinggi {tg} cm. Kardus itu "
            f"diisi penuh dengan kubus kecil bersisi {s} cm. Berapa banyak kubus kecil di dalam kardus?")
    pengecoh = pengecoh_angka([
        (pj * lb * tg, "menjawab volume kardus"),
        (pj * lb * tg // s, "membagi volume dengan sisi, bukan volume kubus"),
        (a * b, "hanya menghitung satu lapis"),
        (a + b + c, "menjumlah, bukan mengalikan"),
        (pj * lb * tg // (s * s), "membagi dengan luas sisi kubus"),
    ])
    langkah = [f"Sepanjang panjang: {pj} : {s} = {a} kubus; lebar: {lb} : {s} = {b}; tinggi: {tg} : {s} = {c}.",
               f"Banyak kubus = {a} x {b} x {c} = {banyak}."]
    return Inti(teks, str(banyak), pengecoh, langkah)


def _verifikator_kubus_kardus(p: Mapping) -> str:
    s = p["s"]
    volume = p["a"] * s * p["b"] * s * p["c"] * s
    return str(volume // (s ** 3))


daftar("geo_kubus_kardus", TOPIK, 1, _sampler_kubus_kardus, _inti_kubus_kardus, _verifikator_kubus_kardus)


# --- osn_geo_volume_dari_sisi: volume balok dari luas tiga sisi -----------------------------------

def _sampler_volume_dari_sisi(rng) -> Dict:
    a, b, c = sorted(rng.sample(range(2, 16), 3))
    return {"a": a, "b": b, "c": c}


def _inti_volume_dari_sisi(p: Mapping) -> Inti:
    a, b, c = p["a"], p["b"], p["c"]
    volume = a * b * c
    teks = (f"Sebuah balok mempunyai luas sisi alas {a * b} cm persegi, luas sisi depan {a * c} cm persegi, dan luas "
            f"sisi samping {b * c} cm persegi. Berapa cm kubik volume balok itu?")
    pengecoh = pengecoh_angka([
        (a * b * a * c * b * c, "mengalikan ketiga luas tanpa menarik akar"),
        (a * b + a * c + b * c, "menjumlah ketiga luas"),
        (2 * (a * b + a * c + b * c), "menghitung luas permukaan"),
        (a * b * c * 2, "salah menarik akar"),
        (a * b * c + a, "salah hitung"),
    ])
    langkah = [f"Hasil kali ketiga luas = (p x l) x (p x t) x (l x t) = (p x l x t) x (p x l x t).",
               f"{a * b} x {a * c} x {b * c} = {angka(volume * volume)} = {volume} x {volume}.",
               f"Volume = {volume} cm kubik."]
    return Inti(teks, str(volume), pengecoh, langkah)


def _verifikator_volume_dari_sisi(p: Mapping) -> str:
    ab, ac, bc = p["a"] * p["b"], p["a"] * p["c"], p["b"] * p["c"]
    for a in range(1, 50):
        if ab % a or ac % a:
            continue
        b, c = ab // a, ac // a
        if b * c == bc:
            return str(a * b * c)
    raise AssertionError("tidak ditemukan")


daftar("geo_volume_dari_sisi", TOPIK, 3, _sampler_volume_dari_sisi, _inti_volume_dari_sisi, _verifikator_volume_dari_sisi)


# --- osn_geo_roda: jarak tempuh roda yang berputar ------------------------------------------------

def _sampler_roda(rng) -> Dict:
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "d": 7 * rng.randint(4, 12), "n": 50 * rng.randint(1, 20),
            "tanya": rng.randrange(2)}


def _inti_roda(p: Mapping) -> Inti:
    d, n = p["d"], p["n"]
    keliling = 22 * d // 7
    jarak_cm = keliling * n
    nama = nama_anak(p)
    if p["tanya"] and jarak_cm % 100 == 0:
        teks = (f"Roda sepeda {nama} berdiameter {d} cm. Berapa kali roda itu berputar untuk menempuh jarak "
                f"{angka(jarak_cm // 100)} m? (Gunakan pi = 22/7.)")
        kunci = n
        langkah = [f"Keliling roda = 22/7 x {d} = {keliling} cm.",
                   f"{angka(jarak_cm // 100)} m = {angka(jarak_cm)} cm; banyak putaran = {angka(jarak_cm)} : {keliling} = {n}."]
        pengecoh = pengecoh_angka([(jarak_cm // (keliling // 2), "memakai jari-jari sebagai keliling"),
                                   (jarak_cm // 100 // d if jarak_cm // 100 % d == 0 else n + 7, "membagi dengan diameter"),
                                   (n * 2, "memakai keliling setengah"), (n + 10, "salah hitung"), (n // 2, "salah hitung")])
    else:
        teks = (f"Roda sepeda {nama} berdiameter {d} cm berputar {n} kali. Berapa meter jarak yang ditempuh? "
                f"(Gunakan pi = 22/7; jawab dalam meter, bulatkan ke bawah.)")
        kunci = jarak_cm // 100
        langkah = [f"Keliling roda = 22/7 x {d} = {keliling} cm.",
                   f"Jarak = {n} x {keliling} = {angka(jarak_cm)} cm = {kunci} m (dibulatkan ke bawah)."]
        pengecoh = pengecoh_angka([(jarak_cm // 200, "memakai jari-jari"), (jarak_cm // 10, "salah mengubah cm ke m"),
                                   (d * n // 100, "memakai diameter, bukan keliling"), (kunci * 2, "memakai rumus luas"),
                                   (kunci + 1, "salah pembulatan")])
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_roda(p: Mapping) -> str:
    keliling = PI * p["d"]
    jarak = keliling * p["n"]
    if p["tanya"] and jarak.numerator % (100 * jarak.denominator) == 0:
        target = jarak
        putaran, tempuh = 0, Fraction(0)
        while tempuh < target:
            tempuh += keliling
            putaran += 1
        return str(putaran)
    return str(int(jarak // 100))


daftar("geo_roda", TOPIK, 2, _sampler_roda, _inti_roda, _verifikator_roda)


# --- osn_geo_luas_permukaan: luas permukaan balok atau kubus dari volume ---------------------------

def _sampler_luas_permukaan(rng) -> Dict:
    if rng.randrange(2):
        return {"bentuk": "kubus", "s": rng.randint(2, 20)}
    return {"bentuk": "balok", "p": rng.randint(3, 25), "l": rng.randint(2, 20), "t": rng.randint(2, 20)}


def _inti_luas_permukaan(p: Mapping) -> Inti:
    if p["bentuk"] == "kubus":
        s = p["s"]
        hasil = 6 * s * s
        teks = f"Sebuah kubus mempunyai volume {angka(s ** 3)} cm kubik. Berapa cm persegi luas permukaannya?"
        pengecoh = pengecoh_angka([(s * s, "hanya satu sisi"), (4 * s * s, "hanya empat sisi tegak"),
                                   (12 * s, "menjumlah panjang rusuk"), (s ** 3, "menjawab volume"),
                                   (6 * s, "lupa mengkuadratkan sisi")])
        langkah = [f"Sisi kubus = {s} cm karena {s} x {s} x {s} = {angka(s ** 3)}.",
                   f"Luas permukaan = 6 x {s} x {s} = {hasil} cm persegi."]
        return Inti(teks, str(hasil), pengecoh, langkah)
    pj, lb, tg = p["p"], p["l"], p["t"]
    hasil = 2 * (pj * lb + pj * tg + lb * tg)
    teks = (f"Sebuah kotak tertutup berbentuk balok berukuran {pj} cm x {lb} cm x {tg} cm akan dibungkus kertas tanpa "
            f"tumpang tindih. Berapa cm persegi kertas yang diperlukan?")
    pengecoh = pengecoh_angka([(pj * lb * tg, "menghitung volume"), (pj * lb + pj * tg + lb * tg, "lupa dikali dua"),
                               (2 * (pj * lb + pj * tg), "lupa sepasang sisi"), (4 * (pj + lb + tg), "menjumlah rusuk"),
                               (hasil - pj * lb, "kotak dianggap terbuka")])
    langkah = [f"Pasangan sisi: {pj} x {lb} = {pj * lb}, {pj} x {tg} = {pj * tg}, {lb} x {tg} = {lb * tg}.",
               f"Luas permukaan = 2 x ({pj * lb} + {pj * tg} + {lb * tg}) = {hasil} cm persegi."]
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_luas_permukaan(p: Mapping) -> str:
    if p["bentuk"] == "kubus":
        s = next(x for x in range(1, 100) if x ** 3 == p["s"] ** 3)
        ukuran = (s, s, s)
    else:
        ukuran = (p["p"], p["l"], p["t"])
    a, b, c = ukuran
    sisi = [a * b, a * b, a * c, a * c, b * c, b * c]
    return str(sum(sisi))


daftar("geo_luas_permukaan", TOPIK, 2, _sampler_luas_permukaan, _inti_luas_permukaan, _verifikator_luas_permukaan)


# --- osn_geo_tabung: volume tabung atau prisma segitiga --------------------------------------------

def _sampler_tabung(rng) -> Dict:
    if rng.randrange(2):
        return {"bentuk": "tabung", "r": 7 * rng.randint(1, 4), "t": rng.randint(3, 30)}
    return {"bentuk": "prisma", "a": 2 * rng.randint(2, 12), "h": rng.randint(3, 20), "t": rng.randint(3, 30)}


def _inti_tabung(p: Mapping) -> Inti:
    if p["bentuk"] == "tabung":
        r, t = p["r"], p["t"]
        hasil = 22 * r * r * t // 7
        teks = (f"Sebuah kaleng berbentuk tabung berjari-jari {r} cm dan tinggi {t} cm. Berapa cm kubik volume "
                f"kaleng itu? (Gunakan pi = 22/7.)")
        pengecoh = pengecoh_angka([(22 * 4 * r * r * t // 7, "memakai diameter sebagai jari-jari"),
                                   (22 * 2 * r * t // 7, "memakai keliling alas, bukan luas alas"),
                                   (22 * r * r // 7, "lupa mengalikan tinggi"), (r * r * t, "lupa pi"),
                                   (hasil + t, "salah hitung")])
        langkah = [f"Luas alas = 22/7 x {r} x {r} = {22 * r * r // 7} cm persegi.",
                   f"Volume = {22 * r * r // 7} x {t} = {hasil} cm kubik."]
        return Inti(teks, str(hasil), pengecoh, langkah)
    a, h, t = p["a"], p["h"], p["t"]
    alas = a * h // 2
    hasil = alas * t
    teks = (f"Sebuah prisma tegak beralas segitiga. Alas segitiganya {a} cm dan tingginya {h} cm, sedangkan tinggi "
            f"prisma {t} cm. Berapa cm kubik volume prisma itu?")
    pengecoh = pengecoh_angka([(a * h * t, "lupa membagi dua luas segitiga"), (alas, "lupa mengalikan tinggi prisma"),
                               (a * h * t // 3, "memakai rumus limas"), (alas + t, "menjumlah"),
                               (hasil + alas, "salah hitung")])
    langkah = [f"Luas alas = {a} x {h} : 2 = {alas} cm persegi.", f"Volume = {alas} x {t} = {hasil} cm kubik."]
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_tabung(p: Mapping) -> str:
    if p["bentuk"] == "tabung":
        v = PI * p["r"] ** 2 * p["t"]
    else:
        v = Fraction(p["a"] * p["h"], 2) * p["t"]
    assert v.denominator == 1
    return str(v.numerator)


daftar("geo_tabung", TOPIK, 1, _sampler_tabung, _inti_tabung, _verifikator_tabung)


# --- osn_geo_unsur_ruang: banyak rusuk/titik sudut/sisi prisma dan limas ---------------------------

def _sampler_unsur_ruang(rng) -> Dict:
    return {"bentuk": rng.randrange(2), "n": rng.randint(3, 20), "tanya": rng.randrange(3), "kali": rng.randrange(2)}


_NAMA_UNSUR = ("rusuk", "titik sudut", "sisi")


def _unsur(bentuk: int, n: int):
    return (3 * n, 2 * n, n + 2) if bentuk == 0 else (2 * n, n + 1, n + 1)


def _inti_unsur_ruang(p: Mapping) -> Inti:
    bentuk, n, tanya = p["bentuk"], p["n"], p["tanya"]
    nama = "prisma" if bentuk == 0 else "limas"
    rusuk, titik, sisi = _unsur(bentuk, n)
    nilai = (rusuk, titik, sisi)[tanya]
    teks = f"Sebuah {nama} alasnya berbentuk segi-{n}. Berapa banyak {_NAMA_UNSUR[tanya]} {nama} itu?"
    lain = _unsur(1 - bentuk, n)
    pengecoh = pengecoh_angka([
        (lain[tanya], f"memakai rumus {'limas' if bentuk == 0 else 'prisma'}"),
        (n, "hanya menghitung alas"),
        ((rusuk, titik, sisi)[(tanya + 1) % 3], f"menghitung {_NAMA_UNSUR[(tanya + 1) % 3]}"),
        (nilai + 1, "salah hitung"),
        (2 * n + 2 if bentuk == 0 else 3 * n, "salah rumus"),
    ])
    if bentuk == 0:
        langkah = [f"Prisma segi-{n}: dua alas masing-masing {n} titik sudut dan {n} rusuk, ditambah {n} rusuk tegak.",
                   f"Rusuk = 3 x {n} = {rusuk}, titik sudut = 2 x {n} = {titik}, sisi = {n} + 2 = {sisi}."]
    else:
        langkah = [f"Limas segi-{n}: alas {n} titik sudut dan {n} rusuk, ditambah puncak dan {n} rusuk tegak.",
                   f"Rusuk = 2 x {n} = {rusuk}, titik sudut = {n} + 1 = {titik}, sisi = {n} + 1 = {sisi}."]
    langkah.append(f"Jadi banyak {_NAMA_UNSUR[tanya]} = {nilai}.")
    return Inti(teks, str(nilai), pengecoh, langkah)


def _verifikator_unsur_ruang(p: Mapping) -> str:
    n = p["n"]
    if p["bentuk"] == 0:
        titik = [("bawah", i) for i in range(n)] + [("atas", i) for i in range(n)]
        rusuk = {frozenset({(lv, i), (lv, (i + 1) % n)}) for lv in ("bawah", "atas") for i in range(n)}
        rusuk |= {frozenset({("bawah", i), ("atas", i)}) for i in range(n)}
    else:
        titik = [("alas", i) for i in range(n)] + [("puncak", 0)]
        rusuk = {frozenset({("alas", i), ("alas", (i + 1) % n)}) for i in range(n)}
        rusuk |= {frozenset({("alas", i), ("puncak", 0)}) for i in range(n)}
    sisi = len(rusuk) - len(titik) + 2           # rumus Euler V - E + F = 2
    return str((len(rusuk), len(titik), sisi)[p["tanya"]])


daftar("geo_unsur_ruang", TOPIK, 1, _sampler_unsur_ruang, _inti_unsur_ruang, _verifikator_unsur_ruang)


# --- osn_geo_sudut_pelurus: dua sudut berpelurus/berpenyiku dengan perbandingan -------------------

def _sampler_sudut_pelurus(rng) -> Dict:
    total = rng.choice((90, 180))
    pasangan = [(a, b) for a in range(1, 10) for b in range(a + 1, 12) if total % (a + b) == 0]
    a, b = rng.choice(pasangan)
    return {"total": total, "a": a, "b": b}


def _inti_sudut_pelurus(p: Mapping) -> Inti:
    total, a, b = p["total"], p["a"], p["b"]
    satu = total // (a + b)
    besar = b * satu
    jenis = "saling berpelurus (jumlahnya 180 derajat)" if total == 180 else "saling berpenyiku (jumlahnya 90 derajat)"
    teks = f"Dua sudut {jenis}. Perbandingan besar kedua sudut {a} : {b}. Berapa derajat sudut yang lebih besar?"
    lain = 270 - total
    pengecoh = pengecoh_angka([
        (a * satu, "menjawab sudut yang lebih kecil"),
        (b * lain // (a + b) if lain % (a + b) == 0 else besar + 10, "salah memakai jumlah sudut"),
        (total // b if total % b == 0 else besar - 5, "membagi jumlah dengan bagian sudut besar saja"),
        (total - a, "mengurangi dengan angka perbandingan"),
        (besar + satu, "kelebihan satu bagian"),
    ])
    langkah = [f"Jumlah bagian = {a} + {b} = {a + b}; satu bagian = {total} : {a + b} = {satu} derajat.",
               f"Sudut terbesar = {b} x {satu} = {besar} derajat."]
    return Inti(teks, str(besar), pengecoh, langkah)


def _verifikator_sudut_pelurus(p: Mapping) -> str:
    for kecil in range(1, p["total"]):
        besar = p["total"] - kecil
        if kecil * p["b"] == besar * p["a"]:
            return str(besar)
    raise AssertionError("tidak ditemukan")


daftar("geo_sudut_pelurus", TOPIK, 1, _sampler_sudut_pelurus, _inti_sudut_pelurus, _verifikator_sudut_pelurus)


# --- osn_geo_pythagoras: sisi miring tangga/segitiga siku-siku -----------------------------------

_TRIPEL = ((3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29), (9, 40, 41))


def _sampler_pythagoras(rng) -> Dict:
    i = rng.randrange(len(_TRIPEL))
    batas = max(1, 60 // _TRIPEL[i][2])
    return {"tripel": i, "k": rng.randint(1, batas), "tanya": rng.randrange(2)}


def _inti_pythagoras(p: Mapping) -> Inti:
    a, b, c = (x * p["k"] for x in _TRIPEL[p["tripel"]])
    if p["tanya"]:
        teks = (f"Sebuah tangga sepanjang {c} dm disandarkan ke dinding. Kaki tangga berjarak {a} dm dari dinding. "
                f"Berapa dm tinggi ujung atas tangga dari lantai?")
        kunci = b
        langkah = [f"Tangga, dinding, dan lantai membentuk segitiga siku-siku dengan sisi miring {c} dm.",
                   f"Tinggi x tinggi = {c} x {c} - {a} x {a} = {c * c - a * a}, jadi tinggi = {b} dm."]
        pengecoh = pengecoh_angka([(c - a, "mengurangkan langsung"), (c + a, "menjumlah"),
                                   (isqrt(c * c + a * a), "menjumlah kuadrat"), (b + 1, "salah menarik akar"),
                                   ((c * c - a * a) // 2, "lupa menarik akar")])
    else:
        teks = (f"Sebuah segitiga siku-siku mempunyai sisi tegak {a} cm dan {b} cm. Berapa cm keliling segitiga itu?")
        kunci = a + b + c
        langkah = [f"Sisi miring x sisi miring = {a} x {a} + {b} x {b} = {c * c}, jadi sisi miring = {c} cm.",
                   f"Keliling = {a} + {b} + {c} = {kunci} cm."]
        pengecoh = pengecoh_angka([(a + b, "lupa sisi miring"), (a * b // 2, "menghitung luas"),
                                   (a + b + a + b, "menganggap sisi miring = jumlah sisi tegak"), (c, "menjawab sisi miring"),
                                   (kunci + 1, "salah hitung")])
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_pythagoras(p: Mapping) -> str:
    a, b, c = (x * p["k"] for x in _TRIPEL[p["tripel"]])
    if p["tanya"]:
        return str(next(y for y in range(1, c) if a * a + y * y == c * c))
    miring = next(z for z in range(1, a + b) if z * z == a * a + b * b)
    return str(a + b + miring)


daftar("geo_pythagoras", TOPIK, 2, _sampler_pythagoras, _inti_pythagoras, _verifikator_pythagoras)


# --- osn_geo_hitung_persegi: banyak persegi (semua ukuran) pada papan petak -----------------------

def _sampler_hitung_persegi(rng) -> Dict:
    m = rng.randint(2, 8)
    return {"m": m, "n": rng.randint(m, 10)}


def _inti_hitung_persegi(p: Mapping) -> Inti:
    m, n = p["m"], p["n"]
    per = [(m - k + 1) * (n - k + 1) for k in range(1, m + 1)]
    total = sum(per)
    teks = (f"Sebuah papan dibagi menjadi petak-petak persegi kecil sebanyak {m} baris dan {n} kolom. Berapa banyak "
            f"persegi (semua ukuran) yang dapat ditemukan pada papan itu?")
    pengecoh = pengecoh_angka([(m * n, "hanya menghitung persegi terkecil"), (total - 1, "lupa persegi terbesar"),
                               (sum(k * k for k in range(1, n + 1)) if m != n else total + n, "memakai rumus papan persegi"),
                               (m * n + 1, "menambah satu persegi besar saja"), (total + m, "salah hitung")])
    langkah = [f"Persegi {k} x {k}: ({m} - {k} + 1) x ({n} - {k} + 1) = {per[k - 1]}." for k in range(1, min(m, 3) + 1)]
    if m > 3:
        langkah.append("Lanjutkan sampai ukuran " + f"{m} x {m}: " + ", ".join(str(x) for x in per[3:]) + ".")
    langkah.append(f"Jumlah = {' + '.join(str(x) for x in per)} = {total}.")
    return Inti(teks, str(total), pengecoh, langkah)


def _verifikator_hitung_persegi(p: Mapping) -> str:
    m, n = p["m"], p["n"]
    banyak = 0
    for baris in range(m):
        for kolom in range(n):
            for ukuran in range(1, m + 1):
                if baris + ukuran <= m and kolom + ukuran <= n:
                    banyak += 1
    return str(banyak)


daftar("geo_hitung_persegi", TOPIK, 2, _sampler_hitung_persegi, _inti_hitung_persegi, _verifikator_hitung_persegi)


# --- osn_geo_hitung_segitiga: banyak segitiga dari garis-garis yang ditarik dari puncak ----------

def _sampler_hitung_segitiga(rng) -> Dict:
    return {"g": rng.randint(1, 15), "datar": rng.randrange(3)}


def _inti_hitung_segitiga(p: Mapping) -> Inti:
    g = p["g"]
    ruas = g + 1
    satu_lapis = ruas * (ruas + 1) // 2
    lapis = p["datar"] + 1
    total = satu_lapis * lapis
    tambahan = (f" Lalu {p['datar']} garis mendatar sejajar alas memotong semua garis itu, sehingga gambar terbagi "
                f"menjadi {lapis} lapis.") if p["datar"] else ""
    teks = (f"Dari puncak sebuah segitiga ditarik {g} garis lurus ke alasnya sehingga alas terbagi menjadi {ruas} "
            f"bagian.{tambahan} Berapa banyak segitiga (semua ukuran) pada gambar itu?")
    pengecoh = pengecoh_angka([(ruas * lapis, "hanya menghitung segitiga terkecil"), (ruas * ruas, "mengkuadratkan"),
                               ((satu_lapis - 1) * lapis, "lupa segitiga besar"), (total + 1, "salah hitung"),
                               (satu_lapis + ruas if lapis > 1 else satu_lapis * 2, "salah menghitung lapis")])
    langkah = [f"Setiap segitiga dipilih dari dua garis sisi di antara {ruas + 1} garis yang keluar dari puncak.",
               f"Banyak pasangan = {ruas + 1} x {ruas} : 2 = {satu_lapis}."]
    langkah.append(f"Setiap garis mendatar dan alas asli dapat menjadi alas segitiga: {lapis} x {satu_lapis} = {total}."
                   if lapis > 1 else f"Jadi ada {total} segitiga.")
    return Inti(teks, str(total), pengecoh, langkah)


def _verifikator_hitung_segitiga(p: Mapping) -> str:
    garis = range(p["g"] + 2)            # garis sisi kiri, g garis dalam, garis sisi kanan
    alas = p["datar"] + 1
    return str(sum(1 for _ in combinations(garis, 2)) * alas)


daftar("geo_hitung_segitiga", TOPIK, 2, _sampler_hitung_segitiga, _inti_hitung_segitiga, _verifikator_hitung_segitiga)
