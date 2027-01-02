"""Cetakan TKA kelas 6: tampak bangun ruang dari kubus satuan dan besar sudut."""
from __future__ import annotations

import re
from functools import lru_cache
from itertools import product

import tka_cetak as C
import tka_cetak_bangun as A
import tka_gambar_bentuk as bentuk

MATERI_TAMPAK = "Bangun ruang dilihat dari atas, depan, samping"
MATERI_SUDUT = "Besar sudut"


# ---------- susunan kubus satuan: dua baris, tiga lajur ----------

_SISI_KUBUS, _DASAR_KUBUS, _TINGGI_KUBUS = 40, 228, 272
_TINGGI_DENAH = 190
_TINGGI_MAKS = 3
_PENGANTAR = ("Kubus satuan pada gambar disusun pada 2 baris (depan dan belakang) dan 3 lajur. Ada petak yang bisa "
              "kosong, tidak ada kubus yang melayang, dan puncak setiap tumpukan terlihat. ")
_PENGANTAR_DENAH = ("Denah berikut menunjukkan banyak kubus satuan pada tiap petak. Susunannya 2 baris (depan dan "
                    "belakang) dan 3 lajur. Ada petak yang bisa kosong. ")
_BARIS_BELAKANG = tuple(product(range(1, _TINGGI_MAKS + 1), repeat=3))
_BARIS_DEPAN = tuple(d for d in product(range(_TINGGI_MAKS + 1), repeat=3) if sum(1 for t in d if t) >= 2)
_PUNCAK = re.compile(r'class="atas" points="([^"]+)"')


# Kepekatan bawaan `bentuk.kubus` -> kepekatan yang lebih kontras, supaya atas/depan/kiri mudah dibedakan.
_KONTRAS = (('fill-opacity="0.34"', 'fill-opacity="0.46"'), ('fill-opacity="0.15"', 'fill-opacity="0.22"'),
            ('fill-opacity="0.04"', 'fill-opacity="0"'))


def _gambar_kubus(belakang: tuple, depan: tuple) -> str:
    isi = bentuk.kubus([list(depan), list(belakang)], _SISI_KUBUS, _DASAR_KUBUS, panah=True)
    for lama, baru in _KONTRAS:
        isi = isi.replace(lama, baru)
    return isi


def _puncak_utuh(belakang: tuple, depan: tuple) -> bool:
    """Puncak setiap tumpukan tampak seluruhnya (empat titik) di gambar isometrik."""
    puncak = _PUNCAK.findall(_gambar_kubus(belakang, depan))
    terisi = sum(1 for t in belakang + depan if t)
    return len(puncak) == terisi and all(len(titik.split()) == 4 for titik in puncak)


@lru_cache(maxsize=None)
def _susunan_gambar() -> tuple:
    """(belakang, depan) yang bisa dihitung dari gambar isometrik. Tumpukan depan yang lebih tinggi selalu menutupi
    sebagian puncak di belakangnya, jadi susunan seperti itu disajikan lewat denah angka. Petak depan tengah yang
    kosong di samping tumpukan kanan ditolak karena tumpukan itu tampak melayang."""
    return tuple((b, d) for b in _BARIS_BELAKANG for d in _BARIS_DEPAN
                 if d[0] > 0 and (d[1] > 0 or d[2] == 0) and _puncak_utuh(b, d))


@lru_cache(maxsize=None)
def _susunan_denah() -> tuple:
    """(belakang, depan) dengan paling sedikit satu lajur yang depannya lebih tinggi daripada belakangnya."""
    return tuple((b, d) for b in _BARIS_BELAKANG for d in _BARIS_DEPAN if any(x > y for x, y in zip(d, b)))


def _gambar_tampak(belakang: tuple, depan: tuple) -> dict:
    alt = ("Susunan kubus satuan dua baris dan tiga lajur. Tinggi tumpukan dari kiri ke kanan, baris belakang %d, "
           "%d, %d; baris depan %d, %d, %d. Panah menunjukkan sisi depan." % (belakang + depan))
    return {"gambar": A.bingkai(alt, _gambar_kubus(belakang, depan), _TINGGI_KUBUS), "alt": alt}


