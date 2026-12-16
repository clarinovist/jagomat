"""Template SASMO naik kelas (id sasmo_p3..p6_<nama>), bagian c: tumpukan kubus, jaring kubus, tampak kubus.

Gambar tumpukan memakai penggambar kelas 2 (`contest_templates_sasmo_p2_c._svg_tumpukan`), jaring dilipat dengan pelipat 3 dimensi yang sama. Kelas
2 tidak disentuh; di sini denah lebih besar, tumpukan lebih tinggi, dan pertanyaan lebih beragam. Verifikator memakai
himpunan sel kubus (menghitung sisi terbuka, proyeksi, penembakan sinar) atau melipat jaring yang benar-benar tergambar.
"""
from __future__ import annotations

import dataclasses
from typing import Dict, List, Mapping, Sequence, Set, Tuple

import contest_core as C
import contest_sasmo_dasar as D
import contest_svg_common as G
import contest_svg_geometry as V
import design_tokens as T
from contest_templates_sasmo_naik_a import KELAS_ATAS
from contest_templates_sasmo_p2 import _pengecoh_angka, _tunggal
from contest_templates_sasmo_p2_b import _sebut
from contest_templates_sasmo_p2_c import (_GAMBAR, _JARING, _bangun_jaring_kubus, _bersebelahan, _kekurangan, _lipat,
                                          _segaris_terpisah_satu, _sel_kubus, _svg_jaring, _svg_tumpukan, _transformasi)

_MAKS_SVG_TUMPUKAN = 36000   # C.MAKS_UKURAN_SVG = 40000
_LAPIS = ("paling bawah", "kedua", "ketiga", "keempat", "kelima")
# (baris, kolom, tinggi maksimum) per kelas
_DENAH = {3: ((3, 3), (3, 3), 3), 4: ((3, 4), (3, 4), 4), 5: ((4, 4), (4, 4), 4), 6: ((4, 4), (4, 4), 5)}
_PELUANG_KOSONG = 0.3
_MIN_TUMPUKAN = 6


def _denah_acak(rng, kelas: int) -> List[List[int]]:
    """Denah tinggi[baris][kolom], pojok belakang di (0, 0); tinggi tidak naik ke arah pengamat (baris/kolom bertambah)."""
    (b0, b1), (k0, k1), tmaks = _DENAH[kelas]
    baris, kolom = rng.randint(b0, b1), rng.randint(k0, k1)
    tinggi: List[List[int]] = []
    for i in range(baris):
        satu: List[int] = []
        for j in range(kolom):
            batas = tmaks if i == 0 else tinggi[i - 1][j]
            batas = min(batas, satu[j - 1]) if j else batas
            terendah = tmaks - 1 if (i, j) == (0, 0) else (0 if rng.random() < _PELUANG_KOSONG else min(1, batas))
            satu.append(rng.randint(min(terendah, batas), batas))
        tinggi.append(satu)
    return tinggi


def _tumpukan_terisi(tinggi: Sequence[Sequence[int]]) -> int:
    return sum(1 for baris in tinggi for h in baris if h)


def _periksa_gambar(tinggi: Sequence[Sequence[int]]) -> None:
    if _tumpukan_terisi(tinggi) < _MIN_TUMPUKAN:
        raise C.ParameterTidakSah("tumpukan terlalu sedikit")
    if len(_svg_tumpukan(tinggi)) > _MAKS_SVG_TUMPUKAN:
        raise C.ParameterTidakSah("gambar terlalu besar")


# --- tumpukan_kubus: hitung kubus pada gambar tumpukan isometrik (isian, geometri, bergambar) ------------------------

_MODEL_TUMPUKAN = {3: ("total", "lengkapi"), 4: ("total", "lengkapi", "lepas"), 5: ("lengkapi", "lepas", "permukaan"),
                   6: ("total", "lepas", "permukaan")}
TINGKAT_TUMPUKAN = {3: 2, 4: 2, 5: 3, 6: 3}


def _terendah_terisi(tinggi: Sequence[Sequence[int]]) -> int:
    return min(h for baris in tinggi for h in baris if h)


