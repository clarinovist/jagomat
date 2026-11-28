"""Aturan murni catatan sesi guru: tanpa I/O, tanpa DB. Teks, materi, dan kelengkapan sebelum kirim.

Teks dinormalisasi (CRLF jadi LF, tab jadi spasi, pangkas tepi) lalu diukur panjangnya. Karakter kontrol selain
baris baru ditolak. Isi disimpan mentah; escape HTML dilakukan saat tampil.
"""

from __future__ import annotations

import json
import unicodedata
from typing import Iterable, List, Optional, Sequence

STATUS_DRAF = "draf"
STATUS_TERKIRIM = "terkirim"
STATUS_CATATAN = (STATUS_DRAF, STATUS_TERKIRIM)
MAKS_CATATAN = 1000
MAKS_MATERI_BARIS = 5
MAKS_MATERI_PANJANG = 120
MAKS_TEKS_MATERI = 2000
_KONTROL_SELAIN_BARIS = "Cc"


def normalisasi_teks(teks, batas: int) -> str:
    """Teks bersih: akhir baris seragam, tab jadi spasi, tepi dipangkas, lalu batas panjang diperiksa."""
    if type(teks) is not str:
        raise ValueError("Teks harus berupa teks.")
    bersih = teks.replace("\r\n", "\n").replace("\r", "\n").replace("\t", " ").strip()
    if any(unicodedata.category(karakter) == _KONTROL_SELAIN_BARIS and karakter != "\n" for karakter in bersih):
        raise ValueError("Teks mengandung karakter yang tidak diizinkan.")
    if len(bersih) > batas:
        raise ValueError("Teks melebihi batas panjang.")
    return bersih


def periksa_materi(materi: Sequence[str]) -> List[str]:
    """Daftar materi: 1 sampai 5 butir, tiap butir teks tidak kosong dan maksimal 120 karakter."""
    if isinstance(materi, (str, bytes)) or not isinstance(materi, Sequence):
        raise ValueError("Materi harus berupa daftar.")
    butir = [normalisasi_teks(item, MAKS_MATERI_PANJANG) for item in materi]
    if len(butir) > MAKS_MATERI_BARIS:
        raise ValueError("Materi maksimal lima baris.")
    if any(item == "" for item in butir):
        raise ValueError("Baris materi tidak boleh kosong.")
    return butir


def baca_materi(teks) -> List[str]:
    """Materi dari kotak teks: satu baris satu butir; baris kosong dibuang."""
    bersih = normalisasi_teks(teks, MAKS_TEKS_MATERI)
    butir = [baris.strip() for baris in bersih.split("\n") if baris.strip()]
    return periksa_materi(butir)


def periksa_siap_kirim(materi: Sequence[str], catatan_anak: Iterable[str], catatan_kelompok: Optional[str]) -> None:
    """Syarat mengirim ke orang tua: materi terisi, catatan tiap anak terisi, dan catatan kelompok bila Mini."""
    if not materi:
        raise ValueError("Isi materi yang dibahas sebelum mengirim.")
    if any(not catatan for catatan in catatan_anak):
        raise ValueError("Isi catatan untuk setiap anak sebelum mengirim.")
    if catatan_kelompok is not None and catatan_kelompok == "":
        raise ValueError("Isi catatan materi kelompok sebelum mengirim.")


def materi_ke_json(materi: Sequence[str]) -> str:
    return json.dumps(list(materi), ensure_ascii=False, separators=(",", ":"))


def materi_dari_json(teks: str) -> List[str]:
    """Kebalikan `materi_ke_json`; bentuk selain daftar teks ditolak."""
    hasil = json.loads(teks)
    if not isinstance(hasil, list) or not all(isinstance(item, str) for item in hasil):
        raise ValueError("Materi tersimpan harus daftar teks.")
    return hasil


def status_sah(nilai) -> bool:
    return type(nilai) is str and nilai in STATUS_CATATAN
