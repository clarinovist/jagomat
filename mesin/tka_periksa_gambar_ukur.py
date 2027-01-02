"""Pembaca gambar alat ukur: penggaris, gelas ukur, neraca, pecahan batang."""

import re
from fractions import Fraction

from tka_periksa_dasar import POLA_ANGKA, Tolak, angka, asing
from tka_periksa_svg import alt_cocok, dekat, garis_tepat, hanya, muat, pilah

UJUNG_PENGGARIS = 15
PUNCAK_GELAS = 500
LENGAN_NERACA = (
    (10.0, 100.0, 150.0, 100.0), (170.0, 100.0, 310.0, 100.0), (80.0, 100.0, 80.0, 124.0),
    (240.0, 100.0, 240.0, 124.0), (80.0, 124.0, 240.0, 124.0),
)
TUMPUAN_NERACA = ((160.0, 124.0), (142.0, 156.0), (178.0, 156.0))


def _skala_penggaris(tulisan, garis):
    angka_skala = {int(t.teks): t.f("x") for t in tulisan if t.teks.isdigit()}
    if sorted(angka_skala) != list(range(UJUNG_PENGGARIS + 1)):
        raise Tolak("penggaris: angka skala tidak lengkap")
    nol = angka_skala[0]
    per = (angka_skala[UJUNG_PENGGARIS] - nol) / UJUNG_PENGGARIS
    panjang = [g for g in garis if g.f("x1") == g.f("x2") and dekat(g.f("y2") - g.f("y1"), 14)]
    for nilai, x in angka_skala.items():
        if not dekat(x, nol + nilai * per) or not any(dekat(g.f("x1"), x) for g in panjang):
            raise Tolak("penggaris: angka tidak lurus dengan garisnya")
    return nol, per


def _benda(kotak, tulisan, garis, nol, per):
    """(nama, awal, akhir) satu benda beserta dua garis putus-putus di ujungnya."""
    kiri, kanan = kotak.f("x"), kotak.f("x") + kotak.f("width")
    nama = [
        t for t in tulisan
        if not t.teks.isdigit() and dekat(t.f("x"), (kiri + kanan) / 2, 1)
        and (0 < kotak.f("y") - t.f("y") < 12 or 0 < t.f("y") - kotak.f("y") < 40)
    ]
    putus = [g for g in garis if "stroke-dasharray" in g.atr]
    y_dekat = (kotak.f("y"), kotak.f("y") + kotak.f("height"))
    ujung = [
        g for g in putus
        if any(dekat(g.f("y1"), y) for y in y_dekat)
        and (dekat(g.f("x1"), kiri) or dekat(g.f("x1"), kanan))
    ]
    awal, akhir = (kiri - nol) / per, (kanan - nol) / per
    if len(nama) != 1 or len(ujung) != 2 or not dekat(awal, round(awal), 0.05):
        raise Tolak("penggaris: benda tidak jelas ujungnya")
    if not dekat(akhir, round(akhir), 0.05):
        raise Tolak("penggaris: ujung benda di antara dua angka")
    return nama[0].teks, round(awal), round(akhir)


def _garis_penggaris(batang, nol, per):
    """30 strip setengah cm dan dua garis bantu putus-putus tiap benda."""
    strip = [
        (nol + k * per / 2, 52.0, nol + k * per / 2, 66.0 if k % 2 == 0 else 60.0)
        for k in range(2 * UJUNG_PENGGARIS + 1)
    ]
    bantu = [
        (x, k.f("y") + k.f("height"), x, 52.0) if k.f("y") < 52 else (x, k.f("y"), x, 96.0)
        for k in batang
        for x in (k.f("x"), k.f("x") + k.f("width"))
    ]
    return tuple(strip + bantu)


def penggaris(butir):
    """-> ((nama, awal, akhir), ...) dibaca dari gambar dan sama dengan alt."""
    m = alt_cocok(butir["alt"], r"Penggaris 0 sampai 15 cm\. (.+\.)")
    isi = re.findall(
        r"([A-Z][a-z ]+?) (?:membentang )?dari angka (\d+) sampai (?:angka )?(\d+)\.", m.group(1)
    )
    if len(re.findall(r"\.", m.group(1))) != len(isi):
        raise asing("alt penggaris")
    harap = tuple((a.strip().lower(), int(b), int(c)) for a, b, c in isi)
    elemen = muat(butir)
    hanya(elemen, "rect", "text", "line")
    tulisan, garis = pilah(elemen, "text"), pilah(elemen, "line")
    nol, per = _skala_penggaris(tulisan, garis)
    batang = pilah(elemen, "rect")[1:]
    terbaca = tuple(_benda(k, tulisan, garis, nol, per) for k in batang)
    garis_tepat(elemen, _garis_penggaris(batang, nol, per), "penggaris")
    if terbaca != harap or len(tulisan) != UJUNG_PENGGARIS + 1 + len(harap):
        raise Tolak("penggaris pada gambar berbeda dengan alt")
    if any(not 0 <= a < b <= UJUNG_PENGGARIS for _, a, b in harap):
        raise Tolak("penggaris: ukuran janggal")
    return harap


