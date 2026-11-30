"""Sesi Mini yang terlewat untuk halaman orang tua (keputusan Pemilik 30 Nov 2026, Fase B1): BACA-SAJA, per anak.

Sumber kehadiran: `guru_pertemuan_ortu.paket_untuk_anak` (catatan TERAKHIR per pertemuan, jadi koreksi admin menang;
hanya status order anak sendiri). Terlewat = status `tidak_hadir` atau `izin` pada pertemuan Mini yang sudah mulai.
Ringkasan materi = materi kelompok dari catatan sesi guru yang TERKIRIM untuk pertemuan itu (`guru-catatan.db`):
daftar materi dan catatan kelompok, yang memang sama untuk semua anggota. Catatan pribadi anak (`catatan_anak_ortu`)
TIDAK pernah dibaca di sini. Private tidak ikut (sesinya bisa dijadwal ulang dengan admin).
"""
from __future__ import annotations

from typing import List, Optional

import guru_catatan_aturan as catatan_aturan
import guru_catatan_dasar as catatan_sesi
import guru_pertemuan_aturan as aturan
import guru_pertemuan_ortu as ortu

STATUS_TERLEWAT = ("tidak_hadir", "izin")
_SQL_MATERI_KELOMPOK = ("SELECT materi, catatan_kelompok FROM catatan_sesi WHERE pertemuan_ref=? AND mulai=? "
                        "AND status='terkirim' ORDER BY id DESC LIMIT 1")


def _ringkasan(kunci: str, mulai: str, path_sesi) -> Optional[dict]:
    """{"materi": [...], "kelompok": teks atau None} dari catatan terkirim pertemuan ini, atau None bila belum ada."""
    def _baca(kon):
        baris = kon.execute(_SQL_MATERI_KELOMPOK, (kunci, mulai)).fetchone()
        if baris is None:
            return None
        return {"materi": list(catatan_aturan.materi_dari_json(baris[0])), "kelompok": baris[1]}
    return catatan_sesi.baca(_baca, None, path=path_sesi)


def terlewat_untuk_anak(kon_jadwal, akun_id: str, siswa_id: int, kini, *, path_catatan=None,
                        path_sesi=None) -> List[dict]:
    """Pertemuan Mini yang terlewat anak ini, urut `ke`. Item: `ke`, `mulai`, `status`, `topik` (label jurnal atau
    None), `ringkasan` (dict atau None bila guru belum mengirim catatan). Tanpa penempatan Mini aktif = [].

    `akun_id`/`siswa_id` dari sesi atau token pemanggil. Galat dibiarkan naik (pemanggil gagal-diam).
    """
    paket = ortu.paket_untuk_anak(kon_jadwal, akun_id, siswa_id, kini, path_catatan=path_catatan)
    if paket is None or not paket["id_awal"].startswith("klp_"):
        return []
    hasil = []
    for titik in paket["titik"]:
        if not titik["sudah_mulai"] or titik["hadir"] not in STATUS_TERLEWAT:
            continue
        kunci = aturan.kunci_pertemuan(paket["id_awal"], titik["ke"])
        hasil.append({"ke": titik["ke"], "mulai": titik["mulai"], "status": titik["hadir"], "topik": titik["topik"],
                      "ringkasan": _ringkasan(kunci, titik["mulai"], path_sesi)})
    return hasil
