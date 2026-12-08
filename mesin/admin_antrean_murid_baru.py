"""Butir antrean Hari ini untuk grup Guru: murid baru yang belum dibuka guru lebih dari 24 jam (T4c, 4c-3).

Baca-saja, tanpa skema baru. Sumber: serah terima terbit yang belum dibuka guru
(`guru_notifikasi_baca.murid_baru_belum_dibuka`). Sakelar `notifikasi_guru_aktif` mati berarti tidak ada butir.
Serah terima yang WA-nya sudah ditandai terkirim (`guru_notifikasi_dasar.wa_guru_sudah`) tidak tampil lagi, karena
tanda itu dibuat admin saat menghubungi guru. Tautan "Ingatkan guru" membuka Pesan WhatsApp, tempat momen
"Serah terima murid" dikirim admin; server tidak mengirim apa pun. Galat baca berarti tidak ada butir, jenis galatnya dicatat.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Dict, Mapping, Tuple

import admin_antrean_nama
import guru_notifikasi_baca as gnb
import guru_notifikasi_dasar as nd
import kapasitas_baca as kb
import pengganti_cek
from admin_antrean_pages import ItemAntrean

_log = logging.getLogger(__name__)
JALUR_PESAN_WA = "/admin/kelas/pesan-wa"
PENANDA_JUDUL_MURID_BARU = "Murid baru belum dibuka guru"
CTA_INGATKAN_GURU = "Ingatkan guru"
MENIT_PER_JAM = 60
MENIT_PER_HARI = 24 * MENIT_PER_JAM
KALIMAT_MURID_BARU = ("Pemberitahuan sudah masuk ke Panel Guru tetapi belum dibuka lebih dari 24 jam. "
                      "Ingatkan guru lewat WhatsApp admin; server tidak mengirim apa pun.")


def kunci_serah(serah_id: int) -> str:
    """Kunci momen WA guru untuk satu serah terima; dipakai tombol Hari ini dan tandai terkirim di halaman WA."""
    return "serah:%d" % serah_id


def _item(serah: Mapping, nama_anak: Dict[int, str], nama_guru: Dict[str, str], kini: str) -> ItemAntrean:
    anak = admin_antrean_nama.nama_anak(nama_anak, serah["siswa_id"])
    guru = nama_guru.get(serah["guru_tujuan"]) or "Guru"
    menit = max(0, pengganti_cek.menit_sejak(serah["dibuat"], kini))
    return ItemAntrean("penting", "%s · %s → %s" % (PENANDA_JUDUL_MURID_BARU, anak, guru), KALIMAT_MURID_BARU,
                       JALUR_PESAN_WA, CTA_INGATKAN_GURU, umur_hari=menit // MENIT_PER_HARI,
                       umur_jam=menit // MENIT_PER_JAM, kunci_tandai=kunci_serah(serah["id"]))


def _butir(sekarang: float) -> Tuple[ItemAntrean, ...]:
    if not nd.aktif():
        return ()
    kini = datetime.fromtimestamp(sekarang, timezone.utc).strftime(pengganti_cek.FORMAT_BAKU)
    nama_guru = kb.guru_aktif()
    sudah = nd.wa_guru_sudah()
    belum = [s for s in gnb.murid_baru_belum_dibuka(list(nama_guru), kini) if kunci_serah(s["id"]) not in sudah]
    nama_anak = admin_antrean_nama.nama_siswa(s["siswa_id"] for s in belum)
    return tuple(_item(s, nama_anak, nama_guru, kini) for s in belum)


def butir(sekarang: float) -> Tuple[ItemAntrean, ...]:
    """Satu baris per serah terima yang belum dibuka guru lebih dari 24 jam; kosong bila sakelar mati atau galat baca."""
    try:
        return _butir(sekarang)
    except Exception as galat:  # noqa: BLE001 - antrean Hari ini tidak boleh patah karena satu sumber Guru ini
        _log.warning("Antrean murid baru belum dibuka tidak terbaca (%s); butir dilewati", type(galat).__name__)
        return ()
