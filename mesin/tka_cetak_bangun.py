"""Cetakan TKA kelas 6: bentuk datar serta keliling dan luas. Juga alat bersama untuk modul `_b` dan `_c`.

Tiap cetakan pilihan ganda punya satu daftar cara salah `(keterangan, nilai, hitungan)`: tiga dipakai sebagai pengecoh
(dipilih lewat `p["pilih"]`), seluruhnya menjadi `jebakan`. Bentuk "banyak"/"bs" memakai `opsi_klaim`.
"""
from __future__ import annotations

from fractions import Fraction
from itertools import combinations
from math import isqrt

import tka_cetak as C
import tka_gambar
import tka_gambar_bentuk as bentuk

MATERI_BENTUK = "Bentuk segitiga, segiempat, segi banyak"
MATERI_LUAS = "Keliling dan luas bangun datar"
NAMA = ("Rani", "Bima", "Sari", "Dito", "Wulan", "Agus", "Lestari", "Yoga", "Putri", "Fajar", "Nisa", "Galih")
MIN_POLA = 3


# ---------- alat bersama ----------

def bingkai(alt: str, isi: str, tinggi: int) -> str:
    return tka_gambar._bingkai(alt, isi, tinggi)


def pilih_tiga(rng, jumlah: int) -> tuple:
    return tuple(rng.sample(range(jumlah), 3))


def opsi_pg(benar, salah: tuple, indeks: tuple, tulis) -> tuple:
    """Jawaban benar ditambah tiga cara salah terpilih."""
    terpilih = tuple(salah[i] for i in indeks)
    C.syarat(all(not isinstance(n, (int, Fraction)) or n > 0 for _, n, _ in terpilih), "pilihan tidak positif")
    return (C.Pilihan(tulis(benar), benar, benar=True),) + tuple(
        C.Pilihan(tulis(nilai), nilai, keliru=(ket, hitungan)) for ket, nilai, hitungan in terpilih)


def jebakan_pg(salah: tuple) -> tuple:
    return tuple((ket, nilai) for ket, nilai, _ in salah)


def opsi_klaim(butir: tuple) -> tuple:
    """`butir` = (teks, benar, salah langkah, hitungan) per pilihan atau pernyataan."""
    return tuple(C.Pilihan(teks, teks, benar=benar, keliru=() if benar else keliru, cara=cara)
                 for teks, benar, keliru, cara in butir)


def syarat_pola(jebakan: tuple) -> None:
    C.syarat(len({jawaban for _, jawaban in jebakan}) >= MIN_POLA, "pola jawaban keliru terlalu sedikit")


def jebakan_klaim(klaim: tuple, benar: tuple, metode: tuple) -> tuple:
    """`metode` = (nama, {indeks: nilai menurut cara salah}); jawaban anak = klaim cocok dengan nilainya."""
    return tuple((nama, tuple(k == ubah.get(i, benar[i]) for i, k in enumerate(klaim))) for nama, ubah in metode)


def klaim_dari(nilai: tuple, pilih: tuple) -> tuple:
    """`nilai` = per pernyataan (benar, ((cara salah, nilai, hitungan), ...)); `pilih` 0 = klaim benar."""
    C.syarat(all(benar != x[1] for benar, salah in nilai for x in salah), "cara salah sama dengan nilai benar")
    return tuple(benar if k == 0 else salah[k - 1][1] for (benar, salah), k in zip(nilai, pilih))


def butir_klaim(nilai: tuple, pilih: tuple, pola: tuple, cara: tuple) -> tuple:
    """Bahan `opsi_klaim` untuk pernyataan berangka; klaim salah memakai keterangan cara salahnya."""
    klaim = klaim_dari(nilai, pilih)
    isian = tuple(x if isinstance(x, tuple) else C.angka(x) for x in klaim)
    return tuple((pola[i] % isian[i], k == 0,
                  () if k == 0 else (nilai[i][1][k - 1][0], nilai[i][1][k - 1][2]), cara[i])
                 for i, k in enumerate(pilih))


def jumlah_teks(angka: tuple) -> str:
    return " + ".join(C.angka(n) for n in angka)


# ---------- segi banyak dari stik ----------

_SEGI = (("segitiga", 3), ("persegi", 4), ("segi lima", 5), ("segi enam", 6))
_BATANG = ("stik es krim", "lidi", "potongan sedotan", "batang korek mainan")


def _stik_sampel(rng):
    return {"jenis": tuple(rng.sample(range(len(_SEGI)), 3)), "banyak": tuple(rng.sample(range(2, 10), 3)),
            "nama": rng.randrange(len(NAMA)), "batang": rng.randrange(len(_BATANG)), "pilih": pilih_tiga(rng, 7)}


