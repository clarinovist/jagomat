"""Template OSN gelombang 3 untuk topik Geometri (luas bangun pada kertas berpetak), Statistika & Pengukuran (rata-rata
setelah data diganti), dan Aritmatika (persen dasar, pilihan paket termurah).

Keputusan Pemilik 16 Des 2026 (tambahan jenis untuk kelas 4-6). Teks buatan Jagomat. Pembangun memakai rumus
(rumus tali sepatu, pembagian rata-rata, selisih persen); verifikator menghitung ulang dengan cara lain
(teorema Pick, daftar data lengkap, penelusuran bilangan, DP harga).
"""
from __future__ import annotations

from fractions import Fraction
from math import gcd
from typing import Dict, List, Mapping, Sequence, Tuple

import contest_core as C
import contest_svg_common as G
import design_tokens as T
from contest_templates_osn_dasar import Inti, daftar, nama_anak, pengecoh_angka


# --- osn_geo_luas_kisi: luas bangun pada kertas berpetak (titik sudut di titik kisi) -------------------

_SUDUT = ("kiri_bawah", "kanan_bawah", "kanan_atas", "kiri_atas")
_POTONG = ("serong", "takik")
_UKURAN_PETAK = 28
_TEPI_GAMBAR = 12
_ALT_KISI = "Bangun datar pada kertas berpetak dengan titik sudut di perpotongan garis petak"


def _sampler_luas_kisi(rng) -> Dict:
    lebar, tinggi = rng.randint(7, 10), rng.randint(7, 9)
    sudut = rng.sample(range(4), rng.randint(1, 3))
    potong = [[s, rng.choice(_POTONG), rng.randint(1, 3), rng.randint(1, 3)] for s in sorted(sudut)]
    if sum(a * b for _, jenis, a, b in potong if jenis == "serong") % 2:
        raise C.ParameterTidakSah("luas tidak bulat")
    return {"lebar": lebar, "tinggi": tinggi, "potong": potong}


def _titik_bangun(p: Mapping) -> List[Tuple[int, int]]:
    """Titik sudut berlawanan arah jarum jam: persegi panjang dengan sudut terpilih dipotong serong atau bertakik."""
    w, h = p["lebar"], p["tinggi"]
    potongan = {s: (jenis, a, b) for s, jenis, a, b in p["potong"]}
    titik: List[Tuple[int, int]] = []
    for sudut in range(4):
        jenis, a, b = potongan.get(sudut, (None, 0, 0))
        if jenis is None:
            titik.append(((0, 0), (w, 0), (w, h), (0, h))[sudut])
            continue
        # tiga titik berurutan di sekitar sudut: masuk, (tengah bila takik), keluar
        masuk, tengah, keluar = (
            ((0, b), (a, b), (a, 0)),
            ((w - a, 0), (w - a, b), (w, b)),
            ((w, h - b), (w - a, h - b), (w - a, h)),
            ((a, h), (a, h - b), (0, h - b)))[sudut]
        titik += [masuk, tengah, keluar] if jenis == "takik" else [masuk, keluar]
    return titik


def _luas_tali_sepatu(titik: Sequence[Tuple[int, int]]) -> Fraction:
    dua = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(titik, list(titik[1:]) + [titik[0]]))
    return Fraction(abs(dua), 2)


def _svg_luas_kisi(p: Mapping, titik: Sequence[Tuple[int, int]]) -> str:
    w, h, u, t = p["lebar"], p["tinggi"], _UKURAN_PETAK, _TEPI_GAMBAR
    isi = [G.garis(t + i * u, t, t + i * u, t + h * u, warna=T.GEO_LOMBA_BIRU_MUDA, tebal=T.GEO_GARIS_TIPIS)
           for i in range(w + 1)]
    isi += [G.garis(t, t + j * u, t + w * u, t + j * u, warna=T.GEO_LOMBA_BIRU_MUDA, tebal=T.GEO_GARIS_TIPIS)
            for j in range(h + 1)]
    isi.append(G.poligon([(t + x * u, t + (h - y) * u) for x, y in titik], isi=T.GEO_LOMBA_KUNING))
    return G.bungkus("".join(isi), w * u + 2 * t, h * u + 2 * t, _ALT_KISI)


