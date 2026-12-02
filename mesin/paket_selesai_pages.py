"""Layar "Paket selesai" anak (Ruang Anak les 1d): kehadiran, tugas, bintang, dan lencana paket yang baru selesai.

`GET /murid/paket-selesai`. Pemanggil (`student_http`) menegakkan gerbang `GURU_TUGAS_AKTIF` + sakelar paket belajar
dan memberi 404 identik bila `halaman` mengembalikan None (tanpa paket aktif, paket belum selesai, akun warisan tanpa
id). Data hanya untuk (akun, anak) sesi murid; id order tidak pernah dirender. Lencana yang pantas dicatat append-only
(`lencana_anak`) di transaksi DB belajar rute ini. Skor hanya dari tugas yang SUDAH dikirim (O1); kunci, malrule, dan
diagnosis tidak dibaca. Tanpa JS.
"""
from __future__ import annotations

import html
import sqlite3
from typing import Optional

import brand
import jadwal_anak_kartu
import lencana_anak
import lencana_les
import les_anak_teks as teks
import perjalanan_les_kartu as pk
import tugas_anak_baca as tab
import tugas_anak_pages
from murid_shell import ikon_murid

RUTE = pk.RUTE_PAKET_SELESAI
RUTE_ORANG_TUA = "/murid/orang-tua"
TEKS_CEK_ULANG = "Ikut cek kemampuan ulang"
TEKS_ORANG_TUA = "Tunjukkan ke Ayah/Bunda"

_IKON_BINTANG = (
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path class="la-bintang-isi" '
    'd="M12 2.5l2.9 6 6.6.8-4.9 4.5 1.3 6.5L12 17l-5.9 3.3 1.3-6.5L2.5 9.3l6.6-.8z" '
    'stroke-width="1"/></svg>'
)
_IKON_MEDALI = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="12" cy="14" r="6"/><path d="M9 9 7 3h10l-2 6"/></svg>'
)
_IKON_GEMBOK = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" '
    'stroke-linecap="round" aria-hidden="true"><rect x="5" y="11" width="14" height="9" rx="2"/>'
    '<path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>'
)


def _nama_anak(kon_belajar, siswa_id: int) -> str:
    try:
        baris = kon_belajar.execute("SELECT nama FROM siswa WHERE id = ?", (siswa_id,)).fetchone()
        return str(baris[0]).strip() if baris and baris[0] else ""
    except sqlite3.Error:
        return ""


def _sapaan_guru_paket(daftar_tugas: list, id_awal: str) -> str:
    tugas_p = lencana_les.tugas_paket(daftar_tugas, id_awal) or daftar_tugas
    guru_akun = next((t.get("guru_akun") for t in tugas_p if t.get("guru_akun")), "")
    if not guru_akun:
        return "gurumu"
    nama_guru = jadwal_anak_kartu.nama_guru(guru_akun)
    return teks.sapaan_guru(nama_guru) if nama_guru else "gurumu"


def _angka(nilai: dict) -> str:
    sel = [
        ("hadir", f'{nilai["hadir"]}/{nilai["jumlah"]}'),
        ("tugas", f'{nilai["tugas_terkirim"]}/{nilai["tugas"]}'),
        ("bintang", str(nilai["bintang"])),
    ]
    isi = "".join(f"<li><b>{html.escape(v)}</b><span>{html.escape(k)}</span></li>" for k, v in sel)
    return f'<ul class="la-angka" aria-label="Ringkasan paket">{isi}</ul>'


def _lencana(nilai: dict, koleksi: dict, nama_anak: str = "") -> str:
    baris = []
    for kode in lencana_anak.KODE_SAH:
        dapat = kode in nilai["lencana"]
        status = "Kamu dapat lencana ini" if dapat else "Belum kali ini"
        kali = koleksi.get(kode, 0)
        total = f' · sudah {kali} kali' if kali > 1 else ""
        ikon = (_IKON_BINTANG if kode == lencana_anak.RAJIN else ikon_murid("jam")) if dapat else _IKON_GEMBOK
        kelas = "" if dapat else ' class="belum"'
        baris.append(
            f'<li{kelas}><span class="la-lencana-ikon" aria-hidden="true">{ikon}</span>'
            f'<span>{html.escape(lencana_les.nama(kode))}</span>'
            f'<small class="la-lencana-ket">{html.escape(status)}{html.escape(total)}</small></li>'
        )
    judul = f"Lencana {html.escape(nama_anak)}" if nama_anak else "Lencana"
    return (f'<section aria-labelledby="judul-lencana">'
            f'<h2 id="judul-lencana" class="la-sub-label">{judul}</h2>'
            f'<ul class="la-lencana-grid">{"".join(baris)}</ul></section>')


