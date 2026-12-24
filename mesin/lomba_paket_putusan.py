"""Sisi admin Paket Lomba: antrean bukti, detail, setujui/tolak, dan uang kembali. Tanpa HTTP.

Setujui dan uang kembali menulis ledger DAN menyelaraskan Mode Lomba (`lomba_paket_akses.selaraskan`) dalam satu
transaksi, jadi tidak ada keadaan "lunas tetapi belum aktif" atau "direfund tetapi masih aktif" karena proses terputus.
Keputusan hanya sah atas bukti terbaru yang dilihat admin.
"""
from __future__ import annotations

import sqlite3
from typing import Optional

import harian_langganan_dasar as h
import harian_refund
import lomba_paket_akses as akses
import lomba_paket_dasar as dasar
import pembayaran_lanjutan_buka as lanjut
import pesanan_dasar as d
import pesanan_refund_alasan as refund_alasan
import schema_lomba_paket as sk

_KOLOM_BUKTI = ("id", "diunggah", "mime", "ukuran")


def antrean(kon, sekarang) -> tuple:
    """Order menunggu verifikasi, terlama dulu: {order_id, siswa_id, nominal, diunggah}."""
    d.periksa_koneksi(kon)
    h.ke_baku(sekarang)
    return tuple({k: b[k] for k in ("order_id", "siswa_id", "nominal", "diunggah")} for b in kon.execute(
        "SELECT o.id AS order_id,o.siswa_id,t.nominal_transfer AS nominal,"
        "(SELECT MAX(b.diunggah) FROM lombapaket_bukti b WHERE b.order_id=o.id) AS diunggah "
        "FROM lombapaket_order o JOIN lombapaket_tagihan t ON t.order_id=o.id "
        "WHERE NOT %s AND %s ORDER BY diunggah,o.id" % (sk.SQL_SUDAH_LUNAS, sk.SQL_BELUM_DIPUTUSKAN)))


def _order(kon, order_id: str):
    return kon.execute("SELECT o.*,t.nominal_transfer AS nominal,e.nama AS event,e.tanggal AS tanggal,"
                       "e.status AS status_event FROM lombapaket_order o JOIN lombapaket_tagihan t ON t.order_id=o.id "
                       "JOIN lomba_event e ON e.id=o.event_id WHERE o.id=?", (order_id,)).fetchone()


def _bukti(kon, order_id: str) -> tuple:
    """Bukti dengan keadaan `dihapus` (retensi), `diputuskan`, atau `menunggu`."""
    return tuple({**{k: b[k] for k in _KOLOM_BUKTI},
                  "keadaan": "dihapus" if b["dihapus"] else ("diputuskan" if b["id"] <= b["hingga"] else "menunggu")}
                 for b in kon.execute(
        "SELECT b.*,x.dihapus AS dihapus,COALESCE((SELECT MAX(v.bukti_hingga_id) FROM lombapaket_verifikasi v "
        "WHERE v.order_id=b.order_id),0) AS hingga FROM lombapaket_bukti b "
        "LEFT JOIN lombapaket_bukti_hapus x ON x.bukti_id=b.id WHERE b.order_id=? ORDER BY b.id", (order_id,)))


def detail(kon, order_id: str, sekarang) -> Optional[dict]:
    """Detail satu order untuk admin, atau None bila tak ada. `akan_aktif` = Mode Lomba menyala bila lunas hari ini."""
    d.periksa_koneksi(kon)
    dasar.periksa_order_id(order_id)
    kini = h.ke_baku(sekarang)
    order = _order(kon, order_id)
    if order is None:
        return None
    fakta = dasar.fakta_order(kon, order_id)
    keputusan = tuple(dict(k) for k in kon.execute(
        "SELECT keputusan,alasan,dibuat FROM lombapaket_verifikasi WHERE order_id=? ORDER BY id", (order_id,)))
    refund = kon.execute("SELECT nominal FROM lombapaket_refund WHERE order_id=?", (order_id,)).fetchone()
    return {"order_id": order_id, "siswa_id": order["siswa_id"], "event_id": order["event_id"], "event": order["event"],
            "tanggal": order["tanggal"], "jenis": order["jenis"], "paket": order["nama"],
            "pertemuan": order["pertemuan"], "rupiah": order["rupiah"], "nominal": order["nominal"],
            "dibuat": order["dibuat"], "kedaluwarsa": order["kedaluwarsa"],
            "status": dasar.status_dari(order, fakta, kini), "bukti": _bukti(kon, order_id), "keputusan": keputusan,
            "bukti_terakhir_id": fakta.bukti_terakhir_id, "refund_nominal": refund["nominal"] if refund else None,
            "akan_aktif": order["status_event"] == "aktif"
            and (order["tanggal"] is None or order["tanggal"] >= dasar.hari_wib(kini))}


def bukti_meta(kon, bukti_id) -> Optional[dict]:
    """{berkas, mime, ukuran} untuk pratinjau admin, atau None."""
    d.periksa_koneksi(kon)
    d.periksa_bilangan(bukti_id, "bukti_id")
    baris = kon.execute("SELECT berkas,mime,ukuran FROM lombapaket_bukti WHERE id=?", (bukti_id,)).fetchone()
    return None if baris is None else dict(baris)


