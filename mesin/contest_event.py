"""Event Lomba (`lomba_event`): nama, tanggal, dan status per event; sumber tunggal untuk gerbang dan paket.

Satu baris = satu event. `id` event = `paket_id` di `lomba_penugasan` dan `lomba_sesi` (satu penugasan per anak).
Status `aktif` membuka akses anak; `draf` dan `arsip` menutupnya (sesi lama tetap tersimpan, tidak dihapus).
Status adalah urusan akses: `muat` tetap membaca event tertutup, `aktif` yang memutuskan gerbang.

Bentuk soal (jumlah soal, isian) dibuat perakit (`contest_session`) sesuai kolom event (isian dalam rentang
`contest_paket.ISIAN_*_RENTANG`). Baris di luar rentang tidak dibaca (None), supaya admin tidak bisa menampilkan format
yang tidak dibuat
perakit. Fallback: bila tabel atau baris TIDAK ada dan id-nya `PAKET_AKTIF.id`, paket kode dianggap aktif (DB tanpa
seed tetap jalan). Baris yang ada tidak pernah ditimpa fallback. Tanpa akses ke tabel penugasan.
"""
from __future__ import annotations

import datetime
import logging
import sqlite3
from dataclasses import dataclass
from typing import Optional

import contest_paket as PK
from contest_format import tanggal_panjang

_log = logging.getLogger(__name__)

STATUS_AKTIF = "aktif"
STATUS_ARSIP = "arsip"
_KOLOM = ("id, nama, nama_pendek, tanggal, status, jumlah_soal, jumlah_isian, isian_simulasi, "
          "durasi_latihan_detik, durasi_simulasi_detik, target_harian, tampil_hitung_mundur")
_SQL_BAWAAN = ("SELECT id FROM lomba_event WHERE status = 'aktif' "
               "ORDER BY tanggal IS NULL, tanggal, id LIMIT 1")
_TANPA_TABEL = "no such table"


@dataclass(frozen=True)
class EventLomba:
    paket: PK.PaketLomba
    status: str


def _fallback(event_id: str) -> Optional[EventLomba]:
    return EventLomba(PK.PAKET_AKTIF, STATUS_AKTIF) if event_id == PK.PAKET_AKTIF.id else None


def _tanggal_dari_db(teks: Optional[str]) -> Optional[datetime.date]:
    return None if teks is None else datetime.date.fromisoformat(teks)


def _isian_sesuai_perakit(baris) -> bool:
    return (PK.isian_sah(PK.MODE_LATIHAN, baris["jumlah_isian"])
            and PK.isian_sah(PK.MODE_SIMULASI, baris["isian_simulasi"]))


def _ukuran_program(baris, bank_id: str) -> dict:
    """Jumlah soal Simulasi dan isian nyata dari format bank program (OSN, SASMO); {} untuk format Corexis."""
    import contest_format_bank as FB
    fmt = FB.FORMAT_PER_BANK.get(bank_id)
    if fmt is None or fmt is FB.FORMAT_COREXIS:
        return {}
    return {"bank_program": bank_id, "jumlah_soal_simulasi": fmt.simulasi.jumlah_soal,
            "isian_nyata_latihan": FB.isian_nyata(fmt, PK.MODE_LATIHAN, baris["jumlah_isian"]),
            "isian_nyata_simulasi": FB.isian_nyata(fmt, PK.MODE_SIMULASI, baris["isian_simulasi"])}


def _paket_dari_baris(baris, bank_id: Optional[str] = None) -> Optional[PK.PaketLomba]:
    if not _isian_sesuai_perakit(baris):
        _log.warning("event lomba %s dilewati: isian di luar rentang perakit soal", baris["id"])
        return None
    nilai = dict(
        jumlah_soal=baris["jumlah_soal"], jumlah_isian=baris["jumlah_isian"],
        jumlah_isian_simulasi=baris["isian_simulasi"])
    nilai.update(_ukuran_program(baris, bank_id) if bank_id else {})
    return PK.PaketLomba(
        id=baris["id"], nama=baris["nama"], nama_pendek=baris["nama_pendek"],
        tanggal_lomba=_tanggal_dari_db(baris["tanggal"]), durasi_detik=baris["durasi_latihan_detik"],
        target_harian=baris["target_harian"], tampil_hitung_mundur=bool(baris["tampil_hitung_mundur"]),
        durasi_simulasi_detik=baris["durasi_simulasi_detik"], **nilai)


def baca(kon, event_id: str) -> Optional[EventLomba]:
    """Event beserta statusnya; None bila tidak ada, isiannya tak sesuai perakit, atau tak bisa dipakai."""
    try:
        baris = kon.execute(f"SELECT {_KOLOM} FROM lomba_event WHERE id = ?", (event_id,)).fetchone()
    except sqlite3.OperationalError as galat:
        if _TANPA_TABEL not in str(galat):
            raise
        return _fallback(event_id)
    if baris is None:
        return _fallback(event_id)
    paket = _paket_dari_baris(baris, bank(kon, event_id))
    return None if paket is None else EventLomba(paket, baris["status"])


def muat(kon, event_id: str) -> Optional[PK.PaketLomba]:
    """Paket event (nama, tanggal, durasi, target, hitung mundur) apa pun statusnya; None bila tak terbaca."""
    hasil = baca(kon, event_id)
    return None if hasil is None else hasil.paket


def aktif(kon, event_id: str) -> bool:
    """True hanya bila event ada, terbaca, dan berstatus 'aktif'. Gerbang anak memakai ini."""
    hasil = baca(kon, event_id)
    return hasil is not None and hasil.status == STATUS_AKTIF


def id_bawaan(kon) -> str:
    """Id event aktif dengan tanggal paling awal (tanpa tanggal di belakang); id Corexis bila tabel/baris tak ada."""
    try:
        baris = kon.execute(_SQL_BAWAAN).fetchone()
    except sqlite3.OperationalError as galat:
        if _TANPA_TABEL not in str(galat):
            raise
        return PK.PAKET_AKTIF.id
    return PK.PAKET_AKTIF.id if baris is None else baris["id"]


def paket_tampilan(kon, event_id: str) -> PK.PaketLomba:
    """Paket untuk ditampilkan di layar Guru. Event tak terbaca -> paket kode, dicatat (hanya untuk tampilan)."""
    paket = muat(kon, event_id)
    if paket is None:
        _log.warning("event lomba tidak terbaca untuk tampilan; memakai paket kode")
        return PK.PAKET_AKTIF
    return paket


def bank(kon, event_id: str) -> str:
    """Bank soal event untuk perakit sesi: `lomba_event.bank_id`; NULL, id tak dikenal, baris/tabel/kolom tak ada -> bawaan."""
    import contest_bank
    try:
        baris = kon.execute("SELECT bank_id FROM lomba_event WHERE id = ?", (event_id,)).fetchone()
    except sqlite3.OperationalError as galat:
        if _TANPA_TABEL not in str(galat) and "no such column" not in str(galat):
            raise
        return contest_bank.BANK_BAWAAN
    nilai = None if baris is None else baris[0]
    if nilai is not None and not contest_bank.bank_sah(nilai):
        _log.warning("event lomba %s memakai bank tak dikenal; memakai bank bawaan", event_id)
        return contest_bank.BANK_BAWAAN
    return contest_bank.bank_efektif(nilai)


def tanggal_teks(paket: PK.PaketLomba) -> str:
    """"Sabtu, 12 Des" atau "" bila event tanpa tanggal."""
    return "" if paket.tanggal_lomba is None else tanggal_panjang(paket.tanggal_lomba)