def _sampler_tumpukan(rng, kelas: int) -> Dict:
    tinggi = _denah_acak(rng, kelas)
    p = {"kelas": kelas, "tinggi": tinggi, "model": rng.choice(_MODEL_TUMPUKAN[kelas]), "nama": rng.randrange(len(C.NAMA_ANAK))}
    _periksa_gambar(tinggi)
    if p["model"] == "lengkapi" and _kekurangan(tinggi) == 0:
        raise C.ParameterTidakSah("semua tumpukan sudah sama tinggi")
    if p["model"] == "lepas" and sum(h - _terendah_terisi(tinggi) for baris in tinggi for h in baris if h) == 0:
        raise C.ParameterTidakSah("semua tumpukan sudah sama tinggi")
    return p


def _tetangga(i: int, j: int, k: int) -> Tuple[Tuple[int, int, int], ...]:
    return ((i + 1, j, k), (i - 1, j, k), (i, j + 1, k), (i, j - 1, k), (i, j, k + 1), (i, j, k - 1))


def _verifikator_tumpukan(p: Mapping) -> str:
    sel = _sel_kubus(p["tinggi"])
    model = p["model"]
    if model == "total":
        return str(len(sel))
    kolom = {(i, j) for i, j, _ in sel}
    if model == "permukaan":
        return str(sum(1 for s in sel for t in _tetangga(*s) if t not in sel))
    if model == "lengkapi":
        tertinggi = max(k for _, _, k in sel) + 1
        return str(len({(i, j, k) for i, j in kolom for k in range(tertinggi)} - sel))
    terendah = min(sum(1 for (a, b, _) in sel if (a, b) == c) for c in kolom)
    return str(len({s for s in sel if s[2] >= terendah}))


def _langkah_tumpukan(p: Mapping) -> Tuple[int, List[str]]:
    tinggi, model = p["tinggi"], p["model"]
    terisi = [h for baris in tinggi for h in baris if h]
    tertinggi = max(terisi)
    if model == "total":
        lapis = [sum(1 for h in terisi if h > k) for k in range(tertinggi)]
        langkah = [f"Lapisan {_LAPIS[k]} ada {n} kubus (satu untuk tiap tumpukan yang setinggi itu atau lebih)." for k, n in enumerate(lapis)]
        return sum(lapis), langkah + [" + ".join(str(n) for n in lapis) + f" = {sum(lapis)} kubus."]
    if model == "lengkapi":
        kurang = [tertinggi - h for h in terisi]
        return sum(kurang), [f"Tumpukan yang paling tinggi ada {tertinggi} kubus.",
                             "Kekurangan tiap tumpukan: " + ", ".join(str(n) for n in kurang) + ".",
                             " + ".join(str(n) for n in kurang) + f" = {sum(kurang)} kubus lagi."]
    if model == "lepas":
        rendah = min(terisi)
        lebih = [h - rendah for h in terisi]
        return sum(lebih), [f"Tumpukan yang paling rendah (yang tidak kosong) ada {rendah} kubus.",
                            "Kelebihan tiap tumpukan: " + ", ".join(str(n) for n in lebih) + ".",
                            " + ".join(str(n) for n in lebih) + f" = {sum(lebih)} kubus yang diambil."]
    atas, kanan, kiri = _tampak_atas(tinggi), _selisih_kanan(tinggi), _selisih_kiri(tinggi)
    total = 2 * (atas + kanan + kiri)
    return total, [f"Sisi atas yang tampak ada {atas} persegi, dan sisi bawah yang menempel lantai sama banyak.",
                   f"Sisi kanan (hijau muda) ada {kanan} persegi, dan sisi seberangnya di belakang sama banyak.",
                   f"Sisi kiri (biru muda) ada {kiri} persegi, dan sisi seberangnya sama banyak.",
                   f"Seluruhnya 2 × ({atas} + {kanan} + {kiri}) = {total} sisi."]


def _tampak_atas(tinggi: Sequence[Sequence[int]]) -> int:
    return _tumpukan_terisi(tinggi)


