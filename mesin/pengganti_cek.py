"""Pemeriksaan bersama untuk guru pengganti (P9-3, KP-27): satu sumber untuk jalur tetapkan langsung, tawar, dan terima.

Murni baca. Dihitung ulang server dari data, bukan dari isian: izin masih disetujui, pertemuan benar milik guru yang izin
di tanggal itu, belum ditangani dengan cara lain, dan guru calon aktif, bukan guru yang izin, KOSONG di jam itu, serta
cocok dengan kelas anak-anaknya. Galat baca bukan "lolos": pemanggil menerima pengecualian dan tidak boleh menganggapnya aman.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import List, Mapping, Tuple

import guru_izin
import jadwal_dasar as jd
import kapasitas
import kapasitas_baca as kb
import pengaturan_les as pl

FORMAT_BAKU = "%Y-%m-%dT%H:%M:%S"
# Bawaan saja (dan nilai bila pengaturan tak terbaca). Nilai yang berlaku dibaca lewat jam_ingat() / jam_mendadak().
JAM_MENDADAK = pl.JAM_MENDADAK_BAWAAN  # sesi yang mulai kurang dari ini tidak sempat menunggu jawaban di aplikasi
JAM_INGAT = pl.JAM_JAWAB_BAWAAN  # tawaran belum dijawab selama ini = ingatkan admin menawarkan ke guru lain
MENIT_INGAT = JAM_INGAT * 60


def jam_ingat() -> int:
    """Batas menjawab tawaran pengganti (jam) yang berlaku sekarang; bawaan JAM_INGAT bila tidak terbaca."""
    return pl.nilai("jam_jawab_pengganti")


def menit_ingat() -> int:
    return jam_ingat() * 60


def jam_mendadak() -> int:
    """Batas sesi mendadak (jam) yang berlaku sekarang; bawaan JAM_MENDADAK bila tidak terbaca."""
    return pl.nilai("jam_mendadak_pengganti")


def terdampak(izin_list, sesi: List[dict], tangan: Mapping[int, dict]) -> List[dict]:
    """Pertemuan yang dipegang guru yang izinnya disetujui (termasuk hasil ganti guru), di tanggal izin, plus
    penanganannya (None = belum)."""
    per = {(i.guru_id, i.tanggal): i for i in izin_list}
    hasil = []
    for s in sesi:
        izin = per.get((s["pemegang"], jd.tanggal_wib(s["mulai"]).isoformat()))
        if izin is not None:
            hasil.append({**s, "izin": izin, "status": tangan.get(s["id"])})
    return hasil


def perlu_penanganan(status, izin) -> bool:
    """True bila pertemuan terdampak belum ditangani. Baris bergurukan guru yang izin (pengganti yang dipulihkan
    karena tawaran dibatalkan, atau ganti guru yang membuatnya jadi pemegang) dihitung belum ditangani; jadwal ulang
    dan guru lain dihitung sudah."""
    if status is None:
        return True
    return status["cara"] in guru_izin.CARA_BERGURU and status["guru_id"] == izin.guru_id


def item_terdampak(pertemuan_id, izin_id, *, path_izin=None) -> Tuple[dict, kapasitas.Peta]:
    """(item, peta) untuk pertemuan yang benar terdampak izin `izin_id` (dihitung ulang server), selain itu LookupError."""
    izin = guru_izin.ambil(izin_id, path=path_izin)
    if izin is None or izin.status != guru_izin.PUTUSAN_SETUJU:
        raise LookupError("izin")
    tgl = date.fromisoformat(izin.tanggal)
    peta, _gm, sesi = kb.baca(tgl, tgl + timedelta(days=1))
    for item in terdampak([izin], sesi, {}):
        if item["id"] == pertemuan_id:
            return item, peta
    raise LookupError("pertemuan")


def kelas_item(item: dict) -> tuple:
    import admin_store
    import guru_kelas
    import jadwal_store as js
    with js.buka(admin_store.BAWAAN) as kon:
        return guru_kelas.kelas_pertemuan(kon, item["id"])


def calon(peta: kapasitas.Peta, item: dict, rentang=None, kelas=()) -> frozenset:
    """Guru aktif selain guru yang izin, yang kosong di jam pertemuan itu dan cocok dengan kelas anak-anaknya."""
    import guru_kelas
    rentang = {} if rentang is None else rentang
    return frozenset(g for g in kapasitas.guru_kosong(peta, item["mulai"], item["menit"])
                     if g != item["izin"].guru_id and guru_kelas.cocok(rentang, g, kelas))


def calon_sah(pertemuan_id, izin_id, guru_id, *, path_izin=None) -> dict:
    """Item terdampak bila `guru_id` sah jadi calon pengganti; selain itu LookupError (izin/pertemuan) atau
    JadwalKonflik (guru tidak aktif/tidak kosong/tidak cocok kelas). Tidak memeriksa penanganan."""
    import guru_kelas
    item, peta = item_terdampak(pertemuan_id, izin_id, path_izin=path_izin)
    if guru_id not in kb.guru_aktif() or guru_id not in calon(peta, item, guru_kelas.rentang_semua(), kelas_item(item)):
        raise jd.JadwalKonflik("guru tidak kosong")
    return item


def periksa_menggantikan(pertemuan_id, izin_id, guru_id, *, path_izin=None) -> None:
    """Syarat terima tawaran = calon sah DAN pertemuan belum ditangani dengan cara lain. Gagal = pengecualian."""
    if type(izin_id) is not int:
        raise LookupError("izin")
    item = calon_sah(pertemuan_id, izin_id, guru_id, path_izin=path_izin)
    if not perlu_penanganan(guru_izin.penanganan(path=path_izin).get(pertemuan_id), item["izin"]):
        raise jd.JadwalKonflik("sesi sudah ditangani")


def _waktu(baku: str) -> datetime:
    return datetime.strptime(baku[:19], FORMAT_BAKU)


def menit_sejak(awal_baku: str, kini_baku: str) -> int:
    """Menit dari `awal_baku` sampai `kini_baku` (waktu baku UTC naif); negatif bila awal di masa depan."""
    return int((_waktu(kini_baku) - _waktu(awal_baku)).total_seconds() // 60)


def mendadak(mulai_baku: str, kini_baku: str) -> bool:
    """True bila sesi mulai KURANG dari `jam_mendadak()` jam lagi (termasuk yang sudah lewat). Dihitung server."""
    return menit_sejak(kini_baku, mulai_baku) < jam_mendadak() * 60
