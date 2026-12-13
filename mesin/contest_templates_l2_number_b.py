"""Template Bilangan Lomba Level 2, bagian pola, menulis angka, dan syarat (id `bil_l2_`).

Diimpor dari `contest_templates_l2_number`; jangan diimpor sendiri. Verifikator menghitung ulang dengan enumerasi
(menyusun pola satu per satu, menulis bilangan sebagai teks, memeriksa semua bilangan), bukan rumus `bangun`.
"""
from __future__ import annotations

from typing import Dict, List, Mapping

import contest_core as C
from contest_templates_l2_number import BANK, TOPIK, nama_anak, soal_l2

POLA_AWAL = (3, 7)
POLA_TAMBAH = (2, 5)
POLA_KE = (8, 20)
WARNA = ("merah", "biru", "kuning", "hijau")
WARNA_PANJANG = (3, 5)
WARNA_N = (40, 120)
TULIS_N = (30, 150)
DUA_JUMLAH = (4, 15)
DUA_SYARAT = ("puluhan lebih besar", "puluhan lebih kecil", "genap")
SYARAT_JUMLAH = (6, 22)


# --- 6. bil_l2_pola_suku: suku ke-n dan kerja mundur ---------------------------------------

def _sampler_pola_suku(rng) -> Dict:
    return {"a": rng.randint(*POLA_AWAL), "d": rng.randint(*POLA_TAMBAH), "n": rng.randint(*POLA_KE),
            "tanya": rng.choice(("suku", "balik"))}


