"""Jenis SASMO yang naik ke kelas 3-6 dan jenis baru: sah, kunci = verifikator, deterministik, bervariasi, gambar cocok data.

Naik kelas (kelas 3-6, kelas 2 tak berubah): persamaan_lambang, pola_berulang, susun_bilangan, urutan_baris, antrean, teka_kisi,
tumpukan_kubus, jaring_kubus. Baru: tanda_hilang (kelas 2-6), persen_cerita dan campuran (kelas 5-6), tampak_kubus (kelas 3-6).
Selain kontrak umum (200 seed per template), tiap jenis diperiksa dengan cara yang tidak dipakai pembangun: contoh buatan tangan,
gambar SVG dibaca ulang, kalimat dihitung dari teksnya, atau rumus alternatif.
"""
import itertools
import json
import random
import re
from functools import lru_cache
from fractions import Fraction

import pytest

import contest_belajar as B
import contest_core as C
import contest_sasmo_dasar as D
import contest_session_sasmo as R
import contest_templates_sasmo as S
import contest_templates_sasmo_baru as Z
import contest_templates_sasmo_naik_a as NA
import contest_templates_sasmo_naik_b as NB
import contest_templates_sasmo_naik_c as NC
import contest_templates_sasmo_p2_c as K
import design_tokens as T

SEED = range(200)
ATAS = (3, 4, 5, 6)
NAIK = ("persamaan_lambang", "pola_berulang", "susun_bilangan", "urutan_baris", "antrean", "teka_kisi", "tumpukan_kubus", "jaring_kubus")
# nama -> (kelas, topik, jenis)
BARU = {"tanda_hilang": ((2, 3, 4, 5, 6), "aritmetika", C.JENIS_PG), "persen_cerita": ((5, 6), "soal_cerita", C.JENIS_PG),
        "campuran": ((5, 6), "soal_cerita", C.JENIS_ISIAN), "tampak_kubus": (ATAS, "geometri", C.JENIS_ISIAN)}
TOPIK_JENIS_NAIK = {"persamaan_lambang": ("aritmetika", C.JENIS_PG), "pola_berulang": ("nonrutin", C.JENIS_PG),
                    "susun_bilangan": ("aritmetika", C.JENIS_ISIAN), "urutan_baris": ("nonrutin", C.JENIS_PG),
                    "antrean": ("nonrutin", C.JENIS_PG), "teka_kisi": ("nonrutin", C.JENIS_ISIAN),
                    "tumpukan_kubus": ("geometri", C.JENIS_ISIAN), "jaring_kubus": ("geometri", C.JENIS_PG)}
KASUS = [(n, k) for n in NAIK for k in ATAS] + [(n, k) for n, (kelas, _, _) in BARU.items() for k in kelas]
PAKAI_GAMBAR = {"tumpukan_kubus", "jaring_kubus", "teka_kisi", "tampak_kubus"}
WARNA_SAH = {T.GEO_LOMBA_MERAH, T.GEO_LOMBA_BIRU, T.GEO_LOMBA_KUNING, T.GEO_LOMBA_HIJAU, T.GEO_LOMBA_HIJAU_MUDA,
             T.GEO_LOMBA_KREM, T.GEO_LOMBA_BIRU_MUDA, T.GEO_LOMBA_GARIS, T.GEO_LOMBA_LATAR}
BATAS_TEKS = 600
TEMPLATE = {t.id: t for t in S.katalog()}


def _tid(nama, kelas):
    return f"sasmo_p{kelas}_{nama}"


@lru_cache(maxsize=None)
def _soal_semua(nama, kelas):
    t = TEMPLATE[_tid(nama, kelas)]
    return tuple(D.buat_soal(t, random.Random(seed)) for seed in SEED)


def _param(soal):
    return json.loads(soal.parameter)


def _ambil(nama, kelas, filter_model=None):
    hasil = [s for s in _soal_semua(nama, kelas) if filter_model is None or _param(s).get("model") == filter_model]
    return hasil


# --- kontrak umum ----------------------------------------------------------------------------------------------

def test_katalog_memuat_jenis_naik_kelas_dan_jenis_baru_di_kelas_yang_benar():
    for nama in NAIK:
        assert all(_tid(nama, k) in TEMPLATE for k in (2,) + ATAS), nama
    for nama, (kelas, _, _) in BARU.items():
        ada = {k for k in D.KELAS if _tid(nama, k) in TEMPLATE}
        assert ada == set(kelas), (nama, ada)
    # suku terakhir = jenis langka 17 Des 2026 (angka terbalik; pewarnaan peta kelas 3-5; jadwal kelas 3-4)
    assert len(S.katalog(2)) == 33 + 1 and len(S.katalog(3)) == 23 + 8 + 2 + 3 and len(S.katalog(4)) == 23 + 8 + 2 + 3
    assert len(S.katalog(5)) == 26 + 8 + 4 + 2 and len(S.katalog(6)) == 27 + 8 + 4 + 1


