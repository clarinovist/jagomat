"""Sesi terdampak perubahan jadwal tetap guru (F2, K2+K3 Pemilik 30 Nov 2026). Baca saja.

Sesi TERDAMPAK = sesi yang SEKARANG berada di dalam jadwal tetap guru yang berlaku pada tanggalnya, tetapi berada di
luar blok baru. Jadi menambah jam tidak pernah terdampak, guru yang belum punya jadwal tidak pernah terdampak, dan sesi
yang memang sudah di luar jadwal tidak menghalangi. Jendela: tanggal mulai berlaku sampai 8 minggu sesudahnya (K3).
Sumber (K3):
- pertemuan terjadwal (Private dan Mini Class) yang guru EFEKTIFNYA guru ini (`kapasitas_baca.sesi_jendela`: sesi yang
  sudah diambil guru pengganti tidak dihitung, sesi pengganti/ganti guru yang dipegang guru ini dihitung);
- slot Private yang masih ditawarkan atau sedang diajukan orang tua (belum menjadi pertemuan), per pertemuan polanya.
Keluaran tanpa nama anak: nama kelompok Mini, "Private", atau "Slot Private ditawarkan" + hari dan jam WIB.
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import List, Optional, Sequence, Tuple

import admin_store
import guru_jadwal_tetap_aturan as aturan
import guru_jadwal_tetap_dasar as dasar
import guru_jadwal_tetap_selisih as selisih
import jadwal_dasar as jd
import jadwal_private_baca as jpb
import jadwal_store as js
import kapasitas
import kapasitas_baca as kb
import pesanan_alur as alur

JENDELA_MINGGU = 8
_STATUS_SLOT_HIDUP = (jpb.STATUS_SLOT_TERBUKA, jpb.STATUS_SLOT_DIAJUKAN)


def jendela(mulai: date) -> Tuple[str, str]:
    """[awal, akhir) UTC baku: Senin mulai 00.00 WIB sampai 8 minggu sesudahnya."""
    return kapasitas.ke_baku_wib(mulai, 0), kapasitas.ke_baku_wib(mulai + timedelta(weeks=JENDELA_MINGGU), 0)


def _terdampak(lini, blok_baru: tuple, mulai_baku: str, menit: int) -> bool:
    lama = aturan.berlaku_pada(lini, jd.tanggal_wib(mulai_baku))
    if lama is None or aturan.luar_jam(lama, mulai_baku, menit):
        return False
    return aturan.luar_jam(blok_baru, mulai_baku, menit)


def _pertemuan(kon, guru: str, awal: str, akhir: str) -> List[dict]:
    nama = {b[0]: b[1] for b in kon.execute("SELECT id, nama FROM jadwal_kelompok").fetchall()}
    return [{**s, "nama_kelompok": nama.get(s["kelompok_id"])} for s in kb.sesi_dari_kon(kon, awal, akhir)
            if s["guru"] == guru]


def _slot_hidup(kon, guru: str) -> List[Tuple[str, int]]:
    sekarang = alur.waktu_sekarang()
    return [(s.mulai, s.menit) for s in jpb.daftar_slot_admin(kon, sekarang, frozenset(kb.guru_aktif()) | {guru})
            if s.guru_id == guru and s.status in _STATUS_SLOT_HIDUP]


def _label(jenis: str, mulai_baku: str, nama_kelompok: Optional[str] = None) -> str:
    waktu = selisih.hari_jam_wib(mulai_baku)
    if jenis == "mini":
        return f"{nama_kelompok or 'Mini Class'} ({waktu})"
    if jenis == "slot":
        return f"Slot Private ditawarkan ({waktu})"
    return f"Private ({waktu})"


def hitung(lini: Sequence[tuple], blok_baru: tuple, mulai: date, pertemuan: Sequence[dict],
           slot: Sequence[Tuple[str, int]]) -> List[dict]:
    """Murni: daftar sesi terdampak {mulai, label} urut waktu, dari bacaan yang sudah tersedia."""
    awal, akhir = jendela(mulai)
    hasil = []
    for s in pertemuan:
        if awal <= s["mulai"] < akhir and _terdampak(lini, blok_baru, s["mulai"], s["menit"]):
            jenis = "mini" if s.get("kelompok_id") else "private"
            hasil.append({"mulai": s["mulai"], "label": _label(jenis, s["mulai"], s.get("nama_kelompok"))})
    for awal_slot, menit in slot:
        for waktu in jd.delapan_pertemuan(awal_slot):
            if awal <= waktu < akhir and _terdampak(lini, blok_baru, waktu, menit):
                hasil.append({"mulai": waktu, "label": _label("slot", waktu)})
    return sorted(hasil, key=lambda x: (x["mulai"], x["label"]))


def sesi_terdampak(guru: str, blok_baru: tuple, mulai: date) -> List[dict]:
    """Sesi milik guru yang akan berada di luar jadwal baru bila perubahan berlaku sejak `mulai`.

    Galat baca DB dibiarkan naik: pemanggil yang mengunci persetujuan WAJIB menganggap galat = tidak boleh menulis.
    """
    versi = dasar.versi(guru)
    if not versi:
        return []
    lini = aturan.linimasa(versi)
    awal, akhir = jendela(mulai)
    with js.buka(admin_store.BAWAAN) as kon:
        pertemuan = _pertemuan(kon, guru, awal, akhir)
        slot = _slot_hidup(kon, guru)
    return hitung(lini, blok_baru, mulai, pertemuan, slot)


def ringkas(terdampak: Sequence[dict]) -> Tuple[int, Tuple[str, ...]]:
    """(jumlah sesi, label unik menurut urutan pertama muncul) untuk kalimat ringkas di layar admin."""
    unik = tuple(dict.fromkeys(x["label"] for x in terdampak))
    return len(terdampak), unik


def kalimat(terdampak: Sequence[dict], batas_label: int = 4) -> str:
    """"2 sesi terdampak: Kelompok Data (Jumat 16.00), Private (Selasa 15.00). Setujui setelah ... dipindah." atau ""."""
    jumlah, label = ringkas(terdampak)
    if not jumlah:
        return ""
    tampil = list(label[:batas_label]) + (["dan lainnya"] if len(label) > batas_label else [])
    return (f"{jumlah} sesi terdampak: {', '.join(tampil)}. "
            "Setujui setelah sesi itu dipindah ke jam lain atau ke guru lain.")
