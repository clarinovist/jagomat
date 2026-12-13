"""Template OSN topik Kombinatorik gelombang 2 (bank `osn`): memilih tim, duduk berdampingan, bilangan dengan
syarat, ambil pasti (sarang merpati), nilai ekstrem, kriptaritma, dan peluang dua dadu.

Celah cakupan terhadap 908 soal OSN-K/OSN-P/kecamatan 2016-2026 (riset 13 Des 2026), termasuk soal non-rutin
(ekstrem, kriptaritma) yang paling tipis cakupannya. Teks buatan Jagomat. Verifikator mencacah semua kemungkinan.
"""
from __future__ import annotations

from itertools import combinations, permutations, product
from math import comb, factorial
from typing import Dict, Mapping

import contest_core as C
from contest_templates_osn_dasar import Inti, daftar, nama_anak, pengecoh_angka

TOPIK = "kombinatorik"


# --- osn_kom_pilih_tim: memilih anggota dari satu atau dua kelompok --------------------------------

def _sampler_pilih_tim(rng) -> Dict:
    if rng.randrange(2):
        n = rng.randint(4, 12)
        return {"bentuk": 1, "n": n, "k": rng.randint(2, min(4, n - 1))}
    return {"bentuk": 2, "a": rng.randint(3, 8), "ka": rng.randint(1, 3), "b": rng.randint(3, 8), "kb": rng.randint(1, 3)}


