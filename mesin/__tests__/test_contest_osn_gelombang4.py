"""Gelombang 4 Bank Soal OSN SD (17 Des 2026): simbol dalam tabel, luas permukaan paling kecil, logika dua kelompok,
logika lima bilangan, dan hasil bilangan negatif.

Kontrak generik per template dijaga test_contest_templates dan nama jenis dijaga test_contest_osn_gelombang3. Berkas ini memegang
kontrak 200 seed, nilai emas hitungan tangan, gambar yang dibaca ulang, dan kebenaran pembahasan.
"""
from __future__ import annotations

import json
import random
import re
from functools import lru_cache
from itertools import combinations, permutations

import pytest

import contest_bank as B
import contest_core as C
import contest_label_jenis as LJ
import contest_paket as PK
import contest_session as S
import contest_templates_osn_lain4 as A
import contest_templates_osn_logika4 as L

SEED = range(200)
VARIAN_MIN = 40
BERISIAN = ("kom_simbol_tabel", "geo_permukaan_min", "kom_logika_nilai")
HANYA_PG = ("kom_logika_kelompok", "bil_hasil_negatif")
ID_BARU = tuple(f"osn_{k}{akhir}" for k in BERISIAN for akhir in ("", "_isian")) + tuple(f"osn_{k}" for k in HANYA_PG)


@lru_cache(maxsize=None)
def _semua(template_id):
    return tuple(C.buat_soal(C.ambil(template_id), random.Random(seed)) for seed in SEED)


def _param(soal):
    return json.loads(soal.parameter)


def test_terdaftar_di_bank_osn_dan_versi_isian_hanya_untuk_kunci_bilangan():
    for template_id in ID_BARU:
        t = C.ambil(template_id)
        assert t.bank == C.BANK_OSN and t.topik in C.TOPIK_OSN and LJ.LABEL_JENIS[template_id].startswith("OSN: ")
        assert len(LJ.LABEL_JENIS[template_id]) <= 60
        assert LJ.LABEL_JENIS[template_id].endswith("(isian)") == template_id.endswith("_isian")
    assert not {f"osn_{k}_isian" for k in HANYA_PG} & set(C.REGISTRY)


@pytest.mark.parametrize("template_id", ID_BARU)
def test_kunci_sama_dengan_verifikator_pengecoh_unik_dan_bervariasi(template_id):
    t = C.ambil(template_id)
    for soal in _semua(template_id):
        C.validasi_soal(soal, C.BANK_OSN)
        assert t.bangun(_param(soal)).kunci == t.verifikator(_param(soal)) == soal.kunci, soal.teks
        assert soal.kunci in soal.pembahasan[-1]
        if soal.jenis == C.JENIS_PG:
            assert len({soal.kunci} | {x.nilai for x in soal.pengecoh}) == 4 and all(x.kesalahan.strip() for x in soal.pengecoh)
    assert C.buat_soal(t, random.Random(7)) == _semua(template_id)[7]
    varian = {C.kanonik({k: v for k, v in _param(s).items() if k != "anak"}) for s in _semua(template_id)}
    assert len(varian) >= VARIAN_MIN


NILAI_EMAS = [
    # lingkaran 10, segitiga 8, persegi 5: baris 28 + 23 + 21 = 72, dikurangi kolom 23 + 23
    ("kom_simbol_tabel", {"model": "jumlah", "simbol": [0, 1, 2], "tabel": [[0, 0, 1], [1, 2, 0], [2, 1, 1]],
                          "jumlah": [28, 23, 21, 23, 23, None], "tanya": 5}, "26"),
    ("kom_simbol_tabel", {"model": "nilai", "simbol": [0, 1, 2], "tabel": [[0, 0, 0], [0, 1, 1], [2, 0, 1]],
                          "jumlah": [12, 18, 20, None, None, None], "tanya": 2}, "9"),       # 4, lalu 7, lalu 20 - 4 - 7
    ("geo_permukaan_min", {"model": "kubus", "n": 12, "s": 1}, "32"),                        # 3 x 2 x 2
    ("geo_permukaan_min", {"model": "kubus", "n": 8, "s": 3}, "216"),                        # 24 x 9
    ("geo_permukaan_min", {"model": "selisih", "n": 8, "s": 1}, "10"),                       # 34 - 24
    ("geo_permukaan_min", {"model": "kotak", "k": 2, "ukuran": [4, 3, 2], "benda": 0}, "80"),     # 104 - 24
    ("geo_permukaan_min", {"model": "kotak", "k": 3, "ukuran": [4, 3, 2], "benda": 0}, "108"),    # 156 - 48
    ("geo_permukaan_min", {"model": "kotak", "k": 4, "ukuran": [4, 3, 2], "benda": 0}, "128"),    # 208 - 80, susunan 2 x 2
    ("geo_permukaan_min", {"model": "kotak", "k": 4, "ukuran": [10, 9, 1], "benda": 0}, "332"),   # 4 tumpuk: 10 x 9 x 4
    ("kom_logika_kelompok", {"n": 5, "k": 2, "anak": [7, 5, 0, 2, 3], "tempat": 0,
                             "petunjuk": [["beda_dua", 3, 2, 4], ["beda_dua", 1, 0, 2]]}, "Budi dan Doni"),
    ("kom_logika_nilai", {"bilangan": [10, 13, 20, 31, 40], "anak": [0, 1, 2, 3, 4], "benda": 0, "tanya": [4],
                          "petunjuk": [["selisih", 0, 1, 9], ["jumlah", 2, 1, 41], ["lebih", 3, 4, 0]]}, "13"),
    ("bil_hasil_negatif", {"model": "akhir", "latar": 0, "awal": -3, "langkah": [8, -10]}, "-5 derajat Celsius"),
    ("bil_hasil_negatif", {"model": "semula", "latar": 1, "awal": -2, "langkah": [6, -3]}, "lantai -2"),
    ("bil_hasil_negatif", {"model": "akhir", "latar": 2, "awal": 4, "langkah": [-9, 3]}, "bilangan -2"),
]


