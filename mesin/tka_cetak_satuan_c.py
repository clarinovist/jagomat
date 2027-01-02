"""Cetakan soal TKA kelompok Satuan: waktu dan kecepatan (pembantu bersama ada di `tka_cetak_satuan`)."""
from __future__ import annotations

from fractions import Fraction

import tka_cetak as C
import tka_gambar
import tka_gambar_bentuk as bentuk
from tka_cetak_satuan import (NAMA, Slot, cetakan_konversi, dengan_satuan, klaim_dari, opsi_pg, pernyataan,
                              pilih_mode, pola_jebakan)

MATERI_WAKTU = "Waktu"
MATERI_SATUAN_WAKTU = "Hubungan satuan waktu"
MATERI_KECEPATAN = "Kecepatan"


def _jam(menit: int) -> str:
    return "%02d.%02d" % divmod(menit, 60)


def _pukul(menit: int) -> str:
    return "pukul " + _jam(menit)


def _angka_jam(menit: int) -> int:
    """Jam dibaca sebagai bilangan biasa (08.15 -> 815), seperti anak yang memakai dasar 100."""
    return menit // 60 * 100 + menit % 60


# --- waktu berangkat ----------------------------------------------------------

# (nama acara, sebutan singkatnya)
_ACARA = (("Les renang", "les"), ("Latihan tari", "latihan"), ("Pertandingan futsal", "pertandingan"),
          ("Kegiatan pramuka", "kegiatan"), ("Lomba menggambar", "lomba"))


def _sampel_berangkat(rng):
    mulai = rng.randrange(7, 17) * 60 + rng.choice((0, 10, 15, 20, 30))
    jalan, awal = rng.randrange(20, 56, 5), rng.choice((5, 10, 15))
    C.syarat(0 < jalan + awal - mulai % 60 < 60, "pengurangan harus melewati jam penuh")
    return {"mulai": mulai, "jalan": jalan, "awal": awal, "acara": rng.randrange(len(_ACARA)),
            "nama": rng.randrange(len(NAMA))}


