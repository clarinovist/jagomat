"""Blueprint cek kelas 4 dan 5 (20 soal, 5 materi x 4 tingkat) dan template topik `cek-blueprint`.

Data sintetis di basis sementara. Sakelar `OSN_CEK_BLUEPRINT` mati = perilaku lama (15 soal);
hidup = kelas 4 dan 5 memakai susunan tetap `cek_materi.BLUEPRINT[kelas]`, kelas lain tetap 15 soal.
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
import topic_cek_blueprint  # noqa: E402
from cek_gratis_kit import ID_A, SEKARANG, tambah_anak, tandai_selesai  # noqa: E402
from choice_contract import JUMLAH_OPSI  # noqa: E402
from choice_generation import buat_lembar_pilihan, kandidat, kebijakan_soal  # noqa: E402
from choice_store import daftar_pilihan  # noqa: E402
from templates import REGISTRI  # noqa: E402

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
    # Kelas 5 memakai template bilangan-sekolah (sakelar sendiri, hidup di produksi sejak 23 Nov 2026).
    monkeypatch.setenv("OSN_BILANGAN_SEKOLAH", "1")
    # Kelas 2 memakai bilangan-dasar dan matematika-awal: cek kelas 1-2 hanya ada bila materi dasar aktif
    # (produksi: OSN_MATERI_DASAR=1, OSN_DASAR_LENGKAP=1).
    monkeypatch.setenv("OSN_MATERI_DASAR", "1")
    monkeypatch.setenv("OSN_DASAR_LENGKAP", "1")


@pytest.fixture()
def mati(monkeypatch):
    monkeypatch.delenv(blueprint_versions.NAMA_SAKELAR, raising=False)


def _jawab_semua(kon, sesi_id, benar_nomor=None):
    for nomor, baris in enumerate(database.isi_sesi(kon, sesi_id), start=1):
        benar = benar_nomor is None or nomor in benar_nomor
        database.simpan_jawaban(kon, baris["sesi_soal_id"], jawaban=baris["kunci"] if benar else "")


# --- data blueprint ---------------------------------------------------------

KELAS_BLUEPRINT = (1, 2, 3, 4, 5, 6)


def test_kelas_blueprint_hanya_kelas_yang_disetujui():
    assert cek_materi.kelas_blueprint() == KELAS_BLUEPRINT
    assert cek_materi.LEVEL_KELAS == {1: "P1", 2: "P2", 3: "P3", 4: "P4", 5: "P5", 6: "P6"}


@pytest.mark.parametrize("kelas", KELAS_BLUEPRINT)
def test_blueprint_dua_puluh_template_berbeda_tiap_sel_satu(kelas):
    cek_materi.periksa_blueprint()
    assert len(cek_materi.urutan_template(kelas)) == 20
    assert set(cek_materi.urutan_template(kelas)) <= set(topics.registri())


# Kelas 6 (tabel disetujui Pemilik 15 Des 2026): dua jenis ditaruh di tingkat 2 walau peta global menilainya 3 dan 4.
TINGKAT_KHUSUS_KELAS = {(6, "urutan_operasi_1"), (6, "sudut_luar_segitiga")}


@pytest.mark.parametrize("kelas", KELAS_BLUEPRINT)
def test_tingkat_blueprint_sama_dengan_peta_aspek(kelas):
    for tingkat, _materi, tid in cek_materi.BLUEPRINT[kelas]:
        assert peta_aspek.tingkat_untuk(tid, kelas) == tingkat, tid
        if kelas >= 3 and (kelas, tid) not in TINGKAT_KHUSUS_KELAS:
            # Kelas 3-6: peta global sama dengan sel blueprint (perilaku sebelum tingkat per kelas).
            assert peta_aspek.TINGKAT_TEMPLATE[tid] == tingkat, tid


def test_jenis_lama_kelas_1_2_tanpa_tingkat_global_sesi_15_soal_lama_tetap():
    # Cek 15 soal kelas 1-2 lama (topik dasar) tidak boleh berubah: jenis lama tetap tanpa tingkat global.
    lama_1 = [tid for _, _, tid in cek_materi.BLUEPRINT[1] if tid not in blueprint_versions.TEMPLATE_BARU]
    lama_2 = [tid for _, _, tid in cek_materi.BLUEPRINT[2] if tid not in blueprint_versions.TEMPLATE_BARU]
    assert len(lama_1) == 11 and all(peta_aspek.tingkat_untuk(tid) is None for tid in lama_1)
    assert len(lama_2) == 12 and all(peta_aspek.tingkat_untuk(tid) is None for tid in lama_2)


@pytest.mark.parametrize("kelas", [1, 2])
def test_sesi_15_soal_kelas_1_2_lama_tingkat_kosong(kon, mati, monkeypatch, kelas):
    monkeypatch.setenv("OSN_MATERI_DASAR", "1")
    monkeypatch.setenv("OSN_DASAR_LENGKAP", "1")  # lembar lama berisi semua jenis bilangan-dasar
    import basic_numbers_versions
    import dataclasses
    lengkap = dataclasses.replace(topics.PAKET["bilangan-dasar"], komposisi_writer=basic_numbers_versions.pilih_komposisi_writer())
    monkeypatch.setitem(topics.PAKET, "bilangan-dasar", lengkap)  # writer dipilih saat impor
    anak = tambah_anak(kon, "Anak Sintetis", "guru-a", kelas)
    sesi_id = cek_gratis.mulai(kon, ID_A, anak, "guru-a", True, SEKARANG, seed=5)["sesi_id"]
    _jawab_semua(kon, sesi_id)
    assert cek_materi.kelas_untuk_sesi(kon, sesi_id) is None
    soal = cek_ringkasan_proses._soal(kon, sesi_id)
    jenis = {r["template_id"] for r in kon.execute("SELECT s.template_id FROM sesi_soal ss JOIN soal s ON s.id = ss.soal_id WHERE ss.sesi_id = ?", (sesi_id,))}
    assert {"bandingkan_bilangan", "nilai_tempat", "bilangan_hilang"} <= jenis, jenis
    assert soal and all(b["tingkat"] is None for b in soal), [b["tingkat"] for b in soal]


@pytest.mark.parametrize("kelas", KELAS_BLUEPRINT)
def test_urutan_tampil_tingkat_naik(kelas):
    tingkat = [tk for tk, _, _ in cek_materi.BLUEPRINT[kelas]]
    assert tingkat == sorted(tingkat)


def test_faq_publik_menyebut_kelas_blueprint():
    # Sakelar hidup di produksi: FAQ landing wajib ikut daftar kelas blueprint (teks disetujui Pemilik 29 Nov 2026).
    import funnel_landing_pages

    teks = " ".join(str(bagian) for butir in funnel_landing_pages.COPY_FAQ for bagian in butir)
    assert cek_materi.kelas_blueprint() == (1, 2, 3, 4, 5, 6)
    assert "20 soal untuk kelas 1, 2, 3, 4, 5, dan 6" in teks


def test_blueprint_kelas_1_sesuai_tabel_disetujui():
    # Contoh soal disetujui Pemilik 30 Nov 2026 (docs/plan/2026-11-30-blueprint-kelas-1-2-usulan.md, kelas 1).
    assert cek_materi.urutan_template(1) == (
        "bilang_benda_awal", "tambah_dasar", "ukur_satuan_tak_baku", "baca_diagram_gambar", "kenali_bentuk",
        "nilai_tempat", "kurang_dasar", "lebih_panjang_berat_awal", "turus_baca_awal", "kenali_bangun_awal",
        "bandingkan_bilangan", "tambah_kurang_20", "urut_kejadian_waktu_awal", "data_terbanyak_awal", "posisi_benda_awal",
        "bilangan_hilang", "cerita_tambah_kurang_awal", "ukur_tak_baku_cerita", "data_selisih_gambar_awal", "pola_bangun_awal")


def test_blueprint_kelas_2_sesuai_tabel_disetujui():
    # Contoh soal disetujui Pemilik 30 Nov 2026 (docs/plan/2026-11-30-blueprint-kelas-1-2-usulan.md, kelas 2).
    assert cek_materi.urutan_template(2) == (
        "nilai_tempat", "pecahan_setengah", "waktu_berat_awal", "turus_gambar_awal", "kenali_bentuk",
        "bandingkan_bilangan", "pecahan_bagian_sama", "baca_jam_awal", "baca_diagram_gambar", "kenali_bangun_awal",
        "tambah_kurang_100", "pecahan_dari_kumpulan_awal", "ukur_panjang_baku_awal", "data_selisih_awal", "pola_posisi",
        "bilangan_hilang", "pecahan_cerita_sisa_awal", "lama_jam_penuh_awal", "data_cerita_dua_langkah_awal", "bangun_gabung_awal")


def test_blueprint_kelas_3_sesuai_tabel_disetujui():
    # Contoh soal disetujui Pemilik 30 Nov 2026 (docs/plan/2026-11-29-peta-b-kelas-3-5-6.md, kelas 3).
    assert cek_materi.urutan_template(3) == (
        "perkalian_dasar", "pecahan_baca_penyebut", "satuan_baku_ingat", "jangkauan_data", "unsur_bangun_datar",
        "nilai_tempat_ribuan", "pecahan_bagian_dasar", "ukur_konversi_awal", "tabel_turus", "luas_kotak_satuan",
        "pembagian_dasar", "pecahan_jumlah_cerita", "lama_kegiatan_cerita", "data_jumlah_selisih_p3", "keliling_luas_datar",
        "hitung_dua_langkah_cerita", "pecahan_bandingkan_cerita", "ukur_campuran_cerita", "data_agar_sama_banyak",
        "keliling_sisi_hilang")


def test_blueprint_kelas_5_sesuai_tabel_disetujui():
    # docs/plan/2026-11-29-peta-b-kelas-3-5-6.md: tabel kelas 5 + penyesuaian (jangkauan_data, pecahan_dari_jumlah_cerita).
    assert cek_materi.urutan_template(5) == (
        "nilai_tempat_besar", "desimal_persen_ingat", "satuan_baku_ingat", "jangkauan_data", "sudut_pelurus_berpenyiku",
        "urutkan_bilangan", "urut_pecahan_desimal_persen", "satuan_konversi", "diagram_batang_garis", "jumlah_sudut_segitiga",
        "pembulatan_taksiran", "pecahan_jumlah_cerita", "jam_selesai", "rata_rata", "luas_segiempat_lain",
        "hitung_dua_langkah_cerita", "pecahan_dari_jumlah_cerita", "tangga_satuan_campuran", "rata_rata_gabungan",
        "luas_arsiran",
    )


def test_blueprint_kelas_6_sesuai_tabel_disetujui():
    # Tabel 29 Nov 2026 (kecepatan dan lingkaran) + delapan slot khas kelas 6 (keputusan Pemilik 15 Des 2026).
    kelas5, kelas6 = cek_materi.BLUEPRINT[5], cek_materi.BLUEPRINT[6]
    beda = {(tk, m): (a, b) for (tk, m, a), (_, _, b) in zip(kelas5, kelas6) if a != b}
    assert beda == {(2, "bilangan"): ("urutkan_bilangan", "urutan_operasi_1"),
                    (2, "pengukuran"): ("satuan_konversi", "satuan_luas_volume"),
                    (2, "geometri"): ("jumlah_sudut_segitiga", "sudut_luar_segitiga"),
                    (3, "bilangan"): ("pembulatan_taksiran", "fpb_dua_bilangan"),
                    (3, "pecahan"): ("pecahan_jumlah_cerita", "pecahan_kali_bagi"),
                    (3, "pengukuran"): ("jam_selesai", "kecepatan_jarak_waktu"),
                    (3, "geometri"): ("luas_segiempat_lain", "lingkaran_keliling_luas"),
                    (4, "pecahan"): ("pecahan_dari_jumlah_cerita", "pecahan_operasi_campuran"),
                    (4, "pengukuran"): ("tangga_satuan_campuran", "berpapasan"),
                    (4, "geometri"): ("luas_arsiran", "perbandingan_ukuran")}


def test_sesi_cek_kelas_6_susunan_lama_tetap_dikenali(kon, hidup):
    # Cek kelas 6 yang dibuat sebelum 15 Des 2026 memakai id gabungan dan jenis soal lama; harus tetap terbaca.
    (lama,) = cek_materi.BLUEPRINT_LAMA[6]
    id_lama = topics.gabungan(list(cek_materi._pemilik(t for _, _, t in lama))).id
    assert id_lama != cek_materi.id_topik_sesi(6) and id_lama == cek_materi.id_topik_sesi(5)
    assert cek_materi.kelas_dari_topik_sesi(id_lama, "P6") == 6
    assert cek_materi.kelas_dari_topik_sesi(id_lama, "P5") == 5
    peta = cek_materi.peta_template_materi(6)
    for _tk, materi, tid in lama + cek_materi.BLUEPRINT[6]:
        assert peta[tid] == cek_materi.NAMA_MATERI[materi], tid
    anak = tambah_anak(kon, "Anak Sintetis", "guru-a", 6)
    sesi_id = cek_gratis.mulai(kon, ID_A, anak, "guru-a", True, SEKARANG, seed=4)["sesi_id"]
    kon.execute("UPDATE sesi SET topik = ? WHERE id = ?", (id_lama, sesi_id))
    assert cek_materi.kelas_untuk_sesi(kon, sesi_id) == 6


def test_p6_slot_baru_selalu_punya_tiga_pengecoh(hidup):
    # Pembuat lembar mengundi ulang bila pengecoh kurang; delapan slot baru kelas 6 harus selalu jadi.
    import cek_sesi_blueprint

    paket, _id, level = cek_sesi_blueprint.paket_blueprint(6)
    baru = set(cek_materi.urutan_template(6)) - set(cek_materi.urutan_template(5))
    for seed in range(300):
        for soal in buat_lembar_pilihan(seed, level=level, topik=paket).soal:
            if soal.template_id in baru:
                assert len(kandidat(soal)[2]) == 3, (seed, soal.template_id)


def test_kelas_5_dan_6_id_topik_sama_dibedakan_level(kon, hidup):
    # Regresi: id gabungan kelas 5 sama dengan id kelas 6 susunan lama; tanpa level, sesi kelas 6 lama terbaca
    # sebagai kelas 5 (lingkaran tanpa materi).
    assert cek_materi.id_topik_sesi(5) in cek_materi._id_topik_dikenal(6)
    assert cek_materi.kelas_dari_topik_sesi(cek_materi.id_topik_sesi(6), "P6") == 6
    assert cek_materi.kelas_dari_topik_sesi(cek_materi.id_topik_sesi(5), "P5") == 5
    assert cek_materi.kelas_dari_topik_sesi(cek_materi.id_topik_sesi(5), "P3") is None
    anak = tambah_anak(kon, "Anak Sintetis", "guru-a", 6)
    sesi_id = cek_gratis.mulai(kon, ID_A, anak, "guru-a", True, SEKARANG, seed=4)["sesi_id"]
    assert cek_materi.peta_materi_untuk_sesi(kon, sesi_id) == cek_materi.peta_template_materi(6)


def test_p6_lembar_blueprint_kelas_6_tersusun_lingkaran_bulat(hidup):
    import cek_sesi_blueprint

    paket, _id, level = cek_sesi_blueprint.paket_blueprint(6)
    for seed in range(300):
        lembar = buat_lembar_pilihan(seed, level=level, topik=paket)
        assert tuple(s.template_id for s in lembar.soal) == cek_materi.urutan_template(6), seed
        lingkaran = lembar.soal[14]
        assert lingkaran.parameter["r"] % 7 == 0 and lingkaran.parameter["r"] <= 42, seed
        assert "," not in lingkaran.kunci and "/" not in lingkaran.kunci, seed


def test_syarat_lingkaran_hanya_di_paket_cek():
    # Latihan biasa tetap memakai sampler asli (jari-jari bebas); syarat hanya membungkus paket cek.
    import cek_sesi_blueprint

    asli = topics.ambil("geometri-datar")
    r = {asli.parameter_untuk("lingkaran_keliling_luas", random.Random(s), "P6")["r"] for s in range(200)}
    assert any(x % 7 for x in r)
    with pytest.raises(ValueError):
        cek_sesi_blueprint._parameter_bersyarat(lambda *_: {"r": 5})("lingkaran_keliling_luas", random.Random(1), "P6")


@pytest.mark.parametrize("kelas", [5, 6])
def test_pg_konversi_dan_kecepatan_tanpa_pengecoh_nol(hidup, kelas):
    # Keputusan Pemilik 29 Nov 2026: pengecoh 0 (pembagian bulat salah arah) dibuang, diganti faktor salah x100.
    import cek_sesi_blueprint
    from choice_generation import kandidat

    paket, _id, level = cek_sesi_blueprint.paket_blueprint(kelas)
    for seed in range(300):
        for soal in buat_lembar_pilihan(seed, level=level, topik=paket).soal:
            if soal.template_id in ("satuan_konversi", "kecepatan_jarak_waktu"):
                _k, _j, pengecoh = kandidat(soal)
                assert "0" not in pengecoh and len(pengecoh) == 3, (seed, soal.teks, pengecoh)


def test_pengecoh_nol_diganti_faktor_salah_dan_salah_operasi():
    from choice_generation import kandidat

    paket = topics.ambil("aritmatika-lanjut")
    soal = paket.templates["satuan_konversi"](varian="km_ke_m", nilai=402)
    assert "0" in {m.jawaban for m in soal.malrule}
    # Faktor salah x100 (402 km dianggap 402 x 100), bukan kunci + 1 yang mengapit kunci.
    assert kandidat(soal)[2] == ("402", "401999", "40200")
    soal = paket.templates["kecepatan_jarak_waktu"](varian="cari_v", s=252, t=9, v=28)
    assert set(kandidat(soal)[2]) == {"2268", "27", "243"}  # 243 = salah operasi 252 - 9


def test_pg_tanpa_petunjuk_isian_eksak(hidup, monkeypatch):
    monkeypatch.setenv("OSN_KATALOG_VERSI", "2")  # katalog v2 menambah petunjuk isian eksak ke teks soal
    import cek_sesi_blueprint
    import question_views
    from catalog_exact import PETUNJUK_EKSAK
    from choice_pages import pertanyaan

    paket, _id, level = cek_sesi_blueprint.paket_blueprint(6)
    soal = buat_lembar_pilihan(7, level=level, topik=paket).soal[14]
    assert soal.template_id == "lingkaran_keliling_luas"
    penyajian = question_views.penyajian_dari_soal(soal)
    assert PETUNJUK_EKSAK in soal.teks
    # Bawaan (flag mati): keluaran identik dengan recovery, petunjuk tetap tampil.
    assert PETUNJUK_EKSAK.strip() in pertanyaan(penyajian, object(), soal.template_id)
    monkeypatch.setenv("OSN_PG_TANPA_PETUNJUK_EKSAK", "1")
    assert PETUNJUK_EKSAK.strip() not in pertanyaan(penyajian, object(), soal.template_id)
    assert PETUNJUK_EKSAK.strip() in pertanyaan(penyajian, None, soal.template_id)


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


# --- template topik cek-blueprint per level ----------------------------------

PASANGAN_LEVEL = tuple(sorted((tid, lv) for lv, tabel in topic_cek_blueprint.SAMPLER_LEVEL.items() for tid in tabel))


def _soal(tid, seed, level="P4"):
    paket = topics.ambil(TOPIK)
    return paket.templates[tid](**paket.parameter_untuk(tid, random.Random(seed), level))


def test_template_baru_tercakup_sampler_level():
    assert {tid for tid, _ in PASANGAN_LEVEL} == set(blueprint_versions.TEMPLATE_BARU) == set(topics.ambil(TOPIK).templates)
    with pytest.raises(ValueError):
        _soal("desimal_persen_ingat", 0, "P4")
    with pytest.raises(ValueError):
        _soal("pecahan_baca_penyebut", 0, "P5")


@pytest.mark.parametrize("tid,level", PASANGAN_LEVEL)
def test_template_deterministik_tiga_malrule_berbeda_dari_kunci(tid, level):
    for seed in range(300):
        soal = _soal(tid, seed, level)
        assert soal == _soal(tid, seed, level)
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
        if p.get("d2"):
            total = Fraction(p["a"], p["d"]) + Fraction(p["b"], p["d2"])
            return f"{total.numerator}/{total.denominator}"
        return f'{p["a"] + p["b"]}/{p["d"]}'
    if tid == "desimal_persen_ingat":
        pecahan = (Fraction(1, 2), Fraction(1, 4), Fraction(3, 4), Fraction(1, 5), Fraction(2, 5), Fraction(1, 10))[p["indeks"]]
        if p["varian"] == "persen_pecahan":
            return f"{pecahan.numerator}/{pecahan.denominator}"
        return f"{int(pecahan * 100)}%"
    if tid == "hitung_dua_langkah_cerita":
        if p.get("varian") == "tambah_kurang":
            return str(p["a"] + p["b"] - p["c"])
        return str(p["a"] * p["b"] - p["c"])
    if tid == "lama_kegiatan_cerita":
        return str(p["selesai"] - p["mulai"])
    if tid == "data_jumlah_selisih_p3":
        return str(p["nilai"][p["i"]] - p["nilai"][p["j"]])
    if tid == "pecahan_bandingkan_cerita":
        return f'{p["b"] - p["a"]}/{p["d"]}'
    if tid == "ukur_campuran_cerita":
        return str(p["m"] * 100 + p["cm"])
    if tid == "data_agar_sama_banyak":
        return str(p["skala"] * (p["ikon"][p["i"]] - p["ikon"][p["j"]]))
    if tid == "keliling_sisi_hilang":
        return str(p["l"])
    if tid == "pecahan_bagian_sama":
        panjang = [[int(x) for x in potong.split("-")] for potong in p["potongan"]]
        return str(sum(1 for cm in panjang if len(cm) == 2 and cm[0] == cm[1]))
    if tid == "pecahan_dari_kumpulan_awal":
        return str(p["n"] // p["d"])
    if tid == "pecahan_cerita_sisa_awal":
        return str(p["n"] - p["n"] // p["d"])
    if tid == "ukur_panjang_baku_awal":
        return str(p["b"] - p["a"])
    if tid == "data_selisih_awal":
        return str(p["nilai"][p["i"]] - p["nilai"][p["j"]])
    if tid == "data_cerita_dua_langkah_awal":
        return str(p["nilai"][p["i"]] + p["nilai"][p["j"]] - p["nilai"][p["k"]])
    if tid == "lama_jam_penuh_awal":
        return str(p["selesai"] - p["mulai"])
    if tid == "bangun_gabung_awal":
        return str((2, 4, 2, 2)[p["susunan"]] * p["n"])
    if tid in ("lebih_panjang_berat_awal", "data_terbanyak_awal"):
        pilih = max if p["besar"] else min
        indeks = p["nilai"].index(pilih(p["nilai"]))
        if tid == "data_terbanyak_awal":
            return (("apel", "jeruk", "mangga", "pisang"), ("merah", "biru", "hijau", "kuning"),
                    ("kucing", "kelinci", "ikan", "burung"))[p["data"]][indeks]
        daftar = (("pensil", "sedotan", "krayon", "sendok", "sisir", "penggaris"),
                  ("buku", "apel", "jeruk", "mainan", "kotak pensil", "botol"))[p["ukur"]]
        return daftar[p["benda"][indeks]]
    if tid == "turus_baca_awal":
        return str(p["nilai"][p["i"]])
    if tid == "urut_kejadian_waktu_awal":
        geser = {"besok": 1, "lusa": 2, "kemarin": -1, "kemarin lusa": -2}[p["kata"]]
        return ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")[(p["h"] + geser) % 7]
    if tid == "posisi_benda_awal":
        # Patokan di posisi kedua (arah kanan) atau ketiga (arah kiri) dari kiri.
        benda = ("bola", "topi", "buku", "gelas", "boneka", "tas", "sepatu", "jam")
        return benda[p["benda"][2 if p["arah"] == "kanan" else 1]]
    if tid == "cerita_tambah_kurang_awal":
        tanda = 1 if p["varian"] == "tambah_kurang" else -1
        return str(p["a"] + tanda * p["b"] - tanda * p["c"])
    if tid == "ukur_tak_baku_cerita":
        return str(p["p"] + (p["p"] - p["s"]))
    if tid == "data_selisih_gambar_awal":
        return str(p["nilai"][p["i"]] + p["t"] - p["nilai"][p["j"]])
    if tid == "pola_bangun_awal":
        return ("segitiga", "persegi", "lingkaran", "persegi panjang")[p["urutan"][p["panjang"] % 4]]
    if tid == "pecahan_dari_jumlah_cerita":
        pasangan = ((Fraction(1, 4), Fraction(1, 2)), (Fraction(1, 3), Fraction(1, 6)),
                    (Fraction(1, 2), Fraction(1, 3)), (Fraction(1, 4), Fraction(1, 3)),
                    (Fraction(1, 5), Fraction(2, 5)), (Fraction(1, 6), Fraction(1, 2)),
                    (Fraction(2, 5), Fraction(1, 4)), (Fraction(3, 8), Fraction(1, 4)),
                    (Fraction(2, 3), Fraction(1, 6)), (Fraction(3, 10), Fraction(2, 5)),
                    (Fraction(1, 3), Fraction(2, 5)), (Fraction(3, 4), Fraction(1, 6)))[p["pasangan"]]
        sisa = p["n"] * (1 - pasangan[0] - pasangan[1])
        assert sisa.denominator == 1 and sisa > 0
        return str(sisa.numerator)
    if tid == "rata_rata_nilai_hilang":
        return str(p["hilang"])
    return str(p["p"] * p["l"])


@pytest.mark.parametrize("tid,level", PASANGAN_LEVEL)
def test_kunci_sama_dengan_rumus_mandiri(tid, level):
    for seed in range(300):
        soal = _soal(tid, seed, level)
        assert soal.kunci == _kunci_mandiri(tid, soal.parameter), (tid, level, seed)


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


@pytest.mark.parametrize("level,jumlah", [("P1", 9), ("P2", 8), ("P3", 10), ("P4", 7), ("P5", 5), ("P6", 5)])
def test_pg_empat_opsi_tanpa_gagal(hidup, level, jumlah):
    paket = topics.ambil(TOPIK)
    for seed in range(150):
        lembar = buat_lembar_pilihan(seed, level=level, topik=paket)
        assert len(lembar.soal) == jumlah


# --- isi kelas 5 (disetujui Pemilik 29 Nov 2026) -----------------------------

def test_p5_lembar_blueprint_kelas_5_selalu_tersusun(hidup):
    # buat_sesi menolak cek ("Cek gagal disusun") bila PG atau urutan gagal: anak tidak bisa mulai.
    import cek_sesi_blueprint

    paket, _id, level = cek_sesi_blueprint.paket_blueprint(5)
    for seed in range(300):
        lembar = buat_lembar_pilihan(seed, level=level, topik=paket)
        assert tuple(s.template_id for s in lembar.soal) == cek_materi.urutan_template(5), seed


def _nilai_pilihan(teks):
    """Nilai angka satu opsi: pecahan "a/b", persen "25%", atau desimal berkoma."""
    if teks.endswith("%"):
        return Fraction(teks[:-1].replace(",", ".")) / 100
    if "/" in teks:
        return _nilai_pecahan(teks)
    return Fraction(teks.replace(",", "."))


@pytest.mark.parametrize("tid", ["desimal_persen_ingat", "pecahan_jumlah_cerita", "pecahan_dari_jumlah_cerita",
                                 "satuan_baku_ingat", "hitung_dua_langkah_cerita"])
def test_p5_kunci_dan_pengecoh_beda_nilai(tid):
    # PG tidak boleh punya dua opsi bernilai sama (mis. 2/5 dan 4/10, atau 1/10 dan 10%).
    for seed in range(2000):
        soal = _soal(tid, seed, "P5")
        nilai = [_nilai_pilihan(soal.kunci)] + [_nilai_pilihan(m.jawaban) for m in soal.malrule]
        assert len(set(nilai)) == len(nilai) >= 4, (tid, seed, soal.parameter)


def test_p5_pecahan_jumlah_beda_penyebut_kunci_paling_sederhana_kurang_dari_satu():
    for seed in range(2000):
        p = _soal("pecahan_jumlah_cerita", seed, "P5").parameter
        assert p["d"] != p["d2"]
        assert Fraction(p["a"], p["d"]).denominator == p["d"] and Fraction(p["b"], p["d2"]).denominator == p["d2"]
        assert Fraction(p["a"], p["d"]) + Fraction(p["b"], p["d2"]) < 1


def test_p5_pecahan_jumlah_pengecoh_pola_mockup():
    # Mockup laporan v2: "1/2 + 1/3 = 2/5" (pembilang dan penyebut dijumlahkan sekaligus).
    soal = topics.ambil(TOPIK).templates["pecahan_jumlah_cerita"](nama=0, minuman=0, d=2, a=1, b=1, d2=3)
    mal = {m.id: m.jawaban for m in soal.malrule}
    assert soal.kunci == "5/6"
    assert mal == {"pecahan_cerita.jumlah_semua": "2/5", "pecahan_cerita.pembilang_tetap": "2/6",
                   "pecahan_cerita.satu_bagian": "1/2"}


def test_p5_pecahan_dari_jumlah_sisa_bukan_salah_satu_bagian():
    for seed in range(1000):
        p = _soal("pecahan_dari_jumlah_cerita", seed, "P5").parameter
        assert p["pasangan"] >= 6
        (p1, q1), (p2, q2) = topic_cek_blueprint._PASANGAN_PECAHAN[p["pasangan"]]
        bag1, bag2 = p["n"] * p1 // q1, p["n"] * p2 // q2
        assert p["n"] - bag1 - bag2 not in (bag1, bag2), (seed, p)


def test_p5_satuan_baku_dalam_batas_kelas_5_dan_semua_pasangan_muncul():
    terlihat = set()
    for seed in range(1000):
        soal = _soal("satuan_baku_ingat", seed, "P5")
        nilai = [int(soal.kunci)] + [int(m.jawaban) for m in soal.malrule]
        assert max(nilai) <= 100_000, (seed, soal.parameter)
        terlihat.add(soal.parameter["pasangan"])
    assert terlihat == set(range(8))


def test_p5_desimal_persen_semua_varian_dan_tabel_baku():
    lihat = {(p["varian"], p["indeks"]) for p in (_soal("desimal_persen_ingat", s, "P5").parameter for s in range(500))}
    assert lihat == {(v, i) for v, daftar in topic_cek_blueprint._INDEKS_BAKU.items() for i in daftar}
    soal = topics.ambil(TOPIK).templates["desimal_persen_ingat"](varian="desimal_persen", indeks=1)
    assert (soal.teks, soal.kunci) == ("Ubah 0,25 ke bentuk persen.", "25%")
    assert {m.jawaban for m in soal.malrule} == {"2,5%", "0,25%", "250%"}


def test_p5_dua_langkah_perkalian_dua_angka():
    for seed in range(300):
        p = _soal("hitung_dua_langkah_cerita", seed, "P5").parameter
        assert 12 <= p["a"] <= 25 and 12 <= p["b"] <= 40 and 0 < p["a"] * p["b"] - p["c"]


# --- sesi cek 20 soal -------------------------------------------------------

def test_sakelar_mati_kelas_4_tetap_15_soal(kon, mati):
    anak = tambah_anak(kon, "Anak Sintetis", "guru-a", 4)
    hasil = cek_gratis.mulai(kon, ID_A, anak, "guru-a", True, SEKARANG, seed=11)
    assert len(database.isi_sesi(kon, hasil["sesi_id"])) == 15


@pytest.mark.parametrize("kelas", [1, 2])
def test_kelas_1_2_materi_dasar_mati_ditolak_tanpa_menulis_sesi(kon, hidup, monkeypatch, kelas):
    monkeypatch.setenv("OSN_MATERI_DASAR", "0")
    anak = tambah_anak(kon, "Anak Sintetis", "guru-a", kelas)
    sebelum = kon.execute("SELECT COUNT(*) FROM sesi").fetchone()[0]
    with pytest.raises(cek_gratis.CekBelumTersedia):
        cek_gratis.mulai(kon, ID_A, anak, "guru-a", True, SEKARANG, seed=11)
    assert kon.execute("SELECT COUNT(*) FROM sesi").fetchone()[0] == sebelum


@pytest.mark.parametrize("kelas", [1, 2])
def test_sakelar_mati_kelas_1_2_tetap_15_soal(kon, mati, monkeypatch, kelas):
    monkeypatch.setenv("OSN_MATERI_DASAR", "1")
    anak = tambah_anak(kon, "Anak Sintetis", "guru-a", kelas)
    hasil = cek_gratis.mulai(kon, ID_A, anak, "guru-a", True, SEKARANG, seed=11)
    assert len(database.isi_sesi(kon, hasil["sesi_id"])) == 15


def test_sakelar_mati_kelas_3_tetap_15_soal(kon, mati):
    anak = tambah_anak(kon, "Anak Sintetis", "guru-a", 3)
    hasil = cek_gratis.mulai(kon, ID_A, anak, "guru-a", True, SEKARANG, seed=11)
    assert len(database.isi_sesi(kon, hasil["sesi_id"])) == 15


def test_sakelar_mati_kelas_5_tetap_15_soal(kon, mati):
    anak = tambah_anak(kon, "Anak Sintetis", "guru-a", 5)
    hasil = cek_gratis.mulai(kon, ID_A, anak, "guru-a", True, SEKARANG, seed=11)
    assert len(database.isi_sesi(kon, hasil["sesi_id"])) == 15


@pytest.mark.parametrize("kelas", KELAS_BLUEPRINT)
@pytest.mark.parametrize("seed", [1, 7, 42, 999])
def test_sakelar_hidup_kelas_blueprint_dua_puluh_soal_berurutan(kon, hidup, seed, kelas):
    anak = tambah_anak(kon, "Anak Sintetis", "guru-a", kelas)
    hasil = cek_gratis.mulai(kon, ID_A, anak, "guru-a", True, SEKARANG, seed=seed)
    isi = database.isi_sesi(kon, hasil["sesi_id"])
    assert tuple(b["template_id"] for b in isi) == cek_materi.urutan_template(kelas)
    sesi = kon.execute("SELECT topik, level, format_jawaban FROM sesi WHERE id = ?", (hasil["sesi_id"],)).fetchone()
    assert sesi["topik"] == cek_materi.id_topik_sesi(kelas) and sesi["format_jawaban"] == "pilihan_ganda"
    assert sesi["level"] == cek_materi.LEVEL_KELAS[kelas]
    assert topics.dari_sesi(sesi["topik"]).id == sesi["topik"]
    jumlah = kon.execute("SELECT jumlah_soal FROM cek_gratis WHERE sesi_id = ?", (hasil["sesi_id"],)).fetchone()[0]
    assert jumlah == 20


def _harapan_jumlah_opsi(baris, kelas):
    """Jumlah opsi sesuai kebijakan dasar + keputusan kelas 4-6 (2 Des 2026)."""
    import json
    from dataclasses import replace
    soal = replace(REGISTRI[baris["template_id"]](**json.loads(baris["parameter"])), level=baris["level"])
    dasar = kebijakan_soal(soal)[0]
    if kelas >= 4 and dasar == "tiga-v1":
        try:
            kandidat(soal, 3)
            return 4
        except ValueError:
            pass
    return JUMLAH_OPSI[dasar]


@pytest.mark.parametrize("kelas", (1, 3, 4, 5, 6))
@pytest.mark.parametrize("seed", [1, 7, 42])
def test_jumlah_opsi_cek_blueprint_per_kelas(kon, hidup, kelas, seed):
    # Keputusan Pemilik 2 Des 2026: kelas 1-3 memakai kebijakan dasar, kelas 4-6 naik
    # ke empat opsi bila pengecoh ketiga sah (tanpa angka rekaan).
    anak = tambah_anak(kon, "Anak Sintetis", "guru-a", kelas)
    sesi_id = cek_gratis.mulai(kon, ID_A, anak, "guru-a", True, SEKARANG, seed=seed)["sesi_id"]
    pilihan = daftar_pilihan(kon, sesi_id)
    baris = database.isi_sesi(kon, sesi_id)
    assert len(pilihan) == len(baris) == 20
    for b in baris:
        assert len(pilihan[b["sesi_soal_id"]].opsi) == _harapan_jumlah_opsi(b, kelas)
    if kelas >= 4:
        assert any(len(p.opsi) == 4 for p in pilihan.values())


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
    assert {k for k, _b, _t in per} == {cek_materi.NAMA_MATERI[m] for m in cek_materi.urutan_materi(4)}
    assert all(t == 4 and b == 2 for _k, b, t in per)
    assert nama is not None


@pytest.mark.parametrize("kelas", KELAS_BLUEPRINT)
def test_pembaca_proses_kelas_blueprint_materi_dan_tingkat(kon, hidup, kelas):
    anak = tambah_anak(kon, "Anak Sintetis", "guru-a", kelas)
    sesi_id = cek_gratis.mulai(kon, ID_A, anak, "guru-a", True, SEKARANG, seed=3)["sesi_id"]
    _jawab_semua(kon, sesi_id)
    tandai_selesai(kon, sesi_id)
    cek_gratis.selesaikan_sesi(kon, sesi_id, SEKARANG)
    cek_id = kon.execute("SELECT id FROM cek_gratis WHERE sesi_id = ?", (sesi_id,)).fetchone()[0]
    proses = cek_ringkasan_proses.proses_untuk_order(kon, anak, cek_id, ID_A)
    peta = cek_materi.peta_template_materi(kelas)
    assert len(proses["soal"]) == 20
    for butir, (tingkat, materi, tid) in zip(proses["soal"], cek_materi.BLUEPRINT[kelas]):
        assert butir["materi"] == cek_materi.NAMA_MATERI[materi] == peta[tid]
        assert butir["tingkat"] == tingkat
