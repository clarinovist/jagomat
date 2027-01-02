"""Pembantu memeriksa pilihan jawaban pg dan pernyataan banyak/benar-salah."""

import re

from tka_periksa_dasar import POLA_ANGKA, POLA_PECAHAN, Tolak, angka, asing, pecahan
from tka_periksa_hitung import nilai_tertulis
from tka_periksa_pola import Kunci, cocok, templat


def berpasangan_beda(nilai):
    if len(set(nilai)) != len(nilai):
        raise Tolak("ada dua pilihan yang senilai")


def pg(butir, jawaban, baca, **lain):
    """Satu dan hanya satu opsi harus bernilai sama dengan jawaban."""
    nilai = [baca(o) for o in butir["opsi"]]
    berpasangan_beda(nilai)
    benar = [i for i, v in enumerate(nilai) if v == jawaban]
    if not benar:
        raise Tolak("tidak ada pilihan yang benar (jawaban %s)" % jawaban)
    return Kunci(tuple(benar), (jawaban,), opsi=tuple(nilai), **lain)


def baca_satuan(satuan="", pola=POLA_ANGKA, awalan=""):
    """Pembaca opsi '12 cm', 'Rp5.000', 'pukul 08.00' dengan satuan wajib."""
    ekor = " " + satuan if satuan and satuan not in ("%", "°") else satuan
    lengkap = re.compile(re.escape(awalan) + "(" + pola + ")" + re.escape(ekor))

    def baca(opsi):
        m = lengkap.fullmatch(opsi)
        if not m:
            raise asing("pilihan %r (harus bersatuan %r)" % (opsi, satuan))
        return pecahan(m.group(1))

    return baca


def pg_angka(butir, jawaban, satuan="", awalan="", pola=POLA_ANGKA):
    return pg(butir, jawaban, baca_satuan(satuan, pola, awalan), satuan=satuan)


def pg_pecahan(butir, jawaban, satuan=""):
    return pg_angka(butir, jawaban, satuan, pola=POLA_PECAHAN)


def _wajib(opsi, nilai):
    """Angka pada pilihan beserta hasilnya: semuanya harus dikutip pembahasannya."""
    hasil = () if nilai is None else (nilai if isinstance(nilai, tuple) else (nilai,))
    return nilai_tertulis(opsi) + hasil


def pernyataan(butir, daftar, kutip=False):
    """Tiap opsi harus cocok satu templat; fungsi -> benar atau (benar, nilai)."""
    pola = [(templat(t), f) for t, f in daftar]
    hasil = []
    if len(set(butir["opsi"])) != len(butir["opsi"]):
        raise Tolak("ada pilihan kembar")
    for opsi in butir["opsi"]:
        for regex, fungsi in pola:
            g = cocok(regex, opsi)
            if g is not None:
                keluar = fungsi(g)
                hasil.append(keluar if isinstance(keluar, tuple) else (keluar, None))
                break
        else:
            raise asing("pernyataan %r" % opsi)
    benar = tuple(i for i, (b, _) in enumerate(hasil) if b)
    nilai = tuple(v for _, v in hasil)
    if kutip:
        nilai = tuple(_wajib(o, v) for o, v in zip(butir["opsi"], nilai))
    return Kunci(benar, nilai)


def n(g, kunci):
    return angka(g[kunci])


def p(g, kunci):
    return pecahan(g[kunci])
