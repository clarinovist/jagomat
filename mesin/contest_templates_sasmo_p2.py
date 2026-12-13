"""Template SASMO khusus kelas 2 (id `sasmo_p2_<nama>`): enam jenis yang khas paper P2 2019–2020.

Persamaan lambang, pola berulang, jarak tiang, urutan berbaris, konversi satuan, dan sarang merpati. Angka kecil,
tanpa pecahan, peluang, atau aljabar. Setiap jenis punya verifikator enumerasi/simulasi independen dari `bangun`.
"""
from __future__ import annotations

import itertools
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import contest_core as C
import contest_sasmo_dasar as D

KELAS_P2 = (2,)


def _tunggal(hasil: Sequence):
    if len(hasil) != 1:
        raise C.ParameterTidakSah(f"jawaban tidak tunggal ({len(hasil)})")
    return hasil[0]


def _pengecoh_angka(kunci: int, kandidat: Sequence[Tuple[int, str]]) -> Tuple[C.Pengecoh, ...]:
    return D.ambil_pengecoh(str(kunci), [C.Pengecoh(str(n), alasan) for n, alasan in kandidat if n >= 0])


# --- persamaan_lambang: buah mewakili bilangan, cari nilai gabungan (PG, aritmetika) ----------

_BUAH = ("apel", "jeruk", "pisang", "mangga", "anggur")
_LAMBANG_MAKS = 20


def _sampler_persamaan_lambang(rng, kelas: int) -> Dict:
    buah = rng.sample(range(len(_BUAH)), 3)
    x, y, z = rng.randint(2, 15), rng.randint(2, 15), rng.randint(1, 12)
    model = rng.choice(("dua", "tiga"))
    # dua: x + x = A, x + y = B, tanya y + y + x. tiga: x + y = A, y + z = B, z + z = C, tanya x + y + z
    if model == "dua":
        persamaan = [[[0, 0], 2 * x], [[0, 1], x + y]]
        tanya = [1, 1, 0]
    else:
        persamaan = [[[0, 1], x + y], [[1, 2], y + z], [[2, 2], 2 * z]]
        tanya = [0, 1, 2]
    return {"kelas": kelas, "buah": buah, "model": model, "persamaan": persamaan, "tanya": tanya}


def _nilai_lambang(p: Mapping) -> List[Tuple[int, ...]]:
    banyak = 1 + max(i for suku, _ in p["persamaan"] for i in suku)
    return [v for v in itertools.product(range(_LAMBANG_MAKS + 1), repeat=banyak)
            if all(sum(v[i] for i in suku) == hasil for suku, hasil in p["persamaan"])]


def _verifikator_persamaan_lambang(p: Mapping) -> str:
    v = _tunggal(_nilai_lambang(p))
    return str(sum(v[i] for i in p["tanya"]))


def _bangun_persamaan_lambang(p: Mapping) -> C.SoalLomba:
    nama = [_BUAH[i] for i in p["buah"]]
    v = _tunggal(_nilai_lambang(p))
    tulis = lambda suku: " + ".join(nama[i] for i in suku)   # noqa: E731
    baris = [f"{tulis(suku)} = {hasil}" for suku, hasil in p["persamaan"]]
    kunci = sum(v[i] for i in p["tanya"])
    teks = ("Setiap buah mewakili sebuah bilangan. " + ". ".join(baris)
            + f". Berapakah {tulis(p['tanya'])}?")
    langkah = []
    if p["model"] == "dua":
        langkah.append(f"{nama[0]} + {nama[0]} = {2 * v[0]}, jadi {nama[0]} = {v[0]}.")
        langkah.append(f"{nama[0]} + {nama[1]} = {v[0] + v[1]}, jadi {nama[1]} = {v[0] + v[1]} − {v[0]} = {v[1]}.")
    else:
        langkah.append(f"{nama[2]} + {nama[2]} = {2 * v[2]}, jadi {nama[2]} = {v[2]}.")
        langkah.append(f"{nama[1]} + {nama[2]} = {v[1] + v[2]}, jadi {nama[1]} = {v[1]}.")
        langkah.append(f"{nama[0]} + {nama[1]} = {v[0] + v[1]}, jadi {nama[0]} = {v[0]}.")
    langkah.append(f"{tulis(p['tanya'])} = " + " + ".join(str(v[i]) for i in p["tanya"]) + f" = {kunci}.")
    hasil_terakhir = p["persamaan"][-1][1]
    kandidat = [(hasil_terakhir, "menjawab hasil persamaan terakhir"),
                (kunci - v[p["tanya"][-1]], "lupa menjumlah satu buah"),
                (kunci + v[p["tanya"][0]], "menjumlah satu buah dua kali"),
                (sum(h for _, h in p["persamaan"]), "menjumlah semua hasil persamaan"),
                (kunci + 1, "salah hitung satu"), (kunci - 1, "salah hitung satu"), (kunci + 2, "salah hitung")]
    pengecoh = _pengecoh_angka(kunci, kandidat)
    return D.soal("persamaan_lambang", p, "aritmetika", C.JENIS_PG, _TINGKAT["persamaan_lambang"], teks,
                  str(kunci), pengecoh, langkah)


