"""Pembacaan item notifikasi in-app Panel Guru (Fase 6)."""
from __future__ import annotations

from typing import List

import guru_honor_dasar as hd
import guru_izin
import guru_notifikasi_dasar as nd
import guru_pengganti_tawar as gpt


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
