"""Layar "Paket selesai" anak (Ruang Anak les 1d): kehadiran, tugas, bintang, dan lencana paket yang baru selesai.

`GET /murid/paket-selesai`. Pemanggil (`student_http`) menegakkan gerbang `GURU_TUGAS_AKTIF` + sakelar paket belajar
dan memberi 404 identik bila `halaman` mengembalikan None (tanpa paket aktif, paket belum selesai, akun warisan tanpa
id). Data hanya untuk (akun, anak) sesi murid; id order tidak pernah dirender. Lencana yang pantas dicatat append-only
(`lencana_anak`) di transaksi DB belajar rute ini. Skor hanya dari tugas yang SUDAH dikirim (O1); kunci, malrule, dan
diagnosis tidak dibaca. Tanpa JS.
"""
from __future__ import annotations

import html
from typing import Optional

import brand
import lencana_anak
import lencana_les
import perjalanan_les_kartu as pk
import tugas_anak_baca as tab
import tugas_anak_pages

RUTE = pk.RUTE_PAKET_SELESAI
RUTE_ORANG_TUA = "/murid/orang-tua"
TEKS_CEK_ULANG = "Ikut cek kemampuan ulang"
TEKS_ORANG_TUA = "Tunjukkan ke Ayah/Bunda"


def _angka(nilai: dict) -> str:
    sel = [("Hadir", f'{nilai["hadir"]}/{nilai["jumlah"]}')]
    if nilai["tugas"]:
        sel.append(("Tugas dikirim", f'{nilai["tugas_terkirim"]}/{nilai["tugas"]}'))
    sel.append(("Bintang", str(nilai["bintang"])))
    isi = "".join(f"<li><b>{html.escape(v)}</b>{html.escape(k)}</li>" for k, v in sel)
    return f'<ul class="la-angka" aria-label="Ringkasan paket">{isi}</ul>'


def _lencana(nilai: dict, koleksi: dict) -> str:
    baris = []
    for kode in lencana_anak.KODE_SAH:
        dapat = kode in nilai["lencana"]
        status = "Kamu dapat lencana ini" if dapat else "Belum kali ini"
        kali = koleksi.get(kode, 0)
        total = f' · sudah {kali} kali' if kali > 1 else ""
        baris.append(f'<li class="{"" if dapat else "belum"}"><span class="ikon" aria-hidden="true">'
                     f'{pk.LENCANA_SIMBOL if dapat else "○"}</span><span><b>{html.escape(lencana_les.nama(kode))}</b>'
                     f'<br><span class="la-redup">{html.escape(status)}{total}. '
                     f'{html.escape(lencana_les.SYARAT[kode])}</span></span></li>')
    return (f'<section class="la-panel" aria-labelledby="judul-lencana"><h2 id="judul-lencana">Lencana</h2>'
            f'<p class="la-redup">Lencana tersimpan terus, dikumpulkan dari paket ke paket.</p>'
            f'<ul class="la-lencana-besar">{"".join(baris)}</ul></section>')


def _lencana_materi(nilai: dict) -> str:
    """Lencana materi yang dihitung saat baca (tanpa tabel baru); kosong bila belum ada yang memenuhi 80%."""
    daftar = nilai.get("lencana_materi") or []
    if not daftar:
        return ""
    baris = "".join(
        f'<li><span class="ikon" aria-hidden="true">{pk.LENCANA_SIMBOL}</span><span>'
        f'<b>Jago {html.escape(item["label"])}</b><br><span class="la-redup">'
        f'Semua tugas materi ini benar minimal {lencana_les.MATERI_MIN_PERSEN}% '
        f'({int(item["benar"])}/{int(item["total"])}).</span></span></li>' for item in daftar)
    return ('<section class="la-panel" aria-labelledby="judul-lencana-materi">'
            '<h2 id="judul-lencana-materi">Lencana materi</h2>'
            '<p class="la-redup">Diraih dari tugas yang sudah dikirim di paket ini.</p>'
            f'<ul class="la-lencana-besar">{baris}</ul></section>')


def _aksi(cek_ulang_href: Optional[str], orang_tua: bool) -> str:
    tombol = []
    if cek_ulang_href:
        tombol.append(f'<a class="la-tombol" href="{html.escape(cek_ulang_href)}">{TEKS_CEK_ULANG}</a>')
    if orang_tua:
        tombol.append(f'<a class="la-tombol sekunder" href="{RUTE_ORANG_TUA}">{TEKS_ORANG_TUA}</a>')
    tombol.append('<a class="la-tombol sekunder" href="/murid">Kembali ke beranda</a>')
    return f'<p class="la-aksi">{"".join(tombol)}</p>'


def nilai_paket_selesai(kon_belajar, akun_id: str, siswa_id: int, kini: str) -> Optional[dict]:
    """Nilai paket aktif terbaru bila SUDAH selesai (lencana dicatat), selain itu None. Detektor bersama Fase 2/3."""
    paket = pk.paket_anak(akun_id, siswa_id, kini)
    if paket is None or not lencana_les.paket_selesai(paket["titik"], kini):
        return None
    nilai = pk.nilai_dan_beri(kon_belajar, siswa_id, paket, tab.tugas_anak(kon_belajar, siswa_id), kini)
    topik = list(dict.fromkeys(t["topik"] for t in paket["titik"] if t["topik"]))
    sesi_topik = [[t["ke"], t["topik_id"]] for t in paket["titik"] if t.get("topik_id")]
    return {**nilai, "order_id": paket["order_id"], "topik": topik, "sesi_topik": sesi_topik}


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
    isi = (f'<header class="la-kartu">{brand.maskot("merayakan", 96)}'
           '<p class="la-alis"><span>Paket belajar</span><span class="la-terkirim">Selesai</span></p>'
           '<h1 id="judul-tugas">Paket selesai, Jagoan!</h1>'
           f'<p>Kamu sudah menjalani {int(nilai["jumlah"])} pertemuan bersama gurumu.</p></header>'
           f'<section class="la-panel" aria-label="Hasil paket">{_angka(nilai)}</section>'
           f'{_lencana(nilai, koleksi)}{_lencana_materi(nilai)}{_aksi(cek_ulang_href, orang_tua)}')
    return tugas_anak_pages.bungkus_halaman("Paket selesai", isi, kembali="/murid", label_kembali="Beranda")
