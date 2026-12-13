"""Template SASMO Soal Cerita (id `sasmo_p<kelas>_<nama>`): umur, jumlah selisih, ayam-kelinci, kerja mundur, pecahan sisa, rasio pindah, kecepatan kerja.

Setiap keluarga punya verifikator independen yang mencari jawaban dengan enumerasi (bukan rumus `bangun`).
"""
from __future__ import annotations

import itertools
from math import gcd
from typing import Dict, Mapping, Optional, Sequence, Tuple

import contest_core as C
import contest_sasmo_dasar as D

TOPIK = "soal_cerita"
BATAS_UMUR_CARI = 120


# --- umur_rantai: rantai selisih umur + jumlah umur beberapa tahun lalu (isian) -------------

_UMUR_ORANG = {2: 3, 3: 3, 4: 3, 5: 4, 6: 4}
_UMUR_LALU = {2: (0, 0), 3: (0, 0), 4: (2, 5), 5: (3, 8), 6: (4, 10)}


def _umur_dari_b(p: Mapping, b: int) -> list:
    """Umur sekarang semua tokoh bila tokoh kedua berumur `b` (urutan tokoh = urutan cerita)."""
    umur = [b + p["d1"], b, b - p["d2"]]
    if len(p["nama"]) == 4:
        umur.append(umur[2] + p["d3"])
    return umur


def _sampler_umur_rantai(rng, kelas: int) -> Dict:
    banyak = _UMUR_ORANG[kelas]
    p = {"kelas": kelas, "nama": D.nama_berbeda(rng, banyak), "b": rng.randint(9, 16),
         "d1": rng.randint(2, 9), "d2": rng.randint(1, 6), "lalu": rng.randint(*_UMUR_LALU[kelas]),
         "tanya": rng.randrange(banyak)}
    if banyak == 4:
        p["d3"] = rng.randint(2, 7)
    umur = _umur_dari_b(p, p["b"])
    if min(umur) - p["lalu"] < 1:
        raise C.ParameterTidakSah("ada tokoh belum lahir")
    p["jumlah"] = sum(umur) - p["lalu"] * banyak
    del p["b"]
    return p


def _bangun_umur_rantai(p: Mapping) -> C.SoalLomba:
    n = [C.NAMA_ANAK[i] for i in p["nama"]]
    banyak = len(n)
    b = (p["jumlah"] + p["lalu"] * banyak - p["d1"] + p["d2"] - (p.get("d3", 0) - p["d2"] if banyak == 4 else 0)) // banyak
    umur = _umur_dari_b(p, b)
    kalimat = [f"{n[0]} {p['d1']} tahun lebih tua dari {n[1]}.", f"{n[2]} {p['d2']} tahun lebih muda dari {n[1]}."]
    if banyak == 4:
        kalimat.append(f"{n[3]} {p['d3']} tahun lebih tua dari {n[2]}.")
    if p["lalu"] == 0:
        kalimat.append(f"Jumlah umur mereka sekarang {p['jumlah']} tahun.")
    else:
        kalimat.append(f"{p['lalu']} tahun yang lalu, jumlah umur mereka {p['jumlah']} tahun.")
    kalimat.append(f"Berapa tahun umur {n[p['tanya']]} sekarang?")
    langkah = []
    if p["lalu"]:
        langkah.append(f"{p['lalu']} tahun lalu tiap orang {p['lalu']} tahun lebih muda, jadi jumlah umur sekarang "
                       f"{p['jumlah']} + {banyak} × {p['lalu']} = {p['jumlah'] + banyak * p['lalu']}.")
    rumus = [f"{n[0]} = {n[1]} + {p['d1']}", f"{n[2]} = {n[1]} - {p['d2']}"]
    if banyak == 4:
        rumus.append(f"{n[3]} = {n[1]} - {p['d2']} + {p['d3']}")
    langkah.append("Nyatakan semua umur dari umur " + n[1] + ": " + "; ".join(rumus) + ".")
    geser = sum(u - b for u in umur)
    sisa_geser = f" {'+' if geser > 0 else '-'} {abs(geser)}" if geser else ""
    langkah.append(f"Jumlah = {banyak} × umur {n[1]}{sisa_geser}, "
                   f"jadi {banyak} × umur {n[1]} = {sum(umur) - geser} dan umur {n[1]} = {b}.")
    kunci = str(umur[p["tanya"]])
    langkah.append(f"Umur {n[p['tanya']]} sekarang {kunci} tahun.")
    return D.soal("umur_rantai", p, TOPIK, C.JENIS_ISIAN, _UMUR_TINGKAT[p["kelas"]], " ".join(kalimat), kunci, (),
                  langkah)


def _verifikator_umur_rantai(p: Mapping) -> str:
    banyak = len(p["nama"])
    cocok = []
    for b in range(1, BATAS_UMUR_CARI):
        umur = _umur_dari_b(p, b)
        if min(umur) - p["lalu"] >= 1 and sum(u - p["lalu"] for u in umur) == p["jumlah"]:
            cocok.append(umur[p["tanya"]])
    if len(cocok) != 1:
        raise ValueError(f"jawaban umur tidak tunggal: {cocok}")
    return str(cocok[0])


_UMUR_TINGKAT = {2: 3, 3: 2, 4: 2, 5: 1, 6: 1}

# --- helper bersama keluarga baru ------------------------------------------------------------

def _tunggal(cocok: list):
    """Hasil enumerasi harus tepat satu; jawaban ganda berarti soal ambigu."""
    if len(cocok) != 1:
        raise ValueError(f"jawaban tidak tunggal: {cocok}")
    return cocok[0]


def _pasti_bulat(a: int, b: int) -> int:
    """a / b untuk soal yang dibangun agar selalu bulat; bila tidak bulat, galat (tanpa pembulatan diam-diam)."""
    if b == 0 or a % b:
        raise ValueError(f"hasil bagi tidak bulat: {a} / {b}")
    return a // b