def _selisih_kanan(tinggi: Sequence[Sequence[int]]) -> int:
    """Sisi tegak menghadap arah baris bertambah (hijau muda): tinggi tumpukan dikurangi tinggi tumpukan di depannya."""
    return sum(max(0, h - (tinggi[i + 1][j] if i + 1 < len(tinggi) else 0)) for i, baris in enumerate(tinggi) for j, h in enumerate(baris))


def _selisih_kiri(tinggi: Sequence[Sequence[int]]) -> int:
    return sum(max(0, h - (baris[j + 1] if j + 1 < len(baris) else 0)) for baris in tinggi for j, h in enumerate(baris))


def _bangun_tumpukan(p: Mapping) -> C.SoalLomba:
    kunci, langkah = _langkah_tumpukan(p)
    awal = (f"{D.nama_anak(p)} menyusun kubus-kubus kecil yang sama besar seperti pada gambar. Semua kubus bertumpuk "
            "rapat dari lantai: tidak ada kubus yang melayang dan tidak ada ruang kosong yang tersembunyi di bawah "
            "atau di belakang tumpukan.")
    tanya = {"total": "Berapa banyak kubus seluruhnya? Kubus yang tertutup tetap dihitung.",
             "lengkapi": "Berapa kubus lagi yang diperlukan agar semua tumpukan yang ada setinggi tumpukan yang paling tinggi?",
             "lepas": "Berapa kubus yang harus diambil dari atas agar semua tumpukan yang ada setinggi tumpukan yang paling rendah?",
             "permukaan": "Seluruh permukaan luar tumpukan itu, termasuk bagian bawah yang menempel lantai, dicat. Sisi kubus yang "
                          "menempel pada kubus lain tidak dicat. Berapa banyak sisi kubus kecil yang terkena cat?"}[p["model"]]
    return D.soal("tumpukan_kubus", p, "geometri", C.JENIS_ISIAN, TINGKAT_TUMPUKAN[p["kelas"]], f"{awal} {tanya}", str(kunci), (),
                  langkah, svg=_svg_tumpukan(p["tinggi"]))


# --- tampak_kubus: tampak atas/depan/samping atau kubus yang tidak terlihat dari gambar tumpukan (isian, geometri) -----

_MODEL_TAMPAK = {3: ("atas", "depan", "samping"), 4: ("atas", "depan", "samping", "tak_terlihat"),
                 5: ("depan", "samping", "tak_terlihat", "jumlah_tampak"), 6: ("tak_terlihat", "jumlah_tampak", "depan", "samping")}
TINGKAT_TAMPAK = {3: 2, 4: 2, 5: 3, 6: 3}
_ARAH_TEKS = {"depan": "tepat dari depan, yaitu dari sisi berwarna hijau muda (sisi kanan gambar)",
              "samping": "tepat dari samping, yaitu dari sisi berwarna biru muda (sisi kiri gambar)"}
_SKALA_SINAR = 4   # koordinat dikali 4 agar titik cuplikan sinar bilangan bulat dan tidak jatuh di batas kubus


def _proyeksi_set(sel: Set[Tuple[int, int, int]], hilang: int) -> int:
    """Banyak persegi pada bayangan sel kubus bila satu sumbu dibuang (0: baris -> tampak samping, 1: kolom -> depan, 2: atas)."""
    return len({tuple(v for n, v in enumerate(s) if n != hilang) for s in sel})


