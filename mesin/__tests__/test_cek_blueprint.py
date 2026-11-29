"""Blueprint cek kelas 4 (20 soal, 5 materi x 4 tingkat) dan tujuh template barunya.

Data sintetis di basis sementara. Sakelar `OSN_CEK_BLUEPRINT` mati = perilaku lama (15 soal);
hidup = kelas 4 memakai susunan tetap `cek_materi.BLUEPRINT[4]`.
"""
from __future__ import annotations

import random
import sys
from fractions import Fraction
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import blueprint_versions  # noqa: E402
import cek_gratis  # noqa: E402
import cek_materi  # noqa: E402
import cek_ringkasan_proses  # noqa: E402
import database  # noqa: E402
import peta_aspek  # noqa: E402
import question_context  # noqa: E402
import topics  # noqa: E402
from cek_gratis_kit import ID_A, SEKARANG, tambah_anak, tandai_selesai  # noqa: E402
from choice_generation import buat_lembar_pilihan  # noqa: E402

TOPIK = "cek-blueprint"


@pytest.fixture()
def kon(tmp_path):
    jalur = tmp_path / "cek.db"
    database.siapkan(jalur)
    with database.buka(jalur) as koneksi:
        yield koneksi


@pytest.fixture()
def hidup(monkeypatch):
    monkeypatch.setenv(blueprint_versions.NAMA_SAKELAR, "1")


@pytest.fixture()
def mati(monkeypatch):
    monkeypatch.delenv(blueprint_versions.NAMA_SAKELAR, raising=False)


def _jawab_semua(kon, sesi_id, benar_nomor=None):
    for nomor, baris in enumerate(database.isi_sesi(kon, sesi_id), start=1):
        benar = benar_nomor is None or nomor in benar_nomor
        database.simpan_jawaban(kon, baris["sesi_soal_id"], jawaban=baris["kunci"] if benar else "")


# --- data blueprint ---------------------------------------------------------

def test_blueprint_kelas_4_dua_puluh_template_berbeda_tiap_sel_satu():
    cek_materi.periksa_blueprint()
    assert len(cek_materi.urutan_template(4)) == 20
    assert set(cek_materi.urutan_template(4)) <= set(topics.registri())


def test_tingkat_blueprint_sama_dengan_peta_aspek():
    for tingkat, _materi, tid in cek_materi.BLUEPRINT[4]:
        assert peta_aspek.TINGKAT_TEMPLATE[tid] == tingkat, tid


def test_urutan_tampil_tingkat_naik():
    tingkat = [tk for tk, _, _ in cek_materi.BLUEPRINT[4]]
    assert tingkat == sorted(tingkat)


# --- sakelar ----------------------------------------------------------------

def test_sakelar_mati_topik_dan_template_baru_ditolak(mati):
    with pytest.raises(ValueError):
        question_context.pastikan_materi_dibuka([TOPIK])
    assert TOPIK not in question_context.daftar_topik_latihan()
    import basic_numbers_versions
    assert not any(basic_numbers_versions.template_dibuka(t) for t in blueprint_versions.TEMPLATE_BARU)


def test_sakelar_nilai_aneh_ditolak_keras(monkeypatch):
    monkeypatch.setenv(blueprint_versions.NAMA_SAKELAR, "ya")
    with pytest.raises(ValueError):
        blueprint_versions.blueprint_aktif()


def test_topik_baru_tidak_ikut_campuran(hidup):
    assert not set(topics.ambil("campuran").templates) & blueprint_versions.TEMPLATE_BARU
    assert topics.ambil(TOPIK).hanya_manual is True


# --- tujuh template baru ----------------------------------------------------

def _soal(tid, seed):
    paket = topics.ambil(TOPIK)
    return paket.templates[tid](**paket.parameter_untuk(tid, random.Random(seed), "P4"))


@pytest.mark.parametrize("tid", sorted(blueprint_versions.TEMPLATE_BARU))
def test_template_deterministik_tiga_malrule_berbeda_dari_kunci(tid):
    for seed in range(300):
        soal = _soal(tid, seed)
        assert soal == _soal(tid, seed)
        jawaban = [m.jawaban for m in soal.malrule]
        assert len(jawaban) >= 3 and len(set(jawaban)) == len(jawaban)
        assert soal.kunci not in jawaban
        assert soal.pembahasan.strip()
        assert any(m.kode == "K" for m in soal.malrule)


