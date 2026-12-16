"""Gelombang 3 Bank Soal OSN SD (16 Des 2026): 12 jenis soal baru (PG dan isian) dan nama jenis ramah anak.

Kontrak generik per template (1000 seed, verifikator independen) sudah dijaga test_contest_templates. Berkas ini menegakkan
kontrak 200 seed khusus jenis baru, nilai emas dari hitungan tangan, perakitan Latihan/Simulasi OSN-K dan OSN-P, serta
tabel `NAMA_ANAK_LAIN` (satu nama per template bank Level 1, Level 2, OSN-K, dan OSN-P).
"""
from __future__ import annotations

import collections
import json
from itertools import permutations
import random
import re

import pytest

import contest_bank as B
import contest_belajar_nama as N
import contest_core as C
import contest_label_jenis as LJ
import contest_paket as PK
import contest_session as S
import contest_templates

JUMLAH_SEED = 200
VARIAN_MIN = 40               # ruang parameter terkecil jenis baru (jumlah prima) tetap menghasilkan > 80 varian
SEED_RAKIT = range(25)
KELUARGA_BARU = (
    "bil_jumlah_prima", "bil_prima_paritas", "kom_pilih_larang", "kom_duduk_melingkar", "kom_jalur_larang",
    "geo_luas_kisi", "sta_rata_tukar", "ari_persen_dasar", "bil_bagi_bertingkat", "kom_logika_urutan",
    "bil_bulat_negatif", "ari_paket_murah",
)
ID_BARU = tuple(f"osn_{k}{akhir}" for k in KELUARGA_BARU for akhir in ("", "_isian"))
BATAS_NAMA = 24


def _soal(template_id: str, seed: int) -> C.SoalLomba:
    return C.buat_soal(C.ambil(template_id), random.Random(seed))


@pytest.fixture(scope="module")
def sapuan():
    return {i: [_soal(i, seed) for seed in range(JUMLAH_SEED)] for i in ID_BARU}


def test_dua_belas_keluarga_baru_terdaftar_pg_dan_isian_di_bank_osn():
    for keluarga in KELUARGA_BARU:
        pg, isian = C.ambil(f"osn_{keluarga}"), C.ambil(f"osn_{keluarga}_isian")
        assert (pg.jenis, isian.jenis) == (C.JENIS_PG, C.JENIS_ISIAN)
        assert pg.bank == isian.bank == C.BANK_OSN
        assert (pg.topik, pg.tingkat) == (isian.topik, isian.tingkat)
        assert pg.keluarga == isian.keluarga == f"osn_{keluarga}"
        assert pg.topik in C.TOPIK_OSN and 1 <= pg.tingkat <= 3


@pytest.mark.parametrize("template_id", ID_BARU)
def test_dua_ratus_seed_sah_dan_kunci_sama_dengan_verifikator_independen(template_id, sapuan):
    template = C.ambil(template_id)
    for soal in sapuan[template_id]:
        parameter = json.loads(soal.parameter)
        # bangun langsung (tanpa gerbang validasi) supaya kunci salah di pembangun pasti terlihat di sini
        assert template.bangun(parameter).kunci == template.verifikator(parameter), (soal.teks, soal.parameter)
        assert soal.kunci == template.verifikator(parameter)
        assert str(soal.nilai) in soal.pembahasan[-1]


@pytest.mark.parametrize("template_id", ID_BARU)
def test_seed_sama_menghasilkan_soal_sama_dan_varian_cukup(template_id, sapuan):
    assert _soal(template_id, 7) == _soal(template_id, 7)
    varian = {C.tanda_tangan(s) for s in sapuan[template_id]}
    assert len(varian) >= VARIAN_MIN, f"hanya {len(varian)} varian"
    assert len({s.kunci for s in sapuan[template_id]}) >= 3


@pytest.mark.parametrize("template_id", [i for i in ID_BARU if not i.endswith("_isian")])
def test_pengecoh_pg_unik_berlabel_dan_berbeda_dari_kunci(template_id, sapuan):
    for soal in sapuan[template_id]:
        nilai = [p.nilai for p in soal.pengecoh]
        assert len(nilai) == 3 and len(set(nilai + [soal.kunci])) == 4
        assert all(p.kesalahan.strip() for p in soal.pengecoh)
        assert soal.teks.strip() and all(b.strip() for b in soal.pembahasan)


