"""Template OSN gelombang 4: simbol dalam tabel (Kombinatorik, bergambar) dan luas permukaan paling kecil (Geometri).

Permintaan Pemilik 17 Des 2026 (dua jenis yang belum dibuat di gelombang 3). Teks buatan Jagomat. Pembangun memakai langkah
yang bisa ditiru anak (jumlah baris = jumlah kolom, substitusi, sisi yang ditempel); verifikator mencoba semua nilai simbol dan
semua susunan balok.
"""
from __future__ import annotations

import itertools
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import contest_core as C
import contest_svg_common as G
import contest_svg_geometry as V
import design_tokens as T
from contest_templates_osn_dasar import Inti, daftar, pengecoh_angka


# --- osn_kom_simbol_tabel: tabel 3 x 3 berisi simbol dengan jumlah baris dan kolom ---------------------------------------

_SIMBOL = ("lingkaran", "segitiga", "persegi", "wajik")
_N = 3
_NILAI_SIMBOL = (2, 20)
_SEL = 54
_TEPI = 8
_JARI = 16
_WARNA_SIMBOL = (T.GEO_LOMBA_BIRU, T.GEO_LOMBA_MERAH, T.GEO_LOMBA_KUNING, T.GEO_LOMBA_HIJAU)
_ALT_TABEL = "Tabel tiga baris dan tiga kolom berisi simbol, dengan jumlah di ujung baris dan kolom"
# Garis tabel: indeks tiga pertama = baris, tiga berikutnya = kolom.


def _garis_tabel(tabel: Sequence[Sequence[int]]) -> List[List[int]]:
    return [list(b) for b in tabel] + [[b[j] for b in tabel] for j in range(_N)]


def _nama_garis(i: int) -> str:
    return f"baris {i + 1}" if i < _N else f"kolom {i - _N + 1}"


