"""Template SASMO khusus kelas 2 (id `sasmo_p2_<nama>`), bagian b: menyusun bilangan, angka hilang, antrean, teka-teki kisi.

Angka kecil, tanpa pecahan, peluang, atau aljabar. Setiap jenis punya verifikator independen dari `bangun`:
enumerasi semua susunan kartu, mencoba semua isi kotak 0..200, simulasi barisan nyata, dan pencarian menyeluruh isi kisi.
"""
from __future__ import annotations

import itertools
from typing import Dict, Iterator, List, Mapping, Optional, Sequence, Tuple

import contest_core as C
import contest_sasmo_dasar as D
import contest_svg_common as G
import contest_svg_geometry as V
import design_tokens as T
from contest_templates_sasmo_p2 import _pengecoh_angka, _tunggal

KELAS_P2 = (2,)
_TINGKAT = {"susun_bilangan": 2, "angka_hilang": 1, "antrean": 2, "teka_kisi": 3}
_MAKS_ANGKA = 100


def _sebut(angka: Sequence[int]) -> str:
    """"7, 4, dan 0" untuk tiga angka atau "7 dan 4" untuk dua."""
    teks = [str(a) for a in angka]
    return teks[0] if len(teks) == 1 else ", ".join(teks[:-1]) + " dan " + teks[-1]


# --- susun_bilangan: tiga kartu angka, susun bilangan terbesar/terkecil/genap/ganjil/selisih (isian, aritmetika) -----

_MODEL_SUSUN = ("terbesar", "terkecil", "genap", "ganjil", "selisih")
_KATA_SUSUN = {"terbesar": "bilangan terbesar yang bisa dibuat", "terkecil": "bilangan terkecil yang bisa dibuat",
               "genap": "bilangan genap terbesar yang bisa dibuat", "ganjil": "bilangan ganjil terbesar yang bisa dibuat",
               "selisih": "selisih antara bilangan terbesar dan bilangan terkecil yang bisa dibuat"}


def _bilangan(angka: Sequence[int]) -> int:
    return int("".join(str(a) for a in angka))


def _terbesar(kartu: Sequence[int], pakai: int) -> int:
    return _bilangan(sorted(kartu, reverse=True)[:pakai])


def _terkecil(kartu: Sequence[int], pakai: int) -> int:
    pilih = sorted(kartu)[:pakai]
    if pilih[0] == 0:   # angka depan tidak boleh 0: tukar dengan angka terkecil berikutnya
        pilih = [pilih[1], pilih[0]] + pilih[2:]
    return _bilangan(pilih)


def _kandidat_paritas(kartu: Sequence[int], pakai: int, genap: bool) -> List[Tuple[int, int]]:
    """(bilangan, angka satuan) terbesar untuk tiap angka satuan yang paritasnya sesuai; angka depan 0 dibuang."""
    hasil = []
    for akhir in kartu:
        if (akhir % 2 == 0) != genap:
            continue
        depan = sorted((d for d in kartu if d != akhir), reverse=True)[:pakai - 1]
        if depan[0] != 0:
            hasil.append((_bilangan(depan + [akhir]), akhir))
    return hasil


def _sampler_susun_bilangan(rng, kelas: int) -> Dict:
    p = {"kelas": kelas, "kartu": rng.sample(range(10), 3), "pakai": rng.choice((2, 3)),
         "model": rng.choice(_MODEL_SUSUN), "nama": rng.randrange(len(C.NAMA_ANAK))}
    if p["model"] in ("genap", "ganjil"):
        genap = p["model"] == "genap"
        if (_terbesar(p["kartu"], p["pakai"]) % 2 == 0) == genap:
            raise C.ParameterTidakSah("syarat paritas tidak mengubah bilangan terbesar")
        if not _kandidat_paritas(p["kartu"], p["pakai"], genap):
            raise C.ParameterTidakSah("tidak ada bilangan dengan paritas itu")
    return p


def _semua_susunan(p: Mapping) -> List[int]:
    return [_bilangan(u) for u in itertools.permutations(p["kartu"], p["pakai"]) if u[0] != 0]


