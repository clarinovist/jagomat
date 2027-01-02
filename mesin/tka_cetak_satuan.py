"""Cetakan soal TKA kelompok Satuan: panjang. Memuat juga pembantu bersama modul `_b` dan `_c`.

Pembantu: pilihan ganda, pernyataan (klaim angka dan cara salah pembuatnya), dan soal "pernyataan konversi satuan".
Cara kedua (`hitung`) konversi memakai tabel satuan terkecil, bukan faktor yang dipakai `bangun`.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from functools import partial
from types import MappingProxyType

import tka_cetak as C
import tka_gambar
import tka_gambar_bentuk as bentuk

MATERI_UKUR = "Panjang benda dengan satuan baku"
MATERI_SATUAN = "Hubungan satuan panjang (mm sampai km)"
NAMA = ("Sinta", "Bagas", "Wulan", "Dimas", "Ayu", "Rafi", "Nadia", "Yoga")
# Banyak pernyataan benar yang diundi; "bs" lebih sering satu atau dua.
_JUMLAH_BENAR = MappingProxyType({"banyak": (2, 3), "bs": (1, 1, 2, 2, 3, 0)})
_KETELITIAN = 1000
# Nilai tiap satuan dalam satuan terkecil keluarganya (bulan/tahun keluarga sendiri).
DASAR = MappingProxyType({
    "mm": 1, "cm": 10, "m": 1000, "km": 1000000, "mg": 1, "g": 1000, "kg": 1000000, "mL": 1, "L": 1000,
    "kL": 1000000, "detik": 1, "menit": 60, "jam": 3600, "hari": 86400, "minggu": 604800, "bulan": 1, "tahun": 12})


# --- pembantu pilihan ---------------------------------------------------------

def dengan_satuan(satuan: str):
    return lambda nilai: "%s %s" % (C.angka(nilai), satuan)


def opsi_pg(tulis, jawab, salah) -> tuple:
    """Jawaban benar ditambah `salah` = ((nilai, keterangan, hitungan), ...). Semua nilai harus positif."""
    C.syarat(jawab > 0 and all(nilai > 0 for nilai, _, _ in salah), "nilai pilihan harus positif")
    return (C.Pilihan(tulis(jawab), jawab, benar=True),) + tuple(
        C.Pilihan(tulis(nilai), nilai, keliru=(ket, hitungan)) for nilai, ket, hitungan in salah)


def pilih_mode(rng, cara_per_klaim, bentuk_soal: str) -> tuple:
    """Mode tiap klaim: "benar" atau nama cara salah yang dipakai membuat angka klaimnya."""
    banyak = rng.choice(_JUMLAH_BENAR[bentuk_soal])
    tepat = frozenset(rng.sample(range(len(cara_per_klaim)), banyak))
    return tuple("benar" if i in tepat else rng.choice(daftar) for i, daftar in enumerate(cara_per_klaim))


def klaim_dari(tabel, mode) -> tuple:
    """Angka tiap klaim menurut modenya; angka yang salah wajib beda dari yang benar, positif, dan wajar."""
    klaim = tuple(tabel[m][i] for i, m in enumerate(mode))
    for i, m in enumerate(mode):
        C.syarat(klaim[i] > 0 and _KETELITIAN % Fraction(klaim[i]).denominator == 0, "angka klaim tidak wajar")
        C.syarat(m == "benar" or klaim[i] != tabel["benar"][i], "klaim salah kebetulan benar")
    return klaim


def pola_jebakan(tabel, klaim, cara) -> tuple:
    """Jawaban anak bila satu cara salah dipakai untuk semua pernyataan."""
    return tuple((nama, tuple(k == v for k, v in zip(klaim, tabel[nama]))) for nama in cara)


def pernyataan(teks: str, nilai, mode: str, keliru: tuple, cara: str) -> C.Pilihan:
    if mode == "benar":
        return C.Pilihan(teks, nilai, benar=True, cara=cara)
    return C.Pilihan(teks, nilai, keliru=keliru, cara=cara)


# --- pernyataan konversi satuan -----------------------------------------------

@dataclass(frozen=True)
class Slot:
    """Satu jenis pernyataan. "gabung": a B b k = n k; "tunggal": a B = n k; "balik": n k = v B."""

    jenis: str
    besar: str
    kecil: str
    faktor: int
    salah: tuple  # dua faktor keliru yang lazim


_SISA = MappingProxyType({
    1000: (5, 25, 40, 50, 75, 80, 150, 250, 350, 600), 100: (4, 5, 7, 8, 25, 40, 45, 60, 75), 10: tuple(range(1, 10)),
    60: (5, 10, 15, 20, 25, 30, 40, 45), 24: (2, 3, 5, 6, 8, 9, 10, 15),
    12: tuple(range(1, 12)), 7: tuple(range(1, 7))})
_SISA_BALIK = MappingProxyType({1000: (200, 250, 400, 500, 600, 750), 100: (5, 25, 40, 50, 75)})
_CARA_KONVERSI = ("faktor_a", "faktor_b", "tempel")


def _angka_slot(rng, slot: Slot) -> tuple:
    a = rng.randrange(2, 10)
    if slot.jenis == "balik":
        return a * slot.faktor + rng.choice(_SISA_BALIK[slot.faktor]), 0
    return a, rng.choice(_SISA[slot.faktor]) if slot.jenis == "gabung" else 0


def _nilai_cara(slot: Slot, a: int, b: int, cara: str) -> Fraction:
    """Angka yang didapat anak dengan `cara` ("benar" atau salah satu cara keliru)."""
    if cara == "tempel":
        return Fraction(int("%d%d" % (a, b)) if slot.jenis == "gabung" else a)
    faktor = {"benar": slot.faktor, "faktor_a": slot.salah[0], "faktor_b": slot.salah[1]}[cara]
    return Fraction(a, faktor) if slot.jenis == "balik" else Fraction(a * faktor + b)


def _tabel_konversi(slot_pakai, angka_pakai) -> dict:
    return {cara: tuple(_nilai_cara(s, a, b, cara) for s, (a, b) in zip(slot_pakai, angka_pakai))
            for cara in ("benar",) + _CARA_KONVERSI}


def _sampel_konversi(slots, bentuk_soal, cerita, rng) -> dict:
    jumlah = 4 if bentuk_soal == "banyak" else 3
    nomor = tuple(rng.sample(range(len(slots)), jumlah))
    pakai = tuple(slots[i] for i in nomor)
    angka = tuple(_angka_slot(rng, s) for s in pakai)
    daftar = tuple(_CARA_KONVERSI if s.jenis == "gabung" else _CARA_KONVERSI[:2] for s in pakai)
    mode = pilih_mode(rng, daftar, bentuk_soal)
    klaim = klaim_dari(_tabel_konversi(pakai, angka), mode)
    return {"slot": nomor, "angka": angka, "mode": mode, "klaim": klaim,
            "cerita": rng.randrange(len(cerita)), "nama": rng.randrange(len(NAMA))}


def _hitungan(slot: Slot, a: int, b: int, faktor: int, hasil) -> str:
    if slot.jenis == "balik":
        return "%s ÷ %s = %s" % (C.angka(a), C.angka(faktor), C.angka(hasil))
    ekor = " + %s" % C.angka(b) if slot.jenis == "gabung" else ""
    return "%s × %s%s = %s" % (C.angka(a), C.angka(faktor), ekor, C.angka(hasil))


def _keliru_konversi(slot: Slot, a: int, b: int, mode: str, hasil) -> tuple:
    if mode == "benar":
        return ()
    if mode == "tempel":
        return "Angka hanya ditulis berdempetan", "%d dan %d ditempel = %s" % (a, b, C.angka(hasil))
    faktor = slot.salah[_CARA_KONVERSI.index(mode)]
    ket = "1 %s dianggap %s %s" % (slot.besar, C.angka(faktor), slot.kecil)
    return ket, _hitungan(slot, a, b, faktor, hasil)


def _pilihan_konversi(slot: Slot, nomor: int, angka: tuple, klaim, mode: str) -> C.Pilihan:
    a, b = angka
    if slot.jenis == "balik":
        teks = "%s %s = %s %s" % (C.angka(a), slot.kecil, C.angka(klaim), slot.besar)
    else:
        tengah = " %s %s" % (C.angka(b), slot.kecil) if slot.jenis == "gabung" else ""
        teks = "%d %s%s = %s %s" % (a, slot.besar, tengah, C.angka(klaim), slot.kecil)
    satuan = slot.besar if slot.jenis == "balik" else slot.kecil
    benar = _nilai_cara(slot, a, b, "benar")
    cara = "%s %s" % (_hitungan(slot, a, b, slot.faktor, benar), satuan)
    return pernyataan(teks, (nomor, a, b, klaim), mode, _keliru_konversi(slot, a, b, mode, klaim), cara)


def _bangun_konversi(slots, cerita, p) -> C.Bahan:
    pilihan = tuple(_pilihan_konversi(slots[i], i, angka, klaim, mode)
                    for i, angka, klaim, mode in zip(p["slot"], p["angka"], p["klaim"], p["mode"]))
    return C.Bahan(tanya=cerita[p["cerita"]].format(nama=NAMA[p["nama"]]), pilihan=pilihan)


def _benar_satuan_terkecil(slot: Slot, a: int, b: int, klaim) -> bool:
    if slot.jenis == "balik":
        return klaim * DASAR[slot.besar] == a * DASAR[slot.kecil]
    return klaim * DASAR[slot.kecil] == a * DASAR[slot.besar] + b * DASAR[slot.kecil]


def _hitung_konversi(slots, p) -> tuple:
    return tuple(_benar_satuan_terkecil(slots[i], a, b, klaim)
                 for i, (a, b), klaim in zip(p["slot"], p["angka"], p["klaim"]))


def _jebakan_konversi(slots, p) -> tuple:
    pakai = tuple(slots[i] for i in p["slot"])
    return pola_jebakan(_tabel_konversi(pakai, p["angka"]), p["klaim"], _CARA_KONVERSI)


def cetakan_konversi(ident: str, materi: str, bentuk_soal: str, slots: tuple, cerita: tuple) -> C.Cetakan:
    """Cetakan "pernyataan konversi"; `cerita` = kalimat soal, boleh memakai {nama}."""
    return C.Cetakan(ident, materi, bentuk_soal, partial(_sampel_konversi, slots, bentuk_soal, cerita),
                     partial(_bangun_konversi, slots, cerita), partial(_hitung_konversi, slots),
                     partial(_jebakan_konversi, slots))


# --- gambar penggaris ---------------------------------------------------------

PANJANG_PENGGARIS = 15
_X_NOL, _PX_CM = 17, 19


def _x(cm: float) -> float:
    return _X_NOL + cm * _PX_CM


def _penggaris(y: int) -> str:
    isi = [bentuk.kotak(7, y, 306, 44, 0.06)]
    isi += [bentuk.garis((_x(i / 2), y), (_x(i / 2), y + (8 if i % 2 else 14)))
            for i in range(2 * PANJANG_PENGGARIS + 1)]
    isi += [bentuk.teks(_x(cm), y + 32, cm, 13) for cm in range(PANJANG_PENGGARIS + 1)]
    return "".join(isi)


def _benda_di_penggaris(nama: str, a: int, b: int, y: int, y_nama: int, y_tepi: int) -> str:
    """Batang dari angka a sampai b, dengan garis bantu putus-putus ke tepi penggaris."""
    tepi_batang = y + 16 if y_tepi > y else y
    return "".join([
        bentuk.teks(_x((a + b) / 2), y_nama, nama, 14), bentuk.kotak(_x(a), y, (b - a) * _PX_CM, 16, 0.4),
        bentuk.garis((_x(a), tepi_batang), (_x(a), y_tepi), putus=True),
        bentuk.garis((_x(b), tepi_batang), (_x(b), y_tepi), putus=True)])


def _gambar_satu(nama: str, a: int, b: int) -> tuple:
    alt = "Penggaris 0 sampai %d cm. %s membentang dari angka %d sampai angka %d." % (
        PANJANG_PENGGARIS, nama.capitalize(), a, b)
    isi = _penggaris(52) + _benda_di_penggaris(nama, a, b, 24, 17, 52)
    return tka_gambar._bingkai(alt, isi, 104), alt


def _gambar_dua(atas: tuple, bawah: tuple) -> tuple:
    alt = "Penggaris 0 sampai %d cm. %s dari angka %d sampai %d. %s dari angka %d sampai %d." % (
        (PANJANG_PENGGARIS, atas[0].capitalize()) + atas[1:] + (bawah[0].capitalize(),) + bawah[1:])
    isi = (_penggaris(52) + _benda_di_penggaris(atas[0], atas[1], atas[2], 24, 17, 52)
           + _benda_di_penggaris(bawah[0], bawah[1], bawah[2], 108, 142, 96))
    return tka_gambar._bingkai(alt, isi, 152), alt


def _cm_terlewati(a: int, b: int) -> int:
    """Cara kedua: mencacah ruas 1 cm yang tertutup benda."""
    return sum(1 for awal in range(PANJANG_PENGGARIS) if a <= awal < b)


# --- satu benda di penggaris --------------------------------------------------

# (benda, panjang terpendek, panjang terpanjang dalam cm): ukuran nyata yang muat di penggaris
_BENDA = (("penghapus", 3, 6), ("pensil pendek", 6, 11), ("klip", 3, 5), ("paku", 4, 9), ("peniti", 3, 5),
          ("krayon", 5, 9))


def _sampel_penggaris(rng):
    nomor, a = rng.randrange(len(_BENDA)), rng.randrange(2, 7)
    panjang = rng.randrange(_BENDA[nomor][1], _BENDA[nomor][2] + 1)
    C.syarat(2 * a + panjang <= PANJANG_PENGGARIS, "angka yang dijumlah melewati penggaris")
    return {"a": a, "b": a + panjang, "benda": nomor, "nama": rng.randrange(len(NAMA))}


def _bangun_penggaris(p):
    a, b, benda = p["a"], p["b"], _BENDA[p["benda"]][0]
    jawab = b - a
    gambar, alt = _gambar_satu(benda, a, b)
    salah = (
        (b, "Hanya membaca angka di ujung kanan", "%d − 0 = %d" % (b, b)),
        (jawab + 1, "Menghitung angka, bukan jarak", "%d − %d + 1 = %d" % (b, a, jawab + 1)),
        (a + b, "Kedua angka malah dijumlah", "%d + %d = %d" % (a, b, a + b)))
    return C.Bahan(
        tanya="%s mengukur %s dengan penggaris seperti pada gambar. Berapa panjang %s itu?"
              % (NAMA[p["nama"]], benda, benda),
        pilihan=opsi_pg(dengan_satuan("cm"), jawab, salah),
        langkah=(("Baca kedua ujungnya", "angka %d dan angka %d" % (a, b)),
                 ("Kurangkan kedua angka", "%d − %d = %d cm" % (b, a, jawab))),
        gambar=gambar, alt=alt)


def _hitung_penggaris(p):
    return _cm_terlewati(p["a"], p["b"])


def _jebakan_penggaris(p):
    a, b = p["a"], p["b"]
    return (("ujung kanan", b), ("cacah angka", b - a + 1), ("angka di antara", b - a - 1), ("dijumlah", a + b),
            ("ujung kiri", a))


# --- dua benda di penggaris ---------------------------------------------------

# ((benda pertama, cm), (benda kedua yang lebih pendek, cm))
_PASANGAN = ((("pensil pendek", range(7, 12)), ("penghapus", range(3, 7))),
             (("krayon", range(6, 10)), ("klip", range(3, 6))),
             (("paku", range(6, 10)), ("peniti", range(3, 6))),
             (("pensil pendek", range(8, 12)), ("krayon", range(5, 8))),
             (("krayon", range(7, 10)), ("penghapus", range(3, 7))))
_CARA_DUA = ("ujung", "cacah", "operasi")


def _tabel_dua(a1, b1, a2, b2) -> dict:
    """(panjang pertama, selisih, sambungan) menurut tiap cara."""
    x, y = b1 - a1, b2 - a2
    return {"benar": (x, x - y, x + y), "ujung": (b1, b1 - b2, b1 + b2),
            "cacah": (x + 1, x - y, x + y + 2), "operasi": (x, x + y, x - y)}


def _sampel_dua(rng):
    a1, a2 = rng.randrange(2, 6), rng.randrange(1, 8)
    benda = rng.randrange(len(_PASANGAN))
    x, y = (rng.choice(ukuran) for _, ukuran in _PASANGAN[benda])
    C.syarat(y < x and max(a1 + x, a2 + y) <= PANJANG_PENGGARIS, "benda melewati penggaris atau tidak lebih pendek")
    mode = pilih_mode(rng, (("ujung", "cacah"), ("ujung", "operasi"), _CARA_DUA), "bs")
    return {"a1": a1, "b1": a1 + x, "a2": a2, "b2": a2 + y, "mode": mode,
            "klaim": klaim_dari(_tabel_dua(a1, a1 + x, a2, a2 + y), mode), "benda": benda}


def _keliru_dua(p, i: int) -> tuple:
    a1, b1, a2, b2 = p["a1"], p["b1"], p["a2"], p["b2"]
    x, y, n = b1 - a1, b2 - a2, p["klaim"][i]
    cacah = "Menghitung angka, bukan jarak"
    daftar = {
        (0, "ujung"): ("Hanya membaca angka di ujung kanan", "%d − 0 = %d" % (b1, n)),
        (0, "cacah"): (cacah, "%d − %d + 1 = %d" % (b1, a1, n)),
        (1, "ujung"): ("Hanya membandingkan ujung kanan", "%d − %d = %d" % (b1, b2, n)),
        (1, "operasi"): ("Selisih dikerjakan dengan tambah", "%d + %d = %d" % (x, y, n)),
        (2, "ujung"): ("Menjumlah angka di ujung kanan", "%d + %d = %d" % (b1, b2, n)),
        (2, "cacah"): (cacah, "%d + %d = %d" % (x + 1, y + 1, n)),
        (2, "operasi"): ("Sambungan dikerjakan dengan kurang", "%d − %d = %d" % (x, y, n))}
    return daftar.get((i, p["mode"][i]), ())


def _bangun_dua(p):
    a1, b1, a2, b2 = p["a1"], p["b1"], p["a2"], p["b2"]
    satu, dua = (nama for nama, _ in _PASANGAN[p["benda"]])
    x, y = b1 - a1, b2 - a2
    teks = ("Panjang %s adalah %d cm." % (satu, p["klaim"][0]),
            "%s %d cm lebih panjang daripada %s." % (satu.capitalize(), p["klaim"][1], dua),
            "Jika %s dan %s disambung lurus tanpa bertumpuk, panjangnya %d cm." % (satu, dua, p["klaim"][2]))
    cara = ("%d − %d = %d cm" % (b1, a1, x), "%d − %d = %d cm" % (x, y, x - y), "%d + %d = %d cm" % (x, y, x + y))
    gambar, alt = _gambar_dua((satu, a1, b1), (dua, a2, b2))
    return C.Bahan(
        tanya="Perhatikan gambar %s dan %s. Tentukan benar atau salah untuk setiap pernyataan." % (satu, dua),
        pilihan=tuple(pernyataan(teks[i], (i, p["klaim"][i]), p["mode"][i], _keliru_dua(p, i), cara[i])
                      for i in range(3)),
        gambar=gambar, alt=alt)


def _hitung_dua(p):
    x, y = _cm_terlewati(p["a1"], p["b1"]), _cm_terlewati(p["a2"], p["b2"])
    n = p["klaim"]
    return (n[0] == x, y + n[1] == x, n[2] - x == y)


def _jebakan_dua(p):
    return pola_jebakan(_tabel_dua(p["a1"], p["b1"], p["a2"], p["b2"]), p["klaim"], _CARA_DUA)


# --- penggaris dipakai berulang -----------------------------------------------

# (benda, paling sedikit dan paling banyak kali penuh untuk penggaris 30 cm)
_PERABOT = (("meja guru", 3, 5), ("bangku taman", 4, 6), ("papan mading", 4, 7), ("karpet kelas", 6, 8),
            ("rak sepatu", 2, 4))


def _sampel_ulang(rng):
    nomor = rng.randrange(len(_PERABOT))
    _, sedikit, banyak = _PERABOT[nomor]
    return {"benda": nomor, "n": rng.randrange(sedikit, banyak + 1), "r": 30, "s": rng.randrange(4, 27),
            "nama": rng.randrange(len(NAMA))}


def _bangun_ulang(p):
    benda, n, r, s = _PERABOT[p["benda"]][0], p["n"], p["r"], p["s"]
    jawab = n * r + s
    salah = (
        (n * r, "Sisanya lupa ditambahkan", "%d × %d = %d" % (n, r, n * r)),
        ((n + 1) * r, "Sisa dihitung satu penggaris penuh", "(%d + 1) × %d = %d" % (n, r, (n + 1) * r)),
        (n * r - s, "Sisa dikurangkan, bukan ditambah", "%d × %d − %d = %d" % (n, r, s, n * r - s)))
    return C.Bahan(
        tanya="%s mengukur panjang %s dengan penggaris %d cm. Penggaris itu diletakkan berurutan %d kali penuh, "
              "dan masih tersisa %d cm yang belum terukur. Berapa panjang %s itu?"
              % (NAMA[p["nama"]], benda, r, n, s, benda),
        pilihan=opsi_pg(dengan_satuan("cm"), jawab, salah),
        langkah=(("Bagian yang penuh", "%d × %d = %d cm" % (n, r, n * r)),
                 ("Tambahkan sisanya", "%d + %d = %d cm" % (n * r, s, jawab))))


def _hitung_ulang(p):
    penuh = sum(1 for _ in range(p["n"]) for _ in range(p["r"]))
    return penuh + len(range(p["s"]))


def _jebakan_ulang(p):
    n, r, s = p["n"], p["r"], p["s"]
    return (("lupa sisa", n * r), ("sisa penuh", (n + 1) * r), ("sisa dikurang", n * r - s), ("dijumlah", n + s),
            ("satu penggaris", r + s))


# --- memotong tali ------------------------------------------------------------

_GULUNGAN = ("tali", "pita", "kawat", "kain", "benang kasur")


def _sampel_potong(rng):
    m, k, c = rng.randrange(2, 7), rng.randrange(3, 9), rng.randrange(15, 100, 5)
    C.syarat(m * 100 - k * c >= 10, "potongan melebihi panjang awal")
    return {"m": m, "k": k, "c": c, "benda": rng.randrange(len(_GULUNGAN)), "nama": rng.randrange(len(NAMA))}


def _bangun_potong(p):
    m, k, c = p["m"], p["k"], p["c"]
    benda = _GULUNGAN[p["benda"]]
    awal, pakai = m * 100, k * c
    salah = (
        (awal - c, "Hanya satu potongan dikurangkan", "%s − %d = %s" % (C.angka(awal), c, C.angka(awal - c))),
        (pakai, "Itu yang terpakai, bukan sisanya", "%d × %d = %s" % (k, c, C.angka(pakai))),
        (awal - k, "Banyak potongan yang dikurangkan",
         "%s − %d = %s" % (C.angka(awal), k, C.angka(awal - k))))
    return C.Bahan(
        tanya="%s mempunyai %s sepanjang %d m. Dari %s itu ia memotong %d potongan, masing-masing %d cm. "
              "Berapa sentimeter %s yang tersisa?" % (NAMA[p["nama"]], benda, m, benda, k, c, benda),
        pilihan=opsi_pg(dengan_satuan("cm"), awal - pakai, salah),
        langkah=(("Ubah meter ke sentimeter", "%d × 100 = %s cm" % (m, C.angka(awal))),
                 ("Panjang semua potongan", "%d × %d = %s cm" % (k, c, C.angka(pakai))),
                 ("Cari sisanya", "%s − %s = %s cm" % (C.angka(awal), C.angka(pakai), C.angka(awal - pakai)))))


def _hitung_potong(p):
    sisa_mm = p["m"] * DASAR["m"]
    for _ in range(p["k"]):
        sisa_mm -= p["c"] * DASAR["cm"]
    return Fraction(sisa_mm, DASAR["cm"])


def _jebakan_potong(p):
    m, k, c = p["m"], p["k"], p["c"]
    return (("satu potong", m * 100 - c), ("terpakai", k * c), ("banyak potongan", m * 100 - k),
            ("pengali 1000", m * 1000 - k * c),
            ("pengali 10", m * 10 - k * c), ("dijumlah", m * 100 + k * c))


# --- pergi pulang beberapa hari -----------------------------------------------

_TUJUAN = ("sekolah", "sanggar tari", "tempat les", "lapangan", "taman baca")


def _sampel_pulang(rng):
    return {"a": rng.randrange(1, 4), "b": rng.choice((20, 40, 50, 60, 75, 80)), "h": rng.randrange(3, 7),
            "tujuan": rng.randrange(len(_TUJUAN)), "nama": rng.randrange(len(NAMA))}


def _jarak_km(p) -> tuple:
    """(jarak benar, jarak bila b meter ditulis di tempat desimal yang salah), dalam km."""
    return Fraction(p["a"] * 1000 + p["b"], 1000), p["a"] + Fraction(p["b"], 100)


def _bangun_pulang(p):
    a, b, h = p["a"], p["b"], p["h"]
    d, keliru_d = _jarak_km(p)
    nama, tujuan = NAMA[p["nama"]], _TUJUAN[p["tujuan"]]
    t = C.angka
    salah = (
        (d * h, "Perjalanan pulang tidak dihitung", "%s × %d = %s" % (t(d), h, t(d * h))),
        (d * 2, "Hanya dihitung satu hari", "%s × 2 = %s" % (t(d), t(d * 2))),
        (keliru_d * 2 * h, "%d m ditulis %s km" % (b, t(Fraction(b, 100))),
         "%s × 2 × %d = %s" % (t(keliru_d), h, t(keliru_d * 2 * h))))
    return C.Bahan(
        tanya="Jarak rumah %s ke %s adalah %d km %d m. Setiap hari %s pergi dan pulang lewat jalan yang sama. "
              "Berapa kilometer jarak yang ditempuhnya selama %d hari?" % (nama, tujuan, a, b, nama, h),
        pilihan=opsi_pg(dengan_satuan("km"), d * 2 * h, salah),
        langkah=(("Ubah ke kilometer", "%d km %d m = %s km" % (a, b, t(d))),
                 ("Pergi dan pulang", "%s × 2 = %s km" % (t(d), t(d * 2))),
                 ("Selama %d hari" % h, "%s × %d = %s km" % (t(d * 2), h, t(d * 2 * h)))))


def _hitung_pulang(p):
    meter = 0
    for _ in range(p["h"]):
        for _arah in ("pergi", "pulang"):
            meter += p["a"] * 1000 + p["b"]
    return Fraction(meter, 1000)


def _jebakan_pulang(p):
    d, keliru_d = _jarak_km(p)
    h = p["h"]
    return (("tanpa pulang", d * h), ("satu hari", d * 2), ("desimal salah", keliru_d * 2 * h),
            ("meter diabaikan", p["a"] * 2 * h), ("hari ditambah", d * 2 + h))


_SLOT_PANJANG = (
    Slot("gabung", "km", "m", 1000, (100, 10000)), Slot("gabung", "m", "cm", 100, (10, 1000)),
    Slot("gabung", "cm", "mm", 10, (1, 100)), Slot("balik", "m", "cm", 100, (10, 1000)),
    Slot("balik", "km", "m", 1000, (100, 10000)))
_CERITA_PANJANG = (
    "Pilih semua pernyataan yang benar tentang satuan panjang.",
    "{nama} menulis beberapa catatan tentang satuan panjang. Pilih semua catatan yang benar.",
    "Pilih semua pasangan ukuran panjang yang sama besar.")

CETAKAN = (
    C.Cetakan("tka_ukur_penggaris", MATERI_UKUR, "pg", _sampel_penggaris, _bangun_penggaris, _hitung_penggaris,
              _jebakan_penggaris),
    C.Cetakan("tka_ukur_dua_benda", MATERI_UKUR, "bs", _sampel_dua, _bangun_dua, _hitung_dua, _jebakan_dua),
    C.Cetakan("tka_ukur_penggaris_berulang", MATERI_UKUR, "pg", _sampel_ulang, _bangun_ulang, _hitung_ulang,
              _jebakan_ulang),
    C.Cetakan("tka_panjang_potong", MATERI_SATUAN, "pg", _sampel_potong, _bangun_potong, _hitung_potong,
              _jebakan_potong),
    cetakan_konversi("tka_panjang_konversi", MATERI_SATUAN, "banyak", _SLOT_PANJANG, _CERITA_PANJANG),
    C.Cetakan("tka_panjang_pergi_pulang", MATERI_SATUAN, "pg", _sampel_pulang, _bangun_pulang, _hitung_pulang,
              _jebakan_pulang),
)