@pytest.mark.parametrize("template_id", [i for i in ID_BARU if i.endswith("_isian")])
def test_isian_tanpa_pengecoh_dan_kunci_bilangan_bulat_positif(template_id, sapuan):
    for soal in sapuan[template_id]:
        assert soal.pengecoh == () and C.angka_sah(soal.kunci, C.BANK_OSN)


def test_pasangan_pg_dan_isian_memakai_parameter_dan_kunci_yang_sama():
    for keluarga in KELUARGA_BARU:
        for seed in range(30):
            pg, isian = _soal(f"osn_{keluarga}", seed), _soal(f"osn_{keluarga}_isian", seed)
            assert (pg.parameter, pg.kunci, pg.teks) == (isian.parameter, isian.kunci, isian.teks)


def test_luas_kisi_menggambar_bangun_svg_sah_dan_teks_memuat_titik_sudut():
    for soal in (_soal("osn_geo_luas_kisi", seed) for seed in range(30)):
        C.validasi_svg(soal.svg)
        assert soal.svg.count("<polygon") == 1 and "(0, " in soal.teks


def test_logika_urutan_yang_ditanya_tidak_disebut_posisinya_dan_butuh_minimal_dua_petunjuk(sapuan):
    semua = list(permutations(range(5)))
    for kunci in ("osn_kom_logika_urutan", "osn_kom_logika_urutan_isian"):
        for soal in sapuan[kunci]:
            p = json.loads(soal.parameter)
            tanya, petunjuk = p["tanya"], p["petunjuk"]
            assert not any(pt[0] == "posisi" and pt[1] == tanya for pt in petunjuk), soal.teks
            for pt in petunjuk:
                posisi = {u.index(tanya) for u in semua if all(_cek(pt, u))}
                assert len(posisi) > 1, (soal.teks, pt)


def _cek(pt, urut):
    """Satu petunjuk dievaluasi sendirian (ditulis ulang di tes, bukan memakai fungsi produksi)."""
    letak = {anak: i + 1 for i, anak in enumerate(urut)}
    jenis, a = pt[0], letak[pt[1]]
    if jenis == "posisi":
        yield a == pt[2]
    elif jenis == "bukan_ujung":
        yield 1 < a < 5
    elif jenis in ("ganjil", "genap"):
        yield (a % 2 == 1) == (jenis == "ganjil")
    else:
        b = letak[pt[2]]
        yield {"langsung_depan": b == a + 1, "depan": a < b, "sebelah": abs(a - b) == 1}[jenis]


def test_rata_tukar_memakai_angka_realistis_berat_20_60_dan_nilai_40_100(sapuan):
    batas = {0: (20, 60), 1: (40, 100)}
    for kunci in ("osn_sta_rata_tukar", "osn_sta_rata_tukar_isian"):
        konteks = set()
        for soal in sapuan[kunci]:
            p = json.loads(soal.parameter)
            bawah, atas = batas[p["konteks"]]
            konteks.add(p["konteks"])
            angka = [p["r"], *p["lama"], *p["baru"], int(soal.kunci)]
            assert all(bawah <= x <= atas for x in angka), (soal.teks, angka)
        assert konteks == {0, 1}


def test_jumlah_prima_menyebut_boleh_sama_dan_berbeda_secara_eksplisit(sapuan):
    for kunci in ("osn_bil_jumlah_prima", "osn_bil_jumlah_prima_isian"):
        for soal in sapuan[kunci]:
            p = json.loads(soal.parameter)
            if p["bentuk"] == 0:
                assert "Kedua bilangan boleh sama" in soal.teks
                setengah = p["n"] // 2
                if setengah > 1 and all(setengah % d for d in range(2, setengah)):   # N = p + p dengan p prima
                    assert "boleh sama" in " ".join(soal.pembahasan)
            else:
                assert "berbeda" in soal.teks


