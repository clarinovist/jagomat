"""Template SASMO jenis baru (id sasmo_p<kelas>_<nama>): tanda operasi yang hilang, persen dalam cerita, campuran.

tanda_hilang untuk kelas 2-6 (kelas 2 hanya + dan −), persen_cerita dan campuran untuk kelas 5-6. Verifikator mencoba semua
pasangan tanda atau mencari bilangan yang memenuhi syarat dengan penelusuran menyeluruh dan hitungan pecahan eksak, bukan
rumus yang dipakai pembangun.
"""
from __future__ import annotations

from fractions import Fraction
from math import gcd
from typing import Dict, List, Mapping, Sequence, Tuple

import contest_core as C
import contest_sasmo_dasar as D
from contest_templates_sasmo_p2 import _pengecoh_angka, _tunggal

KELAS_TANDA = (2, 3, 4, 5, 6)
KELAS_PERSEN = (5, 6)
_MIN_PERCOBAAN_PENGECOH = 4


# --- tanda_hilang: dua kotak tanda operasi pada kalimat matematika (PG, aritmetika) ----------------------------------

_TANDA = {2: ("+", "−"), 3: ("+", "−", "×"), 4: ("+", "−", "×"), 5: ("+", "−", "×"), 6: ("+", "−", "×")}
_ANGKA_TANDA = {2: (2, 12), 3: (2, 15), 4: (2, 20), 5: (3, 30), 6: (3, 40)}
TINGKAT_TANDA = {2: 1, 3: 1, 4: 2, 5: 2, 6: 3}
_TIDAK_ADA = "Tidak ada yang benar"


def _evaluasi(angka: Sequence[int], tanda: Sequence[str]) -> int:
    """Hasil a t1 b t2 c dengan perkalian lebih dulu (penguraian token, bukan rumus per kasus)."""
    nilai, sisa_tanda = [angka[0]], []
    for operator, n in zip(tanda, angka[1:]):
        if operator == "×":
            nilai[-1] *= n
        else:
            sisa_tanda.append(operator)
            nilai.append(n)
    hasil = nilai[0]
    for operator, n in zip(sisa_tanda, nilai[1:]):
        hasil = hasil + n if operator == "+" else hasil - n
    return hasil


def _dari_kiri(angka: Sequence[int], tanda: Sequence[str]) -> int:
    hasil = angka[0]
    for operator, n in zip(tanda, angka[1:]):
        hasil = hasil + n if operator == "+" else hasil - n if operator == "−" else hasil * n
    return hasil


def _semua_pasangan(kelas: int) -> List[Tuple[str, str]]:
    return [(a, b) for a in _TANDA[kelas] for b in _TANDA[kelas]]


def _teks_hasil(n: int) -> str:
    return str(n).replace("-", "−")


def _label_tanda(pasangan: Sequence[str]) -> str:
    return f"{pasangan[0]} lalu {pasangan[1]}"


def _sampler_tanda(rng, kelas: int) -> Dict:
    rendah, tinggi = _ANGKA_TANDA[kelas]
    angka = [rng.randint(rendah, tinggi) for _ in range(3)]
    tanda = [rng.choice(_TANDA[kelas]) for _ in range(2)]
    hasil = _evaluasi(angka, tanda)
    if hasil < 0 or len(set(angka)) < 2 or sum(1 for t in _semua_pasangan(kelas) if _evaluasi(angka, t) == hasil) != 1:
        raise C.ParameterTidakSah("pasangan tanda tidak tunggal atau hasil tidak wajar")
    if kelas >= 3 and "×" not in tanda and rng.random() < 0.5:
        raise C.ParameterTidakSah("perbanyak soal yang memakai perkalian")
    return {"kelas": kelas, "angka": angka, "tanda": tanda, "hasil": hasil}


def _verifikator_tanda(p: Mapping) -> str:
    """Coba semua pasangan tanda; tepat satu yang membuat kalimat benar."""
    cocok = [t for t in _semua_pasangan(p["kelas"]) if _evaluasi(p["angka"], t) == p["hasil"]]
    return _label_tanda(_tunggal(cocok))


