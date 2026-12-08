"""Bagian "Hasil lomba" di halaman orang tua (7f): anak sendiri, tirai PIN, jalur tautan, arsip, dan escape.

Memakai fixture `ortu` dan helper dari `test_orang_tua_kartu_lomba` (sakelar `OSN_LOMBA` lewat env) serta fixture
`dunia` dari `test_orang_tua_http` (dua akun murid, data sintetis di tmp_path). Hasil dicatat lewat
`lomba_hasil_resmi.catat`, sama seperti jalur POST Guru.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest  # noqa: F401 - fixture ortu/dunia dipakai lewat import di bawah

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import lomba_hasil_resmi as hasil_resmi  # noqa: E402
import orang_tua_http  # noqa: E402
import pin_orang_tua_store as pin_store  # noqa: E402
from test_orang_tua_http import (  # noqa: E402,F401
    PIN_A, RUTE, SANDI_B, _buka_tirai, _login, _req, dunia,
)
from test_orang_tua_kartu_lomba import (  # noqa: E402,F401
    _halaman_raka, ortu,
)

EVENT = "corexis_l1_matematika"
ID_HASIL = 'id="ortu-hasil-lomba"'
CATATAN_UJI = "Pertahankan semangat"


def _catat(dunia_uji, siswa_id, hasil="perak", catatan=None):
    with dunia_uji.server.buka() as kon:
        hasil_resmi.catat(kon, EVENT, siswa_id, hasil, catatan, "guru-sintetis", 1_800_000_000)


def _bagian_hasil(isi: str) -> str:
    awal = isi.index(ID_HASIL)
    return isi[awal:isi.index("</section>", awal)]


def test_hasil_tampil_di_halaman_orang_tua_anak_itu_dengan_nama_event_tanggal_dan_catatan(ortu):
    _catat(ortu, ortu.a, hasil="perak", catatan=CATATAN_UJI)

    bagian = _bagian_hasil(_halaman_raka(ortu))

    assert "Grand Final Corexis 2026 · Matematika Level 1" in bagian
    assert "Medali perak" in bagian and "12 Des" in bagian and CATATAN_UJI in bagian


def test_hasil_anak_lain_tidak_tampil_di_halaman_orang_tua_lain(ortu):
    _catat(ortu, ortu.a, catatan=CATATAN_UJI)
    token_dina = _login(ortu.server, "dina-m", SANDI_B)

    kode, isi, _ = _req(ortu.server, RUTE, cookie=token_dina)

    assert kode == 200 and ID_HASIL not in isi and CATATAN_UJI not in isi


def test_hasil_tampil_di_jalur_tautan_tanpa_login(ortu):
    _catat(ortu, ortu.a, catatan=CATATAN_UJI)

    with ortu.server.buka() as kon:
        teks = orang_tua_http.isi_halaman(
            kon, orang_tua_http.konteks_tautan(ortu.akun_a.id_akun, ortu.a),
            ada_pin=False, baca_saja=True).decode("utf-8")

    # Tautan WA bisa diteruskan: hasil tampil, catatan Guru tidak.
    assert ID_HASIL in teks and CATATAN_UJI not in teks


def test_hasil_tetap_tampil_setelah_event_diarsip(ortu):
    """Gerbang bagian ini hanya sakelar OSN_LOMBA dan keberadaan baris, bukan status event (keputusan 7f)."""
    _catat(ortu, ortu.a, hasil="emas")
    with ortu.server.buka() as kon:
        kon.execute("UPDATE lomba_event SET status = 'arsip' WHERE id = ?", (EVENT,))

    bagian = _bagian_hasil(_halaman_raka(ortu))

    assert "Medali emas" in bagian


def test_chip_arsip_hanya_tampil_bila_event_sudah_diarsip(ortu):
    _catat(ortu, ortu.a, hasil="emas")
    aktif = _bagian_hasil(_halaman_raka(ortu))
    with ortu.server.buka() as kon:
        kon.execute("UPDATE lomba_event SET status = 'arsip' WHERE id = ?", (EVENT,))
    arsip = _bagian_hasil(_halaman_raka(ortu))

    assert "Arsip" not in aktif and '<span class="ceria-lencana ceria-lencana-netral">Arsip</span>' in arsip


def test_hasil_di_balik_tirai_pin_sampai_tirai_dibuka(ortu):
    _catat(ortu, ortu.a, catatan=CATATAN_UJI)
    with ortu.server.buka() as kon:
        pin_store.simpan(kon, ortu.a, PIN_A, 1_800_000_000)

    tertutup = _halaman_raka(ortu)
    token = _buka_tirai(ortu)
    terbuka = _halaman_raka(ortu, cookie=token)

    assert "Masukkan PIN" in tertutup and ID_HASIL not in tertutup and CATATAN_UJI not in tertutup
    assert ID_HASIL in terbuka and CATATAN_UJI in terbuka


def test_hasil_hilang_saat_sakelar_lomba_mati(ortu, monkeypatch):
    _catat(ortu, ortu.a, catatan=CATATAN_UJI)
    monkeypatch.setenv("OSN_LOMBA", "0")

    assert ID_HASIL not in _halaman_raka(ortu)


def test_bagian_hasil_tidak_tampil_bila_belum_ada_hasil(ortu):
    assert ID_HASIL not in _halaman_raka(ortu)


def test_catatan_guru_di_escape_di_halaman_orang_tua(ortu):
    _catat(ortu, ortu.a, catatan="<i>uji</i>")

    bagian = _bagian_hasil(_halaman_raka(ortu))

    assert "&lt;i&gt;uji&lt;/i&gt;" in bagian and "<i>uji</i>" not in bagian


def test_hasil_tidak_ikut_dan_catatannya_tidak_tampil_di_halaman_orang_tua(ortu):
    _catat(ortu, ortu.a, hasil="tidak_ikut", catatan=CATATAN_UJI)

    teks = _halaman_raka(ortu)

    assert ID_HASIL not in teks and CATATAN_UJI not in teks
