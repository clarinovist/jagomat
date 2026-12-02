"""Tombol "Tawarkan ke orang tua" di Cari jam kosong: pesan WhatsApp siap salin tanpa menyimpan apa pun (data sintetis)."""
from __future__ import annotations

import hashlib
from pathlib import Path
from urllib.parse import quote

import pytest

import admin_kapasitas_cari as cari_mod
import admin_kapasitas_tawarkan as tawarkan
import admin_store
import database
from admin_kapasitas_cari import Cari, Hasil, urai as urai_cari
from admin_pesanan_kit import minta_admin
from kelas_http_kit import jam  # noqa: F401
from test_pengganti_tawar_p93 import (  # noqa: F401
    KAPASITAS, baca_admin, kidup, kmati, server, siap, skenario, guru_a_luas, jam_tetap, tawar_hidup)

POLA = "?cj_kelas=2&cj_a=0&cj_b=2"


def _halaman(s, kueri=POLA):
    return minta_admin(s["siap"], KAPASITAS + kueri, s["admin"])


def _hash_berkas(*path) -> str:
    return hashlib.sha256(b"".join(Path(p).read_bytes() for p in path)).hexdigest()


# --- urai --------------------------------------------------------------------------------------------

def test_urai_tawar_opsional_bersama_kunci_utama():
    dasar = {"cj_kelas": "4", "cj_a": "3", "cj_b": "1"}
    assert urai_cari({**dasar, "cj_tawar": "16:00"}) == Cari(4, 1, 3, "16:00")
    assert urai_cari(dasar) == Cari(4, 1, 3, None)


@pytest.mark.parametrize("kueri", [{"cj_tawar": "16:00"},
                                    {"cj_kelas": "4", "cj_a": "3", "cj_b": "1", "cj_tawar": "18:00"},
                                    {"cj_kelas": "4", "cj_a": "3", "cj_b": "1", "cj_tawar": ""}])
def test_urai_tawar_tidak_sah_ditolak(kueri):
    with pytest.raises(ValueError):
        urai_cari(kueri)


# --- tampilan ----------------------------------------------------------------------------------------

def test_setiap_jam_kosong_punya_tautan_tawarkan_dan_jam_penuh_tidak(skenario):
    s = skenario
    kode, isi, _ = _halaman(s)
    assert kode == 200 and "Tawarkan ke orang tua" in isi
    hasil = cari_mod.hitung(Cari(2, 0, 2), s["jam"].nilai)
    for jam_, _guru in hasil.ada:
        assert "cj_kelas=2&amp;cj_a=0&amp;cj_b=2&amp;cj_tawar=%s#h-tawarkan" % quote(jam_, safe="") in isi
    assert isi.count("Tawarkan ke orang tua") == len(hasil.ada)


def test_tanpa_pilihan_jam_tidak_ada_kartu_pesan(skenario):
    assert "Pesan tawaran untuk orang tua" not in _halaman(skenario)[1]


def test_pesan_siap_salin_tanpa_nama_dan_wa_me_tanpa_nomor(skenario):
    s = skenario
    kode, isi, header = _halaman(s, POLA + "&cj_tawar=16%3A00")
    assert kode == 200 and "Pesan tawaran untuk orang tua" in isi
    pesan = isi.split('aria-label="Pesan siap salin">', 1)[1].split("</textarea>", 1)[0]
    assert pesan.startswith("Halo Ayah/Bunda, ada jam les Private matematika yang kosong untuk kelas 2: Senin &amp; Rabu pukul 16.00 WIB")
    assert "delapan pertemuan, mulai " in pesan and "halaman orang tua" in pesan
    assert "guru" not in pesan.split("Halo", 1)[1].lower().replace("guru dipilih", "")
    href = isi.split('<a class="admin-tombol" href="', 1)[1].split('"', 1)[0]
    assert href.startswith("https://wa.me/?text=Halo%20Ayah%2FBunda")
    assert 'target="_blank" rel="noopener noreferrer"' in isi and tawarkan.COPY_CATATAN in isi
    assert "cj_kode" not in isi and "Kode murid" not in isi


def test_jam_yang_tidak_lagi_kosong_tidak_menghasilkan_pesan(skenario, monkeypatch):
    s = skenario
    monkeypatch.setattr(cari_mod, "hitung", lambda c, k: Hasil((("16:00", ("guru",)),), ("15:00",)))
    kode, isi, _ = _halaman(s, POLA + "&cj_tawar=15%3A00")
    assert kode == 200 and tawarkan.COPY_JAM_TIDAK_KOSONG in isi and "<textarea" not in isi and "wa.me" not in isi


def test_menyiapkan_pesan_tidak_menulis_apa_pun_dan_tidak_menyentuh_kontak(skenario, monkeypatch):
    s = skenario
    import kontak_akun
    monkeypatch.setattr(kontak_akun, "ambil", lambda *a, **k: pytest.fail("kontak tidak boleh dibaca"))
    sebelum = _hash_berkas(admin_store.BAWAAN, database.BAWAAN)
    assert _halaman(s, POLA + "&cj_tawar=16%3A00")[0] == 200
    assert _hash_berkas(admin_store.BAWAAN, database.BAWAAN) == sebelum


def test_kueri_tawar_asing_404_identik_dengan_kueri_asing_lain(skenario):
    s = skenario
    acuan = minta_admin(s["siap"], KAPASITAS + "?x=1", s["admin"])
    for kueri in ("?cj_tawar=16%3A00", "?cj_kode=JM-ABC-DEF", POLA + "&cj_tawar=18%3A00",
                  POLA + "&cj_tawar=16%3A00&cj_kode=JM-ABC-DEF"):
        kode, isi, _ = minta_admin(s["siap"], KAPASITAS + kueri, s["admin"])
        assert kode == 404 == acuan[0] and isi == acuan[1]
