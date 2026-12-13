"""Bank SASMO di balik sakelar `OSN_LOMBA_SASMO` (bawaan mati) + format dan skor SASMO.

Sakelar mati: bank sasmo_p* tidak sah, tidak ada di pilihan admin, dan event yang (seharusnya tidak) memakainya jatuh ke
bank bawaan dengan warning, bukan 500. Skor SASMO: awal 15, PG +2/-1/0, isian +4, lantai 0, maks 85.
"""
from __future__ import annotations

import logging

import pytest

import contest_bank as B
import contest_core as C
import contest_event as E
import contest_format_bank as FB
import contest_paket as PK
import database
from cek_http_kit import server  # noqa: F401
from test_admin_lomba import ID_CORE, RUTE, _cookie_admin, _get

SASMO = C.BANK_SASMO_KELAS[0]


@pytest.fixture
def sakelar_mati(monkeypatch):
    monkeypatch.delenv(B.SAKELAR_SASMO, raising=False)


@pytest.fixture
def sakelar_hidup(monkeypatch):
    monkeypatch.setenv(B.SAKELAR_SASMO, "1")


def test_sakelar_mati_bank_sasmo_tidak_sah_dan_tidak_ditawarkan(sakelar_mati):
    assert not B.sasmo_aktif()
    assert all(not B.bank_sah(b) for b in C.BANK_SASMO_KELAS)
    assert not set(C.BANK_SASMO_KELAS) & set(B.daftar_bank())
    assert B.bank_sah(B.BANK_OSN_K) and B.bank_sah(B.BANK_BAWAAN)


@pytest.mark.parametrize("nilai", ["0", "", "ya", "true", " 2"])
def test_hanya_satu_yang_menghidupkan(monkeypatch, nilai):
    monkeypatch.setenv(B.SAKELAR_SASMO, nilai)
    assert not B.sasmo_aktif() and not B.bank_sah(SASMO)


def test_sakelar_hidup_bank_sasmo_sah_dan_ditawarkan(sakelar_hidup):
    assert all(B.bank_sah(b) for b in C.BANK_SASMO_KELAS)
    assert set(C.BANK_SASMO_KELAS) <= set(B.daftar_bank())
    assert B.pool(SASMO) == tuple(__import__("contest_templates").katalog(SASMO))


def test_admin_menolak_bank_sasmo_saat_sakelar_mati(sakelar_mati):
    import admin_lomba_store as S
    with pytest.raises(S.IsianTolak):
        S._bank(SASMO)


@pytest.fixture
def kon(tmp_path):
    path = tmp_path / "sakelar.db"
    database.siapkan(path)
    with database.buka(path) as k:
        yield k


def _event_sasmo(kon):
    kolom = [r[1] for r in kon.execute("PRAGMA table_info(lomba_event)")]
    assert "bank_id" in kolom
    baris = kon.execute("SELECT * FROM lomba_event LIMIT 1").fetchone()
    if baris is None:
        pytest.skip("tidak ada event bawaan untuk diubah")
    kon.execute("UPDATE lomba_event SET bank_id = ? WHERE id = ?", (SASMO, baris["id"]))
    return baris["id"]


def test_event_bank_sasmo_jatuh_ke_bawaan_dengan_warning_saat_sakelar_mati(kon, sakelar_mati, caplog):
    event_id = _event_sasmo(kon)
    with caplog.at_level(logging.WARNING):
        assert E.bank(kon, event_id) == B.BANK_BAWAAN
    assert any("bank tak dikenal" in r.getMessage() for r in caplog.records)


def test_event_bank_sasmo_dipakai_saat_sakelar_hidup(kon, sakelar_hidup):
    event_id = _event_sasmo(kon)
    assert E.bank(kon, event_id) == SASMO


def test_format_sasmo_per_kelas():
    for bank in C.BANK_SASMO_KELAS:
        fmt = FB.format_untuk_bank(bank)
        assert fmt.simulasi.jumlah_soal == 25 and fmt.topik == C.TOPIK_SASMO
        assert FB.isian_nyata(fmt, PK.MODE_SIMULASI, 0) == 10 and FB.isian_nyata(fmt, PK.MODE_LATIHAN, 0) == 3
        assert fmt.latihan.jumlah_soal == 10 and fmt.skor_simulasi is FB.SKOR_SASMO
        assert fmt.skor_latihan is FB.SKOR_BIASA


def _butir(pg_benar=0, pg_salah=0, pg_kosong=0, is_benar=0, is_salah=0, is_kosong=0):
    return ([(C.JENIS_PG, 1, True, False)] * pg_benar + [(C.JENIS_PG, 2, False, False)] * pg_salah
            + [(C.JENIS_PG, 3, False, True)] * pg_kosong + [(C.JENIS_ISIAN, 1, True, False)] * is_benar
            + [(C.JENIS_ISIAN, 2, False, False)] * is_salah + [(C.JENIS_ISIAN, 3, False, True)] * is_kosong)


def test_skor_sasmo_maks_85_dan_awal_15():
    assert FB.nilai_sesi(FB.SKOR_SASMO, _butir(pg_benar=15, is_benar=10)) == (85, 85)
    assert FB.nilai_sesi(FB.SKOR_SASMO, _butir(pg_kosong=15, is_kosong=10)) == (15, 85)


def test_skor_sasmo_pg_salah_minus_satu_isian_salah_nol():
    assert FB.nilai_sesi(FB.SKOR_SASMO, _butir(pg_benar=5, pg_salah=4, pg_kosong=6, is_benar=2, is_salah=8)) == (
        15 + 10 - 4 + 8, 85)


def test_skor_sasmo_lantai_nol():
    assert FB.nilai_sesi(FB.SKOR_SASMO, _butir(pg_salah=15, is_salah=10))[0] == 0


@pytest.mark.parametrize("hidup", [False, True])
def test_admin_tab_bank_dan_form_event_mengikuti_sakelar(server, monkeypatch, hidup):
    if hidup:
        monkeypatch.setenv(B.SAKELAR_SASMO, "1")
    else:
        monkeypatch.delenv(B.SAKELAR_SASMO, raising=False)
    cookie = _cookie_admin(server)

    kode_bank, isi_bank, _ = _get(server, RUTE + "?tab=bank", cookie)
    kode_form, isi_form, _ = _get(server, "%s/%s" % (RUTE, ID_CORE), cookie)

    assert kode_bank == 200 and kode_form == 200
    assert ("Simulasi SASMO kelas 3" in isi_bank) is hidup
    assert ('<option value="%s">' % SASMO in isi_form) is hidup
    assert set(B.pemakaian([SASMO])) >= ({SASMO} if hidup else set())
    assert (B.pemakaian([SASMO]).get(SASMO) == 1) is hidup
