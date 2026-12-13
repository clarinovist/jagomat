"""Template SASMO Aritmetika & Bilangan bagian b (id `sasmo_p<kelas>_<nama>`): barisan, hitung trik, digit halaman.

Bagian a (keterbagian, kelipatan, digit terakhir, teleskopik) ada di `contest_templates_sasmo_aritmetika`.
Setiap keluarga punya verifikator independen (enumerasi/simulasi), bukan rumus `bangun`.
"""
from __future__ import annotations

from typing import Dict, Mapping

import contest_core as C
import contest_sasmo_dasar as D

TOPIK = "aritmetika"
KOTAK = "□"


# --- barisan: suku hilang di kotak, atau suku ke-N (PG, P2-P6) ---------------------------------------
_BARISAN_TINGKAT = {2: 1, 3: 1, 4: 1, 5: 1, 6: 1}
_BARISAN_ATURAN = {2: ("aritmetika", "selang"), 3: ("aritmetika", "selang"), 4: ("bertingkat",),
                   5: ("jumlah_dua", "kali_tambah"),
                   6: ("dua_barisan", "bertingkat")}
_BARISAN_N = {4: (8, 14), 6: (40, 60)}  # kelas: rentang N untuk suku ke-N
_BARISAN_POSISI = {"aritmetika": (1, 4), "selang": (1, 4), "jumlah_dua": (2, 5),
                   "kali_tambah": (1, 5), "dua_barisan": (1, 5)}
_BARISAN_PANJANG = {"aritmetika": 6, "selang": 6, "jumlah_dua": 6, "kali_tambah": 6, "dua_barisan": 7}
_BARISAN_TAMPIL_N = 5
_FIBO = (0, 1, 1, 2, 3, 5, 8)
_PARAM_BARISAN = {
    "aritmetika": lambda rng: {"a": rng.randint(1, 20), "b": rng.randint(2, 12)},
    "selang": lambda rng: {"a": rng.randint(1, 20), "b": rng.randint(2, 9),
                           "c": rng.randint(1, 30), "e": rng.randint(2, 12)},
    "bertingkat": lambda rng: {"a": rng.randint(1, 9), "s": rng.randint(2, 9), "t": rng.randint(1, 4)},
    "jumlah_dua": lambda rng: {"a": rng.randint(1, 9), "b": rng.randint(1, 9)},
    "kali_tambah": lambda rng: {"a": rng.randint(1, 9), "r": rng.choice((2, 3)), "c": rng.randint(1, 9)},
    "dua_barisan": lambda rng: {"a": rng.randint(1, 9), "b": rng.randint(2, 9),
                                "c": rng.randint(1, 6), "r": rng.choice((2, 3))},
}


def _sampler_barisan(rng, kelas: int) -> Dict:
    aturan = rng.choice(_BARISAN_ATURAN[kelas])
    p = {"kelas": kelas, "aturan": aturan, **_PARAM_BARISAN[aturan](rng)}
    if aturan == "bertingkat":
        lo, hi = _BARISAN_N[kelas]
        return {**p, "tanya": "suku_ke", "posisi": rng.randint(lo, hi) - 1}
    lo, hi = _BARISAN_POSISI[aturan]
    return {**p, "tanya": "kotak", "posisi": rng.randint(lo, hi)}


# Simulasi suku demi suku (dipakai verifikator dan tampilan soal).
def _gen_aritmetika(p: Mapping, panjang: int) -> list:
    hasil, suku = [], p["a"]
    for _ in range(panjang):
        hasil.append(suku)
        suku += p["b"]
    return hasil


def _gen_selang(p: Mapping, panjang: int) -> list:
    hasil, genap, ganjil = [], p["a"], p["c"]
    for k in range(panjang):
        if k % 2 == 0:
            hasil.append(genap)
            genap += p["b"]
        else:
            hasil.append(ganjil)
            ganjil += p["e"]
    return hasil