def _gambar_denah(belakang: tuple, depan: tuple) -> dict:
    alt = ("Denah susunan kubus satuan. Banyak kubus dari kiri ke kanan, baris belakang %d, %d, %d; baris depan "
           "%d, %d, %d." % (belakang + depan))
    isi = bentuk.denah((("Belakang", belakang), ("Depan", depan)))
    return {"gambar": A.bingkai(alt, isi, _TINGGI_DENAH), "alt": alt}


def _kubus_set(belakang: tuple, depan: tuple) -> frozenset:
    """Koordinat (lajur, baris, lapisan) tiap kubus; baris 0 = depan."""
    return frozenset((i, j, z) for j, deret in enumerate((depan, belakang)) for i, t in enumerate(deret)
                     for z in range(t))


def _tinggi_depan(kubus: frozenset) -> tuple:
    return tuple(len({z for i, _, z in kubus if i == lajur}) for lajur in range(3))


# ---------- tampak depan ----------

def _depan_sampel(rng):
    denah = rng.random() < 0.5
    belakang, depan = rng.choice(_susunan_denah() if denah else _susunan_gambar())
    return {"belakang": belakang, "depan": depan, "denah": denah, "pilih": A.pilih_tiga(rng, 5)}


def _depan_salah(p):
    belakang, depan = p["belakang"], p["depan"]
    tampak = tuple(map(max, belakang, depan))
    jumlah = tuple(map(sum, zip(belakang, depan)))
    petak = tuple(1 + (t > 0) for t in depan)
    rinci = ", ".join("%d+%d" % pasang for pasang in zip(depan, belakang))
    return (("Hanya baris depan yang dilihat", depan, "Baris depan: %d, %d, %d" % depan),
            ("Semua kubus tiap lajur dijumlah", jumlah, "Dijumlah: %s" % rinci),
            ("Kiri dan kanan tertukar", tampak[::-1], "Dibaca dari kanan: %d, %d, %d" % tampak[::-1]),
            ("Tampak atas yang dibaca", petak, "Petak terisi per lajur: %d, %d, %d" % petak),
            ("Tumpukan tertinggi dipakai semua", (max(tampak),) * 3, "Tertinggi %d untuk tiap lajur" % max(tampak)))


def _tulis_tampak(tinggi: tuple) -> str:
    return "Kiri %d, tengah %d, kanan %d persegi" % tinggi


def _depan_bangun(p):
    belakang, depan = p["belakang"], p["depan"]
    tampak = tuple(map(max, belakang, depan))
    if p["denah"]:
        pengantar, arah, gambar = _PENGANTAR_DENAH, "", _gambar_denah(belakang, depan)
    else:
        pengantar, arah, gambar = _PENGANTAR, ", searah panah", _gambar_tampak(belakang, depan)
    return C.Bahan(
        tanya="%sJika susunan itu dilihat dari depan%s, berapa tinggi tampak pada lajur kiri, tengah, dan kanan?"
              % (pengantar, arah),
        pilihan=A.opsi_pg(tampak, _depan_salah(p), p["pilih"], _tulis_tampak),
        langkah=(("Lajur kiri, ambil tertinggi", "depan %d, belakang %d" % (depan[0], belakang[0])),
                 ("Lajur tengah, ambil tertinggi", "depan %d, belakang %d" % (depan[1], belakang[1])),
                 ("Lajur kanan, ambil tertinggi", "depan %d, belakang %d" % (depan[2], belakang[2])),
                 ("Tinggi tampak depan", "%d, %d, %d" % tampak)),
        **gambar)


def _depan_hitung(p):
    """Proyeksikan setiap kubus ke bidang depan."""
    return _tinggi_depan(_kubus_set(p["belakang"], p["depan"]))


# ---------- tampak atas, depan, samping sekaligus ----------

