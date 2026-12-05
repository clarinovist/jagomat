"""Panel privat memakai fondasi Jagomat bersama; tema scoped, tanpa aset eksternal.

CSS dipecah per bagian (tema, komponen, fitur, layar) agar tiap berkas di bawah batas
800 baris. Urutan gabungan = urutan cascade; jangan diubah. `GAYA_ADMIN` tetap satu
ekspresi di sini karena test peran desain/token mengevaluasi ulang assignment ini
dengan `T` ditukar, lalu mencari aturan dan pengecualian lewat (admin_style, GAYA_ADMIN).
"""
import design_tokens as T
from admin_style_components import gaya_komponen
from admin_style_features import gaya_fitur
from admin_style_pages import gaya_layar
from admin_style_theme import gaya_tema

GAYA_ADMIN = gaya_tema(T) + gaya_komponen(T) + gaya_fitur(T) + gaya_layar(T)
