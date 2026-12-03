"""Kontrak panel samping Pendamping pada permukaan orang tua."""
from pathlib import Path
import re
import sys
from dataclasses import replace
from html.parser import HTMLParser
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import assistant_browser
import assistant_inline
import style_stitch
import teacher_pages


def test_css_panel_memotong_header_pada_radius_dan_mobile_penuh():
    css = style_stitch.GAYA_STITCH
    assert '.pendamping-panel-kanan' in css
    assert f'border-radius: {style_stitch.T.RADIUS_KARTU_BESAR}' in css
    assert 'overflow: clip' in css
    assert 'grid-template-columns: minmax(0, 1fr) 400px' not in css
    assert 'max-height: 85dvh' in css
    assert '@media (max-width: 59.9375rem)' in css
    assert 'position: fixed' in css


class StrukturPanel(HTMLParser):
    """Baca hubungan DOM tanpa memperbaiki markup bersarang seperti browser."""

    def __init__(self, markup):
        super().__init__()
        self.tumpukan = []
        self.elemen = []
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        atribut = dict(attrs)
        self.elemen.append((tag, atribut, tuple(self.tumpukan)))
        if tag not in {'input', 'img', 'br', 'hr', 'meta', 'link', 'path'}:
            self.tumpukan.append((tag, atribut))

    def handle_endtag(self, tag):
        for i in range(len(self.tumpukan) - 1, -1, -1):
            if self.tumpukan[i][0] == tag:
                del self.tumpukan[i:]
                break


def test_pemicu_tersembunyi_saat_panel_terbuka_tidak_ditampilkan_override_profil():
    css = style_stitch.GAYA_STITCH
    selector = '.pendamping-editorial-st:has(> .pendamping-panel-kanan:not([hidden])) .pendamping-buka-inline'
    assert selector + ' { display: none !important; }' in css


def test_pemicu_tidak_tertutup_stacking_topbar_dan_hp_di_atas_keduanya():
    css = style_stitch.GAYA_STITCH
    topbar = re.search(r'^\.st-topbar \{([^}]*)\}', css, re.M).group(1)
    pemicu = re.search(r'^\.pendamping-editorial-st \.pendamping-pemicu \{([^}]*)\}', css, re.M).group(1)
    mobile = css.split('@media (max-width: 59.9375rem)', 1)[1]
    panel = re.search(r'\.pendamping-panel-kanan \{([^}]*)\}', mobile).group(1)
    lapis = lambda aturan: int(re.search(r'z-index:\s*(\d+)', aturan).group(1))
    assert lapis(topbar) < lapis(pemicu) < lapis(panel)
    # 22 Nov 2026: pemicu = pil "Tanya" mengambang kanan bawah di semua halaman guru.
    assert 'position: fixed' in pemicu and 'position: absolute' not in pemicu


def test_enhancement_panel_diizinkan_tanpa_storage_atau_streaming():
    skrip = assistant_browser.SKRIP_CHAT
    assert "var aksiPanel" in skrip
    assert "X-Pendamping-Panel" in skrip
    assert "form.submit()" not in skrip
    assert "panel.replaceWith(baru)" in skrip
    assert "localStorage" not in skrip
    assert "sessionStorage" not in skrip
    assert "EventSource" not in skrip
    assert "WebSocket" not in skrip
    assert re.fullmatch(r"[A-Za-z0-9+/=]+", assistant_browser.HASH_CSP)
