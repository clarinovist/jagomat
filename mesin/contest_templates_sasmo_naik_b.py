"""Template SASMO naik kelas (id sasmo_p3..p6_<nama>), bagian b: urutan berbaris, antrean, teka-teki kisi.

Kelas 2 tetap memakai modul p2/p2_b. Di sini jumlah anak, besar angka, dan ukuran kisi naik per kelas. Verifikator mencari
ulang jawaban dengan enumerasi semua urutan, simulasi barisan nyata, dan penelusuran menyeluruh isi kisi.
"""
from __future__ import annotations

import itertools
from typing import Dict, Iterator, List, Mapping, Optional, Sequence, Tuple

import contest_core as C
import contest_sasmo_dasar as D
import contest_svg_common as G
import contest_svg_geometry as V
import design_tokens as T
from contest_templates_sasmo_naik_a import KELAS_ATAS
from contest_templates_sasmo_p2 import _pengecoh_angka, _tunggal

_MAKS_TEKS_AMAN = 570   # batas panjang teks (C.MAKS_TEKS = 600) agar tidak ditolak validasi


# --- urutan_baris: 6-7 anak berbaris, petunjuk posisi, tanya siapa/urutan/banyak di antara (PG, nonrutin) ----------------

_BANYAK_ANAK = {3: 6, 4: 6, 5: 7, 6: 7}
_TANYA_BARIS = {3: ("siapa",), 4: ("siapa", "urutan"), 5: ("siapa", "urutan", "antara"), 6: ("urutan", "antara", "siapa")}
_PETUNJUK_DASAR = ("tepat_depan", "lebih_depan", "posisi", "bukan_ujung", "sebelah")
_PETUNJUK_BARIS = {3: _PETUNJUK_DASAR, 4: _PETUNJUK_DASAR + ("antara",), 5: _PETUNJUK_DASAR + ("antara", "jarak"),
                   6: _PETUNJUK_DASAR + ("antara", "jarak")}
_MAKS_PETUNJUK_BARIS = {6: 7, 7: 8}   # batas sementara saat petunjuk dikumpulkan, sebelum direduksi
_MAKS_PETUNJUK_AKHIR = {6: 6, 7: 6}      # batas setelah petunjuk mubazir dibuang
_MIN_PETUNJUK_BARIS = 3
# urutan buang: petunjuk yang paling lemah dicoba dibuang lebih dulu
_KEKUATAN_PETUNJUK = {"lebih_depan": 0, "bukan_ujung": 1, "sebelah": 2, "antara": 3, "jarak": 4, "tepat_depan": 5, "posisi": 6}
_MAKS_COBA_PETUNJUK = 80
_KATA_JUMLAH = {6: "Enam", 7: "Tujuh"}
TINGKAT_BARIS = {3: 2, 4: 3, 5: 3, 6: 3}


def _benar_posisi(q: Sequence[int], k: Sequence[int], n: int) -> bool:
    """Petunjuk k benar untuk q (q[anak] = posisi, 0 = paling depan). Dipakai sampler (cepat, atas posisi)."""
    jenis, a, b, c = k
    if jenis == "tepat_depan":
        return q[a] + 1 == q[b]
    if jenis == "lebih_depan":
        return q[a] < q[b]
    if jenis == "posisi":
        return q[a] == b
    if jenis == "bukan_ujung":
        return 0 < q[a] < n - 1
    if jenis == "sebelah":
        return abs(q[a] - q[b]) == 1
    if jenis == "antara":
        return min(q[b], q[c]) < q[a] < max(q[b], q[c])
    return abs(q[a] - q[b]) == c + 1


def _benar_urutan(urut: Sequence[int], k: Sequence[int]) -> bool:
    """Petunjuk k benar untuk urutan depan-ke-belakang (ditulis ulang lewat potongan daftar, untuk verifikator)."""
    jenis, a, b, c = k
    di = list(urut).index
    if jenis == "tepat_depan":
        return list(urut[di(a) + 1:di(a) + 2]) == [b]
    if jenis == "lebih_depan":
        return b in urut[di(a) + 1:]
    if jenis == "posisi":
        return di(a) == b
    if jenis == "bukan_ujung":
        return a not in (urut[0], urut[-1])
    if jenis == "sebelah":
        return b in (urut[max(di(a) - 1, 0)], urut[min(di(a) + 1, len(urut) - 1)]) and a != b
    if jenis == "antara":
        sisi = urut[:di(a)], urut[di(a) + 1:]
        return (b in sisi[0] and c in sisi[1]) or (c in sisi[0] and b in sisi[1])
    antara = urut[min(di(a), di(b)) + 1:max(di(a), di(b))]
    return len(antara) == c