def _inti_luas_kisi(p: Mapping) -> Inti:
    titik = _titik_bangun(p)
    luas = _luas_tali_sepatu(titik)
    hasil = int(luas)
    w, h = p["lebar"], p["tinggi"]
    takik = sum(a * b for _, jenis, a, b in p["potong"] if jenis == "takik")
    serong = sum(Fraction(a * b, 2) for _, jenis, a, b in p["potong"] if jenis == "serong")
    serong_penuh = sum(a * b for _, jenis, a, b in p["potong"] if jenis == "serong")
    if w * h - takik - serong != luas:
        raise AssertionError("pembahasan dan rumus tali sepatu berbeda")
    koordinat = ", ".join(f"({x}, {y})" for x, y in titik)
    teks = (f"Sebuah bangun digambar pada kertas berpetak dengan setiap petak berukuran 1 satuan x 1 satuan, titik "
            f"sudutnya di perpotongan garis. Dengan pojok kiri bawah petak sebagai (0, 0), titik-titik sudutnya berurutan: {koordinat}. "
            f"Berapa satuan luas bangun itu?")
    pengecoh = pengecoh_angka([(w * h, "menghitung seluruh persegi panjang pembungkus"),
                               (w * h - takik - serong_penuh, "menghitung potongan segitiga sebagai persegi panjang"),
                               (w * h - takik, "lupa memotong sudut yang serong"),
                               (int(w * h - serong), "lupa memotong sudut yang bertakik"),
                               (hasil + 2, "salah hitung"), (hasil - 1, "salah hitung"), (hasil + w, "salah hitung")])
    langkah = [f"Bangun muat di dalam persegi panjang {w} x {h} = {w * h} petak.",
               "Sudut yang bertakik membuang persegi panjang kecil, sudut yang serong membuang segitiga (setengah persegi panjang)."]
    potongan = []
    for _, jenis, a, b in p["potong"]:
        potongan.append(f"takik {a} x {b} = {a * b}" if jenis == "takik"
                        else f"segitiga siku-siku {a} x {b} : 2 = {_desimal(Fraction(a * b, 2))}")
    langkah.append("Bagian yang dibuang: " + "; ".join(potongan) + ".")
    langkah.append(f"Luas bangun = {w * h} - {_desimal(takik + serong)} = {hasil} satuan.")
    return Inti(teks, str(hasil), pengecoh, langkah, svg=_svg_luas_kisi(p, titik))


def _di_dalam(titik: Sequence[Tuple[int, int]], x: int, y: int) -> bool:
    """Titik kisi (bukan di sisi) berada di dalam poligon? Tembak sinar ke kanan dan cacah sisi yang dipotong."""
    dalam = False
    for (x1, y1), (x2, y2) in zip(titik, list(titik[1:]) + [titik[0]]):
        if (y1 > y) != (y2 > y):
            persilangan = Fraction(x2 - x1) * (y - y1) / (y2 - y1) + x1
            if persilangan > x:
                dalam = not dalam
    return dalam


def _di_sisi(titik: Sequence[Tuple[int, int]], x: int, y: int) -> bool:
    for (x1, y1), (x2, y2) in zip(titik, list(titik[1:]) + [titik[0]]):
        silang = (x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)
        if silang == 0 and min(x1, x2) <= x <= max(x1, x2) and min(y1, y2) <= y <= max(y1, y2):
            return True
    return False


def _verifikator_luas_kisi(p: Mapping) -> str:
    """Teorema Pick: luas = titik di dalam + titik di tepi : 2 - 1 (semua dicacah satu per satu pada kisi)."""
    titik = _titik_bangun(p)
    dalam = tepi = 0
    for x in range(p["lebar"] + 1):
        for y in range(p["tinggi"] + 1):
            if _di_sisi(titik, x, y):
                tepi += 1
            elif _di_dalam(titik, x, y):
                dalam += 1
    luas = Fraction(2 * dalam + tepi - 2, 2)
    if luas.denominator != 1:
        raise AssertionError("luas tidak bulat")
    return str(int(luas))


