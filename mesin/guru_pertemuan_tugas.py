"""Tugas pertemuan N dari form Setelah sesi (D2a, O4): aturan dan view-model untuk Private dan Mini Class.

Berlaku bila gerbang `GURU_TUGAS_AKTIF` menyala dan anak tertaut ke guru (invarian T3 dan F lewat
`guru_tugas_buat.tertaut`). Private: tepat satu anggota. Mini Class (keputusan Pemilik O4, 29 Nov 2026): guru memilih
SATU topik, lalu setiap anggota yang tertaut mendapat sesi tugasnya sendiri (status per anak); anggota yang tidak
tertaut dilewati. Topik yang ditawarkan = topik yang cocok untuk tingkat SEMUA anggota yang belum punya tugas.

Tugas hanya dibuat saat "Simpan dan kirim"; "Simpan draf" tidak membuat tugas. Tenggat dihitung server dari pertemuan
berikutnya (`guru_tugas_pertemuan`). Galat baca menyembunyikan bagian ini, tidak menggagalkan halaman.

Mini tidak atomik lintas DB: batas tugas aktif diperiksa untuk semua anggota SEBELUM tulis pertama, lalu tugas dibuat
per anak dengan tautan (pertemuan, anak) sebagai kunci idempoten. Bila satu anak gagal di tengah, anak yang sudah
dibuat tetap punya tugasnya, dan kirim ulang form hanya membuat untuk anak yang belum.
"""
from __future__ import annotations

import logging
from typing import List, Optional, Tuple

import guru_tugas_aturan as gta
import guru_tugas_buat as gtb
import guru_tugas_dasar as dasar

_log = logging.getLogger(__name__)
KUNCI_TUGAS = "tugas_topik"
KUNCI_AKSI = "aksi"
AKSI_KIRIM = "kirim"
JENIS_KELOMPOK = "kelompok"
TEKS_TOPIK_TIDAK_SAH = "Pilih topik tugas dari daftar yang tersedia."
TEKS_TANPA_TOPIK = "Belum ada topik tugas untuk tingkat anak ini."
TEKS_TANPA_TOPIK_KELOMPOK = "Belum ada topik tugas yang cocok untuk tingkat semua anak di kelompok ini."
TEKS_SUDAH = "Tugas pertemuan {ke} sudah dibuat untuk anak ini."
TEKS_SUDAH_KELOMPOK = "Tugas pertemuan {ke} sudah dibuat untuk semua anak di kelompok ini."
TEKS_TENGGAT_LEWAT = "Tenggat otomatis sudah lewat, jadi tugas tidak bisa dibuat untuk pertemuan ini."


def _tingkat(siswa_id: int) -> Optional[str]:
    try:
        return gtb.tingkat_anak(siswa_id)
    except gtb.GALAT_BACA_TUGAS as galat:
        raise gtb.GalatBuat(gtb.KODE_BACA) from galat


def _kelompok(pertemuan: dict) -> bool:
    return pertemuan["jenis"] == JENIS_KELOMPOK


def _siswa_tertaut(principal, pertemuan: dict, kini: str) -> Tuple[int, ...]:
    hasil = []
    for anggota in pertemuan["anggota"]:
        tertaut = gtb.tertaut(principal.id_akun, anggota["order_id"], kini)
        if tertaut is not None and tertaut["siswa_id"] not in hasil:
            hasil.append(tertaut["siswa_id"])
    return tuple(hasil)


def konteks(principal, pertemuan: dict, kini: str) -> Optional[dict]:
    """`{siswa_ids}` anak tertaut bila bagian tugas berlaku; None bila gerbang mati atau tak ada anak tertaut."""
    if not gta.guru_tugas_aktif() or not pertemuan["anggota"]:
        return None
    if not _kelompok(pertemuan) and len(pertemuan["anggota"]) != 1:
        return None
    siswa = _siswa_tertaut(principal, pertemuan, kini)
    return {"siswa_ids": siswa} if siswa else None


def _belum_bertugas(siswa_ids, pertemuan: dict) -> List[int]:
    return [sid for sid in siswa_ids if gtb.tautan_pertemuan(pertemuan["kunci"], pertemuan["mulai"], sid) is None]


def _opsi_bersama(siswa_ids) -> List[Tuple[str, str]]:
    """Topik yang cocok untuk tingkat setiap anak, urutan daftar anak pertama. Tingkat tak terbaca = GalatBuat."""
    bersama: Optional[List[Tuple[str, str]]] = None
    for sid in siswa_ids:
        opsi = gtb.opsi_topik(_tingkat(sid))
        if opsi is None:
            raise gtb.GalatBuat(gtb.KODE_BACA)
        if bersama is None:
            bersama = list(opsi)
        else:
            boleh = {id_topik for id_topik, _label in opsi}
            bersama = [pasangan for pasangan in bersama if pasangan[0] in boleh]
    return bersama or []