def _verifikator_susun_bilangan(p: Mapping) -> str:
    semua = _semua_susunan(p)
    if p["model"] == "terbesar":
        return str(max(semua))
    if p["model"] == "terkecil":
        return str(min(semua))
    if p["model"] == "selisih":
        return str(max(semua) - min(semua))
    sisa = 0 if p["model"] == "genap" else 1
    return str(max(n for n in semua if n % 2 == sisa))


def _langkah_terbesar(kartu: Sequence[int], pakai: int) -> Tuple[int, List[str]]:
    pilih = sorted(kartu, reverse=True)[:pakai]
    kunci = _terbesar(kartu, pakai)
    awal = "Pakai ketiga kartu" if pakai == 3 else "Pakai dua kartu yang terbesar"
    return kunci, [f"{awal}: {_sebut(pilih)}.", f"Susun dari yang terbesar di depan: {kunci}."]


def _langkah_terkecil(kartu: Sequence[int], pakai: int) -> Tuple[int, List[str]]:
    pilih = sorted(kartu)[:pakai]
    kunci = _terkecil(kartu, pakai)
    awal = "Pakai ketiga kartu" if pakai == 3 else "Pakai dua kartu yang terkecil"
    langkah = [f"{awal}: {_sebut(pilih)}."]
    if pilih[0] == 0:
        langkah.append(f"Angka 0 tidak boleh di depan, jadi angka depan memakai {pilih[1]}: {kunci}.")
    else:
        langkah.append(f"Susun dari yang terkecil di depan: {kunci}.")
    return kunci, langkah


def _langkah_paritas(kartu: Sequence[int], pakai: int, genap: bool) -> Tuple[int, List[str]]:
    sifat = "genap" if genap else "ganjil"
    kandidat = _kandidat_paritas(kartu, pakai, genap)
    kunci = max(n for n, _ in kandidat)
    satuan = [a for a in kartu if (a % 2 == 0) == genap]
    return kunci, [f"Angka satuan harus {sifat}. Kartu {sifat} yang ada: {_sebut(satuan)}.",
                   "Untuk tiap pilihan angka satuan, angka lainnya disusun dari yang terbesar: "
                   + ", ".join(f"{n}" for n, _ in kandidat) + ".",
                   f"Yang terbesar adalah {kunci}."]


def _bangun_susun_bilangan(p: Mapping) -> C.SoalLomba:
    kartu, pakai, model = p["kartu"], p["pakai"], p["model"]
    if model == "terbesar":
        kunci, langkah = _langkah_terbesar(kartu, pakai)
    elif model == "terkecil":
        kunci, langkah = _langkah_terkecil(kartu, pakai)
    elif model == "selisih":
        besar, kecil = _terbesar(kartu, pakai), _terkecil(kartu, pakai)
        kunci = besar - kecil
        nol = " (angka 0 tidak boleh di depan)" if 0 in sorted(kartu)[:pakai] else ""
        langkah = [f"Bilangan terbesar: {besar}.", f"Bilangan terkecil: {kecil}{nol}.",
                   f"Selisih: {besar} − {kecil} = {kunci}."]
    else:
        kunci, langkah = _langkah_paritas(kartu, pakai, model == "genap")
    cara = ("Ketiga kartu disusun berjajar menjadi bilangan tiga angka." if pakai == 3
            else "Ia memakai dua kartu, lalu menyusunnya menjadi bilangan dua angka.")
    teks = (f"{D.nama_anak(p)} punya tiga kartu angka: {_sebut(kartu)}. {cara} Angka paling depan tidak boleh 0. "
            f"Berapakah {_KATA_SUSUN[model]}?")
    return D.soal("susun_bilangan", p, "aritmetika", C.JENIS_ISIAN, _TINGKAT["susun_bilangan"], teks, str(kunci), (),
                  langkah)


# --- angka_hilang: satu kotak kosong pada kalimat matematika (PG, aritmetika) ----------------------------------

_MODEL_HILANG = ("jumlah_dua", "kurang_depan", "kurang_belakang", "tambah_kanan", "jumlah_kiri")
_PERSAMAAN = {"jumlah_dua": "{a} + □ = {b} + {c}", "kurang_depan": "□ − {a} = {b}",
              "kurang_belakang": "{a} − □ = {b} − {c}", "tambah_kanan": "{a} + {b} = □ + {c}",
              "jumlah_kiri": "□ + {a} = {b} − {c}"}


