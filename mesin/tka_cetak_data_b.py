"""Cetakan "pilih semua yang benar" dan "benar/salah" TKA kelompok Data."""
from __future__ import annotations

from fractions import Fraction

import tka_cetak as C
import tka_cetak_data_c as A
from tka_cetak_data import ISI_GAMBAR, PAKAI, SAJI, TEMA_PIKTOGRAM

_HARI = ("Senin", "Selasa", "Rabu", "Kamis")


def _awal_besar(teks):
    return teks[0].upper() + teks[1:]


def _ukur_baris(nilai, jenis, arg, tukar=False):
    """Klaim tentang baris data: "nilai" satu baris, "selisih" atau "jumlah" dua baris."""
    if jenis == "nilai":
        return nilai[arg[0]]
    a, b = nilai[arg[0]], nilai[arg[1]]
    if (jenis == "jumlah") != tukar:
        return a + b
    return abs(a - b)


def _hitung_baris(nilai, jenis, arg, tukar=False):
    a, b = nilai[arg[0]], nilai[arg[1]]
    if (jenis == "jumlah") != tukar:
        return A.jumlah_teks((a, b))
    return A.kurang_teks(a, b)


def _metode_baris(nama, nilai, tulis_nilai, tukar=False):
    """Satu cara salah: membaca baris menjadi `nilai`, dan/atau menukar selisih dengan jumlah."""

    def hitung(jenis, arg):
        return tulis_nilai(arg[0]) if jenis == "nilai" else _hitung_baris(nilai, jenis, arg, tukar)

    return A.Metode(nama, lambda jenis, arg: _ukur_baris(nilai, jenis, arg, tukar), hitung)


def _daftar_klaim(rng, banyak_baris):
    """Empat klaim: dua nilai satu baris, satu selisih, satu jumlah; argumennya acak."""
    a, b = rng.sample(range(banyak_baris), 2)
    selisih = tuple(sorted(rng.sample(range(banyak_baris), 2)))
    jumlah = tuple(sorted(rng.sample(range(banyak_baris), 2)))
    return (("nilai", (a,)), ("nilai", (b,)), ("selisih", selisih), ("jumlah", jumlah))


# --- Piktogram: pilih semua pernyataan ----------------------------------------------------------------------------


