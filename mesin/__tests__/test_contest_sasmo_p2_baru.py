"""Tujuh jenis baru SASMO kelas 2 (Paket C): sah, kunci = verifikator, deterministik, bervariasi, gambar cocok dengan data.

Jenis: susun_bilangan, angka_hilang, tumpukan_kubus, jaring_kubus, teka_kisi, piktogram, antrean. Selain kontrak umum
(200 seed per jenis), tiap jenis diperiksa dengan cara yang tidak dipakai pembangun: gambar SVG dibaca ulang
(kubus, kisi, gambar, turus), jaring dilipat ulang, kalimat matematika dihitung dari teksnya, dan contoh buatan tangan.
"""
import itertools
import json
import random
import re

import pytest

import contest_core as C
import contest_sasmo_dasar as D
import contest_templates_sasmo as S
import contest_templates_sasmo_p2_b as B
import contest_templates_sasmo_p2_c as K
import design_tokens as T

SEED = range(200)
BARU = {"susun_bilangan": ("aritmetika", C.JENIS_ISIAN, 2), "angka_hilang": ("aritmetika", C.JENIS_PG, 1),
        "tumpukan_kubus": ("geometri", C.JENIS_ISIAN, 2), "jaring_kubus": ("geometri", C.JENIS_PG, 3),
        "teka_kisi": ("nonrutin", C.JENIS_ISIAN, 3), "piktogram": ("statistika", C.JENIS_ISIAN, 1),
        "antrean": ("nonrutin", C.JENIS_PG, 2)}
NAIK_KELAS = {"susun_bilangan", "tumpukan_kubus", "jaring_kubus", "teka_kisi", "antrean"}   # sudah juga di kelas 3-6
TEMPLATE = {D.nama_jenis(t.id): t for t in S.katalog(2) if D.nama_jenis(t.id) in BARU}
WARNA_SAH = {T.GEO_LOMBA_MERAH, T.GEO_LOMBA_BIRU, T.GEO_LOMBA_KUNING, T.GEO_LOMBA_HIJAU, T.GEO_LOMBA_HIJAU_MUDA,
             T.GEO_LOMBA_KREM, T.GEO_LOMBA_BIRU_MUDA, T.GEO_LOMBA_GARIS, T.GEO_LOMBA_LATAR}
POLA_PECAHAN = re.compile(r"\d\s*/\s*\d")


@pytest.fixture(scope="module")
def semua():
    return {nama: [D.buat_soal(TEMPLATE[nama], random.Random(seed)) for seed in SEED] for nama in BARU}


def _param(soal):
    return json.loads(soal.parameter)


def test_tujuh_jenis_baru_terdaftar_di_kelas_2_dan_yang_belum_naik_tidak_di_kelas_lain():
    assert set(TEMPLATE) == set(BARU)
    assert len(S.katalog(2)) == 34     # 19 jenis dikecilkan + 13 jenis khas kelas 2 (6 lama + 7 baru) + tanda_hilang + angka_terbalik
    for nama, (topik, jenis, tingkat) in BARU.items():
        t = TEMPLATE[nama]
        assert (t.topik, t.jenis, t.tingkat, t.bank) == (topik, jenis, tingkat, "sasmo_p2")
        assert C.REGISTRY[t.id].bank == "sasmo_p2" and C.REGISTRY[t.id].jenis == jenis
        assert t.id == f"sasmo_p2_{nama}"
    for kelas in (3, 4, 5, 6):
        assert not (set(BARU) - NAIK_KELAS) & {D.nama_jenis(t.id) for t in S.katalog(kelas)}


def test_label_guru_dan_nama_ramah_anak_ada_dan_unik():
    import contest_belajar as B2
    label = S.label_per_id()
    nama_anak = [B2.nama_jenis(TEMPLATE[n].id) for n in BARU]
    assert all(label[TEMPLATE[n].id].startswith("SASMO P2: ") and len(label[TEMPLATE[n].id]) <= 60 for n in BARU)
    assert len(set(nama_anak)) == len(BARU) and all(len(x) <= 24 and "/" not in x for x in nama_anak)
    kelas_2 = [B2.nama_jenis(t.id) for t in S.katalog(2)]
    assert len(set(kelas_2)) == len(kelas_2)


