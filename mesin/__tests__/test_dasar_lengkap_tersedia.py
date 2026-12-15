"""Bilangan Dasar kelas 1-2 selalu memuat lima jenis soal di semua pintu pembuatan.

Dulu empat jenis selain penjumlahan di balik sakelar OSN_DASAR_LENGKAP (pensiun 15 Des 2026, lihat
test_sakelar_pensiun). Data sintetis.
"""
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

import assistant_actions
import assistant_catalog
import database
import generator
import question_variants_ui
import topics
from choice_generation import buat_lembar_pilihan
from http_test_kit import SANDI_GURU, ServerUji

TOPIK = "bilangan-dasar"
TAMBAH = "tambah_dasar"
LAINNYA = ("kurang_dasar", "bilangan_hilang", "nilai_tempat", "bandingkan_bilangan")
SEMUA = {TAMBAH, *LAINNYA}
LEVEL = ("P1", "P2")
AKAR_MESIN = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("level", LEVEL)
def test_lembar_bawaan_memuat_dua_soal_per_jenis_termasuk_pilihan_ganda(level):
    assert set(topics.ambil(TOPIK).komposisi_untuk(level)) == SEMUA
    for seed in range(20):
        for buat in (generator.buat_lembar, buat_lembar_pilihan):
            jenis = [soal.template_id for soal in buat(seed, level=level, topik=TOPIK).soal]
            assert {tid: jenis.count(tid) for tid in SEMUA} == dict.fromkeys(SEMUA, 2), (buat.__name__, seed)


@pytest.mark.parametrize("level", LEVEL)
def test_gabungan_dan_contoh_di_ui_memuat_semua_jenis(level):
    assert set(topics.gabungan([TOPIK, "pola-bilangan"]).komposisi_untuk(level)) >= SEMUA
    assert len(question_variants_ui._pola_soal(TOPIK, level)) > 1


def test_pendamping_boleh_mengusulkan_setiap_jenis():
    assert {t.id for t in assistant_catalog.buat_katalog().template} >= SEMUA
    for tid in sorted(SEMUA):
        assert assistant_actions.validasi_usulan(
            {"topik_id": TOPIK, "level": "P1", "template_ids": [tid], "jumlah_soal": 10})


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "dasar-lengkap-sintetis.db"
    database.siapkan(path)
    with database.buka(path) as kon:
        yield kon


def _jenis_sesi(kon, sesi):
    return {baris[0] for baris in kon.execute(
        "SELECT so.template_id FROM sesi_soal ss JOIN soal so ON so.id = ss.soal_id WHERE ss.sesi_id = ?", (sesi,))}


@pytest.mark.parametrize("format_jawaban", ("isian", "pilihan_ganda"))
@pytest.mark.parametrize("level", LEVEL)
def test_sesi_database_memuat_semua_jenis(db, level, format_jawaban):
    siswa = database.tambah_siswa(db, "Sintetis", tingkat="P3", pemilik="guru")
    sesi = database.buat_sesi(db, siswa, 5, topik=TOPIK, level=level, format_jawaban=format_jawaban)
    assert _jenis_sesi(db, sesi) == SEMUA


@pytest.mark.parametrize("tid", LAINNYA)
def test_remedial_dari_riwayat_setiap_jenis_bisa_dibuat(db, tid):
    siswa = database.tambah_siswa(db, "Sintetis", tingkat="P3", pemilik="guru")
    sesi = database.buat_sesi_dari_urutan(db, siswa, 3, (tid,), topik=TOPIK, level="P1")
    butir = database.isi_sesi(db, sesi)[0]
    jawaban = database.simpan_jawaban(db, butir["sesi_soal_id"], jawaban="999", cara="hitung")
    database.simpan_diagnosis(db, jawaban, benar=False, kode_usulan="K", kode_final="K", alasan="Sintetis")
    db.execute("UPDATE sesi SET selesai='2026-11-01', direview='2026-11-01' WHERE id=?", (sesi,))
    remedial = database.buat_sesi_dari_urutan(db, siswa, 4, (tid,) * 10, topik=TOPIK, level="P1", jenis="remedial",
                                              sumber_sesi_id=sesi)
    assert _jenis_sesi(db, remedial) == {tid}


@pytest.fixture
def server(tmp_path, monkeypatch):
    srv = ServerUji(tmp_path, monkeypatch)
    with srv.buka() as kon:
        srv.siswa = database.tambah_siswa(kon, "Anak Sintetis T3", "P3", pemilik="guru")
    try:
        yield srv
    finally:
        srv.berhenti()


@pytest.mark.parametrize("level", LEVEL)
def test_http_latihan_guru_memuat_semua_jenis(server, level):
    kode, _, _ = server.minta("/sesi-baru/%d" % server.siswa, auth=("guru", SANDI_GURU),
                              data={"topik": TOPIK, "variasi_dasar": level})
    assert kode == 200
    with server.buka() as kon:
        assert _jenis_sesi(kon, kon.execute("SELECT MAX(id) FROM sesi").fetchone()[0]) == SEMUA


SKRIP_LEMBAR = """
import json
import pasang_inti
import generator
print(json.dumps([[s.tanda_tangan for s in generator.buat_lembar(n, level=level, topik='bilangan-dasar').soal]
                  for level in ('P1', 'P2') for n in range(21)]))
"""


def _lembar(hashseed):
    hasil = subprocess.run([sys.executable, "-c", SKRIP_LEMBAR], cwd=AKAR_MESIN, capture_output=True, text=True,
                           env={**os.environ, "PYTHONHASHSEED": hashseed}, timeout=180)
    assert hasil.returncode == 0, hasil.stderr
    return json.loads(hasil.stdout)


def test_lembar_deterministik_lintas_proses():
    assert _lembar("0") == _lembar("123")
