"""Template SASMO Data & Peluang (id `sasmo_p<kelas>_<nama>`): diagram batang bercerita dan dadu.

Verifikator menghitung ulang dengan enumerasi (semua hasil dadu, nilai batang satu per satu), bukan rumus `bangun`.
Diagram batang memakai garis kisi yang sama jaraknya; angka hanya pada sumbu, aria-label tanpa angka.
"""
from __future__ import annotations

import itertools
from fractions import Fraction
from typing import Dict, List, Mapping

import contest_core as C
import contest_sasmo_dasar as D
import contest_svg_common as G
import design_tokens as T

_TINGKAT_DIAGRAM_BATANG = {2: 1, 3: 1, 4: 1, 5: 1, 6: 1}   # relatif terhadap kelas (Latihan butuh tiap tingkat)
_TINGKAT_DADU = {2: 2, 3: 2, 4: 2, 5: 2, 6: 2}   # relatif terhadap kelas (Latihan butuh tiap tingkat)
TOPIK = "statistika"
BENDA = ("apel", "jeruk", "mangga", "pisang", "salak")
BATANG_LEBAR, BATANG_TINGGI = 360, 250
BATANG_KIRI, BATANG_ATAS, BATANG_BAWAH = 50, 20, 210
LANGKAH_SKALA = {2: (1,), 3: (1, 2), 4: (2, 5), 5: (5, 10), 6: (10, 20)}
BANYAK_KISI = 8


# --- diagram_batang: baca diagram lalu hitung (isian) ---------------------------------------
# P2: jumlah / selisih, skala 1. P3: jumlah semua / selisih. P4: selisih terbesar-terkecil, skala 2 atau 5. P5: total harga (nilai × harga).
# P6: rata-rata (dibuat bulat) atau batang yang hilang dari total.

def _sampler_diagram_batang(rng, kelas: int) -> Dict:
    banyak = 4 if kelas <= 4 else 5
    skala = rng.choice(LANGKAH_SKALA[kelas])
    nilai = [skala * rng.randint(1, BANYAK_KISI) for _ in range(banyak)]
    tanya = {2: rng.choice(("jumlah", "selisih")), 3: rng.choice(("jumlah", "selisih")), 4: rng.choice(("selisih_ekstrem", "jumlah")),
             5: rng.choice(("kantong", "selisih_ekstrem")), 6: rng.choice(("rata", "hilang"))}[kelas]
    p = {"kelas": kelas, "nilai": nilai, "skala": skala, "tanya": tanya, "nama": rng.randrange(len(C.NAMA_ANAK)),
         "a": rng.randrange(banyak), "b": rng.randrange(banyak)}
    if tanya == "selisih" and nilai[p["a"]] == nilai[p["b"]]:
        raise C.ParameterTidakSah("dua batang sama")
    if tanya == "kantong":
        p["isi"] = rng.choice((3, 4, 6, 7, 8))
        if sum(nilai) % p["isi"] == 0:
            raise C.ParameterTidakSah("kantong pas, sisa tidak teruji")
    if tanya == "rata" and sum(nilai) % banyak:
        raise C.ParameterTidakSah("rata-rata tidak bulat")
    if tanya in ("selisih_ekstrem",) and len(set(nilai)) < 2:
        raise C.ParameterTidakSah("semua batang sama")
    return p


def _svg_batang(p: Mapping, sembunyi: int = -1) -> str:
    nilai, skala = p["nilai"], p["skala"]
    tinggi_kisi = (BATANG_BAWAH - BATANG_ATAS) / BANYAK_KISI
    bagian = []
    for i in range(BANYAK_KISI + 1):
        y = BATANG_BAWAH - i * tinggi_kisi
        bagian.append(G.garis(BATANG_KIRI, y, BATANG_LEBAR - 10, y, tebal=T.GEO_GARIS_TIPIS))
        bagian.append(G.teks(BATANG_KIRI - 8, y, i * skala, ukuran=12, jangkar="end"))
    lebar_kolom = (BATANG_LEBAR - 10 - BATANG_KIRI) / len(nilai)
    for i, v in enumerate(nilai):
        x = BATANG_KIRI + i * lebar_kolom + lebar_kolom * 0.2
        if i != sembunyi:
            h = v / skala * tinggi_kisi
            bagian.append(G.kotak(x, BATANG_BAWAH - h, lebar_kolom * 0.6, h, isi=T.GEO_LOMBA_KREM))
        bagian.append(G.teks(x + lebar_kolom * 0.3, BATANG_BAWAH + 18, BENDA[i].capitalize(), ukuran=12))
    return G.bungkus("".join(bagian), BATANG_LEBAR, BATANG_TINGGI, "Diagram batang banyak buah yang terjual")


