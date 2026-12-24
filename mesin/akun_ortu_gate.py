"""Gerbang akun orang tua: sakelar admin `akun_orang_tua_aktif` di Pengaturan les (bawaan mati).

Hanya mengatur pendaftaran baru. Orang tua yang sudah punya akun tetap bisa masuk dan memakai halamannya walau sakelar
dimatikan lagi, supaya tidak ada keluarga yang terkunci. Sakelar disimpan di `pengaturan_les`, bukan `sakelar.db`,
karena daftar nama di sana dikunci CHECK skema sedangkan kunci baru di sini diabaikan image lama.
"""
from __future__ import annotations

import daftar_anak_gate
import pengaturan_les

KUNCI = "akun_orang_tua_aktif"


def pendaftaran_aktif(keadaan) -> bool:
    """True bila `/daftar` membuat akun orang tua: sakelar hidup DAN pendaftaran anak siap (`daftar_anak_gate`)."""
    return keadaan.mode == daftar_anak_gate.ANAK and pengaturan_les.nilai(KUNCI) is True
