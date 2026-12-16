"""Template SASMO yang jarang keluar di paper: angka diputar terbalik, mewarnai peta, dan jadwal paling cepat.

angka_terbalik untuk kelas 2-6, pewarnaan_peta untuk kelas 3-5 (bergambar), jadwal_optimal untuk kelas 3-4; kelas mengikuti
riset paper 2019-2024. Semua aturan ditulis di teks soal supaya jawabannya satu. Verifikator memakai cara lain dari pembangun:
mencocokkan angka demi angka, mencoba semua pewarnaan, dan menelusuri semua jadwal yang mungkin.
"""
from __future__ import annotations

import heapq
import itertools
from typing import Dict, List, Mapping, Optional, Sequence, Set, Tuple

import contest_core as C
import contest_sasmo_dasar as D
import contest_svg_common as G
import contest_svg_geometry as V
import design_tokens as T
from contest_templates_sasmo_p2 import _pengecoh_angka, _tunggal

TOPIK = "nonrutin"


# --- angka_terbalik: kartu bilangan diputar setengah putaran (isian) ---------------------------------------------------

KELAS_TERBALIK = (2, 3, 4, 5, 6)
TINGKAT_TERBALIK = 2
_PUTAR = {"0": "0", "1": "1", "6": "9", "8": "8", "9": "6"}
# kelas -> {model: pilihan banyak angka pada bilangan}
_MODEL_TERBALIK = {
    2: {"putar": (2, 3), "selisih": (2,), "jumlah": (2,)},
    3: {"putar": (3,), "selisih": (2, 3), "jumlah": (2, 3), "banyak_sama": (3,)},
    4: {"putar": (4,), "selisih": (3,), "jumlah": (3,), "banyak_sama": (3,), "berikut": (3,)},
    5: {"selisih": (3, 4), "banyak_sama": (3, 4), "berikut": (3, 4)},
    6: {"selisih": (4,), "banyak_sama": (4,), "berikut": (4,)},
}
_BATAS_SAMA = (2, 14)      # banyak bilangan yang tetap sama di rentang soal: cukup menantang, masih bisa didaftar
_LANGKAH_RENTANG = 10
_ATURAN_PUTAR = ("Kartu bilangan diputar setengah putaran sehingga bagian atasnya menjadi bawah. Angka 0, 1, dan 8 tetap sama, "
                 "angka 6 menjadi 9, dan angka 9 menjadi 6. Angka lain tidak dapat dibaca setelah diputar. ")

_SYARAT_SAMA = ("Setelah diputar, angka paling kanan pindah ke paling kiri, jadi angka pertama dan terakhir harus berpasangan: 1 dengan 1, "
                "8 dengan 8, 6 dengan 9, atau 9 dengan 6.",
                "Angka di antaranya juga harus berpasangan seperti itu (0 dengan 0 boleh). Bila ada satu angka tepat di tengah, angka itu "
                "harus 0, 1, atau 8.")


def _terbaca(n: int) -> Optional[int]:
    """Bilangan yang terbaca setelah kartu diputar; None bila ada angka yang tidak terbaca atau hasilnya berawalan nol."""
    teks = str(n)
    if any(a not in _PUTAR for a in teks) or teks[-1] == "0":
        return None
    return int("".join(_PUTAR[a] for a in reversed(teks)))


def _tetap_sama(awal: int, akhir: int) -> List[int]:
    return [n for n in range(awal, akhir + 1) if _terbaca(n) == n]


def _sampler_terbalik(rng, kelas: int) -> Dict:
    model = rng.choice(tuple(_MODEL_TERBALIK[kelas]))
    angka = rng.choice(_MODEL_TERBALIK[kelas][model])
    p = {"kelas": kelas, "model": model, "nama": rng.randrange(len(C.NAMA_ANAK))}
    if model == "banyak_sama":
        atas = 10 ** angka
        a, b = sorted(rng.sample(range(_LANGKAH_RENTANG, atas + 1, _LANGKAH_RENTANG), 2))
        p.update(a=a, b=b)
        if b < atas // 10 or not _BATAS_SAMA[0] <= len(_tetap_sama(a, b)) <= _BATAS_SAMA[1]:
            raise C.ParameterTidakSah("banyak bilangan yang tetap sama di luar rentang wajar")
        return p
    if model == "berikut":
        x = rng.randrange(10 ** (angka - 1), 10 ** angka)
        if _bilangan_berikut(x) is None or x in _tetap_sama(x, x):
            raise C.ParameterTidakSah("tidak ada bilangan berikut dalam rentang")
        return {**p, "x": x}
    n = int("".join(rng.choice("1689" if i in (0, angka - 1) else "01689") for i in range(angka)))
    if _terbaca(n) in (None, n):
        raise C.ParameterTidakSah("kartu tidak berubah")
    return {**p, "n": n}


