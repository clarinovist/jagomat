"""Template SASMO khusus kelas 2 (id `sasmo_p2_<nama>`), bagian c: tumpukan kubus, jaring kubus, piktogram dan tabel turus.

Ketiganya bergambar (SVG dari primitif `contest_svg_*`, warna dari `design_tokens`). Verifikator independen dari `bangun`:
menghitung kubus dari himpunan sel (baris, kolom, lapis), melipat jaring di ruang 3 dimensi dengan menggelindingkan
kubus, dan menghitung benda satu per satu dari data mentah.
"""
from __future__ import annotations

from typing import Dict, List, Mapping, Sequence, Set, Tuple

import contest_core as C
import contest_sasmo_dasar as D
import contest_svg_common as G
import contest_svg_geometry as V
import design_tokens as T
from contest_templates_sasmo_p2 import _tunggal

KELAS_P2 = (2,)
_TINGKAT = {"tumpukan_kubus": 2, "jaring_kubus": 3, "piktogram": 1}


# --- tumpukan_kubus: hitung kubus satuan pada gambar tumpukan isometrik (isian, geometri, bergambar) -------------
# Denah `tinggi[baris][kolom]`: baris 0 dan kolom 0 adalah pojok belakang, terjauh dari pengamat. Pengamat melihat dari
# depan-atas: baris membesar ke arah kanan-bawah layar, kolom membesar ke arah kiri-bawah layar. Tinggi tidak boleh naik
# ke arah pengamat (baris atau kolom bertambah), jadi tidak ada tumpukan yang tertutup penuh dan bentuknya terbaca
# utuh dari gambar. Kubus di bagian bawah yang tertutup tetap dihitung (tumpukan padat dari lantai).

_TINGGI_MAKS = 3
_KUBUS_LEBAR = 22      # setengah lebar belah ketupat sisi atas
_KUBUS_MIRING = 13     # setengah tinggi belah ketupat sisi atas
_KUBUS_TINGGI = 2 * _KUBUS_MIRING   # tinggi rusuk tegak = tinggi belah ketupat (proyeksi isometrik)
_TEPI_KUBUS = 12
_LAPIS = ("paling bawah", "kedua", "ketiga")
_MODEL_TUMPUKAN = ("total", "lengkapi")


def _menurun(tinggi: Sequence[Sequence[int]]) -> bool:
    """Tinggi tidak naik ke arah pengamat (baris atau kolom bertambah)."""
    return all((i == 0 or tinggi[i][j] <= tinggi[i - 1][j]) and (j == 0 or tinggi[i][j] <= tinggi[i][j - 1])
               for i in range(len(tinggi)) for j in range(len(tinggi[i])))


def _denah_acak(rng, baris: int, kolom: int) -> List[List[int]]:
    tinggi: List[List[int]] = []
    for i in range(baris):
        satu: List[int] = []
        for j in range(kolom):
            batas = _TINGGI_MAKS if i == 0 else tinggi[i - 1][j]
            batas = min(batas, satu[j - 1]) if j else batas
            terendah = 2 if (i, j) == (0, 0) else (0 if rng.random() < 0.3 else min(1, batas))
            satu.append(rng.randint(min(terendah, batas), batas))
        tinggi.append(satu)
    return tinggi


def _sel_kubus(tinggi: Sequence[Sequence[int]]) -> Set[Tuple[int, int, int]]:
    """Himpunan sel (baris, kolom, lapis) yang terisi kubus satuan."""
    return {(i, j, k) for i, baris in enumerate(tinggi) for j, h in enumerate(baris) for k in range(h)}


def _sampler_tumpukan_kubus(rng, kelas: int) -> Dict:
    tinggi = _denah_acak(rng, rng.randint(2, 3), rng.randint(2, 3))
    p = {"kelas": kelas, "tinggi": tinggi, "model": rng.choice(_MODEL_TUMPUKAN),
         "nama": rng.randrange(len(C.NAMA_ANAK))}
    if not _menurun(tinggi):
        raise C.ParameterTidakSah("tinggi naik ke arah pengamat")
    if sum(1 for baris in tinggi for h in baris if h) < 4 or len(_sel_kubus(tinggi)) < 6:
        raise C.ParameterTidakSah("tumpukan terlalu sedikit")
    if p["model"] == "lengkapi" and _kekurangan(tinggi) == 0:
        raise C.ParameterTidakSah("semua tumpukan sudah sama tinggi")
    return p


