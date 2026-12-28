"""Teks pembahasan langkah demi langkah yang memakai angka soalnya sendiri.

Fungsi murni: hanya menerima parameter soal dan mengembalikan teks yang berakhir di jawabannya. Tidak menentukan kunci,
opsi, atau malrule; itu tetap di pembuat soalnya. Tanda hitung: `×`, `:`, `+`, `−`.
"""
from __future__ import annotations

from itertools import permutations
from math import factorial
from typing import Sequence


def _kali_beruntun(awal: int, banyak: int) -> tuple:
    """("5 × 4 × 3", 60) untuk awal=5, banyak=3."""
    faktor = [awal - i for i in range(banyak)]
    hasil = 1
    for f in faktor:
        hasil *= f
    return " × ".join(str(f) for f in faktor), hasil


def _susunan(n: int) -> str:
    """"3 × 2 × 1 = 6", atau "1" bila hanya satu benda."""
    ruas, hasil = _kali_beruntun(n, n)
    return ruas if n == 1 else f"{ruas} = {hasil}"


# ── Kombinatorik ────────────────────────────────────────────────────────


def aturan_tambah(m: int, n: int) -> str:
    return (f"Langkah: yang dipilih hanya SATU, dari kelompok pertama ATAU kelompok kedua, jadi banyak pilihannya "
            f"dijumlahkan: {m} + {n} = {m + n}.")


def aturan_kali(m: int, n: int) -> str:
    return (f"Langkah: tiap pilihan pertama bisa dipasangkan dengan semua pilihan kedua. Ada {m} pilihan pertama dan "
            f"masing-masing punya {n} pasangan, jadi dikalikan: {m} × {n} = {m * n}.")


def inklusi_eksklusi_2(a: int, b: int, c: int) -> str:
    return (f"Langkah: jumlahkan dulu kedua kelompok: {a} + {b} = {a + b}. Yang suka keduanya ada {c} dan terhitung "
            f"dua kali, jadi kurangi satu kali: {a + b} − {c} = {a + b - c}.")


def susun_bilangan_genap(angka: Sequence[int]) -> str:
    genap = [d for d in angka if d % 2 == 0]
    sisa = len(angka) - 1
    cara = factorial(sisa)
    return (f"Langkah: bilangan genap berakhir dengan angka genap. Angka terakhirnya bisa "
            f"{', '.join(str(d) for d in genap)}, jadi ada {len(genap)} pilihan. Banyak susunan {sisa} angka sisanya: "
            f"{_susunan(sisa)}. Kalikan: {len(genap)} × {cara} = {len(genap) * cara}.")


def susun_bilangan_lebih_dari(angka: Sequence[int], batas: int) -> str:
    def lolos(depan: int) -> int:
        return sum(1 for u in permutations(angka)
                   if u[0] == depan and int("".join(str(d) for d in u)) > batas)

    per_depan = [(d, lolos(d)) for d in sorted(angka) if d != 0]
    rincian = "; ".join(f"depan {d} ada {banyak}" for d, banyak in per_depan)
    isi = [str(banyak) for _, banyak in per_depan]
    return (f"Langkah: kelompokkan menurut angka paling depan, lalu hitung yang lebih besar dari {batas}: {rincian}. "
            f"Jumlahkan: {' + '.join(isi)} = {sum(b for _, b in per_depan)}.")


def permutasi_urutan(n: int, r: int) -> str:
    ruas, hasil = _kali_beruntun(n, r)
    return (f"Langkah: URUTAN penting. Posisi pertama punya {n} pilihan, dan tiap posisi berikutnya berkurang satu "
            f"karena orangnya sudah dipakai. Kalikan untuk {r} posisi: {ruas} = {hasil}.")


def permutasi_blok(n: int, k: int) -> str:
    unit = n - k + 1
    return (f"Langkah: {k} buku yang harus berdampingan diikat menjadi SATU blok, jadi yang disusun tinggal {unit}. "
            f"Banyak susunannya: {_susunan(unit)}. Di dalam blok, {k} buku itu masih bisa bertukar tempat: "
            f"{_susunan(k)}. Kalikan: {factorial(unit)} × {factorial(k)} = {factorial(unit) * factorial(k)}.")


def kombinasi_pilih(n: int, r: int) -> str:
    ruas, berurutan = _kali_beruntun(n, r)
    kembar = factorial(r)
    return (f"Langkah: kalau urutan dihitung, banyak caranya: {ruas} = {berurutan}. Tetapi urutan TIDAK penting, dan "
            f"tiap tim terhitung berulang. Banyak urutan dalam satu tim: {_susunan(r)}. "
            f"Bagi: {berurutan} : {kembar} = {berurutan // kembar}.")


# ── Kecepatan dan debit ─────────────────────────────────────────────────


