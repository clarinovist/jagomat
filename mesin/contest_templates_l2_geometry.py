"""Template Bangun Lomba Level 2 (pengembangan), bagian menghitung bangun pada papan dan susunan (id `bgn_l2_`).

Materi sama dengan Level 1 (persegi di papan, segitiga bergaris, kubus bertumpuk, keliling susunan), tetapi naik tingkat:
semua ukuran persegi, persegi panjang, kubus dicat, susunan dengan keliling paling kecil/besar. Bagian bangun ruang
terpotong, prisma/limas, dan banyak sisi kerja mundur ada di `contest_templates_l2_geometry_b`.
Verifikator menghitung dengan enumerasi posisi satu per satu, bukan rumus `bangun`.
"""
from __future__ import annotations

import itertools
from typing import Dict, Mapping, Sequence

import contest_core as C

TOPIK = "bangun"
BANK = C.BANK_LEVEL_2
PAPAN = (2, 5)
KUBUS_N = (3, 8)
CAT_SISI = (0, 1, 2, 3, 4)   # 4 = terkena cat paling sedikit satu sisi
SISI_SATUAN = (1, 2, 3, 4, 5)
SUSUN_K = (6, 8, 10, 12, 16, 18, 20, 24, 30, 36)


def soal_bgn(template_id: str, jenis: str, tingkat: int, teks: str, kunci: str, pengecoh,
             pembahasan: Sequence[str], p: Mapping) -> C.SoalLomba:
    return C.SoalLomba(template_id=template_id, topik=TOPIK, jenis=jenis, tingkat=tingkat, teks=teks, svg="",
                       kunci=kunci, pengecoh=pengecoh, pembahasan=tuple(pembahasan), parameter=C.kanonik(p),
                       nilai=int(kunci))


# --- 1. bgn_l2_persegi_papan: semua persegi (semua ukuran) pada papan m x n -------------------

def _sampler_persegi_papan(rng) -> Dict:
    return {"m": rng.randint(*PAPAN), "n": rng.randint(*PAPAN), "ukuran": rng.choice((0, 0, 2, 3))}


def _bangun_persegi_ukuran(p: Mapping) -> C.SoalLomba:
    m, n, k = p["m"], p["n"], p["ukuran"]
    if k > min(m, n):
        raise C.ParameterTidakSah("ukuran lebih besar dari papan")
    kunci_nilai = (m - k + 1) * (n - k + 1)
    kunci = str(kunci_nilai)
    total = sum((m - j + 1) * (n - j + 1) for j in range(1, min(m, n) + 1))
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(str((m - k) * (n - k)), "lupa menambah 1 saat menggeser persegi"),
        C.Pengecoh(str((m // k) * (n // k)), "hanya menghitung persegi yang tidak bertumpuk"),
        C.Pengecoh(str(total), "menghitung persegi semua ukuran"),
        C.Pengecoh(str(m * n), "menghitung kotak kecil"),
        C.Pengecoh(str(kunci_nilai + 1), "lebih satu"),
    ])
    teks = (f"Sebuah papan dibagi menjadi {m} baris dan {n} kolom kotak kecil yang sama besar. Ada berapa persegi "
            f"berukuran {k} x {k} kotak pada papan itu? (Persegi boleh saling bertumpuk.)")
    langkah = [f"Persegi {k} x {k} bisa digeser mendatar ke {n - k + 1} posisi dan tegak ke {m - k + 1} posisi.",
               f"{n - k + 1} x {m - k + 1} = {kunci}. Jadi ada {kunci} persegi."]
    return soal_bgn("bgn_l2_persegi_papan", C.JENIS_PG, 2, teks, kunci, pengecoh, langkah, p)


def _bangun_persegi_papan(p: Mapping) -> C.SoalLomba:
    if p["ukuran"]:
        return _bangun_persegi_ukuran(p)
    m, n = p["m"], p["n"]
    per_ukuran = [(k, (m - k + 1) * (n - k + 1)) for k in range(1, min(m, n) + 1)]
    kunci_nilai = sum(b for _, b in per_ukuran)
    kunci = str(kunci_nilai)
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(str(m * n), "hanya menghitung persegi kecil"),
        C.Pengecoh(str(m * n + 1), "persegi kecil ditambah persegi besar saja"),
        C.Pengecoh(str(kunci_nilai - per_ukuran[-1][1]), "lupa persegi paling besar"),
        C.Pengecoh(str(kunci_nilai + 1), "lebih satu"),
        C.Pengecoh(str(kunci_nilai - 1), "kurang satu"),
    ])
    teks = (f"Sebuah papan dibagi menjadi {m} baris dan {n} kolom kotak kecil yang sama besar. "
            f"Ada berapa persegi seluruhnya (semua ukuran) pada papan itu?")
    langkah = [f"Persegi {k} x {k} kotak: {b} buah." for k, b in per_ukuran]
    langkah.append(f"{' + '.join(str(b) for _, b in per_ukuran)} = {kunci}. Jadi ada {kunci} persegi.")
    return soal_bgn("bgn_l2_persegi_papan", C.JENIS_PG, 2, teks, kunci, pengecoh, langkah[-8:], p)