def _urai(tabel: Sequence[Sequence[int]], jumlah: Sequence[Optional[int]]) -> List[Tuple[int, int, int]]:
    """Langkah substitusi [(garis, simbol, nilai)]: tiap kali pakai garis berjumlah yang tinggal punya satu simbol belum diketahui."""
    garis, tahu, langkah = _garis_tabel(tabel), {}, []
    maju = True
    while maju:
        maju = False
        for i, isi in enumerate(garis):
            belum = {s for s in isi if s not in tahu}
            if jumlah[i] is None or len(belum) != 1:
                continue
            (s,) = belum
            sisa, kali = jumlah[i] - sum(tahu[x] for x in isi if x != s), isi.count(s)
            if sisa % kali or sisa <= 0:
                raise C.ParameterTidakSah("nilai simbol tidak bulat positif")
            tahu = {**tahu, s: sisa // kali}
            langkah.append((i, s, sisa // kali))
            maju = True
            break
    return langkah


def _sampler_simbol(rng) -> Dict:
    tabel = [[rng.randrange(_N) for _ in range(_N)] for _ in range(_N)]
    if len({s for b in tabel for s in b}) < _N:
        raise C.ParameterTidakSah("ketiga simbol wajib dipakai")
    nilai = rng.sample(range(_NILAI_SIMBOL[0], _NILAI_SIMBOL[1] + 1), _N)
    jumlah: List[Optional[int]] = [sum(nilai[s] for s in isi) for isi in _garis_tabel(tabel)]
    p = {"simbol": rng.sample(range(len(_SIMBOL)), _N), "tabel": tabel}
    if rng.randrange(2):
        hilang = rng.randrange(2 * _N)
        return {**p, "model": "jumlah", "jumlah": [None if i == hilang else x for i, x in enumerate(jumlah)], "tanya": hilang}
    return {**p, "model": "nilai", **_sembunyikan(rng, tabel, jumlah)}


def _sembunyikan(rng, tabel: Sequence[Sequence[int]], jumlah: Sequence[Optional[int]]) -> Dict:
    """Buang jumlah yang tidak diperlukan; tanya simbol yang paling akhir ditemukan (minimal dua langkah)."""
    sisa = list(jumlah)
    if len(_urai(tabel, sisa)) < _N:
        raise C.ParameterTidakSah("tabel tidak bisa diurai langkah demi langkah")
    for i in rng.sample(range(2 * _N), 2 * _N):
        coba = [None if j == i else x for j, x in enumerate(sisa)]
        if len(_urai(tabel, coba)) == _N:
            sisa = coba
    return {"jumlah": sisa, "tanya": _urai(tabel, sisa)[-1][1]}


def _gambar_simbol(jenis: int, cx: float, cy: float) -> str:
    warna, r = _WARNA_SIMBOL[jenis], _JARI
    if jenis == 0:
        return G.lingkaran(cx, cy, r, isi=warna)
    if jenis == 1:
        return G.poligon([(cx, cy - r), (cx + r, cy + r * 0.8), (cx - r, cy + r * 0.8)], isi=warna)
    if jenis == 2:
        return G.kotak(cx - r * 0.85, cy - r * 0.85, r * 1.7, r * 1.7, isi=warna)
    return G.poligon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], isi=warna)


def _svg_simbol(p: Mapping) -> str:
    u, t, isi = _SEL, _TEPI, []
    for i, baris in enumerate(p["tabel"]):
        for j, s in enumerate(baris):
            x, y = t + j * u, t + i * u
            isi.append(G.kotak(x, y, u, u))
            isi.append(V.tandai(_gambar_simbol(p["simbol"][s], x + u / 2, y + u / 2), simbol=f"{i},{j},{s}"))
    for i, jumlah in enumerate(p["jumlah"]):
        tulisan = "?" if p["model"] == "jumlah" and i == p["tanya"] else "" if jumlah is None else str(jumlah)
        x, y = (_N, i) if i < _N else (i - _N, _N)
        if tulisan:
            isi.append(G.teks(t + (x + 0.5) * u, t + (y + 0.5) * u, tulisan, ukuran=20, tebal=True))
    sisi = (_N + 1) * u + 2 * t
    return G.bungkus("".join(isi), sisi, sisi, _ALT_TABEL)


def _inti_simbol(p: Mapping) -> Inti:
    nama = [_SIMBOL[i] for i in p["simbol"]]
    jumlah, garis = p["jumlah"], _garis_tabel(p["tabel"])
    baris = "; ".join(f"baris {i + 1}: {', '.join(nama[s] for s in b)}" for i, b in enumerate(p["tabel"]))
    tertulis = ", ".join(f"{_nama_garis(i)} = {x}" for i, x in enumerate(jumlah) if x is not None)
    awal = (f"Setiap simbol pada tabel mewakili satu bilangan; simbol yang sama bernilai sama. Isi tabel dari kiri ke kanan: {baris}. "
            f"Jumlah bilangan yang diketahui: {tertulis}. ")
    if p["model"] == "jumlah":
        return _inti_jumlah(p, awal)
    langkah, tahu = [], {}
    for i, s, nilai in _urai(p["tabel"], jumlah):
        dikenal = [x for x in garis[i] if x != s]
        kali = garis[i].count(s)
        kiri = f"{kali} x {nama[s]}" if kali > 1 else nama[s]
        kurang = "".join(f" - {tahu[x]}" for x in dikenal)
        sisa = jumlah[i] - sum(tahu[x] for x in dikenal)
        hitung = f"{jumlah[i]}{kurang} = {sisa}" if dikenal else str(sisa)
        langkah.append(f"Dari {_nama_garis(i)}: {kiri} = {hitung}" + (f", jadi {nama[s]} = {sisa} : {kali} = {nilai}." if kali > 1 else "."))
        tahu = {**tahu, s: nilai}
    kunci = tahu[p["tanya"]]
    lain = [tahu[s] for s in range(_N) if s != p["tanya"]]
    akhir = next(x for i, x in reversed(list(enumerate(jumlah))) if x is not None and p["tanya"] in garis[i])
    pengecoh = pengecoh_angka([(x, "menjawab nilai simbol lain") for x in lain if x != kunci]
                              + [(akhir // _N, "membagi rata jumlah ke tiga sel"), (akhir - lain[0], "baru mengurangi satu simbol"),
                                 (kunci + 1, "salah hitung"), (kunci + 2, "salah hitung"), (kunci - 1, "salah hitung")])
    return Inti(awal + f"Berapa nilai {nama[p['tanya']]}?", str(kunci), pengecoh, langkah, svg=_svg_simbol(p))


def _inti_jumlah(p: Mapping, awal: str) -> Inti:
    jumlah, tanya = p["jumlah"], p["tanya"]
    kolom_hilang = tanya >= _N
    penuh, separuh = (jumlah[:_N], jumlah[_N:]) if kolom_hilang else (jumlah[_N:], jumlah[:_N])
    ada = [x for x in separuh if x is not None]
    total = sum(penuh)
    kunci = total - sum(ada)
    satu, dua = ("baris", "kolom") if kolom_hilang else ("kolom", "baris")
    pengecoh = pengecoh_angka([(total - ada[0], f"baru mengurangi satu {dua}"), (total, f"menjawab jumlah semua {satu}"),
                               (sum(ada), f"menjumlah dua {dua} yang diketahui"), (total // _N, f"mengira semua {dua} berjumlah sama"),
                               (kunci + 1, "salah hitung"), (kunci + 2, "salah hitung"), (kunci - 1, "salah hitung")])
    langkah = [f"Jumlah semua bilangan di tabel = jumlah ketiga {satu} = {' + '.join(str(x) for x in penuh)} = {total}.",
               f"Jumlah ketiga {dua} juga {total}, karena sel yang dijumlah sama.",
               f"Jumlah {_nama_garis(tanya)} = {total} - {' - '.join(str(x) for x in ada)} = {kunci}."]
    return Inti(awal + f"Berapa jumlah bilangan pada {_nama_garis(tanya)}?", str(kunci), pengecoh, langkah, svg=_svg_simbol(p))


def _verifikator_simbol(p: Mapping) -> str:
    """Coba semua nilai 1..20 untuk ketiga simbol; jawaban dari semua nilai yang cocok harus satu."""
    garis = _garis_tabel(p["tabel"])
    syarat = [([isi.count(s) for s in range(_N)], x) for isi, x in zip(garis, p["jumlah"]) if x is not None]
    jawab = set()
    for v in itertools.product(range(1, _NILAI_SIMBOL[1] + 1), repeat=_N):
        if all(a * v[0] + b * v[1] + c * v[2] == x for (a, b, c), x in syarat):
            jawab.add(v[p["tanya"]] if p["model"] == "nilai" else sum(v[s] for s in garis[p["tanya"]]))
    if len(jawab) != 1:
        raise AssertionError("jawaban tabel simbol tidak tunggal")
    return str(jawab.pop())


daftar("kom_simbol_tabel", "kombinatorik", 2, _sampler_simbol, _inti_simbol, _verifikator_simbol)


# --- osn_geo_permukaan_min: susunan balok dengan luas permukaan paling kecil ---------------------------------------------

_KUBUS_SATUAN = (8, 12, 16, 18, 20, 24, 27, 28, 30, 32, 36, 40, 42, 45, 48, 50, 54, 60)
_RUSUK_SATUAN = (1, 5)
_BENDA_KOTAK = ("kotak kado", "kotak teh", "kotak sabun", "kotak pensil")
_UKURAN_KOTAK = (4, 30)


def _sampler_permukaan(rng) -> Dict:
    if rng.randrange(2):
        return {"model": rng.choice(("kubus", "selisih")), "n": rng.choice(_KUBUS_SATUAN), "s": rng.randint(*_RUSUK_SATUAN)}
    ukuran = sorted(rng.sample(range(_UKURAN_KOTAK[0], _UKURAN_KOTAK[1] + 1), _N), reverse=True)
    return {"model": "kotak", "k": rng.choice((2, 3, 4)), "ukuran": ukuran, "benda": rng.randrange(len(_BENDA_KOTAK))}


def _balok(n: int) -> List[Tuple[int, int, int]]:
    """Semua ukuran balok (dalam kubus, a >= b >= c) yang memakai tepat n kubus."""
    return [(n // (b * c), b, c) for c in range(1, n + 1) for b in range(c, n + 1) if n % (b * c) == 0 and n // (b * c) >= b]


def _luas_balok(a: int, b: int, c: int) -> int:
    return 2 * (a * b + a * c + b * c)


def _inti_kubus(p: Mapping) -> Inti:
    n, s = p["n"], p["s"]
    semua = sorted((_luas_balok(*u), u) for u in _balok(n))
    (kecil, ukuran), (besar, panjang) = semua[0], semua[-1]
    teks = (f"Sebanyak {n} kubus dengan panjang rusuk {s} cm disusun rapat menjadi satu balok (boleh juga berbentuk kubus). Semua kubus harus "
            f"terpakai dan tidak ada rongga. ")
    daftar_ukuran = "; ".join(f"{a} x {b} x {c}: {luas}" for luas, (a, b, c) in semua)
    langkah = [f"Susunan yang mungkin dan luas permukaannya, dihitung dalam sisi kubus kecil: {daftar_ukuran}."]
    a, b, c = ukuran
    if p["model"] == "kubus":
        kunci = kecil * s * s
        teks += "Berapa cm persegi luas permukaan balok yang paling kecil?"
        langkah += [f"Paling kecil {kecil}, yaitu {a} x {b} x {c} (bentuk yang paling mendekati kubus).",
                    f"Luas satu sisi kubus kecil = {s} x {s} = {s * s} cm persegi, jadi luasnya {kecil} x {s * s} = {kunci} cm persegi."]
        khas = [(besar * s * s, "memilih susunan memanjang, yang permukaannya paling besar")]
    else:
        kunci = (besar - kecil) * s * s
        teks += "Berapa cm persegi selisih luas permukaan balok yang paling besar dan yang paling kecil?"
        langkah += [f"Paling besar {besar} ({' x '.join(str(x) for x in panjang)}), paling kecil {kecil} ({a} x {b} x {c}).",
                    f"Luas satu sisi kubus kecil = {s} x {s} = {s * s} cm persegi.",
                    f"Selisihnya = ({besar} - {kecil}) x {s * s} = {kunci} cm persegi."]
        khas = [(kecil * s * s, "menjawab luas permukaan yang paling kecil"), (besar * s * s, "menjawab luas permukaan yang paling besar")]
    khas += [(luas * s * s if p["model"] == "kubus" else (besar - luas) * s * s, "belum memeriksa semua susunan balok") for luas, _ in semua[1:-1]]
    khas += [(6 * n * s * s, "menjumlah luas permukaan semua kubus tanpa menempelkannya"), (n * s ** 3, "menghitung volume"),
             (kunci + 2 * s * s, "salah hitung dua sisi kubus kecil")]
    return Inti(teks, str(kunci), pengecoh_angka(khas), langkah)


def _susunan_kotak(k: int) -> Tuple[str, ...]:
    return ("tumpuk", "dua_dua") if k == 4 else ("tumpuk",)


def _inti_kotak(p: Mapping) -> Inti:
    k, (a, b, c), benda = p["k"], p["ukuran"], _BENDA_KOTAK[p["benda"]]
    besar, sedang, kecil = a * b, a * c, b * c            # luas tiga macam sisi, dari yang terbesar
    satuan = 2 * (besar + sedang + kecil)
    hemat = {"tumpuk": 2 * (k - 1) * besar, "dua_dua": 4 * (besar + sedang)}
    pilih = max(_susunan_kotak(k), key=lambda x: hemat[x])
    kunci = k * satuan - hemat[pilih]
    teks = (f"Sebanyak {k} {benda} berukuran {a} cm x {b} cm x {c} cm disusun rapat menjadi satu balok dengan arah yang sama (sisi yang "
            f"ditempel selalu sama besar), lalu balok itu dibungkus kertas tanpa tumpang tindih. Paling sedikit berapa cm persegi kertas "
            f"yang diperlukan?")
    langkah = [f"Luas permukaan satu kotak = 2 x ({besar} + {sedang} + {kecil}) = {satuan}; {k} kotak = {k * satuan} cm persegi.",
               "Setiap dua sisi yang ditempel tidak perlu dibungkus, jadi tempelkan sisi yang luas."]
    if k == 4:
        langkah.append(f"Ditumpuk searah pada sisi {a} x {b}: hemat 6 x {besar} = {hemat['tumpuk']}. Disusun 2 x 2 pada sisi {a} x {b} dan "
                       f"{a} x {c}: hemat 4 x ({besar} + {sedang}) = {hemat['dua_dua']}. Pilih yang hematnya lebih besar.")
    else:
        langkah.append(f"Sisi terluas {a} x {b} = {besar}. Ditumpuk pada sisi itu, hematnya {2 * (k - 1)} x {besar} = {hemat['tumpuk']}.")
    langkah.append(f"Kertas paling sedikit = {k * satuan} - {hemat[pilih]} = {kunci} cm persegi.")
    lain = [k * satuan - hemat[x] for x in _susunan_kotak(k) if x != pilih]
    pengecoh = pengecoh_angka([(x, "belum membandingkan dengan susunan lain") for x in lain]
                              + [(k * satuan - 2 * (k - 1) * kecil, "menempelkan sisi yang paling kecil"),
                                 (k * satuan, "membungkus kotak satu per satu"),
                                 (k * satuan - hemat[pilih] // 2, "menghitung hanya satu dari dua sisi yang ditempel"),
                                 (k * satuan - 2 * (k - 1) * sedang, "menempelkan sisi yang bukan terluas"), (satuan, "menghitung satu kotak saja")])
    return Inti(teks, str(kunci), pengecoh, langkah)


def _inti_permukaan(p: Mapping) -> Inti:
    return _inti_kotak(p) if p["model"] == "kotak" else _inti_kubus(p)


def _sisi_luar(a: int, b: int, c: int) -> int:
    """Banyak sisi kubus satuan yang menghadap keluar pada balok a x b x c (dicacah satu per satu)."""
    sel = set(itertools.product(range(a), range(b), range(c)))
    arah = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
    return sum((x + dx, y + dy, z + dz) not in sel for x, y, z in sel for dx, dy, dz in arah)


def _verifikator_permukaan(p: Mapping) -> str:
    if p["model"] == "kotak":
        a, b, c = p["ukuran"]
        # semua cara menata k kotak searah: x kotak ke samping, y ke belakang, z ke atas
        tata = [(x, y, z) for x, y, z in itertools.product(range(1, p["k"] + 1), repeat=3) if x * y * z == p["k"]]
        return str(min(2 * (x * a * y * b + x * a * z * c + y * b * z * c) for x, y, z in tata))
    n, s = p["n"], p["s"]
    luas = [_sisi_luar(a, b, n // (a * b)) for a in range(1, n + 1) for b in range(1, a + 1) if n % (a * b) == 0]
    return str((min(luas) if p["model"] == "kubus" else max(luas) - min(luas)) * s * s)


daftar("geo_permukaan_min", "geometri", 3, _sampler_permukaan, _inti_permukaan, _verifikator_permukaan)
