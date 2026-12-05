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
from admin_style_payments import gaya_pembayaran
from admin_style_classes import gaya_kelas
from admin_style_people import gaya_orang
from admin_style_content import gaya_konten
from admin_style_system import gaya_sistem

GAYA_ADMIN = (gaya_tema(T) + gaya_komponen(T) + gaya_fitur(T) + gaya_layar(T)
              + gaya_pembayaran(T) + gaya_kelas(T) + gaya_orang(T) + gaya_konten(T) + gaya_sistem(T))