def _gen_bertingkat(p: Mapping, panjang: int) -> list:
    hasil, suku, selisih = [], p["a"], p["s"]
    for _ in range(panjang):
        hasil.append(suku)
        suku += selisih
        selisih += p["t"]
    return hasil


def _gen_jumlah_dua(p: Mapping, panjang: int) -> list:
    hasil = [p["a"], p["b"]]
    while len(hasil) < panjang:
        hasil.append(hasil[-1] + hasil[-2])
    return hasil[:panjang]


def _gen_kali_tambah(p: Mapping, panjang: int) -> list:
    hasil, suku = [], p["a"]
    for _ in range(panjang):
        hasil.append(suku)
        suku = p["r"] * suku + p["c"]
    return hasil


def _gen_dua_barisan(p: Mapping, panjang: int) -> list:
    hasil, geometri, aritmetika = [], p["c"], p["a"]
    for k in range(panjang):
        if k % 2 == 0:
            hasil.append(geometri)
            geometri *= p["r"]
        else:
            hasil.append(aritmetika)
            aritmetika += p["b"]
    return hasil


_GEN_BARISAN = {"aritmetika": _gen_aritmetika, "selang": _gen_selang, "bertingkat": _gen_bertingkat,
                "jumlah_dua": _gen_jumlah_dua, "kali_tambah": _gen_kali_tambah, "dua_barisan": _gen_dua_barisan}
