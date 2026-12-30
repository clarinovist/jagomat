"""Pintu ke rute berlogin di halaman orang tua (4e-2, keputusan Pemilik 3 Des 2026).

Jalur tautan `/ortu/<token>` tidak punya sesi murid, jadi tautan ke rute berlogin (/murid, /pembayaran, /murid/paket)
berakhir di /masuk. Di jalur itu tautan diganti tautan WhatsApp admin bila nomor dukungan diatur, selain itu kalimat.
Jalur akun murid tetap memakai tautan biasa.
"""
from __future__ import annotations

import html
import urllib.parse

COPY_MINTA_BUKA_AKUN = "Minta anak membuka akunnya untuk melihat pilihan ini."
COPY_HUBUNGI_ADMIN = "Hubungi admin"
# Pesan siap kirim untuk tautan WA admin di jalur tautan (temuan uji 16 Des 2026: dulu WA terbuka tanpa teks).
# Hanya label tombol yang diklik; tanpa nama anak (sama dengan pesan pindah/ganti guru di kartu les).
PESAN_HUBUNGI_ADMIN = 'Halo Admin Jagomat, saya orang tua murid Jagomat. Saya ingin dibantu untuk "%s" dari halaman orang tua.'


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def href_wa_admin(nomor_wa: str, teks: str) -> str:
    """URL WA admin dengan pesan siap kirim yang menyebut tombol yang diklik (panah penutup dibuang)."""
    pesan = PESAN_HUBUNGI_ADMIN % str(teks).strip().rstrip("→").strip()
    pemisah = "&" if "?" in nomor_wa else "?"
    return f"{nomor_wa}{pemisah}text={urllib.parse.quote(pesan, safe='')}"


def href_wa_anak(nomor_wa: str, keperluan: str, kode_murid=None, akhir: str = "") -> str:
    """URL WA admin "saya ingin <keperluan>" untuk satu anak: hanya kode murid, tanpa nama; tanpa kode = "anak saya"."""
    anak = f"anak dengan kode murid {kode_murid}" if kode_murid else "anak saya"
    pesan = f"Halo Admin Jagomat, saya ingin {keperluan} untuk {anak}.{akhir}"
    return f"{nomor_wa}?text={urllib.parse.quote(pesan, safe='')}"


def tautan_akun(href: str, teks: str, *, baca_saja: bool = False, nomor_wa: str = "", gaya: str = "") -> str:
    """Tautan ke rute berlogin. Jalur akun: tautan biasa ke `href`. Jalur tautan: tautan WA admin bila `nomor_wa`
    diatur, selain itu kalimat tanpa tautan. `gaya` = nilai atribut class (boleh kosong)."""
    atribut = f' class="{_e(gaya)}"' if gaya else ""
    if not baca_saja:
        return f'<a{atribut} href="{_e(href)}">{_e(teks)}</a>'
    if nomor_wa:
        return (f'<a{atribut} href="{_e(href_wa_admin(nomor_wa, teks))}" target="_blank" '
                f'rel="noopener noreferrer">{_e(COPY_HUBUNGI_ADMIN)}</a>')
    return f'<span class="ortu-kecil-st">{_e(COPY_MINTA_BUKA_AKUN)}</span>'