def _stik_isi(p):
    sisi = tuple(_SEGI[i][1] for i in p["jenis"])
    return sisi, p["banyak"], sum(s * b for s, b in zip(sisi, p["banyak"]))


def _stik_salah(p):
    sisi, banyak, _ = _stik_isi(p)
    n, s = sum(banyak), sum(sisi)
    dua = sisi[0] * banyak[0] + sisi[1] * banyak[1]
    campur = tuple(x for pasang in zip(sisi, banyak) for x in pasang)
    return (("Hanya menghitung banyak bangun", n, "%s = %d" % (jumlah_teks(banyak), n)),
            ("Semua bangun dikira 4 sisi", 4 * n, "4 × %d = %d" % (n, 4 * n)),
            ("Semua bangun dikira 3 sisi", 3 * n, "3 × %d = %d" % (n, 3 * n)),
            ("Satu jenis bangun terlupa", dua,
             "%d × %d + %d × %d = %d" % (banyak[0], sisi[0], banyak[1], sisi[1], dua)),
            ("Semua sisi dikali semua bangun", s * n, "%d × %d = %d" % (s, n, s * n)),
            ("Sisi dan banyak bangun dijumlah", s + n, "%s = %d" % (jumlah_teks(campur), s + n)),
            ("Satu bangun saja tiap jenis", s, "%s = %d" % (jumlah_teks(sisi), s)))


def _stik_bangun(p):
    sisi, banyak, total = _stik_isi(p)
    nama, batang = NAMA[p["nama"]], _BATANG[p["batang"]]
    bagian = tuple("%d %s" % (b, _SEGI[i][0]) for i, b in zip(p["jenis"], banyak))
    langkah = tuple(("Sisi semua %s" % _SEGI[i][0], "%d × %d = %d" % (b, s, b * s))
                    for i, s, b in zip(p["jenis"], sisi, banyak))
    return C.Bahan(
        tanya="%s menyusun %s menjadi %s, %s, dan %s. Setiap sisi memakai satu %s, dan tidak ada sisi yang dipakai "
              "bersama. Berapa %s yang dipakai %s?" % ((nama, batang) + bagian + (batang, batang, nama)),
        pilihan=opsi_pg(total, _stik_salah(p), p["pilih"], lambda n: "%s %s" % (C.angka(n), batang)),
        langkah=langkah + (("Jumlahkan semuanya",
                            "%s = %d" % (jumlah_teks(tuple(s * b for s, b in zip(sisi, banyak))), total)),))


def _stik_hitung(p):
    return sum(1 for i, banyak in zip(p["jenis"], p["banyak"]) for _ in range(banyak) for _ in range(_SEGI[i][1]))


# ---------- sifat bangun datar ----------

# (keluarga, teks, benar, salah langkah, hitungan, anak mengira benar karena mirip)
_SIFAT = (
    ("kaki", "Segitiga dengan panjang sisi {a} cm, {a} cm, dan {c} cm adalah segitiga sama kaki.", True, (),
     "Dua sisi sama: {a} cm dan {a} cm", True),
    ("kaki", "Segitiga dengan panjang sisi {a} cm, {a} cm, dan {c} cm adalah segitiga sama sisi.", False,
     ("Dua sisi sama dikira cukup", "sisi ketiga {c} cm, bukan {a} cm"), "Sisi {c} cm tidak sama dengan {a} cm", True),
    ("sisi", "Segitiga yang ketiga sisinya {a} cm adalah segitiga sama sisi.", True, (),
     "Ketiga sisi sama: {a} cm", True),
    ("empat", "Setiap segiempat yang keempat sisinya {a} cm adalah persegi.", False,
     ("Sudut siku-siku tidak diperiksa", "belah ketupat juga bersisi {a} cm"), "Bisa juga belah ketupat", True),
    ("pp", "Persegi panjang berukuran {b} cm × {d} cm memiliki dua pasang sisi berhadapan yang sama panjang.", True, (),
     "{b} cm dengan {b} cm, {d} cm dengan {d} cm", True),
    ("pp", "Persegi panjang berukuran {b} cm × {d} cm memiliki empat sisi yang sama panjang.", False,
     ("Persegi panjang disamakan persegi", "sisinya {b} cm dan {d} cm"), "{b} cm tidak sama dengan {d} cm", True),
    ("sudut", "Bangun datar segi {n} memiliki {n} titik sudut.", True, (), "Titik sudut sebanyak sisi: {n}", True),
    ("sudut", "Bangun datar segi {n} memiliki {m} titik sudut.", False,
     ("Titik sudut dikira lebih dari sisi", "segi {n} punya {n} titik sudut"), "Titik sudutnya {n}, bukan {m}", False),
    ("trap", "Trapesium siku-siku memiliki sepasang sisi yang sejajar.", True, (), "Sepasang sisi sejajar", True),
    ("trap", "Trapesium siku-siku memiliki dua pasang sisi yang sejajar.", False,
     ("Trapesium disamakan jajar genjang", "hanya 1 pasang sisi sejajar"), "Hanya sepasang yang sejajar", True),
    ("jg", "Jajar genjang dengan sisi {b} cm dan {d} cm memiliki dua pasang sisi sejajar.", True, (),
     "Dua pasang sisi sejajar", True),
    ("siku", "Segitiga siku-siku memiliki tepat satu sudut siku-siku.", True, (), "Satu sudut 90°", True),
    ("siku", "Segitiga siku-siku memiliki dua sudut siku-siku.", False,
     ("Dua sisi tegak dikira dua sudut", "sudut siku-sikunya hanya 1"), "Hanya satu sudut 90°", True),
    ("ketupat", "Setiap belah ketupat memiliki empat sudut siku-siku.", False,
     ("Belah ketupat disamakan persegi", "sudutnya boleh bukan 90°"), "Sudutnya tidak harus 90°", True),
    ("ketupat", "Belah ketupat dengan panjang sisi {a} cm memiliki keliling {k} cm.", True, (),
     "4 × {a} = {k} cm", True),
)
_BANYAK_SIFAT = 3