def kecepatan_jarak_waktu(varian: str, s: int, t: int, v: int) -> str:
    if varian == "cari_v":
        return f"Langkah: kecepatan = jarak dibagi waktu, jadi {s} : {t} = {s // t}."
    if varian == "cari_s":
        return f"Langkah: jarak = kecepatan dikali waktu, jadi {v} × {t} = {v * t}."
    return f"Langkah: waktu = jarak dibagi kecepatan, jadi {s} : {v} = {s // v}."


def debit(varian: str, volume: int, waktu: int, d: int) -> str:
    if varian == "cari_debit":
        return f"Langkah: debit = volume dibagi waktu, jadi {volume} : {waktu} = {volume // waktu}."
    if varian == "cari_volume":
        return f"Langkah: volume = debit dikali waktu, jadi {d} × {waktu} = {d * waktu}."
    return f"Langkah: waktu = volume dibagi debit, jadi {volume} : {d} = {volume // d}."


# ── Uang ────────────────────────────────────────────────────────────────


def soal_uang(total: int, k: int, tanya: str) -> str:
    kecil = total // (k + 1)
    awal = (f"Langkah: anggap uang Budi 1 bagian, maka uang Andi {k} bagian. Semuanya: {k} + 1 = {k + 1} bagian. "
            f"Satu bagian: {total} : {k + 1} = {kecil}")
    if tanya == "uang_kecil":
        return f"{awal}. Uang Budi 1 bagian, jadi {kecil}."
    return f"{awal}. Uang Andi {k} bagian: {k} × {kecil} = {k * kecil}."


# ── Geometri ────────────────────────────────────────────────────────────


def arsiran_persegi_lingkaran(r: int) -> str:
    sisi = 2 * r
    lingkaran = 22 * r * r // 7
    return (f"Langkah: luas persegi: {sisi} × {sisi} = {sisi * sisi}. Empat seperempat lingkaran sama dengan satu "
            f"lingkaran penuh, luasnya: 22/7 × {r} × {r} = {lingkaran}. "
            f"Kurangi: {sisi * sisi} − {lingkaran} = {sisi * sisi - lingkaran}.")


def arsiran_jalan_pinggir(luar: int, dalam: int) -> str:
    return (f"Langkah: luas persegi luar: {luar} × {luar} = {luar * luar}. Luas taman di dalamnya: "
            f"{dalam} × {dalam} = {dalam * dalam}. "
            f"Luas jalan: {luar * luar} − {dalam * dalam} = {luar * luar - dalam * dalam}.")


def volume_kubus_balok(varian: str, s: int, p: int, l: int, t: int, volume: int) -> str:
    if varian == "kubus_cari_V":
        return f"Langkah: volume kubus = rusuk × rusuk × rusuk, jadi {s} × {s} × {s} = {s ** 3}."
    if varian == "kubus_cari_s":
        return (f"Langkah: cari bilangan yang dikalikan dirinya sendiri tiga kali hasilnya {volume}. "
                f"{s} × {s} × {s} = {s ** 3}, jadi rusuknya {s}.")
    if varian == "balok_cari_V":
        return f"Langkah: volume balok = panjang × lebar × tinggi, jadi {p} × {l} × {t} = {p * l * t}."
    return (f"Langkah: volume balok = panjang × lebar × tinggi. Lebar kali tinggi: {l} × {t} = {l * t}. "
            f"Panjang: {volume} : {l * t} = {p}.")


_LETAK_CAT = {
    "tiga_sisi": "kubus kecil bercat 3 sisi ada di pojok. Tiap kubus punya 8 pojok: 8 × 1 = 8",
    "dua_sisi": "kubus kecil bercat 2 sisi ada di rusuk, selain pojoknya. Satu rusuk: {n} − 2 = {m}. "
                "Kubus punya 12 rusuk: 12 × {m} = {hasil}",
    "satu_sisi": "kubus kecil bercat 1 sisi ada di tengah tiap permukaan. Satu permukaan: {m} × {m} = {mm}. "
                 "Kubus punya 6 permukaan: 6 × {mm} = {hasil}",
    "nol_sisi": "kubus kecil tanpa cat ada di bagian dalam. Buang satu lapis di tiap sisi: {n} − 2 = {m}. "
                "Isinya: {m} × {m} × {m} = {hasil}",
}


def kubus_dicat(n: int, sisi: str, dasar: int, n_kubus: int = 1, *, beberapa: bool = False) -> str:
    m = n - 2
    satu = "Langkah: " + _LETAK_CAT[sisi].format(n=n, m=m, mm=m * m, hasil=dasar) + "."
    if not beberapa:
        return satu
    return f"{satu} Ada {n_kubus} kubus: {n_kubus} × {dasar} = {n_kubus * dasar}."