def _bangun_tanda(p: Mapping) -> C.SoalLomba:
    kelas, angka, tanda, hasil = p["kelas"], p["angka"], p["tanda"], p["hasil"]
    kunci = _label_tanda(tanda)
    pasangan = _semua_pasangan(kelas)
    salah = [t for t in pasangan if list(t) != list(tanda)]
    terbalik = [tanda[1], tanda[0]]

    def urutan(t: Sequence[str]) -> Tuple[int, int]:
        khas = 0 if list(t) == terbalik else 1 if _dari_kiri(angka, t) == hasil else 2
        return khas, abs(_evaluasi(angka, t) - hasil)

    kandidat = []
    for t in sorted(salah, key=urutan):
        if list(t) == terbalik:
            alasan = "menukar urutan kedua tanda"
        elif _dari_kiri(angka, t) == hasil:
            alasan = "menghitung dari kiri ke kanan tanpa mendahulukan perkalian"
        else:
            alasan = f"hasilnya {_teks_hasil(_evaluasi(angka, t))}, bukan {hasil}"
        kandidat.append(C.Pengecoh(_label_tanda(t), alasan))
    kandidat.append(C.Pengecoh(_TIDAK_ADA, "mengira tidak ada pasangan tanda yang cocok"))
    daftar = " atau ".join(f"{t}" for t in _TANDA[kelas]) if kelas == 2 else "+, −, atau ×"
    kalimat = f"{angka[0]} □ {angka[1]} □ {angka[2]} = {hasil}"
    teks = (f"Dua kotak pada kalimat matematika berikut diisi tanda {daftar} agar kalimatnya benar: {kalimat}. "
            + ("Perkalian dikerjakan lebih dulu daripada penjumlahan dan pengurangan. " if kelas >= 3 else "")
            + "Tanda apa yang mengisi kotak pertama dan kotak kedua?")
    hitung = "; ".join(f"{_label_tanda(t)}: {_teks_hasil(_evaluasi(angka, t))}" for t in pasangan)
    langkah = ["Coba tiap pasangan tanda dan hitung hasilnya" + (", dengan perkalian lebih dulu." if kelas >= 3 else "."),
               hitung + ".", f"Hanya {kunci} yang hasilnya {hasil}."]
    return D.soal("tanda_hilang", p, "aritmetika", C.JENIS_PG, TINGKAT_TANDA[kelas], teks, kunci,
                  D.ambil_pengecoh(kunci, kandidat), langkah)


# --- persen_cerita: persen dari bilangan, mencari bilangan, naik/turun, persen beruntun (PG, soal cerita) ---------------

_MODEL_PERSEN = {5: ("dari", "cari_bilangan", "naik", "turun", "berapa_persen"),
                 6: ("dari", "cari_bilangan", "turun", "beruntun", "persen_persen", "selisih", "berapa_persen")}
_PERSEN = (5, 10, 15, 20, 25, 30, 40, 50, 60, 75, 80)
_BARANG = ("tas", "sepatu", "jaket", "topi", "buku gambar", "mainan")
_BILANGAN_PERSEN = {5: (200, 2000), 6: (400, 4000)}
_BILANGAN_KECIL = (20, 400)   # banyak soal pada "berapa persen"
_UANG_RIBU = {5: (20, 400), 6: (40, 800)}   # nominal uang dalam ribu rupiah (Rp20 ribu sampai Rp800 ribu)
_MODEL_UANG = ("cari_bilangan", "naik", "turun", "beruntun")
_KELIPATAN_BILANGAN = 20   # bilangan kelipatan 20 dan persen kelipatan 5 menjaga hasil persen tetap bulat
TINGKAT_PERSEN = {5: 2, 6: 3}


def _ribu(n: int) -> str:
    return f"Rp{n} ribu"


def _bulat(pecahan: Fraction) -> int:
    if pecahan.denominator != 1:
        raise C.ParameterTidakSah("hasil persen bukan bilangan bulat")
    return int(pecahan)


def _persen_dari(n: int, r: int) -> int:
    return _bulat(Fraction(n * r, 100))


