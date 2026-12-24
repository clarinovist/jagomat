"""Pembacaan antrean periksa guru (D2a): daftar tugas yang perlu diperiksa, detail per soal, dan tinjauan untuk anak.

Hanya SELECT dan baca mode ro. Sisi guru memakai pembaca hasil latihan yang sudah ada (`session_read_store.isi_sesi`)
tetapi hanya memproyeksikan nomor soal, ada tidaknya jawaban, dan `benar`: kunci, malrule, teks soal, dan diagnosis
tidak pernah masuk ke hasil. Sisi anak hanya melihat soal yang ditandai dibahas dan komentarnya, dan hanya setelah
guru menandai selesai. Galat baca di sisi anak menghasilkan daftar kosong (tertutup).
"""
from __future__ import annotations

import logging
import sqlite3
from typing import Dict, List, Optional

import guru_catatan_dasar as catatan
import guru_jadwal_baca as baca
import guru_jadwal_http as jadwal_http
import guru_periksa_aturan as aturan
import guru_periksa_dasar as dasar
import guru_tugas_alih as alih
import guru_tugas_buat as gtb
import guru_tugas_dasar as tugas_dasar
import session_read_store

_log = logging.getLogger(__name__)
AWALAN_KELOMPOK = "klp_"
JENIS_MINI = "Mini Class"
JENIS_PRIVAT = "Private"


def jenis_pertemuan(pertemuan_ref: str) -> str:
    """Mini Class untuk kunci kelompok (`klp_`), selain itu Private."""
    return JENIS_MINI if pertemuan_ref.startswith(AWALAN_KELOMPOK) else JENIS_PRIVAT


def _waktu_selesai(sesi_ids: List[int]) -> Dict[int, Optional[str]]:
    """Waktu selesai latihan per sesi, dari latihan.db mode ro. Daftar kosong bila tak ada sesi."""
    if not sesi_ids:
        return {}
    tanda = ",".join("?" * len(sesi_ids))
    with jadwal_http._buka_belajar_baca() as kon:
        baris = kon.execute(f"SELECT id, selesai FROM sesi WHERE id IN ({tanda})", tuple(sesi_ids)).fetchall()
    return {b[0]: b[1] for b in baris}


def _soal_latihan(sesi_id: int) -> List[dict]:
    """Nomor dan status tiap soal. Hanya kolom hasil yang diproyeksikan; teks dan kunci dibuang di sini."""
    with jadwal_http._buka_belajar_baca() as kon:
        kon.row_factory = sqlite3.Row
        baris = session_read_store.isi_sesi(kon, sesi_id)
    return [{"nomor": b["nomor"], "status": aturan.status_soal(b["jawaban_id"], b["benar"])} for b in baris]


def soal_tinjauan(sesi_id: int) -> List[dict]:
    """K2 (sisi guru, 2 Des 2026): teks soal, jawaban anak, dan kunci dari jalur baca guru yang sudah ada.

    Fungsi ini sengaja terpisah dari `tinjauan_untuk_anak` — palang murid tidak memanggilnya dan kunci
    tidak pernah dirender ke sisi anak.
    """
    with jadwal_http._buka_belajar_baca() as kon:
        kon.row_factory = sqlite3.Row
        baris = session_read_store.isi_sesi(kon, sesi_id)
    return [{
        "nomor": int(b["nomor"]),
        "tanya": str(b["teks_soal"] or ""),
        "jawaban": str(b["jawaban"] if b["jawaban"] is not None else ""),
        "kunci": str(b["kunci"] or ""),
        "benar": aturan.status_soal(b["jawaban_id"], b["benar"]) == "benar",
    } for b in baris]


def _tugas_guru_tertaut(guru_akun: str, kini: str) -> List[dict]:
    """Tugas guru ini yang anaknya masih tertaut (invarian F), termasuk tugas guru lama yang berpindah kepadanya karena
    ganti guru permanen (`guru_tugas_alih`), terbaru dulu. Galat baca tugas melempar ke pemanggil."""
    tertaut = gtb.siswa_tertaut(guru_akun, kini)
    sendiri = [t for t in tugas_dasar.daftar_guru(guru_akun) if t["siswa_id"] in tertaut]
    return sorted(sendiri + alih.tugas_alihan(guru_akun, tertaut, kini), key=lambda t: t["id"], reverse=True)