def _bilangan_berikut(x: int) -> Optional[int]:
    return next((n for n in range(x + 1, D.BATAS_ISIAN + 1) if _terbaca(n) == n), None)


def _cocok_diputar(n: int, hasil: int) -> bool:
    """Apakah kartu n terbaca hasil setelah diputar; dicek angka demi angka dari satuan (bukan lewat teks terbalik)."""
    peta = {0: 0, 1: 1, 6: 9, 8: 8, 9: 6}
    banyak = len(str(n))
    if len(str(hasil)) != banyak:
        return False
    for i in range(banyak):
        satuan_n, angka_hasil = n // 10 ** i % 10, hasil // 10 ** (banyak - 1 - i) % 10
        if peta.get(satuan_n, -1) != angka_hasil:
            return False
    return True


def _verifikator_terbalik(p: Mapping) -> str:
    model = p["model"]
    if model == "banyak_sama":
        return str(sum(1 for n in range(p["a"], p["b"] + 1) if _cocok_diputar(n, n)))
    if model == "berikut":
        return str(min(n for n in range(p["x"] + 1, D.BATAS_ISIAN + 1) if _cocok_diputar(n, n)))
    banyak = len(str(p["n"]))
    putar = _tunggal([m for m in range(10 ** (banyak - 1), 10 ** banyak) if _cocok_diputar(p["n"], m)])
    return str({"putar": putar, "selisih": abs(p["n"] - putar), "jumlah": p["n"] + putar}[model])


def _langkah_baca(n: int) -> str:
    urut = ", ".join(f"{a} menjadi {_PUTAR[a]}" if a != _PUTAR[a] else f"{a} tetap {a}" for a in reversed(str(n)))
    return f"Baca angka {n} dari kanan ke kiri sambil memutar tiap angka: {urut}. Terbaca {_terbaca(n)}."


def _bangun_terbalik(p: Mapping) -> C.SoalLomba:
    model, nama = p["model"], D.nama_anak(p)
    if model == "banyak_sama":
        sama = _tetap_sama(p["a"], p["b"])
        kunci = len(sama)
        tanya = f"Berapa banyak bilangan dari {p['a']} sampai {p['b']} yang tetap sama setelah kartunya diputar?"
        langkah = [*_SYARAT_SAMA,
                   f"Yang memenuhi: {', '.join(str(n) for n in sama)}.", f"Banyaknya {kunci}."]
    elif model == "berikut":
        kunci = _bilangan_berikut(p["x"])
        tanya = f"Berapa bilangan terkecil yang lebih besar dari {p['x']} dan tetap sama setelah kartunya diputar?"
        langkah = [*_SYARAT_SAMA,
                   f"Coba dari bilangan sesudah {p['x']}, mulai dari angka paling depan yang sekecil mungkin.",
                   f"Yang pertama memenuhi: {kunci}."]
    else:
        n, putar = p["n"], _terbaca(p["n"])
        langkah = [_langkah_baca(n)]
        if model == "putar":
            kunci = putar
            tanya = f"{nama} memutar kartu bertuliskan {n}. Bilangan berapa yang terbaca sekarang?"
        elif model == "selisih":
            kunci = abs(n - putar)
            tanya = f"{nama} memutar kartu bertuliskan {n}. Berapa selisih bilangan sebelum dan sesudah kartu diputar?"
            langkah.append(f"Selisih: {max(n, putar)} − {min(n, putar)} = {kunci}.")
        else:
            kunci = n + putar
            tanya = f"{nama} memutar kartu bertuliskan {n}. Berapa jumlah bilangan sebelum dan sesudah kartu diputar?"
            langkah.append(f"Jumlah: {n} + {putar} = {kunci}.")
    return D.soal("angka_terbalik", p, TOPIK, C.JENIS_ISIAN, TINGKAT_TERBALIK, _ATURAN_PUTAR + tanya, str(kunci), (), langkah)


# --- pewarnaan_peta: daerah bersebelahan harus beda warna (PG, bergambar) ----------------------------------------------
# Peta disimpan sebagai kisi sel: kisi[baris][kolom] = nomor daerah. Gambar, pembangun, dan verifikator membaca kisi itu.

