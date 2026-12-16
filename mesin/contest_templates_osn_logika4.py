"""Template OSN gelombang 4: logika dua kelompok, logika lima bilangan (Kombinatorik), dan hasil bilangan negatif (Bilangan).

Disetujui Pemilik 17 Des 2026. Logika dua kelompok dan hasil negatif hanya pilihan ganda: kuncinya nama anak atau bilangan
bersatuan yang bisa negatif, sedangkan isian bank ini hanya menerima bilangan bulat positif. Verifikator mencoba semua
pembagian, semua pasangan anak-bilangan, atau berjalan satu langkah demi satu langkah pada garis bilangan.
"""
from __future__ import annotations

from itertools import accumulate, combinations, permutations, product
from typing import Dict, List, Mapping, Sequence, Tuple

import contest_core as C
from contest_templates_osn_dasar import Inti, daftar, pengecoh_angka

TOPIK = "kombinatorik"


def _irit(rng, petunjuk: Sequence[Sequence], cocok) -> List[List]:
    """Petunjuk tersisa setelah yang mubazir dibuang (urutan buang acak); cocok(daftar) = banyak jawaban yang memenuhi."""
    sisa = [list(pt) for pt in petunjuk]
    for pt in rng.sample(sisa, len(sisa)):
        tanpa = [x for x in sisa if x != pt]
        if cocok(tanpa) == 1:
            sisa = tanpa
    return sisa


# --- osn_kom_logika_kelompok: siapa saja di kelompok kecil (PG, jawaban nama) ------------------------------------------------

_TEMPAT = (("tinggal di", "RT 1", "RT 2"), ("naik", "mobil merah", "mobil biru"), ("masuk", "regu Elang", "regu Rajawali"),
           ("duduk di", "tenda A", "tenda B"))
_UKURAN_KELOMPOK = ((5, 2), (6, 2), (6, 3))     # (banyak anak, banyak anak di kelompok pertama)


def _benar_kelompok(pt: Sequence, satu: Sequence[int]) -> bool:
    """Petunjuk benar bila kelompok pertama = satu. Jenis: sama, beda, beda_dua (beda dari dua anak), satu/dua (letak langsung)."""
    di = [x in satu for x in pt[1:]]
    if pt[0] == "sama":
        return di[0] == di[1]
    if pt[0] == "kedua":
        return not di[0]
    if pt[0] == "pertama":
        return di[0]
    return all(x != di[0] for x in di[1:])


def _kelompok_cocok(n: int, k: int, petunjuk: Sequence[Sequence]) -> List[Tuple[int, ...]]:
    return [s for s in combinations(range(n), k) if all(_benar_kelompok(pt, s) for pt in petunjuk)]


def _sampler_kelompok(rng) -> Dict:
    n, k = rng.choice(_UKURAN_KELOMPOK)
    rahasia = tuple(sorted(rng.sample(range(n), k)))
    calon: List[List] = [["sama", a, b] for a, b in combinations(range(n), 2)]
    calon += [["beda", a, b] for a, b in combinations(range(n), 2)]
    calon += [["beda_dua", a, b, c] for a in range(n) for b, c in combinations([x for x in range(n) if x != a], 2)]
    if n == 2 * k:                                  # dua kelompok sama besar: perlu satu petunjuk letak supaya tidak bisa ditukar
        calon += [["pertama", a] for a in range(n)] + [["kedua", a] for a in range(n)]
    benar = [pt for pt in calon if _benar_kelompok(pt, rahasia)]
    petunjuk = rng.sample(benar, 5)
    if len(_kelompok_cocok(n, k, petunjuk)) != 1:
        raise C.ParameterTidakSah("pembagian tidak tunggal")
    petunjuk = _irit(rng, petunjuk, lambda d: len(_kelompok_cocok(n, k, d)))
    if len(petunjuk) < 2:
        raise C.ParameterTidakSah("petunjuk terlalu sedikit")
    return {"n": n, "k": k, "anak": rng.sample(range(len(C.NAMA_ANAK)), n), "petunjuk": petunjuk, "tempat": rng.randrange(len(_TEMPAT))}


