"""Delapan jenis soal BARU blueprint cek kelas 2 (level P2; Fase D sisa mockup, jenis disetujui Pemilik 30 Nov 2026).

Daftar jenis dari usulan `docs/plan/2026-11-30-blueprint-kelas-1-2-usulan.md` (kelas 2): pecahan_bagian_sama (T2),
pecahan_dari_kumpulan_awal (T3), ukur_panjang_baku_awal (T3), data_selisih_awal (T3), pecahan_cerita_sisa_awal (T4),
lama_jam_penuh_awal (T4), data_cerita_dua_langkah_awal (T4), bangun_gabung_awal (T4). Batas bilangan kelas 2 = 100: kunci
dan semua pengecoh <= 100. Pecahan hanya setengah (1/2) dan seperempat (1/4), sesuai fase A. Tanpa perkalian formal:
kelipatan ditulis sebagai penjumlahan berulang. PG 4 opsi: tiap jenis punya tiga malrule yang selalu berbeda nilai
dari kunci dan satu sama lain, semuanya bilangan positif (sampler menolak parameter yang membuat dua jawaban sama).
Malrule adalah HIPOTESIS kesalahan umum, bukan diagnosis pasti. Didaftarkan ke topik `cek-blueprint` oleh
`topic_cek_blueprint` (palang hanya_manual dan OSN_CEK_BLUEPRINT sama).
"""
from __future__ import annotations

import random

from templates import Malrule, Soal, saring_malrule

BATAS_UNDI = 200
BATAS_BILANGAN_P2 = 100
NAMA = ("Rina", "Bayu", "Lala", "Doni", "Mira", "Fajar", "Wulan", "Gilang")
KATA_PECAHAN = {2: "setengah (1/2)", 4: "seperempat (1/4)"}


def _beda_positif(nilai) -> bool:
    """Empat jawaban (kunci + tiga pengecoh) berbeda, positif, dan dalam batas kelas 2."""
    nilai = list(nilai)
    return len(set(nilai)) == len(nilai) and min(nilai) > 0 and max(nilai) <= BATAS_BILANGAN_P2


def _tambah_berulang(suku: int, kali: int) -> str:
    return " + ".join([str(suku)] * kali)


# --- pecahan_bagian_sama (tingkat 2) --------------------------------------------

WARNA_PITA = ("merah", "biru", "hijau", "kuning", "ungu", "putih")
JENIS_POTONG = ("setengah", "dua_tidak_sama", "empat_sama")


def _ukuran(potong: str) -> list:
    return [int(x) for x in potong.split("-")]


def jenis_potong(potong: str) -> str:
    """Jenis dari panjang potongan: dua sama = setengah, dua beda, atau empat sama besar."""
    panjang = _ukuran(potong)
    if len(panjang) == 4:
        return "empat_sama"
    return "setengah" if panjang[0] == panjang[1] else "dua_tidak_sama"


def _jawaban_bagian(potongan) -> dict:
    hitung = {j: sum(1 for p in potongan if jenis_potong(p) == j) for j in JENIS_POTONG}
    return {"kunci": hitung["setengah"], "semua_dua": hitung["setengah"] + hitung["dua_tidak_sama"],
            "semua_sama": hitung["setengah"] + hitung["empat_sama"], "tidak_sama": hitung["dua_tidak_sama"]}


def _kalimat_potong(warna: str, potong: str) -> str:
    teks = [f"{x} cm" for x in _ukuran(potong)]
    gabung = teks[0] + " dan " + teks[1] if len(teks) == 2 else ", ".join(teks[:-1]) + ", dan " + teks[-1]
    return f"Pita {warna} dipotong menjadi {gabung}."


