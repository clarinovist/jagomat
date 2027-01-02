"""Aturan soal penyajian dan pemakaian data: tabel, diagram batang, piktogram."""

import re
from collections import Counter
from dataclasses import replace
from fractions import Fraction
from math import ceil, floor

from tka_periksa_dasar import angka, bulat_positif, dalam, pastikan
from tka_periksa_gambar_data import diagram, piktogram, tabel
from tka_periksa_pilihan import n, pernyataan, pg_angka
from tka_periksa_pola import Kunci, aturan

AMBIL = "Mengambil informasi dan memakai data"
SAJI = "Penyajian data: gambar, piktogram, diagram batang, tabel"
HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
BATAS_DATA = 10000


def _bilangan(teks, apa="data"):
    return dalam(bulat_positif(angka(teks), apa), 1, BATAS_DATA, apa)


def _akhiri(kunci, akhir=None, keliru=None, tambahan=()):
    """Salinan kunci; tambahan = angka yang terbaca dari gambar."""
    return Kunci(kunci.benar, kunci.nilai, kunci.satuan, opsi=kunci.opsi, akhir=akhir,
                 keliru=keliru, tambahan=tambahan)


def _judul_sama(judul, awalan, teks):
    pastikan(judul == "%s %s" % (awalan, teks), "judul gambar berbeda dengan teks soal")


def _hari_urut(nama):
    pastikan(tuple(nama) == HARI[:len(nama)], "urutan hari pada data janggal")


@aturan(AMBIL, "pg", "Diagram batang menunjukkan <j:teks> dari <h:k2> sampai <i:k2>. Target sampai "
        "<z:k2> adalah <T:n> <u:b>. Berapa <u> lagi yang diperlukan pada hari <z> agar target "
        "tercapai?", "diagram")
def target_batang(g, butir):
    judul, sumbu, isi = diagram(butir)
    _judul_sama(judul, "Diagram batang", g["j"])
    nama = [a for a, _ in isi]
    _hari_urut(nama + [g["z"]])
    pastikan((g["h"], g["i"]) == (nama[0], nama[-1]), "hari pada soal berbeda dengan gambar")
    pastikan(sumbu.split()[:2] == ["Banyak", g["u"]] and g["j"].startswith(sumbu[7:]),
             "satuan diagram berbeda")
    sisa = _bilangan(g["T"]) - sum(v for _, v in isi)
    pastikan(sisa > 0, "target sudah terlampaui: sisa tidak wajar")
    batang = "%s" % ", ".join(str(v) for _, v in isi)
    return _akhiri(pg_angka(butir, sisa, g["u"]), akhir=lambda l: l[0][1] == batang,
                   tambahan=tuple(v for _, v in isi))


@aturan(AMBIL, "pg", "Rata-rata banyak <j:teks> selama <k:n> hari adalah <r:n> <u:b> per hari. Di "
        "tabel, data hari <h:k2> belum diisi. Berapa banyak <u> pada hari <h>?", "tabel")
def data_hilang(g, butir):
    judul, kepala, baris = tabel(butir)
    _judul_sama(judul, "Tabel banyak", g["j"])
    k = _bilangan(g["k"])
    pastikan(len(baris) == k and len(kepala) == 2, "banyak hari berbeda dengan tabel")
    pastikan(kepala[1].lower() == g["u"], "satuan tabel berbeda dengan soal")
    _hari_urut([b[0] for b in baris])
    kosong = [h for h, v in baris if v == "?"]
    pastikan(kosong == [g["h"]], "data kosong berbeda dengan soal")
    ada = [_bilangan(v) for _, v in baris if v != "?"]
    hilang = k * _bilangan(g["r"]) - sum(ada)
    pastikan(hilang > 0, "data hilang tidak wajar")
    deret = " + ".join(str(v) for v in ada)
    return _akhiri(
        pg_angka(butir, hilang, g["u"]),
        akhir=lambda l: l[1][1] == "%s = %d" % (deret, sum(ada)),
        tambahan=tuple(ada),
    )


def _data_tabel(butir, j):
    judul, kepala, baris = tabel(butir)
    _judul_sama(judul, "Tabel banyak", j)
    pastikan(len(kepala) == 2 and len(baris) >= 3, "tabel data janggal")
    return kepala, tuple((a, _bilangan(v)) for a, v in baris)