def _kunci_mandiri(tid, p):
    if tid == "pecahan_baca_penyebut":
        return str(p["q"] if p["varian"] == "penyebut" else p["p"])
    if tid == "satuan_baku_ingat":
        faktor = (1000, 100, 1000, 60, 60, 24, 1000, 12)[p["pasangan"]]
        return str(p["n"] * faktor)
    if tid == "pecahan_jumlah_cerita":
        return f'{p["a"] + p["b"]}/{p["d"]}'
    if tid == "hitung_dua_langkah_cerita":
        return str(p["a"] * p["b"] - p["c"])
    if tid == "pecahan_dari_jumlah_cerita":
        pasangan = ((Fraction(1, 4), Fraction(1, 2)), (Fraction(1, 3), Fraction(1, 6)),
                    (Fraction(1, 2), Fraction(1, 3)), (Fraction(1, 4), Fraction(1, 3)),
                    (Fraction(1, 5), Fraction(2, 5)), (Fraction(1, 6), Fraction(1, 2)))[p["pasangan"]]
        sisa = p["n"] * (1 - pasangan[0] - pasangan[1])
        assert sisa.denominator == 1 and sisa > 0
        return str(sisa.numerator)
    if tid == "rata_rata_nilai_hilang":
        return str(p["hilang"])
    return str(p["p"] * p["l"])


@pytest.mark.parametrize("tid", sorted(blueprint_versions.TEMPLATE_BARU))
def test_kunci_sama_dengan_rumus_mandiri(tid):
    for seed in range(300):
        soal = _soal(tid, seed)
        assert soal.kunci == _kunci_mandiri(tid, soal.parameter), (tid, seed)


def test_rata_rata_nilai_hilang_rata_bulat():
    for seed in range(300):
        p = _soal("rata_rata_nilai_hilang", seed).parameter
        total = sum(p["nilai"]) + p["hilang"]
        assert total % (len(p["nilai"]) + 1) == 0


# --- revisi isi setelah tinjauan Pemilik (29 Nov 2026) ----------------------

def _nilai_pecahan(teks):
    pembilang, penyebut = teks.split("/")
    return Fraction(int(pembilang), int(penyebut))


def test_pecahan_jumlah_cerita_kunci_dan_pengecoh_beda_nilai():
    # 2/5 dan 4/10 sama nilainya: PG wajib empat opsi yang berbeda NILAI, bukan hanya teks.
    for seed in range(2000):
        soal = _soal("pecahan_jumlah_cerita", seed)
        nilai = [_nilai_pecahan(soal.kunci)] + [_nilai_pecahan(m.jawaban) for m in soal.malrule]
        assert len(set(nilai)) == 4, (seed, soal.parameter)
        assert all(x > 0 for x in nilai), (seed, soal.parameter)


def test_pecahan_jumlah_cerita_pengecoh_mengurangkan_pembilang():
    soal = topics.ambil(TOPIK).templates["pecahan_jumlah_cerita"](nama=0, minuman=0, d=9, a=2, b=5)
    mal = {m.id: m for m in soal.malrule}
    assert mal["pecahan_cerita.kurang_pembilang"].jawaban == "3/9"
    assert mal["pecahan_cerita.kurang_pembilang"].kode == "H"
    assert "pecahan_cerita.meleset_pembilang" not in mal


def test_satuan_baku_kunci_dan_pengecoh_dalam_batas_kelas_4():
    terlihat = set()
    for seed in range(1000):
        soal = _soal("satuan_baku_ingat", seed)
        nilai = [int(soal.kunci)] + [int(m.jawaban) for m in soal.malrule]
        assert max(nilai) <= 10_000, (seed, soal.parameter)
        terlihat.add(soal.parameter["pasangan"])
    assert terlihat == set(range(8))  # semua pasangan satuan tetap muncul


def test_pecahan_dari_jumlah_kedua_bagian_dari_semua_kelereng():
    for seed in range(50):
        teks = _soal("pecahan_dari_jumlah_cerita", seed).teks
        assert teks.count("dari semua kelerengnya") == 2, teks
        assert "bagian diberikan" not in teks


def test_dua_langkah_tanpa_rak_telur():
    for seed in range(300):
        assert "rak" not in _soal("hitung_dua_langkah_cerita", seed).teks.split()


def test_rata_rata_nilai_hilang_nama_bergilir_dan_parameter_lama_terbaca():
    nama = {_soal("rata_rata_nilai_hilang", seed).teks.split(" adalah")[0].split()[-1] for seed in range(300)}
    assert len(nama) >= 5
    lama = topics.ambil(TOPIK).templates["rata_rata_nilai_hilang"](nilai=[80, 93], hilang=91)
    assert "nilai ulangan Sari adalah" in lama.teks


