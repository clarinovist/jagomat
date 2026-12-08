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
import brand
import cek_gratis
import cek_ulang
import cek_ulang_aturan
import contoh_laporan_perkembangan
import database
import format_tanggal
import les_anak_teks
import paket_selesai_pages
import pesanan_alur
import share_links
import tugas_anak_pages
from cek_gratis_skor import jumlah_soal_untuk_kelas

_log = logging.getLogger(__name__)
RUTE = "/murid/cek-ulang"
RUTE_MULAI = "/murid/cek-ulang/mulai"
BATAS_TUBUH = 1024
GALAT_SYARAT = (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError, cek_ulang.CekUlangDitolak)
MENIT_PER_SOAL = 1.5  # perkiraan mockup: 20 soal = sekitar 30 menit; dibulatkan ke kelipatan 5
KELIPATAN_MENIT = 5


def _perkiraan_menit(jumlah: int) -> int:
    return max(KELIPATAN_MENIT, int(jumlah * MENIT_PER_SOAL / KELIPATAN_MENIT + 0.5) * KELIPATAN_MENIT)


def _info_ajakan(kon, siswa_id: int) -> dict:
    """Keterangan ajakan: jumlah soal (menurut kelas anak, sama dengan yang dibuat `cek_ulang.mulai`), perkiraan menit,
    dan tanggal cek pertama dari pembanding. Bagian yang tak terbaca dihilangkan, bukan ditebak."""
    info: dict = {}
    try:
        info["jumlah"] = jumlah_soal_untuk_kelas(cek_gratis._kelas_siswa(kon, siswa_id))
        info["menit"] = _perkiraan_menit(info["jumlah"])
    except (sqlite3.Error, ValueError, TypeError, cek_gratis.CekBelumTersedia):
        info.pop("jumlah", None)
    banding = cek_ulang.pembanding(kon, siswa_id)
    if banding is not None:
        try:
            tanggal = les_anak_teks.tanggal_wib(banding["selesai_pada"])
            info["pertama"] = f"{tanggal.day} {format_tanggal.BULAN_PENDEK[tanggal.month - 1]}"
        except (ValueError, TypeError):
            pass
    return info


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


def _meta_ajakan(info: dict) -> str:
    baris = []
    if info.get("jumlah"):
        baris.append(f"<span class=\"cu-chip\">{int(info['jumlah'])} soal · sekitar {int(info['menit'])} menit</span>")
    if info.get("pertama"):
        baris.append(f"<span class=\"cu-chip\">Cek pertama {html.escape(info['pertama'])}</span>")
    return f'<p class="cu-chips">{"".join(baris)}</p>' if baris else ""


def _halaman_status(keadaan: str, info: Optional[dict] = None) -> bytes:
    if keadaan == cek_ulang.SELESAI:
        isi = (f'<header class="la-kartu cu-rayakan">{brand.maskot("merayakan", 96, kelas="cu-maskot")}'
               '<h1 id="judul-tugas">Cek ulang selesai!</h1>'
               '<p>Terima kasih, Jagoan. Hasilnya sudah masuk ke Laporan Perkembangan untuk Ayah/Bunda.</p></header>')
    else:
        lanjut = keadaan == cek_ulang.BERJALAN
        teks = "Lanjutkan cek ulang" if lanjut else "Mulai cek ulang"
        isi = ('<section class="la-kartu cu-ajak" aria-labelledby="judul-tugas"><p class="cu-alis">Gratis · satu kali per paket</p>'
               f'<div class="cu-sapa">{brand.maskot("menyapa", 96, kelas="cu-maskot")}'
               '<h1 id="judul-tugas">Yuk lihat seberapa jauh kamu sudah berkembang!</h1></div>'
               f'{_meta_ajakan(info or {})}'
               '<p class="cu-teks">Soalnya mirip, angkanya baru.</p>'
               f'<form method="post" action="{RUTE_MULAI}">'
               f'<button type="submit" class="la-tombol cu-tombol">{html.escape(teks)}</button></form>'
               '<p class="cu-pesan">Kerjakan sendiri tanpa bantuan, supaya hasilnya jujur.</p>'
               f'<p class="cu-tautan"><a href="{contoh_laporan_perkembangan.JALUR}">'
               f'{html.escape(contoh_laporan_perkembangan.COPY_TAUTAN)}</a></p></section>')
    isi += '<p class="la-aksi cu-aksi"><a class="la-tombol sekunder" href="/murid">Kembali ke beranda</a></p>'
    return tugas_anak_pages.bungkus_halaman("Cek ulang", isi, kembali="/murid", label_kembali="Beranda")


def tangani_get(penangan, kon, akun_id: Optional[str], siswa_id: int, tidak_ada: bytes) -> None:
    """GET /murid/cek-ulang. Menilai cek ulang yang sudah dikumpulkan (di transaksi rute), lalu tampilkan status."""
    isi = None
    if cek_ulang_aturan.aktif():
        try:
            cek_ulang.selesaikan_jika_siap(kon, siswa_id)
            nilai = syarat(kon, akun_id, siswa_id, pesanan_alur.waktu_sekarang())
            if nilai is not None:
                isi = _halaman_status(cek_ulang.status(kon, siswa_id, nilai["order_id"]), _info_ajakan(kon, siswa_id))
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
