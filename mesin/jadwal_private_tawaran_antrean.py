"""Momen "Tawaran jam" di antrean Pesan WhatsApp admin (F2): teks dan tautan tawaran terbuka yang masih berlaku. Hanya baca.

Sumber pola memakai susun_pesan P9-5 (jadwal_private_tawar). Sumber minta_admin memakai kalimat sederhana di sini (jam dari
kode grid, tanpa nama guru). Sumber yang sudah diputuskan, permintaan yang sudah ditutup, dan order yang sudah berjadwal
tidak tampil. Nomor hanya dari kontak_akun lewat jadwal_private_tawar.penerima (sama dengan antrean lain).
"""
from __future__ import annotations

from typing import List, Optional

import jadwal_private_baca as bc
import jadwal_private_dasar as dsr
import jadwal_private_otomatis as oto
import jadwal_private_pola as jpp
import jadwal_private_pola_aturan as aturan
import jadwal_private_tawar as jtw
import jadwal_private_tawaran as jt
import kelas_status as ks
import wa_antrean
import wa_templat

_MINTA_AWAL = ("Halo Ayah/Bunda {nama}, jadwal les {nama} belum bisa kami kunci karena jam pilihan sedang penuh. "
               "Kami menawarkan %s.")
_MINTA_AKHIR_URL = " Kalau cocok, pilih jam ini lewat halaman orang tua: {url}"
_MINTA_AKHIR_TANPA_URL = " Kalau cocok, balas pesan ini ya."


def momen(kon_belajar, kon_jadwal, kini: str) -> List[dict]:
    """Item antrean lengkap (nama, nomor, teks, tautan) untuk tawaran yang berlaku, terbaru dulu."""
    baris = dsr.dengan_baca(None, lambda kon: _baca(kon, kini), [])
    hasil = [item for item in (_lengkapi(kon_belajar, kon_jadwal, kini, t, pola) for t, pola in baris)
             if item is not None]
    return sorted(hasil, key=lambda x: x["waktu"] or "", reverse=True)


def _baca(kon, kini: str) -> list:
    pasangan = []
    for t in jt.baca_terbuka(kon, kini, oto.JENIS_JAM_PENUH):
        pola = jpp.baca_pola(kon, t["ref_id"]) if t["sumber"] == jt.SUMBER_POLA else None
        pasangan.append((t, pola))
    return pasangan


def _lengkapi(kon_belajar, kon_jadwal, kini: str, t: dict, pola) -> Optional[dict]:
    fakta = bc.fakta_order(kon_jadwal, t["order_id"], kini)
    if not fakta.aktif or fakta.berjadwal:
        return None
    baris = ks.baris_order(kon_jadwal, t["order_id"])
    penerima = jtw.penerima(kon_belajar, kon_jadwal, t["order_id"])
    if baris is None or penerima is None:
        return None
    teks = _teks(t, pola, penerima)
    return {"kunci": "%s:%d" % (wa_antrean.TAWAR_JAM, t["id"]), "momen": wa_antrean.TAWAR_JAM,
            "siswa_id": int(baris["siswa_id"]), "akun": baris["akun_id"], "waktu": t["dibuat"],
            "nama": penerima.nama, "wa": penerima.wa, "url": penerima.url, "teks": teks,
            "tautan_wa": jtw.tautan_wa(penerima, teks)}


def _teks(t: dict, pola, penerima) -> str:
    if t["sumber"] == jt.SUMBER_POLA:
        return jtw.susun_pesan(pola, jtw.Chip(t["slot"], t["tanggal"], ()), penerima)
    hari_a, hari_b, jam = oto.urai_kode(t["slot"])
    return _susun_minta(aturan.teks_pola(hari_a, hari_b, jam), penerima)


def _susun_minta(label: str, penerima) -> str:
    akhir = _MINTA_AKHIR_URL if penerima.url else _MINTA_AKHIR_TANPA_URL
    return wa_templat.isi((_MINTA_AWAL % label) + akhir, {"nama": penerima.nama, "url": penerima.url or ""})