def _dan(nama: Sequence[str]) -> str:
    return nama[0] if len(nama) == 1 else f"{', '.join(nama[:-1])}{',' if len(nama) > 2 else ''} dan {nama[-1]}"


def _kalimat_kelompok(pt: Sequence, nama: Sequence[str], tempat: Sequence[str]) -> str:
    kerja, satu, dua = tempat
    jenis = satu.split()[0]                       # RT, mobil, regu, tenda
    a = nama[pt[1]]
    if pt[0] in ("pertama", "kedua"):
        return f"{a} {kerja} {satu if pt[0] == 'pertama' else dua}."
    if pt[0] == "sama":
        return f"{a} dan {nama[pt[2]]} {kerja} {jenis} yang sama."
    lain = " dan ".join(nama[x] for x in pt[2:])
    return f"{a} {kerja} {jenis} yang berbeda dengan {lain}."


def _inti_kelompok(p: Mapping) -> Inti:
    n, k, petunjuk, tempat = p["n"], p["k"], p["petunjuk"], _TEMPAT[p["tempat"]]
    nama = [C.NAMA_ANAK[i] for i in p["anak"]]
    kerja, satu, dua = tempat
    (jawab,) = _kelompok_cocok(n, k, petunjuk)
    kalimat = [_kalimat_kelompok(pt, nama, tempat) for pt in petunjuk]
    teks = (f"{_dan(nama)} dibagi dua: {k} anak {kerja} {satu} dan {n - k} anak {kerja} {dua}. Petunjuk: "
            + " ".join(f"({i}) {x}" for i, x in enumerate(kalimat, start=1)) + f" Siapa saja yang {kerja} {satu}?")
    tulis = lambda s: _dan([nama[i] for i in s])      # noqa: E731
    kunci = tulis(jawab)
    langkah, sisa = [f"Ada {len(list(combinations(range(n), k)))} cara memilih {k} anak untuk {satu}."], list(combinations(range(n), k))
    for i, pt in enumerate(petunjuk, start=1):
        sisa = [s for s in sisa if _benar_kelompok(pt, s)]
        rinci = f": {'; '.join(tulis(s) for s in sisa)}" if len(sisa) <= 4 else ""
        langkah.append(f"Setelah petunjuk ({i}) tersisa {len(sisa)} kemungkinan{rinci}.")
    langkah.append(f"Jadi yang {kerja} {satu} adalah {kunci}.")
    # dahulukan pilihan yang melanggar sedikit petunjuk dan paling mirip dengan jawaban
    langgar = sorted((sum(not _benar_kelompok(pt, s) for pt in petunjuk), -len(set(s) & set(jawab)), s)
                     for s in combinations(range(n), k) if s != jawab)
    pengecoh = [C.Pengecoh(tulis(s), "melanggar petunjuk " + " dan ".join(
        f"({i})" for i, pt in enumerate(petunjuk, start=1) if not _benar_kelompok(pt, s))) for *_, s in langgar]
    return Inti(teks, kunci, pengecoh, langkah)


def _verifikator_kelompok(p: Mapping) -> str:
    """Beri tiap anak label 1 atau 2 dengan semua cara; petunjuk diperiksa lewat label, bukan lewat himpunan."""
    cocok = []
    for label in product((1, 2), repeat=p["n"]):
        if label.count(1) != p["k"]:
            continue
        sah = True
        for jenis, a, *lain in p["petunjuk"]:
            if jenis in ("pertama", "kedua"):
                sah = sah and label[a] == (1 if jenis == "pertama" else 2)
            elif jenis == "sama":
                sah = sah and label[a] == label[lain[0]]
            else:
                sah = sah and all(label[a] + label[b] == 3 for b in lain)
        if sah:
            cocok.append([C.NAMA_ANAK[i] for i, x in zip(p["anak"], label) if x == 1])
    if len(cocok) != 1:
        raise AssertionError("pembagian kelompok tidak tunggal")
    nama = cocok[0]
    return " dan ".join(nama) if len(nama) == 2 else ", ".join(nama[:-1]) + ", dan " + nama[-1]