def test_kelas_2_tidak_menerima_jenis_baru_selain_tanda_hilang():
    assert {"persen_cerita", "campuran", "tampak_kubus"}.isdisjoint({D.nama_jenis(t.id) for t in S.katalog(2)})
    assert {"persen_cerita", "campuran"}.isdisjoint({D.nama_jenis(t.id) for t in S.katalog(3) + S.katalog(4)})


@pytest.mark.parametrize("nama, kelas", KASUS)
def test_metadata_kunci_sama_dengan_verifikator_dan_soal_sah(nama, kelas):
    t = TEMPLATE[_tid(nama, kelas)]
    topik, jenis = TOPIK_JENIS_NAIK[nama] if nama in NAIK else BARU[nama][1:]
    assert (t.topik, t.jenis, t.bank) == (topik, jenis, f"sasmo_p{kelas}") and t.tingkat in C.TINGKAT
    assert C.REGISTRY[t.id].id == t.id and C.REGISTRY[t.id].jenis == jenis and t.keluarga == f"sasmo_k_{nama}"
    for seed, soal in zip(SEED, _soal_semua(nama, kelas)):
        D.validasi_soal(soal)
        p = _param(soal)
        assert p["kelas"] == kelas and (soal.topik, soal.jenis, soal.tingkat) == (topik, jenis, t.tingkat)
        assert t.verifikator(p) == soal.kunci, (seed, soal.teks)
        assert soal.teks.strip() and len(soal.teks) <= BATAS_TEKS and 1 <= len(soal.pembahasan) <= C.MAKS_LANGKAH
        assert all(baris.strip() for baris in soal.pembahasan)


@pytest.mark.parametrize("nama, kelas", KASUS)
def test_deterministik_dan_bervariasi_minimal_40(nama, kelas):
    t = TEMPLATE[_tid(nama, kelas)]
    semua = _soal_semua(nama, kelas)
    assert all(D.buat_soal(t, random.Random(seed)) == semua[seed] for seed in (0, 7, 99, 199))
    assert len({C.tanda_tangan(s) for s in semua}) >= 40


@pytest.mark.parametrize("nama, kelas", KASUS)
def test_isian_0_sampai_9999_dan_pg_lima_pilihan_berlabel_unik(nama, kelas):
    for soal in _soal_semua(nama, kelas):
        if soal.jenis == C.JENIS_ISIAN:
            assert soal.pengecoh == () and 0 <= int(soal.kunci) <= 9999
            continue
        pilihan = [soal.kunci] + [x.nilai for x in soal.pengecoh]
        assert len(pilihan) == 5 and len(set(pilihan)) == 5 and soal.kunci not in [x.nilai for x in soal.pengecoh]
        assert all(x.kesalahan.strip() for x in soal.pengecoh)
        if soal.kunci.isdigit():
            assert all(x.isdigit() and 0 <= int(x) <= 9999 for x in pilihan)


def test_tingkat_naik_atau_tetap_per_kelas_dan_ada_di_ketiga_tingkat():
    for kelas in D.KELAS:
        assert {t.tingkat for t in S.katalog(kelas)} == {1, 2, 3}


def test_label_guru_dan_nama_ramah_anak_jenis_baru_unik_di_tiap_kelas():
    label = S.label_per_id()
    for nama in BARU:
        assert nama in S.LABEL_JENIS and nama in B.NAMA_ANAK_SASMO
        assert all(label[_tid(nama, k)].startswith(f"SASMO P{k}: ") and len(label[_tid(nama, k)]) <= 60 for k in BARU[nama][0])
    for kelas in D.KELAS:
        nama_anak = [B.nama_jenis(t.id) for t in S.katalog(kelas)]
        assert len(set(nama_anak)) == len(nama_anak), kelas
    for nama in BARU:   # nama jenis baru: pendek, tanpa garis miring (nama lama kelas atas memang lebih panjang, bukan lingkup di sini)
        assert len(B.NAMA_ANAK_SASMO[nama]) <= 24 and "/" not in B.NAMA_ANAK_SASMO[nama]
    assert len(set(label.values())) == len(label)


# --- gambar ----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("nama, kelas", [(n, k) for n, k in KASUS if n in PAKAI_GAMBAR])
def test_svg_sah_warna_token_aria_tanpa_angka_dan_ukuran_aman(nama, kelas):
    ukuran = 0
    for soal in _soal_semua(nama, kelas):
        assert soal.svg, (nama, kelas)   # validasi_svg("") lolos, jadi gambar harus ada
        C.validasi_svg(soal.svg)
        assert set(re.findall(r'(?:fill|stroke)="(#[0-9a-fA-F]+)"', soal.svg)) <= WARNA_SAH
        assert not re.search(r"[0-9]", re.search(r'aria-label="([^"]*)"', soal.svg).group(1))
        assert "data-" not in C.tanpa_atribut_data(soal.svg)
        ukuran = max(ukuran, len(soal.svg))
    assert ukuran < C.MAKS_UKURAN_SVG - 3000


@pytest.mark.parametrize("kelas", (3, 6))
def test_svg_jenis_bergambar_kelas_3_dan_6_lolos_validasi_untuk_semua_model(kelas):
    for nama in ("tumpukan_kubus", "jaring_kubus", "teka_kisi", "tampak_kubus"):
        model = {_param(s).get("model") for s in _soal_semua(nama, kelas)}
        assert all(C.validasi_svg(s.svg) is None for s in _soal_semua(nama, kelas)), nama
        assert len(model) >= 2 or nama == "teka_kisi"


