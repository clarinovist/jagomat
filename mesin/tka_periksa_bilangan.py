"""Aturan soal hitung bilangan cacah, KPK, dan FPB."""

import re
from fractions import Fraction
from math import ceil, gcd

from tka_periksa_dasar import angka_di, bulat_positif, dalam, pastikan
from tka_periksa_hitung import hitung, periksa_hitungan, _token
from tka_periksa_pilihan import n, pernyataan, pg_angka
from tka_periksa_pola import Kunci, aturan

CACAH = "Tambah, kurang, kali, bagi bilangan cacah"
FAKTOR = "Kelipatan, faktor, KPK, dan FPB"
BATAS_CACAH = 10000


def cacah(g, *nama, atas=BATAS_CACAH):
    return tuple(dalam(bulat_positif(n(g, x), "bilangan"), 1, atas, "bilangan") for x in nama)


def nilai_ungkapan(teks):
    """Nilai satu ungkapan hitung tanpa satuan dan tanpa tanda '='."""
    pastikan(re.fullmatch(r"[\d.,/ +−×÷()]+", teks), "tidak dikenali: hitungan %r" % teks)
    runtun = _token(teks)
    pastikan(len(runtun) == 1, "tidak dikenali: hitungan %r" % teks)
    return hitung(runtun[0])


def hitungan_setara(butir, target):
    """Pilihan berupa ungkapan hitung yang dibandingkan dengan target."""
    nilai = []

    def cek(m):
        nilai.append(nilai_ungkapan(m["x"]))
        return nilai[-1] == target, nilai[-1]

    return pernyataan(butir, (("<x:teks2>", cek),), kutip=True)


def _angkut(g, butir, satuan):
    s, t, muat = cacah(g, "s", "p", "c")
    pastikan(muat > 1, "daya muat janggal")
    return pg_angka(butir, Fraction(ceil(Fraction(s + t, muat))), satuan)


@aturan(CACAH, "pg", "Rombongan kelas <o:nama> terdiri atas <s:n> siswa dan <p:n> pendamping. Satu "
        "mobil sewaan memuat <c:n> penumpang. Berapa mobil paling sedikit yang diperlukan?")
def angkut_mobil(g, butir):
    return _angkut(g, butir, "mobil")


@aturan(CACAH, "pg", "SD <x:frasa> akan membawa <s:n> siswa dan <p:n> guru ke <t:b>. Satu bus kecil "
        "memuat <c:n> penumpang. Berapa bus paling sedikit yang harus disewa?")
def angkut_bus(g, butir):
    return _angkut(g, butir, "bus")


def _kolom_kurang(a, b):
    """Selisih tiap kolom tanpa meminjam."""
    x, y = str(int(a)), str(int(b)).zfill(len(str(int(a))))
    return Fraction(int("".join(str(abs(int(i) - int(j))) for i, j in zip(x, y))))


def _simpanan_hilang(klaim, kali, isi):
    """Bentuk 'k × puluhan + angka = klaim' untuk perkalian tanpa simpanan."""
    return klaim == kali * (isi - isi % 10) + (kali * (isi % 10)) % 10


