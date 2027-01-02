"""Cetakan TKA kelas 6: volume kubus, balok, dan gabungannya; menaksir ukuran."""
from __future__ import annotations

from fractions import Fraction
from itertools import combinations_with_replacement

import tka_cetak as C
import tka_cetak_bangun as A
import tka_gambar_bentuk as bentuk

MATERI_VOLUME = "Volume kubus, balok, dan gabungannya"
MATERI_TAKSIR = "Menaksir ukuran"


# ---------- gabungan dua balok (bergambar) ----------

_BENDA_GABUNG = (("Tugu mainan", "kayu"), ("Miniatur gedung", "kayu"), ("Penahan buku", "kayu"),
                 ("Dudukan piala", "kayu"), ("Tangga mainan", "plastik padat"))
_MIRING = 0.4  # pergeseran layar per satuan kedalaman (proyeksi miring)
_ASAL_X, _ASAL_Y = 62, 170


def _titik(skala: float, x: float, z: float, y: float = 0) -> tuple:
    return _ASAL_X + (x + _MIRING * y) * skala, _ASAL_Y - (z + _MIRING * y) * skala


def _gambar_gabungan(p: int, p2: int, l: int, t1: int, t2: int) -> str:
    """Prisma bentuk L (dua balok) dengan lima ukuran."""
    tinggi = t1 + t2
    s = min(200 / (p + _MIRING * l), 130 / (tinggi + _MIRING * l))
    depan = [_titik(s, x, z) for x, z in ((0, 0), (p, 0), (p, t1), (p2, t1), (p2, tinggi), (0, tinggi))]
    atas = tuple([_titik(s, x0, z), _titik(s, x1, z), _titik(s, x1, z, l), _titik(s, x0, z, l)]
                 for x0, x1, z in ((0, p2, tinggi), (p2, p, t1)))
    kanan = tuple([_titik(s, x, z0), _titik(s, x, z0, l), _titik(s, x, z1, l), _titik(s, x, z1)]
                  for x, z0, z1 in ((p2, t1, tinggi), (p, 0, t1)))
    isi = [bentuk.bidang(depan, 0.06)] + [bentuk.bidang(f, 0.16) for f in atas]
    isi += [bentuk.bidang(f, 0.3) for f in kanan]
    isi += [bentuk.garis((_ASAL_X - 9, _titik(s, 0, z)[1]), (_ASAL_X, _titik(s, 0, z)[1])) for z in (0, t1, tinggi)]
    siku = _titik(s, p, 0, l / 2)
    isi += [bentuk.teks(_titik(s, p / 2, 0)[0], _ASAL_Y + 21, "%d cm" % p),
            bentuk.teks(_ASAL_X - 12, _titik(s, 0, t1 / 2)[1] + 5, "%d cm" % t1, 14, "end"),
            bentuk.teks(_ASAL_X - 12, _titik(s, 0, t1 + t2 / 2)[1] + 5, "%d cm" % t2, 14, "end"),
            bentuk.teks(_titik(s, p2 / 2, tinggi, l)[0], _titik(s, 0, tinggi, l)[1] - 8, "%d cm" % p2, 14),
            bentuk.teks(siku[0] + 7, siku[1] + 13, "%d cm" % l, 14, "start")]
    return "".join(isi)


def _gabung_sampel(rng):
    p = rng.randrange(8, 15)
    return {"p": p, "p2": rng.randrange(3, p - 2), "l": rng.randrange(3, 7), "t1": rng.randrange(2, 6),
            "t2": rng.randrange(2, 6), "benda": rng.randrange(len(_BENDA_GABUNG)), "pilih": A.pilih_tiga(rng, 7)}


