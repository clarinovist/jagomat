"""Gerbang akun orang tua: sakelar admin `akun_orang_tua_aktif` di Pengaturan les (bawaan mati).

Hanya mengatur pendaftaran baru. Orang tua yang sudah punya akun tetap bisa masuk dan memakai halamannya walau sakelar
dimatikan lagi, supaya tidak ada keluarga yang terkunci. Sakelar disimpan di `pengaturan_les`, bukan `sakelar.db`,
karena daftar nama di sana dikunci CHECK skema sedangkan kunci baru di sini diabaikan image lama.
"""
from __future__ import annotations

import logging

import daftar_anak_gate
import database
import pengaturan_les

KUNCI = "akun_orang_tua_aktif"
_log = logging.getLogger(__name__)


def pendaftaran_aktif(keadaan) -> bool:
    """True bila `/daftar` membuat akun orang tua: sakelar hidup DAN pendaftaran anak siap (`daftar_anak_gate`)."""
    return keadaan.mode == daftar_anak_gate.ANAK and pengaturan_les.nilai(KUNCI) is True


def dikenal() -> bool:
    """True bila teks publik perlu menyebut akun orang tua: sakelar hidup, atau sudah ada akunnya.

    Akun yang ada tetap dilayani saat sakelar dimatikan, jadi label masuk dan kebijakannya ikut tetap. Hanya mengatur
    teks; tak terbaca = teks lama.
    """
    try:
        if pengaturan_les.nilai(KUNCI) is True:
            return True
        with database.buka() as kon:
            return kon.execute("SELECT EXISTS(SELECT 1 FROM ortu_login)").fetchone()[0] == 1
    except Exception as galat:
        _log.warning("keadaan akun orang tua tidak terbaca, teks lama dipakai: %s", type(galat).__name__)
        return False
