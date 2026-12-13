"""Perakit Simulasi SASMO: susunan 25 soal, 5 opsi seimbang, aturan posisi, sebaran, determinisme."""
from collections import Counter

import pytest

import contest_core as C
import contest_sasmo_dasar as D
import contest_session_sasmo as R
import contest_templates_sasmo as S

SEED = range(25)


def _jenis(butir):
    return butir.soal.template_id.split("_", 2)[2]


@pytest.fixture(scope="module", params=D.KELAS)
def sesi_kelas(request):
    pool = S.katalog(request.param)
    return request.param, pool, [R.rakit_simulasi(seed, pool) for seed in SEED]


def test_susunan_section(sesi_kelas):
    _, _, semua = sesi_kelas
    for sesi in semua:
        assert [b.nomor for b in sesi.butir] == list(range(1, 26))
        a, b = sesi.butir[:15], sesi.butir[15:]
        assert all(x.soal.jenis == C.JENIS_PG for x in a) and all(x.soal.jenis == C.JENIS_ISIAN for x in b)
        assert [x.soal.tingkat for x in a] == sorted(x.soal.tingkat for x in a)
        assert [x.soal.tingkat for x in b[1:-1]] == sorted(x.soal.tingkat for x in b[1:-1])
        assert _jenis(b[0]) in R.AWAL_B and _jenis(b[-1]) in R.AKHIR_B
        assert set(R.wajib_a(D.kelas_template(a[0].soal.template_id))) <= {_jenis(x) for x in a}


def test_lima_opsi_kunci_dan_posisi_seimbang(sesi_kelas):
    _, _, semua = sesi_kelas
    for sesi in semua:
        a = sesi.butir[:15]
        for x in a:
            assert len(x.pilihan) == 5 and len(set(x.pilihan)) == 5
            assert x.pilihan[x.posisi_kunci] == x.soal.kunci
            assert len(x.gambar_pilihan) == 5
            if x.soal.kunci_svg:
                assert x.gambar_pilihan[x.posisi_kunci] == x.soal.kunci_svg and all(x.gambar_pilihan)
        assert Counter(x.posisi_kunci for x in a) == Counter({i: 3 for i in range(5)})
        assert all(x.posisi_kunci == -1 and x.pilihan == () for x in sesi.butir[15:])


def test_sebaran_jenis_dan_keunikan(sesi_kelas):
    _, _, semua = sesi_kelas
    for sesi in semua:
        jenis = Counter(_jenis(x) for x in sesi.butir)
        assert max(jenis.values()) <= R.MAKS_PAKAI_JENIS
        topik = Counter(x.soal.topik for x in sesi.butir)
        assert all(topik[t] >= R.MIN_PER_TOPIK for t in D.TOPIK) and topik["nonrutin"] >= R.MIN_NONRUTIN
        assert len({C.tanda_tangan(x.soal) for x in sesi.butir}) == 25


def test_deterministik_dan_menghindari_soal_terlarang(sesi_kelas):
    _, pool, semua = sesi_kelas
    assert R.rakit_simulasi(3, pool) == semua[3]
    terlarang = {C.tanda_tangan(x.soal) for x in semua[0].butir}
    baru = R.rakit_simulasi(0, pool, terlarang)
    assert not terlarang & {C.tanda_tangan(x.soal) for x in baru.butir}


def test_pool_campur_kelas_ditolak():
    with pytest.raises(ValueError):
        R.rakit_simulasi(1, S.katalog(3) + S.katalog(4))


def test_pool_bank_tidak_cocok_kelas_ditolak():
    import dataclasses
    pool = tuple(dataclasses.replace(t, bank="sasmo_p6") for t in S.katalog(5))
    with pytest.raises(ValueError):
        R.rakit_simulasi(2, pool)


def test_rakit_sesi_simulasi_bank_sasmo_memakai_perakit_sasmo(monkeypatch):
    """Jalur aplikasi: pool dari contest_bank + rakit_sesi mode Simulasi -> susunan SASMO 5 pilihan."""
    import contest_bank
    import contest_paket
    import contest_session
    monkeypatch.setenv(contest_bank.SAKELAR_SASMO, "1")
    for bank in C.BANK_SASMO_KELAS:
        pool = contest_bank.pool(bank)
        sesi = contest_session.rakit_sesi(11, pool, frozenset(), mode=contest_paket.MODE_SIMULASI)
        assert len(sesi.butir) == 25
        assert [b.soal.jenis for b in sesi.butir] == [C.JENIS_PG] * 15 + [C.JENIS_ISIAN] * 10
        assert all(len(b.pilihan) == 5 for b in sesi.butir[:15])
        assert D.nama_jenis(sesi.butir[-1].soal.template_id) == "kriptaritma"
        assert sesi == contest_session.rakit_sesi(11, pool, frozenset(), mode=contest_paket.MODE_SIMULASI)


def test_latihan_bank_sasmo_dapat_dirakit_dari_pool_asli(monkeypatch):
    """Latihan (perakit generik, 10 soal: 2 per topik, 3 isian, batas per tingkat) harus selalu terakit dari pool SASMO."""
    import contest_bank
    import contest_paket
    import contest_session
    monkeypatch.setenv(contest_bank.SAKELAR_SASMO, "1")
    for bank in C.BANK_SASMO_KELAS:
        pool = contest_bank.pool(bank)
        terlarang = set()
        for seed in range(20):
            sesi = contest_session.rakit_sesi(seed, pool, frozenset(terlarang), mode=contest_paket.MODE_LATIHAN)
            assert len(sesi.butir) == 10
            assert sum(b.soal.jenis == C.JENIS_ISIAN for b in sesi.butir) == 3
            assert all(len(b.pilihan) == 5 for b in sesi.butir if b.soal.jenis == C.JENIS_PG)
            terlarang |= {C.tanda_tangan(b.soal) for b in sesi.butir}