_POLA_TAMPAK = (
    "Dilihat dari atas, tampak tepat %s persegi.",
    "Dilihat dari depan, tinggi lajur kiri, tengah, dan kanan adalah %d, %d, dan %d persegi.",
    "Dilihat dari samping kiri, tinggi baris belakang %d persegi dan tinggi baris depan %d persegi.",
    "Susunan itu terdiri atas tepat %s kubus.",
)


def _tampak_nilai(belakang: tuple, depan: tuple) -> tuple:
    petak = sum(1 for t in belakang + depan if t)
    total = sum(belakang + depan)
    muka = tuple(map(max, belakang, depan))
    samping = (max(belakang), max(depan))
    return ((petak, (("Semua kubus dihitung dari atas", total, "%s = %d" % (A.jumlah_teks(belakang + depan), total)),
                     ("Hanya satu baris dihitung", 3, "Baris belakang saja: 3"))),
            (muka, (("Hanya baris depan dilihat", depan, "Baris depan: %d, %d, %d" % depan),
                    ("Kubus tiap lajur dijumlah", tuple(map(sum, zip(belakang, depan))),
                     ", ".join("%d+%d" % pasang for pasang in zip(depan, belakang))))),
            (samping, (("Kubus tiap baris dijumlah", (sum(belakang), sum(depan)),
                        "%d dan %d kubus" % (sum(belakang), sum(depan))),
                       ("Hanya tumpukan paling kiri dilihat", (belakang[0], depan[0]),
                        "Tumpukan kiri: %d dan %d" % (belakang[0], depan[0])))),
            (total, (("Hanya tumpukan teratas dihitung", petak, "%s = %d" % (A.jumlah_teks((1,) * petak), petak)),
                     ("Persegi tampak depan dihitung", sum(muka), "%s = %d" % (A.jumlah_teks(muka), sum(muka))))))


def _tampak_sampel(rng):
    belakang, depan = rng.choice(_susunan_gambar())
    return {"belakang": belakang, "depan": depan, "klaim": tuple(rng.choice((0, 0, 1, 2)) for _ in range(4))}


def _tampak_jebakan(p):
    nilai = _tampak_nilai(p["belakang"], p["depan"])
    atas, muka, samping, kubus = (tuple(x[1] for x in salah) for _, salah in nilai)
    metode = (("Semua kubus dihitung", {0: atas[0], 1: muka[1], 2: samping[0]}),
              ("Hanya satu baris dilihat", {0: atas[1], 1: muka[0]}),
              ("Hanya tumpukan paling dekat dilihat", {2: samping[1], 3: kubus[0]}),
              ("Persegi yang tampak dikira kubus", {3: kubus[1]}))
    return A.jebakan_klaim(A.klaim_dari(nilai, p["klaim"]), tuple(b for b, _ in nilai), metode)


def _tampak_bangun(p):
    belakang, depan = p["belakang"], p["depan"]
    A.syarat_pola(_tampak_jebakan(p))
    nilai = _tampak_nilai(belakang, depan)
    cara = ("Petak yang terisi: %d" % nilai[0][0], "Tertinggi tiap lajur: %d, %d, %d" % nilai[1][0],
            "Tertinggi tiap baris: %d dan %d" % nilai[2][0],
            "%s = %d" % (A.jumlah_teks(belakang + depan), nilai[3][0]))
    return C.Bahan(
        tanya=_PENGANTAR + "Panah menunjukkan sisi depan. Pilih semua pernyataan yang benar.",
        pilihan=A.opsi_klaim(A.butir_klaim(nilai, p["klaim"], _POLA_TAMPAK, cara)),
        **_gambar_tampak(belakang, depan))


def _tampak_hitung(p):
    """Proyeksikan himpunan kubus ke tiap bidang."""
    kubus = _kubus_set(p["belakang"], p["depan"])
    samping = tuple(len({z for _, j, z in kubus if j == baris}) for baris in (1, 0))
    fakta = (len({(i, j) for i, j, _ in kubus}), _tinggi_depan(kubus), samping, len(kubus))
    klaim = A.klaim_dari(_tampak_nilai(p["belakang"], p["depan"]), p["klaim"])
    return tuple(k == v for k, v in zip(klaim, fakta))


