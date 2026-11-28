"""Token tautan orang tua per anak: `<handle>.<mac>`, dengan handle acak dan MAC dari kunci server.

- handle: 16 byte acak (32 hex). Di basis data hanya handle yang disimpan, tidak pernah token mentah.
- mac: HMAC-SHA256 dengan kunci server atas "ortu|<handle>", dipotong 16 byte (128 bit) dan ditulis 32 hex.
  MAC hanya mengikat handle, bukan versi, supaya MAC bisa diperiksa SEBELUM ada akses basis data.
- Kunci server dari env `TAUTAN_ORTU_KUNCI` (hex, minimal 32 byte), dibaca tiap panggilan. Tanpa kunci sah
  modul ini melempar `KunciTidakAda` (gagal tertutup). Tidak ada kunci bawaan dan tidak ada kunci acak per proses,
  karena tautan harus tetap sah setelah server dimulai ulang.
- Token bisa dibentuk ulang dari (kunci, handle) kapan pun, sehingga "Kirim ulang" tidak perlu menyimpan token.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
from typing import Optional, Tuple

ENV_KUNCI = "TAUTAN_ORTU_KUNCI"
MIN_KUNCI_BYTE = 32
PANJANG_HANDLE_BYTE = 16
PANJANG_MAC_BYTE = 16
PANJANG_HEX_HANDLE = 2 * PANJANG_HANDLE_BYTE
PANJANG_HEX_MAC = 2 * PANJANG_MAC_BYTE
PEMISAH = "."
PANJANG_TOKEN = PANJANG_HEX_HANDLE + len(PEMISAH) + PANJANG_HEX_MAC
DOMAIN_MAC = b"ortu|"
_POLA_TOKEN = re.compile(r"[0-9a-f]{%d}\.[0-9a-f]{%d}" % (PANJANG_HEX_HANDLE, PANJANG_HEX_MAC))


class KunciTidakAda(RuntimeError):
    """Kunci server tidak ada atau tidak sah: tautan tidak boleh dibentuk maupun diterima."""


def kunci_server() -> bytes:
    """Kunci HMAC dari env. Melempar `KunciTidakAda` bila kosong, bukan hex, atau kurang dari 32 byte."""
    mentah = os.environ.get(ENV_KUNCI, "").strip()
    try:
        kunci = bytes.fromhex(mentah)
    except ValueError:
        raise KunciTidakAda("kunci tautan orang tua tidak sah") from None
    if len(kunci) < MIN_KUNCI_BYTE:
        raise KunciTidakAda("kunci tautan orang tua tidak sah")
    return kunci


def handle_baru() -> str:
    return secrets.token_hex(PANJANG_HANDLE_BYTE)


def _mac(kunci: bytes, handle: str) -> str:
    pesan = DOMAIN_MAC + handle.encode("ascii")
    return hmac.new(kunci, pesan, hashlib.sha256).digest()[:PANJANG_MAC_BYTE].hex()


def bentuk_token(kunci: bytes, handle: str) -> str:
    return handle + PEMISAH + _mac(kunci, handle)


def pecah_token(token) -> Optional[Tuple[str, str]]:
    """(handle, mac) bila bentuk token tepat; selain itu None. Tidak menyentuh basis data."""
    if type(token) is not str or len(token) != PANJANG_TOKEN:
        return None
    if _POLA_TOKEN.fullmatch(token) is None:
        return None
    handle, mac = token.split(PEMISAH, 1)
    return handle, mac


def mac_sah(kunci: bytes, handle: str, mac: str) -> bool:
    """Bandingkan MAC dengan waktu konstan."""
    return hmac.compare_digest(_mac(kunci, handle), mac)
