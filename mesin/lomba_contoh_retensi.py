"""Retensi berkas contoh soal Lomba (P7g-3c): hapus berkas 180 hari sesudah jatuh tempo, lalu tandai di DB contoh.

Dipanggil dari `pesanan_retensi.main` (cron harian host yang sudah ada; tidak ada cron atau worker baru). Acuan jatuh
tempo per berkas AKTIF (lihat `acuan_retensi`):

- ada baru/varian yang belum terkirim, atau sudah terkirim tapi belum diputus -> MENUNGGU, tidak dihapus;
- semua baru/varian sudah diputus -> putusan berlaku terakhir + 180 hari;
- selain itu (belum pernah dikirim, atau hanya ada/luar) -> waktu terakhir review atau unggah + 180 hari.

Urutan per berkas: hapus berkas di folder dulu, baru tandai `contoh_hapus` (alasan `retensi`). Galat satu berkas
dihitung `gagal` dan dicoba lagi pada sapu berikutnya. Folder tidak ada, berupa symlink, atau tak terbaca tidak
menandai apa pun. Bila jatuh tempo lebih dari `MAKS_HAPUS_PER_SAPU` dalam satu sapu, tidak ada yang dihapus atau ditandai.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import sqlite3
from typing import List, Mapping, Optional, Tuple

import lomba_contoh_berkas as berkas
import lomba_contoh_dasar as dasar
import lomba_contoh_peta as peta
import lomba_contoh_status as status

HARI_RETENSI = 180
MAKS_HAPUS_PER_SAPU = 25
MIN_HILANG_SEMUA = 2  # >= ini jatuh tempo dan TIDAK SATU PUN ada di folder = folder salah; tidak menandai apa pun
OLEH_RETENSI = "retensi"
ALASAN_RETENSI = "retensi"
PESAN_DILEWATI = "Sapu retensi contoh Lomba dilewati: DB contoh belum ada atau versinya belum didukung."


@dataclass(frozen=True)
class HasilSapuContoh:
    dilewati: bool = False
    jatuh_tempo: int = 0
    ditandai: int = 0
    berkas_dihapus: int = 0
    berkas_sudah_hilang: int = 0
    gagal: int = 0
    menunggu: int = 0
    melebihi_ambang: bool = False
    folder_mencurigakan: bool = False


def _utc(teks: str) -> datetime:
    """Waktu ISO sebagai datetime sadar-zona UTC; teks tanpa zona dianggap UTC."""
    waktu = datetime.fromisoformat(teks)
    if waktu.tzinfo is None:
        return waktu.replace(tzinfo=timezone.utc)
    return waktu.astimezone(timezone.utc)


def acuan_retensi(baris: Mapping, peta_berkas: Mapping, waktu: Mapping) -> Optional[datetime]:
    """Waktu acuan sebelum ditambah HARI_RETENSI; None bila berkas masih menunggu keputusan Pemilik."""
    keadaan = status.status_berkas(peta_berkas)
    if keadaan in (status.STATUS_PERLU_KIRIM, status.STATUS_MENUNGGU):
        return None
    if keadaan == status.STATUS_DIPUTUS:
        return max(_utc(waktu["pemetaan"][b["id"]]) for b in peta_berkas["berlaku"] if status.perlu_keputusan(b))
    catatan = [_utc(baris["diunggah"])]
    for teks in (waktu["kiriman"].get(baris["id"]), waktu["putusan"].get(baris["id"])):
        if teks is not None:
            catatan.append(_utc(teks))
    return max(catatan)


def sudah_jatuh_tempo(acuan: datetime, sekarang: datetime) -> bool:
    return sekarang - acuan >= timedelta(days=HARI_RETENSI)


def _baca_keadaan(kon: sqlite3.Connection) -> dict:
    """Berkas aktif, peta, dan waktu review dalam SATU koneksi (satu potret konsisten)."""
    return {
        "berkas": [dict(baris) for baris in kon.execute(dasar.SQL_DAFTAR)],
        "peta": peta.muatan_dalam(kon),
        "waktu": peta.waktu_dalam(kon),
    }


def rencana_sapu(keadaan: Mapping, sekarang: datetime) -> Tuple[List[dict], int]:
    """Berkas aktif yang jatuh tempo dan jumlah berkas yang menunggu keputusan Pemilik."""
    jatuh: List[dict] = []
    menunggu = 0
    for baris in keadaan["berkas"]:
        peta_berkas = keadaan["peta"].get(baris["id"], status.PETA_KOSONG)
        acuan = acuan_retensi(baris, peta_berkas, keadaan["waktu"])
        if acuan is None:
            menunggu += 1
        elif sudah_jatuh_tempo(acuan, sekarang):
            jatuh.append(baris)
    return jatuh, menunggu


def _folder_sah(lokasi: Path) -> bool:
    """Folder bukti contoh harus ada, bukan symlink, dan bisa dibaca."""
    if os.path.islink(lokasi) or not lokasi.is_dir():
        return False
    return os.access(lokasi, os.R_OK | os.X_OK)


def _semua_hilang(jatuh: List[dict], lokasi: Path) -> bool:
    """True bila cukup banyak berkas jatuh tempo dan tak satu pun ada di folder (folder/env salah, bukan berkas hilang biasa)."""
    if len(jatuh) < MIN_HILANG_SEMUA:
        return False
    return not any(os.path.lexists(berkas.jalur(baris["id"], lokasi)) for baris in jatuh)


def _hapus_lalu_tandai(berkas_id: str, lokasi: Path, kini: int) -> dict:
    """Hapus berkas di folder dulu, baru tandai di DB contoh. Galat dihitung gagal dan dicoba lagi pada sapu berikutnya."""
    try:
        terhapus = berkas.hapus(berkas_id, lokasi)
    except (berkas.BerkasContohError, OSError):
        return {"gagal": 1}
    selisih = {"berkas_dihapus": int(terhapus), "berkas_sudah_hilang": int(not terhapus)}
    try:
        ditandai = dasar.tandai_hapus(berkas_id, OLEH_RETENSI, ALASAN_RETENSI, kini)
    except (sqlite3.Error, OSError):
        return {**selisih, "gagal": 1}
    return {**selisih, "ditandai": int(ditandai)}


def _tambah(hasil: HasilSapuContoh, selisih: Mapping[str, int]) -> HasilSapuContoh:
    return replace(hasil, **{nama: getattr(hasil, nama) + nilai for nama, nilai in selisih.items()})


def sapu(sekarang: str) -> HasilSapuContoh:
    """Satu sapu retensi contoh Lomba. `sekarang` ISO UTC (tanpa zona = UTC). Idempoten: sapu ulang = nol."""
    keadaan = dasar._baca(_baca_keadaan, None)
    if keadaan is None:
        return HasilSapuContoh(dilewati=True)
    waktu_kini = _utc(sekarang)
    jatuh, menunggu = rencana_sapu(keadaan, waktu_kini)
    awal = HasilSapuContoh(jatuh_tempo=len(jatuh), menunggu=menunggu)
    if not jatuh:
        return awal
    if len(jatuh) > MAKS_HAPUS_PER_SAPU:
        return replace(awal, gagal=len(jatuh), melebihi_ambang=True)
    lokasi = berkas.folder()
    if not _folder_sah(lokasi):
        return replace(awal, gagal=len(jatuh))
    if _semua_hilang(jatuh, lokasi):
        return replace(awal, gagal=len(jatuh), folder_mencurigakan=True)
    kini = int(waktu_kini.timestamp())
    hasil = awal
    for baris in jatuh:
        hasil = _tambah(hasil, _hapus_lalu_tandai(baris["id"], lokasi, kini))
    return hasil


def ringkasan(hasil: HasilSapuContoh) -> str:
    """Ringkasan hanya angka, tanpa nama berkas atau id."""
    return ("Sapu retensi contoh Lomba: %d ditandai, %d berkas dihapus, %d sudah hilang, %d gagal, "
            "%d menunggu keputusan." % (hasil.ditandai, hasil.berkas_dihapus, hasil.berkas_sudah_hilang,
                                        hasil.gagal, hasil.menunggu))


def peringatan(hasil: HasilSapuContoh) -> Optional[str]:
    if hasil.folder_mencurigakan:
        return ("%d berkas jatuh tempo dan tidak satu pun ada di folder contoh; tidak ada yang ditandai, periksa "
                "OSN_DIREKTORI_CONTOH_LOMBA." % hasil.jatuh_tempo)
    if not hasil.melebihi_ambang:
        return None
    return ("%d berkas jatuh tempo melebihi ambang %d; tidak ada yang dihapus, periksa jam/DB."
            % (hasil.jatuh_tempo, MAKS_HAPUS_PER_SAPU))
