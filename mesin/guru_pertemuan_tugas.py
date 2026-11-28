"""Tugas pertemuan N dari form Setelah sesi (D2a): aturan dan view-model. Hanya anak Private yang tertaut.

Berlaku bila gerbang `GURU_TUGAS_AKTIF` menyala, pertemuan Private, tepat satu anggota, dan anak tertaut ke guru
(invarian T3 dan F lewat `guru_tugas_buat.tertaut`). Mini Class ditunda: tugas per anak belum dibuat dari form ini.
Tugas hanya dibuat saat "Simpan dan kirim"; "Simpan draf" tidak membuat tugas. Tenggat dihitung server dari
pertemuan berikutnya (`guru_tugas_pertemuan`). Galat baca menyembunyikan bagian ini, tidak menggagalkan halaman.
"""
from __future__ import annotations

import logging
from typing import Optional

import guru_tugas_aturan as gta
import guru_tugas_buat as gtb

_log = logging.getLogger(__name__)
KUNCI_TUGAS = "tugas_topik"
KUNCI_AKSI = "aksi"
AKSI_KIRIM = "kirim"
JENIS_KELOMPOK = "kelompok"
TEKS_TOPIK_TIDAK_SAH = "Pilih topik tugas dari daftar yang tersedia."
TEKS_TANPA_TOPIK = "Belum ada topik tugas untuk tingkat anak ini."
TEKS_SUDAH = "Tugas pertemuan {ke} sudah dibuat untuk anak ini."
TEKS_TENGGAT_LEWAT = "Tenggat otomatis sudah lewat, jadi tugas tidak bisa dibuat untuk pertemuan ini."


def _tingkat(siswa_id: int) -> Optional[str]:
    try:
        return gtb.tingkat_anak(siswa_id)
    except gtb.GALAT_BACA_TUGAS as galat:
        raise gtb.GalatBuat(gtb.KODE_BACA) from galat


def konteks(principal, pertemuan: dict, kini: str) -> Optional[dict]:
    """`{siswa_id}` bila bagian tugas berlaku untuk pertemuan ini; None bila tidak (gerbang mati, Mini, atau tak tertaut)."""
    if not gta.guru_tugas_aktif() or pertemuan["jenis"] == JENIS_KELOMPOK or len(pertemuan["anggota"]) != 1:
        return None
    tertaut = gtb.tertaut(principal.id_akun, pertemuan["anggota"][0]["order_id"], kini)
    return None if tertaut is None else {"siswa_id": tertaut["siswa_id"]}


def _tampilan(siswa_id: int, pertemuan: dict, kini: str) -> dict:
    dasar = {"ke": pertemuan["ke"], "sudah": False, "bisa_pilih": False, "opsi_topik": [], "tenggat_utc": None,
             "catatan": ""}
    if gtb.tautan_pertemuan(pertemuan["kunci"], pertemuan["mulai"], siswa_id) is not None:
        return {**dasar, "sudah": True, "catatan": TEKS_SUDAH.format(ke=pertemuan["ke"])}
    opsi = gtb.opsi_topik(_tingkat(siswa_id))
    if not opsi:
        return {**dasar, "catatan": TEKS_TANPA_TOPIK}
    try:
        tenggat_utc = gtb.tenggat_pertemuan_privat(pertemuan["id_awal"], pertemuan["ke"], kini)
    except gtb.GalatBuat as galat:
        if galat.kode != gtb.KODE_TENGGAT:
            raise
        return {**dasar, "opsi_topik": opsi, "catatan": TEKS_TENGGAT_LEWAT}
    return {**dasar, "bisa_pilih": True, "opsi_topik": opsi, "tenggat_utc": tenggat_utc}


def tampilan(principal, pertemuan: dict, kini: str) -> Optional[dict]:
    """View-model bagian tugas, atau None bila tidak ditampilkan (termasuk galat baca: halaman tetap tampil)."""
    ctx = konteks(principal, pertemuan, kini)
    if ctx is None:
        return None
    try:
        return _tampilan(ctx["siswa_id"], pertemuan, kini)
    except gtb.GalatBuat as galat:
        _log.warning("bagian tugas pertemuan tidak tersedia: %s", galat.kode)
        return None


def rencana(data: dict, ctx: Optional[dict], pertemuan: dict, kini: str) -> Optional[dict]:
    """Rencana tugas dari form bila diminta saat kirim dan belum pernah dibuat; None bila tidak ada yang dibuat.

    Dipanggil SEBELUM tulis apa pun. Raises GalatBuat (baca atau tenggat) atau ValueError (topik di luar daftar).
    """
    topik = data.get(KUNCI_TUGAS, "")
    if ctx is None or topik == "" or data.get(KUNCI_AKSI) != AKSI_KIRIM:
        return None
    siswa_id = ctx["siswa_id"]
    if gtb.tautan_pertemuan(pertemuan["kunci"], pertemuan["mulai"], siswa_id) is not None:
        return None
    opsi = gtb.opsi_topik(_tingkat(siswa_id))
    if opsi is None:
        raise gtb.GalatBuat(gtb.KODE_BACA)
    if topik not in {id_topik for id_topik, _label in opsi}:
        raise ValueError(TEKS_TOPIK_TIDAK_SAH)
    tenggat_utc = gtb.tenggat_pertemuan_privat(pertemuan["id_awal"], pertemuan["ke"], kini)
    return {"topik": topik, "siswa_id": siswa_id,
            "pertemuan": {"pertemuan_ref": pertemuan["kunci"], "mulai": pertemuan["mulai"],
                          "pertemuan_ke": pertemuan["ke"], "tenggat": tenggat_utc}}


def buat(principal, hasil: dict, kini: str) -> None:
    """Buat sesi tugas dan tautannya. Galat = GalatBuat; pemanggil memetakan kodenya ke respons."""
    gtb.buat_untuk_pertemuan(principal.id_akun, hasil["siswa_id"], hasil["topik"], hasil["pertemuan"], kini)
