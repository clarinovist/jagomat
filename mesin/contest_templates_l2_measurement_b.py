"""Template Pengukuran Lomba Level 2, bagian uang, satuan tak baku, timbangan, dan lama belajar (id `ukur_l2_`).

Diimpor dari `contest_templates_l2_measurement`; jangan diimpor sendiri. Verifikator mencoba semua kemungkinan.
"""
from __future__ import annotations

from typing import Dict, Mapping

import contest_core as C
from contest_templates_l2_measurement import BANK, TOPIK, jam_teks, soal_ukur

LEMBAR = (5000, 10000, 20000, 50000)
BARANG = ("buku", "pensil warna", "botol minum", "kotak pensil")
BENDA_TIMBANG = (("apel", "melon", "semangka"), ("kelereng", "bola", "boneka"), ("pensil", "buku", "tas"))
JENGKAL = (("Ayah", "Adik"), ("Ibu", "Kakak"), ("Kakak", "Adik"))


def _rupiah(n: int) -> str:
    return "Rp" + f"{n:,}".replace(",", ".")


# --- 6. ukur_l2_uang_balik: harga satuan dari pembayaran dan kembalian --------------------------

def _sampler_uang_balik(rng) -> Dict:
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "barang": rng.randrange(len(BARANG)),
            "lembar": rng.choice(LEMBAR), "n": rng.randint(1, 3), "q": rng.randint(2, 5),
            "harga": rng.randrange(1000, 20000, 500)}


