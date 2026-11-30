"""Sembilan jenis soal BARU blueprint cek kelas 1 (level P1; Fase D sisa mockup, disetujui Pemilik 30 Nov 2026).

Daftar jenis dari usulan docs/plan/2026-11-30-blueprint-kelas-1-2-usulan.md (kelas 1; materi Pecahan diganti
Penjumlahan & pengurangan): lebih_panjang_berat_awal (T2), turus_baca_awal (T2), urut_kejadian_waktu_awal (T3),
data_terbanyak_awal (T3), posisi_benda_awal (T3), cerita_tambah_kurang_awal (T4), ukur_tak_baku_cerita (T4),
data_selisih_gambar_awal (T4), pola_bangun_awal (T4). Batas kelas 1: operasi (kunci, langkah antara, dan pengecoh)
<= 20, membilang <= 100. PG 4 opsi: tiga malrule selalu berbeda dari kunci dan satu sama lain; jenis berkunci kata
(benda, hari, kategori, bangun) memakai kebijakan PG empat-v1/kategori (choice_generation.KATEGORI_BLUEPRINT).
Malrule adalah HIPOTESIS kesalahan umum, bukan diagnosis pasti. Didaftarkan ke topik cek-blueprint.
"""
from __future__ import annotations

import random

from templates import Malrule, Soal, saring_malrule

BATAS_UNDI = 200
BATAS_OPERASI_P1 = 20
BATAS_MEMBILANG_P1 = 100
NAMA = ("Rina", "Bayu", "Lala", "Doni", "Mira", "Fajar", "Wulan", "Gilang")


def _beda(nilai) -> bool:
    nilai = list(nilai)
    return len(set(nilai)) == len(nilai)


def _angka_sah(nilai, batas: int) -> bool:
    nilai = list(nilai)
    return _beda(nilai) and min(nilai) > 0 and max(nilai) <= batas


def _daftar(kata) -> str:
    kata = list(kata)
    return ", ".join(kata[:-1]) + ", dan " + kata[-1] if len(kata) > 2 else " dan ".join(kata)


# --- lebih_panjang_berat_awal (tingkat 2) ---------------------------------------

# (besaran, satuan buatan, ditanya terbesar, ditanya terkecil, daftar benda)
UKUR_BANDING = (
    ("panjang", "klip", "paling panjang", "paling pendek", ("pensil", "sedotan", "krayon", "sendok", "sisir", "penggaris")),
    ("berat", "kelereng", "paling berat", "paling ringan", ("buku", "apel", "jeruk", "mainan", "kotak pensil", "botol")),
)


def _jawaban_banding(nilai, besar: bool) -> dict:
    urut = sorted(range(len(nilai)), key=lambda i: nilai[i], reverse=besar)
    return {"kunci": urut[0], "tertukar": urut[-1], "kedua": urut[1], "pertama_disebut": 0}


def lebih_panjang_berat_awal(ukur: int, benda, nilai, besar: bool) -> Soal:
    """Membandingkan empat benda dengan satuan tak baku: mana yang paling panjang/pendek/berat/ringan."""
    besaran, satuan, kata_besar, kata_kecil, daftar = UKUR_BANDING[ukur]
    nama = [daftar[i] for i in benda]
    j = _jawaban_banding(nilai, besar)
    if besaran == "panjang":
        data = ". ".join(f"{n.capitalize()} panjangnya {x} {satuan}" for n, x in zip(nama, nilai))
    else:
        data = ". ".join(f"{n.capitalize()} seimbang dengan {x} {satuan}" for n, x in zip(nama, nilai))
    tanya = kata_besar if besar else kata_kecil
    teks = f"{data}. Benda mana yang {tanya}?"
    lawan = kata_kecil if besar else kata_besar
    mal = [
        Malrule("banding_awal.tertukar", nama[j["tertukar"]], "K", f"tertukar: memilih yang {lawan}"),
        Malrule("banding_awal.kedua", nama[j["kedua"]], "H", "salah membandingkan dua angka yang berdekatan"),
        Malrule("banding_awal.pertama_disebut", nama[0], "B", "memilih benda yang disebut pertama tanpa membandingkan"),
    ]
    kata_angka = "terbesar" if besar else "terkecil"
    pembahasan = (f"Bandingkan angkanya: {_daftar(str(x) for x in nilai)} {satuan}. Angka {kata_angka} adalah "
                  f"{nilai[j['kunci']]}, milik {nama[j['kunci']]}. Jadi {nama[j['kunci']]} yang {tanya}.")
    kunci = nama[j["kunci"]]
    return Soal("lebih_panjang_berat_awal", {"ukur": ukur, "benda": list(benda), "nilai": list(nilai), "besar": besar},
                teks, kunci, saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="W")


