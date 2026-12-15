"""Satu alamat Pembayaran untuk semua produk dari akun anak (keputusan Pemilik 30 Nov 2026, mockup Ruang Kerja).

`GET /pembayaran?produk=<peta|private|mini|lanjut|langganan|lomba>`: satu alamat, isi menyesuaikan produk yang SUDAH dipilih.
Alamat lama tetap hidup supaya tautan yang sudah terkirim tidak rusak (`/murid/pesanan`,
`/murid/paket/tagihan?kode=`, `/murid/langganan`); rute ini mendelegasikan render yang sama, jadi hasilnya tidak berbeda.

- `peta`      halaman status/Pembayaran pesanan Peta Kemampuan milik akun sesi;
- `private` / `mini`  tagihan paket belajar terbuka paket itu (sama dengan `/murid/paket/tagihan?kode=`);
- `lanjut`    tagihan terbuka paket kelas yang akun ini PERNAH punya aksesnya (perpanjangan); bila tidak tepat satu
              kandidat, 404 identik (tidak menebak);
- `langganan` halaman langganan Latihan Harian (sakelar `LATIHAN_HARIAN`);
- `lomba`     tagihan Paket Lomba (sakelar `OSN_LOMBA`).

Produk tak dikenal, tanpa produk, atau lebih dari satu nilai produk = 404 identik. Tidak ada tulis di sini; anak selalu
dari sesi, bukan dari kueri. Anonim dialihkan ke `/masuk` seperti permukaan murid lain.
"""
from __future__ import annotations

from typing import Optional
import urllib.parse

import admin_store
import admin_store_core
import database
import daftar_anak_gate
import harian_langganan_murid_http
import kelas_dasar as kd
import kelas_masa
import kelas_murid_http
import kelas_pages as halaman
import kelas_lunas_baca
import kelas_store
import lomba_paket_murid_http
import paket_belajar_katalog as katalog
import pesanan_alur
import pesanan_http
import pesanan_permukaan as permukaan
import support_pages

RUTE = "/pembayaran"
PRODUK = frozenset({"peta", "private", "mini", "lanjut", "langganan", "lomba"})
_GALAT_BACA = (admin_store_core.StoreBelumSiap, OSError, ValueError)


def _tidak_ada(penangan) -> None:
    penangan._kirim(support_pages.halaman_pesan_murid("404", "<h1>Halaman tidak ada</h1>"), 404)


def _produk(jalur_penuh: str) -> Optional[str]:
    """Satu nilai `produk` dari allowlist; None bila hilang, asing, atau berulang (ambigu)."""
    nilai = urllib.parse.parse_qs(urllib.parse.urlsplit(jalur_penuh).query).get("produk", [])
    if len(nilai) != 1 or nilai[0] not in PRODUK:
        return None
    return nilai[0]


def _alihkan_masuk(penangan) -> None:
    import student_http
    penangan.send_response(303)
    penangan.send_header("Location", student_http.alamat_masuk_murid(penangan))
    penangan.send_header("Content-Length", "0")
    penangan.end_headers()


def _pembeli(penangan):
    """(principal, siswa_id) murid tertaut, atau (None, None)."""
    import students
    principal = pesanan_http.principal_murid(penangan)
    if principal is None:
        return None, None
    with database.buka() as kon:
        siswa_id = students.siswa_dari_akun(kon, principal.pengguna)
    return (principal, siswa_id) if siswa_id is not None else (None, None)


_KODE_KELAS = (katalog.KODE_PRIVATE, katalog.KODE_MINI)


def _kode_lanjut(principal, siswa_id: int) -> Optional[str]:
    """Kode paket kelas perpanjangan, tepat satu kandidat; None bila tidak ada atau ganda.

    Kandidat = tagihan terbuka pada paket yang pernah berakses; tanpa itu, perpanjangan yang baru lunas (order lunas
    terbaru yang bukan paket pertama) supaya tautan yang sama menampilkan layar Lunas (mockup Pembayaran 8 Des 2026).
    """
    waktu = kd.ke_baku(pesanan_alur.waktu_sekarang())
    akun = principal.id_akun
    try:
        with kelas_store.buka(admin_store.BAWAAN) as kon:
            kandidat = [kode for kode in _KODE_KELAS if kelas_masa.pernah_aktif(kon, akun, siswa_id, kode)
                        and kelas_store.tagihan_terbuka(kon, akun, siswa_id, kode, waktu) is not None]
            if not kandidat:
                kandidat = [kode for kode in _KODE_KELAS if _lanjutan_lunas(kon, akun, siswa_id, kode, waktu)]
    except _GALAT_BACA:
        return None
    return kandidat[0] if len(kandidat) == 1 else None


def _lanjutan_lunas(kon, akun: str, siswa_id: int, kode: str, waktu: str) -> bool:
    """Order lunas terbaru paket ini adalah perpanjangan (ada akses lain sebelumnya milik akun yang sama)."""
    lunas = kelas_lunas_baca.tagihan_lunas_terbaru(kon, akun, siswa_id, kode, waktu)
    return lunas is not None and kelas_masa.pernah_aktif(kon, akun, siswa_id, kode, lunas.order_id)


def _kelas(penangan, kode: str) -> None:
    """Delegasi ke halaman tagihan paket belajar yang sudah ada (guards, rekening, 404 identik)."""
    jalur = halaman.RUTE_TAGIHAN + "?kode=" + kode
    if not kelas_murid_http.tangani_get(penangan, halaman.RUTE_TAGIHAN, jalur):
        _tidak_ada(penangan)


def _peta(penangan, principal) -> None:
    if not daftar_anak_gate.aktif():
        _tidak_ada(penangan)
        return
    pesanan_http.layani_get(penangan, permukaan.MURID_KE_KANONIK[permukaan.RUTE_MURID.status], principal)


def _langganan(penangan) -> None:
    if not harian_langganan_murid_http.tangani_get(penangan, "/murid/langganan"):
        _tidak_ada(penangan)


def _lomba(penangan) -> None:
    if not lomba_paket_murid_http.tangani_get(penangan, "/murid/paket-lomba"):
        _tidak_ada(penangan)


def tangani_get(penangan, jalur: str, jalur_penuh: str = "") -> bool:
    """GET `/pembayaran?produk=`; True bila jalur sudah ditangani (termasuk 404/303)."""
    if jalur != RUTE:
        return False
    principal, siswa_id = _pembeli(penangan)
    if principal is None or siswa_id is None:
        _alihkan_masuk(penangan)
        return True
    produk = _produk(jalur_penuh)
    if produk is None:
        _tidak_ada(penangan)
        return True
    if produk == "peta":
        _peta(penangan, principal)
    elif produk == "langganan":
        _langganan(penangan)
    elif produk == "lomba":
        _lomba(penangan)
    elif produk == "lanjut":
        kode = _kode_lanjut(principal, siswa_id)
        if kode is None:
            _tidak_ada(penangan)
        else:
            _kelas(penangan, kode)
    else:
        _kelas(penangan, produk)
    return True
