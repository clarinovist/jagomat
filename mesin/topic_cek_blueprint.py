"""Jenis soal blueprint cek kemampuan 20 soal (kelas 4 = P4, kelas 5 = P5, kelas 6 = P6).

Topik `cek-blueprint` menampung jenis yang belum ada di bank untuk mengisi sel
(materi x tingkat berpikir) blueprint per kelas (`docs/plan/2026-11-29-peta-b-kelas4-blueprint.md`,
`docs/plan/2026-11-29-peta-b-kelas-3-5-6.md`). P4: tujuh jenis kelas 4. P5: empat jenis yang sama
dengan domain angka kelas 5 (satuan baku, jumlah pecahan beda penyebut, cerita dua langkah, pecahan
dari suatu jumlah) plus `desimal_persen_ingat`. P6 memakai sampler P5 apa adanya. Sampler P4 tidak
berubah (urutan undian tetap). P3 (kelas 3, Fase D 30 Nov 2026): empat jenis lama dengan domain kelas 3 (batas
1.000, penyebut sampai 12, dua langkah tambah-kurang) plus enam jenis baru di `cek_blueprint_p3`. P2 (kelas 2, Fase D 30 Nov 2026):
delapan jenis baru di `cek_blueprint_p2` (batas 100, pecahan hanya 1/2 dan 1/4); jenis kelas 2 lainnya dari
`bilangan-dasar` dan `matematika-awal`. P1 (kelas 1, Fase D 30 Nov 2026): sembilan jenis baru di `cek_blueprint_p1`
(operasi sampai 20, membilang sampai 100; lima jenis berkunci kata).

Palang: topik ini `hanya_manual`, jadi tidak ikut Campuran, siklus terpandu,
mastery, atau Pendamping. Pembuatan soal di balik `OSN_CEK_BLUEPRINT`
(`blueprint_versions`); pembaca histori selalu mengenal topik dan jenisnya.
Malrule adalah HIPOTESIS kesalahan umum, bukan diagnosis pasti dari satu jawaban.
Kunci dan malrule dihitung dari parameter; sampler menolak parameter yang membuat
dua jawaban (kunci atau malrule) bernilai sama, agar PG selalu punya tiga pengecoh.
"""
from __future__ import annotations

import random
from fractions import Fraction
from math import lcm

import cek_blueprint_p1 as p1
import cek_blueprint_p2 as p2
import cek_blueprint_p3 as p3
from templates import Malrule, Soal, saring_malrule
from topics import Topik, daftarkan

LEVEL_P1 = "P1"
LEVEL_P2 = "P2"
LEVEL_P3 = "P3"
LEVEL = "P4"
LEVEL_P5 = "P5"
LEVEL_P6 = "P6"
BATAS_UNDI = 200

_NAMA = ("Dinda", "Raka", "Sari", "Bimo", "Nisa", "Arif", "Tika", "Dimas")
_MINUMAN = ("susu", "jus jeruk", "air putih", "teh")
_CERITA_DUA_LANGKAH = (
    ("Pak Dedi membeli", "kotak pensil", "pensil", "kotak", "dibagikan ke murid"),
    ("Bu Rina membeli", "toples kue", "kue", "toples", "dimakan saat arisan"),
    ("Sekolah menerima", "kardus buku", "buku", "kardus", "dipinjamkan ke kelas lain"),
    ("Paman membeli", "kotak telur", "telur", "kotak", "dipakai untuk membuat roti"),
)
_PASANGAN_PECAHAN = (
    ((1, 4), (1, 2)), ((1, 3), (1, 6)), ((1, 2), (1, 3)),
    ((1, 4), (1, 3)), ((1, 5), (2, 5)), ((1, 6), (1, 2)),
    # P5 (indeks 6 ke atas): pembilang lebih dari 1; indeks lama tetap supaya parameter tersimpan terbaca.
    ((2, 5), (1, 4)), ((3, 8), (1, 4)), ((2, 3), (1, 6)),
    ((3, 10), (2, 5)), ((1, 3), (2, 5)), ((3, 4), (1, 6)),
)
_INDEKS_PASANGAN_P4 = range(6)
_INDEKS_PASANGAN_P5 = range(6, len(_PASANGAN_PECAHAN))
# (satuan besar, satuan kecil, faktor, faktor keliru yang sering tertukar)
_SATUAN = (
    ("km", "m", 1000, 100), ("m", "cm", 100, 10), ("kg", "g", 1000, 100),
    ("jam", "menit", 60, 100), ("menit", "detik", 60, 100), ("hari", "jam", 24, 12),
    ("liter", "mL", 1000, 100), ("tahun", "bulan", 12, 10),
)
_OBJEK_KELILING = ("kebun", "lapangan", "kolam ikan", "halaman sekolah")
# Batas bilangan kelas 4 (Fase B, sampai 10.000): kunci dan semua pengecoh satuan baku.
BATAS_BILANGAN = 10_000
# Batas kelas 5 (Fase C, sampai 100.000): semua pasangan satuan punya n sah.
BATAS_BILANGAN_P5 = 100_000
N_SATUAN_MAKS = 40
_NAMA_RATA_BAWAAN = 2  # "Sari": parameter lama tanpa `nama`


def _pecahan(p: int, q: int) -> str:
    return f"{p}/{q}"


# --- 1. pecahan_baca_penyebut (tingkat 1) ------------------------------------