def _bangun_diagram_batang(p: Mapping) -> C.SoalLomba:
    nilai, tanya = p["nilai"], p["tanya"]
    awal = (f"Diagram batang menunjukkan banyak buah yang terjual di toko {D.nama_anak(p)} hari ini. "
            f"Setiap garis mendatar naik {p['skala']}.")
    sembunyi = -1
    langkah = ["Baca tinggi tiap batang dari angka di sumbu kiri: " +
               ", ".join(f"{BENDA[i]} {v}" for i, v in enumerate(nilai)) + "."]
    if tanya == "jumlah":
        kunci = sum(nilai)
        teks = f"{awal} Berapa banyak semua buah yang terjual?"
        langkah.append(f"Jumlahkan: {' + '.join(map(str, nilai))} = {kunci}.")
    elif tanya == "selisih":
        a, b = p["a"], p["b"]
        kunci = abs(nilai[a] - nilai[b])
        teks = f"{awal} Berapa selisih banyak {BENDA[a]} dan {BENDA[b]} yang terjual?"
        langkah.append(f"Selisih: {max(nilai[a], nilai[b])} - {min(nilai[a], nilai[b])} = {kunci}.")
    elif tanya == "selisih_ekstrem":
        kunci = max(nilai) - min(nilai)
        teks = f"{awal} Berapa selisih buah yang paling banyak terjual dan yang paling sedikit terjual?"
        langkah.append(f"Paling banyak {max(nilai)}, paling sedikit {min(nilai)}; selisihnya {kunci}.")
    elif tanya == "kantong":
        isi = p["isi"]
        kunci = -(-sum(nilai) // isi)
        teks = (f"{awal} Semua buah yang terjual dimasukkan ke kantong; setiap kantong memuat paling banyak "
                f"{isi} buah. Paling sedikit berapa kantong yang diperlukan?")
        langkah.append(f"Banyak semua buah: {sum(nilai)}.")
        langkah.append(f"{sum(nilai)} : {isi} = {sum(nilai) // isi} sisa {sum(nilai) % isi}; sisa buah tetap perlu "
                       f"satu kantong lagi, jadi {kunci} kantong.")
    elif tanya == "rata":
        kunci = sum(nilai) // len(nilai)
        teks = f"{awal} Berapa rata-rata banyak buah yang terjual untuk tiap jenis?"
        langkah.append(f"Jumlah {sum(nilai)}, dibagi {len(nilai)} jenis = {kunci}.")
    else:
        sembunyi = p["a"]
        kunci = nilai[sembunyi]
        teks = (f"{awal} Batang {BENDA[sembunyi]} terhapus. Jumlah semua buah yang terjual {sum(nilai)}. "
                f"Berapa {BENDA[sembunyi]} yang terjual?")
        langkah = ["Baca batang yang masih ada: " + ", ".join(
            f"{BENDA[i]} {v}" for i, v in enumerate(nilai) if i != sembunyi) + ".",
                   f"{sum(nilai)} dikurangi jumlah batang lain = {kunci}."]
    langkah.append(f"Jadi jawabannya {kunci}.")
    tingkat = _TINGKAT_DIAGRAM_BATANG[p["kelas"]]
    return D.soal("diagram_batang", p, TOPIK, C.JENIS_ISIAN, tingkat, teks, str(kunci), (), langkah,
                  svg=_svg_batang(p, sembunyi))


def _verifikator_diagram_batang(p: Mapping) -> str:
    nilai, tanya = list(p["nilai"]), p["tanya"]
    total = 0
    for v in nilai:
        total += v
    urut = sorted(nilai)
    hasil = {"jumlah": total, "selisih": abs(nilai[p["a"]] - nilai[p["b"]]), "selisih_ekstrem": urut[-1] - urut[0],
             "rata": total // len(nilai), "hilang": nilai[p["a"]]}
    if tanya == "kantong":
        kantong = 0
        while kantong * p["isi"] < total:
            kantong += 1
        return str(kantong)
    return str(hasil[tanya])


# --- dadu: dua (atau tiga) dadu, banyak cara atau peluang (PG) -------------------------------

_SYARAT_DADU = {2: ("jumlah", "selisih", "lebih", "kurang"), 3: ("jumlah", "lebih", "kurang", "selisih"), 4: ("jumlah", "lebih", "kurang", "selisih", "kali"),
                5: ("jumlah", "lebih", "kurang", "selisih", "kali"), 6: ("jumlah", "lebih", "kurang")}


def _cocok_dadu(syarat: str, h: tuple, batas: int) -> bool:
    if syarat == "jumlah":
        return sum(h) == batas
    if syarat == "lebih":
        return sum(h) > batas
    if syarat == "kurang":
        return sum(h) < batas
    if syarat == "selisih":
        return abs(h[0] - h[1]) == batas
    hasil = 1
    for x in h:
        hasil *= x
    return hasil == batas


def _sampler_dadu(rng, kelas: int) -> Dict:
    banyak = 3 if kelas == 6 else 2
    syarat = rng.choice(_SYARAT_DADU[kelas])
    if syarat == "selisih":
        batas = rng.randint(0, 5)
    elif syarat == "kali":
        batas = rng.choice(sorted({a * b for a in range(1, 7) for b in range(1, 7)}))
    else:
        batas = rng.randint(banyak + 1, 6 * banyak - 1)
    p = {"kelas": kelas, "dadu": banyak, "syarat": syarat, "batas": batas,
         "tanya": "peluang" if kelas >= 5 else "cara"}
    banyak_cocok = len(_hasil_dadu(p))
    if not 1 <= banyak_cocok < 6 ** banyak:
        raise C.ParameterTidakSah("syarat dadu tidak menarik")
    return p


def _hasil_dadu(p: Mapping) -> List[tuple]:
    return [h for h in itertools.product(range(1, 7), repeat=p["dadu"]) if _cocok_dadu(p["syarat"], h, p["batas"])]


def _pecahan(f: Fraction) -> str:
    return f"{f.numerator}/{f.denominator}"


def _bangun_dadu(p: Mapping) -> C.SoalLomba:
    n, batas = p["dadu"], p["batas"]
    cocok = _hasil_dadu(p)
    semua = 6 ** n
    kata = {2: "dua", 3: "tiga"}[n]
    syarat = {"jumlah": f"jumlah mata dadunya {batas}", "lebih": f"jumlah mata dadunya lebih dari {batas}",
              "kurang": f"jumlah mata dadunya kurang dari {batas}",
              "selisih": f"selisih mata kedua dadu {batas}", "kali": f"hasil kali mata kedua dadu {batas}"}[p["syarat"]]
    if p["tanya"] == "cara":
        teks = (f"{kata.capitalize()} dadu berwarna berbeda dilempar bersama. Ada berapa hasil lemparan yang "
                f"{syarat}?")
        kunci = str(len(cocok))
        kandidat = [C.Pengecoh(str(len({tuple(sorted(h)) for h in cocok})), "menganggap 1 lalu 2 sama dengan 2 lalu 1"),
                    C.Pengecoh(str(len(cocok) + 1), "kelebihan satu pasangan"),
                    C.Pengecoh(str(max(len(cocok) - 1, 0)), "kurang satu pasangan"),
                    C.Pengecoh(str(len(cocok) * 2), "menghitung setiap pasangan dua kali"),
                    C.Pengecoh(str(batas - 1), "menghitung banyak cara menulis bilangan sebagai jumlah"),
                    C.Pengecoh(str(len(cocok) + 2), "salah mendaftar pasangan")]
    else:
        f = Fraction(len(cocok), semua)
        if f == 0:
            raise C.ParameterTidakSah("peluang nol")
        teks = f"{kata.capitalize()} dadu dilempar bersama. Berapa peluang {syarat}?"
        kunci = _pecahan(f)
        tanpa_urut = len({tuple(sorted(h)) for h in cocok})
        kandidat = [C.Pengecoh(_pecahan(Fraction(tanpa_urut, semua)), "tidak memperhatikan urutan dadu"),
                    C.Pengecoh(_pecahan(Fraction(len(cocok) + 1, semua)), "kelebihan satu hasil"),
                    C.Pengecoh(_pecahan(Fraction(max(len(cocok) - 1, 1), semua)), "kurang satu hasil"),
                    C.Pengecoh(_pecahan(Fraction(len(cocok), 6 * n)), f"membagi dengan {6 * n}, bukan {semua}"),
                    C.Pengecoh(_pecahan(1 - f) if f != 1 else "0/1", "menghitung peluang kebalikannya"),
                    C.Pengecoh(_pecahan(Fraction(len(cocok) + 2, semua)), "salah mendaftar hasil")]
    pengecoh = D.ambil_pengecoh(kunci, kandidat)
    langkah = [f"Setiap dadu punya 6 mata, jadi ada {semua} hasil berbeda (urutan dadu diperhatikan).",
               f"Daftar hasil yang {syarat} secara teratur, mulai dari dadu pertama bermata 1.",
               f"Ada {len(cocok)} hasil yang cocok."]
    if p["tanya"] == "peluang":
        langkah.append(f"Peluang = {len(cocok)}/{semua} = {kunci}.")
    tingkat = _TINGKAT_DADU[p["kelas"]]
    return D.soal("dadu", p, TOPIK, C.JENIS_PG, tingkat, teks, kunci, pengecoh, langkah)


def _verifikator_dadu(p: Mapping) -> str:
    cocok = 0
    total = 0
    for h in itertools.product(range(1, 7), repeat=p["dadu"]):
        total += 1
        s = sum(h)
        syarat, b = p["syarat"], p["batas"]
        if syarat == "selisih":
            ok = max(h) - min(h) == b
        elif syarat == "kali":
            ok = h[0] * h[1] == b
        else:
            ok = {"jumlah": s == b, "lebih": s > b, "kurang": s < b}[syarat]
        if ok:
            cocok += 1
    if p["tanya"] == "cara":
        return str(cocok)
    return _pecahan(Fraction(cocok, total))


KELUARGA = (
    D.Keluarga("diagram_batang", TOPIK, C.JENIS_ISIAN, _TINGKAT_DIAGRAM_BATANG, (2, 3, 4, 5, 6),
               _sampler_diagram_batang, _bangun_diagram_batang, _verifikator_diagram_batang),
    D.Keluarga("dadu", TOPIK, C.JENIS_PG, _TINGKAT_DADU, (2, 3, 4, 5, 6),
               _sampler_dadu, _bangun_dadu, _verifikator_dadu),
)