def _putuskan(kon, order_id, admin_id, keputusan, alasan, sekarang, bukti_dilihat) -> Optional[dict]:
    d.periksa_koneksi(kon)
    dasar.periksa_order_id(order_id)
    d.periksa_pelaku(admin_id)
    d.periksa_bilangan(bukti_dilihat, "bukti_dilihat")
    kini = h.ke_baku(sekarang)
    with d.tulis(kon):
        order = _order(kon, order_id)
        if order is None:
            raise d.PesananTidakDitemukan()
        fakta = dasar.fakta_order(kon, order_id)
        if dasar.status_dari(order, fakta, kini) != dasar.STATUS_MENUNGGU or bukti_dilihat != fakta.bukti_terakhir_id:
            raise dasar.BeliKonflik("order tidak menunggu verifikasi atau bukti berubah sejak dilihat")
        try:
            verifikasi_id = kon.execute(
                "INSERT INTO lombapaket_verifikasi(order_id,keputusan,admin_id,alasan,bukti_hingga_id,dibuat) "
                "VALUES(?,?,?,?,?,?)", (order_id, keputusan, admin_id, alasan, bukti_dilihat, kini)).lastrowid
        except sqlite3.IntegrityError:
            raise dasar.BeliKonflik("keputusan bentrok dengan catatan yang ada") from None
        if keputusan == h.KEPUTUSAN_SETUJU:
            akses.selaraskan(kon, order["siswa_id"], kini)
            return None
        status = dasar.status_dari(order, dasar.fakta_order(kon, order_id), kini)
        return {"status": status, "lanjutan": lanjut.buka_lomba(kon, order_id, verifikasi_id, kini)}


def setujui(kon, order_id, admin_id, sekarang, *, bukti_dilihat) -> None:
    """Lunas + Mode Lomba menyala dalam satu transaksi. Event yang sudah lewat/arsip tetap bisa lunas, tanpa menyala."""
    _putuskan(kon, order_id, admin_id, h.KEPUTUSAN_SETUJU, None, sekarang, bukti_dilihat)


def tolak(kon, order_id, admin_id, alasan, sekarang, *, bukti_dilihat) -> dict:
    """Tolak bukti. Jendela sudah lewat: dibuka order lanjutan 24 jam bila bisa. Mengembalikan {status, lanjutan}."""
    return _putuskan(kon, order_id, admin_id, h.KEPUTUSAN_TOLAK, h.alasan_sah(alasan), sekarang, bukti_dilihat)


# --- uang kembali -------------------------------------------------------------------------------

def rupiah_order(kon, order_id: str) -> int:
    baris = kon.execute("SELECT rupiah FROM lombapaket_order WHERE id=?", (order_id,)).fetchone()
    if baris is None:
        raise d.PesananTidakDitemukan()
    return baris[0]


def catat_refund(kon, order_id, operasi_id, actor, catatan, sekarang, keterangan=None, nominal=None) -> dict:
    """Catat uang kembali satu order lunas; Mode Lomba berhenti di transaksi yang sama (P-e). Riwayat latihan tetap.

    `nominal` None = penuh, 1..tagihan-1 = sebagian. Pengulangan identik = {baru: False}; isi berbeda = PesananKonflik.
    """
    d.periksa_koneksi(kon)
    dasar.periksa_order_id(order_id)
    d.periksa_pelaku(actor)
    catatan = harian_refund._periksa_catatan(catatan)
    teks = refund_alasan.periksa(catatan, keterangan)
    operasi = harian_refund._periksa_operasi(operasi_id)
    kini = h.ke_baku(sekarang)
    with d.tulis(kon):
        sebagian = harian_refund.periksa_nominal(nominal, rupiah_order(kon, order_id))
        ada = kon.execute("SELECT operasi_id,catatan_kode,keterangan,nominal FROM lombapaket_refund WHERE order_id=?",
                          (order_id,)).fetchone()
        if ada is not None:
            return harian_refund._replay(ada, operasi, catatan, teks, sebagian)
        if not dasar.fakta_order(kon, order_id).lunas:
            raise d.PesananKonflik("order paket lomba belum lunas")
        try:
            kon.execute("INSERT INTO lombapaket_refund(order_id,operasi_id,catatan_kode,keterangan,nominal,dicatat_oleh,"
                        "dibuat) VALUES(?,?,?,?,?,?,?)", (order_id, operasi, catatan, teks, sebagian, actor, kini))
        except sqlite3.IntegrityError:
            raise d.PesananKonflik("catatan uang kembali bentrok dengan catatan yang ada") from None
        siswa_id = kon.execute("SELECT siswa_id FROM lombapaket_order WHERE id=?", (order_id,)).fetchone()[0]
        akses.selaraskan(kon, siswa_id, kini)
    return {"status": dasar.STATUS_DIREFUND, "baru": True}
