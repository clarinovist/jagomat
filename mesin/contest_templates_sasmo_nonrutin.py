"""Template SASMO Penalaran Non-rutin (id `sasmo_p<kelas>_<nama>`): cryptarithm, lintasan grid, cara membayar,
logika jujur-bohong.

Verifikator menghitung ulang dengan enumerasi menyeluruh (permutasi angka, semua lintasan, semua kombinasi koin,
semua calon pelaku), bukan rumus `bangun`. Ketunggalan jawaban dicek sampler dengan enumerasi yang sama.
"""
from __future__ import annotations

import itertools
from math import comb
from typing import Dict, List, Mapping, Optional, Tuple

import contest_core as C
import contest_sasmo_dasar as D
import design_tokens as T

_TINGKAT_LINTASAN_GRID = {2: 3, 3: 3, 4: 3, 5: 3, 6: 3}   # relatif terhadap kelas (Latihan butuh tiap tingkat)
_TINGKAT_CARA_BAYAR = {3: 2, 4: 2, 5: 2, 6: 2}   # relatif terhadap kelas (Latihan butuh tiap tingkat)
_TINGKAT_PUTAR_CERMIN = {2: 2, 3: 2, 4: 2, 5: 3, 6: 3}   # relatif terhadap kelas (Latihan butuh tiap tingkat)
_TINGKAT_KUBUS_CAT = {2: 3, 3: 3, 4: 3, 5: 3, 6: 3}   # relatif terhadap kelas (Latihan butuh tiap tingkat)
_TINGKAT_KOREK = {2: 2, 3: 2, 4: 1, 5: 1, 6: 1}   # relatif terhadap kelas (Latihan butuh tiap tingkat)
TOPIK = "nonrutin"
HURUF_KRIPTO = ("A", "B", "C", "D")


# --- kriptaritma: huruf menggantikan angka, tanya nilai ABCD (isian) -------------------------
# P2: 2 angka + 2 angka + 2 angka. P3: 3 angka + 3 angka. P4: 3 angka + 3 angka + 3 angka. P5: 4 angka + 4 angka. P6: 3 angka × 1 angka.

_KRIPTO_BENTUK = {2: ("tambah", 2, 3), 3: ("tambah", 3, 2), 4: ("tambah", 3, 3), 5: ("tambah", 4, 2), 6: ("kali", 3, 1)}


def _tulis(angka: int, peta: Mapping[int, str]) -> str:
    return "".join(peta.get(int(a), a) for a in str(angka))


def _operan(p: Mapping) -> List[int]:
    return list(p["operan"])


def _hasil(p: Mapping) -> int:
    operan = _operan(p)
    return operan[0] * operan[1] if p["op"] == "kali" else sum(operan)


def _baca(pola: str, isi: Mapping[str, int]) -> Optional[int]:
    teks = "".join(str(isi[c]) if c in isi else c for c in pola)
    if len(teks) > 1 and teks[0] == "0":
        return None
    return int(teks)


def _solusi_kripto(p: Mapping) -> List[Tuple[int, ...]]:
    """Semua isian huruf A-D (angka berbeda, bukan angka yang tertulis) yang membuat soal benar."""
    peta = {int(d): h for d, h in zip(p["digit"], HURUF_KRIPTO)}
    pola = [_tulis(x, peta) for x in _operan(p)]
    pola_hasil = _tulis(_hasil(p), peta)
    terlihat = {int(c) for c in "".join(pola) + pola_hasil if c.isdigit()}
    bebas = [d for d in range(10) if d not in terlihat]
    solusi = []
    for urut in itertools.permutations(bebas, len(HURUF_KRIPTO)):
        isi = dict(zip(HURUF_KRIPTO, urut))
        angka = [_baca(x, isi) for x in pola]
        hasil = _baca(pola_hasil, isi)
        if None in angka or hasil is None:
            continue
        nilai = angka[0] * angka[1] if p["op"] == "kali" else sum(angka)
        if nilai == hasil:
            solusi.append(urut)
    return solusi


def _sampler_kriptaritma(rng, kelas: int) -> Dict:
    op, panjang, banyak = _KRIPTO_BENTUK[kelas]
    if op == "kali":
        operan = [rng.randint(102, 987), rng.randint(3, 9)]
    else:
        operan = [rng.randint(10 ** (panjang - 1), 10 ** panjang - 1) for _ in range(banyak)]
    p = {"kelas": kelas, "op": op, "operan": operan}
    hasil = _hasil(p)
    tulisan = "".join(str(x) for x in operan) + str(hasil)
    if op == "kali" and not 1000 <= hasil <= 9999:
        raise C.ParameterTidakSah("hasil kali bukan 4 angka")
    muncul = sorted({int(c) for c in tulisan})
    if len(muncul) < 6:
        raise C.ParameterTidakSah("angka berbeda terlalu sedikit")
    digit = rng.sample(muncul, 4)
    if digit[0] == 0:
        raise C.ParameterTidakSah("A tidak boleh 0 agar ABCD bilangan 4 angka")
    p["digit"] = digit
    if len(_solusi_kripto(p)) != 1:
        raise C.ParameterTidakSah("kriptaritma tidak bertepatan satu jawaban")
    return p


