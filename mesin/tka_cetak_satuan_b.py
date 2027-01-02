"""Cetakan soal TKA kelompok Satuan: volume dan berat (pembantu bersama ada di `tka_cetak_satuan`)."""
from __future__ import annotations

from fractions import Fraction

import tka_cetak as C
import tka_gambar
import tka_gambar_bentuk as bentuk
from tka_cetak_satuan import (DASAR, NAMA, Slot, cetakan_konversi, dengan_satuan, klaim_dari, opsi_pg, pernyataan,
                              pilih_mode, pola_jebakan)

MATERI_VOLUME = "Volume benda dengan satuan baku"
MATERI_SATUAN_VOLUME = "Hubungan satuan volume (ml sampai kl)"
MATERI_BERAT = "Berat benda dengan satuan baku"
MATERI_SATUAN_BERAT = "Hubungan satuan berat (mg sampai kg)"


def _sisi_bagi(x: int, y: int) -> str:
    """"pembagi = hasil sisa r", bagian hitungan setelah tanda bagi."""
    sisa = " sisa %s" % C.angka(x % y) if x % y else ""
    return "%s = %s%s" % (C.angka(y), C.angka(x // y), sisa)


def _bagi(x: int, y: int) -> str:
    return "%s ÷ %s" % (C.angka(x), _sisi_bagi(x, y))


# --- gelas ukur ---------------------------------------------------------------

_CAIRAN = ("air", "sirop", "susu", "jus jambu", "es teh")
_WADAH_SAJI = ("gelas", "cangkir", "mangkuk kecil")
_DASAR_GELAS, _PX_ML, _KIRI, _KANAN = 232, 0.4, 110, 210


def _y_ml(ml: int) -> float:
    return _DASAR_GELAS - ml * _PX_ML


def _gelas_ukur(volume: int, jarak: int) -> str:
    isi = [bentuk.teks((_KIRI + _KANAN) / 2, 18, "mL", 14),
           bentuk.kotak(_KIRI, _y_ml(volume), _KANAN - _KIRI, volume * _PX_ML, 0.24),
           bentuk.garis((_KIRI, 24), (_KIRI, _DASAR_GELAS)), bentuk.garis((_KANAN, 24), (_KANAN, _DASAR_GELAS)),
           bentuk.garis((_KIRI, _DASAR_GELAS), (_KANAN, _DASAR_GELAS))]
    for ml in range(0, 501, jarak):
        panjang = 30 if ml % 100 == 0 else 16
        isi.append(bentuk.garis((_KIRI, _y_ml(ml)), (_KIRI + panjang, _y_ml(ml))))
        if ml % 100 == 0:
            isi.append(bentuk.teks(_KIRI - 8, _y_ml(ml) + 5, ml, 14, "end"))
    return "".join(isi)


def _sampel_gelas(rng):
    jarak = rng.choice((20, 25, 50))
    ratus, garis = rng.randrange(1, 5), rng.randrange(1, 100 // jarak)
    n = rng.randrange(2, 6)
    C.syarat((ratus * 100 + garis * jarak) % n == 0, "air tidak terbagi rata")
    return {"jarak": jarak, "ratus": ratus, "garis": garis, "n": n, "cairan": rng.randrange(len(_CAIRAN)),
            "wadah": rng.randrange(len(_WADAH_SAJI)), "nama": rng.randrange(len(NAMA))}


def _salah_gelas(p, volume: int) -> tuple:
    ratus, garis, n = p["ratus"] * 100, p["garis"], p["n"]
    sepuluh = Fraction(ratus + garis * 10, n)
    bulat = Fraction(ratus, n)
    C.syarat(sepuluh.denominator == 1 and bulat.denominator == 1, "pilihan salah tidak bulat")
    return ((int(sepuluh), "Tiap garis kecil dianggap 10 mL",
             "(%d + %d × 10) ÷ %d = %d" % (ratus, garis, n, sepuluh)),
            (int(bulat), "Garis kecil tidak ikut dibaca", "%d ÷ %d = %d" % (ratus, n, bulat)),
            (volume, "Belum dibagi sama banyak", "%d + %d × %d = %d" % (ratus, garis, p["jarak"], volume)))


def _bangun_gelas(p):
    jarak, ratus, garis, n = p["jarak"], p["ratus"] * 100, p["garis"], p["n"]
    volume = ratus + garis * jarak
    cairan, wadah = _CAIRAN[p["cairan"]], _WADAH_SAJI[p["wadah"]]
    alt = ("Gelas ukur 0 sampai 500 mL. Tiap 100 mL dibagi %d bagian sama. Permukaan cairan %d garis di atas "
           "angka %d." % (100 // jarak, garis, ratus))
    return C.Bahan(
        tanya="%s menakar %s dengan gelas ukur seperti pada gambar. Semua %s itu dituang sama banyak ke %d %s. "
              "Berapa mililiter %s di tiap %s?" % (NAMA[p["nama"]], cairan, cairan, n, wadah, cairan, wadah),
        pilihan=opsi_pg(dengan_satuan("mL"), volume // n, _salah_gelas(p, volume)),
        langkah=(("Nilai satu garis", "100 ÷ %d = %d mL" % (100 // jarak, jarak)),
                 ("Baca permukaan cairan", "%d + %d × %d = %d mL" % (ratus, garis, jarak, volume)),
                 ("Bagi sama banyak", "%d ÷ %d = %d mL" % (volume, n, volume // n))),
        gambar=tka_gambar._bingkai(alt, _gelas_ukur(volume, jarak), 244), alt=alt)


def _hitung_gelas(p):
    volume = p["ratus"] * 100
    for _ in range(p["garis"]):
        volume += p["jarak"]
    return next(isi for isi in range(volume + 1) if sum(isi for _ in range(p["n"])) == volume)


def _jebakan_gelas(p):
    ratus, garis, n = p["ratus"] * 100, p["garis"], p["n"]
    volume = ratus + garis * p["jarak"]
    return (("garis 10 mL", Fraction(ratus + garis * 10, n)), ("garis diabaikan", Fraction(ratus, n)),
            ("belum dibagi", volume), ("dikurangi", volume - n), ("garis 1 mL", Fraction(ratus + garis, n)))


# --- menuang berulang ---------------------------------------------------------

_TAKARAN = (("gelas", 250), ("gayung", 500), ("botol", 750))
_PENAMPUNG = (("ember", (6, 8, 9, 10, 12)), ("jerigen", (5, 6, 9, 10)), ("panci besar", (6, 8, 9)),
              ("akuarium kecil", (12, 15, 18)))
_CARA_TUANG = ("koma", "sekali", "arah")


def _tabel_tuang(muat: int, n: int, v: int) -> dict:
    """(isi sekarang dalam L, kekurangan dalam L, tuangan lagi) menurut tiap cara."""
    liter, satu = Fraction(n * v, 1000), Fraction(v, 1000)
    geser = Fraction(n * v, 10000)  # koma bergeser satu tempat
    return {"benar": (liter, muat - liter, Fraction(muat * 1000 - n * v, v)),
            "koma": (geser, muat - geser, Fraction(muat * 10000 - n * v, v)),
            "sekali": (satu, muat - satu, Fraction(muat * 1000 - v, v)),
            "arah": (liter, muat + liter, Fraction(muat * 1000, v))}


def _sampel_tuang(rng):
    alat, wadah = rng.randrange(len(_TAKARAN)), rng.randrange(len(_PENAMPUNG))
    v, muat, n = _TAKARAN[alat][1], rng.choice(_PENAMPUNG[wadah][1]), rng.randrange(3, 13)
    C.syarat(muat * 1000 % v == 0 and n * v < muat * 1000, "takaran tidak pas")
    mode = pilih_mode(rng, (("koma", "sekali"), ("koma", "sekali"), ("sekali", "arah")), "bs")
    klaim = klaim_dari(_tabel_tuang(muat, n, v), mode)
    C.syarat(Fraction(klaim[2]).denominator == 1, "banyak tuangan harus bulat")
    return {"alat": alat, "wadah": wadah, "muat": muat, "n": n, "mode": mode, "klaim": klaim,
            "nama": rng.randrange(len(NAMA))}


def _keliru_tuang(p, i: int) -> tuple:
    muat, n, v, t = p["muat"], p["n"], _TAKARAN[p["alat"]][1], C.angka
    hasil = t(p["klaim"][i])
    daftar = {
        (0, "koma"): ("1 L dianggap 10.000 mL", "%d × %d ÷ 10.000 = %s" % (n, v, hasil)),
        (0, "sekali"): ("Lupa dikali banyak tuangan", "%d ÷ 1.000 = %s" % (v, hasil)),
        (1, "sekali"): ("Hanya satu tuangan dikurangkan", "%d − %s = %s" % (muat, t(Fraction(v, 1000)), hasil)),
        (1, "koma"): ("1 L dianggap 10.000 mL", "%d − %s = %s" % (muat, t(Fraction(n * v, 10000)), hasil)),
        (2, "sekali"): ("Baru satu tuangan yang dihitung", "(%s − %d) ÷ %d = %s" % (t(muat * 1000), v, v, hasil)),
        (2, "arah"): ("Air yang sudah ada diabaikan", "%s ÷ %d = %s" % (t(muat * 1000), v, hasil))}
    return daftar.get((i, p["mode"][i]), ())


def _bangun_tuang(p):
    (alat, v), wadah = _TAKARAN[p["alat"]], _PENAMPUNG[p["wadah"]][0]
    muat, n, nama, t = p["muat"], p["n"], NAMA[p["nama"]], C.angka
    benar = _tabel_tuang(muat, n, v)["benar"]
    teks = ("Air di dalam %s sekarang %s L." % (wadah, t(p["klaim"][0])),
            "Agar penuh, %s itu masih perlu diisi %s L lagi." % (wadah, t(p["klaim"][1])),
            "Agar penuh, %s masih harus menuang tepat %s kali lagi dengan %s yang sama."
            % (nama, t(p["klaim"][2]), alat))
    cara = ("%d × %d ÷ 1.000 = %s L" % (n, v, t(benar[0])), "%d − %s = %s L" % (muat, t(benar[0]), t(benar[1])),
            "(%s − %s) ÷ %d = %s" % (t(muat * 1000), t(n * v), v, t(benar[2])))
    return C.Bahan(
        tanya="Sebuah %s kosong bisa memuat %d L air. %s menuang air ke dalamnya %d kali dengan %s berisi %d mL, "
              "tanpa tumpah. Tentukan benar atau salah untuk setiap pernyataan." % (wadah, muat, nama, n, alat, v),
        pilihan=tuple(pernyataan(teks[i], (i, p["klaim"][i]), p["mode"][i], _keliru_tuang(p, i), cara[i])
                      for i in range(3)))


def _hitung_tuang(p):
    v, penuh = _TAKARAN[p["alat"]][1], p["muat"] * DASAR["L"]
    isi = sum(v for _ in range(p["n"]))
    lagi = len(range(isi, penuh, v))
    satu, dua, tiga = p["klaim"]
    return (satu * DASAR["L"] == isi, dua * DASAR["L"] + isi == penuh, tiga == lagi)


def _jebakan_tuang(p):
    return pola_jebakan(_tabel_tuang(p["muat"], p["n"], _TAKARAN[p["alat"]][1]), p["klaim"], _CARA_TUANG)


# --- mengisi botol ------------------------------------------------------------

_MINUMAN = ("es teh", "jus jambu", "sirop", "susu kedelai", "wedang jahe", "es kelapa")


def _sampel_botol(rng):
    a, b = rng.randrange(2, 6), rng.choice((100, 200, 250, 300, 400, 500, 600, 700, 750, 800, 900))
    v = rng.choice((200, 250, 300, 350, 600))
    C.syarat((a * 1000 + b) % v != 0, "harus ada sisa")
    return {"a": a, "b": b, "v": v, "minum": rng.randrange(len(_MINUMAN)), "nama": rng.randrange(len(NAMA))}


def _bangun_botol(p):
    a, b, v = p["a"], p["b"], p["v"]
    minum, total = _MINUMAN[p["minum"]], a * 1000 + b
    jawab = total // v
    salah = (
        (jawab + 1, "Botol yang tidak penuh ikut dihitung", "%d + 1 = %d" % (jawab, jawab + 1)),
        (a * 1000 // v, "Mililiternya tidak ikut dihitung", _bagi(a * 1000, v)),
        ((a * 100 + b) // v, "1 L dianggap 100 mL", "(%d × 100 + %d) ÷ %s" % (a, b, _sisi_bagi(a * 100 + b, v))))
    return C.Bahan(
        tanya="%s membuat %s sebanyak %d L %d mL. Minuman itu dituang ke botol-botol berisi %d mL sampai penuh. "
              "Paling banyak berapa botol yang terisi penuh?" % (NAMA[p["nama"]], minum, a, b, v),
        pilihan=opsi_pg(dengan_satuan("botol"), jawab, salah),
        langkah=(("Ubah ke mililiter", "%d × 1.000 + %d = %s mL" % (a, b, C.angka(total))),
                 ("Bagi isi satu botol", _bagi(total, v)),
                 ("Ambil botol yang penuh", "%d botol" % jawab)))


def _hitung_botol(p):
    sisa, penuh = p["a"] * DASAR["L"] + p["b"], 0
    while sisa >= p["v"]:
        sisa -= p["v"]
        penuh += 1
    return penuh


def _jebakan_botol(p):
    a, b, v = p["a"], p["b"], p["v"]
    total = a * 1000 + b
    return (("sisa dihitung", total // v + 1), ("tanpa mL", a * 1000 // v), ("pengali 100", (a * 100 + b) // v),
            ("sisa dijawab", total % v), ("dikurangi", total - v), ("kurang satu", total // v - 1))


# --- neraca -------------------------------------------------------------------

_BENDA_NERACA = (("kaleng susu", (300, 350, 400)), ("kotak sabun", (100, 150, 200)),
                 ("bungkus kopi", (100, 200, 250)), ("toples madu", (300, 400, 500)), ("bungkus teh", (50, 100, 150)))
_ANAK_TIMBANGAN = (1000, 500, 200, 100, 50)


def _susun_timbangan(total: int) -> tuple:
    hasil, sisa = (), total
    for berat in _ANAK_TIMBANGAN:
        banyak, sisa = divmod(sisa, berat)
        hasil += (berat,) * banyak
    return hasil


def _gambar_neraca(n: int, anak: tuple) -> str:
    kiri, kanan = 80 - (n * 26 - 4) / 2, 240 - (len(anak) * 49 - 1) / 2
    isi = [bentuk.kotak(kiri + i * 26, 66, 22, 34, 0.3) for i in range(n)]
    for i, berat in enumerate(anak):
        isi.append(bentuk.kotak(kanan + i * 49, 72, 48, 28, 0.08))
        isi.append(bentuk.teks(kanan + i * 49 + 24, 91, "%s g" % C.angka(berat), 13))
    isi += [bentuk.garis((10, 100), (150, 100)), bentuk.garis((170, 100), (310, 100)),
            bentuk.garis((80, 100), (80, 124)), bentuk.garis((240, 100), (240, 124)),
            bentuk.garis((80, 124), (240, 124)), bentuk.bidang([(160, 124), (142, 156), (178, 156)], 0.3)]
    return "".join(isi)


def _sampel_neraca(rng):
    benda = rng.randrange(len(_BENDA_NERACA))
    w = rng.choice(_BENDA_NERACA[benda][1])
    n, m = rng.randrange(2, 6), rng.randrange(2, 9)
    anak = _susun_timbangan(n * w)
    C.syarat(m != n and 2 <= len(anak) <= 3, "susunan neraca tidak cocok")
    return {"benda": benda, "n": n, "m": m, "anak": anak}


def _bangun_neraca(p):
    n, m, anak = p["n"], p["m"], p["anak"]
    benda, total = _BENDA_NERACA[p["benda"]][0], sum(p["anak"])
    w, t = total // n, C.angka
    jumlah = " + ".join(t(b) for b in anak)
    salah = (
        (total, "Menjawab berat seluruh isi piring", "%s = %s" % (jumlah, t(total))),
        (w, "Berhenti di berat satu benda", "%s ÷ %d = %s" % (t(total), n, t(w))),
        (total * m, "Lupa dibagi banyak benda di neraca", "%s × %d = %s" % (t(total), m, t(total * m))))
    alt = "Neraca seimbang. Piring kiri berisi %d %s yang sama. Piring kanan berisi anak timbangan %s." % (
        n, benda, ", ".join("%s g" % t(b) for b in anak))
    return C.Bahan(
        tanya="Neraca pada gambar seimbang. Semua %s sama beratnya. Berapa gram berat %d %s?" % (benda, m, benda),
        pilihan=opsi_pg(dengan_satuan("g"), m * w, salah),
        langkah=(("Jumlahkan anak timbangan", "%s = %s g" % (jumlah, t(total))),
                 ("Berat satu benda", "%s ÷ %d = %d g" % (t(total), n, w)),
                 ("Berat %d benda" % m, "%d × %d = %s g" % (w, m, t(m * w)))),
        gambar=tka_gambar._bingkai(alt, _gambar_neraca(n, anak), 164), alt=alt)


def _hitung_neraca(p):
    total = sum(p["anak"])
    satu = next(w for w in range(1, total + 1) if w * p["n"] == total)
    return sum(satu for _ in range(p["m"]))


def _jebakan_neraca(p):
    total, n, m = sum(p["anak"]), p["n"], p["m"]
    return (("seluruh isi", total), ("satu benda", Fraction(total, n)), ("lupa bagi", total * m),
            ("ditambah", Fraction(total, n) + m), ("selisih benda", total + m - n))


# --- isi tas ------------------------------------------------------------------

# (tempat, batas kg, barang berat: (nama, gram min, gram maks), barang ringan: (nama, gram min, gram maks))
_BAWAAN = (
    ("tas sekolah", (3, 4),
     (("buku pelajaran", 1000, 3500), ("buku dan alat tulis", 1000, 3500)),
     (("botol minum", 300, 900), ("bekal makan", 250, 700), ("kotak pensil", 200, 500), ("sepatu olahraga", 500, 900))),
    ("tas ransel", (4, 5, 6),
     (("perlengkapan kemah", 2000, 6500), ("perlengkapan pramuka", 1500, 6500)),
     (("botol minum besar", 600, 1300), ("jaket", 400, 900), ("sepatu", 500, 1000))),
    ("keranjang sepeda", (3, 4, 5),
     (("beras", 1000, 5500), ("jeruk", 1000, 4000), ("semangka", 2000, 5000)),
     (("telur", 500, 950), ("minyak goreng", 500, 950), ("gula pasir", 500, 1000))),
)
_LEBIH_MAKS = 500  # barang berat paling banyak sekian gram di atas batas
_CARA_TAS = ("tanpa_kedua", "tanpa_gram", "seratus")


def _berat_cara(a: int, b: int, c: int) -> dict:
    return {"benar": a * 1000 + b + c, "tanpa_kedua": a * 1000 + b, "tanpa_gram": a * 1000 + c,
            "seratus": a * 100 + b + c}


def _isi_tas(rng, tempat: int, batas: int, muat: bool) -> tuple:
    """(barang berat, barang ringan, kg, g, g) yang muat atau tidak muat, dengan berat wajar untuk bendanya."""
    _, _, berat, ringan = _BAWAAN[tempat]
    satu, dua = rng.randrange(len(berat)), rng.randrange(len(ringan))
    (_, awal, akhir), (_, sedikit, banyak) = berat[satu], ringan[dua]
    calon = tuple((g // 1000, g % 1000, c) for g in range(awal, min(akhir, batas * 1000 + _LEBIH_MAKS) + 1, 50)
                  for c in range(sedikit, banyak + 1, 50)
                  if g % 1000 and (g + c <= batas * 1000) == muat)
    C.syarat(bool(calon), "tidak ada berat yang cocok")
    return (satu, dua) + rng.choice(calon)


def _sampel_tas(rng):
    tempat = rng.randrange(len(_BAWAAN))
    batas = rng.choice(_BAWAAN[tempat][1])
    mode = pilih_mode(rng, (("berat",),) * 4, "banyak")
    return {"batas": batas, "isi": tuple(_isi_tas(rng, tempat, batas, m == "benar") for m in mode),
            "tempat": tempat, "nama": rng.randrange(len(NAMA))}


def _keliru_tas(a: int, b: int, c: int, batas: int) -> tuple:
    """Cara keliru pertama yang membuat isi terlalu berat ini tampak masih boleh."""
    cara, t, lim = _berat_cara(a, b, c), C.angka, batas * 1000
    if cara["tanpa_kedua"] <= lim:
        return "Berat barang kedua terlupa", "%d × 1.000 + %d = %s" % (a, b, t(cara["tanpa_kedua"]))
    if cara["tanpa_gram"] <= lim:
        return "Gram barang pertama terlupa", "%d × 1.000 + %s = %s" % (a, t(c), t(cara["tanpa_gram"]))
    return "1 kg dianggap 100 g", "%d × 100 + %d + %s = %s" % (a, b, t(c), t(cara["seratus"]))


def _pilihan_tas(isi: tuple, tempat: int, batas: int) -> C.Pilihan:
    satu, dua, a, b, c = isi
    berat, ringan = _BAWAAN[tempat][2], _BAWAAN[tempat][3]
    total, t = _berat_cara(a, b, c)["benar"], C.angka
    teks = "%s %d kg %d g dan %s %s g" % (berat[satu][0].capitalize(), a, b, ringan[dua][0], t(c))
    mode = "benar" if total <= batas * 1000 else "berat"
    keliru = () if mode == "benar" else _keliru_tas(a, b, c, batas)
    return pernyataan(teks, (satu, dua, a, b, c), mode, keliru, "%s + %s = %s g" % (t(a * 1000 + b), t(c), t(total)))


def _bangun_tas(p):
    batas, nama, tempat = p["batas"], NAMA[p["nama"]], _BAWAAN[p["tempat"]][0]
    return C.Bahan(
        tanya="Berat isi %s %s tidak boleh lebih dari %d kg. Pilih semua pasangan barang yang boleh dimasukkan."
              % (tempat, nama, batas),
        pilihan=tuple(_pilihan_tas(isi, p["tempat"], batas) for isi in p["isi"]))


def _hitung_tas(p):
    lim = p["batas"] * DASAR["kg"]
    return tuple(a * DASAR["kg"] + (b + c) * DASAR["g"] <= lim for _, _, a, b, c in p["isi"])


def _jebakan_tas(p):
    lim = p["batas"] * 1000
    return tuple((cara, tuple(_berat_cara(*isi[2:])[cara] <= lim for isi in p["isi"])) for cara in _CARA_TAS)


# --- butir vitamin ------------------------------------------------------------

def _sampel_vitamin(rng):
    mg, n = rng.choice((200, 250, 400, 500, 750)), rng.choice((20, 30, 40, 50, 60, 100))
    k = rng.randrange(2, 6)
    C.syarat(mg * n % 1000 == 0, "berat satu botol harus bulat dalam gram")
    return {"mg": mg, "n": n, "k": k, "nama": rng.randrange(len(NAMA))}


def _bangun_vitamin(p):
    mg, n, k, t = p["mg"], p["n"], p["k"], C.angka
    total = mg * n * k
    gram = total // 1000
    salah = (
        (total // 100, "1 g dianggap 100 mg", "%d × %d × %d ÷ 100 = %s" % (mg, n, k, t(total // 100))),
        (mg * n // 1000 + k, "Banyak botol ditambahkan, bukan dikali",
         "%d × %d ÷ 1.000 + %d = %s" % (mg, n, k, t(mg * n // 1000 + k))),
        (mg * n // 1000, "Hanya dihitung satu botol", "%d × %d ÷ 1.000 = %s" % (mg, n, t(mg * n // 1000))))
    return C.Bahan(
        tanya="%s, seorang dokter kecil, mendata lemari UKS. Ada %d botol vitamin, tiap botol berisi %d butir. "
              "Satu butir beratnya %d mg. Berapa gram berat seluruh butir vitamin itu?" % (NAMA[p["nama"]], k, n, mg),
        pilihan=opsi_pg(dengan_satuan("g"), gram, salah),
        langkah=(("Banyak seluruh butir", "%d × %d = %d butir" % (n, k, n * k)),
                 ("Berat dalam miligram", "%d × %d = %s mg" % (n * k, mg, t(total))),
                 ("Ubah ke gram", "%s ÷ 1.000 = %s g" % (t(total), t(gram)))))


def _hitung_vitamin(p):
    miligram = sum(p["mg"] for _ in range(p["n"] * p["k"]))
    return Fraction(miligram, DASAR["g"])


def _jebakan_vitamin(p):
    mg, n, k = p["mg"], p["n"], p["k"]
    return (("pengali 100", Fraction(mg * n * k, 100)), ("belum diubah", mg * n * k),
            ("satu botol", Fraction(mg * n, 1000)), ("pengali 10000", Fraction(mg * n * k, 10000)),
            ("tanpa butir", Fraction(mg * k, 1000)), ("botol ditambah", Fraction(mg * n, 1000) + k))


_SLOT_VOLUME = (
    Slot("gabung", "L", "mL", 1000, (100, 10000)), Slot("gabung", "kL", "L", 1000, (100, 10000)),
    Slot("balik", "L", "mL", 1000, (100, 10000)), Slot("tunggal", "kL", "L", 1000, (100, 10)))
_CERITA_VOLUME = (
    "Tentukan benar atau salah untuk setiap pernyataan tentang satuan volume.",
    "{nama} menulis catatan tentang satuan volume. Tentukan benar atau salah untuk setiap catatan.",
    "Periksa setiap pasangan ukuran volume. Tentukan benar atau salah.")
_SLOT_BERAT = (
    Slot("gabung", "kg", "g", 1000, (100, 10000)), Slot("gabung", "g", "mg", 1000, (100, 10000)),
    Slot("balik", "kg", "g", 1000, (100, 10000)), Slot("tunggal", "g", "mg", 1000, (100, 10)),
    Slot("balik", "g", "mg", 1000, (100, 10000)))
_CERITA_BERAT = (
    "Pilih semua pernyataan yang benar tentang satuan berat.",
    "{nama} menulis beberapa catatan tentang satuan berat. Pilih semua catatan yang benar.",
    "Pilih semua pasangan ukuran berat yang sama besar.")

CETAKAN = (
    C.Cetakan("tka_volume_gelas_ukur", MATERI_VOLUME, "pg", _sampel_gelas, _bangun_gelas, _hitung_gelas,
              _jebakan_gelas),
    C.Cetakan("tka_volume_tuang", MATERI_VOLUME, "bs", _sampel_tuang, _bangun_tuang, _hitung_tuang, _jebakan_tuang),
    C.Cetakan("tka_volume_botol", MATERI_SATUAN_VOLUME, "pg", _sampel_botol, _bangun_botol, _hitung_botol,
              _jebakan_botol),
    cetakan_konversi("tka_volume_konversi", MATERI_SATUAN_VOLUME, "bs", _SLOT_VOLUME, _CERITA_VOLUME),
    C.Cetakan("tka_berat_neraca", MATERI_BERAT, "pg", _sampel_neraca, _bangun_neraca, _hitung_neraca,
              _jebakan_neraca),
    C.Cetakan("tka_berat_isi_tas", MATERI_BERAT, "banyak", _sampel_tas, _bangun_tas, _hitung_tas, _jebakan_tas),
    C.Cetakan("tka_berat_vitamin", MATERI_SATUAN_BERAT, "pg", _sampel_vitamin, _bangun_vitamin, _hitung_vitamin,
              _jebakan_vitamin),
    cetakan_konversi("tka_berat_konversi", MATERI_SATUAN_BERAT, "banyak", _SLOT_BERAT, _CERITA_BERAT),
)
