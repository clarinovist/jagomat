"""Template OSN topik Kombinatorik gelombang 3 (bank `osn`): memilih tim dengan pasangan terlarang, duduk melingkar,
jalur terpendek di kisi dengan titik terlarang atau wajib lewat, dan logika urutan berdiri (jawaban tunggal).

Keputusan Pemilik 16 Des 2026 (tambahan jenis untuk kelas 4-6). Teks buatan Jagomat. Verifikator mencacah semua
kemungkinan (kombinasi, permutasi, DP kisi) dengan cara yang berbeda dari rumus pembangun soal.
"""
from __future__ import annotations

from itertools import combinations, permutations
from math import comb, factorial
from typing import Dict, List, Mapping, Sequence, Tuple

import contest_core as C
from contest_templates_osn_dasar import Inti, daftar, nama_anak, pengecoh_angka

TOPIK = "kombinatorik"


def _nama_lain(p: Mapping, geser: int) -> str:
    return C.NAMA_ANAK[(p["nama"] + geser) % len(C.NAMA_ANAK)]


# --- osn_kom_pilih_larang: memilih tim, dua anak tertentu tidak boleh bersama (atau harus bersama) ------

def _sampler_pilih_larang(rng) -> Dict:
    n = rng.randint(5, 11)
    return {"bentuk": rng.randrange(2), "n": n, "k": rng.randint(3, min(5, n - 2)), "nama": rng.randrange(len(C.NAMA_ANAK))}


def _inti_pilih_larang(p: Mapping) -> Inti:
    n, k = p["n"], p["k"]
    a, b = nama_anak(p), _nama_lain(p, 7)
    total = comb(n, k)
    bersama = comb(n - 2, k - 2)
    if p["bentuk"] == 0:
        hasil = total - bersama
        teks = (f"Dari {n} anak akan dipilih {k} anak untuk menjadi satu tim. {a} dan {b} sedang bertengkar sehingga "
                f"tidak boleh masuk tim bersama-sama (satu boleh masuk, atau tidak keduanya). Berapa banyak tim "
                f"berbeda yang dapat dibentuk?")
        pengecoh = pengecoh_angka([(total, "lupa larangan"), (bersama, "menghitung tim yang justru memuat keduanya"),
                                   (total - 2 * bersama, "mengurangi dua kali"), (comb(n - 2, k), "membuang kedua anak sama sekali"),
                                   (hasil + n, "salah hitung")])
        langkah = [f"Semua tim tanpa larangan: memilih {k} dari {n} ada {total} cara.",
                   f"Tim yang memuat {a} dan {b} sekaligus: pilih {k - 2} anak lain dari {n - 2} anak, ada {bersama} cara.",
                   f"Tim yang boleh = {total} - {bersama} = {hasil}."]
        return Inti(teks, str(hasil), pengecoh, langkah)
    tanpa = comb(n - 2, k)
    hasil = bersama + tanpa
    teks = (f"Dari {n} anak akan dipilih {k} anak untuk menjadi satu tim. {a} dan {b} bersahabat dan tidak mau "
            f"terpisah: keduanya masuk tim bersama-sama atau keduanya tidak masuk. Berapa banyak tim berbeda yang "
            f"dapat dibentuk?")
    pengecoh = pengecoh_angka([(total, "lupa syarat sahabat"), (bersama, "hanya menghitung tim yang memuat keduanya"),
                               (tanpa, "hanya menghitung tim yang tidak memuat keduanya"),
                               (total - bersama, "menghitung kebalikannya"), (hasil + n, "salah hitung")])
    langkah = [f"Kasus 1, keduanya masuk: pilih {k - 2} anak lain dari {n - 2} anak, ada {bersama} cara.",
               f"Kasus 2, keduanya tidak masuk: pilih {k} anak dari {n - 2} anak lain, ada {tanpa} cara.",
               f"Jumlah = {bersama} + {tanpa} = {hasil}."]
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_pilih_larang(p: Mapping) -> str:
    banyak = 0
    for tim in combinations(range(p["n"]), p["k"]):
        keduanya = 0 in tim and 1 in tim
        tidak_ada = 0 not in tim and 1 not in tim
        banyak += (not keduanya) if p["bentuk"] == 0 else (keduanya or tidak_ada)
    return str(banyak)


