"""Template OSN topik Statistika & Pengukuran gelombang 2 (bank `osn`): data dalam tabel (diagram batang),
diagram lingkaran, lama kegiatan dalam menit, skor benar-salah, dan takaran gelas berantai.

Celah cakupan terhadap 908 soal OSN-K/OSN-P/kecamatan 2016-2026 (riset 13 Des 2026). Teks buatan Jagomat; data
diagram ditulis sebagai daftar nilai. Verifikator menghitung ulang dengan enumerasi, simulasi, atau pecahan eksak.
"""
from __future__ import annotations

from fractions import Fraction
from typing import Dict, Mapping

import contest_core as C
from contest_templates_osn_dasar import Inti, angka, daftar, nama_anak, pengecoh_angka

TOPIK = "statistika_pengukuran"
_KATEGORI = (("Vanila", "Cokelat", "Stroberi", "Mangga", "Durian"), ("Senin", "Selasa", "Rabu", "Kamis", "Jumat"),
             ("Sepak bola", "Basket", "Renang", "Bulu tangkis", "Catur"))


# --- osn_sta_data_persen: persentase dua kategori dari data diagram batang -------------------------

def _sampler_data_persen(rng) -> Dict:
    total = rng.choice((20, 25, 40, 50))
    potong = sorted(rng.sample(range(1, total), 4))
    nilai = [b - a for a, b in zip([0] + potong, potong + [total])]
    if min(nilai) < 1:
        raise C.ParameterTidakSah("setiap kategori minimal satu")
    i, j = rng.sample(range(5), 2)
    if (nilai[i] + nilai[j]) * 100 % total:
        raise C.ParameterTidakSah("persen harus bulat")
    return {"kat": rng.randrange(len(_KATEGORI)), "nilai": nilai, "i": i, "j": j, "nama": rng.randrange(len(C.NAMA_ANAK))}