def _gabung_salah(u):
    p, p2, l, t1, t2 = u["p"], u["p2"], u["l"], u["t1"], u["t2"]
    bawah, atas = p * l * t1, p2 * l * t2
    utuh = p * l * (t1 + t2)
    return (("Dianggap satu balok utuh", utuh, "%d × %d × %d = %d" % (p, l, t1 + t2, utuh)),
            ("Balok atas terlupa", bawah, "%d × %d × %d = %d" % (p, l, t1, bawah)),
            ("Balok bawah terlupa", atas, "%d × %d × %d = %d" % (p2, l, t2, atas)),
            ("Tebal ke belakang lupa dikalikan", p * t1 + p2 * t2,
             "%d × %d + %d × %d = %d" % (p, t1, p2, t2, p * t1 + p2 * t2)),
            ("Balok atas dikurangkan", bawah - atas, "%d − %d = %d" % (bawah, atas, bawah - atas)),
            ("Balok atas tidak dikali tebal", bawah + p2 * t2,
             "%d + %d × %d = %d" % (bawah, p2, t2, bawah + p2 * t2)),
            ("Semua ukuran dijumlah", p + p2 + l + t1 + t2,
             "%s = %d" % (A.jumlah_teks((p, p2, l, t1, t2)), p + p2 + l + t1 + t2)))


def _gabung_bangun(u):
    p, p2, l, t1, t2 = u["p"], u["p2"], u["l"], u["t1"], u["t2"]
    benda, bahan = _BENDA_GABUNG[u["benda"]]
    bawah, atas = p * l * t1, p2 * l * t2
    alt = ("Gabungan dua balok. Balok bawah panjang %d cm dan tinggi %d cm. Balok atas panjang %d cm dan tinggi "
           "%d cm. Tebal ke belakang %d cm." % (p, t1, p2, t2, l))
    return C.Bahan(
        tanya="%s dari %s berbentuk gabungan dua balok seperti pada gambar. Kedua balok sama tebalnya ke belakang. "
              "Berapa volume benda itu?" % (benda, bahan),
        pilihan=A.opsi_pg(bawah + atas, _gabung_salah(u), u["pilih"], lambda n: "%s cm³" % C.angka(n)),
        langkah=(("Volume balok bawah", "%d × %d × %d = %d" % (p, l, t1, bawah)),
                 ("Volume balok atas", "%d × %d × %d = %d" % (p2, l, t2, atas)),
                 ("Jumlahkan kedua balok", "%d + %d = %s cm³" % (bawah, atas, C.angka(bawah + atas)))),
        gambar=A.bingkai(alt, _gambar_gabungan(p, p2, l, t1, t2), _ASAL_Y + 30), alt=alt)


def _gabung_hitung(u):
    """Cacah kubus 1 cm³ yang berada di dalam salah satu balok."""
    return sum(1 for x in range(u["p"]) for _ in range(u["l"]) for z in range(u["t1"] + u["t2"])
               if z < u["t1"] or x < u["p2"])


# ---------- kubus kecil di dalam kardus ----------

# (sebutan, benda, wadah, rusuk wajar dalam cm, sisi wadah terpanjang dalam cm)
_ISI = (("sabun batang berbentuk kubus", "sabun", "Kardus", range(5, 9), 60),
        ("dadu mainan", "dadu", "Kotak", range(2, 5), 32),
        ("lilin hias berbentuk kubus", "lilin", "Kardus", range(4, 8), 60),
        ("kotak teh berbentuk kubus", "kotak teh", "Peti", range(6, 10), 72),
        ("mainan susun berbentuk kubus", "kubus", "Kotak mainan", range(3, 7), 48))


def _isi_sampel(rng):
    isi = rng.randrange(len(_ISI))
    r = rng.choice(_ISI[isi][3])
    a, b, c = (rng.randrange(3, 9) for _ in range(3))
    C.syarat(len({a, b, c}) > 1 and max(a, b, c) * r <= _ISI[isi][4], "ukuran wadah tidak wajar")
    return {"r": r, "a": a, "b": b, "c": c, "isi": isi, "pilih": A.pilih_tiga(rng, 6)}


