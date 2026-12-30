"""Rute GET publik funnel Cek Kemampuan: `/cek-kemampuan`, `/paket-coba`,
`/contoh-peta-kemampuan`, dan lembar 1 halaman `/contoh-peta-kemampuan/lembar`.

Dipanggil sebelum `_lolos_sandi`: publik untuk anonim dan guru. Tidak ada
handler POST. Sakelar `FUNNEL_AKTIF` mati (bawaan) -> halaman status "belum
dibuka" dengan kode 200, tanpa form dan tanpa tautan ke jalur cek.
Tidak membaca data keluarga atau anak.
`/contoh-laporan-perkembangan` (contoh sintetis) tidak memakai
sakelar FUNNEL_AKTIF dan tidak membuka DB.

Semua respons funnel membawa `Content-Security-Policy` berhash (`web.csp_tautan`):
hash dihitung dari skrip inline yang benar-benar ada di respons, jadi skrip laporan
playful (`peta_browser`) dan skrip kerangka halaman publik dikenali, dan skrip lain
diblokir. Perilaku `Penangan._kirim` untuk rute lain tidak berubah.

`?dari=<kode>` diteruskan ke tautan funnel dan daftar (`pantauan_asal`); tanpa itu respons tidak diubah.
Meta Pixel (`meta_pixel`) hanya di `/` dan `/cek-kemampuan` untuk pengunjung anonim dari `?dari=iklan`.
"""
from __future__ import annotations

import sqlite3
import time

JALUR_LEMBAR_CONTOH = "/contoh-peta-kemampuan/lembar"
JALUR_FUNNEL = ("/cek-kemampuan", "/paket-coba", "/contoh-peta-kemampuan", JALUR_LEMBAR_CONTOH)
TTL_PROFIL_DETIK = 30
_cache_profil: dict = {}  # path DB -> (kedaluwarsa monotonik, hasil baca_publik)


def _dukungan():
    import admin_store
    import support_settings

    try:
        return support_settings.baca_publik(admin_store.BAWAAN)
    except admin_store.StoreBelumSiap:
        return None


def _sekarang() -> float:
    """Jam cache profil; fungsi terpisah agar tes dapat menyuntikkan waktu."""
    return time.monotonic()


def _reset_cache_profil() -> None:
    """Kosongkan cache profil (untuk tes dan operator)."""
    _cache_profil.clear()


def _baca_profil(path) -> tuple:
    import profil_guru_settings

    try:
        return profil_guru_settings.baca_publik(path)
    # Diketahui/diterima: galat ditelan tanpa log; halaman publik tampil tanpa kartu, bukan 500.
    except (OSError, RuntimeError, ValueError, sqlite3.Error):
        return ()


def _profil_guru() -> tuple:
    """Profil guru tampil=1 dari store admin, di-cache `TTL_PROFIL_DETIK` per path DB.

    Perubahan admin tampil di halaman publik paling lambat setelah `TTL_PROFIL_DETIK`
    detik. Hasil `()` akibat galat ikut di-cache agar kegagalan tidak membanjiri DB.
    Satu-satunya state bersama adalah `_cache_profil` (isinya tuple tak berubah).
    """
    import admin_store

    path = admin_store.BAWAAN
    kini = _sekarang()
    tersimpan = _cache_profil.get(path)
    if tersimpan is not None and kini < tersimpan[0]:
        return tersimpan[1]
    hasil = _baca_profil(path)
    _cache_profil[path] = (kini + TTL_PROFIL_DETIK, hasil)
    return hasil


def _dengan_pixel(penangan, isi: bytes, sumber: str) -> tuple:
    """(isi, CSP) halaman depan: Pixel hanya untuk pengunjung anonim dari iklan, selain itu seperti biasa."""
    import meta_pixel
    import web

    if meta_pixel.aktif_untuk(sumber) and penangan._identitas() is None:
        baru = meta_pixel.sisipkan_pageview(isi)
        if baru != isi:
            return baru, meta_pixel.longgarkan_csp(web.csp_tautan(baru))
    return isi, web.csp_tautan(isi)


def _kirim_funnel(penangan, isi: bytes, kode: int = 200, *, halaman_depan: bool = False) -> None:
    """Kirim halaman funnel + CSP berhash dari skrip inline di `isi`.

    `halaman_depan` = landing cek yang funnelnya hidup; hanya di situ Pixel boleh dipasang.
    """
    import pantauan_asal
    import web

    sumber = pantauan_asal.sumber_dari_jalur(penangan.path)
    isi = pantauan_asal.teruskan_sumber(isi, sumber)
    if halaman_depan and kode == 200:
        isi, csp = _dengan_pixel(penangan, isi, sumber)
    else:
        csp = web.csp_tautan(isi)

    penangan.send_response(kode)
    penangan.send_header("Content-Type", "text/html; charset=utf-8")
    penangan.send_header("Content-Length", str(len(isi)))
    penangan.send_header("Content-Security-Policy", csp)
    penangan.end_headers()
    penangan.wfile.write(isi)