# --- pola_berulang: urutan bentuk berulang, bentuk ke-n atau banyak bentuk (PG/isian, nonrutin) -

_BENTUK = ("lingkaran", "segitiga", "persegi", "bintang", "hati", "belah ketupat")


def _sampler_pola_berulang(rng, kelas: int) -> Dict:
    panjang = rng.randint(3, 4)
    pola = [rng.randrange(len(_BENTUK)) for _ in range(panjang)]
    if len(set(pola)) < 2 or pola[0] == pola[-1] and len(set(pola)) == 2:
        raise C.ParameterTidakSah("pola terlalu seragam")
    return {"kelas": kelas, "pola": pola, "n": rng.randint(15, 60)}


def _urutan_bentuk(p: Mapping, banyak: int) -> List[int]:
    hasil = []
    while len(hasil) < banyak:
        hasil.extend(p["pola"])
    return hasil[:banyak]


def _verifikator_pola_berulang(p: Mapping) -> str:
    return _BENTUK[_urutan_bentuk(p, p["n"])[-1]]


def _bangun_pola_berulang(p: Mapping) -> C.SoalLomba:
    pola, n = p["pola"], p["n"]
    tampil = ", ".join(_BENTUK[b] for b in _urutan_bentuk(p, 2 * len(pola)))
    kunci = _BENTUK[pola[(n - 1) % len(pola)]]
    teks = f"Bentuk-bentuk disusun berulang: {tampil}, dan seterusnya. Bentuk apakah yang ke-{n}?"
    sisa = n % len(pola)
    langkah = [f"Pola berulang setiap {len(pola)} bentuk.",
               f"{n} : {len(pola)} = {n // len(pola)} sisa {sisa}.",
               (f"Sisa {sisa}, jadi bentuk ke-{n} sama dengan bentuk ke-{sisa} dalam pola: {kunci}." if sisa
                else f"Tanpa sisa, jadi bentuk ke-{n} sama dengan bentuk terakhir pola: {kunci}.")]
    kandidat = [C.Pengecoh(_BENTUK[pola[n % len(pola)]], "kelebihan satu langkah"),
                C.Pengecoh(_BENTUK[pola[(n - 2) % len(pola)]], "kurang satu langkah"),
                C.Pengecoh(_BENTUK[pola[0]], "menganggap selalu kembali ke bentuk pertama")]
    kandidat += [C.Pengecoh(_BENTUK[b], "menebak bentuk di luar pola") for b in range(len(_BENTUK))]
    pengecoh = D.ambil_pengecoh(kunci, kandidat)
    return D.soal("pola_berulang", p, "nonrutin", C.JENIS_PG, _TINGKAT["pola_berulang"], teks, kunci, pengecoh,
                  langkah)


# --- jarak_tiang: pohon/tiang sepanjang jalan atau keliling taman (isian, soal_cerita) --------

_TIANG_MODEL = ("kedua_ujung", "tanpa_ujung", "melingkar", "panjang")


def _sampler_jarak_tiang(rng, kelas: int) -> Dict:
    jarak, ruas = rng.randint(2, 10), rng.randint(3, 12)
    return {"kelas": kelas, "model": rng.choice(_TIANG_MODEL), "jarak": jarak, "panjang": jarak * ruas,
            "benda": rng.choice(("pohon", "tiang lampu", "bendera"))}


def _titik(panjang: int, jarak: int, model: str) -> List[int]:
    titik = list(range(0, panjang + 1, jarak))
    if model == "tanpa_ujung":
        titik = [t for t in titik if 0 < t < panjang]
    if model == "melingkar":
        titik = [t for t in titik if t < panjang]   # titik 0 dan titik keliling penuh sama
    return titik


