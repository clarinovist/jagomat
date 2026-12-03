"""Baca-saja data tab "Latihan & Diagnosis" Panel Guru v2 untuk satu anak (P3 tahap 3c). Tanpa tulis.

Sesi memakai `profile_history.halaman_riwayat` (satu sumber status), fokus memakai `learning_cycle.rencana_berikutnya`,
dan kode bulan ini memakai `diagnosis_bulanan`. Pemanggil wajib sudah mengotorisasi anak lewat `guru_akses`.
"""
from __future__ import annotations

import logging
import sqlite3
from datetime import date

import database
import diagnosis_bulanan
import learning_cycle
import peta_laporan_store
import peta_v3_aturan
import profile_history

_log = logging.getLogger(__name__)
MAKS_FOKUS = 2
_GALAT = (sqlite3.Error, ValueError, OSError)


def jumlah_perlu_tinjauan(kon, siswa_id: int) -> int:
    """Jumlah sesi berstatus perlu ditinjau; galat baca dicatat dan dihitung 0 agar tab lain tetap tampil."""
    try:
        _baris, total, _filter = profile_history.halaman_riwayat(
            kon, siswa_id, profile_history.FilterProfil(tinjauan="perlu_tinjauan"))
    except _GALAT as galat:
        _log.warning("jumlah sesi perlu ditinjau tidak terbaca: %s", type(galat).__name__)
        return 0
    return int(total)


def _terpandu(baris) -> bool:
    return baris["putaran_id"] is not None and baris["tujuan"] != "bebas"


def _boleh_hapus(baris, dilindungi: bool = False) -> bool:
    """Syarat sama dengan halaman sesi lama (teacher_session_pages): tidak dibatalkan, bukan sesi terpandu,
    dan belum pernah dikonfirmasi. `fingerprint_terakhir` NULL hanya bila tidak ada konfirmasi (kolom NOT NULL).
    `dilindungi` = ada konfirmasi_hasil/bukti_fokus/kejadian_belajar, guard yang sama dengan POST hapus (409)."""
    return (baris["dibatalkan"] is None and not _terpandu(baris) and baris["fingerprint_terakhir"] is None
            and not dilindungi)


def _bukti_belajar(baris, dilindungi: bool = False) -> bool:
    """Sesi yang sudah jadi bukti (dikonfirmasi atau punya bukti siklus) dan bukan dibatalkan atau terpandu."""
    return (baris["dibatalkan"] is None and not _terpandu(baris)
            and (baris["fingerprint_terakhir"] is not None or dilindungi))


def _ringkasan_per_sesi(kon, ids: list) -> dict:
    """Jumlah foto dan ada/tidaknya tautan per sesi di halaman ini; satu kueri untuk semua id."""
    if not ids:
        return {}
    tanda = ",".join("?" * len(ids))
    baris = kon.execute(
        """SELECT s.id,
               (SELECT COUNT(*) FROM lampiran l WHERE l.sesi_id = s.id) AS foto,
               EXISTS(SELECT 1 FROM tautan_sesi t WHERE t.sesi_id = s.id) AS tautan,
               (EXISTS(SELECT 1 FROM konfirmasi_hasil k WHERE k.sesi_id = s.id)
                OR EXISTS(SELECT 1 FROM bukti_fokus b WHERE b.sesi_id = s.id)
                OR EXISTS(SELECT 1 FROM kejadian_belajar j WHERE j.sesi_id = s.id)) AS dilindungi
           FROM sesi s WHERE s.id IN (%s)""" % tanda,
        ids,
    ).fetchall()
    return {int(b["id"]): {"foto": int(b["foto"]), "tautan": bool(b["tautan"]), "dilindungi": bool(b["dilindungi"])}
            for b in baris}


def _baris_tab(baris, tambahan: dict) -> dict:
    """Baris riwayat ditambah penanda yang dipakai halaman: hapus, bukti belajar, jumlah foto, dan tautan."""
    return {
        **dict(baris),
        "boleh_hapus": _boleh_hapus(baris, tambahan.get("dilindungi", False)),
        "bukti_belajar": _bukti_belajar(baris, tambahan.get("dilindungi", False)),
        "foto": tambahan.get("foto", 0),
        "tautan": tambahan.get("tautan", False),
    }


