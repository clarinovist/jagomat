"""Cetakan soal TKA kelompok Bilangan (2): pecahan-desimal-persen dan operasi pada pecahan."""
from __future__ import annotations

from fractions import Fraction
from math import gcd

import tka_cetak as C
from tka_cetak_bilangan import PEMBANDING, SEMUA_PECAHAN, kpk_banyak, orang, panggilan, teks_pecahan, wajib_pola

PERSEN = "Hubungan pecahan, desimal, dan persen"
TAMBAH = "Tambah dan kurang pecahan"
KALI = "Kali dan bagi pecahan dengan bilangan asli"


def _persen(nilai) -> str:
    return C.angka(nilai) + "%"


# --- persen sisa bagian ----------------------------------------------------------------------------

_KISAH_SISA = (
    "Di kebun Pak {pria}, {des} bagian ditanami cabai, {pec} bagian ditanami tomat, dan sisanya terung. "
    "Berapa persen bagian kebun yang ditanami terung?",
    "{nama} memakai {des} bagian uang sakunya untuk jajan dan {pec} bagian untuk membeli buku. "
    "Sisanya ditabung. Berapa persen uang saku yang ditabung?",
    "Di kelas {nama}, {des} bagian siswa ikut pramuka, {pec} bagian ikut menari, dan sisanya ikut melukis. "
    "Setiap siswa ikut satu kegiatan. Berapa persen siswa yang ikut melukis?",
    "Dari air satu ember, {nama} memakai {des} bagian untuk menyiram dan {pec} bagian untuk mencuci. "
    "Sisanya disimpan. Berapa persen air yang disimpan?",
)