# ---------- sudut pada garis lurus (bergambar) ----------

_HURUF = (("A", "B", "C", "D"), ("K", "L", "M", "N"), ("P", "Q", "R", "S"), ("E", "F", "G", "H"))
_SUDUT_MIN = 40
_O = (160, 150)
_TINGGI_SUDUT = 176


def _titik_sudut(jari: float, derajat: float) -> tuple:
    return bentuk._polar(_O, jari, derajat)


def _gambar_lurus(huruf: tuple, a: int, c: int) -> str:
    """Sinar ke 180°, 180−a, c, dan 0°; tiap besar sudut ditulis di dalam busurnya."""
    arah = (180, 180 - a, c, 0)
    isi = [bentuk.teks(_O[0], _O[1] + 20, "O")]
    for nama, derajat in zip(huruf, arah):
        isi.append(bentuk.garis(_O, _titik_sudut(124, derajat), "sinar"))
        x, y = _titik_sudut(140, derajat)
        isi.append(bentuk.teks(x, y + 5, nama))
    for jari, jari_teks, awal, akhir, tulis in ((76, 52, 180 - a, 180, "%d°" % a), (76, 52, 0, c, "%d°" % c),
                                               (90, 68, c, 180 - a, "?")):
        isi.append('<path d="%s" stroke="currentColor" stroke-width="1.6" fill="none"/>'
                   % bentuk._busur(_O, jari, awal, akhir))
        x, y = _titik_sudut(jari_teks, (awal + akhir) / 2)
        isi.append(bentuk.teks(x, y + 5, tulis))
    return "".join(isi)


def _lurus_sampel(rng):
    a, c = rng.randrange(_SUDUT_MIN, 101), rng.randrange(_SUDUT_MIN, 101)
    C.syarat(180 - a - c >= _SUDUT_MIN and a != c, "sudut terlalu sempit atau kembar")
    C.syarat((a + c) % 10 != 0, "pengurangan harus melewati puluhan")
    return {"a": a, "c": c, "huruf": rng.randrange(len(_HURUF)), "pilih": A.pilih_tiga(rng, 6)}


def _lurus_salah(p):
    a, c = p["a"], p["c"]
    besar, kecil = max(a, c), min(a, c)
    return (("Sudut kanan lupa dikurangkan", 180 - a, "180 − %d = %d" % (a, 180 - a)),
            ("Sudut kiri lupa dikurangkan", 180 - c, "180 − %d = %d" % (c, 180 - c)),
            ("Dua sudut hanya dijumlahkan", a + c, "%d + %d = %d" % (a, c, a + c)),
            ("Lupa meminjam saat mengurang", 190 - a - c, "180 − %d dihitung %d" % (a + c, 190 - a - c)),
            ("Dua sudut saling dikurangkan", besar - kecil, "%d − %d = %d" % (besar, kecil, besar - kecil)),
            ("Satu sudut malah ditambahkan", 180 - besar + kecil,
             "180 − %d + %d = %d" % (besar, kecil, 180 - besar + kecil)))


def _lurus_bangun(p):
    a, c, huruf = p["a"], p["c"], _HURUF[p["huruf"]]
    awal, kiri, kanan, akhir = huruf
    alt = ("Garis lurus %s%s melalui titik O. Sinar O%s dan O%s membagi sudut di atas garis. Sudut %sO%s %d°, "
           "sudut %sO%s %d°, dan sudut %sO%s ditanyakan." % (awal, akhir, kiri, kanan, awal, kiri, a,
                                                             kanan, akhir, c, kiri, kanan))
    return C.Bahan(
        tanya="Pada gambar, titik %s, O, dan %s terletak pada satu garis lurus. Berapa besar sudut %sO%s?"
              % (awal, akhir, kiri, kanan),
        pilihan=A.opsi_pg(180 - a - c, _lurus_salah(p), p["pilih"], lambda n: "%d°" % n),
        langkah=(("Besar sudut lurus", "sudut %sO%s = 180°" % (awal, akhir)),
                 ("Jumlah sudut diketahui", "%d° + %d° = %d°" % (a, c, a + c)),
                 ("Kurangi dari 180°", "180° − %d° = %d°" % (a + c, 180 - a - c))),
        gambar=A.bingkai(alt, _gambar_lurus(huruf, a, c), _TINGGI_SUDUT), alt=alt)