def _verifikator_jarak_tiang(p: Mapping) -> str:
    if p["model"] == "panjang":
        banyak = len(_titik(p["panjang"], p["jarak"], "kedua_ujung"))
        cocok = [L for L in range(1, D.BATAS_ISIAN + 1) if L % p["jarak"] == 0
                 and len(_titik(L, p["jarak"], "kedua_ujung")) == banyak]
        return str(_tunggal(cocok))
    return str(len(_titik(p["panjang"], p["jarak"], p["model"])))


def _bangun_jarak_tiang(p: Mapping) -> C.SoalLomba:
    L, d, model, benda = p["panjang"], p["jarak"], p["model"], p["benda"]
    ruas = L // d
    if model == "panjang":
        banyak = ruas + 1
        teks = (f"Di satu sisi jalan ada {banyak} {benda} berjajar lurus dengan jarak {d} meter antara dua yang "
                f"berdekatan. Ada {benda} di kedua ujung jalan. Berapa meter panjang jalan itu?")
        langkah = [f"{banyak} {benda} membuat {banyak} − 1 = {ruas} jarak.", f"Panjang jalan = {ruas} × {d} = {L} meter."]
        return D.soal("jarak_tiang", p, "soal_cerita", C.JENIS_ISIAN, _TINGKAT["jarak_tiang"], teks, str(L), (),
                      langkah)
    if model == "melingkar":
        teks = (f"Keliling sebuah taman {L} meter. Di sepanjang tepinya ditanam {benda} setiap {d} meter. "
                f"Berapa banyak {benda} di tepi taman?")
        kunci = ruas
        langkah = [f"Keliling dibagi menjadi {L} : {d} = {ruas} jarak.",
                   f"Pada lingkaran, banyak {benda} sama dengan banyak jarak: {kunci}."]
    else:
        ujung = "Di kedua ujung jalan juga ada" if model == "kedua_ujung" else "Di kedua ujung jalan tidak ada"
        teks = (f"Panjang sebuah jalan {L} meter. Di satu sisinya dipasang {benda} setiap {d} meter. {ujung} "
                f"{benda}. Berapa banyak {benda}?")
        kunci = ruas + 1 if model == "kedua_ujung" else ruas - 1
        tanda = "+ 1" if model == "kedua_ujung" else "− 1"
        langkah = [f"Ada {L} : {d} = {ruas} jarak.", f"Banyak {benda} = {ruas} {tanda} = {kunci}."]
    return D.soal("jarak_tiang", p, "soal_cerita", C.JENIS_ISIAN, _TINGKAT["jarak_tiang"], teks, str(kunci), (),
                  langkah)


# --- urutan_baris: lima anak berbaris, petunjuk posisi, tanya siapa di posisi tertentu (PG, nonrutin)

_ANAK_BARIS = 5
_POSISI_TANYA = ("paling depan", "kedua dari depan", "di tengah", "kedua dari belakang", "paling belakang")
_MAKS_PETUNJUK = 5


def _benar_petunjuk(urut: Sequence[int], petunjuk: Sequence) -> bool:
    """urut[posisi] = indeks anak (posisi 0 = paling depan)."""
    jenis, a, b = petunjuk
    pos = {anak: i for i, anak in enumerate(urut)}
    if jenis == "tepat_depan":       # a tepat di depan b
        return pos[a] + 1 == pos[b]
    if jenis == "lebih_depan":       # a di depan b (tidak harus berdekatan)
        return pos[a] < pos[b]
    if jenis == "posisi":            # a di posisi b
        return pos[a] == b
    if jenis == "bukan_ujung":
        return 0 < pos[a] < _ANAK_BARIS - 1
    return abs(pos[a] - pos[b]) == 1  # bersebelahan


def _cocok_baris(petunjuk: Sequence) -> List[Tuple[int, ...]]:
    return [u for u in itertools.permutations(range(_ANAK_BARIS)) if all(_benar_petunjuk(u, k) for k in petunjuk)]


