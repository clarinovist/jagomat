"""Bank SASMO kelas 2 (`sasmo_p2`): isi katalog, batas materi, dan perakit kelas 2."""
import random

import pytest

import contest_core as C
import contest_sasmo_dasar as D
import contest_session_sasmo as R
import contest_templates_sasmo as S
import contest_templates_sasmo_p2 as P2

JENIS_BARU = {"persamaan_lambang", "pola_berulang", "jarak_tiang", "urutan_baris", "konversi_satuan",
              "sarang_merpati"}
NAIK_KELAS = {"persamaan_lambang", "pola_berulang", "urutan_baris"}   # sudah juga di kelas 3-6 (test_contest_sasmo_naik_kelas.py)
TIDAK_DI_P2 = {"digit_hilang", "digit_terakhir", "teleskopik", "pecahan_sisa", "rasio_pindah", "kecepatan_kerja",
               "luas_arsir", "cara_bayar", "logika_jujur"}
SEED = range(60)


def _nama(template):
    return D.nama_jenis(template.id)


def test_katalog_kelas_2_memuat_jenis_baru_dan_tanpa_jenis_kelas_atas():
    nama = {_nama(t) for t in S.katalog(2)}
    assert JENIS_BARU <= nama
    assert not nama & TIDAK_DI_P2
    assert all(t.bank == "sasmo_p2" for t in S.katalog(2))


def test_jenis_baru_yang_belum_naik_kelas_hanya_di_kelas_2():
    for kelas in D.KELAS:
        if kelas == 2:
            continue
        assert not {_nama(t) for t in S.katalog(kelas)} & (JENIS_BARU - NAIK_KELAS)


def test_kelas_2_cukup_template_per_tingkat_dan_topik():
    pool = S.katalog(2)
    for tingkat in (1, 2, 3):
        assert sum(1 for t in pool if t.tingkat == tingkat) >= 5
    for topik in {t.topik for t in pool}:
        assert sum(1 for t in pool if t.topik == topik) >= R.MIN_PER_TOPIK


@pytest.mark.parametrize("template", S.katalog(2), ids=lambda t: t.id)
def test_soal_kelas_2_tanpa_pecahan_dan_angka_kecil(template):
    for seed in SEED:
        soal = D.buat_soal(template, random.Random(seed))
        assert "/" not in soal.kunci
        if soal.kunci.isdigit():
            assert int(soal.kunci) <= C.rentang_nilai(template.bank)[1]


def test_wajib_a_kelas_2_urutan_baris_dan_cermin():
    assert R.wajib_a(2) == ("urutan_baris", "putar_cermin")
    assert R.wajib_a(3) == R.WAJIB_A
    pool = S.katalog(2)
    for seed in range(15):
        a = R.rakit_simulasi(seed, pool).butir[:15]
        assert {"urutan_baris", "putar_cermin"} <= {_nama_butir(x) for x in a}


def _nama_butir(butir):
    return D.nama_jenis(butir.soal.template_id)


def test_urutan_baris_posisi_yang_ditanya_tidak_disebut_langsung():
    for seed in SEED:
        try:
            p = P2._sampler_urutan_baris(random.Random(seed), 2)
        except C.ParameterTidakSah:
            continue
        urut = P2._cocok_baris(p["petunjuk"])
        assert len(urut) == 1
        assert ["posisi", urut[0][p["tanya"]], p["tanya"]] not in p["petunjuk"]


def test_sarang_merpati_verifikator_menghitung_kasus_terburuk():
    p = {"kelas": 2, "isi": [4, 7], "model": "dua_warna", "warna": 1, "benda": "bola"}
    assert P2._verifikator_sarang_merpati(p) == "6"
    p = {"kelas": 2, "isi": [9, 9, 5], "model": "sama_dua", "warna": 0, "benda": "bola"}
    assert P2._verifikator_sarang_merpati(p) == "4"


def test_jarak_tiang_tiga_model_berbeda():
    dasar = {"kelas": 2, "jarak": 5, "panjang": 60, "benda": "pohon"}
    hasil = {m: P2._verifikator_jarak_tiang({**dasar, "model": m}) for m in ("kedua_ujung", "tanpa_ujung", "melingkar")}
    assert hasil == {"kedua_ujung": "13", "tanpa_ujung": "11", "melingkar": "12"}
