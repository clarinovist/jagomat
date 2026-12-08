"""Baca tagihan kelas lunas terbaru untuk layar Lunas halaman Pembayaran (mockup Pembayaran 8 Des 2026). SELECT saja.

Dipisah dari `kelas_store` agar sidik kontrak rilis (berkas *store*) tidak bergeser; perilaku sama persis dengan versi
yang semula ditambahkan di sana (de511329, 2580a61e).
"""
from __future__ import annotations

from typing import Optional

import kelas_dasar as k
import kelas_status as ks
import kelas_store as store
import paket_belajar_katalog as katalog
import pesanan_dasar as d


def tagihan_lunas_terbaru(kon, akun_id, siswa_id, kode_paket, sekarang) -> Optional[katalog.TagihanKelas]:
    """Tagihan order TERBARU akun ini untuk (anak, paket) bila lunas dan masanya belum berakhir, atau None. SELECT saja.

    Untuk layar Lunas halaman Pembayaran setelah bukti disetujui (mockup Pembayaran 8 Des 2026). Hanya order terbaru
    yang dinilai (perpanjangan yang kedaluwarsa tidak memunculkan Lunas paket lama), dan paket yang masanya sudah
    berakhir tidak tampil lagi. Selalu disaring `akun_id` + `siswa_id` + paket: order akun lain tidak pernah terbaca
    (pemanggil menjawab 404 identik).
    """
    d.periksa_koneksi(kon)
    d.periksa_akun_id(akun_id)
    k.periksa_siswa_id(siswa_id)
    k.kode_paket_sah(kode_paket)
    kini = k.ke_baku(sekarang)
    order = kon.execute("SELECT %s FROM kelas_order WHERE akun_id=? AND siswa_id=? AND paket=? ORDER BY rowid DESC LIMIT 1"
                        % ks.KOLOM_ORDER, (akun_id, siswa_id, kode_paket)).fetchone()
    if order is None:
        return None
    fakta = ks.fakta_order(kon, order["id"])
    if ks.status_dari(order, fakta, kini) != k.STATUS_AKTIF:
        return None
    tagihan = store._tagihan_kelas(kon, order, fakta, k.STATUS_AKTIF)
    return None if tagihan.berakhir and tagihan.berakhir <= kini else tagihan
