"""Cetakan soal TKA kelompok Bilangan (1): pecahan senilai, serta membandingkan dan mengurutkan pecahan.

Modul murni. Dua cetakan Bilangan lainnya ada di `tka_cetak_bilangan_b` dan `tka_cetak_bilangan_c`.
Untuk "banyak"/"bs" yang pilihannya boleh sama besar (misalnya 2/4 dan 3/6), `nilai` memuat bentuk tulisannya.
"""
from __future__ import annotations

import operator
from fractions import Fraction
from itertools import combinations
from math import gcd
from types import MappingProxyType

import tka_cetak as C
import tka_gambar
import tka_gambar_bentuk as bentuk

SENILAI = "Pecahan senilai, dengan gambar dan simbol"
BANDING = "Membandingkan dan mengurutkan pecahan"
PRIA = ("Budi", "Made", "Tio", "Wayan", "Bayu", "Togar", "Ujang", "Danu")
WANITA = ("Sari", "Dina", "Rani", "Lina", "Ratna", "Putri", "Ningsih", "Wati")
NAMA = PRIA + WANITA
PENYEBUT = (2, 3, 4, 5, 6, 8, 10, 12)
# Semua pecahan sejati paling sederhana dengan penyebut di atas: (pembilang, penyebut).
SEMUA_PECAHAN = tuple((a, b) for b in PENYEBUT for a in range(1, b) if gcd(a, b) == 1)
POLA_MINIMAL = 3
PEMBANDING = MappingProxyType({">": operator.gt, "<": operator.lt})
KATA_BANDING = MappingProxyType({">": "lebih besar", "<": "lebih kecil"})


def wajib_pola(jebakan: tuple) -> None:
    """Cara salah harus menghasilkan cukup banyak pola jawaban yang berbeda."""
    C.syarat(len({jawaban for _, jawaban in jebakan}) >= POLA_MINIMAL, "pola cara salah kurang beragam")


def teks_pecahan(nilai) -> str:
    """Pecahan paling sederhana ("3/4"), atau bilangan bulat ("2")."""
    return str(Fraction(nilai))


def orang(rng) -> dict:
    """Nama tokoh sintetis: umum, untuk "Pak ...", dan untuk "Bu ..."."""
    return {"nama": rng.choice(NAMA), "pria": rng.choice(PRIA), "wanita": rng.choice(WANITA)}


def panggilan(p) -> dict:
    return {k: p[k] for k in ("nama", "pria", "wanita")}


def kpk_banyak(angka: tuple) -> int:
    hasil = 1
    for a in angka:
        hasil = hasil * a // gcd(hasil, a)
    return hasil


def _pecahan_sejati(rng, penyebut: tuple = PENYEBUT) -> tuple:
    b = rng.choice(penyebut)
    a = rng.choice([x for x in range(1, b) if gcd(x, b) == 1])
    return a, b


# --- pecahan senilai: pita bergambar ---------------------------------------------------------------

_KISAH_PITA = (
    ("Pita milik %s dibagi menjadi bagian-bagian yang sama panjang. Bagian yang diarsir sudah dipakai.",
     "bagian pita yang sudah dipakai"),
    ("Cokelat batang milik %s terbagi menjadi potongan yang sama besar. Potongan yang diarsir sudah dimakan.",
     "bagian cokelat yang sudah dimakan"),
    ("%s mengecat papan yang terbagi menjadi petak sama besar. Petak yang diarsir sudah dicat.",
     "bagian papan yang sudah dicat"),
    ("%s menanam sawi di bedeng yang terbagi menjadi petak sama besar. Petak yang diarsir sudah ditanami.",
     "bagian bedeng yang sudah ditanami"),
)
_BAGIAN_MAKS = 12


def _sampel_pita(rng):
    a, b = _pecahan_sejati(rng, (2, 3, 4, 5, 6))
    kali = rng.choice([m for m in range(2, 7) if b * m <= _BAGIAN_MAKS])
    return {"a": a, "b": b, "kali": kali, "kisah": rng.randrange(len(_KISAH_PITA)), **orang(rng)}


def _gambar_pita(bagian: int, arsir: int) -> tuple:
    alt = ("Gambar batang persegi panjang dibagi menjadi %d bagian sama besar. Yang diarsir %d bagian paling kiri."
           % (bagian, arsir))
    isi = bentuk.kisi(16, 14, 288, 56, 1, bagian, arsir)
    return tka_gambar._bingkai(alt, isi, 84), alt