# --- tanda_hilang ----------------------------------------------------------------------------------------------

def _hitung_kalimat(teks):
    a, b, c, hasil = map(int, re.search(r"(\d+) □ (\d+) □ (\d+) = (\d+)", teks).groups())
    return a, b, c, hasil


def _nilai(a, b, c, t1, t2):
    py = {"+": "+", "−": "-", "×": "*"}
    return eval(f"{a}{py[t1]}{b}{py[t2]}{c}")   # noqa: S307  (angka dari regex, tanda dari tabel; eval memakai prioritas × asli Python)


@pytest.mark.parametrize("kelas", (2, 3, 4, 5, 6))
def test_tanda_hilang_tepat_satu_pasangan_benar_dihitung_dari_teks(kelas):
    for soal in _soal_semua("tanda_hilang", kelas):
        a, b, c, hasil = _hitung_kalimat(soal.teks)
        tanda = ("+", "−") if kelas == 2 else ("+", "−", "×")
        benar = [(x, y) for x in tanda for y in tanda if _nilai(a, b, c, x, y) == hasil]
        assert len(benar) == 1
        assert soal.kunci == f"{benar[0][0]} lalu {benar[0][1]}"
        for pengecoh in soal.pengecoh:
            if pengecoh.nilai == "Tidak ada yang benar":
                continue
            x, y = pengecoh.nilai.split(" lalu ")
            assert _nilai(a, b, c, x, y) != hasil
        if kelas == 2:
            assert "×" not in soal.teks and "Tidak ada yang benar" in [x.nilai for x in soal.pengecoh]
            assert {x.nilai for x in soal.pengecoh} - {"Tidak ada yang benar"} == {f"{x} lalu {y}" for x in tanda for y in tanda} - {soal.kunci}


def test_tanda_hilang_kelas_atas_memakai_kali_dan_menyebut_urutan_operasi():
    for kelas in ATAS:
        semua = _soal_semua("tanda_hilang", kelas)
        assert any("×" in s.kunci for s in semua) and all("Perkalian dikerjakan lebih dulu" in s.teks for s in semua)


def test_tanda_hilang_contoh_tangan_dan_penolakan_pasangan_ganda():
    p = {"kelas": 3, "angka": [8, 3, 2], "tanda": ["+", "×"], "hasil": 14}
    assert Z._verifikator_tanda(p) == "+ lalu ×" and Z._bangun_tanda(p).kunci == "+ lalu ×"
    ganda = {"kelas": 2, "angka": [6, 6, 6], "tanda": ["+", "−"], "hasil": 6}   # + − dan − + sama-sama 6
    with pytest.raises(C.ParameterTidakSah):
        Z._verifikator_tanda(ganda)


# --- persamaan_lambang -----------------------------------------------------------------------------------------

def test_persamaan_lambang_contoh_tangan_dan_ketunggalan():
    p = {"kelas": 4, "model": "lambang", "buah": [0, 1, 2], "tanya": [1, 1, 1], "batas": 25, "koef": [[2, 0, 0], [1, 3, 0], [0, 2, 1]],
         "hasil": [10, 17, 11]}
    assert NA._solusi_lambang(p) == [(5, 4, 3)] and NA._verifikator_lambang(p) == "12" and NA._bangun_lambang(p).kunci == "12"
    rusak = {**p, "koef": [[2, 0, 0], [1, 0, 0], [0, 0, 1]], "hasil": [10, 5, 3]}   # y tidak ditentukan
    with pytest.raises(C.ParameterTidakSah):
        NA._verifikator_lambang(rusak)


def test_persamaan_lambang_ketiga_persamaan_cocok_dengan_teks_dan_timbangan_memakai_gram():
    for kelas in ATAS:
        for soal in _soal_semua("persamaan_lambang", kelas):
            p = _param(soal)
            x, y, z = NA._tunggal(NA._solusi_lambang(p))
            assert [sum(c * v for c, v in zip(k, (x, y, z))) for k in p["koef"]] == p["hasil"]
            assert ("gram" in soal.teks) == (p["model"] == "timbangan")
        assert {_param(s)["model"] for s in _soal_semua("persamaan_lambang", kelas)} == set(NA._LAMBANG[kelas][3])


# --- pola_berulang ---------------------------------------------------------------------------------------------

