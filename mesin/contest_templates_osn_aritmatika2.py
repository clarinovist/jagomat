"""Template OSN topik Aritmatika gelombang 2 (bank `osn`): umur, kerja bersama, perbandingan berbalik nilai,
kecepatan rata-rata, waktu tempuh, untung, pecahan campuran, perbandingan senilai, kaki hewan, persamaan cerita,
jumlah-selisih, debit bocor, skala, koin, dan hitung cerdik.

Celah cakupan terhadap 908 soal OSN-K/OSN-P/kecamatan 2016-2026 (riset 13 Des 2026). Teks buatan Jagomat.
Verifikator mencoba semua kemungkinan atau mensimulasikan, bukan memakai rumus inti.
"""
from __future__ import annotations

from fractions import Fraction
from typing import Dict, Mapping

import contest_core as C
from contest_templates_osn_dasar import Inti, angka, daftar, nama_anak, pengecoh_angka

TOPIK = "aritmatika"
BATAS_COBA = 5000


def _teman(p: Mapping, geser: int = 3) -> str:
    return C.NAMA_ANAK[(p["nama"] + geser) % len(C.NAMA_ANAK)]


# --- osn_ari_umur: kelipatan umur sekarang dan beberapa tahun lagi ------------------------------

def _sampler_umur(rng) -> Dict:
    x, b, n = rng.randint(4, 14), rng.randint(2, 3), rng.randint(2, 20)
    a_kali_x = b * (x + n) - n
    if a_kali_x % x or a_kali_x // x <= b:
        raise C.ParameterTidakSah("kelipatan umur sekarang harus bulat dan lebih besar")
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "x": x, "b": b, "n": n}


def _inti_umur(p: Mapping) -> Inti:
    x, b, n = p["x"], p["b"], p["n"]
    a = (b * (x + n) - n) // x
    ayah = a * x
    nama = nama_anak(p)
    teks = (f"Umur ayah {nama} sekarang {a} kali umur {nama}. {n} tahun lagi, umur ayah menjadi {b} kali umur {nama}. "
            f"Berapa tahun umur ayah sekarang?")
    pengecoh = pengecoh_angka([
        (x, "menjawab umur anak, bukan umur ayah"),
        (ayah + n, "menjawab umur ayah beberapa tahun lagi"),
        (b * (x + n), "menjawab umur ayah nanti dari kelipatan kedua"),
        (a * (x + n), "menambah tahun ke umur anak sebelum dikali"),
        (ayah - n, "mengurangi, bukan menambah tahun"),
    ])
    langkah = [
        f"Misalkan umur {nama} sekarang U. Ayah = {a} x U.",
        f"{n} tahun lagi: {a} x U + {n} = {b} x (U + {n}).",
        f"{a - b} x U = {b} x {n} - {n} = {b * n - n}, jadi U = {x}.",
        f"Umur ayah sekarang = {a} x {x} = {ayah} tahun.",
    ]
    return Inti(teks, str(ayah), pengecoh, langkah)


def _verifikator_umur(p: Mapping) -> str:
    x, b, n = p["x"], p["b"], p["n"]
    a = (b * (x + n) - n) // x
    for u in range(1, 100):
        if a * u + n == b * (u + n):
            return str(a * u)
    raise AssertionError("tidak ditemukan")


daftar("ari_umur", TOPIK, 2, _sampler_umur, _inti_umur, _verifikator_umur)


# --- osn_ari_kerja_bersama: dua orang mengerjakan bersama -----------------------------------------

_PASANGAN_KERJA = ((3, 6), (4, 12), (6, 12), (10, 15), (12, 24), (6, 30), (20, 30), (12, 36), (15, 30), (10, 40),
                   (8, 24), (9, 18), (14, 35), (18, 36), (12, 60), (20, 60), (21, 28), (24, 40), (30, 45), (6, 3))
_PEKERJAAN = (("mengecat pagar", "hari"), ("menyelesaikan jahitan", "hari"), ("membersihkan kolam", "jam"),
              ("menyusun buku perpustakaan", "jam"))


def _sampler_kerja_bersama(rng) -> Dict:
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "pasangan": rng.randrange(len(_PASANGAN_KERJA)),
            "kerja": rng.randrange(len(_PEKERJAAN))}


