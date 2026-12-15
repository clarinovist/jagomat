"""Penawaran, tagihan, dan bukti Paket Lomba untuk satu anak. Tanpa HTTP; satu-satunya penulis order/tagihan/bukti.

`siswa_id` selalu dari sesi pemanggil. Jenis (penuh/upgrade) ditentukan server dari status les, harga dari katalog di
dalam transaksi yang sama, dan `sidik` penawaran yang dilihat orang tua wajib masih sama saat tagihan dibuat: paket,
harga, atau status les yang berubah sejak halaman dibuka = BeliKonflik tanpa tulis. Nominal transfer semua Paket Lomba
memakai SATU pengalokasi kode unik, karena harga antar paket boleh sama.
"""
from __future__ import annotations

import hashlib
import secrets
import sqlite3
from dataclasses import dataclass
from typing import Optional, Tuple

import harian_langganan_dasar as h
import lomba_paket_akses as akses
import lomba_paket_dasar as dasar
import lomba_paket_katalog as katalog
import lomba_paket_les as les_baca
import pesanan_dasar as d
import schema_lomba_paket as sk

_KOLOM_ORDER = "id,siswa_id,event_id,katalog_id,jenis,nama,pertemuan,rupiah,les_order,dibuat,kedaluwarsa"
_SQL_EVENT = ("SELECT id,nama,tanggal FROM lomba_event WHERE status='aktif' AND (tanggal IS NULL OR tanggal>=?) "
              "AND (? IS NULL OR ? BETWEEN kelas_min AND kelas_maks) ORDER BY tanggal IS NULL, tanggal, id")


@dataclass(frozen=True)
class Penawaran:
    """Paket satu event untuk anak ini; `paket` kosong bila `jenis` tunggu Mini."""
    event_id: str
    event: str
    jenis: str
    paket: Tuple[katalog.PaketLomba, ...]
    sidik: str

    def harga(self, paket: katalog.PaketLomba) -> int:
        return paket.harga_upgrade if self.jenis == sk.JENIS_UPGRADE else paket.harga


@dataclass(frozen=True)
class Tagihan:
    order_id: str
    event_id: str
    event: str
    tanggal: Optional[str]
    jenis: str
    nama: str
    pertemuan: int
    rupiah: int
    nominal: int
    dibuat: str
    kedaluwarsa: str
    status: str
    alasan_tolak: Optional[str]
    jumlah_bukti: int
    boleh_unggah: bool
    bukti_terakhir: str
    diputuskan: str


def _sidik(event_id: str, status: les_baca.StatusLes, paket) -> str:
    isi = repr((event_id, status.jenis, status.les_order, tuple((p.id, p.revisi) for p in paket)))
    return hashlib.sha256(isi.encode()).hexdigest()[:32]


def penawaran(kon, siswa_id: int, kelas: Optional[int], status: les_baca.StatusLes, sekarang) -> Tuple[Penawaran, ...]:
    """Event yang bisa dibeli anak ini sekarang. Kosong bila ada tagihan terbuka atau Mode Lomba sedang berjalan."""
    if terbuka(kon, siswa_id, sekarang) is not None or akses.hak(kon, siswa_id, sekarang):
        return ()
    hasil = []
    for event in kon.execute(_SQL_EVENT, (dasar.hari_wib(sekarang), kelas, kelas)).fetchall():
        paket = katalog.daftar(kon, event["id"], hanya_aktif=True)
        if paket:
            dijual = () if status.jenis == les_baca.TUNGGU_MINI else paket
            hasil.append(Penawaran(event["id"], event["nama"], status.jenis, dijual, _sidik(event["id"], status, dijual)))
    return tuple(hasil)


# --- bacaan order -------------------------------------------------------------------------------

def _order_terbuka(kon, siswa_id: int, kini: str):
    """(order, fakta, status) terbaru yang masih terbuka, atau None."""
    for order in kon.execute("SELECT %s FROM lombapaket_order WHERE siswa_id=? ORDER BY dibuat DESC,id DESC"
                             % _KOLOM_ORDER, (siswa_id,)).fetchall():
        fakta = dasar.fakta_order(kon, order["id"])
        status = dasar.status_dari(order, fakta, kini)
        if status in dasar.STATUS_TERBUKA:
            return order, fakta, status
    return None