def _tenggat(pertemuan: dict, kini: str) -> Optional[str]:
    jenis = JENIS_KELOMPOK if _kelompok(pertemuan) else gtb.JENIS_PRIVAT
    return gtb.tenggat_pertemuan(jenis, pertemuan["id_awal"], pertemuan["ke"], kini)


def _tampilan(siswa_ids, pertemuan: dict, kini: str) -> dict:
    dasar = {"ke": pertemuan["ke"], "sudah": False, "bisa_pilih": False, "opsi_topik": [], "tenggat_utc": None,
             "catatan": ""}
    kelompok = _kelompok(pertemuan)
    belum = _belum_bertugas(siswa_ids, pertemuan)
    if not belum:
        teks = TEKS_SUDAH_KELOMPOK if kelompok else TEKS_SUDAH
        return {**dasar, "sudah": True, "catatan": teks.format(ke=pertemuan["ke"])}
    opsi = _opsi_bersama(belum)
    if not opsi:
        return {**dasar, "catatan": TEKS_TANPA_TOPIK_KELOMPOK if kelompok else TEKS_TANPA_TOPIK}
    try:
        tenggat_utc = _tenggat(pertemuan, kini)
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
        return _tampilan(ctx["siswa_ids"], pertemuan, kini)
    except gtb.GalatBuat as galat:
        _log.warning("bagian tugas pertemuan tidak tersedia: %s", galat.kode)
        return None


def _sumber(principal, pertemuan: dict, topik: str, opsi) -> str:
    """Asal tugas saat dibuat: `peta` hanya bila Panel Guru hidup dan topik ada di himpunan "Disarankan" yang tampil."""
    try:
        import pengaturan_les
        if pengaturan_les.nilai("panel_guru_aktif") is not True:
            return dasar.SUMBER_BANK
        import guru_panel_sesi
        return (dasar.SUMBER_PETA if topik in set(guru_panel_sesi.disarankan(principal.id_akun, pertemuan, opsi))
                else dasar.SUMBER_BANK)
    except Exception as galat:  # noqa: BLE001 - tanpa saran = bank, jangan mengklaim Peta
        _log.warning("asal tugas tidak terbaca: %s", type(galat).__name__)
        return dasar.SUMBER_BANK


def rencana(principal, data: dict, ctx: Optional[dict], pertemuan: dict, kini: str) -> Optional[dict]:
    """Rencana tugas dari form bila diminta saat kirim dan masih ada anak tanpa tugas; None bila tidak ada yang dibuat.

    Dipanggil SEBELUM tulis apa pun. Raises GalatBuat (baca atau tenggat) atau ValueError (topik di luar daftar).
    """
    topik = data.get(KUNCI_TUGAS, "")
    if ctx is None or topik == "" or data.get(KUNCI_AKSI) != AKSI_KIRIM:
        return None
    belum = _belum_bertugas(ctx["siswa_ids"], pertemuan)
    if not belum:
        return None
    opsi = _opsi_bersama(belum)
    if topik not in {id_topik for id_topik, _label in opsi}:
        raise ValueError(TEKS_TOPIK_TIDAK_SAH)
    tenggat_utc = _tenggat(pertemuan, kini)
    return {"topik": topik, "siswa_ids": tuple(belum), "sumber": _sumber(principal, pertemuan, topik, opsi),
            "pertemuan": {"pertemuan_ref": pertemuan["kunci"], "mulai": pertemuan["mulai"],
                          "pertemuan_ke": pertemuan["ke"], "tenggat": tenggat_utc}}


def buat(principal, hasil: dict, kini: str) -> None:
    """Sesi tugas dan tautan untuk tiap anak di rencana. Batas aktif semua anak diperiksa dulu (baca saja).

    Galat = GalatBuat; pemanggil memetakan kodenya ke respons. Anak yang sudah dibuat sebelum galat tetap bertugas.
    """
    pilihan = hasil["pertemuan"]
    sumber = hasil.get("sumber", dasar.SUMBER_BANK)
    tenggat = None if pilihan["tenggat"] is None else gtb.gtp.tanggal_tenggat_wib(pilihan["tenggat"])
    for siswa_id in hasil["siswa_ids"]:
        gtb.cek_batas(principal.id_akun, siswa_id, hasil["topik"], tenggat, kini, cek_duplikat=False)
    for siswa_id in hasil["siswa_ids"]:
        gtb.buat_untuk_pertemuan(principal.id_akun, siswa_id, hasil["topik"], pilihan, kini, sumber=sumber)
