"""Template Operasi Lomba Level 2 (pengembangan), tangga simbol huruf (id `ops_l2_`).

Level 1 memakai gambar sebagai bilangan yang dicari (`ops_kotak_kosong`); di lomba, simbolnya berupa huruf. Tangga di sini:
satu huruf (operasi kebalikan) -> dua huruf (membandingkan dua persamaan) -> huruf berulang dan huruf yang mengganti huruf
-> huruf dalam cerita. Bagian kerja mundur, teka-teki angka huruf, aturan rahasia, dan huruf perkalian ada di
`contest_templates_l2_arithmetic_b`. Verifikator mencoba semua bilangan (brute force), bukan rumus `bangun`.
"""
from __future__ import annotations

from typing import Dict, Mapping, Sequence

import contest_core as C

TOPIK = "operasi"
BANK = C.BANK_LEVEL_2
HURUF_SIMBOL = ("A", "B", "K", "M", "P", "Q", "R", "Y")   # tanpa X (dipakai sebagai tanda kali)
CARI_MAKS = 400
SATU_BENTUK = ("tambah", "kurang", "dikurang", "kali")
CERITA_BENDA = (("kue", "kotak"), ("kelereng", "kantong"), ("pensil", "kotak"), ("permen", "toples"))


def huruf(p: Mapping, kunci: str = "h") -> str:
    return HURUF_SIMBOL[p[kunci] % len(HURUF_SIMBOL)]


def dua_huruf(rng) -> Dict:
    pertama, kedua = rng.sample(range(len(HURUF_SIMBOL)), 2)
    return {"h": pertama, "g": kedua}


def soal_ops(template_id: str, jenis: str, tingkat: int, teks: str, kunci: str,
             pengecoh, pembahasan: Sequence[str], p: Mapping) -> C.SoalLomba:
    return C.SoalLomba(template_id=template_id, topik=TOPIK, jenis=jenis, tingkat=tingkat,
                       teks=teks, svg="", kunci=kunci, pengecoh=pengecoh,
                       pembahasan=tuple(pembahasan), parameter=C.kanonik(p), nilai=int(kunci))


def jumlah_huruf(h: str, banyak: int) -> str:
    """"A + A + A" untuk banyak = 3."""
    return " + ".join([h] * banyak)


# --- 1. ops_l2_huruf_satu: satu huruf, operasi kebalikan --------------------------------------

def _sampler_huruf_satu(rng) -> Dict:
    bentuk = rng.choice(SATU_BENTUK)
    if bentuk == "kali":
        return {"h": rng.randrange(len(HURUF_SIMBOL)), "bentuk": bentuk, "x": rng.randint(2, 12), "b": rng.randint(2, 9)}
    return {"h": rng.randrange(len(HURUF_SIMBOL)), "bentuk": bentuk, "x": rng.randint(2, 40), "b": rng.randint(3, 25)}


def _persamaan_satu(p: Mapping) -> "tuple[str, int]":
    h, x, b, bentuk = huruf(p), p["x"], p["b"], p["bentuk"]
    if bentuk == "tambah":
        return f"{h} + {b}", x + b
    if bentuk == "kurang":
        return f"{h} - {b}", x - b
    if bentuk == "dikurang":
        return f"{b + x} - {h}", b
    return f"{h} x {b}", x * b


def _bangun_huruf_satu(p: Mapping) -> C.SoalLomba:
    h, x, b, bentuk = huruf(p), p["x"], p["b"], p["bentuk"]
    kiri, c = _persamaan_satu(p)
    if c < 1:
        raise C.ParameterTidakSah("hasil harus positif")
    kunci = str(x)
    if bentuk == "tambah":
        kandidat, balik = [C.Pengecoh(str(c + b), "menambah, padahal harus mengurangi")], f"{c} - {b} = {x}"
    elif bentuk == "kurang":
        kandidat, balik = [C.Pengecoh(str(c - b), "mengurangi lagi, padahal harus menambah")], f"{c} + {b} = {x}"
    elif bentuk == "dikurang":
        kandidat, balik = [C.Pengecoh(str(b + x + c), "menambah kedua bilangan")], f"{b + x} - {c} = {x}"
    else:
        kandidat, balik = [C.Pengecoh(str(c - b), "mengurangi, padahal harus membagi"),
                           C.Pengecoh(str(c * b), "mengali lagi, padahal harus membagi")], f"{c} : {b} = {x}"
    kandidat += [C.Pengecoh(str(c), "menulis hasil di kanan tanda sama dengan"),
                 C.Pengecoh(str(b), "menulis bilangan yang ada di soal"),
                 C.Pengecoh(str(x + 1), "salah hitung lebih satu")]
    pengecoh = C.ambil_pengecoh(kunci, kandidat)
    teks = f"Huruf {h} mewakili sebuah bilangan. Jika {kiri} = {c}, berapa nilai {h}?"
    langkah = [
        f"Cari bilangan yang bila dimasukkan ke {kiri} hasilnya {c}.",
        f"Pakai operasi kebalikan: {balik}.",
        f"Cek: ganti {h} dengan {x}, hasilnya {c}. Jadi {h} = {kunci}.",
    ]
    return soal_ops("ops_l2_huruf_satu", C.JENIS_PG, 1, teks, kunci, pengecoh, langkah, p)