def pecahan_baca_penyebut(varian: str, p: int, q: int) -> Soal:
    """Mengenali pembilang dan penyebut sebuah pecahan."""
    tanya_penyebut = varian == "penyebut"
    kunci, lawan = (q, p) if tanya_penyebut else (p, q)
    bagian_tanya = "penyebut" if tanya_penyebut else "pembilang"
    teks = f"Perhatikan pecahan {_pecahan(p, q)}. Berapa {bagian_tanya} pecahan itu?"
    mal = [
        Malrule("baca_pecahan.tertukar", str(lawan), "K", "menukar pembilang dan penyebut"),
        Malrule("baca_pecahan.dijumlah", str(p + q), "K", "menjumlahkan pembilang dan penyebut"),
        Malrule("baca_pecahan.selisih", str(q - p), "H", "mengurangkan kedua bilangan, bukan membaca salah satunya"),
    ]
    pembahasan = (
        f"Pada pecahan {_pecahan(p, q)}, bilangan di atas garis ({p}) adalah pembilang dan "
        f"bilangan di bawah garis ({q}) adalah penyebut, jadi {bagian_tanya}nya {kunci}."
    )
    return Soal("pecahan_baca_penyebut", {"varian": varian, "p": p, "q": q}, teks, str(kunci),
                saring_malrule(str(kunci), mal), pembahasan=pembahasan, bagian="A")


def _param_baca_penyebut(rng: random.Random, penyebut_maks: int = 20) -> dict:
    for _ in range(BATAS_UNDI):
        q = rng.randint(3, penyebut_maks)
        p = rng.randint(1, q - 1)
        if q != 2 * p:
            return {"varian": rng.choice(("penyebut", "pembilang")), "p": p, "q": q}
    raise RuntimeError("parameter baca pecahan tidak ditemukan")


# --- 2. satuan_baku_ingat (tingkat 1) ----------------------------------------

def satuan_baku_ingat(pasangan: int, n: int, pengecoh: str = "kali_sepuluh") -> Soal:
    """Mengingat hubungan satuan baku (km-m, kg-g, jam-menit, dan lainnya).

    `pengecoh="faktor_saja"` (kelas 3, keputusan Pemilik 30 Nov 2026): pengecoh "sepuluh kali terlalu besar" diganti
    "hanya menulis faktornya", supaya batas 1.000 tetap dan n kelas 3 tidak terpaku 1. Parameter lama tanpa kunci ini
    tetap memakai pengecoh kali sepuluh.
    """
    besar, kecil, faktor, keliru = _SATUAN[pasangan]
    j = _jawaban_satuan_baku(pasangan, n)
    kunci = j["kunci"]
    teks = f"{n} {besar} = berapa {kecil}?"
    pertama = (Malrule("satuan_baku.faktor_saja", str(faktor), "B",
                       f"hanya menulis 1 {besar} = {faktor} {kecil}, lupa mengalikan dengan {n}")
               if pengecoh == "faktor_saja" else
               Malrule("satuan_baku.kali_sepuluh", str(j["kali_sepuluh"]), "K", "memakai faktor sepuluh kali terlalu besar"))
    mal = [
        pertama,
        Malrule("satuan_baku.faktor_tertukar", str(j["tertukar"]), "K", f"mengira 1 {besar} = {keliru} {kecil}"),
        Malrule("satuan_baku.dijumlah", str(j["dijumlah"]), "H", "menjumlahkan, bukan mengalikan dengan faktor satuan"),
    ]
    pembahasan = f"1 {besar} = {faktor} {kecil}, jadi {n} {besar} = {n} × {faktor} = {kunci} {kecil}."
    parameter = {"pasangan": pasangan, "n": n} if pengecoh == "kali_sepuluh" else {"pasangan": pasangan, "n": n,
                                                                                   "pengecoh": pengecoh}
    return Soal("satuan_baku_ingat", parameter, teks, str(kunci),
                saring_malrule(str(kunci), mal), pembahasan=pembahasan, bagian="B")


def _jawaban_satuan_baku(pasangan: int, n: int) -> dict:
    _, _, faktor, keliru = _SATUAN[pasangan]
    return {"kunci": n * faktor, "kali_sepuluh": n * faktor * 10, "tertukar": n * keliru, "dijumlah": n + faktor}


def n_satuan_sah(pasangan: int, batas: int = BATAS_BILANGAN) -> tuple:
    """Nilai n yang membuat kunci dan semua pengecoh <= batas (P4: km, kg, liter hanya n = 1)."""
    return tuple(n for n in range(1, N_SATUAN_MAKS + 1)
                 if max(_jawaban_satuan_baku(pasangan, n).values()) <= batas)


def _param_satuan_baku(rng: random.Random) -> dict:
    pasangan = rng.randrange(len(_SATUAN))
    return {"pasangan": pasangan, "n": rng.choice(n_satuan_sah(pasangan))}


def _param_baca_penyebut_p3(rng: random.Random) -> dict:
    """Kelas 3: penyebut sampai 12 (q = 2 selalu ditolak karena q = 2p)."""
    return _param_baca_penyebut(rng, PENYEBUT_MAKS_P3)


# Kelas 3 (keputusan Pemilik P5 + revisi 30 Nov 2026): batas 1.000 TETAP, pengecoh kali sepuluh diganti "faktor saja"
# (n >= 2 supaya tidak sama dengan kunci). Pasangan dengan n sah: m-cm, jam-menit, menit-detik (n 2-10),
# hari-jam (n 3-40), tahun-bulan (n 2-40). km, kg, liter tidak punya n sah (1.000 x 2 > 1.000).
PASANGAN_P3 = (1, 3, 4, 5, 7)
PENGECOH_P3 = "faktor_saja"
BATAS_BILANGAN_P3 = p3.BATAS_BILANGAN_P3
PENYEBUT_MAKS_P3 = 12