def _menit_terbalik(p) -> int:
    """Jam dikurangi satu, lalu menitnya dikurangkan terbalik."""
    return (p["mulai"] // 60 - 1) * 60 + p["jalan"] + p["awal"] - p["mulai"] % 60


def _salah_berangkat(p) -> tuple:
    mulai, jalan, awal = p["mulai"], p["jalan"], p["awal"]
    total, terbalik = jalan + awal, _menit_terbalik(p)
    return (
        (mulai - jalan, "Lupa ingin tiba lebih awal",
         "pukul %s − %d menit = %s" % (_jam(mulai), jalan, _jam(mulai - jalan))),
        (mulai - jalan + awal, "Datang lebih awal malah ditambahkan",
         "pukul %s − %d + %d menit = %s" % (_jam(mulai), jalan, awal, _jam(mulai - jalan + awal))),
        (terbalik, "Menit dikurangkan terbalik",
         "menit %d − %02d = %d, jadi %s" % (total, mulai % 60, total - mulai % 60, _jam(terbalik))))


def _bangun_berangkat(p):
    mulai, jalan, awal, nama = p["mulai"], p["jalan"], p["awal"], NAMA[p["nama"]]
    total = jalan + awal
    return C.Bahan(
        tanya="%s dimulai pukul %s. %s ingin tiba %d menit sebelum %s dimulai. Perjalanan dari rumah memakan waktu "
              "%d menit. Paling lambat pukul berapa %s harus berangkat?"
              % (_ACARA[p["acara"]][0], _jam(mulai), nama, awal, _ACARA[p["acara"]][1], jalan, nama),
        pilihan=opsi_pg(_pukul, mulai - total, _salah_berangkat(p)),
        langkah=(("Waktu yang diperlukan", "%d + %d = %d menit" % (jalan, awal, total)),
                 ("Mundur dari jam mulai", "%s − %d menit = %s" % (_jam(mulai), total, _jam(mulai - total)))))


def _hitung_berangkat(p):
    waktu = p["mulai"]
    for _ in range(p["awal"] + p["jalan"]):
        waktu -= 1
    return waktu


def _jebakan_berangkat(p):
    mulai, jalan, awal = p["mulai"], p["jalan"], p["awal"]
    return (("tanpa datang awal", mulai - jalan), ("tanpa perjalanan", mulai - awal),
            ("ditambah", mulai + jalan + awal), ("datang awal ditambah", mulai - jalan + awal),
            ("menit terbalik", _menit_terbalik(p)))


# --- jadwal kegiatan ----------------------------------------------------------

_KEGIATAN = ("Senam", "Membaca", "Kerja bakti", "Menari", "Melukis", "Berkebun", "Mendongeng")
_CARA_JADWAL = ("seratus", "terbalik", "jeda")


def _lama_seratus(a: int, b: int) -> int:
    return _angka_jam(b) - _angka_jam(a)


def _lama_terbalik(a: int, b: int) -> int:
    return (b // 60 - a // 60) * 60 + abs(b % 60 - a % 60)


def _tabel_jadwal(waktu: tuple) -> dict:
    """(lama kegiatan 1, selisih kegiatan 2 dan 3, rentang seluruhnya) menurut tiap cara."""
    def menurut(lama):
        return (lama(*waktu[0]), lama(*waktu[1]) - lama(*waktu[2]), lama(waktu[0][0], waktu[2][1]))

    benar = menurut(lambda a, b: b - a)
    return {"benar": benar, "seratus": menurut(_lama_seratus), "terbalik": menurut(_lama_terbalik),
            "jeda": benar[:2] + (sum(b - a for a, b in waktu),)}


def _susun_waktu(rng) -> tuple:
    waktu, mulai = (), rng.randrange(7, 10) * 60 + rng.randrange(15, 55, 5)
    for lama in (rng.randrange(35, 60, 5), rng.randrange(45, 80, 5), rng.randrange(20, 45, 5)):
        waktu += ((mulai, mulai + lama),)
        mulai += lama + rng.choice((5, 10, 15, 20))
    return waktu


def _sampel_jadwal(rng):
    waktu = _susun_waktu(rng)
    mode = pilih_mode(rng, (("seratus", "terbalik"), ("seratus", "terbalik"), ("seratus", "jeda")), "bs")
    return {"waktu": waktu, "mode": mode, "klaim": klaim_dari(_tabel_jadwal(waktu), mode),
            "giat": tuple(rng.sample(range(len(_KEGIATAN)), 3)), "nama": rng.randrange(len(NAMA))}


def _keliru_jadwal(p, i: int) -> tuple:
    mode, n, w = p["mode"][i], p["klaim"][i], p["waktu"]
    if mode == "benar":
        return ()
    if mode == "jeda":
        return "Waktu jeda tidak ikut dihitung", "%d + %d + %d = %d" % (tuple(b - a for a, b in w) + (n,))
    if i == 1:
        lama = _lama_seratus if mode == "seratus" else _lama_terbalik
        ket = "1 jam dianggap 100 menit" if mode == "seratus" else "Menit dikurangkan terbalik"
        return ket, "%d − %d = %d" % (lama(*w[1]), lama(*w[2]), n)
    a, b = w[0] if i == 0 else (w[0][0], w[2][1])
    if mode == "seratus":
        return "1 jam dianggap 100 menit", "%d − %d = %d" % (_angka_jam(b), _angka_jam(a), n)
    return "Menit dikurangkan terbalik", "%d × 60 + %d = %d" % (b // 60 - a // 60, abs(b % 60 - a % 60), n)


def _gambar_jadwal(giat: tuple, waktu: tuple) -> tuple:
    rentang = tuple("%s–%s" % (_jam(a), _jam(b)) for a, b in waktu)
    alt = "Tabel jadwal. %s." % ". ".join(
        "%s pukul %s sampai %s" % (g, _jam(a), _jam(b)) for g, (a, b) in zip(giat, waktu))
    isi = bentuk.tabel((("Kegiatan", "Pukul"),) + tuple(zip(giat, rentang)))
    return tka_gambar._bingkai(alt, isi, 154), alt


def _bangun_jadwal(p):
    giat, w, klaim = tuple(_KEGIATAN[i] for i in p["giat"]), p["waktu"], p["klaim"]
    satu, dua, tiga = giat[0].lower(), giat[1].lower(), giat[2].lower()
    benar = _tabel_jadwal(w)["benar"]
    teks = ("%s berlangsung selama %d menit." % (giat[0], klaim[0]),
            "%s berlangsung %d menit lebih lama daripada %s." % (giat[1], klaim[1], tiga),
            "Sejak %s dimulai sampai %s selesai, waktunya %d menit." % (satu, tiga, klaim[2]))
    cara = ("%s sampai %s = %d menit" % (_jam(w[0][0]), _jam(w[0][1]), benar[0]),
            "%d − %d = %d menit" % (w[1][1] - w[1][0], w[2][1] - w[2][0], benar[1]),
            "%s sampai %s = %d menit" % (_jam(w[0][0]), _jam(w[2][1]), benar[2]))
    gambar, alt = _gambar_jadwal(giat, w)
    return C.Bahan(
        tanya="Tabel menunjukkan jadwal %s, %s, dan %s di sekolah %s. Tentukan benar atau salah untuk setiap "
              "pernyataan." % (satu, dua, tiga, NAMA[p["nama"]]),
        pilihan=tuple(pernyataan(teks[i], (i, klaim[i]), p["mode"][i], _keliru_jadwal(p, i), cara[i])
                      for i in range(3)),
        gambar=gambar, alt=alt)


def _hitung_jadwal(p):
    lama = tuple(len(range(a, b)) for a, b in p["waktu"])
    seluruh = len(range(p["waktu"][0][0], p["waktu"][2][1]))
    satu, dua, tiga = p["klaim"]
    return (satu == lama[0], lama[2] + dua == lama[1], tiga == seluruh)


def _jebakan_jadwal(p):
    return pola_jebakan(_tabel_jadwal(p["waktu"]), p["klaim"], _CARA_JADWAL)


# --- lama latihan -------------------------------------------------------------

_LATIHAN = ("menari", "berenang", "pencak silat", "angklung", "bulu tangkis")


def _sampel_latihan(rng):
    return {"h": rng.randrange(1, 3), "m": rng.choice((10, 15, 20, 30, 40, 45)), "k": rng.randrange(2, 4),
            "w": rng.randrange(2, 5), "giat": rng.randrange(len(_LATIHAN)), "nama": rng.randrange(len(NAMA))}


def _bangun_latihan(p):
    h, m, k, w, t = p["h"], p["m"], p["k"], p["w"], C.angka
    sekali = h * 60 + m
    salah = (
        ((h * 100 + m) * k * w, "1 jam dianggap 100 menit",
         "(%d × 100 + %d) × %d × %d = %s" % (h, m, k, w, t((h * 100 + m) * k * w))),
        (sekali * k, "Hanya dihitung satu minggu", "(%d × 60 + %d) × %d = %s" % (h, m, k, t(sekali * k))),
        ((h + m) * k * w, "Jam tidak diubah ke menit",
         "(%d + %d) × %d × %d = %s" % (h, m, k, w, t((h + m) * k * w))))
    return C.Bahan(
        tanya="%s berlatih %s selama %d jam %d menit setiap kali latihan. Ia berlatih %d kali dalam seminggu. "
              "Berapa menit seluruh waktu latihannya selama %d minggu?"
              % (NAMA[p["nama"]], _LATIHAN[p["giat"]], h, m, k, w),
        pilihan=opsi_pg(dengan_satuan("menit"), sekali * k * w, salah),
        langkah=(("Satu kali latihan", "%d × 60 + %d = %d menit" % (h, m, sekali)),
                 ("Satu minggu", "%d × %d = %d menit" % (sekali, k, sekali * k)),
                 ("Selama %d minggu" % w, "%d × %d = %s menit" % (sekali * k, w, t(sekali * k * w)))))


def _hitung_latihan(p):
    total = 0
    for _ in range(p["w"] * p["k"]):
        total += sum(60 for _jam_ke in range(p["h"])) + p["m"]
    return total


def _jebakan_latihan(p):
    h, m, k, w = p["h"], p["m"], p["k"], p["w"]
    return (("jam 100 menit", (h * 100 + m) * k * w), ("satu minggu", (h * 60 + m) * k),
            ("jam tidak diubah", (h + m) * k * w), ("jam sekali saja", h * 60 + m * k * w),
            ("kali per minggu lupa", (h * 60 + m) * w))


# --- jarak dari kecepatan -----------------------------------------------------

_KENDARAAN = (("Sebuah bus melaju", (48, 60, 72)), ("Sebuah mobil melaju", (48, 60, 72)),
              ("Pak Made mengendarai sepeda motor", (36, 48)), ("Nadia bersepeda", (12,)))


def _sampel_jarak(rng):
    nomor = rng.randrange(len(_KENDARAAN))
    return {"kendaraan": nomor, "v": rng.choice(_KENDARAAN[nomor][1]), "h": rng.randrange(1, 4),
            "m": rng.choice((15, 20, 30, 40, 45))}


def _bangun_jarak(p):
    v, h, m, t = p["v"], p["h"], p["m"], C.angka
    sisa = v * m // 60
    jawab, koma = v * h + sisa, h + Fraction(m, 100)
    salah = (
        (v * koma, "%d menit dianggap 0,%02d jam" % (m, m), "%d × %s = %s" % (v, t(koma), t(v * koma))),
        (v * h, "Sisa menit tidak ikut dihitung", "%d × %d = %d" % (v, h, v * h)),
        (v * h + m, "Menit langsung ditambahkan ke jarak", "%d × %d + %d = %d" % (v, h, m, v * h + m)))
    return C.Bahan(
        tanya="%s dengan kecepatan tetap %d km per jam selama %d jam %d menit. Berapa kilometer jarak "
              "yang ditempuh?" % (_KENDARAAN[p["kendaraan"]][0], v, h, m),
        pilihan=opsi_pg(dengan_satuan("km"), jawab, salah),
        langkah=(("Jarak selama jam penuh", "%d × %d = %d km" % (v, h, v * h)),
                 ("Jarak selama sisa menit", "%d × %d ÷ 60 = %d km" % (v, m, sisa)),
                 ("Jumlahkan kedua jarak", "%d + %d = %d km" % (v * h, sisa, jawab))))


def _hitung_jarak(p):
    tiap_menit = Fraction(p["v"], 60)
    return sum(tiap_menit for _ in range(p["h"] * 60 + p["m"]))


def _jebakan_jarak(p):
    v, h, m = p["v"], p["h"], p["m"]
    return (("menit desimal", v * (h + Fraction(m, 100))), ("tanpa menit", v * h), ("menit ditambah", v * h + m),
            ("dibulatkan naik", v * (h + 1)), ("dikali menit", v * (h * 60 + m)), ("dijumlah", v + h + m))


# --- membandingkan kecepatan --------------------------------------------------

_DUA_ORANG = (("Pak Budi", "Pak Joko"), ("Bu Rina", "Bu Sari"), ("Kak Dimas", "Kak Ayu"), ("Paman", "Bibi"))
_CARA_BANDING = ("desimal", "jarak", "jumlah")


def _laju_cara(d: int, t: int) -> dict:
    return {"benar": Fraction(d * 60, t), "desimal": Fraction(d * 100, t), "jarak": Fraction(d),
            "jumlah": Fraction(d + t)}


def _perjalanan(rng) -> tuple:
    v, t = rng.choice((24, 30, 36, 40, 45, 48, 54, 60)), rng.choice((15, 20, 30, 40, 45))
    C.syarat(v * t % 60 == 0, "jarak harus bulat")
    return v * t // 60, t


def _jawaban_banding(jalan: tuple, klaim: tuple, cepat: int, cara: str) -> tuple:
    laju = tuple(_laju_cara(d, t)[cara] for d, t in jalan)
    return (klaim[0] == laju[0], klaim[1] == laju[1], laju[cepat] > laju[1 - cepat])


def _sampel_banding(rng):
    jalan = (_perjalanan(rng), _perjalanan(rng))
    laju = tuple(Fraction(d, t) for d, t in jalan)
    C.syarat(laju[0] != laju[1], "kecepatan tidak boleh sama")
    mode = pilih_mode(rng, (_CARA_BANDING, _CARA_BANDING, ("jarak",)), "bs")
    tabel = {cara: tuple(_laju_cara(d, t)[cara] for d, t in jalan) for cara in ("benar",) + _CARA_BANDING}
    klaim = klaim_dari(tabel, mode[:2])
    lebih = 0 if laju[0] > laju[1] else 1
    cepat = lebih if mode[2] == "benar" else 1 - lebih
    C.syarat(mode[2] == "benar" or jalan[cepat][0] > jalan[1 - cepat][0], "jarak tidak mengecoh")
    return {"jalan": jalan, "mode": mode, "klaim": klaim, "cepat": cepat, "orang": rng.randrange(len(_DUA_ORANG))}


def _keliru_laju(p, i: int) -> tuple:
    mode = p["mode"][i]
    if mode == "benar":
        return ()
    (d, t), n = p["jalan"][i], C.angka(p["klaim"][i])
    if mode == "desimal":
        menit = C.angka(Fraction(t, 100))
        return "%d menit dianggap %s jam" % (t, menit), "%d ÷ %s = %s" % (d, menit, n)
    if mode == "jarak":
        return "Jarak langsung dianggap kecepatan", "%d km dibaca %s km per jam" % (d, n)
    return "Jarak dan menit hanya dijumlahkan", "%d + %d = %s" % (d, t, n)


def _pilihan_banding(p, orang: tuple) -> tuple:
    jalan, klaim, cepat = p["jalan"], p["klaim"], p["cepat"]
    laju = tuple(C.angka(Fraction(d * 60, t)) for d, t in jalan)
    hasil = tuple(
        pernyataan("Kecepatan %s adalah %s km per jam." % (orang[i], C.angka(klaim[i])), (i, klaim[i]), p["mode"][i],
                   _keliru_laju(p, i), "%d × 60 ÷ %d = %s km per jam" % (jalan[i] + (laju[i],)))
        for i in range(2))
    keliru = ("Hanya jaraknya yang dibandingkan", "%d km lebih dari %d km" % (jalan[cepat][0], jalan[1 - cepat][0]))
    banding = pernyataan("%s melaju lebih cepat daripada %s." % (orang[cepat], orang[1 - cepat]), ("cepat", cepat),
                         p["mode"][2], keliru,
                         "%s %s, %s %s km per jam" % (orang[cepat], laju[cepat], orang[1 - cepat], laju[1 - cepat]))
    return hasil + (banding,)


def _bangun_banding(p):
    orang = _DUA_ORANG[p["orang"]]
    (d1, t1), (d2, t2) = p["jalan"]
    return C.Bahan(
        tanya="%s menempuh %d km dalam %d menit. %s menempuh %d km dalam %d menit. Keduanya naik sepeda motor. "
              "Tentukan benar atau salah untuk setiap pernyataan." % (orang[0], d1, t1, orang[1], d2, t2),
        pilihan=_pilihan_banding(p, orang))


def _hitung_banding(p):
    jalan, cepat = p["jalan"], p["cepat"]
    (da, ta), (db, tb) = jalan[cepat], jalan[1 - cepat]
    return tuple(klaim * t == d * 60 for klaim, (d, t) in zip(p["klaim"], jalan)) + (da * tb > db * ta,)


def _jebakan_banding(p):
    return tuple((cara, _jawaban_banding(p["jalan"], p["klaim"], p["cepat"], cara)) for cara in _CARA_BANDING)


# --- waktu tiba ---------------------------------------------------------------

_TUJUAN = ("rumah nenek", "pantai", "kebun binatang", "rumah paman", "museum")
_LAMA_JAM = (Fraction(5, 4), Fraction(3, 2), Fraction(7, 4), Fraction(9, 4), Fraction(5, 2))


def _sampel_tiba(rng):
    q, v = rng.choice(_LAMA_JAM), rng.choice((40, 48, 60))
    C.syarat((q * v).denominator == 1, "jarak harus bulat")
    return {"mulai": rng.randrange(5, 11) * 60 + rng.choice((0, 15, 30, 45)), "d": int(q * v), "v": v,
            "r": rng.choice((10, 15, 20, 30)), "tujuan": rng.randrange(len(_TUJUAN)), "nama": rng.randrange(len(NAMA))}


def _tiba_cara(p) -> dict:
    mulai, r = p["mulai"], p["r"]
    jam = Fraction(p["d"], p["v"])
    jalan, penuh = int(jam * 60), int(jam)
    desimal = int((jam - penuh) * 100)  # 1,25 jam dibaca 1 jam 25 menit
    return {"benar": mulai + jalan + r, "tanpa_istirahat": mulai + jalan,
            "desimal": mulai + penuh * 60 + desimal + r, "dikurang": mulai + jalan - r,
            "dibuang": mulai + penuh * 60 + r}


def _salah_tiba(p, cara: dict) -> tuple:
    mulai, r = p["mulai"], p["r"]
    jam = Fraction(p["d"], p["v"])
    jalan, baca = int(jam * 60), cara["desimal"] - mulai - r - int(jam) * 60
    return (
        (cara["tanpa_istirahat"], "Waktu istirahat terlupa",
         "pukul %s + %d menit = %s" % (_jam(mulai), jalan, _jam(cara["tanpa_istirahat"]))),
        (cara["desimal"], "Angka di belakang koma dibaca menit",
         "%s jam jadi %d jam %d menit, tiba %s" % (C.angka(jam), int(jam), baca, _jam(cara["desimal"]))),
        (cara["dikurang"], "Istirahat malah dikurangkan",
         "pukul %s + %d − %d menit = %s" % (_jam(mulai), jalan, r, _jam(cara["dikurang"]))))


def _bangun_tiba(p):
    mulai, d, v, r = p["mulai"], p["d"], p["v"], p["r"]
    cara = _tiba_cara(p)
    jalan = d * 60 // v
    return C.Bahan(
        tanya="Keluarga %s berangkat pukul %s menuju %s yang jaraknya %d km. Mobil mereka melaju %d km per jam. "
              "Di jalan mereka beristirahat %d menit. Pukul berapa mereka tiba?"
              % (NAMA[p["nama"]], _jam(mulai), _TUJUAN[p["tujuan"]], d, v, r),
        pilihan=opsi_pg(_pukul, cara["benar"], _salah_tiba(p, cara)),
        langkah=(("Lama perjalanan", "%d ÷ %d × 60 = %d menit" % (d, v, jalan)),
                 ("Tambah waktu istirahat", "%d + %d = %d menit" % (jalan, r, jalan + r)),
                 ("Waktu tiba", "%s + %d menit = %s" % (_jam(mulai), jalan + r, _jam(cara["benar"])))))


def _hitung_tiba(p):
    waktu, tempuh, tiap_menit = p["mulai"], Fraction(0), Fraction(p["v"], 60)
    while tempuh < p["d"]:
        tempuh += tiap_menit
        waktu += 1
    return waktu + p["r"]


def _jebakan_tiba(p):
    return tuple((nama, nilai) for nama, nilai in _tiba_cara(p).items() if nama != "benar")


# --- memilih perjalanan -------------------------------------------------------

_LAMA = ((0, 15), (0, 20), (0, 30), (0, 45), (1, 15), (1, 30), (2, 0), (2, 30), (3, 0))
_CARA_PILIH = ("desimal", "jam_saja", "jarak")
_PENCATAT = ("Pilih semua perjalanan yang kecepatan rata-ratanya %d km per jam.",
             "Pak Anton mencatat beberapa perjalanan. Pilih semua yang kecepatan rata-ratanya %d km per jam.",
             "Seorang sopir menjaga kecepatan rata-rata %d km per jam. Pilih semua perjalanan dengan kecepatan "
             "rata-rata itu.")


def _jarak_cara(v: int, h: int, m: int) -> dict:
    """Jarak yang membuat anak, dengan cara itu, mengira kecepatannya v."""
    return {"benar": v * (h + Fraction(m, 60)), "desimal": v * (h + Fraction(m, 100)), "jam_saja": Fraction(v * h),
            "jarak": Fraction(v)}


def _mode_pilih(rng, v: int, lama: tuple, tepat: bool) -> str:
    if tepat:
        return "benar"
    jarak = _jarak_cara(v, *lama)
    calon = tuple(c for c in _CARA_PILIH if jarak[c] > 0 and jarak[c] != jarak["benar"])
    C.syarat(bool(calon), "tidak ada cara salah untuk lama ini")
    return rng.choice(calon)


def _sampel_pilih(rng):
    v = rng.choice((36, 48, 60))
    lama = tuple(rng.sample(_LAMA, 4))
    tepat = frozenset(rng.sample(range(4), rng.choice((2, 3))))
    mode = tuple(_mode_pilih(rng, v, x, i in tepat) for i, x in enumerate(lama))
    return {"v": v, "lama": lama, "mode": mode, "cerita": rng.randrange(len(_PENCATAT)),
            "jarak": tuple(_jarak_cara(v, *x)[c] for x, c in zip(lama, mode))}


def _tulis_lama(h: int, m: int) -> str:
    return " ".join(x for x in ("%d jam" % h if h else "", "%d menit" % m if m else "") if x)


def _keliru_pilih(v: int, h: int, m: int, mode: str, d) -> tuple:
    t = C.angka
    if mode == "benar":
        return ()
    if mode == "desimal":
        baca = h + Fraction(m, 100)
        return "Lamanya dibaca %s jam" % t(baca), "%d × %s = %s" % (v, t(baca), t(d))
    if mode == "jam_saja":
        return "Menitnya tidak ikut dihitung", "%d × %d = %s" % (v, h, t(d))
    return "Jarak langsung dianggap kecepatan", "%s km dibaca %d km per jam" % (t(d), v)


def _pilihan_pilih(v: int, lama: tuple, mode: str, d) -> C.Pilihan:
    h, m = lama
    menit = h * 60 + m
    laju = Fraction(d) * 60 / menit
    C.syarat(1000 % laju.denominator == 0, "kecepatan tidak wajar untuk ditulis")
    cara = "%s × 60 ÷ %d = %s km per jam" % (C.angka(d), menit, C.angka(laju))
    return pernyataan("%s km dalam %s" % (C.angka(d), _tulis_lama(h, m)), (d, h, m), mode,
                      _keliru_pilih(v, h, m, mode, d), cara)


def _bangun_pilih(p):
    return C.Bahan(
        tanya=_PENCATAT[p["cerita"]] % p["v"],
        pilihan=tuple(_pilihan_pilih(p["v"], x, mode, d) for x, mode, d in zip(p["lama"], p["mode"], p["jarak"])))


def _hitung_pilih(p):
    return tuple(d * 60 == p["v"] * (h * 60 + m) for d, (h, m) in zip(p["jarak"], p["lama"]))


def _laju_anak(d, h: int, m: int, cara: str):
    if cara == "desimal":
        return d / (h + Fraction(m, 100))
    if cara == "jam_saja":
        return d / h if h else None
    return d


def _jebakan_pilih(p):
    return tuple((cara, tuple(_laju_anak(d, h, m, cara) == p["v"] for d, (h, m) in zip(p["jarak"], p["lama"])))
                 for cara in _CARA_PILIH)


_SLOT_WAKTU = (
    Slot("gabung", "jam", "menit", 60, (100, 10)), Slot("gabung", "menit", "detik", 60, (100, 10)),
    Slot("gabung", "minggu", "hari", 7, (5, 10)), Slot("gabung", "tahun", "bulan", 12, (10, 100)),
    Slot("gabung", "hari", "jam", 24, (12, 10)))
_CERITA_WAKTU = (
    "Pilih semua pernyataan yang benar tentang satuan waktu.",
    "{nama} menulis beberapa catatan tentang satuan waktu. Pilih semua catatan yang benar.",
    "Pilih semua pasangan lama waktu yang sama.")

CETAKAN = (
    C.Cetakan("tka_waktu_berangkat", MATERI_WAKTU, "pg", _sampel_berangkat, _bangun_berangkat, _hitung_berangkat,
              _jebakan_berangkat),
    C.Cetakan("tka_waktu_jadwal", MATERI_WAKTU, "bs", _sampel_jadwal, _bangun_jadwal, _hitung_jadwal,
              _jebakan_jadwal),
    cetakan_konversi("tka_waktu_konversi", MATERI_SATUAN_WAKTU, "banyak", _SLOT_WAKTU, _CERITA_WAKTU),
    C.Cetakan("tka_waktu_latihan", MATERI_SATUAN_WAKTU, "pg", _sampel_latihan, _bangun_latihan, _hitung_latihan,
              _jebakan_latihan),
    C.Cetakan("tka_kecepatan_jarak", MATERI_KECEPATAN, "pg", _sampel_jarak, _bangun_jarak, _hitung_jarak,
              _jebakan_jarak),
    C.Cetakan("tka_kecepatan_banding", MATERI_KECEPATAN, "bs", _sampel_banding, _bangun_banding, _hitung_banding,
              _jebakan_banding),
    C.Cetakan("tka_kecepatan_tiba", MATERI_KECEPATAN, "pg", _sampel_tiba, _bangun_tiba, _hitung_tiba,
              _jebakan_tiba),
    C.Cetakan("tka_kecepatan_pilih", MATERI_KECEPATAN, "banyak", _sampel_pilih, _bangun_pilih, _hitung_pilih,
              _jebakan_pilih),
)
