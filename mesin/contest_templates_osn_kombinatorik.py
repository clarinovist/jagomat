"""Template OSN topik Kombinatorik (bank `osn`): setelan pakaian, bilangan dari angka berbeda, jabat tangan,
membagi benda identik, jalur terpendek di petak, jumlah semua susunan angka, dan irisan dua kelompok.

Pola soal dari riset OSN-K/OSN-P 2022-2026; teks buatan Jagomat. Verifikator mendaftar semua kemungkinan
(itertools/perulangan), bukan memakai rumus kombinasi inti.
"""
from __future__ import annotations

import itertools
from math import comb
from typing import Dict, Mapping

import contest_core as C
from contest_templates_osn_dasar import Inti, angka, daftar, nama_anak, pengecoh_angka

TOPIK = "kombinatorik"


# --- osn_kom_setelan: banyak setelan pakaian, opsional satu pasangan terlarang -------------------

def _sampler_setelan(rng) -> Dict:
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "a": rng.randint(2, 8), "b": rng.randint(2, 6),
            "c": rng.randint(2, 5), "larangan": rng.random() < 0.5}


def _inti_setelan(p: Mapping) -> Inti:
    a, b, c = p["a"], p["b"], p["c"]
    semua = a * b * c
    kunci = semua - c if p["larangan"] else semua
    syarat = (" Kaos merah tidak boleh dipakai bersama celana hitam (kaos merah dan celana hitam termasuk di antaranya)."
              if p["larangan"] else "")
    teks = (f"{nama_anak(p)} punya {a} kaos, {b} celana, dan {c} pasang sepatu yang berbeda-beda.{syarat} "
            f"Berapa banyak setelan kaos, celana, dan sepatu berbeda yang bisa ia pakai?")
    pengecoh = pengecoh_angka([
        (a + b + c, "menjumlah, padahal setiap pilihan dipasangkan"),
        (semua if p["larangan"] else semua - c, "salah menangani setelan yang dilarang"),
        (semua - 1, "hanya membuang satu setelan terlarang"),
        (a * b, "lupa sepatu"),
        (kunci + c, "salah hitung"),
    ])
    langkah = [f"Setiap kaos dapat dipasangkan dengan setiap celana dan setiap sepatu: {a} x {b} x {c} = {semua}."]
    if p["larangan"]:
        langkah.append(f"Setelan kaos merah + celana hitam ada {c} (satu untuk tiap sepatu), dibuang: {semua} - {c} = {kunci}.")
    else:
        langkah.append(f"Jadi ada {kunci} setelan.")
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_setelan(p: Mapping) -> str:
    banyak = 0
    for kaos, celana, _ in itertools.product(range(p["a"]), range(p["b"]), range(p["c"])):
        if p["larangan"] and kaos == 0 and celana == 0:
            continue
        banyak += 1
    return str(banyak)


daftar("kom_setelan", TOPIK, 1, _sampler_setelan, _inti_setelan, _verifikator_setelan)


# --- osn_kom_bilangan_angka: bilangan tiga angka berbeda dari kartu angka -------------------------

def _sampler_bilangan_angka(rng) -> Dict:
    kartu = sorted(rng.sample(range(0, 10), rng.randint(4, 6)))
    return {"kartu": kartu, "syarat": rng.choice(("bebas", "genap", "ganjil"))}


def _cacah_bilangan(kartu, syarat) -> "tuple[int, int]":
    """(banyak tanpa memperhatikan nol di depan, banyak sebenarnya) dengan menghitung per angka satuan."""
    nol = 0 in kartu
    n = len(kartu)
    benar = salah = 0
    for satuan in kartu:
        if syarat == "genap" and satuan % 2:
            continue
        if syarat == "ganjil" and not satuan % 2:
            continue
        salah += (n - 1) * (n - 2)
        depan = n - 1 - (1 if nol and satuan != 0 else 0)
        benar += depan * (n - 2)
    return salah, benar


