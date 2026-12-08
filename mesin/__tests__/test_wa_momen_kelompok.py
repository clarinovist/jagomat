"""Momen WA "Kelompok Mini baru" (Keputusan Pemilik 8 Des 2026 #7): penempatan Mini oleh ADMIN, bukan pilihan orang tua.

Momen diturunkan dari `jadwal_penempatan` (tanpa tabel baru): pindah dan tempatkan oleh admin menulis baris dengan
`dibuat_oleh` = akun admin, sedangkan pilihan orang tua menulis `dibuat_oleh` = akun pemesan. Data sintetis.
"""
from __future__ import annotations

from datetime import datetime, timedelta

import admin_store
import database
import jadwal_pilih
import jadwal_store as js
import pesanan_alur as alur
import wa_antrean
import wa_antrean_admin_http as wah
import wa_tanda
from admin_pesanan_kit import minta_admin
from kelas_kit import AKUN_A
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401
import pytest

from test_jadwal_admin_http import _aktif, _baris, _buat_kelompok, _tempat_mini, admin, siap  # noqa: F401
from test_jadwal_mini_pindah import PINDAH, _isi_pindah

AKUN_ADMIN_TES = "akun_admin"
NOMOR_SINTETIS = "6281312345678"


@pytest.fixture()
def anak_tanpa_db(monkeypatch):
    """Nama dan nomor anak dari belajar.db tidak disiapkan di tes ini; `_lengkapi` diganti stub sintetis."""
    def lengkapi(kon_belajar, item, templat):
        return {**item, "nama": "Anak Contoh Satu", "wa": NOMOR_SINTETIS, "url": None, "teks": "Halo Ayah/Bunda",
                "tautan_wa": wa_antrean.tautan_wa(NOMOR_SINTETIS, "Halo")}
    monkeypatch.setattr(wa_antrean, "_lengkapi", lengkapi)


def _stempel(order_id):
    dibuat = _baris("SELECT dibuat FROM jadwal_penempatan WHERE order_id=?", (order_id,))[0]["dibuat"]
    return "".join(ch for ch in dibuat if ch.isdigit())


def _kunci_kelompok():
    """Momen kelompok yang masih ada di antrean sekarang (dihitung ulang seperti halaman)."""
    return [m for m in wah._antrean(alur.waktu_sekarang()) if m["momen"] == wa_antrean.KELOMPOK]


def test_pindah_oleh_admin_memunculkan_tepat_satu_momen_dan_tidak_dobel(siap, admin, anak_tanpa_db, monkeypatch):
    a = _buat_kelompok(siap, admin, nama="Mini A")
    b = _buat_kelompok(siap, admin, nama="Mini B", tanggal="2026-11-25")
    satu = _aktif("mini", 1, 1)
    assert _tempat_mini(siap, admin, satu, a)[0] == 303
    pertama = "kelompok:1_%s" % _stempel(satu)
    assert [m["kunci"] for m in _kunci_kelompok()] == [pertama]
    assert [m["kunci"] for m in _kunci_kelompok()] == [pertama]
    assert wa_tanda.kunci_sah(pertama) and len(pertama) <= 60
    isian = _isi_pindah(admin, satu, a, b)
    awal = datetime.strptime(alur._sekarang()[:19], "%Y-%m-%dT%H:%M:%S")
    nanti = (awal + timedelta(seconds=5)).strftime("%Y-%m-%dT%H:%M:%S")
    monkeypatch.setattr(alur, "_sekarang", lambda: nanti)  # pindah beberapa detik setelah penempatan pertama
    kode, _, _ = minta_admin(siap, PINDAH, admin, isian)
    assert kode == 303
    antrean = _kunci_kelompok()
    assert [m["kunci"] for m in antrean] == ["kelompok:1_%s" % _stempel(satu)]
    assert antrean[0]["kunci"] != pertama
    assert antrean[0]["tambahan"] == " Nama kelompok: Mini B."


def test_pilihan_orang_tua_tidak_memunculkan_momen_kelompok(siap, admin, anak_tanpa_db):
    a = _buat_kelompok(siap, admin, nama="Mini A")
    satu = _aktif("mini", 1, 1)
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        jadwal_pilih.pilih_kelompok(kon, AKUN_A, 1, a, alur.waktu_sekarang())
    penempat = _baris("SELECT order_id, dibuat_oleh FROM jadwal_penempatan WHERE order_id=?", (satu,))
    assert [p["dibuat_oleh"] for p in penempat] == [AKUN_A]
    assert _kunci_kelompok() == []


def test_momen_kelompok_hilang_setelah_ditandai_terkirim(siap, admin, anak_tanpa_db):
    a = _buat_kelompok(siap, admin, nama="Mini A")
    satu = _aktif("mini", 1, 1)
    assert _tempat_mini(siap, admin, satu, a)[0] == 303
    kunci = _kunci_kelompok()[0]["kunci"]
    with database.buka() as kon:
        siswa = database.tambah_siswa(kon, "Anak Contoh Satu", tingkat="P4", pemilik="guru")
        assert wa_tanda.tandai(kon, kunci, siswa, AKUN_ADMIN_TES, alur.waktu_sekarang())
    assert _kunci_kelompok() == []


def test_kunci_kelompok_dikenali_sebagai_momen_kelompok():
    assert wa_antrean.momen_dari_kunci("kelompok:7_12") == wa_antrean.KELOMPOK
    assert wa_antrean.LABEL[wa_antrean.KELOMPOK] == "Kelompok Mini baru"
    assert "{nama}" in wa_antrean.TEMPLAT[wa_antrean.KELOMPOK] and "{url}" in wa_antrean.TEMPLAT[wa_antrean.KELOMPOK]


def test_nomor_lengkap_tidak_tampil_di_baris_antrean():
    tautan = wa_antrean.tautan_wa(NOMOR_SINTETIS, "Halo")
    item = {"kunci": "kelompok:o:k", "momen": wa_antrean.KELOMPOK, "nama": "Anak Contoh Satu", "wa": NOMOR_SINTETIS,
            "tautan_wa": tautan, "teks": "Halo Ayah/Bunda", "waktu": "2026-12-08T10:00:00"}
    html = wah._antre(item, None)
    assert "+62 ••• 5678" in html
    assert NOMOR_SINTETIS not in html.replace(tautan, "")
