"""Momen pembayaran dan masa paket (baca saja): kelas, Latihan Harian, lomba, dan Peta.

Status order selalu memakai turunan resmi modul produknya, jadi batal, kedaluwarsa, menunggu verifikasi, dan lanjutan
penolakan tidak dianggap tagihan. Tabel yang belum ada (DB lama) = tanpa momen. Akses yang uangnya dikembalikan tidak
menghasilkan momen masa paket. Semua kueri dibatasi `JENDELA_HARI` terakhir.
"""
from __future__ import annotations

from types import MappingProxyType
from typing import Iterator, List

import harian_langganan_akses
import harian_langganan_dasar as h
import harian_langganan_store
import kelas_dasar
import kelas_masa
import kelas_status
import lomba_paket_dasar
import pengembalian_kelas_baca
import pesanan_dasar as d
import pesanan_status
import surel_ortu_dasar as dasar
from surel_ortu_dasar import Momen, geser

JENDELA_HARI = 5
JEDA_TAGIHAN_MENIT = 30  # tagihan yang langsung dibayar tidak perlu dikabari

_SQL_ORDER = "SELECT %s FROM %s WHERE dibuat >= ? AND dibuat <= ?"
_SQL_PUTUSAN = ("SELECT v.id AS id, v.keputusan AS keputusan, v.dibuat AS dibuat, o.siswa_id AS siswa_id "
                "FROM {v}_verifikasi v JOIN {o}_order o ON o.{kunci} = v.order_id "
                "WHERE v.dibuat >= ? AND v.dibuat <= ?")


def ada_tabel(kon, *nama: str) -> bool:
    return all(kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (n,)).fetchone()
               is not None for n in nama)


def _sejak(kini: str) -> str:
    return geser(kini, hari=-JENDELA_HARI)


def _order_baru(kon, tabel: str, kolom: str, kini: str) -> list:
    """Order dalam jendela yang umurnya sudah melewati jeda tagihan."""
    batas = (_sejak(kini), geser(kini, menit=-JEDA_TAGIHAN_MENIT))
    return kon.execute(_SQL_ORDER % (kolom, tabel), batas).fetchall()


def _tagihan(produk: str, order_id: str, siswa_id: int, dibuat: str) -> Momen:
    return Momen("%s:%s:%s" % (dasar.JENIS_TAGIHAN, produk, order_id), dasar.JENIS_TAGIHAN, produk, int(siswa_id),
                 geser(dibuat, menit=JEDA_TAGIHAN_MENIT))


def _putusan(kon, produk: str, kini: str, ledger: str, *, order: str = "", kunci: str = "id") -> List[Momen]:
    """Satu momen per baris keputusan admin atas bukti transfer (`{ledger}_verifikasi`)."""
    order = order or ledger
    if not ada_tabel(kon, order + "_order", ledger + "_verifikasi"):
        return []
    sql = _SQL_PUTUSAN.format(v=ledger, o=order, kunci=kunci)
    hasil = []
    for b in kon.execute(sql, (_sejak(kini), kini)).fetchall():
        jenis = dasar.JENIS_BUKTI_SETUJU if b["keputusan"] == h.KEPUTUSAN_SETUJU else dasar.JENIS_BUKTI_TOLAK
        hasil.append(Momen("bukti:%s:%d" % (produk, b["id"]), jenis, produk, int(b["siswa_id"]), b["dibuat"]))
    return hasil


def _masa(produk: str, siswa_id: int, berakhir: str, kini: str) -> Iterator[Momen]:
    """`segera_habis` bila sisa 1..HARI_PENGINGAT, `habis` bila sudah lewat dalam jendela."""
    sisa = h.sisa_hari(berakhir, kini)
    if sisa > h.HARI_PENGINGAT or (sisa == 0 and berakhir < _sejak(kini)):
        return
    jenis = dasar.JENIS_HABIS if sisa == 0 else dasar.JENIS_SEGERA_HABIS
    pada = berakhir if sisa == 0 else geser(berakhir, hari=-h.HARI_PENGINGAT)
    tanggal = h.tanggal_wib(berakhir).isoformat()
    yield Momen("%s:%s:%d:%s" % (jenis, produk, siswa_id, berakhir[:10]), jenis, produk, siswa_id, pada,
                MappingProxyType({"tanggal": tanggal}))


def _rentang_masa(kini: str) -> tuple:
    return _sejak(kini), geser(kini, hari=h.HARI_PENGINGAT)


# ── Paket les (admin-control.db) ────────────────────────────────────────


def kelas_tagihan(kon, kini: str) -> List[Momen]:
    if not ada_tabel(kon, "kelas_order", "kelas_bukti", "kelas_verifikasi"):
        return []
    hasil = []
    for order in _order_baru(kon, "kelas_order", kelas_status.KOLOM_ORDER + ",siswa_id AS anak", kini):
        status = kelas_status.status_dari(order, kelas_status.fakta_order(kon, order["id"]), kini)
        if status == kelas_dasar.STATUS_BELUM_BAYAR:
            hasil.append(_tagihan(dasar.PRODUK_KELAS, order["id"], order["anak"], order["dibuat"]))
    return hasil


def kelas_bukti(kon, kini: str) -> List[Momen]:
    return _putusan(kon, dasar.PRODUK_KELAS, kini, "kelas")


