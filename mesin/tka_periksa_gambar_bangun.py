"""Pembaca gambar geometri: bangun L, balok gabungan, susunan kubus, sudut."""

import re
from math import atan2, degrees

from tka_periksa_dasar import POLA_ANGKA, Tolak, angka, asing
from tka_periksa_svg import alt_cocok, dekat, garis_tepat, hanya, muat, pilah

TOLERANSI_NISBAH = 0.03
RUSUK_X, RUSUK_Y, RUSUK_Z = 34.6, 20.0, 40.0


def _sebanding(pasangan, apa):
    """Semua (piksel, ukuran) harus memakai skala yang sama."""
    skala = [px / float(u) for px, u in pasangan]
    if max(skala) - min(skala) > TOLERANSI_NISBAH * max(skala):
        raise Tolak("%s: panjang pada gambar tidak sebanding dengan ukurannya" % apa)


def _tulisan(tulisan, syarat, harap):
    ada = [t for t in tulisan if syarat(t)]
    if len(ada) != 1 or ada[0].teks != harap:
        raise Tolak("label gambar berbeda dengan alt: %s" % harap)


def bangun_l(butir):
    """-> (sisi bawah, sisi kiri, lebar potongan, tinggi potongan)."""
    A = "(%s)" % POLA_ANGKA
    m = alt_cocok(
        butir["alt"],
        r"Bangun berbentuk L\. Sisi bawah %s m, sisi kiri %s m, dan potongan di pojok "
        r"kanan atas selebar %s m serta setinggi %s m\." % (A, A, A, A),
    )
    lebar, tinggi, potong_l, potong_t = (angka(x) for x in m.groups())
    if not (0 < potong_l < lebar and 0 < potong_t < tinggi):
        raise Tolak("potongan bangun L lebih besar dari bangunnya")
    elemen = muat(butir)
    hanya(elemen, "polygon", "line", "text")
    poligon, tulisan = pilah(elemen, "polygon"), pilah(elemen, "text")
    if len(poligon) != 1 or len(poligon[0].titik) != 6 or len(tulisan) != 4:
        raise asing("gambar bangun L")
    (x0, atas), (x1, b), (c, y1), (x2, d), (e, bawah), (f, g) = poligon[0].titik
    if not (b == atas and c == x1 and d == y1 and e == x2 and f == x0 and g == bawah):
        raise Tolak("gambar bangun L tidak siku-siku")
    _sebanding(
        ((x2 - x0, lebar), (bawah - atas, tinggi), (x2 - x1, potong_l), (y1 - atas, potong_t)),
        "bangun L",
    )
    garis_tepat(elemen, ((x1, atas, x2, atas), (x2, atas, x2, y1)), "bangun L")
    ms = lambda u: "%s m" % m.group(u)
    _tulisan(tulisan, lambda t: t.f("y") > bawah, ms(1))
    _tulisan(tulisan, lambda t: t.f("x") < x0 and atas < t.f("y") < bawah, ms(2))
    # label lebar potongan turun ke bawah tepi potongan bila potongannya pendek
    _tulisan(tulisan, lambda t: x1 < t.f("x") < x2 and atas < t.f("y") < bawah, ms(3))
    _tulisan(tulisan, lambda t: x0 < t.f("x") < x1 and atas < t.f("y") < y1, ms(4))
    return lebar, tinggi, potong_l, potong_t


def denah(butir):
    """-> (baris belakang, baris depan) dari denah angka 2 baris 3 lajur."""
    m = alt_cocok(
        butir["alt"],
        r"Denah susunan kubus satuan\. Banyak kubus dari kiri ke kanan, baris belakang "
        r"(\d), (\d), (\d); baris depan (\d), (\d), (\d)\.",
    )
    elemen = muat(butir)
    hanya(elemen, "rect", "text")
    petak, tulisan = pilah(elemen, "rect"), pilah(elemen, "text")
    if len(petak) != 6 or any(e.kelas != "petak" for e in petak) or len(tulisan) != 9:
        raise asing("gambar denah")
    xs = sorted({e.f("x") for e in petak})
    ys = sorted({e.f("y") for e in petak})
    if len(xs) != 3 or len(ys) != 2 or len({(e.f("x"), e.f("y")) for e in petak}) != 6:
        raise Tolak("petak denah tidak membentuk 2 baris 3 lajur")
    lebar, tinggi = petak[0].f("width"), petak[0].f("height")
    angka_petak = []
    for y in ys:
        for x in xs:
            isi = [t.teks for t in tulisan
                   if x < t.f("x") < x + lebar and y < t.f("y") < y + tinggi]
            angka_petak.append(isi[0] if len(isi) == 1 else None)
    if angka_petak != list(m.groups()):
        raise Tolak("angka pada denah berbeda dengan alt")
    for nama, y in zip(("Belakang", "Depan"), ys):
        _tulisan(tulisan, lambda t: t.f("x") < xs[0] and y < t.f("y") < y + tinggi, nama)
    _tulisan(tulisan, lambda t: t.f("y") > ys[1] + tinggi, "Angka = banyak kubus di petak itu")
    nilai = tuple(int(x) for x in angka_petak)
    return nilai[:3], nilai[3:]


