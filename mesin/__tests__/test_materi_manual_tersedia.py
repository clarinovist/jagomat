"""Bilangan Sekolah dan Matematika Awal selalu tersedia, tetapi hanya lewat Latihan manual guru.

Dulu masing-masing di balik sakelar (pensiun 15 Des 2026, lihat test_sakelar_pensiun). Yang dijaga di sini: pembaca
mengenal topik dan jenisnya, lembar dan pilihan ganda bisa dibuat di semua level, dan kehadiran topik tidak mengubah
Campuran, siklus, target mastery, atau penawaran Pendamping; sidiknya direkam SEBELUM topik ada. Palang `hanya_manual`
per pintu diuji di test_hanya_manual_palang.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

import assistant_catalog
import generator
import question_context
import topics
from baseline_bilangan_sekolah import (DAFTAR_LATIHAN_BASELINE, SIDIK_BASELINE, SIDIK_REGISTRI_SEBELUM_BILANGAN_SEKOLAH,
                                       sidik, sidik_terukur)
from baseline_matematika_awal import (JENIS_PER_LEVEL, JUMLAH_REGISTRI_LAMA, SIDIK_KONTEKS_LAMA, SIDIK_REGISTRI_LAMA,
                                      TEMPLATE_AWAL, TOPIK_LAMA, konteks_lama)
from choice_generation import buat_lembar_pilihan

SEKOLAH, AWAL, BLUEPRINT = "bilangan-sekolah", "matematika-awal", "cek-blueprint"
JENIS_SEKOLAH = ("nilai_tempat_besar", "urutkan_bilangan", "tambah_kurang_bersusun", "kali_bagi_sekolah",
                 "kalimat_matematika")
JENIS = {SEKOLAH: {level: frozenset(JENIS_SEKOLAH) for level in ("P3", "P4", "P5")}, AWAL: JENIS_PER_LEVEL}
TOPIK_LEVEL = [(topik, level) for topik, per_level in JENIS.items() for level in per_level]
AKAR_MESIN = Path(__file__).resolve().parents[1]
FOLDER_TEST = Path(__file__).resolve().parent


# ── topik tersedia ───────────────────────────────────────────────────────

@pytest.mark.parametrize("topik", JENIS)
def test_pembaca_mengenal_topik_dan_persis_jenis_miliknya(topik):
    from rumus import kartu_untuk
    from template_labels import nama_tipe_soal
    from templates import REGISTRI
    from visual_inventory import inventaris_template
    semua = frozenset().union(*JENIS[topik].values())
    assert topik in topics.daftar_topik() and frozenset(topics.ambil(topik).templates) == semua
    inventaris = {baris["template_id"] for baris in inventaris_template()}
    for tid in semua:
        assert tid in REGISTRI and tid in topics.registri() and tid in inventaris, tid
        assert topics.pemilik_template(tid) == topik
        assert kartu_untuk(tid) is not None and nama_tipe_soal(tid) != tid, tid
    konteks = {(k.template_id, k.profil_parameter) for k in question_context.daftar_konteks()}
    assert konteks >= {(tid, level) for level, jenis in JENIS[topik].items() for tid in jenis}


def test_latihan_manual_menawarkan_topik_lama_ditambah_empat_yang_permanen():
    tambahan = ["bilangan-dasar", SEKOLAH, BLUEPRINT, AWAL]
    assert question_context.daftar_topik_latihan() == sorted(DAFTAR_LATIHAN_BASELINE + tambahan)


@pytest.mark.parametrize("topik,level", TOPIK_LEVEL)
def test_lembar_dan_pilihan_ganda_memuat_semua_jenis_level_itu(topik, level):
    question_context.validasi_pilihan([topik], level)
    lembar = generator.buat_lembar(11, level=level, topik=topik)
    assert {soal.template_id for soal in lembar.soal} == JENIS[topik][level]
    assert len(buat_lembar_pilihan(11, level=level, topik=topik).soal) == len(lembar.soal)


@pytest.mark.parametrize("topik,lain,level,jenis", [
    (SEKOLAH, "pola-bilangan", "P3", "nilai_tempat_besar"), (AWAL, "bilangan-dasar", "P1", "kenali_bentuk")])
def test_guru_boleh_menggabungkannya_dengan_topik_lain(topik, lain, level, jenis):
    paket = topics.gabungan([topik, lain])
    assert jenis in {soal.template_id for soal in generator.buat_lembar(4, level=level, topik=paket).soal}
    assert paket.hanya_manual is False  # paket ad-hoc milik guru, bukan topik terdaftar


def test_matematika_awal_bukan_topik_dasar_karena_memuat_kelas_3_ke_atas():
    assert question_context.topik_dasar(AWAL) is False
    assert len(generator.buat_lembar(2, level="P3", topik=AWAL).soal) == 10


# ── bagian lain aplikasi tidak berubah ───────────────────────────────────

def test_campuran_siklus_mastery_dan_pendamping_sama_dengan_sebelum_topik_ada():
    assert sidik_terukur() == SIDIK_BASELINE


def test_pendamping_hanya_bertambah_lima_jenis_bilangan_dasar():
    penawaran = assistant_catalog.buat_katalog(untuk_penawaran=True)
    dasar = topics.ambil("bilangan-dasar").templates
    assert [t.id for t in penawaran.template if t.id in dasar] == [
        "bandingkan_bilangan", "bilangan_hilang", "kurang_dasar", "nilai_tempat", "tambah_dasar"]
    assert not {t.id for t in penawaran.topik} & {SEKOLAH, AWAL}
    audit = {t.id for t in assistant_catalog.buat_katalog(untuk_penawaran=False).template}
    assert audit >= {*JENIS_SEKOLAH, *TEMPLATE_AWAL}, "audit registri utuh tetap mengenal ID"


def test_registri_dan_konteks_lama_utuh_dan_hanya_bertambah_isi_topik_baru():
    sekarang = sorted(topics.registri())
    blueprint = frozenset(topics.ambil(BLUEPRINT).templates)
    lama = [tid for tid in sekarang if tid not in TEMPLATE_AWAL and tid not in blueprint]
    assert len(sekarang) == JUMLAH_REGISTRI_LAMA + len(TEMPLATE_AWAL) + len(blueprint)
    assert sidik(lama) == SIDIK_REGISTRI_LAMA
    assert sidik([tid for tid in lama if tid not in JENIS_SEKOLAH]) == SIDIK_REGISTRI_SEBELUM_BILANGAN_SEKOLAH
    assert [topik for topik in topics.daftar_topik() if topik not in (AWAL, BLUEPRINT)] == TOPIK_LAMA
    assert sidik(konteks_lama()) == SIDIK_KONTEKS_LAMA


# ── proses terpisah (tidak ada ketergantungan pada urutan impor) ─────────

_KODE = r"""
import json, sys
sys.path.insert(0, %(akar)r); sys.path.insert(0, %(uji)r)
import pasang_inti
import baseline_bilangan_sekolah, generator, question_context
print(json.dumps({
    "sidik": baseline_bilangan_sekolah.sidik_terukur(),
    "latihan": question_context.daftar_topik_latihan(),
    "tanda": [[s.tanda_tangan for s in generator.buat_lembar(3, level=level, topik=topik).soal]
              for topik, level in %(topik_level)r],
}, sort_keys=True))
"""


def test_proses_baru_memberi_hasil_yang_sama():
    kode = _KODE % {"akar": str(AKAR_MESIN), "uji": str(FOLDER_TEST), "topik_level": TOPIK_LEVEL}
    hasil = subprocess.run([sys.executable, "-c", kode], env={**os.environ, "PYTHONHASHSEED": "123"},
                           capture_output=True, text=True, timeout=180)
    assert hasil.returncode == 0, hasil.stderr
    data = json.loads(hasil.stdout)
    assert data["sidik"] == SIDIK_BASELINE
    assert data["latihan"] == question_context.daftar_topik_latihan()
    assert data["tanda"] == [[s.tanda_tangan for s in generator.buat_lembar(3, level=level, topik=topik).soal]
                             for topik, level in TOPIK_LEVEL]