def pecahan_bagian_sama(potongan) -> Soal:
    """Mengenali potongan yang sama besar: berapa pita yang terbagi menjadi dua bagian sama besar (setengah).

    `potongan`: satu string per pita, panjang tiap potong dalam cm dipisah "-" (mis. "7-7", "4-4-4-4").
    """
    potongan = list(potongan)
    j = _jawaban_bagian(potongan)
    baris = " ".join(_kalimat_potong(WARNA_PITA[i], p) for i, p in enumerate(potongan))
    teks = (f"Ada {len(potongan)} pita. {baris} "
            "Berapa pita yang dipotong menjadi dua bagian sama besar, sehingga setiap potongnya 1/2 pita?")
    mal = [
        Malrule("bagian_sama.semua_dua", str(j["semua_dua"]), "K", "menghitung semua pita yang dipotong dua tanpa memeriksa sama besar"),
        Malrule("bagian_sama.semua_sama", str(j["semua_sama"]), "K", "mengira semua potongan sama besar adalah setengah, padahal ada yang empat bagian"),
        Malrule("bagian_sama.tidak_sama", str(j["tidak_sama"]), "B", "menghitung pita yang dua potongnya tidak sama besar"),
    ]
    setengah = [WARNA_PITA[i] for i, p in enumerate(potongan) if jenis_potong(p) == "setengah"]
    pembahasan = (f"Setengah berarti dua bagian yang sama besar. Periksa satu per satu: pita yang dua potongnya sama "
                  f"panjang adalah pita {', '.join(setengah)}. Pita yang dua potongnya berbeda panjang bukan setengah, "
                  f"dan pita yang dipotong empat bagian sama besar adalah seperempat. Jadi ada {j['kunci']} pita.")
    kunci = str(j["kunci"])
    return Soal("pecahan_bagian_sama", {"potongan": potongan}, teks, kunci,
                saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="O")


def _satu_potong(rng: random.Random, jenis: str) -> str:
    if jenis == "setengah":
        a = rng.randint(3, 10)
        return f"{a}-{a}"
    if jenis == "dua_tidak_sama":
        a, b = rng.sample(range(2, 11), 2)
        return f"{a}-{b}"
    a = rng.randint(2, 5)
    return "-".join([str(a)] * 4)


