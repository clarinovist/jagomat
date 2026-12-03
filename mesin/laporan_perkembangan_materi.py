"""Laporan Perkembangan per materi (Fase C sisa mockup, 30 Nov 2026): "Dilatih di sesi N–M" + "Cek ulang berikutnya".

Hanya bila cek pertama DAN cek ulang terakhir sama-sama blueprint 20 soal (5 materi x 4 soal); laporan 15 soal lama
tidak mendapat bagian ini. Nomor sesi dari snapshot `sesi_topik` cek ulang (nomor pertemuan + topik jurnal saat paket
selesai), dipetakan ke materi lewat `materi_topik` dengan blueprint kelas cek ulang. Snapshot lama tanpa `sesi_topik`
= kolom "dilatih" tidak tampil (tidak pernah ditulis "Belum dilatih" tanpa data). Templat teks tetap, tanpa AI.
Hanya SELECT di latihan.db. Tanpa kunci, jawaban, malrule, atau kode diagnosis.
"""
from __future__ import annotations

import json
import logging
import sqlite3
from typing import Dict, Iterable, List, Optional

import cek_materi
import materi_topik

_log = logging.getLogger(__name__)
SOAL_PER_MATERI = 4
SESI_PAKET_BAWAAN = 8
STATUS_DIKUASAI = "Sekarang dikuasai"
STATUS_TERBENTUK = "Mulai terbentuk"
STATUS_IKUT_NAIK = "Ikut naik"
STATUS_TETAP = "Tetap"
STATUS_TURUN = "Turun"
COPY_BELUM_DILATIH = "Belum dilatih khusus"
COPY_PAKET_BERIKUT = "Belum dilatih, masuk paket berikutnya"
COPY_BERIKUT_MATERI = "setelah %d sesi lagi, untuk melihat apakah %s sudah dikuasai."
COPY_BERIKUT_SEMUA = "setelah paket berikutnya, untuk memastikan hasilnya bertahan."


def rentang(nomor: Iterable[int]) -> str:
    """1,2,3 -> "1–3"; 1,2,5 -> "1–2, 5"; kosong -> ""."""
    urut = sorted(set(int(n) for n in nomor))
    bagian, i = [], 0
    while i < len(urut):
        j = i
        while j + 1 < len(urut) and urut[j + 1] == urut[j] + 1:
            j += 1
        bagian.append(str(urut[i]) if i == j else f"{urut[i]}–{urut[j]}")
        i = j + 1
    return ", ".join(bagian)


def sesi_per_materi(sesi_topik, kelas: Optional[int]) -> Dict[str, List[int]]:
    """{kunci materi: [nomor sesi]} dari snapshot; topik `lainnya`/tak terpetakan diabaikan."""
    hasil: Dict[str, List[int]] = {m: [] for m in cek_materi.urutan_materi(kelas)}
    for ke, topik in sesi_topik:
        for materi in materi_topik.materi_untuk_topik(topik, kelas):
            if materi in hasil:  # materi kelas lain (kelas tanpa blueprint memetakan semua blueprint)
                hasil[materi].append(int(ke))
    return hasil


def _status(awal: int, akhir: int, dilatih: Optional[bool]) -> str:
    if akhir >= SOAL_PER_MATERI:
        return STATUS_DIKUASAI
    if akhir > awal:
        return STATUS_TERBENTUK if dilatih else STATUS_IKUT_NAIK
    return STATUS_TETAP if akhir == awal else STATUS_TURUN


def _hitung(soal: list, kelas: Optional[int] = None) -> Optional[Dict[str, int]]:
    """{nama materi: benar} bila 20 soal blueprint lengkap (4 per materi kelas itu); selain itu None."""
    nama = [cek_materi.NAMA_MATERI[m] for m in cek_materi.urutan_materi(kelas)]
    if len(soal) != SOAL_PER_MATERI * len(nama) or any(b["materi"] not in nama for b in soal):
        return None
    if any(sum(1 for b in soal if b["materi"] == n) != SOAL_PER_MATERI for n in nama):
        return None
    return {n: sum(1 for b in soal if b["materi"] == n and b["benar"] == 1) for n in nama}


