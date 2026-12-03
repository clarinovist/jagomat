"""Pintu ke rute berlogin di halaman orang tua (4e-2, keputusan Pemilik 3 Des 2026).

Jalur tautan `/ortu/<token>` tidak punya sesi murid, jadi tautan ke rute berlogin (/murid, /pembayaran, /murid/paket)
berakhir di /masuk. Di jalur itu tautan diganti tautan WhatsApp admin bila nomor dukungan diatur, selain itu kalimat.
Jalur akun murid tetap memakai tautan biasa.
"""
from __future__ import annotations

import html

COPY_MINTA_BUKA_AKUN = "Minta anak membuka akunnya untuk melihat pilihan ini."
COPY_HUBUNGI_ADMIN = "Hubungi admin"


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def tautan_akun(href: str, teks: str, *, baca_saja: bool = False, nomor_wa: str = "", gaya: str = "") -> str:
    """Tautan ke rute berlogin. Jalur akun: tautan biasa ke `href`. Jalur tautan: tautan WA admin bila `nomor_wa`
    diatur, selain itu kalimat tanpa tautan. `gaya` = nilai atribut class (boleh kosong)."""
    atribut = f' class="{_e(gaya)}"' if gaya else ""
    if not baca_saja:
        return f'<a{atribut} href="{_e(href)}">{_e(teks)}</a>'
    if nomor_wa:
        return (f'<a{atribut} href="{_e(nomor_wa)}" target="_blank" '
                f'rel="noopener noreferrer">{_e(COPY_HUBUNGI_ADMIN)}</a>')
    return f'<span class="ortu-kecil-st">{_e(COPY_MINTA_BUKA_AKUN)}</span>'
