"""Pengembalian dana Paket Belajar (kelas): catat refund dan efek jadwal dalam SATU transaksi admin-DB.

Keputusan pengguna 5 Des 2026: paket dicabut otomatis. Efek dalam satu transaksi:
* ledger `pengembalian_kelas` (append-only, lihat schema_pengembalian_kelas);
* status turunan `direfund` (kelas_status), sehingga akses Latihan Harian, akses guru, dan daftar yang membaca status
  berhenti otomatis;
* pertemuan order (Private) dengan mulai >= waktu berlaku dibatalkan; pertemuan lampau TIDAK disentuh;
* baris penempatan order (kursi Mini dan slot Private) DIHAPUS lewat `DELETE` langsung, bukan `lepas_penempatan`
  (yang menolak sesi Private yang sudah mulai dan menghapus sesinya). Snapshot kelompok dan guru disimpan di ledger
  lebih dulu, sehingga honor pertemuan lampau tetap dihitung (guru_honor_hitung).

Replay dengan operasi dan isi identik = no-op pada ledger; efek dijalankan ulang dengan waktu berlaku yang tersimpan.
Replay beda atau order sudah direfund = konflik (409).
"""
from __future__ import annotations

import re
from typing import Optional

import kelas_dasar as kd
import pesanan_dasar as d
import pesanan_refund_alasan as pra
import pengembalian_kelas_baca as pkb
import schema_pengembalian_kelas as spk
import schema_pesanan as sp

_POLA_OPERASI = re.compile(r"[A-Za-z0-9_-]{8,64}")
PESAN_KONFLIK = "refund kelas berbeda dengan catatan sebelumnya"
PESAN_BELUM_LUNAS = "order belum lunas; refund tidak dicatat"
PESAN_BELUM_DIPASANG = "pengembalian kelas belum dipasang"
KOLOM_BACA = ("operasi_id", "catatan_kode", "keterangan", "nominal", "berlaku", "dicatat_oleh", "dibuat")


def pastikan_terpasang(kon) -> None:
    """Fail-closed: sebelum dimigrasikan refund kelas ditolak tanpa menulis apa pun."""
    if not spk.terpasang(kon):
        raise d.PesananError(PESAN_BELUM_DIPASANG)


def catat_refund_kelas(kon, order_id, operasi_id, actor, catatan, sekarang, keterangan=None, nominal=None) -> dict:
    """Catat refund kelas (penuh bila `nominal` None, sebagian bila 1..tagihan-1) dan jalankan efek jadwal.

    Mengembalikan {order_id, operasi_id, status ('dicatat' | 'sudah_dicatat'), berlaku, pertemuan_dibatalkan,
    penempatan_dilepas}.
    """
    d.periksa_koneksi(kon)
    oid = kd.periksa_order_id(order_id)
    op = _periksa_operasi_id(operasi_id)
    aktor = d.periksa_pelaku(actor)
    kode = _periksa_kode(catatan)
    teks = pra.periksa(kode, keterangan)
    jumlah = _periksa_nominal(nominal)
    kini = kd.ke_baku(sekarang)
    pastikan_terpasang(kon)
    with d.tulis(kon):
        hasil = _catat(kon, oid, op, aktor, kode, teks, jumlah, kini)
    return hasil


def baca_refund_kelas(kon, order_id: str) -> Optional[dict]:
    """Catatan refund kelas order (dict kolom), atau None bila belum direfund / tabel belum ada."""
    if not spk.terpasang(kon):
        return None
    baris = kon.execute("SELECT %s FROM pengembalian_kelas WHERE order_id=?" % ",".join(KOLOM_BACA),
                        (order_id,)).fetchone()
    return None if baris is None else dict(zip(KOLOM_BACA, baris))


def tagihan_refund_kelas(kon, order_id: str) -> Optional[dict]:
    """Tagihan (nominal sebelum kode unik, setelah potongan deposit) dan jumlah yang dikembalikan, atau None."""
    baris = kon.execute("SELECT nominal FROM kelas_tagihan WHERE order_id=?", (order_id,)).fetchone()
    if baris is None:
        return None
    tagihan = int(baris[0])
    refund = baca_refund_kelas(kon, order_id)
    if refund is None:
        return {"tagihan": tagihan, "dikembalikan": 0, "penuh": False, "sudah_direfund": False}
    penuh = refund["nominal"] is None
    dikembalikan = tagihan if penuh else int(refund["nominal"])
    return {"tagihan": tagihan, "dikembalikan": dikembalikan, "penuh": penuh, "sudah_direfund": True}