def _sampel_sisa(rng):
    b = rng.choice((4, 5, 20, 25))
    a = rng.choice([x for x in range(1, b) if gcd(x, b) == 1])
    sepersepuluh = rng.randrange(1, 7)
    C.syarat(100 - 10 * sepersepuluh - a * 100 // b >= 5, "sisanya terlalu sedikit")
    return {"t": sepersepuluh, "a": a, "b": b, "kisah": rng.randrange(len(_KISAH_SISA)), **orang(rng)}


def _angka_sisa(p) -> tuple:
    """(persen desimal, persen pecahan, sisa)."""
    satu, dua = 10 * p["t"], p["a"] * 100 // p["b"]
    return satu, dua, 100 - satu - dua


def _opsi_persen(nilai: int, benar: bool = False, keliru: tuple = ()) -> C.Pilihan:
    return C.Pilihan(_persen(nilai), Fraction(nilai, 100), benar=benar, keliru=keliru)


def _bangun_sisa(p):
    satu, dua, sisa = _angka_sisa(p)
    salah_desimal, salah_penyebut = 100 - p["t"] - dua, 100 - satu - p["b"]
    des, pec = C.angka(Fraction(p["t"], 10)), C.pecahan(p["a"], p["b"])
    return C.Bahan(
        tanya=_KISAH_SISA[p["kisah"]].format(des=des, pec=pec, **panggilan(p)),
        pilihan=(
            _opsi_persen(sisa, benar=True),
            _opsi_persen(satu + dua, keliru=("Belum dikurangkan dari 100%",
                                             "%d%% + %d%% = %d%%" % (satu, dua, satu + dua))),
            _opsi_persen(salah_desimal, keliru=("%s dibaca %d%%" % (des, p["t"]),
                                                "100%% − %d%% − %d%% = %d%%" % (p["t"], dua, salah_desimal))),
            _opsi_persen(salah_penyebut, keliru=("Penyebut dijadikan persen",
                                                 "100%% − %d%% − %d%% = %d%%" % (satu, p["b"], salah_penyebut))),
        ),
        langkah=(("Ubah desimal ke persen", "%s = %d%%" % (des, satu)),
                 ("Ubah pecahan ke persen", "%s = %d%%" % (pec, dua)),
                 ("Kurangkan dari seluruhnya", "100%% − %d%% − %d%% = %d%%" % (satu, dua, sisa))))


def _hitung_sisa(p):
    petak = tuple(range(100))  # seratus petak; sepersepuluh = 10 petak
    sisa = petak[p["t"] * 10:]
    sisa = sisa[p["a"] * (len(petak) // p["b"]):]
    return Fraction(len(sisa), len(petak))


def _jebakan_sisa(p):
    satu, dua, _ = _angka_sisa(p)
    nilai = (("jumlah terpakai", satu + dua), ("desimal salah dibaca", 100 - p["t"] - dua),
             ("penyebut jadi persen", 100 - satu - p["b"]), ("pembilang jadi persen", 100 - satu - p["a"]),
             ("desimal saja dikurangi", 100 - satu), ("pecahan saja dikurangi", 100 - dua))
    return tuple((nama, Fraction(v, 100)) for nama, v in nilai)


# --- bentuk yang senilai (pilih semua) -------------------------------------------------------------

_BENTUK_SALAH = {
    "koma": ("desimal", lambda a, b: a + Fraction(b, 10), "Garis pecahan dibaca koma",
             lambda a, b: "%d + %d ÷ 10 = %s" % (a, b, C.angka(a + Fraction(b, 10)))),
    "urut desimal": ("desimal", lambda a, b: Fraction(10 * a + b, 100), "Angka atas dan bawah ditulis berurutan",
                     lambda a, b: "(%d × 10 + %d) ÷ 100 = %s" % (a, b, C.angka(Fraction(10 * a + b, 100)))),
    "urut persen": ("persen", lambda a, b: Fraction(10 * a + b, 100), "Angka atas bawah dijadikan persen",
                    lambda a, b: "(%d × 10 + %d) ÷ 100 = %d%%" % (a, b, 10 * a + b)),
    "pembilang persen": ("persen", lambda a, b: Fraction(a, 100), "Pembilang langsung jadi persen",
                         lambda a, b: "%d ÷ 100 = %d%%" % (a, a)),
    "pembilang desimal": ("desimal", lambda a, b: Fraction(a, 10), "Pembilang langsung jadi desimal",
                          lambda a, b: "%d ÷ 10 = %s" % (a, C.angka(Fraction(a, 10)))),
}


def _sampel_setara(rng):
    b = rng.choice((4, 5, 8))
    a = rng.choice([x for x in range(1, b) if gcd(x, b) == 1])
    benar = tuple(rng.sample(("desimal", "persen", "pecahan"), 2))
    salah = tuple(rng.sample(tuple(_BENTUK_SALAH), 2))
    p = {"a": a, "b": b, "benar": benar, "salah": salah, "kali": rng.randrange(2, 6),
         **orang(rng)}
    wajib_pola(_jebakan_setara(p))
    return p


def _isi_setara(p) -> tuple:
    """((bentuk, nilai, teks, jenis salah), ...) urut sebelum diacak."""
    a, b, m = p["a"], p["b"], p["kali"]
    nilai = Fraction(a, b)
    teks = {"desimal": C.angka(nilai), "persen": _persen(nilai * 100), "pecahan": C.pecahan(a * m, b * m)}
    hasil = tuple((bentuk, nilai, teks[bentuk], "") for bentuk in p["benar"])
    for jenis in p["salah"]:
        bentuk, ubah, _, _ = _BENTUK_SALAH[jenis]
        keliru = ubah(a, b)
        tulis = _persen(keliru * 100) if bentuk == "persen" else C.angka(keliru)
        hasil += ((bentuk, keliru, tulis, jenis),)
    return hasil


def _butir_setara(p, bentuk: str, nilai, teks: str, jenis: str) -> C.Pilihan:
    a, b, m = p["a"], p["b"], p["kali"]
    asli = "%d/%d" % (a, b)
    kunci = (bentuk, nilai)
    if jenis:
        _, _, ket, hitungan = _BENTUK_SALAH[jenis]
        tepat = _persen(Fraction(a * 100, b)) if bentuk == "persen" else C.angka(Fraction(a, b))
        return C.Pilihan(teks, kunci, keliru=(ket, hitungan(a, b)), cara="%s = %s, bukan %s" % (asli, tepat, teks))
    cara = {"desimal": "%d ÷ %d = %s" % (a, b, teks),
            "persen": "%d × 100%% ÷ %d = %s" % (a, b, teks),
            "pecahan": "(%d × %d)/(%d × %d) = %s" % (a, m, b, m, teks)}[bentuk]
    return C.Pilihan(teks, kunci, benar=True, cara=cara)


def _bangun_setara(p):
    return C.Bahan(
        tanya="%s sudah membaca %d/%d bagian dari sebuah buku cerita. Pilih semua bentuk yang senilai "
              "dengan %d/%d." % (p["nama"], p["a"], p["b"], p["a"], p["b"]),
        pilihan=tuple(_butir_setara(p, *isi) for isi in _isi_setara(p)))


def _hitung_setara(p):
    def nilai_teks(teks):
        if teks.endswith("%"):
            return Fraction(teks[:-1].replace(",", ".")) / 100
        return Fraction(teks.replace(",", "."))

    asli = Fraction(p["a"], p["b"])
    return tuple(nilai_teks(isi[2]) == asli for isi in _isi_setara(p))


def _jebakan_setara(p):
    asli = Fraction(p["a"], p["b"])
    hasil = ()
    for nama, (_, ubah, _, _) in _BENTUK_SALAH.items():
        yakin = ubah(p["a"], p["b"])
        jawab = tuple(nilai == asli if bentuk == "pecahan" else nilai == yakin
                      for bentuk, nilai, _, _ in _isi_setara(p))
        hasil += ((nama, jawab),)
    return hasil


# --- membandingkan desimal, pecahan, persen --------------------------------------------------------

_TIM = ("Tim Mawar", "Tim Melati", "Tim Kenanga")
_KISAH_CAT = (
    ("Tiga tim mengecat pagar yang sama panjang.", "sudah mengecat", "mengecat"),
    ("Tiga tim menanam bibit di lahan yang sama luas.", "sudah menanami", "menanami"),
    ("Tiga tim membersihkan halaman yang sama luas.", "sudah membersihkan", "membersihkan"),
)
_CARA_NILAI = (
    ("desimal salah", lambda t, a, b, q: (t, Fraction(100 * a, b), q), "Desimal satu angka dibaca satuan persen"),
    ("pecahan digabung", lambda t, a, b, q: (10 * t, int("%d%d" % (a, b)), q), "Angka pecahan digabung"),
    ("pembilang persen", lambda t, a, b, q: (10 * t, a, q), "Pembilang langsung jadi persen"),
    ("angka saja", lambda t, a, b, q: (t, a, q), "Hanya membandingkan angkanya"),
)


_PECAHAN_TIM = tuple((a, b) for b in (4, 5, 20, 25) for a in range(1, b)
                     if gcd(a, b) == 1 and 40 <= Fraction(100 * a, b) <= 95)


def _sampel_cat(rng):
    a, b = rng.choice(_PECAHAN_TIM)
    p = {"t": rng.randrange(4, 10), "a": a, "b": b,
         "q": rng.randrange(41, 96), "kisah": rng.randrange(len(_KISAH_CAT)),
         "arah": tuple(rng.choice((">", "<")) for _ in range(3))}
    C.syarat(len(set(_nilai_cat(p))) == 3, "bagian tim kembar")
    wajib_pola(_jebakan_cat(p))
    return p


def _nilai_cat(p) -> tuple:
    return (Fraction(10 * p["t"]), Fraction(100 * p["a"], p["b"]), Fraction(p["q"]))


_PASANGAN = ((0, 1), (1, 2), (2, 0))


def _butir_cat(p, i: int, j: int, arah: str) -> C.Pilihan:
    _, _, kerja = _KISAH_CAT[p["kisah"]]
    banding = PEMBANDING[arah]
    nilai = _nilai_cat(p)
    kata = "lebih banyak" if arah == ">" else "lebih sedikit"
    teks = "%s %s %s daripada %s." % (_TIM[i], kerja, kata, _TIM[j])
    tanda = ">" if nilai[i] > nilai[j] else "<"
    cara = "%s %s %s" % (_persen(nilai[i]), tanda, _persen(nilai[j]))
    if banding(nilai[i], nilai[j]):
        return C.Pilihan(teks, (i, arah, j), benar=True, cara=cara)
    for nama, baca, ket in _CARA_NILAI:
        yakin = baca(p["t"], p["a"], p["b"], p["q"])
        if banding(yakin[i], yakin[j]):
            alasan = "dibaca %s %s %s" % (_persen(yakin[i]), arah, _persen(yakin[j]))
            return C.Pilihan(teks, (i, arah, j), keliru=(ket, alasan), cara=cara)
    raise C.ParameterTidakSah("pernyataan salah ini tidak menjebak")


def _bangun_cat(p):
    pembuka, sudah, _ = _KISAH_CAT[p["kisah"]]
    return C.Bahan(
        tanya="%s %s %s %s bagian, %s %s bagian, dan %s %s. Tentukan benar atau salah setiap "
              "pernyataan berikut." % (pembuka, _TIM[0], sudah, C.angka(Fraction(p["t"], 10)), _TIM[1],
                                       C.pecahan(p["a"], p["b"]), _TIM[2], _persen(p["q"])),
        pilihan=tuple(_butir_cat(p, i, j, arah) for (i, j), arah in zip(_PASANGAN, p["arah"])))


def _hitung_cat(p):
    petak = (p["t"] * 10, len(range(0, p["a"] * 100, p["b"])), p["q"])  # banyak petak terisi dari 100
    return tuple(petak[i] > petak[j] if arah == ">" else petak[i] < petak[j]
                 for (i, j), arah in zip(_PASANGAN, p["arah"]))


def _jebakan_cat(p):
    hasil = ()
    for nama, baca, _ in _CARA_NILAI:
        yakin = baca(p["t"], p["a"], p["b"], p["q"])
        hasil += ((nama, tuple(PEMBANDING[arah](yakin[i], yakin[j])
                               for (i, j), arah in zip(_PASANGAN, p["arah"]))),)
    return hasil


# --- sisa bagian (tambah dan kurang) ---------------------------------------------------------------

_KISAH_BAGIAN = (
    "Di kebun Bu {wanita}, {x} bagian ditanami bayam, {y} bagian ditanami kangkung, dan sisanya cabai. "
    "Berapa bagian kebun yang ditanami cabai?",
    "{nama} membaca {x} bagian sebuah buku pada hari Sabtu dan {y} bagian pada hari Minggu. "
    "Berapa bagian buku yang belum ia baca?",
    "Pak {pria} mengecat {x} bagian dinding dengan cat putih dan {y} bagian dengan cat biru. "
    "Berapa bagian dinding yang belum dicat?",
    "Ibu {wanita} memberikan {x} bagian kue kepada tetangga dan {y} bagian kepada saudara. "
    "Berapa bagian kue yang masih ada?",
)


def _sampel_bagian(rng):
    b, d = rng.sample((3, 4, 5, 6, 8), 2)
    a = rng.choice([x for x in range(1, b) if gcd(x, b) == 1])
    c = rng.choice([x for x in range(1, d) if gcd(x, d) == 1])
    C.syarat(Fraction(a, b) + Fraction(c, d) < 1, "melebihi satu")
    C.syarat(b + d > a + c, "pengecoh tidak wajar")
    return {"a": a, "b": b, "c": c, "d": d, "kisah": rng.randrange(len(_KISAH_BAGIAN)), **orang(rng)}


def _langkah_akhir(satuan: int, terpakai: int, sisa: Fraction) -> str:
    mentah = C.pecahan(satuan - terpakai, satuan)
    teks = "%d/%d − %d/%d = %s" % (satuan, satuan, terpakai, satuan, mentah)
    return teks if teks_pecahan(sisa) == mentah else "%s = %s" % (teks, teks_pecahan(sisa))


def _salah_bagian(p) -> tuple:
    a, b, c, d = p["a"], p["b"], p["c"], p["d"]
    s = kpk_banyak((b, d))
    atas, bawah = a + c, b + d
    terpakai = Fraction(a, b) + Fraction(c, d)
    return (
        (teks_pecahan(terpakai), terpakai, ("Belum dikurangkan dari 1",
                                            "%d/%d + %d/%d = %s" % (a, b, c, d, teks_pecahan(terpakai)))),
        (C.pecahan(bawah - atas, bawah), 1 - Fraction(atas, bawah),
         ("Penyebut ikut dijumlahkan", "1 − (%d + %d)/(%d + %d) = %d/%d" % (a, c, b, d, bawah - atas, bawah))),
        (C.pecahan(s - atas, s), Fraction(s - atas, s),
         ("Pembilang tidak disesuaikan", "1 − (%d + %d)/%d = %d/%d" % (a, c, s, s - atas, s))),
    )


def _bangun_bagian(p):
    a, b, c, d = p["a"], p["b"], p["c"], p["d"]
    s = kpk_banyak((b, d))
    x, y = a * s // b, c * s // d
    sisa = 1 - Fraction(a, b) - Fraction(c, d)
    return C.Bahan(
        tanya=_KISAH_BAGIAN[p["kisah"]].format(x=C.pecahan(a, b), y=C.pecahan(c, d), **panggilan(p)),
        pilihan=(C.Pilihan(teks_pecahan(sisa), sisa, benar=True),)
        + tuple(C.Pilihan(t, v, keliru=kl) for t, v, kl in _salah_bagian(p)),
        langkah=(("Samakan penyebut jadi %d" % s, "%d/%d = %d/%d, %d/%d = %d/%d" % (a, b, x, s, c, d, y, s)),
                 ("Jumlahkan yang terpakai", "%d/%d + %d/%d = %d/%d" % (x, s, y, s, x + y, s)),
                 ("Kurangkan dari seluruhnya", _langkah_akhir(s, x + y, sisa))))


def _hitung_bagian(p):
    satuan = p["b"] * p["d"]  # kebun dipotong jadi petak sekecil ini
    petak = set(range(satuan))
    terpakai = set(range(p["a"] * p["d"])) | set(range(p["a"] * p["d"], p["a"] * p["d"] + p["c"] * p["b"]))
    return Fraction(len(petak - terpakai), satuan)


def _jebakan_bagian(p):
    a, b, c, d = p["a"], p["b"], p["c"], p["d"]
    s = kpk_banyak((b, d))
    return (("belum dikurangkan", Fraction(a, b) + Fraction(c, d)), ("lurus", 1 - Fraction(a + c, b + d)),
            ("pembilang tetap", 1 - Fraction(a + c, s)), ("satu saja", 1 - Fraction(a, b)),
            ("lurus tanpa kurang", Fraction(a + c, b + d)))


CETAKAN_PERSEN = (
    C.Cetakan("tka_persen_sisa", PERSEN, "pg", _sampel_sisa, _bangun_sisa, _hitung_sisa, _jebakan_sisa),
    C.Cetakan("tka_persen_setara", PERSEN, "banyak", _sampel_setara, _bangun_setara, _hitung_setara,
              _jebakan_setara),
    C.Cetakan("tka_persen_banding", PERSEN, "bs", _sampel_cat, _bangun_cat, _hitung_cat, _jebakan_cat),
)


# --- dua benda pecahan: benar atau salah (tambah dan kurang) ---------------------------------------

_KISAH_DUA = (
    ("{nama} mempunyai pita merah {x} meter dan pita biru {y} meter.",
     ("Jika kedua pita disambung tanpa bertumpuk, panjangnya {v} meter.",
      "Pita merah lebih panjang {v} meter daripada pita biru.",
      "Jika pita merah dipakai {z} meter, sisa pita merah {v} meter.")),
    ("Ibu {wanita} mempunyai {x} liter susu dan {y} liter santan.",
     ("Jika susu dan santan dicampur, banyaknya {v} liter.",
      "Susu lebih banyak {v} liter daripada santan.",
      "Jika susu dipakai {z} liter, sisa susu {v} liter.")),
    ("Pak {pria} memanen {x} kuintal jagung dan {y} kuintal kacang.",
     ("Jagung dan kacang yang dipanen seluruhnya {v} kuintal.",
      "Jagung lebih berat {v} kuintal daripada kacang.",
      "Jika jagung dijual {z} kuintal, sisa jagung {v} kuintal.")),
)
_KET_DUA = {
    "lurus": "Atas dan bawah dihitung lurus",
    "tetap": "Pembilang tidak disesuaikan",
    "satu": "Hanya satu pembilang disesuaikan",
    "jumlah": "Dijumlah, padahal harus dikurang",
}
SEMUA_DUA = tuple(f for f in SEMUA_PECAHAN if f[1] <= 8)


def _operan(p, i: int) -> tuple:
    """(kiri, kanan, tanda) untuk pernyataan ke-i."""
    return ((p["x"], p["y"], 1), (p["x"], p["y"], -1), (p["x"], p["z"], -1))[i]


def _benar_dua(p, i: int) -> Fraction:
    kiri, kanan, tanda = _operan(p, i)
    return Fraction(*kiri) + tanda * Fraction(*kanan)


def _cara_dua(nama: str, kiri: tuple, kanan: tuple, tanda: int) -> tuple:
    """(hasil menurut cara salah, hitungan kelirunya)."""
    (a, b), (c, d) = kiri, kanan
    s = kpk_banyak((b, d))
    op = "+" if tanda > 0 else "−"
    if nama == "jumlah":
        hasil = Fraction(a, b) + Fraction(c, d)
        return hasil, "%d/%d + %d/%d = %s" % (a, b, c, d, teks_pecahan(hasil))
    if nama == "lurus":
        atas = (a, c) if tanda > 0 or a >= c else (c, a)
        bawah = (b, d) if tanda > 0 or b >= d else (d, b)
        pembilang, penyebut = atas[0] + tanda * atas[1], bawah[0] + tanda * bawah[1]
        teks = "(%d %s %d)/(%d %s %d) = %d/%d" % (atas[0], op, atas[1], bawah[0], op, bawah[1], pembilang, penyebut)
        return Fraction(pembilang, penyebut), teks
    pertama, kedua = (a * s // b if nama == "satu" else a), c
    if tanda < 0 and pertama < kedua:
        pertama, kedua = kedua, pertama
    pembilang = pertama + tanda * kedua
    return Fraction(pembilang, s), "(%d %s %d)/%d = %d/%d" % (pertama, op, kedua, s, pembilang, s)


def _sampel_dua(rng):
    tiga = rng.sample(SEMUA_DUA, 3)
    C.syarat(len({m for _, m in tiga}) == 3 and len({Fraction(*f) for f in tiga}) == 3, "pecahan terlalu mirip")
    x, y, z = sorted(tiga, key=lambda f: -Fraction(*f))
    y, z = rng.sample((y, z), 2)
    p = {"x": x, "y": y, "z": z, "kisah": rng.randrange(len(_KISAH_DUA)), **orang(rng)}
    benar = rng.sample(range(3), rng.choice((1, 2)))
    klaim = ()
    for i in range(3):
        if i in benar:
            klaim += ((_benar_dua(p, i), ""),)
            continue
        nama = rng.choice(("lurus", "tetap", "satu") + (("jumlah",) if i else ()))
        nilai = _cara_dua(nama, *_operan(p, i))[0]
        C.syarat(nilai > 0 and nilai != _benar_dua(p, i), "cara salah tidak menghasilkan angka yang berguna")
        klaim += ((nilai, nama),)
    hasil = {**p, "klaim": klaim}
    wajib_pola(_jebakan_dua(hasil))
    return hasil


def _butir_dua(p, i: int, templat: str) -> C.Pilihan:
    nilai, nama = p["klaim"][i]
    kiri, kanan, tanda = _operan(p, i)
    s = kpk_banyak((kiri[1], kanan[1]))
    atas, bawah = kiri[0] * s // kiri[1], kanan[0] * s // kanan[1]
    cara = "%d/%d %s %d/%d = %d/%d" % (atas, s, "+" if tanda > 0 else "−", bawah, s, atas + tanda * bawah, s)
    teks = templat.format(v=C.campuran(nilai), z=C.pecahan(*p["z"]))
    if not nama:
        return C.Pilihan(teks, (i, nilai), benar=True, cara=cara)
    return C.Pilihan(teks, (i, nilai), keliru=(_KET_DUA[nama], _cara_dua(nama, kiri, kanan, tanda)[1]), cara=cara)


def _bangun_dua(p):
    pembuka, templat = _KISAH_DUA[p["kisah"]]
    isi = pembuka.format(x=C.pecahan(*p["x"]), y=C.pecahan(*p["y"]), **panggilan(p))
    return C.Bahan(
        tanya="%s Tentukan benar atau salah setiap pernyataan berikut." % isi,
        pilihan=tuple(_butir_dua(p, i, t) for i, t in enumerate(templat)))


def _hitung_dua(p):
    def cocok(i):
        kiri, kanan, tanda = _operan(p, i)
        satuan = kiri[1] * kanan[1] * p["klaim"][i][0].denominator  # satuan terkecil bersama
        jumlah = kiri[0] * (satuan // kiri[1]) + tanda * kanan[0] * (satuan // kanan[1])
        klaim = p["klaim"][i][0]
        return jumlah == klaim.numerator * (satuan // klaim.denominator)

    return tuple(cocok(i) for i in range(3))


def _jebakan_dua(p):
    return tuple((nama, tuple(p["klaim"][i][0] == _cara_dua(nama, *_operan(p, i))[0] for i in range(3)))
                 for nama in ("lurus", "tetap", "satu", "jumlah"))


# --- kali dengan bilangan asli: sisa bahan ---------------------------------------------------------

_KISAH_BAHAN = (
    ("Ibu {wanita} mempunyai {w} kg tepung. Satu loyang kue memerlukan {x} kg tepung. Ibu membuat {n} loyang. "
     "Berapa kg tepung yang tersisa?", "kg"),
    ("{nama} mempunyai {w} liter susu. Satu teko es susu cokelat memerlukan {x} liter susu. Ia membuat {n} teko. "
     "Berapa liter susu yang tersisa?", "liter"),
    ("{nama} mempunyai {w} meter pita. Satu kado memerlukan {x} meter pita. Ia membungkus {n} kado. "
     "Berapa meter pita yang tersisa?", "meter"),
    ("Pak {pria} mempunyai {w} meter kain. Satu serbet memerlukan {x} meter kain. Ia membuat {n} serbet. "
     "Berapa meter kain yang tersisa?", "meter"),
)


def _sampel_bahan(rng):
    b = rng.choice((3, 4, 5, 8))
    a = rng.choice([x for x in range(1, b) if gcd(x, b) == 1])
    n, w = rng.randrange(2, 8), rng.randrange(2, 7)
    C.syarat(Fraction(n * a, b) < w and Fraction(a + n, b) < w, "bahan tidak cukup")
    return {"a": a, "b": b, "n": n, "w": w, "kisah": rng.randrange(len(_KISAH_BAHAN)), **orang(rng)}


def _bangun_bahan(p):
    a, b, n, w = p["a"], p["b"], p["n"], p["w"]
    kisah, satuan = _KISAH_BAHAN[p["kisah"]]
    pakai = Fraction(n * a, b)
    salah = (
        (pakai, ("Baru menghitung yang terpakai", "%d × %d/%d = %s" % (n, a, b, teks_pecahan(pakai)))),
        (w - Fraction(a, n * b), ("Bilangan asli dikali ke penyebut",
                                  "%d − %d/(%d × %d) = %s" % (w, a, n, b, teks_pecahan(w - Fraction(a, n * b))))),
        (w - Fraction(a + n, b), ("Pembilang ditambah, bukan dikali",
                                  "%d − (%d + %d)/%d = %s" % (w, a, n, b, teks_pecahan(w - Fraction(a + n, b))))),
    )
    opsi = lambda v, **lain: C.Pilihan("%s %s" % (C.campuran(v), satuan), v, **lain)
    return C.Bahan(
        tanya=kisah.format(w=w, x=C.pecahan(a, b), n=n, **panggilan(p)),
        pilihan=(opsi(w - pakai, benar=True),) + tuple(opsi(v, keliru=kl) for v, kl in salah),
        langkah=(("Bahan yang dipakai", "%d × %d/%d = %s" % (n, a, b, teks_pecahan(pakai))),
                 ("Kurangkan dari persediaan",
                  "%d − %s = %s" % (w, teks_pecahan(pakai), teks_pecahan(w - pakai)))))


def _hitung_bahan(p):
    sisa = Fraction(p["w"])
    for _ in range(p["n"]):
        sisa -= Fraction(p["a"], p["b"])
    return sisa


def _jebakan_bahan(p):
    a, b, n, w = p["a"], p["b"], p["n"], p["w"]
    return (("baru terpakai", Fraction(n * a, b)), ("penyebut dikali", w - Fraction(a, n * b)),
            ("pembilang ditambah", w - Fraction(a + n, b)), ("atas bawah dikali", w - Fraction(a, b)),
            ("pengurangan lupa", Fraction(w)))


# --- bagi dengan bilangan asli: beberapa bagian ----------------------------------------------------

# (cerita, satuan, penyebut yang lazim untuk bendanya, satu bagian paling banyak)
_KISAH_BAGI = (
    ("{nama} mempunyai tali sepanjang {x} meter. Tali itu dipotong menjadi {n} bagian sama panjang. "
     "Ia memakai {k} bagian. Berapa meter tali yang ia pakai?", "meter", (2, 3, 4, 5), Fraction(1)),
    ("Ibu {wanita} mempunyai {x} kg gula. Gula itu dibagi sama berat ke dalam {n} kantong. Sebanyak {k} kantong "
     "dipakai untuk memasak. Berapa kg gula yang dipakai?", "kg", (2, 4), Fraction(1)),
    ("{nama} membuat {x} liter es jeruk. Es itu dituang sama banyak ke dalam {n} gelas. Teman-temannya "
     "meminum {k} gelas. Berapa liter es jeruk yang diminum?", "liter", (2, 4, 5), Fraction(1, 2)),
)


def _sampel_bagi(rng):
    kisah = rng.randrange(len(_KISAH_BAGI))
    _, _, penyebut, maks = _KISAH_BAGI[kisah]
    b = rng.choice(penyebut)
    a = rng.choice([x for x in range(b + 1, 4 * b) if gcd(x, b) == 1])
    n = rng.randrange(3, 9)
    C.syarat(Fraction(1, 8) <= Fraction(a, b * n) <= maks, "ukuran satu bagian tidak wajar")
    return {"a": a, "b": b, "n": n, "k": rng.randrange(2, n), "kisah": kisah, **orang(rng)}


def _bangun_bagi(p):
    a, b, n, k = p["a"], p["b"], p["n"], p["k"]
    kisah, satuan = _KISAH_BAGI[p["kisah"]][:2]
    satu = Fraction(a, b * n)
    sisa = (n - k) * satu
    salah = (
        (satu, ("Baru menghitung satu bagian", "%d/%d ÷ %d = %s" % (a, b, n, teks_pecahan(satu)))),
        (Fraction(a, b * k), ("Dibagi banyak bagian yang dipakai",
                              "%d/%d ÷ %d = %s" % (a, b, k, teks_pecahan(Fraction(a, b * k))))),
        (sisa, ("Yang dihitung bagian sisanya",
                "(%d − %d) × %s = %s" % (n, k, teks_pecahan(satu), teks_pecahan(sisa)))),
    )
    opsi = lambda v, **lain: C.Pilihan("%s %s" % (C.campuran(v), satuan), v, **lain)
    return C.Bahan(
        tanya=kisah.format(x=C.campuran(Fraction(a, b)), n=n, k=k, **panggilan(p)),
        pilihan=(opsi(k * satu, benar=True),) + tuple(opsi(v, keliru=kl) for v, kl in salah),
        langkah=(("Banyaknya satu bagian", "%d/%d ÷ %d = %s" % (a, b, n, teks_pecahan(satu))),
                 ("Ambil %d bagian" % k, "%d × %s = %s" % (k, teks_pecahan(satu), teks_pecahan(k * satu)))))


def _hitung_bagi(p):
    satuan = p["b"] * p["n"]  # satu utuh dipotong sekecil ini
    petak = tuple(range(p["a"] * p["n"]))
    bagian = tuple(petak[i::p["n"]] for i in range(p["n"]))
    return Fraction(sum(len(x) for x in bagian[:p["k"]]), satuan)


def _jebakan_bagi(p):
    a, b, n, k = p["a"], p["b"], p["n"], p["k"]
    return (("satu bagian", Fraction(a, b * n)), ("belum dibagi", Fraction(k * a, b)),
            ("dikali", Fraction(k * a * n, b)), ("sisanya", Fraction((n - k) * a, b * n)),
            ("dibagi lalu tidak diambil", Fraction(a, b * k)))


# --- pilih semua hitungan yang hasilnya sama -------------------------------------------------------

_CARA_HITUNG = (
    ("atas bawah dikali", lambda op, x, n: x if op == "×" else x / n),
    ("bagi jadi kali", lambda op, x, n: x * n),
    ("asli ke penyebut", lambda op, x, n: x / n),
)
_KET_HITUNG = ("Penyebut ikut dikali", "Pembagian dikerjakan sebagai kali", "Bilangan asli dikali ke penyebut")


def _hasil_asli(op: str, x: Fraction, n: int) -> Fraction:
    return x * n if op == "×" else x / n


def _sampel_hitung(rng):
    s = rng.choice((2, 3, 4, 5, 6))
    t = Fraction(rng.choice([x for x in range(1, s) if gcd(x, s) == 1]), s)
    n = tuple(rng.sample((2, 3, 4, 5), 4))
    benar = (("×", t / n[0], n[0]), ("÷", t * n[1], n[1]))
    salah = (("×", t, n[2]), ("÷", t / n[3], n[3]), ("×", t * n[2], n[2]))
    if rng.random() < 0.3:
        opsi = benar + (("×", t / n[2], n[2]), rng.choice(salah[:2]))
    else:
        opsi = benar + tuple(rng.sample(salah, 2))
    C.syarat(all(x.denominator > 1 for _, x, _ in opsi), "bilangan yang dihitung harus pecahan")
    C.syarat(len({(op, x, m) for op, x, m in opsi}) == 4, "hitungan kembar")
    p = {"t": t, "opsi": opsi}
    wajib_pola(_jebakan_hitung(p))
    return p


def _keliru_hitung(t: Fraction, op: str, x: Fraction, n: int) -> tuple:
    a, b = x.numerator, x.denominator
    hitungan = ("(%d × %d)/(%d × %d) = %s" % (a, n, b, n, t) if op == "×" else "%s × %d = %s" % (x, n, t),
                "%s × %d = %s" % (x, n, t),
                "%d/(%d × %d) = %s" % (a, b, n, t))
    for ket, teks, (_, cara) in zip(_KET_HITUNG, hitungan, _CARA_HITUNG):
        if cara(op, x, n) == t:
            return ket, teks
    raise C.ParameterTidakSah("pilihan salah ini tidak menjebak")


def _butir_hitung(t: Fraction, op: str, x: Fraction, n: int) -> C.Pilihan:
    teks = "%s %s %d" % (x, op, n)
    hasil = _hasil_asli(op, x, n)
    if hasil == t:
        return C.Pilihan(teks, (op, x, n), benar=True, cara="%s = %s" % (teks, hasil))
    return C.Pilihan(teks, (op, x, n), keliru=_keliru_hitung(t, op, x, n),
                     cara="%s = %s, bukan %s" % (teks, hasil, t))


def _bangun_hitung(p):
    return C.Bahan(
        tanya="Pilih semua hitungan yang hasilnya %s." % p["t"],
        pilihan=tuple(_butir_hitung(p["t"], *o) for o in p["opsi"]))


def _hitung_hitung(p):
    def benar(op, x, n):
        if op == "×":
            return sum((x for _ in range(n)), Fraction(0)) == p["t"]
        return sum((p["t"] for _ in range(n)), Fraction(0)) == x  # hasil bagi diulang n kali = asalnya

    return tuple(benar(*o) for o in p["opsi"])


def _jebakan_hitung(p):
    return tuple((nama, tuple(cara(*o) == p["t"] for o in p["opsi"])) for nama, cara in _CARA_HITUNG)


CETAKAN = CETAKAN_PERSEN + (
    C.Cetakan("tka_pecahan_sisa", TAMBAH, "pg", _sampel_bagian, _bangun_bagian, _hitung_bagian, _jebakan_bagian),
    C.Cetakan("tka_pecahan_dua_benda", TAMBAH, "bs", _sampel_dua, _bangun_dua, _hitung_dua, _jebakan_dua),
    C.Cetakan("tka_kali_sisa_bahan", KALI, "pg", _sampel_bahan, _bangun_bahan, _hitung_bahan, _jebakan_bahan),
    C.Cetakan("tka_bagi_ambil", KALI, "pg", _sampel_bagi, _bangun_bagi, _hitung_bagi, _jebakan_bagi),
    C.Cetakan("tka_kali_bagi_pilih", KALI, "banyak", _sampel_hitung, _bangun_hitung, _hitung_hitung,
              _jebakan_hitung),
)
