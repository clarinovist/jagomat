"""Enam jenis soal BARU blueprint cek kelas 3 (level P3; Fase D sisa mockup, disetujui Pemilik 30 Nov 2026).

Daftar jenis dari usulan `docs/plan/2026-11-29-peta-b-kelas-3-5-6.md` (kelas 3): lama_kegiatan_cerita (T3),
data_jumlah_selisih_p3 (T3), pecahan_bandingkan_cerita (T4), ukur_campuran_cerita (T4), data_agar_sama_banyak (T4),
keliling_sisi_hilang (T4). Batas bilangan kelas 3 = 1.000 (keputusan Pemilik P5): kunci dan semua pengecoh <= 1.000.
PG 4 opsi: tiap jenis punya tiga malrule B/K/H yang selalu berbeda nilai dari kunci dan satu sama lain (sampler
menolak parameter yang membuat dua jawaban sama). Malrule adalah HIPOTESIS kesalahan umum, bukan diagnosis pasti.
Didaftarkan ke topik `cek-blueprint` oleh `topic_cek_blueprint` (palang hanya_manual dan OSN_CEK_BLUEPRINT sama).
"""
from __future__ import annotations

import random
from fractions import Fraction

from templates import Malrule, Soal, saring_malrule

BATAS_UNDI = 200
BATAS_BILANGAN_P3 = 1_000
NAMA = ("Rina", "Bayu", "Lala", "Doni", "Mira", "Fajar", "Wulan", "Gilang")


def _jam(menit: int) -> str:
    return f"{menit // 60:02d}.{menit % 60:02d}"


def _durasi(menit: int) -> str:
    jam, sisa = divmod(menit, 60)
    if not jam:
        return f"{sisa} menit"
    return f"{jam} jam" if not sisa else f"{jam} jam {sisa} menit"


# --- lama_kegiatan_cerita (tingkat 3) ------------------------------------------

KEGIATAN = ("belajar", "bermain bola", "membaca buku", "latihan menari", "membantu ibu memasak")


def _jawaban_lama(mulai: int, selesai: int) -> dict:
    """Jawaban dalam MENIT (angka): PG mengenali angka, bukan "2 jam 85 menit"."""
    sh, sm = divmod(mulai, 60)
    eh, em = divmod(selesai, 60)
    return {"kunci": selesai - mulai, "jam_saja": 60 * (eh - sh),
            "seratus": (eh * 100 + em) - (sh * 100 + sm), "terbalik": 60 * (eh - sh) + (sm - em)}


