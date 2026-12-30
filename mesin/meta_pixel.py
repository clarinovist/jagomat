"""Meta Pixel untuk pengunjung dari tautan iklan (`?dari=iklan`).

Mati kecuali env `META_PIXEL_ID` berisi 10-20 angka ASCII; mati = respons dan CSP tidak berubah. Tidak ada data pengguna
yang dikirim: `autoConfig` dimatikan sebelum `init`, tanpa advanced matching, tanpa `<noscript>`. Pemanggil yang
memutuskan halaman mana; skrip ini tidak pernah dipasang di formulir pendaftaran, halaman PIN, atau halaman anak.
"""
from __future__ import annotations

import functools
import logging
import os
import re
from typing import Optional

_log = logging.getLogger(__name__)

ENV_ID = "META_PIXEL_ID"
SUMBER_IKLAN = "iklan"
HOST_PEMUAT = "https://connect.facebook.net"
HOST_SUAR = "https://www.facebook.com"
URL_PEMUAT = HOST_PEMUAT + "/en_US/fbevents.js"
KUNCI_SEKALI_DAFTAR = "jagomat_daftar_iklan"
_POLA_ID = re.compile(r"[0-9]{10,20}", re.ASCII)
_PENUTUP_BADAN = b"</body>"
# Pemuat standar Meta: antrean `fbq` lalu memuat fbevents.js secara async.
_PEMUAT = (
    "!function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?"
    "n.callMethod.apply(n,arguments):n.queue.push(arguments)};if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;"
    "n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;s=b.getElementsByTagName(e)[0];"
    "s.parentNode.insertBefore(t,s)}(window,document,'script','" + URL_PEMUAT + "');"
)


@functools.lru_cache(maxsize=1)
def _peringatkan_id_tidak_sah() -> None:
    """Sekali per proses, tanpa nilainya (bisa saja rahasia yang salah tempel)."""
    _log.warning("%s tidak sah; Meta Pixel dimatikan", ENV_ID)


def id_pixel() -> Optional[str]:
    """ID dari env saat dipanggil, atau None bila kosong atau tidak sah. Tidak melempar."""
    nilai = os.environ.get(ENV_ID, "")
    if _POLA_ID.fullmatch(nilai):
        return nilai
    if nilai:
        _peringatkan_id_tidak_sah()
    return None


def aktif() -> bool:
    return id_pixel() is not None


def aktif_untuk(sumber: str) -> bool:
    """`sumber` sudah dinormalisasi (`pantauan_asal`)."""
    return sumber == SUMBER_IKLAN and aktif()


def _perintah(pixel: str, kejadian: str) -> str:
    """`pixel` hanya boleh hasil `id_pixel` (angka saja), jadi aman di dalam kutip JavaScript."""
    return (_PEMUAT + f"fbq('set','autoConfig',false,'{pixel}');"
            f"fbq('init','{pixel}');fbq('track','{kejadian}');")


def skrip_daftar(pixel: str) -> str:
    """CompleteRegistration sekali per tab; penyimpanan yang diblokir tidak menahan kirimannya."""
    penjaga = (f"try{{if(window.sessionStorage.getItem('{KUNCI_SEKALI_DAFTAR}'))return;"
               f"window.sessionStorage.setItem('{KUNCI_SEKALI_DAFTAR}','1')}}catch(e){{}}")
    return "<script>(function(){" + penjaga + _perintah(pixel, "CompleteRegistration") + "})();</script>"


def sisipkan_pageview(isi: bytes) -> bytes:
    """Salinan `isi` dengan skrip PageView sebelum `</body>` terakhir; utuh bila mati atau tanpa penutup."""
    pixel = id_pixel()
    if pixel is None:
        return isi
    posisi = isi.rfind(_PENUTUP_BADAN)
    if posisi < 0:
        _log.warning("halaman tanpa penutup body; Meta Pixel tidak dipasang")
        return isi
    skrip = ("<script>" + _perintah(pixel, "PageView") + "</script>").encode("ascii")
    return isi[:posisi] + skrip + isi[posisi:]


def longgarkan_csp(csp: str, *, koneksi_sendiri: bool = True) -> str:
    """Salinan `csp` yang mengizinkan Meta. `koneksi_sendiri=False` = `connect-src` hanya Meta, tanpa 'self'.

    Arahan yang dicari tidak ada = ValueError, supaya perubahan `web.csp_tautan` terlihat, bukan diam-diam.
    """
    arahan = dict(bagian.strip().partition(" ")[::2] for bagian in csp.split(";") if bagian.strip())
    hilang = [nama for nama in ("script-src", "img-src", "connect-src") if nama not in arahan]
    if hilang:
        raise ValueError("arahan CSP tidak ditemukan: " + ", ".join(hilang))
    baru = {
        **arahan,
        "script-src": arahan["script-src"] + " " + HOST_PEMUAT,
        "img-src": arahan["img-src"] + " " + HOST_SUAR,
        "connect-src": arahan["connect-src"] + " " + HOST_SUAR if koneksi_sendiri else HOST_SUAR,
    }
    return "; ".join(f"{nama} {nilai}" for nama, nilai in baru.items())