def _petunjuk_acak(rng, urut: Sequence[int]) -> List:
    a, b = rng.sample(range(_ANAK_BARIS), 2)
    pos = {anak: i for i, anak in enumerate(urut)}
    jenis = rng.choice(("tepat_depan", "lebih_depan", "posisi", "bukan_ujung", "sebelah"))
    if jenis == "posisi":
        return ["posisi", a, pos[a]]
    if jenis == "bukan_ujung":
        return ["bukan_ujung", a, 0] if 0 < pos[a] < _ANAK_BARIS - 1 else ["posisi", a, pos[a]]
    if jenis in ("tepat_depan", "lebih_depan"):
        depan, belakang = (a, b) if pos[a] < pos[b] else (b, a)
        if jenis == "tepat_depan" and pos[belakang] - pos[depan] != 1:
            return ["lebih_depan", depan, belakang]
        return [jenis, depan, belakang]
    return ["sebelah", a, b] if abs(pos[a] - pos[b]) == 1 else ["lebih_depan", *sorted((a, b), key=pos.get)]


def _sampler_urutan_baris(rng, kelas: int) -> Dict:
    urut = rng.sample(range(_ANAK_BARIS), _ANAK_BARIS)
    petunjuk: List = []
    while len(_cocok_baris(petunjuk)) > 1:
        if len(petunjuk) == _MAKS_PETUNJUK:
            raise C.ParameterTidakSah("petunjuk terlalu banyak")
        baru = _petunjuk_acak(rng, urut)
        if baru not in petunjuk:
            petunjuk.append(baru)
    if any(k[0] == "posisi" for k in petunjuk) and len(petunjuk) < 3:
        raise C.ParameterTidakSah("terlalu mudah")
    tanya = rng.randrange(_ANAK_BARIS)
    if ["posisi", urut[tanya], tanya] in petunjuk:
        raise C.ParameterTidakSah("posisi yang ditanya sudah disebut langsung")
    return {"kelas": kelas, "nama": D.nama_berbeda(rng, _ANAK_BARIS), "petunjuk": petunjuk, "tanya": tanya}


def _kalimat_petunjuk(n: Sequence[str], k: Sequence) -> str:
    jenis, a, b = k
    if jenis == "tepat_depan":
        return f"{n[a]} tepat di depan {n[b]}."
    if jenis == "lebih_depan":
        return f"{n[a]} berada di depan {n[b]}, tetapi belum tentu tepat di depannya."
    if jenis == "posisi":
        return f"{n[a]} berada {_POSISI_TANYA[b]}."
    if jenis == "bukan_ujung":
        return f"{n[a]} tidak berada paling depan dan tidak paling belakang."
    return f"{n[a]} bersebelahan dengan {n[b]}."


def _verifikator_urutan_baris(p: Mapping) -> str:
    urut = _tunggal(_cocok_baris(p["petunjuk"]))
    return C.NAMA_ANAK[p["nama"][urut[p["tanya"]]]]


def _bangun_urutan_baris(p: Mapping) -> C.SoalLomba:
    n = [C.NAMA_ANAK[i] for i in p["nama"]]
    urut = _tunggal(_cocok_baris(p["petunjuk"]))
    kunci = n[urut[p["tanya"]]]
    teks = (f"Lima anak, yaitu {', '.join(sorted(n))}, berbaris satu-satu dari depan ke belakang. " + " ".join(_kalimat_petunjuk(n, k) for k in p["petunjuk"])
            + f" Siapa yang berada {_POSISI_TANYA[p['tanya']]}?")
    langkah = ["Gambar lima kotak berjajar dari depan ke belakang, lalu isi memakai petunjuk yang paling pasti dulu.",
               "Urutan yang memenuhi semua petunjuk: " + ", ".join(n[i] for i in urut) + ".",
               f"Jadi yang berada {_POSISI_TANYA[p['tanya']]} adalah {kunci}."]
    kandidat = [C.Pengecoh(n[urut[_ANAK_BARIS - 1 - p["tanya"]]], "membaca barisan dari belakang")]
    kandidat += [C.Pengecoh(n[urut[i]], "salah menempatkan salah satu anak") for i in range(_ANAK_BARIS)]
    pengecoh = D.ambil_pengecoh(kunci, kandidat)
    return D.soal("urutan_baris", p, "nonrutin", C.JENIS_PG, _TINGKAT["urutan_baris"], teks, kunci, pengecoh, langkah)


# --- konversi_satuan: meter-sentimeter, jam-menit, koin rupiah (PG, geometri & pengukuran) ----

_SATUAN = {"m_cm": ("meter", "sentimeter", 100), "jam_menit": ("jam", "menit", 60), "kg_g": ("kilogram", "gram", 1000)}


