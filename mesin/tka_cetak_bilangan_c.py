"""Cetakan soal TKA kelompok Bilangan (3): operasi bilangan cacah, serta kelipatan, faktor, KPK, dan FPB."""
from __future__ import annotations

import operator
from fractions import Fraction
from math import gcd
from types import MappingProxyType

import tka_cetak as C
from tka_cetak_bilangan import orang, panggilan, wajib_pola

CACAH = "Tambah, kurang, kali, bagi bilangan cacah"
KPK = "Kelipatan, faktor, KPK, dan FPB"


# --- pembagian bersisa: kendaraan paling sedikit ---------------------------------------------------

_KISAH_BUS = (
    ("SD Harapan Bangsa akan membawa {s} siswa dan {g} guru ke museum. Satu bus kecil memuat {k} "
     "penumpang. Berapa bus paling sedikit yang harus disewa?", "bus", (24, 28, 32)),
    ("Rombongan kelas {nama} terdiri atas {s} siswa dan {g} pendamping. Satu mobil sewaan memuat {k} penumpang. "
     "Berapa mobil paling sedikit yang diperlukan?", "mobil", (8, 10, 12)),
    ("Sebanyak {s} siswa dan {g} guru SD Tunas Bangsa akan menyeberang danau. Satu perahu memuat "
     "{k} penumpang. Berapa perahu paling sedikit yang diperlukan?", "perahu", (12, 14, 16, 18)),
)


def _sampel_bus(rng):
    kisah = rng.randrange(len(_KISAH_BUS))
    k = rng.choice(_KISAH_BUS[kisah][2])
    q, g, r = rng.randrange(3, 8), rng.randrange(3, 10), rng.randrange(2, 10)
    C.syarat(r <= g and r < k, "sisa penumpang harus hanya karena guru")
    return {"s": q * k + r - g, "g": g, "k": k, "kisah": kisah, **orang(rng)}


def _bangun_bus(p):
    s, g, k = p["s"], p["g"], p["k"]
    kisah, benda, _ = _KISAH_BUS[p["kisah"]]
    total = s + g
    q, r = divmod(total, k)
    salah = (
        (q, ("Sisa penumpang tidak diangkut", "(%d − %d) ÷ %d = %d" % (total, r, k, q))),
        (r, ("Yang ditulis malah sisanya", "%d − %d × %d = %d" % (total, q, k, r))),
        (q + r, ("Sisanya ditambahkan ke hasil bagi", "%d + %d = %d" % (q, r, q + r))),
    )
    return C.Bahan(
        tanya=kisah.format(s=s, g=g, k=k, **panggilan(p)),
        pilihan=(C.Pilihan("%d %s" % (q + 1, benda), q + 1, benar=True),)
        + tuple(C.Pilihan("%d %s" % (v, benda), v, keliru=kl) for v, kl in salah),
        langkah=(("Jumlahkan semua penumpang", "%d + %d = %d" % (s, g, total)),
                 ("Bagi dengan daya muat", "%d ÷ %d = %d sisa %d" % (total, k, q, r)),
                 ("Sisanya perlu 1 lagi", "%d + 1 = %d" % (q, q + 1))))


def _hitung_bus(p):
    belum, banyak = p["s"] + p["g"], 0
    while belum > 0:
        belum, banyak = belum - p["k"], banyak + 1
    return banyak