def _sampler_angka_hilang(rng, kelas: int) -> Dict:
    return {"kelas": kelas, "model": rng.choice(_MODEL_HILANG), "a": rng.randint(2, 60), "b": rng.randint(2, 60),
            "c": rng.randint(2, 60)}


def _benar_hilang(model: str, x: int, a: int, b: int, c: int) -> bool:
    """Apakah kotak berisi x membuat kalimat matematika benar (dihitung langsung dari kalimatnya)."""
    if model == "jumlah_dua":
        return a + x == b + c
    if model == "kurang_depan":
        return x - a == b
    if model == "kurang_belakang":
        return a - x == b - c
    if model == "tambah_kanan":
        return a + b == x + c
    return x + a == b - c


def _verifikator_angka_hilang(p: Mapping) -> str:
    cocok = [x for x in range(201) if _benar_hilang(p["model"], x, p["a"], p["b"], p["c"])]
    return str(_tunggal(cocok))


def _isi_kotak(p: Mapping) -> int:
    """Nilai kotak menurut aljabar sederhana tiap bentuk; di luar 1..100 atau bentuk yang tak wajar -> ulang."""
    a, b, c, model = p["a"], p["b"], p["c"], p["model"]
    if model in ("kurang_belakang", "jumlah_kiri") and b <= c:
        raise C.ParameterTidakSah("ruas kanan tidak positif")
    x = {"jumlah_dua": b + c - a, "kurang_depan": a + b, "kurang_belakang": a - b + c,
         "tambah_kanan": a + b - c, "jumlah_kiri": b - c - a}[model]
    if not 1 <= x <= _MAKS_ANGKA or x in (a, b, c):
        raise C.ParameterTidakSah("isi kotak di luar jangkauan")
    return x


def _langkah_hilang(p: Mapping, x: int) -> List[str]:
    a, b, c, model = p["a"], p["b"], p["c"], p["model"]
    if model == "jumlah_dua":
        return [f"Hitung dulu ruas kanan: {b} + {c} = {b + c}.", f"{a} + □ = {b + c}, jadi □ = {b + c} − {a} = {x}.",
                f"Cek: {a} + {x} = {b + c}."]
    if model == "kurang_depan":
        return [f"□ − {a} = {b} artinya kotak dikurangi {a} sisanya {b}.", f"Jadi □ = {b} + {a} = {x}.",
                f"Cek: {x} − {a} = {b}."]
    if model == "kurang_belakang":
        return [f"Hitung dulu ruas kanan: {b} − {c} = {b - c}.", f"{a} − □ = {b - c}, jadi □ = {a} − {b - c} = {x}.",
                f"Cek: {a} − {x} = {b - c}."]
    if model == "tambah_kanan":
        return [f"Hitung dulu ruas kiri: {a} + {b} = {a + b}.", f"□ + {c} = {a + b}, jadi □ = {a + b} − {c} = {x}.",
                f"Cek: {x} + {c} = {a + b}."]
    return [f"Hitung dulu ruas kanan: {b} − {c} = {b - c}.", f"□ + {a} = {b - c}, jadi □ = {b - c} − {a} = {x}.",
            f"Cek: {x} + {a} = {b - c}."]


def _kandidat_hilang(p: Mapping, x: int) -> List[Tuple[int, str]]:
    a, b, c, model = p["a"], p["b"], p["c"], p["model"]
    salah = {"jumlah_dua": [(b + c, "menjawab hasil ruas kanan, lupa mengurangi angka di kiri"),
                            (a + b + c, "menjumlah semua angka"), (abs(b - a), "mengabaikan angka ketiga")],
             "kurang_depan": [(abs(a - b), "mengurangkan, padahal harus menjumlah"), (a, "menjawab angka yang dikurangkan"),
                              (b, "menjawab hasilnya saja")],
             "kurang_belakang": [(b - c, "menjawab hasil ruas kanan"), (a + b - c, "menjumlah, bukan mengurangi"),
                                 (abs(a - b), "mengabaikan angka ketiga")],
             "tambah_kanan": [(a + b, "lupa mengurangi angka di kanan"), (a + b + c, "menambah semua angka"),
                              (abs(a - c), "mengabaikan angka kedua")],
             "jumlah_kiri": [(b - c + a, "menambah, bukan mengurangi"), (b - c, "lupa mengurangi angka di kiri"),
                             (b + c - a, "salah memakai tanda di ruas kanan")]}[model]
    return salah + [(x + 1, "salah hitung satu"), (x - 1, "salah hitung satu"), (x + 10, "salah pada puluhan"),
                    (x - 10, "salah pada puluhan")]


