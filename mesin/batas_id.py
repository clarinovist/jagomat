"""Batas id yang muat di SQLite (audit 24 Des 2026, L1).

Angka di luar INTEGER 64-bit membuat `sqlite3` melempar OverflowError (500). Guard id memperlakukannya sebagai id
yang tidak ada.
"""

MAKS_ID = 2 ** 63 - 1


def di_luar_jangkauan(nilai) -> bool:
    """True bila `nilai` int yang tidak muat di INTEGER SQLite."""
    return type(nilai) is int and not -MAKS_ID - 1 <= nilai <= MAKS_ID
