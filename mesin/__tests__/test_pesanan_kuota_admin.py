"""Kuota antrean pesanan dari Aturan les berlaku di titik HTTP pesan dan ulang Midtrans.

Wiring per titik: kuota admin 1 + satu order aktif lain -> 409 COPY_KUOTA_HABIS tanpa efek tulis atau
provider. Kontrol positif: kuota admin 101 membolehkan order ke-101 (bawaan 100 akan menolaknya).
"""
from __future__ import annotations

import pesanan_dasar
import pesanan_kit
import pesanan_pages
from pesanan_http_kit import (  # noqa: F401
    AKUN_A, ULANG, bayar, jam, keadaan_ledger, keluarga, kirim, ledger, pesan, server, siap_pesan, tertutup,
)
from pesanan_kuota_kit import atur_kuota_admin, kuota_admin_penuh


def _jumlah_jendela() -> int:
    with ledger() as kon:
        return kon.execute("SELECT COUNT(*) FROM pesanan_jendela").fetchone()[0]



def test_pesan_ditolak_bila_kuota_admin_penuh_tanpa_order_dan_provider(bayar, jam):
    siap_pesan(bayar)
    kuota_admin_penuh(jam.nilai)
    kode, isi, _t = pesan(bayar)
    assert kode == 409 and pesanan_pages.COPY_KUOTA_HABIS in isi
    assert keadaan_ledger()["pesanan_order"] == 1 and bayar.provider.panggilan == []


def test_pesan_membolehkan_order_sampai_kuota_admin_101(bayar):
    siap_pesan(bayar)
    atur_kuota_admin(101)
    with ledger() as kon:
        for n in range(1, 101):
            pesanan_kit.buat(kon, n, akun=pesanan_kit.AKUN_B, siswa=1000 + n)
    assert pesan(bayar)[0] == 303
    assert keadaan_ledger()["pesanan_order"] == 101


def test_ulang_midtrans_ditolak_bila_kuota_admin_penuh_tanpa_jendela_baru(bayar, jam):
    siap_pesan(bayar)
    assert pesan(bayar)[0] == 303
    jam.maju_jam(pesanan_dasar.KEDALUWARSA_JAM + 1)
    kuota_admin_penuh(jam.nilai)
    sebelum = (_jumlah_jendela(), len(bayar.provider.panggilan))
    kode, isi, _t = kirim(bayar, ULANG, AKUN_A)
    assert kode == 409 and pesanan_pages.COPY_KUOTA_HABIS in isi
    assert (_jumlah_jendela(), len(bayar.provider.panggilan)) == sebelum