def susun(awal: Dict[str, int], akhir: Dict[str, int], sesi_topik, kelas: Optional[int],
          ada_paket_berikut: bool, urutan_perlu: List[str]) -> List[dict]:
    """Baris per materi urut materi kelas cek ulang: materi, awal, akhir, total, dilatih (teks atau None), status."""
    sesi = None if sesi_topik is None else sesi_per_materi(sesi_topik, kelas)
    pertama_belum = next((n for n in urutan_perlu if sesi is not None
                          and not sesi.get(_kunci(n))), None)
    baris = []
    for kunci in cek_materi.urutan_materi(kelas):
        nama = cek_materi.NAMA_MATERI[kunci]
        nomor = None if sesi is None else sesi[kunci]
        if nomor is None:
            dilatih = None
        elif nomor:
            dilatih = "Dilatih di sesi " + rentang(nomor)
        else:
            dilatih = COPY_PAKET_BERIKUT if ada_paket_berikut and nama == pertama_belum else COPY_BELUM_DILATIH
        baris.append({"materi": nama, "awal": awal[nama], "akhir": akhir[nama], "total": SOAL_PER_MATERI,
                      "dilatih": dilatih, "status": _status(awal[nama], akhir[nama], bool(nomor))})
    return baris


def _kunci(nama: str) -> Optional[str]:
    return next((k for k, n in cek_materi.NAMA_MATERI.items() if n == nama), None)


def cek_berikutnya(baris: List[dict], urutan_perlu: List[str], jumlah_sesi: int) -> str:
    """Templat tetap C2: materi dilatih dengan skor ulang terendah yang belum dikuasai; tanpa kandidat = materi pertama
    "perlu dilatih"; semua dikuasai = setelah paket berikutnya."""
    belum = [b for b in baris if b["akhir"] < b["total"]]
    if not belum:
        return COPY_BERIKUT_SEMUA
    dilatih = [b for b in belum if b["dilatih"] and b["dilatih"].startswith("Dilatih")]
    if dilatih:
        pilih = min(dilatih, key=lambda b: (b["akhir"], cek_materi.URUTAN_MATERI_SEMUA.index(_kunci(b["materi"]))))["materi"]
    else:
        pilih = next((n for n in urutan_perlu if any(b["materi"] == n for b in belum)), belum[0]["materi"])
    return COPY_BERIKUT_MATERI % (jumlah_sesi, pilih)


def _kelas_sesi(kon, sesi_id: int) -> Optional[int]:
    baris = kon.execute("SELECT topik, level FROM sesi WHERE id = ?", (sesi_id,)).fetchone()
    return None if baris is None else cek_materi.kelas_dari_topik_sesi(baris[0], baris[1])


def per_materi(kon, siswa_id: int, laporan: dict, *, ada_paket_berikut: bool = False) -> Optional[dict]:
    """{"baris": [...], "berikutnya": teks, "kelas": kelas cek ulang} atau None (bukan dua cek 20 soal, atau galat baca).

    `laporan` = hasil `cek_ulang.laporan` yang sudah dibaca pemanggil (snapshot paket + ringkasan cek ulang).
    """
    import laporan_perkembangan_data as lpd
    try:
        dua = lpd._sesi_dua(kon, siswa_id)
        if dua is None:
            return None
        kelas_awal, kelas_akhir = _kelas_sesi(kon, dua[0]), _kelas_sesi(kon, dua[1])
        awal, akhir = _hitung(lpd._soal(kon, dua[0]), kelas_awal), _hitung(lpd._soal(kon, dua[1]), kelas_akhir)
        if awal is None or akhir is None or set(awal) != set(akhir):
            return None  # mis. cek pertama kelas 1 (operasi) dan cek ulang kelas 2 (pecahan): tidak dibandingkan
        paket = laporan["paket"]
        urutan = list(laporan["akhir"]["ringkasan"].get("perlu") or [])
        baris = susun(awal, akhir, paket.get("sesi_topik"), kelas_akhir, ada_paket_berikut, urutan)
        jumlah = int(paket.get("jumlah") or SESI_PAKET_BAWAAN)
        return {"baris": baris, "berikutnya": cek_berikutnya(baris, urutan, jumlah), "kelas": kelas_akhir}
    except (sqlite3.Error, ValueError, KeyError, TypeError, json.JSONDecodeError) as galat:
        _log.warning("laporan per materi dilewati: %s", type(galat).__name__)
        return None
