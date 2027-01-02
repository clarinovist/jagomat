"""Dasar pemeriksa soal TKA: penolakan, baca/tulis angka Indonesia, pecahan, jam."""

import re
from fractions import Fraction

POLA_BULAT = r"(?:[1-9]\d{0,2}(?:\.\d{3})+|[1-9]\d*|0)"
POLA_ANGKA = POLA_BULAT + r"(?:,\d+)?"
POLA_PECAHAN = r"(?:(?:\d+ )?\d+/\d+|" + POLA_ANGKA + r")"
POLA_JAM = r"(?:[01]\d|2[0-3])\.[0-5]\d"
MENIT_SEHARI = 24 * 60


class Tolak(Exception):
    """Soal ditolak; pesannya dipakai sebagai daftar masalah."""


def asing(alasan):
    """Teks yang tidak dipahami penuh selalu ditolak."""
    return Tolak("tidak dikenali: " + alasan)


def pastikan(syarat, pesan):
    if not syarat:
        raise Tolak(pesan)


def angka(teks):
    """'1.250,5' -> Fraction; bentuk lain ditolak."""
    if not re.fullmatch(POLA_ANGKA, teks):
        raise asing("bukan angka: %r" % teks)
    bulat = teks.split(",")[0]
    if "." not in bulat and len(bulat) > 3:
        raise asing("ribuan tanpa titik: %r" % teks)
    if "," in teks and teks.endswith("0"):
        raise asing("desimal berekor nol: %r" % teks)
    return Fraction(teks.replace(".", "").replace(",", "."))


def pecahan(teks):
    """Angka, 'a/b', atau campuran 'w a/b' menjadi Fraction."""
    if "/" not in teks:
        return angka(teks)
    cocok = re.fullmatch(r"(?:(\d+) )?(\d+)/(\d+)", teks)
    if not cocok or int(cocok.group(3)) == 0:
        raise asing("bukan pecahan: %r" % teks)
    utuh, atas, bawah = cocok.groups()
    if utuh is not None and (int(utuh) == 0 or int(atas) >= int(bawah)):
        raise asing("pecahan campuran janggal: %r" % teks)
    return int(utuh or 0) + Fraction(int(atas), int(bawah))


def jam(teks):
    """'08.45' -> menit sejak tengah malam."""
    if not re.fullmatch(POLA_JAM, teks):
        raise asing("bukan jam: %r" % teks)
    return int(teks[:2]) * 60 + int(teks[3:])


def angka_di(teks):
    """Semua angka (tanpa konteks) dalam teks."""
    return tuple(
        Fraction(x.replace(".", "").replace(",", "."))
        for x in re.findall(POLA_ANGKA, teks)
    )


def bulat_positif(nilai, apa):
    pastikan(nilai > 0 and nilai.denominator == 1, "%s harus bulat positif" % apa)
    return int(nilai)


def dalam(nilai, bawah, atas, apa):
    pastikan(bawah <= nilai <= atas, "besaran tidak wajar: %s = %s" % (apa, nilai))
    return nilai