def _inti_bilangan_angka(p: Mapping) -> Inti:
    kartu, syarat = p["kartu"], p["syarat"]
    salah, kunci = _cacah_bilangan(kartu, syarat)
    if kunci <= 0:
        raise C.ParameterTidakSah("harus ada bilangan yang memenuhi")
    kata = {"bebas": "", "genap": " genap", "ganjil": " ganjil"}[syarat]
    teks = (f"Dari kartu angka {', '.join(str(k) for k in kartu)} akan dibuat bilangan{kata} tiga angka dengan angka "
            f"yang tidak boleh berulang. Berapa banyak bilangan yang dapat dibuat?")
    n = len(kartu)
    pengecoh = pengecoh_angka([
        (salah, "lupa bahwa angka 0 tidak boleh di depan"),
        (n * n * n, "membolehkan angka berulang"),
        (n * (n - 1) * (n - 2), "mengabaikan syarat genap/ganjil atau angka 0"),
        (kunci + n - 2, "salah hitung satu kasus"),
        (comb(n, 3), "memilih tiga angka tanpa memperhatikan urutan"),
    ])
    langkah = ["Hitung per angka satuan yang memenuhi syarat, lalu isi ratusan (bukan 0) dan puluhan."]
    if 0 in kartu:
        langkah.append("Angka 0 boleh di puluhan atau satuan, tetapi tidak di ratusan.")
    langkah.append(f"Jumlah semua kasus = {kunci}.")
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_bilangan_angka(p: Mapping) -> str:
    banyak = 0
    for a, b, c in itertools.permutations(p["kartu"], 3):
        if a == 0:
            continue
        if p["syarat"] == "genap" and c % 2:
            continue
        if p["syarat"] == "ganjil" and not c % 2:
            continue
        banyak += 1
    return str(banyak)


daftar("kom_bilangan_angka", TOPIK, 2, _sampler_bilangan_angka, _inti_bilangan_angka, _verifikator_bilangan_angka)


# --- osn_kom_jabat_tangan: pasangan dari n orang ------------------------------------------------

_CERITA_PASANG = {
    "jabat": ("Dalam sebuah pertemuan ada {n} orang. Setiap orang berjabat tangan tepat satu kali dengan setiap orang "
              "lainnya. Berapa banyak jabat tangan yang terjadi?"),
    "laga": ("Sebanyak {n} tim mengikuti turnamen. Setiap tim bertanding tepat satu kali melawan setiap tim lain. "
             "Berapa banyak pertandingan seluruhnya?"),
    "garis": ("Ada {n} titik pada sebuah lingkaran. Setiap dua titik dihubungkan dengan satu ruas garis. "
              "Berapa banyak ruas garis yang dapat dibuat?"),
}


def _sampler_jabat_tangan(rng) -> Dict:
    return {"n": rng.randint(5, 40), "cerita": rng.choice(sorted(_CERITA_PASANG))}