KELAS_PETA = (3, 4, 5)
TINGKAT_PETA = {3: 2, 4: 3, 5: 3}
_UKURAN_PETA = (4, 5)                                    # baris, kolom
_DAERAH_WARNA = {3: (4, 5), 4: (5, 6), 5: (6, 7)}        # banyak daerah, model warna paling sedikit
_DAERAH_CARA = {3: (3, 3), 4: (3, 4), 5: (4, 5)}         # banyak daerah, model banyak cara
_SASARAN_WARNA = {3: (2, 3), 4: (2, 3, 4), 5: (3, 4)}
_PILIHAN_WARNA = {3: (3, 4), 4: (3, 4), 5: (4, 5)}       # banyak warna yang tersedia, model banyak cara
_BATAS_CARA = 1500
_PERCOBAAN_PETA = 40
_NAMA_WARNA = ("merah", "kuning", "hijau", "biru", "ungu")
_HURUF_DAERAH = "ABCDEFG"
_SEL_PETA = 46
_TEPI_PETA = 8
_TEBAL_BATAS = 3
_ATURAN_PETA = ("Dua daerah disebut bersebelahan bila mempunyai garis batas bersama, bukan hanya bertemu di satu titik. "
                "Daerah yang bersebelahan harus berbeda warna. ")


def _tetangga_sel(i: int, j: int, baris: int, kolom: int) -> List[Tuple[int, int]]:
    return [(a, b) for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)) if 0 <= a < baris and 0 <= b < kolom]


def _peta_acak(rng, banyak: int) -> List[List[int]]:
    """Bagi kisi menjadi daerah tersambung: mulai dari sel acak, lalu tiap daerah tumbuh ke sel kosong di sebelahnya."""
    baris, kolom = _UKURAN_PETA
    semua = [(i, j) for i in range(baris) for j in range(kolom)]
    isi = {sel: nomor for nomor, sel in enumerate(rng.sample(semua, banyak))}
    while len(isi) < len(semua):
        calon = [(sel, isi[t]) for sel in semua if sel not in isi for t in _tetangga_sel(*sel, baris, kolom) if t in isi]
        sel, nomor = rng.choice(calon)
        isi = {**isi, sel: nomor}
    # nomor ulang menurut urutan baca, supaya huruf A, B, C, ... urut dari kiri atas
    urut = {lama: baru for baru, lama in enumerate(dict.fromkeys(isi[sel] for sel in semua))}
    return [[urut[isi[(i, j)]] for j in range(kolom)] for i in range(baris)]


def _sebelah(kisi: Sequence[Sequence[int]]) -> Dict[int, Set[int]]:
    hasil: Dict[int, Set[int]] = {n: set() for baris in kisi for n in baris}
    for i, baris in enumerate(kisi):
        for j, n in enumerate(baris):
            for a, b in _tetangga_sel(i, j, len(kisi), len(baris)):
                if kisi[a][b] != n:
                    hasil[n] = hasil[n] | {kisi[a][b]}
    return hasil


def _warnai(sebelah: Mapping[int, Set[int]], k: int) -> Optional[List[int]]:
    """Satu pewarnaan sah dengan k warna (telusur mundur menurut urutan daerah), atau None."""
    def lanjut(warna: List[int]) -> Optional[List[int]]:
        n = len(warna)
        if n == len(sebelah):
            return warna
        for w in range(k):
            if all(warna[t] != w for t in sebelah[n] if t < n):
                hasil = lanjut(warna + [w])
                if hasil is not None:
                    return hasil
        return None
    return lanjut([])


def _warna_minimum(sebelah: Mapping[int, Set[int]]) -> int:
    return next(k for k in range(1, len(sebelah) + 1) if _warnai(sebelah, k) is not None)


def _saling_sebelah(sebelah: Mapping[int, Set[int]], banyak: int) -> Optional[Tuple[int, ...]]:
    """Kelompok daerah yang semuanya saling bersebelahan (alasan mengapa warna tidak bisa lebih sedikit)."""
    return next((k for k in itertools.combinations(sorted(sebelah), banyak)
                 if all(b in sebelah[a] for a, b in itertools.combinations(k, 2))), None)


def _urutan_cara(sebelah: Mapping[int, Set[int]]) -> Optional[List[Tuple[int, Tuple[int, ...]]]]:
    """Urutan daerah yang membuat banyak cara = hasil kali: tetangga yang sudah diwarnai selalu saling bersebelahan."""
    for urut in itertools.permutations(sorted(sebelah)):
        hasil = [(n, tuple(t for t in urut[:i] if t in sebelah[n])) for i, n in enumerate(urut)]
        if all(dulu or i == 0 for i, (_, dulu) in enumerate(hasil)) and all(
                b in sebelah[a] for _, dulu in hasil for a, b in itertools.combinations(dulu, 2)):
            return hasil
    return None