def _kelas_direfund(kon, siswa_id: int, berakhir: str) -> bool:
    direfund = pengembalian_kelas_baca.order_direfund(kon)
    return any(b["order_id"] in direfund for b in kon.execute(
        "SELECT order_id FROM kelas_akses WHERE siswa_id = ? AND berakhir = ?", (siswa_id, berakhir)))


def _kelas_masa_akun(kon, akun_id: str, siswa_id: int, kini: str) -> Iterator[Momen]:
    """Aturan masa milik banner perpanjang (`kelas_masa`): paket yang sedang diperpanjang atau kalah akhir dilewati."""
    akhir_anak = kon.execute("SELECT MAX(berakhir) FROM kelas_akses WHERE siswa_id = ?", (siswa_id,)).fetchone()[0]
    for masa in kelas_masa.masa_paket_anak(kon, akun_id, siswa_id, kini):
        if masa.berakhir == akhir_anak and not _kelas_direfund(kon, siswa_id, masa.berakhir):
            yield from _masa(dasar.PRODUK_KELAS, siswa_id, masa.berakhir, kini)


def kelas_habis(kon, kini: str) -> List[Momen]:
    if not ada_tabel(kon, "kelas_order", "kelas_akses", "kelas_bukti", "kelas_verifikasi"):
        return []
    pasangan = kon.execute(
        "SELECT DISTINCT o.akun_id AS akun_id, a.siswa_id AS siswa_id FROM kelas_akses a "
        "JOIN kelas_order o ON o.id = a.order_id WHERE a.berakhir >= ? AND a.berakhir <= ?",
        _rentang_masa(kini)).fetchall()
    return list({m.kunci: m for p in pasangan
                 for m in _kelas_masa_akun(kon, p["akun_id"], int(p["siswa_id"]), kini)}.values())


# ── Latihan Harian (latihan.db) ─────────────────────────────────────────

_TABEL_HARIAN = ("harian_order", "harian_tagihan", "harian_bukti", "harian_verifikasi", "harian_refund")


def harian_tagihan(kon, kini: str) -> List[Momen]:
    if not ada_tabel(kon, *_TABEL_HARIAN):
        return []
    hasil = []
    for order in _order_baru(kon, "harian_order", "id, siswa_id, dibuat, kedaluwarsa", kini):
        fakta = harian_langganan_store.fakta_order(kon, order["id"])
        if harian_langganan_store.status_dari(order, fakta, kini) == h.STATUS_BELUM_BAYAR:
            hasil.append(_tagihan(dasar.PRODUK_HARIAN, order["id"], order["siswa_id"], order["dibuat"]))
    return hasil


def harian_bukti(kon, kini: str) -> List[Momen]:
    return _putusan(kon, dasar.PRODUK_HARIAN, kini, "harian")


def _harian_masa_anak(kon, siswa_id: int, kini: str) -> Iterator[Momen]:
    baris = harian_langganan_akses.baris_efektif(kon, siswa_id)
    if not baris:
        return
    terakhir = max(baris, key=lambda b: (b["berakhir"], b["id"]))
    if terakhir["direfund"] or harian_langganan_store.tampilan_terbuka(kon, siswa_id, kini) is not None:
        return
    yield from _masa(dasar.PRODUK_HARIAN, siswa_id, terakhir["berakhir"], kini)


def harian_habis(kon, kini: str) -> List[Momen]:
    if not ada_tabel(kon, "harian_akses", *_TABEL_HARIAN):
        return []
    anak = kon.execute("SELECT DISTINCT siswa_id FROM harian_akses WHERE berakhir >= ? AND berakhir <= ?",
                       _rentang_masa(kini)).fetchall()
    return [m for b in anak for m in _harian_masa_anak(kon, int(b[0]), kini)]


# ── Paket lomba (latihan.db) ────────────────────────────────────────────


def lomba_tagihan(kon, kini: str) -> List[Momen]:
    if not ada_tabel(kon, "lombapaket_order", "lombapaket_bukti", "lombapaket_verifikasi", "lombapaket_refund"):
        return []
    hasil = []
    for order in _order_baru(kon, "lombapaket_order", "id, siswa_id, dibuat, kedaluwarsa", kini):
        fakta = lomba_paket_dasar.fakta_order(kon, order["id"])
        if lomba_paket_dasar.status_dari(order, fakta, kini) == lomba_paket_dasar.STATUS_BELUM_BAYAR:
            hasil.append(_tagihan(dasar.PRODUK_LOMBA, order["id"], order["siswa_id"], order["dibuat"]))
    return hasil


def lomba_bukti(kon, kini: str) -> List[Momen]:
    return _putusan(kon, dasar.PRODUK_LOMBA, kini, "lombapaket")


# ── Peta Kemampuan (admin-control.db) ───────────────────────────────────


def peta_tagihan(kon, kini: str) -> List[Momen]:
    if not ada_tabel(kon, "pesanan_order", "pesanan_jendela", "pesanan_receipt"):
        return []
    hasil = []
    for order in _order_baru(kon, "pesanan_order", "order_id, siswa_id, dibuat", kini):
        if pesanan_status.status_dari_db(kon, order, kini) == d.STATUS_BELUM_BAYAR:
            hasil.append(_tagihan(dasar.PRODUK_PETA, order["order_id"], order["siswa_id"], order["dibuat"]))
    return hasil


def peta_bukti(kon, kini: str) -> List[Momen]:
    return _putusan(kon, dasar.PRODUK_PETA, kini, "transfer", order="pesanan", kunci="order_id")