def _verifikator_huruf_satu(p: Mapping) -> str:
    _, c = _persamaan_satu(p)
    b, bentuk = p["b"], p["bentuk"]
    hitung = {"tambah": lambda v: v + b, "kurang": lambda v: v - b,
              "dikurang": lambda v: b + p["x"] - v, "kali": lambda v: v * b}[bentuk]
    cocok = [v for v in range(1, CARI_MAKS) if hitung(v) == c]
    return str(cocok[0])


# --- 2. ops_l2_huruf_dua: dua huruf, bandingkan dua persamaan ---------------------------------

def _sampler_huruf_dua(rng) -> Dict:
    return {**dua_huruf(rng), "a": rng.randint(2, 15), "b": rng.randint(1, 15), "k": rng.choice((2, 3)),
            "tanya": rng.choice(("a", "b"))}


def _bangun_huruf_dua(p: Mapping) -> C.SoalLomba:
    h, g, a, b, k = huruf(p), huruf(p, "g"), p["a"], p["b"], p["k"]
    s1, s2 = k * a + b, a + b
    tanya_a = p["tanya"] == "a"
    dicari, nilai, lain = (h, a, b) if tanya_a else (g, b, a)
    kunci = str(nilai)
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(str(lain), f"menulis nilai huruf yang lain"),
        C.Pengecoh(str(s1 - s2), f"berhenti di selisih, lupa membagi dengan banyak {h} yang berlebih"),
        C.Pengecoh(str(s2), "menulis hasil persamaan kedua"),
        C.Pengecoh(str(s1 // k), f"membagi hasil persamaan pertama dengan banyak {h}"),
        C.Pengecoh(str(nilai + 1), "salah hitung lebih satu"),
    ])
    teks = (f"Huruf {h} dan {g} mewakili dua bilangan. Diketahui {jumlah_huruf(h, k)} + {g} = {s1} dan "
            f"{h} + {g} = {s2}. Berapa nilai {dicari}?")
    langkah = [
        f"Persamaan pertama punya {k - 1} {h} lebih banyak daripada persamaan kedua.",
        f"Selisih hasilnya {s1} - {s2} = {s1 - s2}, jadi {k - 1} kali {h} = {s1 - s2}, maka {h} = {a}.",
        f"Dari {h} + {g} = {s2}: {g} = {s2} - {a} = {b}.",
        f"Jadi {dicari} = {kunci}.",
    ]
    return soal_ops("ops_l2_huruf_dua", C.JENIS_PG, 2, teks, kunci, pengecoh, langkah, p)


def _verifikator_huruf_dua(p: Mapping) -> str:
    s1, s2 = p["k"] * p["a"] + p["b"], p["a"] + p["b"]
    for a in range(1, CARI_MAKS):
        for b in range(1, CARI_MAKS):
            if p["k"] * a + b == s1 and a + b == s2:
                return str(a if p["tanya"] == "a" else b)
    raise AssertionError("tidak ada penyelesaian")


# --- 3. ops_l2_huruf_ulang: huruf berulang dan huruf yang mengganti huruf ---------------------

def _sampler_huruf_ulang(rng) -> Dict:
    mode = rng.choice(("tambah", "ganti"))
    dasar = {**dua_huruf(rng), "mode": mode, "a": rng.randint(2, 20)}
    if mode == "tambah":
        return {**dasar, "n": rng.randint(2, 4), "d": rng.randint(2, 9)}
    return {**dasar, "n": rng.choice((2, 3))}


