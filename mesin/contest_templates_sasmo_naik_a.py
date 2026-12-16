"""Template SASMO naik kelas (id sasmo_p3..p6_<nama>), bagian a: persamaan lambang/timbangan, pola berulang, menyusun bilangan.

Kelas 2 punya versinya sendiri (modul p2/p2_b) dan tidak disentuh; modul ini hanya mendaftarkan keluarga yang sama
untuk kelas 3-6 dengan kenop yang lebih sulit per kelas (angka lebih besar, langkah lebih banyak). Tiap jenis punya
verifikator yang mencari ulang jawabannya dengan enumerasi/simulasi, bukan memakai rumus `bangun`.
"""
from __future__ import annotations

import itertools
from math import perm
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import contest_core as C
import contest_sasmo_dasar as D
from contest_templates_sasmo_p2 import _BENTUK, _BUAH, _pengecoh_angka, _tunggal
from contest_templates_sasmo_p2_b import _sebut

KELAS_ATAS = (3, 4, 5, 6)


# --- persamaan_lambang: tiga lambang berantai, bentuk lambang atau timbangan (PG, aritmetika) ------------------------
# Tiga persamaan: c1 X = A; a2 X + c2 Y = B; a3 Y + c3 Z = C. Yang ditanya kombinasi X, Y, Z. Kelas atas: angka lebih
# besar dan koefisien sampai 4; kelas 4-6 juga memakai cerita timbangan (berat dalam gram) dengan hitungan yang sama.

_LAMBANG = {3: (2, 15, 2, ("lambang",)), 4: (3, 25, 3, ("lambang", "timbangan")),
            5: (5, 40, 3, ("lambang", "timbangan")), 6: (8, 60, 4, ("lambang", "timbangan"))}   # nilai min, maks, koef maks, model
TINGKAT_LAMBANG = {3: 1, 4: 2, 5: 2, 6: 3}


def _sampler_lambang(rng, kelas: int) -> Dict:
    awal, akhir, koef, model = _LAMBANG[kelas]
    buah = rng.sample(range(len(_BUAH)), 3)
    x, y, z = (rng.randint(awal, akhir) for _ in range(3))
    if len({x, y, z}) < 3:
        raise C.ParameterTidakSah("nilai lambang kembar")
    c1, c2, c3, a2, a3 = rng.randint(2, koef), rng.randint(1, koef), rng.randint(1, koef), rng.randint(1, koef), rng.randint(1, koef)
    tanya = [rng.randint(0, 2) for _ in range(3)]
    if sum(1 for t in tanya if t) < 2:
        raise C.ParameterTidakSah("yang ditanya terlalu sederhana")
    return {"kelas": kelas, "model": rng.choice(model), "buah": buah, "tanya": tanya, "batas": akhir,
            "koef": [[c1, 0, 0], [a2, c2, 0], [0, a3, c3]], "hasil": [c1 * x, a2 * x + c2 * y, a3 * y + c3 * z]}


def _sah_sebagian(persamaan: Sequence, nilai: Sequence[Optional[int]]) -> bool:
    for koef, hasil in persamaan:
        if all(c == 0 or nilai[i] is not None for i, c in enumerate(koef)):
            if sum(c * (nilai[i] or 0) for i, c in enumerate(koef)) != hasil:
                return False
    return True


def _solusi_lambang(p: Mapping) -> List[Tuple[int, int, int]]:
    """Semua (x, y, z) dalam 0..batas yang memenuhi ketiga persamaan (penelusuran menyeluruh)."""
    persamaan = list(zip(p["koef"], p["hasil"]))
    rentang = range(p["batas"] + 1)
    solusi = []
    for x in rentang:
        if not _sah_sebagian(persamaan, [x, None, None]):
            continue
        for y in rentang:
            if not _sah_sebagian(persamaan, [x, y, None]):
                continue
            solusi.extend((x, y, z) for z in rentang if _sah_sebagian(persamaan, [x, y, z]))
    return solusi


def _verifikator_lambang(p: Mapping) -> str:
    v = _tunggal(_solusi_lambang(p))
    return str(sum(t * n for t, n in zip(p["tanya"], v)))


