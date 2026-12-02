"""Ikon garis menu panel pengelola; SVG inline tanpa aset jaringan."""

_ATRIBUT = ('width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"')

_BENTUK = {
    "ringkasan": '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/>',
    "keluarga": ('<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c0-3.6 2.9-6 6.5-6s6.5 2.4 6.5 6"/>'
                 '<path d="M16 4.7a3.5 3.5 0 010 6.6"/><path d="M18 14.3c2 .7 3.5 2.6 3.5 5.7"/>'),
    "siswa": '<path d="M2 9l10-5 10 5-10 5z"/><path d="M6 11.5V16c0 1.5 2.7 3 6 3s6-1.5 6-3v-4.5"/>',
    "lembaga": '<path d="M3 21h18M5 21V9l7-5 7 5v12"/><path d="M9 21v-6h6v6M9 11h.01M15 11h.01"/>',
    "pendaftaran": '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4h6v3H9z"/><path d="M9 12h6M9 16h4"/>',
    "langganan": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 10h18"/>',
    "jadwal_private": ('<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>'
                       '<path d="M8 14h3v3H8z"/>'),
    "pesanan": '<path d="M6 3h12l2 4v13a1 1 0 01-1 1H5a1 1 0 01-1-1V7z"/><path d="M4 7h16"/><path d="M9 11a3 3 0 006 0"/>',
    "harga": '<path d="M20.6 13.4 12 22l-9-9V4h9z"/><circle cx="8" cy="8" r="1.5"/>',
    "rekening": '<path d="M3 10l9-6 9 6"/><path d="M5 10v8M9.5 10v8M14.5 10v8M19 10v8"/><path d="M3 21h18"/>',
    "cek-topik": '<path d="M9 6h11M9 12h11M9 18h11"/><path d="M4 6h.01M4 12h.01M4 18h.01"/>',
    "kurikulum": '<path d="M4 5.5A2.5 2.5 0 016.5 3H20v18H6.5A2.5 2.5 0 004 23z"/><path d="M4 5.5V21"/><path d="M8 7h8M8 11h8"/>',
    "penempatan": '<circle cx="9" cy="7" r="3"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/><path d="M17 8h4M19 6l2 2-2 2"/>',
    "kelompok_mini": '<circle cx="8" cy="8" r="2.5"/><circle cx="16" cy="8" r="2.5"/><circle cx="12" cy="16" r="2.5"/><path d="M4 21c0-2.2 1.8-4 4-4M20 21c0-2.2-1.8-4-4-4"/>',
    "ketersediaan": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M9 4v16M15 4v16"/>',
    "pesan_wa": '<path d="M21 12a8 8 0 01-8 8H6l-3 2v-7a8 8 0 018-8h2a8 8 0 018 5z"/><path d="M8 11h8M8 15h5"/>',
    "lomba": '<path d="M8 21h8M12 17v4"/><path d="M7 4h10v5a5 5 0 01-10 0z"/><path d="M7 6H4a3 3 0 003 4M17 6h3a3 3 0 01-3 4"/>',
    "templat": '<path d="M6 3h9l4 4v14H6z"/><path d="M15 3v4h4"/><path d="M9 12h6M9 16h6"/>',
    "aturan_les": '<path d="M4 6h16M4 12h16M4 18h16"/><circle cx="9" cy="6" r="2"/><circle cx="15" cy="12" r="2"/><circle cx="8" cy="18" r="2"/>',
    "guru": '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/><path d="M9 4h6"/>',
    "profil_guru": '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"/>',
    "kpi": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/>',
    "riset": '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    "pemakaian": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "operasional": '<rect x="3" y="4" width="18" height="6" rx="2"/><rect x="3" y="14" width="18" height="6" rx="2"/><path d="M7 7h.01M7 17h.01"/>',
    "ai": '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/>',
    "sakelar": '<rect x="2" y="7" width="20" height="10" rx="5"/><circle cx="16" cy="12" r="2.5"/>',
    "riwayat": '<path d="M3 12a9 9 0 109-9 9 9 0 00-7 3.5L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l3 2"/>',
    "laporan": '<path d="M4 20V4"/><path d="M4 20h16"/><path d="M8 16v-4M12 16V8M16 16v-6"/>',
}


def ikon(kode: str) -> str:
    """SVG dekoratif untuk section; kode tak dikenal tidak menampilkan apa pun."""
    bentuk = _BENTUK.get(kode)
    return '<svg %s>%s</svg>' % (_ATRIBUT, bentuk) if bentuk else ""