def _verifikator_persegi_papan(p: Mapping) -> str:
    hitung = 0
    for baris, kolom, sisi in itertools.product(range(p["m"]), range(p["n"]), range(1, 6)):
        if baris + sisi <= p["m"] and kolom + sisi <= p["n"] and p["ukuran"] in (0, sisi):
            hitung += 1
    return str(hitung)


# --- 2. bgn_l2_persegi_panjang: semua persegi panjang pada papan (termasuk persegi) -----------

def _sampler_persegi_panjang(rng) -> Dict:
    return {"m": rng.randint(1, 5), "n": rng.randint(2, 6), "bukan_persegi": rng.choice((0, 1))}


def _bangun_persegi_panjang(p: Mapping) -> C.SoalLomba:
    m, n = p["m"], p["n"]
    pilih_baris, pilih_kolom = (m + 1) * m // 2, (n + 1) * n // 2
    semua = pilih_baris * pilih_kolom
    persegi = sum((m - k + 1) * (n - k + 1) for k in range(1, min(m, n) + 1))
    bukan = p["bukan_persegi"]
    kunci_nilai = semua - persegi if bukan else semua
    kunci = str(kunci_nilai)
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(str(m * n), "hanya menghitung kotak kecil"),
        C.Pengecoh(str(persegi), "hanya menghitung persegi"),
        C.Pengecoh(str(semua if bukan else semua - persegi),
                   "ikut menghitung persegi" if bukan else "tidak menghitung persegi sebagai persegi panjang"),
        C.Pengecoh(str(pilih_baris + pilih_kolom), "menjumlah, padahal harus dikali"),
        C.Pengecoh(str(kunci_nilai + 1), "lebih satu"),
    ])
    syarat = ("yang BUKAN persegi" if bukan else "seluruhnya (persegi juga termasuk persegi panjang)")
    teks = (f"Sebuah papan dibagi menjadi {m} baris dan {n} kolom kotak kecil. Ada berapa persegi panjang "
            f"{syarat} pada papan itu?")
    langkah = [
        "Persegi panjang ditentukan oleh 2 garis mendatar dan 2 garis tegak.",
        f"Ada {m + 1} garis mendatar, cara memilih 2 garis: {pilih_baris}.",
        f"Ada {n + 1} garis tegak, cara memilih 2 garis: {pilih_kolom}.",
        f"{pilih_baris} x {pilih_kolom} = {semua} persegi panjang termasuk persegi.",
    ]
    if bukan:
        langkah.append(f"Persegi ada {persegi}, jadi yang bukan persegi {semua} - {persegi} = {kunci}.")
    langkah.append(f"Jadi jawabannya {kunci}.")
    return soal_bgn("bgn_l2_persegi_panjang", C.JENIS_PG, 3, teks, kunci, pengecoh, langkah, p)


def _verifikator_persegi_panjang(p: Mapping) -> str:
    hitung = 0
    for atas, bawah in itertools.combinations(range(p["m"] + 1), 2):
        for kiri, kanan in itertools.combinations(range(p["n"] + 1), 2):
            if not (p["bukan_persegi"] and bawah - atas == kanan - kiri):
                hitung += 1
    return str(hitung)


# --- 3. bgn_l2_segitiga_garis (isian): segitiga dengan garis dari puncak ----------------------