def batalkan_pertemuan_mendatang(kon, order_id: str, berlaku: str, aktor: str) -> int:
    """Batalkan pertemuan order dengan mulai >= berlaku. Hanya baris dengan order_id (Mini tidak punya), tanpa jejak lain."""
    cur = kon.execute(
        "UPDATE jadwal_pertemuan SET dibatalkan=1,diubah=?,diubah_oleh=? "
        "WHERE order_id=? AND mulai>=? AND dibatalkan=0", (berlaku, aktor, order_id, berlaku))
    return cur.rowcount


def lepas_penempatan_order(kon, order_id: str) -> int:
    """Hapus baris penempatan order dan kembalikan jumlah baris yang dihapus (0 bila tidak ada).

    Hanya `jadwal_penempatan`; sesi Private tetap sebagai riwayat dan honor lampau dibaca dari snapshot.
    """
    return kon.execute("DELETE FROM jadwal_penempatan WHERE order_id=?", (order_id,)).rowcount


def _penempatan_order(kon, order_id: str) -> tuple:
    """(kelompok_id, guru_id) penempatan order saat ini; (None, None) bila belum ditempatkan."""
    baris = kon.execute("SELECT kelompok_id, guru_id FROM jadwal_penempatan WHERE order_id=?",
                        (order_id,)).fetchone()
    return (None, None) if baris is None else (baris[0], baris[1])


def _catat(kon, oid, op, aktor, kode, teks, jumlah, kini) -> dict:
    lama = baca_refund_kelas(kon, oid)
    if lama is not None:
        return _ulang(kon, oid, lama, (op, kode, teks, jumlah), aktor)
    if kon.execute("SELECT 1 FROM pengembalian_kelas WHERE operasi_id=?", (op,)).fetchone() is not None:
        raise d.PesananKonflik(PESAN_KONFLIK)
    tagihan = _tagihan_lunas(kon, oid)
    if jumlah is not None and jumlah >= tagihan:
        raise d.PesananDataTidakSah("nominal refund harus kurang dari tagihan")
    kelompok_id, guru_id = _penempatan_order(kon, oid)
    kon.execute(
        "INSERT INTO pengembalian_kelas(operasi_id,order_id,catatan_kode,keterangan,nominal,berlaku,dicatat_oleh,dibuat,"
        "kelompok_id,guru_id) VALUES(?,?,?,?,?,?,?,?,?,?)",
        (op, oid, kode, teks, jumlah, kini, aktor, kini, kelompok_id, guru_id))
    dibatalkan = batalkan_pertemuan_mendatang(kon, oid, kini, aktor)
    dilepas = lepas_penempatan_order(kon, oid)
    return _hasil(oid, op, "dicatat", kini, dibatalkan, dilepas)


def _ulang(kon, oid, lama, isi, aktor) -> dict:
    if (lama["operasi_id"], lama["catatan_kode"], lama["keterangan"], lama["nominal"]) != (isi[0], isi[1], isi[2], isi[3]):
        raise d.PesananKonflik(PESAN_KONFLIK)
    dibatalkan = batalkan_pertemuan_mendatang(kon, oid, lama["berlaku"], aktor)
    dilepas = lepas_penempatan_order(kon, oid)
    return _hasil(oid, lama["operasi_id"], "sudah_dicatat", lama["berlaku"], dibatalkan, dilepas)


def _tagihan_lunas(kon, oid) -> int:
    baris = kon.execute("SELECT nominal FROM kelas_tagihan WHERE order_id=?", (oid,)).fetchone()
    if baris is None:
        raise d.PesananTidakDitemukan()
    lunas = kon.execute("SELECT 1 FROM kelas_verifikasi WHERE order_id=? AND keputusan='setuju'", (oid,)).fetchone()
    if lunas is None:
        raise d.PesananKonflik(PESAN_BELUM_LUNAS)
    return int(baris[0])


def _hasil(oid, op, status, berlaku, dibatalkan, dilepas) -> dict:
    return {"order_id": oid, "operasi_id": op, "status": status, "berlaku": berlaku,
            "pertemuan_dibatalkan": dibatalkan, "penempatan_dilepas": dilepas}


def _periksa_operasi_id(nilai) -> str:
    if type(nilai) is not str or _POLA_OPERASI.fullmatch(nilai) is None:
        raise d.PesananDataTidakSah("operasi_id refund tidak sah")
    return nilai


def _periksa_kode(nilai) -> str:
    if nilai not in sp.CATATAN_REFUND:
        raise d.PesananDataTidakSah("alasan refund tidak sah")
    return nilai


def _periksa_nominal(nilai) -> Optional[int]:
    if nilai is None:
        return None
    if type(nilai) is not int or nilai <= 0:
        raise d.PesananDataTidakSah("nominal refund tidak sah")
    return nilai
