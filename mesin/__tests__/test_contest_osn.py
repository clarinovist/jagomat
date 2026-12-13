"""Bank Soal OSN SD: registry topik/format, pool OSN-K/OSN-P, perakitan sesi, dan skor berbobot.

Kontrak per template (verifikator, determinisme, 1000 seed) sudah dijaga test_contest_templates untuk semua bank;
berkas ini menguji lapisan bank: pool ditandai ulang, format per bank, dan bobot skor OSN.
"""
from __future__ import annotations

import collections

import pytest

import contest_bank as B
import contest_core as C
import contest_format_bank as FB
import contest_paket as PK
import contest_session as S
import contest_templates

SEED_RAKIT = range(60)


def test_template_osn_hanya_di_bank_osn_dengan_awalan_dan_topik_silabus():
    osn = [t for t in contest_templates.semua_template() if t.bank == C.BANK_OSN]
    assert len(osn) >= 60
    for t in osn:
        assert t.id.startswith("osn_")
        assert t.topik in C.TOPIK_OSN
    assert set(C.TOPIK_OSN) == {t.topik for t in osn}
    assert not any(t.id.startswith("osn_") for t in contest_templates.katalog(C.BANK_LEVEL_1))


@pytest.mark.parametrize("bank_id, jenis", [(B.BANK_OSN_K, C.JENIS_PG), (B.BANK_OSN_P, C.JENIS_ISIAN)])
def test_pool_osn_ditandai_ulang_ke_bank_event_dan_satu_jenis(bank_id, jenis):
    pool = B.pool(bank_id)
    assert pool and all(t.bank == bank_id and t.jenis == jenis for t in pool)
    assert FB.format_untuk_pool(pool) is FB.format_untuk_bank(bank_id)
    # Penandaan ulang tidak mengubah template asli di registry.
    assert all(t.bank == C.BANK_OSN for t in contest_templates.katalog(C.BANK_OSN))


def test_ringkas_osn_memakai_topik_format():
    r = B.ringkas(B.BANK_OSN_K)
    assert tuple(t for t, _ in r["sebaran"]) == FB.FORMAT_OSN_K.topik
    assert all(n >= 5 for _, n in r["sebaran"])
    assert r["isian"] == 0 and B.ringkas(B.BANK_OSN_P)["pg"] == 0


@pytest.mark.parametrize("bank_id, jumlah, per_topik, jenis", [
    (B.BANK_OSN_K, 30, 6, C.JENIS_PG), (B.BANK_OSN_P, 20, 4, C.JENIS_ISIAN)])
def test_simulasi_osn_sesuai_format_lomba(bank_id, jumlah, per_topik, jenis):
    pool = B.pool(bank_id)
    fmt = FB.format_untuk_bank(bank_id)
    for seed in SEED_RAKIT:
        sesi = S.rakit_sesi(seed, pool, frozenset(), mode=PK.MODE_SIMULASI, jumlah_isian=5)
        soal = [b.soal for b in sesi.butir]
        assert len(soal) == jumlah
        assert collections.Counter(s.topik for s in soal) == {t: per_topik for t in fmt.topik}
        assert {s.jenis for s in soal} == {jenis}
        tingkat = collections.Counter(s.tingkat for s in soal)
        for t, (lo, hi) in fmt.simulasi.batas_per_tingkat:
            assert lo <= tingkat[t] <= hi, (seed, tingkat)
        keluarga = collections.Counter(C.ambil(s.template_id).keluarga for s in soal)
        assert max(keluarga.values()) <= fmt.simulasi.maks_pakai_jenis


@pytest.mark.parametrize("bank_id", [B.BANK_OSN_K, B.BANK_OSN_P])
def test_latihan_osn_sepuluh_soal_dua_per_topik_dan_deterministik(bank_id):
    pool = B.pool(bank_id)
    for seed in SEED_RAKIT:
        sesi = S.rakit_sesi(seed, pool, frozenset(), mode=PK.MODE_LATIHAN, jumlah_isian=2)
        assert len(sesi.butir) == 10
        assert set(collections.Counter(b.soal.topik for b in sesi.butir).values()) == {2}
    a = S.rakit_sesi(7, pool, frozenset(), mode=PK.MODE_SIMULASI, jumlah_isian=5)
    b = S.rakit_sesi(7, pool, frozenset(), mode=PK.MODE_SIMULASI, jumlah_isian=5)
    assert [x.soal for x in a.butir] == [x.soal for x in b.butir]


def test_bank_kelas_sasmo_menerima_topik_sasmo_dengan_awalan_kelas():
    for bank in C.BANK_SASMO_KELAS:
        assert bank in C.BANK_TEMPLATE
        assert C.TOPIK_PER_BANK[bank] == C.TOPIK_SASMO
        assert C.AWALAN_BANK[bank] == bank + "_"


def test_skor_osn_berbobot_tingkat_dan_salah_nol():
    pg = C.JENIS_PG
    butir = [(pg, 1, True, False), (pg, 2, True, False), (pg, 3, True, False), (pg, 3, False, False), (pg, 2, True, True)]
    nilai, maks = FB.nilai_sesi(FB.SKOR_OSN, butir)
    assert nilai == pytest.approx(1 + 1.25 + 1.5)
    assert maks == pytest.approx(1 + 1.25 + 1.5 + 1.5 + 1.25)
    assert FB.nilai_sesi(FB.SKOR_BIASA, butir) == (3, 5)
    assert FB.format_untuk_bank(B.BANK_OSN_K).skor_simulasi is FB.SKOR_OSN
    assert FB.format_untuk_bank(B.BANK_OSN_P).skor_simulasi is FB.SKOR_OSN
