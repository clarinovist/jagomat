"""Jenis SASMO yang jarang keluar (17 Des 2026): angka_terbalik, pewarnaan_peta, jadwal_optimal.

Selain kontrak 200 seed, tiap jenis diperiksa dengan cara yang tidak dipakai pembangun: nilai emas hitungan tangan, gambar SVG
dibaca ulang, dan jadwal di pembahasan diputar ulang langkah demi langkah.
"""
import itertools
import json
import random
import re
from functools import lru_cache

import pytest

import contest_belajar as B
import contest_core as C
import contest_sasmo_dasar as D
import contest_session_sasmo as R
import contest_templates_sasmo as S
import contest_templates_sasmo_langka as L
import design_tokens as T

SEED = range(200)
VARIAN_MIN = 40
JENIS = {"angka_terbalik": ((2, 3, 4, 5, 6), C.JENIS_ISIAN), "pewarnaan_peta": ((3, 4, 5), C.JENIS_PG),
         "jadwal_optimal": ((3, 4), C.JENIS_ISIAN)}
KASUS = [(nama, kelas) for nama, (semua, _) in JENIS.items() for kelas in semua]
TEMPLATE = {t.id: t for t in S.katalog()}
PUTAR = {"0": "0", "1": "1", "6": "9", "8": "8", "9": "6"}


def _tid(nama, kelas):
    return f"sasmo_p{kelas}_{nama}"


@lru_cache(maxsize=None)
def _semua(nama, kelas):
    return tuple(D.buat_soal(TEMPLATE[_tid(nama, kelas)], random.Random(seed)) for seed in SEED)


def _param(soal):
    return json.loads(soal.parameter)


def _model(nama, model):
    return [(s, _param(s)) for n, k in KASUS if n == nama for s in _semua(n, k) if _param(s)["model"] == model]


# --- kontrak umum ------------------------------------------------------------------------------------------------

def test_jenis_langka_ada_tepat_di_kelas_menurut_riset():
    for nama, (kelas, jenis) in JENIS.items():
        ada = {D.kelas_template(t.id) for t in S.katalog() if D.nama_jenis(t.id) == nama}
        assert ada == set(kelas)
        assert all(C.REGISTRY[_tid(nama, k)].jenis == jenis and C.REGISTRY[_tid(nama, k)].topik == "nonrutin" for k in kelas)


@pytest.mark.parametrize("nama, kelas", KASUS)
def test_soal_sah_dan_kunci_sama_dengan_verifikator(nama, kelas):
    t = TEMPLATE[_tid(nama, kelas)]
    for soal in _semua(nama, kelas):
        D.validasi_soal(soal)
        assert t.bangun(_param(soal)).kunci == t.verifikator(_param(soal)) == soal.kunci, soal.teks
        assert soal.kunci in soal.pembahasan[-1] or soal.kunci in soal.pembahasan[-2]
        if soal.jenis == C.JENIS_PG:
            pilihan = [soal.kunci] + [x.nilai for x in soal.pengecoh]
            assert len(set(pilihan)) == 5 and all(int(x) > 0 for x in pilihan) and all(x.kesalahan.strip() for x in soal.pengecoh)


@pytest.mark.parametrize("nama, kelas", KASUS)
def test_deterministik_dan_bervariasi_tanpa_menghitung_nama(nama, kelas):
    semua = _semua(nama, kelas)
    assert all(D.buat_soal(TEMPLATE[_tid(nama, kelas)], random.Random(s)) == semua[s] for s in (0, 50, 199))
    varian = {C.kanonik({k: v for k, v in _param(s).items() if k != "nama"}) for s in semua}
    assert len(varian) >= VARIAN_MIN and len({s.kunci for s in semua}) >= 3


def test_label_guru_dan_nama_anak():
    label = S.label_per_id()
    for nama, kelas in KASUS:
        assert len(label[_tid(nama, kelas)]) <= 60
        assert B.nama_jenis(_tid(nama, kelas)) == B.NAMA_ANAK_SASMO[nama] and len(B.NAMA_ANAK_SASMO[nama]) <= 24


@pytest.mark.parametrize("kelas", D.KELAS)
def test_simulasi_tetap_terakit_dan_jenis_langka_terpilih(kelas):
    terpakai = set()
    for seed in range(20):
        sesi = R.rakit_simulasi(seed, S.katalog(kelas))
        assert len(sesi.butir) == R.JUMLAH_SOAL
        terpakai |= {D.nama_jenis(b.soal.template_id) for b in sesi.butir}
    assert {nama for nama, (semua, _) in JENIS.items() if kelas in semua} <= terpakai


