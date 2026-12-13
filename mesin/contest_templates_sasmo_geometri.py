"""Template SASMO Geometri & Pengukuran (id `sasmo_p<kelas>_<nama>`): kalender, jam, dan (bergambar) bangun.

Verifikator menghitung ulang dengan simulasi langkah demi langkah (hari demi hari, menit demi menit), bukan rumus
`bangun`.
"""
from __future__ import annotations

import datetime
from typing import Dict, List, Mapping

import contest_core as C
import contest_sasmo_dasar as D

_TINGKAT_KALENDER_HARI = {2: 2, 3: 2, 4: 1, 5: 1, 6: 1}   # relatif terhadap kelas (Latihan butuh tiap tingkat)
_TINGKAT_HITUNG_SEGITIGA = {2: 2, 3: 1, 4: 1, 5: 1, 6: 1}   # relatif terhadap kelas (Latihan butuh tiap tingkat)
_TINGKAT_HITUNG_PERSEGI_PANJANG = {2: 3, 3: 1, 4: 2, 5: 2, 6: 2}   # relatif terhadap kelas (Latihan butuh tiap tingkat)
_TINGKAT_LUAS_ARSIR = {3: 1, 4: 2, 5: 2, 6: 2}   # relatif terhadap kelas (Latihan butuh tiap tingkat)
TOPIK = "geometri"
HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober",
         "November", "Desember")
TAHUN = (2025, 2035)


# --- kalender_hari: hari apa pada tanggal lain (PG) -----------------------------------------
# P2: selisih 2–20 hari. P3: selisih 8–40 hari. P4: 40–150 hari. P5: 150–400 hari. P6: 400–1500 hari (melewati tahun kabisat).

_KALENDER_SELISIH = {2: (2, 20), 3: (8, 40), 4: (40, 150), 5: (150, 400), 6: (400, 1500)}


def _tanggal(teks_iso: str) -> datetime.date:
    return datetime.date.fromisoformat(teks_iso)


def _tulis_tanggal(t: datetime.date) -> str:
    return f"{t.day} {BULAN[t.month - 1]} {t.year}"


def _sampler_kalender_hari(rng, kelas: int) -> Dict:
    awal = datetime.date(TAHUN[0], 1, 1) + datetime.timedelta(days=rng.randrange(365 * 6))
    selisih = rng.randint(*_KALENDER_SELISIH[kelas])
    return {"kelas": kelas, "awal": awal.isoformat(), "selisih": selisih}


def _bangun_kalender_hari(p: Mapping) -> C.SoalLomba:
    awal = _tanggal(p["awal"])
    akhir = awal + datetime.timedelta(days=p["selisih"])
    hari_awal = awal.weekday()
    kunci_i = (hari_awal + p["selisih"]) % 7
    teks = (f"Tanggal {_tulis_tanggal(awal)} jatuh pada hari {HARI[hari_awal]}. "
            f"Hari apakah tanggal {_tulis_tanggal(akhir)}?")
    kandidat = [
        C.Pengecoh(HARI[(kunci_i + 1) % 7], "ikut menghitung tanggal awal sehingga lebih satu hari"),
        C.Pengecoh(HARI[(kunci_i - 1) % 7], "kurang satu hari saat menghitung selisih"),
        C.Pengecoh(HARI[(hari_awal + p["selisih"] % 10) % 7], "membagi selisih hari dengan 10, bukan 7"),
        C.Pengecoh(HARI[(kunci_i + 2) % 7], "lupa banyak hari bulan Februari atau bulan 31 hari"),
        C.Pengecoh(HARI[(kunci_i - 2) % 7], "salah menjumlah banyak hari tiap bulan"),
        C.Pengecoh(HARI[(kunci_i + 3) % 7], "salah menghitung sisa pembagian dengan 7"),
    ]
    pengecoh = D.ambil_pengecoh(HARI[kunci_i], kandidat)
    langkah = [
        f"Dari {_tulis_tanggal(awal)} sampai {_tulis_tanggal(akhir)} ada {p['selisih']} hari.",
        "Setiap 7 hari, hari kembali sama.",
        f"{p['selisih']} = 7 × {p['selisih'] // 7} + {p['selisih'] % 7}, jadi sisanya {p['selisih'] % 7} hari.",
        f"{HARI[hari_awal]} maju {p['selisih'] % 7} hari menjadi {HARI[kunci_i]}.",
    ]
    tingkat = _TINGKAT_KALENDER_HARI[p["kelas"]]
    return D.soal("kalender_hari", p, TOPIK, C.JENIS_PG, tingkat, teks, HARI[kunci_i], pengecoh, langkah)


