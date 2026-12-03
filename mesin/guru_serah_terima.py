"""Penyusunan draf otomatis & pembacaan Ringkasan Serah Terima Murid K8 (Fase 6)."""
from __future__ import annotations

from typing import Optional

import guru_catatan_dasar as cat_dasar
import guru_murid_baca as murid_baca
import guru_notifikasi_dasar as nd
import serah_terima_format as sf


def susun_draf(kon_jadwal, kon_kelas, kon_belajar, order_id: str) -> Optional[dict]:
    """Kembalikan dict `{order_id, siswa_id, nama, guru_asal, draf_teks}` atau None jika order tak ada."""
    ro = kon_kelas.execute("SELECT id, siswa_id FROM kelas_order WHERE id=?", (order_id,)).fetchone()
    if ro is None:
        return None
    sid = int(ro["siswa_id"])
    rs = kon_belajar.execute("SELECT nama FROM siswa WHERE id=?", (sid,)).fetchone()
    nama = rs["nama"] if rs else "Murid"

    pen = kon_jadwal.execute("SELECT guru_id FROM jadwal_penempatan WHERE order_id=?", (order_id,)).fetchone()
    guru_asal = pen["guru_id"] if pen else ""

    peta = murid_baca._peta(kon_belajar, sid)
    lemah = ", ".join(list(peta["urutan"])[:3]) if peta and peta.get("urutan") else "Belum ada catatan topik lemah"
    terakhir = cat_dasar.terkirim_terakhir(sid)
    cat_teks = (terakhir.get("catatan") if terakhir else None) or "Belum ada catatan sesi terkirim"

    selesai = kon_jadwal.execute(
        "SELECT COUNT(*) FROM jadwal_pertemuan WHERE order_id=? AND dibatalkan=0", (order_id,)
    ).fetchone()[0]

    bagian = {
        "latih": lemah,
        "cara": cat_teks,
        "lanjut": f"Total sesi terjadwal: {int(selesai)} pertemuan.",
    }
    draf = sf.gabung(bagian)
    return {
        "order_id": order_id,
        "siswa_id": sid,
        "nama": nama,
        "guru_asal": guru_asal,
        "draf_teks": draf,
    }


def untuk_guru_order(guru_id: str, order_id: str, *, path=None) -> Optional[dict]:
    """K8: hanya guru_tujuan yang boleh melihat ringkasan serah terima terbit untuk `order_id`."""
    if not nd.aktif():
        return None
    st = nd.ambil_serah_terima_order(order_id, path=path)
    if st is None or st["status"] != "terbit" or st["guru_tujuan"] != guru_id:
        return None
    return st