def lama_kegiatan_cerita(nama: int, kegiatan: int, mulai: int, selesai: int) -> Soal:
    """Lama kegiatan dari jam mulai dan jam selesai (menit jam selesai lebih kecil: perlu meminjam satu jam)."""
    orang, apa = NAMA[nama], KEGIATAN[kegiatan]
    j = _jawaban_lama(mulai, selesai)
    teks = (f"{orang} mulai {apa} pukul {_jam(mulai)} dan selesai pukul {_jam(selesai)}. "
            f"Berapa menit lamanya {orang} {apa}?")
    mal = [
        Malrule("lama_kegiatan.jam_saja", str(j["jam_saja"]), "B", "hanya menghitung selisih angka jamnya, menitnya terlupa"),
        Malrule("lama_kegiatan.seratus_menit", str(j["seratus"]), "K", "mengurangkan seperti bilangan biasa, seolah 1 jam = 100 menit"),
        Malrule("lama_kegiatan.menit_terbalik", str(j["terbalik"]), "H", "mengurangkan menit yang kecil dari yang besar tanpa meminjam satu jam"),
    ]
    jam_bulat = (mulai // 60 + 1) * 60
    awal, tengah, akhir = jam_bulat - mulai, selesai // 60 * 60 - jam_bulat, selesai % 60
    langkah = [f"dari pukul {_jam(mulai)} ke pukul {_jam(jam_bulat)} = {awal} menit"]
    if tengah:
        langkah.append(f"dari pukul {_jam(jam_bulat)} ke pukul {_jam(selesai // 60 * 60)} = {_durasi(tengah)}")
    langkah.append(f"dari pukul {_jam(selesai // 60 * 60)} ke pukul {_jam(selesai)} = {akhir} menit")
    jam_lama, menit_lama = divmod(selesai - mulai, 60)
    pembahasan = (f"Hitung bertahap: {'; '.join(langkah)}. Jumlahnya {_durasi(selesai - mulai)}. "
                  f"1 jam = 60 menit, jadi {jam_lama} × 60 + {menit_lama} = {j['kunci']} menit.")
    kunci = str(j["kunci"])
    return Soal("lama_kegiatan_cerita", {"nama": nama, "kegiatan": kegiatan, "mulai": mulai, "selesai": selesai},
                teks, kunci, saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="I")


def _param_lama(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        mulai = rng.randint(6, 15) * 60 + rng.choice((10, 15, 20, 25, 30, 35, 40, 45, 50, 55))
        lama = rng.choice(range(65, 200, 5))
        selesai = mulai + lama
        if selesai % 60 >= mulai % 60 or lama % 60 == 0:
            continue  # wajib meminjam satu jam dan lama tidak bulat jam
        if len(set(_jawaban_lama(mulai, selesai).values())) == 4:
            return {"nama": rng.randrange(len(NAMA)), "kegiatan": rng.randrange(len(KEGIATAN)),
                    "mulai": mulai, "selesai": selesai}
    raise RuntimeError("parameter lama kegiatan tidak ditemukan")


# --- data_jumlah_selisih_p3 (tingkat 3) -----------------------------------------

DATA_TABEL = (
    ("buah di toko Pak Ali", ("apel", "jeruk", "mangga", "pisang"), "buah"),
    ("hewan peliharaan murid kelas 3", ("kucing", "ikan", "burung", "kelinci"), "murid"),
    ("warna kesukaan anak", ("merah", "biru", "hijau", "kuning"), "anak"),
    ("buku di perpustakaan kelas", ("cerita", "komik", "sains", "kamus"), "buku"),
)


def _baris_tabel(kategori, nilai) -> str:
    return ", ".join(f"{k} {n}" for k, n in zip(kategori, nilai))


def _jawaban_selisih(nilai, i: int, j: int, k: int) -> dict:
    return {"kunci": nilai[i] - nilai[j], "satu_kategori": nilai[i], "dijumlah": nilai[i] + nilai[j],
            "salah_baris": abs(nilai[i] - nilai[k])}


def data_jumlah_selisih_p3(data: int, nilai, i: int, j: int, k: int) -> Soal:
    """Membaca tabel 4 kategori lalu mencari selisih dua kategori."""
    judul, kategori, satuan = DATA_TABEL[data]
    nilai = tuple(nilai)
    jw = _jawaban_selisih(nilai, i, j, k)
    teks = (f"Tabel banyak {judul}: {_baris_tabel(kategori, nilai)}. "
            f"Berapa {satuan} lebih banyak {kategori[i]} daripada {kategori[j]}?")
    mal = [
        Malrule("data_selisih.satu_kategori", str(jw["satu_kategori"]), "B", f"menjawab banyak {kategori[i]} saja"),
        Malrule("data_selisih.dijumlah", str(jw["dijumlah"]), "K", "menjumlahkan, padahal yang ditanya selisihnya"),
        Malrule("data_selisih.salah_baris", str(jw["salah_baris"]), "H", f"membaca baris {kategori[k]}, bukan {kategori[j]}"),
    ]
    pembahasan = (f"Dari tabel: {kategori[i]} {nilai[i]} dan {kategori[j]} {nilai[j]}. "
                  f"Selisihnya {nilai[i]} − {nilai[j]} = {jw['kunci']} {satuan}.")
    return Soal("data_jumlah_selisih_p3", {"data": data, "nilai": list(nilai), "i": i, "j": j, "k": k}, teks,
                str(jw["kunci"]), saring_malrule(str(jw["kunci"]), mal), pembahasan=pembahasan, bagian="J")


def _param_selisih(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        nilai = rng.sample(range(8, 60), 4)
        i, j = rng.sample(range(4), 2)
        if nilai[i] <= nilai[j]:
            i, j = j, i
        k = next(x for x in range(4) if x not in (i, j))
        jw = _jawaban_selisih(nilai, i, j, k)
        if len(set(jw.values())) == 4 and jw["kunci"] >= 3:
            return {"data": rng.randrange(len(DATA_TABEL)), "nilai": nilai, "i": i, "j": j, "k": k}
    raise RuntimeError("parameter selisih data tidak ditemukan")


# --- pecahan_bandingkan_cerita (tingkat 4) --------------------------------------

BENDA_PECAHAN = ("pizza", "kue bolu", "roti", "martabak")


def _jawaban_bandingkan(d: int, a: int, b: int) -> dict:
    return {"kunci": Fraction(b - a, d), "lebih_besar": Fraction(b, d), "dijumlah": Fraction(a + b, d),
            "bagian_sendiri": Fraction(a, d)}


def pecahan_bandingkan_cerita(nama: int, benda: int, d: int, a: int, b: int) -> Soal:
    """Membandingkan dua pecahan berpenyebut sama: berapa bagian lagi agar sama banyak."""
    satu, dua = NAMA[nama], NAMA[(nama + 3) % len(NAMA)]
    apa = BENDA_PECAHAN[benda]
    kunci = f"{b - a}/{d}"
    teks = (f"{satu} makan {a}/{d} {apa}, sedangkan {dua} makan {b}/{d} {apa} yang sama besarnya. "
            f"Berapa bagian lagi yang harus dimakan {satu} agar sama banyak dengan {dua}?")
    mal = [
        Malrule("pecahan_banding.pilih_besar", f"{b}/{d}", "K", "memilih pecahan yang lebih besar, bukan selisihnya"),
        Malrule("pecahan_banding.dijumlah", f"{a + b}/{d}", "K", "menjumlahkan kedua pecahan, padahal yang dicari selisih"),
        Malrule("pecahan_banding.bagian_sendiri", f"{a}/{d}", "B", f"menjawab bagian {satu} sendiri"),
    ]
    pembahasan = (f"Penyebutnya sama ({d}), jadi bandingkan pembilangnya: {b} − {a} = {b - a}. "
                  f"{satu} perlu makan {kunci} {apa} lagi.")
    return Soal("pecahan_bandingkan_cerita", {"nama": nama, "benda": benda, "d": d, "a": a, "b": b}, teks, kunci,
                saring_malrule(kunci, mal), pembahasan=pembahasan, bagian="K")


def _param_bandingkan(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        d = rng.randint(4, 12)
        a = rng.randint(1, d - 2)
        b = rng.randint(a + 1, d - 1)
        if a + b > d:
            continue
        if len(set(_jawaban_bandingkan(d, a, b).values())) == 4:
            return {"nama": rng.randrange(len(NAMA)), "benda": rng.randrange(len(BENDA_PECAHAN)), "d": d, "a": a, "b": b}
    raise RuntimeError("parameter bandingkan pecahan tidak ditemukan")


# --- ukur_campuran_cerita (tingkat 4) -------------------------------------------

BENDA_PANJANG = (("pita", "merah", "biru"), ("tali", "hijau", "kuning"), ("kain", "putih", "cokelat"))


def _jawaban_campuran(m: int, cm: int) -> dict:
    return {"kunci": 100 * m + cm, "tanpa_ubah": m + cm, "sepuluh": 10 * m + cm, "satu_benda": 100 * m}


def ukur_campuran_cerita(benda: int, m: int, cm: int) -> Soal:
    """Menjumlah panjang bersatuan campuran (m dan cm) ke satuan cm."""
    apa, warna1, warna2 = BENDA_PANJANG[benda]
    j = _jawaban_campuran(m, cm)
    teks = (f"Panjang {apa} {warna1} {m} m dan panjang {apa} {warna2} {cm} cm. "
            f"Berapa cm panjang kedua {apa} itu jika disambung?")
    mal = [
        Malrule("ukur_campuran.tanpa_ubah_satuan", str(j["tanpa_ubah"]), "K", "menjumlahkan angkanya tanpa mengubah m ke cm"),
        Malrule("ukur_campuran.sepuluh_cm", str(j["sepuluh"]), "K", "mengira 1 m = 10 cm"),
        Malrule("ukur_campuran.satu_benda", str(j["satu_benda"]), "B", f"hanya mengubah {apa} {warna1} ke cm, lalu berhenti"),
    ]
    pembahasan = (f"1 m = 100 cm, jadi {m} m = {100 * m} cm. Panjang keduanya {100 * m} + {cm} = {j['kunci']} cm.")
    return Soal("ukur_campuran_cerita", {"benda": benda, "m": m, "cm": cm}, teks, str(j["kunci"]),
                saring_malrule(str(j["kunci"]), mal), pembahasan=pembahasan, bagian="L")


def _param_campuran(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        m, cm = rng.randint(1, 8), rng.randint(12, 95)
        j = _jawaban_campuran(m, cm)
        if len(set(j.values())) == 4 and max(j.values()) <= BATAS_BILANGAN_P3:
            return {"benda": rng.randrange(len(BENDA_PANJANG)), "m": m, "cm": cm}
    raise RuntimeError("parameter ukur campuran tidak ditemukan")


# --- data_agar_sama_banyak (tingkat 4) ------------------------------------------

DATA_PIKTOGRAM = (
    ("suara pemilihan ketua kelas", ("Ayu", "Beni", "Citra"), "suara"),
    ("botol plastik yang dikumpulkan", ("kelas 3A", "kelas 3B", "kelas 3C"), "botol"),
    ("buku yang dibaca bulan ini", ("Dito", "Eka", "Fina"), "buku"),
)
LAMBANG = "★"


def _jawaban_sama(skala: int, ikon, i: int, j: int, k: int) -> dict:
    return {"kunci": skala * (ikon[i] - ikon[j]), "lupa_skala": ikon[i] - ikon[j],
            "dijumlah": skala * (ikon[i] + ikon[j]), "salah_baris": skala * abs(ikon[i] - ikon[k])}


def data_agar_sama_banyak(data: int, skala: int, ikon, i: int, j: int, k: int) -> Soal:
    """Piktogram berskala: berapa lagi agar satu kategori sama banyak dengan kategori lain."""
    judul, kategori, satuan = DATA_PIKTOGRAM[data]
    ikon = tuple(ikon)
    jw = _jawaban_sama(skala, ikon, i, j, k)
    baris = "; ".join(f"{nama}: {LAMBANG * n}" for nama, n in zip(kategori, ikon))
    teks = (f"Piktogram {judul} (setiap {LAMBANG} berarti {skala} {satuan}). {baris}. "
            f"Berapa {satuan} lagi yang dibutuhkan {kategori[j]} agar sama banyak dengan {kategori[i]}?")
    mal = [
        Malrule("data_sama.lupa_skala", str(jw["lupa_skala"]), "K", f"menghitung selisih lambang tanpa mengalikan {skala}"),
        Malrule("data_sama.dijumlah", str(jw["dijumlah"]), "K", "menjumlahkan kedua kategori, padahal yang dicari selisih"),
        Malrule("data_sama.salah_baris", str(jw["salah_baris"]), "H", f"membaca baris {kategori[k]}, bukan {kategori[j]}"),
    ]
    pembahasan = (f"{kategori[i]} punya {ikon[i]} × {skala} = {skala * ikon[i]} {satuan} dan {kategori[j]} punya "
                  f"{ikon[j]} × {skala} = {skala * ikon[j]} {satuan}. Selisihnya {skala * ikon[i]} − {skala * ikon[j]} = "
                  f"{jw['kunci']} {satuan}.")
    return Soal("data_agar_sama_banyak", {"data": data, "skala": skala, "ikon": list(ikon), "i": i, "j": j, "k": k},
                teks, str(jw["kunci"]), saring_malrule(str(jw["kunci"]), mal), pembahasan=pembahasan, bagian="M")


def _param_sama(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        skala = rng.choice((2, 5))
        ikon = rng.sample(range(2, 10), 3)
        i, j = rng.sample(range(3), 2)
        if ikon[i] <= ikon[j]:
            i, j = j, i
        k = next(x for x in range(3) if x not in (i, j))
        jw = _jawaban_sama(skala, ikon, i, j, k)
        if len(set(jw.values())) == 4 and min(jw.values()) > 0:
            return {"data": rng.randrange(len(DATA_PIKTOGRAM)), "skala": skala, "ikon": ikon, "i": i, "j": j, "k": k}
    raise RuntimeError("parameter piktogram sama banyak tidak ditemukan")


# --- keliling_sisi_hilang (tingkat 4) -------------------------------------------

BENDA_KELILING = ("bingkai foto", "papan nama", "kartu ucapan", "taplak meja kecil")


def _jawaban_sisi(p: int, l: int) -> dict:
    keliling = 2 * (p + l)
    return {"kunci": l, "kurang_panjang": keliling - p, "bagi_dua": keliling // 2, "lupa_bagi": keliling - 2 * p}


def keliling_sisi_hilang(benda: int, p: int, l: int) -> Soal:
    """Dari keliling dan panjang persegi panjang, cari lebarnya (tanpa luas, sesuai kelas 3)."""
    apa = BENDA_KELILING[benda]
    keliling = 2 * (p + l)
    j = _jawaban_sisi(p, l)
    teks = (f"Keliling sebuah {apa} berbentuk persegi panjang adalah {keliling} cm. Panjangnya {p} cm. "
            f"Berapa cm lebarnya?")
    mal = [
        Malrule("sisi_hilang.kurang_panjang", str(j["kurang_panjang"]), "H", "mengurangkan panjang dari keliling saja"),
        Malrule("sisi_hilang.bagi_dua", str(j["bagi_dua"]), "H", "membagi keliling dengan 2 tanpa mengurangkan panjang"),
        Malrule("sisi_hilang.lupa_bagi", str(j["lupa_bagi"]), "K", "mengurangkan dua panjang dari keliling, lalu lupa membagi 2"),
    ]
    pembahasan = (f"Keliling = 2 × (panjang + lebar), jadi panjang + lebar = {keliling} ÷ 2 = {p + l} cm. "
                  f"Lebar = {p + l} − {p} = {l} cm.")
    return Soal("keliling_sisi_hilang", {"benda": benda, "p": p, "l": l}, teks, str(l),
                saring_malrule(str(l), mal), pembahasan=pembahasan, bagian="N")


def _param_sisi(rng: random.Random) -> dict:
    for _ in range(BATAS_UNDI):
        p = rng.randint(6, 25)
        l = rng.randint(2, p - 1)
        if len(set(_jawaban_sisi(p, l).values())) == 4:
            return {"benda": rng.randrange(len(BENDA_KELILING)), "p": p, "l": l}
    raise RuntimeError("parameter sisi hilang tidak ditemukan")


SAMPLER_BARU = {
    "lama_kegiatan_cerita": _param_lama,
    "data_jumlah_selisih_p3": _param_selisih,
    "pecahan_bandingkan_cerita": _param_bandingkan,
    "ukur_campuran_cerita": _param_campuran,
    "data_agar_sama_banyak": _param_sama,
    "keliling_sisi_hilang": _param_sisi,
}
REGISTRI_BARU = {
    "lama_kegiatan_cerita": lama_kegiatan_cerita,
    "data_jumlah_selisih_p3": data_jumlah_selisih_p3,
    "pecahan_bandingkan_cerita": pecahan_bandingkan_cerita,
    "ukur_campuran_cerita": ukur_campuran_cerita,
    "data_agar_sama_banyak": data_agar_sama_banyak,
    "keliling_sisi_hilang": keliling_sisi_hilang,
}
JUDUL_BAGIAN = {
    "I": "Bagian I — Lama kegiatan",
    "J": "Bagian J — Membaca tabel dan selisih",
    "K": "Bagian K — Membandingkan pecahan",
    "L": "Bagian L — Satuan panjang campuran",
    "M": "Bagian M — Piktogram berskala",
    "N": "Bagian N — Sisi yang hilang",
}