def _inti_jabat_tangan(p: Mapping) -> Inti:
    n = p["n"]
    kunci = n * (n - 1) // 2
    teks = _CERITA_PASANG[p["cerita"]].format(n=n)
    pengecoh = pengecoh_angka([
        (n * (n - 1), "menghitung setiap pasangan dua kali"),
        (n * n, "memasangkan orang dengan dirinya sendiri juga"),
        ((n - 1) * (n - 2) // 2, "lupa satu orang"),
        (n * (n + 1) // 2, "menjumlah 1 sampai n"),
    ])
    langkah = [
        f"Setiap dari {n} anggota berpasangan dengan {n - 1} anggota lain: {n} x {n - 1} = {n * (n - 1)}.",
        "Setiap pasangan terhitung dua kali, jadi dibagi 2.",
        f"{n * (n - 1)} : 2 = {kunci}.",
    ]
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_jabat_tangan(p: Mapping) -> str:
    return str(sum(1 for _ in itertools.combinations(range(p["n"]), 2)))


daftar("kom_jabat_tangan", TOPIK, 1, _sampler_jabat_tangan, _inti_jabat_tangan, _verifikator_jabat_tangan)


# --- osn_kom_bagi_benda: membagi benda identik, tiap anak minimal m ----------------------------

def _sampler_bagi_benda(rng) -> Dict:
    k = rng.randint(2, 4)
    m = rng.randint(1, 3)
    n = rng.randint(k * m + 2, k * m + 12)
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "k": k, "m": m, "n": n}


def _inti_bagi_benda(p: Mapping) -> Inti:
    k, m, n = p["k"], p["m"], p["n"]
    sisa = n - k * m
    kunci = comb(sisa + k - 1, k - 1)
    teks = (f"Ibu membeli {n} donat yang sama lalu membagikan semuanya kepada {k} anak. Setiap anak mendapat paling "
            f"sedikit {m} donat. Berapa banyak cara membagi donat itu?")
    pengecoh = pengecoh_angka([
        (comb(n + k - 1, k - 1), "lupa syarat paling sedikit"),
        (comb(sisa, k - 1) if sisa >= k - 1 else 0, "salah memakai sekat"),
        (comb(n - 1, k - 1), "menganggap paling sedikit 1 donat"),
        (k ** sisa, "menganggap donat berbeda-beda"),
        (kunci + 1, "salah hitung"),
    ])
    langkah = [
        f"Berikan dulu {m} donat ke setiap anak: tersisa {n} - {k} x {m} = {sisa} donat bebas.",
        f"Membagi {sisa} donat sama ke {k} anak = menyusun {sisa} donat dan {k - 1} sekat.",
        f"Banyak cara = memilih {k - 1} tempat sekat dari {sisa + k - 1} tempat = {kunci}.",
    ]
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_bagi_benda(p: Mapping) -> str:
    rentang = range(p["m"], p["n"] + 1)
    return str(sum(1 for bagi in itertools.product(rentang, repeat=p["k"]) if sum(bagi) == p["n"]))


daftar("kom_bagi_benda", TOPIK, 3, _sampler_bagi_benda, _inti_bagi_benda, _verifikator_bagi_benda)


# --- osn_kom_jalur_petak: jalur terpendek di jalan berpetak, opsional melewati titik --------------

def _sampler_jalur_petak(rng) -> Dict:
    a, b = rng.randint(2, 6), rng.randint(2, 5)
    lewat = rng.random() < 0.5
    return {"a": a, "b": b, "lewat": lewat, "i": rng.randint(1, a - 1), "j": rng.randint(1, b - 1)}


def _inti_jalur_petak(p: Mapping) -> Inti:
    a, b, i, j = p["a"], p["b"], p["i"], p["j"]
    total = comb(a + b, a)
    if p["lewat"]:
        satu, dua = comb(i + j, i), comb(a - i + b - j, a - i)
        kunci = satu * dua
        syarat = (f" dan harus melewati toko T yang letaknya {i} blok ke timur dan {j} blok ke utara dari rumah")
        langkah = [
            f"Rumah ke T: {i} blok timur dan {j} blok utara, banyak jalur = {satu}.",
            f"T ke sekolah: {a - i} blok timur dan {b - j} blok utara, banyak jalur = {dua}.",
            f"Total = {satu} x {dua} = {kunci}.",
        ]
    else:
        kunci, syarat = total, ""
        langkah = [
            f"Setiap jalur terpendek terdiri atas {a} langkah ke timur dan {b} langkah ke utara.",
            f"Banyak jalur = banyak cara memilih posisi {a} langkah timur dari {a + b} langkah = {kunci}.",
        ]
    teks = (f"Jalan di sebuah kota berbentuk petak-petak. Sekolah berada {a} blok ke timur dan {b} blok ke utara dari "
            f"rumah Rudi. Rudi hanya berjalan ke timur atau ke utara{syarat}. Berapa banyak jalur terpendek yang "
            f"dapat ia pilih?")
    pengecoh = pengecoh_angka([
        (total if p["lewat"] else total // 2, "mengabaikan syarat melewati toko" if p["lewat"] else "salah hitung"),
        (a * b, "mengalikan banyak blok"),
        (a + b, "menjumlah banyak blok"),
        (comb(i + j, i) + comb(a - i + b - j, a - i), "menjumlah kedua bagian, padahal dikalikan"),
        (2 ** (a + b), "membolehkan semua arah di setiap langkah"),
    ])
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_jalur_petak(p: Mapping) -> str:
    a, b = p["a"], p["b"]

    def jalur(x0, y0, x1, y1):
        tabel = {}
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                tabel[(x, y)] = 1 if (x, y) == (x0, y0) else tabel.get((x - 1, y), 0) + tabel.get((x, y - 1), 0)
        return tabel[(x1, y1)]

    if p["lewat"]:
        return str(jalur(0, 0, p["i"], p["j"]) * jalur(p["i"], p["j"], a, b))
    return str(jalur(0, 0, a, b))


daftar("kom_jalur_petak", TOPIK, 3, _sampler_jalur_petak, _inti_jalur_petak, _verifikator_jalur_petak)


# --- osn_kom_jumlah_susunan: jumlah semua bilangan dari tiga angka berbeda ------------------------

def _sampler_jumlah_susunan(rng) -> Dict:
    return {"angka": sorted(rng.sample(range(1, 10), 3))}


def _inti_jumlah_susunan(p: Mapping) -> Inti:
    a, b, c = p["angka"]
    kunci = 222 * (a + b + c)
    teks = (f"Semua bilangan tiga angka disusun dari angka {a}, {b}, dan {c}, masing-masing dipakai tepat satu kali. "
            f"Berapa jumlah semua bilangan itu?")
    pengecoh = pengecoh_angka([
        (111 * (a + b + c), "menganggap setiap angka hanya sekali di setiap tempat"),
        (6 * (100 * c + 10 * b + a), "mengalikan bilangan terbesar dengan banyak susunan"),
        (100 * c + 10 * b + a + 100 * a + 10 * b + c, "hanya menjumlah bilangan terbesar dan terkecil"),
        (kunci + 222, "salah hitung"),
    ])
    langkah = [
        "Ada 3 x 2 x 1 = 6 bilangan. Setiap angka muncul 2 kali di ratusan, 2 kali di puluhan, 2 kali di satuan.",
        f"Jumlah = 2 x ({a} + {b} + {c}) x (100 + 10 + 1) = 222 x {a + b + c}.",
        f"= {kunci}.",
    ]
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_jumlah_susunan(p: Mapping) -> str:
    return str(sum(int("".join(str(d) for d in s)) for s in itertools.permutations(p["angka"])))


daftar("kom_jumlah_susunan", TOPIK, 3, _sampler_jumlah_susunan, _inti_jumlah_susunan, _verifikator_jumlah_susunan)


# --- osn_kom_irisan: dua kelompok gemar, irisan dan bukan keduanya -----------------------------

def _sampler_irisan(rng) -> Dict:
    n = rng.randint(25, 45)
    a, b = rng.randint(8, n - 8), rng.randint(8, n - 8)
    c = rng.randint(1, min(a, b) - 1)
    if a + b - c >= n:
        raise C.ParameterTidakSah("harus ada yang tidak suka keduanya")
    return {"n": n, "a": a, "b": b, "c": c, "cari": rng.choice(("bukan", "hanya_a", "minimal_satu"))}


def _inti_irisan(p: Mapping) -> Inti:
    n, a, b, c = p["n"], p["a"], p["b"], p["c"]
    jawab = {"bukan": n - (a + b - c), "hanya_a": a - c, "minimal_satu": a + b - c}
    tanya = {"bukan": "tidak suka keduanya", "hanya_a": "hanya suka matematika",
             "minimal_satu": "suka paling sedikit satu dari keduanya"}[p["cari"]]
    kunci = jawab[p["cari"]]
    teks = (f"Di sebuah kelas ada {n} siswa. Sebanyak {a} siswa suka matematika, {b} siswa suka IPA, dan {c} siswa "
            f"suka keduanya. Berapa banyak siswa yang {tanya}?")
    pengecoh = pengecoh_angka([(v, "menghitung kelompok lain") for k, v in jawab.items() if k != p["cari"]] + [
        (n - a - b if n - a - b > 0 else 0, "lupa menambah kembali yang suka keduanya"),
        (a + b, "menjumlah tanpa mengurangi irisan"),
        (kunci + c, "salah memperhitungkan irisan"),
    ])
    langkah = [
        f"Yang suka paling sedikit satu = {a} + {b} - {c} = {a + b - c} (yang suka keduanya terhitung dua kali).",
        {"bukan": f"Tidak suka keduanya = {n} - {a + b - c} = {kunci}.",
         "hanya_a": f"Hanya suka matematika = {a} - {c} = {kunci}.",
         "minimal_satu": f"Jadi {kunci} siswa."}[p["cari"]],
    ]
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_irisan(p: Mapping) -> str:
    siswa = range(p["n"])
    mat = set(range(p["a"]))
    ipa = set(range(p["a"] - p["c"], p["a"] - p["c"] + p["b"]))
    if p["cari"] == "bukan":
        return str(sum(1 for s in siswa if s not in mat and s not in ipa))
    if p["cari"] == "hanya_a":
        return str(len(mat - ipa))
    return str(len(mat | ipa))


daftar("kom_irisan", TOPIK, 2, _sampler_irisan, _inti_irisan, _verifikator_irisan)
