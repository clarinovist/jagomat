"""Bank soal Mode Lomba (P7g-1): ringkasan katalog, tab Bank soal admin, dan pilihan bank di form event.

Data sintetis dari `cek_http_kit.server` (seed event Corexis, bank_id NULL). Tanpa data anak.
"""
from __future__ import annotations

import re

import pytest

import contest_bank as BANK
import contest_core as C
import contest_templates
from cek_http_kit import AKUN_A, minta_mentah, server  # noqa: F401
from test_admin_lomba import (
    ID_BARU, ID_CORE, RUTE, _baris, _cookie_admin, _cookie_guru, _get, _isian, _post, _tambah_event, _token_form,
    _token_ubah,
)

RUTE_BANK = RUTE + "?tab=bank"


# --- unit ---------------------------------------------------------------------------------------

def test_ringkas_dihitung_dari_katalog_dan_konsisten():
    katalog = contest_templates.katalog()

    hasil = BANK.ringkas(BANK.BANK_BAWAAN)

    assert hasil["jenis"] == len(katalog) == hasil["pg"] + hasil["isian"]
    assert hasil["pg"] == sum(1 for t in katalog if t.jenis == C.JENIS_PG)
    assert [t for t, _ in hasil["sebaran"]] == list(C.TOPIK)
    assert sum(n for _, n in hasil["sebaran"]) == hasil["jenis"]
    assert dict(hasil["sebaran"])["operasi"] == sum(1 for t in katalog if t.topik == "operasi")


def test_ringkas_bank_asing_ditolak():
    with pytest.raises(KeyError):
        BANK.ringkas("bank_asing")


def test_pemakaian_null_dihitung_ke_bank_bawaan_dan_id_asing_diabaikan():
    assert BANK.pemakaian([None, BANK.BANK_BAWAAN, "asing"]) == {BANK.BANK_BAWAAN: 2, BANK.BANK_LEVEL_2: 0,
                                                                BANK.BANK_OSN_K: 0, BANK.BANK_OSN_P: 0}


def test_bank_sah_hanya_id_konstanta():
    assert BANK.bank_sah(BANK.BANK_BAWAAN)
    for nilai in ("", "LOMBA_LEVEL_1", "lomba_level_1 ", None, 1, "../x"):
        assert not BANK.bank_sah(nilai)


# --- tab Bank soal ------------------------------------------------------------------------------

def test_tab_bank_menampilkan_ringkasan_dan_pemakaian_event(server):
    cookie = _cookie_admin(server)
    _tambah_event(server, ID_BARU, "draf")
    ringkas = BANK.ringkas(BANK.BANK_BAWAAN)

    kode, isi, _ = _get(server, RUTE_BANK, cookie)

    assert kode == 200
    assert "Bank soal lomba" in isi and "Lomba Level 1" in isi and "Bank yang dipakai sekarang" in isi
    assert "%d pilihan ganda, %d isian" % (ringkas["pg"], ringkas["isian"]) in isi
    assert "<b>%d</b>" % ringkas["jenis"] in isi
    assert "Bilangan %d · Operasi %d" % (ringkas["sebaran"][0][1], ringkas["sebaran"][1][1]) in isi
    assert "2 event" in isi  # seed Corexis (NULL) + event sintetis (NULL) = bank bawaan
    assert 'href="/admin/lomba?tab=bank" aria-current="page"' in isi
    kartu_bank = re.search(r'<section[^>]*id="bank"[^>]*>.*?</section>', isi, re.S)
    assert kartu_bank is not None
    assert "SD kelas" not in kartu_bank.group(0)  # bank tanpa label kelas (keputusan 3 Des 2026)
    assert "Buat event" not in isi


def test_tab_event_tetap_bawaan_dan_menandai_tab_event(server):
    cookie = _cookie_admin(server)
    for jalur in (RUTE, RUTE + "?tab=event"):
        kode, isi, _ = _get(server, jalur, cookie)
        assert kode == 200 and "Buat event" in isi and 'href="/admin/lomba" aria-current="page"' in isi
        assert "<th>Bank soal</th>" in isi and "Lomba Level 1" in isi