def _sampler_persen(rng, kelas: int) -> Dict:
    rendah, tinggi = _BILANGAN_PERSEN[kelas]
    model = rng.choice(_MODEL_PERSEN[kelas])
    n = rng.randrange(rendah, tinggi + 1, _KELIPATAN_BILANGAN)
    if model in _MODEL_UANG:
        n = rng.randrange(_UANG_RIBU[kelas][0], _UANG_RIBU[kelas][1] + 1, _KELIPATAN_BILANGAN)
    elif model == "berapa_persen":
        n = rng.randrange(_BILANGAN_KECIL[0], _BILANGAN_KECIL[1] + 1, _KELIPATAN_BILANGAN)
    r, s = rng.choice(_PERSEN), rng.choice(_PERSEN)
    p = {"kelas": kelas, "model": model, "nama": [rng.randrange(len(C.NAMA_ANAK)), rng.randrange(len(C.NAMA_ANAK))],
         "barang": rng.randrange(len(_BARANG))}
    if p["nama"][0] == p["nama"][1]:
        raise C.ParameterTidakSah("nama kembar")
    if model == "cari_bilangan":
        p.update(r=r, x=_persen_dari(n, r))
    elif model == "berapa_persen":
        p.update(n=n, x=_persen_dari(n, r))
    elif model == "selisih":
        n2 = rng.randrange(rendah, tinggi + 1, _KELIPATAN_BILANGAN)
        p.update(n=n, r=r, n2=n2, s=s)
        _persen_dari(n, r), _persen_dari(n2, s)
        if _jawab_persen(p) == 0:
            raise C.ParameterTidakSah("selisih nol")
    else:
        p.update(n=n, r=r, s=s)
    return _periksa_persen(p)


def _jawab_persen(p: Mapping) -> int:
    """Jawaban lewat pecahan eksak; bilangan harus bulat di tiap langkah."""
    model = p["model"]
    if model == "dari":
        return _persen_dari(p["n"], p["r"])
    if model == "naik":
        return _persen_dari(p["n"], 100 + p["r"])
    if model == "turun":
        return _persen_dari(p["n"], 100 - p["r"])
    if model == "beruntun":
        return _persen_dari(_persen_dari(p["n"], 100 + p["r"]), 100 - p["s"])
    if model == "persen_persen":
        return _persen_dari(_persen_dari(p["n"], p["s"]), p["r"])
    if model == "selisih":
        return abs(_persen_dari(p["n"], p["r"]) - _persen_dari(p["n2"], p["s"]))
    if model == "cari_bilangan":
        return _bulat(Fraction(p["x"] * 100, p["r"]))
    return _bulat(Fraction(p["x"] * 100, p["n"]))


def _periksa_persen(p: Dict) -> Dict:
    kunci = _jawab_persen(p)   # ParameterTidakSah bila ada langkah yang tidak bulat
    if not 2 <= kunci <= D.BATAS_ISIAN:
        raise C.ParameterTidakSah("jawaban di luar rentang wajar")
    return p


def _verifikator_persen(p: Mapping) -> str:
    model = p["model"]
    if model == "cari_bilangan":
        return str(_tunggal([n for n in range(1, D.BATAS_ISIAN + 1) if Fraction(n * p["r"], 100) == p["x"]]))
    if model == "berapa_persen":
        return str(_tunggal([r for r in range(1, 101) if Fraction(p["n"] * r, 100) == p["x"]]))
    return str(_jawab_persen(p))


def _teks_persen(p: Mapping) -> str:
    model, nama, barang = p["model"], [C.NAMA_ANAK[i] for i in p["nama"]], _BARANG[p["barang"]]
    n, r, s = p.get("n"), p.get("r"), p.get("s")
    if model == "dari":
        return (f"Sebuah sekolah memiliki {n} siswa. Sebanyak {r}% di antaranya mengikuti kegiatan pramuka. "
                f"Berapa siswa yang mengikuti pramuka?")
    if model == "cari_bilangan":
        return f"{r}% dari uang tabungan {nama[0]} adalah {_ribu(p['x'])}. Berapa ribu rupiah seluruh tabungan {nama[0]}?"
    if model == "naik":
        return f"Harga sebuah {barang} {_ribu(n)}. Karena bahan naik, harganya dinaikkan {r}%. Berapa ribu rupiah harga {barang} sekarang?"
    if model == "turun":
        return (f"Harga sebuah {barang} {_ribu(n)}. Toko memberi potongan harga {r}%. "
                f"Berapa ribu rupiah yang harus dibayar {nama[0]} untuk sebuah {barang}?")
    if model == "berapa_persen":
        return f"{nama[0]} mengerjakan {n} soal dan {p['x']} soal di antaranya benar. Berapa persen soal yang dijawab benar?"
    if model == "beruntun":
        return (f"Harga sebuah {barang} {_ribu(n)}. Harga itu naik {r}%, lalu turun {s}% dari harga yang sudah naik. "
                f"Berapa ribu rupiah harga {barang} sekarang?")
    if model == "persen_persen":
        return (f"Sebuah kebun memiliki {n} pohon. Sebanyak {s}% di antaranya pohon mangga, dan {r}% dari pohon mangga itu "
                f"sudah berbuah. Berapa pohon mangga yang sudah berbuah?")
    return (f"{nama[0]} membaca {r}% dari {n} halaman buku, sedangkan {nama[1]} membaca {s}% dari {p['n2']} halaman buku lain. "
            f"Berapa selisih banyak halaman yang mereka baca?")