daftar("kom_logika_kelompok", TOPIK, 2, _sampler_kelompok, _inti_kelompok, _verifikator_kelompok, isian=False)


# --- osn_kom_logika_nilai: lima anak, lima bilangan berbeda, petunjuk membuat pasangannya tunggal ----------------------------

_BANYAK_NILAI = 5
_BENDA_NILAI = ("kelereng", "stiker", "perangko", "kartu", "buku")
_RENTANG_NILAI = (8, 60)
_JENIS_NILAI = ("lebih", "selisih", "jumlah", "ganjil", "genap", "bukan_terbanyak", "bukan_tersedikit")


def _benar_nilai(pt: Sequence, v: Sequence[int]) -> bool:
    """Petunjuk terhadap v[anak] = banyak benda. Petunjuk: [jenis, a, b, bilangan] (b atau bilangan 0 bila tidak dipakai)."""
    jenis, a, b, x = pt
    if jenis == "lebih":
        return v[a] > v[b]
    if jenis == "selisih":
        return v[a] - v[b] == x
    if jenis == "jumlah":
        return v[a] + v[b] == x
    if jenis in ("ganjil", "genap"):
        return v[a] % 2 == (jenis == "ganjil")
    return v[a] != (max(v) if jenis == "bukan_terbanyak" else min(v))


def _nilai_cocok(bilangan: Sequence[int], petunjuk: Sequence[Sequence]) -> List[Tuple[int, ...]]:
    return [v for v in permutations(bilangan) if all(_benar_nilai(pt, v) for pt in petunjuk)]


def _sampler_nilai(rng) -> Dict:
    bilangan = sorted(rng.sample(range(_RENTANG_NILAI[0], _RENTANG_NILAI[1] + 1), _BANYAK_NILAI))
    rahasia = rng.sample(bilangan, _BANYAK_NILAI)
    petunjuk: List[List] = []
    for _ in range(rng.randint(4, 6)):
        jenis, (a, b) = rng.choice(_JENIS_NILAI), rng.sample(range(_BANYAK_NILAI), 2)
        if jenis in ("lebih", "selisih") and rahasia[a] < rahasia[b]:
            a, b = b, a
        x = {"selisih": rahasia[a] - rahasia[b], "jumlah": rahasia[a] + rahasia[b]}.get(jenis, 0)
        pt = [jenis, a, b if jenis in ("lebih", "selisih", "jumlah") else 0, x]
        if not _benar_nilai(pt, rahasia):
            raise C.ParameterTidakSah("petunjuk acak tidak benar")
        petunjuk = petunjuk + [pt] if pt not in petunjuk else petunjuk
    if len(_nilai_cocok(bilangan, petunjuk)) != 1:
        raise C.ParameterTidakSah("pasangan anak dan bilangan tidak tunggal")
    petunjuk = _irit(rng, petunjuk, lambda d: len(_nilai_cocok(bilangan, d)))
    if len(petunjuk) < 3:
        raise C.ParameterTidakSah("petunjuk terlalu sedikit")
    tanya = rng.sample(range(_BANYAK_NILAI), rng.choice((1, 2)))
    if any(len({sum(v[i] for i in tanya) for v in _nilai_cocok(bilangan, [pt])}) == 1 for pt in petunjuk):
        raise C.ParameterTidakSah("jawaban terbaca dari satu petunjuk")
    return {"bilangan": bilangan, "anak": rng.sample(range(len(C.NAMA_ANAK)), _BANYAK_NILAI), "petunjuk": petunjuk, "tanya": sorted(tanya),
            "benda": rng.randrange(len(_BENDA_NILAI))}