def _param_bagian(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        n = rng.choice((5, 6))
        jenis = [rng.choice(JENIS_POTONG) for _ in range(n)]
        if not all(j in jenis for j in JENIS_POTONG):
            continue
        potongan = [_satu_potong(rng, j) for j in jenis]
        if _beda_positif(_jawaban_bagian(potongan).values()):
            return {"potongan": potongan}
    raise RuntimeError("parameter bagian sama tidak ditemukan")


# --- pecahan_dari_kumpulan_awal (tingkat 3) -------------------------------------

BENDA_KUMPULAN = (("kelereng", "di dalam kotak"), ("jeruk", "di keranjang"), ("pensil warna", "di meja"),
                  ("stiker", "di buku"), ("kue", "di piring"))


def _jawaban_kumpulan(n: int, d: int) -> dict:
    return {"kunci": n // d, "semua": n, "tertukar": n // (6 - d), "kurang_penyebut": n - d}


def pecahan_dari_kumpulan_awal(nama: int, benda: int, n: int, d: int) -> Soal:
    """Setengah atau seperempat dari sekumpulan benda (8-20 benda)."""
    orang = NAMA[nama]
    apa, tempat = BENDA_KUMPULAN[benda]
    j = _jawaban_kumpulan(n, d)
    teks = (f"Ada {n} {apa} {tempat}. {orang} mengambil {KATA_PECAHAN[d]} dari semua {apa} itu. "
            f"Berapa {apa} yang diambil {orang}?")
    lain = KATA_PECAHAN[6 - d].split(" (")[0]
    mal = [
        Malrule("kumpulan.semua", str(j["semua"]), "B", f"menjawab banyak semua {apa}, bukan bagiannya"),
        Malrule("kumpulan.tertukar", str(j["tertukar"]), "K", f"tertukar: menghitung {lain}"),
        Malrule("kumpulan.kurang_penyebut", str(j["kurang_penyebut"]), "K", f"mengurangkan {d} dari {n}, padahal harus dibagi {d} sama banyak"),
    ]
    langkah = _tambah_berulang(j["kunci"], d)
    pembahasan = (f"{KATA_PECAHAN[d].split(' (')[0].capitalize()} berarti dibagi {d} sama banyak. "
                  f"Bagi {n} {apa} menjadi {d} kelompok sama banyak: {langkah} = {n}. "
                  f"Satu kelompok berisi {j['kunci']} {apa}.")
    kunci = str(j["kunci"])
    return Soal("pecahan_dari_kumpulan_awal", {"nama": nama, "benda": benda, "n": n, "d": d}, teks, kunci,
                saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="P")


def _param_kumpulan(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        n, d = rng.choice((8, 12, 16, 20)), rng.choice((2, 4))
        if _beda_positif(_jawaban_kumpulan(n, d).values()):
            return {"nama": rng.randrange(len(NAMA)), "benda": rng.randrange(len(BENDA_KUMPULAN)), "n": n, "d": d}
    raise RuntimeError("parameter kumpulan tidak ditemukan")


# --- pecahan_cerita_sisa_awal (tingkat 4) ---------------------------------------

BENDA_SISA = (("kue", "dimakan bersama adik"), ("roti", "dibagikan kepada teman"),
              ("donat", "dimakan sekeluarga"), ("permen", "diberikan kepada kakak"))


def _jawaban_sisa(n: int, d: int) -> dict:
    if d == 2:
        return {"kunci": n // 2, "tidak_dikurangi": n, "kurang_angka": n - 2, "ditambah": n + n // 2}
    return {"kunci": n - n // 4, "bagian_saja": n // 4, "kurang_angka": n - 4, "dikira_setengah": n // 2}


def pecahan_cerita_sisa_awal(nama: int, benda: int, n: int, d: int) -> Soal:
    """Sisa setelah setengah atau seperempat dari sekumpulan benda diberikan/dimakan."""
    orang = NAMA[nama]
    apa, aksi = BENDA_SISA[benda]
    j = _jawaban_sisa(n, d)
    teks = (f"{orang} punya {n} {apa}. {KATA_PECAHAN[d].capitalize()} dari {apa} itu {aksi}. "
            f"Berapa {apa} {orang} yang tersisa?")
    bagian = n // d
    if d == 2:
        mal = [
            Malrule("sisa_pecahan.tidak_dikurangi", str(j["tidak_dikurangi"]), "B", "lupa mengurangkan bagian yang diambil"),
            Malrule("sisa_pecahan.kurang_angka", str(j["kurang_angka"]), "K", "mengurangkan angka 2 dari 1/2, bukan setengah bagiannya"),
            Malrule("sisa_pecahan.ditambah", str(j["ditambah"]), "K", "menambahkan setengah bagian, padahal bendanya berkurang"),
        ]
    else:
        mal = [
            Malrule("sisa_pecahan.bagian_saja", str(j["bagian_saja"]), "B", "berhenti setelah menghitung bagian yang diambil"),
            Malrule("sisa_pecahan.kurang_angka", str(j["kurang_angka"]), "K", "mengurangkan angka 4 dari 1/4, bukan seperempat bagiannya"),
            Malrule("sisa_pecahan.dikira_setengah", str(j["dikira_setengah"]), "K", "mengira seperempat sama dengan setengah"),
        ]
    pembahasan = (f"Langkah 1: {KATA_PECAHAN[d].split(' (')[0]} dari {n} berarti {n} dibagi {d} sama banyak, "
                  f"yaitu {bagian} {apa}, karena {_tambah_berulang(bagian, d)} = {n}. "
                  f"Langkah 2: sisanya {n} − {bagian} = {j['kunci']} {apa}.")
    kunci = str(j["kunci"])
    return Soal("pecahan_cerita_sisa_awal", {"nama": nama, "benda": benda, "n": n, "d": d}, teks, kunci,
                saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="Q")


def _param_sisa(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        d = rng.choice((2, 4))
        n = rng.choice(range(8, 21, 2)) if d == 2 else rng.choice((8, 12, 16, 20))
        if _beda_positif(_jawaban_sisa(n, d).values()):
            return {"nama": rng.randrange(len(NAMA)), "benda": rng.randrange(len(BENDA_SISA)), "n": n, "d": d}
    raise RuntimeError("parameter sisa pecahan tidak ditemukan")


# --- ukur_panjang_baku_awal (tingkat 3) -----------------------------------------

BENDA_UKUR = ("pensil", "penghapus", "sedotan", "krayon", "jepit rambut", "sikat gigi")


def _jawaban_ukur(a: int, b: int) -> dict:
    return {"kunci": b - a, "ujung_kanan": b, "dijumlah": a + b, "hitung_angka": b - a + 1}


def ukur_panjang_baku_awal(nama: int, benda: int, a: int, b: int) -> Soal:
    """Panjang benda dengan penggaris cm yang tidak dimulai dari angka 0."""
    orang, apa = NAMA[nama], BENDA_UKUR[benda]
    j = _jawaban_ukur(a, b)
    teks = (f"{orang} mengukur {apa} dengan penggaris. Ujung kiri {apa} tepat di angka {a}, dan ujung kanannya "
            f"tepat di angka {b}. Berapa cm panjang {apa} itu?")
    mal = [
        Malrule("ukur_penggaris.ujung_kanan", str(j["ujung_kanan"]), "B", "membaca angka ujung kanan saja, padahal ujung kiri tidak di angka 0"),
        Malrule("ukur_penggaris.dijumlah", str(j["dijumlah"]), "K", "menjumlahkan kedua angka penggaris"),
        Malrule("ukur_penggaris.hitung_angka", str(j["hitung_angka"]), "H", "menghitung banyak angka dari ujung kiri sampai kanan, bukan jaraknya"),
    ]
    pembahasan = (f"Ujung kiri tidak di angka 0, jadi panjangnya adalah jarak dari angka {a} ke angka {b}: "
                  f"{b} − {a} = {j['kunci']} cm.")
    kunci = str(j["kunci"])
    return Soal("ukur_panjang_baku_awal", {"nama": nama, "benda": benda, "a": a, "b": b}, teks, kunci,
                saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="R")


def _param_ukur(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        a = rng.randint(2, 10)
        b = rng.randint(a + 3, 30)
        if _beda_positif(_jawaban_ukur(a, b).values()):
            return {"nama": rng.randrange(len(NAMA)), "benda": rng.randrange(len(BENDA_UKUR)), "a": a, "b": b}
    raise RuntimeError("parameter ukur penggaris tidak ditemukan")


# --- data tabel tiga kategori (tingkat 3 dan 4) ----------------------------------

DATA_TABEL = (
    ("buah di keranjang", ("apel", "jeruk", "mangga"), "buah"),
    ("hewan peliharaan murid kelas 2", ("kucing", "ikan", "burung"), "murid"),
    ("mainan di rak", ("bola", "boneka", "mobil-mobilan"), "mainan"),
    ("bunga di taman", ("mawar", "melati", "anggrek"), "bunga"),
)


def _baris_tabel(kategori, nilai) -> str:
    return ", ".join(f"{k} {n}" for k, n in zip(kategori, nilai))


def _jawaban_selisih(nilai, i: int, j: int, k: int) -> dict:
    return {"kunci": nilai[i] - nilai[j], "satu_kategori": nilai[i], "dijumlah": nilai[i] + nilai[j],
            "salah_baris": abs(nilai[i] - nilai[k])}


def data_selisih_awal(data: int, nilai, i: int, j: int, k: int) -> Soal:
    """Membaca tabel 3 kategori lalu mencari selisih dua kategori (lebih banyak berapa)."""
    judul, kategori, satuan = DATA_TABEL[data]
    nilai = tuple(nilai)
    jw = _jawaban_selisih(nilai, i, j, k)
    teks = (f"Tabel banyak {judul}: {_baris_tabel(kategori, nilai)}. "
            f"Berapa lebih banyak {kategori[i]} daripada {kategori[j]}?")
    mal = [
        Malrule("data_selisih_awal.satu_kategori", str(jw["satu_kategori"]), "B", f"menjawab banyak {kategori[i]} saja"),
        Malrule("data_selisih_awal.dijumlah", str(jw["dijumlah"]), "K", "menjumlahkan, padahal yang ditanya lebih banyak berapa"),
        Malrule("data_selisih_awal.salah_baris", str(jw["salah_baris"]), "H", f"membaca baris {kategori[k]}, bukan {kategori[j]}"),
    ]
    pembahasan = (f"Dari tabel: {kategori[i]} {nilai[i]} dan {kategori[j]} {nilai[j]}. "
                  f"Lebih banyak berapa dicari dengan mengurangkan: {nilai[i]} − {nilai[j]} = {jw['kunci']} {satuan}.")
    kunci = str(jw["kunci"])
    return Soal("data_selisih_awal", {"data": data, "nilai": list(nilai), "i": i, "j": j, "k": k}, teks, kunci,
                saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="S")


def _urut_ijk(rng: random.Random, nilai):
    i, j = rng.sample(range(3), 2)
    if nilai[i] <= nilai[j]:
        i, j = j, i
    return i, j, next(x for x in range(3) if x not in (i, j))


def _param_selisih(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        nilai = rng.sample(range(5, 50), 3)
        i, j, k = _urut_ijk(rng, nilai)
        if _beda_positif(_jawaban_selisih(nilai, i, j, k).values()):
            return {"data": rng.randrange(len(DATA_TABEL)), "nilai": nilai, "i": i, "j": j, "k": k}
    raise RuntimeError("parameter selisih data tidak ditemukan")


def _jawaban_dua_langkah(nilai, i: int, j: int, k: int) -> dict:
    gabung = nilai[i] + nilai[j]
    return {"kunci": gabung - nilai[k], "berhenti": gabung, "semua": gabung + nilai[k],
            "satu_kategori": abs(nilai[i] - nilai[k])}


def data_cerita_dua_langkah_awal(data: int, nilai, i: int, j: int, k: int) -> Soal:
    """Tabel 3 kategori: gabungkan dua kategori, lalu bandingkan dengan kategori ketiga."""
    judul, kategori, satuan = DATA_TABEL[data]
    nilai = tuple(nilai)
    jw = _jawaban_dua_langkah(nilai, i, j, k)
    teks = (f"Tabel banyak {judul}: {_baris_tabel(kategori, nilai)}. "
            f"Banyak {kategori[i]} dan {kategori[j]} digabung. Berapa lebih banyak gabungan itu daripada {kategori[k]}?")
    mal = [
        Malrule("data_dua_langkah.berhenti", str(jw["berhenti"]), "B", "berhenti setelah menggabungkan, lupa membandingkan"),
        Malrule("data_dua_langkah.semua", str(jw["semua"]), "K", "menjumlahkan ketiga baris, padahal yang ditanya lebih banyak berapa"),
        Malrule("data_dua_langkah.satu_kategori", str(jw["satu_kategori"]), "B", f"hanya membandingkan {kategori[i]} dengan {kategori[k]}"),
    ]
    gabung = nilai[i] + nilai[j]
    pembahasan = (f"Langkah 1: gabungkan {kategori[i]} dan {kategori[j]}: {nilai[i]} + {nilai[j]} = {gabung} {satuan}. "
                  f"Langkah 2: bandingkan dengan {kategori[k]}: {gabung} − {nilai[k]} = {jw['kunci']} {satuan}.")
    kunci = str(jw["kunci"])
    return Soal("data_cerita_dua_langkah_awal", {"data": data, "nilai": list(nilai), "i": i, "j": j, "k": k}, teks,
                kunci, saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="U")


def _param_dua_langkah(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        nilai = rng.sample(range(5, 40), 3)
        i, j = rng.sample(range(3), 2)
        k = next(x for x in range(3) if x not in (i, j))
        if _beda_positif(_jawaban_dua_langkah(nilai, i, j, k).values()):
            return {"data": rng.randrange(len(DATA_TABEL)), "nilai": nilai, "i": i, "j": j, "k": k}
    raise RuntimeError("parameter data dua langkah tidak ditemukan")


# --- lama_jam_penuh_awal (tingkat 4) --------------------------------------------

KEGIATAN = ("bermain di taman", "belajar kelompok", "membantu ayah di kebun", "berlatih menggambar", "berenang")


def _jawaban_lama(mulai: int, selesai: int) -> dict:
    return {"kunci": selesai - mulai, "jam_selesai": selesai, "dijumlah": mulai + selesai,
            "hitung_angka": selesai - mulai + 1}


def lama_jam_penuh_awal(nama: int, kegiatan: int, mulai: int, selesai: int) -> Soal:
    """Lama kegiatan dalam jam penuh dari jam mulai dan jam selesai (tanpa melewati pukul 12)."""
    orang, apa = NAMA[nama], KEGIATAN[kegiatan]
    j = _jawaban_lama(mulai, selesai)
    teks = f"{orang} {apa} mulai pukul {mulai} dan selesai pukul {selesai}. Berapa jam lamanya {orang} {apa}?"
    mal = [
        Malrule("lama_jam_penuh.jam_selesai", str(j["jam_selesai"]), "B", "menjawab jam selesainya, bukan lamanya"),
        Malrule("lama_jam_penuh.dijumlah", str(j["dijumlah"]), "K", "menjumlahkan jam mulai dan jam selesai"),
        Malrule("lama_jam_penuh.hitung_angka", str(j["hitung_angka"]), "H", f"menghitung semua angka jam dari {mulai} sampai {selesai}, termasuk angka awal"),
    ]
    loncat = ", ".join(str(x) for x in range(mulai + 1, selesai + 1))
    pembahasan = (f"Hitung maju dari pukul {mulai}: {loncat}. Ada {j['kunci']} kali maju satu jam. "
                  f"Atau kurangkan: {selesai} − {mulai} = {j['kunci']} jam.")
    kunci = str(j["kunci"])
    return Soal("lama_jam_penuh_awal", {"nama": nama, "kegiatan": kegiatan, "mulai": mulai, "selesai": selesai}, teks,
                kunci, saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="T")


def _param_lama(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        mulai = rng.randint(6, 10)
        selesai = mulai + rng.randint(2, 5)
        if selesai <= 12 and _beda_positif(_jawaban_lama(mulai, selesai).values()):
            return {"nama": rng.randrange(len(NAMA)), "kegiatan": rng.randrange(len(KEGIATAN)),
                    "mulai": mulai, "selesai": selesai}
    raise RuntimeError("parameter lama jam penuh tidak ditemukan")


# --- bangun_gabung_awal (tingkat 4) ---------------------------------------------

# (bangun besar, bangun kecil, banyak bangun kecil per satu bangun besar, cara menyusun)
SUSUNAN_BANGUN = (
    ("persegi", "segitiga", 2, "dua segitiga sama besar dirapatkan pada sisi terpanjangnya"),
    ("persegi", "segitiga kecil", 4, "empat segitiga kecil sama besar bertemu di tengah persegi"),
    ("persegi panjang", "persegi", 2, "dua persegi sama besar dirapatkan berdampingan"),
    ("persegi panjang", "segitiga", 2, "dua segitiga sama besar dirapatkan pada sisi terpanjangnya"),
)


def _jawaban_gabung(k: int, n: int) -> dict:
    return {"kunci": k * n, "satu_bangun": k, "bangun_saja": n, "dijumlah": k + n}


def bangun_gabung_awal(susunan: int, n: int) -> Soal:
    """Menyusun bangun datar dari bangun lain: berapa bangun kecil untuk beberapa bangun besar (penjumlahan berulang)."""
    besar, kecil, k, cara = SUSUNAN_BANGUN[susunan]
    j = _jawaban_gabung(k, n)
    teks = (f"Satu {besar} bisa disusun dari {k} {kecil}: {cara}. "
            f"Berapa {kecil} yang dibutuhkan untuk menyusun {n} {besar}?")
    mal = [
        Malrule("bangun_gabung.satu_bangun", str(j["satu_bangun"]), "B", f"menghitung untuk satu {besar} saja"),
        Malrule("bangun_gabung.bangun_saja", str(j["bangun_saja"]), "K", f"menjawab banyak {besar}, bukan banyak {kecil}"),
        Malrule("bangun_gabung.dijumlah", str(j["dijumlah"]), "K", f"menjumlahkan {k} dan {n}, padahal tiap {besar} butuh {k} {kecil}"),
    ]
    pembahasan = (f"Tiap {besar} butuh {k} {kecil}. Untuk {n} {besar}, tambahkan {k} sebanyak {n} kali: "
                  f"{_tambah_berulang(k, n)} = {j['kunci']} {kecil}.")
    kunci = str(j["kunci"])
    return Soal("bangun_gabung_awal", {"susunan": susunan, "n": n}, teks, kunci,
                saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="V")


def _param_gabung(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        susunan = rng.randrange(len(SUSUNAN_BANGUN))
        n = rng.randint(2, 5)
        if _beda_positif(_jawaban_gabung(SUSUNAN_BANGUN[susunan][2], n).values()):
            return {"susunan": susunan, "n": n}
    raise RuntimeError("parameter bangun gabung tidak ditemukan")


SAMPLER_BARU = {
    "pecahan_bagian_sama": _param_bagian,
    "pecahan_dari_kumpulan_awal": _param_kumpulan,
    "ukur_panjang_baku_awal": _param_ukur,
    "data_selisih_awal": _param_selisih,
    "pecahan_cerita_sisa_awal": _param_sisa,
    "lama_jam_penuh_awal": _param_lama,
    "data_cerita_dua_langkah_awal": _param_dua_langkah,
    "bangun_gabung_awal": _param_gabung,
}
REGISTRI_BARU = {
    "pecahan_bagian_sama": pecahan_bagian_sama,
    "pecahan_dari_kumpulan_awal": pecahan_dari_kumpulan_awal,
    "ukur_panjang_baku_awal": ukur_panjang_baku_awal,
    "data_selisih_awal": data_selisih_awal,
    "pecahan_cerita_sisa_awal": pecahan_cerita_sisa_awal,
    "lama_jam_penuh_awal": lama_jam_penuh_awal,
    "data_cerita_dua_langkah_awal": data_cerita_dua_langkah_awal,
    "bangun_gabung_awal": bangun_gabung_awal,
}
JUDUL_BAGIAN = {
    "O": "Bagian O — Bagian sama besar",
    "P": "Bagian P — Setengah dan seperempat kumpulan",
    "Q": "Bagian Q — Sisa setelah setengah atau seperempat",
    "R": "Bagian R — Mengukur dengan penggaris",
    "S": "Bagian S — Membaca tabel: lebih banyak berapa",
    "T": "Bagian T — Lama kegiatan dalam jam",
    "U": "Bagian U — Data dua langkah",
    "V": "Bagian V — Menyusun bangun datar",
}
