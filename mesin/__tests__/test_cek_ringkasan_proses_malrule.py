"""Pemetaan jawaban PG salah ke kode malrule di pembaca proses, diuji empiris pada cek sintetis kelas 3-6.

Setiap opsi salah dijawab lewat jalur sungguhan (`cek_gratis.mulai`, opsi PG terkunci). Kode yang dibaca pembaca
harus sama persis dengan tabel `malrule` untuk jawaban itu: opsi dari malrule -> kode itu; pengecoh lain -> tanpa
kode (jatuh ke konsep). Blueprint cek tetap per kelas (hanya parameter yang berubah menurut seed), sehingga hanya
template blueprint yang bisa diukur di jalur nyata. Angka kecocokan dicetak lewat `ukur_kecocokan` dan dilaporkan
apa adanya; tidak ada ambang kecocokan.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import choice_store  # noqa: E402
import cek_ringkasan_proses as crp  # noqa: E402
import database  # noqa: E402
import peta_aspek  # noqa: E402
import peta_jenis_kesalahan  # noqa: E402
from cek_gratis_kit import ID_A, mulai_cek, tambah_anak  # noqa: E402
from harian_mutasi_kit import uji_mutasi  # noqa: E402
from reports import diagnosa_murid  # noqa: E402

TES_MALRULE = "test_cek_ringkasan_proses_malrule.py"
SALIN_MALRULE = ("cek_gratis_kit.py", "harian_mutasi_kit.py", TES_MALRULE)
GURU = "guru-a"
KELAS_UJI = (3, 4, 5, 6)
SEED_UJI = tuple(range(1, 41))
DETIK_UJI = 30  # di atas ambang "terlalu cepat" supaya uji pemetaan kode tidak tercampur prioritas cepat
# Blueprint 15 soal per kelas, diamati pada 120 seed (satu pola multiset per kelas). Template di luar ini tidak
# pernah muncul di cek, sehingga tidak bisa diukur lewat jalur nyata.
BLUEPRINT_CEK = {
    3: ("diagram_batang_garis", "jangkauan_data", "luas_kotak_satuan", "median_modus", "nilai_tempat_ribuan",
        "pecahan_bagian_dasar", "pembagian_dasar", "perkalian_dasar", "piktogram", "simetri_bangun", "tabel_turus"),
    4: ("jam_menit_detik", "jam_selesai", "jumlah_sudut_segitiga", "keliling_luas_datar",
        "luas_segitiga_jajargenjang", "nilai_tempat_ribuan", "pecahan_bagian_dasar", "pembagian_dasar",
        "perkalian_dasar", "satuan_kuantitas", "satuan_waktu_lama", "sudut_pelurus_berpenyiku",
        "tangga_satuan_campuran"),
    5: ("debit", "fpb_dua_bilangan", "jumlah_sudut_segitiga", "kecepatan_jarak_waktu", "keliling_luas_datar",
        "luas_segitiga_jajargenjang", "operasi_berkurung", "pecahan_kali_bagi", "pecahan_operasi_campuran",
        "perbandingan_berbalik", "perbandingan_senilai", "satuan_konversi", "sudut_luar_segitiga",
        "sudut_pelurus_berpenyiku", "urutan_operasi_1"),
    6: ("berpapasan", "fpb_dua_bilangan", "keliling_luas_datar", "kerja_bersama", "lingkaran_keliling_luas",
        "luas_segiempat_lain", "luas_segitiga_jajargenjang", "menyusul", "operasi_berkurung", "pecahan_kali_bagi",
        "pecahan_operasi_campuran", "perbandingan_berbalik", "perbandingan_senilai", "sudut_luar_segitiga",
        "urutan_operasi_1"),
}


def _sesi_cek(kon, kelas: int, seed: int):
    """Satu anak sintetis baru per (kelas, seed); cek UNIQUE per anak. Mengembalikan (anak, sesi_id)."""
    anak = tambah_anak(kon, "Anak Sintetis %d-%d" % (kelas, seed), GURU, kelas)
    return anak, mulai_cek(kon, ID_A, anak, GURU, seed=seed)


def _kode_tabel(kon, soal_id: int, nilai: str):
    """Kode malrule untuk jawaban `nilai` pada soal ini menurut tabel; None bila tidak tepat satu cocok."""
    kodes = [m["kode"] for m in database.malrule_soal(kon, soal_id) if m["jawaban"] == nilai]
    return kodes[0] if len(kodes) == 1 else None


def _pengecoh_salah(kon, sesi_id: int) -> list:
    """(sesi_soal_id, template_id, soal_id, kunci, [nilai opsi salah]) per soal, urut nomor."""
    pilihan = choice_store.daftar_pilihan(kon, sesi_id)
    return [(b["sesi_soal_id"], b["template_id"], b["soal_id"], b["kunci"],
             [o.nilai for o in pilihan[b["sesi_soal_id"]].opsi if o.nilai != b["kunci"]])
            for b in database.isi_sesi(kon, sesi_id)]


def ukur_kecocokan(kon, sesi_id: int) -> list:
    """Jawab setiap opsi salah satu per putaran; kembalikan (template_id, kode_tabel, kode_pembaca) per jawaban.

    Putaran ke-k menjawab tiap soal dengan opsi salah ke-k (bila ada). Setelah tiap putaran, kode pembaca
    dibandingkan dengan tabel untuk butir yang baru dijawab.
    """
    daftar = _pengecoh_salah(kon, sesi_id)
    putaran_maks = max(len(salah) for *_, salah in daftar)
    hasil = []
    for k in range(putaran_maks):
        for sesi_soal_id, _, _, _, salah in daftar:
            if len(salah) > k:
                database.simpan_jawaban(kon, sesi_soal_id, jawaban=salah[k], detik=DETIK_UJI)
        kode_baca = crp._kode_malrule(kon, sesi_id)
        for sesi_soal_id, template_id, soal_id, _, salah in daftar:
            if len(salah) > k:
                hasil.append((template_id, _kode_tabel(kon, soal_id, salah[k]), kode_baca.get(sesi_soal_id)))
    return hasil


def _ukur_semua_kelas(kon) -> dict:
    """kelas -> (template yang muncul di sesi, daftar kecocokan) untuk semua seed uji."""
    hasil = {}
    for kelas in KELAS_UJI:
        muncul, tercatat = set(), []
        for seed in SEED_UJI:
            _, sesi_id = _sesi_cek(kon, kelas, seed)
            muncul |= {b["template_id"] for b in database.isi_sesi(kon, sesi_id)}
            tercatat += ukur_kecocokan(kon, sesi_id)
        hasil[kelas] = (muncul, tercatat)
    return hasil


@pytest.fixture()
def kon(tmp_path):
    jalur = tmp_path / "malrule.db"
    database.siapkan(jalur)
    with database.buka(jalur) as koneksi:
        yield koneksi


def test_kode_pembaca_sama_persis_dengan_tabel_malrule_di_semua_kelas(kon):
    # Arrange
    ukuran = _ukur_semua_kelas(kon)
    tercatat = [catatan for _, daftar in ukuran.values() for catatan in daftar]

    # Act
    tidak_sama = [(t, tabel, baca) for t, tabel, baca in tercatat if tabel != baca]

    # Assert
    assert tercatat, "tidak ada jawaban salah yang terukur"
    assert tidak_sama == []


def test_blueprint_cek_tetap_per_kelas_dan_setiap_templatenya_terjawab_salah(kon):
    # Arrange
    ukuran = _ukur_semua_kelas(kon)

    # Act
    blueprint_berubah = {k: sorted(muncul) for k, (muncul, _) in ukuran.items()
                         if sorted(muncul) != sorted(BLUEPRINT_CEK[k])}
    terukur = {t for _, daftar in ukuran.values() for t, _, _ in daftar}
    tanpa_jawaban_salah = {k: sorted(set(BLUEPRINT_CEK[k]) - terukur) for k in KELAS_UJI}

    # Assert
    assert blueprint_berubah == {}
    assert all(v == [] for v in tanpa_jawaban_salah.values()), tanpa_jawaban_salah


def test_pembaca_proses_tanpa_kode_diagnosis_dan_berkunci_persis(kon):
    # Arrange
    anak, sesi_id = _sesi_cek(kon, 5, SEED_UJI[0])
    ukur_kecocokan(kon, sesi_id)
    cek_id = kon.execute("SELECT id FROM cek_gratis WHERE siswa_id = ?", (anak,)).fetchone()[0]

    # Act
    proses = crp.proses_untuk_order(kon, anak, cek_id, ID_A)
    teks = json.dumps(proses, ensure_ascii=False)

    # Assert
    assert all(set(butir) == set(crp.KUNCI_SOAL_V4) for butir in proses["soal"])
    jenis_sah = (None, *peta_jenis_kesalahan.JENIS_KESALAHAN)
    assert all(butir["jenis"] in jenis_sah for butir in proses["soal"])
    assert all(butir["tingkat"] in (None, 1, 2, 3, 4) for butir in proses["soal"])
    assert '"kode"' not in teks and '"jawaban"' not in teks and '"alasan"' not in teks


def test_tingkat_butir_mengikuti_template_sesi_itu_sendiri(kon):
    # Arrange
    anak, sesi_id = _sesi_cek(kon, 4, SEED_UJI[1])
    cek_id = kon.execute("SELECT id FROM cek_gratis WHERE siswa_id = ?", (anak,)).fetchone()[0]
    templat = [b["template_id"] for b in database.isi_sesi(kon, sesi_id)]

    # Act
    proses = crp.proses_untuk_order(kon, anak, cek_id, ID_A)

    # Assert
    assert [b["tingkat"] for b in proses["soal"]] == [peta_aspek.tingkat_untuk(t) for t in templat]


def test_jenis_kosong_untuk_jawaban_benar_atau_dilewati(kon):
    # Arrange
    anak, sesi_id = _sesi_cek(kon, 3, SEED_UJI[2])
    cek_id = kon.execute("SELECT id FROM cek_gratis WHERE siswa_id = ?", (anak,)).fetchone()[0]
    for baris in database.isi_sesi(kon, sesi_id)[:4]:
        database.simpan_jawaban(kon, baris["sesi_soal_id"], jawaban=baris["kunci"], detik=DETIK_UJI)
    diagnosa_murid(kon, sesi_id)

    # Act
    proses = crp.proses_untuk_order(kon, anak, cek_id, ID_A)

    # Assert
    assert [b["jenis"] for b in proses["soal"][:4]] == [None] * 4
    assert all(b["jenis"] is None for b in proses["soal"][4:])


# --- mutasi guard baru: kode tidak boleh bocor ke butir ---------------------------------------

def test_mutasi_kode_bocor_ke_butir_tertangkap(tmp_path):
    uji_mutasi(tmp_path, "cek_ringkasan_proses.py",
               [('"materi": materi.get(baris["template_id"]),',
                 '"materi": materi.get(baris["template_id"]), "kode": kode_butir.get(baris["id"]),')],
               TES_MALRULE, "test_pembaca_proses_tanpa_kode_diagnosis_dan_berkunci_persis", SALIN_MALRULE)
