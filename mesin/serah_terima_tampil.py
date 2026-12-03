"""Tampilan Ringkasan Serah Terima Murid di Panel Guru: lima bagian berlabel dan catatan kunci.

Murni render. Semua isi di-escape; bagian kosong ditampilkan sebagai tanda strip.
"""
from __future__ import annotations

import html
from typing import Mapping, Optional

import guru_panel_pages as pp
import serah_terima_format as sf

TANDA_KOSONG = "–"
CATATAN_KUNCI = (
    "Disusun admin dari catatan guru sebelumnya. Catatan internal dan riwayat lengkap guru lain tidak ikut."
)
_IKON_KUNCI = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'aria-hidden="true" focusable="false"><rect x="5" y="11" width="14" height="10" rx="2"/>'
    '<path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>'
)


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


ISI_CATATAN_KUNCI = _IKON_KUNCI + "<span>%s</span>" % _e(CATATAN_KUNCI)


def label_terbit(diterbitkan_pada: Optional[str]) -> str:
    """Teks polos 'Dari admin · <tanggal>'; hanya 'Dari admin' bila tanggal tak ada atau tak terbaca."""
    if not diterbitkan_pada:
        return "Dari admin"
    try:
        return "Dari admin · " + pp.tanggal_pendek(diterbitkan_pada)
    except (TypeError, ValueError):
        return "Dari admin"


def _dd(isi: str) -> str:
    return _e(isi) if isi else TANDA_KOSONG


def dl_bagian(bagian: Mapping[str, str]) -> str:
    """<dl> dengan lima dt/dd berurutan sesuai LABEL; bagian kosong ditulis tanda strip."""
    return "<dl>%s</dl>" % "".join(
        "<dt>%s</dt><dd>%s</dd>" % (_e(label), _dd(bagian.get(kunci, "")))
        for kunci, label in sf.PASANGAN
    )