def _kabisat(tahun: int) -> bool:
    return tahun % 4 == 0 and (tahun % 100 != 0 or tahun % 400 == 0)


def _verifikator_kalender_hari(p: Mapping) -> str:
    panjang = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    y, m, d = (int(x) for x in p["awal"].split("-"))
    hari = datetime.date(y, m, d).weekday()
    for _ in range(p["selisih"]):
        batas = 29 if (m == 2 and _kabisat(y)) else panjang[m - 1]
        d += 1
        if d > batas:
            d, m = 1, m + 1
            if m > 12:
                m, y = 1, y + 1
        hari = (hari + 1) % 7
    return HARI[hari]


# --- jam: selang waktu (P2–P4) atau sudut jarum jam (P5–P6) (PG) -----------------------------
# P2: menit kelipatan 15 dan lama paling lama 2 jam 45 menit (jam setengah/seperempat).

def _sampler_jam(rng, kelas: int) -> Dict:
    if kelas == 2:
        return {"kelas": kelas, "mode": "selang", "jam": rng.randint(6, 15), "menit": rng.randrange(0, 60, 15),
                "lama_jam": rng.randint(1, 2), "lama_menit": rng.randrange(15, 60, 15),
                "nama": rng.randrange(len(C.NAMA_ANAK))}
    if kelas <= 4:
        return {"kelas": kelas, "mode": "selang", "jam": rng.randint(6, 15), "menit": rng.randrange(5, 60, 5),
                "lama_jam": rng.randint(1, 3), "lama_menit": rng.randrange(15, 60, 5),
                "nama": rng.randrange(len(C.NAMA_ANAK))}
    menit = rng.randrange(0, 60, 2)
    p = {"kelas": kelas, "mode": "sudut", "jam": rng.randint(1, 12), "menit": menit}
    if menit == 0:
        raise C.ParameterTidakSah("sudut jam tepat terlalu mudah")
    return p


def _hh(jam: int, menit: int) -> str:
    return f"{jam:02d}.{menit:02d}"


def _sudut(jam: int, menit: int) -> int:
    setengah = abs((jam % 12) * 60 + menit - 12 * menit)     # dalam satuan setengah derajat
    setengah = min(setengah, 720 - setengah)
    return setengah // 2