def _bangun_kriptaritma(p: Mapping) -> C.SoalLomba:
    peta = {int(d): h for d, h in zip(p["digit"], HURUF_KRIPTO)}
    pola = [_tulis(x, peta) for x in _operan(p)]
    tanda = " × " if p["op"] == "kali" else " + "
    kalimat = tanda.join(pola) + " = " + _tulis(_hasil(p), peta)
    teks = (f"Pada soal hitung {kalimat}, setiap huruf A, B, C, D mewakili satu angka. Huruf berbeda mewakili "
            f"angka berbeda, dan angka yang sudah tertulis tidak sama dengan angka huruf mana pun. "
            f"Berapa nilai bilangan ABCD?")
    kunci = "".join(str(d) for d in p["digit"])
    langkah = [
        "Kerjakan kolom demi kolom dari satuan, dan ingat simpanan ke kolom berikutnya.",
        "Angka yang sudah tertulis tidak boleh dipakai huruf, jadi pilihan tiap huruf tinggal sedikit.",
        "Coba pilihan yang tersisa pada kolom yang hanya memuat satu huruf lebih dulu.",
        f"Satu-satunya isian yang cocok: A = {p['digit'][0]}, B = {p['digit'][1]}, C = {p['digit'][2]}, "
        f"D = {p['digit'][3]}.",
        f"Cek: {tanda.join(str(x) for x in _operan(p))} = {_hasil(p)}. Jadi ABCD = {kunci}.",
    ]
    return D.soal("kriptaritma", p, TOPIK, C.JENIS_ISIAN, 3, teks, kunci, (), langkah)


def _verifikator_kriptaritma(p: Mapping) -> str:
    solusi = _solusi_kripto(p)
    if len(solusi) != 1:
        raise ValueError(f"kriptaritma tidak tunggal: {solusi}")
    return "".join(map(str, solusi[0]))


# --- lintasan_grid: banyak jalan terpendek di kota kotak-kotak (isian) ------------------------
# Jalan hanya ke kanan atau ke bawah. P3: kecil. P4: sedang. P5: satu persimpangan ditutup. P6: wajib lewat
# satu persimpangan dan satu lagi ditutup.

_GRID_UKURAN = {2: ((2, 2), (2, 4)), 3: ((2, 3), (2, 5)), 4: ((3, 4), (3, 5)), 5: ((3, 5), (4, 5)), 6: ((4, 5), (4, 6))}
_GRID_PELUANG_TUTUP_P4 = 2   # P4: satu dari dua soal memakai persimpangan ditutup


def _sampler_lintasan_grid(rng, kelas: int) -> Dict:
    (b0, b1), (k0, k1) = _GRID_UKURAN[kelas]
    p = {"kelas": kelas, "baris": rng.randint(b0, b1), "kolom": rng.randint(k0, k1), "tutup": [], "wajib": [],
         "nama": rng.randrange(len(C.NAMA_ANAK))}
    titik_dalam = [(i, j) for i in range(p["baris"] + 1) for j in range(p["kolom"] + 1)
                   if (i, j) not in ((0, 0), (p["baris"], p["kolom"]))]
    if kelas >= 5 or (kelas == 4 and rng.randrange(_GRID_PELUANG_TUTUP_P4) == 0):
        p["tutup"] = list(rng.choice(titik_dalam))
    if kelas == 6:
        p["wajib"] = list(rng.choice([t for t in titik_dalam if list(t) != p["tutup"]]))
    if _verifikator_hitung(p) < 2:
        raise C.ParameterTidakSah("lintasan terlalu sedikit")
    return p


def _jalan(dari: Tuple[int, int], ke: Tuple[int, int]) -> int:
    db, dk = ke[0] - dari[0], ke[1] - dari[1]
    return comb(db + dk, db) if db >= 0 and dk >= 0 else 0


