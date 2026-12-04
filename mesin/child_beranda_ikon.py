"""Ikon garis kecil untuk kartu beranda anak (mockup Ruang Anak 30 Nov 2026). Hanya `currentColor`: warna datang dari CSS
bertoken, bukan dari atribut. Hiasan (aria-hidden); maknanya selalu ada di teks kartu."""
from __future__ import annotations

_AWAL = ('<svg width="{u}" height="{u}" viewBox="0 0 24 24" fill="{isi}" stroke="currentColor" stroke-width="{g}" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">')


def _svg(badan: str, ukuran: int = 24, isi: str = "none", garis: int = 2) -> str:
    return _AWAL.format(u=ukuran, isi=isi, g=garis) + badan + "</svg>"


PETA = _svg('<path d="M9 4L3 6v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/>')
BINTANG = _svg('<path d="M12 2.5l2.9 6 6.6.8-4.9 4.5 1.3 6.5L12 17l-5.9 3.3 1.3-6.5L2.5 9.3l6.6-.8z"/>', isi="currentColor")
API = _svg('<path d="M12 2c1 3.5 5 5.5 5 10.5A5 5 0 0 1 7 12.5C7 10 8.5 8.6 9.5 7.5c.2 1.6 1 2.6 2 3 0-3.2-.6-5.6.5-8.5z"/>',
           isi="currentColor", garis=1)
LONCENG = _svg('<path d="M18 8a6 6 0 0 0-12 0c0 7-3 8-3 8h18s-3-1-3-8"/><path d="M10 20a2 2 0 0 0 4 0"/>', ukuran=16)
ORANG = _svg('<circle cx="12" cy="8" r="4"/><path d="M4 20.5c0-4 3.6-6.5 8-6.5s8 2.5 8 6.5"/>')
