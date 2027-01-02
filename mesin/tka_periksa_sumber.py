"""Asal angka yang sah di pembahasan: data soal, tetapan satuan, dan turunan per aturan."""

import re
from fractions import Fraction
from functools import lru_cache
from math import ceil, floor, gcd

from tka_periksa_hitung import angka_teks, nilai_tertulis

# tetapan satuan (hari, jam, sudut, konversi) yang boleh muncul tanpa ada di soal
TETAPAN = frozenset(Fraction(x) for x in (0, 1, 7, 10, 12, 24, 30, 60, 90, 100, 180, 360, 1000))
# kata pada soal yang menyiratkan angka (banyak sisi bangun)
KATA_ANGKA = (("segitiga", 3), ("persegi", 4), ("segi empat", 4), ("segi lima", 5),
              ("segi enam", 6), ("segi delapan", 8))


def kumpulan(teks):
    return set(angka_teks(teks)) | set(nilai_tertulis(teks))


def urai_pecahan(nilai):
    """Nilai beserta pembilang dan penyebut bentuk tak-campurnya."""
    bagian = {Fraction(x) for v in nilai for x in (v.numerator, v.denominator)}
    return set(nilai) | bagian | {Fraction(1, v.denominator) for v in nilai}


def ratakan(nilai):
    """Semua angka di dalam tuple bersarang (nilai/tambahan kunci)."""
    if isinstance(nilai, (int, Fraction)):
        yield Fraction(nilai)
    elif isinstance(nilai, tuple):
        for isi in nilai:
            yield from ratakan(isi)


def data_soal(butir, kunci, opsi=""):
    """Angka yang tertulis di soal (dan di satu pilihan) atau dibaca dari gambarnya."""
    teks = " ; ".join([butir["tanya"], butir["alt"], opsi])
    kata = {Fraction(n) for k, n in KATA_ANGKA if k in teks.lower()}
    return urai_pecahan(kumpulan(teks) | set(ratakan(kunci.tambahan))) | kata


def _campur(himpunan, dasar, operasi):
    return {operasi(a, b) for a in himpunan for b in dasar if operasi(a, b) is not None}


def _bagi(a, b):
    return a / b if b else None


