"""Ikon garis Panel Guru (SVG inline, currentColor, dekoratif). Bentuk mengikuti mockup Panel Guru 28 Nov."""
from __future__ import annotations

_ISI = {
    "rumah": '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z" stroke-linejoin="round"/>',
    "murid": '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-6 8-6s8 2 8 6" stroke-linecap="round"/>',
    "catat": '<path d="M5 3h10l4 4v14H5z" stroke-linejoin="round"/><path d="M8 12h8M8 16h5" stroke-linecap="round"/>',
    "periksa": ('<path d="M9 11l3 3 8-8" stroke-linecap="round" stroke-linejoin="round"/>'
                '<path d="M20 12v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h9" stroke-linecap="round"/>'),
    "kelompok": ('<circle cx="9" cy="8" r="3"/><path d="M3 20c0-3 3-5 6-5s6 2 6 5" stroke-linecap="round"/>'
                 '<circle cx="17" cy="9" r="2.5"/><path d="M17 14c2.5 0 4 1.5 4 4" stroke-linecap="round"/>'),
    "kalender": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4" stroke-linecap="round"/>',
    "video": '<rect x="3" y="6" width="13" height="12" rx="2"/><path d="M16 10l5-3v10l-5-3" stroke-linejoin="round"/>',
    "tren": '<path d="M3 17l6-6 4 4 8-8" stroke-linecap="round" stroke-linejoin="round"/><path d="M15 7h6v6" stroke-linecap="round" stroke-linejoin="round"/>',
    "cari": '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.35-4.35" stroke-linecap="round"/>',
    "keluar": ('<path d="M15 4h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-3" stroke-linecap="round"/>'
               '<path d="M10 17l-5-5 5-5M5 12h11" stroke-linecap="round" stroke-linejoin="round"/>'),
    "piala": ('<path d="M8 4h8v5a4 4 0 0 1-8 0z" stroke-linejoin="round"/>'
              '<path d="M8 6H5v1a3 3 0 0 0 3 3M16 6h3v1a3 3 0 0 1-3 3M12 13v4M9 21h6M10 17h4" stroke-linecap="round"/>'),
}
# href menu -> ikon; href yang tak dikenal memakai ikon kelompok.
IKON_MENU = {
    "/guru": "rumah", "/guru/murid": "murid", "/guru/jadwal": "catat", "/guru/periksa": "periksa",
    "/guru/kelas": "kelompok", "/guru/jadwal-tetap": "kalender",
    "/guru/jadwal-mengajar": "kalender", "/guru/tugas-penilaian": "periksa", "/guru/honor": "tren",
    "/guru/lomba": "piala",
}
IKON_BAWAAN = "kelompok"


def ikon(nama: str, ukuran: int = 20, kelas: str = "pg-ik") -> str:
    """SVG garis 24x24 untuk `nama`; nama tak dikenal memakai ikon bawaan."""
    isi = _ISI.get(nama, _ISI[IKON_BAWAAN])
    return ('<svg class="%s" width="%d" height="%d" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="2" aria-hidden="true" focusable="false">%s</svg>' % (kelas, ukuran, ukuran, isi))