def _sifat_sampel(rng):
    indeks = tuple(rng.sample(range(len(_SIFAT)), _BANYAK_SIFAT))
    C.syarat(len({_SIFAT[i][0] for i in indeks}) == _BANYAK_SIFAT, "dua pernyataan sekeluarga")
    a, b, d = rng.randrange(5, 13), rng.randrange(8, 16), rng.randrange(4, 8)
    c = rng.choice(tuple(x for x in range(3, 2 * a) if x != a))
    return {"indeks": indeks, "a": a, "b": b, "c": c, "d": d, "n": rng.randrange(5, 9)}


def _sifat_teks(p, pola: str) -> str:
    return pola.format(a=p["a"], b=p["b"], c=p["c"], d=p["d"], n=p["n"], m=p["n"] + 1, k=4 * p["a"])


def _sifat_jebakan(p):
    butir = tuple(_SIFAT[i] for i in p["indeks"])
    return (("Semua pernyataan dianggap benar", tuple(True for _ in butir)),
            ("Semua pernyataan dianggap salah", tuple(False for _ in butir)),
            ("Bangun yang mirip dianggap sama", tuple(x[5] for x in butir)),
            ("Sifat khusus dianggap keliru", tuple(not x[2] for x in butir)))


def _sifat_bangun(p):
    syarat_pola(_sifat_jebakan(p))
    butir = tuple((_sifat_teks(p, teks), benar, tuple(_sifat_teks(p, k) for k in keliru), _sifat_teks(p, cara))
                  for _, teks, benar, keliru, cara, _ in (_SIFAT[i] for i in p["indeks"]))
    return C.Bahan(tanya="Tentukan benar atau salah untuk setiap pernyataan tentang bangun datar berikut.",
                   pilihan=opsi_klaim(butir))


# titik sudut contoh bangun, untuk memeriksa sifat lewat koordinat
_BELAH_KETUPAT = ((0, 0), (5, 0), (8, 4), (3, 4))
_TRAPESIUM_SIKU = ((0, 0), (4, 0), (2, 2), (0, 2))
_SEGITIGA_SIKU = ((0, 0), (3, 0), (0, 4))


def _rusuk(titik: tuple) -> tuple:
    return tuple((x2 - x1, y2 - y1) for (x1, y1), (x2, y2) in zip(titik, titik[1:] + titik[:1]))


def _banyak_sejajar(titik: tuple) -> int:
    return sum(1 for (a, b), (c, d) in combinations(_rusuk(titik), 2) if a * d == b * c)


def _banyak_siku(titik: tuple) -> int:
    sisi = _rusuk(titik)
    return sum(1 for (a, b), (c, d) in zip(sisi, sisi[1:] + sisi[:1]) if a * c + b * d == 0)