def _kekurangan(tinggi: Sequence[Sequence[int]]) -> int:
    tertinggi = max(max(baris) for baris in tinggi)
    return sum(tertinggi - h for baris in tinggi for h in baris if h)


def _verifikator_tumpukan_kubus(p: Mapping) -> str:
    sel = _sel_kubus(p["tinggi"])
    if p["model"] == "total":
        return str(len(sel))
    tertinggi = max(k for _, _, k in sel) + 1
    tumpukan = {(i, j) for i, j, _ in sel}
    padat = {(i, j, k) for i, j in tumpukan for k in range(tertinggi)}
    return str(len(padat - sel))


def _proyeksi(i: float, j: float, k: float) -> Tuple[float, float]:
    return ((i - j) * _KUBUS_LEBAR, (i + j) * _KUBUS_MIRING - k * _KUBUS_TINGGI)


def _sisi_kubus(i: int, j: int, k: int, geser: Tuple[float, float]) -> str:
    """Tiga sisi tampak satu kubus: kiri (menghadap kolom bertambah), kanan (menghadap baris bertambah), atas."""
    sisi = (([(i, j + 1, k), (i + 1, j + 1, k), (i + 1, j + 1, k + 1), (i, j + 1, k + 1)], T.GEO_LOMBA_BIRU_MUDA),
            ([(i + 1, j, k), (i + 1, j + 1, k), (i + 1, j + 1, k + 1), (i + 1, j, k + 1)], T.GEO_LOMBA_HIJAU_MUDA),
            ([(i, j, k + 1), (i + 1, j, k + 1), (i + 1, j + 1, k + 1), (i, j + 1, k + 1)], T.GEO_LOMBA_KREM))
    hasil = []
    for sudut, warna in sisi:
        titik = [(x + geser[0], y + geser[1]) for x, y in (_proyeksi(*s) for s in sudut)]
        hasil.append(V.tandai(G.poligon(titik, isi=warna, tebal=T.GEO_GARIS_TIPIS), kubus=f"{i},{j},{k}"))
    return "".join(hasil)


def _svg_tumpukan(tinggi: Sequence[Sequence[int]]) -> str:
    """Gambar dari belakang ke depan dan dari bawah ke atas (urutan jumlah baris + kolom + lapis)."""
    sel = sorted(_sel_kubus(tinggi), key=lambda s: (sum(s), s))
    sudut = [_proyeksi(i + a, j + b, k + c) for i, j, k in sel for a in (0, 1) for b in (0, 1) for c in (0, 1)]
    kiri, atas = min(x for x, _ in sudut), min(y for _, y in sudut)
    geser = (_TEPI_KUBUS - kiri, _TEPI_KUBUS - atas)
    lebar = max(x for x, _ in sudut) + geser[0] + _TEPI_KUBUS
    tinggi_svg = max(y for _, y in sudut) + geser[1] + _TEPI_KUBUS
    isi = "".join(_sisi_kubus(i, j, k, geser) for i, j, k in sel)
    return G.bungkus(isi, lebar, tinggi_svg, "Gambar tumpukan kubus kecil yang sama besar")


def _langkah_tumpukan(p: Mapping) -> Tuple[int, List[str]]:
    tinggi = p["tinggi"]
    tertinggi = max(max(baris) for baris in tinggi)
    if p["model"] == "total":
        lapis = [sum(1 for baris in tinggi for h in baris if h > k) for k in range(tertinggi)]
        langkah = [f"Lapisan {_LAPIS[k]} ada {n} kubus (satu untuk tiap tumpukan yang setinggi itu atau lebih)."
                   for k, n in enumerate(lapis)]
        langkah.append(" + ".join(str(n) for n in lapis) + f" = {sum(lapis)} kubus.")
        return sum(lapis), langkah
    kurang = [tertinggi - h for baris in tinggi for h in baris if h]
    return sum(kurang), [f"Tumpukan yang paling tinggi ada {tertinggi} kubus.",
                         "Kekurangan tiap tumpukan: " + ", ".join(str(n) for n in kurang) + ".",
                         " + ".join(str(n) for n in kurang) + f" = {sum(kurang)} kubus lagi."]