def _banding_pita(k: int, n: int) -> tuple:
    """Bagian dibandingkan bagian, ditulis yang nilainya di bawah 1 agar tidak mudah dicoret."""
    putih = n - k
    if k < putih:
        return (C.pecahan(k, putih), Fraction(k, putih),
                ("Arsir dibandingkan dengan putih", "%d/(%d − %d) = %d/%d" % (k, n, k, k, putih)))
    return (C.pecahan(putih, k), Fraction(putih, k),
            ("Putih dibandingkan dengan arsir", "(%d − %d)/%d = %d/%d" % (n, k, k, putih, k)))


def _salah_pita(k: int, n: int, m: int) -> tuple:
    """(teks, nilai, keliru) tiga pengecoh."""
    putih = n - k
    return (
        (C.pecahan(putih, n), Fraction(putih, n), ("Yang dihitung bagian putih",
                                                   "(%d − %d)/%d = %d/%d" % (n, k, n, putih, n))),
        _banding_pita(k, n),
        (C.pecahan(k // m, n), Fraction(k // m, n), ("Penyebut lupa ikut dibagi",
                                                     "(%d ÷ %d)/%d = %d/%d" % (k, m, n, k // m, n))),
    )


def _bangun_pita(p):
    a, b, m = p["a"], p["b"], p["kali"]
    k, n = a * m, b * m
    pembuka, ditanya = _KISAH_PITA[p["kisah"]]
    gambar, alt = _gambar_pita(n, k)
    benar = C.Pilihan(C.pecahan(a, b), Fraction(a, b), benar=True)
    salah = tuple(C.Pilihan(t, v, keliru=kl) for t, v, kl in _salah_pita(k, n, m))
    return C.Bahan(
        tanya="Perhatikan gambar. %s Pecahan mana yang senilai dengan %s?" % (pembuka % p["nama"], ditanya),
        pilihan=(benar,) + salah,
        langkah=(("Bagian yang diarsir", "%d/%d" % (k, n)),
                 ("Atas dan bawah dibagi %d" % m, "%d/%d = %d/%d" % (k, n, a, b))),
        gambar=gambar, alt=alt)


def _hitung_pita(p):
    petak = (1,) * (p["a"] * p["kali"]) + (0,) * ((p["b"] - p["a"]) * p["kali"])
    arsir, semua = sum(petak), len(petak)
    return next(Fraction(x, y) for y in range(1, semua + 1) for x in range(y + 1) if x * semua == y * arsir)


def _jebakan_pita(p):
    m = p["kali"]
    k, n = p["a"] * m, p["b"] * m
    return (("bagian putih", Fraction(n - k, n)), ("arsir banding putih", _banding_pita(k, n)[1]),
            ("pembilang saja dibagi", Fraction(k // m, n)), ("penyebut saja dibagi", Fraction(k, n // m)),
            ("atas bawah dikurangi", Fraction(k - m, n - m)))


# --- pecahan senilai: berapa potong ----------------------------------------------------------------

_KISAH_POTONG = (
    ("Ayah memotong martabak menjadi {d} potong sama besar. {nama} boleh mengambil {pec} martabak itu. "
     "Berapa potong yang boleh diambil {nama}?", "potong"),
    ("Pak {pria} membagi kebunnya menjadi {d} petak sama luas. Cabai ditanam di {pec} bagian kebun. "
     "Berapa petak yang ditanami cabai?", "petak"),
    ("{nama} memotong pita menjadi {d} bagian sama panjang. Ia memakai {pec} dari seluruh pita. "
     "Berapa bagian yang ia pakai?", "bagian"),
    ("Dinding mural dibagi menjadi {d} kotak sama besar. Kelompok {nama} mengecat {pec} dinding itu. "
     "Berapa kotak yang mereka cat?", "kotak"),
)


def _sampel_potong(rng):
    b = rng.randrange(3, 9)
    a = rng.choice([x for x in range(2, b) if gcd(x, b) == 1] or [0])
    C.syarat(a > 0, "pembilang tidak ada")
    return {"a": a, "b": b, "kali": rng.randrange(2, 5), "kisah": rng.randrange(len(_KISAH_POTONG)),
            **orang(rng)}


def _bangun_potong(p):
    a, b, m = p["a"], p["b"], p["kali"]
    d, jawab = b * m, a * m
    kisah, satuan = _KISAH_POTONG[p["kisah"]]
    tambah = a + (d - b)
    salah = (
        (a, ("Pembilang tidak ikut dikali", "%d × 1 = %d" % (a, a))),
        (tambah, ("Pembilang ditambah, bukan dikali", "%d + (%d − %d) = %d" % (a, d, b, tambah))),
        (d - jawab, ("Yang dihitung sisanya", "%d − %d = %d" % (d, jawab, d - jawab))),
    )
    return C.Bahan(
        tanya=kisah.format(d=d, pec=C.pecahan(a, b), **panggilan(p)),
        pilihan=(C.Pilihan("%d %s" % (jawab, satuan), jawab, benar=True),)
        + tuple(C.Pilihan("%d %s" % (v, satuan), v, keliru=kl) for v, kl in salah),
        langkah=(("Banyaknya tiap 1/%d bagian" % b, "%d ÷ %d = %d" % (d, b, m)),
                 ("Ambil %d bagian seperti itu" % a, "%d × %d = %d" % (a, m, jawab))))


def _hitung_potong(p):
    d = p["b"] * p["kali"]
    kelompok = tuple(len(range(i, d, p["b"])) for i in range(p["b"]))
    return sum(kelompok[:p["a"]])


def _jebakan_potong(p):
    a, b, m = p["a"], p["b"], p["kali"]
    d = b * m
    return (("pembilang saja", a), ("ditambah", a + d - b), ("sisanya", d - a * m), ("hanya dibagi", m),
            ("penyebut saja", b))


# --- pecahan senilai: pilih semua ------------------------------------------------------------------


def _sampel_pilih(rng):
    a, b = _pecahan_sejati(rng, (3, 4, 5, 6, 7, 8))
    tambah = rng.randrange(1, 6)
    r, s = rng.sample((2, 3, 4), 2)
    salah_tambah, salah_kali = (a + tambah, b + tambah), (a * r, b * s)
    if rng.random() < 0.5:
        kali = (2,) + tuple(rng.sample((3, 4, 5, 6), 1))
        salah = (salah_tambah, salah_kali)
    else:
        kali = (2,) + tuple(rng.sample((3, 4, 5, 6), 2))
        salah = (salah_kali,)
    opsi = tuple((a * m, b * m) for m in kali) + salah
    jenis = ("benar",) * len(kali) + (("tambah", "kali") if len(salah) == 2 else ("kali",))
    p = {"a": a, "b": b, "opsi": opsi, "jenis": jenis, "tambah": tambah, "r": r, "s": s}
    wajib_pola(_jebakan_pilih(p))
    return p


def _butir_pilih(p, x: int, y: int, jenis: str) -> C.Pilihan:
    a, b = p["a"], p["b"]
    teks, nilai = C.pecahan(x, y), ("pecahan", x, y)
    if jenis == "benar":
        m = y // b
        return C.Pilihan(teks, nilai, benar=True, cara="(%d × %d)/(%d × %d) = %s" % (a, m, b, m, teks))
    if jenis == "tambah":
        t = p["tambah"]
        keliru = ("Atas dan bawah ditambah angka sama", "(%d + %d)/(%d + %d) = %s" % (a, t, b, t, teks))
    else:
        keliru = ("Atas dan bawah dikali angka berbeda",
                  "(%d × %d)/(%d × %d) = %s" % (a, p["r"], b, p["s"], teks))
    return C.Pilihan(teks, nilai, keliru=keliru, cara="%s ≠ %d/%d" % (teks, a, b))


def _bangun_pilih(p):
    return C.Bahan(
        tanya="Pilih semua pecahan yang senilai dengan %d/%d." % (p["a"], p["b"]),
        pilihan=tuple(_butir_pilih(p, x, y, j) for (x, y), j in zip(p["opsi"], p["jenis"])))


def _hitung_pilih(p):
    def sama(x, y):
        satuan = kpk_banyak((y, p["b"]))
        return x * (satuan // y) == p["a"] * (satuan // p["b"])

    return tuple(sama(x, y) for x, y in p["opsi"])


def _jebakan_pilih(p):
    a, b = p["a"], p["b"]
    cara = (("ditambah angka sama", lambda x, y: x - a == y - b),
            ("asal sama-sama kelipatan", lambda x, y: x % a == 0 and y % b == 0),
            ("pembilang saja", lambda x, y: x % a == 0),
            ("hanya tahu dikali dua", lambda x, y: (x, y) == (2 * a, 2 * b)))
    return tuple((nama, tuple(f(x, y) for x, y in p["opsi"])) for nama, f in cara)


# --- mengurutkan pecahan ---------------------------------------------------------------------------

_KISAH_URUT = (
    ("{0} minum {1} liter air, {2} minum {3} liter, dan {4} minum {5} liter.",
     "yang minum paling sedikit sampai paling banyak"),
    ("Jarak rumah {0} ke sekolah {1} km, rumah {2} {3} km, dan rumah {4} {5} km.",
     "yang rumahnya paling dekat sampai paling jauh"),
    ("Tiga anak membaca buku yang sama. {0} sudah membaca {1} bagian, {2} {3} bagian, dan {4} {5} bagian.",
     "yang membaca paling sedikit sampai paling banyak"),
    ("Pita {0} panjangnya {1} meter, pita {2} {3} meter, dan pita {4} {5} meter.",
     "pemilik pita terpendek sampai terpanjang"),
)


def _layak_urut(trio: tuple) -> bool:
    """Pembilang, penyebut, sisa bagian, dan nilainya semua berbeda, dengan penyebut bersama yang wajar."""
    ukuran = (lambda a, b: a, lambda a, b: b, lambda a, b: b - a, Fraction)
    return all(len({f(*x) for x in trio}) == 3 for f in ukuran) and kpk_banyak(tuple(b for _, b in trio)) <= 60


_TRIO_URUT = tuple(t for t in combinations(SEMUA_PECAHAN, 3) if _layak_urut(t))


def _sampel_urut(rng):
    pecahan = tuple(rng.sample(rng.choice(_TRIO_URUT), 3))
    return {"pecahan": pecahan, "nama": tuple(rng.sample(NAMA, 3)), "kisah": rng.randrange(len(_KISAH_URUT))}


def _urut(p, kunci) -> tuple:
    return tuple(n for n, _ in sorted(zip(p["nama"], p["pecahan"]), key=lambda x: kunci(*x[1])))


def _jebakan_urut(p):
    benar = _urut(p, Fraction)
    return (("pembilang saja", _urut(p, lambda a, b: a)), ("penyebut besar dikira kecil", _urut(p, lambda a, b: -b)),
            ("penyebut kecil dikira kecil", _urut(p, lambda a, b: b)), ("urutan terbalik", benar[::-1]),
            ("sisa bagian saja", _urut(p, lambda a, b: a - b)))


def _keliru_urut(p, nama: str) -> tuple:
    deret = lambda angka, tanda: tanda.join(str(x) for x in angka)
    atas = sorted(a for a, _ in p["pecahan"])
    bawah = sorted(b for _, b in p["pecahan"])
    sisa = sorted((b - a for a, b in p["pecahan"]), reverse=True)
    return {
        "pembilang saja": ("Hanya membandingkan pembilang", "pembilang " + deret(atas, " < ")),
        "penyebut besar dikira kecil": ("Hanya membandingkan penyebut", "penyebut " + deret(bawah[::-1], ", ")),
        "penyebut kecil dikira kecil": ("Penyebut besar dikira nilai besar", "penyebut " + deret(bawah, " < ")),
        "urutan terbalik": ("Urutannya terbalik", "ditulis dari yang terbesar"),
        "sisa bagian saja": ("Hanya melihat bagian yang kurang", "bagian kurang: " + deret(sisa, ", ")),
    }[nama]


def _pilihan_urut(p) -> tuple:
    benar = _urut(p, Fraction)
    hasil = (C.Pilihan(", ".join(benar), benar, benar=True),)
    for nama, urutan in _jebakan_urut(p):
        if len(hasil) < 4 and urutan not in tuple(x.nilai for x in hasil):
            hasil += (C.Pilihan(", ".join(urutan), urutan, keliru=_keliru_urut(p, nama)),)
    C.syarat(len(hasil) == 4, "pengecoh kurang")
    return hasil


def _bangun_urut(p):
    kalimat, ditanya = _KISAH_URUT[p["kisah"]]
    isian = [x for n, (a, b) in zip(p["nama"], p["pecahan"]) for x in (n, C.pecahan(a, b))]
    satuan = kpk_banyak(tuple(b for _, b in p["pecahan"]))
    sama = sorted(a * satuan // b for a, b in p["pecahan"])
    return C.Bahan(
        tanya="%s Urutan nama dari %s adalah …" % (kalimat.format(*isian), ditanya),
        pilihan=_pilihan_urut(p),
        langkah=(("Samakan penyebut jadi %d" % satuan,
                  ", ".join("%d/%d = %d/%d" % (a, b, a * satuan // b, satuan) for a, b in p["pecahan"])),
                 ("Urutkan pembilang barunya", " < ".join(str(x) for x in sama)),
                 ("Tulis namanya", ", ".join(_urut(p, Fraction)))))


def _hitung_urut(p):
    satuan = kpk_banyak(tuple(b for _, b in p["pecahan"]))
    terisi = {n: len(range(0, a * satuan, b)) for n, (a, b) in zip(p["nama"], p["pecahan"])}
    return tuple(sorted(terisi, key=terisi.get))


# --- membandingkan: benar atau salah ---------------------------------------------------------------

_CARA_BANDING = (
    ("pembilang", lambda a, b: a, "Hanya membandingkan pembilang"),
    ("penyebut besar", lambda a, b: b, "Penyebut besar dikira nilai besar"),
    ("penyebut kecil", lambda a, b: -b, "Hanya melihat penyebut terkecil"),
    ("sisa bagian", lambda a, b: a - b, "Hanya melihat bagian yang kurang"),
)


def _alasan(nama: str, x: tuple, y: tuple, tanda: str) -> str:
    if nama == "pembilang":
        return "pembilang %d %s %d" % (x[0], tanda, y[0])
    if nama == "sisa bagian":
        return "kurang %d bagian dan kurang %d bagian" % (x[1] - x[0], y[1] - y[0])
    return "penyebut %d dan %d" % (x[1], y[1])


_PASANGAN_BANDING = tuple(
    (x, y) for x in SEMUA_PECAHAN for y in SEMUA_PECAHAN
    if x[0] != y[0] and x[1] != y[1] and Fraction(*x) != Fraction(*y) and kpk_banyak((x[1], y[1])) <= 60)


def _sampel_banding(rng):
    p = {"butir": tuple(rng.choice(_PASANGAN_BANDING) + (rng.choice((">", "<")),) for _ in range(3))}
    wajib_pola(_jebakan_banding(p))
    return p


def _butir_banding(x: tuple, y: tuple, tanda: str) -> C.Pilihan:
    teks = "%s %s daripada %s." % (C.pecahan(*x), KATA_BANDING[tanda], C.pecahan(*y))
    satuan = kpk_banyak((x[1], y[1]))
    kiri, kanan = x[0] * satuan // x[1], y[0] * satuan // y[1]
    cara = "%d/%d %s %d/%d" % (kiri, satuan, ">" if kiri > kanan else "<", kanan, satuan)
    nilai = (x, tanda, y)
    if PEMBANDING[tanda](Fraction(*x), Fraction(*y)):
        return C.Pilihan(teks, nilai, benar=True, cara=cara)
    for nama, ukur, ket in _CARA_BANDING:
        if PEMBANDING[tanda](ukur(*x), ukur(*y)):
            return C.Pilihan(teks, nilai, keliru=(ket, _alasan(nama, x, y, tanda)), cara=cara)
    raise C.ParameterTidakSah("pernyataan salah ini tidak menjebak")


def _bangun_banding(p):
    return C.Bahan(
        tanya="Tentukan benar atau salah setiap pernyataan tentang pecahan berikut.",
        pilihan=tuple(_butir_banding(*b) for b in p["butir"]))


def _hitung_banding(p):
    def benar(x, y, tanda):
        silang_kiri, silang_kanan = x[0] * y[1], y[0] * x[1]
        return silang_kiri > silang_kanan if tanda == ">" else silang_kiri < silang_kanan

    return tuple(benar(*b) for b in p["butir"])


def _jebakan_banding(p):
    return tuple((nama, tuple(PEMBANDING[t](ukur(*x), ukur(*y)) for x, y, t in p["butir"]))
                 for nama, ukur, _ in _CARA_BANDING)


# --- membandingkan: mana yang cukup ----------------------------------------------------------------

_KISAH_CUKUP = (
    ("{nama} memerlukan pita paling sedikit {pec} meter untuk mengikat kado. Pilih semua pita yang cukup panjang.",
     ("Pita merah", "Pita biru", "Pita hijau", "Pita kuning"), "meter"),
    ("Kue {nama} memerlukan santan paling sedikit {pec} liter. Pilih semua wadah yang isi santannya cukup.",
     ("Wadah merah", "Wadah biru", "Wadah hijau", "Wadah kuning"), "liter"),
    ("Pak {pria} memerlukan papan paling sedikit {pec} meter untuk membuat rak. Pilih semua papan yang cukup panjang.",
     ("Papan jati", "Papan mahoni", "Papan sengon", "Papan bambu"), "meter"),
)
_CARA_CUKUP = (
    ("pembilang", lambda x, y, a, b: x >= a, "Hanya membandingkan pembilang",
     lambda x, y, a, b: "pembilang %d ≥ %d" % (x, a)),
    ("penyebut besar", lambda x, y, a, b: y >= b, "Penyebut besar dikira nilai besar",
     lambda x, y, a, b: "penyebut %d ≥ %d" % (y, b)),
    ("penyebut kecil", lambda x, y, a, b: y <= b, "Hanya melihat penyebut yang kecil",
     lambda x, y, a, b: "penyebut %d ≤ %d" % (y, b)),
    ("sisa bagian", lambda x, y, a, b: y - x <= b - a, "Hanya melihat bagian yang kurang",
     lambda x, y, a, b: "kurang %d bagian, batasnya %d" % (y - x, b - a)),
)


def _sampel_cukup(rng):
    a, b = _pecahan_sejati(rng, (3, 4, 5, 6, 8))
    opsi = tuple(rng.sample(SEMUA_PECAHAN, 3))
    kali = rng.choice((2, 3))
    keempat = (a * kali, b * kali) if rng.random() < 0.5 and b * kali <= 12 else rng.choice(SEMUA_PECAHAN)
    opsi = opsi + (keempat,)
    C.syarat(len({Fraction(*x) for x in opsi}) == 4, "panjang kembar")
    C.syarat(kpk_banyak(tuple(y for _, y in opsi) + (b,)) <= 120, "penyebut bersama terlalu besar")
    p = {"a": a, "b": b, "opsi": opsi, "kisah": rng.randrange(len(_KISAH_CUKUP)), **orang(rng)}
    wajib_pola(_jebakan_cukup(p))
    return p


def _butir_cukup(p, benda: str, satuan: str, x: int, y: int) -> C.Pilihan:
    a, b = p["a"], p["b"]
    sama = kpk_banyak((y, b))
    kiri, batas = x * sama // y, a * sama // b
    cara = "%d/%d %s %d/%d" % (kiri, sama, "≥" if kiri >= batas else "<", batas, sama)
    teks, nilai = "%s: %d/%d %s" % (benda, x, y, satuan), (benda, x, y)
    if Fraction(x, y) >= Fraction(a, b):
        return C.Pilihan(teks, nilai, benar=True, cara=cara)
    for _, cukup, ket, alasan in _CARA_CUKUP:
        if cukup(x, y, a, b):
            return C.Pilihan(teks, nilai, keliru=(ket, alasan(x, y, a, b)), cara=cara)
    raise C.ParameterTidakSah("pilihan salah ini tidak menjebak")


def _bangun_cukup(p):
    kalimat, benda, satuan = _KISAH_CUKUP[p["kisah"]]
    return C.Bahan(
        tanya=kalimat.format(pec=C.pecahan(p["a"], p["b"]), **panggilan(p)),
        pilihan=tuple(_butir_cukup(p, nama, satuan, x, y) for nama, (x, y) in zip(benda, p["opsi"])))


def _hitung_cukup(p):
    sama = kpk_banyak(tuple(y for _, y in p["opsi"]) + (p["b"],))
    batas = len(range(0, p["a"] * sama, p["b"]))
    return tuple(len(range(0, x * sama, y)) >= batas for x, y in p["opsi"])


def _jebakan_cukup(p):
    return tuple((nama, tuple(f(x, y, p["a"], p["b"]) for x, y in p["opsi"])) for nama, f, _, _ in _CARA_CUKUP)


CETAKAN = (
    C.Cetakan("tka_senilai_pita", SENILAI, "pg", _sampel_pita, _bangun_pita, _hitung_pita, _jebakan_pita),
    C.Cetakan("tka_senilai_potong", SENILAI, "pg", _sampel_potong, _bangun_potong, _hitung_potong,
              _jebakan_potong),
    C.Cetakan("tka_senilai_pilih", SENILAI, "banyak", _sampel_pilih, _bangun_pilih, _hitung_pilih, _jebakan_pilih),
    C.Cetakan("tka_urut_pecahan", BANDING, "pg", _sampel_urut, _bangun_urut, _hitung_urut, _jebakan_urut),
    C.Cetakan("tka_banding_pecahan", BANDING, "bs", _sampel_banding, _bangun_banding, _hitung_banding,
              _jebakan_banding),
    C.Cetakan("tka_pecahan_cukup", BANDING, "banyak", _sampel_cukup, _bangun_cukup, _hitung_cukup, _jebakan_cukup),
)
