"""Template OSN topik Aritmatika (bank `osn`): pecahan sisa, perbandingan, wadah sisa/kurang, jumlah berpasangan,
kecepatan berpapasan, diskon bertingkat, dan mengurutkan pecahan/desimal/persen.

Pola soal dari riset OSN-K/OSN-P 2022-2026; termasuk gap prioritas riset (aljabar terselubung, urut bentuk campuran).
Teks buatan Jagomat. Verifikator mencoba semua kemungkinan atau mensimulasikan, bukan memakai rumus inti.
"""
from __future__ import annotations

import itertools
from fractions import Fraction
from typing import Dict, List, Mapping

import contest_core as C
from contest_templates_osn_dasar import Inti, angka, daftar, nama_anak, pengecoh_angka

TOPIK = "aritmatika"
BATAS_COBA = 5000


# --- osn_ari_pecahan_sisa: bagian dari sisa, kerja mundur ke jumlah awal -------------------------

def _sampler_pecahan_sisa(rng) -> Dict:
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "a": rng.randint(2, 5), "b": rng.randint(2, 5),
            "k": rng.randint(2, 15)}


def _inti_pecahan_sisa(p: Mapping) -> Inti:
    a, b, k = p["a"], p["b"], p["k"]
    total = a * b * k
    pertama = total // a
    sisa = total - pertama
    kedua = sisa // b
    akhir = sisa - kedua
    nama = nama_anak(p)
    teks = (f"{nama} membagikan permen. Adik mendapat 1/{a} dari semua permen. Kakak mendapat 1/{b} dari sisanya. "
            f"Sisa terakhir {akhir} permen disimpan {nama}. Berapa banyak permen {nama} mula-mula?")
    pengecoh = pengecoh_angka([
        (akhir * a, "hanya membalik bagian adik, lupa bagian kakak"),
        (akhir * b, "hanya membalik bagian kakak, lupa bagian adik"),
        (akhir + pertama, "lupa menambah bagian kakak"),
        (akhir * (a + b), "menjumlah penyebut"),
        (total + akhir, "salah kerja mundur"),
    ])
    langkah = [
        f"Setelah adik mengambil 1/{a}, sisa {a - 1}/{a} bagian.",
        f"Kakak mengambil 1/{b} dari sisa itu, jadi yang tersisa {b - 1}/{b} dari sisa = {akhir} permen.",
        f"Sisa sebelum kakak = {akhir} : {b - 1} x {b} = {sisa}.",
        f"Mula-mula = {sisa} : {a - 1} x {a} = {total} permen.",
    ]
    return Inti(teks, str(total), pengecoh, langkah)


def _verifikator_pecahan_sisa(p: Mapping) -> str:
    a, b = p["a"], p["b"]
    target = p["a"] * p["b"] * p["k"]
    akhir = (target - target // a) - (target - target // a) // b
    for total in range(1, BATAS_COBA):
        if total % a:
            continue
        sisa = total - total // a
        if sisa % b == 0 and sisa - sisa // b == akhir:
            return str(total)
    raise AssertionError("tidak ditemukan")


daftar("ari_pecahan_sisa", TOPIK, 2, _sampler_pecahan_sisa, _inti_pecahan_sisa, _verifikator_pecahan_sisa)


# --- osn_ari_rasio_pindah: perbandingan berubah menjadi sama setelah memberi ---------------------

def _sampler_rasio_pindah(rng) -> Dict:
    pasangan = [(m, n) for m in range(1, 8) for n in range(m + 1, m + 3) if n <= 9]
    m, n = rng.choice(pasangan)
    u = rng.randint(2, 12) * (2 if (n - m) % 2 else 1)
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "m": m, "n": n, "u": u}