def _bangun_uang_balik(p: Mapping) -> C.SoalLomba:
    lembar, n, q, harga = p["lembar"], p["n"], p["q"], p["harga"]
    bayar = lembar * n
    kembali = bayar - q * harga
    if kembali <= 0 or bayar > C.BATAS_NILAI:
        raise C.ParameterTidakSah("kembalian harus positif")
    nama = C.NAMA_ANAK[p["nama"] % len(C.NAMA_ANAK)]
    barang = BARANG[p["barang"] % len(BARANG)]
    kunci = str(harga)
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(str(bayar - kembali), f"lupa membagi dengan banyak {barang}"),
        C.Pengecoh(str((bayar + kembali) // q) if (bayar + kembali) % q == 0 else "0", "menambah kembalian, padahal harus mengurangi"),
        C.Pengecoh(str(bayar // q) if bayar % q == 0 else "0", "lupa mengurangi kembalian"),
        C.Pengecoh(str(harga + 500), "salah hitung 500"),
        C.Pengecoh(str(harga - 500), "kurang 500"),
    ])
    lembar_teks = f"{n} lembar uang {_rupiah(lembar)}" if n > 1 else f"selembar uang {_rupiah(lembar)}"
    teks = (f"{nama} membeli {q} {barang} yang harganya sama. Ia membayar dengan {lembar_teks} dan mendapat "
            f"kembalian {_rupiah(kembali)}. Berapa rupiah harga satu {barang}?")
    langkah = [f"Uang yang dibayar: {n} x {_rupiah(lembar)} = {_rupiah(bayar)}.",
               f"Harga {q} {barang}: {_rupiah(bayar)} - {_rupiah(kembali)} = {_rupiah(bayar - kembali)}.",
               f"Harga satu {barang}: {bayar - kembali} : {q} = {kunci}. Jadi {kunci} rupiah."]
    return soal_ukur("ukur_l2_uang_balik", C.JENIS_PG, 2, teks, kunci, pengecoh, langkah, p, angka=True)


def _verifikator_uang_balik(p: Mapping) -> str:
    bayar = p["lembar"] * p["n"]
    kembali = bayar - p["q"] * p["harga"]
    return str(next(h for h in range(1, bayar + 1) if p["q"] * h + kembali == bayar))


# --- 7. ukur_l2_jengkal: perbandingan satuan tak baku --------------------------------------------

def _sampler_jengkal(rng) -> Dict:
    a, b = rng.sample(range(2, 9), 2)
    return {"orang": rng.randrange(len(JENGKAL)), "a": min(a, b), "b": max(a, b), "kali": rng.randint(2, 5)}


def _bangun_jengkal(p: Mapping) -> C.SoalLomba:
    a, b, kali = p["a"], p["b"], p["kali"]
    besar, kecil = JENGKAL[p["orang"] % len(JENGKAL)]
    lemari, kunci_nilai = a * kali, b * kali
    kunci = str(kunci_nilai)
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(str(lemari + (b - a)), "menambah selisihnya, padahal harus dikali"),
        C.Pengecoh(str(lemari), "mengira jengkal semua orang sama panjang"),
        C.Pengecoh(str(lemari * a // b) if lemari * a % b == 0 else "0", "membalik perbandingannya"),
        C.Pengecoh(str(kunci_nilai + b), "kelebihan satu kelompok"),
        C.Pengecoh(str(kunci_nilai - 1), "kurang satu"),
    ])
    teks = (f"Panjang meja sama dengan {a} jengkal {besar} atau {b} jengkal {kecil}. Panjang lemari {lemari} "
            f"jengkal {besar}. Berapa jengkal {kecil} panjang lemari itu?")
    langkah = [f"{lemari} jengkal {besar} = {kali} kali panjang meja ({lemari} : {a} = {kali}).",
               f"Satu meja = {b} jengkal {kecil}, jadi {kali} meja = {kali} x {b}.",
               f"{kali} x {b} = {kunci}. Jadi {kunci} jengkal {kecil}."]
    return soal_ukur("ukur_l2_jengkal", C.JENIS_PG, 2, teks, kunci, pengecoh, langkah, p, angka=True)


def _verifikator_jengkal(p: Mapping) -> str:
    lemari = p["a"] * p["kali"]
    return str(next(x for x in range(1, 1000) if x * p["a"] == lemari * p["b"]))


# --- 8. ukur_l2_timbangan_tiga: tiga benda berantai ----------------------------------------------

def _sampler_timbangan_tiga(rng) -> Dict:
    return {"benda": rng.randrange(len(BENDA_TIMBANG)), "a": rng.randint(2, 5), "m": rng.randint(2, 5),
            "s": rng.randint(1, 4), "n": rng.randint(1, 3)}


def _bangun_timbangan_tiga(p: Mapping) -> C.SoalLomba:
    a, m, s, n = p["a"], p["m"], p["s"], p["n"]
    kecil, sedang, besar = BENDA_TIMBANG[p["benda"] % len(BENDA_TIMBANG)]
    if (a * m) % s or s >= m:
        raise C.ParameterTidakSah("harus bulat dan benda besar lebih berat")
    satu = a * m // s
    kunci_nilai = satu * n
    kunci = str(kunci_nilai)
    pengecoh = C.ambil_pengecoh(kunci, [
        C.Pengecoh(str(a * m * n), f"lupa membagi dengan {s}"),
        C.Pengecoh(str((a + m) * n), "menjumlah, padahal harus dikali"),
        C.Pengecoh(str(satu), f"menghitung untuk 1 {besar} saja"),
        C.Pengecoh(str(kunci_nilai + a), "kelebihan satu kelompok"),
    ])
    besar_teks = f"{s} {besar}" if s > 1 else f"1 {besar}"
    teks = (f"Timbangan seimbang menunjukkan: {a} {kecil} sama berat dengan 1 {sedang}, dan {m} {sedang} sama berat "
            f"dengan {besar_teks}. Berapa {kecil} yang sama berat dengan {n} {besar}?")
    langkah = [f"{m} {sedang} = {m} x {a} = {a * m} {kecil}.",
               (f"Jadi {besar_teks} = {a * m} {kecil}, maka 1 {besar} = {a * m} : {s} = {satu} {kecil}." if s > 1
                else f"Jadi 1 {besar} = {satu} {kecil}."),
               f"{n} {besar} = {n} x {satu} = {kunci} {kecil}. Jadi {kunci}."]
    return soal_ukur("ukur_l2_timbangan_tiga", C.JENIS_PG, 3, teks, kunci, pengecoh, langkah, p, angka=True)


def _verifikator_timbangan_tiga(p: Mapping) -> str:
    berat_kecil = 1
    berat_sedang = p["a"] * berat_kecil
    berat_besar_kali_s = p["m"] * berat_sedang
    return str(next(x for x in range(1, 10000) if x * berat_kecil * p["s"] == berat_besar_kali_s * p["n"]))


# --- 9. ukur_l2_lama_istirahat (isian): lama belajar tanpa istirahat ----------------------------

def _sampler_lama_istirahat(rng) -> Dict:
    return {"nama": rng.randrange(len(C.NAMA_ANAK)), "mulai": rng.randrange(7 * 60, 15 * 60, 5),
            "lama": rng.randrange(90, 240, 5), "istirahat": rng.choice((10, 15, 20, 30))}


def _bangun_lama_istirahat(p: Mapping) -> C.SoalLomba:
    mulai, lama, rehat = p["mulai"], p["lama"], p["istirahat"]
    selesai = mulai + lama + rehat
    if mulai % 60 <= selesai % 60:
        raise C.ParameterTidakSah("harus meminjam jam saat menghitung")
    nama = C.NAMA_ANAK[p["nama"] % len(C.NAMA_ANAK)]
    kunci = str(lama)
    teks = (f"{nama} belajar mulai pukul {jam_teks(mulai)} sampai pukul {jam_teks(selesai)}. Di tengahnya ia "
            f"istirahat {rehat} menit. Berapa menit {nama} benar-benar belajar?")
    total = lama + rehat
    langkah = [f"Dari {jam_teks(mulai)} sampai {jam_teks(selesai)} = {total // 60} jam {total % 60} menit = {total} menit.",
               f"Kurangi istirahat: {total} - {rehat} = {kunci}.",
               f"Jadi {nama} belajar {kunci} menit."]
    return soal_ukur("ukur_l2_lama_istirahat", C.JENIS_ISIAN, 3, teks, kunci, (), langkah, p, angka=True)


def _verifikator_lama_istirahat(p: Mapping) -> str:
    menit, jalan = p["mulai"], 0
    selesai = p["mulai"] + p["lama"] + p["istirahat"]
    while menit < selesai:
        menit += 1
        jalan += 1
    return str(jalan - p["istirahat"])


for _id, _jenis, _tingkat, _s, _b, _v in (
        ("ukur_l2_uang_balik", C.JENIS_PG, 2, _sampler_uang_balik, _bangun_uang_balik, _verifikator_uang_balik),
        ("ukur_l2_jengkal", C.JENIS_PG, 2, _sampler_jengkal, _bangun_jengkal, _verifikator_jengkal),
        ("ukur_l2_timbangan_tiga", C.JENIS_PG, 3, _sampler_timbangan_tiga, _bangun_timbangan_tiga,
         _verifikator_timbangan_tiga),
        ("ukur_l2_lama_istirahat", C.JENIS_ISIAN, 3, _sampler_lama_istirahat, _bangun_lama_istirahat,
         _verifikator_lama_istirahat)):
    C.daftarkan(C.Template(id=_id, topik=TOPIK, jenis=_jenis, tingkat=_tingkat, sampler=_s, bangun=_b,
                           verifikator=_v, bank=BANK))
