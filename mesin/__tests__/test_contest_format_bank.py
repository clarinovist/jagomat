"""Format bank Mode Lomba (langkah 1 Bank Soal OSN): nilai Corexis sama dengan konstanta lama, format dipilih per pool,
dan perakit yang sama merakit bank sintetis 5 topik (Simulasi 30 PG). Murni: tanpa DB, tanpa `C.daftarkan`.
"""
from __future__ import annotations

import dataclasses
from collections import Counter

import pytest

import contest_bank as B
import contest_core as C
import contest_format_bank as FB
import contest_paket as PK
import contest_session as S
import contest_templates

KATALOG = contest_templates.katalog()
BANK_SINTETIS = "lomba_sintetis"
TOPIK_SINTETIS = ("bilangan", "operasi", "pengukuran", "bangun", "x5")
TOPIK_SENTINEL = "x6"      # tidak dipakai pool maupun format: bila perakit masih membaca C.TOPIK, test ini merah
SEEDS = range(1, 21)

FORMAT_SINTETIS = FB.FormatBank(
    id=BANK_SINTETIS,
    topik=TOPIK_SINTETIS,
    latihan=FB.FormatLatihan(
        jumlah_soal=10, isian_bawaan=0, isian_rentang=(0, 0), soal_per_topik_dasar=2,
        batas_per_tingkat=((1, (0, 10)), (2, (0, 10)), (3, (0, 10))), maks_inggris=10,
    ),
    simulasi=FB.FormatSimulasi(
        jumlah_soal=30,
        sebaran=(("bilangan", 6), ("operasi", 6), ("pengukuran", 6), ("bangun", 6), ("x5", 6)),
        isian_bawaan=0, isian_rentang=(0, 0), min_topik_isian=0, maks_isian_per_topik=2,
        maks_pakai_jenis=2, maks_inggris=10,
        batas_per_tingkat=((1, (0, 30)), (2, (0, 30)), (3, (0, 30))),
    ),
)


def _salin_ke_topik_sintetis(template: C.Template) -> C.Template:
    """Salinan template katalog di topik `x5`: id, keluarga, dan metadata soal ikut pindah; bank sintetis."""
    id_baru = f"x5_{template.id}"
    bangun_asli = template.bangun

    def bangun(parameter):
        return dataclasses.replace(bangun_asli(parameter), template_id=id_baru, topik="x5")

    return dataclasses.replace(
        template, id=id_baru, topik="x5", keluarga=f"x5_{template.keluarga or template.id}",
        bangun=bangun, bank=BANK_SINTETIS)


def _pool_lima_topik() -> list:
    """Template PG katalog di empat topik asli (bank sintetis) plus salinannya di topik `x5`."""
    pg = [template for template in KATALOG if template.jenis == C.JENIS_PG]
    asli = [dataclasses.replace(template, bank=BANK_SINTETIS) for template in pg]
    return asli + [_salin_ke_topik_sintetis(template) for template in pg]


@pytest.fixture
def lima_topik(monkeypatch):
    """`validasi_soal` hanya menerima topik `C.TOPIK`: tambahkan `x5` (dan sentinel) hanya selama test ini."""
    monkeypatch.setattr(C, "SEMUA_TOPIK", C.SEMUA_TOPIK + ("x5", TOPIK_SENTINEL))
    return _pool_lima_topik()


# --- format Corexis sama dengan konstanta lama ----------------------------------------------------

def test_format_corexis_latihan_sama_dengan_nilai_lama():
    # Arrange
    fl = FB.FORMAT_COREXIS.latihan
    # Act / Assert
    assert (fl.jumlah_soal, fl.isian_bawaan, fl.isian_rentang) == (10, 2, (0, 3))
    assert (fl.soal_per_topik_dasar, fl.maks_inggris) == (2, 1)
    assert dict(fl.batas_per_tingkat) == {1: (2, 4), 2: (2, 5), 3: (2, 4)}


def test_format_corexis_simulasi_sama_dengan_nilai_lama():
    # Arrange
    fs = FB.FORMAT_COREXIS.simulasi
    # Act / Assert
    assert (fs.jumlah_soal, fs.isian_bawaan, fs.isian_rentang) == (35, 5, (3, 5))
    assert dict(fs.sebaran) == {"bilangan": 9, "operasi": 9, "pengukuran": 8, "bangun": 9}
    assert (fs.min_topik_isian, fs.maks_isian_per_topik, fs.maks_pakai_jenis, fs.maks_inggris) == (3, 2, 2, 2)
    assert dict(fs.batas_per_tingkat) == {1: (7, 14), 2: (7, 17), 3: (7, 14)}


