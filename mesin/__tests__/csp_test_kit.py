"""Pembantu test CSP halaman privat: setiap skrip inline harus berhash di script-src.

Hash dihitung dari byte persis di antara <script> dan </script>. Skrip ber-atribut,
handler inline (onclick=, dan sejenisnya) dan URL javascript: sengaja ditolak, karena
CSP berhash diam-diam mematikan semuanya.
"""
from __future__ import annotations

import base64
import hashlib
import re

POLA_SKRIP = re.compile(rb"<script\b([^>]*)>(.*?)</script>", re.S | re.I)
POLA_HANDLER_INLINE = re.compile(rb"\son[a-z]+\s*=", re.I)
POLA_JAVASCRIPT_URL = re.compile(rb"javascript:", re.I)


def arahan_script_src(csp: str) -> str:
    """Arahan script-src dari header CSP, atau string kosong bila tidak ada."""
    for arahan in csp.split(";"):
        if arahan.strip().startswith("script-src"):
            return arahan.strip()
    return ""


def hash_sha256(teks: bytes) -> str:
    """Sumber CSP 'sha256-...' untuk isi skrip inline."""
    return "'sha256-" + base64.b64encode(hashlib.sha256(teks).digest()).decode("ascii") + "'"


def _badan_bytes(isi) -> bytes:
    return isi.encode("utf-8") if isinstance(isi, str) else isi


def assert_skrip_inline_berhash(header: dict, isi) -> None:
    """Tiap <script> inline harus punya hash di script-src; tanpa 'unsafe-inline' atau skrip ber-atribut."""
    csp = header.get("Content-Security-Policy")
    assert csp is not None, "header Content-Security-Policy hilang"
    script_src = arahan_script_src(csp)
    assert script_src, "arahan script-src tidak ada"
    assert "'unsafe-inline'" not in script_src
    for atribut, teks in POLA_SKRIP.findall(_badan_bytes(isi)):
        assert atribut.strip() == b"", "skrip ber-atribut tidak boleh di halaman privat"
        assert hash_sha256(teks) in script_src, "skrip inline tanpa hash di script-src"


def assert_tanpa_handler_inline(isi) -> None:
    """Halaman privat tidak memakai handler inline (onclick=) atau URL javascript:."""
    badan = _badan_bytes(isi)
    assert POLA_HANDLER_INLINE.search(badan) is None, "handler inline (on...=) ditemukan"
    assert POLA_JAVASCRIPT_URL.search(badan) is None, "URL javascript: ditemukan"
