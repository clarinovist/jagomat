"""Ringkasan peta kapasitas admin (B3): sorotan jam sore yang hampir penuh dan baris ringkas usulan jadwal tetap.

Murni: tanpa DB dan tanpa jam. Masukan sudah dibaca pemanggil (`admin_kapasitas_http`) sebagai peta pekan
{(hari ISO, menit mulai WIB): kapasitas.Sel}. Hanya sel yang ada di peta (ada guru berjadwal di jam itu) yang dihitung;
sel tanpa guru berjadwal tidak dihitung sebagai "0 guru kosong". Kalimat sorotan hanya ada bila memenuhi ambang;
bila tidak, None dan kotak sorotan disembunyikan.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

import guru_jadwal_tetap_aturan as aturan
import guru_jadwal_tetap_selisih as selisih
import jadwal_dasar as jd
import kapasitas

PetaPekan = Mapping[Tuple[int, int], kapasitas.Sel]
HARI_KERJA = frozenset(range(1, 6))  # Senin sampai Jumat, hari ISO
MAKS_KOSONG_PADAT = 2  # "hampir penuh": guru kosong paling banyak dua
MIN_HARI_PADAT = 3  # ... pada minimal tiga hari kerja
BATAS_PAGI = 11 * 60  # menit WIB: semua jam mulai sebelum 11.00 disebut pagi
BATAS_SORE = 15 * 60  # semua jam mulai 15.00 ke atas disebut sore
PEMISAH_JAM = " dan "
COPY_TANPA_PERUBAHAN_JAM = "Tanpa perubahan jam"


def _padat(peta_pekan: PetaPekan, menit: int) -> List[int]:
    """Jumlah guru kosong tiap hari kerja pada jam mulai `menit` yang padat, urut menurut hari."""
    return [len(isi.kosong) for (hari, mulai), isi in sorted(peta_pekan.items())
            if mulai == menit and hari in HARI_KERJA and len(isi.kosong) <= MAKS_KOSONG_PADAT]


def jam_padat(peta_pekan: PetaPekan) -> List[int]:
    """Menit mulai yang padat (guru kosong <= MAKS_KOSONG_PADAT) di minimal MIN_HARI_PADAT hari kerja, urut."""
    semua = sorted({mulai for (_hari, mulai) in peta_pekan})
    return [menit for menit in semua if len(_padat(peta_pekan, menit)) >= MIN_HARI_PADAT]


def kelompokkan_berurutan(menit: Sequence[int]) -> List[List[int]]:
    """Menit mulai dipecah per rentang yang bersambung (selisih LANGKAH_MENIT). Urut menaik, tanpa duplikat."""
    kelompok: List[List[int]] = []
    for mulai in sorted(set(menit)):
        if kelompok and mulai - kelompok[-1][-1] == aturan.LANGKAH_MENIT:
            kelompok = kelompok[:-1] + [kelompok[-1] + [mulai]]
        else:
            kelompok = kelompok + [[mulai]]
    return kelompok


def _periode(menit: Sequence[int]) -> str:
    if all(mulai >= BATAS_SORE for mulai in menit):
        return "Sore hari kerja"
    if all(mulai < BATAS_PAGI for mulai in menit):
        return "Pagi hari kerja"
    return "Hari kerja"


def _rentang_jam(kelompok: Sequence[int]) -> str:
    awal = aturan.label_menit(kelompok[0])
    if len(kelompok) == 1:
        return awal
    return "%s–%s" % (awal, aturan.label_menit(kelompok[-1]))


def _rentang_angka(nilai: Sequence[int]) -> str:
    lo, hi = min(nilai), max(nilai)
    return str(lo) if lo == hi else "%d–%d" % (lo, hi)


def kalimat_sorotan(peta_pekan: PetaPekan) -> Optional[str]:
    """Kalimat faktual untuk kotak sorotan, atau None bila tidak ada jam yang memenuhi ambang."""
    menit = jam_padat(peta_pekan)
    if not menit:
        return None
    nilai = [kosong for mulai in menit for kosong in _padat(peta_pekan, mulai)]
    jam = PEMISAH_JAM.join(_rentang_jam(kelompok) for kelompok in kelompokkan_berurutan(menit))
    return "%s hampir penuh. Jam %s di beberapa hari tinggal %s guru kosong." % (
        _periode(menit), jam, _rentang_angka(nilai))


def _tanggal_diajukan(dibuat: Optional[str]) -> str:
    """Tanggal pengajuan usulan seperti mockup ("1 Des", WIB); waktu tersimpan UTC baku. Kosong bila tidak ada."""
    if not dibuat:
        return ""
    waktu = datetime.strptime(dibuat, jd.FORMAT_BAKU).replace(tzinfo=timezone.utc).astimezone(jd.WIB)
    return selisih.tanggal_pendek(waktu.date())


def ringkas_ubah(usulan: Mapping) -> Dict[str, object]:
    """Baris ringkas satu usulan jadwal tetap yang menunggu (dari `admin_tetap_pengajuan.data`, baca-saja)."""
    mulai = usulan.get("mulai")
    return {"guru": usulan["guru"], "nama": usulan["nama"],
            "selisih": "; ".join(usulan.get("selisih") or ()) or COPY_TANPA_PERUBAHAN_JAM,
            "mulai": selisih.tanggal_pendek(mulai) if mulai else "",
            "diajukan": _tanggal_diajukan(usulan.get("dibuat")),
            "dampak": usulan.get("dampak")}
