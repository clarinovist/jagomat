"""Aturan lencana dan "paket selesai" Ruang Anak les (1d). Murni kecuali `beri_lencana` (tulis lencana_anak).

Satu detektor paket selesai dipakai layar Paket selesai, kartu perjalanan, dan (nanti) cek ulang Fase 2: lunas order
tetap AKTIF selamanya, jadi "selesai" diturunkan dari pertemuan: pertemuan ke-8 ada, semua pertemuan yang tidak
dibatalkan sudah mulai, dan pertemuan terakhir sudah berakhir (mulai + menit).

Lencana per paket:
- Jagoan Rajin: paket selesai, hadir di SEMUA pertemuan, dan semua tugas pertemuan paket itu sudah dikirim.
- Selalu Tepat Waktu: paket selesai, minimal satu tugas bertenggat, dan semua tugas bertenggat dikirim sebelum tenggat.
Waktu kirim `sesi.selesai` disimpan WIB lokal (`datetime('now','+7 hours')`, "YYYY-MM-DD HH:MM:SS"), tenggat disimpan
UTC baku ("YYYY-MM-DDTHH:MM:SS"): keduanya dinormalkan ke datetime UTC sebelum dibandingkan.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict, List, Optional

import guru_pertemuan_aturan as pertemuan
import lencana_anak
import tugas_anak_baca as tab

HADIR = "hadir"
SELISIH_WIB = timedelta(hours=7)
MENIT_BAWAAN = 90
NAMA = {lencana_anak.RAJIN: "Jagoan Rajin", lencana_anak.TEPAT_WAKTU: "Selalu Tepat Waktu"}
SYARAT = {lencana_anak.RAJIN: "Hadir dan kirim tugas di semua pertemuan satu paket.",
          lencana_anak.TEPAT_WAKTU: "Kirim semua tugas satu paket sebelum tenggat."}
MATERI_MIN_PERSEN = 80


def lencana_materi(tugas_paket: List[dict]) -> List[dict]:
    """Lencana materi yang pantas: semua tugas satu topik sudah dikirim dan total benar >= 80% soal topik itu.

    Dihitung dari data tugas yang ada (tanpa tabel/penanda baru). Topik tanpa tugas selesai tidak pernah dapat lencana.
    """
    kelompok = {}
    for tugas in tugas_paket:
        kunci = tugas.get("topik") or tugas.get("label")
        if not kunci:
            continue
        baris = kelompok.setdefault(kunci, {"label": tugas.get("label") or kunci, "tugas": 0, "selesai": 0,
                                           "benar": 0, "total": 0})
        baris["tugas"] += 1
        if tugas.get("selesai"):
            baris["selesai"] += 1
            baris["benar"] += int(tugas.get("benar") or 0)
            baris["total"] += int(tugas.get("jumlah") or 0)
    hasil = []
    for kunci, baris in kelompok.items():
        if baris["selesai"] != baris["tugas"] or baris["total"] < 1:
            continue
        if baris["benar"] * 100 < MATERI_MIN_PERSEN * baris["total"]:
            continue
        hasil.append({"kode": kunci, "label": baris["label"], "benar": baris["benar"], "total": baris["total"]})
    return sorted(hasil, key=lambda x: x["label"])


def nama(kode: str) -> str:
    """Nama lencana dari Pengaturan les admin; bawaan NAMA."""
    import pengaturan_les
    kunci = {lencana_anak.RAJIN: "nama_lencana_rajin", lencana_anak.TEPAT_WAKTU: "nama_lencana_tepat"}.get(kode)
    return NAMA[kode] if kunci is None else str(pengaturan_les.nilai(kunci))


def _utc_baku(teks: str) -> datetime:
    return datetime.strptime(teks, pertemuan.FORMAT_WAKTU)


def waktu_kirim_utc(selesai_wib: Optional[str]) -> Optional[datetime]:
    """`sesi.selesai` (WIB lokal, spasi atau T) -> datetime UTC. Kosong/rusak -> None."""
    if not selesai_wib:
        return None
    try:
        return datetime.strptime(selesai_wib.replace("T", " ")[:19], "%Y-%m-%d %H:%M:%S") - SELISIH_WIB
    except ValueError:
        return None


def tepat_waktu(tugas: dict) -> Optional[bool]:
    """True/False untuk tugas terkirim yang bertenggat pertemuan; None bila belum dikirim atau tanpa tenggat."""
    if not tugas["selesai"] or not tugas.get("tenggat_waktu"):
        return None
    kirim = waktu_kirim_utc(tugas.get("dikirim"))
    if kirim is None:
        return None
    return kirim <= _utc_baku(tugas["tenggat_waktu"])


def paket_selesai(titik: List[dict], kini: str) -> bool:
    """Pertemuan ke-8 ada, semua sudah mulai, dan pertemuan terakhir sudah berakhir pada `kini` (UTC baku)."""
    if not titik or not any(t["ke"] == pertemuan.PERTEMUAN_KE_MAKS for t in titik):
        return False
    if not all(t["sudah_mulai"] for t in titik):
        return False
    akhir = max(titik, key=lambda t: t["mulai"])
    berakhir = _utc_baku(akhir["mulai"]) + timedelta(minutes=int(akhir.get("menit") or MENIT_BAWAAN))
    return berakhir <= _utc_baku(kini)


def nilai_paket(titik: List[dict], tugas_paket: List[dict], kini: str) -> dict:
    """Ringkasan satu paket untuk layar anak: hadir, tugas, bintang, status selesai, lencana yang pantas diraih."""
    berlalu = [t for t in titik if t["sudah_mulai"]]
    hadir = sum(1 for t in berlalu if t["hadir"] == HADIR)
    terkirim = [t for t in tugas_paket if t["selesai"]]
    bertenggat = [t for t in tugas_paket if t.get("tenggat_waktu")]
    selesai = paket_selesai(titik, kini)
    lencana = []
    if selesai and hadir == len(titik) and len(terkirim) == len(tugas_paket):
        lencana.append(lencana_anak.RAJIN)
    if selesai and bertenggat and all(tepat_waktu(t) for t in bertenggat):
        lencana.append(lencana_anak.TEPAT_WAKTU)
    absen = any(t["hadir"] not in (None, HADIR) for t in berlalu)
    return {"jumlah": len(titik), "berlalu": len(berlalu), "hadir": hadir, "tugas": len(tugas_paket),
            "tugas_terkirim": len(terkirim), "bintang": tab.total_bintang(tugas_paket), "selesai": selesai,
            "lencana": lencana, "lencana_materi": lencana_materi(tugas_paket),
            "rajin_mungkin": not absen and not selesai, "sisa_rajin": max(0, len(titik) - hadir)}


def beruntun_tepat(daftar: List[dict]) -> int:
    """Berapa tugas bertenggat terakhir (urut waktu kirim, terbaru dulu) yang dikirim tepat waktu berturut-turut."""
    dinilai = [(waktu_kirim_utc(t.get("dikirim")), tepat_waktu(t)) for t in daftar]
    urut = sorted(((w, ok) for w, ok in dinilai if w is not None and ok is not None), key=lambda x: x[0], reverse=True)
    jumlah = 0
    for _, ok in urut:
        if not ok:
            break
        jumlah += 1
    return jumlah


def tugas_paket(daftar: List[dict], id_awal: str) -> List[dict]:
    return [t for t in daftar if tab.milik_paket(t, id_awal)]


def beri_lencana(kon_belajar, siswa_id: int, order_id: str, nilai: dict) -> int:
    """Catat lencana paket yang pantas (append-only, idempoten). Tanpa lencana = tanpa tulis."""
    return lencana_anak.catat(kon_belajar, siswa_id, nilai["lencana"], order_id)


def koleksi(kon_belajar, siswa_id: int) -> Dict[str, int]:
    """`{kode: berapa kali}` lencana permanen anak ini lintas paket."""
    return lencana_anak.jumlah_per_kode(kon_belajar, siswa_id)
