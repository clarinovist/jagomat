"""Primitif dan bangun berskala untuk gambar statis Tryout TKA."""
import math


_GARIS = 'stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"'
_PUSAT = (160, 150)
_JARI_JURING = 65
_PROYEKSI = math.sqrt(3) / 2


def teks(x, y, isi, ukuran=15, jangkar="middle"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{jangkar}" '
            f'font-size="{ukuran}" fill="currentColor">{isi}</text>')


def garis(a, b, kelas="", putus=False):
    pola = ' stroke-dasharray="5 4"' if putus else ""
    return (f'<line class="{kelas}" x1="{a[0]:.1f}" y1="{a[1]:.1f}" '
            f'x2="{b[0]:.1f}" y2="{b[1]:.1f}" {_GARIS}{pola}/>')


def bidang(titik, pekat, kelas=""):
    pasangan = " ".join(f"{x:.1f},{y:.1f}" for x, y in titik)
    return (f'<polygon class="{kelas}" points="{pasangan}" {_GARIS} '
            f'fill="currentColor" fill-opacity="{pekat}"/>')


def kotak(x, y, lebar, tinggi, pekat=0, kelas=""):
    return (f'<rect class="{kelas}" x="{x:.1f}" y="{y:.1f}" width="{lebar:.1f}" '
            f'height="{tinggi:.1f}" {_GARIS} fill="currentColor" fill-opacity="{pekat}"/>')


def kisi(x, y, lebar, tinggi, baris, kolom, arsir):
    dx, dy = lebar / kolom, tinggi / baris
    petak = [kotak(x + i % kolom * dx, y + i // kolom * dy, dx, dy,
                   0.45 if i < arsir else 0, "petak") for i in range(baris * kolom)]
    return '<g class="kisi">' + "".join(petak) + "</g>"


def pita(data):
    isi = []
    for i, (nama, bagian, arsir) in enumerate(data):
        y = 10 + i * 58
        isi.append(teks(20, y + 27, nama))
        isi.append(kisi(44, y, 264, 44, 1, bagian, arsir))
    return "".join(isi)


def _polar(pusat, r, derajat):
    arah = math.radians(derajat)
    return pusat[0] + r * math.cos(arah), pusat[1] - r * math.sin(arah)


def _busur(pusat, r, awal, akhir, juring=False):
    x, y = _polar(pusat, r, awal)
    u, v = _polar(pusat, r, akhir)
    awal_jalur = f"M{pusat[0]} {pusat[1]} L" if juring else "M"
    tutup = " Z" if juring else ""
    return f"{awal_jalur}{x:.1f} {y:.1f} A{r} {r} 0 0 0 {u:.1f} {v:.1f}{tutup}"


def lingkaran(x, nama, bagian, arsir):
    isi = [teks(x, 174, nama)]
    langkah = 360 / bagian
    for i in range(bagian):
        awal = 90 + i * langkah
        d = _busur((x, 80), _JARI_JURING, awal, awal + langkah, True)
        pekat = 0.45 if i < arsir else 0
        isi.append(f'<path d="{d}" {_GARIS} fill="currentColor" fill-opacity="{pekat}"/>')
    return '<g class="juring">' + "".join(isi) + "</g>"


def sudut(kecil, besar=180, label_besar=(129, 48)):
    lurus = besar == 180
    arah = (180, 180 - kecil, 0) if lurus else (0, kecil, besar)
    isi = [teks(160, 173, "O")]
    for nama, derajat in zip("ABC", arah):
        ujung = _polar(_PUSAT, 125, derajat)
        isi.append(garis(_PUSAT, ujung, "sinar"))
        x, y = _polar(_PUSAT, 143, derajat)
        isi.append(teks(x, y + 5, nama))
    if lurus:
        busur = [(40, arah[1], 180), (40, 0, arah[1])]
        isi.extend([teks(101, 118, "65°"), teks(200, 98, "x")])
    else:
        busur = [(36, 0, kecil), (84, 0, besar)]
        isi.extend([teks(211, 122, f"{kecil}°"), teks(*label_besar, f"{besar}°")])
    for r, awal, akhir in busur:
        d = _busur(_PUSAT, r, awal, akhir)
        isi.append(f'<path d="{d}" {_GARIS} fill="none"/>')
    return "".join(isi)