def _bangun_pola_suku(p: Mapping) -> C.SoalLomba:
    a, d, n = p["a"], p["d"], p["n"]
    x = a + d * (n - 1)
    awal = (f"Gambar ke-1 memakai {a} batang korek, gambar ke-2 memakai {a + d}, gambar ke-3 memakai {a + 2 * d}, "
            f"dan seterusnya selalu bertambah {d}.")
    if p["tanya"] == "suku":
        kunci = str(x)
        pengecoh = C.ambil_pengecoh(kunci, [
            C.Pengecoh(str(a + d * n), "menambah sebanyak n kali, padahal dari gambar ke-1 cukup n - 1 kali"),
            C.Pengecoh(str(d * n), "lupa banyak korek pada gambar pertama"),
            C.Pengecoh(str(a * n), "mengalikan banyak korek gambar pertama dengan n"),
            C.Pengecoh(str(x - d), "kurang satu langkah"),
        ])
        teks = f"{awal} Berapa batang korek pada gambar ke-{n}?"
        langkah = [
            f"Dari gambar ke-1 ke gambar ke-{n} ada {n - 1} kali penambahan.",
            f"{n - 1} x {d} = {d * (n - 1)}.",
            f"{a} + {d * (n - 1)} = {kunci}. Jadi gambar ke-{n} memakai {kunci} batang korek.",
        ]
    else:
        kunci = str(n)
        pengecoh = C.ambil_pengecoh(kunci, [
            C.Pengecoh(str(n - 1), "lupa menambah 1 untuk gambar pertama"),
            C.Pengecoh(str(x // d), "langsung membagi banyak korek dengan penambahannya"),
            C.Pengecoh(str(n + 1), "lebih satu gambar"),
        ])
        teks = f"{awal} Gambar ke berapa yang memakai {x} batang korek?"
        langkah = [
            f"{x} - {a} = {x - a} korek adalah tambahan setelah gambar ke-1.",
            f"{x - a} : {d} = {n - 1} kali penambahan.",
            f"{n - 1} + 1 = {kunci}. Jadi gambar ke-{kunci}.",
        ]
    return soal_l2("bil_l2_pola_suku", C.JENIS_PG, 2, teks, kunci, pengecoh, langkah, p)


def _verifikator_pola_suku(p: Mapping) -> str:
    korek, ke = p["a"], 1
    target = p["a"] + p["d"] * (p["n"] - 1) if p["tanya"] == "balik" else None
    while (target is None and ke < p["n"]) or (target is not None and korek < target):
        korek += p["d"]
        ke += 1
    return str(korek if target is None else ke)


# --- 7. bil_l2_pola_warna: menghitung warna pada rentang manik -----------------------------

def _sampler_pola_warna(rng) -> Dict:
    panjang = rng.randint(*WARNA_PANJANG)
    pola = [rng.choice(WARNA) for _ in range(panjang)]
    awal = rng.randint(5, 30) if rng.random() < 0.5 else 1
    return {"pola": pola, "warna": rng.choice(pola), "awal": awal, "akhir": rng.randint(*WARNA_N)}


def _hitung_sampai(pola: List[str], n: int, warna: str) -> int:
    penuh, sisa = divmod(n, len(pola))
    return penuh * pola.count(warna) + pola[:sisa].count(warna)


def _bangun_pola_warna(p: Mapping) -> C.SoalLomba:
    pola, warna, awal, akhir = list(p["pola"]), p["warna"], p["awal"], p["akhir"]
    if len(set(pola)) < 2 or akhir - awal < 2 * len(pola):
        raise C.ParameterTidakSah("pola terlalu seragam atau rentang terlalu pendek")
    sampai_akhir = _hitung_sampai(pola, akhir, warna)
    sebelum = _hitung_sampai(pola, awal - 1, warna)
    kunci_nilai = sampai_akhir - sebelum
    kunci = str(kunci_nilai)
    per_pola = pola.count(warna)
    banyak = akhir - awal + 1
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(str(sampai_akhir - _hitung_sampai(pola, awal, warna)), "lupa menghitung manik pertama di rentang"),
        C.Pengecoh(str(banyak // len(pola) * per_pola), "hanya menghitung pola penuh, sisa diabaikan"),
        C.Pengecoh(str(sampai_akhir), "menghitung dari manik pertama, bukan dari manik yang diminta")
        if awal > 1 else C.Pengecoh(str(akhir // len(set(pola))), "mengira semua warna sama banyak"),
        C.Pengecoh(str(kunci_nilai + 1), "salah hitung lebih satu"),
        C.Pengecoh(str(kunci_nilai + per_pola), "kelebihan satu pola"),
    ])
    urutan = ", ".join(pola)
    rentang = f"di antara {akhir} manik pertama" if awal == 1 else f"dari manik ke-{awal} sampai manik ke-{akhir}"
    teks = (f"Manik-manik dirangkai dengan pola {urutan}, lalu pola itu berulang terus. "
            f"Ada berapa manik {warna} {rentang}?")
    penuh, sisa = divmod(akhir, len(pola))
    langkah = [
        f"Satu pola ada {len(pola)} manik dan memuat {per_pola} manik {warna}.",
        f"{akhir} : {len(pola)} = {penuh} sisa {sisa}. Pola penuh memberi {penuh} x {per_pola} = {penuh * per_pola}, "
        f"sisa {sisa} manik memberi {pola[:sisa].count(warna)} lagi.",
        f"Sampai manik ke-{akhir} ada {sampai_akhir} manik {warna}.",
    ]
    if awal > 1:
        langkah.append(f"Sampai manik ke-{awal - 1} (sebelum rentang) ada {sebelum} manik {warna}.")
        langkah.append(f"{sampai_akhir} - {sebelum} = {kunci}. Jadi ada {kunci} manik {warna}.")
    else:
        langkah.append(f"Jadi ada {kunci} manik {warna}.")
    return soal_l2("bil_l2_pola_warna", C.JENIS_PG, 3, teks, kunci, pengecoh, langkah, p)


def _verifikator_pola_warna(p: Mapping) -> str:
    return str(sum(1 for ke in range(p["awal"], p["akhir"] + 1)
                   if p["pola"][(ke - 1) % len(p["pola"])] == p["warna"]))


# --- 8. bil_l2_tulis_angka (isian): berapa kali sebuah angka ditulis -----------------------

def _sampler_tulis_angka(rng) -> Dict:
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "n": rng.randint(*TULIS_N), "d": rng.randint(1, 9)}


def _per_tempat(n: int, d: int) -> List[int]:
    """Banyak angka d di tiap tempat (satuan, puluhan, ratusan) saat menulis 1 sampai n."""
    hasil, pangkat = [], 1
    while pangkat <= n:
        tinggi, sekarang, rendah = n // (pangkat * 10), (n // pangkat) % 10, n % pangkat
        banyak = tinggi * pangkat
        if sekarang > d:
            banyak += pangkat
        elif sekarang == d:
            banyak += rendah + 1
        hasil.append(banyak)
        pangkat *= 10
    return hasil


def _bangun_tulis_angka(p: Mapping) -> C.SoalLomba:
    n, d = p["n"], p["d"]
    tempat = _per_tempat(n, d)
    kunci_nilai = sum(tempat)
    kunci = str(kunci_nilai)
    nama = ("satuan", "puluhan", "ratusan")
    ada = [b for b in tempat if b]
    langkah = [f"Hitung terpisah di tempat {', '.join(nama[:len(tempat)])}."]
    if 11 * d <= n:
        langkah[0] += f" Bilangan {d}{d} memuat angka {d} dua kali, jadi dihitung dua kali."
    langkah += [f"Di tempat {nama[i]}: angka {d} ditulis {banyak} kali." for i, banyak in enumerate(tempat) if banyak]
    jumlah = f"{' + '.join(map(str, ada))} = {kunci}. " if len(ada) > 1 else ""
    langkah.append(f"{jumlah}Jadi angka {d} ditulis {kunci} kali.")
    teks = (f"{nama_anak(p)} menulis semua bilangan dari 1 sampai {n}. "
            f"Berapa kali ia menulis angka {d}?")
    return soal_l2("bil_l2_tulis_angka", C.JENIS_ISIAN, 3, teks, kunci, (), langkah, p)


def _verifikator_tulis_angka(p: Mapping) -> str:
    return str("".join(str(x) for x in range(1, p["n"] + 1)).count(str(p["d"])))


# --- 9. bil_l2_dua_angka_hitung: bilangan dua angka dengan dua syarat ----------------------

def _sampler_dua_angka_hitung(rng) -> Dict:
    return {"s": rng.randint(*DUA_JUMLAH), "syarat": rng.choice(DUA_SYARAT)}


def _cocok_syarat(puluhan: int, satuan: int, syarat: str) -> bool:
    if syarat == "puluhan lebih besar":
        return puluhan > satuan
    if syarat == "puluhan lebih kecil":
        return puluhan < satuan
    return satuan % 2 == 0


def _bangun_dua_angka_hitung(p: Mapping) -> C.SoalLomba:
    s, syarat = p["s"], p["syarat"]
    semua = [(t, s - t) for t in range(1, 10) if 0 <= s - t <= 9]
    cocok = [10 * t + u for t, u in semua if _cocok_syarat(t, u, syarat)]
    kunci_nilai = len(cocok)
    if kunci_nilai < 2:
        raise C.ParameterTidakSah("bilangan yang cocok terlalu sedikit")
    kunci = str(kunci_nilai)
    kembar = sum(1 for t, u in semua if t == u)
    kandidat = [C.Pengecoh(str(len(semua)), "mengabaikan syarat kedua")]
    if syarat != "genap":
        kandidat.append(C.Pengecoh(str(kunci_nilai + kembar), "ikut menghitung bilangan yang kedua angkanya sama"))
        kandidat.append(C.Pengecoh(str(len(semua) - kunci_nilai - kembar), "memakai syarat yang terbalik"))
    else:
        kandidat.append(C.Pengecoh(str(len(semua) - kunci_nilai), "menghitung bilangan ganjil"))
    kandidat += [C.Pengecoh(str(kunci_nilai + 1), "salah hitung lebih satu"),
                 C.Pengecoh(str(kunci_nilai - 1), "ada bilangan yang terlewat")]
    pengecoh = C.ambil_pengecoh(kunci, kandidat)
    keterangan = {"puluhan lebih besar": "angka puluhannya lebih besar dari angka satuannya",
                  "puluhan lebih kecil": "angka puluhannya lebih kecil dari angka satuannya",
                  "genap": "bilangannya genap"}[syarat]
    teks = f"Ada berapa bilangan dua angka yang jumlah kedua angkanya {s} dan {keterangan}?"
    langkah = [
        f"Bilangan dua angka dengan jumlah angka {s}: {', '.join(str(10 * t + u) for t, u in semua)}.",
        f"Yang {keterangan}: {', '.join(map(str, cocok))}.",
        f"Jadi ada {kunci} bilangan.",
    ]
    return soal_l2("bil_l2_dua_angka_hitung", C.JENIS_PG, 2, teks, kunci, pengecoh, langkah, p)


def _verifikator_dua_angka_hitung(p: Mapping) -> str:
    hitung = 0
    for n in range(10, 100):
        puluhan, satuan = int(str(n)[0]), int(str(n)[1])
        if puluhan + satuan == p["s"] and _syarat_teks(n, p["syarat"]):
            hitung += 1
    return str(hitung)


def _syarat_teks(n: int, syarat: str) -> bool:
    teks = str(n)
    if syarat == "genap":
        return n % 2 == 0
    return teks[0] > teks[1] if syarat == "puluhan lebih besar" else teks[0] < teks[1]


# --- 10. bil_l2_syarat_genap: terbesar/terkecil dengan tiga syarat sekaligus ---------------

def _sampler_syarat_genap(rng) -> Dict:
    return {"k": rng.randint(*SYARAT_JUMLAH), "urutan": rng.choice(("terbesar", "terkecil")),
            "paritas": rng.choice(("genap", "ganjil"))}


def _bangun_syarat_genap(p: Mapping) -> C.SoalLomba:
    k, urutan, paritas = p["k"], p["urutan"], p["paritas"]
    sisa = 0 if paritas == "genap" else 1
    beda = [100 * a + 10 * b + c for a in range(1, 10) for b in range(10) for c in range(10)
            if a + b + c == k and len({a, b, c}) == 3]
    cocok = [n for n in beda if n % 2 == sisa]
    if len(cocok) < 2:
        raise C.ParameterTidakSah("bilangan yang cocok kurang dari dua")
    terbesar = urutan == "terbesar"
    kunci_nilai = max(cocok) if terbesar else min(cocok)
    kunci = str(kunci_nilai)
    kembar = [100 * a + 10 * b + c for a in range(1, 10) for b in range(10) for c in range(10)
              if a + b + c == k and len({a, b, c}) < 3 and c % 2 == sisa]
    urut = sorted(cocok, reverse=terbesar)
    kandidat = [C.Pengecoh(str(max(beda) if terbesar else min(beda)), f"lupa syarat bilangan {paritas}")]
    if kembar:
        kandidat.append(C.Pengecoh(str(max(kembar) if terbesar else min(kembar)),
                                   "memakai angka yang kembar (melanggar syarat berbeda semua)"))
    kandidat += [C.Pengecoh(str(urut[1]), f"memilih bilangan sah berikutnya, bukan yang {urutan}"),
                 C.Pengecoh(str(min(cocok) if terbesar else max(cocok)), "membalik terbesar dan terkecil")]
    pengecoh = C.ambil_pengecoh(kunci, kandidat)
    teks = (f"Bilangan tiga angka {urutan} yang angkanya berbeda semua, jumlah angkanya {k}, dan bilangannya "
            f"{paritas} adalah ...")
    langkah = [
        f"Ada tiga syarat: angka berbeda semua, jumlah angka {k}, dan bilangan {paritas} (angka satuan {paritas}).",
        f"Coba dari yang {urutan}: {', '.join(map(str, urut[:3]))}, dan seterusnya.",
        f"Jadi bilangan yang dicari adalah {kunci}.",
    ]
    return soal_l2("bil_l2_syarat_genap", C.JENIS_PG, 3, teks, kunci, pengecoh, langkah, p)


def _verifikator_syarat_genap(p: Mapping) -> str:
    sisa = 0 if p["paritas"] == "genap" else 1
    cocok = [n for n in range(100, 1000)
             if len(set(str(n))) == 3 and sum(map(int, str(n))) == p["k"] and n % 2 == sisa]
    return str(max(cocok) if p["urutan"] == "terbesar" else min(cocok))


for _id, _jenis, _tingkat, _s, _b, _v in (
        ("bil_l2_pola_suku", C.JENIS_PG, 2, _sampler_pola_suku, _bangun_pola_suku, _verifikator_pola_suku),
        ("bil_l2_pola_warna", C.JENIS_PG, 3, _sampler_pola_warna, _bangun_pola_warna, _verifikator_pola_warna),
        ("bil_l2_tulis_angka", C.JENIS_ISIAN, 3, _sampler_tulis_angka, _bangun_tulis_angka,
         _verifikator_tulis_angka),
        ("bil_l2_dua_angka_hitung", C.JENIS_PG, 2, _sampler_dua_angka_hitung, _bangun_dua_angka_hitung,
         _verifikator_dua_angka_hitung),
        ("bil_l2_syarat_genap", C.JENIS_PG, 3, _sampler_syarat_genap, _bangun_syarat_genap,
         _verifikator_syarat_genap)):
    C.daftarkan(C.Template(id=_id, topik=TOPIK, jenis=_jenis, tingkat=_tingkat, sampler=_s, bangun=_b,
                           verifikator=_v, bank=BANK))