def _baca_piktogram(setengah, isi):
    return tuple(h * isi // 2 for h in setengah)


def _metode_piktogram(p):
    setengah, k = p["setengah"], p["isi"]
    tepat = _baca_piktogram(setengah, k)
    ikon = tuple((h + 1) // 2 for h in setengah)
    penuh = tuple(n * k for n in ikon)
    tanpa = tuple(h // 2 * k for h in setengah)
    return (
        _metode_baris("Gambar tidak dikali isinya", ikon, lambda i: "%d × 1 = %d" % (ikon[i], ikon[i])),
        _metode_baris("Setengah gambar dihitung penuh", penuh, lambda i: A.kali_teks(ikon[i], k)),
        _metode_baris("Setengah gambar tidak dihitung", tanpa, lambda i: A.kali_teks(setengah[i] // 2, k)),
        _metode_baris("Selisih dan jumlah tertukar", tepat, lambda i: A.kali_teks(setengah[i] // 2, k), tukar=True),
    )


def _sampel_pikto(rng):
    setengah = tuple(rng.sample(range(2, 13), 4))
    p = {"tema": rng.randrange(len(TEMA_PIKTOGRAM)), "isi": rng.choice(ISI_GAMBAR), "setengah": setengah}
    daftar = _daftar_klaim(rng, 4)
    C.syarat(any(setengah[i] % 2 for i in daftar[0][1] + daftar[1][1]), "klaim harus menyentuh setengah gambar")
    nilai = _baca_piktogram(setengah, p["isi"])
    klaim = A.buat_klaim(rng, daftar, lambda j, a: _ukur_baris(nilai, j, a), _metode_piktogram(p), (2, 3))
    return dict(p, klaim=tuple(rng.sample(klaim, len(klaim))))


def _teks_baris(label, frasa, jenis, arg, angka, kepala="banyak", satuan=""):
    """Pernyataan tentang satu atau dua baris; `kepala` = "banyak" atau "berat"."""
    if jenis == "nilai":
        return "%s %s adalah %s%s." % (_awal_besar(kepala), frasa % label[arg[0]], angka, satuan)
    pasangan = frasa % ("%s dan %s" % (label[arg[0]], label[arg[1]]))
    awal = "Selisih %s" % kepala if jenis == "selisih" else "Jumlah"
    return "%s %s adalah %s%s." % (awal, pasangan, angka, satuan)


def _bangun_pikto(p):
    judul, benda, label, ikon, frasa, _ = TEMA_PIKTOGRAM[p["tema"]]
    k, setengah = p["isi"], p["setengah"]
    nilai = _baca_piktogram(setengah, k)
    gambar, alt = A.piktogram(judul, ikon, tuple(zip(label, setengah)), k, benda)
    return C.Bahan(
        tanya="Perhatikan piktogram %s. Pilih semua pernyataan yang benar." % judul,
        pilihan=A.pilihan_klaim(
            p["klaim"], _metode_piktogram(p),
            lambda j, a, n: _teks_baris(label, frasa, j, a, C.angka(n), satuan=" " + benda),
            lambda j, a: "%s × %d = %s" % (C.angka(Fraction(setengah[a[0]], 2)), k, C.angka(nilai[a[0]]))
            if j == "nilai" else _hitung_baris(nilai, j, a)),
        gambar=gambar, alt=alt)


def _cacah_baris(satuan):
    """Ukuran klaim dengan mencacah daftar satuan: jumlah = digabung, selisih = dipasangkan lalu dihitung sisanya."""

    def ukur(jenis, arg):
        if jenis == "nilai":
            return len(satuan[arg[0]])
        a, b = satuan[arg[0]], satuan[arg[1]]
        if jenis == "jumlah":
            return len(a + b)
        return len(a[len(b):]) + len(b[len(a):])

    return ukur


def _hitung_pikto(p):
    satuan = tuple([1] * (h * (p["isi"] // 2)) for h in p["setengah"])
    return A.hitung_klaim(p["klaim"], _cacah_baris(satuan))


def _jebakan_pikto(p):
    return A.jebakan_klaim(p["klaim"], _metode_piktogram(p))


# --- Diagram batang: pilih semua pernyataan ----------------------------------------------------------------------

# (judul sumbu, pengantar, label, frasa "... %s", kata kepala, satuan)
TEMA_BATANG = (
    ("Banyak buah terjual (kg)", "buah yang terjual di kios Bu Ani", ("Mangga", "Jeruk", "Salak", "Apel"),
     "%s yang terjual", "berat", " kg"),
    ("Banyak pengunjung", "pengunjung perpustakaan desa", _HARI, "pengunjung pada hari %s", "banyak", " orang"),
    ("Banyak kantong sampah", "kantong sampah yang dikumpulkan warga", ("RT 1", "RT 2", "RT 3", "RT 4"),
     "kantong sampah dari %s", "banyak", " kantong"),
    ("Banyak siswa", "siswa yang memilih kegiatan", ("Pramuka", "Tari", "Futsal", "Lukis"),
     "siswa yang memilih %s", "banyak", " orang"),
)
SKALA_DIAGRAM = (2, 5, 10, 20)


def _metode_batang(p):
    kotak, s = p["kotak"], p["skala"]
    tepat = tuple(k * s for k in kotak)
    turun = tuple(v - s for v in tepat)
    sebelah = tuple(tepat[(i + 1) % len(tepat)] for i in range(len(tepat)))
    return (
        _metode_baris("Kotak dihitung satu satuan", kotak, lambda i: "%d × 1 = %d" % (kotak[i], kotak[i])),
        _metode_baris("Dibaca satu garis lebih rendah", turun, lambda i: A.kurang_teks(tepat[i], s)),
        _metode_baris("Membaca batang di sebelahnya", sebelah,
                      lambda i: A.kali_teks(kotak[(i + 1) % len(kotak)], s)),
        _metode_baris("Selisih dan jumlah tertukar", tepat, lambda i: A.kali_teks(kotak[i], s), tukar=True),
    )


def _sampel_batang(rng):
    p = {"tema": rng.randrange(len(TEMA_BATANG)), "skala": rng.choice(SKALA_DIAGRAM),
         "kotak": tuple(rng.sample(range(2, 9), 4))}
    nilai = tuple(k * p["skala"] for k in p["kotak"])
    klaim = A.buat_klaim(rng, _daftar_klaim(rng, 4), lambda j, a: _ukur_baris(nilai, j, a), _metode_batang(p), (2, 3))
    return dict(p, klaim=tuple(rng.sample(klaim, len(klaim))))


def _bangun_batang(p):
    sumbu, cerita, label, frasa, kepala, satuan = TEMA_BATANG[p["tema"]]
    s = p["skala"]
    nilai = tuple(k * s for k in p["kotak"])
    gambar, alt = A.diagram_batang(cerita, sumbu, tuple(zip(label, nilai)), s)
    return C.Bahan(
        tanya="Diagram batang menunjukkan %s. Pilih semua pernyataan yang benar." % cerita,
        pilihan=A.pilihan_klaim(
            p["klaim"], _metode_batang(p),
            lambda j, a, n: _teks_baris(label, frasa, j, a, C.angka(n), kepala, satuan),
            lambda j, a: "%s: %s" % (label[a[0]], C.angka(nilai[a[0]])) if j == "nilai"
            else _hitung_baris(nilai, j, a)),
        gambar=gambar, alt=alt)


def _hitung_batang(p):
    satuan = tuple([1 for _ in range(k) for _ in range(p["skala"])] for k in p["kotak"])
    return A.hitung_klaim(p["klaim"], _cacah_baris(satuan))


def _jebakan_batang(p):
    return A.jebakan_klaim(p["klaim"], _metode_batang(p))


# --- Tabel menjadi diagram batang: benar/salah -------------------------------------------------------------------

# (kepala tabel, satuan, label, isi tabel)
TEMA_SAJIAN = (
    (("Buah", "Banyak buah"), "buah", ("Mangga", "Jeruk", "Salak", "Apel"), "banyak buah yang terjual di kios"),
    (("Ikan", "Banyak ikan"), "ekor", ("Lele", "Nila", "Gurami", "Mujair"), "banyak ikan di kolam Pak Darma"),
    (("Olahraga", "Banyak siswa"), "siswa", ("Futsal", "Voli", "Renang", "Catur"),
     "banyak siswa yang mengikuti tiap olahraga"),
    (("Bunga", "Banyak pot"), "pot", ("Melati", "Mawar", "Anggrek", "Kamboja"), "banyak pot bunga di taman sekolah"),
)


def _metode_sajian(p):
    s, kotak = p["skala"], p["kotak"]
    nilai = tuple(k * s for k in kotak)
    selisih = _ukur_sajian(kotak)

    def buat(nama, tinggi, tulis_tinggi, beda=lambda a: selisih("beda", a), tulis_beda=None):
        return A.Metode(nama, lambda j, a: tinggi(a[0]) if j == "tinggi" else beda(a),
                        lambda j, a: tulis_tinggi(a[0]) if j == "tinggi" else tulis_beda(a))

    return (
        buat("Skala tidak dipakai", lambda i: nilai[i], lambda i: "%d × 1 = %d" % (nilai[i], nilai[i]),
             lambda a: nilai[a[0]] - nilai[a[1]], lambda a: A.kurang_teks(nilai[a[0]], nilai[a[1]])),
        buat("Dikurangi skala, bukan dibagi", lambda i: nilai[i] - s, lambda i: A.kurang_teks(nilai[i], s)),
        buat("Garis nol ikut dihitung", lambda i: kotak[i] + 1,
             lambda i: "%d ÷ %d + 1 = %d" % (nilai[i], s, kotak[i] + 1)),
        buat("Dua batang dijumlah", lambda i: kotak[i], None,
             lambda a: kotak[a[0]] + kotak[a[1]], lambda a: A.jumlah_teks((kotak[a[0]], kotak[a[1]]))),
    )


def _ukur_sajian(kotak):
    return lambda j, a: kotak[a[0]] if j == "tinggi" else kotak[a[0]] - kotak[a[1]]


def _sampel_sajian(rng):
    p = {"tema": rng.randrange(len(TEMA_SAJIAN)), "skala": rng.choice((2, 4, 5, 10)),
         "kotak": tuple(rng.sample(range(2, 10), 4))}
    a, b, c, d = rng.sample(range(4), 4)
    beda = (c, d) if p["kotak"][c] > p["kotak"][d] else (d, c)
    daftar = (("tinggi", (a,)), ("tinggi", (b,)), ("beda", beda))
    klaim = A.buat_klaim(rng, daftar, _ukur_sajian(p["kotak"]), _metode_sajian(p), (1, 2))
    return dict(p, klaim=tuple(rng.sample(klaim, len(klaim))))


def _bangun_sajian(p):
    kepala, benda, label, isi = TEMA_SAJIAN[p["tema"]]
    s, kotak = p["skala"], p["kotak"]
    nilai = tuple(k * s for k in kotak)
    gambar, alt = A.tabel("%s yang akan dibuat diagram" % kepala[0].lower(), kepala, tuple(zip(label, nilai)))

    def teks(jenis, arg, angka):
        if jenis == "tinggi":
            return "Batang %s tingginya %d kotak." % (label[arg[0]], angka)
        return "Batang %s %d kotak lebih tinggi daripada batang %s." % (label[arg[0]], angka, label[arg[1]])

    def cara(jenis, arg):
        if jenis == "tinggi":
            return "%d ÷ %d = %d" % (nilai[arg[0]], s, kotak[arg[0]])
        return "(%d − %d) ÷ %d = %d" % (nilai[arg[0]], nilai[arg[1]], s, kotak[arg[0]] - kotak[arg[1]])

    return C.Bahan(
        tanya="Tabel menunjukkan %s. Data itu akan disajikan sebagai diagram batang. Satu kotak pada sumbu tegak "
              "mewakili %d %s. Tentukan benar atau salah untuk setiap pernyataan." % (isi, s, benda),
        pilihan=A.pilihan_klaim(p["klaim"], _metode_sajian(p), teks, cara),
        gambar=gambar, alt=alt)


def _hitung_sajian(p):
    """Isi kotak satu per satu sampai nilainya tercapai, lalu cacah kotaknya."""

    def tinggi(i):
        nilai, terisi = p["kotak"][i] * p["skala"], []
        while len(terisi) * p["skala"] < nilai:
            terisi = terisi + [i]
        return terisi

    def ukur(jenis, arg):
        return len(tinggi(arg[0])) if jenis == "tinggi" else len(tinggi(arg[0])[len(tinggi(arg[1])):])

    return A.hitung_klaim(p["klaim"], ukur)


def _jebakan_sajian(p):
    return A.jebakan_klaim(p["klaim"], _metode_sajian(p))


# --- Tabel stok: barang yang harus dipesan lagi ------------------------------------------------------------------

TEMPAT_STOK = ("koperasi sekolah", "toko alat tulis Pak Joko", "kios Bu Rina", "toko buku Pak Andi")
BARANG = ("Buku tulis", "Pensil", "Penghapus", "Penggaris", "Pulpen", "Buku gambar", "Rautan", "Spidol")


def _sisa_acak(rng, batas, dipesan):
    if dipesan:
        return rng.randint(2, batas - 1)
    return batas if rng.random() < 0.3 else rng.randint(batas + 2, batas + 25)


def _sampel_stok(rng):
    batas = rng.choice((10, 12, 15, 20))
    pesan = rng.sample(range(4), rng.choice((2, 3)))
    sisa = tuple(_sisa_acak(rng, batas, i in pesan) for i in range(4))
    stok = tuple(rng.randrange(40, 91, 5) for _ in range(4))
    C.syarat(all(s < a for s, a in zip(sisa, stok)), "sisa harus lebih kecil dari stok")
    return {"tempat": rng.randrange(len(TEMPAT_STOK)), "batas": batas, "barang": tuple(rng.sample(BARANG, 4)),
            "stok": stok, "terjual": tuple(a - s for a, s in zip(stok, sisa))}


def _sisa(p):
    return tuple(a - t for a, t in zip(p["stok"], p["terjual"]))


def _keliru_stok(p, i):
    batas, stok, jual, sisa = p["batas"], p["stok"][i], p["terjual"][i], _sisa(p)[i]
    hitungan = A.kurang_teks(stok, jual)
    if sisa == batas:
        return ("Sama dengan batas dianggap kurang", hitungan)
    if jual < batas:
        return ("Melihat yang terjual, bukan sisanya", hitungan)
    return ("Memilih sisa yang lebih dari batas", hitungan)


def _pilihan_stok(p, i):
    sisa, batas, nama = _sisa(p)[i], p["batas"], p["barang"][i]
    benar = sisa < batas
    return C.Pilihan(
        nama, nama, benar=benar, keliru=() if benar else _keliru_stok(p, i),
        cara="%s, %s %d" % (A.kurang_teks(p["stok"][i], p["terjual"][i]),
                            "kurang dari" if benar else "tidak kurang dari", batas))


def _bangun_stok(p):
    gambar, alt = A.tabel("stok dan penjualan", ("Barang", "Stok awal", "Terjual"),
                          tuple(zip(p["barang"], p["stok"], p["terjual"])))
    return C.Bahan(
        tanya="Tabel menunjukkan stok dan penjualan di %s. Barang yang sisanya kurang dari %d buah harus "
              "dipesan lagi. Pilih semua barang yang harus dipesan lagi." % (TEMPAT_STOK[p["tempat"]], p["batas"]),
        pilihan=tuple(_pilihan_stok(p, i) for i in range(4)),
        gambar=gambar, alt=alt)


def _hitung_stok(p):
    """Barang di rak diambil satu per satu sebanyak yang terjual, lalu sisanya dicacah."""

    def tersisa(stok, jual):
        rak = list(range(stok))
        return len(rak[jual:])

    return tuple(tersisa(a, t) in range(p["batas"]) for a, t in zip(p["stok"], p["terjual"]))


def _jebakan_stok(p):
    batas, jual, sisa = p["batas"], p["terjual"], _sisa(p)
    laris = sorted(jual, reverse=True)[:sum(s < batas for s in sisa)]
    dasar = (("Terjual kurang dari batas", tuple(t < batas for t in jual)),
             ("Terjual lebih dari batas", tuple(t > batas for t in jual)),
             ("Sisa lebih dari batas", tuple(s > batas for s in sisa)),
             ("Memilih yang paling banyak terjual", tuple(t in laris for t in jual)))
    if batas in sisa:
        return dasar + (("Sama dengan batas ikut", tuple(s <= batas for s in sisa)),)
    return dasar


# --- Tabel dua kelompok: benar/salah ------------------------------------------------------------------------------

# (dua kelompok, benda)
TEMA_DUA = (
    (("Kelas 6A", "Kelas 6B"), "kaleng bekas"),
    (("Regu Elang", "Regu Rajawali"), "bendera kecil"),
    (("Dusun Timur", "Dusun Barat"), "bibit pohon"),
    (("Tim Merah", "Tim Putih"), "bungkus beras"),
)


def _ukur_dua(a, b):
    """Klaim atas dua deret harian `a` dan `b`."""

    def ukur(jenis, arg):
        if jenis == "total":
            return sum((a, b)[arg[0]])
        if jenis == "selisih_total":
            return abs(sum(a) - sum(b))
        if jenis == "selisih_hari":
            return abs(a[arg[0]] - b[arg[0]])
        satu, dua = (a, b) if arg[0] == 0 else (b, a)
        return sum(1 for x, y in zip(satu, dua) if x > y)

    return ukur


def _hitung_dua_teks(a, b, jenis, arg):
    if jenis == "total":
        return A.jumlah_teks((a, b)[arg[0]])
    if jenis == "selisih_total":
        return A.kurang_teks(sum(a), sum(b))
    if jenis == "selisih_hari":
        return A.kurang_teks(a[arg[0]], b[arg[0]])
    satu, dua = (a, b) if arg[0] == 0 else (b, a)
    return A.jumlah_teks(tuple(int(x > y) for x, y in zip(satu, dua)))


def _metode_terlewat(a, b):
    """Selisih pada satu hari tidak terpengaruh; yang lain dihitung tanpa hari terakhir."""

    def data(jenis):
        return (a, b) if jenis == "selisih_hari" else (a[:-1], b[:-1])

    return A.Metode("Hari terakhir terlewat", lambda j, arg: _ukur_dua(*data(j))(j, arg),
                    lambda j, arg: _hitung_dua_teks(*data(j), j, arg))


def _metode_dijumlah(a, b):
    def pasangan(jenis, arg):
        return (sum(a), sum(b)) if jenis == "selisih_total" else (a[arg[0]], b[arg[0]])

    def ukur(jenis, arg):
        if jenis in ("selisih_total", "selisih_hari"):
            return sum(pasangan(jenis, arg))
        return _ukur_dua(a, b)(jenis, arg)

    return A.Metode("Selisih dihitung sebagai jumlah", ukur, lambda j, arg: A.jumlah_teks(pasangan(j, arg)))


def _metode_dua(p):
    a, b = p["data"]
    tertukar = A.Metode("Kolom kedua kelompok tertukar", _ukur_dua(b, a),
                        lambda j, arg: _hitung_dua_teks(b, a, j, arg))
    return (_metode_terlewat(a, b), tertukar, _metode_dijumlah(a, b))


def _sampel_dua(rng):
    a = tuple(rng.randint(8, 30) for _ in range(4))
    b = tuple(rng.randint(8, 30) for _ in range(4))
    C.syarat(all(x != y for x, y in zip(a, b)) and sum(a) != sum(b), "data tidak boleh seri")
    p = {"tema": rng.randrange(len(TEMA_DUA)), "data": (a, b)}
    daftar = (("total", (rng.randrange(2),)),
              rng.choice((("selisih_total", ()), ("selisih_hari", (rng.randrange(4),)))),
              ("hari_unggul", (rng.randrange(2),)))
    klaim = A.buat_klaim(rng, daftar, _ukur_dua(a, b), _metode_dua(p), (1, 2))
    return dict(p, klaim=tuple(rng.sample(klaim, len(klaim))))


def _teks_dua(kelompok, benda, jenis, arg, angka):
    if jenis == "total":
        return "%s mengumpulkan %s %s seluruhnya." % (kelompok[arg[0]], C.angka(angka), benda)
    if jenis == "selisih_total":
        return "Selisih seluruh %s yang dikumpulkan %s dan %s adalah %s." % ((benda,) + kelompok + (C.angka(angka),))
    if jenis == "selisih_hari":
        return "Pada hari %s, selisih %s %s dan %s adalah %s." % ((_HARI[arg[0]], benda) + kelompok
                                                                  + (C.angka(angka),))
    return "Ada tepat %d hari ketika %s mengumpulkan %s lebih banyak daripada %s." % (
        angka, kelompok[arg[0]], benda, kelompok[1 - arg[0]])


def _bangun_dua(p):
    kelompok, benda = TEMA_DUA[p["tema"]]
    a, b = p["data"]
    gambar, alt = A.tabel("%s yang dikumpulkan dua kelompok" % benda, ("Hari",) + kelompok, tuple(zip(_HARI, a, b)))
    return C.Bahan(
        tanya="Tabel menunjukkan banyak %s yang dikumpulkan %s dan %s. Tentukan benar atau salah untuk "
              "setiap pernyataan." % ((benda,) + kelompok),
        pilihan=A.pilihan_klaim(p["klaim"], _metode_dua(p),
                                lambda j, arg, n: _teks_dua(kelompok, benda, j, arg, n),
                                lambda j, arg: _hitung_dua_teks(a, b, j, arg)),
        gambar=gambar, alt=alt)


def _hitung_dua(p):
    """Jodohkan satu benda kelompok pertama dengan satu benda kelompok kedua; yang tersisa adalah selisihnya."""
    tumpuk = tuple(tuple([1] * n for n in deret) for deret in p["data"])

    def unggul(g, hari):
        return len(tumpuk[g][hari][len(tumpuk[1 - g][hari]):])

    def ukur(jenis, arg):
        if jenis == "total":
            return len([1 for hari in tumpuk[arg[0]] for _ in hari])
        if jenis == "selisih_total":
            satu, dua = ([1 for hari in deret for _ in hari] for deret in tumpuk)
            return len(satu[len(dua):] + dua[len(satu):])
        if jenis == "selisih_hari":
            return unggul(0, arg[0]) + unggul(1, arg[0])
        return len([hari for hari in range(len(_HARI)) if unggul(arg[0], hari)])

    return A.hitung_klaim(p["klaim"], ukur)


def _jebakan_dua(p):
    return A.jebakan_klaim(p["klaim"], _metode_dua(p))


# --- Daftar harga: benar/salah ------------------------------------------------------------------------------------

# (nama barang, harga terendah, harga tertinggi), kelipatan 500
HARGA = (("pensil", 2000, 4000), ("buku tulis", 3000, 6000), ("penghapus", 1000, 2500),
         ("penggaris", 2500, 5000), ("pulpen", 3000, 5000), ("rautan", 1500, 3000))
PEMBELI = ("Sinta", "Bagas", "Wayan", "Putri", "Ucok", "Nita")
UANG = (20000, 25000, 50000)


def _total(harga, keranjang):
    return sum(harga[i] * n for i, n in keranjang)


def _metode_belanja(p):
    """Tiap cara salah mengubah daftar (harga satuan, banyak) yang dijumlahkan anak."""
    harga = p["harga"]

    def pasangan(cara, keranjang):
        if cara == "sekali":
            return tuple((harga[i], 1) for i, _ in keranjang)
        if cara == "pertama":
            return tuple((harga[i], n if urut == 0 else 1) for urut, (i, n) in enumerate(keranjang))
        return tuple((harga[(i + 1) % len(harga)], n) for i, n in keranjang)

    def buat(nama, cara):
        def ukur(jenis, arg):
            total = sum(h * n for h, n in pasangan(cara, arg[0]))
            return total if jenis == "total" else arg[1] - total

        def hitung(jenis, arg):
            bagian = pasangan(cara, arg[0])
            jumlah = " + ".join(C.angka(h) if n == 1 else "%d × %s" % (n, C.angka(h)) for h, n in bagian)
            total = sum(h * n for h, n in bagian)
            if jenis == "total":
                return "%s = %s" % (jumlah, C.angka(total))
            return A.kurang_teks(arg[1], total)

        return A.Metode(nama, ukur, hitung)

    return (buat("Banyak barang tidak dikalikan", "sekali"),
            buat("Hanya barang pertama yang dikalikan", "pertama"),
            buat("Harga dibaca dari baris lain", "baris"))


def _ukur_belanja(harga):
    return lambda j, arg: _total(harga, arg[0]) if j == "total" else arg[1] - _total(harga, arg[0])


def _keranjang(rng):
    a, b = rng.sample(range(4), 2)
    return ((a, rng.randint(2, 4)), (b, rng.randint(1, 3)))


def _sampel_belanja(rng):
    barang = tuple(rng.sample(range(len(HARGA)), 4))
    harga = tuple(rng.randrange(HARGA[i][1], HARGA[i][2] + 1, 500) for i in barang)
    p = {"barang": barang, "harga": harga, "pembeli": rng.choice(PEMBELI)}
    daftar = (("total", (_keranjang(rng),)), ("total", (_keranjang(rng),)),
              ("kembali", (_keranjang(rng), rng.choice(UANG))))
    klaim = A.buat_klaim(rng, daftar, _ukur_belanja(harga), _metode_belanja(p), (1, 2))
    return dict(p, klaim=tuple(rng.sample(klaim, len(klaim))))


def _bangun_belanja(p):
    nama = tuple(HARGA[i][0] for i in p["barang"])
    harga = p["harga"]
    gambar, alt = A.tabel("harga satuan alat tulis", ("Barang", "Harga satuan"),
                          tuple((n.capitalize(), C.rupiah(h)) for n, h in zip(nama, harga)))

    def belanja(keranjang):
        return " dan ".join("%d %s" % (n, nama[i]) for i, n in keranjang)

    def teks(jenis, arg, angka):
        if jenis == "total":
            return "Harga %s seluruhnya %s." % (belanja(arg[0]), C.rupiah(angka))
        return "%s membeli %s dengan uang %s. Kembaliannya %s." % (
            p["pembeli"], belanja(arg[0]), C.rupiah(arg[1]), C.rupiah(angka))

    def cara(jenis, arg):
        jumlah = " + ".join("%d × %s" % (n, C.angka(harga[i])) for i, n in arg[0])
        total = _total(harga, arg[0])
        if jenis == "total":
            return "%s = %s" % (jumlah, C.angka(total))
        return A.kurang_teks(arg[1], total)

    return C.Bahan(
        tanya="Tabel menunjukkan harga satuan alat tulis di koperasi sekolah. Tentukan benar atau salah untuk "
              "setiap pernyataan.",
        pilihan=A.pilihan_klaim(p["klaim"], _metode_belanja(p), teks, cara),
        gambar=gambar, alt=alt)


def _hitung_belanja(p):
    """Bayar satu barang demi satu barang; kembalian dicacah naik per Rp500."""

    def ukur(jenis, arg):
        kasir = [p["harga"][i] for i, n in arg[0] for _ in range(n)]
        dibayar = sum(kasir)
        return dibayar if jenis == "total" else len(range(dibayar, arg[1], 500)) * 500

    return A.hitung_klaim(p["klaim"], ukur)


def _jebakan_belanja(p):
    return A.jebakan_klaim(p["klaim"], _metode_belanja(p))


CETAKAN = (
    C.Cetakan("tka_data_piktogram_klaim", SAJI, "banyak", _sampel_pikto, _bangun_pikto, _hitung_pikto,
              _jebakan_pikto),
    C.Cetakan("tka_data_batang_klaim", SAJI, "banyak", _sampel_batang, _bangun_batang, _hitung_batang,
              _jebakan_batang),
    C.Cetakan("tka_data_tabel_ke_batang", SAJI, "bs", _sampel_sajian, _bangun_sajian, _hitung_sajian,
              _jebakan_sajian),
    C.Cetakan("tka_data_stok_dipesan", PAKAI, "banyak", _sampel_stok, _bangun_stok, _hitung_stok, _jebakan_stok),
    C.Cetakan("tka_data_dua_kelompok", PAKAI, "bs", _sampel_dua, _bangun_dua, _hitung_dua, _jebakan_dua),
    C.Cetakan("tka_data_daftar_harga", PAKAI, "bs", _sampel_belanja, _bangun_belanja, _hitung_belanja,
              _jebakan_belanja),
)