def _suku_lambang(nama: Sequence[str], koef: Sequence[int], timbangan: bool) -> str:
    if timbangan:
        return " dan ".join(f"{c} {nama[i]}" for i, c in enumerate(koef) if c)
    return " + ".join(" + ".join([nama[i]] * c) for i, c in enumerate(koef) if c)


def _teks_lambang(p: Mapping, nama: Sequence[str]) -> str:
    timbangan = p["model"] == "timbangan"
    urut = ("pertama", "kedua", "ketiga")
    if timbangan:
        awal = ["Berat tiap buah selalu sama."]
        awal += [f"Timbangan {urut[i]}: {_suku_lambang(nama, k, True)} beratnya {h} gram." for i, (k, h) in enumerate(zip(p["koef"], p["hasil"]))]
        tanya = f"Berapa gram berat {_suku_lambang(nama, p['tanya'], True)} bersama-sama?"
    else:
        awal = ["Setiap buah mewakili sebuah bilangan."]
        awal += [f"{_suku_lambang(nama, k, False)} = {h}." for k, h in zip(p["koef"], p["hasil"])]
        tanya = f"Berapakah {_suku_lambang(nama, p['tanya'], False)}?"
    return " ".join(awal + [tanya])


def _langkah_lambang(p: Mapping, nama: Sequence[str], v: Sequence[int]) -> List[str]:
    k, h = p["koef"], p["hasil"]
    langkah = [f"Persamaan pertama: {k[0][0]} {nama[0]} = {h[0]}, jadi 1 {nama[0]} = {h[0]} : {k[0][0]} = {v[0]}."]
    sisa = h[1] - k[1][0] * v[0]
    langkah.append(f"Persamaan kedua: {k[1][0]} × {v[0]} = {k[1][0] * v[0]}, sisa {h[1]} − {k[1][0] * v[0]} = {sisa} untuk "
                   f"{k[1][1]} {nama[1]}, jadi 1 {nama[1]} = {v[1]}.")
    sisa = h[2] - k[2][1] * v[1]
    langkah.append(f"Persamaan ketiga: {k[2][1]} × {v[1]} = {k[2][1] * v[1]}, sisa {h[2]} − {k[2][1] * v[1]} = {sisa} untuk "
                   f"{k[2][2]} {nama[2]}, jadi 1 {nama[2]} = {v[2]}.")
    kunci = sum(t * n for t, n in zip(p["tanya"], v))
    langkah.append(" + ".join(f"{t} × {n}" for t, n in zip(p["tanya"], v) if t) + f" = {kunci}.")
    return langkah


def _bangun_lambang(p: Mapping) -> C.SoalLomba:
    k, h = p["koef"], p["hasil"]
    nama = [_BUAH[i] for i in p["buah"]]
    x = h[0] // k[0][0]
    y = (h[1] - k[1][0] * x) // k[1][1]
    z = (h[2] - k[2][1] * y) // k[2][2]
    v = (x, y, z)
    kunci = sum(t * n for t, n in zip(p["tanya"], v))
    pakai = [n for t, n in zip(p["tanya"], v) if t]
    kandidat = [(h[-1], "menjawab hasil persamaan terakhir"), (sum(h), "menjumlah semua hasil persamaan"),
                (sum(pakai), "menjumlah tiap lambang sekali saja, padahal ada yang lebih dari satu"),
                (kunci + min(pakai), "satu lambang terhitung sekali lebih banyak"),
                (kunci - min(pakai), "satu lambang terlewat"),
                (kunci + 1, "salah hitung satu"), (kunci - 1, "salah hitung satu"), (kunci + 10, "salah pada puluhan"),
                (kunci - 10, "salah pada puluhan")]
    return D.soal("persamaan_lambang", p, "aritmetika", C.JENIS_PG, TINGKAT_LAMBANG[p["kelas"]], _teks_lambang(p, nama),
                  str(kunci), _pengecoh_angka(kunci, kandidat), _langkah_lambang(p, nama, v))


# --- pola_berulang: bentuk ke-n, banyak bentuk, dua pola bersamaan, jumlah suku, kemunculan ke-m (PG, nonrutin) ---------