# --- nilai emas dari hitungan tangan (bukan dari keluaran program) ----------------------------------------

def _kunci(keluarga: str, parameter: dict) -> str:
    template = C.ambil(f"osn_{keluarga}")
    return template.bangun(parameter).kunci


NILAI_EMAS = [
    ("bil_jumlah_prima", {"bentuk": 0, "n": 30}, "3"),        # 7+23, 11+19, 13+17
    ("bil_jumlah_prima", {"bentuk": 0, "n": 56}, "3"),        # 3+53, 13+43, 19+37
    ("bil_jumlah_prima", {"bentuk": 1, "n": 12}, "6"),        # 5, 7, 8, 9, 10, 12
    ("bil_jumlah_prima", {"bentuk": 2, "n": 20}, "2"),        # 2+5+13, 2+7+11
    ("bil_prima_paritas", {"bentuk": 0, "k": 4, "n": 22, "tanya": 2}, "7"),     # a = 5, b = 2
    ("bil_prima_paritas", {"bentuk": 0, "k": 4, "n": 22, "tanya": 0}, "5"),
    ("bil_prima_paritas", {"bentuk": 1, "m": 12, "tanya": 0}, "4"),             # kartu 2 dengan 3, 5, 7, 11
    ("bil_prima_paritas", {"bentuk": 1, "m": 12, "tanya": 1}, "6"),             # dua dari empat prima ganjil
    ("bil_prima_paritas", {"bentuk": 2, "n": 9}, "14"),                         # 2 x 7
    ("kom_pilih_larang", {"bentuk": 0, "n": 6, "k": 4, "nama": 0}, "9"),        # 15 - 6
    ("kom_pilih_larang", {"bentuk": 1, "n": 6, "k": 4, "nama": 0}, "7"),        # 6 + 1
    ("kom_duduk_melingkar", {"bentuk": 0, "n": 5, "nama": 0}, "24"),
    ("kom_duduk_melingkar", {"bentuk": 1, "n": 5, "nama": 0}, "12"),
    ("kom_duduk_melingkar", {"bentuk": 2, "n": 5, "nama": 0}, "12"),
    ("kom_duduk_melingkar", {"bentuk": 2, "n": 4, "nama": 0}, "2"),
    ("kom_jalur_larang", {"bentuk": 0, "kanan": 2, "atas": 2, "x": 1, "y": 1, "nama": 0}, "2"),   # 6 - 4
    ("kom_jalur_larang", {"bentuk": 1, "kanan": 2, "atas": 2, "x": 1, "y": 1, "nama": 0}, "4"),   # 2 x 2
    ("kom_jalur_larang", {"bentuk": 0, "kanan": 4, "atas": 5, "x": 2, "y": 4, "nama": 0}, "81"),  # 126 - 45
    ("geo_luas_kisi", {"lebar": 7, "tinggi": 7, "potong": [[0, "takik", 2, 3]]}, "43"),          # 49 - 6
    ("geo_luas_kisi", {"lebar": 7, "tinggi": 7, "potong": [[2, "serong", 4, 2]]}, "45"),         # 49 - 4
    ("geo_luas_kisi", {"lebar": 8, "tinggi": 9, "potong": [[0, "serong", 3, 1], [1, "takik", 2, 3],
                                                           [3, "serong", 1, 3]]}, "63"),        # 72 - 1,5 - 6 - 1,5
    ("sta_rata_tukar", {"bentuk": 0, "konteks": 0, "n": 5, "r": 49, "lama": [44, 51], "baru": [55, 55], "nama": 0}, "52"),
    ("sta_rata_tukar", {"bentuk": 1, "konteks": 1, "n": 5, "r": 49, "lama": [44], "baru": [59], "nama": 0}, "44"),
    ("sta_rata_tukar", {"bentuk": 0, "konteks": 1, "n": 4, "r": 80, "lama": [70], "baru": [58], "nama": 0}, "77"),
    ("ari_persen_dasar", {"bentuk": 0, "dasar": 1000, "p": 75, "q": 60}, "600"),
    ("ari_persen_dasar", {"bentuk": 1, "ton": 3, "p": 20, "benda": 0}, "2400"),
    ("ari_persen_dasar", {"bentuk": 2, "dasar": 1000, "p": 75, "q": 60}, "1000"),
    ("bil_bagi_bertingkat", {"a": 4, "b": 6, "c": 7, "tanya": 0}, "9667"),
    ("bil_bagi_bertingkat", {"a": 5, "b": 4, "c": 3, "tanya": 1}, "1002"),       # AB = 10, ABC = 100, ABCD = 1002
    ("kom_logika_urutan", {"anak": [0, 1, 2, 3, 4], "tanya": 2,
                           "petunjuk": [["posisi", 0, 1], ["posisi", 3, 5], ["langsung_depan", 1, 2], ["depan", 4, 1]]}, "4"),
    ("kom_logika_urutan", {"anak": [0, 1, 2, 3, 4], "tanya": 4,
                           "petunjuk": [["posisi", 0, 1], ["posisi", 3, 5], ["langsung_depan", 1, 2], ["depan", 4, 1]]}, "2"),
    ("bil_bulat_negatif", {"bentuk": 0, "awal": -10, "langkah": [9, -2, 6]}, "13"),
    ("bil_bulat_negatif", {"bentuk": 1, "awal": -3, "langkah": [8, -2, 4]}, "7"),
    ("bil_bulat_negatif", {"bentuk": 2, "awal": -35, "langkah": [50, -20, 40], "nama": 0}, "35"),
    ("ari_paket_murah", {"n": 27, "satuan": 4, "kecil": 5, "harga_kecil": 18, "besar": 10, "harga_besar": 33,
                         "barang": 0, "nama": 0}, "92"),
]


