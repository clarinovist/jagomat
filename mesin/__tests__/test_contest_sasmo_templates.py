"""Kontrak template Simulasi SASMO: kunci = verifikator independen lintas seed × kelas, deterministik, sah."""
import dataclasses
import json
import random

import pytest

import contest_core as C
import contest_sasmo_dasar as D
import contest_templates_sasmo as S

SEED = range(200)
KATALOG = S.katalog()


def _soal(template, seed):
    return D.buat_soal(template, random.Random(seed))


def test_katalog_tidak_kosong_dan_id_unik():
    assert KATALOG
    ids = [t.id for t in KATALOG]
    assert len(ids) == len(set(ids))
    for t in KATALOG:
        assert t.id.startswith(D.AWALAN_ID) and t.bank == D.BANK_KELAS[D.kelas_template(t.id)]
        assert t.topik in D.TOPIK and t.jenis in C.JENIS and t.tingkat in C.TINGKAT
        assert C._POLA_ID.match(t.id) and C._POLA_ID.match(t.keluarga)


@pytest.mark.parametrize("template", KATALOG, ids=lambda t: t.id)
def test_kunci_sama_dengan_verifikator(template):
    for seed in SEED:
        soal = _soal(template, seed)
        p = json.loads(soal.parameter)
        assert p["kelas"] == D.kelas_template(template.id)
        assert template.verifikator(p) == soal.kunci, (seed, soal.teks)


@pytest.mark.parametrize("template", KATALOG, ids=lambda t: t.id)
def test_deterministik_dan_bervariasi(template):
    assert _soal(template, 7) == _soal(template, 7)
    variasi = {_soal(template, seed).parameter for seed in SEED}
    assert len(variasi) >= 20


@pytest.mark.parametrize("template", KATALOG, ids=lambda t: t.id)
def test_pg_lima_pilihan_berbeda(template):
    if template.jenis != C.JENIS_PG:
        pytest.skip("isian")
    for seed in SEED:
        soal = _soal(template, seed)
        pilihan = [soal.kunci] + [x.nilai for x in soal.pengecoh]
        assert len(pilihan) == 5 and len(set(pilihan)) == 5


def test_validasi_menolak_soal_cacat():
    template = next(t for t in KATALOG if t.jenis == C.JENIS_PG)
    soal = _soal(template, 1)
    rusak = [
        soal.__class__(**{**soal.__dict__, "kunci": soal.pengecoh[0].nilai, "nilai": int(soal.pengecoh[0].nilai)}),
        soal.__class__(**{**soal.__dict__, "pengecoh": soal.pengecoh[:3]}),
        soal.__class__(**{**soal.__dict__, "topik": "bilangan"}),
        soal.__class__(**{**soal.__dict__, "teks": "a <b>"}),
    ]
    for s in rusak:
        with pytest.raises(ValueError):
            D.validasi_soal(s)


def test_isian_di_luar_rentang_ditolak():
    template = next(t for t in KATALOG if t.jenis == C.JENIS_ISIAN)
    soal = _soal(template, 1)
    with pytest.raises(ValueError):
        D.validasi_soal(soal.__class__(**{**soal.__dict__, "kunci": "10000", "nilai": 10000}))


def test_template_lolos_validasi_contest_core():
    """Siap didaftarkan: bank, topik, dan awalan id sesuai kontrak contest_core (tanpa menyentuh REGISTRY)."""
    for t in KATALOG:
        C._validasi_template(t)


def test_kelas_per_katalog_dan_id_asing_ditolak():
    for kelas in D.KELAS:
        assert S.katalog(kelas) and all(D.kelas_template(t.id) == kelas for t in S.katalog(kelas))
    for salah in ("osn_ari_x", "sasmo_p9_umur", "sasmo_umur"):
        with pytest.raises(ValueError):
            D.kelas_template(salah)


def test_setiap_jenis_punya_label_guru():
    nama = {k.nama for k in S.keluarga()}
    assert set(S.LABEL_JENIS) == nama
    label = S.label_per_id()
    assert set(label) == {t.id for t in KATALOG} and all(v.startswith("SASMO P") and len(v) <= 60 for v in label.values())
    assert len(set(label.values())) == len(label)


def test_kunci_pg_dan_kunci_panjang_di_luar_batas_ditolak():
    t = next(x for x in KATALOG if x.jenis == C.JENIS_PG and x.id.endswith("hitung_trik"))
    s = D.buat_soal(t, random.Random(1))
    with pytest.raises(ValueError):
        D.validasi_soal(dataclasses.replace(s, kunci="10000", nilai=10000))
    with pytest.raises(ValueError):
        D.validasi_soal(dataclasses.replace(s, kunci="x" * 61, nilai=None))
    with pytest.raises(C.ParameterTidakSah):
        D.soal("hitung_trik", {"kelas": 5}, "aritmetika", C.JENIS_ISIAN, 1, "Teks.", "10000", (), ["Langkah."])
