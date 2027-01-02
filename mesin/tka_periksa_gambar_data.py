"""Pembaca gambar data: tabel, jadwal, diagram batang, piktogram."""

import re
from fractions import Fraction

from tka_periksa_dasar import POLA_ANGKA, POLA_JAM, Tolak, angka, asing, jam
from tka_periksa_svg import alt_cocok, dekat, garis_tepat, hanya, muat, pilah

def _sel(elemen):
    """Baris-baris tabel; tiap tulisan harus tepat di dalam satu kotak."""
    hanya(elemen, "rect", "text")
    kotak, tulisan = pilah(elemen, "rect"), pilah(elemen, "text")
    if len(kotak) != len(tulisan):
        raise Tolak("tabel: banyak kotak dan isi berbeda")
    baris = {}
    for k in kotak:
        isi = [
            t for t in tulisan
            if k.f("x") < t.f("x") < k.f("x") + k.f("width")
            and k.f("y") < t.f("y") < k.f("y") + k.f("height")
        ]
        if len(isi) != 1:
            raise Tolak("tabel: kotak tanpa isi tunggal")
        baris.setdefault(k.f("y"), []).append((k.f("x"), isi[0].teks))
    hasil = tuple(tuple(t for _, t in sorted(baris[y])) for y in sorted(baris))
    if len({len(b) for b in hasil}) != 1:
        raise Tolak("tabel: lebar baris tidak sama")
    return hasil


def tabel(butir):
    """-> (judul, kepala, baris)."""
    m = alt_cocok(butir["alt"], r"(Tabel [^.]+)\. Kolom: ([^.]+)\. Isi: (.+)\.")
    kepala = tuple(m.group(2).split(", "))
    baris = tuple(tuple(x.split(", ")) for x in m.group(3).split("; "))
    if _sel(muat(butir)) != (kepala,) + baris:
        raise Tolak("isi tabel pada gambar berbeda dengan alt")
    if len({b[0] for b in baris}) != len(baris):
        raise Tolak("tabel: nama baris kembar")
    return m.group(1), kepala, baris


def jadwal(butir):
    """-> ((kegiatan, mulai, selesai), ...) dalam menit."""
    m = alt_cocok(
        butir["alt"],
        r"Tabel jadwal\. ((?:[A-Z][a-z ]+ pukul %s sampai %s\. ?)+)" % (POLA_JAM, POLA_JAM),
    )
    isi = re.findall(r"([A-Z][a-z ]+) pukul (\S+) sampai (\d\d\.\d\d)\.", m.group(1))
    harap = (("Kegiatan", "Pukul"),) + tuple((k, "%s–%s" % (a, b)) for k, a, b in isi)
    if _sel(muat(butir)) != harap:
        raise Tolak("jadwal pada gambar berbeda dengan alt")
    hasil = tuple((k, jam(a), jam(b)) for k, a, b in isi)
    urut = [t for _, a, b in hasil for t in (a, b)]
    if urut != sorted(urut) or any(a >= b for _, a, b in hasil):
        raise Tolak("jadwal: waktu tumpang tindih")
    if len({k for k, _, _ in hasil}) != len(hasil):
        raise Tolak("jadwal: kegiatan kembar")
    return hasil


def _skala(tulisan):
    """-> (y angka nol, piksel per satuan) dari label sumbu tegak."""
    titik = sorted((angka(t.teks), t.f("y") - 5) for t in tulisan)
    if len(titik) < 2 or titik[0][0] != 0:
        raise Tolak("diagram: sumbu tidak mulai dari nol")
    nol = titik[0][1]
    per = (nol - titik[-1][1]) / float(titik[-1][0])
    langkah = titik[1][0]
    for i, (nilai, y) in enumerate(titik):
        if nilai != i * langkah or not dekat(nol - float(nilai) * per, y):
            raise Tolak("diagram: skala sumbu tidak rata")
    return nol, per


def diagram(butir):
    """-> (judul, judul sumbu, ((nama, nilai), ...))."""
    m = alt_cocok(
        butir["alt"],
        r"(Diagram batang [^:]+): ((?:[^,:]+ %s(?:, |\.))+)" % POLA_ANGKA,
    )
    isi = tuple(
        (x.rsplit(" ", 1)[0], angka(x.rsplit(" ", 1)[1]))
        for x in m.group(2)[:-1].split(", ")
    )
    elemen = muat(butir)
    hanya(elemen, "rect", "text", "line")
    tulisan = pilah(elemen, "text")
    sumbu = [t for t in tulisan if t.atr["text-anchor"] == "end"]
    nama = sorted((t for t in tulisan if t.atr["text-anchor"] == "middle"), key=lambda t: t.f("x"))
    judul = [t.teks for t in tulisan if t.atr["text-anchor"] == "start"]
    batang = sorted(pilah(elemen, "rect"), key=lambda r: r.f("x"))
    nol, per = _skala(sumbu)
    kisi = [(44.0, t.f("y") - 5, 312.0, t.f("y") - 5) for t in sumbu]
    garis_tepat(elemen, tuple(kisi) + ((44.0, 34.0, 44.0, 200.0), (44.0, 200.0, 312.0, 200.0)),
                "diagram")
    if len(batang) != len(isi) or [t.teks for t in nama] != [a for a, _ in isi] or len(judul) != 1:
        raise Tolak("diagram: batang atau nama berbeda dengan alt")
    for b, t, (_, nilai) in zip(batang, nama, isi):
        pas = dekat(b.f("x") + b.f("width") / 2, t.f("x"), 2) and dekat(b.f("y") + b.f("height"), nol)
        if not pas or not dekat(b.f("height"), float(nilai) * per):
            raise Tolak("diagram: tinggi batang berbeda dengan alt")
    return m.group(1), judul[0], isi