def _waktu_lain(kon, order_id: str) -> Tuple[str, str]:
    """(bukti terakhir diunggah, keputusan terakhir); "" bila belum ada."""
    return tuple(kon.execute("SELECT %s FROM %s WHERE order_id=?" % (kolom, tabel), (order_id,)).fetchone()[0] or ""
                 for kolom, tabel in (("MAX(diunggah)", "lombapaket_bukti"), ("MAX(dibuat)", "lombapaket_verifikasi")))


def _tagihan(kon, order, fakta: dasar.Fakta, status: str, kini: str) -> Tagihan:
    event = kon.execute("SELECT nama,tanggal FROM lomba_event WHERE id=?", (order["event_id"],)).fetchone()
    nominal = kon.execute("SELECT nominal_transfer FROM lombapaket_tagihan WHERE order_id=?", (order["id"],)).fetchone()[0]
    bukti, putusan = _waktu_lain(kon, order["id"])
    return Tagihan(order["id"], order["event_id"], event["nama"], event["tanggal"], order["jenis"], order["nama"],
                   order["pertemuan"], order["rupiah"], nominal, order["dibuat"], order["kedaluwarsa"], status,
                   fakta.alasan if status == dasar.STATUS_DITOLAK else None, fakta.jumlah_bukti,
                   status in dasar.STATUS_TERBUKA and kini < order["kedaluwarsa"] and fakta.jumlah_bukti < dasar.MAKS_BUKTI,
                   bukti, putusan)


def terbuka(kon, siswa_id: int, sekarang) -> Optional[Tagihan]:
    """Tagihan anak ini yang belum selesai (belum dibayar, diperiksa, atau ditolak)."""
    h.periksa_siswa_id(siswa_id)
    kini = h.ke_baku(sekarang)
    ada = _order_terbuka(kon, siswa_id, kini)
    return None if ada is None else _tagihan(kon, *ada, kini)


def terbaru(kon, siswa_id: int, sekarang) -> Optional[Tagihan]:
    """Tagihan terbuka, atau order lunas terbaru yang belum direfund (layar Lunas); selain itu None."""
    ada = terbuka(kon, siswa_id, sekarang)
    if ada is not None:
        return ada
    kini = h.ke_baku(sekarang)
    order = kon.execute("SELECT %s FROM lombapaket_order o WHERE siswa_id=? AND %s AND NOT %s ORDER BY dibuat DESC,id DESC"
                        % (_KOLOM_ORDER, sk.SQL_SUDAH_LUNAS, sk.SQL_DIREFUND), (siswa_id,)).fetchone()
    return None if order is None else _tagihan(kon, order, dasar.fakta_order(kon, order["id"]), dasar.STATUS_LUNAS, kini)


# --- tulis: tagihan -------------------------------------------------------------------------------

def nominal_dipegang(kon, kini: str) -> set:
    """Nominal semua Paket Lomba yang masih dipegang: terbuka, atau lunas dalam `HARI_TAHAN_KODE_LUNAS` hari."""
    return {b[0] for b in kon.execute(
        "SELECT t.nominal_transfer FROM lombapaket_tagihan t JOIN lombapaket_order o ON o.id=t.order_id "
        "WHERE (NOT %s AND (o.kedaluwarsa>? OR %s)) OR EXISTS(SELECT 1 FROM lombapaket_verifikasi v "
        "WHERE v.order_id=o.id AND v.keputusan='setuju' AND v.dibuat>?)"
        % (sk.SQL_SUDAH_LUNAS, sk.SQL_BELUM_DIPUTUSKAN),
        (kini, h.batas_hari_lalu(kini, dasar.HARI_TAHAN_KODE_LUNAS)))}


def _alokasi_kode(kon, rupiah: int, kini: str, pilih) -> int:
    dipegang = nominal_dipegang(kon, kini)
    bebas = [k for k in range(dasar.KODE_MIN, dasar.KODE_MAKS + 1) if rupiah + k not in dipegang]
    if not bebas:
        raise dasar.KodeUnikHabis()
    kode = pilih(bebas)
    if type(kode) is not int or kode not in bebas:
        raise d.PesananDataTidakSah("kode unik tidak sah")
    return kode


