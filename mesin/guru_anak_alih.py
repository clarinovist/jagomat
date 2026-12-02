"""P8d: ruang kerja anak lama `/anak/<sid>` untuk GURU dialihkan ke profil v2 `/guru/anak/<sid>` (tab Latihan & Diagnosis).

Dipanggil `teacher_http` SESUDAH guard lama (`guru_akses.boleh_siswa` lewat `_bisa_lihat_siswa`) dan baris siswa ada,
jadi guru lain, pengganti, id cacat, dan anak tak ada tetap 404 identik seperti sebelumnya. Hanya peran guru dengan
Panel Guru v2 dan profil murid hidup; admin dan mode lokal tetap halaman lama. Query `bantuan` (Pendamping inline)
tetap halaman lama. Yang dibawa hanya `pesan` (dipotong) dan `sorot` (angka) karena tab v2 menampilkannya.
"""
from __future__ import annotations

import re
import urllib.parse
from typing import Optional

PERAN_GURU = "guru"
_POLA_JALUR = re.compile(r"/anak/([1-9][0-9]{0,17})")
_POLA_SOROT = re.compile(r"[1-9][0-9]{0,17}")
BATAS_PESAN = 200


def _v2_hidup() -> bool:
    import guru_murid_http
    import guru_panel_http
    return guru_panel_http.v2_aktif() and guru_murid_http.aktif()


def tujuan(principal, jalur: str, jalur_penuh: str) -> Optional[str]:
    """URL profil v2 bila halaman lama harus dialihkan untuk principal ini; selain itu None (halaman lama)."""
    cocok = _POLA_JALUR.fullmatch(jalur)
    if cocok is None or principal is None or getattr(principal, "peran", None) != PERAN_GURU:
        return None
    try:
        pasangan = urllib.parse.parse_qsl(urllib.parse.urlsplit(jalur_penuh or "").query, keep_blank_values=True)
    except ValueError:
        return None
    if any(kunci == "bantuan" for kunci, _ in pasangan) or not _v2_hidup():
        return None
    q = dict(pasangan)
    bawa = [("tab", "diagnosis")]
    if q.get("pesan"):
        bawa.append(("pesan", q["pesan"][:BATAS_PESAN]))
    if _POLA_SOROT.fullmatch(q.get("sorot", "")):
        bawa.append(("sorot", q["sorot"]))
    return "/guru/anak/%d?%s" % (int(cocok.group(1)), urllib.parse.urlencode(bawa))