# --- angka_terbalik ----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("parameter, harapan", [
    ({"model": "putar", "n": 861}, "198"), ({"model": "putar", "n": 9016}, "9106"), ({"model": "selisih", "n": 89}, "21"),
    ({"model": "jumlah", "n": 16}, "107"), ({"model": "banyak_sama", "a": 10, "b": 100}, "4"),       # 11, 69, 88, 96
    ({"model": "banyak_sama", "a": 100, "b": 1000}, "12"), ({"model": "banyak_sama", "a": 10, "b": 10000}, "36"),
    ({"model": "berikut", "x": 620}, "689"), ({"model": "berikut", "x": 987}, "1001")])
def test_angka_terbalik_nilai_emas(parameter, harapan):
    p = {"kelas": 6, "nama": 0, **parameter}
    assert L._verifikator_terbalik(p) == harapan == L._bangun_terbalik(p).kunci


def test_angka_terbalik_hanya_memakai_angka_yang_terbaca_dan_tidak_berawalan_nol():
    for nama, kelas in KASUS:
        if nama != "angka_terbalik":
            continue
        for soal in _semua(nama, kelas):
            assert "0, 1, dan 8 tetap sama" in soal.teks and "6 menjadi 9" in soal.teks and "setengah putaran" in soal.teks
            n = _param(soal).get("n")
            if n is not None:
                assert set(str(n)) <= set(PUTAR) and not str(n).endswith("0") and "".join(PUTAR[a] for a in reversed(str(n))) != str(n)


# --- pewarnaan_peta ----------------------------------------------------------------------------------------------

def _peta_dari_gambar(svg):
    """(sel -> daerah, himpunan pasangan sel yang dipisah garis tebal), dibaca dari SVG."""
    u, t = L._SEL_PETA, L._TEPI_PETA
    sel = {(int(i), int(j)): int(n) for i, j, n in re.findall(r'data-daerah="(\d+),(\d+),(\d+)"', svg)}
    pisah = set()
    for x1, y1, x2, y2 in re.findall(r'<line[^>]* x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)"', svg):
        a, b, c, d = ((float(v) - t) / u for v in (x1, y1, x2, y2))
        if a == c and d - b == 1:
            pisah.add(((int(b), int(a) - 1), (int(b), int(a))))
        elif b == d and c - a == 1:
            pisah.add(((int(b) - 1, int(a)), (int(b), int(a))))
    return sel, pisah


@pytest.mark.parametrize("kelas", (3, 4, 5))
def test_pewarnaan_peta_gambar_memuat_batas_yang_benar_dan_kunci_dihitung_ulang_dari_gambar(kelas):
    for soal in _semua("pewarnaan_peta", kelas):
        C.validasi_svg(soal.svg)
        assert "data-" not in C.tanpa_atribut_data(soal.svg)
        assert set(re.findall(r'(?:fill|stroke)="(#[0-9a-fA-F]+)"', soal.svg)) <= {T.GEO_LOMBA_KREM, T.GEO_LOMBA_GARIS}
        sel, pisah = _peta_dari_gambar(soal.svg)
        for (i, j), n in sel.items():
            for lain in ((i, j + 1), (i + 1, j)):
                if lain in sel:
                    assert (sel[lain] != n) == (((i, j), lain) in pisah)
        tetangga = {(sel[a], sel[b]) for a, b in pisah if a in sel and b in sel}
        huruf = re.findall(r"<text[^>]*>([A-G])</text>", soal.svg)
        banyak = len(set(sel.values()))
        assert sorted(huruf) == list("ABCDEFG"[:banyak])
        p = _param(soal)

        def cara(k):
            return sum(all(w[a] != w[b] for a, b in tetangga) for w in itertools.product(range(k), repeat=banyak))
        if p["model"] == "banyak_cara":
            assert int(soal.kunci) == cara(p["k"]) and "Tidak semua warna harus dipakai" in soal.teks
        else:
            assert cara(int(soal.kunci)) > 0 and cara(int(soal.kunci) - 1) == 0


def test_pewarnaan_peta_daerah_tersambung_dan_contoh_di_pembahasan_sah():
    for soal, p in _model("pewarnaan_peta", "paling_sedikit"):
        sebelah = L._sebelah(p["kisi"])
        warna = {}
        for bagian in re.search(r"contohnya: (.*)\.", soal.pembahasan[1]).group(1).split("; "):
            nama, satu = bagian.rsplit(" ", 1)
            warna.update({h: satu for h in re.findall(r"[A-G]", nama)})
        assert len(warna) == len(sebelah) and len(set(warna.values())) == int(soal.kunci)
        assert all(warna["ABCDEFG"[a]] != warna["ABCDEFG"[b]] for a in sebelah for b in sebelah[a])
    for soal, p in _model("pewarnaan_peta", "banyak_cara") + _model("pewarnaan_peta", "paling_sedikit"):
        kisi = p["kisi"]
        for n in L._sebelah(kisi):
            sel = {(i, j) for i, b in enumerate(kisi) for j, x in enumerate(b) if x == n}
            capai = {min(sel)}
            while True:
                tambah = {(i + a, j + b) for i, j in capai for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0))} & sel - capai
                if not tambah:
                    break
                capai |= tambah
            assert capai == sel


