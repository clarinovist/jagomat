"""Lanjutan 24 jam untuk bukti transfer yang ditolak SESUDAH jendela bayar lewat: sisi BACA dan pesan hasil.

Keputusan Pemilik 24 Des 2026. Tanpa skema baru: lanjutan = baris order (kelas, Latihan Harian, Paket Lomba) atau
jendela bayar (Peta) BARU di ledger yang sama, dengan id yang diturunkan dari order dan keputusan tolak pendahulunya
(penulisnya `pembayaran_lanjutan_buka`). Selama belum punya keputusan sendiri, lanjutan mewarisi status `ditolak`
beserta alasannya. Modul daun (tanpa impor domain) supaya pembaca status keempat ledger boleh memakainya.
"""
from __future__ import annotations

import hashlib
from dataclasses import replace
from typing import Mapping, Optional

JAM_LANJUTAN = 24
AWALAN_OPERASI_PETA = "lanjutan-"
# Nama ledger = awalan tabelnya (`<nama>_order`, `<nama>_verifikasi`); nilainya awalan id order.
LEDGER_KELAS, LEDGER_HARIAN, LEDGER_LOMBA = "kelas", "harian", "lombapaket"
_AWALAN_ID = {LEDGER_KELAS: "kor_", LEDGER_HARIAN: "hor_", LEDGER_LOMBA: "lor_"}
_KEPUTUSAN_TOLAK = "tolak"
_STATUS_DITOLAK = "ditolak"

AKHIRAN_HABIS = "_habis"
COPY_HASIL_HABIS = ("Bukti ditolak. Waktu bayar sudah lewat dan tidak diperpanjang; "
                    "hubungi orang tua bila uangnya sudah masuk.")
COPY_KONFIRMASI_TOLAK = ("Tolak bukti ini? Orang tua melihat alasannya dan bisa unggah ulang. "
                         "Bila waktu bayar sudah lewat, diberi %d jam kalau masih bisa." % JAM_LANJUTAN)

_SQL_PENDAHULU = (
    "SELECT v.id AS id,v.order_id AS order_id,v.alasan AS alasan FROM {l}_order n "
    "JOIN {l}_order o ON o.siswa_id=n.siswa_id AND o.id<>n.id "
    "JOIN {l}_verifikasi v ON v.order_id=o.id AND v.dibuat=n.dibuat AND v.keputusan='tolak' WHERE n.id=?")


def id_lanjutan(ledger: str, order_id: str, verifikasi_id: int) -> str:
    """Id order lanjutan: deterministik dari (order, keputusan tolak), sekaligus bukti asal-usulnya."""
    bahan = ("lanjutan|%s|%d" % (order_id, verifikasi_id)).encode()
    return _AWALAN_ID[ledger] + hashlib.sha256(bahan).hexdigest()[:32]


def operasi_peta(verifikasi_id: int) -> str:
    """`operasi_id` jendela lanjutan Peta. Awalan ini tidak pernah dipakai jendela buatan pembeli (`ulg_`)."""
    return "%s%d" % (AWALAN_OPERASI_PETA, verifikasi_id)


def _pendahulu(kon, ledger: str, order_id: str):
    """Keputusan tolak yang TERBUKTI melahirkan `order_id` (id cocok), atau None bila bukan lanjutan.

    Waktu `dibuat` yang sama saja tidak cukup: order biasa bisa lahir pada detik penolakan.
    """
    for v in kon.execute(_SQL_PENDAHULU.format(l=ledger), (order_id,)).fetchall():
        if id_lanjutan(ledger, v["order_id"], v["id"]) == order_id:
            return v
    return None


def alasan_warisan(kon, ledger: str, order_id: str) -> Optional[str]:
    """Alasan tolak pendahulu bila `order_id` terbukti lanjutannya; selain itu None."""
    v = _pendahulu(kon, ledger, order_id)
    return None if v is None else v["alasan"]


def order_awal(kon, ledger: str, order_id: str) -> str:
    """Id order PERTAMA di rantai lanjutan `order_id` (dirinya sendiri bila bukan lanjutan)."""
    v = _pendahulu(kon, ledger, order_id)
    while v is not None:
        order_id = v["order_id"]
        v = _pendahulu(kon, ledger, order_id)
    return order_id


def warisi(kon, ledger: str, order_id: str, fakta):
    """Fakta order; lanjutan yang belum diputuskan memakai keputusan `tolak` + alasan pendahulunya (salinan baru)."""
    if fakta.putusan_terakhir is not None:
        return fakta
    alasan = alasan_warisan(kon, ledger, order_id)
    if alasan is None:
        return fakta
    return replace(fakta, putusan_terakhir=_KEPUTUSAN_TOLAK, alasan=alasan)


def jendela_peta_lanjutan(kon, order_id: str) -> bool:
    """True bila jendela bayar terbaru order Peta ini adalah lanjutan sesudah penolakan."""
    baris = kon.execute("SELECT operasi_id FROM pesanan_jendela WHERE order_id=? ORDER BY urutan DESC LIMIT 1",
                        (order_id,)).fetchone()
    return baris is not None and (baris["operasi_id"] or "").startswith(AWALAN_OPERASI_PETA)


def kode_tolak(kode: str, hasil: Mapping) -> str:
    """Kode `?hasil=` sesudah menolak: `kode` bila orang tua masih bisa unggah ulang, selain itu `kode` + `_habis`."""
    if hasil["lanjutan"] or hasil["status"] == _STATUS_DITOLAK:
        return kode
    return kode + AKHIRAN_HABIS
