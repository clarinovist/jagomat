"""Pembacaan item notifikasi in-app Panel Guru (Fase 6)."""
from __future__ import annotations

from typing import List

import guru_honor_dasar as hd
import guru_izin
import guru_notifikasi_dasar as nd
import guru_pengganti_tawar as gpt
import pengganti_cek


def daftar_notifikasi(guru_id: str, *, path_notif=None, path_tawar=None,
                      path_izin=None, path_honor=None) -> List[dict]:
    """Kumpulkan notifikasi untuk `guru_id` dengan penanda `dibaca`."""
    if not nd.aktif():
        return []
    sudah_baca = nd.kunci_dibaca(guru_id, path=path_notif)
    items: List[dict] = []

    try:
        for t in gpt.tawaran_untuk_guru(guru_id, path=path_tawar):
            if t["status"] == gpt.STATUS_DITAWARKAN:
                k = f"tawar:{t['id']}"
                items.append({
                    "kunci": k,
                    "judul": "Tawaran kelas pengganti baru",
                    "tautan": "/guru",
                    "dibaca": k in sudah_baca,
                })
    except Exception:  # noqa: BLE001
        pass

    try:
        for iz in guru_izin.izin_guru(guru_id, path=path_izin):
            if iz.status in (guru_izin.PUTUSAN_SETUJU, guru_izin.PUTUSAN_TOLAK):
                k = f"izin:{iz.id}:{iz.status}"
                label = "disetujui" if iz.status == guru_izin.PUTUSAN_SETUJU else "ditolak"
                items.append({
                    "kunci": k,
                    "judul": f"Izin tanggal {iz.tanggal} {label}",
                    "tautan": "/guru/jadwal-tetap",
                    "dibaca": k in sudah_baca,
                })
    except Exception:  # noqa: BLE001
        pass

    for st in nd.serah_terima_untuk_guru(guru_id, path=path_notif):
        k = f"serah:{st['id']}"
        items.append({
            "kunci": k,
            "judul": "Ringkasan serah terima murid baru",
            "tautan": f"/guru/murid/{st['order_id']}",
            "dibaca": bool(st["dibaca_pada"]) or (k in sudah_baca),
        })

    try:
        for h in hd.riwayat_bayar_guru(guru_id, path=path_honor):
            if h["status"] == "dibayar":
                k = f"honor:{h['periode']}"
                items.append({
                    "kunci": k,
                    "judul": f"Honor periode {h['periode']} sudah dibayar",
                    "tautan": f"/guru/honor?periode={h['periode']}",
                    "dibaca": k in sudah_baca,
                })
    except Exception:  # noqa: BLE001
        pass

    return items


BATAS_BELUM_DIBUKA_MENIT = 24 * 60  # murid baru yang belum dibuka guru selama ini tampil di Hari ini (T4c, 4c-3)


def murid_baru_belum_dibuka(guru_ids, kini_baku: str, *, path=None) -> List[dict]:
    """Serah terima terbit yang belum dibuka guru lebih dari `BATAS_BELUM_DIBUKA_MENIT` menit (waktu baku UTC naif).

    "Dibuka" dihitung dari dua sumber, seperti `daftar_notifikasi`: `dibaca_pada` di serah terima ATAU kunci
    `serah:<id>` di penanda baca guru. Sakelar `notifikasi_guru_aktif` mati berarti tidak ada yang dibaca.
    """
    if not nd.aktif():
        return []
    hasil: List[dict] = []
    for guru_id in guru_ids:
        dibuka = nd.kunci_dibaca(guru_id, path=path)
        for serah in nd.serah_terima_untuk_guru(guru_id, path=path):
            if serah["dibaca_pada"] or f"serah:{serah['id']}" in dibuka:
                continue
            if pengganti_cek.menit_sejak(serah["dibuat"], kini_baku) >= BATAS_BELUM_DIBUKA_MENIT:
                hasil.append(serah)
    return hasil