@pytest.mark.parametrize("jalur", [RUTE + "?tab=asing", RUTE + "?tab=bank&x=1", RUTE + "?tab=", RUTE + "?x=1"])
def test_kueri_tab_asing_404_identik(server, jalur):
    cookie = _cookie_admin(server)
    acuan = _get(server, "/admin/tidak-ada-sama-sekali", cookie)

    hasil = _get(server, jalur, cookie)

    assert hasil[0] == 404 and hasil[1] == acuan[1]


@pytest.mark.parametrize("peran", ["guru", "anonim"])
def test_tab_bank_bukan_pengelola_404_identik(server, peran):
    cookie = _cookie_guru(server) if peran == "guru" else ""
    acuan = _get(server, "/admin/tidak-ada-sama-sekali", cookie)

    hasil = _get(server, RUTE_BANK, cookie)

    assert hasil[0] == acuan[0] and hasil[1] == acuan[1]
    assert "Bank soal lomba" not in hasil[1]


# --- pilih bank di form event -------------------------------------------------------------------

def test_form_ubah_memuat_pilihan_bank_tertutup(server):
    cookie = _cookie_admin(server)

    kode, isi, _ = _get(server, "%s/%s" % (RUTE, ID_CORE), cookie)

    assert kode == 200
    assert ('<select name="bank" required><option value="lomba_level_1" selected>Lomba Level 1</option>'
            '<option value="lomba_level_2">Lomba Level 2 (pengembangan)</option>'
            '<option value="osn_k">Persiapan OSN-K (30 pilihan ganda)</option>'
            '<option value="osn_p">Persiapan OSN-P (20 isian singkat)</option></select>') in isi


def test_ubah_menyimpan_bank_terpilih(server):
    cookie = _cookie_admin(server)
    token = _token_ubah(server, cookie)

    kode, _, _ = _post(server, "%s/%s" % (RUTE, ID_CORE), cookie, _isian(token=token, bank=BANK.BANK_BAWAAN))

    assert kode == 303 and _baris(server, ID_CORE)["bank_id"] == BANK.BANK_BAWAAN


def test_ubah_menyimpan_bank_level_2(server):
    cookie = _cookie_admin(server)
    token = _token_ubah(server, cookie)

    kode, _, _ = _post(server, "%s/%s" % (RUTE, ID_CORE), cookie, _isian(token=token, bank=BANK.BANK_LEVEL_2))

    assert kode == 303 and _baris(server, ID_CORE)["bank_id"] == BANK.BANK_LEVEL_2


@pytest.mark.parametrize("bank", ["bank_asing", "", "LOMBA_LEVEL_1", "../lomba_level_1"])
def test_ubah_bank_asing_400_tanpa_tulis(server, bank):
    cookie = _cookie_admin(server)
    token = _token_ubah(server, cookie)
    sebelum = _baris(server, ID_CORE)

    kode, isi, _ = _post(server, "%s/%s" % (RUTE, ID_CORE), cookie, _isian(token=token, bank=bank, nama="Ganti"))

    assert kode == 400 and "Bank soal tidak dikenal" in isi
    assert _baris(server, ID_CORE) == sebelum


def test_ubah_tanpa_field_bank_tetap_diterima_sebagai_bawaan(server):
    cookie = _cookie_admin(server)
    token = _token_ubah(server, cookie)

    kode, _, _ = _post(server, "%s/%s" % (RUTE, ID_CORE), cookie, _isian(token=token))

    assert kode == 303 and _baris(server, ID_CORE)["bank_id"] is None


def test_buat_event_menyimpan_bank(server):
    cookie = _cookie_admin(server)
    _, isi, _ = _get(server, RUTE + "/baru", cookie)
    token = _token_form(isi, RUTE + "/baru")

    kode, _, _ = _post(server, RUTE + "/baru", cookie, _isian(token=token, id=ID_BARU, bank=BANK.BANK_BAWAAN))

    assert kode == 303 and _baris(server, ID_BARU)["bank_id"] == BANK.BANK_BAWAAN