def _bagi_pas(a: int, b: int) -> Optional[int]:
    """a / b bila bilangan bulat positif, selain itu None (untuk pengecoh)."""
    if b == 0 or a % b or a // b <= 0:
        return None
    return a // b


def _pengecoh_bulat(pasangan: Sequence) -> list:
    """Pengecoh dari pasangan (nilai, hipotesis); nilai None, nol, atau negatif dibuang."""
    return [C.Pengecoh(str(nilai), hipotesis) for nilai, hipotesis in pasangan
            if nilai is not None and nilai > 0]


def _nama_p(p: Mapping) -> list:
    return [C.NAMA_ANAK[i % len(C.NAMA_ANAK)] for i in p["nama"]]


def _daftar_nama(nama: list) -> str:
    if len(nama) <= 2:
        return " dan ".join(nama)
    return ", ".join(nama[:-1]) + ", dan " + nama[-1]


def _rp(nilai: int) -> str:
    return f"Rp{nilai:,}".replace(",", ".")


# --- jumlah_selisih: jumlah dan selisih kelereng beberapa anak (PG, model batang) ------------
# P2-P3: dua anak. P4: tiga anak berantai (tiap anak berselisih tetap dengan anak berikutnya).

_JUMLAH_BANYAK = {2: 2, 3: 2, 4: 3}
_JUMLAH_TINGKAT = 1


def _sampler_jumlah_selisih(rng, kelas: int) -> Dict:
    banyak = _JUMLAH_BANYAK[kelas]
    selisih = [rng.randint(2, 12) for _ in range(banyak - 1)]
    terkecil = rng.randint(1, 15)
    urutan = [terkecil + sum(selisih[i:]) for i in range(banyak)]
    return {"kelas": kelas, "nama": D.nama_berbeda(rng, banyak), "tanya": rng.randrange(banyak),
            "selisih": selisih, "jumlah": sum(urutan)}


def _verifikator_jumlah_selisih(p: Mapping) -> str:
    selisih, jumlah = p["selisih"], p["jumlah"]
    cocok = []
    for awal in itertools.product(range(jumlah + 1), repeat=len(selisih)):
        urutan = list(awal) + [jumlah - sum(awal)]
        if urutan[-1] >= 0 and all(urutan[i] - urutan[i + 1] == selisih[i] for i in range(len(selisih))):
            cocok.append(urutan)
    return str(_tunggal(cocok)[p["tanya"]])


def _pengecoh_jumlah_selisih(p: Mapping, jawaban: int, terkecil: int, tambahan: list) -> list:
    selisih, banyak, tanya = p["selisih"], len(p["nama"]), p["tanya"]
    lain = [(terkecil + tambahan[i], "menjawab untuk anak lain") for i in range(banyak) if i != tanya]
    return _pengecoh_bulat([
        (_bagi_pas(p["jumlah"], banyak), "membagi jumlah rata padahal selisihnya tidak sama"),
        (p["jumlah"], "menjawab jumlah seluruh kelereng"),
        (selisih[0], "menjawab selisih, bukan banyak kelereng"),
        (jawaban + selisih[0], "menambahkan selisih ke jawaban yang benar"),
        (p["jumlah"] - jawaban, "mengurangkan jawaban dari jumlah"),
        (p["jumlah"] - selisih[0], "mengurangi selisih dari jumlah, lupa membagi dua"),
        (jawaban - selisih[-1], "mengurangi selisih padahal yang ditanya bukan selisih"),
    ] + lain)


def _bangun_jumlah_selisih(p: Mapping) -> C.SoalLomba:
    nama, selisih, banyak = _nama_p(p), p["selisih"], len(p["nama"])
    tanya, jumlah = p["tanya"], p["jumlah"]
    tambahan = [sum(selisih[i:]) for i in range(banyak)]
    terkecil = _pasti_bulat(jumlah - sum(tambahan), banyak)
    jawaban = terkecil + tambahan[tanya]
    kunci = str(jawaban)
    teks = (f"{_daftar_nama(nama)} mengumpulkan kelereng. Jumlah kelereng mereka {jumlah} butir. "
            + " ".join(f"{nama[i]} punya {selisih[i]} kelereng lebih banyak daripada {nama[i + 1]}."
                       for i in range(banyak - 1))
            + f" Berapa kelereng {nama[tanya]}?")
    rumus = "; ".join(f"{nama[i]} = c + {tambahan[i]}" if tambahan[i] else f"{nama[i]} = c" for i in range(banyak))
    pembagian = jumlah - sum(tambahan)
    tam = tambahan[tanya]
    akhir = (f"Jadi {nama[tanya]} punya {terkecil} + {tam} = {jawaban} kelereng." if tam
             else f"Jadi {nama[tanya]} punya {jawaban} kelereng.")
    langkah = [
        f"Misalkan kelereng {nama[-1]} = c, lalu nyatakan yang lain dengan c: {rumus}.",
        f"Jumlah semuanya {banyak} × c + {sum(tambahan)} = {jumlah}, jadi {banyak} × c = {pembagian}.",
        f"Maka c = {pembagian} : {banyak} = {terkecil}.",
        akhir,
    ]
    pengecoh = D.ambil_pengecoh(kunci, _pengecoh_jumlah_selisih(p, jawaban, terkecil, tambahan))
    return D.soal("jumlah_selisih", p, TOPIK, C.JENIS_PG, _JUMLAH_TINGKAT, teks, kunci, pengecoh, langkah)


# --- ayam_kelinci: kepala dan kaki (P3–P4), tiket dua harga atau skor benar-salah (P5–P6) -----

