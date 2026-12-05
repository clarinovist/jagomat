"""Port pembaca sakelar untuk inti soal.

Inti soal tidak boleh mengimpor `feature_switch` (DB sakelar, di luar inti). Pembaca yang sebenarnya dipasang dari
luar lewat `pasang_pembaca`, saat `feature_switch` dimuat. Bila belum dipasang, nilai env (fallback) dipakai,
sama dengan `feature_switch.aktif` ketika DB belum ada.
"""
from __future__ import annotations

from typing import Callable, Optional

PembacaSakelar = Callable[[str, Callable[[], bool]], bool]

_pembaca: Optional[PembacaSakelar] = None


def pasang_pembaca(pembaca: PembacaSakelar) -> None:
    """Pasang pembaca DB sakelar; dipanggil sekali saat `feature_switch` dimuat."""
    global _pembaca
    _pembaca = pembaca


def aktif(nama: str, dari_env: Callable[[], bool]) -> bool:
    """Status sakelar: lewat pembaca terpasang, atau nilai env bila belum ada pembaca."""
    if _pembaca is None:
        return dari_env()
    return _pembaca(nama, dari_env)