_WARNA_POLA = ("merah", "biru", "hijau", "kuning", "ungu")
_POLA = {3: (3, 5, 20, 99), 4: (4, 6, 40, 200), 5: (4, 6, 60, 300), 6: (5, 7, 100, 500)}   # panjang min, maks, n min, maks
_MODEL_POLA = {3: ("ke_n", "banyak"), 4: ("ke_n", "banyak", "ganda"), 5: ("ke_n", "banyak", "ganda", "jumlah"),
               6: ("banyak", "ganda", "jumlah", "kali_ke")}
TINGKAT_POLA = {3: 1, 4: 2, 5: 2, 6: 3}


def _primitif(pola: Sequence) -> bool:
    """Pola tidak dapat ditulis sebagai pengulangan potongan yang lebih pendek."""
    n = len(pola)
    return not any(n % d == 0 and list(pola) == list(pola[:d]) * (n // d) for d in range(1, n))


def _pola_acak(rng, panjang: int, banyak_jenis: int) -> List[int]:
    pola = [rng.randrange(banyak_jenis) for _ in range(panjang)]
    if len(set(pola)) < 2 or not _primitif(pola):
        raise C.ParameterTidakSah("pola tidak jelas berulang")
    return pola


def _sampler_pola(rng, kelas: int) -> Dict:
    pmin, pmaks, nmin, nmaks = _POLA[kelas]
    model = rng.choice(_MODEL_POLA[kelas])
    p = {"kelas": kelas, "model": model, "n": rng.randint(nmin, nmaks)}
    if model == "jumlah":
        p["pola"] = [rng.randint(1, 9) for _ in range(rng.randint(pmin, pmaks))]
        if len(set(p["pola"])) < 3 or not _primitif(p["pola"]):
            raise C.ParameterTidakSah("deret tidak jelas berulang")
        return p
    if model == "ganda":
        panjang_bentuk, panjang_warna = rng.randint(2, 4), rng.randint(3, 4)
        if panjang_bentuk == panjang_warna:
            raise C.ParameterTidakSah("kedua pola sama panjang")
        p["pola"] = _pola_acak(rng, panjang_bentuk, len(_BENTUK))
        p["warna"] = _pola_acak(rng, panjang_warna, len(_WARNA_POLA))
        return p
    p["pola"] = _pola_acak(rng, rng.randint(pmin, pmaks), len(_BENTUK))
    if model in ("banyak", "kali_ke"):
        p["bentuk"] = rng.choice(sorted(set(p["pola"])))
    if model == "kali_ke":
        p["n"] = rng.randint(4, 30)   # kemunculan ke-n
        if p["pola"].count(p["bentuk"]) == len(p["pola"]):
            raise C.ParameterTidakSah("hanya satu bentuk")
    return p


def _deret(p: Mapping, banyak: int) -> List:
    """Deret nyata sepanjang banyak suku (tiap suku: bentuk, atau (warna, bentuk), atau bilangan)."""
    pola = p["pola"]
    if p["model"] == "ganda":
        return [(p["warna"][i % len(p["warna"])], pola[i % len(pola)]) for i in range(banyak)]
    return [pola[i % len(pola)] for i in range(banyak)]


def _verifikator_pola(p: Mapping) -> str:
    model, n = p["model"], p["n"]
    if model == "ke_n":
        return _BENTUK[_deret(p, n)[-1]]
    if model == "ganda":
        warna, bentuk = _deret(p, n)[-1]
        return f"{_WARNA_POLA[warna]} {_BENTUK[bentuk]}"
    if model == "banyak":
        return str(sum(1 for b in _deret(p, n) if b == p["bentuk"]))
    if model == "jumlah":
        return str(sum(_deret(p, n)))
    cacah, urutan = 0, 0
    while cacah < n:
        urutan += 1
        cacah += _deret(p, urutan)[-1] == p["bentuk"]
    return str(urutan)


def _tampil_pola(p: Mapping) -> str:
    if p["model"] == "jumlah":
        return ", ".join(str(a) for a in _deret(p, 2 * len(p["pola"])))
    if p["model"] == "ganda":
        banyak = 2 * max(len(p["pola"]), len(p["warna"]))
        return ", ".join(f"{_WARNA_POLA[w]} {_BENTUK[b]}" for w, b in _deret(p, banyak))
    return ", ".join(_BENTUK[b] for b in _deret(p, 2 * len(p["pola"])))


def _soal_pola(p: Mapping, teks: str, kunci: str, kandidat: Sequence[C.Pengecoh], langkah: Sequence[str]) -> C.SoalLomba:
    return D.soal("pola_berulang", p, "nonrutin", C.JENIS_PG, TINGKAT_POLA[p["kelas"]], teks, kunci,
                  D.ambil_pengecoh(kunci, kandidat), langkah)


def _bangun_pola_teks(p: Mapping) -> C.SoalLomba:
    """Model dengan jawaban teks: bentuk ke-n atau pasangan warna dan bentuk ke-n."""
    pola, n = p["pola"], p["n"]
    sisa = n % len(pola)
    if p["model"] == "ke_n":
        kunci = _BENTUK[pola[(n - 1) % len(pola)]]
        teks = f"Bentuk-bentuk disusun berulang: {_tampil_pola(p)}, dan seterusnya. Bentuk apakah yang ke-{n}?"
        langkah = [f"Pola berulang setiap {len(pola)} bentuk.", f"{n} : {len(pola)} = {n // len(pola)} sisa {sisa}.",
                   (f"Sisa {sisa}, jadi bentuk ke-{n} sama dengan bentuk ke-{sisa} dalam pola: {kunci}." if sisa
                    else f"Tanpa sisa, jadi bentuk ke-{n} sama dengan bentuk terakhir pola: {kunci}.")]
        kandidat = [C.Pengecoh(_BENTUK[pola[n % len(pola)]], "kelebihan satu langkah"),
                    C.Pengecoh(_BENTUK[pola[(n - 2) % len(pola)]], "kurang satu langkah"),
                    C.Pengecoh(_BENTUK[pola[0]], "menganggap selalu kembali ke bentuk pertama")]
        kandidat += [C.Pengecoh(_BENTUK[b], "menebak bentuk di luar pola") for b in range(len(_BENTUK))]
        return _soal_pola(p, teks, kunci, kandidat, langkah)
    lw, lb = len(p["warna"]), len(pola)
    warna, bentuk = _WARNA_POLA[p["warna"][(n - 1) % lw]], _BENTUK[pola[(n - 1) % lb]]
    kunci = f"{warna} {bentuk}"
    teks = (f"Bentuk-bentuk berwarna disusun berulang: {_tampil_pola(p)}, dan seterusnya. Pola bentuk dan pola warna "
            f"berulang dengan panjang berbeda. Bentuk apa dan berwarna apa yang ke-{n}?")
    langkah = [f"Bentuk berulang setiap {lb}: {n} : {lb} bersisa {n % lb}, jadi bentuknya {bentuk}.",
               f"Warna berulang setiap {lw}: {n} : {lw} bersisa {n % lw}, jadi warnanya {warna}.", f"Jawabannya {kunci}."]
    sebelum, sesudah = n - 2, n
    kandidat = [C.Pengecoh(f"{warna} {_BENTUK[pola[sesudah % lb]]}", "bentuknya kelebihan satu langkah"),
                C.Pengecoh(f"{_WARNA_POLA[p['warna'][sesudah % lw]]} {bentuk}", "warnanya kelebihan satu langkah"),
                C.Pengecoh(f"{_WARNA_POLA[p['warna'][sebelum % lw]]} {_BENTUK[pola[sebelum % lb]]}", "kedua pola kurang satu langkah"),
                C.Pengecoh(f"{warna} {_BENTUK[pola[sebelum % lb]]}", "bentuknya kurang satu langkah"),
                C.Pengecoh(f"{_WARNA_POLA[p['warna'][sebelum % lw]]} {bentuk}", "warnanya kurang satu langkah"),
                C.Pengecoh(f"{_WARNA_POLA[p['warna'][0]]} {_BENTUK[pola[0]]}", "mengira kedua pola kembali ke awal bersamaan")]
    return _soal_pola(p, teks, kunci, kandidat, langkah)


def _kandidat_hitung(kunci: int, ekstra: Sequence[Tuple[int, str]]) -> List[C.Pengecoh]:
    kandidat = list(ekstra) + [(kunci + 1, "salah hitung satu"), (kunci - 1, "salah hitung satu"), (kunci + 2, "salah hitung dua"),
                               (kunci - 2, "salah hitung dua"), (kunci + 10, "salah pada puluhan")]
    return [C.Pengecoh(str(n), alasan) for n, alasan in kandidat if n >= 0]


def _bangun_pola_hitung(p: Mapping) -> C.SoalLomba:
    """Model dengan jawaban bilangan: banyak bentuk, jumlah suku, atau urutan kemunculan ke-m."""
    pola, n, model = p["pola"], p["n"], p["model"]
    panjang = len(pola)
    penuh, sisa = divmod(n, panjang)
    if model == "banyak":
        cacah = pola.count(p["bentuk"])
        kunci = penuh * cacah + pola[:sisa].count(p["bentuk"])
        nama = _BENTUK[p["bentuk"]]
        teks = (f"Bentuk-bentuk disusun berulang: {_tampil_pola(p)}, dan seterusnya. Dari {n} bentuk pertama, "
                f"berapa banyak {nama}?")
        langkah = [f"Pola berulang setiap {panjang} bentuk dan tiap pola memuat {cacah} {nama}.",
                   f"{n} : {panjang} = {penuh} sisa {sisa}, jadi ada {penuh} pola penuh: {penuh} × {cacah} = {penuh * cacah}.",
                   f"Sisa {sisa} bentuk pertama pola memuat {pola[:sisa].count(p['bentuk'])} {nama}, jadi seluruhnya {kunci}."]
        ekstra = [(penuh * cacah, "lupa menghitung sisa bentuk di akhir"), (penuh * cacah + cacah, "sisa dihitung sebagai satu pola penuh"),
                  (penuh, "menghitung banyak pola penuh saja")]
    elif model == "jumlah":
        satu = sum(pola)
        kunci = penuh * satu + sum(pola[:sisa])
        teks = (f"Bilangan-bilangan disusun berulang: {_tampil_pola(p)}, dan seterusnya. Berapakah jumlah {n} bilangan pertama?")
        langkah = [f"Pola berulang setiap {panjang} bilangan dengan jumlah {' + '.join(str(a) for a in pola)} = {satu}.",
                   f"{n} : {panjang} = {penuh} sisa {sisa}, jadi {penuh} × {satu} = {penuh * satu}.",
                   f"Sisa {sisa} bilangan pertama berjumlah {sum(pola[:sisa])}, jadi seluruhnya {kunci}."]
        ekstra = [(penuh * satu, "lupa menjumlah sisa bilangan di akhir"), ((penuh + 1) * satu, "sisa dianggap satu pola penuh"),
                  (n * (satu // panjang), "memakai rata-rata bulat sebagai pengganti")]
    else:
        cacah = pola.count(p["bentuk"])
        nama = _BENTUK[p["bentuk"]]
        letak = [i + 1 for i, b in enumerate(pola) if b == p["bentuk"]]
        kunci = (n - 1) // cacah * panjang + letak[(n - 1) % cacah]
        teks = (f"Bentuk-bentuk disusun berulang: {_tampil_pola(p)}, dan seterusnya. {nama.capitalize()} muncul untuk "
                f"ke-{n} kalinya pada urutan ke berapa?")
        langkah = [f"Dalam satu pola ada {cacah} {nama}, yaitu pada urutan {_sebut(letak)}.",
                   f"{n} kemunculan = {(n - 1) // cacah} pola penuh ({(n - 1) // cacah} × {panjang} = {(n - 1) // cacah * panjang}) "
                   f"ditambah kemunculan ke-{(n - 1) % cacah + 1} pada pola berikutnya.",
                   f"Urutannya {(n - 1) // cacah * panjang} + {letak[(n - 1) % cacah]} = {kunci}."]
        ekstra = [(n * panjang, "mengira tiap pola hanya memuat satu kemunculan"), ((n - 1) * panjang, "lupa letak dalam pola"),
                  (kunci + panjang, "kelebihan satu pola penuh"), (kunci - panjang, "kekurangan satu pola penuh")]
    return _soal_pola(p, teks, str(kunci), _kandidat_hitung(kunci, ekstra), langkah)


def _bangun_pola(p: Mapping) -> C.SoalLomba:
    return _bangun_pola_teks(p) if p["model"] in ("ke_n", "ganda") else _bangun_pola_hitung(p)


# --- susun_bilangan: empat kartu angka, susun bilangan dengan syarat atau hitung banyaknya (isian, aritmetika) ------

_MODEL_SUSUN = {3: ("terbesar", "terkecil", "genap", "ganjil", "selisih"),
                4: ("terbesar", "terkecil", "genap", "kelipatan_5", "selisih", "banyak_genap"),
                5: ("genap", "ganjil", "kelipatan_5", "kelipatan_3", "selisih", "banyak_genap", "banyak_kelipatan_5", "terkecil_genap"),
                6: ("kelipatan_3", "kelipatan_5", "selisih", "banyak_semua", "banyak_genap", "banyak_ganjil", "banyak_kelipatan_5",
                    "terkecil_genap")}
_PAKAI_SUSUN = {3: (3,), 4: (4,), 5: (3, 4), 6: (3, 4)}
TINGKAT_SUSUN = {3: 2, 4: 2, 5: 3, 6: 3}
_AKHIR_SAH = {"genap": lambda a: a % 2 == 0, "terkecil_genap": lambda a: a % 2 == 0, "banyak_genap": lambda a: a % 2 == 0,
              "ganjil": lambda a: a % 2 == 1, "banyak_ganjil": lambda a: a % 2 == 1,
              "kelipatan_5": lambda a: a in (0, 5), "banyak_kelipatan_5": lambda a: a in (0, 5)}
_KATA_SUSUN = {"terbesar": "bilangan terbesar yang bisa dibuat", "terkecil": "bilangan terkecil yang bisa dibuat",
               "genap": "bilangan genap terbesar yang bisa dibuat", "ganjil": "bilangan ganjil terbesar yang bisa dibuat",
               "selisih": "selisih antara bilangan terbesar dan bilangan terkecil yang bisa dibuat",
               "kelipatan_5": "bilangan terbesar yang bisa dibuat dan habis dibagi 5",
               "kelipatan_3": "bilangan terbesar yang bisa dibuat dan habis dibagi 3",
               "terkecil_genap": "bilangan genap terkecil yang bisa dibuat",
               "banyak_semua": "banyak bilangan berbeda yang bisa dibuat",
               "banyak_genap": "banyak bilangan genap yang bisa dibuat", "banyak_ganjil": "banyak bilangan ganjil yang bisa dibuat",
               "banyak_kelipatan_5": "banyak bilangan yang bisa dibuat dan habis dibagi 5"}


def _angka_jadi(angka: Sequence[int]) -> int:
    return int("".join(str(a) for a in angka))


def _terbesar(kartu: Sequence[int], pakai: int) -> int:
    return _angka_jadi(sorted(kartu, reverse=True)[:pakai])


def _terkecil_dari(angka: Sequence[int]) -> int:
    pilih = sorted(angka)
    if pilih[0] == 0:   # angka depan tidak boleh 0: tukar dengan angka terkecil berikutnya
        pilih[0], pilih[1] = pilih[1], pilih[0]
    return _angka_jadi(pilih)


def _terkecil(kartu: Sequence[int], pakai: int) -> int:
    return _terkecil_dari(sorted(kartu)[:pakai])


def _per_akhir(kartu: Sequence[int], pakai: int, sah) -> List[Tuple[int, int]]:
    """(angka satuan, bilangan terbesar berangka satuan itu) untuk tiap angka satuan yang sah."""
    hasil = []
    for akhir in kartu:
        if sah(akhir):
            depan = sorted((d for d in kartu if d != akhir), reverse=True)[:pakai - 1]
            if depan[0] != 0:
                hasil.append((akhir, _angka_jadi(depan + [akhir])))
    return hasil


def _terkecil_per_akhir(kartu: Sequence[int], pakai: int, sah) -> List[Tuple[int, int]]:
    hasil = []
    for akhir in kartu:
        if sah(akhir):
            lain = sorted(d for d in kartu if d != akhir)[:pakai - 1]
            if len(lain) == pakai - 1 and (lain[0] != 0 or len(lain) > 1):
                depan = _terkecil_dari(lain) if lain[0] == 0 else _angka_jadi(lain)
                hasil.append((akhir, depan * 10 + akhir))
    return hasil


def _banyak_per_akhir(kartu: Sequence[int], pakai: int, sah) -> List[Tuple[int, int]]:
    """(angka satuan, banyak bilangan) memakai rumus permutasi; yang berangka depan 0 dikurangkan."""
    hasil = []
    for akhir in kartu:
        if sah(akhir):
            sisa = [d for d in kartu if d != akhir]
            semua = perm(len(sisa), pakai - 1)
            nol_depan = perm(len(sisa) - 1, pakai - 2) if 0 in sisa else 0
            hasil.append((akhir, semua - nol_depan))
    return hasil


def _sampler_susun(rng, kelas: int) -> Dict:
    p = {"kelas": kelas, "kartu": rng.sample(range(10), 4), "pakai": rng.choice(_PAKAI_SUSUN[kelas]),
         "model": rng.choice(_MODEL_SUSUN[kelas]), "nama": rng.randrange(len(C.NAMA_ANAK))}
    hasil = _verifikator_susun(p)   # model tak mungkin (mis. tak ada bilangan kelipatan 3) -> ParameterTidakSah
    if int(hasil) < 2:
        raise C.ParameterTidakSah("jawaban terlalu kecil")
    model = p["model"]
    if model in _AKHIR_SAH and not model.startswith("banyak") and model != "terkecil_genap":
        polos = _terbesar(p["kartu"], p["pakai"])
        if int(hasil) == polos:
            raise C.ParameterTidakSah("syarat tidak mengubah bilangan terbesar")
    return p


def _semua_susunan(p: Mapping) -> List[int]:
    return [_angka_jadi(u) for u in itertools.permutations(p["kartu"], p["pakai"]) if u[0] != 0]


def _verifikator_susun(p: Mapping) -> str:
    semua, model = _semua_susunan(p), p["model"]
    sah = {"genap": lambda n: n % 2 == 0, "ganjil": lambda n: n % 2 == 1, "kelipatan_5": lambda n: n % 5 == 0,
           "kelipatan_3": lambda n: n % 3 == 0, "terkecil_genap": lambda n: n % 2 == 0, "banyak_genap": lambda n: n % 2 == 0,
           "banyak_ganjil": lambda n: n % 2 == 1, "banyak_kelipatan_5": lambda n: n % 5 == 0}
    if model == "terbesar":
        return str(max(semua))
    if model == "terkecil":
        return str(min(semua))
    if model == "selisih":
        return str(max(semua) - min(semua))
    if model == "banyak_semua":
        return str(len(set(semua)))
    cocok = [n for n in set(semua) if sah[model](n)]
    if not cocok:
        raise C.ParameterTidakSah("tidak ada bilangan yang memenuhi syarat")
    if model.startswith("banyak"):
        return str(len(cocok))
    return str(min(cocok) if model == "terkecil_genap" else max(cocok))


def _langkah_per_akhir(kartu: Sequence[int], pakai: int, model: str) -> Tuple[int, List[str]]:
    kata = {"genap": "genap", "ganjil": "ganjil", "kelipatan_5": "0 atau 5", "terkecil_genap": "genap"}[model]
    terkecil = model == "terkecil_genap"
    kandidat = (_terkecil_per_akhir if terkecil else _per_akhir)(kartu, pakai, _AKHIR_SAH[model])
    pilih = min if terkecil else max
    kunci = pilih(n for _, n in kandidat)
    arah = "terkecil" if terkecil else "terbesar"
    return kunci, [f"Angka satuan harus {kata}. Kartu yang bisa dipakai di satuan: {_sebut([a for a, _ in kandidat])}.",
                   f"Untuk tiap pilihan angka satuan, angka lainnya disusun dari yang {arah}: "
                   + ", ".join(str(n) for _, n in kandidat) + ".", f"Yang {arah} adalah {kunci}."]


def _langkah_kelipatan_3(kartu: Sequence[int], pakai: int) -> Tuple[int, List[str]]:
    himpunan = [c for c in itertools.combinations(sorted(kartu, reverse=True), pakai) if sum(c) % 3 == 0 and c[0] != 0]
    terbaik = max(himpunan, key=_angka_jadi)
    kunci = _angka_jadi(terbaik)
    return kunci, ["Bilangan habis dibagi 3 bila jumlah angkanya habis dibagi 3.",
                   "Kartu yang jumlahnya kelipatan 3: " + "; ".join(_sebut(c) + f" (jumlah {sum(c)})" for c in himpunan) + ".",
                   f"Susun dari yang terbesar di depan; yang terbesar adalah {kunci}."]


def _langkah_banyak(kartu: Sequence[int], pakai: int, model: str) -> Tuple[int, List[str]]:
    if model == "banyak_semua":
        semua = perm(len(kartu), pakai)
        nol = perm(len(kartu) - 1, pakai - 1) if 0 in kartu else 0
        kunci = semua - nol
        langkah = [f"Tanpa syarat angka depan, ada {len(kartu)} × " + " × ".join(str(len(kartu) - i) for i in range(1, pakai))
                   + f" = {semua} susunan."]
        if nol:
            langkah.append(f"Susunan berangka depan 0 ada {nol}, tidak boleh dipakai.")
        return kunci, langkah + [f"Banyak bilangan: {semua} − {nol} = {kunci}."]
    sah = _AKHIR_SAH[model]
    bagian = _banyak_per_akhir(kartu, pakai, sah)
    kunci = sum(n for _, n in bagian)
    return kunci, ["Hitung banyak bilangan untuk tiap pilihan angka satuan (angka depan tidak boleh 0).",
                   "; ".join(f"satuan {a}: {n} bilangan" for a, n in bagian) + ".", f"Jumlahnya {kunci}."]


def _bangun_susun(p: Mapping) -> C.SoalLomba:
    kartu, pakai, model = p["kartu"], p["pakai"], p["model"]
    if model == "terbesar":
        kunci, langkah = _terbesar(kartu, pakai), [f"Pakai kartu terbesar: {_sebut(sorted(kartu, reverse=True)[:pakai])}.",
                                                   f"Susun dari yang terbesar di depan: {_terbesar(kartu, pakai)}."]
    elif model == "terkecil":
        kunci, langkah = _terkecil(kartu, pakai), [f"Pakai kartu terkecil: {_sebut(sorted(kartu)[:pakai])}.",
                                                   f"Susun dari yang terkecil di depan (angka depan bukan 0): {_terkecil(kartu, pakai)}."]
    elif model == "selisih":
        besar, kecil = _terbesar(kartu, pakai), _terkecil(kartu, pakai)
        kunci, langkah = besar - kecil, [f"Bilangan terbesar: {besar}.", f"Bilangan terkecil (angka depan bukan 0): {kecil}.",
                                         f"Selisih: {besar} − {kecil} = {besar - kecil}."]
    elif model == "kelipatan_3":
        kunci, langkah = _langkah_kelipatan_3(kartu, pakai)
    elif model.startswith("banyak"):
        kunci, langkah = _langkah_banyak(kartu, pakai, model)
    else:
        kunci, langkah = _langkah_per_akhir(kartu, pakai, model)
    cara = ("Ia menyusun keempat kartu itu berjajar menjadi bilangan empat angka." if pakai == 4
            else "Ia memilih tiga dari keempat kartu itu, lalu menyusunnya berjajar menjadi bilangan tiga angka.")
    teks = (f"{D.nama_anak(p)} punya empat kartu angka: {_sebut(kartu)}. {cara} Angka paling depan tidak boleh 0. "
            f"Berapakah {_KATA_SUSUN[model]}?")
    return D.soal("susun_bilangan", p, "aritmetika", C.JENIS_ISIAN, TINGKAT_SUSUN[p["kelas"]], teks, str(kunci), (), langkah)


KELUARGA = (
    D.Keluarga("persamaan_lambang", "aritmetika", C.JENIS_PG, TINGKAT_LAMBANG, KELAS_ATAS,
               _sampler_lambang, _bangun_lambang, _verifikator_lambang),
    D.Keluarga("pola_berulang", "nonrutin", C.JENIS_PG, TINGKAT_POLA, KELAS_ATAS,
               _sampler_pola, _bangun_pola, _verifikator_pola),
    D.Keluarga("susun_bilangan", "aritmetika", C.JENIS_ISIAN, TINGKAT_SUSUN, KELAS_ATAS,
               _sampler_susun, _bangun_susun, _verifikator_susun),
)
