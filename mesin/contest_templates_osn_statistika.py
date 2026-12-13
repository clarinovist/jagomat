"""Template OSN topik Statistika Data & Pengukuran (bank `osn`): rata-rata gabungan, nilai anak baru, dua nilai
remedial, median/modus/jangkauan, tabel data, selisih waktu dua kota, dan satuan panjang campuran.

Pola soal dari riset OSN-K/OSN-P 2022-2026; teks buatan Jagomat. Verifikator mencoba semua nilai yang mungkin,
menghitung ulang dari daftar data, atau menelusuri waktu menit demi menit.
"""
from __future__ import annotations

from collections import Counter
from typing import Dict, List, Mapping

import contest_core as C
from contest_templates_osn_dasar import Inti, angka, daftar, nama_anak, pengecoh_angka

TOPIK = "statistika_pengukuran"
HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat")


# --- osn_sta_rata_gabung: rata-rata gabungan dua kelompok --------------------------------------

def _sampler_rata_gabung(rng) -> Dict:
    n1, n2 = rng.randint(4, 30), rng.randint(4, 30)
    r1, r2 = rng.randint(60, 95), rng.randint(60, 95)
    if (n1 * r1 + n2 * r2) % (n1 + n2) or r1 == r2 or n1 == n2:
        raise C.ParameterTidakSah("rata-rata gabungan harus bulat")
    return {"n1": n1, "n2": n2, "r1": r1, "r2": r2}


