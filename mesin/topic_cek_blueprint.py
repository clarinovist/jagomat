"""Tujuh jenis soal blueprint cek kemampuan kelas 4 (P4), khusus cek 20 soal.

Topik `cek-blueprint` menampung jenis yang belum ada di bank untuk mengisi sel
(materi x tingkat berpikir) blueprint kelas 4 (`docs/plan/2026-11-29-peta-b-kelas4-blueprint.md`):
pecahan tingkat 1/3/4, pengukuran tingkat 1, bilangan dasar, data, dan geometri tingkat 4.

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

from templates import Malrule, Soal, saring_malrule
from topics import Topik, daftarkan

LEVEL = "P4"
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
)
# (satuan besar, satuan kecil, faktor, faktor keliru yang sering tertukar)
_SATUAN = (
    ("km", "m", 1000, 100), ("m", "cm", 100, 10), ("kg", "g", 1000, 100),
    ("jam", "menit", 60, 100), ("menit", "detik", 60, 100), ("hari", "jam", 24, 12),
    ("liter", "mL", 1000, 100), ("tahun", "bulan", 12, 10),
)
_OBJEK_KELILING = ("kebun", "lapangan", "kolam ikan", "halaman sekolah")
# Batas bilangan kelas 4 (Fase B, sampai 10.000): kunci dan semua pengecoh satuan baku.
BATAS_BILANGAN = 10_000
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


def _param_baca_penyebut(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        q = rng.randint(3, 20)
        p = rng.randint(1, q - 1)
        if q != 2 * p:
            return {"varian": rng.choice(("penyebut", "pembilang")), "p": p, "q": q}
    raise RuntimeError("parameter baca pecahan tidak ditemukan")


# --- 2. satuan_baku_ingat (tingkat 1) ----------------------------------------

def satuan_baku_ingat(pasangan: int, n: int) -> Soal:
    """Mengingat hubungan satuan baku (km-m, kg-g, jam-menit, dan lainnya)."""
    besar, kecil, faktor, keliru = _SATUAN[pasangan]
    j = _jawaban_satuan_baku(pasangan, n)
    kunci = j["kunci"]
    teks = f"{n} {besar} = berapa {kecil}?"
    mal = [
        Malrule("satuan_baku.kali_sepuluh", str(j["kali_sepuluh"]), "K", "memakai faktor sepuluh kali terlalu besar"),
        Malrule("satuan_baku.faktor_tertukar", str(j["tertukar"]), "K", f"mengira 1 {besar} = {keliru} {kecil}"),
        Malrule("satuan_baku.dijumlah", str(j["dijumlah"]), "H", "menjumlahkan, bukan mengalikan dengan faktor satuan"),
    ]
    pembahasan = f"1 {besar} = {faktor} {kecil}, jadi {n} {besar} = {n} × {faktor} = {kunci} {kecil}."
    return Soal("satuan_baku_ingat", {"pasangan": pasangan, "n": n}, teks, str(kunci),
                saring_malrule(str(kunci), mal), pembahasan=pembahasan, bagian="B")


def _jawaban_satuan_baku(pasangan: int, n: int) -> dict:
    _, _, faktor, keliru = _SATUAN[pasangan]
    return {"kunci": n * faktor, "kali_sepuluh": n * faktor * 10, "tertukar": n * keliru, "dijumlah": n + faktor}


def n_satuan_sah(pasangan: int) -> tuple:
    """Nilai n yang membuat kunci dan semua pengecoh <= BATAS_BILANGAN (km, kg, liter: hanya n = 1)."""
    return tuple(n for n in range(1, N_SATUAN_MAKS + 1)
                 if max(_jawaban_satuan_baku(pasangan, n).values()) <= BATAS_BILANGAN)


def _param_satuan_baku(rng: random.Random) -> dict:
    pasangan = rng.randrange(len(_SATUAN))
    return {"pasangan": pasangan, "n": rng.choice(n_satuan_sah(pasangan))}


# --- 3. pecahan_jumlah_cerita (tingkat 3) ------------------------------------

def pecahan_jumlah_cerita(nama: int, minuman: int, d: int, a: int, b: int) -> Soal:
    """Cerita sederhana: menjumlah dua pecahan berpenyebut sama."""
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


def _pecahan_cerita_beda(d: int, a: int, b: int) -> bool:
    """Kunci dan ketiga malrule berbeda NILAI (bukan hanya teks): 2/5 dan 4/10 dihitung sama."""
    nilai = {Fraction(a + b, d), Fraction(a + b, 2 * d), Fraction(a, d), Fraction(abs(a - b), d)}
    return len(nilai) == 4


def _param_jumlah_cerita(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        d = rng.randint(5, 12)
        a, b = rng.randint(1, d - 2), rng.randint(1, d - 2)
        if a != b and a + b < d and _pecahan_cerita_beda(d, a, b):
            return {"nama": rng.randrange(len(_NAMA)), "minuman": rng.randrange(len(_MINUMAN)),
                    "d": d, "a": a, "b": b}
    raise RuntimeError("parameter jumlah pecahan tidak ditemukan")


# --- 4. hitung_dua_langkah_cerita (tingkat 4) --------------------------------

def _jawaban_dua_langkah(a: int, b: int, c: int) -> dict:
    kunci = a * b - c
    meleset = kunci - 10 if c == 10 else kunci + 10
    tanpa_kali = a + b - c if a + b - c > 0 else a + b + c
    return {"kunci": kunci, "lupa": a * b, "tambah": a * b + c, "meleset": meleset, "tanpa_kali": tanpa_kali}


def hitung_dua_langkah_cerita(cerita: int, a: int, b: int, c: int) -> Soal:
    """Cerita dua langkah: perkalian lalu pengurangan."""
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
    for _ in range(BATAS_UNDI):
        pasangan = rng.randrange(len(_PASANGAN_PECAHAN))
        (_, q1), (_, q2) = _PASANGAN_PECAHAN[pasangan]
        kpk = lcm(q1, q2)
        kelipatan = [n for n in range(24, 97) if n % kpk == 0]
        n = rng.choice(kelipatan)
        j = _jawaban_dari_jumlah(pasangan, n)
        salah = {v for k, v in j.items() if k != "kunci"}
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


SAMPLER = {
    "pecahan_baca_penyebut": _param_baca_penyebut,
    "satuan_baku_ingat": _param_satuan_baku,
    "pecahan_jumlah_cerita": _param_jumlah_cerita,
    "hitung_dua_langkah_cerita": _param_dua_langkah,
    "pecahan_dari_jumlah_cerita": _param_dari_jumlah,
    "rata_rata_nilai_hilang": _param_rata_hilang,
    "keliling_luas_persegi_panjang_cerita": _param_keliling_luas,
}


def _parameter(template_id: str, rng: random.Random, level: str) -> dict:
    if template_id not in SAMPLER:
        raise KeyError(template_id)
    if level != LEVEL:
        raise ValueError("topik cek-blueprint hanya level P4")
    return SAMPLER[template_id](rng)


REGISTRI_TOPIK = {
    "pecahan_baca_penyebut": pecahan_baca_penyebut,
    "satuan_baku_ingat": satuan_baku_ingat,
    "pecahan_jumlah_cerita": pecahan_jumlah_cerita,
    "hitung_dua_langkah_cerita": hitung_dua_langkah_cerita,
    "pecahan_dari_jumlah_cerita": pecahan_dari_jumlah_cerita,
    "rata_rata_nilai_hilang": rata_rata_nilai_hilang,
    "keliling_luas_persegi_panjang_cerita": keliling_luas_persegi_panjang_cerita,
}
KOMPOSISI = {LEVEL: tuple(REGISTRI_TOPIK)}


daftarkan(Topik(
    id="cek-blueprint",
    nama="Cek Kemampuan Kelas 4",
    judul_lembar="Cek Kemampuan Kelas 4",
    judul_penilaian="Penilaian — Cek Kemampuan Kelas 4",
    templates=REGISTRI_TOPIK,
    komposisi=KOMPOSISI,
    profil={LEVEL: {}},
    judul_bagian={
        "A": "Bagian A — Mengenal pecahan",
        "B": "Bagian B — Satuan baku",
        "C": "Bagian C — Menjumlah pecahan dalam cerita",
        "D": "Bagian D — Cerita dua langkah",
        "E": "Bagian E — Pecahan dari suatu jumlah",
        "F": "Bagian F — Rata-rata dan nilai yang hilang",
        "G": "Bagian G — Keliling dan luas",
    },
    parameter_untuk=_parameter,
    hanya_manual=True,
))