def _sifat_fakta(p) -> tuple:
    """Kebenaran semua pernyataan, urut seperti `_SIFAT`, dari panjang sisi dan titik sudut contoh bangunnya."""
    a, b, c, d, n = p["a"], p["b"], p["c"], p["d"], p["n"]
    pp = tuple(x * x + y * y for x, y in _rusuk(((0, 0), (b, 0), (b, d), (0, d))))
    jajar = ((0, 0), (b, 0), (b + 1, d), (1, d))
    titik = len({(x, x * x) for x in range(n)})
    keliling = Fraction(sum(isqrt(x * x + y * y) for x, y in _rusuk(_BELAH_KETUPAT)) * a, 5)
    return (len({a, a, c}) <= 2, len({a, a, c}) == 1, len({a, a, a}) == 1, _banyak_siku(_BELAH_KETUPAT) == 4,
            pp[0] == pp[2] and pp[1] == pp[3], len(set(pp)) == 1, titik == n, titik == n + 1,
            _banyak_sejajar(_TRAPESIUM_SIKU) == 1, _banyak_sejajar(_TRAPESIUM_SIKU) == 2, _banyak_sejajar(jajar) == 2,
            _banyak_siku(_SEGITIGA_SIKU) == 1, _banyak_siku(_SEGITIGA_SIKU) == 2,
            _banyak_siku(_BELAH_KETUPAT) == 4, keliling == 4 * a)


def _sifat_hitung(p):
    fakta = _sifat_fakta(p)
    return tuple(fakta[i] for i in p["indeks"])


# ---------- satu kawat, beberapa bangun ----------

# jenis -> (nama, banyak sisi); None = persegi panjang
_KAWAT_JENIS = (("Segitiga sama sisi", 3), ("Persegi", 4), ("Segi lima beraturan", 5), ("Segi enam beraturan", 6),
                ("Persegi panjang", None))
_KAWAT_PANJANG = (24, 36, 48, 60, 72, 84, 96, 120)
_KAWAT_BENDA = ("kawat", "pita", "tali rafia", "benang wol")
_PANJANG = 4


def _sisi_kawat(jenis: int, a: int, b: int) -> tuple:
    banyak = _KAWAT_JENIS[jenis][1]
    return (a, b, a, b) if banyak is None else (a,) * banyak


def _nilai_kawat(cara: str, jenis: int, a: int, b: int) -> int:
    """Panjang yang didapat anak dengan cara tertentu; "benar" = keliling."""
    banyak = _KAWAT_JENIS[jenis][1]
    if cara == "luas" and jenis in (1, _PANJANG):
        return a * (a if jenis == 1 else b)
    if cara == "dua_sisi" and jenis in (1, _PANJANG):
        return a + (a if jenis == 1 else b)
    if cara == "kurang_satu":
        return sum(_sisi_kawat(jenis, a, b)[:-1])
    if cara == "empat" and banyak is not None:
        return 4 * a
    return sum(_sisi_kawat(jenis, a, b))


