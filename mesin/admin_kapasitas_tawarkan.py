"""Tombol "Tawarkan ke orang tua" di Cari jam kosong: pesan WhatsApp siap salin, BACA-SAJA lewat GET (S6 follow-up).

Pola yang sama dengan `jadwal_private_tawar` (teks pesan + wa.me, tanpa tulis apa pun): tidak ada tabel, penanda
terkirim, atau antrean. Jam tawaran dihitung ulang server dari hasil Cari jam kosong (isian URL tidak dipercaya). Pesan
tidak memuat nama anak/guru. TIDAK membaca kontak apa pun: tombol WhatsApp berupa `https://wa.me/?text=...` tanpa nomor,
admin memilih penerima sendiri di WhatsApp (keputusan Pemilik: hanya teks siap salin, tanpa simpan).
"""
from __future__ import annotations

import html
from dataclasses import dataclass
from typing import Optional

import jadwal_dasar as jd
import jadwal_private_otomatis as otomatis
import jadwal_private_pola_aturan as pola_aturan
import jadwal_private_tawar as tawar
import wa_antrean

COPY_JUDUL = "Pesan tawaran untuk orang tua"
COPY_TOMBOL = "Tawarkan ke orang tua"
COPY_CATATAN = ("Tidak ada yang disimpan: pesan hanya disiapkan. Orang tua membalas dengan mengajukan pola di "
                "halaman orang tua; guru dipilih sistem.")
COPY_JAM_TIDAK_KOSONG = "Jam itu sudah tidak kosong untuk pilihan ini. Cari ulang."
COPY_BUKA_WA = "Buka WhatsApp"
_PESAN = ("Halo Ayah/Bunda, ada jam les Private matematika yang kosong untuk kelas %d: %s (delapan pertemuan, mulai %s). "
          "Kalau cocok, ajukan jam ini lewat halaman orang tua ya. Terima kasih!")


@dataclass(frozen=True)
class Tawaran:
    jam: str
    teks: str
    tautan_wa: str  # wa.me tanpa nomor


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def susun_pesan(kelas: int, hari_a: int, hari_b: int, jam: str, kini_baku: str) -> str:
    """Teks pesan; tanggal mulai = pertemuan pertama pola menurut aturan yang sama dengan pilihan jam orang tua."""
    pertama = otomatis.rencana(hari_a, hari_b, jam, kini_baku)[0]
    mulai = tawar.tanggal_teks(jd.tanggal_wib(pertama).isoformat())
    return _PESAN % (kelas, pola_aturan.teks_pola(hari_a, hari_b, jam), mulai)


def siapkan(cari, hasil, kini_baku: str) -> Optional[Tawaran]:
    """Tawaran untuk `cari.tawar` bila jam itu memang salah satu jam kosong; selain itu None."""
    if cari.tawar is None or hasil is None or cari.tawar not in {jam for jam, _guru in hasil.ada}:
        return None
    teks = susun_pesan(cari.kelas, cari.hari_a, cari.hari_b, cari.tawar, kini_baku)
    return Tawaran(cari.tawar, teks, wa_antrean.tautan_wa("", teks))


def kartu(cari, tawaran: Optional[Tawaran]) -> str:
    """Kartu pesan: teks siap salin (textarea baca-saja) dan tombol WhatsApp tanpa nomor."""
    if cari.tawar is None:
        return ""
    if tawaran is None:
        return '<p class="admin-meta">%s</p>' % _e(COPY_JAM_TIDAK_KOSONG)
    return ('<section class="admin-kartu" aria-labelledby="h-tawarkan"><h3 id="h-tawarkan">%s</h3>'
            '<p>Jam tawaran: %s WIB.</p><textarea readonly rows="8" cols="60" aria-label="Pesan siap salin">%s</textarea>'
            '<p><a class="admin-tombol" href="%s" target="_blank" rel="noopener noreferrer">%s</a></p>'
            '<p class="admin-meta">%s</p></section>'
            % (_e(COPY_JUDUL), _e(tawaran.jam.replace(":", ".")), _e(tawaran.teks), _e(tawaran.tautan_wa),
               _e(COPY_BUKA_WA), _e(COPY_CATATAN)))