def _garis_gelas(bagian, nol, per):
    """Tiga garis badan gelas dan strip skala; strip kelipatan 100 mL lebih panjang."""
    badan = [(110.0, 24.0, 110.0, 232.0), (210.0, 24.0, 210.0, 232.0), (110.0, 232.0, 210.0, 232.0)]
    strip = [
        (110.0, nol - i * 100 * per / bagian, 140.0 if i % bagian == 0 else 126.0,
         nol - i * 100 * per / bagian)
        for i in range(5 * bagian + 1)
    ]
    return tuple(badan + strip)


def gelas(butir):
    """-> (bagian per 100 mL, garis di atas, angka dasar, volume)."""
    m = alt_cocok(
        butir["alt"],
        r"Gelas ukur 0 sampai 500 mL\. Tiap 100 mL dibagi (\d+) bagian sama\. "
        r"Permukaan cairan (\d+) garis di atas angka (\d+)\.",
    )
    bagian, naik, dasar = (int(x) for x in m.groups())
    if not (bagian > 1 and 0 <= naik < bagian and dasar % 100 == 0 and dasar < PUNCAK_GELAS):
        raise Tolak("gelas ukur: bacaan janggal")
    elemen = muat(butir)
    hanya(elemen, "rect", "text", "line")
    skala = {int(t.teks): t.f("y") - 5 for t in pilah(elemen, "text") if t.teks.isdigit()}
    if sorted(skala) != list(range(0, PUNCAK_GELAS + 1, 100)):
        raise Tolak("gelas ukur: angka skala tidak lengkap")
    per = (skala[0] - skala[PUNCAK_GELAS]) / PUNCAK_GELAS
    garis_tepat(elemen, _garis_gelas(bagian, skala[0], per), "gelas ukur")
    if [t.teks for t in pilah(elemen, "text") if not t.teks.isdigit()] != ["mL"]:
        raise Tolak("gelas ukur: satuan gambar berbeda")
    cairan = pilah(elemen, "rect")
    volume = dasar + Fraction(100 * naik, bagian)
    if len(cairan) != 1 or not dekat(cairan[0].f("y"), skala[0] - float(volume) * per):
        raise Tolak("gelas ukur: tinggi cairan berbeda dengan alt")
    if not dekat(cairan[0].f("y") + cairan[0].f("height"), skala[0]):
        raise Tolak("gelas ukur: cairan tidak dari dasar")
    return bagian, naik, dasar, volume


def neraca(butir):
    """-> (banyak benda, nama benda, (anak timbangan g, ...))."""
    m = alt_cocok(
        butir["alt"],
        r"Neraca seimbang\. Piring kiri berisi (\d+) ([a-z ]+) yang sama\. "
        r"Piring kanan berisi anak timbangan ((?:%s g(?:, |\.))+)" % POLA_ANGKA,
    )
    banyak, benda = int(m.group(1)), m.group(2)
    timbangan = tuple(angka(x) for x in re.findall(r"(%s) g" % POLA_ANGKA, m.group(3)))
    elemen = muat(butir)
    hanya(elemen, "rect", "text", "line", "polygon")
    garis_tepat(elemen, LENGAN_NERACA, "neraca")
    if [p.titik for p in pilah(elemen, "polygon")] != [TUMPUAN_NERACA]:
        raise Tolak("neraca: tumpuan berubah")
    kotak = pilah(elemen, "rect")
    kiri = [k for k in kotak if k.f("x") + k.f("width") <= 160]
    kanan = sorted((k for k in kotak if k.f("x") >= 160), key=lambda k: k.f("x"))
    tulisan = sorted(pilah(elemen, "text"), key=lambda t: t.f("x"))
    if len(kiri) != banyak or len(kanan) + len(kiri) != len(kotak):
        raise Tolak("neraca: banyak benda pada gambar berbeda dengan alt")
    if [t.teks for t in tulisan] != ["%s g" % x for x in re.findall(r"(\S+) g", m.group(3))]:
        raise Tolak("neraca: anak timbangan berbeda dengan alt")
    if len(kanan) != len(timbangan) or any(
        not k.f("x") < t.f("x") < k.f("x") + k.f("width") for k, t in zip(kanan, tulisan)
    ):
        raise Tolak("neraca: anak timbangan tidak utuh")
    if len({(k.f("width"), k.f("height")) for k in kiri}) != 1:
        raise Tolak("neraca: benda tidak seragam")
    return banyak, benda, timbangan


def batang_pecahan(butir):
    """-> (banyak bagian, banyak diarsir)."""
    m = alt_cocok(
        butir["alt"],
        r"Gambar batang persegi panjang dibagi menjadi (\d+) bagian sama besar\. "
        r"Yang diarsir (\d+) bagian paling kiri\.",
    )
    semua, arsir = int(m.group(1)), int(m.group(2))
    elemen = muat(butir)
    hanya(elemen, "rect")
    petak = sorted(elemen, key=lambda k: k.f("x"))
    if len(petak) != semua or not 0 < arsir < semua:
        raise Tolak("gambar pecahan: banyak bagian berbeda dengan alt")
    if len({(k.f("width"), k.f("height"), k.f("y")) for k in petak}) != 1 or any(
        not dekat(b.f("x"), a.f("x") + a.f("width")) for a, b in zip(petak, petak[1:])
    ):
        raise Tolak("gambar pecahan: bagian tidak sama besar")
    warna = [k.f("fill-opacity") > 0 for k in petak]
    if warna != [i < arsir for i in range(semua)]:
        raise Tolak("gambar pecahan: arsiran berbeda dengan alt")
    return semua, arsir
