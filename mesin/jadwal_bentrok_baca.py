"""Peringatan bentrok Mini dan detail order memakai guru EFEKTIF (follow-up audit P5).

`jadwal_store._id_sesi_bentrok` memakai guru kelompok/penempatan dan berkas itu terikat kontrak rilis, jadi pemanggil
menimpa tanda `bentrok` hasilnya lewat modul ini. Baca saja. Aturannya sama: sesi aktif yang beririsan dengan sesi aktif
lain milik guru yang sama; bersentuhan tepat bukan bentrok; sesi tanpa guru diabaikan.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta
from typing import Iterable, List

import jadwal_dasar as jd
import kapasitas_baca as kb


def id_bentrok(sesi: Iterable[dict]) -> frozenset:
    """Id sesi yang beririsan dengan sesi lain guru yang sama. Sesi: kunci id, mulai (baku), menit, guru."""
    bentrok, aktif, guru_kini = set(), [], None
    for s in sorted((s for s in sesi if s["guru"] is not None), key=lambda s: (s["guru"], s["mulai"])):
        if s["guru"] != guru_kini:
            guru_kini, aktif = s["guru"], []
        mulai = datetime.strptime(s["mulai"], jd.FORMAT_BAKU)
        aktif = [(akhir, sid) for akhir, sid in aktif if akhir > mulai]
        if aktif:
            bentrok.add(s["id"])
            bentrok.update(sid for _akhir, sid in aktif)
        aktif.append((mulai + timedelta(minutes=s["menit"]), s["id"]))
    return frozenset(bentrok)


def tandai_sesi(kon, sesi: List[dict]) -> List[dict]:
    """Salinan `sesi` (detail kelompok atau ringkasan order) dengan `bentrok`: bool menurut guru efektif."""
    bentrok = id_bentrok(kb.sesi_semua(kon))
    return [{**s, "bentrok": s["id"] in bentrok} for s in sesi]


def tandai_kelompok(kon, daftar: List[dict]) -> List[dict]:
    """Salinan daftar kelompok dengan `bentrok`: jumlah pertemuan aktif kelompok itu yang beririsan."""
    semua = kb.sesi_semua(kon)
    bentrok = id_bentrok(semua)
    jumlah = Counter(s["kelompok_id"] for s in semua if s["id"] in bentrok)
    return [{**k, "bentrok": jumlah[k["id"]]} for k in daftar]