def _bangun_huruf_ulang(p: Mapping) -> C.SoalLomba:
    h, g, a, n = huruf(p), huruf(p, "g"), p["a"], p["n"]
    if p["mode"] == "tambah":
        s, d = n * a, p["d"]
        kunci_nilai = a + d
        teks = (f"Huruf {h} dan {g} mewakili bilangan. Diketahui {jumlah_huruf(h, n)} = {s} dan {g} = {h} + {d}. "
                f"Berapa nilai {g}?")
        kandidat = [C.Pengecoh(str(a), f"berhenti di nilai {h}"),
                    C.Pengecoh(str(s + d), f"menambah {d} ke {s}, bukan ke nilai {h}"),
                    C.Pengecoh(str(s // n + n), f"menambah banyak {h}, bukan {d}")]
        langkah = [f"{jumlah_huruf(h, n)} = {s}, artinya {n} x {h} = {s}.",
                   f"{h} = {s} : {n} = {a}.",
                   f"{g} = {a} + {d} = {kunci_nilai}. Jadi {g} = {kunci_nilai}."]
    else:
        g_nilai, s = n * a, n * a + a
        kunci_nilai = g_nilai
        teks = (f"Huruf {h} dan {g} mewakili bilangan. Diketahui {jumlah_huruf(h, n)} = {g} dan {h} + {g} = {s}. "
                f"Berapa nilai {g}?")
        kandidat = [C.Pengecoh(str(a), f"berhenti di nilai {h}"),
                    C.Pengecoh(str(s // 2), f"mengira {h} dan {g} sama besar"),
                    C.Pengecoh(str(s - n), f"mengurangi dengan banyak {h}")]
        langkah = [f"Ganti {g} dengan {jumlah_huruf(h, n)}: {h} + {g} sama dengan {n + 1} kali {h}.",
                   f"{n + 1} x {h} = {s}, jadi {h} = {s} : {n + 1} = {a}.",
                   f"{g} = {n} x {a} = {kunci_nilai}. Jadi {g} = {kunci_nilai}."]
    kunci = str(kunci_nilai)
    pengecoh = C.ambil_pengecoh(kunci, kandidat + [C.Pengecoh(str(kunci_nilai + 1), "salah hitung lebih satu"),
                                                   C.Pengecoh(str(kunci_nilai - 1), "salah hitung kurang satu")])
    return soal_ops("ops_l2_huruf_ulang", C.JENIS_PG, 2, teks, kunci, pengecoh, langkah, p)


def _verifikator_huruf_ulang(p: Mapping) -> str:
    n, a = p["n"], p["a"]
    for nilai_h in range(1, CARI_MAKS):
        if p["mode"] == "tambah" and n * nilai_h == n * a:
            return str(nilai_h + p["d"])
        if p["mode"] == "ganti" and nilai_h + n * nilai_h == n * a + a:
            return str(n * nilai_h)
    raise AssertionError("tidak ada penyelesaian")


# --- 4. ops_l2_huruf_cerita (isian): huruf dalam soal cerita ----------------------------------

def _sampler_huruf_cerita(rng) -> Dict:
    return {"h": rng.randrange(len(HURUF_SIMBOL)), "nama": rng.randrange(len(C.NAMA_ANAK)),
            "benda": rng.randrange(len(CERITA_BENDA)), "k": rng.randint(4, 15), "n": rng.randint(2, 5),
            "m": rng.randint(2, 9)}


def _bangun_huruf_cerita(p: Mapping) -> C.SoalLomba:
    h, k, n, m = huruf(p), p["k"], p["n"], p["m"]
    benda, wadah = CERITA_BENDA[p["benda"] % len(CERITA_BENDA)]
    nama = C.NAMA_ANAK[p["nama"] % len(C.NAMA_ANAK)]
    sisa = n * k - m
    if sisa < 1:
        raise C.ParameterTidakSah("sisa harus positif")
    teks = (f"Setiap {wadah} berisi {h} {benda} (isinya sama banyak). {nama} punya {n} {wadah}. "
            f"Setelah {m} {benda} diberikan kepada temannya, {benda} {nama} tinggal {sisa}. Berapa nilai {h}?")
    kunci = str(k)
    langkah = [
        f"Tulis sebagai persamaan: {n} x {h} - {m} = {sisa}.",
        f"Kerja mundur: {sisa} + {m} = {sisa + m}, jadi {n} x {h} = {sisa + m}.",
        f"{h} = {sisa + m} : {n} = {kunci}. Jadi {h} = {kunci}.",
    ]
    return soal_ops("ops_l2_huruf_cerita", C.JENIS_ISIAN, 2, teks, kunci, (), langkah, p)


def _verifikator_huruf_cerita(p: Mapping) -> str:
    sisa = p["n"] * p["k"] - p["m"]
    return str(next(v for v in range(1, CARI_MAKS) if p["n"] * v - p["m"] == sisa))


for _id, _jenis, _tingkat, _s, _b, _v in (
        ("ops_l2_huruf_satu", C.JENIS_PG, 1, _sampler_huruf_satu, _bangun_huruf_satu, _verifikator_huruf_satu),
        ("ops_l2_huruf_dua", C.JENIS_PG, 2, _sampler_huruf_dua, _bangun_huruf_dua, _verifikator_huruf_dua),
        ("ops_l2_huruf_ulang", C.JENIS_PG, 2, _sampler_huruf_ulang, _bangun_huruf_ulang, _verifikator_huruf_ulang),
        ("ops_l2_huruf_cerita", C.JENIS_ISIAN, 2, _sampler_huruf_cerita, _bangun_huruf_cerita,
         _verifikator_huruf_cerita)):
    C.daftarkan(C.Template(id=_id, topik=TOPIK, jenis=_jenis, tingkat=_tingkat, sampler=_s, bangun=_b,
                           verifikator=_v, bank=BANK))

import contest_templates_l2_arithmetic_b  # noqa: E402,F401  (bagian b terdaftar bersama bagian ini)