daftar("geo_luas_kisi", "geometri", 2, _sampler_luas_kisi, _inti_luas_kisi, _verifikator_luas_kisi)


# --- osn_sta_rata_tukar: rata-rata setelah satu atau dua anggota data diganti -----------------------------

_BATAS_KONTEKS = ((20, 60), (40, 100))   # (berat badan anak dalam kg, nilai ulangan)


def _sampler_rata_tukar(rng) -> Dict:
    bentuk = rng.randrange(3)
    konteks = 1 if bentuk == 1 else rng.randrange(2)
    bawah, atas = _BATAS_KONTEKS[konteks]
    n, r = rng.randint(4, 9), rng.randint(bawah + 9, atas - 9)
    banyak = 2 if bentuk == 2 else 1
    lama = [rng.randint(r - 9, r + 9) for _ in range(banyak)]
    d = rng.choice((-1, 1)) * rng.randint(1, 6)
    if banyak == 1:
        baru = [lama[0] + n * d]
    else:
        pertama = rng.randint(bawah, atas)
        baru = [pertama, sum(lama) + n * d - pertama]
    if not all(bawah <= x <= atas for x in baru):
        raise C.ParameterTidakSah("nilai baru di luar batas")
    return {"bentuk": bentuk, "konteks": konteks, "n": n, "r": r, "lama": lama, "baru": baru,
            "nama": rng.randrange(len(C.NAMA_ANAK))}


def _teks_rata_tukar(p: Mapping, nama: str) -> str:
    n, r, lama, baru = p["n"], p["r"], p["lama"], p["baru"]
    if p["konteks"] == 0:
        if len(lama) == 1:
            return (f"Rata-rata berat badan {n} anak adalah {r} kg. Jika berat salah satu anak yang {lama[0]} kg diganti "
                    f"dengan anak lain yang beratnya {baru[0]} kg, berapa kg rata-rata berat badan yang baru?")
        return (f"Rata-rata berat badan {n} anak adalah {r} kg. Dua anak yang beratnya {lama[0]} kg dan {lama[1]} kg "
                f"keluar, lalu digantikan dua anak yang beratnya {baru[0]} kg dan {baru[1]} kg. Berapa kg rata-rata "
                f"berat badan yang baru?")
    if len(lama) == 1:
        return (f"Rata-rata nilai ulangan {n} anak adalah {r}. Nilai salah satu anak, yaitu {lama[0]}, diperbaiki menjadi "
                f"{baru[0]} setelah ulangan susulan. Berapa rata-rata nilai ulangan yang baru?")
    return (f"Rata-rata nilai ulangan {n} anak adalah {r}. Dua nilai, yaitu {lama[0]} dan {lama[1]}, diperbaiki menjadi "
            f"{baru[0]} dan {baru[1]} setelah ulangan susulan. Berapa rata-rata nilai ulangan yang baru?")