@pytest.mark.parametrize("keluarga, parameter, harapan", NILAI_EMAS, ids=[f"{k}-{i}" for i, (k, _, _) in enumerate(NILAI_EMAS)])
def test_nilai_emas_dari_hitungan_tangan(keluarga, parameter, harapan):
    t = C.ambil(f"osn_{keluarga}")
    assert t.bangun(parameter).kunci == harapan == t.verifikator(parameter)


# --- simbol dalam tabel --------------------------------------------------------------------------------------------

def test_simbol_tabel_gambar_dan_teks_memuat_isi_dan_jumlah_yang_sama():
    model = set()
    for soal in _semua("osn_kom_simbol_tabel"):
        p = _param(soal)
        model.add(p["model"])
        C.validasi_svg(soal.svg)
        assert "data-" not in C.tanpa_atribut_data(soal.svg)
        gambar = {(int(i), int(j)): int(s) for i, j, s in re.findall(r'data-simbol="(\d),(\d),(\d)"', soal.svg)}
        assert gambar == {(i, j): s for i, b in enumerate(p["tabel"]) for j, s in enumerate(b)}
        tulisan = re.findall(r"<text[^>]*>([^<]+)</text>", soal.svg)
        assert [x for x in tulisan if x != "?"] == [str(x) for x in p["jumlah"] if x is not None]
        assert tulisan.count("?") == (p["model"] == "jumlah")
        for i, baris in enumerate(p["tabel"]):
            assert f"baris {i + 1}: {', '.join(A._SIMBOL[p['simbol'][s]] for s in baris)}" in soal.teks
    assert model == {"jumlah", "nilai"}


def test_simbol_tabel_model_nilai_hanya_memuat_jumlah_yang_diperlukan():
    for soal in _semua("osn_kom_simbol_tabel"):
        p = _param(soal)
        if p["model"] == "nilai":
            assert sum(x is not None for x in p["jumlah"]) == 3 == len(soal.pembahasan)
    ganda = {"model": "nilai", "simbol": [0, 1, 2], "tabel": [[0, 0, 0], [0, 1, 2], [2, 1, 0]], "jumlah": [12, 20, None, None, None, None],
             "tanya": 1}
    with pytest.raises(AssertionError):
        A._verifikator_simbol(ganda)


# --- luas permukaan paling kecil ---------------------------------------------------------------------------------------

