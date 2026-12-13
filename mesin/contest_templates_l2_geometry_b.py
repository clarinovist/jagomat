"""Template Bangun Lomba Level 2, bagian bangun ruang terpotong, prisma/limas, banyak sisi, dan tempel persegi.

Diimpor dari `contest_templates_l2_geometry`; jangan diimpor sendiri. Verifikator membangun bendanya (daftar titik dan
rusuk) atau mencoba semua kemungkinan, bukan rumus `bangun`.
"""
from __future__ import annotations

import itertools
from typing import Dict, Mapping

import contest_core as C
from contest_templates_l2_geometry import BANK, SISI_SATUAN, TOPIK, soal_bgn

BAGIAN = ("titik sudut", "rusuk", "sisi")
NAMA_SEGI = {3: "segitiga", 4: "segi empat", 5: "segi lima", 6: "segi enam", 7: "segi tujuh", 8: "segi delapan"}
BANGUN_DATAR = (("segitiga", 3), ("persegi", 4), ("segi lima", 5), ("segi enam", 6))


# --- 6. bgn_l2_potong_pojok: kubus/balok yang pojoknya dipotong --------------------------------

def _sampler_potong_pojok(rng) -> Dict:
    return {"benda": rng.choice(("kubus", "balok")), "k": rng.randint(1, 8), "tanya": rng.randrange(3)}


def _bangun_potong_pojok(p: Mapping) -> C.SoalLomba:
    k, tanya = p["k"], p["tanya"]
    awal = (8, 12, 6)
    akhir = (8 + 2 * k, 12 + 3 * k, 6 + k)
    kunci = str(akhir[tanya])
    nama = BAGIAN[tanya]
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(str(awal[tanya]), "mengira memotong pojok tidak mengubah apa pun"),
        C.Pengecoh(str(awal[tanya] - k), "mengira pojok yang dipotong hilang begitu saja"),
        C.Pengecoh(str(awal[tanya] + 3 * k if tanya != 1 else awal[tanya] + 2 * k), "salah menghitung tambahan per potongan"),
        C.Pengecoh(str(akhir[tanya] + 1), "lebih satu"),
        C.Pengecoh(str(awal[tanya] + k), "menambah satu per potongan"),
    ])
    teks = (f"Sebuah {p['benda']} dipotong miring kecil pada {k} pojoknya (setiap potongan hanya memotong satu pojok "
            f"dan membuat bidang segitiga baru). Berapa banyak {nama} bangun ruang yang baru?")
    langkah = [
        f"Awalnya {p['benda']} punya 8 titik sudut, 12 rusuk, dan 6 sisi.",
        "Setiap potongan: 1 titik sudut hilang diganti 3 titik baru (+2), muncul 3 rusuk baru (+3), dan 1 sisi baru (+1).",
        f"{nama.capitalize()}: {awal[tanya]} + {k} x {(2, 3, 1)[tanya]} = {kunci}. Jadi ada {kunci} {nama}.",
    ]
    return soal_bgn("bgn_l2_potong_pojok", C.JENIS_PG, 3, teks, kunci, pengecoh, langkah, p)


def _verifikator_potong_pojok(p: Mapping) -> str:
    pojok = list(itertools.product((0, 1), repeat=3))
    rusuk = {frozenset((a, b)) for a, b in itertools.combinations(pojok, 2) if sum(x != y for x, y in zip(a, b)) == 1}
    titik, sisi = set(pojok), 6
    for potong in pojok[:p["k"]]:
        tetangga = [next(iter(r - {potong})) for r in rusuk if potong in r]
        baru = [("baru", potong, t) for t in tetangga]
        titik.discard(potong)
        titik.update(baru)
        rusuk = {r for r in rusuk if potong not in r}
        rusuk |= {frozenset((b, b[2])) for b in baru}          # sisa rusuk lama sampai titik baru
        rusuk |= {frozenset(x) for x in itertools.combinations(baru, 2)}   # segitiga potongan
        sisi += 1
    # rusuk lama yang terpotong di dua ujung dihitung sekali: gabungkan pasangan titik baru di rusuk yang sama
    jumlah_rusuk = len(titik) + sisi - 2                         # rumus Euler sebagai pemeriksa kedua
    return str((len(titik), jumlah_rusuk, sisi)[p["tanya"]])


# --- 7. bgn_l2_prisma_limas: titik sudut, rusuk, sisi prisma/limas segi-n ----------------------