def _langkah_persen(p: Mapping, kunci: int) -> List[str]:
    model, n, r, s = p["model"], p.get("n"), p.get("r"), p.get("s")
    if model == "dari":
        return [f"{r}% dari {n} = {r} × {n} : 100 = {kunci}."]
    if model == "cari_bilangan":
        return [f"{r}% dari bilangan itu = {p['x']}, jadi 100% = {p['x']} × 100 : {r}.", f"{p['x']} × 100 : {r} = {p['x'] * 100} : {r} = {kunci}."]
    if model in ("naik", "turun"):
        persen = 100 + r if model == "naik" else 100 - r
        arah = "naik" if model == "naik" else "turun"
        return [f"Harga {arah} {r}%, jadi harga baru = {persen}% dari {n}.", f"{persen}% × {n} = {kunci}."]
    if model == "berapa_persen":
        return [f"Bagian yang benar {p['x']} dari {n}.", f"Persennya = {p['x']} : {n} × 100% = {kunci}%."]
    if model == "beruntun":
        naik = _persen_dari(n, 100 + r)
        return [f"Naik {r}%: {100 + r}% × {n} = {naik}.", f"Turun {s}% dari {naik}: {100 - s}% × {naik} = {kunci}."]
    if model == "persen_persen":
        mangga = _persen_dari(n, s)
        return [f"Pohon mangga: {s}% × {n} = {mangga}.", f"Yang berbuah: {r}% × {mangga} = {kunci}."]
    a, b = _persen_dari(n, r), _persen_dari(p["n2"], s)
    return [f"Yang dibaca pertama: {r}% × {n} = {a}. Yang dibaca kedua: {s}% × {p['n2']} = {b}.", f"Selisih: {max(a, b)} − {min(a, b)} = {kunci}."]


