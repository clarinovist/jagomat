"""Mode Lomba di halaman akun Guru (`/akun?section=siswa`): status per anak dan tautan ke target dan riwayat.

Baca saja. Guru tidak bisa menyalakan atau mematikan Mode Lomba (keputusan Pemilik 15 Des 2026, Lomba berbayar); aksi POST
`mode_lomba` sudah dihapus. Menyala lewat paket lunas atau akses gratis admin (`lomba_paket_akses`).
"""
from __future__ import annotations

import html

import contest_gate


def bagian_kartu(kon, siswa_id: int, nama: str) -> str:
    """Baris Mode Lomba di kartu anak; kosong bila sakelar induk mati."""
    if not contest_gate.aktif():
        return ""
    aktif = contest_gate.penugasan_aktif(kon, siswa_id)
    status = "Aktif" if aktif else "Belum aktif"
    kelas = "akun-lomba-aktif" if aktif else "akun-lomba-mati"
    tautan = "Atur target &amp; riwayat" if aktif else "Riwayat"
    return (
        f'<div class="akun-lomba-st" aria-label="Mode Lomba {html.escape(nama)}">'
        f'<span class="akun-chip-st {kelas}">Mode Lomba: {status}</span>'
        f'<a class="akun-lomba-atur" href="/anak/{int(siswa_id)}/lomba">{tautan}</a></div>')
