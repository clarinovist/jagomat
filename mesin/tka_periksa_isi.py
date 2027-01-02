"""Pemeriksa independen soal TKA Matematika kelas 6 (daftar putih).

periksa(butir) -> tuple pesan masalah; kosong berarti soal lolos. Soal yang kalimat,
gambar, atau pembahasannya tidak dikenali penuh ditolak.
"""

import re

import tka_periksa_bilangan  # noqa: F401  (mendaftarkan aturan)
import tka_periksa_data  # noqa: F401
import tka_periksa_geometri  # noqa: F401
import tka_periksa_operasi  # noqa: F401
import tka_periksa_pecahan  # noqa: F401
import tka_periksa_ruang  # noqa: F401
import tka_periksa_satuan  # noqa: F401
import tka_periksa_ukur  # noqa: F401
import tka_periksa_waktu  # noqa: F401
from tka_periksa_bahasan import keliru, langkah_pg, langkah_pernyataan
from tka_periksa_dasar import Tolak
from tka_periksa_ejaan import salah_ketik
from tka_periksa_pola import cari

KOLOM = ("materi", "kelompok", "bentuk", "tanya", "opsi", "kunci", "langkah", "keliru",
         "gambar", "alt")
BANYAK_OPSI = {"pg": 4, "banyak": 4, "bs": 3}
BILANGAN = (
    "Pecahan senilai, dengan gambar dan simbol", "Membandingkan dan mengurutkan pecahan",
    "Hubungan pecahan, desimal, dan persen", "Tambah dan kurang pecahan",
    "Kali dan bagi pecahan dengan bilangan asli", "Tambah, kurang, kali, bagi bilangan cacah",
    "Kelipatan, faktor, KPK, dan FPB",
)
DATA = ("Penyajian data: gambar, piktogram, diagram batang, tabel",
        "Mengambil informasi dan memakai data")
SISA_FORMAT = re.compile(
    r"[{}\\_*`|\n\t\r]|<[a-zA-Z/]|&[a-z]+;|%[sd]|\bNone\b|\bnan\b|  | [,.;:?!](?!\d)|\.\.|,,"
)


def _teks_sah(teks):
    return (isinstance(teks, str) and teks != "" and teks == teks.strip()
            and not SISA_FORMAT.search(teks))


def _semua_teks(butir):
    yield butir["tanya"]
    yield from butir["opsi"]
    for langkah in butir["langkah"]:
        yield from (langkah if isinstance(langkah, list) else [langkah])
    for catatan in butir["keliru"].values():
        yield from catatan


def _bentuk_data(butir):
    """Palang tipe di batas masukan."""
    if not isinstance(butir, dict) or set(butir) != set(KOLOM):
        raise Tolak("kolom soal tidak lengkap atau berlebih")
    for kolom in ("materi", "kelompok", "bentuk", "tanya", "gambar", "alt"):
        if not isinstance(butir[kolom], str):
            raise Tolak("kolom %s bukan teks" % kolom)
    if butir["bentuk"] not in BANYAK_OPSI:
        raise Tolak("bentuk soal tidak dikenali")
    if not isinstance(butir["opsi"], list) or len(butir["opsi"]) != BANYAK_OPSI[butir["bentuk"]]:
        raise Tolak("banyak pilihan tidak sesuai bentuk")
    if not isinstance(butir["langkah"], list) or not isinstance(butir["keliru"], dict):
        raise Tolak("pembahasan atau keliru bukan bentuk yang sah")
    if not all(_teks_sah(t) for t in _semua_teks(butir)):
        raise Tolak("ada teks kosong atau sisa format")


def _ejaan_sah(butir):
    salah = salah_ketik(" ".join([butir["tanya"], *butir["opsi"]]))
    if salah:
        raise Tolak("tidak dikenali: kemungkinan salah ketik '%s'" % salah)


def _kunci_sah(butir):
    kunci = butir["kunci"]
    sah = (isinstance(kunci, list) and all(type(i) is int for i in kunci)
           and kunci == sorted(set(kunci))
           and all(0 <= i < len(butir["opsi"]) for i in kunci))
    if not sah or (butir["bentuk"] == "pg" and len(kunci) != 1):
        raise Tolak("bentuk kunci tidak cocok dengan bentuk soal")
    if butir["bentuk"] == "banyak" and not kunci:
        raise Tolak("soal pilih banyak tanpa jawaban benar")


def _kelompok(materi):
    if materi in BILANGAN:
        return "Bilangan"
    return "Data" if materi in DATA else "Geometri dan pengukuran"


def _periksa_aturan(butir):
    aturan, g = cari(butir)
    if butir["kelompok"] != _kelompok(aturan.materi):
        yield "kelompok tidak cocok dengan materi"
    if bool(aturan.gambar) != bool(butir["gambar"]) or bool(butir["gambar"]) != bool(butir["alt"]):
        raise Tolak("gambar atau alt hilang, atau ada padahal tidak diminta soal")
    kunci = aturan.hitung(g, butir)
    if list(kunci.benar) != butir["kunci"]:
        yield "kunci salah: hitungan sendiri %s, tertulis %s" % (list(kunci.benar), butir["kunci"])
        return
    langkah = langkah_pg if butir["bentuk"] == "pg" else langkah_pernyataan
    for periksa_bagian in (langkah, keliru):
        try:
            periksa_bagian(butir, kunci, aturan.hitung.__name__)
        except Tolak as galat:
            yield str(galat)


def periksa(butir):
    """Daftar masalah satu soal; tuple kosong = baik. Gagal membaca = ditolak."""
    try:
        _bentuk_data(butir)
        _kunci_sah(butir)
        _ejaan_sah(butir)
        return tuple(_periksa_aturan(butir))
    except Tolak as galat:
        return (str(galat),)
    except Exception as galat:  # batas masukan: soal tak terbaca tidak boleh lolos
        return ("tidak dikenali: pemeriksa gagal membaca soal (%s: %s)"
                % (type(galat).__name__, galat),)