def _sampler_peta(rng, kelas: int) -> Dict:
    model = rng.choice(("paling_sedikit", "banyak_cara"))
    if model == "banyak_cara":
        kisi = _peta_acak(rng, rng.randint(*_DAERAH_CARA[kelas]))
        p = {"kelas": kelas, "model": model, "kisi": kisi, "k": rng.choice(_PILIHAN_WARNA[kelas])}
        if _urutan_cara(_sebelah(kisi)) is None or not 1 < _banyak_cara(p) <= _BATAS_CARA:
            raise C.ParameterTidakSah("banyak cara tidak bisa dihitung berurutan")
        return p
    sasaran = rng.choice(_SASARAN_WARNA[kelas])
    for _ in range(_PERCOBAAN_PETA):
        kisi = _peta_acak(rng, rng.randint(*_DAERAH_WARNA[kelas]))
        sebelah = _sebelah(kisi)
        if _warna_minimum(sebelah) == sasaran and _saling_sebelah(sebelah, sasaran):
            return {"kelas": kelas, "model": model, "kisi": kisi}
    raise C.ParameterTidakSah("peta dengan banyak warna sasaran tidak ditemukan")


def _banyak_cara(p: Mapping) -> int:
    hasil = 1
    for _, dulu in _urutan_cara(_sebelah(p["kisi"])) or ():
        hasil *= p["k"] - len(dulu)
    return hasil


def _verifikator_peta(p: Mapping) -> str:
    """Coba semua pewarnaan; syarat diperiksa langsung pada tiap pasang sel yang berbagi sisi."""
    kisi = p["kisi"]
    batas = {(x, y) for baris in kisi for x, y in zip(baris, baris[1:]) if x != y}
    batas |= {(x, y) for atas, bawah in zip(kisi, kisi[1:]) for x, y in zip(atas, bawah) if x != y}
    banyak = 1 + max(max(baris) for baris in kisi)

    def sah(k: int):
        return (w for w in itertools.product(range(k), repeat=banyak) if all(w[x] != w[y] for x, y in batas))
    if p["model"] == "banyak_cara":
        return str(sum(1 for _ in sah(p["k"])))
    return str(next(k for k in range(1, banyak + 1) if next(sah(k), None) is not None))


def _svg_peta(kisi: Sequence[Sequence[int]]) -> str:
    baris, kolom, u, t = len(kisi), len(kisi[0]), _SEL_PETA, _TEPI_PETA
    isi = [V.tandai(G.kotak(t + j * u, t + i * u, u, u, isi=T.GEO_LOMBA_KREM, garis_warna=T.GEO_LOMBA_KREM), daerah=f"{i},{j},{n}")
           for i, satu in enumerate(kisi) for j, n in enumerate(satu)]
    for i in range(baris):
        for j in range(kolom):
            if j + 1 < kolom and kisi[i][j] != kisi[i][j + 1]:
                isi.append(G.garis(t + (j + 1) * u, t + i * u, t + (j + 1) * u, t + (i + 1) * u, tebal=_TEBAL_BATAS))
            if i + 1 < baris and kisi[i][j] != kisi[i + 1][j]:
                isi.append(G.garis(t + j * u, t + (i + 1) * u, t + (j + 1) * u, t + (i + 1) * u, tebal=_TEBAL_BATAS))
    for x1, y1, x2, y2 in ((0, 0, kolom, 0), (kolom, 0, kolom, baris), (0, baris, kolom, baris), (0, 0, 0, baris)):
        isi.append(G.garis(t + x1 * u, t + y1 * u, t + x2 * u, t + y2 * u, tebal=_TEBAL_BATAS))
    for n in range(1 + max(max(satu) for satu in kisi)):
        sel = [(i, j) for i in range(baris) for j in range(kolom) if kisi[i][j] == n]
        ti, tj = sum(i for i, _ in sel) / len(sel), sum(j for _, j in sel) / len(sel)
        i, j = min(sel, key=lambda s: ((s[0] - ti) ** 2 + (s[1] - tj) ** 2, s))   # huruf di sel terdekat titik tengah daerah
        isi.append(G.teks(t + (j + 0.5) * u, t + (i + 0.5) * u, _HURUF_DAERAH[n], ukuran=20, tebal=True))
    return G.bungkus("".join(isi), kolom * u + 2 * t, baris * u + 2 * t, "Peta yang terbagi menjadi beberapa daerah berhuruf")


def _daftar_dan(nama: Sequence[str]) -> str:
    return nama[0] if len(nama) == 1 else f"{', '.join(nama[:-1])}{',' if len(nama) > 2 else ''} dan {nama[-1]}"