def _kalimat_nilai(pt: Sequence, nama: Sequence[str], benda: str) -> str:
    jenis, a, b, x = pt[0], nama[pt[1]], nama[pt[2]], pt[3]
    return {"lebih": f"{benda.capitalize()} {a} lebih banyak daripada {benda} {b}.",
            "selisih": f"{benda.capitalize()} {a} lebih banyak {x} daripada {benda} {b}.",
            "jumlah": f"Jumlah {benda} {a} dan {b} adalah {x}.",
            "ganjil": f"Banyak {benda} {a} bilangan ganjil.", "genap": f"Banyak {benda} {a} bilangan genap.",
            "bukan_terbanyak": f"{benda.capitalize()} {a} bukan yang paling banyak.",
            "bukan_tersedikit": f"{benda.capitalize()} {a} bukan yang paling sedikit."}[jenis]


def _urut_penjelasan(bilangan: Sequence[int], petunjuk: Sequence[Sequence]) -> List[Tuple[int, List[Tuple[int, ...]]]]:
    """[(nomor petunjuk, semua kemungkinan tersisa)] mulai dari petunjuk yang paling mempersempit."""
    hasil, pakai, sisa = [], [], list(range(len(petunjuk)))
    while sisa:
        i = min(sisa, key=lambda j: (len(_nilai_cocok(bilangan, pakai + [petunjuk[j]])), j))
        pakai, sisa = pakai + [petunjuk[i]], [j for j in sisa if j != i]
        hasil.append((i + 1, _nilai_cocok(bilangan, pakai)))
    return hasil



def _rincian_petunjuk(nama: Sequence[str], urut: Sequence[Tuple[int, List[Tuple[int, ...]]]]) -> str:
    """Tiap petunjuk: banyak kemungkinan tersisa dan anak yang bilangannya baru saja pasti."""
    bagian, pasti = [], set()
    for nomor, sisa in urut:
        baru = [i for i in range(len(nama)) if i not in pasti and len({v[i] for v in sisa}) == 1]
        pasti = pasti | set(baru)
        tambah = f", pasti {_dan([f'{nama[i]} {sisa[0][i]}' for i in baru])}" if baru else ""
        bagian.append(f"setelah petunjuk ({nomor}) ada {len(sisa)}{tambah}")
    return "; ".join(bagian)


def _inti_nilai(p: Mapping) -> Inti:
    nama, bilangan, petunjuk, tanya = [C.NAMA_ANAK[i] for i in p["anak"]], p["bilangan"], p["petunjuk"], p["tanya"]
    benda = _BENDA_NILAI[p["benda"]]
    (v,) = _nilai_cocok(bilangan, petunjuk)
    kunci = sum(v[i] for i in tanya)
    soal = f"Berapa banyak {benda} {nama[tanya[0]]}?" if len(tanya) == 1 else f"Berapa jumlah {benda} {_dan([nama[i] for i in tanya])}?"
    teks = (f"{_dan(nama)} masing-masing memiliki {benda}. Banyaknya {_dan([str(x) for x in bilangan])}, tetapi belum diketahui milik siapa. "
            f"Petunjuk: " + " ".join(f"({i}) {_kalimat_nilai(pt, nama, benda)}" for i, pt in enumerate(petunjuk, start=1)) + f" {soal}")
    urut = _urut_penjelasan(bilangan, petunjuk)
    langkah = ["Buat tabel anak dan bilangan, lalu mulai dari petunjuk yang paling mempersempit.",
               f"Kemungkinan yang tersisa: {_rincian_petunjuk(nama, urut)}.",
               "Jadi semuanya: " + ", ".join(f"{n} {x}" for n, x in zip(nama, v)) + "."]
    langkah.append(f"{nama[tanya[0]]} memiliki {kunci} {benda}." if len(tanya) == 1
                   else f"Jumlahnya {' + '.join(str(v[i]) for i in tanya)} = {kunci}.")
    if len(tanya) == 1:
        lain = [(x, f"memberikan bilangan milik {n}") for n, x in zip(nama, v) if x != kunci]
        pengecoh = pengecoh_angka(sorted(lain, key=lambda y: abs(y[0] - kunci)))
    else:
        salah = sorted({a + b for a, b in combinations(bilangan, 2)} - {kunci}, key=lambda y: (abs(y - kunci), y))
        pengecoh = pengecoh_angka([(x, "salah memasangkan anak dengan bilangannya") for x in salah])
    return Inti(teks, str(kunci), pengecoh, langkah)


