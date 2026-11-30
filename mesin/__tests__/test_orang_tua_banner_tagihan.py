"""Kartu tagihan paket belajar di halaman orang tua lewat HTTP nyata (mockup 30 Nov 2026: empat keadaan).

Keadaan yang tampil: Belum dibayar, Bukti diperiksa, Perlu unggah ulang, Lunas (paket lanjutan yang belum mulai).
Paket yang sudah berjalan tanpa kartu (masa aktifnya di kartu les), tagihan kedaluwarsa/dibatalkan tidak tampil, dan
sakelar PAKET_BELAJAR mati = tanpa kartu dan DB kelas tidak dibuka. Kartu tidak menyebut janji slot. Data sintetis.
"""
from __future__ import annotations

import sqlite3

import pytest

import admin_store
import kelas_putusan
import kelas_store
import pesanan_dasar
from bukti_kit import JPEG
from kelas_http_kit import (ADMIN, AWAL, baca_admin, bukti_terakhir, buat, buat_dan_unggah, buat_murid,  # noqa: F401
                            hapus_tagihan, jam, kidup, kmati, minta_mentah, order_terakhir, pasang_catatan, server,
                            unggah)

JALUR = "/murid/orang-tua"
ANAK = "Anak Sintetis"
PENANDA = 'id="ortu-tagihan-banner"'


@pytest.fixture()
def murid(kidup, monkeypatch):
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    return buat_murid(kidup, "murid-tagihan", ANAK)


def _halaman(server_uji, pembeli):
    kode, isi, _ = minta_mentah(server_uji, JALUR, pembeli.akun)
    return kode, isi


def _order_terbaru() -> str:
    """Id order dengan rowid terbesar = order yang baru dibuat (bukan urutan teks id)."""
    return baca_admin("SELECT id FROM kelas_order ORDER BY rowid DESC LIMIT 1")[0]["id"]


def _putus(order_id: str, *, tolak: bool = False, alasan: str = "", sekarang: str = AWAL) -> None:
    """Setujui/tolak bukti terakhir lewat domain admin (data sintetis)."""
    with kelas_store.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        if tolak:
            kelas_putusan.tolak(kon, order_id, ADMIN, alasan, sekarang, bukti_dilihat=bukti_terakhir(order_id))
        else:
            kelas_putusan.setujui(kon, order_id, ADMIN, sekarang, bukti_dilihat=bukti_terakhir(order_id))


def test_belum_dibayar_kartu_dengan_nominal_dan_tombol_bayar(kidup, murid):
    buat(kidup, murid, "mini")
    kode, isi = _halaman(kidup, murid)
    assert kode == 200 and PENANDA in isi
    assert "Tagihan paket 1" in isi and "Belum dibayar" in isi
    assert "8 pertemuan mini class × 60 menit" in isi and "jatuh tempo" in isi
    assert "Rp300.000" in isi and "Bayar paket 1" in isi
    assert 'href="/murid/paket/tagihan?kode=mini"' in isi
    assert "Slot" not in isi                      # janji slot dihapus (keputusan Pemilik 30 Nov 2026)


def test_bukti_diperiksa_tetap_tampil_dengan_total_dan_tautan_status(kidup, murid):
    buat_dan_unggah(kidup, murid, "mini")
    kode, isi = _halaman(kidup, murid)
    assert kode == 200 and PENANDA in isi
    assert "Bukti diperiksa" in isi and "Tidak perlu bayar lagi" in isi
    assert "Lihat status pembayaran" in isi
    order = order_terakhir()
    assert f"Rp{order['total_transfer']:,}".replace(",", ".") in isi
    assert "transfer" in isi


def test_ditolak_kartu_perlu_unggah_ulang_dengan_alasan(kidup, murid):
    oid = buat_dan_unggah(kidup, murid, "mini")
    _putus(oid, tolak=True, alasan="Nominal berbeda dengan tagihan")
    kode, isi = _halaman(kidup, murid)
    assert kode == 200 and PENANDA in isi
    assert "Perlu unggah ulang" in isi and "Alasan dari tim: Nominal berbeda dengan tagihan." in isi
    assert "Unggah ulang bukti" in isi


def test_lunas_kartu_paket_lanjutan_yang_belum_mulai(kidup, murid):
    oid = buat_dan_unggah(kidup, murid, "mini")
    _putus(oid)
    assert buat(kidup, murid, "mini")[0] == 303          # perpanjangan: akses mulai setelah paket pertama berakhir
    buat_dan_unggah(kidup, murid, "mini", isi=JPEG + b"\x01")
    _putus(_order_terbaru())
    kode, isi = _halaman(kidup, murid)
    assert kode == 200 and PENANDA in isi
    assert "Tagihan paket 2" in isi and "Lunas" in isi and "sudah aktif" in isi
    assert "Bayar paket" not in isi and "Unggah ulang bukti" not in isi


def test_paket_yang_sudah_berjalan_tanpa_kartu(kidup, murid):
    oid = buat_dan_unggah(kidup, murid, "mini")
    _putus(oid)
    assert PENANDA not in _halaman(kidup, murid)[1]


def test_akun_lain_tidak_melihat_tagihan(kidup, murid):
    buat(kidup, murid, "mini")
    lain = buat_murid(kidup, "murid-lain", "Anak Lain")
    kode, isi = _halaman(kidup, lain)
    assert kode == 200 and PENANDA not in isi and "Rp300.000" not in isi


def test_tagihan_kedaluwarsa_tanpa_kartu(kidup, murid, jam):
    buat(kidup, murid, "mini")
    jam.maju_jam(pesanan_dasar.KEDALUWARSA_JAM + 1)
    assert PENANDA not in _halaman(kidup, murid)[1]


def test_tagihan_dibatalkan_tidak_diingatkan(kidup, murid):
    pasang_catatan()
    buat(kidup, murid, "mini")
    assert hapus_tagihan(kidup, murid, "mini")[0] == 303
    assert PENANDA not in _halaman(kidup, murid)[1]


def test_sakelar_mati_tanpa_kartu_dan_db_kelas_tidak_dibuka(kidup, murid, monkeypatch):
    buat(kidup, murid, "mini")
    monkeypatch.setenv("PAKET_BELAJAR", "0")
    dibuka = []

    def buka_dicatat(*args, **kwargs):
        dibuka.append(args)
        raise sqlite3.OperationalError("uji: DB kelas tidak boleh dibuka saat sakelar mati")

    monkeypatch.setattr(kelas_store, "buka", buka_dicatat)
    assert PENANDA not in _halaman(kidup, murid)[1] and dibuka == []


def test_galat_db_kelas_halaman_tetap_200_tanpa_kartu(kidup, murid, monkeypatch):
    import kelas_masa
    buat(kidup, murid, "mini")

    def rusak(*args, **kwargs):
        raise sqlite3.OperationalError("uji: DB kelas rusak")

    monkeypatch.setattr(kelas_masa, "tagihan_tampil", rusak)
    kode, isi = _halaman(kidup, murid)
    assert kode == 200 and PENANDA not in isi


def test_dua_tagihan_dua_kartu_masing_masing_menaut_kodenya(kidup, murid):
    assert buat(kidup, murid, "private")[0] == 303
    assert buat(kidup, murid, "mini")[0] == 303
    isi = _halaman(kidup, murid)[1]
    awal = isi.index(PENANDA)
    potong = isi[awal:isi.index("</section>", awal)]
    assert potong.count("<article") == 2
    assert 'href="/murid/paket/tagihan?kode=private"' in potong
    assert 'href="/murid/paket/tagihan?kode=mini"' in potong