def _bangun_tumpukan_kubus(p: Mapping) -> C.SoalLomba:
    kunci, langkah = _langkah_tumpukan(p)
    awal = (f"{D.nama_anak(p)} menyusun kubus-kubus kecil yang sama besar seperti pada gambar. Semua kubus bertumpuk "
            "rapat dari lantai: tidak ada kubus yang melayang dan tidak ada ruang kosong yang tersembunyi di bawah "
            "atau di belakang tumpukan.")
    if p["model"] == "total":
        tanya = "Berapa banyak kubus seluruhnya? Kubus yang tertutup tetap dihitung."
    else:
        tanya = "Berapa kubus lagi yang diperlukan agar semua tumpukan yang ada setinggi tumpukan yang paling tinggi?"
    return D.soal("tumpukan_kubus", p, "geometri", C.JENIS_ISIAN, _TINGKAT["tumpukan_kubus"], f"{awal} {tanya}",
                  str(kunci), (), langkah, svg=_svg_tumpukan(p["tinggi"]))


# --- jaring_kubus: sisi yang berhadapan pada jaring kubus bergambar (PG, geometri, bergambar) ------------------
# Sebelas jaring kubus sah (sel (baris, kolom) terurut) beserta pasangan sisi berhadapan menurut indeks sel. Jaring
# dipakai dengan diputar/dicerminkan; indeks sel tetap, jadi pasangan tetap berlaku. Verifikator tidak memakai tabel ini:
# ia melipat jaring yang benar-benar tergambar.

_JARING = (
    (((0, 0), (0, 1), (0, 2), (1, 1), (2, 1), (3, 1)), ((0, 2), (1, 4), (3, 5))),
    (((0, 0), (0, 1), (0, 2), (1, 2), (1, 3), (1, 4)), ((0, 2), (1, 4), (3, 5))),
    (((0, 0), (0, 1), (1, 1), (1, 2), (1, 3), (2, 1)), ((0, 3), (1, 5), (2, 4))),
    (((0, 0), (0, 1), (1, 1), (1, 2), (1, 3), (2, 2)), ((0, 3), (1, 5), (2, 4))),
    (((0, 0), (0, 1), (1, 1), (1, 2), (1, 3), (2, 3)), ((0, 3), (1, 5), (2, 4))),
    (((0, 0), (0, 1), (1, 1), (1, 2), (2, 1), (3, 1)), ((0, 3), (1, 4), (2, 5))),
    (((0, 0), (0, 1), (1, 1), (1, 2), (2, 2), (2, 3)), ((0, 3), (1, 4), (2, 5))),
    (((0, 0), (0, 1), (1, 1), (2, 1), (2, 2), (3, 1)), ((0, 4), (1, 3), (2, 5))),
    (((0, 0), (0, 1), (1, 1), (2, 1), (3, 1), (3, 2)), ((0, 5), (1, 3), (2, 4))),
    (((0, 1), (1, 0), (1, 1), (1, 2), (1, 3), (2, 1)), ((0, 5), (1, 3), (2, 4))),
    (((0, 1), (1, 0), (1, 1), (1, 2), (1, 3), (2, 2)), ((0, 5), (1, 3), (2, 4))),
)
# Gambar di enam sisi; hanya nama yang dipakai sebagai pilihan, bukan huruf, supaya tidak tertukar dengan huruf pilihan A-E.
_GAMBAR = (("bintang", "⭐"), ("bulan", "🌙"), ("apel", "🍎"), ("ikan", "🐟"), ("bunga", "🌸"), ("mobil", "🚗"))
_SEL_JARING = 46
_TEPI_JARING = 10
_UKURAN_GAMBAR = 26
_NORMAL = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))   # sisi 2n dan 2n+1 berhadapan
# Menggelinding ke kotak tetangga (selisih baris, kolom): memutar semua normal 90 derajat.
_GELINDING = {(0, 1): lambda v: (v[2], v[1], -v[0]), (0, -1): lambda v: (-v[2], v[1], v[0]),
              (-1, 0): lambda v: (v[0], v[2], -v[1]), (1, 0): lambda v: (v[0], -v[2], v[1])}


