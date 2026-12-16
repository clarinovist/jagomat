"""Template OSN topik Bilangan gelombang 3 (bank `osn`): jumlah bilangan prima, persamaan prima dan paritas,
bilangan terbesar/terkecil bersyarat keterbagian bertingkat, dan bilangan bulat negatif dalam cerita.

Keputusan Pemilik 16 Des 2026 (tambahan jenis untuk kelas 4-6). Teks buatan Jagomat. Verifikator menghitung ulang
dengan uji pembagi (bukan saringan), enumerasi seluruh rentang, atau penjumlahan berjalan.
"""
from __future__ import annotations

from itertools import accumulate, combinations, product
from math import comb, isqrt
from typing import Dict, List, Mapping, Optional, Tuple

import contest_core as C
from contest_templates_osn_dasar import Inti, daftar, nama_anak, pengecoh_angka

TOPIK = "bilangan"


def _saring(batas: int) -> List[int]:
    """Semua bilangan prima <= batas (saringan Eratosthenes); dipakai pembangun soal."""
    ada = [True] * (batas + 1)
    for n in range(2, isqrt(batas) + 1):
        if ada[n]:
            for kelipatan in range(n * n, batas + 1, n):
                ada[kelipatan] = False
    return [n for n in range(2, batas + 1) if ada[n]]


def _prima(n: int) -> bool:
    """Uji pembagi satu per satu; dipakai verifikator (cara berbeda dari saringan)."""
    return n >= 2 and all(n % d for d in range(2, isqrt(n) + 1))


def _daftar_angka(nilai) -> str:
    return ", ".join(str(x) for x in nilai)


# --- osn_bil_jumlah_prima: banyak cara menulis bilangan sebagai jumlah prima ------------------------

def _sampler_jumlah_prima(rng) -> Dict:
    bentuk = rng.randrange(3)
    if bentuk == 0:
        return {"bentuk": 0, "n": 2 * rng.randint(10, 40)}
    if bentuk == 1:
        return {"bentuk": 1, "n": rng.randint(12, 40)}
    return {"bentuk": 2, "n": rng.randint(15, 45)}


def _pasangan_prima(n: int) -> List[Tuple[int, int]]:
    prima = _saring(n)
    adalah = set(prima)
    return [(a, n - a) for a in prima if a <= n - a and (n - a) in adalah]


def _bisa_dua_prima_berbeda(n: int, prima: List[int]) -> Optional[Tuple[int, int]]:
    adalah = set(prima)
    for a in prima:
        if a < n - a and (n - a) in adalah:
            return (a, n - a)
    return None


def _tiga_prima_berbeda(n: int) -> List[Tuple[int, int, int]]:
    prima = _saring(n)
    adalah = set(prima)
    hasil = []
    for a in prima:
        for b in prima:
            c = n - a - b
            if a < b < c and c in adalah:
                hasil.append((a, b, c))
    return hasil