def bentuk_l(lebar, tinggi, potong_x, potong_y, satuan, nama=""):
    skala = 160 / tinggi
    kiri, atas = 56, 16
    kanan, bawah = kiri + lebar * skala, atas + tinggi * skala
    x, y = kanan - potong_x * skala, atas + potong_y * skala
    isi = [
        bidang([(kiri, atas), (x, atas), (x, y), (kanan, y),
                (kanan, bawah), (kiri, bawah)], 0.08),
        garis((x, atas), (kanan, atas), putus=True),
        garis((kanan, atas), (kanan, y), putus=True),
        teks((kiri + kanan) / 2, bawah + 22, f"{lebar} {satuan}"),
        teks(49, (atas + bawah) / 2 + 5, f"{tinggi} {satuan}", 14, "end"),
        teks((x + kanan) / 2, y + 18, f"{potong_x} {satuan}", 13),
        teks(x - 8, (atas + y) / 2 + 5, f"{potong_y} {satuan}", 14, "end"),
    ]
    if nama:
        isi.append(teks((kiri + x) / 2, 112, nama))
    return "".join(isi)


def balok():
    skala = 22
    # Kabinet dengan kedalaman diproyeksikan separuh pada arah 45 derajat.
    d = 5 * skala / (2 * math.sqrt(2))
    x, y = 58, 56
    kanan, bawah = x + 8 * skala, y + 4 * skala
    return "".join([
        kotak(x, y, kanan - x, bawah - y, 0.06),
        bidang([(x, y), (x + d, y - d), (kanan + d, y - d), (kanan, y)], 0.16),
        bidang([(kanan, y), (kanan + d, y - d), (kanan + d, bawah - d),
                (kanan, bawah)], 0.3),
        teks(146, 105, "DEPAN"), teks(146, 167, "8 cm"),
        teks(29, 105, "4 cm"), teks(262, 141, "5 cm", jangkar="start"),
    ])


def _kubus(x, y, sisi):
    """Pasangan segitiga sama sisi per bidang, dipisah diagonal pendek."""
    dx, dy = sisi * _PROYEKSI, sisi / 2
    a, b = (x, y), (x + dx, y - dy)
    c = (x - dx, y - dy)
    p, q, r = [(u, v - sisi) for u, v in (a, b, c)]
    return [([a, b, q, p], 0.15, "depan"), ([a, c, r, p], 0.34, "kiri"),
            ([q, (x, y - 2 * sisi), r, p], 0.04, "atas")]


def _terlihat(susunan):
    # Dari dekat ke jauh, tiap segitiga proyeksi hanya boleh terisi sekali.
    tertutup = set()
    for _, sisi in sorted(susunan, key=lambda item: item[0]):
        for titik, pekat, nama in sisi:
            a, b, c, d = titik
            tampak = []
            for segitiga in ([a, b, d], [c, b, d]):
                pusat = tuple(round(sum(sumbu) / 3, 1) for sumbu in zip(*segitiga))
                if pusat not in tertutup:
                    tampak.append(segitiga)
                    tertutup.add(pusat)
            if tampak:
                yield bidang(titik if len(tampak) == 2 else tampak[0], pekat, nama)


def kubus(baris, sisi, dasar, panah=False):
    """Baris dari depan ke belakang, dilihat dari kiri depan."""
    dx = sisi * _PROYEKSI
    asal = 160 - (len(baris[0]) - len(baris)) * dx / 2
    susunan = []
    for j, deret in enumerate(baris):
        for i, tinggi in enumerate(deret):
            x = asal + (i - j) * dx
            for z in range(tinggi):
                y = dasar - (i + j) * sisi / 2 - z * sisi
                susunan.append((i + j - z, _kubus(x, y, sisi)))
    isi = list(_terlihat(susunan))
    if panah:
        ujung = (asal + dx, dasar - sisi / 2 + 10)
        isi.append(garis(_polar(ujung, 45, -30), ujung))
        isi.append(bidang([ujung, _polar(ujung, 12, -8), _polar(ujung, 12, -52)], 1))
        isi.append(teks(ujung[0] + 54, ujung[1] + 41, "DEPAN"))
    else:
        isi.append(teks(asal + dx, dasar + 17, "DEPAN"))
    return "".join(isi)


