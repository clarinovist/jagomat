"""Bar tab "Guru & pemakaian": dua halaman admin di rute masing-masing, satu butir menu.

Tab adalah tautan GET biasa (tanpa JS); halaman yang sedang dibuka ditandai ``aria-current``.
Profil guru publik tidak lagi memakai tab ini: halaman itu bagian grup Konten (F10).
"""
from __future__ import annotations

from admin_komponen import e

TAB_AKUN = "akun"
TAB_PEMAKAIAN = "pemakaian"
_TAB = (
    (TAB_AKUN, "Guru", "/admin?section=guru"),
    (TAB_PEMAKAIAN, "Pemakaian", "/admin/pemakaian"),
)


def tab_guru(aktif: str) -> str:
    """Bar tab dengan ``aktif`` ditandai; nilai selain dua kode di atas tidak menandai apa pun."""
    return '<div class="admin-tab-baris" role="group" aria-label="Guru dan pemakaian">%s</div>' % "".join(
        '<a class="admin-tab" href="%s"%s>%s</a>' % (
            href, ' aria-current="page"' if kode == aktif else "", e(nama))
        for kode, nama, href in _TAB
    )