def test_pola_berulang_contoh_tangan_tiap_model():
    dasar = {"kelas": 6, "pola": [0, 1, 2], "n": 10}
    assert NA._verifikator_pola({**dasar, "model": "ke_n"}) == "lingkaran" and NA._bangun_pola({**dasar, "model": "ke_n"}).kunci == "lingkaran"
    banyak = {**dasar, "model": "banyak", "bentuk": 0}
    assert NA._verifikator_pola(banyak) == "4" == NA._bangun_pola(banyak).kunci
    jumlah = {"kelas": 6, "model": "jumlah", "pola": [3, 1, 4], "n": 10}
    assert NA._verifikator_pola(jumlah) == "27" == NA._bangun_pola(jumlah).kunci   # 3 pola penuh (24) + 3
    kali = {**dasar, "model": "kali_ke", "bentuk": 1, "n": 4}
    assert NA._verifikator_pola(kali) == "11" == NA._bangun_pola(kali).kunci
    ganda = {"kelas": 6, "model": "ganda", "pola": [0, 1], "warna": [0, 1, 2], "n": 5}
    assert NA._verifikator_pola(ganda) == "biru lingkaran" == NA._bangun_pola(ganda).kunci   # suku ke-5: warna ke-(4 mod 3)=biru, bentuk ke-(4 mod 2)=lingkaran


def test_pola_berulang_pola_tidak_bisa_diperpendek_dan_semua_model_muncul():
    for kelas in ATAS:
        semua = _soal_semua("pola_berulang", kelas)
        assert all(NA._primitif(_param(s)["pola"]) for s in semua)
        assert {_param(s)["model"] for s in semua} == set(NA._MODEL_POLA[kelas])


# --- susun_bilangan --------------------------------------------------------------------------------------------

@pytest.mark.parametrize("pakai, model, harapan", [
    (3, "terbesar", "742"), (3, "terkecil", "204"), (3, "genap", "742"), (3, "ganjil", "427"), (3, "selisih", "538"),
    (3, "kelipatan_5", "740"), (3, "kelipatan_3", "720"), (3, "terkecil_genap", "204"), (3, "banyak_genap", "14"),
    (3, "banyak_ganjil", "4"), (3, "banyak_semua", "18"), (3, "banyak_kelipatan_5", "6"),
    (4, "terbesar", "7420"), (4, "terkecil", "2047"), (4, "banyak_semua", "18")])
def test_susun_bilangan_contoh_tangan_kartu_4_0_7_2(pakai, model, harapan):
    p = {"kelas": 6, "kartu": [4, 0, 7, 2], "pakai": pakai, "model": model, "nama": 0}
    assert NA._verifikator_susun(p) == harapan and NA._bangun_susun(p).kunci == harapan


def test_susun_bilangan_empat_kartu_beda_angka_depan_bukan_nol_dan_semua_model_muncul():
    for kelas in ATAS:
        semua = _soal_semua("susun_bilangan", kelas)
        assert all(len(set(_param(s)["kartu"])) == 4 and "tidak boleh 0" in s.teks for s in semua)
        assert {_param(s)["model"] for s in semua} == set(NA._MODEL_SUSUN[kelas])
        assert {_param(s)["pakai"] for s in semua} == set(NA._PAKAI_SUSUN[kelas])
    for s in _ambil("susun_bilangan", 6, "kelipatan_3"):
        assert int(s.kunci) % 3 == 0


# --- urutan_baris ----------------------------------------------------------------------------------------------

def test_urutan_baris_dua_penulisan_petunjuk_sepakat_dan_urutan_tunggal():
    rng = random.Random(5)
    for _ in range(300):
        n = rng.choice((6, 7))
        q = rng.sample(range(n), n)   # q[anak] = posisi
        urut = sorted(range(n), key=lambda a: q[a])
        a, b, c = rng.sample(range(n), 3)
        for k in (["tepat_depan", a, b, 0], ["lebih_depan", a, b, 0], ["posisi", a, rng.randrange(n), 0], ["bukan_ujung", a, 0, 0],
                  ["sebelah", a, b, 0], ["antara", a, b, c], ["jarak", a, b, rng.randrange(n - 1)]):
            assert NB._benar_posisi(q, k, n) == NB._benar_urutan(urut, k), (k, urut)
    for kelas in ATAS:
        for soal in _soal_semua("urutan_baris", kelas):
            p = _param(soal)
            n = len(p["nama"])
            assert n == NB._BANYAK_ANAK[kelas] and len(set(p["nama"])) == n and sorted(p["urut"]) == list(range(n))
            assert all(NB._benar_urutan(p["urut"], k) for k in p["petunjuk"]) and len(p["petunjuk"]) >= 3
            assert len({tuple(k) for k in p["petunjuk"]}) == len(p["petunjuk"])


def test_urutan_baris_pertanyaan_tidak_disebut_langsung_di_petunjuk():
    for kelas in ATAS:
        for soal in _soal_semua("urutan_baris", kelas):
            p = _param(soal)
            jenis, x, _ = p["tanya"]
            posisi = {(k[1], k[2]) for k in p["petunjuk"] if k[0] == "posisi"}
            if jenis == "siapa":
                assert (p["urut"][x], x) not in posisi
            if jenis == "urutan":
                assert x not in {a for a, _ in posisi}


@pytest.mark.parametrize("kelas", ATAS)
def test_urutan_baris_pengecoh_nomor_urut_dan_banyak_di_antara_dalam_rentang_masuk_akal(kelas):
    n = NB._BANYAK_ANAK[kelas]
    for soal in _soal_semua("urutan_baris", kelas):
        jenis = _param(soal)["tanya"][0]
        if jenis == "siapa":
            continue
        nilai = [int(soal.kunci)] + [int(x.nilai) for x in soal.pengecoh]
        batas = range(1, n + 1) if jenis == "urutan" else range(0, n - 1)
        assert all(v in batas for v in nilai), (jenis, nilai)


