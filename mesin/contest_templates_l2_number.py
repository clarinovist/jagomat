"""Template Bilangan Lomba Level 2 (pengembangan), bagian kartu, nilai angka, dan pasangan (id `bil_l2_`).

Bank `lomba_level_2`: materi sama dengan Level 1, tetapi cara berpikirnya naik satu tingkat (menukar kartu,
kerja mundur dengan syarat, mendaftar kemungkinan, jebakan angka 0). Bagian pola, menulis angka, dan syarat ada di
`contest_templates_l2_number_b`. Verifikator menghitung ulang dengan enumerasi, bukan rumus `bangun`.
"""
from __future__ import annotations

import itertools
from typing import Dict, List, Mapping, Sequence

import contest_core as C

TOPIK = "bilangan"
BANK = C.BANK_LEVEL_2
NILAI_KARTU = (100, 10, 1)
TUKAR_RATUSAN = (1, 6)
TUKAR_PULUHAN = (10, 18)
TUKAR_SATUAN = (1, 18)
SEDIKIT_BILANGAN = (120, 999)
KEMBAR_POSISI = ((3, 0), (3, 1), (3, 2), (2, 0), (2, 1), (1, 0))   # pangkat sepuluh (kiri, kanan)
PASANGAN_AWAL = (1, 5)
PASANGAN_PANJANG = (5, 9)
PASANGAN_SYARAT = ("genap", "ganjil")
NOL_ANGKA_LAIN = 3


def nama_anak(p: Mapping) -> str:
    return C.NAMA_ANAK[p["nama"] % len(C.NAMA_ANAK)]


def titik_ribuan(n: int) -> str:
    """4747 -> "4.747" (penulisan bilangan di soal; kunci dan pilihan tetap tanpa titik)."""
    return f"{n:,}".replace(",", ".")


def soal_l2(template_id: str, jenis: str, tingkat: int, teks: str, kunci: str,
            pengecoh, pembahasan: Sequence[str], p: Mapping) -> C.SoalLomba:
    return C.SoalLomba(template_id=template_id, topik=TOPIK, jenis=jenis, tingkat=tingkat,
                       teks=teks, svg="", kunci=kunci, pengecoh=pengecoh,
                       pembahasan=tuple(pembahasan), parameter=C.kanonik(p), nilai=int(kunci))


# --- 1. bil_l2_kartu_tukar: kartu lebih dari 9 harus ditukar ke tempat berikutnya ----------

def _sampler_kartu_tukar(rng) -> Dict:
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "r": rng.randint(*TUKAR_RATUSAN),
            "pu": rng.randint(*TUKAR_PULUHAN), "sa": rng.randint(*TUKAR_SATUAN)}


def _bangun_kartu_tukar(p: Mapping) -> C.SoalLomba:
    r, pu, sa = p["r"], p["pu"], p["sa"]
    kunci_nilai = 100 * r + 10 * pu + sa
    kunci = str(kunci_nilai)
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(f"{r}{pu}{sa}", "menulis banyak kartu berjajar tanpa menukar 10 kartu menjadi 1 kartu berikutnya"),
        C.Pengecoh(str(100 * r + 10 * (pu % 10) + sa % 10), "hanya menulis angka satuan dari banyak kartu (lupa menyimpan)"),
        C.Pengecoh(str(100 * r + pu + sa), "menganggap kartu 10 bernilai 1"),
        C.Pengecoh(str(r + pu + sa), "menjumlah banyak kartu, bukan nilainya"),
        C.Pengecoh(str(kunci_nilai + 10), "salah hitung puluhan"),
    ])
    teks = (f"{nama_anak(p)} punya {r} kartu bernilai 100, {pu} kartu bernilai 10, dan {sa} kartu bernilai 1. "
            f"Berapa jumlah nilai semua kartunya?")
    langkah = [
        f"{r} kartu 100 bernilai {100 * r}.",
        f"{pu} kartu 10 bernilai {10 * pu}. Ingat: 10 kartu 10 sama dengan 1 kartu 100.",
        f"{sa} kartu 1 bernilai {sa}.",
        f"{100 * r} + {10 * pu} + {sa} = {kunci}. Jadi nilainya {kunci}.",
    ]
    return soal_l2("bil_l2_kartu_tukar", C.JENIS_PG, 1, teks, kunci, pengecoh, langkah, p)


