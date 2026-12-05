"""Port pembaca sakelar untuk inti soal.

Inti soal tidak boleh mengimpor `feature_switch` (DB sakelar, di luar inti). Pembaca yang sebenarnya dipasang
oleh `feature_switch` saat dimuat. Titik masuk (server, tes, skrip) wajib mengimpor `pasang_inti` agar pembaca
terpasang. Bila belum terpasang, `aktif` menolak dengan galat yang jelas, bukan diam-diam memakai env.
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
    """Status sakelar lewat pembaca terpasang. Tanpa pembaca: galat, supaya nilai tidak diam-diam dari env."""
    if _pembaca is None:
        raise RuntimeError(
            "pembaca sakelar belum dipasang untuk %s; impor pasang_inti di titik masuk" % nama)
    return _pembaca(nama, dari_env)