def _petunjuk_acak(rng, q: Sequence[int], n: int, jenis_sah: Sequence[str]) -> List[int]:
    jenis = rng.choice(jenis_sah)
    a, b, c = rng.sample(range(n), 3)
    depan, belakang = sorted((a, b), key=lambda x: q[x])
    if jenis == "posisi":
        return [jenis, a, q[a], 0]
    if jenis == "bukan_ujung":
        return [jenis, a, 0, 0] if 0 < q[a] < n - 1 else ["posisi", a, q[a], 0]
    if jenis == "antara":
        for tengah, ujung in ((a, (b, c)), (b, (a, c)), (c, (a, b))):
            if min(q[x] for x in ujung) < q[tengah] < max(q[x] for x in ujung):
                return [jenis, tengah, min(ujung), max(ujung)]
    if jenis == "jarak" and abs(q[a] - q[b]) >= 2:
        return [jenis, min(a, b), max(a, b), abs(q[a] - q[b]) - 1]
    if jenis == "tepat_depan" and q[belakang] - q[depan] == 1:
        return [jenis, depan, belakang, 0]
    if jenis == "sebelah" and abs(q[a] - q[b]) == 1:
        return [jenis, min(a, b), max(a, b), 0]
    return ["lebih_depan", depan, belakang, 0]


def _sampler_baris(rng, kelas: int) -> Dict:
    n = _BANYAK_ANAK[kelas]
    urut = rng.sample(range(n), n)
    q = [0] * n
    for posisi, anak in enumerate(urut):
        q[anak] = posisi
    calon = list(itertools.permutations(range(n)))
    petunjuk: List[List[int]] = []
    for _ in range(_MAKS_COBA_PETUNJUK):
        if len(calon) == 1:
            break
        baru = _petunjuk_acak(rng, q, n, _PETUNJUK_BARIS[kelas])
        if baru in petunjuk:
            continue
        petunjuk.append(baru)
        calon = [x for x in calon if _benar_posisi(x, baru, n)]
        if len(petunjuk) > _MAKS_PETUNJUK_BARIS[n]:
            raise C.ParameterTidakSah("petunjuk terlalu banyak")
    if len(calon) != 1:
        raise C.ParameterTidakSah("petunjuk tidak pas")
    petunjuk = _buang_mubazir(petunjuk, n)
    if len(petunjuk) < _MIN_PETUNJUK_BARIS or len(petunjuk) > _MAKS_PETUNJUK_AKHIR[n]:
        raise C.ParameterTidakSah("jumlah petunjuk di luar rentang")
    return _tambah_tanya(rng, kelas, n, urut, q, petunjuk)


def _banyak_cocok(petunjuk: Sequence[Sequence[int]], n: int) -> int:
    """Banyak urutan yang memenuhi semua petunjuk (berhenti setelah dua, cukup untuk menilai ketunggalan)."""
    ada = 0
    for u in itertools.permutations(range(n)):
        q = [0] * n
        for posisi, anak in enumerate(u):
            q[anak] = posisi
        if all(_benar_posisi(q, k, n) for k in petunjuk):
            ada += 1
            if ada > 1:
                break
    return ada


def _buang_mubazir(petunjuk: List[List[int]], n: int) -> List[List[int]]:
    """Reduksi greedy: buang petunjuk (yang terlemah dulu) bila jawaban tetap tunggal tanpa petunjuk itu."""
    sisa = list(petunjuk)
    for k in sorted(petunjuk, key=lambda x: _KEKUATAN_PETUNJUK[x[0]]):
        tanpa = [x for x in sisa if x is not k]
        if _banyak_cocok(tanpa, n) == 1:
            sisa = tanpa
    return sisa


def _tambah_tanya(rng, kelas: int, n: int, urut: Sequence[int], q: Sequence[int], petunjuk: List[List[int]]) -> Dict:
    jenis = rng.choice(_TANYA_BARIS[kelas])
    posisi_disebut = {k[1] for k in petunjuk if k[0] == "posisi"}
    if jenis == "siapa":
        t = rng.randrange(n)
        if urut[t] in posisi_disebut:
            raise C.ParameterTidakSah("posisi yang ditanya sudah disebut langsung")
        tanya = ["siapa", t, 0]
    elif jenis == "urutan":
        a = rng.randrange(n)
        if a in posisi_disebut:
            raise C.ParameterTidakSah("posisi yang ditanya sudah disebut langsung")
        tanya = ["urutan", a, 0]
    else:
        a, b = rng.sample(range(n), 2)
        if abs(q[a] - q[b]) < 3:
            raise C.ParameterTidakSah("terlalu sedikit anak di antara")
        tanya = ["antara", a, b]
    return {"kelas": kelas, "nama": D.nama_berbeda(rng, n), "urut": list(urut), "petunjuk": petunjuk, "tanya": tanya}