# Rumus tertutup (indeks 0-based) untuk jawaban; berbeda cara dengan simulasi di atas.
_SUKU_BARISAN = {
    "aritmetika": lambda p, i: p["a"] + i * p["b"],
    "selang": lambda p, i: p["a"] + i // 2 * p["b"] if i % 2 == 0 else p["c"] + i // 2 * p["e"],
    "bertingkat": lambda p, i: p["a"] + i * p["s"] + p["t"] * i * (i - 1) // 2,
    "jumlah_dua": lambda p, i: _FIBO[i - 1] * p["a"] + _FIBO[i] * p["b"],
    "kali_tambah": lambda p, i: p["r"] ** i * p["a"] + p["c"] * (p["r"] ** i - 1) // (p["r"] - 1),
    "dua_barisan": lambda p, i: p["c"] * p["r"] ** (i // 2) if i % 2 == 0 else p["a"] + i // 2 * p["b"],
}


def _verifikator_barisan(p: Mapping) -> str:
    suku = _GEN_BARISAN[p["aturan"]](p, p["posisi"] + 1)
    return str(suku[p["posisi"]])


def _panjang_tampil(p: Mapping) -> int:
    return _BARISAN_PANJANG[p["aturan"]] if p["tanya"] == "kotak" else _BARISAN_TAMPIL_N


def _teks_barisan(p: Mapping, suku: list) -> str:
    if p["tanya"] == "suku_ke":
        tampil = ", ".join(str(x) for x in suku[:_BARISAN_TAMPIL_N])
        return f"Perhatikan barisan bilangan berikut: {tampil}, ... Berapa suku ke-{p['posisi'] + 1} dari barisan ini?"
    tampil = [KOTAK if k == p["posisi"] else str(x) for k, x in enumerate(suku[:_panjang_tampil(p)])]
    return f"Lengkapi barisan bilangan berikut: {', '.join(tampil)}. Berapa angka yang tepat untuk {KOTAK}?"


def _kandidat_barisan(p: Mapping, kunci: int, suku: list) -> list:
    i = p["posisi"]
    selisih = kunci - suku[i - 1]
    lupa_selisih = []
    if p["aturan"] == "bertingkat":
        lupa_selisih = [C.Pengecoh(str(p["a"] + i * p["s"]), "lupa bahwa selisih ikut bertambah")]
    return lupa_selisih + [
        C.Pengecoh(str(suku[i - 1]), "menyalin suku sebelumnya"),
        C.Pengecoh(str(suku[i + 1]), "menyalin suku sesudahnya"),
        C.Pengecoh(str(kunci + selisih), "menambah selisih sekali lagi"),
        C.Pengecoh(str(kunci + 1), "salah hitung satu"),
        C.Pengecoh(str(kunci - 1), "salah kurang satu"),
        C.Pengecoh(str(kunci + 10), "salah tempat puluhan"),
    ]


def _aturan_barisan(p: Mapping) -> str:
    aturan = p["aturan"]
    if aturan == "aritmetika":
        return f"Setiap suku bertambah {p['b']} dari suku sebelumnya."
    if aturan == "selang":
        return f"Suku ke-1, 3, 5, ... bertambah {p['b']}; suku ke-2, 4, 6, ... bertambah {p['e']}."
    if aturan == "bertingkat":
        return f"Selisih suku pertama dan kedua adalah {p['s']}, dan selisih itu bertambah {p['t']} setiap langkah."
    if aturan == "jumlah_dua":
        return "Setiap suku sama dengan jumlah dua suku sebelumnya."
    if aturan == "kali_tambah":
        return f"Setiap suku sama dengan {p['r']} kali suku sebelumnya ditambah {p['c']}."
    return (f"Suku ke-1, 3, 5, ... dikali {p['r']} dari suku ganjil sebelumnya; "
            f"suku ke-2, 4, 6, ... bertambah {p['b']} dari suku genap sebelumnya.")


def _rincian_dua_barisan(p: Mapping, suku: list, kunci: int) -> str:
    i = p["posisi"]
    if i % 2 == 0:
        return f"Kotak di posisi ke-{i + 1} (ganjil) = {suku[i - 2]} × {p['r']} = {kunci}."
    if i >= 3:
        return f"Kotak di posisi ke-{i + 1} (genap) = {suku[i - 2]} + {p['b']} = {kunci}."
    return f"Kotak di posisi ke-2 (genap) = {suku[3]} − {p['b']} = {kunci}."


def _rincian_barisan(p: Mapping, suku: list, kunci: int) -> str:
    i, aturan = p["posisi"], p["aturan"]
    if aturan == "aritmetika":
        return f"Suku ke-{i + 1} = {p['a']} + {i} × {p['b']} = {kunci}."
    if aturan == "selang":
        genap = i % 2 == 0
        pokok, selisih = (p["a"], p["b"]) if genap else (p["c"], p["e"])
        barisan = "pertama" if genap else "kedua"
        return f"Suku ke-{i + 1} ada di barisan {barisan}: {pokok} + {i // 2} × {selisih} = {kunci}."
    if aturan == "bertingkat":
        return f"Suku ke-{i + 1} = {p['a']} + {i} × {p['s']} + {p['t']} × ({i} × {i - 1}) / 2 = {kunci}."
    if aturan == "jumlah_dua":
        return (f"Dua suku sebelum kotak adalah {suku[i - 2]} dan {suku[i - 1]}, "
                f"jadi kotak = {suku[i - 2]} + {suku[i - 1]} = {kunci}.")
    if aturan == "kali_tambah":
        return f"Suku sebelum kotak adalah {suku[i - 1]}, jadi kotak = {p['r']} × {suku[i - 1]} + {p['c']} = {kunci}."
    return _rincian_dua_barisan(p, suku, kunci)


def _pembahasan_barisan(p: Mapping, suku: list, kunci: int) -> list:
    if p["tanya"] == "kotak":
        akhir = f"Jadi angka di kotak adalah {kunci}."
    else:
        akhir = f"Jadi suku ke-{p['posisi'] + 1} adalah {kunci}."
    return [_aturan_barisan(p), _rincian_barisan(p, suku, kunci), akhir]


def _bangun_barisan(p: Mapping) -> C.SoalLomba:
    i = p["posisi"]
    kunci = _SUKU_BARISAN[p["aturan"]](p, i)
    suku = _GEN_BARISAN[p["aturan"]](p, max(_panjang_tampil(p), i + 2))
    kandidat = _kandidat_barisan(p, kunci, suku)
    return D.soal("barisan", p, TOPIK, C.JENIS_PG, _BARISAN_TINGKAT[p["kelas"]], _teks_barisan(p, suku),
                  str(kunci), D.ambil_pengecoh(str(kunci), kandidat), _pembahasan_barisan(p, suku, kunci))


# --- hitung_trik: hitung cepat dengan pengelompokan (PG, P2-P6, tingkat 1) -----------------------------
_HITUNG_TINGKAT = 1
# kelas: ((rentang m), (rentang d), (rentang suku terakhir)) untuk pola tanda berulang
_TANDA_RENTANG = {2: ((3, 6), (1, 3), (1, 9)), 3: ((5, 10), (2, 5), (1, 9)), 4: ((10, 25), (3, 9), (1, 19)),
                  5: ((25, 50), (5, 12), (1, 49)), 6: ((50, 100), (8, 25), (1, 99))}
_KALI_PASANGAN = {100: ((25, 4), (50, 2), (5, 20)), 1000: ((125, 8), (250, 4), (500, 2))}
_KALI_PRODUK = {3: 100, 4: 100, 5: 1000, 6: 1000}
_HITUNG_JENIS = {2: ("tanda", "saling")}   # kelas 2 belum perkalian bersusun; kelas lain semua jenis
# kelas: (banyak pasangan min, maks, batas nilai bawah, batas nilai atas)
_SALING_RENTANG = {2: (1, 2, 10, 50), 3: (1, 2, 10, 99), 4: (2, 3, 20, 200), 5: (2, 4, 100, 500), 6: (3, 4, 100, 999)}


def _sampler_tanda(rng, kelas: int) -> Dict:
    (m_lo, m_hi), (d_lo, d_hi), (k_lo, k_hi) = _TANDA_RENTANG[kelas]
    return {"kelas": kelas, "jenis": "tanda", "m": rng.randint(m_lo, m_hi),
            "d": rng.randint(d_lo, d_hi), "akhir": rng.randint(k_lo, k_hi)}


def _sampler_kali(rng, kelas: int) -> Dict:
    p1, p2 = rng.choice(_KALI_PASANGAN[_KALI_PRODUK[kelas]])
    return {"kelas": kelas, "jenis": "kali", "p1": p1, "x": rng.randint(11, 99), "p2": p2}


def _sampler_saling(rng, kelas: int) -> Dict:
    pasang_lo, pasang_hi, nilai_lo, nilai_hi = _SALING_RENTANG[kelas]
    u1, u2 = rng.randint(nilai_lo, nilai_hi), rng.randint(nilai_lo, nilai_hi)
    sisa = [[1, u1], [1, u2], [-1, rng.randint(1, u1 + u2 - 1)]]
    pasangan = [rng.randint(nilai_lo, nilai_hi) for _ in range(rng.randint(pasang_lo, pasang_hi))]
    campur = list(sisa) + [suku for x in pasangan for suku in ([1, x], [-1, x])]
    rng.shuffle(campur)
    k = next(i for i, (tanda, _) in enumerate(campur) if tanda > 0)
    suku = [campur[k]] + campur[:k] + campur[k + 1:]
    return {"kelas": kelas, "jenis": "saling", "suku": suku, "sisa": sisa, "pasangan": pasangan}


def _sampler_hitung_trik(rng, kelas: int) -> Dict:
    jenis = rng.choice(_HITUNG_JENIS.get(kelas, ("tanda", "kali", "saling")))
    return {"tanda": _sampler_tanda, "kali": _sampler_kali, "saling": _sampler_saling}[jenis](rng, kelas)


def _verif_tanda(p: Mapping) -> str:
    total, n = 0, 2 * p["m"]
    for k in range(n):
        suku = p["akhir"] + (n - 1 - k) * p["d"]
        total += suku if k % 2 == 0 else -suku
    return str(total)


def _verif_kali(p: Mapping) -> str:
    satu_kali = 0
    for _ in range(p["p1"]):
        satu_kali += p["x"]
    total = 0
    for _ in range(p["p2"]):
        total += satu_kali
    return str(total)


def _verif_saling(p: Mapping) -> str:
    total = 0
    for tanda, nilai in p["suku"]:
        total += tanda * nilai
    return str(total)


def _verifikator_hitung_trik(p: Mapping) -> str:
    return {"tanda": _verif_tanda, "kali": _verif_kali, "saling": _verif_saling}[p["jenis"]](p)


def _soal_tanda(p: Mapping) -> tuple:
    m, d, n = p["m"], p["d"], 2 * p["m"]
    suku = [p["akhir"] + (n - 1 - k) * d for k in range(n)]
    kunci = m * d
    teks = f"Hitunglah {suku[0]} − {suku[1]} + {suku[2]} − {suku[3]} + ... + {suku[n - 2]} − {suku[n - 1]}."
    kandidat = [
        C.Pengecoh(str(m), "lupa mengalikan selisih tiap pasangan"),
        C.Pengecoh(str(d), "hanya menghitung satu pasangan"),
        C.Pengecoh(str(n * d), "menjumlahkan semua suku tanpa memperhatikan pasangan"),
        C.Pengecoh(str(kunci + d), "menambah satu pasangan lagi"),
        C.Pengecoh(str(kunci - d), "kurang satu pasangan"),
        C.Pengecoh(str((n - 1) * d), "mengambil selisih suku pertama dan terakhir"),
        C.Pengecoh(str(m + d), "menjumlahkan banyak pasangan dengan selisihnya"),
    ]
    langkah = [
        f"Setiap pasangan {suku[0]} − {suku[1]} = {d}, {suku[2]} − {suku[3]} = {d}, dan seterusnya.",
        f"Ada {m} pasangan, masing-masing selisihnya {d}.",
        f"Jadi hasilnya {m} × {d} = {kunci}.",
    ]
    return kunci, teks, kandidat, langkah


def _soal_kali(p: Mapping) -> tuple:
    p1, x, p2 = p["p1"], p["x"], p["p2"]
    produk = p1 * p2
    kunci = x * produk
    teks = f"Hitunglah {p1} × {x} × {p2}."
    kandidat = [
        C.Pengecoh(str(x * (p1 + p2)), "menjumlahkan faktor, bukan mengalikan"),
        C.Pengecoh(str(p1 * x), "lupa mengalikan faktor terakhir"),
        C.Pengecoh(str(x * p2), "lupa mengalikan faktor pertama"),
        C.Pengecoh(str(kunci // 10), "salah letak nol"),
        C.Pengecoh(str(kunci * 10), "menambah nol"),
        C.Pengecoh(str(kunci + produk), "menambah satu kelompok lagi"),
        C.Pengecoh(str(kunci - produk), "kurang satu kelompok"),
    ]
    langkah = [
        f"Kelompokkan {p1} × {p2} lebih dulu: hasilnya {produk}.",
        f"Lalu {x} × {produk} = {kunci}.",
        f"Jadi {p1} × {x} × {p2} = {kunci}.",
    ]
    return kunci, teks, kandidat, langkah


def _ekspresi_saling(suku: list) -> str:
    bagian = [str(suku[0][1])] + [f"{'+' if tanda > 0 else '−'} {nilai}" for tanda, nilai in suku[1:]]
    return " ".join(bagian)


def _soal_saling(p: Mapping) -> tuple:
    (_, u1), (_, u2), (_, u3) = p["sisa"]
    kunci = u1 + u2 - u3
    jumlah_semua = sum(nilai for _, nilai in p["suku"])
    jumlah_positif = sum(nilai for tanda, nilai in p["suku"] if tanda > 0)
    kandidat = [
        C.Pengecoh(str(jumlah_semua), "menjumlahkan semua bilangan tanpa melihat tanda"),
        C.Pengecoh(str(jumlah_positif), "mengabaikan tanda minus"),
        C.Pengecoh(str(kunci + 2 * u3), "tanda minus pada sisa diabaikan"),
        C.Pengecoh(str(kunci + u3), "lupa mengurangi sisa yang negatif"),
        C.Pengecoh(str(kunci + min(p["pasangan"])), "pasangan yang saling meniadakan ikut dihitung"),
        C.Pengecoh(str(kunci + 1), "salah hitung satu"),
        C.Pengecoh(str(kunci - 1), "salah kurang satu"),
    ]
    langkah = [f"Pasangan {x} dan −{x} saling meniadakan (jumlahnya 0)." for x in p["pasangan"]]
    langkah.append(f"Sisa yang tinggal: {u1} + {u2} − {u3} = {kunci}.")
    langkah.append(f"Jadi hasilnya {kunci}.")
    return kunci, f"Hitunglah {_ekspresi_saling(p['suku'])}.", kandidat, langkah


_SOAL_TRIK = {"tanda": _soal_tanda, "kali": _soal_kali, "saling": _soal_saling}


def _bangun_hitung_trik(p: Mapping) -> C.SoalLomba:
    kunci, teks, kandidat, langkah = _SOAL_TRIK[p["jenis"]](p)
    return D.soal("hitung_trik", p, TOPIK, C.JENIS_PG, _HITUNG_TINGKAT, teks, str(kunci),
                  D.ambil_pengecoh(str(kunci), kandidat), langkah)


# --- digit_halaman: angka penomoran halaman, atau kemunculan angka d (isian, P2-P6) -------------------
_HALAMAN_TINGKAT = {2: 3, 3: 3, 4: 3, 5: 3, 6: 3}
_HALAMAN_JENIS = {2: ("total", "kemunculan"), 3: ("total",), 4: ("total",), 5: ("cari", "kemunculan"),
                  6: ("cari", "kemunculan")}
_HALAMAN_N = {2: (12, 60), 3: (30, 150), 4: (60, 300), 5: (100, 500), 6: (100, 999)}
_KEMUNCULAN_N = {2: (20, 100), 5: (30, 500), 6: (200, 2100)}
_PANGKAT_TEMPAT = ((1, "satuan"), (10, "puluhan"), (100, "ratusan"), (1000, "ribuan"))


def _sampler_digit_halaman(rng, kelas: int) -> Dict:
    jenis = rng.choice(_HALAMAN_JENIS[kelas])
    if jenis == "kemunculan":
        return {"kelas": kelas, "jenis": jenis, "N": rng.randint(*_KEMUNCULAN_N[kelas]), "d": rng.randint(0, 9)}
    n = rng.randint(*_HALAMAN_N[kelas])
    if jenis == "cari":
        return {"kelas": kelas, "jenis": jenis, "T": _digit_sampai(n)}
    return {"kelas": kelas, "jenis": jenis, "n": n}


def _grup_digit(n: int) -> list:
    """Kelompok nomor 1 sampai n menurut banyak angkanya: (awal, akhir, lebar)."""
    grup, awal, lebar = [], 1, 1
    while awal <= n:
        grup.append((awal, min(n, awal * 10 - 1), lebar))
        awal, lebar = awal * 10, lebar + 1
    return grup


def _digit_sampai(n: int) -> int:
    return sum((akhir - awal + 1) * lebar for awal, akhir, lebar in _grup_digit(n))


def _halaman_dari_digit(T: int) -> tuple:
    """Kebalikan `_digit_sampai`: (n, awal, lebar, sisa) untuk total angka T yang tepat tercapai."""
    sisa, awal, lebar = T, 1, 1
    while sisa > awal * 9 * lebar:
        sisa -= awal * 9 * lebar
        awal, lebar = awal * 10, lebar + 1
    return awal - 1 + sisa // lebar, awal, lebar, sisa


def _kemunculan_di_tempat(N: int, d: int, pangkat: int) -> int:
    tinggi, cur, rendah = N // (pangkat * 10), N // pangkat % 10, N % pangkat
    if d == 0:
        return 0 if tinggi == 0 else (tinggi - 1) * pangkat + (pangkat if cur > 0 else rendah + 1)
    return tinggi * pangkat + (pangkat if cur > d else rendah + 1 if cur == d else 0)


def _kemunculan_tempat(N: int, d: int) -> list:
    return [(nama, _kemunculan_di_tempat(N, d, pangkat)) for pangkat, nama in _PANGKAT_TEMPAT if pangkat <= N]


def _cari_halaman(T: int) -> str:
    total, halaman = 0, 0
    while total < T:
        halaman += 1
        total += len(str(halaman))
    if total != T:
        raise ValueError(f"total angka {T} tidak tepat tercapai")
    return str(halaman)


def _verifikator_digit_halaman(p: Mapping) -> str:
    """Hitung langsung dengan loop: menulis str(i) lalu menghitung."""
    if p["jenis"] == "cari":
        return _cari_halaman(p["T"])
    if p["jenis"] == "total":
        banyak = 0
        for i in range(1, p["n"] + 1):
            banyak += len(str(i))
        return str(banyak)
    kali = 0
    for i in range(1, p["N"] + 1):
        for huruf in str(i):
            if huruf == str(p["d"]):
                kali += 1
    return str(kali)


def _soal_total(p: Mapping) -> tuple:
    n = p["n"]
    langkah = [f"Nomor {a} sampai {b} ada {b - a + 1} nomor, masing-masing {w} angka: {(b - a + 1) * w} angka."
               for a, b, w in _grup_digit(n)]
    kunci = _digit_sampai(n)
    langkah.append(f"Jumlah seluruhnya {kunci} angka.")
    teks = f"Buku diberi nomor halaman 1 sampai {n}. Berapa banyak angka yang dipakai untuk menulis semua nomor halaman itu?"
    return kunci, teks, langkah


def _soal_cari(p: Mapping) -> tuple:
    n, awal, lebar, sisa = _halaman_dari_digit(p["T"])
    teks = (f"Buku diberi nomor halaman 1, 2, 3, dan seterusnya. Untuk menulis semua nomor halaman itu "
            f"dibutuhkan {p['T']} angka. Berapa halaman buku itu?")
    langkah = [
        "Nomor 1 sampai 9 memakai 9 angka, nomor 10 sampai 99 memakai 180 angka, dan seterusnya.",
        f"Angka yang tersisa {sisa} dipakai untuk nomor {awal} sampai {n}, masing-masing {lebar} angka: "
        f"{sisa} : {lebar} = {sisa // lebar} nomor.",
        f"Jadi buku punya {n} halaman.",
    ]
    return n, teks, langkah


def _soal_kemunculan(p: Mapping) -> tuple:
    tempat = _kemunculan_tempat(p["N"], p["d"])
    kunci = sum(c for _, c in tempat)
    teks = f"Berapa kali angka {p['d']} muncul ketika semua bilangan dari 1 sampai {p['N']} ditulis?"
    langkah = [f"Angka {p['d']} di tempat {nama}: {c} kali." for nama, c in tempat]
    langkah.append(f"Jumlahnya {kunci} kali.")
    return kunci, teks, langkah


_SOAL_HALAMAN = {"total": _soal_total, "cari": _soal_cari, "kemunculan": _soal_kemunculan}


def _bangun_digit_halaman(p: Mapping) -> C.SoalLomba:
    kunci, teks, langkah = _SOAL_HALAMAN[p["jenis"]](p)
    return D.soal("digit_halaman", p, TOPIK, C.JENIS_ISIAN, _HALAMAN_TINGKAT[p["kelas"]], teks, str(kunci),
                  (), langkah)


KELUARGA = (
    D.Keluarga("barisan", TOPIK, C.JENIS_PG, _BARISAN_TINGKAT, (2, 3, 4, 5, 6),
               _sampler_barisan, _bangun_barisan, _verifikator_barisan),
    D.Keluarga("hitung_trik", TOPIK, C.JENIS_PG, _HITUNG_TINGKAT, (2, 3, 4, 5, 6),
               _sampler_hitung_trik, _bangun_hitung_trik, _verifikator_hitung_trik),
    D.Keluarga("digit_halaman", TOPIK, C.JENIS_ISIAN, _HALAMAN_TINGKAT, (2, 3, 4, 5, 6),
               _sampler_digit_halaman, _bangun_digit_halaman, _verifikator_digit_halaman),
)