@pytest.mark.parametrize("keluarga, parameter, harapan", NILAI_EMAS,
                         ids=[f"{k}-{i}" for i, (k, _, _) in enumerate(NILAI_EMAS)])
def test_nilai_emas_dari_hitungan_tangan_pembangun_dan_verifikator_sepakat(keluarga, parameter, harapan):
    template = C.ambil(f"osn_{keluarga}")
    assert _kunci(keluarga, parameter) == harapan
    assert template.verifikator(parameter) == harapan


def test_logika_urutan_menolak_petunjuk_yang_tidak_menjamin_satu_susunan():
    kurang = {"anak": [0, 1, 2, 3, 4], "tanya": 2, "petunjuk": [["posisi", 0, 1], ["posisi", 3, 5], ["depan", 4, 1]]}
    with pytest.raises(AssertionError):
        C.ambil("osn_kom_logika_urutan").verifikator(kurang)


# --- bank: Latihan dan Simulasi OSN-K dan OSN-P tetap dapat dirakit -------------------------------------------

@pytest.mark.parametrize("bank_id", [B.BANK_OSN_K, B.BANK_OSN_P])
def test_pool_osn_memuat_jenis_baru_sesuai_jenis_bank(bank_id):
    jenis = C.JENIS_PG if bank_id == B.BANK_OSN_K else C.JENIS_ISIAN
    ada = {t.id for t in B.pool(bank_id)}
    assert {i for i in ID_BARU if C.ambil(i).jenis == jenis} <= ada
    assert not ({i for i in ID_BARU if C.ambil(i).jenis != jenis} & ada)


@pytest.mark.parametrize("bank_id, jumlah, jumlah_isian", [(B.BANK_OSN_K, 30, 5), (B.BANK_OSN_P, 20, 5)])
def test_dua_puluh_lima_seed_simulasi_dirakit_tanpa_gagal(bank_id, jumlah, jumlah_isian):
    pool = B.pool(bank_id)
    terpakai = set()
    for seed in SEED_RAKIT:
        sesi = S.rakit_sesi(seed, pool, frozenset(), mode=PK.MODE_SIMULASI, jumlah_isian=jumlah_isian)
        assert len(sesi.butir) == jumlah
        terpakai |= {b.soal.template_id for b in sesi.butir}
    assert terpakai & set(ID_BARU), "jenis baru tidak pernah terpilih oleh perakit"