def _inti_rata_tukar(p: Mapping) -> Inti:
    n, r, lama, baru = p["n"], p["r"], p["lama"], p["baru"]
    total = n * r
    geser = Fraction(sum(baru) - sum(lama), n)
    nama = nama_anak(p)
    satuan = " kg" if p["konteks"] == 0 else ""
    if p["bentuk"] == 1:
        # rata-rata baru diketahui, nilai yang diganti dicari
        hasil = lama[0]
        rata_baru = r + int(geser)
        teks = (f"Rata-rata nilai ulangan {n} anak adalah {r}. Setelah nilai {nama} diganti menjadi {baru[0]} "
                f"(karena ia mengulang), rata-rata kelompok itu menjadi {rata_baru}. Berapa nilai {nama} semula?")
        pengecoh = pengecoh_angka([(baru[0] - int(geser), "memakai selisih rata-rata tanpa dikali banyak anak"),
                                   (baru[0] + n * int(geser), "tanda selisih terbalik"),
                                   (baru[0] - abs(int(geser)), "memakai selisih rata-rata tanpa dikali banyak anak"),
                                   (hasil + n, "salah hitung"), (r, "menjawab rata-rata semula")])
        langkah = [f"Jumlah semula = {n} x {r} = {total}; jumlah baru = {n} x {rata_baru} = {n * rata_baru}.",
                   f"Jumlah berubah {n * rata_baru - total} karena nilai {nama} berganti dari nilai semula ke {baru[0]}.",
                   f"Nilai semula = {baru[0]} - ({n * rata_baru - total}) = {hasil}."]
        return Inti(teks, str(hasil), pengecoh, langkah)
    hasil = r + int(geser)
    teks = _teks_rata_tukar(p, nama)
    selisih = sum(baru) - sum(lama)
    pengecoh = pengecoh_angka([(r + selisih, "selisih tidak dibagi banyak anak"), (r, "menjawab rata-rata semula"),
                               (r - int(geser), "tanda selisih terbalik"), (hasil + 1, "salah hitung"),
                               (hasil - 1, "salah hitung")])
    langkah = [f"Jumlah semula = {n} x {r} = {total}{satuan}.",
               f"Jumlah baru = {total} - {sum(lama)} + {sum(baru)} = {total + selisih}{satuan}.",
               f"Rata-rata baru = {total + selisih} : {n} = {hasil}{satuan}."]
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_rata_tukar(p: Mapping) -> str:
    n, r, lama, baru = p["n"], p["r"], p["lama"], p["baru"]
    # Susun daftar data sungguhan: anggota yang diganti ditambah (n - banyak) anggota lain yang jumlahnya pas.
    sisa = n * r - sum(lama)
    lain = [sisa // (n - len(lama))] * (n - len(lama))
    lain[0] += sisa - sum(lain)
    data = list(lama) + lain
    assert len(data) == n and Fraction(sum(data), n) == r
    if p["bentuk"] == 1:
        rata_baru = Fraction(sum(data) - lama[0] + baru[0], n)
        for calon in range(1, 101):
            if Fraction(n * r - calon + baru[0], n) == rata_baru:
                return str(calon)
        raise AssertionError("nilai semula tidak ditemukan")
    data_baru = data[len(lama):] + list(baru)
    rata = Fraction(sum(data_baru), n)
    if rata.denominator != 1:
        raise AssertionError("rata-rata baru tidak bulat")
    return str(int(rata))


daftar("sta_rata_tukar", "statistika_pengukuran", 2, _sampler_rata_tukar, _inti_rata_tukar, _verifikator_rata_tukar)


# --- osn_ari_persen_dasar: persen dua arah dan penyusutan dengan ganti satuan -------------------------------

_PERSEN_BAIK = (5, 10, 15, 20, 25, 30, 40, 50, 60, 75, 80)
_BENDA_SUSUT = ("beras", "gula pasir", "jagung pipilan", "tepung")


def _sampler_persen_dasar(rng) -> Dict:
    bentuk = rng.randrange(3)
    persen, lain = rng.sample(_PERSEN_BAIK, 2)
    if bentuk == 1:
        return {"bentuk": 1, "ton": rng.randint(2, 40), "p": persen, "benda": rng.randrange(len(_BENDA_SUSUT))}
    return {"bentuk": bentuk, "dasar": 100 * rng.randint(2, 40), "p": persen, "q": lain}


def _inti_persen_dasar(p: Mapping) -> Inti:
    if p["bentuk"] == 1:
        ton, persen = p["ton"], p["p"]
        benda = _BENDA_SUSUT[p["benda"]]
        hasil = ton * 1000 * (100 - persen) // 100
        teks = (f"Sebuah gudang menyimpan {ton} ton {benda}. Karena lembap, {persen}% {benda} itu menyusut dan "
                f"dibuang. Berapa kilogram {benda} yang tersisa?")
        pengecoh = pengecoh_angka([(ton * 1000 * persen // 100, "menjawab yang menyusut, bukan yang tersisa"),
                                   (ton * (100 - persen) // 100, "lupa mengubah ton menjadi kilogram"),
                                   (ton * 100 * (100 - persen) // 100, "mengira 1 ton = 100 kg"),
                                   (ton * 1000 - persen, "mengurangi persen langsung dari berat"),
                                   (hasil + ton, "salah hitung")])
        langkah = [f"{ton} ton = {ton * 1000} kg.", f"Menyusut {persen}% = {ton * 1000} x {persen} : 100 = {ton * 1000 * persen // 100} kg.",
                   f"Tersisa = {ton * 1000} - {ton * 1000 * persen // 100} = {hasil} kg."]
        return Inti(teks, str(hasil), pengecoh, langkah)
    dasar, persen, q = p["dasar"], p["p"], p["q"]
    nilai = dasar * persen // 100
    if p["bentuk"] == 0:
        hasil = dasar * q // 100
        teks = (f"{persen}% dari suatu bilangan adalah {nilai}. Berapakah {q}% dari bilangan itu?")
        pengecoh = pengecoh_angka([(nilai * q // 100, "menghitung persen dari nilai, bukan dari bilangan"), (nilai + q - persen, "menambah selisih persen"),
                                   (nilai * q, "lupa membagi"), (dasar, "menjawab bilangan semula"), (hasil + 10, "salah hitung")])
        langkah = [f"{persen}% bilangan = {nilai}, jadi 1% = {nilai} : {persen} = {nilai // persen}.",
                   f"Bilangan itu = {nilai // persen} x 100 = {dasar}.",
                   f"{q}% dari {dasar} = {dasar} x {q} : 100 = {hasil}."]
        return Inti(teks, str(hasil), pengecoh, langkah)
    hasil = dasar
    teks = f"{nilai} adalah {persen}% dari suatu bilangan. Berapakah bilangan itu?"
    pengecoh = pengecoh_angka([(nilai * persen // 100, "menghitung persen dari nilai"), (nilai * 100, "lupa membagi dengan persen"),
                               (nilai + persen, "menambah persen"), (hasil + 20, "salah hitung"), (hasil - 20, "salah hitung")])
    langkah = [f"{persen}% bilangan = {nilai}, jadi 1% = {nilai} : {persen} = {nilai // persen}.",
               f"Bilangan itu (100%) = {nilai // persen} x 100 = {hasil}."]
    return Inti(teks, str(hasil), pengecoh, langkah)


def _verifikator_persen_dasar(p: Mapping) -> str:
    if p["bentuk"] == 1:
        satu_persen = Fraction(p["ton"] * 1000, 100)       # kg untuk tiap 1%
        return str(int((100 - p["p"]) * satu_persen))
    dasar, persen = p["dasar"], p["p"]
    nilai = Fraction(dasar * persen, 100)
    calon = [b for b in range(1, 4001) if Fraction(b * persen, 100) == nilai]
    if len(calon) != 1:
        raise AssertionError("bilangan tidak tunggal")
    return str(calon[0] if p["bentuk"] == 2 else int(Fraction(calon[0] * p["q"], 100)))


daftar("ari_persen_dasar", "aritmatika", 1, _sampler_persen_dasar, _inti_persen_dasar, _verifikator_persen_dasar)


# --- osn_ari_paket_murah: biaya terkecil membeli tepat N barang dari satuan dan dua paket ----------------------

_BARANG_PAKET = ("pensil", "buku tulis", "penghapus", "stiker", "permen", "kelereng")


def _sampler_paket_murah(rng) -> Dict:
    satuan = rng.randint(3, 9)
    kecil, besar = rng.randint(3, 5), rng.randint(6, 10)
    harga_kecil = kecil * satuan - rng.randint(1, max(1, kecil * satuan // 4))
    harga_besar = besar * satuan - rng.randint(2, max(2, besar * satuan // 3))
    return {"n": rng.randint(8, 30), "satuan": satuan, "kecil": kecil, "harga_kecil": harga_kecil, "besar": besar,
            "harga_besar": harga_besar, "barang": rng.randrange(len(_BARANG_PAKET)), "nama": rng.randrange(len(C.NAMA_ANAK))}


def _desimal(nilai: Fraction) -> str:
    """Bilangan dengan koma desimal ala Indonesia (dua angka di belakang koma, tanpa nol berlebih)."""
    if nilai.denominator == 1:
        return str(nilai.numerator)
    return f"{float(nilai):.2f}".rstrip("0").replace(".", ",")


def _terbaik(p: Mapping) -> Tuple[int, int, int, int]:
    """(biaya, paket besar, paket kecil, satuan) termurah dengan menelusuri banyak paket besar dan kecil."""
    n = p["n"]
    terbaik = None
    for pb in range(n // p["besar"] + 1):
        for pk in range((n - pb * p["besar"]) // p["kecil"] + 1):
            satuan = n - pb * p["besar"] - pk * p["kecil"]
            biaya = pb * p["harga_besar"] + pk * p["harga_kecil"] + satuan * p["satuan"]
            if terbaik is None or biaya < terbaik[0]:
                terbaik = (biaya, pb, pk, satuan)
    assert terbaik is not None
    return terbaik


def _biaya_serakah(p: Mapping) -> int:
    sisa, biaya = p["n"], 0
    for isi, harga in ((p["besar"], p["harga_besar"]), (p["kecil"], p["harga_kecil"])):
        biaya += (sisa // isi) * harga
        sisa %= isi
    return biaya + sisa * p["satuan"]


def _inti_paket_murah(p: Mapping) -> Inti:
    n = p["n"]
    biaya, pb, pk, satuan = _terbaik(p)
    barang, nama = _BARANG_PAKET[p["barang"]], nama_anak(p)
    teks = (f"Sebuah toko menjual {barang} dengan tiga cara: satuan Rp{p['satuan']} ribu per buah; paket isi {p['kecil']} "
            f"buah Rp{p['harga_kecil']} ribu; paket isi {p['besar']} buah Rp{p['harga_besar']} ribu. {nama} ingin membeli "
            f"tepat {n} buah. Berapa ribu rupiah biaya terkecil yang harus ia bayar?")
    hanya_besar = (n // p["besar"]) * p["harga_besar"] + (n % p["besar"]) * p["satuan"]
    pengecoh = pengecoh_angka([(n * p["satuan"], "membeli semuanya satuan"), (_biaya_serakah(p), "selalu mengambil paket terbesar lebih dulu"),
                               (hanya_besar, "hanya memakai paket besar dan satuan"),
                               (biaya + p["satuan"], "salah hitung"), (biaya + 2, "salah hitung")])
    per_buah = (f"satuan {p['satuan']}; paket isi {p['kecil']} = {_desimal(Fraction(p['harga_kecil'], p['kecil']))}; "
                f"paket isi {p['besar']} = {_desimal(Fraction(p['harga_besar'], p['besar']))}")
    langkah = [f"Harga per buah (ribu rupiah): {per_buah}.",
               "Semua kemungkinan banyak paket ditelusuri, dengan sisanya dibeli satuan.",
               f"Termurah: {pb} paket isi {p['besar']}, {pk} paket isi {p['kecil']}, dan {satuan} satuan "
               f"= {pb * p['harga_besar']} + {pk * p['harga_kecil']} + {satuan * p['satuan']} = {biaya}.",
               f"Biaya terkecil {biaya} ribu rupiah."]
    return Inti(teks, str(biaya), pengecoh, langkah)


def _verifikator_paket_murah(p: Mapping) -> str:
    """DP: biaya termurah untuk tepat j buah, j = 0..N (tiga jenis pembelian boleh dipakai berulang)."""
    tak_hingga = 10 ** 9
    murah = [0] + [tak_hingga] * p["n"]
    for j in range(1, p["n"] + 1):
        for isi, harga in ((1, p["satuan"]), (p["kecil"], p["harga_kecil"]), (p["besar"], p["harga_besar"])):
            if j >= isi:
                murah[j] = min(murah[j], murah[j - isi] + harga)
    return str(murah[p["n"]])


daftar("ari_paket_murah", "aritmatika", 2, _sampler_paket_murah, _inti_paket_murah, _verifikator_paket_murah)