def _inti_rata_gabung(p: Mapping) -> Inti:
    n1, n2, r1, r2 = p["n1"], p["n2"], p["r1"], p["r2"]
    total = n1 * r1 + n2 * r2
    kunci = total // (n1 + n2)
    teks = (f"Rata-rata nilai {n1} siswa kelas A adalah {r1}. Rata-rata nilai {n2} siswa kelas B adalah {r2}. "
            f"Berapa rata-rata nilai seluruh siswa kedua kelas?")
    pengecoh = pengecoh_angka([
        ((r1 + r2) // 2, "merata-ratakan kedua rata-rata tanpa memperhatikan banyak siswa"),
        ((r1 + r2 + 1) // 2, "merata-ratakan kedua rata-rata lalu membulatkan ke atas"),
        (max(r1, r2), "memilih rata-rata yang lebih besar"),
        (kunci + 1, "salah hitung pembagian"),
        (kunci - 1, "salah hitung pembagian"),
    ])
    langkah = [
        f"Jumlah nilai kelas A = {n1} x {r1} = {n1 * r1}; kelas B = {n2} x {r2} = {n2 * r2}.",
        f"Jumlah semua nilai = {total}, banyak siswa = {n1 + n2}.",
        f"Rata-rata gabungan = {total} : {n1 + n2} = {kunci}.",
    ]
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_rata_gabung(p: Mapping) -> str:
    nilai = [p["r1"]] * p["n1"] + [p["r2"]] * p["n2"]
    jumlah = 0
    for x in nilai:
        jumlah += x
    return str(jumlah // len(nilai))


daftar("sta_rata_gabung", TOPIK, 2, _sampler_rata_gabung, _inti_rata_gabung, _verifikator_rata_gabung)


# --- osn_sta_rata_baru: nilai siswa baru dari perubahan rata-rata --------------------------------

def _sampler_rata_baru(rng) -> Dict:
    n, r = rng.randint(5, 30), rng.randint(60, 90)
    r2 = r + rng.choice((-3, -2, -1, 1, 2))
    x = (n + 1) * r2 - n * r
    if not 10 <= x <= 100:
        raise C.ParameterTidakSah("nilai siswa baru harus 10-100")
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "n": n, "r": r, "r2": r2}


def _inti_rata_baru(p: Mapping) -> Inti:
    n, r, r2 = p["n"], p["r"], p["r2"]
    x = (n + 1) * r2 - n * r
    arah = "naik" if r2 > r else "turun"
    teks = (f"Rata-rata nilai {n} siswa adalah {r}. Setelah nilai {nama_anak(p)} ditambahkan, rata-ratanya {arah} "
            f"menjadi {r2}. Berapa nilai {nama_anak(p)}?")
    pengecoh = pengecoh_angka([
        (r2 + (r2 - r), "menambah selisih rata-rata ke rata-rata baru"),
        (n * r2 - n * r + r2 if n * r2 - n * r + r2 != x else 0, "salah banyak siswa"),
        ((n + 1) * r2 - (n + 1) * r + r, "memakai banyak siswa baru untuk jumlah lama"),
        (x + n, "salah hitung"),
        (r2, "menjawab rata-rata baru"),
    ])
    langkah = [
        f"Jumlah nilai {n} siswa = {n} x {r} = {n * r}.",
        f"Jumlah nilai {n + 1} siswa = {n + 1} x {r2} = {(n + 1) * r2}.",
        f"Nilai {nama_anak(p)} = {(n + 1) * r2} - {n * r} = {x}.",
    ]
    return Inti(teks, str(x), pengecoh, langkah)


def _verifikator_rata_baru(p: Mapping) -> str:
    for x in range(0, 101):
        if (p["n"] * p["r"] + x) == p["r2"] * (p["n"] + 1):
            return str(x)
    raise AssertionError("tidak ditemukan")


daftar("sta_rata_baru", TOPIK, 2, _sampler_rata_baru, _inti_rata_baru, _verifikator_rata_baru)


# --- osn_sta_dua_remedial: dua nilai baru dengan selisih diketahui ------------------------------

def _sampler_dua_remedial(rng) -> Dict:
    n, r = rng.randint(10, 30), rng.randint(70, 90)
    r2 = r - rng.randint(1, 3)
    d = rng.choice((2, 4, 6, 8, 10, 12))
    jumlah = (n + 2) * r2 - n * r
    if (jumlah + d) % 2:
        raise C.ParameterTidakSah("nilai harus bulat")
    if (jumlah + d) // 2 > 100 or (jumlah - d) // 2 < 20:
        raise C.ParameterTidakSah("nilai di luar 20-100")
    return {"n": n, "r": r, "r2": r2, "d": d}


def _inti_dua_remedial(p: Mapping) -> Inti:
    n, r, r2, d = p["n"], p["r"], p["r2"], p["d"]
    jumlah = (n + 2) * r2 - n * r
    pertama = (jumlah + d) // 2
    teks = (f"Rata-rata nilai ujian {n} siswa adalah {r}. Setelah ditambah nilai 2 siswa yang ikut ujian susulan, "
            f"rata-ratanya menjadi {r2}. Nilai siswa susulan pertama {d} lebih tinggi daripada nilai siswa kedua. "
            f"Berapa nilai siswa susulan pertama?")
    pengecoh = pengecoh_angka([
        ((jumlah - d) // 2, "menjawab nilai siswa kedua"),
        (jumlah // 2, "membagi dua jumlah tanpa memperhatikan selisih"),
        (jumlah, "menjawab jumlah kedua nilai"),
        (jumlah // 2 + d, "menambah seluruh selisih ke setengah jumlah"),
        (pertama + 1, "salah hitung"),
    ])
    langkah = [
        f"Jumlah nilai {n} siswa = {n} x {r} = {n * r}; jumlah nilai {n + 2} siswa = {n + 2} x {r2} = {(n + 2) * r2}.",
        f"Jumlah nilai dua siswa susulan = {(n + 2) * r2} - {n * r} = {jumlah}.",
        f"Nilai pertama = ({jumlah} + {d}) : 2 = {pertama}.",
    ]
    return Inti(teks, str(pertama), pengecoh, langkah)


def _verifikator_dua_remedial(p: Mapping) -> str:
    target = (p["n"] + 2) * p["r2"] - p["n"] * p["r"]
    for kedua in range(0, 101):
        pertama = kedua + p["d"]
        if pertama + kedua == target:
            return str(pertama)
    raise AssertionError("tidak ditemukan")


daftar("sta_dua_remedial", TOPIK, 3, _sampler_dua_remedial, _inti_dua_remedial, _verifikator_dua_remedial)


# --- osn_sta_ukuran_data: median, modus, atau jangkauan dari data -------------------------------

def _sampler_ukuran_data(rng) -> Dict:
    banyak = rng.choice((7, 9, 11))
    data = [rng.randint(4, 20) for _ in range(banyak)]
    hitung = Counter(data).most_common()
    if len(hitung) > 1 and hitung[0][1] == hitung[1][1]:
        raise C.ParameterTidakSah("modus harus tunggal")
    return {"data": data, "cari": rng.choice(("median", "modus", "jangkauan"))}


def _inti_ukuran_data(p: Mapping) -> Inti:
    data = p["data"]
    urut = sorted(data)
    ukuran = {"median": urut[len(urut) // 2], "modus": Counter(data).most_common(1)[0][0],
              "jangkauan": urut[-1] - urut[0]}
    kunci = ukuran[p["cari"]]
    if kunci <= 0:
        raise C.ParameterTidakSah("ukuran harus positif")
    teks = (f"Banyak buku yang dibaca {len(data)} siswa dalam sebulan: {', '.join(str(x) for x in data)}. "
            f"Berapakah {p['cari']} data tersebut?")
    pengecoh = pengecoh_angka([(v, f"menghitung {k}, bukan {p['cari']}") for k, v in ukuran.items() if k != p["cari"]] + [
        (data[len(data) // 2], "mengambil data tengah tanpa mengurutkan dulu"),
        (round(sum(data) / len(data)), "menghitung rata-rata"),
        (urut[-1], "mengambil data terbesar"),
    ])
    langkah = [f"Urutkan data: {', '.join(str(x) for x in urut)}."]
    langkah.append({
        "median": f"Data ke-{len(urut) // 2 + 1} dari {len(urut)} data berada di tengah, nilainya {kunci}.",
        "modus": f"Nilai yang paling sering muncul adalah {kunci} ({Counter(data)[kunci]} kali).",
        "jangkauan": f"Jangkauan = data terbesar - data terkecil = {urut[-1]} - {urut[0]} = {kunci}.",
    }[p["cari"]])
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_ukuran_data(p: Mapping) -> str:
    data = list(p["data"])
    if p["cari"] == "jangkauan":
        return str(max(data) - min(data))
    if p["cari"] == "modus":
        terbanyak = max(data.count(x) for x in data)
        return str(min(x for x in data if data.count(x) == terbanyak))
    for x in data:
        kecil = sum(1 for y in data if y < x)
        sama = sum(1 for y in data if y == x)
        if kecil <= len(data) // 2 < kecil + sama:
            return str(x)
    raise AssertionError("tidak ditemukan")


daftar("sta_ukuran_data", TOPIK, 1, _sampler_ukuran_data, _inti_ukuran_data, _verifikator_ukuran_data)


# --- osn_sta_tabel: tabel penjualan lima hari ---------------------------------------------------

def _sampler_tabel(rng) -> Dict:
    nilai = [rng.randint(12, 60) for _ in HARI]
    cari = rng.choice(("rata", "selisih", "lebih"))
    if cari == "rata" and sum(nilai) % len(HARI):
        raise C.ParameterTidakSah("rata-rata harus bulat")
    if len(set(nilai)) < len(nilai):
        raise C.ParameterTidakSah("nilai tiap hari harus berbeda")
    return {"nilai": nilai, "cari": cari, "batas": rng.randint(25, 45)}


def _inti_tabel(p: Mapping) -> Inti:
    nilai, batas = p["nilai"], p["batas"]
    tabel = "; ".join(f"{h} {v}" for h, v in zip(HARI, nilai))
    total = sum(nilai)
    jawab = {"rata": total // len(nilai), "selisih": max(nilai) - min(nilai),
             "lebih": sum(v - batas for v in nilai if v > batas)}
    tanya = {"rata": "Berapa rata-rata roti terjual per hari?",
             "selisih": "Berapa selisih penjualan hari terbanyak dan hari tersedikit?",
             "lebih": f"Target harian {batas} roti. Berapa jumlah kelebihan roti dari target pada hari-hari yang melampaui target?"}
    kunci = jawab[p["cari"]]
    if kunci <= 0:
        raise C.ParameterTidakSah("jawaban harus positif")
    teks = f"Data penjualan roti sebuah toko: {tabel}. {tanya[p['cari']]}"
    pengecoh = pengecoh_angka([(v, "menghitung hal lain dari tabel") for k, v in jawab.items() if k != p["cari"]] + [
        (total, "menjumlah semua penjualan"),
        (max(nilai), "mengambil penjualan terbanyak"),
        (sum(1 for v in nilai if v > batas), "menghitung banyak hari, bukan banyak roti"),
        (kunci + 2, "salah hitung"),
    ])
    langkah = {
        "rata": [f"Jumlah = {' + '.join(str(v) for v in nilai)} = {total}.", f"Rata-rata = {total} : 5 = {kunci}."],
        "selisih": [f"Terbanyak {max(nilai)}, tersedikit {min(nilai)}.", f"Selisih = {max(nilai)} - {min(nilai)} = {kunci}."],
        "lebih": [f"Hari di atas {batas}: " + ", ".join(f"{h} ({v} - {batas} = {v - batas})" for h, v in zip(HARI, nilai) if v > batas) + ".",
                  f"Jumlah kelebihan = {kunci}."],
    }[p["cari"]]
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_tabel(p: Mapping) -> str:
    nilai = p["nilai"]
    if p["cari"] == "rata":
        return str(sum(nilai) // len(nilai))
    if p["cari"] == "selisih":
        urut = sorted(nilai)
        return str(urut[-1] - urut[0])
    kelebihan = 0
    for v in nilai:
        while v > p["batas"]:
            kelebihan += 1
            v -= 1
    return str(kelebihan)


daftar("sta_tabel", TOPIK, 1, _sampler_tabel, _inti_tabel, _verifikator_tabel)


# --- osn_sta_zona_waktu: selisih waktu dua kota dari jadwal penerbangan -------------------------

def _sampler_zona_waktu(rng) -> Dict:
    return {"berangkat": rng.randrange(5 * 60, 20 * 60, 5), "durasi": rng.randrange(60, 15 * 60, 5),
            "zona": rng.choice((1, 2, 3, 4, 5))}


def _jam(menit: int) -> str:
    menit %= 24 * 60
    return f"{menit // 60:02d}.{menit % 60:02d}"


def _inti_zona_waktu(p: Mapping) -> Inti:
    berangkat, durasi, zona = p["berangkat"], p["durasi"], p["zona"]
    tiba = berangkat + durasi + zona * 60
    hari = " keesokan harinya" if tiba >= 24 * 60 else ""
    teks = (f"Pesawat berangkat dari kota A pukul {_jam(berangkat)} waktu kota A dan tiba di kota B pukul "
            f"{_jam(tiba)}{hari} waktu kota B. Lama penerbangan {durasi // 60} jam {durasi % 60} menit. "
            f"Waktu kota B lebih cepat berapa jam daripada waktu kota A?")
    pengecoh = pengecoh_angka([
        (zona + 1, "salah membulatkan menit"),
        (zona - 1, "salah membulatkan menit"),
        (durasi // 60, "menjawab lama penerbangan"),
        ((tiba - berangkat) // 60, "menghitung selisih jam tiba dan berangkat"),
        (zona + 2, "salah hitung"),
    ])
    langkah = [
        f"Jika tanpa beda waktu, pesawat tiba pukul {_jam(berangkat)} + {durasi // 60} jam {durasi % 60} menit = "
        f"{_jam(berangkat + durasi)} waktu kota A.",
        f"Jam di kota B menunjukkan {_jam(tiba)}, lebih maju {_jam(tiba)} - {_jam(berangkat + durasi)}.",
        f"Jadi waktu kota B lebih cepat {zona} jam.",
    ]
    return Inti(teks, str(zona), pengecoh, langkah)


def _verifikator_zona_waktu(p: Mapping) -> str:
    tiba = (p["berangkat"] + p["durasi"] + p["zona"] * 60) % (24 * 60)
    jam = (p["berangkat"] + p["durasi"]) % (24 * 60)
    langkah = 0
    while jam != tiba:
        jam = (jam + 60) % (24 * 60)
        langkah += 1
    return str(langkah)


daftar("sta_zona_waktu", TOPIK, 2, _sampler_zona_waktu, _inti_zona_waktu, _verifikator_zona_waktu)


# --- osn_sta_satuan_panjang: operasi satuan panjang campuran ------------------------------------

_SATUAN = (("km", 1000), ("hm", 100), ("dam", 10), ("m", 1))


def _sampler_satuan_panjang(rng) -> Dict:
    return {"km": rng.randint(1, 5), "m1": rng.randint(10, 900), "hm": rng.randint(2, 30), "dam": rng.randint(5, 90)}


def _inti_satuan_panjang(p: Mapping) -> Inti:
    km, m1, hm, dam = p["km"], p["m1"], p["hm"], p["dam"]
    kunci = km * 1000 + m1 + hm * 100 - dam * 10
    if kunci <= 0:
        raise C.ParameterTidakSah("hasil harus positif")
    teks = f"Hasil dari {km} km {m1} m + {hm} hm - {dam} dam adalah ... m."
    pengecoh = pengecoh_angka([
        (km * 1000 + m1 + hm * 10 - dam * 100 if km * 1000 + m1 + hm * 10 - dam * 100 > 0 else 0, "tertukar nilai hm dan dam"),
        (km * 100 + m1 + hm * 100 - dam * 10 if km * 100 + m1 + hm * 100 - dam * 10 > 0 else 0, "menganggap 1 km = 100 m"),
        (km * 1000 + m1 + hm * 100 + dam * 10, "menjumlah, bukan mengurangi dam"),
        (km + m1 + hm - dam if km + m1 + hm - dam > 0 else 0, "menghitung angkanya tanpa mengubah satuan"),
    ])
    langkah = [
        f"{km} km {m1} m = {km * 1000 + m1} m; {hm} hm = {hm * 100} m; {dam} dam = {dam * 10} m.",
        f"{km * 1000 + m1} + {hm * 100} - {dam * 10} = {kunci} m.",
    ]
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_satuan_panjang(p: Mapping) -> str:
    dalam_dm = 0
    for nama, jumlah in (("km", p["km"]), ("m", p["m1"]), ("hm", p["hm"])):
        dalam_dm += jumlah * dict(_SATUAN)[nama] * 10
    dalam_dm -= p["dam"] * 100
    return str(dalam_dm // 10)


daftar("sta_satuan_panjang", TOPIK, 1, _sampler_satuan_panjang, _inti_satuan_panjang, _verifikator_satuan_panjang)