@pytest.mark.parametrize("kelas", ATAS)
def test_urutan_baris_tiap_petunjuk_dibutuhkan_dan_paling_banyak_enam(kelas):
    n = NB._BANYAK_ANAK[kelas]
    semua = list(itertools.permutations(range(n)))
    for soal in _soal_semua("urutan_baris", kelas):
        petunjuk = _param(soal)["petunjuk"]
        assert NB._MIN_PETUNJUK_BARIS <= len(petunjuk) <= 6
        for i in range(len(petunjuk)):   # tanpa petunjuk ke-i, jawaban tidak lagi tunggal
            sisa = petunjuk[:i] + petunjuk[i + 1:]
            assert sum(1 for u in semua if all(NB._benar_urutan(u, k) for k in sisa)) > 1, (i, petunjuk)


def test_urutan_baris_petunjuk_lemah_untuk_pasangan_yang_sama_dibuang():
    urut = [0, 1, 2, 3, 4, 5]
    petunjuk = [["posisi", 0, 0, 0], ["lebih_depan", 0, 1, 0], ["tepat_depan", 1, 2, 0], ["posisi", 2, 2, 0],
                ["tepat_depan", 2, 3, 0], ["tepat_depan", 3, 4, 0], ["tepat_depan", 4, 5, 0]]
    assert all(NB._benar_urutan(urut, k) for k in petunjuk)
    sisa = NB._buang_mubazir(petunjuk, 6)
    assert ["lebih_depan", 0, 1, 0] not in sisa and len(sisa) < len(petunjuk)
    assert NB._banyak_cocok(sisa, 6) == 1


# --- antrean ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("p, harapan", [
    ({"model": "depan_belakang", "a": 40, "b": 25}, "64"), ({"model": "di_depan_di_belakang", "a": 30, "b": 55}, "86"),
    ({"model": "antara_depan", "a": 12, "b": 40}, "27"), ({"model": "antara_total", "a": 20, "b": 30, "n": 70}, "20"),
    ({"model": "gabung", "arah": "depan", "n1": 45, "n2": 38, "a": 7}, "52"),
    ({"model": "gabung", "arah": "belakang", "n1": 45, "n2": 38, "a": 7}, "45"),
    ({"model": "keluar_masuk", "n": 60, "a": 25, "k": 8, "m": 13}, "49"), ({"model": "sisip", "a": 10, "b": 30, "k": 6}, "25"),
    ({"model": "dua_orang", "a": 30, "b": 22, "m": 9}, "61")])
def test_antrean_contoh_tangan_dan_simulasi_barisan(p, harapan):
    p = {"kelas": 6, "nama": [0, 1], "b": 0, **p}
    assert NB._verifikator_antrean(p) == harapan
    assert NB._bangun_antrean(p).kunci == harapan


def test_antrean_semua_model_muncul_dan_kesalahan_klasik_jadi_pengecoh():
    for kelas in ATAS:
        semua = _soal_semua("antrean", kelas)
        assert {_param(s)["model"] for s in semua} == set(NB._MODEL_ANTREAN[kelas])
    for soal in _ambil("antrean", 6, "keluar_masuk"):
        p = _param(soal)
        assert str(p["n"] - p["a"] + p["m"]) in {x.nilai for x in soal.pengecoh}   # lupa menghitung anak itu sendiri


_POLA_DUA_ORANG = re.compile(r"(\w+) berada di urutan ke-(\d+) dari depan dan (\w+) di urutan ke-(\d+) dari belakang\. "
                             r"Di antara \1 dan \3 ada (\d+) anak\.")
_POLA_LEBIH_DEPAN = re.compile(r"(\w+) berdiri lebih depan daripada (\w+)\.")


def _panjang_antrean_dari_teks(teks):
    """Semua banyak anak yang cocok dengan angka DAN syarat susunan di teks soal (brute force, tanpa verifikator)."""
    angka = _POLA_DUA_ORANG.search(teks)
    assert angka, teks
    n0, a, n1, b, m = angka[1], int(angka[2]), angka[3], int(angka[4]), int(angka[5])
    syarat = _POLA_LEBIH_DEPAN.search(teks)   # posisi kecil = lebih depan
    hasil = []
    for n in range(max(a, b), a + b + m + 10):
        posisi = {n0: a - 1, n1: n - b}
        if posisi[n0] == posisi[n1] or abs(posisi[n0] - posisi[n1]) - 1 != m:
            continue
        if syarat is None or posisi[syarat[1]] < posisi[syarat[2]]:
            hasil.append(n)
    return hasil


@pytest.mark.parametrize("kelas", (5, 6))
def test_antrean_dua_orang_hanya_satu_jawaban_menurut_teks_soal(kelas):
    t = TEMPLATE[_tid("antrean", kelas)]
    soal_antrean = (D.buat_soal(t, random.Random(seed)) for seed in range(1500))
    semua = [s for s in soal_antrean if _param(s)["model"] == "dua_orang"]
    assert len(semua) >= 100
    for soal in semua:
        assert _panjang_antrean_dari_teks(soal.teks) == [int(soal.kunci)], soal.teks