@pytest.mark.parametrize("nama", BARU)
def test_kunci_sama_dengan_verifikator_dan_soal_sah(nama, semua):
    t = TEMPLATE[nama]
    for seed, soal in zip(SEED, semua[nama]):
        D.validasi_soal(soal)
        p = _param(soal)
        assert p["kelas"] == 2 and t.verifikator(p) == soal.kunci, (seed, soal.teks)
        assert (soal.topik, soal.jenis, soal.tingkat) == BARU[nama]


@pytest.mark.parametrize("nama", BARU)
def test_deterministik_dan_bervariasi_minimal_20(nama, semua):
    t = TEMPLATE[nama]
    assert all(D.buat_soal(t, random.Random(seed)) == semua[nama][seed] for seed in (0, 7, 99, 199))
    assert len({C.tanda_tangan(s) for s in semua[nama]}) >= 20


@pytest.mark.parametrize("nama", BARU)
def test_teks_pendek_tanpa_pecahan_dan_pembahasan_2_sampai_4_langkah(nama, semua):
    for soal in semua[nama]:
        assert "/" not in soal.teks and not POLA_PECAHAN.search(" ".join(soal.pembahasan))
        assert "pecahan" not in soal.teks.lower() and "peluang" not in soal.teks.lower()
        assert 2 <= len(soal.pembahasan) <= 4, soal.pembahasan
        assert len(soal.teks) <= 400


@pytest.mark.parametrize("nama", BARU)
def test_isian_0_sampai_9999_dan_pg_lima_pilihan_berlabel(nama, semua):
    for soal in semua[nama]:
        if soal.jenis == C.JENIS_ISIAN:
            assert soal.pengecoh == () and 0 <= int(soal.kunci) <= 9999
            continue
        pilihan = [soal.kunci] + [x.nilai for x in soal.pengecoh]
        assert len(pilihan) == 5 and len(set(pilihan)) == 5
        assert all(x.kesalahan.strip() for x in soal.pengecoh) and soal.kunci not in [x.nilai for x in soal.pengecoh]
        if soal.kunci.isdigit():
            assert all(x.isdigit() and 0 <= int(x) <= 9999 for x in pilihan)


@pytest.mark.parametrize("nama", ("tumpukan_kubus", "jaring_kubus", "teka_kisi", "piktogram"))
def test_svg_sah_dengan_warna_dari_token_dan_aria_tanpa_angka(nama, semua):
    for soal in semua[nama]:
        C.validasi_svg(soal.svg)
        assert set(re.findall(r'(?:fill|stroke)="(#[0-9a-fA-F]+)"', soal.svg)) <= WARNA_SAH
        assert not re.search(r"[0-9]", re.search(r'aria-label="([^"]*)"', soal.svg).group(1))
        assert "data-" not in C.tanpa_atribut_data(soal.svg)


def test_semua_model_susun_bilangan_dan_angka_hilang_dan_antrean_muncul(semua):
    assert {_param(s)["model"] for s in semua["susun_bilangan"]} == set(B._MODEL_SUSUN)
    assert {_param(s)["model"] for s in semua["angka_hilang"]} == set(B._MODEL_HILANG)
    assert {_param(s)["model"] for s in semua["antrean"]} == set(B._MODEL_ANTREAN)
    assert {_param(s)["model"] for s in semua["tumpukan_kubus"]} == set(K._MODEL_TUMPUKAN)
    assert {(_param(s)["model"], _param(s)["tanya"]) for s in semua["piktogram"]} == {
        (m, t) for m in ("piktogram", "turus") for t in ("satu", "total", "selisih")}


# --- susun_bilangan -------------------------------------------------------------------------------------------

@pytest.mark.parametrize("pakai, model, harapan", [
    (3, "terbesar", "740"), (3, "terkecil", "407"), (3, "ganjil", "407"), (3, "genap", "740"), (3, "selisih", "333"),
    (2, "terbesar", "74"), (2, "terkecil", "40"), (2, "ganjil", "47"), (2, "genap", "74"), (2, "selisih", "34")])
def test_susun_bilangan_contoh_tangan_tiga_kartu_4_0_7(pakai, model, harapan):
    p = {"kelas": 2, "kartu": [4, 0, 7], "pakai": pakai, "model": model, "nama": 0}
    assert B._verifikator_susun_bilangan(p) == harapan
    assert B._bangun_susun_bilangan(p).kunci == harapan