def n_satuan_sah_p3(pasangan: int) -> tuple:
    """n kelas 3: kunci, faktor tertukar, dijumlah, dan faktor saja <= 1.000 dan keempatnya berbeda."""
    _, _, faktor, _ = _SATUAN[pasangan]
    hasil = []
    for n in range(2, N_SATUAN_MAKS + 1):
        j = _jawaban_satuan_baku(pasangan, n)
        nilai = (j["kunci"], j["tertukar"], j["dijumlah"], faktor)
        if max(nilai) <= BATAS_BILANGAN_P3 and len(set(nilai)) == 4:
            hasil.append(n)
    return tuple(hasil)


def _param_satuan_baku_p3(rng: random.Random) -> dict:
    pasangan = rng.choice(PASANGAN_P3)
    return {"pasangan": pasangan, "n": rng.choice(n_satuan_sah_p3(pasangan)), "pengecoh": PENGECOH_P3}


def _param_satuan_baku_p5(rng: random.Random) -> dict:
    pasangan = rng.randrange(len(_SATUAN))
    return {"pasangan": pasangan, "n": rng.choice(n_satuan_sah(pasangan, BATAS_BILANGAN_P5))}


# --- 3. pecahan_jumlah_cerita (tingkat 3) ------------------------------------

def pecahan_jumlah_cerita(nama: int, minuman: int, d: int, a: int, b: int, d2: int = 0) -> Soal:
    """Cerita sederhana: menjumlah dua pecahan berpenyebut sama (P4) atau beda penyebut (`d2`, P5)."""
    if d2:
        return _pecahan_jumlah_beda(nama, minuman, d, a, b, d2)
    orang, isi = _NAMA[nama], _MINUMAN[minuman]
    kunci = _pecahan(a + b, d)
    teks = (f"{orang} minum {_pecahan(a, d)} liter {isi} pagi hari dan {_pecahan(b, d)} liter {isi} "
            f"sore hari. Berapa liter {isi} yang ia minum seluruhnya?")
    mal = [
        Malrule("pecahan_cerita.jumlah_penyebut", _pecahan(a + b, 2 * d), "K", "ikut menjumlahkan penyebut"),
        Malrule("pecahan_cerita.satu_bagian", _pecahan(a, d), "B", "hanya mengambil minuman pagi hari"),
        Malrule("pecahan_cerita.kurang_pembilang", _pecahan(abs(a - b), d), "H", "mengurangkan pembilang, padahal minumannya dijumlahkan"),
    ]
    pembahasan = (f"Penyebutnya sama ({d}), jadi cukup jumlahkan pembilangnya: "
                  f"{a}/{d} + {b}/{d} = {a + b}/{d} liter.")
    return Soal("pecahan_jumlah_cerita", {"nama": nama, "minuman": minuman, "d": d, "a": a, "b": b},
                teks, kunci, saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="C")


def _jawaban_jumlah_beda(d: int, a: int, b: int, d2: int) -> dict:
    kpk = lcm(d, d2)
    return {"kunci": Fraction(a, d) + Fraction(b, d2), "jumlah_semua": Fraction(a + b, d + d2),
            "pembilang_tetap": Fraction(a + b, kpk), "satu_bagian": Fraction(a, d)}


def _teks_pecahan(x: Fraction) -> str:
    return _pecahan(x.numerator, x.denominator)


