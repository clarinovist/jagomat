"""Rute murid cek ulang gratis setelah paket (Fase 2): `GET /murid/cek-ulang` dan `POST /murid/cek-ulang/mulai`.

Gerbang `cek_ulang_aturan.aktif()` mati, akun warisan tanpa id, paket aktif terbaru belum selesai, atau anak tanpa cek
gratis berskor = 404 identik rute murid tak dikenal, tanpa tulis. `siswa_id`/`id_akun`/paket HANYA dari sesi server.
POST: body harus kosong (pola `cek_murid_http`; CSRF = cookie SameSite + guard asal-sama dispatcher `/murid/`), satu
transaksi `BEGIN IMMEDIATE` -> `cek_ulang.mulai` -> `share_links.buat` -> 303 ke layar cek anak `/mulai/<token>?di=akun`
(no-store, no-referrer). Anak TIDAK melihat skor cek ulang di sisi murid: hasilnya ada di Laporan Perkembangan pada
halaman orang tua (pengecualian palang murid yang sudah ada).
"""
from __future__ import annotations

import html
import logging
import sqlite3
from typing import Optional

import admin_store_core
import cek_gratis
import cek_ulang
import cek_ulang_aturan
import database
import paket_selesai_pages
import pesanan_alur
import share_links
import tugas_anak_pages

_log = logging.getLogger(__name__)
RUTE = "/murid/cek-ulang"
RUTE_MULAI = "/murid/cek-ulang/mulai"
BATAS_TUBUH = 1024
GALAT_SYARAT = (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError, cek_ulang.CekUlangDitolak)


def syarat(kon, akun_id: Optional[str], siswa_id: int, kini: str) -> Optional[dict]:
    """Nilai paket selesai (+ order_id) bila anak ini boleh cek ulang sekarang, selain itu None. Gerbang di pemanggil."""
    if akun_id is None or cek_ulang.pembanding(kon, siswa_id) is None:
        return None
    return paket_selesai_pages.nilai_paket_selesai(kon, akun_id, siswa_id, kini)


def href_untuk(kon, akun_id: Optional[str], siswa_id: int) -> Optional[str]:
    """Tautan tombol "Ikut cek kemampuan ulang" di layar Paket selesai, atau None (gerbang mati/syarat tak terpenuhi)."""
    if not cek_ulang_aturan.aktif():
        return None
    try:
        nilai = syarat(kon, akun_id, siswa_id, pesanan_alur.waktu_sekarang())
    except GALAT_SYARAT:
        return None
    return None if nilai is None else RUTE


def _halaman_status(keadaan: str) -> bytes:
    if keadaan == cek_ulang.SELESAI:
        isi = ('<header class="la-kartu"><h1 id="judul-tugas">Cek ulang selesai!</h1>'
               '<p>Terima kasih, Jagoan. Hasilnya sudah masuk ke Laporan Perkembangan untuk Ayah/Bunda.</p></header>')
    else:
        lanjut = keadaan == cek_ulang.BERJALAN
        teks = "Lanjutkan cek ulang" if lanjut else "Mulai cek ulang"
        isi = ('<header class="la-kartu"><p class="la-alis"><span>Gratis · satu kali per paket</span></p>'
               '<h1 id="judul-tugas">Cek kemampuan ulang</h1>'
               '<p>Soalnya mirip cek pertamamu. Dari sini Ayah/Bunda bisa melihat perkembanganmu selama les.</p></header>'
               f'<section class="la-panel"><form method="post" action="{RUTE_MULAI}">'
               f'<button type="submit" class="la-tombol">{html.escape(teks)}</button></form>'
               '<p class="la-redup">Jawab sebisamu, santai saja.</p></section>')
    isi += '<p class="la-aksi"><a class="la-tombol sekunder" href="/murid">Kembali ke beranda</a></p>'
    return tugas_anak_pages.bungkus_halaman("Cek ulang", isi, kembali="/murid", label_kembali="Beranda")


def tangani_get(penangan, kon, akun_id: Optional[str], siswa_id: int, tidak_ada: bytes) -> None:
    """GET /murid/cek-ulang. Menilai cek ulang yang sudah dikumpulkan (di transaksi rute), lalu tampilkan status."""
    isi = None
    if cek_ulang_aturan.aktif():
        try:
            cek_ulang.selesaikan_jika_siap(kon, siswa_id)
            nilai = syarat(kon, akun_id, siswa_id, pesanan_alur.waktu_sekarang())
            if nilai is not None:
                isi = _halaman_status(cek_ulang.status(kon, siswa_id, nilai["order_id"]))
        except GALAT_SYARAT as galat:
            _log.warning("cek ulang dilewati: %s", type(galat).__name__)
    if isi is None:
        penangan._kirim(tidak_ada, 404)
        return
    penangan._kirim(isi)


def _alihkan(penangan, tujuan: str) -> None:
    penangan.send_response(303)
    penangan.send_header("Location", tujuan)
    penangan.send_header("Content-Length", "0")
    penangan.send_header("Cache-Control", "no-store")
    penangan.send_header("Referrer-Policy", "no-referrer")
    penangan.end_headers()


def _jalankan(kredensial, akun_id: Optional[str]) -> Optional[str]:
    """Tujuan 303, atau None bila syarat tidak terpenuhi (pemanggil memberi 404). Satu transaksi."""
    import students

    with database.buka() as kon:
        kon.execute("BEGIN IMMEDIATE")
        siswa_id = students.siswa_dari_akun(kon, kredensial[0])
        if siswa_id is None:
            return None
        kini = pesanan_alur.waktu_sekarang()
        nilai = syarat(kon, akun_id, siswa_id, kini)
        if nilai is None:
            return None
        hasil = cek_ulang.mulai(kon, siswa_id, nilai["order_id"], paket_selesai_pages.ringkas_paket(nilai), kini)
        if hasil["sesi_id"] is None:
            return RUTE
        try:
            token = share_links.buat(kon, hasil["sesi_id"])
        except ValueError:  # sesi sudah dikumpulkan/dibatalkan
            return RUTE
        return "/mulai/" + token + "?di=akun"


def tangani_post(penangan, akun_id_dari, tidak_ada: bytes) -> bool:
    """POST /murid/cek-ulang/mulai; False bila gerbang mati (rantai lama = identik jalur tak dikenal)."""
    if not cek_ulang_aturan.aktif():
        return False
    kredensial = penangan._sesi_atau_basic(peran_wajib="murid")
    if not kredensial:
        return False
    tubuh = penangan._baca_tubuh(BATAS_TUBUH)
    if tubuh is None or tubuh.strip():
        penangan._tolak_isian()
        return True
    try:
        tujuan = _jalankan(kredensial, akun_id_dari(kredensial[0]))
    except cek_gratis.CekBelumTersedia:
        isi = ('<header class="la-kartu"><h1 id="judul-tugas">Cek ulang belum bisa dimulai</h1>'
               '<p>Cek untuk kelasmu belum tersedia. Bilang ke Ayah atau Bunda, ya.</p></header>'
               '<p class="la-aksi"><a class="la-tombol sekunder" href="/murid">Kembali ke beranda</a></p>')
        penangan._kirim(tugas_anak_pages.bungkus_halaman("Cek ulang", isi, kembali="/murid", label_kembali="Beranda"),
                        409)
        return True
    except GALAT_SYARAT as galat:
        _log.warning("cek ulang tidak dimulai: %s", type(galat).__name__)
        tujuan = None
    if tujuan is None:
        penangan._kirim(tidak_ada, 404)
        return True
    _alihkan(penangan, tujuan)
    return True