def _param_banding(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        ukur = rng.randrange(len(UKUR_BANDING))
        benda = rng.sample(range(len(UKUR_BANDING[ukur][4])), 4)
        nilai = rng.sample(range(2, 16), 4)
        besar = rng.random() < 0.5
        if len(set(_jawaban_banding(nilai, besar).values())) == 4:
            return {"ukur": ukur, "benda": benda, "nilai": nilai, "besar": besar}
    raise RuntimeError("parameter banding tidak ditemukan")


# --- turus_baca_awal (tingkat 2) ------------------------------------------------

DATA_TURUS = (
    ("hewan di kebun", ("kucing", "ayam", "bebek"), "ekor"),
    ("buah di meja", ("apel", "jeruk", "pisang"), "buah"),
    ("mainan di kotak", ("bola", "boneka", "mobil-mobilan"), "mainan"),
)


def _turus(n: int) -> str:
    return " ".join(["|||||"] * (n // 5) + (["|" * (n % 5)] if n % 5 else []))


def _jawaban_turus(nilai, i: int, k: int) -> dict:
    return {"kunci": nilai[i], "kelompok_satu": nilai[i] // 5 + nilai[i] % 5, "salah_baris": nilai[k],
            "jumlah_semua": sum(nilai)}


def turus_baca_awal(data: int, nilai, i: int, k: int) -> Soal:
    """Membaca turus (kelompok lima) untuk satu kategori."""
    judul, kategori, satuan = DATA_TURUS[data]
    nilai = tuple(nilai)
    j = _jawaban_turus(nilai, i, k)
    baris = " ".join(f"{nama.capitalize()}: {_turus(n)}" for nama, n in zip(kategori, nilai))
    teks = (f"Turus banyak {judul}. Satu garis (|) berarti satu, dan ||||| berarti lima. {baris} "
            f"Berapa banyak {kategori[i]}?")
    mal = [
        Malrule("turus_baca.kelompok_satu", str(j["kelompok_satu"]), "K", "menghitung satu kelompok lima sebagai satu"),
        Malrule("turus_baca.salah_baris", str(j["salah_baris"]), "B", f"membaca baris {kategori[k]}, bukan {kategori[i]}"),
        Malrule("turus_baca.jumlah_semua", str(j["jumlah_semua"]), "K", "menghitung garis semua baris"),
    ]
    lima, sisa = divmod(nilai[i], 5)
    hitung = " + ".join(["5"] * lima + ([str(sisa)] if sisa else []))
    pembahasan = f"Baris {kategori[i]}: {_turus(nilai[i])}. Tiap ||||| bernilai 5, jadi {hitung} = {nilai[i]} {satuan}."
    kunci = str(j["kunci"])
    return Soal("turus_baca_awal", {"data": data, "nilai": list(nilai), "i": i, "k": k}, teks, kunci,
                saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="Y")


def _param_turus(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        nilai = rng.sample(range(3, 19), 3)
        i, k = rng.sample(range(3), 2)
        if nilai[i] >= 5 and _angka_sah(_jawaban_turus(nilai, i, k).values(), BATAS_MEMBILANG_P1):
            return {"data": rng.randrange(len(DATA_TURUS)), "nilai": nilai, "i": i, "k": k}
    raise RuntimeError("parameter turus tidak ditemukan")


# --- urut_kejadian_waktu_awal (tingkat 3) ---------------------------------------

HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
GESER = {"besok": 1, "lusa": 2, "kemarin": -1, "kemarin lusa": -2}


def _jawaban_hari(h: int, kata: str) -> dict:
    d = GESER[kata]
    # Meleset satu hari: besok/kemarin terhitung dua hari, lusa/kemarin lusa terhitung satu hari.
    meleset = 2 * d if abs(d) == 1 else d // 2
    return {"kunci": (h + d) % 7, "hari_ini": h, "tertukar": (h - d) % 7, "meleset": (h + meleset) % 7}


def urut_kejadian_waktu_awal(nama: int, h: int, kata: str) -> Soal:
    """Hari ini, besok, lusa, kemarin, kemarin lusa: nama hari yang dimaksud."""
    orang = NAMA[nama]
    j = _jawaban_hari(h, kata)
    kerja = "pergi" if kata.startswith("kemarin") else "akan pergi"
    teks = f"Hari ini hari {HARI[h]}. {orang} {kerja} ke rumah nenek {kata}. Hari apa itu?"
    mal = [
        Malrule("hari_awal.hari_ini", HARI[j["hari_ini"]], "B", "menjawab hari ini"),
        Malrule("hari_awal.tertukar", HARI[j["tertukar"]], "K", "tertukar arah: maju dan mundur terbalik"),
        Malrule("hari_awal.meleset", HARI[j["meleset"]], "H", "menghitung satu hari terlalu banyak atau terlalu sedikit"),
    ]
    d = GESER[kata]
    arah = "maju" if d > 0 else "mundur"
    langkah = ", ".join(HARI[(h + s * (1 if d > 0 else -1)) % 7] for s in range(1, abs(d) + 1))
    pembahasan = (f"{kata.capitalize()} berarti {arah} {abs(d)} hari dari hari ini. Dari {HARI[h]}, {arah}: {langkah}. "
                  f"Jadi hari {HARI[j['kunci']]}.")
    kunci = HARI[j["kunci"]]
    return Soal("urut_kejadian_waktu_awal", {"nama": nama, "h": h, "kata": kata}, teks, kunci,
                saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="X")


def _param_hari(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        h, kata = rng.randrange(7), rng.choice(tuple(GESER))
        if len(set(_jawaban_hari(h, kata).values())) == 4:
            return {"nama": rng.randrange(len(NAMA)), "h": h, "kata": kata}
    raise RuntimeError("parameter hari tidak ditemukan")


# --- data_terbanyak_awal (tingkat 3) --------------------------------------------

DATA_PILIH = (
    ("buah kesukaan murid kelas 1", ("apel", "jeruk", "mangga", "pisang"), "murid"),
    ("warna kesukaan anak", ("merah", "biru", "hijau", "kuning"), "anak"),
    ("hewan kesukaan teman", ("kucing", "kelinci", "ikan", "burung"), "teman"),
)


def data_terbanyak_awal(data: int, nilai, besar: bool) -> Soal:
    """Tabel empat kategori: mana yang paling banyak atau paling sedikit dipilih."""
    judul, kategori, _satuan = DATA_PILIH[data]
    j = _jawaban_banding(nilai, besar)
    tanya = "paling banyak" if besar else "paling sedikit"
    isi = ", ".join(f"{k} {n}" for k, n in zip(kategori, nilai))
    teks = f"Tabel {judul}: {isi}. Mana yang {tanya} dipilih?"
    lawan = "paling sedikit" if besar else "paling banyak"
    mal = [
        Malrule("terbanyak_awal.tertukar", kategori[j["tertukar"]], "K", f"tertukar: memilih yang {lawan}"),
        Malrule("terbanyak_awal.kedua", kategori[j["kedua"]], "H", "salah membandingkan dua angka yang berdekatan"),
        Malrule("terbanyak_awal.pertama_disebut", kategori[0], "B", "memilih yang ditulis pertama tanpa membandingkan"),
    ]
    kata_angka = "terbesar" if besar else "terkecil"
    pembahasan = (f"Bandingkan angkanya: {_daftar(str(x) for x in nilai)}. Angka {kata_angka} adalah "
                  f"{nilai[j['kunci']]}, yaitu {kategori[j['kunci']]}.")
    kunci = kategori[j["kunci"]]
    return Soal("data_terbanyak_awal", {"data": data, "nilai": list(nilai), "besar": besar}, teks, kunci,
                saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="Y")


def _param_terbanyak(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        nilai = rng.sample(range(2, 21), 4)
        besar = rng.random() < 0.5
        if len(set(_jawaban_banding(nilai, besar).values())) == 4:
            return {"data": rng.randrange(len(DATA_PILIH)), "nilai": nilai, "besar": besar}
    raise RuntimeError("parameter terbanyak tidak ditemukan")


# --- posisi_benda_awal (tingkat 3) ----------------------------------------------

BENDA_POSISI = ("bola", "topi", "buku", "gelas", "boneka", "tas", "sepatu", "jam")


def _jawaban_posisi(arah: str) -> dict:
    # Indeks pada deretan empat benda (kiri ke kanan); patokan di indeks 1 (arah kanan) atau 2 (arah kiri).
    if arah == "kanan":
        return {"patokan": 1, "kunci": 2, "tertukar": 0, "lompat": 3}
    return {"patokan": 2, "kunci": 1, "tertukar": 3, "lompat": 0}


def posisi_benda_awal(benda, arah: str) -> Soal:
    """Deretan empat benda dari kiri ke kanan: benda tepat di sebelah kiri/kanan sebuah benda."""
    nama = [BENDA_POSISI[i] for i in benda]
    j = _jawaban_posisi(arah)
    teks = (f"Di atas meja ada benda berjajar dari kiri ke kanan: {_daftar(nama)}. "
            f"Benda apa yang tepat di sebelah {arah} {nama[j['patokan']]}?")
    lawan = "kiri" if arah == "kanan" else "kanan"
    mal = [
        Malrule("posisi_awal.tertukar", nama[j["tertukar"]], "K", f"tertukar kiri dan kanan: memilih yang di sebelah {lawan}"),
        Malrule("posisi_awal.lompat", nama[j["lompat"]], "H", "melompati satu benda"),
        Malrule("posisi_awal.patokan", nama[j["patokan"]], "B", "menjawab benda patokannya sendiri"),
    ]
    pembahasan = (f"Urutan dari kiri: {_daftar(nama)}. Tepat di sebelah {arah} {nama[j['patokan']]} adalah "
                  f"{nama[j['kunci']]}.")
    kunci = nama[j["kunci"]]
    return Soal("posisi_benda_awal", {"benda": list(benda), "arah": arah}, teks, kunci,
                saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="Z")


def _param_posisi(rng: random.Random) -> dict:
    return {"benda": rng.sample(range(len(BENDA_POSISI)), 4), "arah": rng.choice(("kanan", "kiri"))}


# --- cerita_tambah_kurang_awal (tingkat 4) --------------------------------------

CERITA_DUA = (("kelereng", "diberi", "diberikan kepada adik"), ("permen", "dibelikan ibu", "dimakan"),
              ("stiker", "diberi teman", "ditempel di buku"), ("balon", "dibelikan ayah", "terbang lepas"))


def _jawaban_dua(varian: str, a: int, b: int, c: int) -> dict:
    if varian == "tambah_kurang":
        return {"kunci": a + b - c, "berhenti": a + b, "semua_tambah": a + b + c, "tertukar": a - b + c}
    return {"kunci": a - b + c, "berhenti": a - b, "semua_kurang": a - b - c, "tertukar": a + b - c}


def cerita_tambah_kurang_awal(nama: int, cerita: int, varian: str, a: int, b: int, c: int) -> Soal:
    """Cerita dua langkah (tambah lalu kurang, atau kurang lalu tambah) sampai 20."""
    orang = NAMA[nama]
    benda, dapat, hilang = CERITA_DUA[cerita]
    j = _jawaban_dua(varian, a, b, c)
    tanya = f"Berapa {benda} {orang} sekarang?"
    if varian == "tambah_kurang":
        teks = f"{orang} punya {a} {benda}. Lalu {orang} {dapat} {b} {benda}. Kemudian {c} {benda} {hilang}. {tanya}"
        langkah = f"Langkah 1: {a} + {b} = {a + b}. Langkah 2: {a + b} − {c} = {j['kunci']}."
        mal = [
            Malrule("dua_awal.berhenti", str(j["berhenti"]), "B", "berhenti setelah langkah pertama"),
            Malrule("dua_awal.semua_tambah", str(j["semua_tambah"]), "K", "menambahkan semua bilangan, padahal ada yang berkurang"),
            Malrule("dua_awal.tertukar", str(j["tertukar"]), "K", "tertukar: mengurangi yang bertambah dan menambah yang berkurang"),
        ]
    else:
        teks = f"{orang} punya {a} {benda}. Lalu {b} {benda} {hilang}. Kemudian {orang} {dapat} {c} {benda}. {tanya}"
        langkah = f"Langkah 1: {a} − {b} = {a - b}. Langkah 2: {a - b} + {c} = {j['kunci']}."
        mal = [
            Malrule("dua_awal.berhenti", str(j["berhenti"]), "B", "berhenti setelah langkah pertama"),
            Malrule("dua_awal.semua_kurang", str(j["semua_kurang"]), "K", "mengurangkan semua bilangan, padahal ada yang bertambah"),
            Malrule("dua_awal.tertukar", str(j["tertukar"]), "K", "tertukar: menambah yang berkurang dan mengurangi yang bertambah"),
        ]
    kunci = str(j["kunci"])
    return Soal("cerita_tambah_kurang_awal", {"nama": nama, "cerita": cerita, "varian": varian, "a": a, "b": b, "c": c},
                teks, kunci, saring_malrule(kunci, mal), pembahasan=langkah + f" Jadi {kunci} {benda}.", bagian="D")


def _param_dua(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        varian = rng.choice(("tambah_kurang", "kurang_tambah"))
        a, b, c = rng.randint(3, 15), rng.randint(2, 9), rng.randint(2, 9)
        nilai = list(_jawaban_dua(varian, a, b, c).values())
        antara = a + b if varian == "tambah_kurang" else a - b
        if _angka_sah(nilai, BATAS_OPERASI_P1) and 0 < antara <= BATAS_OPERASI_P1:
            return {"nama": rng.randrange(len(NAMA)), "cerita": rng.randrange(len(CERITA_DUA)),
                    "varian": varian, "a": a, "b": b, "c": c}
    raise RuntimeError("parameter cerita dua langkah tidak ditemukan")


# --- ukur_tak_baku_cerita (tingkat 4) -------------------------------------------

PASANGAN_UKUR = (("pensil", "penghapus"), ("buku", "kotak pensil"), ("meja", "kursi"), ("tali merah", "tali biru"))


def _jawaban_ukur_cerita(p: int, s: int) -> dict:
    return {"kunci": 2 * p - s, "berhenti": p - s, "tambah_selisih": p + s, "dikira_lebih": 2 * p + s}


def ukur_tak_baku_cerita(pasangan: int, satuan: str, p: int, s: int) -> Soal:
    """Dua langkah dengan satuan tak baku: panjang benda kedua dari selisih, lalu panjang keduanya disambung."""
    satu, dua = PASANGAN_UKUR[pasangan]
    j = _jawaban_ukur_cerita(p, s)
    teks = (f"Panjang {satu} {p} {satuan}. {dua.capitalize()} {s} {satuan} lebih pendek daripada {satu}. "
            f"Jika {satu} dan {dua} disambung ujung ke ujung, berapa {satuan} panjangnya?")
    mal = [
        Malrule("ukur_cerita.berhenti", str(j["berhenti"]), "B", f"berhenti setelah menghitung panjang {dua}"),
        Malrule("ukur_cerita.tambah_selisih", str(j["tambah_selisih"]), "K", f"menambahkan selisihnya, bukan panjang {dua}"),
        Malrule("ukur_cerita.dikira_lebih", str(j["dikira_lebih"]), "K", f"mengira {dua} lebih panjang"),
    ]
    pembahasan = (f"Langkah 1: {dua} = {p} − {s} = {p - s} {satuan}. Langkah 2: disambung {p} + {p - s} = "
                  f"{j['kunci']} {satuan}.")
    kunci = str(j["kunci"])
    return Soal("ukur_tak_baku_cerita", {"pasangan": pasangan, "satuan": satuan, "p": p, "s": s}, teks, kunci,
                saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="W")


def _param_ukur_cerita(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        p, s = rng.randint(4, 9), rng.randint(1, 5)
        if s < p and _angka_sah(_jawaban_ukur_cerita(p, s).values(), BATAS_OPERASI_P1):
            return {"pasangan": rng.randrange(len(PASANGAN_UKUR)), "satuan": rng.choice(("klip", "jengkal", "balok")),
                    "p": p, "s": s}
    raise RuntimeError("parameter ukur cerita tidak ditemukan")


# --- data_selisih_gambar_awal (tingkat 4) ---------------------------------------

DATA_GAMBAR = (("buah di keranjang", ("apel", "jeruk", "pisang"), "buah"),
               ("mainan di rak", ("bola", "mobil", "boneka"), "mainan"))


def _jawaban_gambar(nilai, i: int, j: int, t: int) -> dict:
    baru = nilai[i] + t
    return {"kunci": baru - nilai[j], "lupa_tambahan": abs(nilai[i] - nilai[j]), "berhenti": baru,
            "dijumlah": baru + nilai[j]}


def data_selisih_gambar_awal(data: int, nilai, i: int, j: int, t: int) -> Soal:
    """Diagram gambar 3 kategori, dua langkah: satu kategori bertambah, lalu dibandingkan dengan kategori lain."""
    judul, kategori, satuan = DATA_GAMBAR[data]
    nilai = tuple(nilai)
    jw = _jawaban_gambar(nilai, i, j, t)
    baris = " ".join(f"{k.capitalize()}: {'●' * n}" for k, n in zip(kategori, nilai))
    teks = (f"Diagram gambar {judul}. Satu titik hitam mewakili 1 {satuan}. {baris} "
            f"Lalu {kategori[i]} ditambah {t} lagi. Sekarang {kategori[i]} lebih banyak berapa daripada {kategori[j]}?")
    mal = [
        Malrule("gambar_dua.lupa_tambahan", str(jw["lupa_tambahan"]), "B", f"lupa menambahkan {t} {kategori[i]}"),
        Malrule("gambar_dua.berhenti", str(jw["berhenti"]), "B", "berhenti setelah menambah, lupa membandingkan"),
        Malrule("gambar_dua.dijumlah", str(jw["dijumlah"]), "K", "menjumlahkan, padahal yang ditanya lebih banyak berapa"),
    ]
    baru = nilai[i] + t
    pembahasan = (f"Langkah 1: {kategori[i]} {nilai[i]} + {t} = {baru}. Langkah 2: {kategori[j]} ada {nilai[j]}, "
                  f"jadi {baru} − {nilai[j]} = {jw['kunci']} {satuan}.")
    kunci = str(jw["kunci"])
    return Soal("data_selisih_gambar_awal", {"data": data, "nilai": list(nilai), "i": i, "j": j, "t": t}, teks, kunci,
                saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="Y")


def _param_gambar(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        nilai = rng.sample(range(2, 10), 3)
        i, j = rng.sample(range(3), 2)
        t = rng.randint(2, 5)
        if nilai[i] + t > nilai[j] and _angka_sah(_jawaban_gambar(nilai, i, j, t).values(), BATAS_OPERASI_P1):
            return {"data": rng.randrange(len(DATA_GAMBAR)), "nilai": nilai, "i": i, "j": j, "t": t}
    raise RuntimeError("parameter diagram gambar dua langkah tidak ditemukan")


# --- pola_bangun_awal (tingkat 4) -----------------------------------------------

BANGUN_POLA = ("segitiga", "persegi", "lingkaran", "persegi panjang")


def _jawaban_pola(panjang: int) -> dict:
    # Pola berulang empat bangun (urutan parameter); yang tampil adalah sejumlah panjang bangun pertama.
    return {"kunci": panjang % 4, "ulang_terakhir": (panjang - 1) % 4, "lompat": (panjang + 1) % 4,
            "periode_dua": (panjang - 2) % 4}


def pola_bangun_awal(urutan, panjang: int) -> Soal:
    """Lanjutkan pola bangun berulang (empat bangun berbeda)."""
    pola = [BANGUN_POLA[i] for i in urutan]
    j = _jawaban_pola(panjang)
    tampil = ", ".join(pola[x % 4] for x in range(panjang))
    teks = f"Perhatikan pola bangun berikut: {tampil}, ... Bangun apa berikutnya?"
    mal = [
        Malrule("pola_bangun.ulang_terakhir", pola[j["ulang_terakhir"]], "K", "mengulang bangun terakhir"),
        Malrule("pola_bangun.lompat", pola[j["lompat"]], "H", "melompati satu bangun dalam pola"),
        Malrule("pola_bangun.periode_dua", pola[j["periode_dua"]], "K", "mengira polanya berulang tiap dua bangun"),
    ]
    pembahasan = (f"Bagian yang berulang: {', '.join(pola)}. Bangun terakhir yang tampil {pola[j['ulang_terakhir']]}, "
                  f"jadi berikutnya {pola[j['kunci']]}.")
    kunci = pola[j["kunci"]]
    return Soal("pola_bangun_awal", {"urutan": list(urutan), "panjang": panjang}, teks, kunci,
                saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="Z")


def _param_pola(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        panjang = rng.randint(5, 11)
        if len(set(_jawaban_pola(panjang).values())) == 4:
            return {"urutan": rng.sample(range(4), 4), "panjang": panjang}
    raise RuntimeError("parameter pola bangun tidak ditemukan")


SAMPLER_BARU = {
    "lebih_panjang_berat_awal": _param_banding,
    "turus_baca_awal": _param_turus,
    "urut_kejadian_waktu_awal": _param_hari,
    "data_terbanyak_awal": _param_terbanyak,
    "posisi_benda_awal": _param_posisi,
    "cerita_tambah_kurang_awal": _param_dua,
    "ukur_tak_baku_cerita": _param_ukur_cerita,
    "data_selisih_gambar_awal": _param_gambar,
    "pola_bangun_awal": _param_pola,
}
REGISTRI_BARU = {
    "lebih_panjang_berat_awal": lebih_panjang_berat_awal,
    "turus_baca_awal": turus_baca_awal,
    "urut_kejadian_waktu_awal": urut_kejadian_waktu_awal,
    "data_terbanyak_awal": data_terbanyak_awal,
    "posisi_benda_awal": posisi_benda_awal,
    "cerita_tambah_kurang_awal": cerita_tambah_kurang_awal,
    "ukur_tak_baku_cerita": ukur_tak_baku_cerita,
    "data_selisih_gambar_awal": data_selisih_gambar_awal,
    "pola_bangun_awal": pola_bangun_awal,
}
# Jenis berkunci kata (PG empat-v1/kategori lewat choice_generation.KATEGORI_BLUEPRINT).
BERKUNCI_KATA = frozenset({"lebih_panjang_berat_awal", "urut_kejadian_waktu_awal", "data_terbanyak_awal",
                           "posisi_benda_awal", "pola_bangun_awal"})
JUDUL_BAGIAN = {
    "W": "Bagian W — Membandingkan dan mengukur",
    "X": "Bagian X — Nama hari",
    "Y": "Bagian Y — Turus, tabel, dan diagram gambar",
    "Z": "Bagian Z — Posisi dan pola bangun",
}