_AYAM_TINGKAT = {2: 3, 3: 2, 4: 2, 5: 2, 6: 2}
_RENTANG_KEPALA = {2: (2, 8), 3: (2, 10), 4: (5, 25)}
_SKOR_BENAR, _SKOR_SALAH = 5, -2
_PASANGAN_KAKI = (
    {"a": "ayam", "kaki_a": 2, "b": "kambing", "kaki_b": 4, "lokasi": "Di kandang", "satuan": "ekor",
     "anggota": "kaki"},
    {"a": "sepeda", "kaki_a": 2, "b": "becak", "kaki_b": 3, "lokasi": "Di tempat parkir",
     "satuan": "kendaraan", "anggota": "roda"},
)


def _sampler_ayam_kelinci(rng, kelas: int) -> Dict:
    if kelas in _RENTANG_KEPALA:
        return _sampler_kaki(rng, kelas)
    if rng.choice(("tiket", "skor")) == "tiket":
        return _sampler_tiket(rng, kelas)
    return _sampler_skor(rng, kelas)


def _sampler_kaki(rng, kelas: int) -> Dict:
    lo, hi = _RENTANG_KEPALA[kelas]
    banyak_a, banyak_b = rng.randint(lo, hi), rng.randint(lo, hi)
    pasangan = rng.randrange(len(_PASANGAN_KAKI))
    pair = _PASANGAN_KAKI[pasangan]
    return {"kelas": kelas, "model": "kaki", "pasangan": pasangan, "tanya": rng.randrange(2),
            "kepala": banyak_a + banyak_b, "kaki": pair["kaki_a"] * banyak_a + pair["kaki_b"] * banyak_b}