# --- teka_kisi -------------------------------------------------------------------------------------------------

def _baca_kisi(svg, n):
    teks = re.findall(r'<text data-nilai="(\d+)" x="([\d.]+)" y="([\d.]+)"', svg)
    kotak = re.findall(r'<rect data-sel="(\d+),(\d+)" x="([\d.]+)" y="([\d.]+)" width="([\d.]+)"', svg)
    nilai = {int(r) * n + int(c): None for r, c, *_ in kotak}
    for v, x, y in teks:
        for r, c, rx, ry, lebar in kotak:
            if float(rx) < float(x) < float(rx) + float(lebar) and float(ry) < float(y) < float(ry) + float(lebar):
                nilai[int(r) * n + int(c)] = int(v)
    return [nilai[i] for i in range(n * n)], re.search(r'data-tanya="1"', svg)


@pytest.mark.parametrize("kelas", ATAS)
def test_teka_kisi_gambar_dibaca_ulang_jumlah_baris_kolom_sama(kelas):
    for soal in _soal_semua("teka_kisi", kelas):
        p = _param(soal)
        n = p["n"]
        tampil, tanya = _baca_kisi(soal.svg, n)
        assert tanya is not None and n == NB._KISI[kelas][0] and len(tampil) == n * n
        assert [i for i, v in enumerate(tampil) if v is None] == sorted(p["kosong"] + [p["tanya"]]) or \
            [i for i, v in enumerate(tampil) if v is None] == sorted(p["kosong"])
        lengkap = [p["kisi"][i] if v is None else v for i, v in enumerate(tampil)]
        lengkap[p["tanya"]] = int(soal.kunci)
        assert {sum(lengkap[i] for i in g) for g in NB._garis_kisi(n)} == {p["jumlah"]}
        assert (str(p["jumlah"]) in soal.teks) == p["tampil"] and "?" in soal.teks


def test_teka_kisi_verifikator_menolak_jawaban_tidak_tunggal():
    kisi = [2, 7, 6, 9, 5, 1, 4, 3, 8]
    p = {"kelas": 3, "n": 3, "kisi": kisi, "jumlah": 15, "tampil": False, "kosong": [0, 4, 8], "tanya": 4, "batas": 30}
    with pytest.raises(C.ParameterTidakSah):
        NB._verifikator_kisi(p)
    with pytest.raises(C.ParameterTidakSah):
        NB._deduksi_kisi(p)
    assert NB._verifikator_kisi({**p, "tampil": True}) == "5" and NB._deduksi_kisi({**p, "tampil": True})[0] == 5


# --- tumpukan_kubus dan tampak_kubus ---------------------------------------------------------------------------

def _kubus_dari_svg(svg):
    return {tuple(map(int, t)) for t in re.findall(r'data-kubus="(\d+),(\d+),(\d+)"', svg)}


def _tinggi_dari_sel(sel):
    return {(i, j): sum(1 for a, b, _ in sel if (a, b) == (i, j)) for i, j, _ in sel}


@pytest.mark.parametrize("kelas", ATAS)
def test_tumpukan_gambar_dibaca_ulang_dan_kunci_dari_rumus_lain(kelas):
    for soal in _soal_semua("tumpukan_kubus", kelas):
        p = _param(soal)
        sel = _kubus_dari_svg(soal.svg)
        assert sel == {(i, j, k) for i, b in enumerate(p["tinggi"]) for j, h in enumerate(b) for k in range(h)}
        tinggi = _tinggi_dari_sel(sel)
        assert NC._DENAH[kelas][2] >= max(tinggi.values()) and K._menurun(p["tinggi"]) and len(tinggi) >= NC._MIN_TUMPUKAN
        if p["model"] == "total":
            assert int(soal.kunci) == len(sel)
        elif p["model"] == "lengkapi":
            assert int(soal.kunci) == max(tinggi.values()) * len(tinggi) - len(sel) > 0
        elif p["model"] == "lepas":
            assert int(soal.kunci) == len(sel) - min(tinggi.values()) * len(tinggi) > 0
        else:   # permukaan: 6 sisi tiap kubus dikurangi 2 untuk tiap pasang kubus yang bersebelahan
            pasangan = sum(1 for s in sel for d in ((1, 0, 0), (0, 1, 0), (0, 0, 1)) if tuple(a + b for a, b in zip(s, d)) in sel)
            assert int(soal.kunci) == 6 * len(sel) - 2 * pasangan