def _verifikator_nilai(p: Mapping) -> str:
    """Pasangkan anak satu demi satu; petunjuk diperiksa ulang dari urutan besar bilangan (bukan lewat _benar_nilai)."""
    bilangan, jawab = p["bilangan"], []
    for susun in permutations(range(_BANYAK_NILAI)):          # susun[anak] = peringkat dari yang tersedikit
        punya = {anak: bilangan[r] for anak, r in enumerate(susun)}
        periksa = {"lebih": lambda a, b, x: susun[a] > susun[b], "selisih": lambda a, b, x: punya[a] == punya[b] + x,
                   "jumlah": lambda a, b, x: x - punya[a] == punya[b], "ganjil": lambda a, b, x: punya[a] & 1 == 1,
                   "genap": lambda a, b, x: punya[a] & 1 == 0, "bukan_terbanyak": lambda a, b, x: susun[a] < _BANYAK_NILAI - 1,
                   "bukan_tersedikit": lambda a, b, x: susun[a] > 0}
        if all(periksa[jenis](a, b, x) for jenis, a, b, x in p["petunjuk"]):
            jawab.append(sum(punya[i] for i in p["tanya"]))
    if len(jawab) != 1:
        raise AssertionError("pasangan anak dan bilangan tidak tunggal")
    return str(jawab[0])


daftar("kom_logika_nilai", TOPIK, 3, _sampler_nilai, _inti_nilai, _verifikator_nilai)


# --- osn_bil_hasil_negatif: jawaban bisa bilangan negatif (PG, kunci bersatuan) -------------------------------------------------

_LATAR_NEGATIF = (
    {"awal": "Suhu di puncak gunung mula-mula {x} derajat Celsius.", "rahasia": "Suhu di puncak gunung mula-mula tidak tercatat.",
     "naik": "suhu naik", "turun": "suhu turun", "gerak": "derajat", "depan": "", "belakang": " derajat Celsius",
     "akhir": "Berapa suhu di puncak gunung sekarang?", "semula": "Sekarang suhunya {x} derajat Celsius. Berapa suhu mula-mula?"},
    {"awal": "Di sebuah gedung, lantai dasar bernomor 0 dan lantai bawah tanah bernomor negatif. Lift mula-mula di lantai {x}.",
     "rahasia": "Di sebuah gedung, lantai dasar bernomor 0 dan lantai bawah tanah bernomor negatif. Lift mula-mula di suatu lantai.",
     "naik": "lift naik", "turun": "lift turun", "gerak": "lantai", "depan": "lantai ", "belakang": "",
     "akhir": "Di lantai berapa lift sekarang?", "semula": "Sekarang lift di lantai {x}. Di lantai berapa lift mula-mula?"},
    {"awal": "Seekor katak melompat pada garis bilangan, mulai dari bilangan {x}.",
     "rahasia": "Seekor katak melompat pada garis bilangan, mulai dari suatu bilangan.",
     "naik": "ia melompat ke kanan", "turun": "ia melompat ke kiri", "gerak": "satuan", "depan": "bilangan ", "belakang": "",
     "akhir": "Di bilangan berapa katak itu sekarang?", "semula": "Sekarang katak itu di bilangan {x}. Dari bilangan berapa ia mulai?"},
)
_KATA_GERAK = ("Pertama,", "Lalu", "Kemudian", "Setelah itu")
_PELUANG_NEGATIF = 0.7     # sebagian jawaban tetap positif supaya tanda jawaban tidak bisa ditebak