def _catat_kunjungan(penangan) -> None:
    """Sesudah halaman depan terkirim; `catat` menelan galatnya sendiri."""
    import pantauan_kunjungan

    pantauan_kunjungan.catat(penangan, pantauan_kunjungan.HALAMAN_LANDING)


def _harga_mini_aktif():
    """Harga bulanan Mini Class untuk contoh publik: harga aktif admin, atau None (pakai katalog).

    Baca-saja (`buka_baca`). Galat baca diperlakukan seperti `_baca_profil`: halaman publik tetap tampil dengan
    harga katalog, tidak 500. Tagihan TIDAK memakai fungsi ini: tagihan gagal tertutup di `kelas_rincian`.
    """
    import admin_store
    import harga

    try:
        with admin_store.buka_baca(admin_store.BAWAAN) as kon:
            return harga.harga_aktif(kon, "mini")
    except (admin_store.StoreBelumSiap, OSError, RuntimeError, ValueError, sqlite3.Error):
        return None


KODE_KELAS_PUBLIK = ("mini", "private")


def _harga_kelas_aktif():
    """Harga bulanan aktif admin untuk kartu kelas di landing cek: {kode: rupiah}, atau None bila tidak terbaca.

    Baca-saja (`buka_baca`). Berbeda dari `_harga_mini_aktif`: di sini TIDAK ada cadangan harga katalog
    (Pemilik 14 Des 2026: harga publik hanya dari pengaturan admin). Galat baca = None, kartu kelas tidak
    tampil, halaman tetap 200. Tagihan TIDAK memakai fungsi ini.
    """
    import admin_store
    import harga

    try:
        with admin_store.buka_baca(admin_store.BAWAAN) as kon:
            return {kode: harga.harga_aktif(kon, kode) for kode in KODE_KELAS_PUBLIK}
    except (admin_store.StoreBelumSiap, OSError, RuntimeError, ValueError, sqlite3.Error):
        return None


def _halaman(jalur: str, dukungan) -> bytes:
    import funnel_contoh
    import funnel_pages

    if jalur == "/cek-kemampuan":
        import akun_ortu_gate
        import daftar_anak_gate
        return funnel_pages.halaman_cek_kemampuan(
            dukungan, harga_kelas=_harga_kelas_aktif(),
            akun_ortu=akun_ortu_gate.pendaftaran_aktif(daftar_anak_gate.keadaan()))
    if jalur == "/contoh-peta-kemampuan":
        return funnel_contoh.halaman_contoh_peta(dukungan, _profil_guru(), harga_mini=_harga_mini_aktif())
    if jalur == JALUR_LEMBAR_CONTOH:
        return funnel_contoh.halaman_lembar_contoh()
    return funnel_pages.halaman_paket_coba(dukungan, _profil_guru())


def tangani_beranda(penangan) -> bool:
    """Beranda `/` anonim = landing Cek Kemampuan bila funnel hidup.

    False saat sakelar mati, supaya pemanggil memakai landing lama sebagai cadangan
    (beranda tidak pernah menampilkan status "belum dibuka").
    """
    import funnel_flag

    if not funnel_flag.funnel_aktif():
        return False
    _kirim_funnel(penangan, _halaman("/cek-kemampuan", _dukungan()), halaman_depan=True)
    if penangan._identitas() is None:  # beranda hanya dihitung untuk pengunjung yang belum masuk
        _catat_kunjungan(penangan)
    return True


def tangani_get(penangan, jalur: str) -> bool:
    """Render halaman funnel atau status belum dibuka; False bila bukan rutenya."""
    import contoh_laporan_perkembangan
    if jalur == contoh_laporan_perkembangan.JALUR:
        _kirim_funnel(penangan, contoh_laporan_perkembangan.halaman_contoh_laporan())
        return True
    if jalur not in JALUR_FUNNEL:
        return False
    import funnel_flag
    import funnel_pages

    dukungan = _dukungan()
    if not funnel_flag.funnel_aktif():
        _kirim_funnel(penangan, funnel_pages.halaman_belum_dibuka(dukungan))
        return True
    _kirim_funnel(penangan, _halaman(jalur, dukungan), halaman_depan=jalur == "/cek-kemampuan")
    if jalur == "/cek-kemampuan":
        _catat_kunjungan(penangan)
    return True
