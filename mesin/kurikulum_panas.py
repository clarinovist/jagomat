"""Pemanas cache variasi papan Kurikulum di utas daemon saat server menyala.

Sengaja dipisah dari `serve.py`: `serve.py` termasuk berkas sidik kontrak rilis (`deploy.PROBE_KONTRAK`), jadi
logika di sini (if/try/assign) tidak boleh berada di sana; cukup satu pemanggilan `kurikulum_panas.mulai()`.
Hanya hitung di memori lewat `kurikulum_kelas_hitung.panaskan`: tidak membaca data anak, tidak menulis apa pun.
"""
from __future__ import annotations

import os
import sys
from threading import Thread
from typing import Optional

import kurikulum_kelas_hitung

ENV_PANASKAN = "OSN_PANASKAN_KURIKULUM"


def _jalan() -> None:
    """Badan utas latar: galat hanya dicatat nama tipenya; server tetap jalan (halaman menghitung sendiri)."""
    try:
        kurikulum_kelas_hitung.panaskan()
    except Exception as galat:  # noqa: BLE001 - utas latar tidak boleh menjatuhkan server
        print(f"panaskan kurikulum gagal: {type(galat).__name__}", file=sys.stderr)


def mulai() -> Optional[Thread]:
    """Mulai utas daemon pemanas; OSN_PANASKAN_KURIKULUM=0 mematikan. Tidak menahan serve_forever."""
    if os.environ.get(ENV_PANASKAN, "1") == "0":
        return None
    utas = Thread(target=_jalan, name="panaskan-kurikulum", daemon=True)
    utas.start()
    return utas