def _sampler_segitiga_garis(rng) -> Dict:
    return {"k": rng.randint(1, 10), "datar": rng.choice((0, 1, 2))}


def _bangun_segitiga_garis(p: Mapping) -> C.SoalLomba:
    k, datar = p["k"], p["datar"]
    garis = k + 2
    satu_lapis = garis * (garis - 1) // 2
    kunci_nilai = satu_lapis * (datar + 1)
    kunci = str(kunci_nilai)
    tambahan = (f" Lalu ditarik {datar} garis mendatar sejajar alas yang memotong semua garis itu." if datar else "")
    teks = (f"Di dalam sebuah segitiga ditarik {k} garis dari titik puncak ke alas.{tambahan} "
            f"Ada berapa segitiga seluruhnya pada gambar itu?")
    langkah = [
        f"Dari puncak ada {garis} garis (2 sisi segitiga dan {k} garis di dalam).",
        f"Setiap 2 garis dari puncak bersama alas membentuk satu segitiga: {satu_lapis} segitiga.",
    ]
    if datar:
        langkah.append(f"Setiap garis mendatar menjadi alas baru, jadi ada {datar + 1} lapis: "
                       f"{datar + 1} x {satu_lapis} = {kunci}.")
    langkah.append(f"Jadi ada {kunci} segitiga.")
    return soal_bgn("bgn_l2_segitiga_garis", C.JENIS_ISIAN, 2, teks, kunci, (), langkah, p)


def _verifikator_segitiga_garis(p: Mapping) -> str:
    garis = range(p["k"] + 2)
    alas = len(range(p["datar"] + 1))
    return str(sum(1 for _ in itertools.combinations(garis, 2)) * alas)


# --- 4. bgn_l2_kubus_cat: kubus besar dicat lalu dipotong -------------------------------------

def _sampler_kubus_cat(rng) -> Dict:
    return {"n": rng.randint(*KUBUS_N), "c": rng.choice(CAT_SISI)}


def _hitung_cat(n: int) -> Dict[int, int]:
    dalam = n - 2
    return {3: 8, 2: 12 * dalam, 1: 6 * dalam * dalam, 0: dalam ** 3, 4: n ** 3 - dalam ** 3}


def _bangun_kubus_cat(p: Mapping) -> C.SoalLomba:
    n, c = p["n"], p["c"]
    per_sisi = _hitung_cat(n)
    kunci = str(per_sisi[c])
    nama = {0: "tidak terkena cat sama sekali", 1: "terkena cat tepat pada 1 sisi",
            2: "terkena cat tepat pada 2 sisi", 3: "terkena cat pada 3 sisi",
            4: "terkena cat (paling sedikit satu sisi)"}
    kandidat = [C.Pengecoh(str(v), f"menghitung kubus yang {nama[s]}") for s, v in per_sisi.items() if s != c]
    kandidat += [C.Pengecoh(str(n ** 3), "menghitung semua kubus kecil"),
                 C.Pengecoh(str(6 * n * n), "menghitung semua kotak di permukaan"),
                 C.Pengecoh(str(per_sisi[c] + 1), "lebih satu")]
    pengecoh = C.ambil_pengecoh(kunci, kandidat)
    teks = (f"Sebuah kubus besar disusun dari {n ** 3} kubus kecil ({n} x {n} x {n}). Seluruh permukaan luar "
            f"kubus besar dicat, lalu dibongkar lagi. Ada berapa kubus kecil yang {nama[c]}?")
    alasan = {3: "Kubus di pojok terkena 3 sisi, dan kubus mana pun punya 8 pojok.",
              2: f"Kubus di rusuk (bukan pojok) terkena 2 sisi: tiap rusuk ada {n - 2}, ada 12 rusuk.",
              1: f"Kubus di tengah tiap sisi terkena 1 sisi: {n - 2} x {n - 2} per sisi, ada 6 sisi.",
              0: f"Kubus di bagian dalam tidak terkena cat: {n - 2} x {n - 2} x {n - 2}.",
              4: f"Lebih mudah dari kebalikannya: semua {n ** 3} dikurangi yang di dalam {(n - 2) ** 3}."}
    langkah = [alasan[c], f"Jadi ada {kunci} kubus kecil."]
    return soal_bgn("bgn_l2_kubus_cat", C.JENIS_PG, 3, teks, kunci, pengecoh, langkah, p)