def _kandidat_persen(p: Mapping, kunci: int) -> List[Tuple[int, str]]:
    model, n, r, s = p["model"], p.get("n"), p.get("r"), p.get("s")
    salah: List[Tuple[int, str]] = []
    if model == "dari":
        salah = [(n - kunci, "menghitung sisanya, bukan bagian yang ditanya"), (n + kunci, "menjumlah, bukan mengambil bagian"),
                 (n // r, "membagi dengan persennya"), (kunci * 10, "salah satu angka nol")]
    elif model == "cari_bilangan":
        salah = [(p["x"] * r // 100, "mengambil persen dari angka yang sudah merupakan bagiannya"), (p["x"] + r, "menjumlah angka dengan persennya"),
                 (p["x"] * (100 + r) // 100, "menambah persen pada angka yang diketahui"), (kunci - p["x"], "menghitung sisanya saja")]
    elif model in ("naik", "turun"):
        salah = [(n + r if model == "naik" else n - r, "menambah atau mengurangi angka dengan persennya"),
                 (_persen_dari(n, 100 - r if model == "naik" else 100 + r), "menaikkan, padahal harus menurunkan" if model == "turun"
                  else "menurunkan, padahal harus menaikkan"),
                 (_persen_dari(n, r), "hanya menghitung besar perubahannya")]
    elif model == "berapa_persen":
        salah = [(p["x"], "menjawab banyak soal yang benar"), (100 - kunci, "menghitung persen soal yang salah"), (kunci + 5, "salah hitung"),
                 (kunci - 5, "salah hitung")]
    elif model == "beruntun":
        salah = [(n, "mengira naik dan turun saling meniadakan"), (_persen_dari(n, 100 + r), "lupa langkah penurunan"),
                 (_persen_dari(n, 100 + r - s) if (n * (100 + r - s)) % 100 == 0 else n + 1, "mengurangkan persen naik dengan persen turun")]
    elif model == "persen_persen":
        salah = [(_persen_dari(n, r), "hanya memakai persen kedua"), (_persen_dari(n, s), "hanya memakai persen pertama"),
                 (_persen_dari(n, r + s) if (n * (r + s)) % 100 == 0 else n // 2, "menjumlah kedua persen")]
    else:
        a, b = _persen_dari(n, r), _persen_dari(p["n2"], s)
        salah = [(a + b, "menjumlah, bukan mencari selisih"), (abs(r - s), "mengurangkan persennya saja"), (abs(n - p["n2"]), "mengurangkan banyak halaman saja")]
    return salah + [(kunci + 1, "salah hitung satu"), (kunci - 1, "salah hitung satu"), (kunci + 10, "salah pada puluhan"), (kunci - 10, "salah pada puluhan")]


def _bangun_persen(p: Mapping) -> C.SoalLomba:
    kunci = _jawab_persen(p)
    return D.soal("persen_cerita", p, "soal_cerita", C.JENIS_PG, TINGKAT_PERSEN[p["kelas"]], _teks_persen(p), str(kunci),
                  _pengecoh_angka(kunci, _kandidat_persen(p, kunci)), _langkah_persen(p, kunci))


# --- campuran: mencampur dua larutan atau dua harga (isian, soal cerita) ---------------------------------------------

_MODEL_CAMPURAN = {5: ("harga", "kadar"), 6: ("harga", "kadar", "bagian", "tambah_air")}
_NILAI_CAMPURAN = {"harga": (6, 40), "kadar": (5, 90)}
_PENGALI_BAGIAN = (1, 2, 3, 4)
_BARANG_CAMPURAN = ("beras", "kopi", "gula", "teh", "kacang")
_CAIRAN = ("larutan garam", "sirup", "cairan pembersih", "larutan gula")
TINGKAT_CAMPURAN = {5: 3, 6: 3}


def _sampler_campuran(rng, kelas: int) -> Dict:
    model = rng.choice(_MODEL_CAMPURAN[kelas])
    p = {"kelas": kelas, "model": model, "nama": rng.randrange(len(C.NAMA_ANAK)), "jenis": rng.randrange(5)}
    if model == "tambah_air":
        r, awal = rng.sample(range(5, 60, 5), 2)
        if awal <= r:
            raise C.ParameterTidakSah("kadar awal harus lebih besar dari kadar akhir")
        volume = rng.randrange(1, 9) * r // gcd(r, awal - r)
        p.update(v=volume, p=awal, r=r)
        return _periksa_campuran(p)
    rendah, tinggi = _NILAI_CAMPURAN["harga" if model == "harga" else "kadar"]
    x, y = sorted(rng.sample(range(rendah, tinggi + 1), 2))
    h = rng.randint(x + 1, y - 1) if y - x >= 2 else 0
    if not h:
        raise C.ParameterTidakSah("tidak ada nilai di antara")
    g = gcd(y - h, h - x)
    kali = rng.choice(_PENGALI_BAGIAN)
    a, b = kali * (y - h) // g, kali * (h - x) // g
    p.update(x=x, y=y, a=a, b=b)
    if model == "bagian":
        p["r"] = h
        del p["b"]
    return _periksa_campuran(p)


def _periksa_campuran(p: Dict) -> Dict:
    kunci = int(_verifikator_campuran(p))
    if not 2 <= kunci <= D.BATAS_ISIAN or p.get("a", 1) + p.get("b", 1) > 400:
        raise C.ParameterTidakSah("jawaban atau banyak bagian di luar rentang wajar")
    return p


def _verifikator_campuran(p: Mapping) -> str:
    """Cari bilangan yang membuat campuran tepat (hitungan pecahan eksak, mencoba semua bilangan 0..9999)."""
    model = p["model"]
    if model == "harga" or model == "kadar":
        total = p["a"] * p["x"] + p["b"] * p["y"]
        banyak = p["a"] + p["b"]
        return str(_tunggal([h for h in range(D.BATAS_ISIAN + 1) if Fraction(total, banyak) == h]))
    if model == "bagian":
        return str(_tunggal([b for b in range(1, D.BATAS_ISIAN + 1)
                             if Fraction(p["a"] * p["x"] + b * p["y"], p["a"] + b) == p["r"]]))
    return str(_tunggal([w for w in range(1, D.BATAS_ISIAN + 1) if Fraction(p["v"] * p["p"], p["v"] + w) == p["r"]]))


def _teks_campuran(p: Mapping) -> str:
    model, nama = p["model"], D.nama_anak(p)
    barang, cairan = _BARANG_CAMPURAN[p["jenis"]], _CAIRAN[p["jenis"] % len(_CAIRAN)]
    if model == "harga":
        return (f"{nama} mencampur {p['a']} kg {barang} seharga Rp{p['x']}.000 per kg dengan {p['b']} kg {barang} seharga "
                f"Rp{p['y']}.000 per kg. Berapa ribu rupiah harga campuran per kilogram, agar tidak untung dan tidak rugi?")
    if model == "kadar":
        return (f"{nama} mencampur {p['a']} liter {cairan} berkadar {p['x']}% dengan {p['b']} liter {cairan} berkadar {p['y']}%. "
                f"Berapa persen kadar {cairan} campuran itu?")
    if model == "bagian":
        return (f"{nama} memiliki {p['a']} liter {cairan} berkadar {p['x']}%. Ia ingin mendapat kadar {p['r']}% dengan menambahkan "
                f"{cairan} berkadar {p['y']}%. Berapa liter {cairan} berkadar {p['y']}% yang harus ditambahkan?")
    return (f"{nama} memiliki {p['v']} liter {cairan} berkadar {p['p']}%. Ke dalamnya ditambahkan air biasa sampai kadarnya "
            f"menjadi {p['r']}%. Berapa liter air yang ditambahkan?")


def _langkah_campuran(p: Mapping, kunci: int) -> List[str]:
    model = p["model"]
    if model in ("harga", "kadar"):
        total, banyak = p["a"] * p["x"] + p["b"] * p["y"], p["a"] + p["b"]
        kata, satuan = ("Harga", "kg") if model == "harga" else ("Jumlah zat murni (kadar × liter)", "liter")
        return [f"{kata} seluruhnya: {p['a']} × {p['x']} + {p['b']} × {p['y']} = {total}.", f"Banyaknya campuran: {p['a']} + {p['b']} = {banyak} {satuan}.",
                f"Rata-rata: {total} : {banyak} = {kunci}."]
    if model == "bagian":
        return [f"Selisih kadar akhir dengan kadar awal: {p['r']} − {p['x']} = {p['r'] - p['x']}; dengan kadar tambahan: {p['y']} − {p['r']} = {p['y'] - p['r']}.",
                f"Perbandingan banyak larutan awal : tambahan = {p['y'] - p['r']} : {p['r'] - p['x']}.",
                f"{p['a']} liter bersesuaian dengan {p['y'] - p['r']} bagian, jadi tambahannya {p['a']} × {p['r'] - p['x']} : {p['y'] - p['r']} = {kunci} liter."]
    zat = p["v"] * p["p"]
    akhir = zat // p["r"]
    return [f"Banyak zat murni tidak berubah: {p['v']} × {p['p']}% = {zat} (dalam satuan persen-liter).",
            f"Setelah diberi air, kadarnya {p['r']}%, jadi volume akhir = {zat} : {p['r']} = {akhir} liter.", f"Air yang ditambahkan = {akhir} − {p['v']} = {kunci} liter."]


def _bangun_campuran(p: Mapping) -> C.SoalLomba:
    model = p["model"]
    if model in ("harga", "kadar"):
        kunci = (p["a"] * p["x"] + p["b"] * p["y"]) // (p["a"] + p["b"])
    elif model == "bagian":
        kunci = p["a"] * (p["r"] - p["x"]) // (p["y"] - p["r"])
    else:
        kunci = p["v"] * p["p"] // p["r"] - p["v"]
    return D.soal("campuran", p, "soal_cerita", C.JENIS_ISIAN, TINGKAT_CAMPURAN[p["kelas"]], _teks_campuran(p), str(kunci), (),
                  _langkah_campuran(p, kunci))


KELUARGA = (
    D.Keluarga("tanda_hilang", "aritmetika", C.JENIS_PG, TINGKAT_TANDA, KELAS_TANDA, _sampler_tanda, _bangun_tanda, _verifikator_tanda),
    D.Keluarga("persen_cerita", "soal_cerita", C.JENIS_PG, TINGKAT_PERSEN, KELAS_PERSEN, _sampler_persen, _bangun_persen, _verifikator_persen),
    D.Keluarga("campuran", "soal_cerita", C.JENIS_ISIAN, TINGKAT_CAMPURAN, KELAS_PERSEN, _sampler_campuran, _bangun_campuran,
               _verifikator_campuran),
)