def _bangun_angka_hilang(p: Mapping) -> C.SoalLomba:
    x = _isi_kotak(p)
    kalimat = _PERSAMAAN[p["model"]].format(a=p["a"], b=p["b"], c=p["c"])
    teks = f"Isilah kotak kosong agar kalimat matematika ini benar: {kalimat}. Berapa angka di dalam kotak?"
    pengecoh = _pengecoh_angka(x, _kandidat_hilang(p, x))
    return D.soal("angka_hilang", p, "aritmetika", C.JENIS_PG, _TINGKAT["angka_hilang"], teks, str(x), pengecoh,
                  _langkah_hilang(p, x))


# --- antrean: banyak anak dalam barisan dari urutan depan/belakang (PG, nonrutin) -----------------------------

_MODEL_ANTREAN = ("depan_belakang", "di_depan_di_belakang", "antara_depan", "antara_total")


def _sampler_antrean(rng, kelas: int) -> Dict:
    p = {"kelas": kelas, "model": rng.choice(_MODEL_ANTREAN), "nama": D.nama_berbeda(rng, 2)}
    if p["model"] == "antara_total":
        p.update(n=rng.randint(10, 30), a=rng.randint(2, 12), b=rng.randint(2, 12))
    else:
        p.update(a=rng.randint(2, 12), b=rng.randint(2, 12))
    if p["model"] == "antara_depan":
        p["a"], p["b"] = sorted((p["a"], p["b"]))
        if p["b"] - p["a"] < 2:
            raise C.ParameterTidakSah("tidak ada anak di antara")
    if p["model"] == "antara_total" and p["n"] - p["a"] - p["b"] < 1:
        raise C.ParameterTidakSah("tidak ada anak di antara")
    return p


def _banyak_antrean(p: Mapping) -> int:
    """Banyak anak menurut rumus tiap bentuk (hanya dipakai pembangun)."""
    a, b = p["a"], p["b"]
    if p["model"] == "antara_total":
        return p["n"] - a - b
    return {"depan_belakang": a + b - 1, "di_depan_di_belakang": a + b + 1, "antara_depan": b - a - 1}[p["model"]]


def _urutan_dari_belakang(barisan: Sequence[int], anak: int) -> int:
    return list(reversed(barisan)).index(anak) + 1


def _verifikator_antrean(p: Mapping) -> str:
    """Simulasi barisan nyata: tiap anak diberi nomor 0, 1, 2, ... dari depan, lalu urutan dibaca dari barisannya."""
    a, b, model = p["a"], p["b"], p["model"]
    if model == "depan_belakang":
        cocok = [n for n in range(a, 400) if _urutan_dari_belakang(list(range(n)), a - 1) == b]
        return str(_tunggal(cocok))
    if model == "di_depan_di_belakang":
        cocok = [n for n in range(a + 1, 400)
                 if len(list(range(n))[:a]) == a and len(list(range(n))[a + 1:]) == b]
        return str(_tunggal(cocok))
    barisan = list(range(p["n"] if model == "antara_total" else b))
    depan = barisan[a - 1]
    belakang = list(reversed(barisan))[b - 1] if model == "antara_total" else barisan[b - 1]
    antara = [anak for anak in barisan if depan < anak < belakang]
    if not antara:
        raise C.ParameterTidakSah("tidak ada anak di antara")
    return str(len(antara))