def _jebakan_bus(p):
    total = p["s"] + p["g"]
    q, r = divmod(total, p["k"])
    return (("sisa ditinggal", q), ("yang ditulis sisa", r), ("hasil bagi tambah sisa", q + r),
            ("lupa guru", -(-p["s"] // p["k"])), ("lupa guru dan sisa", p["s"] // p["k"]))


# --- operasi bertahap: benar atau salah ------------------------------------------------------------

_KISAH_PANEN = (
    ("Pak {pria} memetik jeruk sebanyak {k} keranjang, tiap keranjang berisi {n} buah. Ia menjual {j} buah. "
     "Sisanya dimasukkan ke kantong, tiap kantong berisi {m} buah.",
     ("Jeruk yang dipetik ada tepat %s buah.", "Setelah dijual, masih tersisa tepat %s buah jeruk.",
      "Sisa jeruk dapat mengisi penuh tepat %s kantong.")),
    ("Toko Bu {wanita} menerima {k} dus pensil, tiap dus berisi {n} batang. Sebanyak {j} batang sudah terjual. "
     "Sisanya dimasukkan ke kotak, tiap kotak berisi {m} batang.",
     ("Pensil yang diterima toko ada tepat %s batang.", "Setelah dijual, masih tersisa tepat %s batang pensil.",
      "Sisa pensil dapat mengisi penuh tepat %s kotak.")),
    ("Panitia lomba di kampung {nama} membeli {k} bungkus permen, tiap bungkus berisi {n} butir. Sebanyak "
     "{j} butir dibagikan. Sisanya dimasukkan ke toples, tiap toples berisi {m} butir.",
     ("Permen yang dibeli ada tepat %s butir.", "Setelah dibagikan, masih tersisa tepat %s butir permen.",
      "Sisa permen dapat mengisi penuh tepat %s toples.")),
)
_KET_PANEN = {
    "simpan": "Lupa menambahkan angka simpanan",
    "pinjam": "Mengurangi tanpa meminjam",
    "bulat": "Sisa dihitung satu wadah penuh",
    "jual": "Yang sudah keluar tidak dikurangi",
}


def _kurang_tanpa_pinjam(a: int, b: int) -> int:
    """Tiap kolom: angka besar dikurangi angka kecil."""
    lebar = len(str(a))
    return int("".join(str(abs(int(x) - int(y))) for x, y in zip(str(a), str(b).zfill(lebar))))


def _rantai_panen(p, cara: str) -> tuple:
    """(jumlah, sisa, wadah penuh) menurut satu cara salah; "" = cara yang benar."""
    k, n, j, m = p["k"], p["n"], p["j"], p["m"]
    total = 10 * k * (n // 10) + (k * (n % 10)) % 10 if cara == "simpan" else k * n
    sisa = _kurang_tanpa_pinjam(total, j) if cara == "pinjam" else total - j
    dasar = total if cara == "jual" else sisa
    penuh = dasar // m + (1 if cara == "bulat" and dasar % m else 0)
    return total, sisa, penuh


def _sampel_panen(rng):
    k, n, m = rng.randrange(4, 10), rng.randrange(23, 69), rng.choice((6, 8, 9, 12))
    j = rng.randrange(25, 150)
    C.syarat(k * (n % 10) >= 10 and j < k * n - 2 * m and (k * n - j) % m != 0, "soal terlalu mudah")
    C.syarat(any(int(x) < int(y) for x, y in zip(str(k * n), str(j).zfill(len(str(k * n))))), "tanpa pinjam")
    p = {"k": k, "n": n, "j": j, "m": m, "kisah": rng.randrange(len(_KISAH_PANEN)), **orang(rng)}
    benar = rng.sample(range(3), rng.choice((1, 2)))
    tepat = _rantai_panen(p, "")
    pilihan_cara = (("simpan",), ("pinjam",), ("bulat", "jual"))
    klaim = ()
    for i in range(3):
        cara = "" if i in benar else rng.choice(pilihan_cara[i])
        klaim += ((_rantai_panen(p, cara)[i], cara),)
        C.syarat(not cara or klaim[i][0] != tepat[i], "cara salah tidak mengubah angka")
    hasil = {**p, "klaim": klaim}
    wajib_pola(_jebakan_panen(hasil))
    return hasil


def _hitungan_panen(p, cara: str) -> str:
    k, n, j, m = p["k"], p["n"], p["j"], p["m"]
    total, sisa, _ = _rantai_panen(p, "")
    yakin = _rantai_panen(p, cara)
    if cara == "simpan":
        satuan = (k * (n % 10)) % 10
        return "%d × %d + %d = %d" % (k, 10 * (n // 10), satuan, yakin[0])
    if cara == "pinjam":
        return "selisih tiap kolom menghasilkan %d" % yakin[1]
    if cara == "bulat":
        return "%d + 1 = %d" % (sisa // m, yakin[2])
    return "(%d − %d) ÷ %d = %d" % (total, total % m, m, yakin[2])


def _butir_panen(p, i: int) -> C.Pilihan:
    angka, cara = p["klaim"][i]
    total, sisa, penuh = _rantai_panen(p, "")
    teks = _KISAH_PANEN[p["kisah"]][1][i] % C.angka(angka)
    hitungan = ("%d × %d = %d" % (p["k"], p["n"], total), "%d − %d = %d" % (total, p["j"], sisa),
                "%d ÷ %d = %d sisa %d" % (sisa, p["m"], penuh, sisa % p["m"]))[i]
    if not cara:
        return C.Pilihan(teks, (i, angka), benar=True, cara=hitungan)
    return C.Pilihan(teks, (i, angka), keliru=(_KET_PANEN[cara], _hitungan_panen(p, cara)), cara=hitungan)


def _bangun_panen(p):
    kisah = _KISAH_PANEN[p["kisah"]][0]
    return C.Bahan(
        tanya="%s Tentukan benar atau salah setiap pernyataan berikut." % kisah.format(**p),
        pilihan=tuple(_butir_panen(p, i) for i in range(3)))


def _hitung_panen(p):
    total = sum(p["n"] for _ in range(p["k"]))
    tumpukan = range(p["j"], total)
    penuh = len(tumpukan[p["m"] - 1::p["m"]])
    tepat = (total, len(tumpukan), penuh)
    return tuple(p["klaim"][i][0] == tepat[i] for i in range(3))


def _jebakan_panen(p):
    hasil = ()
    for cara in ("simpan", "pinjam", "bulat", "jual"):
        yakin = _rantai_panen(p, cara)
        hasil += ((cara, tuple(p["klaim"][i][0] == yakin[i] for i in range(3))),)
    return hasil


# --- operasi campuran: pilih semua -----------------------------------------------------------------

_OPERATOR = MappingProxyType({"+": operator.add, "−": operator.sub, "×": operator.mul, "÷": Fraction})
_BIASA = MappingProxyType({"+": 1, "−": 1, "×": 2, "÷": 2})
_URUT_KIRI = MappingProxyType({"+": 1, "−": 1, "×": 1, "÷": 1})
_TAMBAH_DULU = MappingProxyType({"+": 2, "−": 2, "×": 1, "÷": 1})


def _hitung_deret(token: tuple, tingkat) -> Fraction:
    """Hitung deret angka, operator, dan kurung menurut tingkat operator yang diberikan."""
    angka, tunda = (), ()

    def selesaikan(angka, tunda):
        kiri, kanan = angka[-2], angka[-1]
        return angka[:-2] + (_OPERATOR[tunda[-1]](kiri, kanan),), tunda[:-1]

    for t in token:
        if isinstance(t, int):
            angka += (Fraction(t),)
        elif t == "(":
            tunda += (t,)
        elif t == ")":
            while tunda[-1] != "(":
                angka, tunda = selesaikan(angka, tunda)
            tunda = tunda[:-1]
        else:
            while tunda and tunda[-1] != "(" and tingkat[tunda[-1]] >= tingkat[t]:
                angka, tunda = selesaikan(angka, tunda)
            tunda += (t,)
    while tunda:
        angka, tunda = selesaikan(angka, tunda)
    return angka[0]


def _tulis(token: tuple) -> str:
    return " ".join(str(t) for t in token).replace("( ", "(").replace(" )", ")")


def _deret_benar(rng, n: int) -> tuple:
    """Tiga hitungan yang memang bernilai n: (token, cara singkat)."""
    b, c = rng.randrange(3, 10), rng.randrange(3, 10)
    d, e = rng.randrange(6, 16), rng.randrange(4, 10)
    h = rng.randrange(3, 10)
    i = rng.randrange(5, n - 3)
    C.syarat(n - b * c > 2 and d * e - n > 2, "angka tidak cukup")
    return (
        ((n - b * c, "+", b, "×", c), "%d × %d = %d, %d + %d = %d" % (b, c, b * c, n - b * c, b * c, n)),
        ((d, "×", e, "−", d * e - n), "%d × %d = %d, %d − %d = %d" % (d, e, d * e, d * e, d * e - n, n)),
        (((n - i) * h, "÷", h, "+", i),
         "%d ÷ %d = %d, %d + %d = %d" % ((n - i) * h, h, n - i, n - i, i, n)),
    )


def _deret_salah(rng, n: int) -> tuple:
    """Tiga hitungan yang tampak bernilai n bila dikerjakan keliru: (token, jenis)."""
    z = rng.choice([x for x in range(2, 10) if n % x == 0 and n // x > 4] or [0])
    C.syarat(z > 0, "bilangan hasil tidak punya faktor kecil")
    y, kelipatan = rng.randrange(2, n // z - 1), z * rng.randrange(2, 8)
    v, w = rng.randrange(2, 8), rng.randrange(2, 8)
    C.syarat(n - v * w > 2, "angka tidak cukup")
    return (
        ((n // z - y, "+", y, "×", z), "kiri"),
        ((n * z - kelipatan, "+", kelipatan, "÷", z), "kiri"),
        (("(", n - v * w, "+", v, ")", "×", w), "kurung"),
    )


def _sampel_campur(rng):
    n = rng.randrange(36, 97)
    benar = tuple(rng.sample(_deret_benar(rng, n), 2))
    semua_salah = _deret_salah(rng, n)
    salah = (rng.choice(semua_salah[:2]), semua_salah[2])
    p = {"n": n, "benar": benar, "salah": salah}
    for token, _ in benar + salah:
        C.syarat(0 < _hitung_deret(token, _BIASA) < 1000, "hasil tidak wajar")
    wajib_pola(_jebakan_campur(p))
    return p


def _butir_salah(n: int, token: tuple, jenis: str) -> C.Pilihan:
    nyata = _hitung_deret(token, _BIASA)
    teks = _tulis(token)
    if jenis == "kurung":
        ket = "Kurungnya diabaikan"
        a, v, w = token[1], token[3], token[6]
        keliru, cara = "%d + %d × %d = %d" % (a, v, w, n), "(%d + %d) × %d = %d" % (a, v, w, nyata)
    else:
        ket = "Dihitung urut dari kiri"
        a, y, op, z = token[0], token[2], token[3], token[4]
        keliru = "(%d + %d) %s %d = %d" % (a, y, op, z, n)
        tengah = int(_hitung_deret((y, op, z), _BIASA))
        cara = "%d %s %d = %d, %d + %d = %d" % (y, op, z, tengah, a, tengah, nyata)
    return C.Pilihan(teks, token, keliru=(ket, keliru), cara=cara)


def _bangun_campur(p):
    return C.Bahan(
        tanya="Pilih semua hitungan yang hasilnya %d." % p["n"],
        pilihan=tuple(C.Pilihan(_tulis(t), t, benar=True, cara=cara) for t, cara in p["benar"])
        + tuple(_butir_salah(p["n"], t, jenis) for t, jenis in p["salah"]))


def _hitung_campur(p):
    return tuple(_hitung_deret(t, _BIASA) == p["n"] for t, _ in p["benar"] + p["salah"])


def _jebakan_campur(p):
    semua = tuple(t for t, _ in p["benar"] + p["salah"])
    tanpa_kurung = tuple(tuple(x for x in t if x not in ("(", ")")) for t in semua)
    cara = (("urut dari kiri", semua, _URUT_KIRI), ("tambah kurang dulu", semua, _TAMBAH_DULU),
            ("kurung diabaikan", tanpa_kurung, _BIASA))
    return tuple((nama, tuple(_hitung_deret(t, tingkat) == p["n"] for t in deret)) for nama, deret, tingkat in cara)


# --- FPB: paket dengan isi sama --------------------------------------------------------------------

_KISAH_PAKET = (
    ("Bu {wanita} mempunyai {a} buku dan {b} pensil.", "buku", "pensil", "paket", "benda"),
    ("Pak {pria} mempunyai {a} apel dan {b} jeruk.", "apel", "jeruk", "keranjang", "buah"),
    ("Panitia di SD Harapan Bangsa menyiapkan {a} roti dan {b} kotak susu.",
     "roti", "kotak susu", "bingkisan", "benda"),
    ("Ibu {wanita} mempunyai {a} bungkus mi dan {b} bungkus teh.", "mi", "teh", "paket", "bungkus"),
)


def _sampel_paket(rng):
    g = rng.choice((4, 6, 8, 9, 12, 15))
    x, y = rng.sample(range(2, 10), 2)
    C.syarat(gcd(x, y) == 1, "FPB bukan yang diharapkan")
    return {"g": g, "a": g * x, "b": g * y, "kisah": rng.randrange(len(_KISAH_PAKET)), **orang(rng)}


def _faktor_kecil(g: int) -> int:
    return next(h for h in range(2, g + 1) if g % h == 0)


def _bangun_paket(p):
    a, b, g = p["a"], p["b"], p["g"]
    kisah, satu, dua, wadah, satuan = _KISAH_PAKET[p["kisah"]]
    x, y = a // g, b // g
    h = _faktor_kecil(g)
    salah = (
        (g, ("Yang dijawab banyak %s" % wadah, "FPB %d dan %d = %d" % (a, b, g))),
        (x, ("Baru menghitung %s saja" % satu, "%d ÷ %d = %d" % (a, g, x))),
        ((a + b) // h, ("FPB belum yang terbesar", "(%d + %d) ÷ %d = %d" % (a, b, h, (a + b) // h))),
    )
    return C.Bahan(
        tanya="%s Semuanya dimasukkan ke %s dengan isi yang sama, tanpa sisa. Setiap %s berisi %s dan %s. "
              "Jika %s dibuat sebanyak mungkin, berapa jumlah %s di dalam satu %s?"
              % (kisah.format(a=a, b=b, **panggilan(p)), wadah, wadah, satu, dua, wadah, satuan, wadah),
        pilihan=(C.Pilihan("%d %s" % (x + y, satuan), x + y, benar=True),)
        + tuple(C.Pilihan("%d %s" % (v, satuan), v, keliru=kl) for v, kl in salah),
        langkah=(("Cari FPB", "FPB %d dan %d = %d" % (a, b, g)),
                 ("Isi %s tiap %s" % (satu, wadah), "%d ÷ %d = %d" % (a, g, x)),
                 ("Isi %s tiap %s" % (dua, wadah), "%d ÷ %d = %d" % (b, g, y)),
                 ("Jumlahkan isinya", "%d + %d = %d" % (x, y, x + y))))


def _hitung_paket(p):
    banyak = next(n for n in range(min(p["a"], p["b"]), 0, -1) if p["a"] % n == 0 and p["b"] % n == 0)
    return len(range(0, p["a"], banyak)) + len(range(0, p["b"], banyak))


def _jebakan_paket(p):
    a, b, g = p["a"], p["b"], p["g"]
    h = _faktor_kecil(g)
    return (("banyak paket", g), ("satu jenis saja", a // g), ("jenis kedua saja", b // g),
            ("faktor kecil", (a + b) // h), ("semua benda", a + b))


# --- faktor: susunan baris -------------------------------------------------------------------------

_KISAH_BARIS = (
    ("Pak {pria} akan menanam {n} bibit cabai dalam beberapa baris.", "bibit"),
    ("Panitia di SD Harapan Bangsa akan menata {n} kursi dalam beberapa baris.", "kursi"),
    ("{nama} akan menyusun {n} kelereng dalam beberapa baris.", "kelereng"),
)
_BANYAK_BENDA = (36, 40, 42, 48, 54, 56, 60, 64, 72, 84, 90, 96)
_CARA_BARIS = (
    ("kelipatan dikira faktor", lambda x, n: x % n == 0),
    ("sisa diabaikan", lambda x, n: x < n),
    ("semua genap dianggap faktor", lambda x, n: x % 2 == 0),
    ("hanya faktor kecil", lambda x, n: n % x == 0 and x <= 6),
)


def _sampel_baris(rng):
    n = rng.choice(_BANYAK_BENDA)
    faktor = tuple(x for x in range(3, n // 2 + 1) if n % x == 0)
    bukan = tuple(x for x in range(5, n // 3 + 1) if n % x)
    banyak_benar = rng.choice((2, 3))
    salah = (rng.choice(bukan),) + ((n * rng.choice((2, 3)),) if banyak_benar == 2 else ())
    p = {"n": n, "opsi": tuple(rng.sample(faktor, banyak_benar)) + salah,
         "kisah": rng.randrange(len(_KISAH_BARIS)), **orang(rng)}
    wajib_pola(_jebakan_baris(p))
    return p


def _butir_baris(n: int, x: int) -> C.Pilihan:
    teks = "%d baris" % x
    if x > n:
        return C.Pilihan(teks, x, keliru=("Kelipatan dikira faktor", "%d × %d = %d" % (n, x // n, x)),
                         cara="%d lebih banyak daripada %d" % (x, n))
    hasil, sisa = divmod(n, x)
    if sisa:
        return C.Pilihan(teks, x, keliru=("Sisa bagi diabaikan", "%d ÷ %d: sisa %d diabaikan" % (n, x, sisa)),
                         cara="%d ÷ %d = %d sisa %d" % (n, x, hasil, sisa))
    return C.Pilihan(teks, x, benar=True, cara="%d ÷ %d = %d" % (n, x, hasil))


def _bangun_baris(p):
    kisah, benda = _KISAH_BARIS[p["kisah"]]
    return C.Bahan(
        tanya="%s Setiap baris berisi %s sama banyak, tanpa sisa. Pilih semua banyak baris yang mungkin."
              % (kisah.format(n=p["n"], **panggilan(p)), benda),
        pilihan=tuple(_butir_baris(p["n"], x) for x in p["opsi"]))


def _hitung_baris(p):
    return tuple(any(x * isi == p["n"] for isi in range(1, p["n"] + 1)) for x in p["opsi"])


def _jebakan_baris(p):
    return tuple((nama, tuple(cara(x, p["n"]) for x in p["opsi"])) for nama, cara in _CARA_BARIS)


# --- KPK: dua lampu berkedip -----------------------------------------------------------------------

_KISAH_LAMPU = (
    ("Lampu merah berkedip setiap {a} detik dan lampu hijau setiap {b} detik.", "detik", "berkedip",
     "lampu merah", "lampu hijau", "kedipan"),
    ("Di SD Harapan Bangsa, bel A berbunyi setiap {a} menit dan bel B setiap {b} menit.", "menit",
     "berbunyi", "bel A", "bel B", "bunyi"),
    ("Di taman, air mancur kecil menyembur setiap {a} menit dan air mancur besar setiap {b} menit.", "menit",
     "menyembur", "air mancur kecil", "air mancur besar", "semburan"),
)
_PERIODE = (
    ("dikalikan", lambda a, b: a * b),
    ("dijumlah", lambda a, b: a + b),
    ("FPB", gcd),
)


def _kpk(a: int, b: int) -> int:
    return a * b // gcd(a, b)


def _sampel_lampu(rng):
    a, b = rng.sample((4, 6, 8, 9, 10, 12, 14, 15), 2)
    C.syarat(gcd(a, b) > 1 and a % b and b % a, "KPK terlalu mudah")
    kpk = _kpk(a, b)
    p = {"a": a, "b": b, "lama": kpk * rng.randrange(3, 7) + rng.randrange(1, min(a, b)),
         "kisah": rng.randrange(len(_KISAH_LAMPU)), **orang(rng)}
    benar = rng.sample(range(3), rng.choice((1, 2)))
    waktu = kpk if 0 in benar else rng.choice((a * b, a + b))
    sendiri = a * rng.choice([m for m in range(3, 16) if bool(a * m % b) == (1 in benar)] or [0])
    kali = p["lama"] // (kpk if 2 in benar else rng.choice((a * b, gcd(a, b))))
    C.syarat(sendiri > 0 and (0 in benar or waktu != kpk) and (2 in benar or kali != p["lama"] // kpk), "klaim rancu")
    hasil = {**p, "klaim": (waktu, sendiri, kali)}
    wajib_pola(_jebakan_lampu(hasil))
    return hasil


def _salah_waktu(p, waktu: int) -> tuple:
    a, b = p["a"], p["b"]
    if waktu == a * b:
        return "Dikalikan, bukan dicari KPK", "%d × %d = %d" % (a, b, waktu)
    return "Dijumlah, bukan dicari KPK", "%d + %d = %d" % (a, b, waktu)


def _salah_kali(p, kali: int) -> tuple:
    a, b, lama = p["a"], p["b"], p["lama"]
    ket, periode = (("Memakai hasil kali, bukan KPK", a * b) if kali == lama // (a * b)
                    else ("Memakai FPB, bukan KPK", gcd(a, b)))
    return ket, "(%d − %d) ÷ %d = %d" % (lama, lama % periode, periode, kali)


def _butir_lampu(p, i: int) -> C.Pilihan:
    _, satuan, kerja, satu, dua, kejadian = _KISAH_LAMPU[p["kisah"]]
    a, b, lama, angka = p["a"], p["b"], p["lama"], p["klaim"][i]
    kpk = _kpk(a, b)
    teks = ("Setelah awal, keduanya %s bersamaan lagi pertama kali pada %s ke-%d." % (kerja, satuan, angka),
            "Pada %s ke-%d hanya %s yang %s." % (satuan, angka, satu, kerja),
            "Dalam %d %s setelah awal, keduanya %s bersamaan tepat %d kali (%s di awal tidak dihitung)."
            % (lama, satuan, kerja, angka, kejadian))[i]
    cara = ("KPK %d dan %d = %d" % (a, b, kpk),
            "%d ÷ %d = %s dan %d ÷ %d = %s" % (angka, a, _bagi(angka, a), angka, b, _bagi(angka, b)) if i == 1 else "",
            "%d ÷ %d = %s" % (lama, kpk, _bagi(lama, kpk)))[i]
    benar = (angka == kpk, angka % a == 0 and angka % b != 0, angka == lama // kpk)[i]
    if benar:
        return C.Pilihan(teks, (i, angka), benar=True, cara=cara)
    keliru = (_salah_waktu(p, angka) if i == 0 else _salah_kali(p, angka) if i == 2
              else ("%s tidak ikut diperiksa" % (dua[0].upper() + dua[1:]), "%d = %d × %d" % (angka, b, angka // b)))
    return C.Pilihan(teks, (i, angka), keliru=keliru, cara=cara)


def _bagi(n: int, d: int) -> str:
    hasil, sisa = divmod(n, d)
    return "%d sisa %d" % (hasil, sisa) if sisa else str(hasil)


def _bangun_lampu(p):
    kisah, _, kerja = _KISAH_LAMPU[p["kisah"]][:3]
    return C.Bahan(
        tanya="%s Keduanya %s bersamaan pada awal hitungan. Tentukan benar atau salah setiap pernyataan."
              % (kisah.format(**p), kerja),
        pilihan=tuple(_butir_lampu(p, i) for i in range(3)))


def _hitung_lampu(p):
    a, b, lama = p["a"], p["b"], p["lama"]
    waktu, sendiri, kali = p["klaim"]
    batas = max(lama, sendiri, a * b)
    satu, dua = set(range(a, batas + 1, a)), set(range(b, batas + 1, b))
    bersama = sorted(satu & dua)
    return (waktu == bersama[0], sendiri in satu and sendiri not in dua,
            kali == sum(1 for t in bersama if t <= lama))


def _jebakan_lampu(p):
    a, b, lama = p["a"], p["b"], p["lama"]
    waktu, sendiri, kali = p["klaim"]
    hasil = tuple((nama, (waktu == f(a, b), sendiri % a == 0 and sendiri % f(a, b) != 0, kali == lama // f(a, b)))
                  for nama, f in _PERIODE)
    kpk = _kpk(a, b)
    return hasil + (("satu lampu saja", (waktu == kpk, sendiri % a == 0, kali == lama // kpk)),)


CETAKAN = (
    C.Cetakan("tka_cacah_kendaraan", CACAH, "pg", _sampel_bus, _bangun_bus, _hitung_bus, _jebakan_bus),
    C.Cetakan("tka_cacah_bertahap", CACAH, "bs", _sampel_panen, _bangun_panen, _hitung_panen, _jebakan_panen),
    C.Cetakan("tka_cacah_campuran", CACAH, "banyak", _sampel_campur, _bangun_campur, _hitung_campur,
              _jebakan_campur),
    C.Cetakan("tka_fpb_paket", KPK, "pg", _sampel_paket, _bangun_paket, _hitung_paket, _jebakan_paket),
    C.Cetakan("tka_faktor_baris", KPK, "banyak", _sampel_baris, _bangun_baris, _hitung_baris, _jebakan_baris),
    C.Cetakan("tka_kpk_berkedip", KPK, "bs", _sampel_lampu, _bangun_lampu, _hitung_lampu, _jebakan_lampu),
)