def _bangun_lintasan_grid(p: Mapping) -> C.SoalLomba:
    b, k = p["baris"], p["kolom"]
    awal, akhir = (0, 0), (b, k)
    teks = (f"Peta sebuah kota berbentuk kotak-kotak: {b} kotak ke bawah dan {k} kotak ke kanan. "
            f"{D.nama_anak(p)} berjalan di sepanjang jalan dari pojok kiri atas ke pojok kanan bawah, "
            f"selalu ke kanan atau ke bawah saja.")
    langkah = [f"Setiap jalan terpendek terdiri atas {b} langkah ke bawah dan {k} langkah ke kanan.",
               "Tulis banyak cara mencapai tiap persimpangan: jumlah cara dari persimpangan di atasnya dan di kirinya."]
    tutup = tuple(p["tutup"]) if p["tutup"] else None
    wajib = tuple(p["wajib"]) if p["wajib"] else None
    if wajib:
        teks += (f" Ia harus melewati persimpangan ke-{wajib[0] + 1} dari atas dan ke-{wajib[1] + 1} dari kiri.")
    if tutup:
        teks += (f" Persimpangan ke-{tutup[0] + 1} dari atas dan ke-{tutup[1] + 1} dari kiri ditutup.")
    teks += " Ada berapa jalan berbeda yang bisa ia pilih?"
    if wajib:
        bagian = [(awal, wajib), (wajib, akhir)]
    else:
        bagian = [(awal, akhir)]
    total = 1
    for dari, ke in bagian:
        n = _jalan(dari, ke)
        if tutup:
            n -= _jalan(dari, tutup) * _jalan(tutup, ke)
        total *= n
    if wajib:
        langkah.append("Hitung dulu sampai persimpangan wajib, lalu dari sana ke tujuan, kemudian kalikan.")
    if tutup:
        langkah.append("Persimpangan yang ditutup diberi angka 0, jadi jalan lewat situ tidak dihitung.")
    kunci = str(total)
    langkah.append(f"Angka di pojok kanan bawah adalah {kunci}. Jadi ada {kunci} jalan.")
    tingkat = _TINGKAT_LINTASAN_GRID[p["kelas"]]
    return D.soal("lintasan_grid", p, TOPIK, C.JENIS_ISIAN, tingkat, teks, kunci, (), langkah)


def _verifikator_hitung(p: Mapping) -> int:
    b, k = p["baris"], p["kolom"]
    tutup = tuple(p["tutup"]) if p["tutup"] else None
    wajib = tuple(p["wajib"]) if p["wajib"] else None

    def telusur(i: int, j: int, lewat: bool) -> int:
        if (i, j) == tutup:
            return 0
        lewat = lewat or (i, j) == wajib
        if (i, j) == (b, k):
            return 1 if (lewat or wajib is None) else 0
        total = 0
        if i < b:
            total += telusur(i + 1, j, lewat)
        if j < k:
            total += telusur(i, j + 1, lewat)
        return total
    return telusur(0, 0, False)


def _verifikator_lintasan_grid(p: Mapping) -> str:
    return str(_verifikator_hitung(p))


# --- cara_bayar: banyak cara membayar tepat dengan koin/uang tertentu (isian) -----------------

_BAYAR_KOIN = {3: ((1, 2), (1, 5), (2, 5)), 4: ((1, 2, 5), (2, 5, 10)), 5: ((1, 2, 5), (2, 5, 10), (5, 10, 20)),
               6: ((1, 2, 5, 10), (2, 5, 10, 20))}
_BAYAR_TOTAL = {3: (8, 20), 4: (10, 24), 5: (20, 40), 6: (20, 40)}


def _sampler_cara_bayar(rng, kelas: int) -> Dict:
    koin = list(rng.choice(_BAYAR_KOIN[kelas]))
    pengali = rng.choice((100, 500, 1000))
    p = {"kelas": kelas, "koin": koin, "total": rng.randint(*_BAYAR_TOTAL[kelas]), "pengali": pengali,
         "nama": rng.randrange(len(C.NAMA_ANAK))}
    n = int(_verifikator_cara_bayar(p))
    if not 3 <= n <= 9999:
        raise C.ParameterTidakSah("banyak cara di luar rentang wajar")
    return p


def _rupiah(n: int) -> str:
    return f"Rp{n:,}".replace(",", ".")


def _bangun_cara_bayar(p: Mapping) -> C.SoalLomba:
    koin, total, x = p["koin"], p["total"], p["pengali"]
    satuan = "uang"
    daftar = ", ".join(_rupiah(c * x) for c in koin)
    harga = _rupiah(total * x)
    teks = (f"{D.nama_anak(p)} punya banyak sekali {satuan} {daftar}. Ia ingin membayar tepat {harga} tanpa kembalian. "
            f"Ada berapa cara berbeda? (Cara dianggap sama bila banyak tiap jenis {satuan} sama, urutan tidak penting.)")
    cara = [1] + [0] * total
    for c in koin:
        for t in range(c, total + 1):
            cara[t] += cara[t - c]
    kunci = str(cara[total])
    langkah = [
        f"Urutkan dari {satuan} terbesar, lalu catat secara teratur berapa banyak yang dipakai.",
        f"Untuk tiap banyak {satuan} terbesar, hitung cara mengisi sisanya dengan {satuan} yang lebih kecil.",
        f"Jumlahkan semua kemungkinan tanpa ada yang terlewat atau terhitung dua kali.",
        f"Totalnya {kunci} cara.",
    ]
    tingkat = _TINGKAT_CARA_BAYAR[p["kelas"]]
    return D.soal("cara_bayar", p, TOPIK, C.JENIS_ISIAN, tingkat, teks, kunci, (), langkah)