def _transformasi(sel: Sequence[Sequence[int]], putar: int, cermin: bool) -> List[List[int]]:
    hasil = [tuple(s) for s in sel]
    for _ in range(putar):
        hasil = [(c, -r) for r, c in hasil]
    if cermin:
        hasil = [(r, -c) for r, c in hasil]
    atas, kiri = min(r for r, _ in hasil), min(c for _, c in hasil)
    return [[r - atas, c - kiri] for r, c in hasil]


def _sampler_jaring_kubus(rng, kelas: int) -> Dict:
    jaring = rng.randrange(len(_JARING))
    return {"kelas": kelas, "jaring": jaring, "sel": _transformasi(_JARING[jaring][0], rng.randrange(4), rng.random() < 0.5),
            "gambar": rng.sample(range(len(_GAMBAR)), 6), "tanya": rng.randrange(6)}


def _lipat(sel: Sequence[Sequence[int]]) -> List[int]:
    """Lipat jaring dengan menggelindingkan kubus (BFS) dari kotak pertama; sisi kubus yang menyentuh lantai di tiap kotak.

    Mengembalikan nomor sisi kubus (0..5) untuk tiap kotak, sehingga sisi berhadapan adalah nomor 2n dan 2n+1.
    Jaring tidak tersambung atau yang tidak membentuk enam sisi berbeda -> ParameterTidakSah.
    """
    kotak = [tuple(s) for s in sel]
    keadaan = {kotak[0]: list(_NORMAL)}
    antrean = [kotak[0]]
    while antrean:
        baris, kolom = antrean.pop(0)
        for (db, dk), putar in _GELINDING.items():
            tetangga = (baris + db, kolom + dk)
            if tetangga in kotak and tetangga not in keadaan:
                keadaan[tetangga] = [putar(v) for v in keadaan[(baris, kolom)]]
                antrean.append(tetangga)
    if len(keadaan) != len(kotak):
        raise C.ParameterTidakSah("jaring tidak tersambung")
    sisi = [next(n for n, v in enumerate(keadaan[k]) if v == (0, 0, -1)) for k in kotak]
    if sorted(sisi) != list(range(6)):
        raise C.ParameterTidakSah("bukan jaring kubus")
    return sisi


def _verifikator_jaring_kubus(p: Mapping) -> str:
    sisi = _lipat(p["sel"])
    lawan = _tunggal([i for i, s in enumerate(sisi) if s == sisi[p["tanya"]] ^ 1])
    return _GAMBAR[p["gambar"][lawan]][0]


def _svg_jaring(p: Mapping) -> str:
    isi = []
    for indeks, (baris, kolom) in enumerate(p["sel"]):
        x, y = _TEPI_JARING + kolom * _SEL_JARING, _TEPI_JARING + baris * _SEL_JARING
        nama, gambar = _GAMBAR[p["gambar"][indeks]]
        isi.append(V.tandai(G.kotak(x, y, _SEL_JARING, _SEL_JARING, isi=T.GEO_LOMBA_KREM), sel=f"{baris},{kolom}"))
        isi.append(V.tandai(G.teks(x + _SEL_JARING / 2, y + _SEL_JARING / 2 + 2, gambar, ukuran=_UKURAN_GAMBAR),
                            gambar=nama))
    lebar = (max(k for _, k in p["sel"]) + 1) * _SEL_JARING + 2 * _TEPI_JARING
    tinggi = (max(b for b, _ in p["sel"]) + 1) * _SEL_JARING + 2 * _TEPI_JARING
    return G.bungkus("".join(isi), lebar, tinggi, "Jaring kubus yang terdiri dari enam kotak bergambar")


def _bersebelahan(a: Sequence[int], b: Sequence[int]) -> bool:
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1


