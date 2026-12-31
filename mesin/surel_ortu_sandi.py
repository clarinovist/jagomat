"""Ganti sandi akun orang tua lewat tautan di email (lupa sandi): minta, periksa, ganti.

- Tautan hanya ke alamat `aktif`; alamat menunggu, berhenti, atau tidak ada = tidak ada kiriman. Alamat salah ketik
  milik orang lain tidak boleh bisa mengambil alih akun.
- Token 256 bit, utuh di DB hanya selama antre (sesudahnya tinggal SHA-256 di `kunci`), berlaku
  `UMUR_SANDI_MENIT`, sekali pakai: terikat `revisi_auth`, dan mati bila alamatnya berubah atau sempat tidak aktif.
- Ganti lewat email TIDAK menulis `ortu_jejak` `reset_sandi`: `akun_ortu_store.nomor_terbukti` membacanya sebagai
  bukti nomor.
- Semua sebab gagal tidak dibedakan. Token, alamat, nomor, dan sandi tidak pernah masuk log atau galat.

Antreannya dikirim `surel_ortu_kirim`; rutenya di `surel_ortu_sandi_http`.
"""
from __future__ import annotations

import hashlib
import json
import logging
import secrets
import threading
from typing import Optional

import akun_ortu_store as ortu
import auth
import database
import surel_ortu_alamat as alamat
import surel_ortu_dasar as d

_log = logging.getLogger(__name__)

BATAS_PERMINTAAN = 3  # per akun DAN per kotak surat
JENDELA_PERMINTAAN_JAM = 24
_PANJANG_TOKEN_BYTE = 32
_kunci_ganti = threading.Lock()


def kunci_baris(token: str) -> str:
    return "%s:%s" % (d.JENIS_SANDI, hashlib.sha256(token.encode("ascii")).hexdigest())


def _akun(id_akun: str) -> Optional[dict]:
    return auth.cari_akun_id(id_akun, auth.PERAN_ORANG_TUA)


def _akun_dari_wa(wa_mentah) -> Optional[dict]:
    with database.buka() as kon:
        id_akun = ortu.id_akun_dari_wa(kon, wa_mentah)
    return None if id_akun is None else _akun(id_akun)


def _terpakai(kon, id_akun: str, kotak: str, sejak: str) -> int:
    sql = "SELECT COUNT(*) FROM kiriman WHERE jenis = ? AND %s = ? AND dibuat > ?"
    return max(kon.execute(sql % kolom, (d.JENIS_SANDI, nilai, sejak)).fetchone()[0]
               for kolom, nilai in (("id_akun", id_akun), ("kotak_sidik", kotak)))


def _antre(kon, akun: dict, waktu: str) -> bool:
    """Di transaksi pemanggil. Tautan yang masih antre untuk akun ini dibatalkan."""
    id_akun = akun["id_akun"]
    baris = alamat.baris(kon, id_akun)
    if baris is None or baris.status != d.STATUS_AKTIF:
        return False
    kotak = alamat.sidik_kotak(baris.alamat)
    if _terpakai(kon, id_akun, kotak, d.geser(waktu, jam=-JENDELA_PERMINTAAN_JAM)) >= BATAS_PERMINTAAN:
        return False
    d.akhiri(kon, d.KIRIM_BATAL, waktu, "id_akun = ? AND jenis = ? AND status = ?",
             (id_akun, d.JENIS_SANDI, d.KIRIM_ANTRE))
    token = secrets.token_hex(_PANJANG_TOKEN_BYTE)
    kon.execute(
        """INSERT INTO kiriman(kunci, id_akun, jenis, produk, data, alamat_sidik, kotak_sidik, status, berikut, dibuat)
           VALUES (?, ?, ?, '', ?, ?, ?, ?, ?, ?)""",
        (kunci_baris(token), id_akun, d.JENIS_SANDI, json.dumps({"rev": auth.revisi_auth(akun), "token": token}),
         alamat.sidik(baris.alamat), kotak, d.KIRIM_ANTRE, waktu, waktu))
    return True


def minta(wa_mentah, kini, *, path=None) -> bool:
    """Antrekan tautan bila nomor itu akun orang tua beralamat aktif. Hasilnya tidak boleh dibedakan ke HTTP."""
    waktu = d.ke_baku(kini)
    akun = _akun_dari_wa(wa_mentah)
    if not d.ada_berkas(path):
        return False
    # Transaksi dibuka walau nomornya tidak dikenal, supaya DB email yang rusak dijawab sama untuk semua nomor.
    with d.buka_tulis(path) as kon, d.transaksi(kon):
        return akun is not None and _antre(kon, akun, waktu)


def _alamat_tetap(baris: Optional[alamat.Alamat], alamat_sidik: str, sejak: str) -> bool:
    """Alamat sama dan aktif tanpa putus sejak diminta: `aktif_pada` disetel ulang bila sempat diganti atau berhenti."""
    return (baris is not None and baris.status == d.STATUS_AKTIF and alamat.sidik(baris.alamat) == alamat_sidik
            and baris.aktif_pada <= sejak)


def _sasaran(kon, token: str, waktu: str) -> Optional[str]:
    """`id_akun` pemilik tautan yang masih berlaku, atau None."""
    hasil = kon.execute(
        "SELECT id_akun, data, alamat_sidik, dibuat FROM kiriman "
        "WHERE kunci = ? AND jenis = ? AND status IN (?, ?) AND dibuat > ?",
        (kunci_baris(token), d.JENIS_SANDI, d.KIRIM_ANTRE, d.KIRIM_TERKIRIM,
         d.geser(waktu, menit=-d.UMUR_SANDI_MENIT))).fetchone()
    if hasil is None:
        return None
    id_akun, data, alamat_sidik, dibuat = hasil
    if not _alamat_tetap(alamat.baris(kon, id_akun), alamat_sidik, dibuat):
        return None
    akun = _akun(id_akun)
    if akun is None or auth.revisi_auth(akun) != json.loads(data).get("rev"):
        return None
    return id_akun


def periksa(token, kini, *, path=None) -> bool:
    """Tautan masih bisa dipakai? Baca saja."""
    if not alamat.token_sah(token):
        return False
    with d.buka_baca(path) as kon:
        return kon is not None and _sasaran(kon, token, d.ke_baku(kini)) is not None


def ganti(token, sandi_baru: str, kini, *, path=None) -> bool:
    """Setel sandi baru bila tautannya berlaku; sesi lama mati karena revisi naik, yang juga mematikan tautannya.

    Kunci proses membuat hanya satu dari dua kiriman serempak yang berhasil. Kunci tulis DB email dipegang selama
    pemeriksaan dan penyetelan, jadi penghapusan alamat oleh admin tidak bisa menyelip di antaranya.
    """
    if not alamat.token_sah(token) or not d.ada_berkas(path):
        return False
    with _kunci_ganti, d.buka_tulis(path) as kon, d.transaksi(kon):
        id_akun = _sasaran(kon, token, d.ke_baku(kini))
        if id_akun is None or auth.setel_sandi_orang_tua(id_akun, sandi_baru) is None:
            return False
    _log.info("sandi akun orang tua diganti lewat tautan email")
    return True