def _kalimat_antrean(p: Mapping, nama: Sequence[str]) -> str:
    a, b, n = p["a"], p["b"], p.get("n", 0)
    if p["model"] == "depan_belakang":
        return (f"{nama[0]} berdiri dalam antrean membeli es. {nama[0]} berada di urutan ke-{a} dari depan dan "
                f"di urutan ke-{b} dari belakang. Berapa banyak anak dalam antrean itu?")
    if p["model"] == "di_depan_di_belakang":
        return (f"Dalam satu antrean, di depan {nama[0]} ada {a} anak dan di belakang {nama[0]} ada {b} anak. "
                f"Berapa banyak anak dalam antrean itu?")
    if p["model"] == "antara_depan":
        return (f"Dalam satu antrean, {nama[0]} berada di urutan ke-{a} dari depan dan {nama[1]} berada di urutan "
                f"ke-{b} dari depan. Berapa banyak anak yang berdiri di antara {nama[0]} dan {nama[1]}?")
    return (f"Ada {n} anak berbaris dalam satu antrean. {nama[0]} berada di urutan ke-{a} dari depan dan {nama[1]} "
            f"di urutan ke-{b} dari belakang. Berapa banyak anak yang berdiri di antara {nama[0]} dan {nama[1]}?")


def _langkah_antrean(p: Mapping, nama: Sequence[str], kunci: int) -> List[str]:
    a, b, n = p["a"], p["b"], p.get("n", 0)
    if p["model"] == "depan_belakang":
        return [f"Di depan {nama[0]} ada {a - 1} anak dan di belakangnya ada {b - 1} anak.",
                f"Jumlahkan dengan {nama[0]} sendiri: {a - 1} + {b - 1} + 1 = {kunci}."]
    if p["model"] == "di_depan_di_belakang":
        return [f"Anak di depan {nama[0]} ada {a}, anak di belakangnya ada {b}.",
                f"{nama[0]} sendiri juga dihitung: {a} + {b} + 1 = {kunci}."]
    if p["model"] == "antara_depan":
        return [f"{nama[0]} urutan ke-{a}, {nama[1]} urutan ke-{b}; selisih urutannya {b - a}.",
                f"Anak di antara keduanya tidak termasuk mereka: {b - a} − 1 = {kunci}."]
    return [f"Di depan {nama[0]} ada {a - 1} anak, di belakang {nama[1]} ada {b - 1} anak.",
            f"Anak di antara keduanya: {n} − {a} − {b} = {kunci}."]


def _kandidat_antrean(p: Mapping, x: int) -> List[Tuple[int, str]]:
    a, b, model = p["a"], p["b"], p["model"]
    salah = {"depan_belakang": [(a + b, "tidak mengurangi anak yang dihitung dua kali"),
                                (a + b - 2, "mengurangi dua kali, padahal hanya satu anak yang terhitung ganda"),
                                (max(a, b), "hanya memakai urutan yang lebih besar")],
             "di_depan_di_belakang": [(a + b, "lupa menghitung anak itu sendiri"), (a + b + 2, "menghitung anak itu dua kali"),
                                      (abs(a - b), "mengurangkan, bukan menjumlah")],
             "antara_depan": [(b - a, "lupa mengurangi satu anak"), (b - a + 1, "ikut menghitung salah satu anak"),
                              (b - a - 2, "mengurangi dua anak sekaligus")],
             "antara_total": [(p.get("n", 0) - a - b + 1, "ikut menghitung salah satu anak"),
                              (p.get("n", 0) - a - b - 1, "mengurangi satu anak berlebih"),
                              (p.get("n", 0) - a, "belum mengurangi anak dari belakang")]}[model]
    return salah + [(x + 1, "salah hitung satu"), (x - 1, "salah hitung satu"), (x + 2, "salah hitung dua"),
                    (x - 2, "salah hitung dua"), (x + 3, "salah hitung tiga")]


def _bangun_antrean(p: Mapping) -> C.SoalLomba:
    nama = [C.NAMA_ANAK[i] for i in p["nama"]]
    x = _banyak_antrean(p)
    teks = _kalimat_antrean(p, nama)
    return D.soal("antrean", p, "nonrutin", C.JENIS_PG, _TINGKAT["antrean"], teks, str(x),
                  _pengecoh_angka(x, _kandidat_antrean(p, x)), _langkah_antrean(p, nama, x))