def _bangun_jam(p: Mapping) -> C.SoalLomba:
    if p["mode"] == "selang":
        total = p["jam"] * 60 + p["menit"] + p["lama_jam"] * 60 + p["lama_menit"]
        kunci = _hh(total // 60 % 24, total % 60)
        teks = (f"{D.nama_anak(p)} mulai belajar pukul {_hh(p['jam'], p['menit'])} dan belajar selama "
                f"{p['lama_jam']} jam {p['lama_menit']} menit. Pukul berapa ia selesai?")
        tanpa_simpan = _hh(p["jam"] + p["lama_jam"], (p["menit"] + p["lama_menit"]) % 60)
        kandidat = [
            C.Pengecoh(tanpa_simpan, "lupa menambah 1 jam saat menit lebih dari 60"),
            C.Pengecoh(_hh((total // 60 + 1) % 24, total % 60), "menambah jam dua kali"),
            C.Pengecoh(_hh((total // 60 - 1) % 24, total % 60), "kurang satu jam"),
            C.Pengecoh(_hh(total // 60 % 24, (total + 10) % 60), "salah menjumlah menit"),
            C.Pengecoh(_hh(total // 60 % 24, (total - 10) % 60), "salah menjumlah menit"),
            C.Pengecoh(_hh((p["jam"] + p["lama_jam"]) % 24, p["menit"]), "lupa menambah menitnya"),
        ]
        pengecoh = D.ambil_pengecoh(kunci, kandidat)
        langkah = [f"Tambah jamnya dulu: {_hh(p['jam'], p['menit'])} + {p['lama_jam']} jam = "
                   f"{_hh(p['jam'] + p['lama_jam'], p['menit'])}.",
                   f"Lalu tambah {p['lama_menit']} menit. Ingat 60 menit = 1 jam.",
                   f"Jadi ia selesai pukul {kunci}."]
        tingkat = _TINGKAT_JAM[p["kelas"]]
        return D.soal("jam", p, TOPIK, C.JENIS_PG, tingkat, teks, kunci, pengecoh, langkah)
    jam, menit = p["jam"], p["menit"]
    kunci_n = _sudut(jam, menit)
    teks = (f"Berapa derajat sudut terkecil antara jarum jam dan jarum menit pada pukul {jam}.{menit:02d}?")
    kasar = abs(30 * (jam % 12) - 6 * menit)
    kandidat = [
        C.Pengecoh(str(min(kasar, 360 - kasar)), "lupa bahwa jarum jam ikut bergeser setengah derajat tiap menit"),
        C.Pengecoh(str(360 - kunci_n), "menghitung sudut yang besar, bukan yang terkecil"),
        C.Pengecoh(str(kunci_n + 15), "salah menghitung pergeseran jarum jam"),
        C.Pengecoh(str(abs(kunci_n - 15)), "salah menghitung pergeseran jarum jam"),
        C.Pengecoh(str(kunci_n + 30), "salah satu angka jam (30 derajat)"),
        C.Pengecoh(str(abs(kunci_n - 30)), "salah satu angka jam (30 derajat)"),
    ]
    pengecoh = D.ambil_pengecoh(str(kunci_n), kandidat)
    jarum_jam = (jam % 12) * 30 * 2 + menit             # setengah derajat
    langkah = [
        f"Jarum menit bergerak 6 derajat tiap menit: 6 × {menit} = {6 * menit} derajat dari angka 12.",
        f"Jarum jam bergerak 30 derajat tiap jam dan setengah derajat tiap menit: "
        f"30 × {jam % 12} + {menit} : 2 = {jarum_jam / 2:g} derajat.",
        f"Selisihnya {abs(jarum_jam / 2 - 6 * menit):g} derajat; sudut terkecil tidak lebih dari 180 derajat.",
        f"Jadi sudut terkecilnya {kunci_n} derajat.",
    ]
    tingkat = _TINGKAT_JAM[p["kelas"]]
    return D.soal("jam", p, TOPIK, C.JENIS_PG, tingkat, teks, str(kunci_n), pengecoh, langkah)


def _verifikator_jam(p: Mapping) -> str:
    if p["mode"] == "selang":
        jam, menit = p["jam"], p["menit"]
        for _ in range(p["lama_jam"] * 60 + p["lama_menit"]):
            menit += 1
            if menit == 60:
                menit, jam = 0, (jam + 1) % 24
        return _hh(jam, menit)
    posisi_menit = 0        # setengah derajat dari angka 12
    posisi_jam = (p["jam"] % 12) * 60
    for _ in range(p["menit"]):
        posisi_menit += 12
        posisi_jam += 1
    beda = (posisi_menit - posisi_jam) % 720
    return str(min(beda, 720 - beda) // 2)


_TINGKAT_JAM = {2: 1, 3: 1, 4: 2, 5: 2, 6: 2}

KELUARGA = (
    D.Keluarga("kalender_hari", TOPIK, C.JENIS_PG, _TINGKAT_KALENDER_HARI, (2, 3, 4, 5, 6),
               _sampler_kalender_hari, _bangun_kalender_hari, _verifikator_kalender_hari),
    D.Keluarga("jam", TOPIK, C.JENIS_PG, _TINGKAT_JAM, (2, 3, 4, 5, 6), _sampler_jam, _bangun_jam, _verifikator_jam),
)


# === Keluarga bergambar ==================================================================

import itertools as _it
from math import comb as _comb

import contest_svg_common as G
import design_tokens as T

SEG_PUNCAK = (180, 25)
SEG_ALAS_Y, SEG_KIRI, SEG_KANAN = 215, 30, 330
SEG_LEBAR, SEG_TINGGI = 360, 235


# --- hitung_segitiga: segitiga besar dengan garis dari puncak dan garis mendatar (isian) ------
# Garis dari puncak membagi alas; garis mendatar memotong kedua sisi. Banyak segitiga dihitung verifikator
# dengan memeriksa semua tiga titik yang tiap pasangnya terhubung satu garis tergambar.

_SEG_UKURAN = {2: ((1, 3), (0, 1)), 3: ((1, 4), (0, 1)), 4: ((2, 4), (1, 2)), 5: ((3, 5), (1, 3)), 6: ((4, 6), (2, 3))}


def _sampler_hitung_segitiga(rng, kelas: int) -> Dict:
    (k0, k1), (h0, h1) = _SEG_UKURAN[kelas]
    return {"kelas": kelas, "garis_puncak": rng.randint(k0, k1), "garis_datar": rng.randint(h0, h1),
            "nama": rng.randrange(len(C.NAMA_ANAK))}


def _svg_segitiga(p: Mapping) -> str:
    k, h = p["garis_puncak"], p["garis_datar"]
    ax, ay = SEG_PUNCAK
    alas = [SEG_KIRI + (SEG_KANAN - SEG_KIRI) * i / (k + 1) for i in range(k + 2)]
    bagian = [G.poligon(((ax, ay), (SEG_KIRI, SEG_ALAS_Y), (SEG_KANAN, SEG_ALAS_Y)))]
    for x in alas[1:-1]:
        bagian.append(G.garis(ax, ay, x, SEG_ALAS_Y))
    for j in range(1, h + 1):
        t = j / (h + 1)
        y = ay + (SEG_ALAS_Y - ay) * t
        bagian.append(G.garis(ax + (SEG_KIRI - ax) * t, y, ax + (SEG_KANAN - ax) * t, y))
    return G.bungkus("".join(bagian), SEG_LEBAR, SEG_TINGGI, "Segitiga besar yang dibagi oleh beberapa garis")


def _bangun_hitung_segitiga(p: Mapping) -> C.SoalLomba:
    k, h = p["garis_puncak"], p["garis_datar"]
    sisi = k + 2
    kunci = _comb(sisi, 2) * (h + 1)
    teks = f"{D.nama_anak(p)} menggambar sebuah segitiga lalu menambahkan beberapa garis seperti gambar. Ada berapa segitiga pada gambar itu?"
    langkah = [f"Dari puncak ada {sisi} garis ke alas (termasuk dua sisi segitiga).",
               f"Setiap dua garis dari puncak bersama satu garis mendatar membentuk satu segitiga.",
               f"Banyak pasangan garis dari puncak: {sisi} × {sisi - 1} : 2 = {_comb(sisi, 2)}."]
    if h:
        langkah.append(f"Ada {h + 1} garis mendatar (termasuk alas), jadi {_comb(sisi, 2)} × {h + 1} = {kunci}.")
    langkah.append(f"Jadi ada {kunci} segitiga.")
    tingkat = _TINGKAT_HITUNG_SEGITIGA[p["kelas"]]
    return D.soal("hitung_segitiga", p, TOPIK, C.JENIS_ISIAN, tingkat, teks, str(kunci), (), langkah,
                  svg=_svg_segitiga(p))


def _verifikator_hitung_segitiga(p: Mapping) -> str:
    k, h = p["garis_puncak"], p["garis_datar"]
    puncak = ("puncak",)
    titik = [puncak] + [(i, j) for i in range(k + 2) for j in range(1, h + 2)]
    garis_garis = [frozenset([puncak] + [(i, j) for j in range(1, h + 2)]) for i in range(k + 2)]
    garis_garis += [frozenset((i, j) for i in range(k + 2)) for j in range(1, h + 2)]

    def sejalur(*q) -> bool:
        return any(all(x in g for x in q) for g in garis_garis)
    banyak = 0
    for a, b, c in _it.combinations(titik, 3):
        if sejalur(a, b) and sejalur(b, c) and sejalur(a, c) and not sejalur(a, b, c):
            banyak += 1
    return str(banyak)


# --- hitung_persegi_panjang: banyak persegi panjang (atau persegi) dalam kisi (isian) ---------

PP_SEL, PP_X0, PP_Y0 = 40, 20, 20
_PP_UKURAN = {2: ((1, 1), (2, 5)), 3: ((1, 1), (3, 7)), 4: ((2, 2), (2, 5)), 5: ((2, 3), (3, 5)), 6: ((3, 4), (3, 5))}


def _sampler_hitung_persegi_panjang(rng, kelas: int) -> Dict:
    (b0, b1), (k0, k1) = _PP_UKURAN[kelas]
    tanya = rng.choice(("persegi_panjang", "persegi")) if kelas == 6 else "persegi_panjang"
    return {"kelas": kelas, "baris": rng.randint(b0, b1), "kolom": rng.randint(k0, k1), "tanya": tanya,
            "nama": rng.randrange(len(C.NAMA_ANAK))}


def _svg_kisi(p: Mapping) -> str:
    b, k = p["baris"], p["kolom"]
    bagian = [G.kotak(PP_X0 + j * PP_SEL, PP_Y0 + i * PP_SEL, PP_SEL, PP_SEL) for i in range(b) for j in range(k)]
    return G.bungkus("".join(bagian), PP_X0 * 2 + k * PP_SEL, PP_Y0 * 2 + b * PP_SEL,
                     "Kisi persegi yang tersusun dalam beberapa baris dan kolom")


def _bangun_hitung_persegi_panjang(p: Mapping) -> C.SoalLomba:
    b, k = p["baris"], p["kolom"]
    if p["tanya"] == "persegi":
        kunci = sum((b - s + 1) * (k - s + 1) for s in range(1, min(b, k) + 1))
        teks = f"Gambar disusun dari persegi-persegi kecil yang sama besar. Ada berapa persegi (semua ukuran) pada gambar itu?"
        langkah = [f"Hitung per ukuran sisi: persegi s × s ada ({b} - s + 1) × ({k} - s + 1)."]
        langkah += [f"Sisi {s}: {(b - s + 1) * (k - s + 1)} persegi." for s in range(1, min(b, k) + 1)]
        langkah.append(f"Jumlahnya {kunci}.")
    else:
        kunci = _comb(b + 1, 2) * _comb(k + 1, 2)
        teks = (f"{D.nama_anak(p)} menyusun persegi-persegi kecil yang sama besar seperti gambar. "
                f"Ada berapa persegi panjang (termasuk persegi, semua ukuran) pada gambar itu?")
        langkah = [f"Persegi panjang ditentukan oleh dua garis tegak dan dua garis mendatar.",
                   f"Ada {k + 1} garis tegak: pasangannya {k + 1} × {k} : 2 = {_comb(k + 1, 2)}.",
                   f"Ada {b + 1} garis mendatar: pasangannya {b + 1} × {b} : 2 = {_comb(b + 1, 2)}.",
                   f"Banyak persegi panjang: {_comb(k + 1, 2)} × {_comb(b + 1, 2)} = {kunci}."]
    tingkat = _TINGKAT_HITUNG_PERSEGI_PANJANG[p["kelas"]]
    return D.soal("hitung_persegi_panjang", p, TOPIK, C.JENIS_ISIAN, tingkat, teks, str(kunci), (), langkah,
                  svg=_svg_kisi(p))


def _verifikator_hitung_persegi_panjang(p: Mapping) -> str:
    b, k = p["baris"], p["kolom"]
    banyak = 0
    for x1, x2 in _it.combinations(range(k + 1), 2):
        for y1, y2 in _it.combinations(range(b + 1), 2):
            if p["tanya"] == "persegi_panjang" or x2 - x1 == y2 - y1:
                banyak += 1
    return str(banyak)


# --- luas_arsir: luas atau keliling daerah arsiran pada kisi persegi (isian) -----------------
# P3: luas sel arsiran. P4: keliling bangun arsiran (tersambung). P5: ada setengah sel (segitiga) diarsir.
# P6: sisi sel tidak diberikan; yang diketahui keliling persegi panjang besar.

ARSIR_SEL, ARSIR_X0, ARSIR_Y0 = 36, 20, 20
_ARSIR_UKURAN = {3: (3, 5), 4: (4, 5), 5: (4, 5), 6: (4, 6)}
_ARSIR_SISI = (2, 3, 4, 5)


def _tumbuh(rng, baris: int, kolom: int, banyak: int) -> List[List[int]]:
    """Polimino tersambung acak berisi `banyak` sel (tumbuh dari satu sel)."""
    sel = [(rng.randrange(baris), rng.randrange(kolom))]
    while len(sel) < banyak:
        r, c = rng.choice(sel)
        dr, dc = rng.choice(((0, 1), (1, 0), (0, -1), (-1, 0)))
        baru = (r + dr, c + dc)
        if 0 <= baru[0] < baris and 0 <= baru[1] < kolom and baru not in sel:
            sel.append(baru)
    return sorted([list(x) for x in sel])


def _sampler_luas_arsir(rng, kelas: int) -> Dict:
    baris, kolom = _ARSIR_UKURAN[kelas][0], rng.randint(*_ARSIR_UKURAN[kelas])
    banyak = rng.randint(4, baris * kolom // 2)
    sel = _tumbuh(rng, baris, kolom, banyak)
    p = {"kelas": kelas, "baris": baris, "kolom": kolom, "sisi": rng.choice(_ARSIR_SISI), "sel": sel,
         "setengah": [], "tanya": "keliling" if kelas == 4 else "luas"}
    if kelas == 5:
        kosong = [[r, c] for r in range(baris) for c in range(kolom) if [r, c] not in sel]
        p["setengah"] = sorted(rng.sample(kosong, 2 * rng.randint(1, min(3, len(kosong) // 2))))
    return p


def _svg_arsir(p: Mapping) -> str:
    s = ARSIR_SEL
    bagian = []
    for r in range(p["baris"]):
        for c in range(p["kolom"]):
            isi = T.GEO_LOMBA_BIRU_MUDA if [r, c] in p["sel"] else None
            bagian.append(G.kotak(ARSIR_X0 + c * s, ARSIR_Y0 + r * s, s, s, isi=isi, tebal=T.GEO_GARIS_TIPIS))
    for r, c in p["setengah"]:
        x, y = ARSIR_X0 + c * s, ARSIR_Y0 + r * s
        bagian.append(G.poligon(((x, y), (x + s, y + s), (x, y + s)), isi=T.GEO_LOMBA_BIRU_MUDA, tebal=T.GEO_GARIS_TIPIS))
    return G.bungkus("".join(bagian), ARSIR_X0 * 2 + p["kolom"] * s, ARSIR_Y0 * 2 + p["baris"] * s,
                     "Kisi persegi dengan sebagian daerah diarsir")


def _keliling_sel(sel) -> int:
    himpunan = {tuple(x) for x in sel}
    total = 0
    for r, c in himpunan:
        total += 4 - sum(1 for d in ((0, 1), (1, 0), (0, -1), (-1, 0)) if (r + d[0], c + d[1]) in himpunan)
    return total


def _bangun_luas_arsir(p: Mapping) -> C.SoalLomba:
    s, n, h = p["sisi"], len(p["sel"]), len(p["setengah"])
    if p["kelas"] == 6:
        keliling_besar = 2 * (p["baris"] + p["kolom"]) * s
        teks = (f"Persegi panjang besar pada gambar tersusun dari persegi-persegi kecil yang sama besar dan "
                f"kelilingnya {keliling_besar} cm. Berapa cm persegi luas daerah yang diarsir?")
        kunci = n * s * s
        langkah = [f"Keliling persegi panjang besar = 2 × ({p['kolom']} + {p['baris']}) sisi = "
                   f"{2 * (p['baris'] + p['kolom'])} sisi persegi kecil.",
                   f"Jadi sisi persegi kecil = {keliling_besar} : {2 * (p['baris'] + p['kolom'])} = {s} cm.",
                   f"Ada {n} persegi kecil yang diarsir, masing-masing luasnya {s * s} cm persegi.",
                   f"Luas arsiran = {n} × {s * s} = {kunci} cm persegi."]
    elif p["tanya"] == "keliling":
        kunci = _keliling_sel(p["sel"]) * s
        teks = (f"Gambar tersusun dari persegi-persegi kecil bersisi {s} cm. Berapa cm keliling daerah yang diarsir?")
        langkah = ["Hitung sisi persegi kecil yang ada di tepi daerah arsiran (yang berbatasan dengan daerah putih "
                   "atau tepi luar).", f"Ada {_keliling_sel(p['sel'])} sisi seperti itu.",
                   f"Keliling = {_keliling_sel(p['sel'])} × {s} = {kunci} cm."]
    else:
        kunci = n * s * s + h * s * s // 2
        teks = (f"Gambar tersusun dari persegi-persegi kecil bersisi {s} cm. Berapa cm persegi luas daerah yang "
                f"diarsir?")
        langkah = [f"Ada {n} persegi kecil yang diarsir penuh, masing-masing {s * s} cm persegi."]
        if h:
            langkah.append(f"Ada {h} persegi yang diarsir setengah (segitiga); dua setengah = satu persegi, jadi "
                           f"sama dengan {h // 2} persegi.")
        langkah.append(f"Luas = ({n} + {h // 2}) × {s * s} = {kunci} cm persegi.")
    if kunci > D.BATAS_ISIAN:
        raise C.ParameterTidakSah("jawaban terlalu besar")
    tingkat = _TINGKAT_LUAS_ARSIR[p["kelas"]]
    return D.soal("luas_arsir", p, TOPIK, C.JENIS_ISIAN, tingkat, teks, str(kunci), (), langkah, svg=_svg_arsir(p))


def _verifikator_luas_arsir(p: Mapping) -> str:
    """Luas dari jumlah satuan setengah-sel; keliling dari himpunan rusuk yang hanya dimiliki satu sel arsiran."""
    s = p["sisi"]
    if p["tanya"] == "keliling":
        rusuk: Dict[tuple, int] = {}
        for r, c in p["sel"]:
            for e in (("h", r, c), ("h", r + 1, c), ("v", r, c), ("v", r, c + 1)):
                rusuk[e] = rusuk.get(e, 0) + 1
        return str(sum(1 for v in rusuk.values() if v == 1) * s)
    setengah_satuan = 2 * len(p["sel"]) + len(p["setengah"])
    return str(setengah_satuan * s * s // 2)


KELUARGA = KELUARGA + (
    D.Keluarga("hitung_segitiga", TOPIK, C.JENIS_ISIAN, _TINGKAT_HITUNG_SEGITIGA, (2, 3, 4, 5, 6),
               _sampler_hitung_segitiga, _bangun_hitung_segitiga, _verifikator_hitung_segitiga),
    D.Keluarga("hitung_persegi_panjang", TOPIK, C.JENIS_ISIAN, _TINGKAT_HITUNG_PERSEGI_PANJANG, (2, 3, 4, 5, 6),
               _sampler_hitung_persegi_panjang, _bangun_hitung_persegi_panjang,
               _verifikator_hitung_persegi_panjang),
    D.Keluarga("luas_arsir", TOPIK, C.JENIS_ISIAN, _TINGKAT_LUAS_ARSIR, (3, 4, 5, 6),
               _sampler_luas_arsir, _bangun_luas_arsir, _verifikator_luas_arsir),
)
