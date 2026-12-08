"""Ikon garis kecil dan baris banner berikon untuk halaman orang tua (mockup Halaman Orang Tua O2/O4/O7/O11/O12).

Ikon hanya hiasan (aria-hidden, stroke currentColor); maknanya selalu ada di teks di sebelahnya. Tanpa warna langsung:
warna ikut kelas CSS di `orang_tua_style`.
"""
from __future__ import annotations

import design_tokens as T

_BENTUK = {
    "jam": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "peringatan": '<path d="M12 3l10 18H2z"/><path d="M12 10v5M12 18h.01"/>',
    "struk": '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6"/>',
    "dokumen": '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 13h6M10 17h4"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5h.01"/>',
    "kalender": '<rect x="3.5" y="5" width="17" height="15" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
}

NADA_SAH = ("koral", "amber", "teal", "netral")

GAYA_UBIN = f"""
.ortu-ubin-ik {{ flex: none; display: grid; place-items: center; width: 40px; height: 40px; border-radius: {T.RADIUS_KARTU};
  background: {T.LATAR_GALAT}; color: {T.TEKS_GALAT}; }}
.ortu-ubin-ik.amber {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; }}
.ortu-ubin-ik.teal {{ background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; }}
.ortu-ubin-ik.netral {{ background: {T.ANAK_NETRAL_LATAR}; color: {T.ANAK_NETRAL_TEKS}; }}
.ortu-banner-baris .ortu-ubin-ik {{ background: {T.LATAR_KARTU}; }}
.ortu-info-ik {{ display: grid; grid-template-columns: 40px 1fr; gap: {T.SP_3}; align-items: start; }}
.ortu-info-ik > div {{ display: grid; gap: {T.SP_2}; min-width: 0; }}
.ortu-info-ik h2, .ortu-info-ik p {{ margin: 0; }}
"""


def ikon(nama: str) -> str:
    """<svg> garis 24px; nama di luar daftar adalah bug pemanggil."""
    if nama not in _BENTUK:
        raise ValueError(f"ikon orang tua tidak dikenal: {nama!r}")
    return ('<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_BENTUK[nama]}</svg>')


def ubin(nama: str, nada: str = "koral") -> str:
    """Ubin ikon persegi membulat (span, sah di dalam <p>)."""
    if nada not in NADA_SAH:
        raise ValueError(f"nada ubin tidak dikenal: {nada!r}")
    return f'<span class="ortu-ubin-ik {nada}">{ikon(nama)}</span>'


def info_berikon(judul_html: str, isi_html: str, ikon_nada: tuple = ("info", "amber")) -> str:
    """Isi kartu info: ubin ikon di kiri, judul + kalimat di kanan (mockup O11/O12). Markup sudah di-escape pemanggil."""
    nama, nada = ikon_nada
    return f'<div class="ortu-info-ik">{ubin(nama, nada)}<div>{judul_html}{isi_html}</div></div>'


def baris_banner(nama_ikon: str, isi: str, nada: str = "koral") -> str:
    """Satu baris banner berikon. `isi` adalah markup tepercaya yang sudah di-escape pemanggil."""
    return f'<span class="ortu-banner-baris {nada}">{ubin(nama_ikon, nada)}<span>{isi}</span></span>'