def _baris_antrean(tugas: dict, tautan: dict, skor: dict, waktu: dict, nama: dict) -> dict:
    tautan_tugas = tautan[tugas["sesi_id"]]
    return {"sesi_id": tugas["sesi_id"], "nama": nama.get(tugas["siswa_id"], baca.PLACEHOLDER_NAMA),
            "jenis": jenis_pertemuan(tautan_tugas["pertemuan_ref"]), "pertemuan_ke": tautan_tugas["pertemuan_ke"],
            "benar": skor[tugas["sesi_id"]]["benar"], "total": skor[tugas["sesi_id"]]["total"],
            "selesai": waktu.get(tugas["sesi_id"])}


def antrean(guru_akun: str, kini: str) -> List[dict]:
    """Tugas pertemuan yang sudah selesai dikerjakan anak dan belum ditandai selesai diperiksa, tertua dulu.

    Tugas tanpa tautan pertemuan tidak masuk antrean (hanya tugas pertemuan yang diperiksa dari sini).
    """
    milik = _tugas_guru_tertaut(guru_akun, kini)
    tautan = dasar.tautan_per_sesi([t["sesi_id"] for t in milik])
    bertautan = [t for t in milik if t["sesi_id"] in tautan]
    skor = gtb.skor_sesi(bertautan)
    selesai = [t for t in bertautan if skor.get(t["sesi_id"], {}).get("selesai")]
    sudah = dasar.sudah_selesai_bulk([t["sesi_id"] for t in selesai])
    antre = [t for t in selesai if t["sesi_id"] not in sudah]
    waktu = _waktu_selesai([t["sesi_id"] for t in antre])
    nama = jadwal_http._nama_anak([t["siswa_id"] for t in antre])
    baris = [_baris_antrean(t, tautan, skor, waktu, nama) for t in antre]
    return sorted(baris, key=lambda b: (b["selesai"] or "", b["sesi_id"]))


def detail(guru_akun: str, sesi_id: int, kini: str) -> Optional[dict]:
    """Satu tugas milik guru beserta soal, skor, dan tinjauan. None bila bukan milik guru atau anaknya tak tertaut.

    `siswa_id` ada di hasil hanya untuk pemakaian pemanggil (menulis tinjauan); jangan dirender.
    """
    milik = [t for t in _tugas_guru_tertaut(guru_akun, kini) if t["sesi_id"] == sesi_id]
    if not milik:
        return None
    tugas = milik[0]
    skor = gtb.skor_sesi(milik).get(sesi_id)
    if skor is None:
        return None  # sesi dibatalkan atau yatim (tugas tertinggal setelah tautan gagal): 404 identik
    tautan = dasar.tautan_per_sesi([sesi_id]).get(sesi_id)
    return {
        "sesi_id": sesi_id,
        "siswa_id": tugas["siswa_id"],
        "nama": jadwal_http._nama_anak([tugas["siswa_id"]]).get(tugas["siswa_id"], baca.PLACEHOLDER_NAMA),
        "jenis": None if tautan is None else jenis_pertemuan(tautan["pertemuan_ref"]),
        "pertemuan_ke": None if tautan is None else tautan["pertemuan_ke"],
        "selesai": bool(skor["selesai"]),
        "waktu_selesai": _waktu_selesai([sesi_id]).get(sesi_id),
        "benar": skor["benar"],
        "total": skor["total"],
        "soal": _soal_latihan(sesi_id),
        "tinjauan": dasar.terkini(sesi_id),
        "sudah_diperiksa": dasar.sudah_selesai(sesi_id),
    }


def tinjauan_untuk_anak(siswa_id: int, sesi_id: int, *, path=None) -> List[dict]:
    """Soal yang ditandai dibahas dan komentarnya: `[{"nomor", "komentar"}]`.

    Kosong bila sesi bukan milik anak itu, guru belum menandai selesai, atau galat baca. Tanpa kunci, benar/salah,
    atau penanda internal.
    """
    try:
        milik = any(t["sesi_id"] == sesi_id for t in tugas_dasar.daftar_siswa(siswa_id))
        if not milik or not dasar.sudah_selesai(sesi_id, path=path):
            return []
        terkini = dasar.terkini(sesi_id, path=path)
    except (tugas_dasar.GalatTugas, catatan.GalatCatatanSesi, ValueError):
        _log.warning("tinjauan tugas tidak terbaca untuk anak")
        return []
    return [{"nomor": nomor, "komentar": v["komentar"]} for nomor, v in terkini.items() if v["bahas"]]
