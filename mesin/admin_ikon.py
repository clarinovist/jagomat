"""Ikon garis menu panel pengelola; SVG inline tanpa aset jaringan.

Path dan ukuran (18 px, garis 1.8) mengikuti objek IK di mockup admin (8 Des 2026).
"""

_ATRIBUT = ('width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"')

_PATH = {
    "rumah": "M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z",
    "masuk": "M3 13l3-8h12l3 8v6a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1zM3 13h5l1 3h6l1-3h5",
    "harga": "M3 12V4h8l10 10-8 8zM7.5 7.5h.01",
    "tempat": "M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM2 21v-1a7 7 0 0 1 14 0v1M17 11l2 2 4-4",
    "kelompok": "M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM23 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8",
    "kalender": "M4 5h16v16H4zM4 10h16M8 3v4M16 3v4",
    "grid": "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
    "pesan": "M21 12a8 8 0 0 1-11.5 7.2L4 21l1.8-5.5A8 8 0 1 1 21 12z",
    "anak": "M12 8a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM6 22v-6a6 6 0 0 1 12 0v6",
    "guru": "M22 10L12 5 2 10l10 5 10-5zM6 12v5c3 2 9 2 12 0v-5",
    "lembaga": "M4 21V5l8-3 8 3v16M9 21v-5h6v5",
    "buku": "M4 4h6a2 2 0 0 1 2 2v14a2 2 0 0 0-2-2H4zM20 4h-6a2 2 0 0 0-2 2v14a2 2 0 0 1 2-2h6z",
    "target": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8z",
    "piala": "M8 4h8v6a4 4 0 0 1-8 0zM8 6H4v2a4 4 0 0 0 4 4M16 6h4v2a4 4 0 0 1-4 4M12 14v4M8 21h8",
    "templat": "M4 4h16v16H4zM8 9h8M8 13h8M8 17h5",
    "profil": "M3 5h18v14H3zM9 13a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM6 17a3 3 0 0 1 6 0M14 10h4M14 14h4",
    "sakelar": "M7 7h10a5 5 0 0 1 0 10H7A5 5 0 0 1 7 7zM7 14a2 2 0 1 0 0-4 2 2 0 0 0 0 4z",
    "aturan": "M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M16 4v4M10 10v4M18 16v4",
    "riwayat": "M3 12a9 9 0 1 0 3-6.7L3 8M3 3v5h5M12 7v5l3 3",
    "laporan": "M4 4h16v16H4zM8 16v-4M12 16V8M16 16v-6",
}

# Butir menu (id section) -> gambar. Id tanpa butir menu tidak punya ikon.
_BENTUK = {
    "ringkasan": _PATH["rumah"],
    "pesanan": _PATH["masuk"],
    "harga": _PATH["harga"],
    "penempatan": _PATH["tempat"],
    "kelompok_mini": _PATH["kelompok"],
    "jadwal_private": _PATH["kalender"],
    "ketersediaan": _PATH["grid"],
    "pesan_wa": _PATH["pesan"],
    "siswa": _PATH["anak"],
    "guru": _PATH["guru"],
    "lembaga": _PATH["lembaga"],
    "kurikulum": _PATH["buku"],
    "cek-topik": _PATH["target"],
    "lomba": _PATH["piala"],
    "templat": _PATH["templat"],
    "profil_guru": _PATH["profil"],
    "sakelar": _PATH["sakelar"],
    "aturan_les": _PATH["aturan"],
    "riwayat": _PATH["riwayat"],
    "langganan": _PATH["masuk"],
    "laporan": _PATH["laporan"],
}


def ikon(kode: str) -> str:
    """SVG dekoratif untuk butir menu; kode tak dikenal tidak menampilkan apa pun."""
    bentuk = _BENTUK.get(kode)
    return '<svg %s><path d="%s"/></svg>' % (_ATRIBUT, bentuk) if bentuk else ""