@aturan(AMBIL, "pg", "Tabel menunjukkan banyak <j:teks>. Berapa rata-ratanya per hari?", "tabel")
def rata_rata(g, butir):
    kepala, isi = _data_tabel(butir, g["j"])
    _hari_urut([a for a, _ in isi])
    total = sum(v for _, v in isi)
    deret = " + ".join(str(v) for _, v in isi)
    return _akhiri(
        pg_angka(butir, Fraction(total, len(isi)), kepala[1].lower()),
        akhir=lambda l: l[0][1] == "%s = %d" % (deret, total),
        tambahan=tuple(v for _, v in isi),
    )


@aturan(AMBIL, "banyak", "Tabel menunjukkan stok dan penjualan di <t:teks>. Barang yang sisanya "
        "kurang dari <s:n> buah harus dipesan lagi. Pilih semua barang yang harus dipesan lagi.",
        "tabel")
def stok(g, butir):
    judul, kepala, baris = tabel(butir)
    pastikan(judul == "Tabel stok dan penjualan" and kepala == ("Barang", "Stok awal", "Terjual"),
             "tabel stok janggal")
    batas = _bilangan(g["s"])
    data = {a: (_bilangan(s), _bilangan(t)) for a, s, t in baris}
    pastikan(all(s > t for s, t in data.values()), "terjual melebihi stok")
    pastikan(sorted(butir["opsi"]) == sorted(data), "pilihan berbeda dengan barang di tabel")

    def cek(m):
        s, t = data[m["x"]]
        return s - t < batas, Fraction(s - t)

    kunci = pernyataan(butir, (("<x:barang>", cek),))

    def akhir(i, teks):
        s, t = data[butir["opsi"][i]]
        kata = "kurang" if s - t < batas else "tidak kurang"
        return teks == "%d − %d = %d, %s dari %d" % (s, t, s - t, kata, batas)

    angka_tabel = tuple(x for pasang in data.values() for x in pasang)
    return Kunci(kunci.benar, kunci.nilai, akhir=akhir, tambahan=angka_tabel)


def _harga(butir):
    judul, kepala, baris = tabel(butir)
    pastikan(judul == "Tabel harga satuan alat tulis" and kepala == ("Barang", "Harga satuan"),
             "tabel harga janggal")
    harga = {}
    for nama, teks in baris:
        pastikan(teks.startswith("Rp"), "harga tanpa Rp")
        harga[nama.lower()] = dalam(angka(teks[2:]), 100, 100000, "harga")
    return harga


def _belanja(m, harga):
    pastikan(m["x"] in harga and m["y"] in harga and m["x"] != m["y"], "barang tidak ada di tabel")
    return _bilangan(m["a"]) * harga[m["x"]] + _bilangan(m["c"]) * harga[m["y"]]


@aturan(AMBIL, "bs", "Tabel menunjukkan harga satuan alat tulis di koperasi sekolah. Tentukan benar "
        "atau salah untuk setiap pernyataan.", "tabel")
def belanja(g, butir):
    harga = _harga(butir)

    def seluruh(m):
        total = _belanja(m, harga)
        return angka(m["v"]) == total, Fraction(total)

    def kembali(m):
        total, uang = _belanja(m, harga), angka(m["u"])
        pastikan(uang > total, "uang tidak cukup")
        return angka(m["v"]) == uang - total, (uang, total, uang - total)

    kunci = pernyataan(butir, (
        ("<o:nama> membeli <a:n> <x:b> dan <c:n> <y:b> dengan uang Rp<u:n>. Kembaliannya Rp<v:n>.",
         kembali),
        ("Harga <a:n> <x:b> dan <c:n> <y:b> seluruhnya Rp<v:n>.", seluruh),
    ))
    return replace(kunci, tambahan=tuple(harga.values()))


@aturan(AMBIL, "bs", "Tabel menunjukkan banyak <j:b> yang dikumpulkan <A:frasa> dan <B:frasa>. "
        "Tentukan benar atau salah untuk setiap pernyataan.", "tabel")