def _inti_pilih_tim(p: Mapping) -> Inti:
    if p["bentuk"] == 1:
        n, k = p["n"], p["k"]
        hasil = comb(n, k)
        teks = (f"Sebuah tim cerdas cermat terdiri atas {k} siswa yang dipilih dari {n} siswa terbaik. Urutan tidak "
                f"diperhatikan. Berapa banyak tim berbeda yang dapat dibentuk?")
        pengecoh = pengecoh_angka([(factorial(n) // factorial(n - k), "memperhatikan urutan"), (n * k, "mengalikan"),
                                   (comb(n, k - 1), "salah banyak anggota"), (n, "salah rumus"), (hasil + n, "salah hitung")])
        langkah = [f"Jika urutan diperhatikan: {' x '.join(str(n - i) for i in range(k))} = "
                   f"{factorial(n) // factorial(n - k)}.",
                   f"Setiap tim terhitung {factorial(k)} kali (banyak urutan {k} orang), jadi banyak tim = "
                   f"{factorial(n) // factorial(n - k)} : {factorial(k)} = {hasil}."]
        return Inti(teks, str(hasil), pengecoh, langkah)
    a, ka, b, kb = p["a"], p["ka"], p["b"], p["kb"]
    ca, cb = comb(a, ka), comb(b, kb)
    hasil = ca * cb
    teks = (f"Panitia membutuhkan {ka} orang bagian perlengkapan dan {kb} orang bagian sekretariat. Ada {a} calon "
            f"perlengkapan dan {b} calon sekretariat (calon berbeda). Berapa banyak susunan panitia yang dapat dipilih?")
    pengecoh = pengecoh_angka([(ca + cb, "menjumlah, bukan mengalikan"), (comb(a + b, ka + kb), "mencampur semua calon"),
                               (a * b, "memilih satu dari tiap bagian"), (hasil * 2, "salah hitung"),
                               (hasil + 1, "salah hitung")])
    langkah = [f"Perlengkapan: memilih {ka} dari {a} ada {ca} cara.", f"Sekretariat: memilih {kb} dari {b} ada {cb} cara.",
               f"Susunan = {ca} x {cb} = {hasil}."]
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_pilih_tim(p: Mapping) -> str:
    if p["bentuk"] == 1:
        return str(sum(1 for _ in combinations(range(p["n"]), p["k"])))
    return str(sum(1 for _ in combinations(range(p["a"]), p["ka"])) * sum(1 for _ in combinations(range(p["b"]), p["kb"])))


daftar("kom_pilih_tim", TOPIK, 1, _sampler_pilih_tim, _inti_pilih_tim, _verifikator_pilih_tim)


# --- osn_kom_berdampingan: susunan duduk dengan dua orang selalu (atau tidak) berdampingan ---------

def _sampler_berdampingan(rng) -> Dict:
    return {"n": rng.randint(4, 7), "tidak": rng.randrange(2), "nama": rng.randrange(len(C.NAMA_ANAK))}


def _inti_berdampingan(p: Mapping) -> Inti:
    n, tidak = p["n"], p["tidak"]
    semua = factorial(n)
    dampingan = 2 * factorial(n - 1)
    hasil = semua - dampingan if tidak else dampingan
    nama, teman = nama_anak(p), C.NAMA_ANAK[(p["nama"] + 5) % len(C.NAMA_ANAK)]
    syarat = "tidak boleh duduk bersebelahan" if tidak else "selalu duduk bersebelahan"
    teks = (f"{n} anak, termasuk {nama} dan {teman}, akan duduk berjajar pada {n} kursi. Jika {nama} dan {teman} "
            f"{syarat}, berapa banyak susunan duduk yang mungkin?")
    pengecoh = pengecoh_angka([(semua, "lupa syarat"), (factorial(n - 1), "lupa kedua anak dalam blok bisa bertukar"),
                               (dampingan if tidak else semua - dampingan, "menghitung kebalikannya"),
                               (hasil // 2, "salah hitung"), (hasil + n, "salah hitung")])
    langkah = [f"Anggap {nama} dan {teman} satu blok: ada {n - 1} benda disusun, {factorial(n - 1)} cara.",
               f"Dalam blok, keduanya dapat bertukar: 2 x {factorial(n - 1)} = {dampingan} susunan bersebelahan."]
    if tidak:
        langkah.append(f"Semua susunan {n}! = {semua}; yang tidak bersebelahan = {semua} - {dampingan} = {hasil}.")
    else:
        langkah.append(f"Jadi ada {hasil} susunan.")
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_berdampingan(p: Mapping) -> str:
    banyak = 0
    for susun in permutations(range(p["n"])):
        dekat = abs(susun.index(0) - susun.index(1)) == 1
        banyak += (not dekat) if p["tidak"] else dekat
    return str(banyak)


daftar("kom_berdampingan", TOPIK, 2, _sampler_berdampingan, _inti_berdampingan, _verifikator_berdampingan)


# --- osn_kom_bilangan_syarat: banyak bilangan tiga angka berbeda dengan syarat ---------------------

_SYARAT = ("genap", "ganjil", "kelipatan 5", "lebih dari 500")


def _sampler_bilangan_syarat(rng) -> Dict:
    angka = sorted(rng.sample(range(0, 10), rng.randint(4, 6)))
    return {"angka": angka, "syarat": rng.randrange(len(_SYARAT))}


def _memenuhi(n: int, syarat: int) -> bool:
    return (n % 2 == 0, n % 2 == 1, n % 5 == 0, n > 500)[syarat]


def _inti_bilangan_syarat(p: Mapping) -> Inti:
    angka, syarat = p["angka"], p["syarat"]
    sah = [100 * a + 10 * b + c for a, b, c in permutations(angka, 3) if a != 0 and _memenuhi(100 * a + 10 * b + c, syarat)]
    hasil = len(sah)
    semua = sum(1 for a, b, c in permutations(angka, 3) if a != 0)
    daftar_angka = ", ".join(str(x) for x in angka)
    teks = (f"Dari angka-angka {daftar_angka} akan dibentuk bilangan tiga angka dengan angka-angka berbeda. Berapa "
            f"banyak bilangan {_SYARAT[syarat]} yang dapat dibentuk?")
    tanpa_nol = sum(1 for a, b, c in permutations(angka, 3) if _memenuhi(100 * a + 10 * b + c, syarat))
    pengecoh = pengecoh_angka([(semua, "lupa syarat"), (tanpa_nol if tanpa_nol != hasil else hasil + 3,
                                                       "lupa angka 0 tidak boleh di depan"),
                               (len(angka) ** 3, "angka boleh berulang"), (hasil + len(angka), "salah hitung"),
                               (hasil * 2, "salah hitung")])
    posisi = "ratusan" if syarat == 3 else "satuan"
    per_kasus: Dict[int, int] = {}
    for n in sah:
        kunci_kasus = n // 100 if syarat == 3 else n % 10
        per_kasus[kunci_kasus] = per_kasus.get(kunci_kasus, 0) + 1
    rincian = "; ".join(f"angka {posisi} {d}: {per_kasus[d]} bilangan" for d in sorted(per_kasus))
    langkah = [f"Syarat {_SYARAT[syarat]} ditentukan oleh angka {posisi}, jadi pisahkan kasus menurut angka {posisi}. "
               f"Sisa posisi diisi angka berbeda, dan angka 0 tidak boleh di depan.",
               f"Rincian: {rincian}.",
               f"Jumlah = {' + '.join(str(per_kasus[d]) for d in sorted(per_kasus))} = {hasil}."]
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_bilangan_syarat(p: Mapping) -> str:
    angka = set(p["angka"])
    banyak = 0
    for n in range(100, 1000):
        d = [int(c) for c in str(n)]
        if set(d) <= angka and len(set(d)) == 3 and _memenuhi(n, p["syarat"]):
            banyak += 1
    return str(banyak)


def _sampler_bilangan_syarat_aman(rng) -> Dict:
    p = _sampler_bilangan_syarat(rng)
    if int(_verifikator_bilangan_syarat(p)) < 2:
        raise C.ParameterTidakSah("terlalu sedikit")
    return p


daftar("kom_bilangan_syarat", TOPIK, 2, _sampler_bilangan_syarat_aman, _inti_bilangan_syarat, _verifikator_bilangan_syarat)


# --- osn_kom_ambil_pasti: paling sedikit diambil agar pasti mendapat k bola sewarna ----------------

def _sampler_ambil_pasti(rng) -> Dict:
    bola = [rng.randint(2, 12) for _ in range(3)]
    return {"bola": bola, "k": rng.randint(2, max(bola))}


_WARNA = ("merah", "biru", "hijau")


def _inti_ambil_pasti(p: Mapping) -> Inti:
    bola, k = p["bola"], p["k"]
    terburuk = sum(min(b, k - 1) for b in bola)
    hasil = terburuk + 1
    isi = ", ".join(f"{b} bola {w}" for b, w in zip(bola, _WARNA))
    teks = (f"Dalam kantong ada {isi}. Dengan mata tertutup, paling sedikit berapa bola yang harus diambil agar pasti "
            f"mendapat {k} bola berwarna sama?")
    pengecoh = pengecoh_angka([(k, "menganggap cukup mengambil sebanyak yang diminta"), (3 * (k - 1), "lupa menambah satu"),
                               (3 * (k - 1) + 1 if 3 * (k - 1) + 1 != hasil else hasil + 2,
                                "lupa warna yang bolanya kurang dari yang diminta"),
                               (sum(bola), "mengambil semua"), (hasil - 1, "lupa menambah satu")])
    langkah = [f"Kemungkinan terburuk: dari tiap warna terambil sebanyak mungkin tetapi kurang dari {k} "
               f"(paling banyak {k - 1}, atau semua bila bolanya lebih sedikit).",
               f"Terburuk = {' + '.join(str(min(b, k - 1)) for b in bola)} = {terburuk} bola tanpa {k} yang sewarna.",
               f"Ambil satu lagi: {terburuk} + 1 = {hasil}."]
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_ambil_pasti(p: Mapping) -> str:
    bola, k = p["bola"], p["k"]
    if max(bola) < k:
        raise AssertionError("tidak mungkin")
    terburuk = max(x + y + z for x, y, z in product(*(range(b + 1) for b in bola)) if max(x, y, z) < k)
    return str(terburuk + 1)


daftar("kom_ambil_pasti", TOPIK, 2, _sampler_ambil_pasti, _inti_ambil_pasti, _verifikator_ambil_pasti)


# --- osn_kom_ekstrem: nilai terbesar/terkecil yang mungkin ----------------------------------------

def _sampler_ekstrem(rng) -> Dict:
    bentuk = rng.randrange(3)
    if bentuk == 0:
        n = rng.randint(3, 6)
        return {"bentuk": 0, "n": n, "s": rng.randint(n * (n + 1) // 2 + 3, 80)}
    if bentuk == 1:
        return {"bentuk": 1, "s": rng.randint(8, 80)}
    n = rng.randint(3, 6)
    return {"bentuk": 2, "n": n, "r": rng.randint(n + 2, 30)}


def _inti_ekstrem(p: Mapping) -> Inti:
    if p["bentuk"] == 0:
        n, s = p["n"], p["s"]
        kecil = n * (n - 1) // 2
        hasil = s - kecil
        teks = (f"{n} bilangan asli yang berbeda jumlahnya {s}. Berapa bilangan terbesar yang mungkin di antara "
                f"bilangan-bilangan itu?")
        pengecoh = pengecoh_angka([(s // n, "membagi rata"), (s - (n - 1), "menganggap bilangan lain boleh sama (semua 1)"),
                                   (s - n * (n + 1) // 2, "ikut mengurangkan bilangan terbesar"), (hasil - 1, "salah hitung"),
                                   (s, "menjawab jumlahnya")])
        langkah = [f"Agar satu bilangan sebesar mungkin, {n - 1} bilangan lain dibuat sekecil mungkin dan berbeda: "
                   f"{', '.join(str(i) for i in range(1, n))}.",
                   f"Jumlahnya {kecil}, jadi bilangan terbesar = {s} - {kecil} = {hasil}."]
        return Inti(teks, str(hasil), pengecoh, langkah)
    if p["bentuk"] == 1:
        s = p["s"]
        a = s // 2
        hasil = a * (s - a)
        teks = f"Dua bilangan asli jumlahnya {s}. Berapa hasil kali terbesar yang mungkin dari kedua bilangan itu?"
        pengecoh = pengecoh_angka([(s - 1, "memilih 1 dan sisanya"), ((s // 2) ** 2 + 1, "salah membagi dua"),
                                   (s * s // 4 if s % 2 else hasil + s, "salah hitung"), (hasil - 1, "salah hitung"),
                                   (2 * (s - 2), "memilih 2 dan sisanya")])
        langkah = ["Hasil kali makin besar bila kedua bilangan makin dekat.",
                   f"Pilih {a} dan {s - a}: {a} x {s - a} = {hasil}."]
        return Inti(teks, str(hasil), pengecoh, langkah)
    n, r = p["n"], p["r"]
    total = n * r
    hasil = total - n * (n - 1) // 2
    teks = (f"Rata-rata {n} bilangan asli yang berbeda adalah {r}. Berapa bilangan terbesar yang mungkin?")
    pengecoh = pengecoh_angka([(r, "menjawab rata-rata"), (total, "menjawab jumlah"), (total - (n - 1), "bilangan lain boleh sama"),
                               (hasil - 1, "salah hitung"), (r * 2, "menggandakan rata-rata")])
    langkah = [f"Jumlah semua = {n} x {r} = {total}.",
               f"Bilangan lain dibuat sekecil mungkin dan berbeda: 1 sampai {n - 1}, jumlahnya {n * (n - 1) // 2}.",
               f"Terbesar = {total} - {n * (n - 1) // 2} = {hasil}."]
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_ekstrem(p: Mapping) -> str:
    if p["bentuk"] == 1:
        return str(max(a * (p["s"] - a) for a in range(1, p["s"])))
    n = p["n"]
    s = p["s"] if p["bentuk"] == 0 else p["n"] * p["r"]
    for besar in range(s, 0, -1):
        sisa = s - besar
        if sum(range(1, n)) <= sisa <= sum(range(besar - n + 1, besar)) and besar >= n:
            return str(besar)
    raise AssertionError("tidak ditemukan")


daftar("kom_ekstrem", TOPIK, 3, _sampler_ekstrem, _inti_ekstrem, _verifikator_ekstrem)


# --- osn_kom_kriptaritma: huruf mewakili angka ---------------------------------------------------

_HURUF_KRIPTA = (("A", "B", "C"), ("P", "Q", "R"), ("K", "L", "M"), ("X", "Y", "Z"))


def _sampler_kriptaritma(rng) -> Dict:
    huruf = rng.randrange(len(_HURUF_KRIPTA))
    if rng.randrange(2):
        return {"bentuk": 0, "k": rng.randint(1, 8), "huruf": huruf}
    return {"bentuk": 1, "s": rng.randint(3, 17), "huruf": huruf}


def _inti_kriptaritma(p: Mapping) -> Inti:
    a_, b_, c_ = _HURUF_KRIPTA[p["huruf"]]
    if p["bentuk"] == 0:
        k = p["k"]
        sah = [n for n in range(100, 1000) if len(set(str(n))) == 3 and str(n)[2] != "0"
               and n - int(str(n)[::-1]) == 99 * k]
        hasil = len(sah)
        teks = (f"Huruf {a_}, {b_}, dan {c_} mewakili angka yang berbeda, dengan {a_} dan {c_} bukan 0. Jika "
                f"{a_}{b_}{c_} - {c_}{b_}{a_} = {99 * k}, berapa banyak bilangan {a_}{b_}{c_} yang mungkin?")
        pasang = 9 - k
        pengecoh = pengecoh_angka([(pasang, "lupa angka tengah B"), (pasang * 10, "B boleh sama dengan A atau C"),
                                   (10 - k, "salah menghitung pasangan A dan C"), (hasil + pasang, "salah hitung"),
                                   (hasil - 1, "salah hitung")])
        langkah = [f"{a_}{b_}{c_} - {c_}{b_}{a_} = 99 x ({a_} - {c_}), karena angka tengah saling menghapus.",
                   f"Jadi {a_} - {c_} = {k}; pasangan ({a_}, {c_}) dengan {c_} >= 1 ada {pasang}.",
                   f"{b_} boleh angka apa saja asal berbeda dari {a_} dan {c_}: 8 pilihan, jadi {pasang} x 8 = {hasil}."]
        return Inti(teks, str(hasil), pengecoh, langkah)
    s = p["s"]
    sah = [10 * a + b for a in range(1, 10) for b in range(1, 10) if a != b and a + b == s]
    hasil = len(sah)
    teks = (f"Huruf {a_} dan {b_} mewakili angka berbeda yang bukan 0. Jika {a_}{b_} + {b_}{a_} = {11 * s}, berapa "
            f"banyak bilangan {a_}{b_} yang mungkin?")
    pengecoh = pengecoh_angka([(hasil // 2 if hasil > 2 else hasil + 2, "menganggap AB dan BA sama"),
                               (s - 1, "lupa A dan B paling besar 9"), (hasil + 1, "lupa A dan B berbeda"),
                               (s, "salah hitung"), (11 * s // 2, "salah tafsir")])
    langkah = [f"{a_}{b_} + {b_}{a_} = 11 x ({a_} + {b_}), jadi {a_} + {b_} = {s}.",
               f"Bilangan dengan dua angka 1-9 berbeda berjumlah {s}: {', '.join(str(x) for x in sah)}.",
               f"Banyaknya {hasil}."]
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_kriptaritma(p: Mapping) -> str:
    banyak = 0
    if p["bentuk"] == 0:
        for a, b, c in product(range(10), repeat=3):
            if a and c and len({a, b, c}) == 3 and (100 * a + 10 * b + c) - (100 * c + 10 * b + a) == 99 * p["k"]:
                banyak += 1
        return str(banyak)
    for a, b in product(range(1, 10), repeat=2):
        if a != b and (10 * a + b) + (10 * b + a) == 11 * p["s"]:
            banyak += 1
    return str(banyak)


def _sampler_kriptaritma_aman(rng) -> Dict:
    p = _sampler_kriptaritma(rng)
    if int(_verifikator_kriptaritma(p)) < 1:
        raise C.ParameterTidakSah("tidak ada jawaban")
    return p


daftar("kom_kriptaritma", TOPIK, 3, _sampler_kriptaritma_aman, _inti_kriptaritma, _verifikator_kriptaritma)


# --- osn_kom_dua_dadu: banyak hasil dua dadu yang memenuhi syarat (dasar peluang) ------------------

def _sampler_dua_dadu(rng) -> Dict:
    return {"bentuk": rng.randrange(3), "s": rng.randint(3, 11), "nama": rng.randrange(len(C.NAMA_ANAK))}


def _syarat_dadu(p: Mapping, a: int, b: int) -> bool:
    if p["bentuk"] == 0:
        return a + b == p["s"]
    if p["bentuk"] == 1:
        return a + b > p["s"]
    return (a * b) % 2 == 0


def _inti_dua_dadu(p: Mapping) -> Inti:
    banyak = sum(1 for a in range(1, 7) for b in range(1, 7) if _syarat_dadu(p, a, b))
    syarat = (f"jumlah mata dadu {p['s']}", f"jumlah mata dadu lebih dari {p['s']}", "hasil kali mata dadu genap")[p["bentuk"]]
    nama = nama_anak(p)
    teks = (f"{nama} melempar dua dadu (merah dan biru) bersamaan. Peluang mendapat {syarat} dapat ditulis m/36. "
            f"Berapakah m?")
    pengecoh = pengecoh_angka([(banyak // 2 if banyak > 1 else banyak + 2, "menganggap (1, 2) dan (2, 1) sama"),
                               (36 - banyak, "menghitung kebalikannya"), (banyak + 1, "salah hitung"),
                               (6, "salah hitung"), (banyak * 2, "menghitung dua kali")])
    per_merah = [sum(1 for b in range(1, 7) if _syarat_dadu(p, a, b)) for a in range(1, 7)]
    rincian = ", ".join(f"merah {a}: {per_merah[a - 1]}" for a in range(1, 7))
    langkah = ["Ada 6 x 6 = 36 pasangan (merah, biru) yang sama mungkin.",
               f"Untuk setiap mata dadu merah, hitung mata biru yang cocok ({syarat}): {rincian}.",
               f"Jumlah = {' + '.join(str(x) for x in per_merah)} = {banyak}, jadi m = {banyak}."]
    return Inti(teks, str(banyak), pengecoh, langkah)


def _verifikator_dua_dadu(p: Mapping) -> str:
    return str(len([1 for a, b in product(range(1, 7), repeat=2) if _syarat_dadu(p, a, b)]))


def _sampler_dua_dadu_aman(rng) -> Dict:
    p = _sampler_dua_dadu(rng)
    if int(_verifikator_dua_dadu(p)) in (0, 36):
        raise C.ParameterTidakSah("harus ada yang memenuhi dan tidak")
    return p


daftar("kom_dua_dadu", TOPIK, 2, _sampler_dua_dadu_aman, _inti_dua_dadu, _verifikator_dua_dadu)


# --- osn_kom_persegi_ajaib: persegi ajaib 3 x 3 dari sembilan bilangan berurutan ------------------

_LO_SHU = ((2, 7, 6), (9, 5, 1), (4, 3, 8))


def _sampler_persegi_ajaib(rng) -> Dict:
    return {"awal": rng.randint(1, 40), "beda": rng.randint(1, 5), "tanya": rng.randrange(2)}


def _inti_persegi_ajaib(p: Mapping) -> Inti:
    awal, beda = p["awal"], p["beda"]
    angka9 = [awal + beda * i for i in range(9)]
    jumlah = sum(angka9)
    ajaib = jumlah // 3
    daftar_angka = ", ".join(str(x) for x in angka9)
    if p["tanya"]:
        teks = (f"Bilangan {daftar_angka} disusun dalam persegi 3 x 3 sehingga jumlah setiap baris, kolom, dan diagonal "
                f"sama. Berapa jumlah setiap baris itu?")
        kunci = ajaib
        langkah = [f"Jumlah kesembilan bilangan = {jumlah}.", f"Ada 3 baris yang jumlahnya sama: {jumlah} : 3 = {ajaib}."]
        pengecoh = pengecoh_angka([(jumlah, "menjawab jumlah semua bilangan"), (angka9[4], "menjawab bilangan tengah"),
                                   (jumlah // 9 * 2, "salah membagi"), (ajaib + beda, "salah hitung"),
                                   (angka9[0] + angka9[4] + angka9[8] + beda, "salah memilih tiga bilangan")])
    else:
        teks = (f"Bilangan {daftar_angka} disusun dalam persegi 3 x 3 sehingga jumlah setiap baris, kolom, dan diagonal "
                f"sama. Bilangan berapa yang harus berada di kotak tengah?")
        kunci = angka9[4]
        langkah = [f"Jumlah setiap baris = {jumlah} : 3 = {ajaib}.",
                   f"Baris tengah, kolom tengah, dan dua diagonal melewati kotak tengah; jumlah keempatnya = 4 x {ajaib}.",
                   f"Itu sama dengan semua bilangan ({jumlah}) ditambah 3 kali kotak tengah, jadi kotak tengah = "
                   f"(4 x {ajaib} - {jumlah}) : 3 = {kunci}."]
        pengecoh = pengecoh_angka([(angka9[0], "memilih bilangan terkecil"), (angka9[8], "memilih bilangan terbesar"),
                                   (ajaib, "menjawab jumlah baris"), (angka9[3], "salah memilih bilangan tengah"),
                                   (angka9[5], "salah memilih bilangan tengah")])
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_persegi_ajaib(p: Mapping) -> str:
    # Bangun persegi nyata dari pola Lo Shu (bilangan ke-k ditaruh di posisi angka k), lalu periksa semua garis.
    angka9 = [p["awal"] + p["beda"] * i for i in range(9)]
    g = [[angka9[v - 1] for v in baris] for baris in _LO_SHU]
    s = sum(g[0])
    garis = [sum(b) for b in g] + [sum(g[r][c] for r in range(3)) for c in range(3)]
    garis += [g[0][0] + g[1][1] + g[2][2], g[0][2] + g[1][1] + g[2][0]]
    assert all(x == s for x in garis), "bukan persegi ajaib"
    return str(s if p["tanya"] else g[1][1])


daftar("kom_persegi_ajaib", TOPIK, 3, _sampler_persegi_ajaib, _inti_persegi_ajaib, _verifikator_persegi_ajaib)