def _segaris_terpisah_satu(sel: Sequence[Sequence[int]], a: int, b: int) -> bool:
    """Kotak a dan b segaris dengan tepat satu kotak jaring di antara keduanya."""
    (ra, ca), (rb, cb) = sel[a], sel[b]
    tengah = ((ra + rb) // 2, (ca + cb) // 2)
    return (ra == rb and abs(ca - cb) == 2 or ca == cb and abs(ra - rb) == 2) and list(tengah) in [list(s) for s in sel]


def _langkah_lawan(p: Mapping, nama: Sequence[str], kunci: str) -> str:
    tanya = p["tanya"]
    if _segaris_terpisah_satu(p["sel"], tanya, nama.index(kunci)):
        return (f"{nama[tanya]} dan {kunci} segaris dan terpisah satu kotak, jadi setelah dilipat keduanya berhadapan.")
    return (f"Jadikan {nama[tanya]} sebagai alas kubus. Setelah dilipat, tutup di atasnya adalah {kunci}, "
            f"jadi {kunci} berhadapan dengan {nama[tanya]}.")


def _bangun_jaring_kubus(p: Mapping) -> C.SoalLomba:
    sel, tanya = p["sel"], p["tanya"]
    lawan = {a: b for a, b in _JARING[p["jaring"]][1]}
    lawan.update({b: a for a, b in _JARING[p["jaring"]][1]})
    nama = [_GAMBAR[g][0] for g in p["gambar"]]
    kunci = nama[lawan[tanya]]
    tetangga = [i for i in range(6) if i != tanya and _bersebelahan(sel[i], sel[tanya])]
    lain = [i for i in range(6) if i not in (tanya, lawan[tanya]) and i not in tetangga]
    kandidat = ([C.Pengecoh(nama[i], "kotak yang menempel di jaring dikira berhadapan") for i in tetangga]
                + [C.Pengecoh(nama[i], "kotak yang berjauhan di jaring dikira berhadapan") for i in lain])
    teks = (f"Jaring kubus di bawah dilipat menjadi sebuah kubus. Setiap kotak bergambar berbeda. "
            f"Gambar apa yang berhadapan dengan gambar {nama[tanya]}?")
    langkah = ["Kotak yang saling menempel di jaring menjadi sisi yang bersebelahan setelah dilipat, bukan yang berhadapan.",
               f"Kotak {nama[tanya]} menempel pada: " + ", ".join(nama[i] for i in tetangga) + ". Semuanya bersebelahan dengannya.",
               _langkah_lawan(p, nama, kunci)]
    return D.soal("jaring_kubus", p, "geometri", C.JENIS_PG, _TINGKAT["jaring_kubus"], teks, kunci,
                  D.ambil_pengecoh(kunci, kandidat), langkah, svg=_svg_jaring(p))


# --- piktogram: baca piktogram (satu gambar mewakili beberapa benda) atau tabel turus (isian, statistika) ----------

_KONTEKS = (
    ("hewan peliharaan di satu RT", "ekor", "hewan", ("kucing", "kelinci", "burung", "ikan", "ayam")),
    ("mainan di sebuah toko", "buah", "mainan", ("bola", "boneka", "mobil", "balok", "layangan")),
    ("bunga di sebuah kebun", "tangkai", "bunga", ("mawar", "melati", "anggrek", "kenanga", "tulip")),
    ("buku di perpustakaan kelas", "buku", "", ("dongeng", "sains", "komik", "pantun", "cerita")),
)
_WARNA_KATEGORI = (T.GEO_LOMBA_MERAH, T.GEO_LOMBA_BIRU, T.GEO_LOMBA_KUNING, T.GEO_LOMBA_HIJAU)
_SKALA_PIKTOGRAM = (2, 5, 10)
_MAKS_GAMBAR = 8
_MAKS_TURUS = 14
_ISI_IKAT = 5
_LEBAR_PIK, _BARIS_PIK, _ATAS_PIK = 340, 34, 34
_X_LABEL, _X_ISI, _JARAK_GAMBAR, _JARI_GAMBAR = 92, 106, 28, 10
_JARAK_TURUS, _TINGGI_TURUS, _JARAK_IKAT = 9, 11, 14


def _sampler_piktogram(rng, kelas: int) -> Dict:
    model = rng.choice(("piktogram", "turus"))
    kategori = rng.sample(range(5), rng.randint(3, 4))
    jumlah = [rng.randint(1, _MAKS_GAMBAR if model == "piktogram" else _MAKS_TURUS) for _ in kategori]
    a, b = rng.sample(range(len(kategori)), 2)
    p = {"kelas": kelas, "model": model, "konteks": rng.randrange(len(_KONTEKS)), "kategori": kategori,
         "jumlah": jumlah, "k": rng.choice(_SKALA_PIKTOGRAM) if model == "piktogram" else 1,
         "tanya": rng.choice(("satu", "total", "selisih")), "a": a, "b": b}
    if p["tanya"] == "selisih":
        if jumlah[a] == jumlah[b]:
            raise C.ParameterTidakSah("dua kelompok sama banyak")
        p["a"], p["b"] = (a, b) if jumlah[a] > jumlah[b] else (b, a)
    return p


def _verifikator_piktogram(p: Mapping) -> str:
    """Hitung dari data mentah: satu elemen daftar untuk setiap benda yang diwakili."""
    benda = []
    for kategori, banyak in zip(p["kategori"], p["jumlah"]):
        for _ in range(banyak):
            benda.extend([kategori] * p["k"])
    tiap = lambda posisi: sum(1 for b in benda if b == p["kategori"][posisi])   # noqa: E731
    if p["tanya"] == "satu":
        return str(tiap(p["a"]))
    if p["tanya"] == "total":
        return str(len(benda))
    selisih = tiap(p["a"]) - tiap(p["b"])
    if selisih <= 0:
        raise C.ParameterTidakSah("selisih tidak positif")
    return str(selisih)


def _svg_piktogram(p: Mapping) -> str:
    judul, _, _, kata = _KONTEKS[p["konteks"]]
    isi = []
    turus = p["model"] == "turus"
    if not turus:
        isi.append(G.lingkaran(_X_ISI + _JARI_GAMBAR, 16, _JARI_GAMBAR))
        isi.append(G.teks(_X_ISI + 2 * _JARI_GAMBAR + 8, 16, f"= {p['k']}", ukuran=15, jangkar="start"))
    for baris, (kategori, banyak) in enumerate(zip(p["kategori"], p["jumlah"])):
        y = _ATAS_PIK + baris * _BARIS_PIK + _BARIS_PIK / 2
        isi.append(G.teks(_X_LABEL, y, kata[kategori].capitalize(), ukuran=14, jangkar="end"))
        isi.append(_baris_turus(kategori, banyak, y) if turus else _baris_gambar(baris, kategori, banyak, y))
    tinggi = _ATAS_PIK + len(p["kategori"]) * _BARIS_PIK + 8
    alt = "Tabel turus banyak benda tiap kelompok" if turus else "Piktogram banyak benda tiap kelompok"
    return G.bungkus("".join(isi), _LEBAR_PIK, tinggi, alt)


def _baris_gambar(baris: int, kategori: int, banyak: int, y: float) -> str:
    return "".join(V.tandai(G.lingkaran(_X_ISI + _JARI_GAMBAR + n * _JARAK_GAMBAR, y, _JARI_GAMBAR,
                                        isi=_WARNA_KATEGORI[baris]), gambar=kategori) for n in range(banyak))


def _baris_turus(kategori: int, banyak: int, y: float) -> str:
    """Turus ikat lima: empat goresan tegak dan satu goresan miring yang mencoret keempatnya."""
    isi = []
    for ikat in range(-(-banyak // _ISI_IKAT)):
        x0 = _X_ISI + ikat * (4 * _JARAK_TURUS + _JARAK_IKAT + _JARAK_TURUS)
        satu_ikat = min(_ISI_IKAT, banyak - ikat * _ISI_IKAT)
        for n in range(min(satu_ikat, 4)):
            isi.append(V.tandai(G.garis(x0 + n * _JARAK_TURUS, y - _TINGGI_TURUS, x0 + n * _JARAK_TURUS, y + _TINGGI_TURUS),
                                turus=kategori))
        if satu_ikat == _ISI_IKAT:
            isi.append(V.tandai(G.garis(x0 - 4, y + _TINGGI_TURUS - 2, x0 + 3 * _JARAK_TURUS + 4, y - _TINGGI_TURUS + 2),
                                turus=kategori))
    return "".join(isi)


def _hitung_turus(banyak: int) -> str:
    ikat, sisa = divmod(banyak, _ISI_IKAT)
    if not ikat:
        return f"{sisa} goresan, jadi {banyak}"
    return f"{ikat} ikat lima" + (f" dan {sisa} goresan" if sisa else "") + f", jadi {banyak}"


def _pertanyaan_piktogram(p: Mapping) -> str:
    _, satuan, semua, kata = _KONTEKS[p["konteks"]]
    a, b = kata[p["kategori"][p["a"]]], kata[p["kategori"][p["b"]]]
    if p["tanya"] == "satu":
        return f"Berapa {satuan} {a}?"
    if p["tanya"] == "total":
        return " ".join(x for x in ("Berapa", satuan, semua, "seluruhnya?") if x)
    return f"{a.capitalize()} lebih banyak berapa {satuan} daripada {b}?"


def _langkah_piktogram(p: Mapping, nilai: Sequence[int]) -> List[str]:
    _, satuan, _, kata = _KONTEKS[p["konteks"]]
    nama = [kata[k].capitalize() for k in p["kategori"]]
    a, b = p["a"], p["b"]
    if p["model"] == "piktogram":
        langkah = [f"Setiap gambar mewakili {p['k']} {satuan}, jadi banyaknya = banyak gambar × {p['k']}."]
        rinci = lambda i: f"{nama[i]}: {p['jumlah'][i]} gambar × {p['k']} = {nilai[i]}."   # noqa: E731
    else:
        langkah = ["Empat goresan tegak yang dicoret satu garis miring berarti lima; goresan lainnya dihitung satu-satu."]
        rinci = lambda i: f"{nama[i]}: {_hitung_turus(p['jumlah'][i])}."   # noqa: E731
    if p["tanya"] == "satu":
        return langkah + [rinci(a)]
    if p["tanya"] == "total":
        return langkah + [" ".join(rinci(i) for i in range(len(nama))),
                          " + ".join(str(v) for v in nilai) + f" = {sum(nilai)}."]
    return langkah + [rinci(a) + " " + rinci(b), f"Selisih: {nilai[a]} − {nilai[b]} = {nilai[a] - nilai[b]}."]


def _bangun_piktogram(p: Mapping) -> C.SoalLomba:
    judul, satuan, _, _ = _KONTEKS[p["konteks"]]
    nilai = [n * p["k"] for n in p["jumlah"]]
    kunci = {"satu": nilai[p["a"]], "total": sum(nilai), "selisih": nilai[p["a"]] - nilai[p["b"]]}[p["tanya"]]
    if p["model"] == "piktogram":
        awal = f"Piktogram di bawah menunjukkan banyak {judul}. Setiap gambar mewakili {p['k']} {satuan}."
    else:
        awal = (f"Tabel turus di bawah mencatat banyak {judul}. Empat goresan tegak yang dicoret satu garis miring "
                f"berarti lima.")
    return D.soal("piktogram", p, "statistika", C.JENIS_ISIAN, _TINGKAT["piktogram"], f"{awal} {_pertanyaan_piktogram(p)}",
                  str(kunci), (), _langkah_piktogram(p, nilai), svg=_svg_piktogram(p))


KELUARGA = (
    D.Keluarga("tumpukan_kubus", "geometri", C.JENIS_ISIAN, _TINGKAT["tumpukan_kubus"], KELAS_P2,
               _sampler_tumpukan_kubus, _bangun_tumpukan_kubus, _verifikator_tumpukan_kubus),
    D.Keluarga("jaring_kubus", "geometri", C.JENIS_PG, _TINGKAT["jaring_kubus"], KELAS_P2,
               _sampler_jaring_kubus, _bangun_jaring_kubus, _verifikator_jaring_kubus),
    D.Keluarga("piktogram", "statistika", C.JENIS_ISIAN, _TINGKAT["piktogram"], KELAS_P2,
               _sampler_piktogram, _bangun_piktogram, _verifikator_piktogram),
)