daftar("kom_pilih_larang", TOPIK, 2, _sampler_pilih_larang, _inti_pilih_larang, _verifikator_pilih_larang)


# --- osn_kom_duduk_melingkar: n anak duduk mengelilingi meja bundar -------------------------------------

def _sampler_duduk_melingkar(rng) -> Dict:
    return {"bentuk": rng.randrange(3), "n": rng.randint(4, 7), "nama": rng.randrange(len(C.NAMA_ANAK))}


def _inti_duduk_melingkar(p: Mapping) -> Inti:
    n = p["n"]
    a, b = nama_anak(p), _nama_lain(p, 9)
    dasar = factorial(n - 1)
    dekat = 2 * factorial(n - 2)
    teks = (f"{n} anak duduk mengelilingi sebuah meja bundar dengan kursi yang sama. Dua susunan dianggap sama bila "
            f"yang satu dapat diperoleh dari yang lain dengan memutar seluruh anak. ")
    if p["bentuk"] == 0:
        hasil = dasar
        teks += "Berapa banyak susunan duduk yang berbeda?"
        pengecoh = pengecoh_angka([(factorial(n), "menganggap putaran sebagai susunan berbeda"), (dasar // 2, "membagi dua tanpa alasan"),
                                   (factorial(n - 2), "salah menetapkan satu anak"), (hasil + n, "salah hitung"),
                                   (n * (n - 1), "salah rumus")])
        langkah = [f"Tetapkan satu anak di satu kursi untuk menghilangkan putaran. Sisanya {n - 1} anak menempati {n - 1} "
                   f"kursi lain: {n - 1}! cara.", f"{' x '.join(str(n - 1 - i) for i in range(n - 1))} = {hasil}."]
        return Inti(teks, str(hasil), pengecoh, langkah)
    if p["bentuk"] == 1:
        hasil = dekat
        teks += f"Jika {a} dan {b} harus duduk bersebelahan, berapa banyak susunan duduk yang berbeda?"
        pengecoh = pengecoh_angka([(factorial(n - 2), "lupa kedua anak dalam blok bisa bertukar"), (dasar, "lupa syarat bersebelahan"),
                                   (dekat * 2, "menghitung pertukaran dua kali"), (hasil + n, "salah hitung"),
                                   (factorial(n - 1) * 2, "menganggap berjajar, bukan melingkar")])
        langkah = [f"Anggap {a} dan {b} satu blok: ada {n - 1} benda mengelilingi meja, {factorial(n - 2)} susunan.",
                   f"Dalam blok keduanya dapat bertukar tempat: 2 x {factorial(n - 2)} = {hasil}."]
        return Inti(teks, str(hasil), pengecoh, langkah)
    hasil = dasar - dekat
    teks += f"Jika {a} dan {b} tidak boleh duduk bersebelahan, berapa banyak susunan duduk yang berbeda?"
    pengecoh = pengecoh_angka([(dekat, "menghitung yang bersebelahan"), (dasar, "lupa syarat"), (dasar - factorial(n - 2), "lupa pertukaran dalam blok"),
                               (hasil + n, "salah hitung"), (factorial(n) - 2 * factorial(n - 1), "menganggap berjajar, bukan melingkar")])
    langkah = [f"Semua susunan melingkar: {n - 1}! = {dasar}.",
               f"Yang bersebelahan: anggap satu blok, 2 x {factorial(n - 2)} = {dekat}.",
               f"Yang tidak bersebelahan = {dasar} - {dekat} = {hasil}."]
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_duduk_melingkar(p: Mapping) -> str:
    n = p["n"]
    sah = set()
    for susun in permutations(range(n)):
        awal = susun.index(0)
        putar = susun[awal:] + susun[:awal]          # bentuk baku: anak 0 selalu di depan
        letak = {anak: i for i, anak in enumerate(putar)}
        selisih = abs(letak[0] - letak[1])
        dekat = selisih in (1, n - 1)                # bersebelahan juga melewati ujung meja
        if p["bentuk"] == 0 or (p["bentuk"] == 1 and dekat) or (p["bentuk"] == 2 and not dekat):
            sah.add(putar)
    return str(len(sah))


daftar("kom_duduk_melingkar", TOPIK, 2, _sampler_duduk_melingkar, _inti_duduk_melingkar, _verifikator_duduk_melingkar)


# --- osn_kom_jalur_larang: jalur terpendek di kisi dengan satu titik terlarang atau wajib lewat -----------

def _sampler_jalur_larang(rng) -> Dict:
    kanan, atas = rng.randint(3, 6), rng.randint(3, 5)
    return {"bentuk": rng.randrange(2), "kanan": kanan, "atas": atas, "x": rng.randint(1, kanan - 1),
            "y": rng.randint(1, atas - 1), "nama": rng.randrange(len(C.NAMA_ANAK))}


def _inti_jalur_larang(p: Mapping) -> Inti:
    kanan, atas, x, y = p["kanan"], p["atas"], p["x"], p["y"]
    total = comb(kanan + atas, kanan)
    lewat = comb(x + y, x) * comb(kanan - x + atas - y, kanan - x)
    nama = nama_anak(p)
    dasar = (f"{nama} berjalan dari rumah di pojok kiri bawah menuju sekolah di pojok kanan atas jalan berpetak, yaitu "
             f"{kanan} petak ke kanan dan {atas} petak ke atas. Ia hanya boleh melangkah ke kanan atau ke atas sepanjang "
             f"jalan. Persimpangan yang berjarak {x} petak ke kanan dan {y} petak ke atas dari rumah ")
    if p["bentuk"] == 0:
        hasil = total - lewat
        teks = dasar + "sedang ditutup karena galian, sehingga tidak bisa dilewati. Berapa banyak jalur terpendek yang dapat ditempuh?"
        pengecoh = pengecoh_angka([(total, "lupa persimpangan ditutup"), (lewat, "menghitung jalur yang justru melewati galian"),
                                   (total - comb(x + y, x), "hanya menghitung jalur sampai galian"), (hasil + x + y, "salah hitung"),
                                   (hasil - 1, "salah hitung")])
        langkah = [f"Semua jalur terpendek: memilih {kanan} langkah kanan dari {kanan + atas} langkah = {total}.",
                   f"Jalur yang lewat galian: {comb(x + y, x)} jalur rumah ke galian x {comb(kanan - x + atas - y, kanan - x)} jalur "
                   f"galian ke sekolah = {lewat}.",
                   f"Jalur yang boleh = {total} - {lewat} = {hasil}."]
        return Inti(teks, str(hasil), pengecoh, langkah)
    hasil = lewat
    teks = dasar + "adalah toko tempat ia harus singgah. Berapa banyak jalur terpendek yang melewati toko itu?"
    pengecoh = pengecoh_angka([(total, "lupa harus melewati toko"), (comb(x + y, x) + comb(kanan - x + atas - y, kanan - x),
                                                                    "menjumlah, bukan mengalikan"),
                               (total - lewat, "menghitung jalur yang tidak melewati toko"), (comb(x + y, x), "hanya jalur sampai toko"),
                               (hasil + x, "salah hitung")])
    langkah = [f"Rumah ke toko: {x} langkah kanan dan {y} langkah atas, {comb(x + y, x)} jalur.",
               f"Toko ke sekolah: {kanan - x} langkah kanan dan {atas - y} langkah atas, {comb(kanan - x + atas - y, kanan - x)} jalur.",
               f"Jalur lewat toko = {comb(x + y, x)} x {comb(kanan - x + atas - y, kanan - x)} = {hasil}."]
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_jalur_larang(p: Mapping) -> str:
    """DP kisi: banyak jalur ke tiap titik = jalur dari kiri + dari bawah; titik terlarang diberi nol (atau dipaksa lewat)."""
    kanan, atas, tx, ty = p["kanan"], p["atas"], p["x"], p["y"]

    def hitung(tutup: bool) -> int:
        jalur = [[0] * (atas + 1) for _ in range(kanan + 1)]
        jalur[0][0] = 1
        for i in range(kanan + 1):
            for j in range(atas + 1):
                if (i, j) == (0, 0):
                    continue
                kiri = jalur[i - 1][j] if i else 0
                bawah = jalur[i][j - 1] if j else 0
                jalur[i][j] = 0 if (tutup and (i, j) == (tx, ty)) else kiri + bawah
        return jalur[kanan][atas]

    semua = hitung(False)
    return str(hitung(True) if p["bentuk"] == 0 else semua - hitung(True))


daftar("kom_jalur_larang", TOPIK, 3, _sampler_jalur_larang, _inti_jalur_larang, _verifikator_jalur_larang)


# --- osn_kom_logika_urutan: lima anak berbaris, petunjuk membuat urutan tunggal -----------------------------

_PETUNJUK_DUA = ("langsung_depan", "depan", "sebelah")
_PETUNJUK_SATU = ("posisi", "bukan_ujung", "ganjil", "genap")
_JUMLAH_ANAK_LOGIKA = 5


def _benar_petunjuk(petunjuk: Sequence, urut: Sequence[int]) -> bool:
    """Apakah susunan `urut` (daftar anak dari depan ke belakang) memenuhi satu petunjuk; dipakai pembangun soal."""
    jenis = petunjuk[0]
    nomor = lambda anak: urut.index(anak) + 1      # noqa: E731
    if jenis == "posisi":
        return nomor(petunjuk[1]) == petunjuk[2]
    if jenis == "bukan_ujung":
        return nomor(petunjuk[1]) not in (1, _JUMLAH_ANAK_LOGIKA)
    if jenis == "ganjil":
        return nomor(petunjuk[1]) % 2 == 1
    if jenis == "genap":
        return nomor(petunjuk[1]) % 2 == 0
    if jenis == "langsung_depan":
        return nomor(petunjuk[2]) - nomor(petunjuk[1]) == 1
    if jenis == "depan":
        return nomor(petunjuk[1]) < nomor(petunjuk[2])
    return abs(nomor(petunjuk[1]) - nomor(petunjuk[2])) == 1


def _semua_petunjuk_benar(rahasia: Sequence[int]) -> List[List]:
    """Semua petunjuk yang benar untuk susunan rahasia (daftar anak dari depan ke belakang)."""
    anak = range(_JUMLAH_ANAK_LOGIKA)
    calon: List[List] = [["posisi", a, k] for a in anak for k in range(1, _JUMLAH_ANAK_LOGIKA + 1)]
    calon += [[jenis, a] for jenis in _PETUNJUK_SATU[1:] for a in anak]
    calon += [[jenis, a, b] for jenis in _PETUNJUK_DUA for a in anak for b in anak if a != b]
    return [pt for pt in calon if _benar_petunjuk(pt, rahasia)]


def _susunan_cocok(daftar_petunjuk: Sequence[Sequence]) -> List[Tuple[int, ...]]:
    return [urut for urut in permutations(range(_JUMLAH_ANAK_LOGIKA))
            if all(_benar_petunjuk(pt, urut) for pt in daftar_petunjuk)]


def _perlu_banyak_petunjuk(anak: int, petunjuk: Sequence[Sequence]) -> bool:
    """Posisi `anak` tidak disebut langsung ("urutan ke-k") dan tidak ada satu petunjuk pun yang sendirian menentukannya."""
    if any(pt[0] == "posisi" and pt[1] == anak for pt in petunjuk):
        return False
    semua = list(permutations(range(_JUMLAH_ANAK_LOGIKA)))
    return all(len({urut.index(anak) for urut in semua if _benar_petunjuk(pt, urut)}) > 1 for pt in petunjuk)


def _sampler_logika_urutan(rng) -> Dict:
    """Pilih 3-4 petunjuk benar; tiap langkah mengambil dari lima calon acak yang paling mempersempit susunan."""
    rahasia = list(range(_JUMLAH_ANAK_LOGIKA))
    rng.shuffle(rahasia)
    anak = rng.sample(range(len(C.NAMA_ANAK)), _JUMLAH_ANAK_LOGIKA)
    benar = _semua_petunjuk_benar(rahasia)
    sisa = list(permutations(range(_JUMLAH_ANAK_LOGIKA)))
    petunjuk: List[List] = []
    for _ in range(rng.randint(3, 4)):
        calon = rng.sample(benar, 5)
        pilih = min(calon, key=lambda pt: sum(1 for urut in sisa if _benar_petunjuk(pt, urut)))
        petunjuk = petunjuk + [pilih]
        benar = [pt for pt in benar if pt != pilih]
        sisa = [urut for urut in sisa if _benar_petunjuk(pilih, urut)]
    if len(sisa) != 1:
        raise C.ParameterTidakSah("petunjuk belum menjamin satu susunan")
    calon = [a for a in range(_JUMLAH_ANAK_LOGIKA) if _perlu_banyak_petunjuk(a, petunjuk)]
    if not calon:
        raise C.ParameterTidakSah("semua jawaban terbaca langsung dari satu petunjuk")
    return {"anak": anak, "petunjuk": petunjuk, "tanya": rng.choice(calon)}


def _kalimat_petunjuk(petunjuk: Sequence, nama: Sequence[str]) -> str:
    jenis = petunjuk[0]
    a = nama[petunjuk[1]]
    if jenis == "posisi":
        return f"{a} berdiri di urutan ke-{petunjuk[2]} dari depan."
    if jenis == "bukan_ujung":
        return f"{a} tidak berdiri paling depan dan tidak paling belakang."
    if jenis == "ganjil":
        return f"{a} berdiri di urutan bernomor ganjil."
    if jenis == "genap":
        return f"{a} berdiri di urutan bernomor genap."
    b = nama[petunjuk[2]]
    if jenis == "langsung_depan":
        return f"{a} berdiri tepat di depan {b}."
    if jenis == "depan":
        return f"{a} berdiri di depan {b} (tidak harus langsung)."
    return f"{a} dan {b} berdiri bersebelahan."


def _inti_logika_urutan(p: Mapping) -> Inti:
    nama = [C.NAMA_ANAK[i] for i in p["anak"]]
    petunjuk, tanya = p["petunjuk"], p["tanya"]
    daftar_nama = ", ".join(nama)
    kalimat = [_kalimat_petunjuk(pt, nama) for pt in petunjuk]
    teks = (f"Lima anak ({daftar_nama}) berbaris satu banjar. Petunjuk: "
            + " ".join(f"({i + 1}) {k}" for i, k in enumerate(kalimat))
            + f" Pada urutan ke berapa {nama[tanya]} berdiri dari depan?")
    sisa = list(permutations(range(_JUMLAH_ANAK_LOGIKA)))
    langkah = [f"Mula-mula ada {len(sisa)} kemungkinan susunan lima anak."]
    for i, (pt, k) in enumerate(zip(petunjuk, kalimat)):
        sisa = [urut for urut in sisa if _benar_petunjuk(pt, urut)]
        langkah.append(f"Petunjuk ({i + 1}) \"{k}\" menyisakan {len(sisa)} susunan.")
    (urut,) = sisa
    hasil = urut.index(tanya) + 1
    langkah.append(f"Satu-satunya susunan: {', '.join(nama[a] for a in urut)}. {nama[tanya]} berdiri di urutan ke-{hasil}.")
    pengecoh = pengecoh_angka([(_JUMLAH_ANAK_LOGIKA + 1 - hasil, "menghitung dari belakang")]
                              + [(x, "salah menyimpulkan urutan") for x in range(1, _JUMLAH_ANAK_LOGIKA + 1)])
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_logika_urutan(p: Mapping) -> str:
    cocok = []
    for urut in permutations(range(_JUMLAH_ANAK_LOGIKA)):
        letak = {anak: i + 1 for i, anak in enumerate(urut)}
        if all(_cek_letak(pt, letak) for pt in p["petunjuk"]):
            cocok.append(letak)
    if len(cocok) != 1:
        raise AssertionError("susunan tidak tunggal")
    return str(cocok[0][p["tanya"]])


def _cek_letak(pt: Sequence, letak: Mapping) -> bool:
    """Periksa petunjuk lewat peta anak -> nomor urut (cara berbeda dari `_benar_petunjuk`)."""
    jenis, a = pt[0], letak[pt[1]]
    if jenis == "posisi":
        return a == pt[2]
    if jenis == "bukan_ujung":
        return 1 < a < _JUMLAH_ANAK_LOGIKA
    if jenis in ("ganjil", "genap"):
        return (a % 2 == 1) == (jenis == "ganjil")
    b = letak[pt[2]]
    return {"langsung_depan": b == a + 1, "depan": a < b, "sebelah": a - b in (1, -1)}[jenis]


daftar("kom_logika_urutan", TOPIK, 2, _sampler_logika_urutan, _inti_logika_urutan, _verifikator_logika_urutan)
