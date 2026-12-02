"""Halaman ringkasan materi pertemuan terlewat untuk anak: `GET /murid/les/pertemuan/<ke>`.

Hanya menampilkan tanggal, status ("Kamu izin"/"Kamu tidak ikut"), nama topik, sampai tiga nama materi dari
katalog (`materi_topik`, bukan catatan guru; tidak ada = topik saja, tidak dikarang), sapaan guru dan hari les
berikutnya, tombol "Kerjakan tugas pertemuan N" bila tugas pertemuan itu milik anak dan belum dikirim, serta tombol
kembali ke beranda. Catatan guru, jurnal lain, kehadiran anak lain, kunci, jawaban, dan data orang tua tidak pernah
dirender.
"""
from __future__ import annotations

import html
import logging
import re
import sqlite3
from typing import Optional

import admin_store
import admin_store_core
import brand
import cek_materi
import guru_tugas_aturan
import jadwal_anak_kartu
import jadwal_anak_baca
import jadwal_store
import les_anak_style_r6
import les_anak_teks as teks
import materi_topik
import paket_belajar_gate
import perjalanan_les_kartu as pk
import pesanan_alur
import tugas_anak_baca as tab
import tugas_anak_pages

_log = logging.getLogger(__name__)
POLA_RUTE = re.compile(r"/murid/les/pertemuan/([1-8])")
POLA_TINGKAT = re.compile(r"P([1-6])")
MAKS_POIN_MATERI = 3
LABEL_STATUS = {pk.IZIN: "Kamu izin", pk.TIDAK_HADIR: "Kamu tidak ikut"}


def siapkan(kon_belajar, siswa_id: int) -> tuple:
    """(tugas anak ini, kelas anak) untuk halaman materi; keduanya opsional: galat baca = kosong, halaman tetap utuh.

    Tugas HANYA dari `tugas_anak_baca.tugas_anak` (milik `siswa_id` sesi murid), jadi tombol tugas tidak pernah
    menunjuk tugas anak lain.
    """
    try:
        daftar = tab.tugas_anak(kon_belajar, siswa_id)
    except pk.GALAT_BACA as galat:
        _log.warning("tugas untuk halaman materi pertemuan dilewati: %s", type(galat).__name__)
        daftar = []
    try:
        baris = kon_belajar.execute("SELECT tingkat FROM siswa WHERE id = ?", (siswa_id,)).fetchone()
    except sqlite3.Error:
        baris = None
    cocok = POLA_TINGKAT.fullmatch(str(baris[0])) if baris else None
    return daftar, (int(cocok.group(1)) if cocok else None)


def _poin_materi(titik: dict, kelas: Optional[int]) -> list:
    """Nama materi katalog untuk topik jurnal pertemuan (maks 3, urutan baku); [] bila petanya tidak ada."""
    kunci = materi_topik.materi_untuk_topik(titik.get("topik_id"), kelas)
    urut = [k for k in cek_materi.URUTAN_MATERI_SEMUA if k in kunci]
    return [cek_materi.NAMA_MATERI[k] for k in urut][:MAKS_POIN_MATERI]


def _hari_les_berikutnya(titik_paket: list, ke: int) -> str:
    """Nama hari pertemuan berikutnya yang belum mulai ('Kamis'), atau '' bila tidak ada."""
    berikut = next((t for t in titik_paket if int(t["ke"]) > ke and not t.get("sudah_mulai")), None)
    return "" if berikut is None else teks.hari_tanggal_wib(berikut["mulai"]).split(",")[0]


def _tombol_tugas(ke: int, tugas: Optional[dict]) -> str:
    """Tombol kerjakan hanya untuk tugas pertemuan ini milik anak yang belum dikirim; selain itu kosong."""
    if not tugas or tugas.get("selesai"):
        return ""
    return f'<a class="la-btn teal" href="/murid/kerjakan/{int(tugas["sesi_id"])}">Kerjakan tugas pertemuan {int(ke)}</a>'