def test_susun_bilangan_angka_depan_bukan_nol_dan_paritas_menentukan(semua):
    for soal in semua["susun_bilangan"]:
        p = _param(soal)
        assert len(set(p["kartu"])) == 3
        if p["model"] in ("genap", "ganjil"):
            assert int(soal.kunci) % 2 == (0 if p["model"] == "genap" else 1)
            assert B._terbesar(p["kartu"], p["pakai"]) % 2 != int(soal.kunci) % 2   # syarat paritas benar-benar berpengaruh
        if p["model"] != "selisih":
            assert len(soal.kunci) == p["pakai"]


# --- angka_hilang ---------------------------------------------------------------------------------------------

def test_angka_hilang_kalimat_dibaca_ulang_dari_teks_benar_hanya_untuk_kunci(semua):
    for soal in semua["angka_hilang"]:
        kalimat = re.search(r": (.+?)\. Berapa angka", soal.teks).group(1).replace("−", "-")
        assert re.fullmatch(r"[0-9+\-□= ]+", kalimat)
        kiri, kanan = kalimat.split("=")

        def benar(x):
            return eval(kiri.replace("□", x)) == eval(kanan.replace("□", x))   # noqa: S307  (teks buatan sendiri, dicek regex)
        assert benar(soal.kunci)
        assert not any(benar(x.nilai) for x in soal.pengecoh)


@pytest.mark.parametrize("model, a, b, c, harapan", [
    ("jumlah_dua", 23, 15, 18, "10"), ("kurang_depan", 12, 30, 0, "42"), ("kurang_belakang", 40, 25, 7, "22"),
    ("tambah_kanan", 31, 24, 15, "40"), ("jumlah_kiri", 9, 50, 11, "30")])
def test_angka_hilang_contoh_tangan(model, a, b, c, harapan):
    p = {"kelas": 2, "model": model, "a": a, "b": b, "c": c}
    assert B._verifikator_angka_hilang(p) == harapan


# --- antrean --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("model, a, b, n, harapan", [
    ("depan_belakang", 4, 6, 0, "9"), ("di_depan_di_belakang", 3, 5, 0, "9"), ("antara_depan", 3, 8, 0, "4"),
    ("antara_total", 5, 7, 20, "8")])
def test_antrean_contoh_tangan_dan_simulasi_barisan(model, a, b, n, harapan):
    p = {"kelas": 2, "model": model, "nama": [0, 1], "a": a, "b": b}
    if n:
        p["n"] = n
    assert B._verifikator_antrean(p) == harapan
    assert B._bangun_antrean(p).kunci == harapan


def test_antrean_dua_anak_berbeda_dan_pilihan_kesalahan_klasik(semua):
    for soal in semua["antrean"]:
        p = _param(soal)
        assert len(set(p["nama"])) == 2
        a, b, n = p["a"], p["b"], p.get("n", 0)
        utama = {"depan_belakang": a + b, "di_depan_di_belakang": a + b, "antara_depan": b - a,
                 "antara_total": n - a - b + 1}[p["model"]]
        assert str(utama) in {x.nilai for x in soal.pengecoh}, (p, soal.pengecoh)   # kesalahan klasik tiap bentuk selalu jadi pengecoh


# --- teka_kisi ------------------------------------------------------------------------------------------------

def _baca_kisi(svg):
    nilai = dict((int(r) * 3 + int(c), None) for r, c in re.findall(r'data-sel="(\d),(\d)"', svg))
    teks = re.findall(r'<text data-nilai="(\d+)" x="([\d.]+)" y="([\d.]+)"', svg)
    kotak = re.findall(r'<rect data-sel="(\d),(\d)" x="([\d.]+)" y="([\d.]+)"', svg)
    for n, x, y in teks:
        for r, c, rx, ry in kotak:
            if float(rx) < float(x) < float(rx) + B._SEL and float(ry) < float(y) < float(ry) + B._SEL:
                nilai[int(r) * 3 + int(c)] = int(n)
    return [nilai[i] for i in range(9)], re.search(r'data-tanya="1" x="([\d.]+)" y="([\d.]+)"', svg)


def test_teka_kisi_gambar_dibaca_ulang_jumlah_baris_kolom_sama(semua):
    for soal in semua["teka_kisi"]:
        p = _param(soal)
        tampil, tanya = _baca_kisi(soal.svg)
        assert tanya is not None and len(tampil) == 9
        assert [i for i, v in enumerate(tampil) if v is None] == sorted(p["kosong"])
        lengkap = [p["kisi"][i] if v is None else v for i, v in enumerate(tampil)]
        lengkap[p["tanya"]] = int(soal.kunci)
        garis = [sum(lengkap[i] for i in g) for g in B._GARIS_KISI]
        assert len(set(garis)) == 1 and garis[0] <= 20 and all(0 <= v <= 20 for v in lengkap)
        assert "?" in soal.teks and (str(p["jumlah"]) in soal.teks) == p["tampil"]