def _lencana_materi(nilai: dict) -> str:
    """Lencana materi yang dihitung saat baca (tanpa tabel baru); kosong bila belum ada yang memenuhi 80%."""
    daftar = nilai.get("lencana_materi") or []
    if not daftar:
        return ""
    baris = "".join(
        f'<li><span class="la-lencana-ikon" aria-hidden="true">{_IKON_MEDALI}</span>'
        f'<span>Jago {html.escape(item["label"])}</span>'
        f'<small class="la-lencana-ket">{int(item["benar"])}/{int(item["total"])}</small></li>'
        for item in daftar)
    return ('<section aria-labelledby="judul-lencana-materi">'
            '<h2 id="judul-lencana-materi" class="la-sub-label">Lencana materi</h2>'
            f'<ul class="la-lencana-grid">{baris}</ul></section>')


def _aksi(cek_ulang_href: Optional[str], orang_tua: bool) -> str:
    tombol = []
    if cek_ulang_href:
        tombol.append(f'<a class="la-btn koral" href="{html.escape(cek_ulang_href)}">{TEKS_CEK_ULANG}</a>')
    if orang_tua:
        tombol.append(f'<a class="la-btn garis" href="{RUTE_ORANG_TUA}">{TEKS_ORANG_TUA}</a>')
    tombol.append('<p class="la-catatan-tengah"><a class="la-tautan-redup" href="/murid">Kembali ke beranda</a></p>')
    return f'<div class="la-aksi-kirim">{"".join(tombol)}</div>'


def nilai_paket_selesai(kon_belajar, akun_id: str, siswa_id: int, kini: str) -> Optional[dict]:
    """Nilai paket aktif terbaru bila SUDAH selesai (lencana dicatat), selain itu None. Detektor bersama Fase 2/3."""
    paket = pk.paket_anak(akun_id, siswa_id, kini)
    if paket is None or not lencana_les.paket_selesai(paket["titik"], kini):
        return None
    daftar_tugas = tab.tugas_anak(kon_belajar, siswa_id)
    nilai = pk.nilai_dan_beri(kon_belajar, siswa_id, paket, daftar_tugas, kini)
    topik = list(dict.fromkeys(t["topik"] for t in paket["titik"] if t["topik"]))
    sesi_topik = [[t["ke"], t["topik_id"]] for t in paket["titik"] if t.get("topik_id")]
    return {**nilai, "order_id": paket["order_id"], "topik": topik, "sesi_topik": sesi_topik,
            "guru_sapaan": _sapaan_guru_paket(daftar_tugas, paket["id_awal"])}


def ringkas_paket(nilai: dict) -> dict:
    """Snapshot ringkasan paket untuk cek ulang (tanpa id anak/order): hadir, tugas, bintang, lencana, topik jurnal, dan
    `sesi_topik` ([nomor pertemuan, id topik jurnal]) untuk "Dilatih di sesi N–M" Laporan Perkembangan."""
    return {k: nilai[k] for k in ("hadir", "jumlah", "tugas", "tugas_terkirim", "bintang", "lencana", "topik",
                                  "sesi_topik")}


def halaman(kon_belajar, akun_id: str, siswa_id: int, kini: str, *, cek_ulang_href: Optional[str] = None,
            orang_tua: bool = False) -> Optional[bytes]:
    """Layar Paket selesai, atau None (pemanggil memberi 404 identik)."""
    nilai = nilai_paket_selesai(kon_belajar, akun_id, siswa_id, kini)
    if nilai is None:
        return None
    koleksi = lencana_les.koleksi(kon_belajar, siswa_id)
    nama = _nama_anak(kon_belajar, siswa_id)
    paket_ke = nilai.get("paket_ke")
    ket_paket = f"Paket {int(paket_ke)} selesai" if paket_ke else "Paket selesai"
    topbar_kanan = (
        f'<span class="la-topbar-anak"><b>{html.escape(nama)}</b><span>{html.escape(ket_paket)}</span></span>'
        if nama else f'<span class="la-topbar-anak"><b>{html.escape(ket_paket)}</b></span>'
    )
    sapaan = nilai.get("guru_sapaan") or "gurumu"
    kalimat = f'{int(nilai["jumlah"])} pertemuan bersama {html.escape(sapaan)} selesai.'
    if lencana_anak.RAJIN in nilai["lencana"]:
        kalimat += ' Kamu dapat lencana <b>Jagoan Rajin</b>.'
    isi = (f'<header class="la-rayakan"><span class="la-konfeti" aria-hidden="true"></span>'
           f'<div class="la-medali-besar">{brand.maskot("merayakan", 96, kelas="la-medali-maskot")}</div>'
           '<h1 id="judul-tugas">Kamu berhasil!</h1>'
           f'<p>{kalimat}</p></header>'
           f'<section aria-label="Hasil paket">{_angka(nilai)}</section>'
           f'{_lencana(nilai, koleksi, nama)}{_lencana_materi(nilai)}{_aksi(cek_ulang_href, orang_tua)}')
    return tugas_anak_pages.bungkus_halaman("Paket selesai", isi, kembali="/murid", label_kembali="Beranda",
                                            topbar_kanan=topbar_kanan)