def test_tumpukan_dan_tampak_semua_model_muncul_dan_contoh_tangan():
    for kelas in ATAS:
        assert {_param(s)["model"] for s in _soal_semua("tumpukan_kubus", kelas)} == set(NC._MODEL_TUMPUKAN[kelas])
        assert {_param(s)["model"] for s in _soal_semua("tampak_kubus", kelas)} == set(NC._MODEL_TAMPAK[kelas])
    tinggi = [[3, 2], [2, 1]]   # 8 kubus
    for model, harapan in (("total", "8"), ("lengkapi", "4"), ("lepas", "4"), ("permukaan", "28")):   # 28 = 2×4 (atas+bawah) + 20 sisi tegak
        p = {"kelas": 6, "tinggi": tinggi, "model": model, "nama": 0}
        assert NC._verifikator_tumpukan(p) == harapan and NC._bangun_tumpukan(p).kunci == harapan, model
    for model, harapan in (("atas", "4"), ("depan", "5"), ("samping", "5"), ("jumlah_tampak", "14"), ("tak_terlihat", "2")):
        p = {"kelas": 6, "tinggi": tinggi, "model": model, "nama": 0}
        assert NC._verifikator_tampak(p) == harapan and NC._bangun_tampak(p).kunci == harapan, model
    padat = [[4, 3, 2], [3, 3, 2], [2, 2, 2]]
    assert NC._verifikator_tampak({"kelas": 6, "tinggi": padat, "model": "tak_terlihat", "nama": 0}) == "9"   # 3+2+2+2 kubus yang +x, +y, dan +z-nya terisi


@pytest.mark.parametrize("kelas", ATAS)
def test_tampak_kubus_gambar_dibaca_ulang_dan_kunci_dari_aturan_tetangga(kelas):
    for soal in _soal_semua("tampak_kubus", kelas):
        p = _param(soal)
        sel = _kubus_dari_svg(soal.svg)
        assert sel == {(i, j, k) for i, b in enumerate(p["tinggi"]) for j, h in enumerate(b) for k in range(h)}
        atas, depan, samping = ({tuple(v for n, v in enumerate(s) if n != x) for s in sel} for x in (2, 0, 1))
        tertutup = [s for s in sel if all((s[0] + a, s[1] + b, s[2] + c) in sel for a, b, c in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))]
        harapan = {"atas": len(atas), "depan": len(depan), "samping": len(samping), "jumlah_tampak": len(atas) + len(depan) + len(samping),
                   "tak_terlihat": len(tertutup)}[p["model"]]
        assert int(soal.kunci) == harapan >= 3
        if p["model"] in ("depan", "samping"):
            assert "hijau muda" in soal.teks or "biru muda" in soal.teks


# --- jaring_kubus ----------------------------------------------------------------------------------------------

def _angka_jaring(svg):
    sel = [(int(r), int(c)) for r, c in re.findall(r'data-sel="(\d),(\d)"', svg)]
    return sel, [int(a) for a in re.findall(r'data-angka="(\d+)"', svg)]


@pytest.mark.parametrize("kelas", ATAS)
def test_jaring_angka_dan_pasangan_dibaca_ulang_dan_dilipat_ulang(kelas):
    for soal in _soal_semua("jaring_kubus", kelas):
        p = _param(soal)
        sel, angka = _angka_jaring(soal.svg) if "angka" in p else (None, None)
        if p["model"] == "lawan":
            continue
        if p["model"] == "pasangan":
            nama = re.findall(r'data-gambar="(\w+)"', soal.svg)
            berhadapan = {frozenset((nama[i], nama[j])) for i, j in NC._pasangan_berhadapan(p["sel"])}
            semua = [soal.kunci] + [x.nilai for x in soal.pengecoh]
            sah = [x for x in semua if frozenset(x.split(" dan ")) in berhadapan]
            assert sah == [soal.kunci]
            continue
        assert sel == [tuple(x) for x in p["sel"]] and angka == p["angka"] and len(set(angka)) == 6
        sisi = K._lipat(sel)
        lawan = {tuple(sorted((i, j))) for i in range(6) for j in range(6) if sisi[i] ^ 1 == sisi[j]}
        assert len(lawan) == 3
        if p["model"] == "angka_atas":
            assert int(soal.kunci) in {angka[j] for i, j in itertools.permutations(range(6), 2) if tuple(sorted((i, j))) in lawan and i == p["tanya"]}
        if p["model"] == "jumlah_tegak":
            tegak = [angka[i] for i in range(6) if all(i not in pair for pair in lawan if p["tanya"] in pair)]
            assert int(soal.kunci) == sum(tegak) and len(tegak) == 4
        if p["model"] == "jumlah_sudut":
            sudut = [s for s in itertools.combinations(range(6), 3) if all(tuple(sorted(pr)) not in lawan for pr in itertools.combinations(s, 2))]
            assert len(sudut) == 8 and int(soal.kunci) == max(sum(angka[i] for i in s) for s in sudut)


def test_jaring_semua_model_muncul_per_kelas():
    for kelas in ATAS:
        assert {_param(s)["model"] for s in _soal_semua("jaring_kubus", kelas)} == set(NC._MODEL_JARING[kelas])


# --- persen_cerita dan campuran --------------------------------------------------------------------------------

@pytest.mark.parametrize("p, harapan", [
    ({"model": "dari", "n": 800, "r": 25}, "200"), ({"model": "cari_bilangan", "x": 330, "r": 10}, "3300"),
    ({"model": "naik", "n": 1200, "r": 15}, "1380"), ({"model": "turun", "n": 1200, "r": 25}, "900"),
    ({"model": "berapa_persen", "n": 80, "x": 20}, "25"), ({"model": "beruntun", "n": 2000, "r": 20, "s": 25}, "1800"),
    ({"model": "persen_persen", "n": 1600, "r": 25, "s": 50}, "200"), ({"model": "selisih", "n": 400, "r": 25, "n2": 300, "s": 20}, "40")])