def test_pg_empat_opsi_tanpa_gagal(hidup):
    paket = topics.ambil(TOPIK)
    for seed in range(150):
        lembar = buat_lembar_pilihan(seed, level="P4", topik=paket)
        assert len(lembar.soal) == 7


# --- sesi cek 20 soal -------------------------------------------------------

def test_sakelar_mati_kelas_4_tetap_15_soal(kon, mati):
    anak = tambah_anak(kon, "Anak Sintetis", "guru-a", 4)
    hasil = cek_gratis.mulai(kon, ID_A, anak, "guru-a", True, SEKARANG, seed=11)
    assert len(database.isi_sesi(kon, hasil["sesi_id"])) == 15


def test_sakelar_hidup_kelas_5_tetap_15_soal(kon, hidup):
    anak = tambah_anak(kon, "Anak Sintetis", "guru-a", 5)
    hasil = cek_gratis.mulai(kon, ID_A, anak, "guru-a", True, SEKARANG, seed=11)
    assert len(database.isi_sesi(kon, hasil["sesi_id"])) == 15


@pytest.mark.parametrize("seed", [1, 7, 42, 999])
def test_sakelar_hidup_kelas_4_dua_puluh_soal_berurutan(kon, hidup, seed):
    anak = tambah_anak(kon, "Anak Sintetis", "guru-a", 4)
    hasil = cek_gratis.mulai(kon, ID_A, anak, "guru-a", True, SEKARANG, seed=seed)
    isi = database.isi_sesi(kon, hasil["sesi_id"])
    assert tuple(b["template_id"] for b in isi) == cek_materi.urutan_template(4)
    sesi = kon.execute("SELECT topik, format_jawaban FROM sesi WHERE id = ?", (hasil["sesi_id"],)).fetchone()
    assert sesi["topik"] == cek_materi.id_topik_sesi(4) and sesi["format_jawaban"] == "pilihan_ganda"
    assert topics.dari_sesi(sesi["topik"]).id == sesi["topik"]
    jumlah = kon.execute("SELECT jumlah_soal FROM cek_gratis WHERE sesi_id = ?", (hasil["sesi_id"],)).fetchone()[0]
    assert jumlah == 20


def test_kelas_4_dinilai_per_materi_dan_tingkat(kon, hidup):
    anak = tambah_anak(kon, "Anak Sintetis", "guru-a", 4)
    sesi_id = cek_gratis.mulai(kon, ID_A, anak, "guru-a", True, SEKARANG, seed=5)["sesi_id"]
    _jawab_semua(kon, sesi_id, benar_nomor=set(range(1, 11)))  # tingkat 1 dan 2 benar
    tandai_selesai(kon, sesi_id)
    assert cek_gratis.selesaikan_sesi(kon, sesi_id, SEKARANG)
    hasil = cek_gratis.hasil_siswa(kon, ID_A, anak)
    assert hasil["jumlah_soal"] == 20 and hasil["skor"] == 50
    benar, per, nama = cek_gratis._hitung_dari_sesi(kon, sesi_id, 20)
    assert benar == 10
    assert {k for k, _b, _t in per} == set(cek_materi.NAMA_MATERI.values())
    assert all(t == 4 and b == 2 for _k, b, t in per)
    assert nama is not None


def test_pembaca_proses_kelas_4_materi_dan_tingkat_blueprint(kon, hidup):
    anak = tambah_anak(kon, "Anak Sintetis", "guru-a", 4)
    sesi_id = cek_gratis.mulai(kon, ID_A, anak, "guru-a", True, SEKARANG, seed=3)["sesi_id"]
    _jawab_semua(kon, sesi_id)
    tandai_selesai(kon, sesi_id)
    cek_gratis.selesaikan_sesi(kon, sesi_id, SEKARANG)
    cek_id = kon.execute("SELECT id FROM cek_gratis WHERE sesi_id = ?", (sesi_id,)).fetchone()[0]
    proses = cek_ringkasan_proses.proses_untuk_order(kon, anak, cek_id, ID_A)
    peta = cek_materi.peta_template_materi(4)
    for butir, (tingkat, materi, tid) in zip(proses["soal"], cek_materi.BLUEPRINT[4]):
        assert butir["materi"] == cek_materi.NAMA_MATERI[materi] == peta[tid]
        assert butir["tingkat"] == tingkat