def _kata_posisi(k: int, n: int) -> str:
    return "paling depan" if k == 0 else "paling belakang" if k == n - 1 else f"di urutan ke-{k + 1} dari depan"


def _kalimat_baris(nama: Sequence[str], k: Sequence[int], n: int) -> str:
    jenis, a, b, c = k
    if jenis == "tepat_depan":
        return f"{nama[a]} tepat di depan {nama[b]}."
    if jenis == "lebih_depan":
        return f"{nama[a]} berada di depan {nama[b]}, tetapi belum tentu tepat di depannya."
    if jenis == "posisi":
        return f"{nama[a]} berada {_kata_posisi(b, n)}."
    if jenis == "bukan_ujung":
        return f"{nama[a]} tidak berada paling depan dan tidak paling belakang."
    if jenis == "sebelah":
        return f"{nama[a]} bersebelahan dengan {nama[b]}."
    if jenis == "antara":
        return f"{nama[a]} berdiri di antara {nama[b]} dan {nama[c]}, tetapi belum tentu tepat di tengahnya."
    return f"Tepat {c} anak berdiri di antara {nama[a]} dan {nama[b]}."


def _jawaban_baris(p: Mapping, urut: Sequence[int]) -> str:
    jenis, x, y = p["tanya"]
    if jenis == "siapa":
        return C.NAMA_ANAK[p["nama"][urut[x]]]
    if jenis == "urutan":
        return str(list(urut).index(x) + 1)
    return str(abs(list(urut).index(x) - list(urut).index(y)) - 1)


def _verifikator_baris(p: Mapping) -> str:
    n = len(p["nama"])
    cocok = [u for u in itertools.permutations(range(n)) if all(_benar_urutan(u, k) for k in p["petunjuk"])]
    return _jawaban_baris(p, _tunggal(cocok))


def _pertanyaan_baris(p: Mapping, nama: Sequence[str]) -> str:
    jenis, x, y = p["tanya"]
    n = len(nama)
    if jenis == "siapa":
        return f"Siapa yang berada {_kata_posisi(x, n)}?"
    if jenis == "urutan":
        return f"{nama[x]} berada di urutan ke berapa dari depan?"
    return f"Berapa anak yang berdiri di antara {nama[x]} dan {nama[y]}?"


def _pengecoh_baris(p: Mapping, nama: Sequence[str], urut: Sequence[int], kunci: str) -> Tuple[C.Pengecoh, ...]:
    jenis, x, y = p["tanya"]
    n = len(nama)
    if jenis == "siapa":
        kandidat = [C.Pengecoh(nama[urut[n - 1 - x]], "membaca barisan dari belakang")]
        kandidat += [C.Pengecoh(nama[urut[i]], "salah menempatkan salah satu anak") for i in range(n)]
        return D.ambil_pengecoh(kunci, kandidat)
    nilai = int(kunci)
    if jenis == "urutan":
        ekstra = [(n + 1 - nilai, "menghitung dari belakang"), (nilai + 1, "salah hitung satu"), (nilai - 1, "salah hitung satu"),
                  (nilai + 2, "salah hitung dua"), (nilai - 2, "salah hitung dua")]
        rentang = range(1, n + 1)   # nomor urut hanya 1 sampai banyak anak
    else:
        ekstra = [(nilai + 1, "ikut menghitung salah satu anak"), (nilai + 2, "ikut menghitung kedua anak"),
                  (nilai - 1, "mengurangi satu anak berlebih"), (nilai + 3, "salah hitung tiga"), (nilai - 2, "salah hitung dua")]
        rentang = range(0, n - 1)   # di antara dua anak paling banyak n - 2
    sah = [(v, k) for v, k in ekstra if v in rentang]
    sah += [(v, "salah hitung") for v in rentang]   # cadangan agar selalu ada empat pengecoh yang masuk akal
    return _pengecoh_angka(nilai, sah)


