"""Daftar putih bentuk kalimat pembahasan dan keliru (angka disamarkan)."""

import re

from tka_periksa_kalimat_daftar import BENTUK

POLA_KATA = re.compile(r"\d+(?:[.,]\d+)*|[A-Za-z]+(?:-[A-Za-z]+)*|\S")


def kata_soal(butir):
    teks = " ".join([butir["tanya"], butir["alt"]] + list(butir["opsi"]))
    return frozenset(k.lower() for k in POLA_KATA.findall(teks) if k[0].isalpha())


def samarkan(teks):
    """Token kalimat; angka menjadi N dan deret angka diringkas."""
    polos = " ".join("N" if k[0].isdigit() else k for k in POLA_KATA.findall(teks))
    polos = re.sub(r"(?:N )?N / N", "N", polos)
    polos = re.sub(r"N(?: ([+,<]) N)+", r"N\1*", polos)
    return tuple(polos.split(" "))


def _muat(bentuk, token, soal):
    return len(bentuk) == len(token) and all(
        b.lstrip("~") == t or (b.startswith("~") and t.lower() in soal)
        for b, t in zip(bentuk, token)
    )


_PER_PANJANG = {}
for _baris in BENTUK.strip().split("\n"):
    _token = tuple(_baris.split(" "))
    _PER_PANJANG.setdefault(len(_token), []).append(_token)


def dikenal(teks, soal):
    token = samarkan(teks)
    return any(_muat(b, token, soal) for b in _PER_PANJANG.get(len(token), ()))