def _inti_rasio_pindah(p: Mapping) -> Inti:
    m, n, u = p["m"], p["n"], p["u"]
    k = (n - m) * u // 2
    total = (m + n) * u
    nama, teman = nama_anak(p), C.NAMA_ANAK[(p["nama"] + 3) % len(C.NAMA_ANAK)]
    teks = (f"Perbandingan kelereng {nama} dan {teman} adalah {m} : {n}. Setelah {teman} memberikan {k} kelereng "
            f"kepada {nama}, kelereng mereka menjadi sama banyak. Berapa jumlah kelereng mereka berdua?")
    pengecoh = pengecoh_angka([
        ((m + n) * k, "menganggap satu bagian sama dengan kelereng yang diberikan"),
        (n * u, "hanya menghitung kelereng satu anak"),
        ((m + n) * k * 2, "menganggap selisih satu bagian sama dengan kelereng yang diberikan"),
        (total + 2 * k, "menambah kelereng yang dipindah ke jumlah"),
        ((m + n) * u // 2, "lupa bahwa selisih bagian sama dengan dua kali kelereng yang dipindah"),
    ])
    langkah = [
        f"Agar sama, {teman} memberi setengah dari selisih. Jadi selisih kelereng = 2 x {k} = {2 * k}.",
        f"Selisih bagian {n} - {m} = {n - m} bagian = {2 * k} kelereng, jadi 1 bagian = {u} kelereng.",
        f"Jumlah = ({m} + {n}) x {u} = {total} kelereng.",
    ]
    return Inti(teks, str(total), pengecoh, langkah)


def _verifikator_rasio_pindah(p: Mapping) -> str:
    m, n = p["m"], p["n"]
    k = (n - m) * p["u"] // 2
    for total in range(m + n, BATAS_COBA, m + n):
        satu, dua = total * m // (m + n), total * n // (m + n)
        if satu + k == dua - k:
            return str(total)
    raise AssertionError("tidak ditemukan")


daftar("ari_rasio_pindah", TOPIK, 2, _sampler_rasio_pindah, _inti_rasio_pindah, _verifikator_rasio_pindah)


# --- osn_ari_wadah_sisa: diisi p sisa s siswa, diisi q ada kamar kosong ---------------------------

def _sampler_wadah_sisa(rng) -> Dict:
    p_isi = rng.randint(2, 5)
    q_isi = p_isi + rng.randint(1, 2)
    kamar = rng.randint(6, 20)
    kosong = rng.randint(1, 3)
    sisa = q_isi * (kamar - kosong) - p_isi * kamar
    if sisa <= 0:
        raise C.ParameterTidakSah("siswa tanpa kamar harus positif")
    return {"p": p_isi, "q": q_isi, "kamar": kamar, "kosong": kosong}


def _inti_wadah_sisa(p: Mapping) -> Inti:
    pi, qi, kamar, kosong = p["p"], p["q"], p["kamar"], p["kosong"]
    sisa = qi * (kamar - kosong) - pi * kamar
    siswa = pi * kamar + sisa
    teks = (f"Rombongan siswa menginap di asrama. Jika setiap kamar diisi {pi} siswa, ada {sisa} siswa yang tidak "
            f"mendapat kamar. Jika setiap kamar diisi {qi} siswa, ada {kosong} kamar yang kosong dan kamar lain penuh. "
            f"Berapa banyak siswa dalam rombongan itu?")
    pengecoh = pengecoh_angka([
        (kamar, "menjawab banyak kamar, bukan banyak siswa"),
        (pi * kamar, "lupa menambah siswa yang tidak mendapat kamar"),
        (qi * kamar, "menganggap semua kamar terisi penuh"),
        (siswa + qi, "salah hitung satu kamar"),
        (siswa - pi, "salah hitung satu kamar"),
    ])
    langkah = [
        f"Misalkan banyak kamar K. Cara pertama: siswa = {pi} x K + {sisa}.",
        f"Cara kedua: siswa = {qi} x (K - {kosong}).",
        f"Selisih isi per kamar {qi} - {pi} = {qi - pi}, sehingga {qi - pi} x K = {sisa} + {qi} x {kosong} = "
        f"{sisa + qi * kosong}, jadi K = {kamar}.",
        f"Siswa = {pi} x {kamar} + {sisa} = {siswa}.",
    ]
    return Inti(teks, str(siswa), pengecoh, langkah)


def _verifikator_wadah_sisa(p: Mapping) -> str:
    pi, qi, kosong = p["p"], p["q"], p["kosong"]
    sisa = qi * (p["kamar"] - kosong) - pi * p["kamar"]
    for kamar in range(kosong + 1, 500):
        if pi * kamar + sisa == qi * (kamar - kosong):
            return str(pi * kamar + sisa)
    raise AssertionError("tidak ditemukan")


daftar("ari_wadah_sisa", TOPIK, 3, _sampler_wadah_sisa, _inti_wadah_sisa, _verifikator_wadah_sisa)


# --- osn_ari_jumlah_pasang: tiga bilangan, jumlah tiap pasangan diketahui -------------------------

def _sampler_jumlah_pasang(rng) -> Dict:
    x, y, z = sorted(rng.sample(range(40, 900), 3))
    urutan = [x + y, x + z, y + z]
    rng.shuffle(urutan)
    return {"jumlah": urutan}


def _inti_jumlah_pasang(p: Mapping) -> Inti:
    s = p["jumlah"]
    separuh = sum(s) // 2
    terbesar = separuh - min(s)
    teks = (f"Ada tiga bilangan berbeda. Jika setiap dua bilangan dijumlahkan, hasilnya {angka(s[0])}, "
            f"{angka(s[1])}, dan {angka(s[2])}. Berapakah bilangan yang terbesar?")
    pengecoh = pengecoh_angka([
        (max(s) // 2, "membagi dua jumlah terbesar"),
        (separuh, "menjawab jumlah ketiga bilangan"),
        (sum(s), "menjumlah semua hasil tanpa membagi dua"),
        (separuh - sorted(s)[1], "mengurangi dengan jumlah yang salah (mendapat bilangan tengah)"),
        (max(s) - min(s), "mengurangi jumlah terbesar dengan terkecil"),
    ])
    langkah = [
        f"Setiap bilangan terhitung dua kali: {angka(s[0])} + {angka(s[1])} + {angka(s[2])} = {angka(sum(s))}.",
        f"Jumlah ketiga bilangan = {angka(sum(s))} : 2 = {angka(separuh)}.",
        f"Bilangan terbesar = jumlah ketiga bilangan dikurangi jumlah dua bilangan terkecil ({angka(min(s))}).",
        f"{separuh} - {min(s)} = {terbesar}.",
    ]
    return Inti(teks, str(terbesar), pengecoh, langkah)


def _verifikator_jumlah_pasang(p: Mapping) -> str:
    s = p["jumlah"]
    for xy, xz, yz in itertools.permutations(s):
        for z in range(1, max(s)):
            x, y = xz - z, yz - z
            if x > 0 and y > 0 and x + y == xy and len({x, y, z}) == 3:
                return str(max(x, y, z))
    raise AssertionError("tidak ditemukan")


daftar("ari_jumlah_pasang", TOPIK, 3, _sampler_jumlah_pasang, _inti_jumlah_pasang, _verifikator_jumlah_pasang)


# --- osn_ari_papasan: dua kendaraan berangkat bersamaan dari dua kota -----------------------------

_MENIT = (20, 30, 36, 40, 45, 48, 50, 60, 72, 75, 80, 90, 96, 100, 120)


def _sampler_papasan(rng) -> Dict:
    menit = rng.choice(_MENIT)
    v1 = rng.randrange(20, 70, 5)
    v2 = rng.randrange(30, 90, 5)
    if (v1 + v2) * menit % 60 or v1 == v2:
        raise C.ParameterTidakSah("jarak harus bilangan bulat km")
    return {"v1": v1, "v2": v2, "menit": menit}


def _inti_papasan(p: Mapping) -> Inti:
    v1, v2, menit = p["v1"], p["v2"], p["menit"]
    jarak = (v1 + v2) * menit // 60
    teks = (f"Jarak kota A dan kota B adalah {jarak} km. Sebuah motor berangkat dari A menuju B dengan kecepatan "
            f"{v1} km/jam. Pada saat yang sama, sebuah mobil berangkat dari B menuju A dengan kecepatan {v2} km/jam. "
            f"Setelah berapa menit keduanya berpapasan?")
    pengecoh = pengecoh_angka([
        (jarak * 60 // abs(v2 - v1) if jarak * 60 % abs(v2 - v1) == 0 else 0, "memakai selisih kecepatan"),
        (jarak * 60 // v2 if jarak * 60 % v2 == 0 else 0, "hanya memakai kecepatan mobil"),
        (jarak * 60 // v1 if jarak * 60 % v1 == 0 else 0, "hanya memakai kecepatan motor"),
        (menit * 2, "menghitung waktu sampai kota tujuan"),
        (menit // 2 if menit % 2 == 0 else 0, "membagi dua waktu"),
        (menit + 10, "salah mengubah jam ke menit"),
        (menit - 10, "salah mengubah jam ke menit"),
    ])
    langkah = [
        f"Berlawanan arah: jarak berkurang {v1} + {v2} = {v1 + v2} km setiap jam.",
        f"Waktu = {jarak} : {v1 + v2} jam = {jarak} x 60 : {v1 + v2} menit.",
        f"Jadi keduanya berpapasan setelah {menit} menit.",
    ]
    return Inti(teks, str(menit), pengecoh, langkah)


def _verifikator_papasan(p: Mapping) -> str:
    jarak = Fraction((p["v1"] + p["v2"]) * p["menit"], 60)
    for menit in range(1, 1000):
        tempuh = Fraction(p["v1"] * menit, 60) + Fraction(p["v2"] * menit, 60)
        if tempuh == jarak:
            return str(menit)
    raise AssertionError("tidak ditemukan")


daftar("ari_papasan", TOPIK, 2, _sampler_papasan, _inti_papasan, _verifikator_papasan)


# --- osn_ari_diskon_dua: diskon bertingkat ------------------------------------------------------

_DISKON = (10, 15, 20, 25, 30, 40, 50)


def _sampler_diskon_dua(rng) -> Dict:
    return {"harga": rng.randrange(40000, 100001, 4000), "a": rng.choice(_DISKON), "b": rng.choice(_DISKON)}


def _inti_diskon_dua(p: Mapping) -> Inti:
    harga, a, b = p["harga"], p["a"], p["b"]
    if harga * (100 - a) % 100 or harga * (100 - a) * (100 - b) % 10000:
        raise C.ParameterTidakSah("harga akhir harus bilangan bulat rupiah")
    setelah_a = harga * (100 - a) // 100
    akhir = setelah_a * (100 - b) // 100
    teks = (f"Harga sebuah tas Rp{angka(harga)}. Toko memberi diskon {a}%, lalu dari harga setelah diskon itu "
            f"diberi lagi diskon {b}%. Berapa rupiah harga yang harus dibayar?")
    pengecoh = pengecoh_angka([
        (harga * (100 - a - b) // 100 if a + b < 100 else 0, f"menjumlah diskon menjadi {a + b}%"),
        (setelah_a, "hanya memakai diskon pertama"),
        (harga - akhir, "menjawab besar potongan, bukan harga bayar"),
        (harga * (100 - b) // 100, "hanya memakai diskon kedua"),
    ])
    langkah = [
        f"Setelah diskon {a}%: {angka(harga)} x {100 - a}/100 = {angka(setelah_a)}.",
        f"Setelah diskon {b}%: {angka(setelah_a)} x {100 - b}/100 = {angka(akhir)}.",
        f"Jadi harga yang dibayar Rp{angka(akhir)} ({akhir}).",
    ]
    return Inti(teks, str(akhir), pengecoh, langkah)


def _verifikator_diskon_dua(p: Mapping) -> str:
    sen = p["harga"] * 100
    sen -= sen * p["a"] // 100
    sen -= sen * p["b"] // 100
    return str(sen // 100)


daftar("ari_diskon_dua", TOPIK, 2, _sampler_diskon_dua, _inti_diskon_dua, _verifikator_diskon_dua)


# --- osn_ari_urut_bentuk: terbesar/terkecil dari pecahan, desimal, dan persen (PG saja) ----------

def _tulis_desimal(x: Fraction) -> str:
    return f"{int(x)},{int(x * 100) % 100:02d}"


def _sampler_urut_bentuk(rng) -> Dict:
    b1, b2 = rng.sample((3, 4, 5, 6, 7, 8, 9), 2)
    nilai = {
        "p1": [rng.randint(1, b1 - 1), b1], "p2": [rng.randint(1, b2 - 1), b2],
        "d": rng.randint(11, 98), "r": rng.randint(11, 98),
    }
    pecahan = [Fraction(*nilai["p1"]), Fraction(*nilai["p2"]), Fraction(nilai["d"], 100), Fraction(nilai["r"], 100)]
    if len(set(pecahan)) < 4 or nilai["d"] % 10 == 0 or min(abs(x - y) for x, y in itertools.combinations(pecahan, 2)) > Fraction(1, 5):
        raise C.ParameterTidakSah("nilai kembar atau terlalu mudah dibedakan")
    return {**nilai, "cari": rng.choice(("terbesar", "terkecil"))}


def _bentuk(p: Mapping) -> List[tuple]:
    return [
        (f"{p['p1'][0]}/{p['p1'][1]}", Fraction(*p["p1"]), "membandingkan pembilang atau penyebut saja"),
        (f"{p['p2'][0]}/{p['p2'][1]}", Fraction(*p["p2"]), "membandingkan pembilang atau penyebut saja"),
        (_tulis_desimal(Fraction(p["d"], 100)), Fraction(p["d"], 100), "membaca desimal sebagai bilangan bulat"),
        (f"{p['r']}%", Fraction(p["r"], 100), "mengira persen lebih besar karena angkanya besar"),
    ]


def _inti_urut_bentuk(p: Mapping) -> Inti:
    bentuk = _bentuk(p)
    pilih = max if p["cari"] == "terbesar" else min
    kunci = pilih(bentuk, key=lambda b: b[1])
    pengecoh = [C.Pengecoh(teks, salah) for teks, _, salah in bentuk if teks != kunci[0]]
    arah = "besar" if p["cari"] == "terbesar" else "kecil"
    teks = f"Manakah bilangan yang paling {arah} di antara {', '.join(b[0] for b in bentuk[:3])}, dan {bentuk[3][0]}?"
    langkah = [
        "Ubah semua ke bentuk yang sama, misalnya per seratus.",
        "; ".join(f"{b[0]} = {_tulis_desimal(b[1])}" + ("..." if b[1] * 100 != int(b[1] * 100) else "") for b in bentuk) + ".",
        f"Yang paling {arah} adalah {kunci[0]}.",
    ]
    return Inti(teks, kunci[0], pengecoh, langkah)


def _verifikator_urut_bentuk(p: Mapping) -> str:
    calon = [f"{p['p1'][0]}/{p['p1'][1]}", f"{p['p2'][0]}/{p['p2'][1]}",
             _tulis_desimal(Fraction(p["d"], 100)), f"{p['r']}%"]

    def nilai(teks: str) -> Fraction:
        if teks.endswith("%"):
            return Fraction(int(teks[:-1]), 100)
        if "," in teks:
            bulat, pecah = teks.split(",")
            return int(bulat) + Fraction(int(pecah), 10 ** len(pecah))
        atas, bawah = teks.split("/")
        return Fraction(int(atas), int(bawah))

    urut = sorted(calon, key=nilai)
    return urut[-1] if p["cari"] == "terbesar" else urut[0]


daftar("ari_urut_bentuk", TOPIK, 1, _sampler_urut_bentuk, _inti_urut_bentuk, _verifikator_urut_bentuk, isian=False)
