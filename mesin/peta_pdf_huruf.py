"""Metrik huruf PDF Peta Kemampuan: lebar glif font merek tersemat (WinAnsi) dan teks aman untuk operator Tj.

Lebar dibaca dari berkas TTF Be Vietnam Pro (`peta_pdf_ttf`), font badan laporan web; tebal = bobot 700. Teks diukur
sebagai cp1252 persis seperti yang ditulis `aman`: karakter di luar cp1252 menjadi tanda tanya di keduanya.
"""
from __future__ import annotations

import peta_pdf_ttf as ttf


def lebar_teks(teks, ukuran: float, tebal: bool = False) -> float:
    """Lebar teks dalam titik, dari lebar glif font tersemat untuk teks yang sudah dijadikan cp1252."""
    kode = str(teks).replace("\r", " ").replace("\n", " ").encode("cp1252", "replace")
    return sum(ttf.lebar_kode(k, bool(tebal)) for k in kode) * ukuran / 1000.0


def aman(teks) -> str:
    """Teks untuk operator Tj (cp1252): baris baru jadi spasi, luar cp1252 jadi '?', kurung dan garis miring di-escape."""
    bersih = str(teks).replace("\r", " ").replace("\n", " ").encode("cp1252", "replace").decode("cp1252")
    return bersih.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