def _sampler_prisma_limas(rng) -> Dict:
    return {"benda": rng.choice(("prisma", "limas")), "n": rng.randint(3, 8), "tanya": rng.randrange(4)}


def _bangun_prisma_limas(p: Mapping) -> C.SoalLomba:
    benda, n, tanya = p["benda"], p["n"], p["tanya"]
    prisma = (2 * n, 3 * n, n + 2)
    limas = (n + 1, 2 * n, n + 1)
    nilai = prisma if benda == "prisma" else limas
    lain = limas if benda == "prisma" else prisma
    if tanya == 3:
        kunci_nilai, nama = sum(nilai), "titik sudut, rusuk, dan sisi (dijumlahkan)"
        salah_lain = sum(lain)
    else:
        kunci_nilai, nama = nilai[tanya], BAGIAN[tanya]
        salah_lain = lain[tanya]
    kunci = str(kunci_nilai)
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(str(salah_lain), f"memakai aturan {'limas' if benda == 'prisma' else 'prisma'}"),
        C.Pengecoh(str(n), "hanya menghitung dari alas"),
        C.Pengecoh(str(kunci_nilai - 2), "lupa alas/atap"),
        C.Pengecoh(str(kunci_nilai + 1), "lebih satu"),
        C.Pengecoh(str(kunci_nilai - 1), "kurang satu"),
    ])
    teks = f"Sebuah {benda} alasnya berbentuk {NAMA_SEGI[n]}. Berapa banyak {nama}?"
    if benda == "prisma":
        langkah = [f"Prisma punya alas dan atap {NAMA_SEGI[n]} ({n} titik masing-masing).",
                   f"Titik sudut {n} + {n} = {2 * n}; rusuk {n} di alas + {n} di atap + {n} tegak = {3 * n}; "
                   f"sisi {n} tegak + 2 = {n + 2}."]
    else:
        langkah = [f"Limas punya alas {NAMA_SEGI[n]} dan satu titik puncak.",
                   f"Titik sudut {n} + 1 = {n + 1}; rusuk {n} di alas + {n} ke puncak = {2 * n}; sisi {n} tegak + 1 = {n + 1}."]
    langkah.append(f"Jadi jawabannya {kunci}.")
    return soal_bgn("bgn_l2_prisma_limas", C.JENIS_PG, 2, teks, kunci, pengecoh, langkah, p)


def _verifikator_prisma_limas(p: Mapping) -> str:
    n = p["n"]
    alas = [("a", i) for i in range(n)]
    rusuk = {frozenset((alas[i], alas[(i + 1) % n])) for i in range(n)}
    if p["benda"] == "prisma":
        atap = [("t", i) for i in range(n)]
        rusuk |= {frozenset((atap[i], atap[(i + 1) % n])) for i in range(n)}
        rusuk |= {frozenset((alas[i], atap[i])) for i in range(n)}
        titik, sisi = alas + atap, n + 2
    else:
        rusuk |= {frozenset((a, "puncak")) for a in alas}
        titik, sisi = alas + ["puncak"], n + 1
    nilai = (len(titik), len(rusuk), sisi)
    return str(sum(nilai) if p["tanya"] == 3 else nilai[p["tanya"]])


# --- 8. bgn_l2_sisi_balik: banyak bangun dari jumlah sisi (kerja mundur) ------------------------

def _sampler_sisi_balik(rng) -> Dict:
    a, b = rng.sample(range(len(BANGUN_DATAR)), 2)
    return {"a": min(a, b), "b": max(a, b), "x": rng.randint(1, 8), "y": rng.randint(1, 8)}


def _bangun_sisi_balik(p: Mapping) -> C.SoalLomba:
    (nama_a, sa), (nama_b, sb) = BANGUN_DATAR[p["a"]], BANGUN_DATAR[p["b"]]
    x, y = p["x"], p["y"]
    total, jumlah = x * sa + y * sb, x + y
    kunci = str(y)
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(str(x), f"menghitung banyak {nama_a}"),
        C.Pengecoh(str(total // sb), f"membagi semua sisi dengan {sb}"),
        C.Pengecoh(str(total - jumlah * sa), "lupa membagi dengan selisih sisi"),
        C.Pengecoh(str(y + 1), "lebih satu"),
        C.Pengecoh(str(y - 1), "kurang satu"),
    ])
    teks = (f"Ada {jumlah} bangun datar, terdiri dari {nama_a} dan {nama_b}. Jumlah semua sisinya {total}. "
            f"Ada berapa {nama_b}?")
    langkah = [
        f"Andaikan semua {nama_a}: sisinya {jumlah} x {sa} = {jumlah * sa}.",
        f"Kurang {total} - {jumlah * sa} = {total - jumlah * sa}. Setiap {nama_b} menambah {sb - sa} sisi.",
        f"{total - jumlah * sa} : {sb - sa} = {kunci}. Jadi ada {kunci} {nama_b}.",
    ]
    return soal_bgn("bgn_l2_sisi_balik", C.JENIS_PG, 2, teks, kunci, pengecoh, langkah, p)