@pytest.mark.parametrize("bank_id", [B.BANK_OSN_K, B.BANK_OSN_P])
def test_dua_puluh_lima_seed_latihan_dirakit_tanpa_gagal(bank_id):
    pool = B.pool(bank_id)
    for seed in SEED_RAKIT:
        sesi = S.rakit_sesi(seed, pool, frozenset(), mode=PK.MODE_LATIHAN, jumlah_isian=2)
        assert len(sesi.butir) == 10
        assert set(collections.Counter(b.soal.topik for b in sesi.butir).values()) == {2}


# --- label Guru ---------------------------------------------------------------------------------------------

def test_jenis_baru_punya_label_guru_berawalan_osn_dan_isian_bertanda():
    for template_id in ID_BARU:
        label = LJ.LABEL_JENIS[template_id]
        assert label.startswith("OSN: ") and len(label) <= 60 and "_" not in label
        assert label.endswith("(isian)") == template_id.endswith("_isian")


# --- nama jenis ramah anak -----------------------------------------------------------------------------------

def _bank_nama():
    """Template tiap bank yang wajib bernama: seluruh bank Level 1 dan Level 2 serta pool OSN-K dan OSN-P."""
    return {
        C.BANK_LEVEL_1: contest_templates.katalog(C.BANK_LEVEL_1),
        C.BANK_LEVEL_2: contest_templates.katalog(C.BANK_LEVEL_2),
        B.BANK_OSN_K: B.pool(B.BANK_OSN_K),
        B.BANK_OSN_P: B.pool(B.BANK_OSN_P),
        "pool_level_2": B.pool(B.BANK_LEVEL_2),
    }


def test_setiap_template_keempat_bank_punya_nama_dan_tidak_ada_kunci_tak_terdaftar():
    wajib = set()
    for nama_bank, templat in _bank_nama().items():
        assert templat, nama_bank
        for t in templat:
            assert t.id in N.NAMA_ANAK_LAIN, f"{nama_bank}: {t.id} belum bernama"
            wajib.add(t.id)
    assert set(N.NAMA_ANAK_LAIN) == wajib, sorted(set(N.NAMA_ANAK_LAIN) ^ wajib)


def test_nama_anak_memenuhi_aturan_bentuk():
    for template_id, nama in N.NAMA_ANAK_LAIN.items():
        assert nama == nama.strip() and nama, template_id
        assert len(nama) <= BATAS_NAMA, (template_id, nama, len(nama))
        assert "/" not in nama, (template_id, nama)
        assert not re.search(r"osn", nama, re.IGNORECASE), (template_id, nama)
        assert "isian" not in nama.lower() and "(" not in nama, (template_id, nama)
        assert "_" not in nama, (template_id, nama)


def test_nama_unik_per_bank_kecuali_pasangan_pg_dan_isian_sekeluarga():
    for nama_bank, templat in _bank_nama().items():
        per_nama = collections.defaultdict(list)
        for t in templat:
            per_nama[N.NAMA_ANAK_LAIN[t.id]].append(t)
        for nama, kelompok in per_nama.items():
            if len(kelompok) == 1:
                continue
            keluarga = {t.keluarga for t in kelompok}
            jenis = sorted(t.jenis for t in kelompok)
            assert len(keluarga) == 1 and "" not in keluarga and jenis == [C.JENIS_ISIAN, C.JENIS_PG] \
                or len(kelompok) == 1, f"{nama_bank}: nama kembar {nama!r}: {[t.id for t in kelompok]}"


def test_pasangan_pg_isian_sekeluarga_memakai_nama_sama():
    for keluarga in KELUARGA_BARU:
        assert N.NAMA_ANAK_LAIN[f"osn_{keluarga}"] == N.NAMA_ANAK_LAIN[f"osn_{keluarga}_isian"]
    for template_id in N.NAMA_ANAK_LAIN:
        if template_id.startswith("osn_") and template_id.endswith("_isian"):
            assert N.NAMA_ANAK_LAIN[template_id] == N.NAMA_ANAK_LAIN[template_id[: -len("_isian")]]