def _bangun_baris(p: Mapping) -> C.SoalLomba:
    nama = [C.NAMA_ANAK[i] for i in p["nama"]]
    n, urut = len(nama), p["urut"]
    kunci = _jawaban_baris(p, urut)
    teks = (f"{_KATA_JUMLAH[n]} anak, yaitu {', '.join(sorted(nama))}, berbaris satu-satu dari depan ke belakang. "
            + " ".join(_kalimat_baris(nama, k, n) for k in p["petunjuk"]) + " " + _pertanyaan_baris(p, nama))
    if len(teks) > _MAKS_TEKS_AMAN:
        raise C.ParameterTidakSah("teks terlalu panjang")
    langkah = [f"Gambar {n} kotak berjajar dari depan ke belakang, lalu isi memakai petunjuk yang paling pasti dulu.",
               "Urutan yang memenuhi semua petunjuk: " + ", ".join(nama[i] for i in urut) + ".",
               f"Jadi jawabannya {kunci}."]
    return D.soal("urutan_baris", p, "nonrutin", C.JENIS_PG, TINGKAT_BARIS[p["kelas"]], teks, kunci,
                  _pengecoh_baris(p, nama, urut, kunci), langkah)


# --- antrean: banyak anak dalam antrean, dengan angka besar dan antrean yang berubah (PG, nonrutin) --------------------

_RENTANG_ANTREAN = {3: (6, 30), 4: (10, 50), 5: (15, 80), 6: (20, 120)}
_PERUBAHAN_MAKS = {3: 9, 4: 15, 5: 25, 6: 40}
_MODEL_ANTREAN = {3: ("depan_belakang", "di_depan_di_belakang", "antara_depan", "antara_total", "gabung"),
                  4: ("depan_belakang", "di_depan_di_belakang", "antara_depan", "antara_total", "gabung", "keluar_masuk", "sisip"),
                  5: ("depan_belakang", "antara_total", "gabung", "keluar_masuk", "sisip", "dua_orang"),
                  6: ("antara_total", "gabung", "keluar_masuk", "sisip", "dua_orang", "antara_depan")}
TINGKAT_ANTREAN = {3: 2, 4: 2, 5: 3, 6: 3}


def _sampler_antrean(rng, kelas: int) -> Dict:
    rendah, tinggi = _RENTANG_ANTREAN[kelas]
    model, ubah = rng.choice(_MODEL_ANTREAN[kelas]), _PERUBAHAN_MAKS[kelas]
    p = {"kelas": kelas, "model": model, "nama": D.nama_berbeda(rng, 2), "a": rng.randint(rendah, tinggi),
         "b": rng.randint(rendah, tinggi)}
    if model in ("antara_depan", "sisip"):
        p["a"], p["b"] = sorted((p["a"], p["b"]))
        if p["b"] - p["a"] < 3:
            raise C.ParameterTidakSah("tidak ada anak di antara")
    if model == "antara_total":
        p["n"] = p["a"] + p["b"] + rng.randint(2, ubah)
    elif model == "gabung":
        p.update(n1=rng.randint(rendah, tinggi), n2=rng.randint(rendah, tinggi), arah=rng.choice(("depan", "belakang")))
        p["a"] = rng.randint(2, min(p["n1"] if p["arah"] == "belakang" else p["n2"], tinggi))
    elif model == "keluar_masuk":
        p.update(n=p["a"] + rng.randint(rendah, tinggi), k=rng.randint(2, min(ubah, p["a"] - 1)), m=rng.randint(2, ubah))
    elif model == "sisip":
        p["k"] = rng.randint(2, ubah)
    elif model == "dua_orang":
        p["m"] = rng.randint(2, ubah)
    return p


def _antara(barisan: Sequence[int], x: int, y: int) -> int:
    kiri, kanan = sorted((barisan.index(x), barisan.index(y)))
    return len(barisan[kiri + 1:kanan])


def _verifikator_antrean(p: Mapping) -> str:
    """Simulasi barisan nyata: tiap anak bernomor 0, 1, 2, ... dari depan; jawaban dibaca dari barisan yang dibangun."""
    a, b, model = p["a"], p["b"], p["model"]
    batas = 2 * (a + b) + 3
    if model == "depan_belakang":
        return str(_tunggal([n for n in range(a, batas) if list(reversed(range(n))).index(a - 1) + 1 == b]))
    if model == "di_depan_di_belakang":
        return str(_tunggal([n for n in range(a + 1, batas) if len(list(range(n))[:a]) == a and len(list(range(n))[a + 1:]) == b]))
    if model == "antara_depan":
        return str(_antara(list(range(b)), a - 1, b - 1))
    if model == "antara_total":
        barisan = list(range(p["n"]))
        return str(_antara(barisan, a - 1, list(reversed(barisan))[b - 1]))
    if model == "gabung":
        pertama, kedua = list(range(p["n1"])), list(range(1000, 1000 + p["n2"]))
        gabungan = pertama + kedua
        if p["arah"] == "depan":
            return str(gabungan.index(kedua[a - 1]) + 1)
        return str(list(reversed(gabungan)).index(list(reversed(pertama))[a - 1]) + 1)
    if model == "keluar_masuk":
        barisan = list(range(p["n"]))
        anak = barisan[a - 1]
        barisan = barisan[p["k"]:] + list(range(1000, 1000 + p["m"]))
        return str(list(reversed(barisan)).index(anak) + 1)
    if model == "sisip":
        barisan = list(range(b))
        x, y = barisan[a - 1], barisan[b - 1]
        masuk = list(range(1000, 1000 + p["k"]))
        barisan = barisan[:a] + masuk + barisan[a:]
        return str(_antara(barisan, x, y))
    return _verifikator_dua_orang(p)


