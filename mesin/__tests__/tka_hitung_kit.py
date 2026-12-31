"""Pemeriksa hitungan pada langkah pembahasan TKA: membaca notasi Indonesia lalu menghitung ulang dengan pecahan eksak.

Dikenal: 1.000 dan 0,35; pecahan 3/8 dan campuran 1 1/2; persen; satuan panjang, luas, volume, berat, waktu; jam 14.45;
`× ÷ + − ( )`; rantai `=`, `<`, `>`; "a ÷ b = c sisa d"; "..., bukan x". Teks tanpa operator dianggap fakta, bukan hitungan.
Teks berisi operator yang tidak bisa dibaca = `GalatHitung`, tidak pernah dilewati diam-diam.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction as F
from typing import Optional

OPERATOR = "×÷+−=<>"
_M, _L, _G, _MENIT = "m", "m3", "g", "menit"
# satuan -> (dimensi, faktor ke satuan dasar)
SATUAN = {
    "mm": (_M, F(1, 1000)), "cm": (_M, F(1, 100)), "dm": (_M, F(1, 10)), "m": (_M, F(1)), "dam": (_M, F(10)),
    "hm": (_M, F(100)), "km": (_M, F(1000)),
    "cm²": ("m2", F(1, 10000)), "dm²": ("m2", F(1, 100)), "m²": ("m2", F(1)),
    "cm³": (_L, F(1, 10**6)), "dm³": (_L, F(1, 1000)), "m³": (_L, F(1)),
    "mL": (_L, F(1, 10**6)), "cL": (_L, F(1, 10**5)), "dL": (_L, F(1, 10**4)), "L": (_L, F(1, 1000)),
    "liter": (_L, F(1, 1000)), "daL": (_L, F(1, 100)), "hL": (_L, F(1, 10)), "kL": (_L, F(1)),
    "mg": (_G, F(1, 1000)), "cg": (_G, F(1, 100)), "dg": (_G, F(1, 10)), "g": (_G, F(1)), "gram": (_G, F(1)),
    "dag": (_G, F(10)), "hg": (_G, F(100)), "ons": (_G, F(100)), "kg": (_G, F(1000)),
    "detik": (_MENIT, F(1, 60)), "menit": (_MENIT, F(1)), "jam": (_MENIT, F(60)), "hari": (_MENIT, F(1440)),
    "minggu": (_MENIT, F(10080)), "meter": (_M, F(1)),
}
_POLA = re.compile(
    r"\s*(?:(?P<jam>\d{2}\.\d{2}(?![\d.,]))|(?P<angka>\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?)"
    r"|(?P<op>[×÷+−()/%°])|(?P<kata>[A-Za-z][A-Za-z²³/]*))")
# Ukuran bidang, bukan perkalian yang menunggu hasil: "5 cm × 4 cm".
_POLA_UKURAN = re.compile(r"\d+ (?:cm|m) × \d+ (?:cm|m)")


class GalatHitung(Exception):
    """Teks berisi operator tetapi tidak bisa dibaca."""


@dataclass(frozen=True)
class Nilai:
    polos: F                     # angka apa adanya, satuan diabaikan
    dasar: Optional[F] = None    # dalam satuan dasar; None bila tanpa satuan yang dikenal
    dimensi: str = ""


def _potong(teks: str) -> list:
    hasil, i = [], 0
    teks = teks.strip()
    while i < len(teks):
        cocok = _POLA.match(teks, i)
        if cocok is None:
            raise GalatHitung("tidak terbaca: %r" % teks[i:])
        hasil.append((cocok.lastgroup, cocok.group(cocok.lastgroup)))
        i = cocok.end()
    return hasil


def _angka(teks: str) -> F:
    return F(teks.replace(".", "").replace(",", "."))


class _Pembaca:
    def __init__(self, teks: str) -> None:
        self.token, self.i, self.teks = _potong(teks), 0, teks

    def _lihat(self, jarak: int = 0) -> tuple:
        n = self.i + jarak
        return self.token[n] if n < len(self.token) else ("", "")

    def _ambil(self) -> tuple:
        token = self._lihat()
        self.i += 1
        return token

    def semua(self) -> Nilai:
        nilai = self._jumlah()
        if self.i != len(self.token):
            raise GalatHitung("sisa tidak terbaca di %r" % self.teks)
        return nilai

    def _jumlah(self) -> Nilai:
        kiri = self._kali()
        while self._lihat()[1] in ("+", "−"):
            tanda = 1 if self._ambil()[1] == "+" else -1
            kanan = self._kali()
            kiri = _tambah(kiri, kanan, tanda)
        return kiri

    def _kali(self) -> Nilai:
        kiri = self._suku()
        while self._lihat()[1] in ("×", "÷"):
            kali = self._ambil()[1] == "×"
            kiri = _kalikan(kiri, self._suku(), kali)
        return kiri

    def _suku(self) -> Nilai:
        """Satu nilai; "1 jam 10 menit" dan "1 km 250 m" dijumlahkan."""
        hasil = self._satu()
        while hasil.dimensi and self._lihat()[0] == "angka":
            hasil = _tambah(hasil, self._satu(), 1)
        return hasil

    def _satu(self) -> Nilai:
        jenis, isi = self._ambil()
        if isi == "(":
            hasil = self._jumlah()
            if self._ambil()[1] != ")":
                raise GalatHitung("kurung tidak tertutup di %r" % self.teks)
            return self._satuan(hasil.polos) if self._lihat()[0] == "kata" else hasil
        if jenis == "jam":
            menit = int(isi[:2]) * 60 + int(isi[3:])
            return Nilai(F(menit), F(menit), _MENIT)
        if jenis != "angka":
            raise GalatHitung("angka diharapkan, ada %r di %r" % (isi, self.teks))
        return self._satuan(self._pecahan(_angka(isi)))

    def _pecahan(self, angka: F) -> F:
        if self._lihat()[1] == "/":
            self._ambil()
            return angka / _angka(self._ambil()[1])
        if self._lihat()[0] == "angka" and self._lihat(1)[1] == "/":  # campuran: 1 1/2
            atas = _angka(self._ambil()[1])
            self._ambil()
            return angka + atas / _angka(self._ambil()[1])
        return angka

    def _satuan(self, angka: F) -> Nilai:
        if self._lihat()[1] == "%":
            self._ambil()
            return Nilai(angka / 100)
        if self._lihat()[1] == "°":
            self._ambil()
            return Nilai(angka)
        kata = ""
        while self._lihat()[0] == "kata":  # satuan, lalu kata benda bebas ("kubus", "km per jam")
            kata = kata or self._lihat()[1]
            self._ambil()
        if kata in SATUAN:
            dimensi, faktor = SATUAN[kata]
            return Nilai(angka, angka * faktor, dimensi)
        return Nilai(angka)


def _tambah(a: Nilai, b: Nilai, tanda: int) -> Nilai:
    if a.dimensi and b.dimensi and a.dimensi != b.dimensi:
        raise GalatHitung("satuan berbeda jenis dijumlahkan")
    dasar = a.dasar + tanda * b.dasar if a.dimensi and b.dimensi else None
    return Nilai(a.polos + tanda * b.polos, dasar, a.dimensi if dasar is not None else "")


def _kalikan(a: Nilai, b: Nilai, kali: bool) -> Nilai:
    polos = a.polos * b.polos if kali else a.polos / b.polos
    satu = a if a.dimensi else b
    if bool(a.dimensi) == bool(b.dimensi) or (b.dimensi and not kali):
        return Nilai(polos)  # tanpa satuan, atau cm × cm: cukup angkanya
    lain = b.polos if satu is a else a.polos
    return Nilai(polos, satu.dasar * lain if kali else satu.dasar / lain, satu.dimensi)


def _banding(a: Nilai, tanda: str, b: Nilai) -> bool:
    if a.dimensi and b.dimensi:
        if a.dimensi != b.dimensi:
            return False
        kiri, kanan = a.dasar, b.dasar
    else:
        kiri, kanan = a.polos, b.polos
    return {"=": kiri == kanan, "<": kiri < kanan, ">": kiri > kanan}[tanda]


def _sisa(teks: str) -> Optional[bool]:
    cocok = re.fullmatch(r"(\d+) ÷ (\d+) = (\d+) sisa (\d+)", teks)
    if cocok is None:
        return None
    a, b, c, d = (int(n) for n in cocok.groups())
    return divmod(a, b) == (c, d)


def nilai(teks: str) -> Nilai:
    return _Pembaca(teks).semua()


def _klausa(teks: str) -> list:
    return [re.sub(r"^[^×÷+−=<>]*: ", "", k.strip()) for k in re.split(r", |; ", teks)]


def periksa(teks: str) -> tuple:
    """(berapa perbandingan yang dihitung, daftar yang salah). Pecahan/hitungan tak terbaca melempar `GalatHitung`."""
    dihitung, salah, terakhir = 0, [], None
    for klausa in _klausa(teks):
        if klausa.startswith("bukan ") and terakhir is not None:
            dihitung += 1
            if _banding(terakhir, "=", nilai(klausa[6:])):
                salah.append(teks)
            continue
        if not any(o in klausa for o in OPERATOR):
            continue
        sisa = _sisa(klausa)
        if sisa is not None:
            dihitung += 1
            salah += [] if sisa else [teks]
            continue
        bagian = re.split(r"([=<>])", klausa)
        if _POLA_UKURAN.fullmatch(klausa):
            continue
        if len(bagian) == 1:
            raise GalatHitung("hitungan tanpa hasil: %r" % teks)
        sisi = [nilai(b) for b in bagian[::2]]
        dihitung += len(sisi) - 1
        if not all(_banding(a, t, b) for a, t, b in zip(sisi, bagian[1::2], sisi[1:])):
            salah.append(teks)
        terakhir = sisi[-1]
    return dihitung, salah


def sama(teks: str, angka: str) -> bool:
    """Nilai paling akhir di `teks` sama dengan `angka`, satuannya diabaikan."""
    return nilai(_klausa(teks)[-1].split("=")[-1]).polos == nilai(angka).polos


def angka_di(teks: str) -> set:
    """Angka (termasuk pecahan dan persen apa adanya) yang tertulis di teks, untuk mencocokkan hasil dengan kunci."""
    return set(re.findall(r"\d{2}\.\d{2}(?!\d)|\d+(?:\.\d{3})*(?:,\d+)?(?:/\d+)?%?", teks))


def hasil(teks: str) -> set:
    """Angka di sisi sesudah `=` pertama tiap klausa; teks tanpa `=` memakai seluruh angkanya."""
    return set().union(*(angka_di(" ".join(k.split("=")[1:]) if "=" in k else k) for k in _klausa(teks)))