def _verifikator_cara_bayar(p: Mapping) -> str:
    koin, total = p["koin"], p["total"]
    rentang = [range(total // c + 1) for c in koin]
    return str(sum(1 for banyak in itertools.product(*rentang)
                   if sum(b * c for b, c in zip(banyak, koin)) == total))


# --- logika_jujur: lima anak, satu pelaku, hanya sebagian yang jujur (PG) --------------------

_JUJUR_BANYAK = {3: (1, "jujur"), 4: (1, "bohong"), 5: (2, "jujur"), 6: (2, "bohong")}
_ANAK_LOGIKA = 5


def _benar(pernyataan: List, pelaku: int) -> bool:
    jenis, sasaran = pernyataan
    return (pelaku == sasaran) if jenis == "pelaku" else (pelaku != sasaran)


def _calon_pelaku(p: Mapping) -> List[int]:
    banyak, arah = _JUJUR_BANYAK[p["kelas"]]
    jujur_perlu = banyak if arah == "jujur" else _ANAK_LOGIKA - banyak
    hasil = []
    for calon in range(_ANAK_LOGIKA):
        jujur = 0
        for pernyataan in p["kata"]:
            if _benar(pernyataan, calon):
                jujur += 1
        if jujur == jujur_perlu:
            hasil.append(calon)
    return hasil


def _sampler_logika_jujur(rng, kelas: int) -> Dict:
    nama = D.nama_berbeda(rng, _ANAK_LOGIKA)
    kata = []
    for i in range(_ANAK_LOGIKA):
        jenis = rng.choice(("pelaku", "bukan"))
        sasaran = rng.choice([j for j in range(_ANAK_LOGIKA) if not (jenis == "pelaku" and j == i)])
        kata.append([jenis, sasaran])
    p = {"kelas": kelas, "nama": nama, "kata": kata}
    if len(_calon_pelaku(p)) != 1:
        raise C.ParameterTidakSah("pelaku tidak tunggal")
    return p


def _kalimat(n: List[str], i: int, pernyataan: List) -> str:
    jenis, sasaran = pernyataan
    if jenis == "bukan" and sasaran == i:
        return f'{n[i]}: "Bukan aku pelakunya."'
    if jenis == "bukan":
        return f'{n[i]}: "Bukan {n[sasaran]} pelakunya."'
    return f'{n[i]}: "{n[sasaran]} pelakunya."'


def _bangun_logika_jujur(p: Mapping) -> C.SoalLomba:
    n = [C.NAMA_ANAK[i] for i in p["nama"]]
    banyak, arah = _JUJUR_BANYAK[p["kelas"]]
    pelaku = _calon_pelaku(p)[0]
    syarat = (f"Hanya {banyak} anak yang berkata jujur" if arah == "jujur" else f"Hanya {banyak} anak yang berbohong")
    teks = (f"Sebuah vas pecah. Tepat satu dari lima anak memecahkannya. " + " ".join(
        _kalimat(n, i, k) for i, k in enumerate(p["kata"])) + f" {syarat}. Siapa yang memecahkan vas?")
    langkah = ["Coba satu per satu: andaikan anak itu pelakunya, lalu hitung berapa pernyataan yang benar."]
    jujur_perlu = banyak if arah == "jujur" else _ANAK_LOGIKA - banyak
    for calon in range(_ANAK_LOGIKA):
        jujur = sum(1 for k in p["kata"] if _benar(k, calon))
        langkah.append(f"Bila {n[calon]} pelakunya, ada {jujur} pernyataan benar"
                       + (" (cocok)." if jujur == jujur_perlu else "."))
    langkah.append(f"Syaratnya {jujur_perlu} pernyataan benar, jadi pelakunya {n[pelaku]}.")
    tunjuk = [k[1] for k in p["kata"] if k[0] == "pelaku" and k[1] != pelaku]
    kandidat = [C.Pengecoh(n[t], "menganggap anak yang dituduh pasti pelakunya") for t in tunjuk]
    kandidat += [C.Pengecoh(n[i], "salah menghitung banyak pernyataan yang benar") for i in range(_ANAK_LOGIKA)
                 if i != pelaku]
    pengecoh = D.ambil_pengecoh(n[pelaku], kandidat)
    return D.soal("logika_jujur", p, TOPIK, C.JENIS_PG, 3, teks, n[pelaku], pengecoh, langkah)


def _verifikator_logika_jujur(p: Mapping) -> str:
    calon = _calon_pelaku(p)
    if len(calon) != 1:
        raise ValueError(f"pelaku tidak tunggal: {calon}")
    return C.NAMA_ANAK[p["nama"][calon[0]]]


KELUARGA = (
    D.Keluarga("kriptaritma", TOPIK, C.JENIS_ISIAN, 3, (2, 3, 4, 5, 6),
               _sampler_kriptaritma, _bangun_kriptaritma, _verifikator_kriptaritma),
    D.Keluarga("lintasan_grid", TOPIK, C.JENIS_ISIAN, _TINGKAT_LINTASAN_GRID, (2, 3, 4, 5, 6),
               _sampler_lintasan_grid, _bangun_lintasan_grid, _verifikator_lintasan_grid),
    D.Keluarga("cara_bayar", TOPIK, C.JENIS_ISIAN, _TINGKAT_CARA_BAYAR, (3, 4, 5, 6),
               _sampler_cara_bayar, _bangun_cara_bayar, _verifikator_cara_bayar),
    D.Keluarga("logika_jujur", TOPIK, C.JENIS_PG, 3, (3, 4, 5, 6),
               _sampler_logika_jujur, _bangun_logika_jujur, _verifikator_logika_jujur),
)


# === Keluarga spasial =====================================================================

import contest_svg_common as G

# --- putar_cermin: pola kotak diputar atau dicerminkan, pilih gambar hasilnya (PG bergambar) --

UKURAN_POLA = 4
TRANSFORMASI = {
    "putar_seperempat_kanan": "diputar seperempat putaran searah jarum jam",
    "putar_seperempat_kiri": "diputar seperempat putaran berlawanan arah jarum jam",
    "putar_setengah": "diputar setengah putaran",
    "cermin_kiri_kanan": "dicerminkan terhadap garis tegak (kiri jadi kanan)",
    "cermin_atas_bawah": "dicerminkan terhadap garis mendatar (atas jadi bawah)",
    "cermin_diagonal": "dicerminkan terhadap garis miring kiri atas–kanan bawah",
    "cermin_diagonal_lain": "dicerminkan terhadap garis miring kanan atas–kiri bawah",
    "tetap": "tidak diubah",
}
_TANYA_TRANSFORMASI = {2: ("cermin_kiri_kanan", "cermin_atas_bawah", "putar_setengah"),
                       3: ("cermin_kiri_kanan", "cermin_atas_bawah", "putar_setengah"),
                       4: ("putar_seperempat_kanan", "cermin_atas_bawah", "cermin_kiri_kanan"),
                       5: ("putar_seperempat_kiri", "cermin_atas_bawah", "putar_seperempat_kanan"),
                       6: ("cermin_diagonal", "putar_seperempat_kiri", "cermin_diagonal_lain")}
_KESALAHAN_TRANSFORMASI = {
    "putar_seperempat_kanan": "memutar ke arah yang salah atau tertukar dengan putaran lain",
    "putar_seperempat_kiri": "memutar ke arah yang salah atau tertukar dengan putaran lain",
    "putar_setengah": "memutar terlalu sedikit atau terlalu banyak",
    "cermin_kiri_kanan": "mencerminkan, padahal diminta memutar (atau garis cerminnya tertukar)",
    "cermin_atas_bawah": "mencerminkan, padahal diminta memutar (atau garis cerminnya tertukar)",
    "cermin_diagonal": "tertukar garis cermin miringnya",
    "cermin_diagonal_lain": "tertukar garis cermin miringnya",
    "tetap": "mengira bentuknya tidak berubah",
}


def _ubah(sel, nama: str):
    """Koordinat sel (baris, kolom) setelah transformasi pada kisi UKURAN_POLA × UKURAN_POLA."""
    n = UKURAN_POLA - 1
    peta = {"tetap": lambda r, c: (r, c), "putar_seperempat_kanan": lambda r, c: (c, n - r),
            "putar_seperempat_kiri": lambda r, c: (n - c, r), "putar_setengah": lambda r, c: (n - r, n - c),
            "cermin_kiri_kanan": lambda r, c: (r, n - c), "cermin_atas_bawah": lambda r, c: (n - r, c),
            "cermin_diagonal": lambda r, c: (c, r), "cermin_diagonal_lain": lambda r, c: (n - c, n - r)}[nama]
    return tuple(sorted(peta(r, c) for r, c in sel))


def _matriks(sel) -> list:
    isi = {tuple(x) for x in sel}
    return [[1 if (r, c) in isi else 0 for c in range(UKURAN_POLA)] for r in range(UKURAN_POLA)]


POLA_SEL, POLA_TEPI = 22, 4


def _gambar_pola(sel) -> str:
    """Kisi penuh UKURAN_POLA × UKURAN_POLA (posisi kotak ikut terlihat), sel berwarna diisi."""
    isi = {tuple(x) for x in sel}
    bagian = [G.kotak(POLA_TEPI + c * POLA_SEL, POLA_TEPI + r * POLA_SEL, POLA_SEL, POLA_SEL,
                      isi=T.GEO_LOMBA_BIRU if (r, c) in isi else None, tebal=T.GEO_GARIS_TIPIS)
              for r in range(UKURAN_POLA) for c in range(UKURAN_POLA)]
    sisi = 2 * POLA_TEPI + UKURAN_POLA * POLA_SEL
    return G.bungkus("".join(bagian), sisi, sisi, "Pola kotak-kotak berwarna")


def _bentuk_normal(sel) -> tuple:
    """Sel digeser ke pojok kiri atas: dua pilihan dengan bentuk sama tetapi posisi beda tetap dianggap mirip."""
    r0, c0 = min(r for r, _ in sel), min(c for _, c in sel)
    return tuple(sorted((r - r0, c - c0) for r, c in sel))


def _sampler_putar_cermin(rng, kelas: int) -> Dict:
    banyak = rng.randint(4, 6)
    sel = sorted(rng.sample([(r, c) for r in range(UKURAN_POLA) for c in range(UKURAN_POLA)], banyak))
    hasil = {nama: _ubah(sel, nama) for nama in TRANSFORMASI}
    if len({_bentuk_normal(h) for h in hasil.values()}) != len(TRANSFORMASI):
        raise C.ParameterTidakSah("pola simetris: dua transformasi memberi gambar sama")
    return {"kelas": kelas, "sel": [list(x) for x in sel], "tanya": rng.choice(_TANYA_TRANSFORMASI[kelas]),
            "urut": rng.sample(sorted(TRANSFORMASI), len(TRANSFORMASI))}


def _bangun_putar_cermin(p: Mapping) -> C.SoalLomba:
    sel = [tuple(x) for x in p["sel"]]
    tanya = p["tanya"]
    teks = f"Pola kotak-kotak pada gambar {TRANSFORMASI[tanya]}. Manakah gambar hasilnya?"
    kandidat = [C.Pengecoh(TRANSFORMASI[nama], _KESALAHAN_TRANSFORMASI[nama], _gambar_pola(_ubah(sel, nama)))
                for nama in p["urut"] if nama != tanya]
    pengecoh = D.ambil_pengecoh(TRANSFORMASI[tanya], kandidat)
    langkah = ["Pilih satu kotak berwarna di pojok atau yang mudah dikenali, lalu lacak ke mana kotak itu pindah.",
               f"Pada pola ini, pola {TRANSFORMASI[tanya]}.",
               "Cek kotak lain dengan cara yang sama; gambar yang semua kotaknya cocok adalah jawabannya."]
    tingkat = _TINGKAT_PUTAR_CERMIN[p["kelas"]]
    s = D.soal("putar_cermin", p, TOPIK, C.JENIS_PG, tingkat, teks, TRANSFORMASI[tanya], pengecoh, langkah,
               svg=_gambar_pola(sel))
    return s.__class__(**{**s.__dict__, "kunci_svg": _gambar_pola(_ubah(sel, tanya))})


def _verifikator_putar_cermin(p: Mapping) -> str:
    """Bangun ulang gambar target lewat operasi matriks (zip/reverse), lalu cari nama transformasi yang cocok."""
    m = _matriks(p["sel"])
    ops = {"tetap": lambda a: a, "putar_seperempat_kanan": lambda a: [list(r) for r in zip(*a[::-1])],
           "putar_seperempat_kiri": lambda a: [list(r) for r in zip(*a)][::-1],
           "putar_setengah": lambda a: [r[::-1] for r in a[::-1]], "cermin_kiri_kanan": lambda a: [r[::-1] for r in a],
           "cermin_atas_bawah": lambda a: a[::-1], "cermin_diagonal": lambda a: [list(r) for r in zip(*a)],
           "cermin_diagonal_lain": lambda a: [list(r) for r in zip(*a[::-1])][::-1]}
    target = ops[p["tanya"]](m)
    cocok = [nama for nama in TRANSFORMASI if _matriks(_ubah(p["sel"], nama)) == target]
    if len(cocok) != 1:
        raise ValueError(f"gambar hasil tidak tunggal: {cocok}")
    return TRANSFORMASI[cocok[0]]


# --- kubus_cat: balok dari kubus kecil dicat di luar, hitung kubus dengan k sisi tercat (isian) --

def _sampler_kubus_cat(rng, kelas: int) -> Dict:
    if kelas == 2:
        a, b, c = sorted((rng.randint(2, 3), rng.randint(2, 5), rng.randint(3, 5)))
    elif kelas == 3:
        a, b, c = sorted((rng.randint(2, 4), rng.randint(3, 5), rng.randint(3, 5)))
    else:
        a, b, c = sorted((rng.randint(2, 6), rng.randint(3, 6), rng.randint(3, 7)))
    tanpa_alas = kelas >= 5 and rng.randrange(2) == 0
    k = rng.randint(2, 3) if kelas == 2 else rng.randint(0, 3)   # P2: pojok (3 sisi) atau rusuk (2 sisi)
    p = {"kelas": kelas, "ukuran": [a, b, c], "tanpa_alas": tanpa_alas, "k": k}
    if int(_verifikator_kubus_cat(p)) == 0:
        raise C.ParameterTidakSah("tidak ada kubus dengan sisi tercat sebanyak itu")
    return p


def _sisi_tercat(x: int, y: int, z: int, p: Mapping) -> int:
    a, b, c = p["ukuran"]
    banyak = (x == 0) + (x == a - 1) + (y == 0) + (y == b - 1) + (z == c - 1)
    if not p["tanpa_alas"]:
        banyak += (z == 0)
    return banyak


def _bangun_kubus_cat(p: Mapping) -> C.SoalLomba:
    a, b, c = p["ukuran"]
    bentuk = f"kubus besar {a} × {a} × {a}" if a == b == c else f"balok {a} × {b} × {c}"
    cat = "semua sisi luarnya dicat, kecuali alas yang menempel di lantai" if p["tanpa_alas"] else "semua sisi luarnya dicat"
    teks = (f"Sebuah {bentuk} disusun dari kubus-kubus kecil yang sama besar, lalu {cat}. "
            f"Setelah itu kubus kecil dipisahkan lagi. Ada berapa kubus kecil yang tercat tepat pada {p['k']} sisi?"
            if p["k"] else
            f"Sebuah {bentuk} disusun dari kubus-kubus kecil yang sama besar, lalu {cat}. Setelah itu kubus kecil "
            f"dipisahkan lagi. Ada berapa kubus kecil yang sama sekali tidak tercat?")
    kunci = _verifikator_kubus_cat(p)
    langkah = [f"Ada {a * b * c} kubus kecil.",
               "Kubus di pojok tercat 3 sisi, di rusuk (bukan pojok) 2 sisi, di tengah permukaan 1 sisi, di dalam 0 sisi."]
    if p["tanpa_alas"]:
        langkah.append("Alas tidak dicat, jadi kubus di lapisan paling bawah kehilangan satu sisi tercat.")
    langkah += ["Hitung tiap lapisan dari bawah ke atas dengan aturan itu.", f"Jawabannya {kunci} kubus."]
    tingkat = _TINGKAT_KUBUS_CAT[p["kelas"]]
    return D.soal("kubus_cat", p, TOPIK, C.JENIS_ISIAN, tingkat, teks, kunci, (), langkah)


def _verifikator_kubus_cat(p: Mapping) -> str:
    a, b, c = p["ukuran"]
    return str(sum(1 for x in range(a) for y in range(b) for z in range(c) if _sisi_tercat(x, y, z, p) == p["k"]))


# --- korek: batang korek untuk susunan persegi atau segitiga (isian) --------------------------
# P2: persegi berjajar satu baris (sedikit). P3: persegi berjajar satu baris. P4: segitiga berjajar atau persegi dua baris. P5: kisi m × n persegi.
# P6: kebalikannya, dari banyak batang ke banyak persegi berjajar paling banyak.

def _sampler_korek(rng, kelas: int) -> Dict:
    bentuk = {2: "persegi_baris", 3: "persegi_baris", 4: rng.choice(("segitiga_baris", "persegi_dua")), 5: "kisi",
              6: rng.choice(("kisi", "balik"))}[kelas]
    p = {"kelas": kelas, "bentuk": bentuk, "nama": rng.randrange(len(C.NAMA_ANAK)),
         "n": rng.randint(3, 12) if kelas == 2 else rng.randint(5, 30), "m": rng.randint(2, 6) if bentuk == "kisi" else 1}
    if bentuk == "balik":
        p["batang"] = rng.randint(40, 200)
    return p


def _bangun_korek(p: Mapping) -> C.SoalLomba:
    n, m, bentuk = p["n"], p["m"], p["bentuk"]
    nama = D.nama_anak(p)
    if bentuk == "persegi_baris":
        teks = f"{nama} menyusun batang korek menjadi persegi-persegi yang berjajar dalam satu baris; persegi yang bersebelahan memakai satu batang bersama. Berapa batang korek untuk {n} persegi?"
        kunci = 3 * n + 1
        langkah = ["Persegi pertama perlu 4 batang.", "Setiap persegi berikutnya hanya perlu 3 batang tambahan.",
                   f"4 + 3 × {n - 1} = {kunci}."]
    elif bentuk == "segitiga_baris":
        teks = f"{nama} menyusun batang korek menjadi segitiga-segitiga berjajar, bergantian menghadap ke atas dan ke bawah, seperti pita. Segitiga yang bersebelahan memakai satu batang bersama. Berapa batang korek untuk {n} segitiga?"
        kunci = 2 * n + 1
        langkah = ["Segitiga pertama perlu 3 batang.", "Setiap segitiga berikutnya hanya perlu 2 batang tambahan.",
                   f"3 + 2 × {n - 1} = {kunci}."]
    elif bentuk == "persegi_dua":
        teks = f"{nama} menyusun batang korek menjadi persegi-persegi dalam dua baris, masing-masing {n} persegi, rapat seperti papan. Batang di antara dua persegi dipakai bersama. Berapa batang korek seluruhnya?"
        kunci = 3 * n + 2 * (n + 1)
        langkah = [f"Garis mendatar: 3 baris garis, masing-masing {n} batang, jadi {3 * n}.",
                   f"Garis tegak: {n + 1} kolom garis, masing-masing 2 batang, jadi {2 * (n + 1)}.",
                   f"Jumlahnya {kunci}."]
    elif bentuk == "kisi":
        teks = f"{nama} menyusun batang korek menjadi kisi persegi {m} baris dan {n} kolom, rapat seperti papan catur. Batang di antara dua persegi dipakai bersama. Berapa batang korek seluruhnya?"
        kunci = (m + 1) * n + (n + 1) * m
        langkah = [f"Garis mendatar: {m + 1} baris garis, masing-masing {n} batang, jadi {(m + 1) * n}.",
                   f"Garis tegak: {n + 1} kolom garis, masing-masing {m} batang, jadi {(n + 1) * m}.",
                   f"Jumlahnya {kunci}."]
    else:
        b = p["batang"]
        teks = f"{nama} punya {b} batang korek. Ia menyusun persegi-persegi berjajar dalam satu baris; persegi yang bersebelahan memakai satu batang bersama. Paling banyak berapa persegi yang bisa ia buat?"
        kunci = (b - 1) // 3
        langkah = ["Persegi pertama perlu 4 batang, tiap persegi berikutnya 3 batang, jadi n persegi perlu 3n + 1 batang.",
                   f"3n + 1 tidak boleh lebih dari {b}, jadi 3n tidak lebih dari {b - 1}.",
                   f"n paling besar = {b - 1} : 3 dibulatkan ke bawah = {kunci}."]
    tingkat = _TINGKAT_KOREK[p["kelas"]]
    return D.soal("korek", p, TOPIK, C.JENIS_ISIAN, tingkat, teks, str(kunci), (), langkah)


def _batang_kisi(baris: int, kolom: int) -> int:
    """Banyak batang dengan menambah persegi satu per satu dan mencatat rusuk yang belum ada."""
    rusuk = set()
    for r in range(baris):
        for c in range(kolom):
            rusuk |= {("h", r, c), ("h", r + 1, c), ("v", r, c), ("v", r, c + 1)}
    return len(rusuk)


def _verifikator_korek(p: Mapping) -> str:
    bentuk, n = p["bentuk"], p["n"]
    if bentuk == "persegi_baris":
        return str(_batang_kisi(1, n))
    if bentuk == "persegi_dua":
        return str(_batang_kisi(2, n))
    if bentuk == "kisi":
        return str(_batang_kisi(p["m"], n))
    if bentuk == "segitiga_baris":
        rusuk = set()
        for i in range(n):          # pita: segitiga genap menghadap ke atas, ganjil ke bawah
            k = i // 2
            if i % 2 == 0:
                titik = (("b", k), ("b", k + 1), ("t", k))
            else:
                titik = (("t", k), ("t", k + 1), ("b", k + 1))
            rusuk |= {frozenset((titik[0], titik[1])), frozenset((titik[1], titik[2])), frozenset((titik[0], titik[2]))}
        return str(len(rusuk))
    banyak = 0
    while _batang_kisi(1, banyak + 1) <= p["batang"]:
        banyak += 1
    return str(banyak)


KELUARGA = KELUARGA + (
    D.Keluarga("putar_cermin", TOPIK, C.JENIS_PG, _TINGKAT_PUTAR_CERMIN, (2, 3, 4, 5, 6),
               _sampler_putar_cermin, _bangun_putar_cermin, _verifikator_putar_cermin),
    D.Keluarga("kubus_cat", TOPIK, C.JENIS_ISIAN, _TINGKAT_KUBUS_CAT, (2, 3, 4, 5, 6),
               _sampler_kubus_cat, _bangun_kubus_cat, _verifikator_kubus_cat),
    D.Keluarga("korek", TOPIK, C.JENIS_ISIAN, _TINGKAT_KOREK, (2, 3, 4, 5, 6),
               _sampler_korek, _bangun_korek, _verifikator_korek),
)