# --- teka_kisi: kisi 3 x 3 berjumlah sama tiap baris dan kolom, cari bilangan di kotak "?" (isian, nonrutin) ----

_BARIS_KISI = ((0, 1, 2), (3, 4, 5), (6, 7, 8))
_GARIS_KISI = _BARIS_KISI + ((0, 3, 6), (1, 4, 7), (2, 5, 8))
_JUMLAH_MAKS = 20
_BANYAK_KOSONG = 3
_SEL = 56
_TEPI_KISI = 12


def _kisi_sama_jumlah(rng, jumlah: int) -> List[int]:
    """Kisi 3 x 3 dengan jumlah tiap baris dan kolom sama, isi 1..9 (dua baris/kolom pertama dari acak, sisanya dihitung)."""
    a, b, d, e = (rng.randint(1, 9) for _ in range(4))
    c, f, g, h = jumlah - a - b, jumlah - d - e, jumlah - a - d, jumlah - b - e
    kisi = [a, b, c, d, e, f, g, h, jumlah - g - h]
    if not all(1 <= v <= 9 for v in kisi):
        raise C.ParameterTidakSah("isi kisi di luar 1..9")
    return kisi


def _sampler_teka_kisi(rng, kelas: int) -> Dict:
    kosong = sorted(rng.sample(range(9), _BANYAK_KOSONG))
    p = {"kelas": kelas, "jumlah": rng.randint(9, 18), "tampil": rng.random() < 0.5, "kosong": kosong,
         "tanya": rng.choice(kosong)}
    p["kisi"] = _kisi_sama_jumlah(rng, p["jumlah"])
    _deduksi(p)   # hanya kisi yang bisa diselesaikan dengan "satu kotak kosong tersisa di satu baris/kolom"
    return p


def _nama_garis(nomor: int) -> str:
    return f"baris {nomor + 1}" if nomor < 3 else f"kolom {nomor - 2}"


def _letak(nomor: int, sel: int) -> str:
    """Letak kotak dalam garisnya: kotak di kolom ke-n untuk sebuah baris, kotak di baris ke-n untuk sebuah kolom."""
    return f"kotak di kolom {sel % 3 + 1}" if nomor < 3 else f"kotak di baris {sel // 3 + 1}"


def _deduksi(p: Mapping) -> Tuple[int, List[str]]:
    """Isi kotak kosong satu per satu (garis dengan satu kotak kosong) sampai kotak "?" terisi; (nilai, langkah)."""
    isi = {i: v for i, v in enumerate(p["kisi"]) if i not in p["kosong"]}
    jumlah = p["jumlah"]
    if p["tampil"]:
        langkah = [f"Jumlah setiap baris dan setiap kolom adalah {jumlah}."]
    else:
        penuh = [n for n, g in enumerate(_GARIS_KISI) if all(i in isi for i in g)]
        if not penuh:
            raise C.ParameterTidakSah("jumlah tidak bisa dibaca dari garis yang lengkap")
        garis = _GARIS_KISI[penuh[0]]
        langkah = [f"{_nama_garis(penuh[0]).capitalize()} sudah lengkap: " + " + ".join(str(isi[i]) for i in garis)
                   + f" = {jumlah}. Jumlah setiap baris dan kolom {jumlah}."]
    while p["tanya"] not in isi:
        nomor = next((n for n, g in enumerate(_GARIS_KISI) if sum(1 for i in g if i not in isi) == 1), None)
        if nomor is None:
            raise C.ParameterTidakSah("kisi tidak bisa diselesaikan langkah demi langkah")
        sel = next(i for i in _GARIS_KISI[nomor] if i not in isi)
        tahu = [isi[i] for i in _GARIS_KISI[nomor] if i != sel]
        isi[sel] = jumlah - sum(tahu)
        langkah.append(f"Pada {_nama_garis(nomor)}, hanya {_letak(nomor, sel)} yang masih kosong: "
                       f"{jumlah} − {tahu[0]} − {tahu[1]} = {isi[sel]}.")
    return isi[p["tanya"]], langkah


def _garis_wajar(sel: Sequence[Optional[int]], jumlah: int) -> bool:
    for garis in _GARIS_KISI:
        nilai = [sel[i] for i in garis]
        total = sum(v for v in nilai if v is not None)
        if total > jumlah or (None not in nilai and total != jumlah):
            return False
    return True


