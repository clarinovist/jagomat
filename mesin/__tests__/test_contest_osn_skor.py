"""Langkah 3 bank OSN: paket per format bank, batas asal kumpul sebanding, dan skor berbobot sesi tersimpan.

Event Corexis lama (bank NULL / Level 1 / Level 2) harus tetap memakai format dan batas lama byte-per-byte.
"""
from __future__ import annotations

import sqlite3

import pytest

import contest_event as CE
import contest_format_bank as FB
import contest_paket as PK
import contest_results_pages as RP
import contest_templates  # noqa: F401  (registry terisi)
import contest_core as C


def _baris(bank_id, isian=2, isian_sim=5):
    kon = sqlite3.connect(":memory:")
    kon.row_factory = sqlite3.Row
    kon.execute("CREATE TABLE lomba_event (id TEXT, nama TEXT, nama_pendek TEXT, tanggal TEXT, status TEXT, "
                "jumlah_soal INT, jumlah_isian INT, isian_simulasi INT, durasi_latihan_detik INT, "
                "durasi_simulasi_detik INT, target_harian INT, tampil_hitung_mundur INT, bank_id TEXT)")
    kon.execute("INSERT INTO lomba_event VALUES ('ev', 'Event', 'Ev', NULL, 'aktif', 10, ?, ?, 900, 3600, 2, 0, ?)",
                (isian, isian_sim, bank_id))
    return kon


@pytest.mark.parametrize("bank_id", [None, C.BANK_LEVEL_1, C.BANK_LEVEL_2])
def test_event_corexis_lama_tetap_format_corexis(bank_id):
    paket = CE.muat(_baris(bank_id), "ev")
    assert paket.bank_program is None
    assert paket.format_mode(PK.MODE_SIMULASI).jumlah_soal == 35
    assert (paket.jumlah_isian, paket.jumlah_isian_simulasi) == (2, 5)


def test_paket_program_menurunkan_jumlah_soal_dan_isian_nyata():
    import contest_bank as B
    k = CE.muat(_baris(B.BANK_OSN_K), "ev")
    sim_k = k.format_mode(PK.MODE_SIMULASI)
    assert (k.bank_program, sim_k.jumlah_soal, sim_k.isian_tampil, sim_k.jumlah_pg) == ("osn_k", 30, 0, 30)
    p = CE.muat(_baris(B.BANK_OSN_P), "ev")
    sim_p, lat_p = p.format_mode(PK.MODE_SIMULASI), p.format_mode(PK.MODE_LATIHAN)
    assert (sim_p.jumlah_soal, sim_p.isian_tampil, sim_p.jumlah_pg, lat_p.isian_tampil) == (20, 20, 0, 10)
    # Nilai mentah event tetap diteruskan ke perakit (store), bukan isian nyata.
    assert (p.jumlah_isian, p.jumlah_isian_simulasi) == (2, 5)
    assert (sim_p.jumlah_isian, lat_p.jumlah_isian) == (5, 2)


def test_paket_corexis_tetap_menolak_simulasi_selain_35():
    with pytest.raises(ValueError):
        PK.PaketLomba(id="x", nama="x", nama_pendek="x", tanggal_lomba=None, durasi_detik=900, jumlah_soal=10,
                      jumlah_isian=2, target_harian=2, tampil_hitung_mundur=False, jumlah_soal_simulasi=30)


@pytest.mark.parametrize("jumlah, batas", [(None, 12), (35, 12), (30, 10), (25, 8), (20, 6)])
def test_batas_terisi_simulasi_sebanding(jumlah, batas):
    assert PK.batas_terisi_simulasi(jumlah) == batas
    assert PK.asal_kumpul(3600, batas - 1, PK.MODE_SIMULASI, 3600, jumlah)
    assert not PK.asal_kumpul(3600, batas, PK.MODE_SIMULASI, 3600, jumlah)


def _butir_osn(jenis):
    osn = [t for t in contest_templates.semua_template() if t.bank == C.BANK_OSN and t.jenis == jenis]
    pilih = {t.tingkat: t for t in osn}
    return [(pilih[1].id, jenis, 1, True, False), (pilih[2].id, jenis, 2, True, False),
            (pilih[3].id, jenis, 3, False, False), (pilih[3].id, jenis, 3, False, True)]


@pytest.mark.parametrize("jenis, bank", [(C.JENIS_PG, "osn_k"), (C.JENIS_ISIAN, "osn_p")])
def test_skor_bobot_sesi_osn_simulasi(jenis, bank):
    butir = _butir_osn(jenis)
    assert FB.format_untuk_sesi([(t, j) for t, j, *_ in butir]) is FB.FORMAT_PER_BANK[bank]
    skor = FB.skor_bobot_sesi(PK.MODE_SIMULASI, butir)
    assert (skor.nama, skor.nilai, skor.maks) == ("Skor OSN", 2.25, 5.25)
    assert FB.skor_bobot_sesi(PK.MODE_LATIHAN, butir) is None


def test_sesi_corexis_dan_template_asing_tanpa_skor_bobot():
    l1 = [t for t in contest_templates.katalog(C.BANK_LEVEL_1)][:3]
    butir = [(t.id, t.jenis, t.tingkat, True, False) for t in l1]
    assert FB.skor_bobot_sesi(PK.MODE_SIMULASI, butir) is None
    assert FB.skor_bobot_sesi(PK.MODE_SIMULASI, [("tidak_ada", "pg", 1, True, False)]) is None
    campur = butir + _butir_osn(C.JENIS_PG)
    assert FB.skor_bobot_sesi(PK.MODE_SIMULASI, campur) is None


@pytest.mark.parametrize("nilai, teks", [(12.75, "12,75"), (30.0, "30"), (36.5, "36,5"), (0.0, "0")])
def test_angka_skor_koma_desimal(nilai, teks):
    assert FB.angka_skor(nilai) == teks


def test_teks_skor_bobot_untuk_hasil():
    class H:
        skor_bobot = FB.SkorBobot("Skor OSN", 12.75, 36.5)
    assert RP.teks_skor_bobot(H()) == "Skor OSN 12,75 dari 36,5"
    H.skor_bobot = None
    assert RP.teks_skor_bobot(H()) == ""