def _sapaan_guru_paket(akun_id: str, siswa_id: int, kini: str) -> str:
    """Sapaan 'Kak <nama>' dari penempatan aktif anak, atau 'gurumu' bila nama guru tidak tersedia."""
    try:
        with jadwal_store.buka(admin_store.BAWAAN) as kon:
            penempatan = jadwal_anak_baca.penempatan_terbaru(kon, akun_id, siswa_id, kini)
    except (admin_store_core.StoreBelumSiap, sqlite3.Error, ValueError, OSError):
        return "gurumu"
    if not penempatan or not penempatan.get("guru_id"):
        return "gurumu"
    nama = jadwal_anak_kartu.nama_guru(penempatan["guru_id"])
    return teks.sapaan_guru(nama) if nama else "gurumu"


def halaman(akun_id: Optional[str], siswa_id: int, ke: int, kini: Optional[str] = None, *,
            daftar_tugas: Optional[list] = None, kelas: Optional[int] = None) -> Optional[bytes]:
    """Render halaman ringkasan materi pertemuan ke-N, atau None (pemanggil memberi 404 identik).

    `daftar_tugas` = `tugas_anak_baca.tugas_anak` anak ini dan `kelas` = kelas anak (dari `siapkan`); kosong = tanpa
    tombol tugas / tanpa daftar materi."""
    if (akun_id is None or not guru_tugas_aturan.guru_tugas_aktif()
            or not paket_belajar_gate.aktif() or not 1 <= ke <= 8):
        return None
    waktu = pesanan_alur.waktu_sekarang() if kini is None else kini
    try:
        paket = pk.paket_anak(akun_id, siswa_id, waktu)
    except pk.GALAT_BACA as galat:
        _log.warning("ringkasan materi pertemuan dilewati: %s", type(galat).__name__)
        return None
    if not paket or not paket.get("titik"):
        return None
    titik = next((t for t in paket["titik"] if int(t["ke"]) == ke), None)
    if titik is None or not titik.get("sudah_mulai") or not titik.get("topik"):
        return None
    if titik.get("hadir") not in (pk.TIDAK_HADIR, pk.IZIN):  # hanya pertemuan terlewat (review keamanan #2)
        return None
    tanggal = teks.hari_tanggal_wib(titik["mulai"])
    sapaan = _sapaan_guru_paket(akun_id, siswa_id, waktu)
    poin = _poin_materi(titik, kelas)
    daftar_poin = ("<ul class=\"la-materi-poin\">" + "".join(f"<li>{html.escape(p)}</li>" for p in poin) + "</ul>"
                   if poin else "")
    hari = _hari_les_berikutnya(paket["titik"], ke)
    kapan = f"di les {html.escape(hari)}" if hari else "di les berikutnya"
    tugas = tab.ringkas_per_pertemuan(daftar_tugas or [], paket["id_awal"]).get(ke)
    topbar_kanan = f'<span class="la-topbar-anak"><b>Pertemuan {ke}</b><span>{html.escape(tanggal)}</span></span>'
    isi = (f'<style>{les_anak_style_r6.GAYA}</style>'
           f'<header class="la-sapa">{brand.maskot("menyapa", 96, kelas="la-sapa-maskot")}'
           f'<div><h1 id="judul-tugas">Materi pertemuan {ke}</h1>'
           f'<p class="la-sapa-meta"><b>{html.escape(LABEL_STATUS[titik["hadir"]])}</b> · {html.escape(tanggal)}</p>'
           '</div></header>'
           '<section class="la-materi-kartu" aria-label="Ringkasan materi">'
           '<span class="la-materi-alis">Yang dipelajari</span>'
           f'<h2 class="la-materi-topik">{html.escape(titik["topik"])}</h2>{daftar_poin}'
           '</section>'
           f'<div class="la-info"><p>Masih bingung? Tanyakan ke {html.escape(sapaan)} {kapan}, ya.</p></div>'
           f'{_tombol_tugas(ke, tugas)}'
           f'<a class="la-btn {"garis" if tugas and not tugas.get("selesai") else "teal"}" href="/murid">'
           'Kembali ke beranda</a>')
    return tugas_anak_pages.bungkus_halaman(
        f"Materi pertemuan {ke}", isi, kembali="/murid", label_kembali="Beranda", topbar_kanan=topbar_kanan)