def _pilihan(kon, siswa_id: int, kelas, status, paket_id: int, sidik: str, kini: str):
    """(penawaran, paket) yang dipilih, dinilai ulang di dalam transaksi; tidak cocok = BeliKonflik."""
    for p in penawaran(kon, siswa_id, kelas, status, kini):
        for paket in p.paket:
            if paket.id == paket_id and secrets.compare_digest(p.sidik, sidik):
                return p, paket
    raise dasar.BeliKonflik("penawaran berubah sejak halaman dibuka")


def buat_tagihan(kon, siswa_id: int, kelas: Optional[int], status: les_baca.StatusLes, paket_id: int, sidik: str,
                 sekarang, *, acak=None) -> str:
    """Order + tagihan (atomik); mengembalikan order_id. Anak yang sudah punya tagihan terbuka = BeliKonflik tanpa tulis."""
    d.periksa_koneksi(kon)
    h.periksa_siswa_id(siswa_id)
    if type(paket_id) is not int or type(sidik) is not str:
        raise d.PesananDataTidakSah("paket tidak sah")
    kini = h.ke_baku(sekarang)
    with d.tulis(kon):
        if kon.execute("SELECT 1 FROM siswa WHERE id=?", (siswa_id,)).fetchone() is None:
            raise d.PesananTidakDitemukan()
        tawar, paket = _pilihan(kon, siswa_id, kelas, status, paket_id, sidik, kini)
        rupiah = tawar.harga(paket)
        kode = _alokasi_kode(kon, rupiah, kini, acak or secrets.choice)
        order_id = dasar.id_order_baru()
        les_order = status.les_order if tawar.jenis == sk.JENIS_UPGRADE else None
        try:
            kon.execute("INSERT INTO lombapaket_order(%s) VALUES(?,?,?,?,?,?,?,?,?,?,?)" % _KOLOM_ORDER,
                        (order_id, siswa_id, paket.event_id, paket.id, tawar.jenis, paket.nama, paket.pertemuan, rupiah,
                         les_order, kini, d.tambah_jam(kini, dasar.KEDALUWARSA_JAM)))
            kon.execute("INSERT INTO lombapaket_tagihan(order_id,kode_unik,nominal_transfer,dibuat) VALUES(?,?,?,?)",
                        (order_id, kode, rupiah + kode, kini))
        except sqlite3.IntegrityError:
            raise dasar.BeliKonflik("tagihan bentrok dengan catatan yang ada") from None
    return order_id


# --- tulis: bukti -------------------------------------------------------------------------------

def catat_bukti(kon, siswa_id: int, mime, ukuran, sha256, nama_tersimpan, sekarang) -> bool:
    """Catat bukti untuk tagihan terbuka milik anak sesi; False bila berkas yang sama masih menunggu (duplikat).

    Order tidak pernah dipilih klien. Tanpa tagihan yang menerima bukti = BeliKonflik; batas tercapai = BatasBukti.
    """
    d.periksa_koneksi(kon)
    h.periksa_siswa_id(siswa_id)
    h.periksa_meta_bukti(mime, ukuran, sha256, nama_tersimpan)
    kini = h.ke_baku(sekarang)
    with d.tulis(kon):
        ada = _order_terbuka(kon, siswa_id, kini)
        if ada is None or kini >= ada[0]["kedaluwarsa"]:
            raise dasar.BeliKonflik("anak tidak punya tagihan paket lomba yang menerima bukti")
        order_id = ada[0]["id"]
        if kon.execute("SELECT 1 FROM lombapaket_bukti WHERE order_id=? AND sha256=? AND id>COALESCE("
                       "(SELECT MAX(bukti_hingga_id) FROM lombapaket_verifikasi WHERE order_id=?),0)",
                       (order_id, sha256, order_id)).fetchone():
            return False
        if ada[1].jumlah_bukti >= dasar.MAKS_BUKTI:
            raise dasar.BatasBukti()
        try:
            kon.execute("INSERT INTO lombapaket_bukti(order_id,berkas,mime,ukuran,sha256,diunggah) VALUES(?,?,?,?,?,?)",
                        (order_id, nama_tersimpan, mime, ukuran, sha256, kini))
        except sqlite3.IntegrityError:
            raise dasar.BeliKonflik("bukti bentrok dengan catatan yang ada") from None
    return True
