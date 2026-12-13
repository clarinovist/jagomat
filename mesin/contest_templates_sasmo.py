"""Katalog template Simulasi SASMO (bank `sasmo_p3`..`sasmo_p6`), dikumpulkan dari modul per topik.

Belum didaftarkan ke `contest_core.REGISTRY`: registrasi bank dan topik per format dipegang lapisan format per bank
(`contest_format_bank`). Setelah kontrak itu ada, `daftarkan_semua()` cukup dipanggil dari satu titik impor.
"""
from __future__ import annotations

from typing import Tuple

import contest_core as C
import contest_sasmo_dasar as D
import contest_templates_sasmo_aritmetika as _aritmetika
import contest_templates_sasmo_aritmetika_b as _aritmetika_b
import contest_templates_sasmo_cerita as _cerita
import contest_templates_sasmo_geometri as _geometri
import contest_templates_sasmo_nonrutin as _nonrutin
import contest_templates_sasmo_statistika as _statistika

MODUL = (_aritmetika, _aritmetika_b, _cerita, _geometri, _nonrutin, _statistika)


def keluarga() -> Tuple[D.Keluarga, ...]:
    return tuple(k for modul in MODUL for k in modul.KELUARGA)


def katalog(kelas: int = 0) -> Tuple[C.Template, ...]:
    """Semua template SASMO (atau satu kelas bila `kelas` diisi), terurut menurut id."""
    semua = [t for k in keluarga() for t in D.template_keluarga(k)]
    if kelas:
        semua = [t for t in semua if t.bank == D.BANK_KELAS[kelas]]
    return tuple(sorted(semua, key=lambda t: t.id))