def dua_kelompok(g, butir):
    judul, kepala, baris = tabel(butir)
    j, dua = g["j"], (g["A"], g["B"])
    pastikan(judul == "Tabel %s yang dikumpulkan dua kelompok" % j, "judul tabel berbeda")
    pastikan(kepala == ("Hari",) + dua and dua[0] != dua[1], "kolom tabel berbeda dengan soal")
    _hari_urut([b[0] for b in baris])
    kolom = {k: [_bilangan(b[i + 1]) for b in baris] for i, k in enumerate(dua)}

    def cocokkan(m):
        pastikan(m["X"] in kolom, "pernyataan tidak sesuai tabel")
        return kolom[m["X"]]

    def seluruh(m):
        isi = cocokkan(m)
        return n(m, "v") == sum(isi), tuple(isi) + (sum(isi),)

    def selisih(m):
        a, b = cocokkan(m), kolom[m["Y"]]
        pastikan(m["Y"] != m["X"], "pernyataan janggal")
        beda = abs(sum(a) - sum(b))
        return n(m, "v") == beda, (sum(a), sum(b), beda)

    def sehari(m):
        a, b = cocokkan(m), kolom[m["Y"]]
        nama = [x[0] for x in baris]
        pastikan(m["Y"] != m["X"] and m["h"] in nama, "pernyataan janggal")
        x, y = a[nama.index(m["h"])], b[nama.index(m["h"])]
        return n(m, "v") == abs(x - y), (x, y, abs(x - y))

    def hari(m):
        a, b = cocokkan(m), kolom[m["Y"]]
        pastikan(m["Y"] != m["X"], "pernyataan janggal")
        banyak = sum(1 for x, y in zip(a, b) if x > y)
        return n(m, "v") == banyak, Fraction(banyak)

    kunci = pernyataan(butir, (
        ("Pada hari <h:k2>, selisih %s <X:frasa> dan <Y:frasa> adalah <v:n>." % j, sehari),
        ("<X:frasa> mengumpulkan <v:n> %s seluruhnya." % j, seluruh),
        ("Selisih seluruh %s yang dikumpulkan <X:frasa> dan <Y:frasa> adalah <v:n>." % j, selisih),
        ("Ada tepat <v:n> hari ketika <X:frasa> mengumpulkan %s lebih banyak daripada <Y:frasa>." % j,
         hari),
    ))
    return replace(kunci, tambahan=tuple(x for isi in kolom.values() for x in isi))


def _angka_gambar(banyak, isi):
    """Banyak gambar (utuh dan dibulatkan) beserta nilainya."""
    cacah = {Fraction(x) for v in banyak for x in (v, floor(v), ceil(v))}
    return tuple(cacah | {v * isi for v in cacah} | {Fraction(isi)})


def _gambar_kosong(g, butir):
    judul, baris, isi, satuan = piktogram(butir)
    _judul_sama(judul, "Piktogram", g["j"])
    data = dict(baris)
    kosong = [a for a, v in baris if v is None]
    pastikan(kosong == [g["r"]] and len(data) == 4, "baris kosong berbeda dengan soal")
    pastikan(satuan == g["u"], "satuan piktogram berbeda dengan soal")
    terisi = sum(v * isi for v in data.values() if v is not None)
    banyak = (_bilangan(g["T"]) - terisi) / isi
    pastikan(banyak > 0 and (2 * banyak).denominator == 1, "banyak gambar tidak wajar")
    per_baris = _angka_gambar([v for v in data.values() if v is not None], isi)
    return _akhiri(pg_angka(butir, banyak, "gambar"), tambahan=per_baris)


LENGKAPI = (" adalah <T:n> <u>. Berapa banyak gambar yang harus digambar pada baris <r:label>?")


@aturan(SAJI, "pg", "Piktogram <j:teks> belum lengkap. Jumlah <u:b> yang <v:k> {keempat RT|keempat "
        "kelas|keempat nelayan|selama empat hari}" + LENGKAPI, "piktogram")
def piktogram_kosong(g, butir):
    return _gambar_kosong(g, butir)


def _selisih_gambar(g, butir):
    judul, baris, isi, satuan = piktogram(butir)
    _judul_sama(judul, "Piktogram", g["j"])
    data = dict(baris)
    a, c = g["A"], g["C"]
    pastikan(a in data and c in data and a != c, "baris tidak ada di piktogram")
    pastikan(satuan == g["u"] and None not in data.values(), "piktogram tidak lengkap")
    selisih = abs(data[a] - data[c]) * isi
    pastikan(selisih > 0, "dua baris sama banyak")
    return _akhiri(
        pg_angka(butir, selisih, satuan),
        akhir=lambda l: "−" in l[-1][1],
        tambahan=_angka_gambar(data.values(), isi),
    )