def balok_gabungan(butir):
    """-> (panjang bawah, tinggi bawah, panjang atas, tinggi atas, tebal)."""
    A = "(%s)" % POLA_ANGKA
    m = alt_cocok(
        butir["alt"],
        r"Gabungan dua balok\. Balok bawah panjang %s cm dan tinggi %s cm\. Balok atas "
        r"panjang %s cm dan tinggi %s cm\. Tebal ke belakang %s cm\." % ((A,) * 5),
    )
    pb, tb, pa, ta, tebal = (angka(x) for x in m.groups())
    if not (0 < pa < pb and tb > 0 and ta > 0 and tebal > 0):
        raise Tolak("ukuran balok gabungan janggal")
    elemen = muat(butir)
    hanya(elemen, "polygon", "line", "text")
    muka = pilah(elemen, "polygon")
    tulisan = pilah(elemen, "text")
    if len(muka) != 5 or len(muka[0].titik) != 6 or len(tulisan) != 5:
        raise asing("gambar balok gabungan")
    (x0, dasar), (xk, _), (_, y1), (xa, _), (_, puncak), _ = muka[0].titik
    garis_tepat(elemen, tuple((x0 - 9, y, x0, y) for y in (dasar, y1, puncak)), "balok gabungan")
    _sebanding(
        ((xk - x0, pb), (xa - x0, pa), (dasar - y1, tb), (y1 - puncak, ta)), "balok gabungan"
    )
    cm = lambda u: "%s cm" % m.group(u)
    _tulisan(tulisan, lambda t: t.f("y") > dasar and t.f("x") < xk, cm(1))
    _tulisan(tulisan, lambda t: t.f("x") < x0 and y1 < t.f("y") < dasar, cm(2))
    _tulisan(tulisan, lambda t: x0 <= t.f("x") < xk and t.f("y") < puncak, cm(3))
    _tulisan(tulisan, lambda t: t.f("x") < x0 and puncak < t.f("y") < y1, cm(4))
    _tulisan(tulisan, lambda t: t.f("x") > xa and t.atr["text-anchor"] == "start", cm(5))
    return pb, tb, pa, ta, tebal


def _titik3(kolom, baris, z, jenis):
    """Empat titik sudut 3D satu muka kubus."""
    if jenis == "depan":
        sudut = ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1))
    elif jenis == "kiri":
        sudut = ((0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1))
    else:
        sudut = ((1, 0, 1), (0, 0, 1), (0, 1, 1), (1, 1, 1))
    return tuple((kolom + a, baris + b, z + c) for a, b, c in sudut)


def _layar(titik):
    c, d, h = titik
    return ((c - d) * RUSUK_X, -(c + d) * RUSUK_Y - h * RUSUK_Z)


def _muka_terbuka(tinggi):
    """tinggi[(kolom, baris)] -> muka depan/kiri/atas yang tidak menempel, jauh ke dekat."""
    muka = []
    for (c, d), h in tinggi.items():
        for z in range(h):
            if tinggi.get((c, d - 1), 0) <= z:
                muka.append(("depan", _titik3(c, d, z, "depan")))
            if tinggi.get((c - 1, d), 0) <= z:
                muka.append(("kiri", _titik3(c, d, z, "kiri")))
        if h:
            muka.append(("atas", _titik3(c, d, h - 1, "atas")))
    jauh = sorted(muka, key=lambda m: -sum(c + d - h for c, d, h in m[1]))
    return tuple((jenis, tuple(_layar(t) for t in titik)) for jenis, titik in jauh)