def _lebar(poligon):
    x = [a for a, _ in poligon.titik]
    y = [b for _, b in poligon.titik]
    return min(x), max(x) - min(x), (min(y) + max(y)) / 2, max(y) - min(y)


def _hitung_ikon(poligon, y, penuh):
    """Banyak gambar pada satu baris; setengah hanya boleh di ujung kanan."""
    baris = sorted(_lebar(p) for p in poligon if dekat(_lebar(p)[2], y, 6))
    jumlah = Fraction(0)
    for i, (x, lebar, _, _) in enumerate(baris):
        utuh = dekat(lebar, penuh, 1.5)
        if not utuh and not (dekat(lebar, penuh / 2, 1.5) and i == len(baris) - 1):
            raise Tolak("piktogram: ukuran gambar janggal")
        if i and not 25 <= x - baris[i - 1][0] <= 40:
            raise Tolak("piktogram: gambar bertumpuk atau berjarak janggal")
        jumlah += 1 if utuh else Fraction(1, 2)
    return jumlah, len(baris)


def _legenda(poligon, tulisan):
    bagian = sorted(poligon, key=lambda p: _lebar(p)[2])
    teks = sorted(tulisan, key=lambda t: t.f("y"))
    if len(bagian) != 2 or len(teks) != 2:
        raise Tolak("piktogram: keterangan tidak lengkap")
    penuh, separuh = _lebar(bagian[0])[1], _lebar(bagian[1])[1]
    cocok = [re.fullmatch(r"= (%s) (.+)" % POLA_ANGKA, t.teks) for t in teks]
    if not all(cocok) or not dekat(separuh, penuh / 2, 1.5):
        raise Tolak("piktogram: keterangan janggal")
    (a, satuan_a), (b, satuan_b) = (c.groups() for c in cocok)
    if satuan_a != satuan_b or angka(a) != 2 * angka(b):
        raise Tolak("piktogram: setengah gambar bukan separuh nilai")
    return penuh, angka(a), satuan_a


def _baris_piktogram(elemen, batas):
    poligon = pilah(elemen, "polygon")
    tulisan = pilah(elemen, "text")
    penuh, isi, satuan = _legenda(
        [p for p in poligon if _lebar(p)[2] > batas], [t for t in tulisan if t.f("y") > batas]
    )
    atas = [p for p in poligon if _lebar(p)[2] < batas]
    nama = [t for t in tulisan if t.f("y") < batas and t.teks != "?"]
    tanya = [t for t in tulisan if t.f("y") < batas and t.teks == "?"]
    hasil, terpakai = [], 0
    for t in sorted(nama, key=lambda t: t.f("y")):
        jumlah, banyak = _hitung_ikon(atas, t.f("y") - 5, penuh)
        kosong = any(dekat(q.f("y") - 2, t.f("y"), 1) for q in tanya)
        if (jumlah == 0) != kosong:
            raise Tolak("piktogram: baris kosong tanpa tanda tanya")
        terpakai += banyak
        hasil.append((t.teks, None if kosong else jumlah))
    if terpakai != len(atas) or len(tanya) != sum(1 for _, v in hasil if v is None):
        raise Tolak("piktogram: ada gambar di luar baris")
    return tuple(hasil), isi, satuan


def _batang_ikon(batang, poligon):
    """Garis tegak hanya boleh tulang ikon: satu di puncak tiap ikon, atau tidak ada sama sekali."""
    if not batang:
        return
    puncak = sorted(p.titik[0] for p in poligon)
    if sorted((g.f("x1"), g.f("y1")) for g in batang) != puncak or any(
        g.f("x1") != g.f("x2") for g in batang
    ):
        raise Tolak("piktogram: ada garis di luar ikon")


def piktogram(butir):
    """-> (judul, ((nama, banyak gambar | None),...), nilai satu gambar, satuan)."""
    m = alt_cocok(
        butir["alt"],
        r"(Piktogram [^.]+)\. (.+)\. Satu gambar mewakili (%s) (.+), setengah gambar (%s)\."
        % (POLA_ANGKA, POLA_ANGKA),
    )
    judul, daftar, isi, satuan, separuh = m.groups()
    baris = []
    for bagian in daftar.split(", "):
        c = re.fullmatch(r"(.+?) (?:(%s) gambar|belum digambar)" % POLA_ANGKA, bagian)
        if not c:
            raise asing("baris piktogram %r" % bagian)
        baris.append((c.group(1), None if c.group(2) is None else angka(c.group(2))))
    elemen = muat(butir)
    hanya(elemen, "polygon", "text", "line")
    garis = [g for g in pilah(elemen, "line") if g.f("y1") == g.f("y2")]
    _batang_ikon([g for g in pilah(elemen, "line") if g.f("y1") != g.f("y2")],
                 pilah(elemen, "polygon"))
    if len(garis) != 1:
        raise Tolak("piktogram: garis pemisah")
    gambar = _baris_piktogram(elemen, garis[0].f("y1"))
    if gambar != (tuple(baris), angka(isi), satuan) or angka(separuh) * 2 != angka(isi):
        raise Tolak("piktogram pada gambar berbeda dengan alt")
    if len({a for a, _ in baris}) != len(baris):
        raise Tolak("piktogram: nama baris kembar")
    return judul, tuple(baris), angka(isi), satuan