def _verifikator_kartu_tukar(p: Mapping) -> str:
    kartu = [100] * p["r"] + [10] * p["pu"] + [1] * p["sa"]
    total = 0
    for nilai in kartu:
        total += nilai
    return str(total)


# --- 2. bil_l2_kartu_sedikit: paling sedikit kartu bila kartu 100 terbatas ----------------

def _sampler_kartu_sedikit(rng) -> Dict:
    n = rng.randint(*SEDIKIT_BILANGAN)
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "n": n, "m": rng.randint(0, n // 100 - 1)}


def _bangun_kartu_sedikit(p: Mapping) -> C.SoalLomba:
    n, m = p["n"], p["m"]
    sisa = n - 100 * m
    puluhan, satuan = sisa // 10, n % 10
    kunci_nilai = m + puluhan + satuan
    kunci = str(kunci_nilai)
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(str(n // 100 + (n // 10) % 10 + satuan), "mengabaikan bahwa kartu 100 terbatas"),
        C.Pengecoh(str(m + puluhan), "lupa menghitung kartu 1"),
        C.Pengecoh(str(n // 10 + satuan), "tidak memakai kartu 100 sama sekali"),
        C.Pengecoh(str(kunci_nilai + 1), "salah hitung lebih satu"),
        C.Pengecoh(str(kunci_nilai - 1), "salah hitung kurang satu"),
    ])
    batas = "tidak ada kartu 100" if m == 0 else f"kartu 100 hanya ada {m}"
    teks = (f"{nama_anak(p)} ingin membentuk bilangan {n} dengan kartu bernilai 100, 10, dan 1. "
            f"Kartu 10 dan kartu 1 tersedia banyak, tetapi {batas}. Paling sedikit berapa kartu yang ia perlukan?")
    langkah = ["Supaya kartunya sedikit, pakai kartu bernilai besar sebanyak mungkin."]
    if m:
        langkah.append(f"Kartu 100 dipakai semua: {m} kartu bernilai {100 * m}.")
    langkah += [
        f"Sisa {sisa} dibentuk dengan {puluhan} kartu 10 dan {satuan} kartu 1.",
        f"{m} + {puluhan} + {satuan} = {kunci}. Jadi paling sedikit {kunci} kartu.",
    ]
    return soal_l2("bil_l2_kartu_sedikit", C.JENIS_PG, 2, teks, kunci, pengecoh, langkah, p)


def _verifikator_kartu_sedikit(p: Mapping) -> str:
    n, terbaik = p["n"], None
    for ratus in range(p["m"] + 1):
        for puluh in range(n // 10 + 1):
            satu = n - 100 * ratus - 10 * puluh
            if satu >= 0 and (terbaik is None or ratus + puluh + satu < terbaik):
                terbaik = ratus + puluh + satu
    return str(terbaik)


# --- 3. bil_l2_nilai_kembar: selisih nilai dua angka kembar --------------------------------

def _sampler_nilai_kembar(rng) -> Dict:
    d = rng.randint(1, 9)
    kiri, kanan = rng.choice(KEMBAR_POSISI)
    lain = [x for x in range(10) if x != d]
    angka = []
    for pangkat in (3, 2, 1, 0):
        if pangkat in (kiri, kanan):
            angka.append(d)
        else:
            angka.append(rng.choice([x for x in lain if x or pangkat != 3]))
    return {"angka": angka, "d": d}


def _posisi_kembar(angka: Sequence[int], d: int) -> "tuple[int, int]":
    pangkat = [3 - i for i, x in enumerate(angka) if x == d]
    if len(pangkat) != 2:
        raise C.ParameterTidakSah("angka kembar harus tepat dua")
    return pangkat[0], pangkat[1]


def _bangun_nilai_kembar(p: Mapping) -> C.SoalLomba:
    angka, d = p["angka"], p["d"]
    kiri, kanan = _posisi_kembar(angka, d)
    nilai_kiri, nilai_kanan = d * 10 ** kiri, d * 10 ** kanan
    kunci_nilai = nilai_kiri - nilai_kanan
    kunci = str(kunci_nilai)
    bilangan = int("".join(map(str, angka)))
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(str(nilai_kiri + nilai_kanan), "menjumlah, padahal diminta selisih"),
        C.Pengecoh(str(nilai_kiri), "hanya menulis nilai angka yang kiri"),
        C.Pengecoh(str(nilai_kiri - d), "menganggap angka kanan selalu di tempat satuan"),
        C.Pengecoh(str(10 ** kiri - 10 ** kanan), "lupa mengalikan dengan angkanya"),
        C.Pengecoh(str(kunci_nilai + d), "salah hitung saat mengurangkan"),
    ])
    teks = (f"Pada bilangan {titik_ribuan(bilangan)}, angka {d} muncul dua kali. "
            f"Selisih nilai angka {d} yang di kiri dan angka {d} yang di kanan adalah ...")
    nama = {3: "ribuan", 2: "ratusan", 1: "puluhan", 0: "satuan"}
    langkah = [
        f"Angka {d} yang kiri ada di tempat {nama[kiri]}, nilainya {nilai_kiri}.",
        f"Angka {d} yang kanan ada di tempat {nama[kanan]}, nilainya {nilai_kanan}.",
        f"{nilai_kiri} - {nilai_kanan} = {kunci}. Jadi selisihnya {kunci}.",
    ]
    return soal_l2("bil_l2_nilai_kembar", C.JENIS_PG, 1, teks, kunci, pengecoh, langkah, p)


def _verifikator_nilai_kembar(p: Mapping) -> str:
    teks = "".join(map(str, p["angka"]))
    nilai = [int(huruf + "0" * (len(teks) - 1 - i)) for i, huruf in enumerate(teks) if huruf == str(p["d"])]
    return str(max(nilai) - min(nilai))


# --- 4. bil_l2_pasangan_kartu (isian): banyak pasangan dua kartu dengan jumlah genap/ganjil --

def _sampler_pasangan_kartu(rng) -> Dict:
    awal = rng.randint(*PASANGAN_AWAL)
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "a": awal,
            "b": awal + rng.randint(*PASANGAN_PANJANG) - 1, "syarat": rng.choice(PASANGAN_SYARAT)}


def _pasang(k: int) -> int:
    return k * (k - 1) // 2


def _bangun_pasangan_kartu(p: Mapping) -> C.SoalLomba:
    a, b, syarat = p["a"], p["b"], p["syarat"]
    ganjil = [x for x in range(a, b + 1) if x % 2]
    genap = [x for x in range(a, b + 1) if x % 2 == 0]
    if syarat == "genap":
        gg, ee = _pasang(len(ganjil)), _pasang(len(genap))
        kunci_nilai = gg + ee
        inti = [
            "Jumlah dua bilangan genap bila keduanya ganjil atau keduanya genap.",
            f"Kartu ganjil: {', '.join(map(str, ganjil))}. Pasangan ganjil-ganjil ada {gg}.",
            f"Kartu genap: {', '.join(map(str, genap))}. Pasangan genap-genap ada {ee}.",
            f"{gg} + {ee} = {kunci_nilai}. Jadi ada {kunci_nilai} cara.",
        ]
    else:
        kunci_nilai = len(ganjil) * len(genap)
        inti = [
            "Jumlah dua bilangan ganjil bila satu kartu ganjil dan satu kartu genap.",
            f"Kartu ganjil ada {len(ganjil)}: {', '.join(map(str, ganjil))}.",
            f"Kartu genap ada {len(genap)}: {', '.join(map(str, genap))}.",
            f"{len(ganjil)} x {len(genap)} = {kunci_nilai}. Jadi ada {kunci_nilai} cara.",
        ]
    if kunci_nilai < 1:
        raise C.ParameterTidakSah("tidak ada pasangan")
    teks = (f"Ada kartu bernomor {a} sampai {b}, masing-masing satu kartu. {nama_anak(p)} mengambil dua kartu "
            f"sekaligus. Ada berapa cara mengambil dua kartu yang jumlah nomornya {syarat}? "
            f"(Mengambil 2 dan 5 sama dengan mengambil 5 dan 2.)")
    langkah = ["Pasangan tidak memperhatikan urutan, jadi setiap pasangan dihitung sekali."] + inti
    kunci = str(kunci_nilai)
    return soal_l2("bil_l2_pasangan_kartu", C.JENIS_ISIAN, 2, teks, kunci, (), langkah, p)


def _verifikator_pasangan_kartu(p: Mapping) -> str:
    sisa = 0 if p["syarat"] == "genap" else 1
    return str(sum(1 for x, y in itertools.combinations(range(p["a"], p["b"] + 1), 2) if (x + y) % 2 == sisa))


# --- 5. bil_l2_selisih_nol: terbesar - terkecil dari empat kartu termasuk 0 ----------------

def _sampler_selisih_nol(rng) -> Dict:
    return {"kartu": sorted([0] + rng.sample(range(1, 10), NOL_ANGKA_LAIN))}


def _bangun_selisih_nol(p: Mapping) -> C.SoalLomba:
    kartu = list(p["kartu"])
    turun = sorted(kartu, reverse=True)
    bukan_nol = sorted(x for x in kartu if x)
    terbesar = 100 * turun[0] + 10 * turun[1] + turun[2]
    terkecil = 100 * bukan_nol[0] + bukan_nol[1]          # angka nol di puluhan
    kunci_nilai = terbesar - terkecil
    kunci = str(kunci_nilai)
    nol_depan = 10 * bukan_nol[0] + bukan_nol[1]
    tanpa_nol = 100 * bukan_nol[0] + 10 * bukan_nol[1] + bukan_nol[2]
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(str(terbesar - nol_depan), "menaruh 0 di depan, padahal bilangan tiga angka tidak boleh diawali 0"),
        C.Pengecoh(str(terbesar - tanpa_nol), "tidak memakai kartu 0 untuk bilangan terkecil"),
        C.Pengecoh(str(terbesar + terkecil), "menjumlah, padahal diminta selisih"),
        C.Pengecoh(str(terkecil), "hanya menulis bilangan terkecil"),
    ])
    teks = (f"Ada empat kartu angka: {', '.join(map(str, kartu))}. Dari kartu itu dibuat bilangan tiga angka "
            f"(setiap kartu dipakai paling banyak sekali, angka 0 tidak boleh di depan). "
            f"Berapa selisih bilangan terbesar dan terkecil yang bisa dibuat?")
    langkah = [
        f"Terbesar: angka paling besar di depan, jadi {terbesar}.",
        f"Terkecil: angka bukan nol terkecil di depan, lalu 0, lalu angka berikutnya, jadi {terkecil}.",
        f"{terbesar} - {terkecil} = {kunci}. Jadi selisihnya {kunci}.",
    ]
    return soal_l2("bil_l2_selisih_nol", C.JENIS_PG, 2, teks, kunci, pengecoh, langkah, p)


