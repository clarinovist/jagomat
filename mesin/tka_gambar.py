"""Gambar soal Tryout TKA: SVG statis tepercaya, kunci -> (markup, teks alternatif).

Warna mengikuti `currentColor` (tanpa hex, tanpa style inline); lebar diatur CSS halaman lewat kelas `tka-gambar`.
Tanpa atribut `id`, karena satu gambar bisa tampil berkali-kali di satu halaman.
"""
from __future__ import annotations

from types import MappingProxyType

KELAS_SVG = "tka-gambar"
_DASAR_Y = 160
_TINGGI_SATUAN = 20
_LEBAR_BATANG = 36


def _bingkai(alt: str, isi: str) -> str:
    return ('<svg class="%s" viewBox="0 0 320 190" width="100%%" role="img" xmlns="http://www.w3.org/2000/svg">'
            "<title>%s</title>%s</svg>" % (KELAS_SVG, alt, isi))


def _batang(urutan: int, label: str, nilai: int) -> str:
    x = 56 + urutan * 62
    tinggi = nilai * _TINGGI_SATUAN
    tengah = x + _LEBAR_BATANG // 2
    return ('<rect x="%d" y="%d" width="%d" height="%d" fill="currentColor" fill-opacity="0.35" '
            'stroke="currentColor"/><text x="%d" y="178" text-anchor="middle">%s</text>'
            % (x, _DASAR_Y - tinggi, _LEBAR_BATANG, tinggi, tengah, label))


def _diagram_batang(alt: str, data: tuple) -> tuple:
    """(SVG, alt) diagram batang dengan sumbu 0 sampai 6; `data` = ((label, nilai), ...)."""
    skala = "".join(
        '<text x="30" y="%d" text-anchor="end">%d</text><path d="M36 %dH300" stroke="currentColor" '
        'stroke-opacity="0.2"/>' % (_DASAR_Y - n * _TINGGI_SATUAN + 4, n, _DASAR_Y - n * _TINGGI_SATUAN)
        for n in range(7))
    isi = (
        '<g fill="currentColor" font-size="12">' + skala
        + '<path d="M36 30V%dH300" fill="none" stroke="currentColor" stroke-width="2"/>' % _DASAR_Y
        + "".join(_batang(i, label, nilai) for i, (label, nilai) in enumerate(data))
        + "</g>"
    )
    return _bingkai(alt, isi), alt


GAMBAR = MappingProxyType({
    "contoh_diagram_batang": _diagram_batang(
        "Diagram batang buku dipinjam: Senin 4, Selasa 6, Rabu 3, Kamis 5",
        (("Senin", 4), ("Selasa", 6), ("Rabu", 3), ("Kamis", 5))),
})


def svg(kunci: str) -> str:
    """Markup SVG untuk satu kunci; "" bila soal tidak bergambar. Kunci tak dikenal = KeyError."""
    return GAMBAR[kunci][0] if kunci else ""