def test_format_corexis_topik_sama_dengan_topik_katalog():
    assert FB.FORMAT_COREXIS.topik == C.TOPIK


def test_alias_konstanta_modul_sesi_tetap_bernilai_corexis():
    assert S.JUMLAH_SOAL == 10 and S.JUMLAH_ISIAN == 2 and S.SOAL_PER_TOPIK_DASAR == 2
    assert S.BATAS_PER_TINGKAT == {1: (2, 4), 2: (2, 5), 3: (2, 4)}
    assert S.JUMLAH_SOAL_SIMULASI == 35 and S.JUMLAH_ISIAN_SIMULASI == 5
    assert S.SEBARAN_SIMULASI == {"bilangan": 9, "operasi": 9, "pengukuran": 8, "bangun": 9}
    assert S.BATAS_PER_TINGKAT_SIMULASI == {1: (7, 14), 2: (7, 17), 3: (7, 14)}
    assert (S.MAKS_INGGRIS, S.MAKS_INGGRIS_SIMULASI, S.MAKS_PAKAI_JENIS_SIMULASI) == (1, 2, 2)


# --- pemilihan format per bank dan per pool -------------------------------------------------------

def test_bank_lomba_memakai_format_corexis_dan_bank_osn_format_osn():
    assert FB.FORMAT_PER_BANK == {
        C.BANK_LEVEL_1: FB.FORMAT_COREXIS, C.BANK_LEVEL_2: FB.FORMAT_COREXIS,
        FB.BANK_OSN_K: FB.FORMAT_OSN_K, FB.BANK_OSN_P: FB.FORMAT_OSN_P,
        **{b: FB.FORMAT_SASMO[b] for b in C.BANK_SASMO_KELAS},
    }


def test_format_untuk_bank_asing_ditolak_dengan_keyerror():
    with pytest.raises(KeyError):
        FB.format_untuk_bank("bank_tidak_ada")


@pytest.mark.parametrize("bank", [C.BANK_LEVEL_1, C.BANK_LEVEL_2])
def test_format_untuk_pool_bank_lomba_adalah_corexis(bank):
    # Arrange
    pool = B.pool(bank)
    # Act
    hasil = FB.format_untuk_pool(pool)
    # Assert
    assert hasil == FB.FORMAT_COREXIS


def test_format_untuk_pool_kosong_adalah_corexis():
    assert FB.format_untuk_pool([]) == FB.FORMAT_COREXIS


def test_format_untuk_pool_campur_dua_format_berbeda_ditolak(monkeypatch):
    # Arrange
    monkeypatch.setitem(FB.FORMAT_PER_BANK, BANK_SINTETIS, FORMAT_SINTETIS)
    pool = [KATALOG[0], dataclasses.replace(KATALOG[1], bank=BANK_SINTETIS)]
    # Act / Assert
    with pytest.raises(ValueError):
        FB.format_untuk_pool(pool)


# --- validasi FormatBank ----------------------------------------------------------------------------

def test_format_bank_menolak_sebaran_yang_tidak_sama_dengan_jumlah_soal():
    simulasi = dataclasses.replace(FORMAT_SINTETIS.simulasi, jumlah_soal=31)
    with pytest.raises(ValueError):
        dataclasses.replace(FORMAT_SINTETIS, simulasi=simulasi)


def test_format_bank_menolak_topik_sebaran_yang_tidak_urut_sama_dengan_topik():
    with pytest.raises(ValueError):
        dataclasses.replace(FORMAT_SINTETIS, topik=TOPIK_SINTETIS[::-1])


def test_format_bank_menolak_isian_bawaan_di_luar_rentang():
    latihan = dataclasses.replace(FB.FORMAT_COREXIS.latihan, isian_bawaan=4)
    with pytest.raises(ValueError):
        dataclasses.replace(FB.FORMAT_COREXIS, latihan=latihan)


# --- isian_efektif ------------------------------------------------------------------------------------

def test_isian_efektif_rentang_tetap_mengabaikan_nilai_event():
    assert FB.isian_efektif((0, 0), 0, 5) == 0


def test_isian_efektif_tanpa_nilai_event_memakai_bawaan():
    assert FB.isian_efektif((0, 3), 2, None) == 2