def _verifikator_dua_orang(p: Mapping) -> str:
    """Coba KEDUA susunan (anak pertama di depan atau di belakang anak kedua), lalu saring sesuai syarat di soal."""
    a, b = p["a"], p["b"]
    cocok = [n for n in range(max(a, b), 2 * (a + b) + 3 + p["m"]) if _antara(list(range(n)), a - 1, n - b) == p["m"]]
    pertama_di_depan = [n for n in cocok if a - 1 < n - b]   # posisi kecil = lebih depan
    return str(_tunggal(pertama_di_depan))


def _teks_antrean(p: Mapping, nama: Sequence[str]) -> str:
    a, b, model = p["a"], p["b"], p["model"]
    n0, n1 = nama
    if model == "depan_belakang":
        return (f"{n0} berdiri dalam antrean membeli es. {n0} berada di urutan ke-{a} dari depan dan di urutan ke-{b} "
                f"dari belakang. Berapa banyak anak dalam antrean itu?")
    if model == "di_depan_di_belakang":
        return (f"Dalam satu antrean, di depan {n0} ada {a} anak dan di belakang {n0} ada {b} anak. "
                f"Berapa banyak anak dalam antrean itu?")
    if model == "antara_depan":
        return (f"Dalam satu antrean, {n0} berada di urutan ke-{a} dari depan dan {n1} berada di urutan ke-{b} dari depan. "
                f"Berapa banyak anak yang berdiri di antara {n0} dan {n1}?")
    if model == "antara_total":
        return (f"Ada {p['n']} anak berbaris dalam satu antrean. {n0} berada di urutan ke-{a} dari depan dan {n1} di urutan "
                f"ke-{b} dari belakang. Berapa banyak anak yang berdiri di antara {n0} dan {n1}?")
    if model == "gabung":
        satu = f"Antrean pertama ada {p['n1']} anak dan antrean kedua ada {p['n2']} anak. "
        sisi, antrean, tanya = (("depan", "kedua", "depan") if p["arah"] == "depan" else ("belakang", "pertama", "belakang"))
        return (satu + f"{n0} berada di urutan ke-{a} dari {sisi} pada antrean {antrean}. Antrean kedua lalu berdiri tepat di "
                f"belakang antrean pertama. Sekarang {n0} berada di urutan ke berapa dari {tanya}?")
    if model == "keluar_masuk":
        return (f"Dalam satu antrean ada {p['n']} anak. {n0} berada di urutan ke-{a} dari depan. Kemudian {p['k']} anak yang "
                f"berdiri paling depan meninggalkan antrean, dan {p['m']} anak baru berdiri di belakang antrean. "
                f"Sekarang {n0} berada di urutan ke berapa dari belakang?")
    if model == "sisip":
        return (f"Dalam satu antrean, {n0} berada di urutan ke-{a} dari depan dan {n1} di urutan ke-{b} dari depan. "
                f"Lalu {p['k']} anak baru menyela dan berdiri di antara {n0} dan {n1}. Sekarang ada berapa anak yang "
                f"berdiri di antara {n0} dan {n1}?")
    return (f"Dalam satu antrean, {n0} berdiri lebih depan daripada {n1}. {n0} berada di urutan ke-{a} dari depan dan "
            f"{n1} di urutan ke-{b} dari belakang. Di antara {n0} dan {n1} ada {p['m']} anak. "
            f"Berapa banyak anak dalam antrean itu?")