def _sampler_negatif(rng) -> Dict:
    awal = rng.randint(-9, 12)
    langkah = [rng.choice((-1, 1)) * rng.randint(2, 12) for _ in range(rng.randint(2, 4))]
    p = {"model": rng.choice(("akhir", "semula")), "latar": rng.randrange(len(_LATAR_NEGATIF)), "awal": awal, "langkah": langkah}
    jawab = awal + sum(langkah) if p["model"] == "akhir" else awal
    if jawab == 0 or awal == 0 or sum(langkah) == 0 or awal + sum(langkah) == 0 or len({x > 0 for x in langkah}) < 2:
        raise C.ParameterTidakSah("jawaban nol atau langkah searah semua")
    if jawab > 0 and rng.random() < _PELUANG_NEGATIF:
        raise C.ParameterTidakSah("perbanyak jawaban negatif")
    if p["latar"] == 1 and min(accumulate([awal] + langkah)) < -12:
        raise C.ParameterTidakSah("lantai bawah tanah terlalu dalam")
    return p


def _inti_negatif(p: Mapping) -> Inti:
    latar, awal, langkah = _LATAR_NEGATIF[p["latar"]], p["awal"], p["langkah"]
    akhir = awal + sum(langkah)
    tulis = lambda x: f"{latar['depan']}{x}{latar['belakang']}"      # noqa: E731
    gerak = " ".join(f"{_KATA_GERAK[i]} {latar['naik'] if x > 0 else latar['turun']} {abs(x)} {latar['gerak']}." for i, x in enumerate(langkah))
    if p["model"] == "akhir":
        hasil = akhir
        teks = f"{latar['awal'].format(x=awal)} {gerak} {latar['akhir']}"
        jalan = list(accumulate([awal] + list(langkah)))
        hitung = [f"{a} {'+' if x > 0 else '-'} {abs(x)} = {b}" for a, x, b in zip(jalan, langkah, jalan[1:])]
        uraian = ["Naik atau ke kanan berarti ditambah, turun atau ke kiri berarti dikurangi.", "Berturut-turut: " + "; ".join(hitung) + "."]
        khas = [(-hasil, "salah menulis tanda bilangan"), (abs(awal) + sum(langkah), "menganggap bilangan awal positif"),
                (sum(langkah), "mengabaikan bilangan awal"), (awal - sum(langkah), "menukar naik dan turun")]
    else:
        hasil = awal
        teks = f"{latar['rahasia']} {gerak} {latar['semula'].format(x=akhir)}"
        mundur = list(accumulate([akhir] + [-x for x in reversed(langkah)]))
        hitung = [f"{a} {'-' if x > 0 else '+'} {abs(x)} = {b}" for a, x, b in zip(mundur, reversed(langkah), mundur[1:])]
        uraian = ["Kerjakan mundur dari keadaan sekarang: yang naik dikurangi kembali, yang turun ditambah kembali.",
                  "Berturut-turut: " + "; ".join(hitung) + "."]
        khas = [(akhir + sum(langkah), "mengulang gerakan maju, padahal harus mundur"), (-hasil, "salah menulis tanda bilangan"),
                (-sum(langkah), "mengabaikan keadaan sekarang"), (akhir - langkah[-1], "hanya membatalkan gerakan terakhir")]
    khas += [(hasil + 1, "salah hitung satu"), (hasil - 1, "salah hitung satu")]
    pengecoh = [C.Pengecoh(tulis(x), alasan) for x, alasan in khas]
    return Inti(teks, tulis(hasil), pengecoh, uraian + [f"Jawabannya {tulis(hasil)}."])


def _verifikator_negatif(p: Mapping) -> str:
    """Model akhir: melangkah satu demi satu pada garis bilangan. Model semula: coba semua bilangan awal."""
    def jalan(x: int) -> int:
        for langkah in p["langkah"]:
            for _ in range(abs(langkah)):
                x = x + 1 if langkah > 0 else x - 1
        return x
    hasil = jalan(p["awal"])
    if p["model"] == "semula":
        (hasil,) = [x for x in range(-99, 100) if jalan(x) == p["awal"] + sum(p["langkah"])]
    return (f"{hasil} derajat Celsius", f"lantai {hasil}", f"bilangan {hasil}")[p["latar"]]


daftar("bil_hasil_negatif", "bilangan", 2, _sampler_negatif, _inti_negatif, _verifikator_negatif, isian=False)