def _bangun_peta(p: Mapping) -> C.SoalLomba:
    kisi, kelas = p["kisi"], p["kelas"]
    sebelah, huruf = _sebelah(kisi), _HURUF_DAERAH
    banyak = len(sebelah)
    awal = f"Peta pada gambar terbagi menjadi {banyak} daerah ({huruf[0]} sampai {huruf[banyak - 1]}). "
    if p["model"] == "paling_sedikit":
        kunci = _warna_minimum(sebelah)
        warna = _warnai(sebelah, kunci)
        teks = awal + "Setiap daerah akan diberi satu warna. " + _ATURAN_PETA + "Paling sedikit berapa warna yang diperlukan?"
        kelompok = [huruf[n] for n in _saling_sebelah(sebelah, kunci)]
        contoh = "; ".join(f"{_daftar_dan([huruf[n] for n in range(banyak) if warna[n] == w])} {_NAMA_WARNA[w]}" for w in range(kunci))
        langkah = [f"Daerah {_daftar_dan(kelompok)} saling bersebelahan, jadi warnanya harus berbeda{' semua' if kunci > 2 else ''}: "
                   f"paling sedikit {kunci} warna.",
                   f"{kunci} warna ternyata cukup, contohnya: {contoh}.", f"Jadi paling sedikit {kunci} warna."]
        kandidat = [(kunci + 1, "memakai satu warna lebih banyak dari yang perlu"),
                    (kunci - 1, "ada daerah bersebelahan yang warnanya sama"),
                    (banyak, "memberi setiap daerah warna yang berbeda"),
                    (max(len(t) for t in sebelah.values()) + 1, "menghitung satu daerah beserta semua daerah di sebelahnya")]
        kandidat += [(n, "salah memeriksa daerah yang bersebelahan") for n in (kunci + 2, kunci + 3, 1)]
    else:
        k, urutan = p["k"], _urutan_cara(sebelah)
        kunci = _banyak_cara(p)
        teks = (awal + f"Setiap daerah diberi satu dari {k} warna: {_daftar_dan(_NAMA_WARNA[:k])}. " + _ATURAN_PETA
                + "Tidak semua warna harus dipakai. Berapa banyak cara mewarnai peta itu?")
        bagian = []
        for n, dulu in urutan:
            alasan = f"berbeda dari {_daftar_dan([huruf[t] for t in dulu])}" if dulu else "bebas"
            bagian.append(f"daerah {huruf[n]} {alasan}: {k - len(dulu)} pilihan")
        faktor = [k - len(dulu) for _, dulu in urutan]
        langkah = ["Warnai satu per satu dan hitung pilihannya: " + "; ".join(bagian) + ".",
                   f"Banyak cara = {' × '.join(str(f) for f in faktor)} = {kunci}."]
        beda_semua = 1
        for i in range(banyak):
            beda_semua *= max(k - i, 0)
        kandidat = [(k ** banyak, "lupa bahwa daerah bersebelahan harus berbeda warna"),
                    (beda_semua, "mengira semua daerah harus berbeda warna"),
                    (k * (k - 1) ** (banyak - 1), "mengira tiap daerah hanya bersebelahan dengan satu daerah lain"),
                    (sum(faktor), "menjumlah banyak pilihan, bukan mengalikan"),
                    (k * banyak, "mengalikan banyak warna dengan banyak daerah"),
                    (kunci // k, "lupa menghitung pilihan warna daerah pertama"),
                    (kunci * 2, "menghitung setiap cara dua kali")]
        kandidat = [(n, alasan) for n, alasan in kandidat if n > 0]
    return D.soal("pewarnaan_peta", p, TOPIK, C.JENIS_PG, TINGKAT_PETA[kelas], teks, str(kunci), _pengecoh_angka(kunci, kandidat),
                  langkah, svg=_svg_peta(kisi))


# --- jadwal_optimal: waktu paling singkat (isian) -----------------------------------------------------------------------

KELAS_JADWAL = (3, 4)
TINGKAT_JADWAL = 3
_MODEL_JADWAL = {3: ("panggang", "dua_petugas", "tunggu"), 4: ("panggang", "dua_petugas", "tunggu", "jembatan")}
_BENDA_PANGGANG = ("roti", "ikan", "jagung", "sosis")
_MUAT_WAJAN = {3: (2, 3), 4: (2, 4)}
_BANYAK_PANGGANG = {3: (3, 7), 4: (5, 9)}
_BANYAK_KERJA = {3: (4, 5), 4: (5, 6)}
_LAMA_KERJA = {3: (3, 15), 4: (4, 25)}
_BANYAK_TUNGGU = {3: (3, 4), 4: (4, 5)}
_SELISIH_PARUH_MAKS = 2     # waktu tercepat dua petugas paling jauh dua menit di atas separuh jumlah: masih bisa dijelaskan


def _sampler_jadwal(rng, kelas: int) -> Dict:
    model = rng.choice(_MODEL_JADWAL[kelas])
    p = {"kelas": kelas, "model": model}
    if model == "panggang":
        n, m = rng.randint(*_BANYAK_PANGGANG[kelas]), rng.randint(*_MUAT_WAJAN[kelas])
        if n <= m or _putaran_panggang(n, m) == 2 * -(-n // m):
            raise C.ParameterTidakSah("cara biasa (bolak-balik langsung) sudah paling cepat")
        return {**p, "n": n, "m": m, "t": rng.randint(2, 8), "benda": rng.randrange(len(_BENDA_PANGGANG)),
                "nama": rng.randrange(len(C.NAMA_ANAK))}
    if model == "dua_petugas":
        lama = [rng.randint(*_LAMA_KERJA[kelas]) for _ in range(rng.randint(*_BANYAK_KERJA[kelas]))]
        lebih = max(sum(_bagi_dua(lama)[0]), sum(_bagi_dua(lama)[1])) - -(-sum(lama) // 2)
        if len(set(lama)) < len(lama) or lebih > _SELISIH_PARUH_MAKS or (lebih == 0 and rng.random() < 0.5):
            raise C.ParameterTidakSah("lama pekerjaan kembar atau pembagian kurang menarik")
        return {**p, "lama": lama, "nama": D.nama_berbeda(rng, 2)}
    if model == "tunggu":
        banyak = rng.randint(*_BANYAK_TUNGGU[kelas])
        lama = rng.sample(range(2, 16), banyak)
        if lama == sorted(lama):
            raise C.ParameterTidakSah("urutan di soal sudah paling cepat")
        return {**p, "lama": lama, "nama": D.nama_berbeda(rng, banyak)}
    return {**p, "lama": sorted(rng.sample(range(1, 13), 4)), "nama": D.nama_berbeda(rng, 4)}


def _putaran_panggang(n: int, m: int) -> int:
    return -(-2 * n // m)


def _jadwal_panggang(n: int, m: int) -> List[List[int]]:
    """Isi wajan tiap putaran: selalu dahulukan benda yang sisinya masih paling banyak belum matang."""
    sisa, putaran = {i: 2 for i in range(n)}, []
    while any(sisa.values()):
        pilih = sorted((i for i in sisa if sisa[i]), key=lambda i: (-sisa[i], i))[:m]
        sisa = {i: s - (i in pilih) for i, s in sisa.items()}
        putaran.append(sorted(pilih))
    return putaran


def _bagi_dua(lama: Sequence[int]) -> Tuple[List[int], List[int]]:
    """Pembagian pekerjaan ke dua petugas yang paling seimbang (jumlah yang bisa dicapai, ditambah satu pekerjaan tiap kali)."""
    capai: Dict[int, Tuple[int, ...]] = {0: ()}
    for i, x in enumerate(lama):
        capai = {**{jumlah + x: pilih + (i,) for jumlah, pilih in capai.items()}, **capai}
    total = sum(lama)
    terbaik = min(capai, key=lambda jumlah: (max(jumlah, total - jumlah), jumlah))
    return [lama[i] for i in capai[terbaik]], [x for i, x in enumerate(lama) if i not in capai[terbaik]]


def _langkah_jembatan(lama: Sequence[int]) -> Tuple[List[Tuple[Tuple[int, ...], int]], int]:
    """(langkah tercepat, waktu cara lainnya). Langkah = (orang yang berjalan, lama); ganjil pergi, genap kembali."""
    a, b, c, d = lama
    antar = [((0, 1), b), ((0,), a), ((0, 2), c), ((0,), a), ((0, 3), d)]
    pasang = [((0, 1), b), ((0,), a), ((2, 3), d), ((1,), b), ((0, 1), b)]
    waktu_antar, waktu_pasang = sum(x for _, x in antar), sum(x for _, x in pasang)
    return (antar, waktu_pasang) if waktu_antar <= waktu_pasang else (pasang, waktu_antar)


def _verifikator_jadwal(p: Mapping) -> str:
    model = p["model"]
    if model == "panggang":
        return str(_putaran_bfs(p["n"], p["m"]) * p["t"])
    lama = p["lama"]
    if model == "dua_petugas":
        return str(min(max(sum(x for x, siapa in zip(lama, bagi) if siapa == 0), sum(x for x, siapa in zip(lama, bagi) if siapa))
                       for bagi in itertools.product((0, 1), repeat=len(lama))))
    if model == "tunggu":
        return str(min(sum(itertools.accumulate(urut)) for urut in itertools.permutations(lama)))
    return str(_jembatan_tercepat(lama))


def _putaran_bfs(n: int, m: int) -> int:
    """Putaran paling sedikit; keadaan = (banyak benda dengan dua sisi mentah, banyak benda dengan satu sisi mentah)."""
    depan, langkah = {(n, 0)}, 0
    while (0, 0) not in depan:
        depan = {(dua - x, satu + x - y) for dua, satu in depan for x in range(min(m, dua) + 1) for y in range(min(m - x, satu) + 1)}
        langkah += 1
    return langkah


def _jembatan_tercepat(lama: Sequence[int]) -> int:
    """Waktu tersingkat lewat penelusuran semua keadaan (siapa di sisi awal, senter di mana)."""
    semua = frozenset(range(len(lama)))
    antrean: List[Tuple[int, Tuple[int, ...], bool]] = [(0, tuple(sorted(semua)), True)]
    selesai: Set[Tuple[Tuple[int, ...], bool]] = set()
    while antrean:
        waktu, awal, senter_di_awal = heapq.heappop(antrean)
        if not awal:
            return waktu
        if (awal, senter_di_awal) in selesai:
            continue
        selesai.add((awal, senter_di_awal))
        sisi = awal if senter_di_awal else tuple(sorted(semua - set(awal)))
        for jalan in [(x,) for x in sisi] + list(itertools.combinations(sisi, 2)):
            baru = set(awal) - set(jalan) if senter_di_awal else set(awal) | set(jalan)
            heapq.heappush(antrean, (waktu + max(lama[x] for x in jalan), tuple(sorted(baru)), not senter_di_awal))
    raise AssertionError("tidak ada cara menyeberang")


def _isi_panggang(p: Mapping) -> Tuple[str, int, List[str]]:
    n, m, t, benda = p["n"], p["m"], p["t"], _BENDA_PANGGANG[p["benda"]]
    jadwal = _jadwal_panggang(n, m)
    kunci = len(jadwal) * t
    teks = (f"Wajan {D.nama_anak(p)} hanya muat {m} {benda} sekaligus. Setiap {benda} harus dipanggang di kedua sisinya, dan memanggang "
            f"satu sisi perlu {t} menit. {benda.capitalize()} boleh diangkat dulu lalu dipanggang sisi lainnya nanti. Waktu membalik dan "
            f"mengangkat tidak dihitung. Paling cepat berapa menit untuk memanggang {n} {benda}?")
    putaran = "; ".join(f"({i}) {', '.join(str(x + 1) for x in isi)}" for i, isi in enumerate(jadwal, start=1))
    langkah = [f"Ada {n} × 2 = {2 * n} sisi yang harus dipanggang.",
               f"Sekali memanggang paling banyak {m} sisi, jadi perlu paling sedikit {len(jadwal)} kali memanggang.",
               f"Itu bisa dicapai. Nomor {benda} di wajan tiap kali: {putaran}.", f"Waktunya {len(jadwal)} × {t} = {kunci} menit."]
    return teks, kunci, langkah


def _isi_dua_petugas(p: Mapping) -> Tuple[str, int, List[str]]:
    lama, (satu, dua) = p["lama"], [C.NAMA_ANAK[i] for i in p["nama"]]
    kiri, kanan = _bagi_dua(lama)
    kunci, total = max(sum(kiri), sum(kanan)), sum(lama)
    paruh = -(-total // 2)
    teks = (f"{satu} dan {dua} mengerjakan {len(lama)} pekerjaan. Lama tiap pekerjaan: {_daftar_dan([str(x) for x in lama])} menit. "
            f"Setiap pekerjaan dikerjakan satu orang sampai selesai dan tidak boleh dibagi. Mereka mulai bersamaan dan masing-masing "
            f"mengerjakan pekerjaannya satu per satu. Paling cepat berapa menit sampai semua pekerjaan selesai?")
    langkah = [f"Jumlah semua waktu {total} menit, jadi salah satu orang bekerja paling sedikit {paruh} menit."]
    if kunci > paruh:
        tidak_ada = " atau ".join(str(x) for x in range(paruh, kunci))
        langkah.append(f"Tidak ada pekerjaan-pekerjaan yang jumlahnya tepat {tidak_ada} menit, jadi waktunya harus lebih lama.")
    langkah += [f"Pembagian terbaik: {' + '.join(str(x) for x in kiri)} = {sum(kiri)} menit dan {' + '.join(str(x) for x in kanan)} = {sum(kanan)} menit.",
                f"Semua selesai dalam {kunci} menit."]
    return teks, kunci, langkah


def _isi_tunggu(p: Mapping) -> Tuple[str, int, List[str]]:
    nama = [C.NAMA_ANAK[i] for i in p["nama"]]
    urut = sorted(zip(p["lama"], nama))
    selesai = list(itertools.accumulate(x for x, _ in urut))
    kunci = sum(selesai)
    rincian = _daftar_dan([f"{n} {x} menit" for n, x in zip(nama, p["lama"])])
    teks = (f"{len(nama)} anak datang bersamaan ke satu tukang cukur. Lama mencukur: {rincian}. Anak dicukur satu per satu. Waktu tiap anak "
            f"dihitung sejak datang sampai ia selesai dicukur. Urutan dapat diatur. Paling sedikit berapa menit jumlah waktu semua anak?")
    langkah = ["Anak yang dicukur lebih dulu membuat semua anak sesudahnya menunggu, jadi dahulukan yang paling singkat.",
               f"Urutannya: {', '.join(n for _, n in urut)}.",
               "Waktu selesai: " + ", ".join(f"{n} {s} menit" for (_, n), s in zip(urut, selesai)) + ".",
               f"Jumlahnya {' + '.join(str(s) for s in selesai)} = {kunci} menit."]
    return teks, kunci, langkah


def _isi_jembatan(p: Mapping) -> Tuple[str, int, List[str]]:
    lama, nama = p["lama"], [C.NAMA_ANAK[i] for i in p["nama"]]
    jalan, lainnya = _langkah_jembatan(lama)
    kunci = sum(x for _, x in jalan)
    rincian = _daftar_dan([f"{n} {x} menit" for n, x in zip(nama, lama)])
    teks = (f"Empat anak menyeberangi jembatan gelap dengan satu senter. Jembatan paling banyak dilewati 2 anak sekaligus, dan setiap kali "
            f"menyeberang senter harus dibawa, jadi senter perlu diantar kembali. Waktu menyeberang: {rincian}. Dua anak yang berjalan bersama "
            f"mengikuti anak yang lebih lambat. Paling cepat berapa menit sampai keempat anak sudah di seberang?")
    gerak = [f"{_daftar_dan([nama[anak] for anak in siapa])} {'menyeberang' if i % 2 == 0 else 'kembali'} ({x} menit)"
             for i, (siapa, x) in enumerate(jalan)]
    banding = "sama lamanya" if lainnya == kunci else f"perlu {lainnya} menit, lebih lama"
    cara = ("dua anak yang paling lambat menyeberang bersama" if any(siapa == (2, 3) for siapa, _ in jalan)
            else "anak yang paling cepat mengantar satu per satu")
    lain = "anak tercepat mengantar satu per satu" if "lambat" in cara else "dua anak terlambat menyeberang bersama"
    langkah = [f"Cara tercepat: {cara}.", "; ".join(gerak) + ".", f"Cara lainnya ({lain}) {banding}.",
               f"Jumlahnya {' + '.join(str(x) for _, x in jalan)} = {kunci} menit."]
    return teks, kunci, langkah


_ISI_JADWAL = {"panggang": _isi_panggang, "dua_petugas": _isi_dua_petugas, "tunggu": _isi_tunggu, "jembatan": _isi_jembatan}


def _bangun_jadwal(p: Mapping) -> C.SoalLomba:
    teks, kunci, langkah = _ISI_JADWAL[p["model"]](p)
    return D.soal("jadwal_optimal", p, TOPIK, C.JENIS_ISIAN, TINGKAT_JADWAL, teks, str(kunci), (), langkah)


KELUARGA = (
    D.Keluarga("angka_terbalik", TOPIK, C.JENIS_ISIAN, TINGKAT_TERBALIK, KELAS_TERBALIK, _sampler_terbalik, _bangun_terbalik,
               _verifikator_terbalik),
    D.Keluarga("pewarnaan_peta", TOPIK, C.JENIS_PG, TINGKAT_PETA, KELAS_PETA, _sampler_peta, _bangun_peta, _verifikator_peta),
    D.Keluarga("jadwal_optimal", TOPIK, C.JENIS_ISIAN, TINGKAT_JADWAL, KELAS_JADWAL, _sampler_jadwal, _bangun_jadwal, _verifikator_jadwal),
)