def _hitung_antrean(p: Mapping) -> Tuple[int, List[str], List[Tuple[int, str]]]:
    """(kunci, langkah, pengecoh khas) menurut rumus tiap bentuk (hanya dipakai pembangun)."""
    a, b, model = p["a"], p["b"], p["model"]
    n0 = C.NAMA_ANAK[p["nama"][0]]
    if model == "depan_belakang":
        x = a + b - 1
        return x, [f"Di depan {n0} ada {a - 1} anak dan di belakangnya ada {b - 1} anak.",
                   f"Jumlahkan dengan {n0} sendiri: {a - 1} + {b - 1} + 1 = {x}."], [
            (a + b, "tidak mengurangi anak yang dihitung dua kali"), (a + b - 2, "mengurangi dua kali, padahal hanya satu anak terhitung ganda"),
            (max(a, b), "hanya memakai urutan yang lebih besar")]
    if model == "di_depan_di_belakang":
        x = a + b + 1
        return x, [f"Anak di depan {n0} ada {a}, anak di belakangnya ada {b}.", f"{n0} sendiri juga dihitung: {a} + {b} + 1 = {x}."], [
            (a + b, "lupa menghitung anak itu sendiri"), (a + b + 2, "menghitung anak itu dua kali"), (abs(a - b), "mengurangkan, bukan menjumlah")]
    if model == "antara_depan":
        x = b - a - 1
        return x, [f"Urutan keduanya berselisih {b} − {a} = {b - a}.", f"Anak di antara keduanya tidak termasuk mereka: {b - a} − 1 = {x}."], [
            (b - a, "lupa mengurangi satu anak"), (b - a + 1, "ikut menghitung salah satu anak"), (b - a - 2, "mengurangi dua anak sekaligus")]
    if model == "antara_total":
        n = p["n"]
        x = n - a - b
        return x, [f"Anak dari depan sampai anak pertama ada {a}; anak dari belakang sampai anak kedua ada {b}.",
                   f"Anak di antara keduanya: {n} − {a} − {b} = {x}."], [
            (n - a - b + 1, "ikut menghitung salah satu anak"), (n - a - b - 1, "mengurangi satu anak berlebih"), (n - a, "belum mengurangi anak dari belakang")]
    if model == "gabung":
        n1, n2 = p["n1"], p["n2"]
        if p["arah"] == "depan":
            x = n1 + a
            return x, [f"Seluruh {n1} anak antrean pertama kini berdiri di depan {n0}.", f"Urutan {n0} dari depan: {n1} + {a} = {x}."], [
                (a, "tidak menambah anak antrean pertama"), (n1 + a + 1, "menghitung satu anak terlalu banyak"), (n1 + n2 + a, "menambah seluruh antrean kedua")]
        x = n2 + a
        return x, [f"Seluruh {n2} anak antrean kedua kini berdiri di belakang {n0}.", f"Urutan {n0} dari belakang: {n2} + {a} = {x}."], [
            (a, "tidak menambah anak antrean kedua"), (n2 + a + 1, "menghitung satu anak terlalu banyak"), (n1 + n2 + a, "menambah seluruh antrean pertama")]
    if model == "keluar_masuk":
        n, k, m = p["n"], p["k"], p["m"]
        x = n - a + 1 + m
        return x, [f"Yang pergi berdiri di depan {n0}, jadi urutan {n0} dari belakang tidak berubah: {n} − {a} + 1 = {n - a + 1}.",
                   f"{m} anak baru berdiri di belakangnya: {n - a + 1} + {m} = {x}."], [
            (n - a + m, "lupa menghitung anak itu sendiri"), (n - a + 1, "lupa anak yang baru bergabung"),
            (n - a + 1 + m - k, "ikut mengurangi anak yang pergi dari depan"), (a - k + m, "menghitung dari depan, bukan dari belakang")]
    if model == "sisip":
        k = p["k"]
        x = b - a - 1 + k
        return x, [f"Sebelum disela, anak di antara keduanya ada {b} − {a} − 1 = {b - a - 1}.", f"Ditambah {k} anak yang menyela: {b - a - 1} + {k} = {x}."], [
            (b - a - 1, "lupa menambah anak yang menyela"), (b - a + k, "lupa mengurangi dua anak di ujung"), (k, "hanya menghitung anak yang menyela")]
    m, n1 = p["m"], C.NAMA_ANAK[p["nama"][1]]
    x = a + b + m
    return x, [f"{n0} lebih depan daripada {n1}. Anak dari depan sampai {n0} ada {a}, "
               f"dari belakang sampai {n1} ada {b}.",
               f"Ditambah {m} anak di antara mereka: {a} + {b} + {m} = {x}."], [
        (a + b, "lupa menghitung anak di antara keduanya"), (a + b + m + 2, "menghitung kedua anak itu dua kali"), (a + b + m - 1, "mengurangi satu anak berlebih")]


def _bangun_antrean(p: Mapping) -> C.SoalLomba:
    nama = [C.NAMA_ANAK[i] for i in p["nama"]]
    x, langkah, salah = _hitung_antrean(p)
    ekstra = salah + [(x + 1, "salah hitung satu"), (x - 1, "salah hitung satu"), (x + 2, "salah hitung dua"),
                      (x - 2, "salah hitung dua"), (x + 10, "salah pada puluhan")]
    return D.soal("antrean", p, "nonrutin", C.JENIS_PG, TINGKAT_ANTREAN[p["kelas"]], _teks_antrean(p, nama), str(x),
                  _pengecoh_angka(x, ekstra), langkah)