def _ikon(x, y, jenis, separuh=False):
    if jenis == "daun":
        # Kedua belahan simetris terhadap tulang daun.
        kiri = [(x, y - 12), (x - 7, y - 4), (x - 8, y + 3), (x - 5, y + 8),
                (x, y + 10)]
        kanan = [(2 * x - u, v) for u, v in kiri[-2:0:-1]]
        return (bidang(kiri if separuh else kiri + kanan, 0.32)
                + garis((x, y - 12), (x, y + 13)))
    if jenis == "buku":
        return (kotak(x - 9, y - 11, 18, 22, 0.16)
                + garis((x - 5, y - 11), (x - 5, y + 11))
                + garis((x - 2, y - 5), (x + 6, y - 5)))
    return bidang([(x - 7, y - 11), (x + 7, y - 11), (x + 7, y + 11),
                   (x, y + 5), (x - 7, y + 11)], 0.3)


def piktogram(jenis, data, legenda):
    isi = []
    for i, (nama, jumlah) in enumerate(data):
        y = 22 + i * 38
        isi.append('<g class="baris">' + teks(10, y + 5, nama, 15, "start"))
        for j in range(math.ceil(jumlah)):
            separuh = j + 1 > jumlah
            kelas = "separuh" if separuh else "utuh"
            ikon = _ikon(94 + 33 * j, y, jenis, separuh)
            isi.append(f'<g class="{kelas}">{ikon}</g>')
        isi.append("</g>")
    isi.append(garis((10, 121), (310, 121)))
    for i, keterangan in enumerate(legenda):
        y = 143 + 32 * i
        isi.append(_ikon(30, y, jenis, i == 1))
        isi.append(teks(52, y + 5, keterangan, 14, "start"))
    return "".join(isi)


def tabel(data):
    isi = []
    for i, baris in enumerate(data):
        y = 7 + i * 35
        for j, nilai in enumerate(baris):
            x = 24 + j * 136
            isi.append(kotak(x, y, 136, 35, 0 if i else 0.15))
            isi.append(teks(x + 68, y + 23, nilai))
    return "".join(isi)


def denah(data):
    isi = [kisi(100, 14, 198, 132, 2, 3, 0)]
    for i, (nama, angka) in enumerate(data):
        y = 52 + i * 66
        isi.append(teks(90, y, nama, 15, "end"))
        for j, nilai in enumerate(angka):
            isi.append(teks(133 + j * 66, y, nilai, 18))
    isi.append(teks(160, 174, "Angka = banyak kubus di petak itu", 14))
    return "".join(isi)


def gelas(x, nama, volume, batu=False):
    dasar, lebar = 235, 88
    skala = 0.8
    kanan = x + lebar
    permukaan = dasar - volume * skala
    isi = [teks(x + lebar / 2, 20, "mL", 14),
           bidang([(x, permukaan), (kanan, permukaan), (kanan, dasar), (x, dasar)], 0.24),
           garis((x, permukaan), (kanan, permukaan), "permukaan"),
           garis((x, 27), (x, dasar)), garis((kanan, 27), (kanan, dasar)),
           teks(x + lebar / 2, 262, nama)]
    for nilai in range(0, 251, 10):
        y = dasar - nilai * skala
        panjang = nilai % 50 == 0
        isi.append(garis((x, y), (x + (22 if panjang else 11), y), "skala"))
        if panjang:
            isi.append(teks(x - 7, y + 5, nilai, 13, "end"))
    if batu:
        isi.append(bidang([(x + 29, 219), (x + 37, 195), (x + 58, 186),
                           (x + 76, 202), (x + 80, 222), (x + 68, dasar),
                           (x + 42, dasar)], 0.65, "batu"))
    return '<g class="gelas">' + "".join(isi) + "</g>"