def _skala(himpunan, _dasar):
    """Pembilang setelah pecahan disamakan penyebutnya."""
    pecahan = [v for v in himpunan if v.denominator > 1]
    penyebut = {v.denominator for v in pecahan}
    bersama = {a * b // _fpb(a, b) for a in penyebut for b in penyebut}
    return {Fraction(x) for x in bersama} | {v * p for v in pecahan for p in bersama}


def _fpb(a, b):
    while b:
        a, b = b, a % b
    return a


def _konversi(himpunan, dasar):
    """Ubah satuan: ribuan/ratusan, termasuk 'a km b m' menjadi desimal."""
    kali = {a * f for a in himpunan for f in (100, 1000)} | {a / f for a in himpunan for f in (100, 1000)}
    gabung = {a * 1000 + b for a in dasar for b in dasar} | {a + b / 1000 for a in dasar for b in dasar}
    return kali | gabung


def _desimal(himpunan, dasar):
    """Menit atau meter yang salah dibaca sebagai angka di belakang koma."""
    utuh = [v for v in dasar if v.denominator == 1 and 0 < v < 100]
    return {v / 100 for v in utuh} | {a + b / 100 for a in utuh for b in utuh}


def _koma(himpunan, _dasar):
    """'0,4' dibaca 4."""
    return {v * 10 for v in himpunan if 0 < v < 1}


def _bulat(himpunan, _dasar):
    return {Fraction(f(v)) for v in himpunan for f in (floor, ceil)}


def _paket(_himpunan, dasar):
    """FPB dua banyak benda beserta hasil baginya."""
    utuh = [int(v) for v in dasar if v.denominator == 1 and 1 < v <= BATAS_BENDA]
    pasangan = [(a, b, gcd(a, b)) for a in utuh for b in utuh if a != b]
    return {Fraction(x) for a, b, f in pasangan for x in (f, a // f, b // f)}


def _satu_lagi(himpunan, _dasar):
    """Mencacah angka, bukan jarak: selisih kelebihan satu."""
    return {v + 1 for v in himpunan}


BATAS_BENDA = 10000
# hitungan berkali/berbagi, termasuk pecahan 'a/b', tidak dikenai batas jumlah/selisih
PERKALIAN = re.compile("[×÷/]")
# aturan yang catatannya sah menjumlah dua angka turunan (lama kegiatan, panjang benda)
TURUNAN_GANDA = frozenset(("jadwal_sekolah", "dua_benda", "batang_pernyataan"))
# aturan yang catatannya sah menjumlah/mengurang angka turunan (nilai batang, persen, harga)
ATURAN_TURUNAN_ADITIF = TURUNAN_GANDA | frozenset((
    "target_batang", "belanja", "data_hilang",
    "persen_kegiatan", "persen_air", "persen_tabungan", "persen_kebun"))
# isi satu kotak diagram batang yang lazim dipakai
SKALA = (2, 4, 5, 10, 20, 25, 50)


def _kotak(himpunan, dasar):
    """Banyak kotak (nilai dibagi skala) dan batang yang terbaca meleset satu garis."""
    jumlah = himpunan | {a + b for a in himpunan for b in dasar}
    return ({v / s for v in jumlah for s in SKALA} | {v + s for v in jumlah for s in SKALA}
            | {v - s for v in jumlah for s in SKALA})


def _waktu(himpunan, dasar):
    """Jam (sebagai menit) ditulis JJMM, serta selisih jam dan menitnya."""
    jam = [int(v) for v in dasar if v.denominator == 1 and 60 <= v < 1440]
    tulis = {Fraction(v // 60 * 100 + v % 60) for v in jam}
    menit = {Fraction(v % 60) for v in jam} | {Fraction(v // 60) for v in jam}
    beda = {abs(a - b) for a in menit for b in menit}
    # selisih yang menitnya dikurangkan terbalik
    keliru = {Fraction((b // 60 - a // 60) * 60 + abs(b % 60 - a % 60)) for a in jam for b in jam}
    return tulis | menit | beda | keliru


TURUNAN = {
    "kali": lambda h, d: _campur(h, d, lambda a, b: a * b),
    "jumlah": lambda h, d: _campur(h, d, lambda a, b: a + b),
    # dua hasil kali dijumlah (belanja dua jenis barang)
    "gabung": lambda h, _d: _campur(h, h, lambda a, b: a + b),
    "selisih": lambda h, d: _campur(h, d, lambda a, b: abs(a - b)),
    "bagi": lambda h, d: _campur(h, d, _bagi),
    "skala": _skala,
    "konversi": _konversi,
    "desimal": _desimal,
    "koma": _koma,
    "satu_lagi": _satu_lagi,
    "kotak": _kotak,
    "paket": _paket,
    "bulat": _bulat,
    "waktu": _waktu,
}
KECIL = tuple(range(2, 9))
PECAHAN_SETARA = (("skala", "selisih", "jumlah"), ())
DATA_GAMBAR = (("jumlah", "jumlah"), ())
TIGA_JUMLAH = ("jumlah", "jumlah", "jumlah")
JARAK = (("desimal",), ())
PERSEN = (("koma",), ())
# aturan -> (turunan berurutan, tetapan khusus)
ASAL = {
    "arsir_cokelat": ((), KECIL), "arsir_bedeng": ((), KECIL),
    "arsir_papan": ((), KECIL), "arsir_pita": ((), KECIL),
    "bak_air": (("selisih",), ()), "belanja": (("kali", "gabung"), ()),
    "batang_pernyataan": (("jumlah", "jumlah", "kotak"), KECIL + (9,)),
    "bentuk_buku": ((), KECIL + (20, 25, 50)), "pecahan_senilai": ((), KECIL),
    "bentuk_kawat": ((), KECIL), "botol_penuh": (("konversi",), ()),
    "campur_cairan": PECAHAN_SETARA, "panen": PECAHAN_SETARA, "dua_pita": PECAHAN_SETARA,
    "sisa_buku": PECAHAN_SETARA, "sisa_kue": PECAHAN_SETARA,
    "sisa_kebun": PECAHAN_SETARA, "sisa_dinding": PECAHAN_SETARA,
    "data_hilang": (TIGA_JUMLAH, KECIL), "rata_rata": (TIGA_JUMLAH, KECIL),
    "fungsi": ((), (5, 10000)), "gabungan": (("selisih", "jumlah", "kali", "kali"), ()),
    "dua_benda": (("selisih", "jumlah", "satu_lagi"), ()),
    "harga_pagar": (("jumlah", "jumlah"), (2,)), "isi_dadu": (("kali",), ()),
    "jadwal_sekolah": (("waktu", "selisih"), ()),
    "jarak_kendaraan": JARAK, "jarak_motor": JARAK, "jarak_sepeda": JARAK,
    "lantai_ubin": ((), (2,)), "luas_l": (("selisih", "jumlah"), (2, 4)),
    "luas_segitiga": ((), (2, 4)), "paket_fpb": (("paket",), KECIL),
    "pergi_pulang": (("konversi", "desimal"), (2,)),
    "persen_kegiatan": PERSEN, "persen_tabungan": PERSEN,
    "persen_air": PERSEN, "persen_kebun": PERSEN,
    "piktogram_kosong": DATA_GAMBAR, "piktogram_pernyataan": DATA_GAMBAR,
    "selisih_hari": DATA_GAMBAR, "selisih_warga": DATA_GAMBAR,
    "selisih_baris": DATA_GAMBAR,
    "susun_batang": (("kali", "jumlah", "jumlah"), (3, 4, 5, 6, 8)),
    "tabel_ke_batang": (("bagi",), (1,)), "takar": ((), (2, 5)),
    "taksir_badan": ((), (5, 10, 20, 25, 30, 35, 80, 100)),
    "target_batang": (("jumlah", "jumlah", "kotak"), ()),
    "tuang": (("konversi", "kali", "selisih"), (10000,)),
}


def tetapan(aturan):
    return TETAPAN | {Fraction(x) for x in ASAL.get(aturan, ((), ()))[1]}


@lru_cache(maxsize=64)
def _turunan(aturan, dasar):
    himpunan = set(dasar)
    for nama in ASAL.get(aturan, ((), ()))[0]:
        himpunan |= TURUNAN[nama](himpunan, set(dasar))
    return frozenset(himpunan)


def sumber(aturan, dasar):
    """Semua angka yang boleh disebut pembahasan satu aturan."""
    return _turunan(aturan, frozenset(dasar)) | tetapan(aturan)


def _turunan_berlebihan(aturan, teks, pakai, langsung, tetap):
    """Jumlah/selisih yang angkanya dikarang: ('2 + 27 = 29', '17 + 23 = 40').

    Tetapan khusus aturan hanya sah sebagai pengali/pembagi. Angka turunan hanya sah di
    ATURAN_TURUNAN_ADITIF, paling banyak satu dan tidak bersama tetapan (kecuali TURUNAN_GANDA).
    """
    if PERKALIAN.search(teks) or aturan in TURUNAN_GANDA:
        return False
    if pakai & (tetap - TETAPAN - langsung):
        return True
    turunan = [v for v in pakai if v.denominator == 1 and v not in langsung | tetap]
    if not turunan:
        return False
    if aturan not in ATURAN_TURUNAN_ADITIF:
        return True
    return len(turunan) > 1 or any(v in tetap - langsung and v not in (0, 1) for v in pakai)


def operand_sah(aturan, operand, dasar, hasil=frozenset(), teks=""):
    """Tiap operand punya asal (data soal, turunannya, hasil langkah, atau tetapan) dan
    hitungannya tidak hanya terdiri atas tetapan, kecuali sekadar mencacah 0 dan 1.

    Turunan baru dihitung bila data langsung tidak cukup.
    """
    pakai, tetap = set(operand), tetapan(aturan)
    langsung = set(dasar) | set(hasil)
    if _turunan_berlebihan(aturan, teks, pakai, langsung, tetap):
        return False
    berjangkar_kah = not pakai or bool(pakai - tetap) or bool(pakai & langsung) or pakai <= {0, 1}
    if pakai <= langsung | tetap and berjangkar_kah:
        return True
    turunan = _turunan(aturan, frozenset(dasar))
    return pakai <= langsung | turunan | tetap and (berjangkar_kah or bool(pakai & turunan))