def test_isian_efektif_dalam_rentang_dipakai_apa_adanya():
    assert FB.isian_efektif((3, 5), 5, 3) == 3


@pytest.mark.parametrize("nilai", [4, -1, True, 2.0])
def test_isian_efektif_rentang_biasa_menolak_nilai_di_luar_atau_bukan_bilangan_bulat(nilai):
    with pytest.raises(ValueError):
        FB.isian_efektif((0, 3), 2, nilai)


# --- perakit dengan format bank ----------------------------------------------------------------------

def test_rakit_pool_corexis_sama_dengan_format_corexis_eksplisit():
    for seed in range(1, 4):
        implisit = S.rakit_sesi(seed, KATALOG, frozenset(), mode=PK.MODE_SIMULASI)
        eksplisit = S.rakit_sesi(seed, KATALOG, frozenset(), mode=PK.MODE_SIMULASI, format_bank=FB.FORMAT_COREXIS)
        assert implisit == eksplisit


def test_latihan_format_eksplisit_lima_topik_dua_soal_per_topik_tanpa_isian(lima_topik):
    for seed in SEEDS:
        # Act
        sesi = S.rakit_sesi(seed, lima_topik, frozenset(), mode=PK.MODE_LATIHAN, format_bank=FORMAT_SINTETIS)
        # Assert
        assert len(sesi.butir) == 10
        assert Counter(b.soal.topik for b in sesi.butir) == {topik: 2 for topik in TOPIK_SINTETIS}
        assert all(b.soal.jenis == C.JENIS_PG for b in sesi.butir)


def test_simulasi_format_eksplisit_lima_topik_enam_soal_per_topik_tanpa_isian(lima_topik):
    for seed in SEEDS:
        # Act
        sesi = S.rakit_sesi(seed, lima_topik, frozenset(), mode=PK.MODE_SIMULASI, format_bank=FORMAT_SINTETIS)
        # Assert
        assert len(sesi.butir) == 30
        assert Counter(b.soal.topik for b in sesi.butir) == {topik: 6 for topik in TOPIK_SINTETIS}
        assert all(b.soal.jenis == C.JENIS_PG for b in sesi.butir)


def test_simulasi_format_rentang_tetap_mengabaikan_isian_event(lima_topik):
    # Act
    sesi = S.rakit_sesi(4, lima_topik, frozenset(), mode=PK.MODE_SIMULASI, jumlah_isian=5,
                        format_bank=FORMAT_SINTETIS)
    # Assert
    assert len(sesi.butir) == 30
    assert all(b.soal.jenis == C.JENIS_PG for b in sesi.butir)


def test_rakit_format_sintetis_deterministik_per_seed(lima_topik):
    for seed in range(1, 6):
        pertama = S.rakit_sesi(seed, lima_topik, frozenset(), mode=PK.MODE_SIMULASI, format_bank=FORMAT_SINTETIS)
        kedua = S.rakit_sesi(seed, lima_topik, frozenset(), mode=PK.MODE_SIMULASI, format_bank=FORMAT_SINTETIS)
        assert pertama == kedua


@pytest.mark.parametrize("mode,jumlah_soal,per_topik", [(PK.MODE_LATIHAN, 10, 2), (PK.MODE_SIMULASI, 30, 6)])
def test_rakit_tanpa_format_eksplisit_memakai_format_dari_bank_pool(monkeypatch, lima_topik, mode,
                                                                    jumlah_soal, per_topik):
    # Arrange: bank sintetis didaftarkan hanya di test ini; format diambil dari pool, bukan argumen
    monkeypatch.setitem(FB.FORMAT_PER_BANK, BANK_SINTETIS, FORMAT_SINTETIS)
    for seed in SEEDS:
        # Act
        sesi = S.rakit_sesi(seed, lima_topik, frozenset(), mode=mode)
        # Assert
        assert len(sesi.butir) == jumlah_soal
        assert Counter(b.soal.topik for b in sesi.butir) == {topik: per_topik for topik in TOPIK_SINTETIS}


def test_pelonggaran_meneruskan_format_bank_ke_perakit(lima_topik):
    # Act
    sesi = S.rakit_dengan_pelonggaran(3, lima_topik, [frozenset({"tanda-lama"})], mode=PK.MODE_SIMULASI,
                                      format_bank=FORMAT_SINTETIS)
    # Assert
    assert Counter(b.soal.topik for b in sesi.butir) == {topik: 6 for topik in TOPIK_SINTETIS}