def sesi_terbaru(kon, siswa_id: int) -> tuple:
    """Halaman pertama riwayat sesi (terbaru dulu) dengan penanda tampilan, dan total seluruhnya."""
    baris, total, _filter = profile_history.halaman_riwayat(kon, siswa_id, profile_history.FilterProfil())
    tambahan = _ringkasan_per_sesi(kon, [int(b["id"]) for b in baris])
    return [_baris_tab(b, tambahan.get(int(b["id"]), {})) for b in baris], int(total)


def fokus_putaran(kon, siswa_id: int) -> tuple:
    """Hingga MAKS_FOKUS fokus putaran aktif dan bendera terbaca; bukti siklus tak terbaca -> ([], False)."""
    try:
        bukti = database.muat_bukti_siklus(kon, siswa_id)
        rencana = learning_cycle.rencana_berikutnya(bukti, siswa_id)
    except _GALAT as galat:
        _log.warning("fokus putaran tidak terbaca: %s", type(galat).__name__)
        return [], False
    if rencana.putaran is None:
        return [], True
    fokus = [{"kunci": status.kunci, "sesi": status.jumlah_sesi} for status in rencana.putaran.fokus]
    return fokus[:MAKS_FOKUS], True


def perkembangan_peta(kon, siswa_id: int) -> tuple:
    """(materi berstatus, tanggal terbit, terbaca) dari laporan Peta TERBIT yang sama dengan halaman orang tua.

    Tanpa laporan terbit -> ([], None, True). Isi rusak/penyimpanan tak terbaca -> ([], None, False), dicatat tanpa data.
    Baca saja; status per materi memakai aturan Peta v3 (bukan aturan baru).
    """
    try:
        laporan = peta_laporan_store.terbit_terakhir(kon, siswa_id)
        if laporan is None:
            return [], None, True
        daftar = peta_v3_aturan.daftar_materi_berstatus(laporan["isi"]["per_materi"])
    except (*_GALAT, KeyError, TypeError) as galat:
        _log.warning("perkembangan peta tidak terbaca: %s", type(galat).__name__)
        return [], None, False
    materi = [{"materi": m["materi"], "status": m["status"], "persen": _persen(m)} for m in daftar]
    return materi, laporan["diterbitkan"], True


def _persen(materi) -> int:
    """Persen benar materi Peta (lebar batang Perkembangan); total nol = 0."""
    total = int(materi.get("total") or 0)
    return round(int(materi.get("benar") or 0) * 100 / total) if total else 0


def tingkat_anak(kon, siswa_id: int) -> str:
    """Tingkat anak (P1..P6) untuk pilihan level form; kosong bila anak tidak ada."""
    baris = kon.execute("SELECT tingkat FROM siswa WHERE id = ?", (siswa_id,)).fetchone()
    return baris["tingkat"] if baris else ""


def data_tab(kon, siswa_id: int, kini) -> dict:
    """Seluruh data tab: sesi terbaru, jumlah perlu ditinjau, fokus, dan kode bulan ini (bulan dari jam jadwal)."""
    sesi, total = sesi_terbaru(kon, siswa_id)
    fokus, fokus_terbaca = fokus_putaran(kon, siswa_id)
    peta, peta_terbit, peta_terbaca = perkembangan_peta(kon, siswa_id)
    kini_wib = date.fromisoformat(str(kini)[:10])
    return {
        "sesi": sesi,
        "total": total,
        "perlu_tinjauan": jumlah_perlu_tinjauan(kon, siswa_id),
        "fokus": fokus,
        "fokus_terbaca": fokus_terbaca,
        "peta": peta,
        "peta_terbit": peta_terbit,
        "peta_terbaca": peta_terbaca,
        "kode_bulan": diagnosis_bulanan.kode_bulan_ini(kon, siswa_id, kini_wib),
        "bulan": kini_wib,
        "tingkat": tingkat_anak(kon, siswa_id),
    }