def _sampler_konversi_satuan(rng, kelas: int) -> Dict:
    model = rng.choice(("m_cm", "jam_menit", "kg_g", "koin"))
    if model == "koin":
        return {"kelas": kelas, "model": model, "koin": rng.sample((100, 200, 500, 1000), 2),
                "banyak": [rng.randint(2, 6), rng.randint(2, 6)], "nama": rng.randrange(len(C.NAMA_ANAK))}
    besar = rng.randint(1, 4)
    _, _, kali = _SATUAN[model]
    kecil = rng.randrange(5, kali, 5) if model != "kg_g" else rng.randrange(50, 1000, 50)
    return {"kelas": kelas, "model": model, "besar": besar, "kecil": kecil}


def _verifikator_konversi_satuan(p: Mapping) -> str:
    if p["model"] == "koin":
        total = 0
        for nilai, banyak in zip(p["koin"], p["banyak"]):
            for _ in range(banyak):
                total += nilai
        return str(total)
    kali = _SATUAN[p["model"]][2]
    total = p["kecil"]
    for _ in range(p["besar"]):
        total += kali
    return str(total)


def _bangun_konversi_satuan(p: Mapping) -> C.SoalLomba:
    if p["model"] == "koin":
        (a, b), (na, nb) = p["koin"], p["banyak"]
        kunci = a * na + b * nb
        teks = (f"{D.nama_anak(p)} punya {na} koin {a} rupiah dan {nb} koin {b} rupiah. "
                f"Berapa rupiah uang {D.nama_anak(p)} seluruhnya?")
        langkah = [f"{na} × {a} = {a * na} rupiah.", f"{nb} × {b} = {b * nb} rupiah.",
                   f"Seluruhnya {a * na} + {b * nb} = {kunci} rupiah."]
        kandidat = [(a + b, "menjumlah nilai koin saja"), (na + nb, "menghitung banyak koin"),
                    (a * nb + b * na, "menukar banyak koin"), (a * na, "lupa koin jenis kedua"),
                    (b * nb, "lupa koin jenis pertama"), (kunci + 100, "salah menjumlah")]
        return D.soal("konversi_satuan", p, "geometri", C.JENIS_PG, _TINGKAT["konversi_satuan"], teks, str(kunci),
                      _pengecoh_angka(kunci, kandidat), langkah)
    besar_n, kecil_n, kali = _SATUAN[p["model"]]
    besar, kecil = p["besar"], p["kecil"]
    kunci = besar * kali + kecil
    teks = f"{besar} {besar_n} {kecil} {kecil_n} sama dengan berapa {kecil_n}?"
    langkah = [f"1 {besar_n} = {kali} {kecil_n}, jadi {besar} {besar_n} = {besar * kali} {kecil_n}.",
               f"{besar * kali} + {kecil} = {kunci} {kecil_n}."]
    kandidat = [(besar + kecil, "menjumlah angkanya saja tanpa mengubah satuan"),
                (int(f"{besar}{kecil}"), "menulis angkanya berdampingan"),
                (besar * kali, "lupa menambah sisanya"), (besar * 100 + kecil if kali != 100 else besar * 60 + kecil,
                                                           "memakai perbandingan satuan yang salah"),
                (besar * kali - kecil, "mengurangkan, bukan menjumlah"), (kunci + kali, "kelebihan satu satuan besar")]
    return D.soal("konversi_satuan", p, "geometri", C.JENIS_PG, _TINGKAT["konversi_satuan"], teks, str(kunci),
                  _pengecoh_angka(kunci, kandidat), langkah)


# --- sarang_merpati: ambil tanpa melihat, paling sedikit berapa agar pasti (isian, nonrutin) ---

_WARNA = ("merah", "biru", "hijau", "kuning")


def _sampler_sarang_merpati(rng, kelas: int) -> Dict:
    banyak_warna = rng.randint(2, 3)
    isi = [rng.randint(2, 9) for _ in range(banyak_warna)]
    model = rng.choice(("sama_dua", "satu_warna", "dua_warna"))
    p = {"kelas": kelas, "isi": isi, "model": model, "warna": rng.randrange(banyak_warna),
         "benda": rng.choice(("kelereng", "kaus kaki", "bola"))}
    if model == "dua_warna" and isi[p["warna"]] < 2:
        raise C.ParameterTidakSah("kurang dari dua")
    return p


