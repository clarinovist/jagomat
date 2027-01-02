"""Gambar soal Tryout TKA: SVG statis tepercaya, kunci -> (markup, teks alternatif).

Warna mengikuti `currentColor` (tanpa hex, tanpa style inline); lebar diatur CSS halaman lewat kelas `tka-gambar`.
Tanpa atribut `id`, karena satu gambar bisa tampil berkali-kali di satu halaman.
"""
from __future__ import annotations

from types import MappingProxyType

import tka_gambar_bentuk as bentuk

KELAS_SVG = "tka-gambar"
_DASAR_Y = 160
_TINGGI_SATUAN = 20
_LEBAR_BATANG = 36


def _bingkai(alt: str, isi: str, tinggi: int = 190) -> str:
    return ('<svg class="%s" viewBox="0 0 320 %d" width="100%%" role="img" xmlns="http://www.w3.org/2000/svg">'
            "<title>%s</title>%s</svg>" % (KELAS_SVG, tinggi, alt, isi))


def _gambar(alt: str, isi: str, tinggi: int = 190) -> tuple:
    return _bingkai(alt, isi, tinggi), alt


def _batang(urutan: int, label: str, nilai: int) -> str:
    x = 56 + urutan * 62
    tinggi = nilai * _TINGGI_SATUAN
    tengah = x + _LEBAR_BATANG // 2
    return ('<rect x="%d" y="%d" width="%d" height="%d" fill="currentColor" fill-opacity="0.35" '
            'stroke="currentColor"/><text x="%d" y="178" text-anchor="middle">%s</text>'
            % (x, _DASAR_Y - tinggi, _LEBAR_BATANG, tinggi, tengah, label))


def _diagram_batang(alt: str, data: tuple) -> tuple:
    """(SVG, alt) diagram batang dengan sumbu 0 sampai 6; `data` = ((label, nilai), ...)."""
    skala = "".join(
        '<text x="30" y="%d" text-anchor="end">%d</text><path d="M36 %dH300" stroke="currentColor" '
        'stroke-opacity="0.2"/>' % (_DASAR_Y - n * _TINGGI_SATUAN + 4, n, _DASAR_Y - n * _TINGGI_SATUAN)
        for n in range(7))
    isi = (
        '<g fill="currentColor" font-size="12">' + skala
        + '<path d="M36 30V%dH300" fill="none" stroke="currentColor" stroke-width="2"/>' % _DASAR_Y
        + "".join(_batang(i, label, nilai) for i, (label, nilai) in enumerate(data))
        + "</g>"
    )
    return _bingkai(alt, isi), alt


