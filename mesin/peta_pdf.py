"""PDF vektor Peta Kemampuan: halaman A4 yang setara dengan laporan web v3, tanpa header atau footer browser.

Dibuat dengan Python stdlib saja (tanpa Chrome atau pustaka PDF). Isi dan urutan teks mengikuti blok web
peta_laporan_ortu_v3.blok_peta_v3 (diuji di test_peta_pdf_setara). pdf_laporan(peta) mengembalikan bytes PDF;
NAMA_BERKAS dipakai untuk header unduhan.
"""
from __future__ import annotations

import peta_v3_aturan as aturan
import peta_pdf_gaya as g
from peta_pdf_alur import halaman_berbaris
from peta_pdf_gambar import TINGGI_HALAMAN
from peta_pdf_halaman1 import baris_halaman1
from peta_pdf_halaman2 import baris_halaman2, catatan_tampil
from peta_pdf_merek import gambar_pdf
from peta_pdf_objek import tulis_pdf

NAMA_BERKAS = "peta-kemampuan.pdf"


BATAS_ISI = TINGGI_HALAMAN - 2 * g.MARGIN


def pdf_laporan(peta: dict) -> bytes:
    """Berkas PDF untuk satu laporan Peta Kemampuan (versi 3 atau 4): biasanya dua halaman; isi yang tidak muat
    (catatan Guru panjang, materi jalur cadangan) mengalir ke halaman berikut, tidak dipotong."""
    isi = peta["isi"]
    daftar = aturan.daftar_materi_berstatus(isi["per_materi"])
    bagian = [baris_halaman1(isi, daftar), baris_halaman2(isi, catatan_tampil(peta), BATAS_ISI)]
    halaman = halaman_berbaris(bagian, BATAS_ISI)
    return tulis_pdf(["\n".join(k.perintah) for k in halaman], gambar_pdf())
