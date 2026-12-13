"""Template Operasi Lomba Level 2, bagian kerja mundur, teka-teki angka huruf, aturan rahasia, huruf perkalian.

Diimpor dari `contest_templates_l2_arithmetic`; jangan diimpor sendiri. Verifikator mencoba semua kemungkinan (brute force).
"""
from __future__ import annotations

from typing import Callable, Dict, List, Mapping, Tuple

import contest_core as C
from contest_templates_l2_arithmetic import BANK, CARI_MAKS, TOPIK, dua_huruf, huruf, soal_ops

MUNDUR_URUTAN = ("kali_tambah", "tambah_kali", "kali_kurang")
ATURAN_K = (2, 3)
ATURAN_C = (1, 2, 3, 4, 5)
ATURAN_ANGKA = (1, 7)


# --- 5. ops_l2_mundur: dua langkah dibalik ------------------------------------------------------

def _sampler_mundur(rng) -> Dict:
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "x": rng.randint(2, 20), "a": rng.randint(2, 5),
            "b": rng.randint(3, 15), "urutan": rng.choice(MUNDUR_URUTAN)}


def _maju(x: int, a: int, b: int, urutan: str) -> int:
    if urutan == "kali_tambah":
        return x * a + b
    if urutan == "tambah_kali":
        return (x + b) * a
    return x * a - b


def _bangun_mundur(p: Mapping) -> C.SoalLomba:
    x, a, b, urutan = p["x"], p["a"], p["b"], p["urutan"]
    r = _maju(x, a, b, urutan)
    if r < 1:
        raise C.ParameterTidakSah("hasil harus positif")
    nama = C.NAMA_ANAK[p["nama"] % len(C.NAMA_ANAK)]
    kata = {"kali_tambah": f"mengalikannya dengan {a}, lalu menambah {b}",
            "tambah_kali": f"menambahnya dengan {b}, lalu mengalikan hasilnya dengan {a}",
            "kali_kurang": f"mengalikannya dengan {a}, lalu mengurangi {b}"}[urutan]
    if urutan == "kali_tambah":
        langkah = [f"Langkah terakhir menambah {b}, jadi dibalik: {r} - {b} = {r - b}.",
                   f"Langkah pertama mengali {a}, jadi dibalik: {r - b} : {a} = {x}."]
    elif urutan == "tambah_kali":
        langkah = [f"Langkah terakhir mengali {a}, jadi dibalik: {r} : {a} = {r // a}.",
                   f"Langkah pertama menambah {b}, jadi dibalik: {r // a} - {b} = {x}."]
    else:
        langkah = [f"Langkah terakhir mengurangi {b}, jadi dibalik: {r} + {b} = {r + b}.",
                   f"Langkah pertama mengali {a}, jadi dibalik: {r + b} : {a} = {x}."]
    kunci = str(x)
    langkah.append(f"Jadi bilangan yang dipikirkan {nama} adalah {kunci}.")
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(str(_maju(r, a, b, urutan)), "menjalankan langkahnya maju, bukan mundur"),
        C.Pengecoh(str(r // a - b if urutan == "kali_tambah" else r - b), "membalik langkah dengan urutan yang salah"),
        C.Pengecoh(str(r - b if urutan != "kali_kurang" else r + b), "lupa membalik perkalian"),
        C.Pengecoh(str(x + 1), "salah hitung lebih satu"),
        C.Pengecoh(str(r), "menulis hasil akhir"),
    ])
    teks = (f"{nama} memikirkan sebuah bilangan. Ia {kata}. Hasilnya {r}. "
            f"Bilangan berapa yang dipikirkan {nama}?")
    return soal_ops("ops_l2_mundur", C.JENIS_PG, 1, teks, kunci, pengecoh, langkah, p)


def _verifikator_mundur(p: Mapping) -> str:
    r = _maju(p["x"], p["a"], p["b"], p["urutan"])
    return str(next(v for v in range(1, CARI_MAKS) if _maju(v, p["a"], p["b"], p["urutan"]) == r))


# --- 6. ops_l2_teka_angka: AB + BA dan AB - BA --------------------------------------------------

def _sampler_teka_angka(rng) -> Dict:
    a, b = rng.sample(range(1, 10), 2)
    mode = rng.choice(("jumlah", "selisih"))
    if mode == "selisih" and a < b:
        a, b = b, a
    return {**dua_huruf(rng), "mode": mode, "a": a, "b": b}