def test_pewarnaan_peta_nilai_emas():
    segitiga, deret, silang = [[0, 1], [0, 2]], [[0, 1, 2]], [[0, 1], [2, 3]]
    # segitiga: B dan C bertumpuk di kanan A, jadi ketiganya saling bersebelahan: 3 x 2 x 1; deret: 3 x 2 x 2
    for kisi, k, harapan in ((segitiga, 3, "6"), (deret, 3, "12"), (segitiga, 4, "24")):
        p = {"kelas": 3, "model": "banyak_cara", "kisi": kisi, "k": k}
        assert L._verifikator_peta(p) == harapan == str(L._banyak_cara(p))
    # empat daerah bertemu di satu titik: yang berseberangan tidak bersebelahan, jadi cukup 2 warna dan ada 18 cara dengan 3 warna
    assert L._verifikator_peta({"model": "paling_sedikit", "kisi": silang}) == "2" == str(L._warna_minimum(L._sebelah(silang)))
    assert L._verifikator_peta({"model": "banyak_cara", "kisi": silang, "k": 3}) == "18"


# --- jadwal_optimal ----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("parameter, harapan", [
    ({"model": "panggang", "n": 3, "m": 2, "t": 1, "benda": 0, "nama": 0}, "3"),
    ({"model": "panggang", "n": 5, "m": 4, "t": 2, "benda": 1, "nama": 0}, "6"),
    ({"model": "dua_petugas", "lama": [3, 5, 7, 9, 10], "nama": [0, 1]}, "17"),            # 34 : 2, 7 + 10
    ({"model": "dua_petugas", "lama": [8, 9, 10, 12], "nama": [0, 1]}, "20"),              # 8 + 12 dan 9 + 10
    ({"model": "tunggu", "lama": [5, 3, 8], "nama": [0, 1, 2]}, "27"),                     # 3 + 8 + 16
    ({"model": "jembatan", "lama": [1, 2, 5, 10], "nama": [0, 1, 2, 3]}, "17"),            # 2 + 1 + 10 + 2 + 2
    ({"model": "jembatan", "lama": [1, 8, 9, 10], "nama": [0, 1, 2, 3]}, "29")])           # 8 + 1 + 9 + 1 + 10
def test_jadwal_nilai_emas(parameter, harapan):
    p = {"kelas": 4, **parameter}
    assert L._verifikator_jadwal(p) == harapan == L._bangun_jadwal(p).kunci


def test_jadwal_panggang_di_pembahasan_sah_bila_diputar_ulang():
    for soal, p in _model("jadwal_optimal", "panggang"):
        putaran = [[int(x) for x in isi.split(", ")] for isi in re.findall(r"\(\d+\) ([\d, ]+)", soal.pembahasan[2])]
        assert all(len(isi) == len(set(isi)) <= p["m"] for isi in putaran)
        assert sorted(x for isi in putaran for x in isi) == sorted(list(range(1, p["n"] + 1)) * 2)
        assert len(putaran) * p["t"] == int(soal.kunci)


def test_jadwal_jembatan_di_pembahasan_sah_bila_diputar_ulang():
    semua = _model("jadwal_optimal", "jembatan")
    assert semua and all(p["kelas"] == 4 for _, p in semua)
    for soal, p in semua:
        lama = {C.NAMA_ANAK[i]: x for i, x in zip(p["nama"], p["lama"])}
        awal, waktu, senter_awal = set(lama), 0, True
        for gerak in soal.pembahasan[1].rstrip(".").split("; "):
            siapa, arah, menit = re.match(r"(.+) (menyeberang|kembali) \((\d+) menit\)$", gerak).groups()
            orang = set(siapa.split(" dan "))
            assert (arah == "menyeberang") == senter_awal and 1 <= len(orang) <= 2
            assert orang <= (awal if senter_awal else set(lama) - awal) and int(menit) == max(lama[x] for x in orang)
            awal = awal - orang if senter_awal else awal | orang
            waktu, senter_awal = waktu + int(menit), not senter_awal
        assert not awal and waktu == int(soal.kunci)


def test_jadwal_dua_petugas_pembagian_memakai_semua_pekerjaan_sekali_dan_alasannya_benar():
    for soal, p in _model("jadwal_optimal", "dua_petugas"):
        kiri, kanan = re.search(r"terbaik: ([\d +]+) = \d+ menit dan ([\d +]+) = \d+ menit", soal.pembahasan[-2]).groups()
        a, b = ([int(x) for x in sisi.split(" + ")] for sisi in (kiri, kanan))
        assert sorted(a + b) == sorted(p["lama"]) and max(sum(a), sum(b)) == int(soal.kunci)
        jumlah = {sum(x) for r in range(len(p["lama"]) + 1) for x in itertools.combinations(p["lama"], r)}
        assert not jumlah & set(range(-(-sum(p["lama"]) // 2), int(soal.kunci)))