def _lurus_hitung(p):
    """Cacah derajat yang tidak dipakai kedua sudut."""
    return sum(1 for d in range(180) if p["c"] <= d < 180 - p["a"])


# ---------- pasangan sudut pembentuk siku-siku atau lurus ----------

_TARGET = ((90, "sudut siku-siku"), (180, "sudut lurus"))
_KARTON = ("karton", "kertas lipat", "kertas manila", "kertas warna")
_KELIRU_PASANGAN = {"tertukar": "Siku-siku dan lurus tertukar", "simpan": "Lupa menambah puluhan simpanan",
                    "seratus": "Siku dikira 100°, lurus 200°"}


def _jumlah_salah(jenis: str, target: int) -> int:
    if jenis == "tertukar":
        return 270 - target
    return target + 10 if jenis == "simpan" else (100 if target == 90 else 200)


def _simpan(a: int, b: int) -> bool:
    return a % 10 + b % 10 >= 10


def _pasangan(rng, jumlah: int, jenis: str) -> tuple:
    a = rng.randrange(12, jumlah - 11)
    b = jumlah - a
    C.syarat(a % 5 != 0 and (jenis != "simpan" or _simpan(a, b)), "angka terlalu mudah")
    return a, b, jenis


def _pasangan_sampel(rng):
    i = rng.randrange(len(_TARGET))
    target = _TARGET[i][0]
    benar = rng.choice((2, 2, 3))
    sah = tuple(_pasangan(rng, target, "benar") for _ in range(benar))
    salah = tuple(_pasangan(rng, _jumlah_salah(j, target), j)
                  for j in rng.sample(tuple(_KELIRU_PASANGAN), 4 - benar))
    C.syarat(len({frozenset(x[:2]) for x in sah + salah}) == 4, "pasangan kembar")
    return {"target": i, "opsi": sah + salah, "nama": rng.randrange(len(A.NAMA)), "karton": rng.randrange(len(_KARTON))}


def _pasangan_jebakan(p):
    target = _TARGET[p["target"]][0]
    seratus = _jumlah_salah("seratus", target)
    metode = (("Siku-siku dan lurus tertukar", lambda a, b: a + b == 270 - target),
              ("Lupa puluhan simpanan", lambda a, b: a + b - 10 * _simpan(a, b) == target),
              ("Siku dikira 100°, lurus 200°", lambda a, b: a + b == seratus),
              ("Hanya angka satuan diperiksa", lambda a, b: (a + b) % 10 == 0))
    return tuple((nama, tuple(cocok(a, b) for a, b, _ in p["opsi"])) for nama, cocok in metode)


def _pasangan_opsi(a: int, b: int, jenis: str) -> tuple:
    hitungan = "%d + %d = %d" % (a, b, a + b)
    keliru = () if jenis == "benar" else (_KELIRU_PASANGAN[jenis], hitungan)
    return "%d° dan %d°" % (a, b), jenis == "benar", keliru, "%d° + %d° = %d°" % (a, b, a + b)


def _pasangan_bangun(p):
    A.syarat_pola(_pasangan_jebakan(p))
    return C.Bahan(
        tanya="%s menggunting beberapa sudut dari %s. Dua sudut diletakkan berdampingan, titik sudutnya bertemu, "
              "tanpa bertumpuk. Pilih semua pasangan yang tepat membentuk %s."
              % (A.NAMA[p["nama"]], _KARTON[p["karton"]], _TARGET[p["target"]][1]),
        pilihan=A.opsi_klaim(tuple(_pasangan_opsi(*o) for o in p["opsi"])))