def _bangun_teka_angka(p: Mapping) -> C.SoalLomba:
    h, g, a, b = huruf(p), huruf(p, "g"), p["a"], p["b"]
    depan, balik = 10 * a + b, 10 * b + a
    if p["mode"] == "jumlah":
        s, kunci_nilai, tanda, tanya, kali = depan + balik, a + b, "+", f"{h} + {g}", 11
        langkah = [f"{h}{g} = 10 x {h} + {g} dan {g}{h} = 10 x {g} + {h}.",
                   f"Jumlahnya 11 x {h} + 11 x {g} = 11 x ({h} + {g}).",
                   f"{s} : 11 = {kunci_nilai}. Jadi {h} + {g} = {kunci_nilai}."]
    else:
        s, kunci_nilai, tanda, tanya, kali = depan - balik, a - b, "-", f"{h} - {g}", 9
        langkah = [f"{h}{g} = 10 x {h} + {g} dan {g}{h} = 10 x {g} + {h}.",
                   f"Selisihnya 9 x {h} - 9 x {g} = 9 x ({h} - {g}).",
                   f"{s} : 9 = {kunci_nilai}. Jadi {h} - {g} = {kunci_nilai}."]
    kunci = str(kunci_nilai)
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(str(s // 10), "membagi dengan 10"),
        C.Pengecoh(str(s // (20 - kali)), f"membagi dengan {20 - kali}, bukan {kali}"),
        C.Pengecoh(str(a * b), "mengalikan kedua angka"),
        C.Pengecoh(str(kunci_nilai + 1), "salah hitung lebih satu"),
        C.Pengecoh(str(kunci_nilai + 2), "salah hitung lebih dua"),
    ])
    teks = (f"{h} dan {g} adalah dua angka berbeda dari 1 sampai 9. {h}{g} adalah bilangan dua angka (puluhan {h}, "
            f"satuan {g}), dan {g}{h} adalah bilangan dengan angka dibalik. Jika {h}{g} {tanda} {g}{h} = {s}, "
            f"berapa {tanya}?")
    return soal_ops("ops_l2_teka_angka", C.JENIS_PG, 3, teks, kunci, pengecoh, langkah, p)


def _verifikator_teka_angka(p: Mapping) -> str:
    depan, balik = 10 * p["a"] + p["b"], 10 * p["b"] + p["a"]
    jumlah = p["mode"] == "jumlah"
    s = depan + balik if jumlah else depan - balik
    hasil = {(a + b if jumlah else a - b) for a in range(1, 10) for b in range(1, 10)
             if a != b and ((10 * a + b) + (10 * b + a) if jumlah else (10 * a + b) - (10 * b + a)) == s}
    if len(hasil) != 1:
        raise AssertionError(f"jawaban tidak tunggal: {hasil}")
    return str(hasil.pop())


# --- 7. ops_l2_aturan_rahasia: tebak aturan dari dua contoh -------------------------------------

def _keluarga() -> List[Tuple[str, int, Callable[[int, int], int], str]]:
    hasil = []
    for k in ATURAN_K:
        hasil.append(("ka_b", k, lambda a, b, k=k: a * k + b, f"angka pertama x {k}, lalu ditambah angka kedua"))
        hasil.append(("a_kb", k, lambda a, b, k=k: a + k * b, f"angka pertama ditambah angka kedua x {k}"))
        hasil.append(("jum_k", k, lambda a, b, k=k: (a + b) * k, f"kedua angka dijumlah, lalu dikali {k}"))
    for c in ATURAN_C:
        hasil.append(("ab_c", c, lambda a, b, c=c: a * b + c, f"kedua angka dikali, lalu ditambah {c}"))
    return hasil


def _sampler_aturan_rahasia(rng) -> Dict:
    keluarga = _keluarga()
    pilih = rng.randrange(len(keluarga))
    pasang = rng.sample([(a, b) for a in range(*ATURAN_ANGKA) for b in range(*ATURAN_ANGKA) if a != b], 3)
    return {"aturan": keluarga[pilih][0], "nilai": keluarga[pilih][1], "contoh": [list(x) for x in pasang[:2]],
            "tanya": list(pasang[2])}


def _cocok_contoh(contoh) -> List[Tuple[str, int, Callable[[int, int], int], str]]:
    return [f for f in _keluarga() if all(f[2](a, b) == hasil for a, b, hasil in contoh)]


def _bangun_aturan_rahasia(p: Mapping) -> C.SoalLomba:
    aturan = next(f for f in _keluarga() if (f[0], f[1]) == (p["aturan"], p["nilai"]))
    contoh = [(a, b, aturan[2](a, b)) for a, b in p["contoh"]]
    qa, qb = p["tanya"]
    if len({f[2](qa, qb) for f in _cocok_contoh(contoh)}) != 1:
        raise C.ParameterTidakSah("dua contoh tidak cukup menentukan aturan")
    kunci = str(aturan[2](qa, qb))
    lain = [C.Pengecoh(str(f[2](qa, qb)), f"memakai aturan lain: {f[3]}") for f in _keluarga() if f is not aturan]
    pengecoh = C.ambil_pengecoh(kunci, [C.Pengecoh(str(qa + qb), "hanya menjumlah kedua angka"),
                                        C.Pengecoh(str(qa * qb), "hanya mengali kedua angka")] + lain)
    (a1, b1, h1), (a2, b2, h2) = contoh
    teks = (f"Tanda ★ adalah aturan hitung rahasia yang selalu sama. Diketahui {a1} ★ {b1} = {h1} dan "
            f"{a2} ★ {b2} = {h2}. Berapa {qa} ★ {qb}?")
    langkah = [
        f"Coba aturan: {aturan[3]}.",
        f"Cek contoh pertama: hasilnya {h1}. Cek contoh kedua: hasilnya {h2}. Keduanya cocok.",
        f"Untuk {qa} ★ {qb}: hasilnya {kunci}. Jadi {qa} ★ {qb} = {kunci}.",
    ]
    return soal_ops("ops_l2_aturan_rahasia", C.JENIS_PG, 3, teks, kunci, pengecoh, langkah, p)


def _verifikator_aturan_rahasia(p: Mapping) -> str:
    aturan = {"ka_b": lambda a, b, n: a * n + b, "a_kb": lambda a, b, n: a + n * b,
              "jum_k": lambda a, b, n: (a + b) * n, "ab_c": lambda a, b, n: a * b + n}
    asli = aturan[p["aturan"]]
    contoh = [(a, b, asli(a, b, p["nilai"])) for a, b in p["contoh"]]
    qa, qb = p["tanya"]
    jawaban = {rumus(qa, qb, n) for nama, rumus in aturan.items() for n in range(1, 6)
               if (nama in ("ab_c",) or n in ATURAN_K) and all(rumus(a, b, n) == h for a, b, h in contoh)}
    if len(jawaban) != 1:
        raise AssertionError(f"jawaban tidak tunggal: {jawaban}")
    return str(jawaban.pop())


# --- 8. ops_l2_huruf_kali (isian): huruf dengan perkalian ---------------------------------------

def _sampler_huruf_kali(rng) -> Dict:
    mode = rng.choice(("kali_jumlah", "kuadrat"))
    dasar = {**dua_huruf(rng), "mode": mode, "a": rng.randint(2, 9)}
    if mode == "kali_jumlah":
        return {**dasar, "k": rng.randint(2, 6), "tanya": rng.choice(("h", "g"))}
    return {**dasar, "b": rng.randint(2, 12)}


def _bangun_huruf_kali(p: Mapping) -> C.SoalLomba:
    h, g, a = huruf(p), huruf(p, "g"), p["a"]
    if p["mode"] == "kali_jumlah":
        k = p["k"]
        nilai_g, s = a * k, a * k + a
        dicari, kunci_nilai = (h, a) if p["tanya"] == "h" else (g, nilai_g)
        teks = (f"Huruf {h} dan {g} mewakili bilangan. Diketahui {h} x {k} = {g} dan {h} + {g} = {s}. "
                f"Berapa nilai {dicari}?")
        langkah = [f"Ganti {g} dengan {h} x {k}: {h} + {g} sama dengan {k + 1} kali {h}.",
                   f"{k + 1} x {h} = {s}, jadi {h} = {s} : {k + 1} = {a}.",
                   f"{g} = {a} x {k} = {nilai_g}.",
                   f"Jadi {dicari} = {kunci_nilai}."]
    else:
        b = p["b"]
        q, r = a * a, a * b
        kunci_nilai = b
        teks = (f"Huruf {h} dan {g} mewakili bilangan. Diketahui {h} x {h} = {q} dan {g} x {h} = {r}. "
                f"Berapa nilai {g}?")
        langkah = [f"{h} x {h} = {q}, bilangan yang dikali dirinya sendiri menjadi {q} adalah {a}. Jadi {h} = {a}.",
                   f"{g} x {a} = {r}, jadi {g} = {r} : {a} = {b}.",
                   f"Jadi {g} = {kunci_nilai}."]
    return soal_ops("ops_l2_huruf_kali", C.JENIS_ISIAN, 3, teks, str(kunci_nilai), (), langkah, p)


def _verifikator_huruf_kali(p: Mapping) -> str:
    a = p["a"]
    for nilai_h in range(1, CARI_MAKS):
        if p["mode"] == "kali_jumlah" and nilai_h + nilai_h * p["k"] == a + a * p["k"]:
            return str(nilai_h if p["tanya"] == "h" else nilai_h * p["k"])
        if p["mode"] == "kuadrat" and nilai_h * nilai_h == a * a:
            return str(next(v for v in range(1, CARI_MAKS) if v * nilai_h == a * p["b"]))
    raise AssertionError("tidak ada penyelesaian")


for _id, _jenis, _tingkat, _s, _b, _v in (
        ("ops_l2_mundur", C.JENIS_PG, 1, _sampler_mundur, _bangun_mundur, _verifikator_mundur),
        ("ops_l2_teka_angka", C.JENIS_PG, 3, _sampler_teka_angka, _bangun_teka_angka, _verifikator_teka_angka),
        ("ops_l2_aturan_rahasia", C.JENIS_PG, 3, _sampler_aturan_rahasia, _bangun_aturan_rahasia,
         _verifikator_aturan_rahasia),
        ("ops_l2_huruf_kali", C.JENIS_ISIAN, 3, _sampler_huruf_kali, _bangun_huruf_kali, _verifikator_huruf_kali)):
    C.daftarkan(C.Template(id=_id, topik=TOPIK, jenis=_jenis, tingkat=_tingkat, sampler=_s, bangun=_b,
                           verifikator=_v, bank=BANK))
