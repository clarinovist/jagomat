"""Satu cetakan acuan untuk penulis cetakan TKA: KPK dua jadwal. Ikuti susunan ini."""
from __future__ import annotations

from math import gcd

import tka_cetak as C

MATERI = "Kelipatan, faktor, KPK, dan FPB"
_TEMPAT = (("Klub gambar", "klub musik", "bertemu"), ("Ronda pos A", "ronda pos B", "bertugas"),
           ("Kelas renang", "kelas menari", "berlatih"), ("Regu piket taman", "regu piket perpustakaan", "bertugas"),
           ("Klub catur", "klub melukis", "berkumpul"), ("Tim futsal", "tim voli", "berlatih"))


def _sampel(rng):
    a, b = sorted(rng.sample(range(4, 16), 2))
    C.syarat(gcd(a, b) > 1 and b % a != 0, "KPK terlalu mudah atau sama dengan hasil kali")
    return {"a": a, "b": b, "tempat": rng.randrange(len(_TEMPAT))}


def _bangun(p):
    a, b = p["a"], p["b"]
    satu, dua, kerja = _TEMPAT[p["tempat"]]
    fpb = gcd(a, b)
    kpk = a * b // fpb
    return C.Bahan(
        tanya="%s %s setiap %d hari dan %s setiap %d hari. Hari ini keduanya %s. Berapa hari lagi keduanya %s "
              "pada hari yang sama untuk pertama kalinya?" % (satu, kerja, a, dua, b, kerja, kerja),
        pilihan=(
            C.Pilihan("%d hari lagi" % kpk, kpk, benar=True),
            C.Pilihan("%d hari lagi" % (a * b), a * b, keliru=("Hanya dikalikan", "%d × %d = %d" % (a, b, a * b))),
            C.Pilihan("%d hari lagi" % (a + b), a + b, keliru=("Dijumlah, bukan KPK", "%d + %d = %d" % (a, b, a + b))),
            C.Pilihan("%d hari lagi" % fpb, fpb, keliru=("Yang dicari FPB", "FPB %d dan %d = %d" % (a, b, fpb))),
        ),
        langkah=(("Kelipatan %d" % a, ", ".join(str(a * n) for n in range(1, kpk // a + 1))),
                 ("Kelipatan %d" % b, ", ".join(str(b * n) for n in range(1, kpk // b + 1))),
                 ("Yang sama pertama", str(kpk))))


def _hitung(p):
    return next(n for n in range(1, p["a"] * p["b"] + 1) if n % p["a"] == 0 and n % p["b"] == 0)


def _jebakan(p):
    a, b = p["a"], p["b"]
    return (("dikalikan", a * b), ("dijumlah", a + b), ("FPB", gcd(a, b)), ("selisih", b - a), ("yang terbesar", b))


CETAKAN = (C.Cetakan("tka_kpk_jadwal", MATERI, "pg", _sampel, _bangun, _hitung, _jebakan),)