def _pasangan_hitung(p):
    """Periksa lewat sisa sudut: pasangan dari a harus b."""
    target = _TARGET[p["target"]][0]
    return tuple(target - a == b for a, b, _ in p["opsi"])


# ---------- sudut jarum jam ----------

_JAM = (1, 2, 3, 4, 5, 7, 8, 9, 10, 11)


def _jarak_angka(jam: int) -> int:
    return min(jam, 12 - jam)


def _jam_nilai(jam: int) -> tuple:
    j = _jarak_angka(jam)
    return (30 * j, (("Satu angka jam dihitung 5°", 5 * j, "%d × 5 = %d" % (j, 5 * j)),
                     ("Angka jam dianggap garis menit", 6 * j, "%d × 6 = %d" % (j, 6 * j)),
                     ("Satu angka jam dihitung 15°", 15 * j, "%d × 15 = %d" % (j, 15 * j))))


def _jam_sampel(rng):
    jam = tuple(rng.sample(_JAM, 3))
    C.syarat(len({_jarak_angka(j) for j in jam}) == 3, "dua waktu bersudut sama")
    return {"jam": jam, "klaim": tuple(rng.choice((0, 0, 0, 1, 2, 3)) for _ in range(3))}


def _jam_jebakan(p):
    nilai = tuple(map(_jam_nilai, p["jam"]))
    metode = tuple((nilai[0][1][m][0], {i: salah[m][1] for i, (_, salah) in enumerate(nilai)}) for m in range(3))
    return A.jebakan_klaim(A.klaim_dari(nilai, p["klaim"]), tuple(b for b, _ in nilai), metode)


def _jam_cara(jam: int) -> str:
    j = _jarak_angka(jam)
    selisih = "%d" % jam if j == jam else "(12 − %d)" % jam
    return "%s × 30° = %d°" % (selisih, 30 * j)


def _jam_bangun(p):
    A.syarat_pola(_jam_jebakan(p))
    pola = tuple("Pukul %02d.00, sudut terkecil antara kedua jarum jam adalah %%s°." % j for j in p["jam"])
    nilai = tuple(map(_jam_nilai, p["jam"]))
    return C.Bahan(
        tanya="Perhatikan sudut yang dibentuk jarum pendek dan jarum panjang jam. Tentukan benar atau salah untuk "
              "setiap pernyataan.",
        pilihan=A.opsi_klaim(A.butir_klaim(nilai, p["klaim"], pola, tuple(map(_jam_cara, p["jam"])))))


def _jam_hitung(p):
    """Hitung garis menit di antara kedua jarum; tiap garis 6°."""
    sudut = tuple(6 * min(sum(5 for _ in range(j)), sum(5 for _ in range(12 - j))) for j in p["jam"])
    klaim = A.klaim_dari(tuple(map(_jam_nilai, p["jam"])), p["klaim"])
    return tuple(k == v for k, v in zip(klaim, sudut))


CETAKAN = (
    C.Cetakan("tka_tampak_depan_kubus", MATERI_TAMPAK, "pg", _depan_sampel, _depan_bangun, _depan_hitung,
              lambda p: A.jebakan_pg(_depan_salah(p))),
    C.Cetakan("tka_tampak_tiga_arah", MATERI_TAMPAK, "banyak", _tampak_sampel, _tampak_bangun, _tampak_hitung,
              _tampak_jebakan),
    C.Cetakan("tka_sudut_garis_lurus", MATERI_SUDUT, "pg", _lurus_sampel, _lurus_bangun, _lurus_hitung,
              lambda p: A.jebakan_pg(_lurus_salah(p))),
    C.Cetakan("tka_sudut_pasangan", MATERI_SUDUT, "banyak", _pasangan_sampel, _pasangan_bangun, _pasangan_hitung,
              _pasangan_jebakan),
    C.Cetakan("tka_sudut_jarum_jam", MATERI_SUDUT, "bs", _jam_sampel, _jam_bangun, _jam_hitung, _jam_jebakan),
)