# --- teka_kisi: kisi n x n berjumlah sama tiap baris dan kolom, cari bilangan di kotak "?" (isian, nonrutin) -----------

_KISI = {3: (3, 3, 9, 4, 0.5), 4: (4, 3, 8, 5, 0.5), 5: (4, 4, 9, 6, 0.3), 6: (5, 4, 9, 8, 0.3)}   # n, permutasi, bobot maks, kosong, peluang tampil
_BATAS_JUMLAH = {3: 30, 4: 30, 5: 40, 6: 40}   # "tidak lebih dari" bila jumlah tidak diberitahu
_MAKS_LANGKAH_KISI = 6
TINGKAT_KISI = {3: 3, 4: 3, 5: 3, 6: 3}
_KATA_UKURAN = {3: "tiga", 4: "empat", 5: "lima"}
_TEPI_KISI = 12


def _garis_kisi(n: int) -> List[Tuple[int, ...]]:
    baris = [tuple(r * n + c for c in range(n)) for r in range(n)]
    return baris + [tuple(r * n + c for r in range(n)) for c in range(n)]


def _sampler_kisi(rng, kelas: int) -> Dict:
    n, banyak_perm, bobot_maks, banyak_kosong, peluang = _KISI[kelas]
    kisi = [0] * (n * n)
    jumlah = 0
    for _ in range(banyak_perm):
        bobot = rng.randint(1, bobot_maks)
        jumlah += bobot
        for r, c in enumerate(rng.sample(range(n), n)):
            kisi[r * n + c] += bobot
    kosong = sorted(rng.sample(range(n * n), banyak_kosong))
    p = {"kelas": kelas, "n": n, "kisi": kisi, "jumlah": jumlah, "tampil": rng.random() < peluang, "kosong": kosong,
         "tanya": rng.choice(kosong), "batas": _BATAS_JUMLAH[kelas]}
    _deduksi_kisi(p)   # hanya kisi yang bisa diselesaikan dengan "satu kotak kosong tersisa di satu baris/kolom"
    return p


def _nama_garis(nomor: int, n: int) -> str:
    return f"baris {nomor + 1}" if nomor < n else f"kolom {nomor - n + 1}"


def _letak(nomor: int, sel: int, n: int) -> str:
    return f"kotak di kolom {sel % n + 1}" if nomor < n else f"kotak di baris {sel // n + 1}"


def _deduksi_kisi(p: Mapping) -> Tuple[int, List[str]]:
    """Isi kotak kosong satu per satu lewat garis yang tinggal satu kotak kosong; (nilai kotak "?", langkah yang perlu)."""
    n, jumlah = p["n"], p["jumlah"]
    garis = _garis_kisi(n)
    isi = {i: v for i, v in enumerate(p["kisi"]) if i not in p["kosong"]}
    if p["tampil"]:
        awal = f"Jumlah setiap baris dan setiap kolom adalah {jumlah}."
    else:
        penuh = [g for g in range(len(garis)) if all(i in isi for i in garis[g])]
        if not penuh:
            raise C.ParameterTidakSah("jumlah tidak bisa dibaca dari garis yang lengkap")
        awal = (f"{_nama_garis(penuh[0], n).capitalize()} sudah lengkap: " + " + ".join(str(isi[i]) for i in garis[penuh[0]])
                + f" = {jumlah}. Jumlah setiap baris dan kolom {jumlah}.")
    rekam = []
    while p["tanya"] not in isi:
        nomor = next((g for g in range(len(garis)) if sum(1 for i in garis[g] if i not in isi) == 1), None)
        if nomor is None:
            raise C.ParameterTidakSah("kisi tidak bisa diselesaikan langkah demi langkah")
        sel = next(i for i in garis[nomor] if i not in isi)
        tahu = [i for i in garis[nomor] if i != sel]
        isi[sel] = jumlah - sum(isi[i] for i in tahu)
        rekam.append((sel, nomor, tahu, [isi[i] for i in tahu]))
    turunan = {sel for sel, _, _, _ in rekam}
    perlu = {p["tanya"]}
    for sel, _, tahu, _ in reversed(rekam):
        if sel in perlu:
            perlu |= {i for i in tahu if i in turunan}
    langkah = [awal] + [f"Pada {_nama_garis(nomor, n)}, hanya {_letak(nomor, sel, n)} yang masih kosong: {jumlah} − "
                        + " − ".join(str(v) for v in nilai) + f" = {isi[sel]}." for sel, nomor, _, nilai in rekam if sel in perlu]
    if len(langkah) > _MAKS_LANGKAH_KISI:
        raise C.ParameterTidakSah("langkah terlalu panjang")
    return isi[p["tanya"]], langkah