def _pasti(p: Mapping, ambil: Sequence[int]) -> bool:
    if p["model"] == "sama_dua":
        return max(ambil) >= 2
    perlu = 1 if p["model"] == "satu_warna" else 2
    return ambil[p["warna"]] >= perlu


def _verifikator_sarang_merpati(p: Mapping) -> str:
    """Banyak terkecil k sehingga SETIAP cara mengambil k benda memenuhi syarat (enumerasi semua isi kantong)."""
    for k in range(1, sum(p["isi"]) + 1):
        semua_cara = [a for a in itertools.product(*[range(n + 1) for n in p["isi"]]) if sum(a) == k]
        if semua_cara and all(_pasti(p, a) for a in semua_cara):
            return str(k)
    raise C.ParameterTidakSah("tidak pernah pasti")


def _bangun_sarang_merpati(p: Mapping) -> C.SoalLomba:
    isi, benda = p["isi"], p["benda"]
    warna = [_WARNA[i] for i in range(len(isi))]
    daftar = ", ".join(f"{n} {benda} {w}" for n, w in zip(isi, warna))
    sasaran = warna[p["warna"]]
    lain = sum(isi) - isi[p["warna"]]
    if p["model"] == "sama_dua":
        syarat = f"pasti mendapat dua {benda} yang warnanya sama"
        kunci = len(isi) + 1
        langkah = [f"Kemungkinan paling sial: setiap warna terambil satu dulu, yaitu {len(isi)} {benda}.",
                   f"Satu lagi pasti sama warnanya dengan salah satunya: {len(isi)} + 1 = {kunci}."]
    elif p["model"] == "satu_warna":
        syarat = f"pasti mendapat paling sedikit satu {benda} {sasaran}"
        kunci = lain + 1
        langkah = [f"Kemungkinan paling sial: semua {benda} yang bukan {sasaran} terambil dulu, ada {lain}.",
                   f"Satu lagi pasti {sasaran}: {lain} + 1 = {kunci}."]
    else:
        syarat = f"pasti mendapat paling sedikit dua {benda} {sasaran}"
        kunci = lain + 2
        langkah = [f"Kemungkinan paling sial: semua {benda} yang bukan {sasaran} terambil dulu, ada {lain}.",
                   f"Dua lagi pasti {sasaran}: {lain} + 2 = {kunci}."]
    teks = (f"Di dalam kantong ada {daftar}. Tanpa melihat, paling sedikit berapa {benda} harus diambil "
            f"agar {syarat}?")
    return D.soal("sarang_merpati", p, "nonrutin", C.JENIS_ISIAN, _TINGKAT["sarang_merpati"], teks, str(kunci), (),
                  langkah)


_TINGKAT = {"persamaan_lambang": 1, "pola_berulang": 1, "jarak_tiang": 2, "urutan_baris": 3,
            "konversi_satuan": 1, "sarang_merpati": 3}

KELUARGA = (
    D.Keluarga("persamaan_lambang", "aritmetika", C.JENIS_PG, _TINGKAT["persamaan_lambang"], KELAS_P2,
               _sampler_persamaan_lambang, _bangun_persamaan_lambang, _verifikator_persamaan_lambang),
    D.Keluarga("pola_berulang", "nonrutin", C.JENIS_PG, _TINGKAT["pola_berulang"], KELAS_P2,
               _sampler_pola_berulang, _bangun_pola_berulang, _verifikator_pola_berulang),
    D.Keluarga("jarak_tiang", "soal_cerita", C.JENIS_ISIAN, _TINGKAT["jarak_tiang"], KELAS_P2,
               _sampler_jarak_tiang, _bangun_jarak_tiang, _verifikator_jarak_tiang),
    D.Keluarga("urutan_baris", "nonrutin", C.JENIS_PG, _TINGKAT["urutan_baris"], KELAS_P2,
               _sampler_urutan_baris, _bangun_urutan_baris, _verifikator_urutan_baris),
    D.Keluarga("konversi_satuan", "geometri", C.JENIS_PG, _TINGKAT["konversi_satuan"], KELAS_P2,
               _sampler_konversi_satuan, _bangun_konversi_satuan, _verifikator_konversi_satuan),
    D.Keluarga("sarang_merpati", "nonrutin", C.JENIS_ISIAN, _TINGKAT["sarang_merpati"], KELAS_P2,
               _sampler_sarang_merpati, _bangun_sarang_merpati, _verifikator_sarang_merpati),
)