def _ukuran_benar(rng, jenis: int, total: int) -> tuple:
    banyak = _KAWAT_JENIS[jenis][1]
    if banyak is None:
        a = rng.randrange(total // 4 + 1, total // 2 - 2)
        return jenis, a, total // 2 - a, "benar"
    C.syarat(total % banyak == 0, "panjang tidak habis dibagi")
    return jenis, total // banyak, 0, "benar"


def _akar(total: int) -> int:
    return next((s for s in range(1, total + 1) if s * s == total), 0)


def _ukuran_salah(rng, jenis: int, total: int) -> tuple:
    """Ukuran yang "pas" hanya menurut satu cara salah."""
    banyak = _KAWAT_JENIS[jenis][1]
    if jenis == _PANJANG:
        if rng.random() < 0.5:
            a = rng.randrange(total // 2 + 1, total - 5)
            return jenis, a, total - a, "dua_sisi"
        faktor = tuple(x for x in range(3, 13) if total % x == 0 and total // x > x)
        C.syarat(bool(faktor), "luas tidak bisa dibentuk")
        a = rng.choice(faktor)
        return jenis, total // a, a, "luas"
    cara = rng.choice(("luas", "dua_sisi") if jenis == 1 else ("kurang_satu", "empat"))
    pembagi = {"luas": 0, "dua_sisi": 2, "kurang_satu": banyak - 1, "empat": 4}[cara]
    if pembagi == 0:
        C.syarat(_akar(total) > 0, "bukan bilangan kuadrat")
        return jenis, _akar(total), 0, cara
    C.syarat(total % pembagi == 0 and pembagi != banyak, "cara salah tidak berlaku")
    return jenis, total // pembagi, 0, cara


def _kawat_sampel(rng):
    total = rng.choice(_KAWAT_PANJANG)
    jenis = rng.sample(range(len(_KAWAT_JENIS)), 4)
    benar = rng.choice((2, 2, 3))
    opsi = tuple(_ukuran_benar(rng, j, total) if i < benar else _ukuran_salah(rng, j, total)
                 for i, j in enumerate(jenis))
    return {"total": total, "opsi": opsi, "nama": rng.randrange(len(NAMA)), "benda": rng.randrange(len(_KAWAT_BENDA))}


def _kawat_keliru(jenis: int, a: int, b: int, cara: str) -> tuple:
    nilai = _nilai_kawat(cara, jenis, a, b)
    if cara == "luas":
        return "Luas dipakai sebagai keliling", "%d × %d = %d" % (a, a if jenis == 1 else b, nilai)
    if cara == "dua_sisi":
        return "Hanya dua sisi dijumlah", "%d + %d = %d" % (a, a if jenis == 1 else b, nilai)
    if cara == "empat":
        return "Dikira bersisi 4", "4 × %d = %d" % (a, nilai)
    return "Satu sisi terlewat", "%d × %d = %d" % (_KAWAT_JENIS[jenis][1] - 1, a, nilai)


def _kawat_opsi(total: int, jenis: int, a: int, b: int, cara: str) -> tuple:
    nama, banyak = _KAWAT_JENIS[jenis]
    keliling = sum(_sisi_kawat(jenis, a, b))
    if banyak is None:
        teks = "%s berukuran %d cm × %d cm" % (nama, a, b)
        hitungan = "2 × (%d + %d) = %d cm" % (a, b, keliling)
    else:
        teks = "%s dengan panjang sisi %d cm" % (nama, a)
        hitungan = "%d × %d = %d cm" % (banyak, a, keliling)
    keliru = () if keliling == total else _kawat_keliru(jenis, a, b, cara)
    return teks, keliling == total, keliru, hitungan


def _kawat_jebakan(p):
    metode = (("Luas dipakai sebagai keliling", "luas"), ("Hanya dua sisi dijumlah", "dua_sisi"),
              ("Satu sisi terlewat", "kurang_satu"), ("Semua dikira bersisi 4", "empat"))
    return tuple((nama, tuple(_nilai_kawat(cara, j, a, b) == p["total"] for j, a, b, _ in p["opsi"]))
                 for nama, cara in metode)


def _kawat_bangun(p):
    syarat_pola(_kawat_jebakan(p))
    nama, benda, total = NAMA[p["nama"]], _KAWAT_BENDA[p["benda"]], p["total"]
    return C.Bahan(
        tanya="%s punya %s sepanjang %d cm. Seluruh %s itu akan dibentuk menjadi tepi satu bangun datar, tanpa sisa. "
              "Pilih semua bangun yang bisa dibuat." % (nama, benda, total, benda),
        pilihan=opsi_klaim(tuple(_kawat_opsi(total, *o) for o in p["opsi"])))


def _kawat_hitung(p):
    """Telusuri tepi bangun 1 cm demi 1 cm."""
    return tuple(sum(1 for panjang in _sisi_kawat(j, a, b) for _ in range(panjang)) == p["total"]
                 for j, a, b, _ in p["opsi"])


# ---------- luas bangun L ----------

_LAHAN = ("kebun", "taman", "halaman", "lahan parkir", "kolam ikan")
_RASIO_MAKS = Fraction(29, 20)  # lebar/tinggi; lebih besar dari ini gambar keluar bingkai
_TINGGI_GAMBAR_L = 210


def _l_sampel(rng):
    tinggi = rng.randrange(8, 15)
    lebar = rng.randrange(9, 19)
    C.syarat(Fraction(lebar, tinggi) <= _RASIO_MAKS, "gambar terlalu lebar")
    return {"w": lebar, "h": tinggi, "x": rng.randrange(4, lebar - 4), "y": rng.randrange(3, tinggi - 3),
            "lahan": rng.randrange(len(_LAHAN)), "pilih": pilih_tiga(rng, 8)}


def _l_salah(p):
    w, h, x, y = p["w"], p["h"], p["x"], p["y"]
    return (("Potongan tidak dikurangi", w * h, "%d × %d = %d" % (w, h, w * h)),
            ("Keliling yang dihitung", 2 * (w + h), "2 × (%d + %d) = %d" % (w, h, 2 * (w + h))),
            ("Kedua sisi potongan dikurangkan utuh", (w - x) * (h - y),
             "(%d − %d) × (%d − %d) = %d" % (w, x, h, y, (w - x) * (h - y))),
            ("Hanya bagian kiri dihitung", (w - x) * h, "(%d − %d) × %d = %d" % (w, x, h, (w - x) * h)),
            ("Hanya bagian bawah dihitung", w * (h - y), "%d × (%d − %d) = %d" % (w, h, y, w * (h - y))),
            ("Pojok terhitung dua kali", (w - x) * h + w * (h - y),
             "%d × %d + %d × %d = %d" % (w - x, h, w, h - y, (w - x) * h + w * (h - y))),
            ("Sisi potongan dijumlah, bukan dikali", w * h - x - y,
             "%d × %d − %d − %d = %d" % (w, h, x, y, w * h - x - y)),
            ("Luas potongan dianggap jawaban", x * y, "%d × %d = %d" % (x, y, x * y)))


def _l_bangun(p):
    w, h, x, y = p["w"], p["h"], p["x"], p["y"]
    lahan = _LAHAN[p["lahan"]]
    alt = ("Bangun berbentuk L. Sisi bawah %d m, sisi kiri %d m, dan potongan di pojok kanan atas selebar %d m "
           "serta setinggi %d m." % (w, h, x, y))
    return C.Bahan(
        tanya="Sebuah %s berbentuk seperti pada gambar. Semua sudutnya siku-siku. Garis putus-putus menunjukkan "
              "bagian yang tidak termasuk %s. Berapa luas %s itu?" % (lahan, lahan, lahan),
        pilihan=opsi_pg(w * h - x * y, _l_salah(p), p["pilih"], lambda n: "%s m²" % C.angka(n)),
        langkah=(("Luas persegi panjang penuh", "%d × %d = %d" % (w, h, w * h)),
                 ("Luas bagian terpotong", "%d × %d = %d" % (x, y, x * y)),
                 ("Kurangi bagian terpotong", "%d − %d = %d m²" % (w * h, x * y, w * h - x * y))),
        gambar=bingkai(alt, bentuk.bentuk_l(w, h, x, y, "m"), _TINGGI_GAMBAR_L), alt=alt)


def _l_hitung(p):
    """Cacah petak 1 m × 1 m; baris dihitung dari atas."""
    return sum(1 for kol in range(p["w"]) for baris in range(p["h"])
               if not (kol >= p["w"] - p["x"] and baris < p["y"]))


# ---------- biaya pagar ----------

_PEMILIK = ("Pak Darma", "Bu Ratna", "Pak Hendra", "Bu Wati", "Pak Made", "Bu Siti")
_PETAK = ("kebun sayur", "kandang ayam", "kolam lele", "kebun bunga", "petak tanaman obat")
_HARGA_METER = (2000, 2500, 3000, 4000, 5000, 6000, 7500)


def _pagar_sampel(rng):
    p = rng.randrange(8, 26)
    return {"p": p, "l": rng.randrange(4, p - 1), "k": rng.randrange(2, 4), "harga": rng.choice(_HARGA_METER),
            "pemilik": rng.randrange(len(_PEMILIK)), "petak": rng.randrange(len(_PETAK)), "pilih": pilih_tiga(rng, 6)}


def _pagar_salah(s):
    p, l, k, h = s["p"], s["l"], s["k"], s["harga"]
    rp = C.angka(h)
    return (("Hanya satu panjang dan satu lebar", (p + l) * k * h,
             "(%d + %d) × %d × %s = %s" % (p, l, k, rp, C.angka((p + l) * k * h))),
            ("Banyak putaran tidak dihitung", 2 * (p + l) * h,
             "2 × (%d + %d) × %s = %s" % (p, l, rp, C.angka(2 * (p + l) * h))),
            ("Luas dipakai, bukan keliling", p * l * k * h,
             "%d × %d × %d × %s = %s" % (p, l, k, rp, C.angka(p * l * k * h))),
            ("Putaran ditambahkan, bukan dikali", (2 * (p + l) + k) * h,
             "(%d + %d) × %s = %s" % (2 * (p + l), k, rp, C.angka((2 * (p + l) + k) * h))),
            ("Satu sisi lebar terlewat", (2 * p + l) * k * h,
             "%d × %d × %s = %s" % (2 * p + l, k, rp, C.angka((2 * p + l) * k * h))),
            ("Satu sisi panjang terlewat", (p + 2 * l) * k * h,
             "%d × %d × %s = %s" % (p + 2 * l, k, rp, C.angka((p + 2 * l) * k * h))))


def _pagar_bangun(s):
    p, l, k, h = s["p"], s["l"], s["k"], s["harga"]
    keliling, panjang = 2 * (p + l), 2 * (p + l) * k
    return C.Bahan(
        tanya="%s memagari %s berbentuk persegi panjang berukuran %d m × %d m. Kawat dipasang mengelilinginya "
              "sebanyak %d putaran. Harga kawat %s per meter. Berapa harga kawat yang diperlukan?"
              % (_PEMILIK[s["pemilik"]], _PETAK[s["petak"]], p, l, k, C.rupiah(h)),
        pilihan=opsi_pg(panjang * h, _pagar_salah(s), s["pilih"], C.rupiah),
        langkah=(("Keliling satu putaran", "2 × (%d + %d) = %d m" % (p, l, keliling)),
                 ("Panjang semua kawat", "%d × %d = %d m" % (keliling, k, panjang)),
                 ("Kalikan harga kawat", "%d × %s = %s" % (panjang, C.angka(h), C.angka(panjang * h)))))


def _pagar_hitung(s):
    """Beli kawat satu meter demi satu meter sambil berjalan mengelilingi petak."""
    return sum(s["harga"] for _ in range(s["k"]) for sisi in (s["p"], s["l"], s["p"], s["l"]) for _ in range(sisi))


# ---------- luas segitiga ----------

# (benda, rentang alas dalam cm, rentang tinggi dalam cm): ukurannya wajar untuk benda itu
_HIASAN = (("bendera kecil", range(8, 17), range(10, 23)), ("hiasan dinding", range(10, 25), range(10, 25)),
           ("layang hias", range(12, 25), range(12, 25)), ("penanda buku", range(3, 7), range(4, 11)),
           ("umbul-umbul mini", range(6, 13), range(10, 23)))


def _tiga_sampel(rng):
    nomor = rng.randrange(len(_HIASAN))
    _, alas, tinggi = _HIASAN[nomor]
    a, t = rng.choice(alas), rng.choice(tinggi)
    C.syarat(a * t % 2 == 0 and a != t, "luas tidak bulat atau alas sama dengan tinggi")
    return {"a": a, "t": t, "n": rng.randrange(3, 13), "nama": rng.randrange(len(NAMA)),
            "hiasan": nomor, "pilih": pilih_tiga(rng, 6)}


def _tiga_salah(p):
    a, t, n = p["a"], p["t"], p["n"]
    satu = a * t // 2
    seperempat = Fraction(n * a * t, 4)
    return (("Lupa dibagi dua", n * a * t, "%d × %d × %d = %s" % (n, a, t, C.angka(n * a * t))),
            ("Hanya satu segitiga dihitung", satu, "%d × %d ÷ 2 = %d" % (a, t, satu)),
            ("Alas dan tinggi dijumlah", n * (a + t), "%d × (%d + %d) = %d" % (n, a, t, n * (a + t))),
            ("Dibagi dua sebanyak dua kali", seperempat,
             "%d × %d × %d ÷ 4 = %s" % (n, a, t, C.angka(seperempat))),
            ("Satu saja dan lupa dibagi dua", a * t, "%d × %d = %d" % (a, t, a * t)),
            ("Banyak benda hanya ditambahkan", satu + n, "%d + %d = %d" % (satu, n, satu + n)))


def _tiga_bangun(p):
    a, t, n = p["a"], p["t"], p["n"]
    nama, hiasan, satu = NAMA[p["nama"]], _HIASAN[p["hiasan"]][0], a * t // 2
    return C.Bahan(
        tanya="%s membuat %d %s dari karton. Setiap %s berbentuk segitiga dengan alas %d cm dan tinggi %d cm. "
              "Berapa luas seluruh %s itu?" % (nama, n, hiasan, hiasan, a, t, hiasan),
        pilihan=opsi_pg(n * satu, _tiga_salah(p), p["pilih"], lambda x: "%s cm²" % C.angka(x)),
        langkah=(("Luas satu segitiga", "%d × %d ÷ 2 = %d" % (a, t, satu)),
                 ("Kalikan banyak segitiga", "%d × %d = %s cm²" % (n, satu, C.angka(n * satu)))))


def _tiga_hitung(p):
    """Teorema Pick pada kertas berpetak: titik dalam + setengah titik tepi − 1, lalu dikali banyak benda."""
    a, t = p["a"], p["t"]
    dalam = sum(1 for x in range(1, a) for y in range(1, t) if x * t + y * a < a * t)
    miring = sum(1 for x in range(1, a) if x * t % a == 0)
    tepi = (a + 1) + t + miring
    return p["n"] * (dalam + Fraction(tepi, 2) - 1)


# ---------- ubin teras ----------

_RUANG = ("teras rumah", "ruang baca", "aula kecil", "pos ronda", "ruang UKS")
_SISI_UBIN = (25, 50)


def _ubin_nilai(p, l, s) -> tuple:
    """Per pernyataan: (nilai benar, ((cara salah, nilai, hitungan), ...))."""
    per_p, per_l = 100 * p // s, 100 * l // s
    return ((p * l, (("Keliling dikira luas", 2 * (p + l), "2 × (%d + %d) = %d" % (p, l, 2 * (p + l))),
                     ("Panjang dan lebar dijumlah", p + l, "%d + %d = %d" % (p, l, p + l)))),
            (2 * (p + l), (("Luas dikira keliling", p * l, "%d × %d = %d" % (p, l, p * l)),
                           ("Hanya dua sisi dijumlah", p + l, "%d + %d = %d" % (p, l, p + l)))),
            (per_p * per_l, (("Luas dibagi sisi ubin", p * l * 100 // s,
                              "%d × 100 ÷ %d = %d" % (p * l, s, p * l * 100 // s)),
                             ("Hanya ubin di dua tepi", per_p + per_l,
                              "%d + %d = %d" % (per_p, per_l, per_p + per_l)))))


def _ubin_sampel(rng):
    p = rng.randrange(3, 10)
    return {"p": p, "l": rng.randrange(2, p), "s": rng.choice(_SISI_UBIN), "ruang": rng.randrange(len(_RUANG)),
            "klaim": tuple(rng.choice((0, 0, 1, 2)) for _ in range(3))}


def _ubin_jebakan(p):
    nilai = _ubin_nilai(p["p"], p["l"], p["s"])
    benar = tuple(b for b, _ in nilai)
    luas, keliling, ubin = (tuple(x[1] for x in salah) for _, salah in nilai)
    metode = (("Luas dan keliling tertukar", {0: luas[0], 1: keliling[0]}),
              ("Panjang dan lebar hanya dijumlah", {0: luas[1], 1: keliling[1]}),
              ("Luas dibagi sisi ubin", {2: ubin[0]}),
              ("Hanya ubin di dua tepi", {2: ubin[1]}))
    return jebakan_klaim(klaim_dari(nilai, p["klaim"]), benar, metode)


def _ubin_bangun(p):
    panjang, lebar, s = p["p"], p["l"], p["s"]
    syarat_pola(_ubin_jebakan(p))
    nilai = _ubin_nilai(panjang, lebar, s)
    pola = ("Luas lantai itu %s m².", "Keliling lantai itu %s m.", "Lantai itu memerlukan tepat %s ubin.")
    cara = ("%d × %d = %d m²" % (panjang, lebar, nilai[0][0]),
            "2 × (%d + %d) = %d m" % (panjang, lebar, nilai[1][0]),
            "%d × %d = %s ubin" % (100 * panjang // s, 100 * lebar // s, C.angka(nilai[2][0])))
    return C.Bahan(
        tanya="Lantai %s berbentuk persegi panjang berukuran %d m × %d m. Lantai itu ditutup penuh dengan ubin "
              "persegi bersisi %d cm. Tentukan benar atau salah untuk setiap pernyataan."
              % (_RUANG[p["ruang"]], panjang, lebar, s),
        pilihan=opsi_klaim(butir_klaim(nilai, p["klaim"], pola, cara)))


def _ubin_hitung(p):
    """Cacah petak 1 m, tepi luar petak, dan posisi ubin dalam sentimeter."""
    petak = {(x, y) for x in range(p["p"]) for y in range(p["l"])}
    tepi = sum(1 for x, y in petak for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + dx, y + dy) not in petak)
    ubin = sum(1 for _ in range(0, 100 * p["p"], p["s"]) for _ in range(0, 100 * p["l"], p["s"]))
    klaim = klaim_dari(_ubin_nilai(p["p"], p["l"], p["s"]), p["klaim"])
    return tuple(k == v for k, v in zip(klaim, (len(petak), tepi, ubin)))


CETAKAN = (
    C.Cetakan("tka_stik_segi_banyak", MATERI_BENTUK, "pg", _stik_sampel, _stik_bangun, _stik_hitung,
              lambda p: jebakan_pg(_stik_salah(p))),
    C.Cetakan("tka_sifat_bangun_datar", MATERI_BENTUK, "bs", _sifat_sampel, _sifat_bangun, _sifat_hitung,
              _sifat_jebakan),
    C.Cetakan("tka_kawat_segi_banyak", MATERI_BENTUK, "banyak", _kawat_sampel, _kawat_bangun, _kawat_hitung,
              _kawat_jebakan),
    C.Cetakan("tka_luas_bentuk_l", MATERI_LUAS, "pg", _l_sampel, _l_bangun, _l_hitung,
              lambda p: jebakan_pg(_l_salah(p))),
    C.Cetakan("tka_biaya_pagar", MATERI_LUAS, "pg", _pagar_sampel, _pagar_bangun, _pagar_hitung,
              lambda p: jebakan_pg(_pagar_salah(p))),
    C.Cetakan("tka_luas_hiasan_segitiga", MATERI_LUAS, "pg", _tiga_sampel, _tiga_bangun, _tiga_hitung,
              lambda p: jebakan_pg(_tiga_salah(p))),
    C.Cetakan("tka_ubin_lantai", MATERI_LUAS, "bs", _ubin_sampel, _ubin_bangun, _ubin_hitung, _ubin_jebakan),
)