def _bagikan(g, butir, kalimat):
    k, m, d, t = cacah(g, "k", "m", "d", "t")
    total = k * m
    pastikan(d < total and t > 1, "data pembagian tidak wajar")
    benar = {"sisa": total - d, "wadah": (total - d) // t, "total": total}
    data = {"sisa": (total, d), "wadah": (total - d, t), "total": (k, m)}

    def cek(jenis):
        wajib = tuple(Fraction(x) for x in data[jenis] + (benar[jenis],))
        return lambda h: (n(h, "v") == benar[jenis], wajib)

    daftar = tuple((teks, cek(jenis)) for jenis, teks in kalimat)
    kunci = pernyataan(butir, daftar)

    def keliru(i, teks):
        klaim = angka_di(butir["opsi"][i])[-1]
        if teks == "selisih tiap kolom menghasilkan %s" % _teks(klaim):
            return klaim == _kolom_kurang(total, d)
        harap = sorted((k, m - m % 10, k * (m % 10) % 10))
        return (_simpanan_hilang(klaim, k, m) and angka_di(teks)[-1:] == (klaim,)
                and sorted(periksa_hitungan(teks)) == harap)

    return Kunci(kunci.benar, kunci.nilai, keliru=keliru)


def _teks(nilai):
    return "{:,}".format(int(nilai)).replace(",", ".")


@aturan(CACAH, "bs", "Panitia lomba di kampung <o:nama> membeli <k:n> bungkus permen, tiap bungkus "
        "berisi <m:n> butir. Sebanyak <d:n> butir dibagikan. Sisanya dimasukkan ke toples, tiap "
        "toples berisi <t:n> butir. Tentukan benar atau salah setiap pernyataan berikut.")
def bagi_permen(g, butir):
    return _bagikan(g, butir, (
        ("sisa", "Setelah dibagikan, masih tersisa tepat <v:n> butir permen."),
        ("wadah", "Sisa permen dapat mengisi penuh tepat <v:n> toples."),
        ("total", "Permen yang dibeli ada tepat <v:n> butir."),
    ))


@aturan(CACAH, "bs", "Toko <o:nama> menerima <k:n> dus pensil, tiap dus berisi <m:n> batang. Sebanyak "
        "<d:n> batang sudah terjual. Sisanya dimasukkan ke kotak, tiap kotak berisi <t:n> batang. "
        "Tentukan benar atau salah setiap pernyataan berikut.")
def bagi_pensil(g, butir):
    return _bagikan(g, butir, (
        ("sisa", "Setelah dijual, masih tersisa tepat <v:n> batang pensil."),
        ("wadah", "Sisa pensil dapat mengisi penuh tepat <v:n> kotak."),
        ("total", "Pensil yang diterima toko ada tepat <v:n> batang."),
    ))


@aturan(CACAH, "bs", "<o:nama> memetik <x:k> sebanyak <k:n> keranjang, tiap keranjang berisi <m:n> "
        "buah. Ia menjual <d:n> buah. Sisanya dimasukkan ke kantong, tiap kantong berisi <t:n> "
        "buah. Tentukan benar atau salah setiap pernyataan berikut.")
def bagi_buah(g, butir):
    x = g["x"]
    return _bagikan(g, butir, (
        ("wadah", "Sisa %s dapat mengisi penuh tepat <v:n> kantong." % x),
        ("sisa", "Setelah dijual, masih tersisa tepat <v:n> buah %s." % x),
        ("total", "%s yang dipetik ada tepat <v:n> buah." % x.capitalize()),
    ))


@aturan(CACAH, "pg", "Sebanyak <s:n> siswa dan <p:n> guru SD <x:frasa> akan menyeberang <t:b>. Satu "
        "perahu memuat <c:n> penumpang. Berapa perahu paling sedikit yang diperlukan?")
def angkut_perahu(g, butir):
    return _angkut(g, butir, "perahu")


def _faktor(g, butir):
    (total,) = cacah(g, "N")

    def cek(h):
        (x,) = cacah(h, "x")
        return total % x == 0, None

    kunci = pernyataan(butir, (("<x:n> baris", cek),))

    def akhir(i, teks):
        x = int(angka_di(butir["opsi"][i])[0])
        if total % x == 0:
            return teks == "%s ÷ %s = %s" % (_teks(total), _teks(x), _teks(total // x))
        if x > total:
            return teks == "%s lebih banyak daripada %s" % (_teks(x), _teks(total))
        return teks.startswith("%s ÷ %s = " % (_teks(total), _teks(x))) and "sisa" in teks

    return Kunci(kunci.benar, kunci.nilai, akhir=akhir)


BARIS = (" dalam beberapa baris. Setiap baris berisi <c:k> sama banyak, tanpa sisa. Pilih semua "
         "banyak baris yang mungkin.")


def _cek_benda(g):
    pastikan(g["b"].split()[0] == g["c"], "nama benda berubah di tengah soal")


@aturan(FAKTOR, "banyak", "<o:nama> akan menyusun <N:n> <b:b>" + BARIS)
def susun_baris(g, butir):
    _cek_benda(g)
    return _faktor(g, butir)


@aturan(FAKTOR, "banyak", "<o:nama> akan menanam <N:n> <b:b>" + BARIS)
def tanam_baris(g, butir):
    _cek_benda(g)
    return _faktor(g, butir)


@aturan(FAKTOR, "banyak", "Panitia di SD <x:frasa> akan menata <N:n> <b:b>" + BARIS)
def tata_kursi(g, butir):
    _cek_benda(g)
    return _faktor(g, butir)


def _kpk(a, b):
    return a * b // gcd(a, b)


def _langkah_kelipatan(a, b):
    kpk = _kpk(a, b)

    def cek(langkah):
        if len(langkah) != 3 or langkah[2][1] != str(kpk):
            return False
        for (label, deret), dasar in zip(langkah, (a, b)):
            harap = [dasar * i for i in range(1, len(deret.split(", ")) + 1)]
            if label != "Kelipatan %d" % dasar or deret != ", ".join(str(x) for x in harap):
                return False
            if kpk not in harap or harap[-1] > max(kpk, 5 * dasar):
                return False
        return True

    return cek


@aturan(FAKTOR, "pg", "<x:frasa> <v:k> setiap <a:n> hari dan <y:frasa> setiap <c:n> hari. Hari ini "
        "keduanya <v>. Berapa hari lagi keduanya <v> pada hari yang sama untuk pertama kalinya?")
def jadwal_bersama(g, butir):
    a, c = cacah(g, "a", "c", atas=366)
    pastikan(a != c and g["x"].lower() != g["y"].lower(), "dua kegiatan tidak berbeda")
    kunci = pg_angka(butir, Fraction(_kpk(a, c)), "hari lagi")
    return Kunci(kunci.benar, kunci.nilai, akhir=_langkah_kelipatan(a, c), opsi=kunci.opsi)


@aturan(FAKTOR, "pg", "<o:orang> mempunyai <a:n> <x:b> dan <c:n> <y:b>. Semuanya dimasukkan ke "
        "<w:k> dengan isi yang sama, tanpa sisa. Setiap <w> berisi <s:b> dan <t:b>. Jika <w> dibuat "
        "sebanyak mungkin, berapa jumlah <u:k> di dalam satu <w>?")
@aturan(FAKTOR, "pg", "Panitia di SD <p:frasa> menyiapkan <a:n> <x:b> dan <c:n> <y:b>. Semuanya "
        "dimasukkan ke <w:k> dengan isi yang sama, tanpa sisa. Setiap <w> berisi <s:b> dan <t:b>. Jika "
        "<w> dibuat sebanyak mungkin, berapa jumlah <u:k> di dalam satu <w>?")
def paket_fpb(g, butir):
    a, c = cacah(g, "a", "c")
    pastikan(_sebut_ulang(g["x"], g["s"]) and _sebut_ulang(g["y"], g["t"]),
             "nama benda berubah di tengah soal")
    pastikan(g["s"] != g["t"], "dua benda tidak berbeda")
    f = gcd(a, c)
    pastikan(f > 1, "paket hanya satu: tidak wajar")
    return pg_angka(butir, Fraction(a // f + c // f), g["u"])


def _sebut_ulang(penuh, ulang):
    """'kotak susu' boleh disebut ulang utuh atau kata terakhirnya saja."""
    return ulang in (penuh, penuh.split()[-1])


def _berkala(g, butir):
    a, c = cacah(g, "a", "c", atas=10000)
    kpk, u = _kpk(a, c), g["u"]
    nama = {g["X"].lower(): (a, c), g["Y"].lower(): (c, a)}
    pastikan(len(nama) == 2 and a != c, "dua benda tidak berbeda")

    jenis = []

    def pertama(m):
        jenis.append("KPK ")
        pastikan(m["v"] == g["v"] and m["u"] == u, "kata berubah di tengah soal")
        return n(m, "x") == kpk, (a, c, Fraction(kpk))

    def hanya(m):
        jenis.append(" dan ")
        pastikan(m["v"] == g["v"] and m["u"] == u and m["Z"].lower() in nama, "pernyataan janggal")
        x, (dia, lain) = n(m, "x"), nama[m["Z"].lower()]
        return x % dia == 0 and x % lain != 0, (x, a, c)

    def berapa(m):
        jenis.append(" sisa ")
        pastikan(m["v"] == g["v"] and m["u"] == u, "kata berubah di tengah soal")
        kali = int(n(m, "t")) // kpk
        return n(m, "x") == kali, (n(m, "t"), Fraction(kpk))

    kunci = pernyataan(butir, (
        ("Setelah awal, keduanya <v:k> bersamaan lagi pertama kali pada <u:k> ke-<x:n>.", pertama),
        ("Pada <u:k> ke-<x:n> hanya <Z:frasa> yang <v:k>.", hanya),
        ("Dalam <t:n> <u:k> setelah awal, keduanya <v:k> bersamaan tepat <x:n> kali (<w:k> di awal "
         "tidak dihitung).", berapa),
    ))

    def akhir(i, teks):
        return jenis[i] in teks or (jenis[i] == " sisa " and "÷" in teks)

    return Kunci(kunci.benar, kunci.nilai, akhir=akhir)


BERKALA = ("<X:frasa> <v:k> setiap <a:n> <u:k> dan <Y:frasa> setiap <c:n> <u>. Keduanya <v> "
           "bersamaan pada awal hitungan. Tentukan benar atau salah setiap pernyataan.")


@aturan(FAKTOR, "bs", "Di <t:b>, " + BERKALA)
def berkala_tempat(g, butir):
    return _berkala(g, butir)


@aturan(FAKTOR, "bs", "Di SD <s:frasa>, " + BERKALA)
def berkala_sekolah(g, butir):
    return _berkala(g, butir)


@aturan(FAKTOR, "bs", BERKALA)
def berkala(g, butir):
    return _berkala(g, butir)