def _sinar_terhalang(sel: Set[Tuple[int, int, int]], titik: Tuple[int, int, int], batas: int) -> bool:
    """Sinar dari titik (koordinat x4) ke arah pengamat (1, 1, 1): terhalang bila melewati sel kubus lain."""
    for langkah in range(1, 2 * batas + 3, 2):
        sel_lewat = tuple((v + langkah) // _SKALA_SINAR for v in titik)
        if sel_lewat in sel:
            return True
    return False


def _tak_terlihat(sel: Set[Tuple[int, int, int]]) -> int:
    batas = 1 + max(max(s) for s in sel)
    hitung = 0
    for i, j, k in sel:
        pusat = ((4 * i + 4, 4 * j + 2, 4 * k + 2), (4 * i + 2, 4 * j + 4, 4 * k + 2), (4 * i + 2, 4 * j + 2, 4 * k + 4))
        if all(_sinar_terhalang(sel, t, batas) for t in pusat):
            hitung += 1
    return hitung


def _sampler_tampak(rng, kelas: int) -> Dict:
    tinggi = _denah_acak(rng, kelas)
    p = {"kelas": kelas, "tinggi": tinggi, "model": rng.choice(_MODEL_TAMPAK[kelas]), "nama": rng.randrange(len(C.NAMA_ANAK))}
    _periksa_gambar(tinggi)
    if int(_verifikator_tampak(p)) < 3:
        raise C.ParameterTidakSah("jawaban terlalu kecil")
    return p


def _verifikator_tampak(p: Mapping) -> str:
    sel, model = _sel_kubus(p["tinggi"]), p["model"]
    if model == "atas":
        return str(_proyeksi_set(sel, 2))
    if model == "depan":
        return str(_proyeksi_set(sel, 0))
    if model == "samping":
        return str(_proyeksi_set(sel, 1))
    if model == "jumlah_tampak":
        return str(sum(_proyeksi_set(sel, sumbu) for sumbu in range(3)))
    return str(_tak_terlihat(sel))


def _tersembunyi_per_tumpukan(tinggi: Sequence[Sequence[int]]) -> List[Tuple[int, int, int]]:
    """(baris, kolom, banyak) untuk tumpukan yang punya kubus tertutup: min(tinggi - 1, tinggi di depan kanan, tinggi di depan kiri)."""
    hasil = []
    for i, baris in enumerate(tinggi):
        for j, h in enumerate(baris):
            kanan = tinggi[i + 1][j] if i + 1 < len(tinggi) else 0
            kiri = baris[j + 1] if j + 1 < len(baris) else 0
            banyak = max(0, min(h - 1, kanan, kiri))
            if banyak:
                hasil.append((i, j, banyak))
    return hasil


def _langkah_tampak(p: Mapping) -> Tuple[int, List[str]]:
    tinggi, model = p["tinggi"], p["model"]
    kolom = range(len(tinggi[0]))
    per_kolom = [max(baris[j] for baris in tinggi) for j in kolom]
    per_baris = [max(baris) for baris in tinggi]
    atas = _tampak_atas(tinggi)
    if model == "atas":
        isi = [sum(1 for h in baris if h) for baris in tinggi]
        return atas, ["Dari atas, tiap tumpukan yang tidak kosong tampak sebagai satu persegi.",
                      "Banyak tumpukan tiap baris (dari belakang): " + ", ".join(str(n) for n in isi) + ".",
                      " + ".join(str(n) for n in isi) + f" = {atas} persegi."]
    depan = ["Dari depan, tiap kolom tampak setinggi tumpukan yang paling tinggi di kolom itu: " + ", ".join(str(n) for n in per_kolom) + ".",
             " + ".join(str(n) for n in per_kolom) + f" = {sum(per_kolom)} persegi."]
    samping = ["Dari samping, tiap baris tampak setinggi tumpukan yang paling tinggi di baris itu: " + ", ".join(str(n) for n in per_baris) + ".",
               " + ".join(str(n) for n in per_baris) + f" = {sum(per_baris)} persegi."]
    if model == "depan":
        return sum(per_kolom), depan
    if model == "samping":
        return sum(per_baris), samping
    if model == "jumlah_tampak":
        total = atas + sum(per_kolom) + sum(per_baris)
        return total, [f"Tampak atas: {atas} persegi.", f"Tampak depan: {sum(per_kolom)} persegi ({' + '.join(str(n) for n in per_kolom)}).",
                       f"Tampak samping: {sum(per_baris)} persegi ({' + '.join(str(n) for n in per_baris)}).",
                       f"Jumlahnya {atas} + {sum(per_kolom)} + {sum(per_baris)} = {total}."]
    bagian = _tersembunyi_per_tumpukan(tinggi)
    total = sum(n for _, _, n in bagian)
    return total, ["Kubus tidak terlihat bila sisi atas, sisi kanan, dan sisi kirinya tertutup kubus lain.",
                   "Pada tiap tumpukan, banyaknya yang tertutup = yang terkecil dari (tinggi − 1), tinggi tumpukan di depan kanan, dan tinggi tumpukan di depan kiri.",
                   "Tumpukan yang punya kubus tertutup: " + "; ".join(f"baris {i + 1} kolom {j + 1}: {n}" for i, j, n in bagian) + ".",
                   " + ".join(str(n) for _, _, n in bagian) + f" = {total} kubus."]


def _bangun_tampak(p: Mapping) -> C.SoalLomba:
    kunci, langkah = _langkah_tampak(p)
    awal = (f"{D.nama_anak(p)} menyusun kubus-kubus kecil yang sama besar seperti pada gambar. Semua kubus bertumpuk "
            "rapat dari lantai: tidak ada kubus yang melayang dan tidak ada ruang kosong yang tersembunyi.")
    tanya = {"atas": "Berapa banyak persegi satuan yang tampak jika tumpukan itu dilihat tepat dari atas? Tiap sisi kubus yang terlihat dihitung satu persegi.",
             "depan": f"Berapa banyak persegi satuan yang tampak jika tumpukan itu dilihat {_ARAH_TEKS['depan']}? Tiap sisi kubus yang terlihat dihitung satu persegi.",
             "samping": f"Berapa banyak persegi satuan yang tampak jika tumpukan itu dilihat {_ARAH_TEKS['samping']}? Tiap sisi kubus yang terlihat dihitung satu persegi.",
             "jumlah_tampak": "Hitung banyak persegi satuan yang tampak dari atas, dari depan (sisi hijau muda), dan dari samping (sisi biru muda). "
                              "Berapa jumlah ketiganya?",
             "tak_terlihat": "Sebuah kubus dikatakan tidak terlihat bila sisi atas, sisi kanan (hijau muda), dan sisi kirinya (biru muda) "
                             "semuanya tertutup kubus lain pada gambar. Berapa banyak kubus yang tidak terlihat?"}[p["model"]]
    return D.soal("tampak_kubus", p, "geometri", C.JENIS_ISIAN, TINGKAT_TAMPAK[p["kelas"]], f"{awal} {tanya}", str(kunci), (),
                  langkah, svg=_svg_tumpukan(p["tinggi"]))


# --- jaring_kubus: sisi berhadapan, pasangan berhadapan, angka pada sisi kubus (PG, geometri, bergambar) ---------------

_MODEL_JARING = {3: ("lawan", "pasangan"), 4: ("lawan", "pasangan", "angka_atas"),
                 5: ("pasangan", "angka_atas", "jumlah_sudut", "jumlah_tegak"), 6: ("angka_atas", "jumlah_sudut", "jumlah_tegak", "pasangan")}
TINGKAT_JARING = {3: 2, 4: 2, 5: 3, 6: 3}
_BANYAK_SISI = 6
_ANGKA_MAKS = 12
_SEL_JARING_ANGKA = 46
_TEPI_JARING = 10


def _sampler_jaring(rng, kelas: int) -> Dict:
    model = rng.choice(_MODEL_JARING[kelas])
    jaring = rng.randrange(len(_JARING))
    p = {"kelas": kelas, "model": model, "jaring": jaring,
         "sel": _transformasi(_JARING[jaring][0], rng.randrange(4), rng.random() < 0.5), "tanya": rng.randrange(_BANYAK_SISI)}
    if model in ("lawan", "pasangan"):
        p["gambar"] = rng.sample(range(len(_GAMBAR)), _BANYAK_SISI)
    else:
        p["angka"] = rng.sample(range(1, _ANGKA_MAKS + 1), _BANYAK_SISI)
    if model == "pasangan":
        p["opsi"] = _opsi_pasangan(rng, p)
    return p


def _opsi_pasangan(rng, p: Mapping) -> List[List[int]]:
    """Satu pasangan berhadapan (dari tabel jaring) dan empat pasangan bersebelahan, semua berupa indeks kotak."""
    berhadapan = [sorted(x) for x in _JARING[p["jaring"]][1]]
    lain = [[i, j] for i in range(_BANYAK_SISI) for j in range(i + 1, _BANYAK_SISI) if [i, j] not in berhadapan]
    return sorted([rng.choice(berhadapan)] + rng.sample(lain, 4))


def _pasangan_berhadapan(sel: Sequence[Sequence[int]]) -> List[Tuple[int, int]]:
    sisi = _lipat(sel)
    return [(i, j) for i in range(_BANYAK_SISI) for j in range(i + 1, _BANYAK_SISI) if sisi[i] ^ 1 == sisi[j]]


def _lawan_dari(sel: Sequence[Sequence[int]], tanya: int) -> int:
    sisi = _lipat(sel)
    return _tunggal([i for i, s in enumerate(sisi) if s == sisi[tanya] ^ 1])


def _sudut_jaring(sel: Sequence[Sequence[int]]) -> List[Tuple[int, int, int]]:
    """Tiga kotak yang bertemu di tiap titik sudut kubus: satu dari tiap pasangan sisi berhadapan."""
    sisi = _lipat(sel)
    kotak = {s: i for i, s in enumerate(sisi)}
    return [(kotak[a], kotak[b], kotak[c]) for a in (0, 1) for b in (2, 3) for c in (4, 5)]


def _label_pasangan(p: Mapping, pasangan: Sequence[int]) -> str:
    nama = [_GAMBAR[g][0] for g in p["gambar"]]
    return f"{nama[pasangan[0]]} dan {nama[pasangan[1]]}"


def _verifikator_jaring(p: Mapping) -> str:
    model, sel = p["model"], p["sel"]
    if model == "lawan":
        return _GAMBAR[p["gambar"][_lawan_dari(sel, p["tanya"])]][0]
    if model == "pasangan":
        lawan = {tuple(x) for x in _pasangan_berhadapan(sel)}
        return _label_pasangan(p, _tunggal([x for x in p["opsi"] if tuple(x) in lawan]))
    angka = p["angka"]
    if model == "angka_atas":
        return str(angka[_lawan_dari(sel, p["tanya"])])
    if model == "jumlah_sudut":
        return str(max(sum(angka[i] for i in s) for s in _sudut_jaring(sel)))
    return str(sum(angka) - angka[p["tanya"]] - angka[_lawan_dari(sel, p["tanya"])])


def _svg_jaring_angka(p: Mapping) -> str:
    isi = []
    for indeks, (baris, kolom) in enumerate(p["sel"]):
        x, y = _TEPI_JARING + kolom * _SEL_JARING_ANGKA, _TEPI_JARING + baris * _SEL_JARING_ANGKA
        sampul = T.GEO_LOMBA_KUNING if indeks == p["tanya"] and p["model"] in ("angka_atas", "jumlah_tegak") else T.GEO_LOMBA_KREM
        isi.append(V.tandai(G.kotak(x, y, _SEL_JARING_ANGKA, _SEL_JARING_ANGKA, isi=sampul), sel=f"{baris},{kolom}"))
        isi.append(V.tandai(G.teks(x + _SEL_JARING_ANGKA / 2, y + _SEL_JARING_ANGKA / 2 + 2, p["angka"][indeks], ukuran=24, tebal=True),
                            angka=p["angka"][indeks]))
    lebar = (max(k for _, k in p["sel"]) + 1) * _SEL_JARING_ANGKA + 2 * _TEPI_JARING
    tinggi = (max(b for b, _ in p["sel"]) + 1) * _SEL_JARING_ANGKA + 2 * _TEPI_JARING
    return G.bungkus("".join(isi), lebar, tinggi, "Jaring kubus yang terdiri dari enam kotak berangka")


def _cara_lawan(sel: Sequence[Sequence[int]], a: int, b: int, nama_a: str, nama_b: str) -> str:
    if _segaris_terpisah_satu(sel, a, b):
        return f"Kotak {nama_a} dan kotak {nama_b} segaris dan terpisah satu kotak, jadi setelah dilipat keduanya berhadapan."
    return (f"Jadikan kotak {nama_a} sebagai alas. Setelah dilipat, tutup di atasnya adalah kotak {nama_b}, "
            f"jadi keduanya berhadapan.")


def _soal_jaring(p: Mapping, teks: str, kunci: str, pengecoh: Sequence[C.Pengecoh], langkah: Sequence[str], svg: str) -> C.SoalLomba:
    return D.soal("jaring_kubus", p, "geometri", C.JENIS_PG, TINGKAT_JARING[p["kelas"]], teks, kunci, pengecoh, langkah, svg=svg)


def _bangun_jaring_pasangan(p: Mapping) -> C.SoalLomba:
    nama = [_GAMBAR[g][0] for g in p["gambar"]]
    berhadapan = {tuple(sorted(x)) for x in _JARING[p["jaring"]][1]}
    benar = _tunggal([x for x in p["opsi"] if tuple(x) in berhadapan])
    kunci = _label_pasangan(p, benar)
    kandidat = [C.Pengecoh(_label_pasangan(p, x), "kotak yang menempel di jaring dikira berhadapan" if _bersebelahan(p["sel"][x[0]], p["sel"][x[1]])
                           else "kotak yang berdekatan di jaring dikira berhadapan") for x in p["opsi"] if x != benar]
    teks = "Jaring kubus di bawah dilipat menjadi sebuah kubus. Setiap kotak bergambar berbeda. Pasangan gambar manakah yang saling berhadapan?"
    langkah = ["Kotak yang saling menempel di jaring menjadi sisi yang bersebelahan setelah dilipat, bukan yang berhadapan.",
               _cara_lawan(p["sel"], benar[0], benar[1], nama[benar[0]], nama[benar[1]]),
               f"Jadi pasangan yang berhadapan adalah {kunci}."]
    return _soal_jaring(p, teks, kunci, D.ambil_pengecoh(kunci, kandidat), langkah, _svg_jaring(p))


def _bangun_jaring_angka(p: Mapping) -> C.SoalLomba:
    sel, angka, model = p["sel"], p["angka"], p["model"]
    lawan = {a: b for a, b in _JARING[p["jaring"]][1]}
    lawan.update({b: a for a, b in _JARING[p["jaring"]][1]})
    tanya = p["tanya"]
    if model == "jumlah_sudut":
        return _bangun_jaring_sudut(p, lawan)
    alas, atas = angka[tanya], angka[lawan[tanya]]
    tetangga = [angka[i] for i in range(_BANYAK_SISI) if i not in (tanya, lawan[tanya])]
    if model == "angka_atas":
        teks = (f"Jaring kubus di bawah berisi angka pada tiap kotak. Jaring dilipat menjadi kubus dengan angka di sisi luar. "
                f"Jika kotak berangka {alas} (kotak kuning) menjadi alas kubus, berapa angka pada sisi atasnya?")
        pengecoh = [(alas, "menjawab angka alasnya sendiri")] + [(n, "sisi yang bersebelahan dengan alas dikira berhadapan") for n in tetangga]
        langkah = ["Sisi atas kubus berhadapan dengan alasnya. Kotak yang saling menempel di jaring menjadi sisi yang bersebelahan, "
                   "bukan yang berhadapan.", _cara_lawan(sel, tanya, lawan[tanya], str(alas), str(atas)),
                   f"Sisi yang berhadapan dengan {alas} berangka {atas}, jadi angka sisi atas adalah {atas}."]
        kunci = atas
    else:
        total = sum(angka)
        teks = (f"Jaring kubus di bawah berisi angka pada tiap kotak. Jaring dilipat menjadi kubus. Jika kotak berangka {alas} "
                f"(kotak kuning) menjadi alas, berapa jumlah angka pada keempat sisi tegaknya?")
        kunci = total - alas - atas
        pengecoh = [(total, "menjumlah semua angka"), (total - alas, "lupa mengurangi angka sisi atas"), (total - atas, "lupa mengurangi angka alas"),
                    (alas + atas, "menjumlah angka alas dan atas saja")]
        langkah = [f"Jumlah semua angka pada jaring: {' + '.join(str(a) for a in angka)} = {total}.",
                   _cara_lawan(sel, tanya, lawan[tanya], str(alas), str(atas)) + f" Angka sisi atas {atas}.",
                   f"Empat sisi tegak: {total} − {alas} − {atas} = {kunci}."]
    pengecoh += [(kunci + 1, "salah hitung satu"), (kunci - 1, "salah hitung satu"), (kunci + 2, "salah hitung dua")]
    return _soal_jaring(p, teks, str(kunci), _pengecoh_angka(kunci, pengecoh), langkah, _svg_jaring_angka(p))


def _bangun_jaring_sudut(p: Mapping, lawan: Mapping) -> C.SoalLomba:
    angka = p["angka"]
    pasangan = sorted({tuple(sorted(x)) for x in _JARING[p["jaring"]][1]})
    jumlah = [sum(angka[i] for i in s) for s in _sudut_dari_tabel(pasangan)]
    kunci = max(jumlah)
    tiga_besar = sum(sorted(angka)[-3:])
    urut = sorted(set(jumlah), reverse=True)
    pengecoh = [(tiga_besar, "menjumlah tiga angka terbesar tanpa memeriksa apakah bertemu di satu titik sudut"),
                (urut[1], "memilih titik sudut yang bukan jumlah terbesar"), (kunci + 1, "salah hitung satu"), (kunci - 1, "salah hitung satu"),
                (urut[-1], "memilih titik sudut dengan jumlah terkecil"), (sum(angka), "menjumlah semua angka"), (kunci + 2, "salah hitung dua")]
    teks = ("Jaring kubus di bawah berisi angka pada tiap kotak. Jaring dilipat menjadi kubus. Tiga sisi bertemu di setiap titik sudut kubus. "
            "Berapa jumlah terbesar angka pada tiga sisi yang bertemu di satu titik sudut?")
    langkah = ["Sisi yang berhadapan tidak pernah bertemu di satu titik sudut: tiap titik sudut memuat satu sisi dari tiap pasangan berhadapan.",
               "Pasangan sisi berhadapan (angka): " + "; ".join(f"{angka[a]} dan {angka[b]}" for a, b in pasangan) + ".",
               f"Dari delapan titik sudut, jumlah terbesar adalah {kunci}."]
    return _soal_jaring(p, teks, str(kunci), _pengecoh_angka(kunci, pengecoh), langkah, _svg_jaring_angka(p))


def _sudut_dari_tabel(pasangan: Sequence[Tuple[int, int]]) -> List[Tuple[int, int, int]]:
    return [(a, b, c) for a in pasangan[0] for b in pasangan[1] for c in pasangan[2]]


def _bangun_jaring(p: Mapping) -> C.SoalLomba:
    if p["model"] == "lawan":
        return dataclasses.replace(_bangun_jaring_kubus(p), tingkat=TINGKAT_JARING[p["kelas"]])
    if p["model"] == "pasangan":
        return _bangun_jaring_pasangan(p)
    return _bangun_jaring_angka(p)


KELUARGA = (
    D.Keluarga("tumpukan_kubus", "geometri", C.JENIS_ISIAN, TINGKAT_TUMPUKAN, KELAS_ATAS, _sampler_tumpukan, _bangun_tumpukan, _verifikator_tumpukan),
    D.Keluarga("jaring_kubus", "geometri", C.JENIS_PG, TINGKAT_JARING, KELAS_ATAS, _sampler_jaring, _bangun_jaring, _verifikator_jaring),
    D.Keluarga("tampak_kubus", "geometri", C.JENIS_ISIAN, TINGKAT_TAMPAK, KELAS_ATAS, _sampler_tampak, _bangun_tampak, _verifikator_tampak),
)