def test_permukaan_min_semua_model_muncul_dan_susunan_kubus_lengkap():
    assert {(_param(s)["model"], _param(s).get("k")) for s in _semua("osn_geo_permukaan_min")} == {
        ("kubus", None), ("selisih", None), ("kotak", 2), ("kotak", 3), ("kotak", 4)}
    for n in A._KUBUS_SATUAN:
        assert sorted(A._balok(n)) == sorted({tuple(sorted((a, b, n // (a * b)), reverse=True)) for a in range(1, n + 1)
                                              for b in range(1, n + 1) if n % (a * b) == 0})


# --- logika dua kelompok ------------------------------------------------------------------------------------------------

def _cek_kelompok(pt, satu):
    jenis, a, *lain = pt
    if jenis in ("pertama", "kedua"):
        return (a in satu) == (jenis == "pertama")
    return all(((a in satu) == (b in satu)) == (jenis == "sama") for b in lain)


def test_logika_kelompok_tunggal_tanpa_petunjuk_mubazir_dan_pengecoh_melanggar_petunjuk_yang_disebut():
    for soal in _semua("osn_kom_logika_kelompok"):
        p = _param(soal)
        nama = [C.NAMA_ANAK[i] for i in p["anak"]]

        def cocok(petunjuk):
            return [set(s) for s in combinations(range(p["n"]), p["k"]) if all(_cek_kelompok(pt, s) for pt in petunjuk)]
        assert len(cocok(p["petunjuk"])) == 1
        assert all(len(cocok([x for x in p["petunjuk"] if x != pt])) > 1 for pt in p["petunjuk"])
        assert {n for n in nama if n in soal.kunci} == {nama[i] for i in cocok(p["petunjuk"])[0]}
        for pengecoh in soal.pengecoh:
            satu = {i for i, n in enumerate(nama) if n in pengecoh.nilai}
            langgar = {i for i, pt in enumerate(p["petunjuk"], start=1) if not _cek_kelompok(pt, satu)}
            assert len(satu) == p["k"] and langgar == {int(x) for x in re.findall(r"\((\d)\)", pengecoh.kesalahan)} and langgar


# --- logika lima bilangan -----------------------------------------------------------------------------------------------

def _cek_nilai(pt, v):
    jenis, a, b, x = pt
    urut = sorted(v)
    return {"lebih": v[a] > v[b], "selisih": v[a] == v[b] + x, "jumlah": v[a] + v[b] == x, "ganjil": v[a] % 2 == 1, "genap": v[a] % 2 == 0,
            "bukan_terbanyak": v[a] != urut[-1], "bukan_tersedikit": v[a] != urut[0]}[jenis]


def test_logika_nilai_tunggal_tanpa_petunjuk_mubazir_dan_jawaban_isian_tidak_terbatas_satu_sampai_lima():
    kunci = set()
    for soal in _semua("osn_kom_logika_nilai_isian"):
        p = _param(soal)
        semua = list(permutations(p["bilangan"]))

        def cocok(petunjuk):
            return [v for v in semua if all(_cek_nilai(pt, v) for pt in petunjuk)]
        assert len(set(p["bilangan"])) == 5 and len(cocok(p["petunjuk"])) == 1
        for pt in p["petunjuk"]:
            assert len(cocok([x for x in p["petunjuk"] if x != pt])) > 1
            assert len({sum(v[i] for i in p["tanya"]) for v in cocok([pt])}) > 1      # tidak terbaca dari satu petunjuk
        kunci.add(int(soal.kunci))
    assert min(kunci) > 5 and len(kunci) >= 40


# --- hasil bilangan negatif ----------------------------------------------------------------------------------------------

def test_hasil_negatif_tanda_jawaban_tidak_bisa_ditebak_dan_pilihan_memuat_kedua_tanda():
    negatif = 0
    for soal in _semua("osn_bil_hasil_negatif"):
        pilihan = [int(re.search(r"-?\d+", x).group()) for x in [soal.kunci] + [y.nilai for y in soal.pengecoh]]
        assert len(set(pilihan)) == 4 and pilihan[0] != 0 and soal.nilai is None
        assert any(x < 0 for x in pilihan) and any(x >= 0 for x in pilihan)
        negatif += pilihan[0] < 0
    assert 0.5 * len(SEED) < negatif < 0.9 * len(SEED)
    assert {(_param(s)["model"], _param(s)["latar"]) for s in _semua("osn_bil_hasil_negatif")} == {
        (m, i) for m in ("akhir", "semula") for i in range(len(L._LATAR_NEGATIF))}


# --- perakitan ------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("bank_id, jumlah, mode, isian", [
    (B.BANK_OSN_K, 30, PK.MODE_SIMULASI, 5), (B.BANK_OSN_P, 20, PK.MODE_SIMULASI, 5), (B.BANK_OSN_K, 10, PK.MODE_LATIHAN, 2),
    (B.BANK_OSN_P, 10, PK.MODE_LATIHAN, 2)])
def test_sesi_osn_tetap_terakit_dan_memakai_jenis_baru(bank_id, jumlah, mode, isian):
    pool, terpakai = B.pool(bank_id), set()
    for seed in range(40):
        sesi = S.rakit_sesi(seed, pool, frozenset(), mode=mode, jumlah_isian=isian)
        assert len(sesi.butir) == jumlah
        terpakai |= {b.soal.template_id for b in sesi.butir}
    assert terpakai & set(ID_BARU)