def _inti_jumlah_prima(p: Mapping) -> Inti:
    n = p["n"]
    if p["bentuk"] == 0:
        pasang = _pasangan_prima(n)
        hasil = len(pasang)
        teks = (f"Bilangan {n} ditulis sebagai jumlah dua bilangan prima. Kedua bilangan boleh sama, dan pasangan "
                f"(a, b) dan (b, a) dianggap sama. Berapa banyak pasangan bilangan prima yang jumlahnya {n}?")
        berurutan = sum(1 if a == b else 2 for a, b in pasang)
        pengecoh = pengecoh_angka([(berurutan, "menghitung (a, b) dan (b, a) sebagai dua cara"),
                                   (len(_saring(n // 2)), "menghitung semua prima yang kurang dari setengahnya"),
                                   (hasil + 1, "salah hitung"), (hasil - 1, "melewatkan satu pasangan"),
                                   (hasil * 2 + 1, "salah hitung")])
        langkah = [f"Bilangan prima yang tidak lebih dari {n // 2}: {_daftar_angka(_saring(n // 2))}.",
                   f"Untuk tiap bilangan prima a itu, periksa apakah {n} - a juga prima: "
                   f"{'; '.join(f'{a} + {b}' for a, b in pasang)}.",
                   *([f"Pasangan {n // 2} + {n // 2} ikut dihitung: kedua bilangan boleh sama."] if _prima(n // 2) else []),
                   f"Jadi ada {hasil} pasangan."]
        return Inti(teks, str(hasil), pengecoh, langkah)
    if p["bentuk"] == 1:
        prima = _saring(n)
        bisa = [(m, _bisa_dua_prima_berbeda(m, prima)) for m in range(1, n + 1)]
        bisa = [(m, cara) for m, cara in bisa if cara is not None]
        hasil = len(bisa)
        teks = (f"Di antara bilangan 1 sampai {n}, berapa banyak bilangan yang dapat ditulis sebagai jumlah dua "
                f"bilangan prima yang berbeda?")
        boleh_sama = sum(1 for m in range(1, n + 1) if any(a <= m - a and (m - a) in set(prima) for a in prima))
        genap = sum(1 for m, _ in bisa if m % 2 == 0)
        pengecoh = pengecoh_angka([(boleh_sama, "menganggap dua prima boleh sama"), (genap, "hanya menghitung yang genap"),
                                   (hasil + 1, "salah hitung"), (hasil - 1, "melewatkan satu bilangan"),
                                   (len(prima), "menghitung banyak bilangan prima")])
        langkah = [f"Prima sampai {n}: {_daftar_angka(prima)}.",
                   f"Bilangan yang bisa: {'; '.join(f'{m} = {a} + {b}' for m, (a, b) in bisa)}.",
                   f"Banyaknya ada {hasil}."]
        return Inti(teks, str(hasil), pengecoh, langkah)
    tiga = _tiga_prima_berbeda(n)
    hasil = len(tiga)
    teks = (f"Berapa banyak cara menulis {n} sebagai jumlah tiga bilangan prima yang berbeda? Urutan penjumlahan "
            f"tidak diperhatikan.")
    pengecoh = pengecoh_angka([(hasil * 6, "menghitung semua urutan penjumlahan"), (hasil + 1, "salah hitung"),
                               (hasil - 1, "melewatkan satu cara"), (hasil * 2, "salah hitung"),
                               (hasil + 3, "salah hitung")])
    langkah = [f"Prima yang kurang dari {n}: {_daftar_angka(_saring(n))}.",
               f"Pilih tiga prima berbeda dari kecil ke besar yang jumlahnya {n}: "
               f"{'; '.join(f'{a} + {b} + {c}' for a, b, c in tiga)}.",
               f"Jadi ada {hasil} cara."]
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_jumlah_prima(p: Mapping) -> str:
    n = p["n"]
    if p["bentuk"] == 0:
        himpunan = {tuple(sorted((a, b))) for a in range(2, n) for b in range(2, n)
                    if a + b == n and _prima(a) and _prima(b)}
        return str(len(himpunan))
    if p["bentuk"] == 1:
        bisa = {m for m in range(1, n + 1)
                if any(_prima(a) and _prima(b) and a != b for a in range(2, m) for b in [m - a])}
        return str(len(bisa))
    himpunan = {tuple(sorted(t)) for t in combinations([x for x in range(2, n) if _prima(x)], 3)
                if sum(t) == n}
    return str(len(himpunan))


def _sampler_jumlah_prima_aman(rng) -> Dict:
    p = _sampler_jumlah_prima(rng)
    minimal = 2 if p["bentuk"] == 0 else 1
    if int(_verifikator_jumlah_prima(p)) < minimal:
        raise C.ParameterTidakSah("terlalu sedikit cara")
    return p


daftar("bil_jumlah_prima", TOPIK, 2, _sampler_jumlah_prima_aman, _inti_jumlah_prima, _verifikator_jumlah_prima)


# --- osn_bil_prima_paritas: persamaan dengan prima, dan memilih dua kartu prima berjumlah ganjil/genap ----

def _sampler_prima_paritas(rng) -> Dict:
    bentuk = rng.randrange(3)
    if bentuk == 0:
        prima = _saring(30)
        k, a, b = rng.randint(2, 5), rng.choice(prima), rng.choice(prima)
        return {"bentuk": 0, "k": k, "n": k * a + b, "tanya": rng.randrange(3)}
    if bentuk == 1:
        return {"bentuk": 1, "m": rng.randint(12, 45), "tanya": rng.randrange(2)}
    return {"bentuk": 2, "n": rng.choice([x + 2 for x in _saring(70) if x > 2])}


def _akar_persamaan(k: int, n: int) -> List[Tuple[int, int]]:
    prima = set(_saring(n))
    return [(a, n - k * a) for a in sorted(prima) if (n - k * a) in prima]


def _inti_prima_paritas(p: Mapping) -> Inti:
    if p["bentuk"] == 0:
        k, n, tanya = p["k"], p["n"], p["tanya"]
        (a, b), = _akar_persamaan(k, n)
        kunci = (a, b, a + b)[tanya]
        yang = ("a", "b", "a + b")[tanya]
        teks = f"a dan b adalah bilangan prima yang memenuhi {k} x a + b = {n}. Berapakah nilai {yang}?"
        pengecoh = pengecoh_angka([((b, a, a * b)[tanya], "tertukar nilai a dan b"), (a + b + k, "salah hitung"),
                                   (kunci + 1, "salah hitung"), (a * k, "memakai k x a"), (n - a, "salah hitung")])
        awal = (f"Satu-satunya bilangan prima genap adalah 2, jadi paritas {n} ({'ganjil' if n % 2 else 'genap'}) "
                f"membantu menebak mana yang bernilai 2; lalu semua kemungkinan a diperiksa.")
        coba = "; ".join(f"a = {x}: b = {n - k * x}{'' if _prima(n - k * x) else ' (bukan prima)'}"
                         for x in _saring((n - 2) // k))
        langkah = [awal, f"Coba setiap prima a: {coba}.", f"Satu-satunya yang cocok a = {a} dan b = {b}.",
                   f"Jadi {yang} = {kunci}."]
        return Inti(teks, str(kunci), pengecoh, langkah)
    if p["bentuk"] == 1:
        m, tanya = p["m"], p["tanya"]
        prima = _saring(m)
        ganjil = len(prima) - 1
        hasil = ganjil if tanya == 0 else comb(ganjil, 2)
        sifat = "ganjil" if tanya == 0 else "genap"
        teks = (f"Ada kartu-kartu bernomor semua bilangan prima yang tidak lebih dari {m}, masing-masing satu kartu. "
                f"Dua kartu diambil sekaligus. Berapa banyak pasangan kartu yang jumlah nomornya {sifat}?")
        lawan = comb(ganjil, 2) if tanya == 0 else ganjil
        pengecoh = pengecoh_angka([(lawan, "tertukar antara jumlah ganjil dan genap"), (comb(len(prima), 2), "menghitung semua pasangan"),
                                   (hasil + 1, "salah hitung"), (hasil - 1, "salah hitung"), (len(prima), "menghitung banyak kartu")])
        awal = f"Kartu: {_daftar_angka(prima)}; yang genap hanya 2, selebihnya ganjil ({ganjil} kartu ganjil)."
        if tanya == 0:
            langkah = [awal, "Jumlah dua bilangan ganjil selalu genap, jadi jumlah ganjil harus memuat kartu 2.",
                       f"Kartu 2 berpasangan dengan salah satu dari {ganjil} kartu ganjil: {ganjil} pasangan.",
                       f"Jadi jawabannya {hasil}."]
        else:
            langkah = [awal, "Jumlah genap berarti kedua kartu ganjil (kartu 2 ditambah ganjil selalu ganjil).",
                       f"Memilih 2 dari {ganjil} kartu ganjil: {ganjil} x {ganjil - 1} : 2 = {hasil} pasangan.",
                       f"Jadi jawabannya {hasil}."]
        return Inti(teks, str(hasil), pengecoh, langkah)
    n = p["n"]
    hasil = 2 * (n - 2)
    teks = f"Dua bilangan prima jumlahnya {n}. Berapakah hasil kali kedua bilangan prima itu?"
    pengecoh = pengecoh_angka([(n - 2, "menjawab bilangan prima yang besar"), (n * 2, "mengalikan jumlah dengan 2"),
                               (hasil + 2, "salah hitung"), (hasil - 2, "salah hitung"), (n, "menjawab jumlahnya")])
    langkah = [f"{n} ganjil, sedangkan jumlah dua bilangan ganjil selalu genap; jadi salah satunya genap.",
               "Satu-satunya bilangan prima genap adalah 2.",
               f"Bilangan yang satu lagi {n} - 2 = {n - 2}, dan memang prima.",
               f"Hasil kali = 2 x {n - 2} = {hasil}."]
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_prima_paritas(p: Mapping) -> str:
    if p["bentuk"] == 0:
        k, n = p["k"], p["n"]
        calon = {(a, b) for a, b in product(range(2, n), repeat=2) if k * a + b == n and _prima(a) and _prima(b)}
        (a, b), = calon
        return str((a, b, a + b)[p["tanya"]])
    if p["bentuk"] == 1:
        kartu = [x for x in range(2, p["m"] + 1) if _prima(x)]
        pas = [(x, y) for x, y in combinations(kartu, 2) if (x + y) % 2 == (1 if p["tanya"] == 0 else 0)]
        return str(len(pas))
    hasil = {a * b for a, b in product(range(2, p["n"]), repeat=2) if a + b == p["n"] and _prima(a) and _prima(b)}
    (satu,) = hasil
    return str(satu)


def _sampler_prima_paritas_aman(rng) -> Dict:
    p = _sampler_prima_paritas(rng)
    if p["bentuk"] == 0 and len(_akar_persamaan(p["k"], p["n"])) != 1:
        raise C.ParameterTidakSah("jawaban tidak tunggal")
    if p["bentuk"] == 2 and not _prima(p["n"] - 2):
        raise C.ParameterTidakSah("tidak ada pasangan")
    return p


daftar("bil_prima_paritas", TOPIK, 2, _sampler_prima_paritas_aman, _inti_prima_paritas, _verifikator_prima_paritas)


# --- osn_bil_bagi_bertingkat: bilangan empat angka ABCD dengan AB, ABC, ABCD habis dibagi ------------

_BAGI_AB = (3, 4, 5, 6, 8, 9)
_BAGI_ABC = (2, 3, 4, 5, 6, 7, 8)
_BAGI_ABCD = (3, 4, 5, 6, 7, 9)
_TANYA_BAGI = ("terbesar", "terkecil", "banyak")


def _sampler_bagi_bertingkat(rng) -> Dict:
    return {"a": rng.choice(_BAGI_AB), "b": rng.choice(_BAGI_ABC), "c": rng.choice(_BAGI_ABCD),
            "tanya": rng.randrange(3)}


def _cabang(a: int, b: int, c: int) -> List[Tuple[int, List[Tuple[int, List[int]]]]]:
    """Pohon pencarian: [(AB, [(ABC, [ABCD, ...]), ...]), ...] dari AB kecil ke besar (tanpa cabang kosong)."""
    pohon = []
    for ab in range(10, 100):
        if ab % a:
            continue
        tengah = []
        for abc in range(ab * 10, ab * 10 + 10):
            if abc % b:
                continue
            akhir = [x for x in range(abc * 10, abc * 10 + 10) if x % c == 0]
            tengah.append((abc, akhir))
        pohon.append((ab, tengah))
    return pohon


def _semua_bagi(a: int, b: int, c: int) -> List[int]:
    return [x for _, tengah in _cabang(a, b, c) for _, akhir in tengah for x in akhir]


def _hanya_syarat_ab(a: int, tanya: int) -> int:
    """Bilangan terbesar/terkecil bila hanya syarat AB yang diperiksa (jebakan: syarat ABC dan ABCD dilupakan)."""
    kelipatan = [x for x in range(10, 100) if x % a == 0]
    return max(kelipatan) * 100 + 99 if tanya == 0 else min(kelipatan) * 100


def _inti_bagi_bertingkat(p: Mapping) -> Inti:
    a, b, c, tanya = p["a"], p["b"], p["c"], p["tanya"]
    pohon = _cabang(a, b, c)
    semua = [x for _, tengah in pohon for _, akhir in tengah for x in akhir]
    urut = list(reversed(pohon)) if tanya == 0 else pohon
    teks = (f"Bilangan empat angka ABCD memenuhi: bilangan dua angka AB habis dibagi {a}, bilangan tiga angka ABC "
            f"habis dibagi {b}, dan ABCD habis dibagi {c}. ")
    syarat = [f"AB kelipatan {a}, ABC kelipatan {b}, ABCD kelipatan {c}."]
    if tanya == 2:
        hasil = len(semua)
        teks += "Berapa banyak bilangan ABCD yang memenuhi?"
        rincian = "; ".join(f"AB = {ab}: {sum(len(akhir) for _, akhir in tengah)}" for ab, tengah in pohon
                            if any(akhir for _, akhir in tengah))
        langkah = syarat + [f"Hitung per pasangan angka depan AB (yang punya kelanjutan): {rincian}.",
                            f"Jumlahnya {hasil} bilangan."]
        pengecoh = pengecoh_angka([(len(pohon), "hanya menghitung AB yang memenuhi"), (hasil + 1, "salah hitung"),
                                   (hasil - 1, "melewatkan satu bilangan"), (sum(1 for x in range(1000, 10000) if x % c == 0),
                                                                              "hanya memakai syarat terakhir"),
                                   (hasil * 2, "salah hitung")])
        return Inti(teks, str(hasil), pengecoh, langkah)
    hasil = (max if tanya == 0 else min)(semua)
    teks += f"Berapakah bilangan ABCD yang {_TANYA_BAGI[tanya]}?"
    gagal_ab = []
    for ab, tengah in urut:
        if any(akhir for _, akhir in tengah):
            break
        gagal_ab.append(ab)
    ab_terpilih = hasil // 100
    abc_terpilih = hasil // 10
    tengah_ab = dict(pohon)[ab_terpilih]
    urut_abc = list(reversed(tengah_ab)) if tanya == 0 else tengah_ab
    gagal_abc = []
    for abc, akhir in urut_abc:
        if akhir:
            break
        gagal_abc.append(abc)
    arah = "terbesar" if tanya == 0 else "terkecil"
    langkah = syarat + [f"Mulai dari AB {arah}: " + (f"{_daftar_angka(gagal_ab)} tidak punya kelanjutan, " if gagal_ab else "")
                        + f"AB = {ab_terpilih} dipilih."]
    langkah.append(f"ABC kelipatan {b} yang diawali {ab_terpilih}: "
                   + (f"{_daftar_angka(gagal_abc)} tidak punya ABCD yang cocok, " if gagal_abc else "")
                   + f"ABC = {abc_terpilih} dipilih.")
    langkah.append(f"ABCD kelipatan {c} yang diawali {abc_terpilih}: {_daftar_angka(dict(tengah_ab)[abc_terpilih])}; "
                   f"{arah} adalah {hasil}.")
    langkah.append(f"Jadi bilangan {arah} adalah {hasil}.")
    lain = (min if tanya == 0 else max)(semua)
    pengecoh = pengecoh_angka([(lain, "tertukar antara terbesar dan terkecil"),
                               (max(x for x in range(1000, 10000) if x % c == 0) if tanya == 0
                                else min(x for x in range(1000, 10000) if x % c == 0), "hanya memakai syarat terakhir"),
                               (_hanya_syarat_ab(a, tanya), "hanya memakai syarat AB"),
                               (hasil + c, "kelipatan berikutnya tanpa memeriksa syarat awal"),
                               (hasil - c, "kelipatan sebelumnya tanpa memeriksa syarat awal")])
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_bagi_bertingkat(p: Mapping) -> str:
    cocok = [n for n in range(1000, 10000)
             if int(str(n)[:2]) % p["a"] == 0 and int(str(n)[:3]) % p["b"] == 0 and n % p["c"] == 0]
    return str((max(cocok), min(cocok), len(cocok))[p["tanya"]])


def _sampler_bagi_bertingkat_aman(rng) -> Dict:
    p = _sampler_bagi_bertingkat(rng)
    banyak = len(_semua_bagi(p["a"], p["b"], p["c"]))
    if banyak < 3:
        raise C.ParameterTidakSah("terlalu sedikit bilangan yang memenuhi")
    return p


daftar("bil_bagi_bertingkat", TOPIK, 3, _sampler_bagi_bertingkat_aman, _inti_bagi_bertingkat, _verifikator_bagi_bertingkat)


# --- osn_bil_bulat_negatif: suhu, lantai bawah tanah, dan utang-tabungan (jawaban tetap positif) --------

_BENDA_UANG = ("tabungan", "dompet", "celengan")


def _sampler_bulat_negatif(rng) -> Dict:
    bentuk = rng.randrange(3)
    langkah = [rng.choice((-1, 1)) * rng.randint(2, 9) for _ in range(rng.randint(3, 4))]
    if bentuk == 0:
        return {"bentuk": 0, "awal": -rng.randint(2, 12), "langkah": langkah}
    if bentuk == 1:
        return {"bentuk": 1, "awal": -rng.randint(1, 4), "langkah": [abs(x) * (1 if i % 2 == 0 else -1)
                                                                     for i, x in enumerate(langkah[:3])]}
    return {"bentuk": 2, "awal": -rng.randint(10, 60), "langkah": [x * rng.randint(2, 5) for x in langkah],
            "nama": rng.randrange(len(C.NAMA_ANAK))}


def _lintasan(awal: int, langkah: List[int]) -> List[int]:
    nilai = [awal]
    for x in langkah:
        nilai.append(nilai[-1] + x)
    return nilai


def _teks_gerak(langkah: List[int], naik: str, turun: str, satuan: str) -> str:
    """Kalimat-kalimat perubahan berurutan (tiap kalimat berakhir titik)."""
    kata = ("Kemudian", "Lalu", "Setelah itu")
    bagian = [f"{'Terakhir' if i == len(langkah) - 1 else kata[i]} {naik if x > 0 else turun} {abs(x)} {satuan}."
              for i, x in enumerate(langkah)]
    return " ".join(bagian)


def _inti_bulat_negatif(p: Mapping) -> Inti:
    awal, langkah = p["awal"], list(p["langkah"])
    jalan = _lintasan(awal, langkah)
    akhir = jalan[-1]
    if p["bentuk"] == 0:
        hasil = max(jalan) - min(jalan)
        teks = (f"Suhu di puncak sebuah bukit pada pagi hari adalah {awal} derajat Celsius. "
                f"{_teks_gerak(langkah, 'suhu naik', 'suhu turun', 'derajat')} Berapa derajat selisih suhu tertinggi "
                f"dan suhu terendah yang tercatat hari itu (termasuk suhu pagi)?")
        pengecoh = pengecoh_angka([(abs(akhir - awal), "hanya membandingkan suhu pagi dan suhu akhir"),
                                   (sum(abs(x) for x in langkah), "menjumlah semua perubahan suhu"),
                                   (max(abs(x) for x in jalan), "menjawab suhu yang paling jauh dari nol"),
                                   (hasil + 2, "salah hitung"), (max(jalan) + abs(min(jalan)) + 1, "salah hitung")])
        urutan = " lalu ".join(str(x) for x in jalan)
        akhirnya = [f"Suhu berturut-turut: {urutan}.", f"Tertinggi {max(jalan)}, terendah {min(jalan)}.",
                    f"Selisih = {max(jalan)} - ({min(jalan)}) = {hasil} derajat."]
        return Inti(teks, str(hasil), pengecoh, akhirnya)
    if p["bentuk"] == 1:
        if akhir < 1:
            raise C.ParameterTidakSah("lift berakhir di bawah lantai dasar")
        hasil = akhir
        teks = (f"Lantai dasar sebuah gedung dihitung lantai 0; lantai bawah tanah dihitung negatif. Sebuah lift "
                f"berada di lantai {awal}. {_teks_gerak(langkah, 'lift naik', 'lift turun', 'lantai')} Di lantai berapa "
                f"lift berhenti sekarang?")
        pengecoh = pengecoh_angka([(abs(awal) + sum(langkah), "menganggap lantai awal bernilai positif"),
                                   (sum(abs(x) for x in langkah), "menjumlah semua perpindahan tanpa lantai awal"),
                                   (sum(langkah), "mengabaikan lantai awal"),
                                   (hasil - 1, "salah hitung"), (hasil + 1, "salah hitung")])
        urutan = " lalu ".join(str(x) for x in jalan)
        akhirnya = [f"Lantai berturut-turut: {urutan}.", f"Lift berhenti di lantai {hasil}."]
        return Inti(teks, str(hasil), pengecoh, akhirnya)
    if akhir < 1:
        raise C.ParameterTidakSah("saldo akhir tidak positif")
    hasil = akhir
    nama = nama_anak(p)
    benda = _BENDA_UANG[p["nama"] % len(_BENDA_UANG)]
    teks = (f"Saldo {benda} {nama} adalah {awal} ribu rupiah (tanda minus berarti ia berutang). "
            f"{_teks_gerak(langkah, 'ia menerima', 'ia membayar', 'ribu rupiah')} Berapa ribu rupiah saldo "
            f"{nama} sekarang?")
    pengecoh = pengecoh_angka([(abs(awal) + sum(langkah), "menganggap utang awal sebagai uang"),
                               (sum(langkah), "mengabaikan utang awal"),
                               (sum(x for x in langkah if x > 0), "hanya menghitung uang yang diterima"),
                               (hasil + 10, "salah hitung"), (hasil - 10, "salah hitung")])
    urutan = " lalu ".join(str(x) for x in jalan)
    akhirnya = [f"Saldo berturut-turut: {urutan}.", f"Saldo sekarang {hasil} ribu rupiah."]
    return Inti(teks, str(hasil), pengecoh, akhirnya)


def _verifikator_bulat_negatif(p: Mapping) -> str:
    jalan = list(accumulate([p["awal"]] + list(p["langkah"])))
    if p["bentuk"] == 0:
        return str(max(jalan) - min(jalan))
    return str(jalan[-1])


def _sampler_bulat_negatif_aman(rng) -> Dict:
    p = _sampler_bulat_negatif(rng)
    jalan = list(accumulate([p["awal"]] + list(p["langkah"])))
    if p["bentuk"] != 0 and jalan[-1] < 1:
        raise C.ParameterTidakSah("hasil akhir tidak positif")
    return p


daftar("bil_bulat_negatif", TOPIK, 1, _sampler_bulat_negatif_aman, _inti_bulat_negatif, _verifikator_bulat_negatif)
