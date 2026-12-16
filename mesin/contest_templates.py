"""Pemuat template Latihan Lomba: satu modul per topik, terdaftar saat diimpor.

`katalog()` = bank Level 1 (bawaan; golden perakitan dan sesi lama memakai ini). `semua_template()` = semua bank,
untuk mengenali jenis soal dari sesi bank mana pun (label, Fokus, contoh orang tua). Pool per bank ada di `contest_bank`.
"""
from __future__ import annotations

import contest_templates_arithmetic  # noqa: F401
import contest_templates_geometry  # noqa: F401
import contest_templates_l2_arithmetic  # noqa: F401
import contest_templates_l2_geometry  # noqa: F401
import contest_templates_l2_measurement  # noqa: F401
import contest_templates_l2_number  # noqa: F401
import contest_templates_measurement  # noqa: F401
import contest_templates_number  # noqa: F401
import contest_templates_osn_aritmatika  # noqa: F401
import contest_templates_osn_aritmatika2  # noqa: F401
import contest_templates_osn_bilangan  # noqa: F401
import contest_templates_osn_bilangan2  # noqa: F401
import contest_templates_osn_bilangan3  # noqa: F401
import contest_templates_osn_geometri  # noqa: F401
import contest_templates_osn_geometri2  # noqa: F401
import contest_templates_osn_kombinatorik  # noqa: F401
import contest_templates_osn_kombinatorik2  # noqa: F401
import contest_templates_osn_kombinatorik3  # noqa: F401
import contest_templates_osn_lain3  # noqa: F401
import contest_templates_osn_lain4  # noqa: F401
import contest_templates_osn_logika4  # noqa: F401
import contest_templates_osn_statistika  # noqa: F401
import contest_templates_osn_statistika2  # noqa: F401
import contest_templates_sasmo  # noqa: F401  (bank kelas sasmo_p3..p6, di balik sakelar OSN_LOMBA_SASMO)
from contest_core import BANK_LEVEL_1, Template, semua


def katalog(bank: str = BANK_LEVEL_1) -> "tuple[Template, ...]":
    """Template satu bank (bawaan Level 1), terurut menurut id."""
    return tuple(t for t in semua() if t.bank == bank)


def semua_template() -> "tuple[Template, ...]":
    """Seluruh template terdaftar dari semua bank, terurut menurut id."""
    return semua()