def _segitiga(titik):
    """Titik berat segitiga-segitiga satuan penyusun satu muka."""
    if len(titik) == 3:
        daftar = (titik,)
    else:
        a, b, c, d = titik
        jarak = lambda p, q: (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2
        daftar = ((a, b, c), (a, c, d)) if jarak(a, c) <= jarak(b, d) else ((a, b, d), (b, c, d))
    return tuple((sum(x for x, _ in t) / 3, sum(y for _, y in t) / 3) for t in daftar)


def _terlihat(muka):
    """Warna akhir tiap segitiga setelah ditumpuk; posisi relatif ke pojok kiri-atas."""
    min_x = min(x for _, t in muka for x, _ in t)
    min_y = min(y for _, t in muka for _, y in t)
    warna = {}
    for jenis, titik in muka:
        for x, y in _segitiga(titik):
            warna[(round((x - min_x) / 11.5), round((y - min_y) / 10))] = jenis
    return warna


def kubus(butir):
    """-> (tinggi baris belakang, tinggi baris depan), tiap baris dari kiri."""
    m = alt_cocok(
        butir["alt"],
        r"Susunan kubus satuan dua baris dan tiga lajur\. Tinggi tumpukan dari kiri ke kanan, "
        r"baris belakang (\d), (\d), (\d); baris depan (\d), (\d), (\d)\. "
        r"Panah menunjukkan sisi depan\.",
    )
    h = [int(x) for x in m.groups()]
    belakang, depan = tuple(h[:3]), tuple(h[3:])
    tinggi = {(c, 0): depan[c] for c in range(3)}
    tinggi = {**tinggi, **{(c, 1): belakang[c] for c in range(3)}}
    elemen = muat(butir)
    hanya(elemen, "polygon", "line", "text")
    muka = [(p.kelas, p.titik) for p in pilah(elemen, "polygon") if p.kelas]
    panah = [p for p in pilah(elemen, "polygon") if not p.kelas]
    if not muka or _terlihat(muka) != _terlihat(_muka_terbuka(tinggi)):
        raise Tolak("susunan kubus pada gambar berbeda dengan alt")
    tulisan = pilah(elemen, "text")
    if [t.teks for t in tulisan] != ["DEPAN"] or len(panah) != 1:
        raise Tolak("susunan kubus: penunjuk sisi depan")
    ujung = panah[0].titik[0]
    garis_tepat(elemen, ((ujung[0] + 39.0, ujung[1] + 22.5) + ujung,), "susunan kubus")
    kanan_bawah = max(x for _, t in muka for x, _ in t), max(y for _, t in muka for _, y in t)
    if not (tulisan[0].f("x") > ujung[0] and tulisan[0].f("y") > ujung[1] > kanan_bawah[1] - 60):
        raise Tolak("susunan kubus: panah tidak di sisi depan")
    return belakang, depan


def _arah(garis):
    return degrees(atan2(garis.f("y1") - garis.f("y2"), garis.f("x2") - garis.f("x1")))


def sudut(butir):
    """-> (huruf garis (4), sudut kiri, sudut kanan); urutan huruf = kiri ke kanan."""
    m = alt_cocok(
        butir["alt"],
        r"Garis lurus (?P<a>[A-Z])(?P<d>[A-Z]) melalui titik O\. Sinar O(?P<b>[A-Z]) dan "
        r"O(?P<c>[A-Z]) membagi sudut di atas garis\. Sudut (?P=a)O(?P=b) (\d+)°, sudut "
        r"(?P=c)O(?P=d) (\d+)°, dan sudut (?P=b)O(?P=c) ditanyakan\.",
    )
    huruf = tuple(m.group(x) for x in "abcd")
    kiri, kanan = int(m.group(5)), int(m.group(6))
    if len(set(huruf + ("O",))) != 5 or kiri + kanan >= 180 or min(kiri, kanan) <= 0:
        raise Tolak("ukuran sudut janggal")
    elemen = muat(butir)
    hanya(elemen, "line", "text", "path")
    garis, tulisan = pilah(elemen, "line"), pilah(elemen, "text")
    harap = (180, 180 - kiri, kanan, 0)
    if len(garis) != 4 or len(pilah(elemen, "path")) != 3:
        raise asing("gambar sudut")
    for sinar, h, derajat in zip(garis, huruf, harap):
        dekatnya = min(
            (t for t in tulisan if re.fullmatch("[A-Z]", t.teks) and t.teks != "O"),
            key=lambda t: (t.f("x") - sinar.f("x2")) ** 2 + (t.f("y") - 5 - sinar.f("y2")) ** 2,
        )
        if not dekat(_arah(sinar), derajat, 0.6) or dekatnya.teks != h:
            raise Tolak("arah sinar pada gambar berbeda dengan alt")
    isi = [t for t in tulisan if not re.fullmatch("[A-Z]", t.teks)]
    letak = sorted(isi, key=lambda t: t.f("x"))
    if len(tulisan) != 8 or sorted(t.teks for t in isi) != sorted(
        ("%d°" % kiri, "%d°" % kanan, "?")
    ):
        raise Tolak("label sudut pada gambar berbeda dengan alt")
    _letak_label(letak, kiri, kanan)
    return huruf, kiri, kanan


def _letak_label(tulisan, kiri, kanan):
    """Tiap label sudut harus berada di dalam bukaan sudutnya (titik O = 160,150)."""
    batas = {"%d°" % kiri: (180 - kiri, 180), "%d°" % kanan: (0, kanan), "?": (kanan, 180 - kiri)}
    sisa = dict(batas)
    for t in tulisan:
        arah = degrees(atan2(150 - (t.f("y") - 5), t.f("x") - 160))
        rentang = sisa.get(t.teks) if t.teks != "%d°" % kiri or kiri != kanan else None
        if rentang and not rentang[0] - 4 <= arah <= rentang[1] + 4:
            raise Tolak("label sudut salah tempat")