def _isi_salah(u):
    r, a, b, c = u["r"], u["a"], u["b"], u["c"]
    p, l, t = a * r, b * r, c * r
    volume = p * l * t
    kali = "%d × %d × %d" % (p, l, t)
    return (("Volume dibagi rusuk satu kali", volume // r, "%s ÷ %d = %s" % (kali, r, C.angka(volume // r))),
            ("Volume dibagi luas satu sisi", volume // (r * r),
             "%s ÷ %d = %s" % (kali, r * r, C.angka(volume // (r * r)))),
            ("Hanya satu lapis dihitung", a * b, "%d × %d = %d" % (a, b, a * b)),
            ("Banyak di tiap rusuk dijumlah", a + b + c, "%d + %d + %d = %d" % (a, b, c, a + b + c)),
            ("Volume wadah dianggap banyak isi", volume, "%s = %s" % (kali, C.angka(volume))),
            ("Satu ukuran lupa dibagi rusuk", a * b * t, "%d × %d × %d = %s" % (a, b, t, C.angka(a * b * t))))


def _isi_bangun(u):
    r, a, b, c = u["r"], u["a"], u["b"], u["c"]
    sebutan, benda, wadah = _ISI[u["isi"]][:3]
    p, l, t = a * r, b * r, c * r
    return C.Bahan(
        tanya="%s berbentuk balok, bagian dalamnya berukuran %d cm × %d cm × %d cm. %s itu diisi %s dengan rusuk "
              "%d cm yang disusun rapi. Paling banyak berapa %s yang dapat masuk?"
              % (wadah, p, l, t, wadah, sebutan, r, benda),
        pilihan=A.opsi_pg(a * b * c, _isi_salah(u), u["pilih"], lambda n: "%s %s" % (C.angka(n), benda)),
        langkah=(("Banyak di tiap rusuk", "%d ÷ %d = %d, %d ÷ %d = %d" % (p, r, a, l, r, b)),
                 ("Banyak lapisan", "%d ÷ %d = %d" % (t, r, c)),
                 ("Kalikan ketiganya", "%d × %d × %d = %d" % (a, b, c, a * b * c))))


def _isi_hitung(u):
    """Letakkan kubus satu per satu di setiap posisi yang muat."""
    r = u["r"]
    return sum(1 for _ in range(0, u["a"] * r, r) for _ in range(0, u["b"] * r, r) for _ in range(0, u["c"] * r, r))


# ---------- isi bak ----------

# (nama wadah, sebutan singkatnya)
_BAK = (("Bak penampungan air", "bak"), ("Bak mandi", "bak"), ("Bak ikan", "bak"), ("Tandon air", "tandon"),
        ("Kolam ikan", "kolam"))
_POLA_BAK = ("Jika penuh, %s itu berisi %%s liter air.", "Air yang ada di %s sekarang %%s liter.",
             "Agar %s penuh, perlu ditambah %%s liter air.")


def _bak_nilai(u) -> tuple:
    p, l, t, h = u["p"], u["l"], u["t"], u["h"]
    penuh, ada, kurang = p * l * t, p * l * h, p * l * (t - h)
    return ((penuh, (("Ukuran dijumlah, bukan dikali", p + l + t, "%d + %d + %d = %d" % (p, l, t, p + l + t)),
                     ("Lebar tidak ikut dikalikan", p * t, "%d × %d = %d" % (p, t, p * t)))),
            (ada, (("Tinggi bak dipakai, bukan tinggi air", penuh, "%d × %d × %d = %d" % (p, l, t, penuh)),
                   ("Ruang kosong dikira isi air", kurang, "%d × %d × %d = %d" % (p, l, t - h, kurang)))),
            (kurang, (("Isi air dikira kekurangannya", ada, "%d × %d × %d = %d" % (p, l, h, ada)),
                      ("Air yang ada tidak dikurangkan", penuh, "%d × %d × %d = %d" % (p, l, t, penuh)))))


def _bak_sampel(rng):
    t = rng.randrange(5, 11)
    h = rng.randrange(2, t - 1)
    C.syarat(2 * h != t, "isi sama dengan ruang kosong")
    return {"p": rng.randrange(6, 13), "l": rng.randrange(4, 9), "t": t, "h": h, "bak": rng.randrange(len(_BAK)),
            "klaim": tuple(rng.choice((0, 0, 1, 2)) for _ in range(3))}


def _bak_jebakan(u):
    p, l, t, h = u["p"], u["l"], u["t"], u["h"]
    nilai = _bak_nilai(u)
    metode = (("Ukuran dijumlah", {0: p + l + t, 1: p + l + h, 2: p + l + t - h}),
              ("Lebar tidak ikut dikalikan", {0: p * t, 1: p * h, 2: p * (t - h)}),
              ("Isi dan ruang kosong tertukar", {1: p * l * (t - h), 2: p * l * h}),
              ("Volume penuh dipakai terus", {1: p * l * t, 2: p * l * t}))
    return A.jebakan_klaim(A.klaim_dari(nilai, u["klaim"]), tuple(b for b, _ in nilai), metode)


def _bak_bangun(u):
    p, l, t, h = u["p"], u["l"], u["t"], u["h"]
    A.syarat_pola(_bak_jebakan(u))
    cara = ("%d × %d × %d = %d L" % (p, l, t, p * l * t), "%d × %d × %d = %d L" % (p, l, h, p * l * h),
            "%d × %d × (%d − %d) = %d L" % (p, l, t, h, p * l * (t - h)))
    nama, sebutan = _BAK[u["bak"]]
    pola = tuple(x % sebutan for x in _POLA_BAK)
    return C.Bahan(
        tanya="%s berbentuk balok. Panjangnya %d dm, lebarnya %d dm, dan tingginya %d dm. Sekarang tinggi air di "
              "dalamnya %d dm. Tentukan benar atau salah untuk setiap pernyataan." % (nama, p, l, t, h),
        pilihan=A.opsi_klaim(A.butir_klaim(_bak_nilai(u), u["klaim"], pola, cara)))


def _bak_hitung(u):
    """Cacah kubus 1 dm³ (1 liter) per lapisan: yang terisi dan yang masih kosong."""
    kubus = tuple(z < u["h"] for _ in range(u["p"]) for _ in range(u["l"]) for z in range(u["t"]))
    fakta = (len(kubus), sum(kubus), sum(1 for terisi in kubus if not terisi))
    return tuple(k == v for k, v in zip(A.klaim_dari(_bak_nilai(u), u["klaim"]), fakta))


# ---------- balok yang volumenya sama dengan kubus ----------

_RUSUK = (6, 8, 10, 12, 15)
_KELIRU_BALOK = {
    "jumlah": "Jumlah ukuran sama dikira volume sama",
    "alas": "Hanya luas alas yang dibandingkan",
    "kuadrat": "Volume kubus dikira rusuk × rusuk",
    "permukaan": "Luas permukaan kubus dikira volume",
}


def _tiga_faktor(hasil: int, batas: int) -> tuple:
    return tuple(t for t in combinations_with_replacement(range(2, batas + 1), 3) if t[0] * t[1] * t[2] == hasil)


def _balok_salah(rng, jenis: str, r: int) -> tuple:
    """Ukuran balok yang tampak "sama" hanya menurut satu cara salah."""
    if jenis == "jumlah":
        a, b = rng.randrange(3, 2 * r - 2), rng.randrange(3, 2 * r - 2)
        C.syarat(3 * r - a - b >= 2, "ukuran ketiga terlalu kecil")
        return a, b, 3 * r - a - b
    if jenis == "alas":
        a = rng.choice(tuple(x for x in range(2, 4 * r) if r * r % x == 0 and x != r and r * r // x >= 2))
        return a, r * r // a, rng.choice(tuple(c for c in range(2, 2 * r) if c != r))
    calon = _tiga_faktor(r * r if jenis == "kuadrat" else 6 * r * r, 6 * r)
    C.syarat(bool(calon), "tidak ada ukuran yang cocok")
    return tuple(rng.sample(rng.choice(calon), 3))


def _balok_sampel(rng):
    r = rng.choice(_RUSUK)
    benar = rng.choice((2, 2, 3))
    calon = tuple(t for t in _tiga_faktor(r ** 3, 4 * r) if t != (r, r, r))
    C.syarat(len(calon) >= benar, "balok setara kurang")
    sah = tuple((tuple(rng.sample(t, 3)), "benar") for t in rng.sample(calon, benar))
    salah = tuple((_balok_salah(rng, j, r), j) for j in rng.sample(tuple(_KELIRU_BALOK), 4 - benar))
    C.syarat(all(a * b * c != r ** 3 for (a, b, c), _ in salah), "pengecoh ternyata setara")
    return {"r": r, "opsi": sah + salah, "nama": rng.randrange(len(A.NAMA))}


def _balok_jebakan(u):
    r = u["r"]
    metode = (("Jumlah ukuran dibandingkan", lambda a, b, c: a + b + c == 3 * r),
              ("Hanya luas alas dibandingkan", lambda a, b, c: a * b == r * r),
              ("Kubus dihitung rusuk × rusuk", lambda a, b, c: a * b * c == r * r),
              ("Luas permukaan dipakai", lambda a, b, c: a * b * c == 6 * r * r))
    return tuple((nama, tuple(cocok(*ukuran) for ukuran, _ in u["opsi"])) for nama, cocok in metode)


def _balok_opsi(r: int, ukuran: tuple, jenis: str) -> tuple:
    a, b, c = ukuran
    teks = "Balok berukuran %d cm × %d cm × %d cm" % ukuran
    cara = "%d × %d × %d = %s cm³" % (a, b, c, C.angka(a * b * c))
    if jenis == "benar":
        return teks, True, (), cara
    hitungan = {"jumlah": "%d + %d + %d = %d" % (a, b, c, a + b + c), "alas": "%d × %d = %d" % (a, b, a * b)}
    kali = "%d × %d × %d = %s" % (a, b, c, C.angka(a * b * c))
    return teks, False, (_KELIRU_BALOK[jenis], hitungan.get(jenis, kali)), cara


def _balok_bangun(u):
    A.syarat_pola(_balok_jebakan(u))
    return C.Bahan(
        tanya="%s memiliki wadah berbentuk kubus dengan panjang rusuk %d cm. Pilih semua balok yang volumenya sama "
              "dengan volume wadah itu." % (A.NAMA[u["nama"]], u["r"]),
        pilihan=A.opsi_klaim(tuple(_balok_opsi(u["r"], *o) for o in u["opsi"])))


def _banyak_kubus(a: int, b: int, c: int) -> int:
    return sum(c for _ in range(a) for _ in range(b))


def _balok_hitung(u):
    wadah = _banyak_kubus(u["r"], u["r"], u["r"])
    return tuple(_banyak_kubus(*ukuran) == wadah for ukuran, _ in u["opsi"])


# ---------- menaksir panjang dengan jengkal, telapak kaki, langkah ----------

# (satuan, cm satu satuan, banyaknya, ((cm yang salah ditaksir anak, keterangan), ...), ((benda, cm min, cm maks), ...))
_UKUR = (
    ("jengkal", range(16, 20), range(9, 13),
     ((5, "Satu jengkal dikira hanya 5 cm"), (10, "Satu jengkal dibulatkan jadi 10 cm"),
      (25, "Jengkal tertukar dengan telapak kaki"), (30, "Satu jengkal dikira 30 cm")),
     (("meja guru", 140, 230), ("lemari buku", 140, 200), ("jendela kelas", 140, 200),
      ("papan pengumuman", 140, 230))),
    ("telapak kaki", range(21, 25), range(9, 16),
     ((5, "Satu telapak dikira hanya 5 cm"), (10, "Satu telapak dibulatkan jadi 10 cm"),
      (30, "Satu telapak dikira 30 cm"), (35, "Memakai ukuran kaki orang dewasa")),
     (("karpet baca", 200, 320), ("teras rumah", 200, 340), ("tempat tidur", 190, 220))),
    ("langkah", range(46, 65), range(11, 20),
     ((10, "Satu langkah dikira hanya 10 cm"), (20, "Langkah tertukar dengan telapak kaki"),
      (80, "Memakai langkah orang dewasa"), (100, "Satu langkah dikira 1 meter")),
     (("ruang kelas", 600, 900), ("lorong sekolah", 800, 1200), ("halaman sekolah", 800, 1200))),
)


def _puluhan(nilai: int) -> int:
    return (nilai + 5) // 10 * 10


def _jengkal_sampel(rng):
    satuan = rng.randrange(len(_UKUR))
    _, panjang, banyak, _, benda = _UKUR[satuan]
    s, n, obyek = rng.choice(panjang), rng.choice(banyak), rng.randrange(len(benda))
    _, pendek, jauh = benda[obyek]
    C.syarat(pendek <= s * n <= jauh, "panjang tidak wajar untuk bendanya")
    C.syarat(s * n % 5 != 0, "hasil kali harus tidak bulat dan dekat satu puluhan saja")
    return {"satuan": satuan, "s": s, "n": n, "benda": obyek, "nama": rng.randrange(len(A.NAMA)),
            "pilih": A.pilih_tiga(rng, 4)}


def _jengkal_salah(u):
    n = u["n"]
    return tuple((ket, anggap * n, "%d × %d = %s" % (n, anggap, C.angka(anggap * n)))
                 for anggap, ket in _UKUR[u["satuan"]][3])


def _jengkal_bangun(u):
    satuan, benda = _UKUR[u["satuan"]][0], _UKUR[u["satuan"]][4]
    s, n, nama = u["s"], u["n"], A.NAMA[u["nama"]]
    obyek, hasil = benda[u["benda"]][0], _puluhan(s * n)
    return C.Bahan(
        tanya="%s mengukur %s dengan %s. Panjang satu %s %s kira-kira %d cm. Panjang %s itu %d %s. Panjang %s "
              "itu paling dekat dengan …" % (nama, obyek, satuan, satuan, nama, s, obyek, n, satuan, obyek),
        pilihan=A.opsi_pg(hasil, _jengkal_salah(u), u["pilih"], lambda x: "%s cm" % C.angka(x)),
        langkah=(("Kalikan panjang satuan", "%d × %d = %s cm" % (n, s, C.angka(s * n))),
                 ("Cari yang paling dekat", "%s cm dekat dengan %s cm" % (C.angka(s * n), C.angka(hasil)))))


def _jengkal_hitung(u):
    """Jajarkan satuan satu per satu, lalu cari puluhan terdekat."""
    total = sum([u["s"]] * u["n"])
    return min(range(0, total + 20, 10), key=lambda puluhan: abs(puluhan - total))


# ---------- perkiraan ukuran benda sehari-hari ----------

# satuan -> nilai dalam satuan dasar (cm, g, mL, menit)
_FAKTOR = {"mm": Fraction(1, 10), "cm": 1, "m": 100, "g": 1, "kg": 1000, "mL": 1, "L": 1000, "menit": 1, "jam": 60}
_SATUAN_KECIL = frozenset({"mm", "cm", "g", "mL", "menit"})
# (kalimat, satuan wajar, angka yang dipakai, rentang wajar dalam satuan dasar, satuan keliru)
_BENDA = (
    ("Panjang sebuah pensil baru", "cm", (16, 17, 18, 19), (10, 22), "m"),
    ("Tinggi pintu rumah", "cm", (200, 210, 220), (180, 260), "m"),
    ("Tinggi seorang anak kelas 6", "cm", (138, 142, 145, 150), (120, 175), "m"),
    ("Panjang sebuah bus sekolah", "m", (7, 8, 9), (500, 1300), "cm"),
    ("Panjang satu ruang kelas", "m", (7, 8, 9), (500, 1200), "cm"),
    ("Panjang sepeda anak", "cm", (110, 120, 130), (90, 170), "m"),
    ("Tebal sebuah buku tulis", "mm", (3, 4, 5), (Fraction(1, 5), Fraction(3, 2)), "m"),
    ("Berat sebutir telur ayam", "g", (50, 55, 60), (35, 80), "kg"),
    ("Berat sebuah semangka", "kg", (3, 4, 5), (1000, 10000), "g"),
    ("Berat satu karung beras besar", "kg", (25, 50), (10000, 60000), "g"),
    ("Berat sebatang pensil", "g", (5, 6, 7), (3, 15), "kg"),
    ("Berat seorang anak kelas 6", "kg", (35, 38, 40, 42), (25000, 65000), "g"),
    ("Berat sebuah apel", "g", (150, 180, 200), (80, 300), "kg"),
    ("Isi satu gelas minum", "mL", (200, 220, 250), (150, 400), "L"),
    ("Isi satu sendok teh", "mL", (4, 5), (3, 8), "L"),
    ("Isi satu galon air minum", "L", (19,), (15000, 25000), "mL"),
    ("Isi satu ember cucian", "L", (10, 12, 15), (5000, 25000), "mL"),
    ("Waktu untuk menggosok gigi", "menit", (2, 3), (1, 5), "jam"),
    ("Lama tidur malam seorang anak", "jam", (8, 9, 10), (360, 720), "menit"),
    ("Lama satu jam pelajaran di SD", "menit", (35,), (25, 45), "jam"),
)


def _benda_sampel(rng):
    indeks = rng.sample(range(len(_BENDA)), 4)
    benar = rng.choice((2, 2, 3))
    opsi = tuple((i, rng.choice(_BENDA[i][2]), _BENDA[i][1] if k < benar else _BENDA[i][4])
                 for k, i in enumerate(indeks))
    return {"opsi": opsi, "nama": rng.randrange(len(A.NAMA))}


def _benda_jebakan(u):
    satuan = tuple(s for _, _, s in u["opsi"])
    return (("Angka dilihat, satuan diabaikan", tuple(True for _ in satuan)),
            ("Satuan kecil selalu dianggap wajar", tuple(s in _SATUAN_KECIL for s in satuan)),
            ("Satuan besar selalu dianggap wajar", tuple(s not in _SATUAN_KECIL for s in satuan)))


def _benda_opsi(i: int, angka: int, satuan: str) -> tuple:
    kalimat, wajar = _BENDA[i][0], _BENDA[i][1]
    teks = "%s sekitar %s %s." % (kalimat, C.angka(angka), satuan)
    if satuan == wajar:
        return teks, True, (), "%s %s masuk akal" % (C.angka(angka), wajar)
    setara = Fraction(angka) * _FAKTOR[satuan] / _FAKTOR[wajar]
    hitungan = "%s %s = %s %s" % (C.angka(angka), satuan, C.angka(setara), wajar)
    return (teks, False, ("Satuan %s tertukar dengan %s" % (satuan, wajar), hitungan),
            "Yang wajar %s %s, bukan %s" % (C.angka(angka), wajar, satuan))


def _benda_bangun(u):
    A.syarat_pola(_benda_jebakan(u))
    return C.Bahan(
        tanya="%s menulis empat perkiraan ukuran. Pilih semua perkiraan yang masuk akal." % A.NAMA[u["nama"]],
        pilihan=A.opsi_klaim(tuple(_benda_opsi(*o) for o in u["opsi"])))


def _benda_hitung(u):
    """Ubah ke satuan dasar lalu periksa rentang ukuran nyata bendanya."""
    return tuple(_BENDA[i][3][0] <= angka * _FAKTOR[satuan] <= _BENDA[i][3][1] for i, angka, satuan in u["opsi"])


CETAKAN = (
    C.Cetakan("tka_volume_gabungan_balok", MATERI_VOLUME, "pg", _gabung_sampel, _gabung_bangun, _gabung_hitung,
              lambda u: A.jebakan_pg(_gabung_salah(u))),
    C.Cetakan("tka_volume_isi_kardus", MATERI_VOLUME, "pg", _isi_sampel, _isi_bangun, _isi_hitung,
              lambda u: A.jebakan_pg(_isi_salah(u))),
    C.Cetakan("tka_volume_isi_bak", MATERI_VOLUME, "bs", _bak_sampel, _bak_bangun, _bak_hitung, _bak_jebakan),
    C.Cetakan("tka_volume_balok_setara_kubus", MATERI_VOLUME, "banyak", _balok_sampel, _balok_bangun,
              _balok_hitung, _balok_jebakan),
    C.Cetakan("tka_taksir_panjang_badan", MATERI_TAKSIR, "pg", _jengkal_sampel, _jengkal_bangun, _jengkal_hitung,
              lambda u: A.jebakan_pg(_jengkal_salah(u))),
    C.Cetakan("tka_taksir_benda", MATERI_TAKSIR, "banyak", _benda_sampel, _benda_bangun, _benda_hitung,
              _benda_jebakan),
)