def test_persen_cerita_contoh_tangan(p, harapan):
    p = {"kelas": 6, "nama": [0, 1], "barang": 0, **p}
    assert Z._verifikator_persen(p) == harapan == Z._bangun_persen(p).kunci


def test_persen_cerita_uang_dalam_ribu_rupiah_dan_nominal_wajar():
    for kelas in (5, 6):
        batas = Z._UANG_RIBU[kelas]
        for soal in _soal_semua("persen_cerita", kelas):
            p = _param(soal)
            uang = p["model"] in Z._MODEL_UANG
            assert ("ribu" in soal.teks) == uang and ("Rp" in soal.teks) == uang
            assert not re.search(r"Rp\d{1,3}\.\d{3}", soal.teks)
            if uang:
                asli = p["n"] if p["model"] != "cari_bilangan" else int(soal.kunci)
                assert batas[0] <= asli <= batas[1] and "Berapa ribu rupiah" in soal.teks
                assert int(soal.kunci) <= 9 * batas[1]


def test_persen_cerita_semua_langkah_bulat_dan_semua_model_muncul():
    for kelas in (5, 6):
        semua = _soal_semua("persen_cerita", kelas)
        assert {_param(s)["model"] for s in semua} == set(Z._MODEL_PERSEN[kelas])
        for soal in semua:
            p = _param(soal)
            if p["model"] in ("dari", "naik", "turun"):
                persen = {"dari": p.get("r"), "naik": 100 + p.get("r", 0), "turun": 100 - p.get("r", 0)}[p["model"]]
                assert p["n"] * persen % 100 == 0 and int(soal.kunci) * 100 == p["n"] * persen


@pytest.mark.parametrize("p, harapan", [
    ({"model": "harga", "a": 3, "b": 2, "x": 10, "y": 20}, "14"), ({"model": "kadar", "a": 4, "b": 6, "x": 20, "y": 30}, "26"),
    ({"model": "bagian", "a": 6, "x": 20, "y": 50, "r": 30}, "3"), ({"model": "tambah_air", "v": 20, "p": 40, "r": 25}, "12")])
def test_campuran_contoh_tangan(p, harapan):
    p = {"kelas": 6, "nama": 0, "jenis": 0, **p}
    assert Z._verifikator_campuran(p) == harapan == Z._bangun_campuran(p).kunci


def test_campuran_jawaban_dimasukkan_kembali_ke_persamaan_campuran():
    for kelas in (5, 6):
        semua = _soal_semua("campuran", kelas)
        assert {_param(s)["model"] for s in semua} == set(Z._MODEL_CAMPURAN[kelas])
        for soal in semua:
            p, k = _param(soal), int(soal.kunci)
            if p["model"] in ("harga", "kadar"):
                assert p["a"] * p["x"] + p["b"] * p["y"] == k * (p["a"] + p["b"]) and p["x"] < k < p["y"]
            elif p["model"] == "bagian":
                assert Fraction(p["a"] * p["x"] + k * p["y"], p["a"] + k) == p["r"]
            else:
                assert Fraction(p["v"] * p["p"], p["v"] + k) == p["r"]


# --- perakit Simulasi dan Latihan ------------------------------------------------------------------------------

@pytest.mark.parametrize("kelas", D.KELAS)
def test_simulasi_25_seed_terakit_dan_jenis_baru_terpakai(kelas):
    pool = S.katalog(kelas)
    dipakai = set()
    for seed in range(25):
        sesi = R.rakit_simulasi(seed, pool)
        assert [b.nomor for b in sesi.butir] == list(range(1, 26))
        assert [b.soal.jenis for b in sesi.butir] == [C.JENIS_PG] * 15 + [C.JENIS_ISIAN] * 10
        dipakai |= {D.nama_jenis(b.soal.template_id) for b in sesi.butir}
    baru_kelas = {n for n in set(NAIK) | set(BARU) if _tid(n, kelas) in TEMPLATE}
    assert len(baru_kelas & dipakai) >= len(baru_kelas) - 2   # hampir semua jenis baru terpilih dalam 25 Simulasi


@pytest.mark.parametrize("kelas", D.KELAS)
def test_latihan_25_seed_terakit_dari_pool_bank(kelas, monkeypatch):
    import contest_bank
    import contest_paket
    import contest_session
    monkeypatch.setenv(contest_bank.SAKELAR_SASMO, "1")
    pool, terlarang = contest_bank.pool(f"sasmo_p{kelas}"), set()
    for seed in range(25):
        sesi = contest_session.rakit_sesi(seed, pool, frozenset(terlarang), mode=contest_paket.MODE_LATIHAN)
        assert len(sesi.butir) == 10 and sum(b.soal.jenis == C.JENIS_ISIAN for b in sesi.butir) == 3
        terlarang |= {C.tanda_tangan(b.soal) for b in sesi.butir}
