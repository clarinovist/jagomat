"""Salah ketik pada bagian bebas soal (nama benda, tempat) yang tidak dijaga templat."""

import re

from tka_periksa_kosakata import KOSAKATA

KATA = re.compile(r"[A-Za-z]{4,}")


def _tertukar(kata):
    """Semua kata yang diperoleh dengan menukar dua huruf bersebelahan."""
    return (kata[:i] + kata[i + 1] + kata[i] + kata[i + 2:]
            for i in range(len(kata) - 1) if kata[i] != kata[i + 1])


def salah_ketik(teks):
    """Kata asing yang sekali tukar huruf menjadi kata dikenal; None bila tidak ada.

    Kata baru yang wajar (nama orang, benda) tetap lolos.
    """
    for kata in (k.lower() for k in KATA.findall(teks)):
        if kata not in KOSAKATA and any(t in KOSAKATA for t in _tertukar(kata)):
            return kata
    return None