GAMBAR = MappingProxyType({
    "contoh_diagram_batang": _diagram_batang(
        "Diagram batang buku dipinjam: Senin 4, Selasa 6, Rabu 3, Kamis 5",
        (("Senin", 4), ("Selasa", 6), ("Rabu", 3), ("Kamis", 5))),
    "t1_1": _gambar(
        "Pita dengan enam bagian sama besar dan dua bagian paling kiri diarsir.",
        bentuk.kisi(16, 12, 288, 48, 1, 6, 2), 72),
    "t1_2": _gambar(
        "Tiga pita sama panjang. P, Q, R dibagi menjadi 2, 4, 6 bagian. "
        "Dari kiri diarsir berturut-turut 1, 2, 4 bagian.",
        bentuk.pita([("P", 2, 1), ("Q", 4, 2), ("R", 6, 4)])),
    "t1_13": _gambar(
        "Kubus satuan satu lapis. Tiga di belakang dan dua di depan kubus kiri dan tengah. "
        "Panah DEPAN menunjukkan sisi depan.",
        bentuk.kubus([[1, 1, 0], [1, 1, 1]], 54, 202, panah=True), 236),
    "t1_14": _gambar(
        "Balok bertanda DEPAN dengan rusuk mendatar 8 cm, tegak 4 cm dan ke belakang 5 cm.",
        bentuk.balok()),
    "t1_27": _gambar(
        "A, O, C segaris. Sinar OB membentuk sudut AOB bertanda 65° dan BOC bertanda x.",
        bentuk.sudut(65)),
    "t1_29": _gambar(
        "Buku dipinjam. Senin 2 gambar, Selasa 4, Rabu 3. Satu gambar mewakili 4 buku.",
        bentuk.piktogram("buku", [("Senin", 2), ("Selasa", 4), ("Rabu", 3)],
                         ["1 gambar = 4 buku"]), 168),
    "t2_1": _gambar(
        "Persegi panjang sama besar. P memiliki tiga bagian dengan dua diarsir. "
        "Q memiliki dua belas bagian tanpa arsiran.",
        bentuk.pita([("P", 3, 2), ("Q", 12, 0)]), 124),
    "t2_2": _gambar(
        "Dua lingkaran sama besar. R memiliki lima juring dengan tiga diarsir. "
        "S memiliki sepuluh juring dengan enam diarsir.",
        bentuk.lingkaran(81, "R", 5, 3) + bentuk.lingkaran(239, "S", 10, 6)),
    "t2_13": _gambar(
        "Tiga tumpukan berjajar setinggi 2, 1, 3 kubus dari kiri ke kanan. Panah DEPAN menunjukkan sisi depan.",
        bentuk.kubus([[2, 1, 3]], 44, 232, panah=True), 274),
    "t2_24": _gambar(
        "Bangun L beralas 19 cm dan tinggi 13 cm. Garis putus-putus melengkapi "
        "potongan kanan atas selebar 4 cm dan setinggi 6 cm.",
        bentuk.bentuk_l(19, 13, 4, 6, "cm"), 210),
    "t2_27": _gambar(
        "Sinar OB di dalam sudut AOC. Busur luar AOC bertanda 142° dan busur dalam AOB 67°.",
        bentuk.sudut(67, 142, label_besar=(232, 82))),
    "t2_29": _gambar(
        "Kelas A lima daun, B tiga daun utuh dan satu belahan daun, C empat daun. "
        "Daun utuh mewakili 6 cap dan belahan daun 3 cap.",
        bentuk.piktogram("daun", [("Kelas A", 5), ("Kelas B", 3.5), ("Kelas C", 4)],
                         ["1 daun = 6 cap", "setengah daun = 3 cap"]), 198),
    "t2_30": _gambar(
        "Tabel Hari dan Jumlah. Senin 27, Selasa 19, Rabu 34, Kamis 16.",
        bentuk.tabel([("Hari", "Jumlah"), ("Senin", 27), ("Selasa", 19),
                      ("Rabu", 34), ("Kamis", 16)])),
    "t3_1": _gambar(
        "Pita R terdiri atas dua belas kotak sama besar. Tujuh kotak paling kiri diarsir.",
        bentuk.kisi(16, 12, 288, 24, 1, 12, 7) + bentuk.teks(160, 61, "Pita R"), 74),
    "t3_2": _gambar(
        "Dua kisi sama besar dengan lima kolom. P dua baris dan empat petak diarsir. "
        "Q tiga baris dan enam petak diarsir.",
        bentuk.kisi(10, 15, 140, 90, 2, 5, 4) + bentuk.teks(80, 129, "P")
        + bentuk.kisi(170, 15, 140, 90, 3, 5, 6) + bentuk.teks(240, 129, "Q"), 144),
    "t3_13": _gambar(
        "Panah DEPAN mengarah ke susunan kubus. Di depan tampak dua bertumpuk di kiri "
        "dan satu kubus di kanan. Di belakang kiri tampak tiga bertumpuk.",
        bentuk.kubus([[2, 1], [3]], 48, 230, panah=True), 262),
    "t3_14": _gambar(
        "Denah tinggi tumpukan kubus. Belakang 0, 3, 2 dan depan 2, 0, 1 dari kiri.",
        bentuk.denah([("Belakang", (0, 3, 2)), ("Depan", (2, 0, 1))])),
    "t3_17": _gambar(
        "Dua gelas berskala 0 hingga 250 mL tiap 10 mL. Sebelum, air tiga garis di atas "
        "100 mL. Sesudah, air empat garis di atas 150 mL dan batu terendam seluruhnya.",
        bentuk.gelas(51, "Sebelum", 130) + bentuk.gelas(211, "Sesudah", 190, True), 276),
    "t3_24": _gambar(
        "Kebun berbentuk L beralas 23 m dan tinggi 17 m dengan potongan di kanan atas "
        "selebar 6 m dan setinggi 4 m.",
        bentuk.bentuk_l(23, 17, 6, 4, "m", "Kebun"), 210),
    "t3_27": _gambar(
        "Sinar OB di dalam sudut AOC. Busur luar AOC bertanda 154° dan busur dalam AOB 67°.",
        bentuk.sudut(67, 154, label_besar=(232, 82))),
    "t3_29": _gambar(
        "Lumut 4 gambar, Pakis 7, Anggrek 5. Satu gambar mewakili 6 pembatas buku.",
        bentuk.piktogram("pembatas", [("Lumut", 4), ("Pakis", 7), ("Anggrek", 5)],
                         ["1 gambar = 6 pembatas buku"]), 168),
})


def svg(kunci: str) -> str:
    """Markup SVG untuk satu kunci; "" bila soal tidak bergambar. Kunci tak dikenal = KeyError."""
    return GAMBAR[kunci][0] if kunci else ""