def _verifikator_kubus_cat(p: Mapping) -> str:
    n = p["n"]
    hitung = 0
    for x, y, z in itertools.product(range(n), repeat=3):
        sisi = sum(1 for v in (x, y, z) if v in (0, n - 1))
        hitung += (sisi >= 1) if p["c"] == 4 else (sisi == p["c"])
    return str(hitung)


# --- 5. bgn_l2_keliling_susun: susunan persegi dengan keliling paling kecil/besar ------------

def _sampler_keliling_susun(rng) -> Dict:
    return {"k": rng.choice(SUSUN_K), "s": rng.choice(SISI_SATUAN), "tanya": rng.choice(("kecil", "besar"))}


def _bangun_keliling_susun(p: Mapping) -> C.SoalLomba:
    k, s, kecil = p["k"], p["s"], p["tanya"] == "kecil"
    pasang = [(a, k // a) for a in range(1, k + 1) if k % a == 0 and a <= k // a]
    keliling = {(a, b): 2 * (a + b) * s for a, b in pasang}
    pilih = min(keliling, key=keliling.get) if kecil else max(keliling, key=keliling.get)
    kunci = str(keliling[pilih])
    kandidat = [C.Pengecoh(str(v), f"memakai susunan {a} x {b}") for (a, b), v in keliling.items() if (a, b) != pilih]
    kandidat += [C.Pengecoh(str(4 * s * k), "menjumlah keliling semua persegi terpisah"),
                 C.Pengecoh(str(k * s), "menghitung luas, bukan keliling")]
    pengecoh = C.ambil_pengecoh(kunci, kandidat)
    teks = (f"{k} persegi kecil bersisi {s} cm disusun rapat tanpa celah menjadi sebuah persegi panjang. "
            f"Berapa cm keliling paling {kecil and 'kecil' or 'besar'} yang mungkin?")
    langkah = [f"Susunan yang mungkin: " + ", ".join(f"{a} x {b}" for a, b in pasang) + ".",
               "Keliling = 2 x (panjang + lebar).",
               f"Paling {'kecil' if kecil else 'besar'}: susunan {pilih[0]} x {pilih[1]}, "
               f"keliling 2 x ({pilih[0] * s} + {pilih[1] * s}) = {kunci}. Jadi {kunci} cm."]
    return soal_bgn("bgn_l2_keliling_susun", C.JENIS_PG, 2, teks, kunci, pengecoh, langkah, p)


def _verifikator_keliling_susun(p: Mapping) -> str:
    keliling = []
    for baris in range(1, p["k"] + 1):
        if p["k"] % baris:
            continue
        kotak = {(i, j) for i in range(baris) for j in range(p["k"] // baris)}
        tepi = sum(1 for (i, j) in kotak for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (i + di, j + dj) not in kotak)
        keliling.append(tepi * p["s"])
    return str(min(keliling) if p["tanya"] == "kecil" else max(keliling))


for _id, _jenis, _tingkat, _s, _b, _v in (
        ("bgn_l2_persegi_papan", C.JENIS_PG, 2, _sampler_persegi_papan, _bangun_persegi_papan,
         _verifikator_persegi_papan),
        ("bgn_l2_persegi_panjang", C.JENIS_PG, 3, _sampler_persegi_panjang, _bangun_persegi_panjang,
         _verifikator_persegi_panjang),
        ("bgn_l2_segitiga_garis", C.JENIS_ISIAN, 2, _sampler_segitiga_garis, _bangun_segitiga_garis,
         _verifikator_segitiga_garis),
        ("bgn_l2_kubus_cat", C.JENIS_PG, 3, _sampler_kubus_cat, _bangun_kubus_cat, _verifikator_kubus_cat),
        ("bgn_l2_keliling_susun", C.JENIS_PG, 2, _sampler_keliling_susun, _bangun_keliling_susun,
         _verifikator_keliling_susun)):
    C.daftarkan(C.Template(id=_id, topik=TOPIK, jenis=_jenis, tingkat=_tingkat, sampler=_s, bangun=_b,
                           verifikator=_v, bank=BANK))

import contest_templates_l2_geometry_b  # noqa: E402,F401  (bagian b terdaftar bersama bagian ini)