def _sampler_tiket(rng, kelas: int) -> Dict:
    harga_dewasa = 1000 * rng.randint(4, 15)
    harga_anak = 1000 * rng.randint(2, harga_dewasa // 1000 - 1)  # tiket anak selalu lebih murah
    orang = rng.randint(8, 40)
    dewasa = rng.randint(1, orang - 1)
    return {"kelas": kelas, "model": "tiket", "harga": [harga_dewasa, harga_anak], "orang": orang,
            "rupiah": dewasa * harga_dewasa + (orang - dewasa) * harga_anak, "tanya": rng.randrange(2)}


def _sampler_skor(rng, kelas: int) -> Dict:
    soal = rng.randint(10, 30)
    benar = rng.randint(2 * soal // 7 + 1, soal - 1)  # skor 7 × benar - 2 × soal selalu positif
    skor = _SKOR_BENAR * benar + _SKOR_SALAH * (soal - benar)
    return {"kelas": kelas, "model": "skor", "nama": rng.randrange(len(C.NAMA_ANAK)), "soal": soal,
            "skor": skor}


def _verifikator_ayam_kelinci(p: Mapping) -> str:
    return {"kaki": _verifikator_kaki, "tiket": _verifikator_tiket, "skor": _verifikator_skor}[p["model"]](p)


def _verifikator_kaki(p: Mapping) -> str:
    pair = _PASANGAN_KAKI[p["pasangan"]]
    cocok = [a for a in range(p["kepala"] + 1)
             if a * pair["kaki_a"] + (p["kepala"] - a) * pair["kaki_b"] == p["kaki"]]
    banyak_a = _tunggal(cocok)
    return str(banyak_a if p["tanya"] == 0 else p["kepala"] - banyak_a)


def _verifikator_tiket(p: Mapping) -> str:
    harga_dewasa, harga_anak = p["harga"]
    cocok = [d for d in range(p["orang"] + 1)
             if d * harga_dewasa + (p["orang"] - d) * harga_anak == p["rupiah"]]
    dewasa = _tunggal(cocok)
    return str(dewasa if p["tanya"] == 0 else p["orang"] - dewasa)


def _verifikator_skor(p: Mapping) -> str:
    cocok = [b for b in range(p["soal"] + 1)
             if _SKOR_BENAR * b + _SKOR_SALAH * (p["soal"] - b) == p["skor"]]
    return str(_tunggal(cocok))


def _bangun_kaki(p: Mapping):
    pair = _PASANGAN_KAKI[p["pasangan"]]
    kepala, kaki = p["kepala"], p["kaki"]
    ka, kb = pair["kaki_a"], pair["kaki_b"]
    kelebihan = kaki - kepala * ka
    banyak_b = _pasti_bulat(kelebihan, kb - ka)
    banyak_a = kepala - banyak_b
    a, b, anggota = pair["a"], pair["b"], pair["anggota"]
    nama_tanya = a if p["tanya"] == 0 else b
    teks = (f"{pair['lokasi']} ada {a} dan {b}, seluruhnya {kepala} {pair['satuan']}. "
            f"Jumlah {anggota} mereka {kaki}. Berapa {nama_tanya} yang ada di sana?")
    langkah = [
        f"Anggap semua {kepala} {pair['satuan']} adalah {a}: jumlah {anggota} = {kepala} × {ka} = {kepala * ka}.",
        f"Kelebihan {anggota} = {kaki} − {kepala * ka} = {kelebihan}. Tiap {b} menambah {kb - ka} {anggota}.",
        f"Banyak {b} = {kelebihan} : {kb - ka} = {banyak_b}.",
        f"Banyak {a} = {kepala} − {banyak_b} = {banyak_a}.",
    ]
    jawaban = banyak_a if p["tanya"] == 0 else banyak_b
    return teks, langkah, jawaban


def _bangun_tiket(p: Mapping):
    harga_dewasa, harga_anak = p["harga"]
    orang, rupiah = p["orang"], p["rupiah"]
    kelebihan = rupiah - orang * harga_anak
    dewasa = _pasti_bulat(kelebihan, harga_dewasa - harga_anak)
    anak = orang - dewasa
    jenis = "dewasa" if p["tanya"] == 0 else "anak"
    teks = (f"Sebuah tempat wisata menjual {orang} tiket masuk, berupa tiket dewasa dan tiket anak. "
            f"Harga tiket dewasa {_rp(harga_dewasa)} dan tiket anak {_rp(harga_anak)}. "
            f"Seluruh tiket yang terjual laku {_rp(rupiah)}. Berapa tiket {jenis} yang terjual?")
    langkah = [
        f"Anggap semua {orang} tiket adalah tiket anak: uangnya {orang} × {harga_anak} = {orang * harga_anak}.",
        f"Selisih uang = {rupiah} − {orang * harga_anak} = {kelebihan}. "
        f"Tiap tiket dewasa menambah {harga_dewasa - harga_anak} rupiah.",
        f"Banyak tiket dewasa = {kelebihan} : {harga_dewasa - harga_anak} = {dewasa}.",
        f"Banyak tiket anak = {orang} − {dewasa} = {anak}.",
    ]
    jawaban = dewasa if p["tanya"] == 0 else anak
    return teks, langkah, jawaban


def _bangun_skor(p: Mapping):
    soal, skor = p["soal"], p["skor"]
    jawaban = _pasti_bulat(skor - _SKOR_SALAH * soal, _SKOR_BENAR - _SKOR_SALAH)
    salah = soal - jawaban
    teks = (f"Pada tes {soal} soal pilihan, jawaban benar mendapat {_SKOR_BENAR} poin dan jawaban salah "
            f"{_SKOR_SALAH} poin. Semua soal dijawab. Skor {D.nama_anak(p)} adalah {skor} poin. "
            f"Berapa soal yang dijawab benar?")
    semua_benar = _SKOR_BENAR * soal
    tiap_salah = _SKOR_BENAR - _SKOR_SALAH
    langkah = [
        f"Anggap semua {soal} soal dijawab benar: skornya {soal} × {_SKOR_BENAR} = {semua_benar}.",
        f"Skor sebenarnya {skor}, jadi kurang {semua_benar} − {skor} = {semua_benar - skor}.",
        f"Setiap soal salah membuat skor turun {_SKOR_BENAR} + {-_SKOR_SALAH} = {tiap_salah} poin "
        f"(poin benar hilang, lalu dikurangi {-_SKOR_SALAH}).",
        f"Banyak soal salah = {semua_benar - skor} : {tiap_salah} = {salah}.",
        f"Banyak soal benar = {soal} − {salah} = {jawaban}.",
    ]
    return teks, langkah, jawaban


def _bangun_ayam_kelinci(p: Mapping) -> C.SoalLomba:
    bangun = {"kaki": _bangun_kaki, "tiket": _bangun_tiket, "skor": _bangun_skor}[p["model"]]
    teks, langkah, jawaban = bangun(p)
    kunci = str(jawaban)
    return D.soal("ayam_kelinci", p, TOPIK, C.JENIS_ISIAN, _AYAM_TINGKAT[p["kelas"]], teks, kunci, (), langkah)


# --- kerja_mundur: pikirkan sebuah bilangan (rantai operasi) dan uang bertahap (isian) --------
# P3–P4: rantai 3–4 operasi. P5–P6: rantai 5 operasi atau uang dibelanjakan bertahap.

_KERJA_TINGKAT = {2: 2, 3: 2, 4: 3, 5: 3, 6: 3}
_BANYAK_OPERASI = {2: 2, 3: 3, 4: 4, 5: 5, 6: 5}
_MODEL_KERJA = {2: ("rantai",), 3: ("rantai",), 4: ("rantai",), 5: ("rantai", "uang"), 6: ("rantai", "uang")}
_KATA_OPERASI = {"tambah": "tambahkan {}", "kurang": "kurangi {}", "kali": "kalikan dengan {}",
                 "bagi": "bagi dengan {}"}
_KEBALIKAN = {"tambah": "kurang", "kurang": "tambah", "kali": "bagi", "bagi": "kali"}
_KATA_BALIK = {"tambah": "kurangi {}", "kurang": "tambahkan {}", "kali": "bagi dengan {}",
               "bagi": "kalikan dengan {}"}


def _sampler_kerja_mundur(rng, kelas: int) -> Dict:
    model = rng.choice(_MODEL_KERJA[kelas])
    return _sampler_uang(rng, kelas) if model == "uang" else _sampler_rantai(rng, kelas)


def _terapkan(kini: int, kode: str, nilai: int) -> int:
    if kode == "tambah":
        return kini + nilai
    if kode == "kurang":
        return kini - nilai
    if kode == "kali":
        return kini * nilai
    return kini // nilai


def _operasi_acak(rng, kini: int):
    pilihan = ["tambah", "kali"]
    if kini >= 3:
        pilihan.append("kurang")
    bagi = [v for v in range(2, 10) if kini % v == 0]
    if bagi:
        pilihan.append("bagi")
    kode = rng.choice(pilihan)
    if kode == "tambah":
        return kode, rng.randint(2, 20)
    if kode == "kali":
        return kode, rng.randint(2, 3)
    if kode == "kurang":
        return kode, rng.randint(1, kini - 1)
    return kode, rng.choice(bagi)


def _sampler_rantai(rng, kelas: int) -> Dict:
    kini = rng.randint(2, 15)  # bilangan rahasia: tidak disimpan, hanya operasi dan hasilnya
    ops = []
    for _ in range(_BANYAK_OPERASI[kelas]):
        kode, nilai = _operasi_acak(rng, kini)
        if ops and [_KEBALIKAN[kode], nilai] == ops[-1]:
            raise C.ParameterTidakSah("dua operasi berurutan saling meniadakan")
        ops.append([kode, nilai])
        kini = _terapkan(kini, kode, nilai)
    if kini > D.BATAS_ISIAN:
        raise C.ParameterTidakSah("hasil rantai terlalu besar")
    return {"kelas": kelas, "model": "rantai", "ops": ops, "hasil": kini}


def _sampler_uang(rng, kelas: int) -> Dict:
    k = rng.randint(30, 300)  # sepertiga uang mula-mula, dalam ribu rupiah (tidak disimpan)
    ongkos = rng.randint(1, k - 1)
    return {"kelas": kelas, "model": "uang", "nama": rng.randrange(len(C.NAMA_ANAK)),
            "ongkos": ongkos, "sisa": k - ongkos}


def _simulasi_rantai(awal: int, ops: Sequence) -> Optional[int]:
    """Terapkan rantai dari 'awal'; None bila ada langkah bagi yang tidak menghasilkan bilangan bulat."""
    kini = awal
    for kode, nilai in ops:
        if kode == "bagi" and kini % nilai:
            return None
        kini = _terapkan(kini, kode, nilai)
    return kini


def _verifikator_rantai(p: Mapping) -> str:
    cocok = [awal for awal in range(1, D.BATAS_ISIAN + 1) if _simulasi_rantai(awal, p["ops"]) == p["hasil"]]
    return str(_tunggal(cocok))


def _verifikator_uang(p: Mapping) -> str:
    cocok = []
    for uang in range(3, D.BATAS_ISIAN + 1, 3):
        sisa1 = uang - uang // 3
        if sisa1 % 2:
            continue
        sisa2 = sisa1 - sisa1 // 2
        if sisa2 - p["ongkos"] == p["sisa"]:
            cocok.append(uang)
    return str(_tunggal(cocok))


def _verifikator_kerja_mundur(p: Mapping) -> str:
    return _verifikator_uang(p) if p["model"] == "uang" else _verifikator_rantai(p)


def _hitung_balik(kini: int, kode: str, nilai: int) -> Tuple[int, str]:
    """Kebalikan satu operasi: (bilangan sebelum operasi, rumus yang ditulis)."""
    if kode == "tambah":
        return kini - nilai, f"{kini} − {nilai}"
    if kode == "kurang":
        return kini + nilai, f"{kini} + {nilai}"
    if kode == "kali":
        return _pasti_bulat(kini, nilai), f"{kini} : {nilai}"
    return kini * nilai, f"{kini} × {nilai}"


def _bangun_rantai(p: Mapping):
    ops = p["ops"]
    kalimat = ", lalu ".join(_KATA_OPERASI[kode].format(nilai) for kode, nilai in ops)
    teks = (f"Pikirkan sebuah bilangan. {kalimat[0].upper()}{kalimat[1:]}. "
            f"Hasilnya {p['hasil']}. Berapa bilangan yang dipikirkan?")
    langkah, kini = [], p["hasil"]
    for kode, nilai in reversed(ops):
        sebelum, rumus = _hitung_balik(kini, kode, nilai)
        langkah.append(f"Balik '{_KATA_OPERASI[kode].format(nilai)}' menjadi "
                       f"{_KATA_BALIK[kode].format(nilai)}: {rumus} = {sebelum}.")
        kini = sebelum
    langkah.append(f"Jadi bilangan yang dipikirkan adalah {kini}.")
    return teks, langkah, kini


def _bangun_uang(p: Mapping):
    ongkos, sisa = p["ongkos"], p["sisa"]
    nama = D.nama_anak(p)
    jawaban = 3 * (sisa + ongkos)
    teks = (f"Uang {nama} dibelanjakan bertahap. Sepertiga uangnya dibelanjakan untuk buku. Dari sisanya, "
            f"setengahnya dibelanjakan untuk makan. Lalu ia membayar ongkos {ongkos} ribu rupiah. "
            f"Uang yang tersisa {sisa} ribu rupiah. Berapa ribu rupiah uang {nama} mula-mula?")
    langkah = [
        "Sisa setelah sepertiga dibelanjakan adalah 2/3 dari uang mula-mula.",
        "Setengah dari sisa itu dibelanjakan, jadi yang tinggal sepertiga uang mula-mula.",
        f"Sepertiga uang mula-mula = sisa + ongkos = {sisa} + {ongkos} = {sisa + ongkos} ribu rupiah.",
        f"Uang mula-mula = 3 × {sisa + ongkos} = {jawaban} ribu rupiah.",
    ]
    return teks, langkah, jawaban


def _bangun_kerja_mundur(p: Mapping) -> C.SoalLomba:
    bangun = _bangun_uang if p["model"] == "uang" else _bangun_rantai
    teks, langkah, jawaban = bangun(p)
    kunci = str(jawaban)
    return D.soal("kerja_mundur", p, TOPIK, C.JENIS_ISIAN, _KERJA_TINGKAT[p["kelas"]], teks, kunci, (), langkah)


# --- pecahan_sisa: dua hari membaca bagian dari sisa, lalu sisa halaman diketahui (PG) ---------

_PECAHAN_TINGKAT = 2
_PENYEBUT_HARI1 = (3, 4, 5, 6)
_PENYEBUT_HARI2 = (2, 3, 4, 5)


def _sampler_pecahan_sisa(rng, kelas: int) -> Dict:
    b, d = rng.choice(_PENYEBUT_HARI1), rng.choice(_PENYEBUT_HARI2)
    a = rng.choice([x for x in range(1, b) if gcd(x, b) == 1])
    c = rng.choice([x for x in range(1, d) if gcd(x, d) == 1])
    kelipatan = rng.randint(1, 8)  # total = kelipatan × b × d (tidak disimpan)
    return {"kelas": kelas, "nama": rng.randrange(len(C.NAMA_ANAK)), "a": a, "b": b, "c": c, "d": d,
            "sisa": kelipatan * (b - a) * (d - c)}


def _verifikator_pecahan_sisa(p: Mapping) -> str:
    a, b, c, d = p["a"], p["b"], p["c"], p["d"]
    cocok = []
    for total in range(1, D.BATAS_ISIAN + 1):
        hari1 = total * a
        if hari1 % b:
            continue
        sisa1 = total - hari1 // b
        hari2 = sisa1 * c
        if hari2 % d == 0 and sisa1 - hari2 // d == p["sisa"]:
            cocok.append(total)
    return str(_tunggal(cocok))


def _bangun_pecahan_sisa(p: Mapping) -> C.SoalLomba:
    a, b, c, d, sisa = p["a"], p["b"], p["c"], p["d"], p["sisa"]
    pembagi = (b - a) * (d - c)
    total = _pasti_bulat(sisa * b * d, pembagi)
    hari1 = _pasti_bulat(total * a, b)
    hari2 = _pasti_bulat((total - hari1) * c, d)
    kunci = str(total)
    teks = (f"Sebuah buku dibaca {D.nama_anak(p)}. Hari pertama ia membaca {a}/{b} dari seluruh halaman buku. "
            f"Hari kedua ia membaca {c}/{d} dari sisa halaman yang belum dibaca. "
            f"Sekarang tinggal {sisa} halaman yang belum dibaca. Berapa jumlah halaman buku itu?")
    langkah = [
        f"Hari pertama dibaca {a}/{b} dari seluruh halaman, sisanya {b - a}/{b}.",
        f"Hari kedua dibaca {c}/{d} dari sisa itu, jadi yang tinggal {d - c}/{d} dari sisa tersebut.",
        f"Sisa akhir = {b - a}/{b} × {d - c}/{d} = {pembagi}/{b * d} dari seluruh halaman.",
        f"Maka jumlah halaman = {sisa} : ({pembagi}/{b * d}) = {sisa} × {b * d} : {pembagi} = {total}.",
    ]
    pengecoh = D.ambil_pengecoh(kunci, _pengecoh_bulat([
        (sisa, "menganggap sisa halaman sebagai jumlah seluruhnya"),
        (_bagi_pas(sisa * b, b - a), "hanya memakai pecahan hari pertama, lupa hari kedua"),
        (_bagi_pas(sisa * d, d - c), "hanya memakai pecahan hari kedua, lupa hari pertama"),
        (total - sisa, "menjawab halaman yang sudah dibaca"),
        (hari1, "menjawab halaman yang dibaca hari pertama"),
        (hari2, "menjawab halaman yang dibaca hari kedua"),
        (_bagi_pas(sisa * b * d, (b - a) + (d - c)), "menjumlahkan kedua sisa pecahan, bukan mengalikan"),
    ]))
    return D.soal("pecahan_sisa", p, TOPIK, C.JENIS_PG, _PECAHAN_TINGKAT, teks, kunci, pengecoh, langkah)


# --- rasio_pindah: perbandingan sebelum dan sesudah sebagian dipindah atau ditambah (PG) ------

_RASIO_TINGKAT = {5: 3, 6: 2}
_MODE_RASIO = ("pindah", "tambah")
_PASANGAN_RASIO = tuple((x, y) for x in range(1, 10) for y in range(1, 10) if x != y and gcd(x, y) == 1)


def _keadaan_baru(mode: str, a0: int, b0: int, x: int) -> Tuple[int, int]:
    """Banyak kelereng (A, B) setelah 'x' kelereng dipindah dari A ke B, atau ditambahkan ke B."""
    if mode == "pindah":
        return a0 - x, b0 + x
    return a0, b0 + x


def _sampler_rasio_pindah(rng, kelas: int) -> Dict:
    m, n = rng.choice(_PASANGAN_RASIO)
    mode = rng.choice(_MODE_RASIO)
    k, x = rng.randint(2, 15), rng.randint(1, 20)  # k tidak disimpan
    a1, b1 = _keadaan_baru(mode, m * k, n * k, x)
    if a1 < 1:
        raise C.ParameterTidakSah("kelereng tidak cukup untuk dipindah")
    g = gcd(a1, b1)
    p, q = a1 // g, b1 // g
    if m * q == n * p:
        raise C.ParameterTidakSah("perbandingan tidak berubah")
    return {"kelas": kelas, "mode": mode, "nama": D.nama_berbeda(rng, 2), "m": m, "n": n, "x": x,
            "p": p, "q": q}


def _verifikator_rasio_pindah(p: Mapping) -> str:
    m, n, pp, qq = p["m"], p["n"], p["p"], p["q"]
    cocok = []
    for a0 in range(1, D.BATAS_ISIAN + 1):
        if a0 * n % m:
            continue
        a1, b1 = _keadaan_baru(p["mode"], a0, a0 * n // m, p["x"])
        if a1 >= 1 and a1 * qq == b1 * pp:
            cocok.append(a0)
    return str(_tunggal(cocok))


def _bangun_rasio_pindah(p: Mapping) -> C.SoalLomba:
    m, n, x, pp, qq, mode = p["m"], p["n"], p["x"], p["p"], p["q"], p["mode"]
    nama_a, nama_b = _nama_p(p)
    selisih = m * qq - n * pp
    pembilang = x * (pp + qq) if mode == "pindah" else x * pp
    k = _pasti_bulat(pembilang, selisih)
    a0, b0 = m * k, n * k
    kunci = str(a0)
    if mode == "pindah":
        kejadian = f"Kemudian {nama_a} memberikan {x} kelerengnya kepada {nama_b}."
        kiri = f"{m}k − {x}"
        jejak = f"Setelah {x} kelereng dipindah, {nama_a} tinggal {m}k − {x} dan {nama_b} menjadi {n}k + {x}."
    else:
        kejadian = f"Kemudian {nama_b} mendapat tambahan {x} kelereng."
        kiri = f"{m}k"
        jejak = f"Setelah {nama_b} mendapat {x} kelereng tambahan, {nama_b} menjadi {n}k + {x}."
    teks = (f"Perbandingan banyak kelereng {nama_a} dan {nama_b} mula-mula adalah {m} : {n}. {kejadian} "
            f"Setelah itu, perbandingan kelereng {nama_a} dan {nama_b} menjadi {pp} : {qq}. "
            f"Berapa kelereng {nama_a} mula-mula?")
    langkah = [
        f"Misalkan kelereng {nama_a} mula-mula = {m} × k dan kelereng {nama_b} mula-mula = {n} × k.",
        jejak,
        f"Perbandingan baru {pp} : {qq} berarti ({kiri}) × {qq} = ({n}k + {x}) × {pp}, "
        f"sehingga k × {selisih} = {pembilang}.",
        f"Maka k = {pembilang} : {selisih} = {k}, dan kelereng {nama_a} mula-mula = {m} × {k} = {a0}.",
    ]
    pengecoh = D.ambil_pengecoh(kunci, _pengecoh_bulat([
        (k, "lupa mengalikan dengan m, menjawab nilai k"),
        (b0, f"menjawab banyak kelereng {nama_b} mula-mula"),
        (a0 - x, "salah arah: mengurangi jumlah yang berubah dari jawaban"),
        (a0 + x, "salah arah: menambahkan jumlah yang berubah ke jawaban"),
        (a0 + b0, "menjawab jumlah kelereng kedua anak"),
        (x, "menjawab banyak kelereng yang berubah"),
    ]))
    return D.soal("rasio_pindah", p, TOPIK, C.JENIS_PG, _RASIO_TINGKAT[p["kelas"]], teks, kunci, pengecoh, langkah)


# --- kecepatan_kerja: dua orang berjalan (berhadapan atau menyusul) dan dua keran (PG) --------

_KECEPATAN_TINGKAT = 3
_MODEL_KECEPATAN = ("berhadapan", "menyusul", "keran")
_ARAH_B = {"berhadapan": -1, "menyusul": 1}  # arah gerak B per menit terhadap A
_RENTANG_LAJU_JALAN = (30, 90)
_RENTANG_MENIT = (3, 30)
_RENTANG_LAJU_KERAN = (5, 40)
_RENTANG_MENIT_KERAN = (4, 60)
_TANYA_WAKTU = {"berhadapan": "Setelah berapa menit {a} dan {b} bertemu?",
                "menyusul": "Setelah berapa menit {a} menyusul {b}?"}
_TANYA_TITIK = {"berhadapan": "Pada jarak berapa meter dari tempat {a} berangkat mereka bertemu?",
                "menyusul": "Pada jarak berapa meter dari tempat {a} berangkat, {a} menyusul {b}?"}


def _sampler_kecepatan_kerja(rng, kelas: int) -> Dict:
    model = rng.choice(_MODEL_KECEPATAN)
    nama = D.nama_berbeda(rng, 2)
    if model == "keran":
        return _sampler_keran(rng, kelas, nama)
    return _sampler_jalan(rng, kelas, model, nama)


def _sampler_jalan(rng, kelas: int, model: str, nama: list) -> Dict:
    va, vb = sorted(rng.sample(range(_RENTANG_LAJU_JALAN[0], _RENTANG_LAJU_JALAN[1] + 1), 2), reverse=True)
    menit = rng.randint(*_RENTANG_MENIT)  # tidak disimpan; besaran = laju gabungan × menit
    besaran = (va + vb if model == "berhadapan" else va - vb) * menit
    return {"kelas": kelas, "model": model, "nama": nama, "tanya": rng.choice(("waktu", "titik")),
            "laju": [va, vb], "besaran": besaran}


def _sampler_keran(rng, kelas: int, nama: list) -> Dict:
    laju = [rng.randint(*_RENTANG_LAJU_KERAN), rng.randint(*_RENTANG_LAJU_KERAN)]
    menit = rng.randint(*_RENTANG_MENIT_KERAN)  # tidak disimpan
    return {"kelas": kelas, "model": "keran", "nama": nama, "tanya": "waktu", "laju": laju,
            "besaran": sum(laju) * menit}


def _simulasi_jalan(p: Mapping):
    """Simulasi per menit: (menit, jarak dari tempat A berangkat) saat keduanya bertemu atau menyusul."""
    va, vb = p["laju"]
    arah = _ARAH_B[p["model"]]
    pos_a, pos_b, menit = 0, p["besaran"], 0
    while pos_a < pos_b:
        pos_a += va
        pos_b += arah * vb
        menit += 1
    if pos_a != pos_b:
        raise ValueError("tidak bertemu tepat pada menit penuh")
    return menit, pos_a


def _simulasi_keran(laju: list, volume: int) -> int:
    """Menit sampai volume terpenuhi, dihitung per menit; harus tepat sampai."""
    isi, menit = 0, 0
    while isi < volume:
        isi += sum(laju)
        menit += 1
    if isi != volume:
        raise ValueError("volume tidak terpenuhi tepat")
    return menit


def _verifikator_kecepatan_kerja(p: Mapping) -> str:
    if p["model"] == "keran":
        return str(_simulasi_keran(p["laju"], p["besaran"]))
    menit, jarak = _simulasi_jalan(p)
    return str(menit if p["tanya"] == "waktu" else jarak)


def _kandidat_jalan(p: Mapping, t: int, jarak_a: int) -> list:
    va, vb = p["laju"]
    besaran = p["besaran"]
    if p["tanya"] == "titik":
        return [(t, "menyebut waktu, bukan jarak"), (besaran, "menyebut jarak awal"),
                (vb * t, "mengambil jarak tempuh orang kedua"), (2 * jarak_a, "menggandakan jarak"),
                ((va - vb) * t, "memakai selisih kecepatan"), (va + vb, "menyebut kecepatan gabungan")]
    lawan = va - vb if p["model"] == "berhadapan" else va + vb
    return [(besaran, "menyebut jarak, bukan waktu"), (jarak_a, "menyebut jarak tempuh satu orang"),
            (vb * t, "menyebut jarak tempuh orang kedua"), (va + vb, "menyebut kecepatan gabungan"),
            (_bagi_pas(besaran, va), "hanya memakai kecepatan orang pertama"),
            (_bagi_pas(besaran, vb), "hanya memakai kecepatan orang kedua"),
            (_bagi_pas(besaran, lawan), "memakai rumus gerak yang keliru")]


def _bangun_jalan(p: Mapping):
    va, vb = p["laju"]
    berhadapan = p["model"] == "berhadapan"
    laju_gabung = va + vb if berhadapan else va - vb
    t = _pasti_bulat(p["besaran"], laju_gabung)
    jarak_a = va * t
    nama_a, nama_b = _nama_p(p)
    jawaban = t if p["tanya"] == "waktu" else jarak_a
    model = p["model"]
    pembuka = (f"{nama_a} dan {nama_b} berjalan saling mendekat dari dua ujung jalan yang berjarak "
               f"{p['besaran']} meter." if berhadapan else
               f"{nama_a} dan {nama_b} berjalan searah. {nama_b} sudah {p['besaran']} meter di depan {nama_a}.")
    tanya = (_TANYA_WAKTU if p["tanya"] == "waktu" else _TANYA_TITIK)[model].format(a=nama_a, b=nama_b)
    teks = (f"{pembuka} {nama_a} berjalan {va} meter per menit, {nama_b} berjalan {vb} meter per menit, "
            f"dan keduanya berangkat bersamaan. {tanya}")
    laju_teks = f"{va} + {vb}" if berhadapan else f"{va} − {vb}"
    langkah = [
        f"Setiap menit jarak {'keduanya' if berhadapan else nama_a + ' ke ' + nama_b} berkurang "
        f"{laju_teks} = {laju_gabung} meter.",
        f"Waktu = jarak : laju gabungan = {p['besaran']} : {laju_gabung} = {t} menit.",
    ]
    if p["tanya"] == "titik":
        langkah.append(f"Jarak dari tempat {nama_a} berangkat = {va} × {t} = {jarak_a} meter.")
    return teks, langkah, jawaban, _kandidat_jalan(p, t, jarak_a)


def _bangun_keran(p: Mapping):
    r1, r2 = p["laju"]
    volume = p["besaran"]
    t = _pasti_bulat(volume, r1 + r2)
    teks = ("Sebuah kolam kosong diisi dua keran sekaligus. "
            f"Keran pertama mengalirkan {r1} liter per menit dan keran kedua {r2} liter per menit. "
            f"Volume kolam {volume} liter. Berapa menit sampai kolam penuh?")
    langkah = [
        f"Dua keran bersama mengisi {r1} + {r2} = {r1 + r2} liter per menit.",
        f"Waktu = volume : laju = {volume} : {r1 + r2} = {t} menit.",
    ]
    kandidat = [
        (volume, "menyebut volume kolam, bukan waktu"),
        (r1 + r2, "menyebut laju gabungan, bukan waktu"),
        (r1 * t, "menghitung air keran pertama saja"),
        (r2 * t, "menghitung air keran kedua saja"),
        (_bagi_pas(volume, r1), "hanya memakai laju keran pertama"),
        (_bagi_pas(volume, r2), "hanya memakai laju keran kedua"),
    ]
    return teks, langkah, t, kandidat


def _bangun_kecepatan_kerja(p: Mapping) -> C.SoalLomba:
    bangun = _bangun_keran if p["model"] == "keran" else _bangun_jalan
    teks, langkah, jawaban, kandidat = bangun(p)
    kunci = str(jawaban)
    return D.soal("kecepatan_kerja", p, TOPIK, C.JENIS_PG, _KECEPATAN_TINGKAT, teks, kunci,
                  D.ambil_pengecoh(kunci, _pengecoh_bulat(kandidat)), langkah)


KELUARGA = (
    D.Keluarga("umur_rantai", TOPIK, C.JENIS_ISIAN, _UMUR_TINGKAT, (2, 3, 4, 5, 6),
               _sampler_umur_rantai, _bangun_umur_rantai, _verifikator_umur_rantai),
    D.Keluarga("jumlah_selisih", TOPIK, C.JENIS_PG, _JUMLAH_TINGKAT, (2, 3, 4),
               _sampler_jumlah_selisih, _bangun_jumlah_selisih, _verifikator_jumlah_selisih),
    D.Keluarga("ayam_kelinci", TOPIK, C.JENIS_ISIAN, _AYAM_TINGKAT, (2, 3, 4, 5, 6),
               _sampler_ayam_kelinci, _bangun_ayam_kelinci, _verifikator_ayam_kelinci),
    D.Keluarga("kerja_mundur", TOPIK, C.JENIS_ISIAN, _KERJA_TINGKAT, (2, 3, 4, 5, 6),
               _sampler_kerja_mundur, _bangun_kerja_mundur, _verifikator_kerja_mundur),
    D.Keluarga("pecahan_sisa", TOPIK, C.JENIS_PG, _PECAHAN_TINGKAT, (5, 6),
               _sampler_pecahan_sisa, _bangun_pecahan_sisa, _verifikator_pecahan_sisa),
    D.Keluarga("rasio_pindah", TOPIK, C.JENIS_PG, _RASIO_TINGKAT, (5, 6),
               _sampler_rasio_pindah, _bangun_rasio_pindah, _verifikator_rasio_pindah),
    D.Keluarga("kecepatan_kerja", TOPIK, C.JENIS_PG, _KECEPATAN_TINGKAT, (5, 6),
               _sampler_kecepatan_kerja, _bangun_kecepatan_kerja, _verifikator_kecepatan_kerja),
)