@aturan(SAJI, "pg", "Piktogram menunjukkan banyak <j:teks>. Berapa selisih banyak <u:b> yang <v:k> "
        "pada hari <A:k2> dan <C:k2>?", "piktogram")
def selisih_hari(g, butir):
    return _selisih_gambar(g, butir)


@aturan(SAJI, "pg", "Piktogram menunjukkan banyak <j:teks>. Berapa selisih banyak <u:b> yang <v:k> "
        "warga <A:label> dan <C:label>?", "piktogram")
def selisih_warga(g, butir):
    return _selisih_gambar(g, butir)


@aturan(SAJI, "pg", "Piktogram menunjukkan banyak <j:teks>. Berapa selisih banyak <u:b> yang <v:k> "
        "<A:label> dan <C:label>?", "piktogram")
def selisih_baris(g, butir):
    return _selisih_gambar(g, butir)


def _cacahan(data):
    """Frekuensi tiap nilai beserta jumlah kumulatif dari bawah dan dari atas."""
    hitung = Counter(data)
    deret = [hitung[x] for x in sorted(hitung)]
    awal = [sum(deret[:i]) for i in range(len(deret) + 1)]
    return tuple(set(deret) | set(awal) | {len(data) - x for x in awal})


def _frekuensi(g, butir, rendah, tinggi):
    data = [int(angka(x)) for x in g["d"].split(", ")]
    pastikan(len(data) == _bilangan(g["N"]), "banyak data tidak sama dengan banyak siswa")
    pastikan(all(rendah <= x <= tinggi for x in data), "data di luar kisaran wajar")
    batas = int(angka(g["t"]))
    hitung = Counter(x for x in data if x > batas)
    pastikan(hitung, "tidak ada data di atas batas")
    nilai = sorted(hitung)
    harap = (
        ", ".join(str(x) for x in nilai),
        ", ".join(str(hitung[x]) for x in nilai),
        "%s = %d" % (" + ".join(str(hitung[x]) for x in nilai), sum(hitung.values())),
    )
    kunci = replace(pg_angka(butir, Fraction(sum(hitung.values())), "siswa"),
                    tambahan=_cacahan(data))
    if len(nilai) == 1:
        return kunci
    return replace(kunci, akhir=lambda l: tuple(x[1] for x in l) == harap)


FREK = " Dalam tabel frekuensi data itu, berapa jumlah frekuensi semua "


@aturan(SAJI, "pg", "Nilai ulangan <p:k2> <N:n> siswa: <d:teks>." + FREK
        + "nilai yang lebih dari <t:n>?")
def frekuensi_nilai(g, butir):
    return _frekuensi(g, butir, 0, 100)


@aturan(SAJI, "pg", "Banyak buku yang dibaca <N:n> siswa bulan ini: <d:teks>." + FREK
        + "banyak buku yang lebih dari <t:n>?")
def frekuensi_buku(g, butir):
    return _frekuensi(g, butir, 0, 100)


@aturan(SAJI, "pg", "Ukuran sepatu <N:n> siswa kelas <z:n>: <d:teks>." + FREK
        + "ukuran sepatu yang lebih dari <t:n>?")
def frekuensi_sepatu(g, butir):
    return _frekuensi(g, butir, 20, 50)


@aturan(SAJI, "bs", "Tabel menunjukkan banyak <j:teks>. Data itu akan disajikan sebagai diagram "
        "batang. Satu kotak pada sumbu tegak mewakili <s:n> <u:b>. Tentukan benar atau salah untuk "
        "setiap pernyataan.", "tabel")