def _pecahan_jumlah_beda(nama: int, minuman: int, d: int, a: int, b: int, d2: int) -> Soal:
    """Beda penyebut: samakan penyebut (KPK) dulu, lalu jumlahkan; kunci bentuk paling sederhana."""
    orang, isi = _NAMA[nama], _MINUMAN[minuman]
    j = _jawaban_jumlah_beda(d, a, b, d2)
    kunci = _teks_pecahan(j["kunci"])
    teks = (f"{orang} minum {_pecahan(a, d)} liter {isi} pagi hari dan {_pecahan(b, d2)} liter {isi} "
            f"sore hari. Berapa liter {isi} yang ia minum seluruhnya?")
    mal = [
        Malrule("pecahan_cerita.jumlah_semua", _pecahan(a + b, d + d2), "K",
                "menjumlahkan pembilang dengan pembilang dan penyebut dengan penyebut"),
        Malrule("pecahan_cerita.pembilang_tetap", _pecahan(a + b, lcm(d, d2)), "K",
                "menyamakan penyebut tanpa mengubah pembilangnya"),
        Malrule("pecahan_cerita.satu_bagian", _pecahan(a, d), "B", "hanya mengambil minuman pagi hari"),
    ]
    kpk = lcm(d, d2)
    x, y = a * (kpk // d), b * (kpk // d2)
    sederhana = "" if x + y == j["kunci"].numerator else f" = {kunci}"
    ubah = [f"{p}/{q} = {p * (kpk // q)}/{kpk}" for p, q in ((a, d), (b, d2)) if q != kpk]
    pembahasan = (f"Penyebutnya berbeda, jadi samakan dulu. KPK dari {d} dan {d2} adalah {kpk}: "
                  f"{' dan '.join(ubah)}. "
                  f"Jumlahnya {x}/{kpk} + {y}/{kpk} = {x + y}/{kpk}{sederhana} liter.")
    return Soal("pecahan_jumlah_cerita", {"nama": nama, "minuman": minuman, "d": d, "a": a, "b": b, "d2": d2},
                teks, kunci, saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="C")


_PENYEBUT_P5 = (2, 3, 4, 5, 6, 8, 10, 12)
KPK_P5_MAKS = 24


def _param_jumlah_cerita_p5(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        d, d2 = rng.sample(_PENYEBUT_P5, 2)
        if lcm(d, d2) > KPK_P5_MAKS:
            continue
        a, b = rng.randint(1, d - 1), rng.randint(1, d2 - 1)
        if Fraction(a, d).denominator != d or Fraction(b, d2).denominator != d2:
            continue  # pecahan soal sudah paling sederhana
        j = _jawaban_jumlah_beda(d, a, b, d2)
        if j["kunci"] < 1 and len(set(j.values())) == 4:
            return {"nama": rng.randrange(len(_NAMA)), "minuman": rng.randrange(len(_MINUMAN)),
                    "d": d, "a": a, "b": b, "d2": d2}
    raise RuntimeError("parameter jumlah pecahan beda penyebut tidak ditemukan")


def _pecahan_cerita_beda(d: int, a: int, b: int) -> bool:
    """Kunci dan ketiga malrule berbeda NILAI (bukan hanya teks): 2/5 dan 4/10 dihitung sama."""
    nilai = {Fraction(a + b, d), Fraction(a + b, 2 * d), Fraction(a, d), Fraction(abs(a - b), d)}
    return len(nilai) == 4


def _param_jumlah_cerita(rng: random.Random, penyebut=(5, 12)) -> dict:
    for _ in range(BATAS_UNDI):
        d = rng.randint(*penyebut)
        a, b = rng.randint(1, d - 2), rng.randint(1, d - 2)
        if a != b and a + b < d and _pecahan_cerita_beda(d, a, b):
            return {"nama": rng.randrange(len(_NAMA)), "minuman": rng.randrange(len(_MINUMAN)),
                    "d": d, "a": a, "b": b}
    raise RuntimeError("parameter jumlah pecahan tidak ditemukan")


def _param_jumlah_cerita_p3(rng: random.Random) -> dict:
    """Kelas 3: penyebut sama 4-10 (usulan kelas 3)."""
    return _param_jumlah_cerita(rng, (4, 10))


# --- 4. hitung_dua_langkah_cerita (tingkat 4) --------------------------------

def _jawaban_dua_langkah(a: int, b: int, c: int) -> dict:
    kunci = a * b - c
    meleset = kunci - 10 if c == 10 else kunci + 10
    tanpa_kali = a + b - c if a + b - c > 0 else a + b + c
    return {"kunci": kunci, "lupa": a * b, "tambah": a * b + c, "meleset": meleset, "tanpa_kali": tanpa_kali}


def _jawaban_tambah_kurang(a: int, b: int, c: int) -> dict:
    kunci = a + b - c
    return {"kunci": kunci, "lupa": a + b, "semua_tambah": a + b + c, "meleset": kunci + 10 if c % 10 else kunci - 10}


def _dua_langkah_tambah_kurang(cerita: int, a: int, b: int, c: int) -> Soal:
    """Kelas 3: dua langkah tambah lalu kurang, semua bilangan sampai 1.000 (tanpa perkalian besar)."""
    subjek, _wadah_penuh, benda, _wadah, aksi = _CERITA_DUA_LANGKAH[cerita]
    kerja = subjek.split()[-1]
    j = _jawaban_tambah_kurang(a, b, c)
    teks = (f"{subjek} {a} {benda}, lalu {kerja} lagi {b} {benda}. Sebanyak {c} {benda} {aksi}. "
            f"Berapa {benda} yang tersisa?")
    mal = [
        Malrule("dua_langkah.lupa_kurang", str(j["lupa"]), "B", "berhenti setelah penjumlahan, lupa langkah kedua"),
        Malrule("dua_langkah.tambah_bukan_kurang", str(j["semua_tambah"]), "K", "menambahkan semuanya, padahal yang diberikan berkurang"),
        Malrule("dua_langkah.meleset_puluhan", str(j["meleset"]), "H", "langkah benar, hasil hitung meleset sepuluh"),
    ]
    pembahasan = (f"Langkah 1: {a} + {b} = {a + b} {benda}. Langkah 2: sisa = {a + b} − {c} = {j['kunci']} {benda}.")
    return Soal("hitung_dua_langkah_cerita", {"cerita": cerita, "a": a, "b": b, "c": c, "varian": "tambah_kurang"},
                teks, str(j["kunci"]), saring_malrule(str(j["kunci"]), mal), pembahasan=pembahasan, bagian="D")


def hitung_dua_langkah_cerita(cerita: int, a: int, b: int, c: int, varian: str = "kali") -> Soal:
    """Cerita dua langkah: perkalian lalu pengurangan (P4-P6), atau tambah lalu kurang (`varian`, P3)."""
    if varian == "tambah_kurang":
        return _dua_langkah_tambah_kurang(cerita, a, b, c)
    subjek, wadah_penuh, benda, wadah, aksi = _CERITA_DUA_LANGKAH[cerita]
    j = _jawaban_dua_langkah(a, b, c)
    teks = (f"{subjek} {a} {wadah_penuh}, tiap {wadah} berisi {b} {benda}. Sebanyak {c} {benda} {aksi}. "
            f"Berapa {benda} yang tersisa?")
    mal = [
        Malrule("dua_langkah.lupa_kurang", str(j["lupa"]), "B", "berhenti setelah perkalian, lupa langkah kedua"),
        Malrule("dua_langkah.tambah_bukan_kurang", str(j["tambah"]), "K", "menambahkan, padahal yang diberikan berkurang"),
        Malrule("dua_langkah.meleset_kali", str(j["meleset"]), "H", "langkah benar, hasil perkalian meleset sepuluh"),
        Malrule("dua_langkah.tanpa_kali", str(j["tanpa_kali"]), "K", "menjumlahkan banyak wadah dan isinya, bukan mengalikan"),
    ]
    pembahasan = (f"Langkah 1: banyak {benda} = {a} × {b} = {a * b}. "
                  f"Langkah 2: sisa = {a * b} − {c} = {j['kunci']} {benda}.")
    return Soal("hitung_dua_langkah_cerita", {"cerita": cerita, "a": a, "b": b, "c": c}, teks,
                str(j["kunci"]), saring_malrule(str(j["kunci"]), mal), pembahasan=pembahasan, bagian="D")


def _param_dua_langkah(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        a, b = rng.randint(3, 9), rng.randint(10, 25)
        c = rng.randint(5, a * b - 5)
        if len(set(_jawaban_dua_langkah(a, b, c).values())) == 5:
            return {"cerita": rng.randrange(len(_CERITA_DUA_LANGKAH)), "a": a, "b": b, "c": c}
    raise RuntimeError("parameter dua langkah tidak ditemukan")


def _param_dua_langkah_p3(rng: random.Random) -> dict:
    """Kelas 3: tambah lalu kurang; kunci dan semua pengecoh <= 1.000."""
    for _ in range(BATAS_UNDI):
        a, b = rng.randint(120, 450), rng.randint(60, 300)
        c = rng.randint(40, a + b - 40)
        j = _jawaban_tambah_kurang(a, b, c)
        if len(set(j.values())) == 4 and max(j.values()) <= BATAS_BILANGAN_P3 and min(j.values()) > 0:
            return {"cerita": rng.randrange(len(_CERITA_DUA_LANGKAH)), "a": a, "b": b, "c": c, "varian": "tambah_kurang"}
    raise RuntimeError("parameter dua langkah kelas 3 tidak ditemukan")


def _param_dua_langkah_p5(rng: random.Random) -> dict:
    """Kelas 5: perkalian dua angka x dua angka, hasil sampai ribuan."""
    for _ in range(BATAS_UNDI):
        a, b = rng.randint(12, 25), rng.randint(12, 40)
        c = rng.randint(20, a * b - 20)
        if len(set(_jawaban_dua_langkah(a, b, c).values())) == 5:
            return {"cerita": rng.randrange(len(_CERITA_DUA_LANGKAH)), "a": a, "b": b, "c": c}
    raise RuntimeError("parameter dua langkah kelas 5 tidak ditemukan")


# --- 5. pecahan_dari_jumlah_cerita (tingkat 4) -------------------------------

def _bagian_pecahan(pasangan: int, n: int):
    (p1, q1), (p2, q2) = _PASANGAN_PECAHAN[pasangan]
    bag1, bag2 = n * p1 // q1, n * p2 // q2
    return (p1, q1, bag1), (p2, q2, bag2), n - bag1 - bag2


def _jawaban_dari_jumlah(pasangan: int, n: int) -> dict:
    (_, _, bag1), (_, _, bag2), sisa = _bagian_pecahan(pasangan, n)
    return {"kunci": sisa, "jumlah_bagian": bag1 + bag2, "kurang_satu": n - bag1,
            "kurang_dua": n - bag2, "meleset": sisa + 2}


def pecahan_dari_jumlah_cerita(pasangan: int, n: int, nama: int) -> Soal:
    """Cerita bertingkat: dua pecahan dari satu jumlah, lalu sisa."""
    (p1, q1, bag1), (p2, q2, bag2), sisa = _bagian_pecahan(pasangan, n)
    j = _jawaban_dari_jumlah(pasangan, n)
    teman = _NAMA[(nama + 1) % len(_NAMA)]
    teks = (f"{_NAMA[nama]} punya {n} kelereng. Ia memberikan {_pecahan(p1, q1)} dari semua kelerengnya kepada "
            f"{teman} dan {_pecahan(p2, q2)} dari semua kelerengnya kepada adiknya. "
            f"Berapa kelereng yang masih tersisa?")
    mal = [
        Malrule("pecahan_jumlah.bagian_dikira_sisa", str(j["jumlah_bagian"]), "K", "menjumlahkan bagian yang diberikan, lalu menganggapnya sisa"),
        Malrule("pecahan_jumlah.satu_bagian", str(j["kurang_satu"]), "B", "hanya mengurangkan bagian pertama"),
        Malrule("pecahan_jumlah.bagian_kedua", str(j["kurang_dua"]), "B", "hanya mengurangkan bagian kedua"),
        Malrule("pecahan_jumlah.meleset", str(j["meleset"]), "H", "langkah benar, hasil pengurangan meleset"),
    ]
    pembahasan = (f"{_pecahan(p1, q1)} dari {n} = {bag1} kelereng dan {_pecahan(p2, q2)} dari {n} = {bag2} kelereng. "
                  f"Sisa = {n} − {bag1} − {bag2} = {sisa} kelereng.")
    return Soal("pecahan_dari_jumlah_cerita", {"pasangan": pasangan, "n": n, "nama": nama}, teks,
                str(sisa), saring_malrule(str(sisa), mal), pembahasan=pembahasan, bagian="E")


def _param_dari_jumlah(rng: random.Random) -> dict:
    return _undi_dari_jumlah(rng, _INDEKS_PASANGAN_P4, range(24, 97))


def _param_dari_jumlah_p5(rng: random.Random) -> dict:
    # P5 lebih ketat: sisa tidak sama dengan salah satu bagian, dan keempat pengecoh berbeda nilai.
    return _undi_dari_jumlah(rng, _INDEKS_PASANGAN_P5, range(60, 241), ketat=True)


def _undi_dari_jumlah(rng: random.Random, indeks: range, rentang_n: range, ketat: bool = False) -> dict:
    for _ in range(BATAS_UNDI):
        pasangan = indeks[rng.randrange(len(indeks))]
        (_, q1), (_, q2) = _PASANGAN_PECAHAN[pasangan]
        kpk = lcm(q1, q2)
        kelipatan = [n for n in rentang_n if n % kpk == 0]
        n = rng.choice(kelipatan)
        j = _jawaban_dari_jumlah(pasangan, n)
        salah = {v for k, v in j.items() if k != "kunci"}
        if ketat:
            (_, _, bag1), (_, _, bag2), _sisa = _bagian_pecahan(pasangan, n)
            if len(salah) != 4 or j["kunci"] in (bag1, bag2):
                continue
        if j["kunci"] not in salah and len(salah) >= 3:
            return {"pasangan": pasangan, "n": n, "nama": rng.randrange(len(_NAMA))}
    raise RuntimeError("parameter pecahan dari jumlah tidak ditemukan")


# --- 6. rata_rata_nilai_hilang (tingkat 4) -----------------------------------

def _jawaban_rata_hilang(nilai: tuple, hilang: int) -> dict:
    m = len(nilai) + 1
    rata = (sum(nilai) + hilang) // m
    return {"kunci": hilang, "rata": rata, "rata_lain": sum(nilai) // len(nilai),
            "total": rata * m, "meleset": hilang + 10}


def rata_rata_nilai_hilang(nilai, hilang: int, nama: int = _NAMA_RATA_BAWAAN) -> Soal:
    """Mencari satu nilai yang hilang dari rata-rata (cerita bertingkat)."""
    nilai = tuple(nilai)
    m = len(nilai) + 1
    j = _jawaban_rata_hilang(nilai, hilang)
    daftar = ", ".join(str(x) for x in nilai)
    teks = (f"Rata-rata {m} nilai ulangan {_NAMA[nama]} adalah {j['rata']}. Nilai yang sudah diketahui: {daftar}. "
            f"Berapa nilai ulangan yang terakhir?")
    mal = [
        Malrule("rata_hilang.rata_dikira_nilai", str(j["rata"]), "K", "menjawab rata-ratanya, bukan nilai yang dicari"),
        Malrule("rata_hilang.rata_nilai_lain", str(j["rata_lain"]), "K", "menghitung rata-rata nilai yang sudah diketahui saja"),
        Malrule("rata_hilang.total_dikira_nilai", str(j["total"]), "B", "berhenti di jumlah seluruh nilai"),
        Malrule("rata_hilang.meleset", str(j["meleset"]), "H", "langkah benar, pengurangan meleset sepuluh"),
    ]
    pembahasan = (f"Jumlah seluruh nilai = {m} × {j['rata']} = {j['total']}. Jumlah nilai yang diketahui = {sum(nilai)}. "
                  f"Nilai terakhir = {j['total']} − {sum(nilai)} = {hilang}.")
    return Soal("rata_rata_nilai_hilang", {"nilai": list(nilai), "hilang": hilang, "nama": nama}, teks, str(hilang),
                saring_malrule(str(hilang), mal), pembahasan=pembahasan, bagian="F")


def _param_rata_hilang(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        m = rng.choice((3, 4, 5))
        nilai = tuple(rng.randint(55, 100) for _ in range(m - 1))
        hilang = rng.randint(50, 100)
        if (sum(nilai) + hilang) % m:
            continue
        if len(set(_jawaban_rata_hilang(nilai, hilang).values())) == 5:
            return {"nilai": list(nilai), "hilang": hilang, "nama": rng.randrange(len(_NAMA))}
    raise RuntimeError("parameter rata-rata nilai hilang tidak ditemukan")


# --- 7. keliling_luas_persegi_panjang_cerita (tingkat 4) ---------------------

def _jawaban_keliling_luas(p: int, l: int) -> dict:
    keliling = 2 * (p + l)
    return {"kunci": p * l, "separuh": p * (p + l), "lupa_bagi": p * (keliling - p), "keliling": keliling}


def keliling_luas_persegi_panjang_cerita(objek: int, p: int, l: int) -> Soal:
    """Cerita bertingkat: dari keliling dan panjang, cari lebar lalu luas."""
    benda = _OBJEK_KELILING[objek]
    j = _jawaban_keliling_luas(p, l)
    teks = (f"Keliling sebuah {benda} berbentuk persegi panjang adalah {j['keliling']} m. Panjangnya {p} m. "
            f"Berapa m² luas {benda} itu?")
    mal = [
        Malrule("keliling_luas.separuh_dikira_lebar", str(j["separuh"]), "K", "memakai separuh keliling sebagai lebar"),
        Malrule("keliling_luas.lupa_bagi_dua", str(j["lupa_bagi"]), "H", "mengurangkan panjang dari keliling tanpa membagi dua"),
        Malrule("keliling_luas.keliling_dikira_luas", str(j["keliling"]), "K", "menjawab kelilingnya, bukan luas"),
    ]
    pembahasan = (f"Panjang + lebar = {j['keliling']} ÷ 2 = {p + l} m, jadi lebar = {p + l} − {p} = {l} m. "
                  f"Luas = {p} × {l} = {p * l} m².")
    return Soal("keliling_luas_persegi_panjang_cerita", {"objek": objek, "p": p, "l": l}, teks,
                str(p * l), saring_malrule(str(p * l), mal), pembahasan=pembahasan, bagian="G")


def _param_keliling_luas(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        p = rng.randint(8, 30)
        l = rng.randint(4, p - 1)
        if len(set(_jawaban_keliling_luas(p, l).values())) == 4:
            return {"objek": rng.randrange(len(_OBJEK_KELILING)), "p": p, "l": l}
    raise RuntimeError("parameter keliling luas tidak ditemukan")


# --- 8. desimal_persen_ingat (tingkat 1, P5) ---------------------------------

# Pecahan baku (pembilang, penyebut); penyebut membagi 100 supaya persennya bulat.
_PECAHAN_BAKU = ((1, 2), (1, 4), (3, 4), (1, 5), (2, 5), (1, 10))
# 1/10 = 10% bertabrakan dengan pengecoh "penyebut jadi persen" dan "1/persen", jadi hanya dipakai di varian desimal.
_INDEKS_BAKU = {"pecahan_persen": (0, 1, 2, 3, 4), "desimal_persen": (0, 1, 2, 3, 4, 5), "persen_pecahan": (0, 1, 2, 3, 4)}


def _desimal(x: Fraction) -> str:
    """Desimal berkoma (gaya Indonesia), mis. Fraction(1, 4) -> "0,25"."""
    bulat, sisa = divmod(x.numerator * 10_000 // x.denominator, 10_000)
    return f"{bulat},{str(sisa).rjust(4, '0').rstrip('0')}" if sisa else str(bulat)


def _jawaban_desimal_persen(varian: str, indeks: int) -> dict:
    p, q = _PECAHAN_BAKU[indeks]
    persen = p * 100 // q
    nilai = Fraction(p, q)
    if varian == "pecahan_persen":
        return {"kunci": f"{persen}%", "penyebut": f"{q}%", "digabung": f"{p}{q}%", "lupa_kali": f"{_desimal(nilai)}%"}
    if varian == "desimal_persen":
        return {"kunci": f"{persen}%", "geser_kurang": f"{_desimal(Fraction(persen, 10))}%",
                "lupa_kali": f"{_desimal(nilai)}%", "geser_lebih": f"{persen * 10}%"}
    return {"kunci": _pecahan(p, q), "satu_per_persen": _pecahan(1, persen), "per_sepuluh": _pecahan(persen, 10),
            "tertukar": _pecahan(q, p)}


def desimal_persen_ingat(varian: str, indeks: int) -> Soal:
    """Mengingat bentuk persen dari pecahan/desimal baku (1/2, 1/4, 3/4, 1/5, 2/5, 1/10) dan sebaliknya."""
    p, q = _PECAHAN_BAKU[indeks]
    persen = p * 100 // q
    j = _jawaban_desimal_persen(varian, indeks)
    kunci = j["kunci"]
    if varian == "pecahan_persen":
        teks = f"Ubah pecahan {_pecahan(p, q)} ke bentuk persen."
        mal = [
            Malrule("desimal_persen.penyebut_jadi_persen", j["penyebut"], "K", "menjadikan penyebut sebagai persen"),
            Malrule("desimal_persen.angka_digabung", j["digabung"], "K", "membaca pembilang dan penyebut sebagai satu bilangan"),
            Malrule("desimal_persen.lupa_kali_seratus", j["lupa_kali"], "K", "menulis bentuk desimal lalu langsung memberi tanda persen"),
        ]
        pembahasan = f"{_pecahan(p, q)} = {p * (100 // q)}/100 = {persen}%."
    elif varian == "desimal_persen":
        teks = f"Ubah {_desimal(Fraction(p, q))} ke bentuk persen."
        mal = [
            Malrule("desimal_persen.geser_kurang", j["geser_kurang"], "K", "menggeser koma hanya satu tempat"),
            Malrule("desimal_persen.lupa_kali_seratus", j["lupa_kali"], "K", "langsung memberi tanda persen tanpa mengalikan 100"),
            Malrule("desimal_persen.geser_lebih", j["geser_lebih"], "H", "menggeser koma terlalu jauh"),
        ]
        pembahasan = f"{_desimal(Fraction(p, q))} = {persen}/100 = {persen}%."
    else:
        teks = f"Ubah {persen}% ke bentuk pecahan paling sederhana."
        mal = [
            Malrule("desimal_persen.persen_jadi_penyebut", j["satu_per_persen"], "K", "menjadikan angka persen sebagai penyebut"),
            Malrule("desimal_persen.penyebut_sepuluh", j["per_sepuluh"], "K", "memakai penyebut 10, padahal persen berarti per seratus"),
            Malrule("desimal_persen.tertukar", j["tertukar"], "H", "menukar pembilang dan penyebut"),
        ]
        pembahasan = (f"{persen}% = {persen}/100. Bagi pembilang dan penyebut dengan {persen // p}: "
                      f"{persen}/100 = {_pecahan(p, q)}.")
    return Soal("desimal_persen_ingat", {"varian": varian, "indeks": indeks}, teks, kunci,
                saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="H")


def _param_desimal_persen(rng: random.Random) -> dict:
    varian = rng.choice(tuple(_INDEKS_BAKU))
    return {"varian": varian, "indeks": rng.choice(_INDEKS_BAKU[varian])}


SAMPLER = {
    "pecahan_baca_penyebut": _param_baca_penyebut,
    "satuan_baku_ingat": _param_satuan_baku,
    "pecahan_jumlah_cerita": _param_jumlah_cerita,
    "hitung_dua_langkah_cerita": _param_dua_langkah,
    "pecahan_dari_jumlah_cerita": _param_dari_jumlah,
    "rata_rata_nilai_hilang": _param_rata_hilang,
    "keliling_luas_persegi_panjang_cerita": _param_keliling_luas,
}


SAMPLER_P5 = {
    "desimal_persen_ingat": _param_desimal_persen,
    "satuan_baku_ingat": _param_satuan_baku_p5,
    "pecahan_jumlah_cerita": _param_jumlah_cerita_p5,
    "hitung_dua_langkah_cerita": _param_dua_langkah_p5,
    "pecahan_dari_jumlah_cerita": _param_dari_jumlah_p5,
}
# Kelas 6 memakai sampler kelas 5 apa adanya (keputusan Pemilik 29 Nov 2026, opsi b: angka sama dengan kelas 5).
SAMPLER_P6 = dict(SAMPLER_P5)
# Kelas 3 (Fase D, disetujui Pemilik 30 Nov 2026): empat jenis lama dengan domain kelas 3 + enam jenis baru.
SAMPLER_P3 = {
    "pecahan_baca_penyebut": _param_baca_penyebut_p3,
    "satuan_baku_ingat": _param_satuan_baku_p3,
    "pecahan_jumlah_cerita": _param_jumlah_cerita_p3,
    "hitung_dua_langkah_cerita": _param_dua_langkah_p3,
    **p3.SAMPLER_BARU,
}
# Kelas 2 (Fase D, jenis disetujui Pemilik 30 Nov 2026): delapan jenis baru saja.
SAMPLER_P2 = dict(p2.SAMPLER_BARU)
# Kelas 1 (Fase D, jenis disetujui Pemilik 30 Nov 2026): sembilan jenis baru saja.
SAMPLER_P1 = dict(p1.SAMPLER_BARU)
SAMPLER_LEVEL = {LEVEL_P1: SAMPLER_P1, LEVEL_P2: SAMPLER_P2, LEVEL_P3: SAMPLER_P3, LEVEL: SAMPLER, LEVEL_P5: SAMPLER_P5, LEVEL_P6: SAMPLER_P6}


def _parameter(template_id: str, rng: random.Random, level: str) -> dict:
    if not any(template_id in tabel for tabel in SAMPLER_LEVEL.values()):
        raise KeyError(template_id)
    tabel = SAMPLER_LEVEL.get(level, {})
    if template_id not in tabel:
        raise ValueError(f"jenis {template_id} tidak tersedia untuk level {level} di cek-blueprint")
    return tabel[template_id](rng)


REGISTRI_TOPIK = {
    "pecahan_baca_penyebut": pecahan_baca_penyebut,
    "satuan_baku_ingat": satuan_baku_ingat,
    "pecahan_jumlah_cerita": pecahan_jumlah_cerita,
    "hitung_dua_langkah_cerita": hitung_dua_langkah_cerita,
    "pecahan_dari_jumlah_cerita": pecahan_dari_jumlah_cerita,
    "rata_rata_nilai_hilang": rata_rata_nilai_hilang,
    "keliling_luas_persegi_panjang_cerita": keliling_luas_persegi_panjang_cerita,
    "desimal_persen_ingat": desimal_persen_ingat,
    **p3.REGISTRI_BARU,
    **p2.REGISTRI_BARU,
    **p1.REGISTRI_BARU,
}
KOMPOSISI = {LEVEL_P1: tuple(SAMPLER_P1), LEVEL_P2: tuple(SAMPLER_P2), LEVEL_P3: tuple(SAMPLER_P3), LEVEL: tuple(SAMPLER), LEVEL_P5: tuple(SAMPLER_P5), LEVEL_P6: tuple(SAMPLER_P6)}


daftarkan(Topik(
    id="cek-blueprint",
    nama="Cek Kemampuan",
    judul_lembar="Cek Kemampuan",
    judul_penilaian="Penilaian — Cek Kemampuan",
    templates=REGISTRI_TOPIK,
    komposisi=KOMPOSISI,
    profil={LEVEL_P1: {}, LEVEL_P2: {}, LEVEL_P3: {}, LEVEL: {}, LEVEL_P5: {}, LEVEL_P6: {}},
    judul_bagian={
        "A": "Bagian A — Mengenal pecahan",
        "B": "Bagian B — Satuan baku",
        "C": "Bagian C — Menjumlah pecahan dalam cerita",
        "D": "Bagian D — Cerita dua langkah",
        "E": "Bagian E — Pecahan dari suatu jumlah",
        "F": "Bagian F — Rata-rata dan nilai yang hilang",
        "G": "Bagian G — Keliling dan luas",
        "H": "Bagian H — Pecahan, desimal, dan persen",
        **p3.JUDUL_BAGIAN,
        **p2.JUDUL_BAGIAN,
        **p1.JUDUL_BAGIAN,
    },
    parameter_untuk=_parameter,
    hanya_manual=True,
))