def _lengkapi(sel: List[Optional[int]], kosong: Sequence[int], jumlah: int) -> Iterator[List[Optional[int]]]:
    if not kosong:
        yield sel
        return
    for v in range(jumlah + 1):
        baru = list(sel)
        baru[kosong[0]] = v
        if _garis_wajar(baru, jumlah):
            yield from _lengkapi(baru, kosong[1:], jumlah)


def _verifikator_teka_kisi(p: Mapping) -> str:
    """Pencarian menyeluruh: semua jumlah (atau jumlah yang diberi) dan semua isi kotak kosong 0..jumlah."""
    awal = [None if i in p["kosong"] else v for i, v in enumerate(p["kisi"])]
    jumlah_calon = [p["jumlah"]] if p["tampil"] else range(_JUMLAH_MAKS + 1)
    nilai = {s[p["tanya"]] for j in jumlah_calon if _garis_wajar(awal, j) for s in _lengkapi(awal, list(p["kosong"]), j)}
    return str(_tunggal(sorted(nilai)))


def _svg_kisi(p: Mapping) -> str:
    isi = []
    for sel, nilai in enumerate(p["kisi"]):
        x, y = _TEPI_KISI + sel % 3 * _SEL, _TEPI_KISI + sel // 3 * _SEL
        tanya, kosong = sel == p["tanya"], sel in p["kosong"]
        kotak = G.kotak(x, y, _SEL, _SEL, isi=T.GEO_LOMBA_KUNING if tanya else T.GEO_LOMBA_LATAR)
        isi.append(V.tandai(kotak, sel=f"{sel // 3},{sel % 3}"))
        if tanya:
            isi.append(V.tandai(G.teks(x + _SEL / 2, y + _SEL / 2, "?", ukuran=30, tebal=True), tanya="1"))
        elif not kosong:
            isi.append(V.tandai(G.teks(x + _SEL / 2, y + _SEL / 2, nilai, ukuran=28, tebal=True), nilai=nilai))
    ukuran = 3 * _SEL + 2 * _TEPI_KISI
    return G.bungkus("".join(isi), ukuran, ukuran, "Kisi tiga kali tiga berisi bilangan, kotak kosong, dan satu kotak bertanda tanya")


def _bangun_teka_kisi(p: Mapping) -> C.SoalLomba:
    kunci, langkah = _deduksi(p)
    sama = (f"Jumlah bilangan pada setiap baris dan pada setiap kolom sama, yaitu {p['jumlah']}." if p["tampil"] else
            f"Jumlah bilangan pada setiap baris dan pada setiap kolom sama, dan tidak lebih dari {_JUMLAH_MAKS}.")
    teks = (f"Setiap kotak pada kisi di bawah berisi sebuah bilangan (0, 1, 2, dan seterusnya). {sama} "
            f"Berapakah bilangan yang seharusnya ada di kotak bertanda tanya?")
    return D.soal("teka_kisi", p, "nonrutin", C.JENIS_ISIAN, _TINGKAT["teka_kisi"], teks, str(kunci), (), langkah,
                  svg=_svg_kisi(p))


KELUARGA = (
    D.Keluarga("susun_bilangan", "aritmetika", C.JENIS_ISIAN, _TINGKAT["susun_bilangan"], KELAS_P2,
               _sampler_susun_bilangan, _bangun_susun_bilangan, _verifikator_susun_bilangan),
    D.Keluarga("angka_hilang", "aritmetika", C.JENIS_PG, _TINGKAT["angka_hilang"], KELAS_P2,
               _sampler_angka_hilang, _bangun_angka_hilang, _verifikator_angka_hilang),
    D.Keluarga("antrean", "nonrutin", C.JENIS_PG, _TINGKAT["antrean"], KELAS_P2,
               _sampler_antrean, _bangun_antrean, _verifikator_antrean),
    D.Keluarga("teka_kisi", "nonrutin", C.JENIS_ISIAN, _TINGKAT["teka_kisi"], KELAS_P2,
               _sampler_teka_kisi, _bangun_teka_kisi, _verifikator_teka_kisi),
)