def _inti_kerja_bersama(p: Mapping) -> Inti:
    a, b = _PASANGAN_KERJA[p["pasangan"]]
    tugas, satuan = _PEKERJAAN[p["kerja"]]
    bersama = a * b // (a + b)
    nama, teman = nama_anak(p), _teman(p)
    teks = (f"{nama} dapat {tugas} sendirian dalam {a} {satuan}, sedangkan {teman} sendirian dalam {b} {satuan}. "
            f"Jika mereka bekerja bersama dengan kecepatan masing-masing, berapa {satuan} pekerjaan itu selesai?")
    pengecoh = pengecoh_angka([
        ((a + b) // 2, "merata-ratakan waktu kedua orang"),
        (a + b, "menjumlahkan waktu"),
        (abs(a - b), "mengurangkan waktu"),
        (min(a, b) // 2, "membagi dua waktu orang tercepat"),
        (bersama + 1, "salah membulatkan"),
    ])
    langkah = [
        f"Dalam 1 {satuan}, {nama} menyelesaikan 1/{a} bagian dan {teman} 1/{b} bagian.",
        f"Bersama: 1/{a} + 1/{b} = {b + a}/{a * b} = 1/{bersama} bagian per {satuan}.",
        f"Jadi pekerjaan selesai dalam {bersama} {satuan}.",
    ]
    return Inti(teks, str(bersama), pengecoh, langkah)


def _verifikator_kerja_bersama(p: Mapping) -> str:
    a, b = _PASANGAN_KERJA[p["pasangan"]]
    selesai = Fraction(0)
    for waktu in range(1, 1000):
        selesai += Fraction(1, a) + Fraction(1, b)
        if selesai >= 1:
            assert selesai == 1, "harus pas"
            return str(waktu)
    raise AssertionError("tidak ditemukan")


daftar("ari_kerja_bersama", TOPIK, 2, _sampler_kerja_bersama, _inti_kerja_bersama, _verifikator_kerja_bersama)


# --- osn_ari_berbalik: banyak pekerja dan lama pekerjaan ----------------------------------------

def _sampler_berbalik(rng) -> Dict:
    p_awal = rng.randint(3, 20)
    hari = rng.randint(4, 30)
    total = p_awal * hari
    calon = [q for q in range(2, 41) if q != p_awal and total % q == 0]
    if not calon:
        raise C.ParameterTidakSah("tidak ada banyak pekerja lain yang membagi habis")
    return {"p": p_awal, "d": hari, "q": rng.choice(calon), "jenis": rng.randrange(2)}


def _inti_berbalik(p: Mapping) -> Inti:
    pa, d, q = p["p"], p["d"], p["q"]
    hasil = pa * d // q
    if p["jenis"]:
        teks = (f"Persediaan makanan cukup untuk {pa} ekor kucing selama {d} hari. Jika kucingnya ada {q} ekor, "
                f"persediaan itu cukup untuk berapa hari?")
    else:
        teks = (f"Sebuah rumah dapat dibangun {pa} pekerja dalam {d} hari. Jika dikerjakan {q} pekerja dengan "
                f"kemampuan sama, berapa hari rumah itu selesai?")
    pengecoh = pengecoh_angka([
        (q * d // pa if q * d % pa == 0 else d + q - pa, "memakai perbandingan senilai, bukan berbalik nilai"),
        (d + pa - q, "menambah atau mengurangi selisih banyaknya"),
        (pa * d, "lupa membagi dengan banyak yang baru"),
        (hasil + 1, "salah hitung"),
        (abs(d - (q - pa)), "mengurangi selisih dari lama hari"),
    ])
    langkah = [
        f"Banyak pekerjaan tetap: {pa} x {d} = {pa * d} (orang-hari).",
        f"Dengan {q}: {pa * d} : {q} = {hasil} hari.",
    ]
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_berbalik(p: Mapping) -> str:
    total = p["p"] * p["d"]
    for hari in range(1, BATAS_COBA):
        if p["q"] * hari == total:
            return str(hari)
    raise AssertionError("tidak ditemukan")


daftar("ari_berbalik", TOPIK, 1, _sampler_berbalik, _inti_berbalik, _verifikator_berbalik)


# --- osn_ari_rata_kecepatan: kecepatan rata-rata pulang pergi -----------------------------------

_KECEPATAN = ((30, 60), (40, 60), (60, 90), (20, 30), (12, 24), (30, 70), (45, 90), (36, 45), (60, 40), (24, 40),
              (15, 10), (28, 70), (60, 120), (50, 75), (42, 84))


def _sampler_rata_kecepatan(rng) -> Dict:
    v1, v2 = _KECEPATAN[rng.randrange(len(_KECEPATAN))]
    kelipatan = v1 * v2 // _fpb(v1, v2)
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "v1": v1, "v2": v2, "jarak": kelipatan * rng.randint(1, 3)}


def _fpb(a: int, b: int) -> int:
    while b:
        a, b = b, a % b
    return a


def _inti_rata_kecepatan(p: Mapping) -> Inti:
    v1, v2, s = p["v1"], p["v2"], p["jarak"]
    t1, t2 = s // v1, s // v2
    rata = 2 * s // (t1 + t2)
    nama = nama_anak(p)
    teks = (f"{nama} bersepeda motor dari kota A ke kota B sejauh {s} km dengan kecepatan {v1} km/jam, lalu pulang "
            f"melalui jalan yang sama dengan kecepatan {v2} km/jam. Berapa km/jam kecepatan rata-rata seluruh perjalanan?")
    pengecoh = pengecoh_angka([
        ((v1 + v2) // 2, "merata-ratakan kedua kecepatan"),
        (v1 + v2, "menjumlah kecepatan"),
        (s // (t1 + t2), "lupa bahwa jarak pulang pergi dua kali"),
        (max(v1, v2), "memakai kecepatan terbesar"),
        (rata + 2, "salah hitung waktu"),
    ])
    langkah = [
        f"Waktu pergi {s} : {v1} = {t1} jam, waktu pulang {s} : {v2} = {t2} jam.",
        f"Jarak total {2 * s} km, waktu total {t1 + t2} jam.",
        f"Kecepatan rata-rata = {2 * s} : {t1 + t2} = {rata} km/jam.",
    ]
    return Inti(teks, str(rata), pengecoh, langkah)


def _verifikator_rata_kecepatan(p: Mapping) -> str:
    waktu = Fraction(p["jarak"], p["v1"]) + Fraction(p["jarak"], p["v2"])
    rata = Fraction(2 * p["jarak"]) / waktu
    assert rata.denominator == 1
    return str(rata.numerator)


daftar("ari_rata_kecepatan", TOPIK, 3, _sampler_rata_kecepatan, _inti_rata_kecepatan, _verifikator_rata_kecepatan)


# --- osn_ari_waktu_tempuh: lama perjalanan dalam menit -------------------------------------------

def _sampler_waktu_tempuh(rng) -> Dict:
    v = rng.choice((30, 36, 40, 45, 48, 50, 60, 72, 80, 90))
    menit = rng.choice([m for m in range(20, 241, 5) if (v * m) % 60 == 0])
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "v": v, "menit": menit, "istirahat": rng.choice((0, 10, 15, 20))}


def _inti_waktu_tempuh(p: Mapping) -> Inti:
    v, menit, rehat = p["v"], p["menit"], p["istirahat"]
    jarak = v * menit // 60
    total = menit + rehat
    nama = nama_anak(p)
    tambahan = f" Di tengah jalan ia beristirahat {rehat} menit." if rehat else ""
    teks = (f"{nama} naik bus sejauh {jarak} km dengan kecepatan tetap {v} km/jam.{tambahan} "
            f"Berapa menit lama seluruh perjalanan {nama}?")
    pengecoh = pengecoh_angka([
        (menit, "lupa menambah waktu istirahat") if rehat else (menit + 10, "menambah istirahat yang tidak ada"),
        (jarak * 60 // v + 60, "salah mengubah jam ke menit"),
        (jarak // v if jarak % v == 0 else total + 5, "menjawab dalam jam, bukan menit"),
        (v * jarak // 60, "membalik pembagian"),
        (total + 15, "salah hitung"),
    ])
    langkah = [f"Waktu berkendara = {jarak} : {v} jam = {jarak} x 60 : {v} menit = {menit} menit."]
    if rehat:
        langkah.append(f"Ditambah istirahat {rehat} menit: {menit} + {rehat} = {total} menit.")
    else:
        langkah.append(f"Tanpa istirahat, lama perjalanan {total} menit.")
    return Inti(teks, str(total), pengecoh, langkah)


def _verifikator_waktu_tempuh(p: Mapping) -> str:
    jarak = p["v"] * p["menit"] // 60
    tempuh = Fraction(0)
    for menit in range(1, 1000):
        tempuh += Fraction(p["v"], 60)
        if tempuh == jarak:
            return str(menit + p["istirahat"])
    raise AssertionError("tidak ditemukan")


daftar("ari_waktu_tempuh", TOPIK, 1, _sampler_waktu_tempuh, _inti_waktu_tempuh, _verifikator_waktu_tempuh)


# --- osn_ari_untung_persen: persentase untung dari beli lusinan dan jual satuan --------------------

def _sampler_untung_persen(rng) -> Dict:
    modal = rng.choice((1000, 1500, 2000, 2500, 3000, 4000, 5000, 6000, 8000))
    persen = rng.choice((5, 10, 15, 20, 25, 30, 40, 50))
    if modal * persen % 100:
        raise C.ParameterTidakSah("harga jual harus bulat")
    return {"modal": modal, "persen": persen, "lusin": rng.randint(1, 5), "barang": rng.randrange(3)}


_BARANG = ("pensil", "buku tulis", "penghapus")


def _inti_untung_persen(p: Mapping) -> Inti:
    modal, persen, lusin = p["modal"], p["persen"], p["lusin"]
    jual = modal * (100 + persen) // 100
    barang = _BARANG[p["barang"]]
    teks = (f"Seorang pedagang membeli {lusin} lusin {barang} seharga Rp{angka(modal * 12 * lusin)}. Ia menjual "
            f"semuanya dengan harga Rp{angka(jual)} per buah. Berapa persen keuntungannya?")
    untung = (jual - modal) * 12 * lusin
    pengecoh = pengecoh_angka([
        (untung * 100 // (jual * 12 * lusin) if untung * 100 % (jual * 12 * lusin) == 0 else persen + 3,
         "membagi untung dengan harga jual, bukan harga beli"),
        ((jual - modal) // 100 if (jual - modal) % 100 == 0 else persen * 2, "menjawab untung per buah dalam ratusan"),
        (persen * lusin if lusin > 1 else persen + 5, "mengalikan dengan banyak lusin"),
        (100 + persen, "menjawab persen harga jual terhadap harga beli"),
        (persen // 2 if persen % 2 == 0 else persen + 10, "salah hitung"),
    ])
    langkah = [
        f"Harga beli per buah = Rp{angka(modal * 12 * lusin)} : {12 * lusin} = Rp{angka(modal)}.",
        f"Untung per buah = Rp{angka(jual)} - Rp{angka(modal)} = Rp{angka(jual - modal)}.",
        f"Persen untung = {jual - modal} : {modal} x 100% = {persen}%.",
    ]
    return Inti(teks, str(persen), pengecoh, langkah)


def _verifikator_untung_persen(p: Mapping) -> str:
    beli = p["modal"] * 12 * p["lusin"]
    jual = p["modal"] * (100 + p["persen"]) // 100 * 12 * p["lusin"]
    for persen in range(1, 200):
        if beli * (100 + persen) == jual * 100:
            return str(persen)
    raise AssertionError("tidak ditemukan")


daftar("ari_untung_persen", TOPIK, 2, _sampler_untung_persen, _inti_untung_persen, _verifikator_untung_persen)


# --- osn_ari_pecahan_campur: gula dipakai dan dibeli (pecahan campuran) ---------------------------

def _teks_pecahan(q: Fraction) -> str:
    bulat, sisa = divmod(q.numerator, q.denominator)
    if sisa == 0:
        return str(bulat)
    pecahan = f"{sisa}/{q.denominator}"
    return f"{bulat} {pecahan}" if bulat else pecahan


def _sampler_pecahan_campur(rng) -> Dict:
    penyebut = rng.sample((2, 3, 4, 5, 6, 8), 3)
    a = [rng.randint(1, d - 1) for d in penyebut]
    bulat = [rng.randint(3, 6), rng.randint(1, 2), rng.randint(1, 3)]
    nilai = [b + Fraction(x, d) for b, x, d in zip(bulat, a, penyebut)]
    if nilai[0] - nilai[1] <= 0 or (nilai[0] - nilai[1] + nilai[2]).denominator == 1:
        raise C.ParameterTidakSah("hasil harus positif dan bukan bilangan bulat")
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "d": penyebut, "a": a, "b": bulat}


def _nilai_campur(p: Mapping):
    return [b + Fraction(x, d) for b, x, d in zip(p["b"], p["a"], p["d"])]


def _inti_pecahan_campur(p: Mapping) -> Inti:
    awal, pakai, beli = _nilai_campur(p)
    hasil = awal - pakai + beli
    nama = nama_anak(p)
    teks = (f"Ibu {nama} mempunyai {_teks_pecahan(awal)} kg gula. Ibu memakai {_teks_pecahan(pakai)} kg untuk membuat "
            f"kue, lalu membeli lagi {_teks_pecahan(beli)} kg. Berapa kg gula Ibu sekarang?")
    pengecoh = [
        C.Pengecoh(_teks_pecahan(awal - pakai - beli) if awal - pakai - beli > 0 else _teks_pecahan(awal + pakai + beli),
                   "salah tanda: mengurangi gula yang dibeli"),
        C.Pengecoh(_teks_pecahan(awal + pakai - beli) if awal + pakai - beli > 0 else _teks_pecahan(hasil + 1),
                   "membalik tanda pemakaian dan pembelian"),
        C.Pengecoh(_teks_pecahan(Fraction(p["b"][0] - p["b"][1] + p["b"][2])), "hanya menghitung bagian bulat"),
        C.Pengecoh(_teks_pecahan(hasil + Fraction(1, 2)), "salah menyamakan penyebut"),
        C.Pengecoh(_teks_pecahan(hasil - Fraction(1, 2)) if hasil > Fraction(1, 2) else _teks_pecahan(hasil + 2),
                   "salah meminjam satu saat mengurangi"),
    ]
    kpk = awal.denominator * pakai.denominator * beli.denominator
    langkah = [
        f"Gula sekarang = {_teks_pecahan(awal)} - {_teks_pecahan(pakai)} + {_teks_pecahan(beli)}.",
        f"Samakan penyebut (misalnya {kpk}) lalu hitung bagian bulat dan pecahannya.",
        f"Hasilnya {_teks_pecahan(hasil)} kg.",
    ]
    return Inti(teks, _teks_pecahan(hasil), pengecoh, langkah)


def _verifikator_pecahan_campur(p: Mapping) -> str:
    satuan = 2 * 3 * 4 * 5 * 8 * 6
    gram = [round(q * satuan) for q in _nilai_campur(p)]
    return _teks_pecahan(Fraction(gram[0] - gram[1] + gram[2], satuan))


daftar("ari_pecahan_campur", TOPIK, 1, _sampler_pecahan_campur, _inti_pecahan_campur, _verifikator_pecahan_campur,
       isian=False)


# --- osn_ari_resep_senilai: resep untuk sekian orang ----------------------------------------------

def _sampler_resep(rng) -> Dict:
    orang = rng.choice((4, 5, 6, 8, 10, 12))
    per = rng.choice((25, 40, 50, 60, 75, 80, 120, 150))
    baru = rng.choice([n for n in range(3, 41) if n != orang])
    return {"orang": orang, "per": per, "baru": baru, "bahan": rng.randrange(3)}


_BAHAN = (("tepung", "gram"), ("susu", "mL"), ("gula", "gram"))


def _inti_resep(p: Mapping) -> Inti:
    orang, per, baru = p["orang"], p["per"], p["baru"]
    bahan, satuan = _BAHAN[p["bahan"]]
    awal, hasil = orang * per, baru * per
    teks = (f"Sebuah resep kue untuk {orang} orang memerlukan {angka(awal)} {satuan} {bahan}. Berapa {satuan} {bahan} "
            f"yang diperlukan untuk membuat kue yang sama bagi {baru} orang?")
    pengecoh = pengecoh_angka([
        (awal + (baru - orang) if baru > orang else awal - (orang - baru), "menambah selisih orang langsung"),
        (awal * baru, "lupa membagi dengan banyak orang semula"),
        (orang * baru * per // 2, "salah hitung"),
        (per, "menjawab kebutuhan satu orang"),
        (hasil + per, "kelebihan satu orang"),
    ])
    langkah = [f"Untuk 1 orang: {angka(awal)} : {orang} = {per} {satuan}.",
               f"Untuk {baru} orang: {baru} x {per} = {hasil} {satuan}."]
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_resep(p: Mapping) -> str:
    awal = p["orang"] * p["per"]
    for hasil in range(1, 100000):
        if hasil * p["orang"] == awal * p["baru"]:
            return str(hasil)
    raise AssertionError("tidak ditemukan")


daftar("ari_resep", TOPIK, 1, _sampler_resep, _inti_resep, _verifikator_resep)


# --- osn_ari_kaki_hewan: kepala dan kaki (sistem persamaan terselubung) ---------------------------

_HEWAN = (("ayam", 2, "kambing", 4), ("bebek", 2, "sapi", 4), ("sepeda", 2, "becak", 3), ("motor", 2, "mobil", 4))


def _sampler_kaki_hewan(rng) -> Dict:
    return {"pasangan": rng.randrange(len(_HEWAN)), "a": rng.randint(3, 40), "b": rng.randint(3, 40)}


def _inti_kaki_hewan(p: Mapping) -> Inti:
    satu, ks, dua, kd = _HEWAN[p["pasangan"]]
    a, b = p["a"], p["b"]
    kepala, kaki = a + b, ks * a + kd * b
    roda = p["pasangan"] >= 2
    kata_kepala, kata_kaki = ("kendaraan", "roda") if roda else ("ekor", "kaki")
    teks = (f"Di sebuah {'parkiran' if roda else 'peternakan'} ada {satu} dan {dua} sebanyak {kepala} {kata_kepala}. "
            f"Jumlah {kata_kaki} semuanya {kaki}. Berapa banyak {dua}?")
    pengecoh = pengecoh_angka([
        (a, f"menjawab banyak {satu}"),
        (kaki // (ks + kd), "membagi jumlah kaki dengan jumlah kaki kedua jenis"),
        ((kaki - ks * kepala), "lupa membagi dengan selisih kaki"),
        (kepala // 2, "membagi rata"),
        (b + 1, "salah hitung"),
    ])
    langkah = [
        f"Andaikan semua {satu}: {kata_kaki} = {ks} x {kepala} = {ks * kepala}.",
        f"Kekurangan {kata_kaki} = {kaki} - {ks * kepala} = {kaki - ks * kepala}.",
        f"Tiap {dua} menambah {kd - ks} {kata_kaki}, jadi banyak {dua} = {kaki - ks * kepala} : {kd - ks} = {b}.",
    ]
    return Inti(teks, str(b), pengecoh, langkah)


def _verifikator_kaki_hewan(p: Mapping) -> str:
    _, ks, _, kd = _HEWAN[p["pasangan"]]
    kepala, kaki = p["a"] + p["b"], ks * p["a"] + kd * p["b"]
    hasil = [y for y in range(kepala + 1) if ks * (kepala - y) + kd * y == kaki]
    assert len(hasil) == 1
    return str(hasil[0])


daftar("ari_kaki_hewan", TOPIK, 2, _sampler_kaki_hewan, _inti_kaki_hewan, _verifikator_kaki_hewan)


# --- osn_ari_tebak_bilangan: persamaan linear dalam cerita ----------------------------------------

def _sampler_tebak_bilangan(rng) -> Dict:
    x, a, c = rng.randint(2, 60), rng.randint(2, 9), rng.randint(2, 9)
    if a == c:
        raise C.ParameterTidakSah("koefisien harus berbeda")
    b = rng.randint(1, 50)
    d = c * x - a * x - b
    if d <= 0:
        raise C.ParameterTidakSah("pengurang harus positif")
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "x": x, "a": a, "b": b, "c": c}


def _inti_tebak_bilangan(p: Mapping) -> Inti:
    x, a, b, c = p["x"], p["a"], p["b"], p["c"]
    d = c * x - a * x - b
    nama = nama_anak(p)
    teks = (f"{nama} memikirkan sebuah bilangan. Jika bilangan itu dikali {a} lalu ditambah {b}, hasilnya sama dengan "
            f"bilangan itu dikali {c} lalu dikurangi {d}. Bilangan berapakah yang dipikirkan {nama}?")
    pengecoh = pengecoh_angka([
        ((b + d) // (a + c) if (b + d) % (a + c) == 0 else x + 2, "menjumlah koefisien, bukan mengurangkan"),
        (abs(b - d) // abs(c - a) if abs(b - d) % abs(c - a) == 0 else x - 1, "mengurangkan konstanta"),
        (b + d, "lupa membagi dengan selisih pengali"),
        (a * x + b, "menjawab hasil perhitungan, bukan bilangannya"),
        (x + 1, "salah hitung"),
    ])
    langkah = [
        f"Misal bilangannya N: {a}N + {b} = {c}N - {d}.",
        f"{b} + {d} = {c}N - {a}N, jadi {b + d} = {c - a}N.",
        f"N = {b + d} : {c - a} = {x}.",
    ]
    return Inti(teks, str(x), pengecoh, langkah)


def _verifikator_tebak_bilangan(p: Mapping) -> str:
    a, b, c = p["a"], p["b"], p["c"]
    d = c * p["x"] - a * p["x"] - b
    hasil = [n for n in range(1, 1000) if a * n + b == c * n - d]
    assert len(hasil) == 1
    return str(hasil[0])


daftar("ari_tebak_bilangan", TOPIK, 2, _sampler_tebak_bilangan, _inti_tebak_bilangan, _verifikator_tebak_bilangan)


# --- osn_ari_jumlah_selisih: dua bilangan dari jumlah dan selisih, ditanya hasil kali --------------

def _sampler_jumlah_selisih(rng) -> Dict:
    x = rng.randint(5, 90)
    return {"x": x, "y": rng.randint(2, x - 1) if x > 3 else 1, "tanya": rng.randrange(2)}


def _inti_jumlah_selisih(p: Mapping) -> Inti:
    x, y = p["x"], p["y"]
    jumlah, selisih = x + y, x - y
    hasil = x * y if p["tanya"] else x
    tanya = "hasil kali kedua bilangan itu" if p["tanya"] else "bilangan yang lebih besar"
    teks = f"Jumlah dua bilangan adalah {jumlah} dan selisihnya {selisih}. Berapakah {tanya}?"
    pengecoh = pengecoh_angka([
        (jumlah * selisih, "mengalikan jumlah dan selisih"),
        (y if p["tanya"] == 0 else x + y, "menjawab bilangan yang lain"),
        (jumlah // 2 if jumlah % 2 == 0 else jumlah + 1, "membagi dua jumlahnya saja"),
        ((jumlah // 2) ** 2 if p["tanya"] else selisih, "salah memisahkan bilangan"),
        (hasil + selisih, "salah hitung"),
    ])
    langkah = [
        f"Bilangan besar = ({jumlah} + {selisih}) : 2 = {x}.",
        f"Bilangan kecil = ({jumlah} - {selisih}) : 2 = {y}.",
        f"Hasil kali = {x} x {y} = {x * y}." if p["tanya"] else f"Jadi bilangan yang lebih besar {x}.",
    ]
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_jumlah_selisih(p: Mapping) -> str:
    jumlah, selisih = p["x"] + p["y"], p["x"] - p["y"]
    for kecil in range(1, jumlah):
        besar = jumlah - kecil
        if besar - kecil == selisih:
            return str(besar * kecil if p["tanya"] else besar)
    raise AssertionError("tidak ditemukan")


daftar("ari_jumlah_selisih", TOPIK, 1, _sampler_jumlah_selisih, _inti_jumlah_selisih, _verifikator_jumlah_selisih)


# --- osn_ari_debit_bocor: mengisi bak sambil bocor ------------------------------------------------

def _sampler_debit_bocor(rng) -> Dict:
    masuk = rng.randint(6, 30)
    bocor = rng.randint(1, masuk - 2)
    menit = rng.randint(8, 60)
    return {"masuk": masuk, "bocor": bocor, "menit": menit}


def _inti_debit_bocor(p: Mapping) -> Inti:
    masuk, bocor, menit = p["masuk"], p["bocor"], p["menit"]
    isi = (masuk - bocor) * menit
    teks = (f"Sebuah bak mandi kosong berisi {angka(isi)} liter bila penuh. Bak diisi air dengan debit {masuk} liter per "
            f"menit, tetapi bak itu bocor sehingga air keluar {bocor} liter per menit. Berapa menit bak itu penuh?")
    pengecoh = pengecoh_angka([
        (isi // masuk if isi % masuk == 0 else menit - 2, "lupa memperhitungkan kebocoran"),
        (isi // (masuk + bocor) if isi % (masuk + bocor) == 0 else menit - 3, "menjumlah debit masuk dan bocor"),
        (isi // bocor if isi % bocor == 0 else menit + 7, "memakai debit bocor saja"),
        (menit * 60, "mengubah ke detik"),
        (menit + 1, "salah hitung"),
    ])
    langkah = [f"Tambahan air bersih tiap menit = {masuk} - {bocor} = {masuk - bocor} liter.",
               f"Waktu = {angka(isi)} : {masuk - bocor} = {menit} menit."]
    return Inti(teks, str(menit), pengecoh, langkah)


def _verifikator_debit_bocor(p: Mapping) -> str:
    isi_penuh = (p["masuk"] - p["bocor"]) * p["menit"]
    isi = 0
    for menit in range(1, BATAS_COBA):
        isi += p["masuk"] - p["bocor"]
        if isi >= isi_penuh:
            return str(menit)
    raise AssertionError("tidak ditemukan")


daftar("ari_debit_bocor", TOPIK, 2, _sampler_debit_bocor, _inti_debit_bocor, _verifikator_debit_bocor)


# --- osn_ari_skala: jarak pada peta ke jarak sebenarnya ------------------------------------------

def _sampler_skala(rng) -> Dict:
    return {"cm": rng.randint(2, 25), "skala": rng.choice((100000, 200000, 250000, 300000, 400000, 500000, 1000000,
                                                            1500000, 2000000)), "kota": rng.randrange(4)}


_KOTA = (("Solo", "Semarang"), ("Bogor", "Bandung"), ("Malang", "Kediri"), ("Medan", "Binjai"))


def _inti_skala(p: Mapping) -> Inti:
    cm, skala = p["cm"], p["skala"]
    km = cm * skala // 100000
    a, b = _KOTA[p["kota"]]
    teks = (f"Pada peta berskala 1 : {angka(skala)}, jarak kota {a} dan {b} adalah {cm} cm. Berapa km jarak "
            f"sebenarnya kedua kota itu?")
    pengecoh = pengecoh_angka([
        (cm * skala // 1000, "salah mengubah cm ke km (dibagi 1.000)"),
        (cm * skala // 10000 if cm * skala // 10000 != km else km * 100, "salah mengubah cm ke km (dibagi 10.000)"),
        (skala // 100000, "lupa mengalikan dengan jarak pada peta"),
        (km * 10, "kelebihan satu nol"),
        (km + cm, "menjumlah, bukan mengalikan"),
    ])
    langkah = [f"Jarak sebenarnya = {cm} x {angka(skala)} = {angka(cm * skala)} cm.",
               f"1 km = 100.000 cm, jadi {angka(cm * skala)} cm = {km} km."]
    return Inti(teks, str(km), pengecoh, langkah)


def _verifikator_skala(p: Mapping) -> str:
    cm = p["cm"] * p["skala"]
    meter = cm // 100
    assert meter * 100 == cm and meter % 1000 == 0
    return str(meter // 1000)


def _sampler_skala_aman(rng) -> Dict:
    p = _sampler_skala(rng)
    if (p["cm"] * p["skala"]) % 100000:
        raise C.ParameterTidakSah("jarak harus km bulat")
    return p


daftar("ari_skala", TOPIK, 1, _sampler_skala_aman, _inti_skala, _verifikator_skala)


# --- osn_ari_koin: dua jenis koin, banyak keping dan jumlah uang ---------------------------------

_KOIN = ((500, 1000), (200, 500), (100, 500), (1000, 2000), (2000, 5000))


def _sampler_koin(rng) -> Dict:
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "koin": rng.randrange(len(_KOIN)), "a": rng.randint(3, 30),
            "b": rng.randint(3, 30)}


def _inti_koin(p: Mapping) -> Inti:
    kecil, besar = _KOIN[p["koin"]]
    a, b = p["a"], p["b"]
    jenis = "lembar" if kecil >= 1000 else "keping"
    total = kecil * a + besar * b
    nama = nama_anak(p)
    teks = (f"Tabungan {nama} berisi uang Rp{angka(kecil)}-an dan Rp{angka(besar)}-an sebanyak {a + b} {jenis}, "
            f"dengan jumlah Rp{angka(total)}. Berapa {jenis} uang Rp{angka(kecil)}-an?")
    pengecoh = pengecoh_angka([
        (b, f"menjawab banyak uang Rp{angka(besar)}-an"),
        (total // (kecil + besar) if total % (kecil + besar) == 0 else a + 2, "membagi dengan jumlah kedua nilai"),
        ((besar * (a + b) - total), "lupa membagi dengan selisih nilai"),
        ((a + b) // 2, "membagi rata"),
        (a + 1, "salah hitung"),
    ])
    langkah = [
        f"Andaikan semua Rp{angka(besar)}-an: Rp{angka(besar * (a + b))}.",
        f"Kelebihan Rp{angka(besar * (a + b) - total)}; tiap tukar ke Rp{angka(kecil)}-an mengurangi "
        f"Rp{angka(besar - kecil)}.",
        f"Banyak Rp{angka(kecil)}-an = {besar * (a + b) - total} : {besar - kecil} = {a}.",
    ]
    return Inti(teks, str(a), pengecoh, langkah)


def _verifikator_koin(p: Mapping) -> str:
    kecil, besar = _KOIN[p["koin"]]
    n, total = p["a"] + p["b"], kecil * p["a"] + besar * p["b"]
    hasil = [x for x in range(n + 1) if kecil * x + besar * (n - x) == total]
    assert len(hasil) == 1
    return str(hasil[0])


daftar("ari_koin", TOPIK, 2, _sampler_koin, _inti_koin, _verifikator_koin)


# --- osn_ari_hitung_cerdik: a x b - (a - k) x (b + k), atau jumlah selang-seling -----------------

def _sampler_hitung_cerdik(rng) -> Dict:
    if rng.randrange(2):
        return {"bentuk": "seling", "n": 2 * rng.randint(10, 100) + 1}
    a = rng.randint(1000, 2030)
    return {"bentuk": "kali", "a": a, "b": a + rng.randint(1, 9), "k": rng.randint(1, 4)}


def _inti_hitung_cerdik(p: Mapping) -> Inti:
    if p["bentuk"] == "seling":
        n = p["n"]
        pasang = n // 2
        hasil = n - pasang
        teks = f"Berapakah hasil 1 - 2 + 3 - 4 + 5 - 6 + ... - {n - 1} + {n}?"
        langkah = [f"Kelompokkan: (1 - 2) + (3 - 4) + ... + ({n - 2} - {n - 1}) ada {pasang} pasang, masing-masing -1.",
                   f"Jumlah pasangan = -{pasang}, ditambah suku terakhir {n}: {n} - {pasang} = {hasil}."]
        pengecoh = pengecoh_angka([
            (n, "menjawab suku terakhir"), (n * (n + 1) // 2, "menjumlah semua suku"),
            (pasang, "lupa suku terakhir dan salah tanda"), (hasil + 1, "salah hitung banyak pasangan"),
            (hasil - 1, "salah hitung banyak pasangan"),
        ])
        return Inti(teks, str(hasil), pengecoh, langkah)
    a, b, k = p["a"], p["b"], p["k"]
    hasil = a * b - (a - k) * (b + k)
    teks = f"Berapakah hasil {angka(a)} x {angka(b)} - {angka(a - k)} x {angka(b + k)}?"
    pengecoh = pengecoh_angka([
        (k * k, "hanya menghitung k x k"),
        (k * (b - a), "lupa suku k x k"),
        (hasil + 2 * k * k, "salah tanda suku k x k"),
        (2 * k, "menganggap selisihnya hanya dari penambahan"),
        (hasil + k, "salah hitung"),
    ])
    langkah = [
        f"Tulis {a - k} x {b + k} = ({a} - {k}) x ({b} + {k}) = {a} x {b} + {k} x {a} - {k} x {b} - {k} x {k}.",
        f"Selisihnya = {k} x {b} - {k} x {a} + {k} x {k} = {k} x {b - a} + {k * k}.",
        f"Hasil = {hasil}.",
    ]
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_hitung_cerdik(p: Mapping) -> str:
    if p["bentuk"] == "seling":
        return str(sum(i if i % 2 else -i for i in range(1, p["n"] + 1)))
    return str(p["a"] * p["b"] - (p["a"] - p["k"]) * (p["b"] + p["k"]))


daftar("ari_hitung_cerdik", TOPIK, 2, _sampler_hitung_cerdik, _inti_hitung_cerdik, _verifikator_hitung_cerdik)