def test_teka_kisi_verifikator_menolak_jawaban_tidak_tunggal():
    kisi = [2, 7, 6, 9, 5, 1, 4, 3, 8]
    tanpa_jumlah = {"kelas": 2, "kisi": kisi, "jumlah": 15, "tampil": False, "kosong": [0, 4, 8], "tanya": 4}
    with pytest.raises(C.ParameterTidakSah):
        B._verifikator_teka_kisi(tanpa_jumlah)
    with pytest.raises(C.ParameterTidakSah):
        B._deduksi(tanpa_jumlah)
    dengan_jumlah = {**tanpa_jumlah, "tampil": True}
    assert B._verifikator_teka_kisi(dengan_jumlah) == "5" and B._deduksi(dengan_jumlah)[0] == 5


# --- tumpukan_kubus -------------------------------------------------------------------------------------------

def _kubus_dari_svg(svg):
    return {tuple(map(int, t)) for t in re.findall(r'data-kubus="(\d+),(\d+),(\d+)"', svg)}


def test_tumpukan_gambar_dibaca_ulang_sama_dengan_denah_dan_kunci(semua):
    for soal in semua["tumpukan_kubus"]:
        p = _param(soal)
        tinggi = p["tinggi"]
        gambar = _kubus_dari_svg(soal.svg)
        assert gambar == {(i, j, k) for i, b in enumerate(tinggi) for j, h in enumerate(b) for k in range(h)}
        if p["model"] == "total":
            assert int(soal.kunci) == len(gambar)
        else:
            tertinggi = max(k for _, _, k in gambar) + 1
            padat = {(i, j, k) for i, j in {(i, j) for i, j, _ in gambar} for k in range(tertinggi)}
            assert int(soal.kunci) == len(padat - gambar) > 0


def test_tumpukan_tinggi_tidak_naik_ke_pengamat_dan_tidak_ada_tumpukan_tertutup_penuh(semua):
    for soal in semua["tumpukan_kubus"]:
        tinggi = _param(soal)["tinggi"]
        assert len(tinggi) <= 3 and all(len(b) <= 3 for b in tinggi) and K._menurun(tinggi)
        assert all(0 <= h <= 3 for b in tinggi for h in b) and sum(1 for b in tinggi for h in b if h) >= 4
        sel = _kubus_dari_svg(soal.svg)
        for i, j, k in sel:
            if (i, j, k + 1) not in sel:   # kubus teratas sebuah tumpukan: sisi atasnya tidak boleh tertutup kubus di depannya
                assert (i + 1, j + 1, k + 1) not in sel and (i + 1, j, k + 1) not in sel and (i, j + 1, k + 1) not in sel
        assert "tidak ada kubus yang melayang" in soal.teks


def test_tumpukan_sampler_menolak_denah_yang_naik_ke_pengamat():
    assert K._menurun([[3, 2], [1, 1]]) and not K._menurun([[1, 2], [1, 1]]) and not K._menurun([[2, 1], [3, 1]])


# --- jaring_kubus ---------------------------------------------------------------------------------------------

def _jaring_dari_svg(svg):
    sel = [(int(r), int(c)) for r, c in re.findall(r'data-sel="(\d),(\d)"', svg)]
    nama = re.findall(r'data-gambar="(\w+)"', svg)
    return sel, nama


def test_jaring_gambar_dibaca_ulang_dan_dilipat_ulang_memberi_kunci(semua):
    for soal in semua["jaring_kubus"]:
        sel, nama = _jaring_dari_svg(soal.svg)
        assert len(sel) == 6 and len(set(nama)) == 6
        sisi = K._lipat(sel)
        tanya = re.search(r"dengan gambar (\w+)\?", soal.teks).group(1)
        lawan = nama[[i for i, s in enumerate(sisi) if s == sisi[nama.index(tanya)] ^ 1][0]]
        assert lawan == soal.kunci
        assert {x.nilai for x in soal.pengecoh} == set(nama) - {tanya, lawan}


def _semua_bentuk(sel):
    return [K._transformasi(sel, putar, cermin) for putar in range(4) for cermin in (False, True)]