def _inti_data_persen(p: Mapping) -> Inti:
    kat, nilai, i, j = _KATEGORI[p["kat"]], p["nilai"], p["i"], p["j"]
    total = sum(nilai)
    gabung = nilai[i] + nilai[j]
    persen = gabung * 100 // total
    data = ", ".join(f"{k} {v}" for k, v in zip(kat, nilai))
    pokok = "rasa es krim kesukaan" if p["kat"] == 0 else ("hari datang ke perpustakaan" if p["kat"] == 1
                                                           else "olahraga kesukaan")
    nama = nama_anak(p)
    teks = (f"{nama} mendata {pokok} teman sekelasnya dan menggambarkannya dalam diagram batang dengan nilai: {data}. "
            f"Berapa persen teman yang memilih {kat[i]} atau {kat[j]}?")
    pengecoh = pengecoh_angka([
        (gabung, "menjawab banyak anak, bukan persen"),
        (nilai[i] * 100 // total, f"hanya menghitung {kat[i]}"),
        (gabung * 100 // (total - gabung) if (gabung * 100) % (total - gabung) == 0 else persen + 5,
         "membagi dengan anak yang tidak memilih"),
        (persen + 10, "salah membaca satu batang"),
        (100 - persen, "menghitung yang tidak memilih"),
    ])
    langkah = [f"Jumlah semua data = {' + '.join(str(v) for v in nilai)} = {total}.",
               f"{kat[i]} + {kat[j]} = {nilai[i]} + {nilai[j]} = {gabung}.",
               f"Persen = {gabung} : {total} x 100% = {persen}%."]
    return Inti(teks, str(persen), pengecoh, langkah)


def _verifikator_data_persen(p: Mapping) -> str:
    total = sum(p["nilai"])
    pilih = p["nilai"][p["i"]] + p["nilai"][p["j"]]
    hasil = Fraction(pilih * 100, total)
    assert hasil.denominator == 1
    return str(hasil.numerator)


daftar("sta_data_persen", TOPIK, 1, _sampler_data_persen, _inti_data_persen, _verifikator_data_persen)


# --- osn_sta_lingkaran: diagram lingkaran dalam derajat -------------------------------------------

def _sampler_lingkaran(rng) -> Dict:
    total = rng.choice((36, 40, 60, 72, 90, 120, 180, 360))
    satu = 360 // total
    potong = sorted(rng.sample(range(1, total), 3))
    banyak = [b - a for a, b in zip([0] + potong, potong + [total])]
    return {"total": total, "derajat": [x * satu for x in banyak], "i": rng.randrange(4), "j": rng.randrange(4),
            "kat": rng.randrange(len(_KATEGORI))}


def _inti_lingkaran(p: Mapping) -> Inti:
    total, derajat, i, j = p["total"], p["derajat"], p["i"], p["j"]
    kat = _KATEGORI[p["kat"]][:4]
    banyak = [d * total // 360 for d in derajat]
    tampil = list(range(4))
    tampil.remove(i)
    data = ", ".join(f"{kat[k]} {derajat[k]} derajat" for k in tampil)
    if i == j:
        tanya, kunci = f"Berapa siswa yang memilih {kat[i]}?", banyak[i]
        langkah_akhir = f"Banyak siswa {kat[i]} = {derajat[i]} : 360 x {total} = {kunci}."
    else:
        tanya = f"Berapa selisih banyak siswa yang memilih {kat[i]} dan {kat[j]}?"
        kunci = abs(banyak[i] - banyak[j])
        langkah_akhir = (f"{kat[i]} = {banyak[i]} siswa, {kat[j]} = {banyak[j]} siswa; selisih = {kunci}.")
    teks = (f"Diagram lingkaran menunjukkan pilihan {total} siswa: {data}, dan sisanya {kat[i]}. {tanya}")
    if kunci == 0:
        kunci_teks = "0"
    else:
        kunci_teks = str(kunci)
    pengecoh = pengecoh_angka([
        (derajat[i], "menjawab besar sudut, bukan banyak siswa"),
        (360 - sum(derajat[k] for k in tampil), "berhenti di sudut sisa"),
        (kunci + total // 10, "salah membagi"),
        (kunci * 2 if kunci else 3, "salah hitung"),
        (abs(derajat[i] - derajat[j]) if i != j else total - banyak[i], "menghitung selisih sudut"),
    ])
    langkah = [f"Sudut {kat[i]} = 360 - ({' + '.join(str(derajat[k]) for k in tampil)}) = {derajat[i]} derajat.",
               f"Satu siswa = 360 : {total} = {360 // total} derajat.", langkah_akhir]
    return Inti(teks, kunci_teks, pengecoh, langkah)


def _verifikator_lingkaran(p: Mapping) -> str:
    siswa = []
    for k, d in enumerate(p["derajat"]):
        siswa += [k] * (d * p["total"] // 360)
    assert len(siswa) == p["total"]
    a, b = siswa.count(p["i"]), siswa.count(p["j"])
    return str(a if p["i"] == p["j"] else abs(a - b))


def _sampler_lingkaran_aman(rng) -> Dict:
    p = _sampler_lingkaran(rng)
    b = [d * p["total"] // 360 for d in p["derajat"]]
    if p["i"] != p["j"] and b[p["i"]] == b[p["j"]]:
        raise C.ParameterTidakSah("selisih nol tidak menarik")
    return p


daftar("sta_lingkaran", TOPIK, 2, _sampler_lingkaran_aman, _inti_lingkaran, _verifikator_lingkaran)


# --- osn_sta_lama_kegiatan: lama kegiatan dari jam mulai dan selesai (menit) -----------------------

def _sampler_lama_kegiatan(rng) -> Dict:
    mulai = rng.randint(6 * 60, 14 * 60)
    return {"mulai": mulai - mulai % 5, "lama": rng.randint(7, 60) * 5, "rehat": rng.choice((0, 15, 20, 30)),
            "nama": rng.randrange(len(C.NAMA_ANAK))}


def _jam(menit: int) -> str:
    return f"{menit // 60:02d}.{menit % 60:02d}"


def _inti_lama_kegiatan(p: Mapping) -> Inti:
    mulai, lama, rehat = p["mulai"], p["lama"], p["rehat"]
    selesai = mulai + lama + rehat
    nama = nama_anak(p)
    tambahan = f" Di tengah kegiatan ada istirahat {rehat} menit yang tidak dihitung sebagai waktu belajar." if rehat else ""
    teks = (f"{nama} mulai belajar kelompok pukul {_jam(mulai)} dan selesai pukul {_jam(selesai)}.{tambahan} "
            f"Berapa menit lama {nama} benar-benar belajar?")
    salah_jam = (selesai // 60 - mulai // 60) * 100 + (selesai % 60 - mulai % 60)
    pengecoh = pengecoh_angka([
        (lama + rehat, "lupa mengurangi istirahat") if rehat else (lama + 15, "mengurangi istirahat yang tidak ada"),
        (salah_jam - rehat if salah_jam - rehat > 0 else lama + 40, "mengurangkan jam seperti bilangan biasa (1 jam = 100 menit)"),
        (lama - rehat if lama > rehat and rehat else lama + 5, "mengurangi istirahat dua kali"),
        (lama + 60, "salah satu jam"),
        (lama - 10, "salah hitung menit"),
    ])
    langkah = [f"Dari {_jam(mulai)} sampai {_jam(selesai)} = {selesai - mulai} menit (1 jam = 60 menit)."]
    langkah.append(f"Dikurangi istirahat: {selesai - mulai} - {rehat} = {lama} menit." if rehat
                   else f"Jadi lama belajar {lama} menit.")
    return Inti(teks, str(lama), pengecoh, langkah)


def _verifikator_lama_kegiatan(p: Mapping) -> str:
    jam, menit = divmod(p["mulai"], 60)
    akhir = p["mulai"] + p["lama"] + p["rehat"]
    hitung = 0
    while jam * 60 + menit < akhir:
        menit += 1
        if menit == 60:
            jam, menit = jam + 1, 0
        hitung += 1
    return str(hitung - p["rehat"])


daftar("sta_lama_kegiatan", TOPIK, 1, _sampler_lama_kegiatan, _inti_lama_kegiatan, _verifikator_lama_kegiatan)


# --- osn_sta_skor_lomba: banyak jawaban benar dari skor (benar +a, salah -b, kosong 0) --------------

def _sampler_skor_lomba(rng) -> Dict:
    n = rng.choice((20, 25, 30, 40, 50))
    a, b = rng.choice(((4, 1), (5, 1), (3, 1), (2, 1), (4, 2), (5, 2)))
    kosong = rng.choice((0, 0, rng.randint(1, 6)))
    benar = rng.randint(n // 3, n - kosong)
    return {"n": n, "a": a, "b": b, "kosong": kosong, "benar": benar, "nama": rng.randrange(len(C.NAMA_ANAK))}


def _inti_skor_lomba(p: Mapping) -> Inti:
    n, a, b, kosong, benar = p["n"], p["a"], p["b"], p["kosong"], p["benar"]
    salah = n - kosong - benar
    skor = a * benar - b * salah
    nama = nama_anak(p)
    bagian = (f"{nama} tidak menjawab {kosong} soal dan" if kosong else f"{nama} menjawab semua soal dan")
    teks = (f"Dalam lomba matematika berisi {n} soal, jawaban benar diberi skor {a}, salah diberi skor -{b}, dan tidak "
            f"dijawab diberi skor 0. {bagian} memperoleh skor {skor}. Berapa soal yang dijawab {nama} dengan benar?")
    dijawab = n - kosong
    pengecoh = pengecoh_angka([
        (skor // a if skor % a == 0 and skor // a != benar else benar + 2, "membagi skor dengan skor benar saja"),
        (salah, "menjawab banyak soal yang salah"),
        ((skor + b * n) // (a + b) if (skor + b * n) % (a + b) == 0 and kosong else benar - 1,
         "lupa mengurangi soal yang tidak dijawab"),
        (benar + 1, "salah hitung"),
        (dijawab - benar // 2, "salah selisih skor"),
    ])
    langkah = [f"Soal yang dijawab = {n} - {kosong} = {dijawab}." if kosong else f"Semua {n} soal dijawab.",
               f"Andaikan semua benar: skor {a} x {dijawab} = {a * dijawab}. Selisih dengan skor nyata = "
               f"{a * dijawab - skor}.",
               f"Setiap satu soal salah mengurangi {a} + {b} = {a + b}, jadi soal salah = {a * dijawab - skor} : {a + b} = "
               f"{salah}.",
               f"Soal benar = {dijawab} - {salah} = {benar}."]
    return Inti(teks, str(benar), pengecoh, langkah)


def _verifikator_skor_lomba(p: Mapping) -> str:
    n, a, b, kosong = p["n"], p["a"], p["b"], p["kosong"]
    skor = a * p["benar"] - b * (n - kosong - p["benar"])
    hasil = [x for x in range(n - kosong + 1) if a * x - b * (n - kosong - x) == skor]
    assert len(hasil) == 1
    return str(hasil[0])


daftar("sta_skor_lomba", TOPIK, 2, _sampler_skor_lomba, _inti_skor_lomba, _verifikator_skor_lomba)


# --- osn_sta_takaran: takaran berantai (gelas, botol, ember) ---------------------------------------

def _sampler_takaran(rng) -> Dict:
    return {"x": rng.randint(2, 6), "y": rng.randint(2, 6), "z": rng.randint(2, 5), "ember": rng.randrange(2)}


def _inti_takaran(p: Mapping) -> Inti:
    x, y, z = p["x"], p["y"], p["z"]
    if p["ember"]:
        teks = (f"Sebuah ember dapat diisi penuh dengan {x} botol air. Satu botol dapat diisi penuh dengan {y} gelas air. "
                f"Satu gelas dapat diisi penuh dengan {z} sendok sayur air. Berapa sendok sayur air untuk memenuhi ember?")
        kunci = x * y * z
        langkah = [f"1 ember = {x} botol = {x} x {y} = {x * y} gelas.",
                   f"{x * y} gelas = {x * y} x {z} = {kunci} sendok sayur."]
        pengecoh = pengecoh_angka([(x + y + z, "menjumlah, bukan mengalikan"), (x * y, "lupa satu takaran"),
                                   (y * z, "lupa takaran ember"), (x * y + z, "salah urutan"), (kunci + x, "salah hitung")])
    else:
        teks = (f"Isi gelas A sama dengan {x} kali isi gelas B, dan isi gelas B sama dengan {y} kali isi gelas C. "
                f"Paling sedikit berapa kali gelas C harus dituangkan untuk memenuhi gelas A?")
        kunci = x * y
        langkah = [f"Gelas A = {x} gelas B, dan gelas B = {y} gelas C.", f"Gelas A = {x} x {y} = {kunci} gelas C."]
        pengecoh = pengecoh_angka([(x + y, "menjumlah"), (x, "lupa perbandingan B dan C"), (y, "lupa perbandingan A dan B"),
                                   (kunci + 1, "salah hitung"), (kunci * 2, "salah hitung")])
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_takaran(p: Mapping) -> str:
    sendok = Fraction(1)
    gelas = sendok * (p["z"] if p["ember"] else 1)
    botol = gelas * p["y"]
    besar = botol * p["x"]
    hasil = besar / (sendok if p["ember"] else Fraction(1))
    assert hasil.denominator == 1
    return str(hasil.numerator)


daftar("sta_takaran", TOPIK, 1, _sampler_takaran, _inti_takaran, _verifikator_takaran)
