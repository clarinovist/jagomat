"""Langkah 4 bank OSN: event berbank OSN-K/OSN-P lewat jalur store yang dipakai HTTP (DB sementara, data sintetis).

Membuktikan susunan sesi nyata (bukan hanya perakit): OSN-K Simulasi 30 PG, OSN-P 20 isian; Latihan 10 soal; event
Corexis lama tetap 35 soal; nilai terbaik di beranda hanya dari event terpilih; Latihan Fokus aman dengan template OSN;
hasil sesi OSN membawa Skor OSN.
"""
from __future__ import annotations

from collections import Counter

import pytest

import contest_anak as CA
import contest_assignment_store as AS
import contest_bank as B
import contest_core as C
import contest_event as CE
import contest_fokus_mulai as FM
import contest_paket as PK
import contest_results as R
import contest_store as T
import contest_templates
import database

SEKARANG = 1_800_000_000
ID_OSN_K, ID_OSN_P = "persiapan_osn_k_uji", "persiapan_osn_p_uji"


@pytest.fixture
def kon(tmp_path):
    path = tmp_path / "osn.db"
    database.siapkan(path)
    with database.buka(path) as k:
        for id_event, bank in ((ID_OSN_K, B.BANK_OSN_K), (ID_OSN_P, B.BANK_OSN_P)):
            k.execute(
                "INSERT INTO lomba_event(id, nama, nama_pendek, tanggal, status, kelas_min, kelas_maks, jumlah_soal, "
                "jumlah_isian, isian_simulasi, durasi_latihan_detik, durasi_simulasi_detik, target_harian, "
                "tampil_hitung_mundur, bank_id, diubah_epoch, diubah_oleh) "
                "VALUES (?, 'Persiapan OSN Uji', 'OSN Uji', NULL, 'aktif', 4, 6, 10, 2, 5, 1800, 3600, 2, 0, ?, 1, 'uji')",
                (id_event, bank))
        yield k


def _tugaskan(kon, paket_id):
    siswa = database.tambah_siswa(kon, "Anak Sintetis OSN", pemilik="guru")
    AS.atur(kon, siswa, aktif=True, target_harian=None, tampil_hitung_mundur=None, durasi_latihan_detik=None,
            durasi_simulasi_detik=None, tanggal_lomba=None, nama_lomba=None, sekarang=SEKARANG, oleh="uji",
            paket_id=paket_id)
    return siswa


def _mulai(kon, siswa, mode, sekarang=SEKARANG, seed=7):
    """Sama dengan `contest_http._mulai`: paket anak -> bank event -> pool -> store."""
    paket = CA.paket_untuk_anak(kon, siswa)
    pool = B.pool(CE.bank(kon, paket.id))
    return T.mulai_atau_lanjut(kon, siswa, sekarang, seed=seed, mode=mode,
                               durasi_detik=paket.format_mode(mode).durasi_detik, paket_id=paket.id, pool=pool)


def _jenis_sesi(kon, sesi_id):
    return Counter(r[0] for r in kon.execute("SELECT jenis FROM lomba_soal WHERE sesi_id = ?", (sesi_id,)))


def _template_sesi(kon, sesi_id):
    return [r[0] for r in kon.execute("SELECT template_id FROM lomba_soal WHERE sesi_id = ? ORDER BY nomor", (sesi_id,))]


@pytest.mark.parametrize("paket_id, mode, harapan", [
    (ID_OSN_K, PK.MODE_SIMULASI, {C.JENIS_PG: 30}),
    (ID_OSN_P, PK.MODE_SIMULASI, {C.JENIS_ISIAN: 20}),
    (ID_OSN_K, PK.MODE_LATIHAN, {C.JENIS_PG: 10}),
    (ID_OSN_P, PK.MODE_LATIHAN, {C.JENIS_ISIAN: 10}),
])
def test_sesi_event_osn_tersusun_sesuai_format(kon, paket_id, mode, harapan):
    siswa = _tugaskan(kon, paket_id)
    sesi = _mulai(kon, siswa, mode)
    assert sesi.jumlah_soal == sum(harapan.values())
    assert _jenis_sesi(kon, sesi.id) == harapan
    assert all(t.startswith("osn_") for t in _template_sesi(kon, sesi.id))
    paket = CA.paket_untuk_anak(kon, siswa)
    assert paket.format_mode(mode).jumlah_soal == sesi.jumlah_soal


def test_event_corexis_lama_tetap_35_soal_bank_bawaan(kon):
    siswa = _tugaskan(kon, PK.PAKET_AKTIF.id)
    assert CE.bank(kon, PK.PAKET_AKTIF.id) == B.BANK_BAWAAN
    sesi = _mulai(kon, siswa, PK.MODE_SIMULASI)
    assert sesi.jumlah_soal == 35
    assert not any(t.startswith("osn_") for t in _template_sesi(kon, sesi.id))
    T.kumpulkan(kon, siswa, sesi.id, SEKARANG + 1200)
    assert R.hasil_rinci(kon, siswa, sesi.id, SEKARANG + 1300).skor_bobot is None


def test_hasil_simulasi_osn_membawa_skor_osn(kon):
    siswa = _tugaskan(kon, ID_OSN_K)
    sesi = _mulai(kon, siswa, PK.MODE_SIMULASI)
    T.kumpulkan(kon, siswa, sesi.id, SEKARANG + 1200)
    hasil = R.hasil_rinci(kon, siswa, sesi.id, SEKARANG + 1300)
    assert hasil.skor_bobot.nama == "Skor OSN" and hasil.skor_bobot.nilai == 0
    bobot = {1: 1.0, 2: 1.25, 3: 1.5}
    assert hasil.skor_bobot.maks == pytest.approx(sum(bobot[b.tingkat] for b in hasil.butir))


def test_beranda_hanya_nilai_event_terpilih(kon):
    siswa = _tugaskan(kon, PK.PAKET_AKTIF.id)
    sesi = _mulai(kon, siswa, PK.MODE_LATIHAN)
    T.kumpulkan(kon, siswa, sesi.id, SEKARANG + 600)
    AS.atur(kon, siswa, aktif=True, target_harian=None, tampil_hitung_mundur=None, durasi_latihan_detik=None,
            durasi_simulasi_detik=None, tanggal_lomba=None, nama_lomba=None, sekarang=SEKARANG + 700, oleh="uji",
            paket_id=ID_OSN_K)
    ringkas = CA.muat_ringkas(kon, siswa, SEKARANG + 800)
    assert ringkas.paket.id == ID_OSN_K
    assert ringkas.riwayat == () and ringkas.nilai_terbaik is None and ringkas.terbaik_simulasi is None


def test_latihan_fokus_dengan_jenis_osn_tidak_campur_format(kon):
    siswa = _tugaskan(kon, ID_OSN_K)
    jenis = [t.id for t in B.pool(B.BANK_OSN_K)][:3]
    sesi = FM.mulai(kon, siswa, SEKARANG, jenis, seed=3, pool=contest_templates.semua_template(),
                    durasi_detik=1800, paket_id=ID_OSN_K)
    assert sesi.jumlah_soal == 10
    assert set(_template_sesi(kon, sesi.id)) <= set(jenis)