def test_sebelas_jaring_sah_dan_tabel_pasangan_cocok_dengan_pelipatan_3d():
    assert len(K._JARING) == 11 and len({tuple(sorted(s)) for s, _ in K._JARING}) == 11
    for sel, pasangan in K._JARING:
        for bentuk in _semua_bentuk(sel):
            sisi = K._lipat(bentuk)
            assert {tuple(sorted((a, b))) for a, b in pasangan} == {
                tuple(sorted((i, j))) for i, j in itertools.combinations(range(6), 2) if sisi[i] ^ 1 == sisi[j]}


def test_dua_kotak_terpisah_satu_kotak_dalam_satu_garis_berhadapan():
    """Aturan lain yang tidak memakai tabel: ujung tiga kotak segaris adalah sisi berhadapan setelah dilipat."""
    diperiksa = 0
    for sel, _ in K._JARING:   # jaring tangga 2-2-2 tidak punya tiga kotak segaris, jadi tidak semua jaring ikut diperiksa
        sisi = K._lipat(sel)
        himpunan = set(sel)
        for i, (r, c) in enumerate(sel):
            for dr, dc in ((0, 2), (2, 0)):
                if (r + dr, c + dc) in himpunan and (r + dr // 2, c + dc // 2) in himpunan:
                    assert sisi[i] ^ 1 == sisi[sel.index((r + dr, c + dc))]
                    diperiksa += 1
    assert diperiksa >= 20


@pytest.mark.parametrize("sel", [
    [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2)],      # persegi panjang 2 x 3
    [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4), (0, 5)],      # deret enam
    [(0, 0), (0, 1), (1, 0), (1, 1), (2, 0), (3, 0)],      # ada blok 2 x 2
    [(0, 0), (0, 1), (0, 2), (1, 1), (2, 1), (4, 1)]])     # tidak tersambung
def test_lipat_menolak_yang_bukan_jaring_kubus(sel):
    with pytest.raises(C.ParameterTidakSah):
        K._lipat(sel)


# --- piktogram ------------------------------------------------------------------------------------------------

def test_piktogram_gambar_dibaca_ulang_cocok_dengan_data_dan_kunci(semua):
    for soal in semua["piktogram"]:
        p = _param(soal)
        penanda = "gambar" if p["model"] == "piktogram" else "turus"
        hitung = [len(re.findall(rf'data-{penanda}="{k}"', soal.svg)) for k in p["kategori"]]
        assert hitung == p["jumlah"] and 3 <= len(p["kategori"]) <= 4
        assert p["k"] in ((2, 5, 10) if p["model"] == "piktogram" else (1,))
        nilai = [n * p["k"] for n in hitung]
        harapan = {"satu": nilai[p["a"]], "total": sum(nilai), "selisih": nilai[p["a"]] - nilai[p["b"]]}[p["tanya"]]
        assert int(soal.kunci) == harapan > 0
        assert "<rect" not in soal.svg and "diagram batang" not in soal.svg.lower()   # bukan diagram batang


# --- rakitan sesi kelas 2 -------------------------------------------------------------------------------------

def test_simulasi_dan_latihan_kelas_2_tetap_terakit_dan_memakai_jenis_baru(monkeypatch):
    import contest_bank
    import contest_paket
    import contest_session
    import contest_session_sasmo as R
    pool = S.katalog(2)
    dipakai = set()
    for seed in range(25):
        sesi = R.rakit_simulasi(seed, pool)
        assert [b.nomor for b in sesi.butir] == list(range(1, 26))
        assert D.nama_jenis(sesi.butir[-1].soal.template_id) == "kriptaritma"
        assert D.nama_jenis(sesi.butir[15].soal.template_id) in R.AWAL_B
        dipakai |= {D.nama_jenis(b.soal.template_id) for b in sesi.butir}
    assert set(BARU) <= dipakai
    monkeypatch.setenv(contest_bank.SAKELAR_SASMO, "1")
    pool_bank, terlarang, latihan = contest_bank.pool("sasmo_p2"), set(), set()
    assert len(pool_bank) == 34
    for seed in range(25):
        sesi = contest_session.rakit_sesi(seed, pool_bank, frozenset(terlarang), mode=contest_paket.MODE_LATIHAN)
        assert len(sesi.butir) == 10 and sum(b.soal.jenis == C.JENIS_ISIAN for b in sesi.butir) == 3
        terlarang |= {C.tanda_tangan(b.soal) for b in sesi.butir}
        latihan |= {D.nama_jenis(b.soal.template_id) for b in sesi.butir}
    assert latihan & set(BARU)
