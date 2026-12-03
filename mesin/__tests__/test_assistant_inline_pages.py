"""Fragmen Pendamping inline tetap escaped, scoped, dan form-valid."""

from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
import sys

import pytest
import re

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import assistant_inline
import style_stitch


@dataclass
class Konteks:
    jenis: str = "anak"
    versi: str = "versi-aman"
    kategori: str = "ringkasan_netral"


@dataclass
class Chat:
    id: str
    mode_memori: str = "aktif"
    dibuat: int = 0


@dataclass
class Pesan:
    peran: str
    teks: str


class FormParser(HTMLParser):
    def __init__(self, isi):
        super().__init__()
        self.dalam = 0
        self.maks = 0
        self.form = 0
        self.feed(isi)

    def handle_starttag(self, tag, _attrs):
        if tag == "form":
            self.dalam += 1
            self.form += 1
            self.maks = max(self.maks, self.dalam)

    def handle_endtag(self, tag):
        if tag == "form":
            self.dalam -= 1


def test_gaya_pendamping_inline_tersedia_di_stylesheet_semua_host():
    css = style_stitch.GAYA_STITCH
    composer = re.search(
        r"^\.pendamping-inline \.pendamping-composer \{([^}]*)\}", css, re.M
    ).group(1)
    textarea = re.search(
        r"\.pendamping-inline \.pendamping-composer textarea \{([^}]*)\}", css
    ).group(1)
    preferensi = re.search(
        r"\.pendamping-inline \.pendamping-memori > summary \{([^}]*)\}", css
    ).group(1)
    batas = re.search(
        r"\.pendamping-inline \.pendamping-transkrip, \.pendamping-inline \.pendamping-composer \{([^}]*)\}", css
    ).group(1)
    assert "grid-template-columns: minmax(0, 1fr)" in composer
    assert "gap: 0.5rem" in composer and "min-width: 0" in composer
    assert "width: 100%" in batas and f"max-width: {style_stitch.T.LEBAR_KONTEN}" in batas
    assert "min-height: 3.5rem" in textarea
    assert f"min-height: {style_stitch.T.TARGET_SENTUH}" in preferensi
    assert "display: list-item" in preferensi
    assert ".pendamping-inline .pendamping-composer" not in style_stitch.CSS_SESI


def test_preferensi_host_latihan_mematikan_marker_plus_minus_buatan():
    css = style_stitch.GAYA_STITCH
    selektor = ".profil-editorial-st .atur-latihan-st .pendamping-inline .pendamping-memori > summary"
    blok = re.search(r"^" + re.escape(selektor) + r" \{([^}]*)\}", css, re.M).group(1)
    before = re.search(
        r"^" + re.escape(selektor + "::before") + r" \{([^}]*)\}", css, re.M
    ).group(1)
    assert "display: list-item" in blok
    assert f"min-height: {style_stitch.T.TARGET_SENTUH}" in blok
    assert "content: none" in before