def _cari_kisi(sel: List[Optional[int]], garis: Sequence[Sequence[int]], jumlah: int) -> Iterator[List[Optional[int]]]:
    """Semua isian kotak kosong (nilai 0..jumlah) yang membuat tiap garis berjumlah sama; garis paling sempit dulu."""
    paling_sempit = None
    for g in garis:
        kosong = [i for i in g if sel[i] is None]
        total = sum(sel[i] for i in g if sel[i] is not None)
        if total > jumlah or (not kosong and total != jumlah):
            return
        if kosong and (paling_sempit is None or len(kosong) < len(paling_sempit[0])):
            paling_sempit = (kosong, total)
    if paling_sempit is None:
        yield sel
        return
    kosong, total = paling_sempit
    for nilai in ([jumlah - total] if len(kosong) == 1 else range(jumlah - total + 1)):
        baru = list(sel)
        baru[kosong[0]] = nilai
        yield from _cari_kisi(baru, garis, jumlah)


def _verifikator_kisi(p: Mapping) -> str:
    """Pencarian menyeluruh: semua jumlah (atau jumlah yang diberi) dan semua isi kotak kosong; nilai "?" harus tunggal."""
    garis = _garis_kisi(p["n"])
    awal = [None if i in p["kosong"] else v for i, v in enumerate(p["kisi"])]
    calon = [p["jumlah"]] if p["tampil"] else range(p["batas"] + 1)
    nilai = {s[p["tanya"]] for j in calon for s in _cari_kisi(awal, garis, j)}
    return str(_tunggal(sorted(nilai)))


def _svg_kisi_n(p: Mapping) -> str:
    n = p["n"]
    sisi = 56 if n <= 4 else 46
    isi = []
    for sel, nilai in enumerate(p["kisi"]):
        x, y = _TEPI_KISI + sel % n * sisi, _TEPI_KISI + sel // n * sisi
        tanya, kosong = sel == p["tanya"], sel in p["kosong"]
        kotak = G.kotak(x, y, sisi, sisi, isi=T.GEO_LOMBA_KUNING if tanya else T.GEO_LOMBA_LATAR)
        isi.append(V.tandai(kotak, sel=f"{sel // n},{sel % n}"))
        if tanya:
            isi.append(V.tandai(G.teks(x + sisi / 2, y + sisi / 2, "?", ukuran=30, tebal=True), tanya="1"))
        elif not kosong:
            isi.append(V.tandai(G.teks(x + sisi / 2, y + sisi / 2, nilai, ukuran=26 if n <= 4 else 22, tebal=True), nilai=nilai))
    ukuran = n * sisi + 2 * _TEPI_KISI
    kata = _KATA_UKURAN[n]
    return G.bungkus("".join(isi), ukuran, ukuran, f"Kisi {kata} kali {kata} berisi bilangan, kotak kosong, dan satu kotak bertanda tanya")


def _bangun_kisi(p: Mapping) -> C.SoalLomba:
    kunci, langkah = _deduksi_kisi(p)
    sama = (f"Jumlah bilangan pada setiap baris dan pada setiap kolom sama, yaitu {p['jumlah']}." if p["tampil"] else
            f"Jumlah bilangan pada setiap baris dan pada setiap kolom sama, dan tidak lebih dari {p['batas']}.")
    teks = (f"Setiap kotak pada kisi di bawah berisi sebuah bilangan (0, 1, 2, dan seterusnya). {sama} "
            f"Berapakah bilangan yang seharusnya ada di kotak bertanda tanya?")
    return D.soal("teka_kisi", p, "nonrutin", C.JENIS_ISIAN, TINGKAT_KISI[p["kelas"]], teks, str(kunci), (), langkah,
                  svg=_svg_kisi_n(p))


KELUARGA = (
    D.Keluarga("urutan_baris", "nonrutin", C.JENIS_PG, TINGKAT_BARIS, KELAS_ATAS, _sampler_baris, _bangun_baris, _verifikator_baris),
    D.Keluarga("antrean", "nonrutin", C.JENIS_PG, TINGKAT_ANTREAN, KELAS_ATAS, _sampler_antrean, _bangun_antrean, _verifikator_antrean),
    D.Keluarga("teka_kisi", "nonrutin", C.JENIS_ISIAN, TINGKAT_KISI, KELAS_ATAS, _sampler_kisi, _bangun_kisi, _verifikator_kisi),
)