def _verifikator_selisih_nol(p: Mapping) -> str:
    semua: List[int] = []
    for urutan in itertools.permutations(p["kartu"], 3):
        if urutan[0] != 0:
            semua.append(int("".join(map(str, urutan))))
    return str(max(semua) - min(semua))


for _id, _jenis, _tingkat, _s, _b, _v in (
        ("bil_l2_kartu_tukar", C.JENIS_PG, 1, _sampler_kartu_tukar, _bangun_kartu_tukar, _verifikator_kartu_tukar),
        ("bil_l2_kartu_sedikit", C.JENIS_PG, 2, _sampler_kartu_sedikit, _bangun_kartu_sedikit,
         _verifikator_kartu_sedikit),
        ("bil_l2_nilai_kembar", C.JENIS_PG, 1, _sampler_nilai_kembar, _bangun_nilai_kembar,
         _verifikator_nilai_kembar),
        ("bil_l2_pasangan_kartu", C.JENIS_ISIAN, 2, _sampler_pasangan_kartu, _bangun_pasangan_kartu,
         _verifikator_pasangan_kartu),
        ("bil_l2_selisih_nol", C.JENIS_PG, 2, _sampler_selisih_nol, _bangun_selisih_nol, _verifikator_selisih_nol)):
    C.daftarkan(C.Template(id=_id, topik=TOPIK, jenis=_jenis, tingkat=_tingkat, sampler=_s, bangun=_b,
                           verifikator=_v, bank=BANK))

import contest_templates_l2_number_b  # noqa: E402,F401  (bagian b terdaftar bersama bagian ini)