def _verifikator_sisi_balik(p: Mapping) -> str:
    sa, sb = BANGUN_DATAR[p["a"]][1], BANGUN_DATAR[p["b"]][1]
    total, jumlah = p["x"] * sa + p["y"] * sb, p["x"] + p["y"]
    return str(next(b for b in range(jumlah + 1) if (jumlah - b) * sa + b * sb == total))


# --- 9. bgn_l2_tempel_jajar: persegi ditempel berjajar atau membentuk L -------------------------

def _sampler_tempel_jajar(rng) -> Dict:
    return {"n": rng.randint(2, 9), "s": rng.choice(SISI_SATUAN), "bentuk": rng.choice(("jajar", "siku"))}


def _kotak(p: Mapping):
    n = p["n"]
    if p["bentuk"] == "jajar":
        return {(0, j) for j in range(n)}
    panjang = (n + 1) // 2
    return {(0, j) for j in range(panjang)} | {(i, 0) for i in range(1, n - panjang + 1)}


def _bangun_tempel_jajar(p: Mapping) -> C.SoalLomba:
    n, s = p["n"], p["s"]
    if p["bentuk"] == "siku" and n < 3:
        raise C.ParameterTidakSah("bentuk siku butuh minimal 3 persegi")
    kunci_nilai = (2 * n + 2) * s
    kunci = str(kunci_nilai)
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(str(4 * n * s), "menjumlah keliling semua persegi, padahal sisi yang menempel tidak dihitung"),
        C.Pengecoh(str(2 * n * s), "hanya menghitung sisi atas dan bawah"),
        C.Pengecoh(str((2 * n + 2) * s - 2 * s), "lupa dua sisi ujung"),
        C.Pengecoh(str(n * n * s), "menghitung luas"),
        C.Pengecoh(str(kunci_nilai + s), "kelebihan satu sisi"),
    ])
    susun = ("berjajar dalam satu baris" if p["bentuk"] == "jajar"
             else "membentuk huruf L (sebagian mendatar, sebagian tegak, menempel di satu pojok)")
    teks = (f"{n} persegi bersisi {s} cm ditempel sisi ke sisi {susun}. Berapa cm keliling bangun yang terbentuk?")
    langkah = [
        f"Keliling {n} persegi terpisah: {n} x 4 x {s} = {4 * n * s} cm.",
        f"Ada {n - 1} tempelan; setiap tempelan menghilangkan 2 sisi: {n - 1} x 2 x {s} = {2 * (n - 1) * s} cm.",
        f"{4 * n * s} - {2 * (n - 1) * s} = {kunci}. Jadi kelilingnya {kunci} cm.",
    ]
    return soal_bgn("bgn_l2_tempel_jajar", C.JENIS_PG, 1, teks, kunci, pengecoh, langkah, p)


def _verifikator_tempel_jajar(p: Mapping) -> str:
    kotak = _kotak(p)
    tepi = sum(1 for (i, j) in kotak for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (i + di, j + dj) not in kotak)
    return str(tepi * p["s"])


for _id, _jenis, _tingkat, _s, _b, _v in (
        ("bgn_l2_potong_pojok", C.JENIS_PG, 3, _sampler_potong_pojok, _bangun_potong_pojok, _verifikator_potong_pojok),
        ("bgn_l2_prisma_limas", C.JENIS_PG, 2, _sampler_prisma_limas, _bangun_prisma_limas, _verifikator_prisma_limas),
        ("bgn_l2_sisi_balik", C.JENIS_PG, 2, _sampler_sisi_balik, _bangun_sisi_balik, _verifikator_sisi_balik),
        ("bgn_l2_tempel_jajar", C.JENIS_PG, 1, _sampler_tempel_jajar, _bangun_tempel_jajar, _verifikator_tempel_jajar)):
    C.daftarkan(C.Template(id=_id, topik=TOPIK, jenis=_jenis, tingkat=_tingkat, sampler=_s, bangun=_b,
                           verifikator=_v, bank=BANK))