def tabel_ke_batang(g, butir):
    judul, kepala, baris = tabel(butir)
    pastikan(judul.endswith("yang akan dibuat diagram") and len(kepala) == 2, "tabel janggal")
    sebutan = ("%s %s" % (g["j"], kepala[1])).lower().split()
    pastikan(g["u"] in sebutan or (g["u"] == "ekor" and "ikan" in sebutan),
             "satuan berbeda dengan tabel")
    skala = _bilangan(g["s"])
    data = {a: _bilangan(v) for a, v in baris}
    pastikan(all(v % skala == 0 for v in data.values()), "batang tidak tepat di garis kotak")
    tinggi = {a: v // skala for a, v in data.items()}

    def satu(m):
        pastikan(m["A"] in tinggi, "batang tidak ada di tabel")
        a = m["A"]
        return n(m, "v") == tinggi[a], (data[a], skala, tinggi[a])

    def beda(m):
        pastikan(m["A"] in tinggi and m["C"] in tinggi, "batang tidak ada di tabel")
        d = tinggi[m["A"]] - tinggi[m["C"]]
        pastikan(d > 0, "pernyataan selisih terbalik")
        return n(m, "v") == d, (data[m["A"]], data[m["C"]], skala, d)

    kunci = pernyataan(butir, (
        ("Batang <A:B> tingginya <v:n> kotak.", satu),
        ("Batang <A:B> <v:n> kotak lebih tinggi daripada batang <C:B>.", beda),
    ))
    return replace(kunci, tambahan=tuple(data.values()) + tuple(tinggi.values()))


KATA_TANYA = {"banyak", "berat", "yang", "pada", "hari", "memilih", "dari"}


def _pernyataan_data(butir, j, data, satuan, sumber):
    """Pernyataan jumlah/selisih/banyak atas data bernama; sumber = teks judul."""
    sah = set(sumber.lower().split()) | KATA_TANYA

    def ambil(m, *nama):
        pastikan(set(m.get("p", "").lower().split()) <= sah, "pernyataan membahas hal lain")
        pastikan(m["u"] == satuan, "satuan pernyataan berbeda dengan gambar")
        pastikan(all(m[k] in data for k in nama), "nama tidak ada di gambar")
        pastikan(len({m[k] for k in nama}) == len(nama), "pernyataan membandingkan diri sendiri")
        return [data[m[k]] for k in nama]

    def cek(m, benar, asal=()):
        return n(m, "v") == benar, tuple(asal) + (benar,)

    def jumlah(m):
        dua = ambil(m, "A", "C")
        return cek(m, sum(dua), dua)

    def selisih(m):
        dua = ambil(m, "A", "C")
        return cek(m, abs(dua[0] - dua[1]), dua)

    ekor = " adalah <v:n> <u:b>."
    daftar = []
    for tengah in (" <p:teks> ", " "):
        for ujung in (" yang terjual" + ekor, ekor):
            daftar += [
                ("Jumlah" + tengah + "<A:label> dan <C:label>" + ujung, jumlah),
                ("Selisih" + tengah + "<A:label> dan <C:label>" + ujung, selisih),
                ("{Banyak|Berat}" + tengah + "<A:label>" + ujung,
                 lambda m: cek(m, ambil(m, "A")[0])),
            ]
    return pernyataan(butir, daftar)


@aturan(SAJI, "banyak", "Perhatikan piktogram <j:teks>. Pilih semua pernyataan yang benar.",
        "piktogram")
def piktogram_pernyataan(g, butir):
    judul, baris, isi, satuan = piktogram(butir)
    _judul_sama(judul, "Piktogram", g["j"])
    pastikan(all(v is not None for _, v in baris), "piktogram tidak lengkap")
    data = {a: v * isi for a, v in baris}
    kunci = _pernyataan_data(butir, g["j"], data, satuan, g["j"])
    return replace(kunci, tambahan=_angka_gambar([v for _, v in baris], isi))


@aturan(SAJI, "banyak", "Diagram batang menunjukkan <j:teks>. Pilih semua pernyataan yang benar.",
        "diagram")
def batang_pernyataan(g, butir):
    judul, sumbu, isi = diagram(butir)
    _judul_sama(judul, "Diagram batang", g["j"])
    m = re.fullmatch(r"(?:Banyak|Berat) ([a-z]+)(?: [a-z]+)*(?: \((kg|g)\))?", sumbu)
    pastikan(m, "judul sumbu diagram tidak dikenali: %s" % sumbu)
    satuan = m.group(2) or m.group(1)
    if satuan in ("siswa", "pengunjung"):
        satuan = "orang"
    kunci = _pernyataan_data(butir, g["j"], dict(isi), satuan, g["j"])
    return replace(kunci, tambahan=tuple(v for _, v in isi))
