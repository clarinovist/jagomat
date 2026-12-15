"""Pembaca read-only "Semua pembayaran": order Peta Kemampuan, Latihan Harian, Paket Belajar, dan Paket Lomba.

Keempat jalur punya ledger dan halaman ACC sendiri. Modul ini hanya menyatukan tampilannya (tagihan belum dibayar,
bukti menunggu, lunas, ditolak, kedaluwarsa) supaya admin melihat riwayat pendaftar di satu tempat. Tanpa tulis, tanpa
kontak, nama berkas, atau sandi. Nama anak dan akun login murid (keputusan Pemilik 26 Nov 2026) diisi dari siswa_id
lewat `lengkapi_anak_akun`: baca-saja, satu bacaan siswa dan satu bacaan akun untuk seluruh halaman; kontak akun
(nomor WhatsApp, `kontak_akun`) tidak diambil. Status memakai turunan yang sama dengan halaman masing-masing
(`pesanan_admin`, `harian_langganan_store.status_dari`, `kelas_status.status_dari`); hanya namanya diseragamkan.

Tiap jenis dibaca terpisah dan paling banyak `BATAS_PER_JENIS` order terbaru. Jenis yang tidak terbaca dilaporkan di
`gagal` (bukan diam-diam kosong), supaya admin tahu daftarnya belum lengkap.

Sejak F2 modul ini juga menjadi sumber data Kotak masuk (`/admin/pesanan`): selain status seragam, tiap baris membawa
nama paket yang dibeli dan jumlah bukti yang sudah diunggah (kueri baca kecil, bukan pembaca baru). Saringan jenis dan
status serta urutan tampilan Kotak masuk ada di sini supaya halaman detail/verifikasi tidak perlu menyalin logikanya.
"""
from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass, replace
from typing import Mapping, Optional, Tuple

import admin_transfer_menunggu as menunggu
import auth
import database
import harian_langganan_dasar as hd
import harian_langganan_store
import kelas_dasar
import kelas_status
import kelas_store
import lomba_paket_dasar as ld
import pengembalian_kelas_baca
import paket_belajar_katalog as katalog
import pesanan
import pesanan_admin
import pesanan_admin_transfer
import pesanan_transfer_baca
import pesanan_dasar as d

JENIS_PETA = "peta"
JENIS_HARIAN = "harian"
JENIS_KELAS = "kelas"
JENIS_LOMBA = "lomba"
BATAS_PER_JENIS = pesanan_admin.BATAS_PER_HALAMAN
BATAS_BARIS = 100
_log = logging.getLogger(__name__)
# Galat baca nama anak (DB) dan akun murid (auth). Hanya nama tipe yang dicatat, tanpa jalur atau isi berkas.
GALAT_BACA_ANAK = (sqlite3.Error, OSError)
GALAT_BACA_AKUN = (OSError, ValueError)  # muat_sandi sudah menelan galat JSON menjadi []; ValueError untuk jaga-jaga

S_MENUNGGU = d.STATUS_MENUNGGU_VERIFIKASI
S_BELUM_BAYAR = d.STATUS_BELUM_BAYAR
S_LUNAS = "lunas"
S_DITOLAK = d.STATUS_DITOLAK
S_KEDALUWARSA = d.STATUS_KEDALUWARSA
S_DIBATALKAN = kelas_dasar.STATUS_DIBATALKAN  # tagihan kelas yang dibatalkan pembeli (bukan status Peta/harian)
S_PERLU_DIPERIKSA = d.STATUS_PERLU_DIPERIKSA
S_DIREFUND = d.STATUS_DIREFUND

# Kelompok saringan = kunci `?status=`; tiap status ada di tepat satu kelompok (sama dengan daftar Pesanan).
# Tagihan dibatalkan masuk kelompok "ditolak" (tidak lanjut tanpa dibayar); tidak pernah masuk "belum_bayar".
KELOMPOK = {
    "menunggu": (S_MENUNGGU,),
    "belum_bayar": (S_BELUM_BAYAR,),
    "dibayar": (S_LUNAS, S_PERLU_DIPERIKSA, S_DIREFUND),
    "ditolak": (S_DITOLAK, S_KEDALUWARSA, S_DIBATALKAN),
}

_PETA = {d.STATUS_SUDAH_DIBAYAR: S_LUNAS}
_HARIAN = {hd.STATUS_AKTIF: S_LUNAS, hd.STATUS_DIREFUND: S_DIREFUND}
_LOMBA = {ld.STATUS_LUNAS: S_LUNAS, ld.STATUS_DIREFUND: S_DIREFUND}
_KELAS = {kelas_dasar.STATUS_MENUNGGU: S_MENUNGGU, kelas_dasar.STATUS_AKTIF: S_LUNAS,
          kelas_dasar.STATUS_DIBATALKAN: S_DIBATALKAN}

RUTE_PETA = "/admin/pesanan"
RUTE_HARIAN = "/admin/langganan"
RUTE_KELAS = "/admin/kelas"
RUTE_LOMBA = "/admin/bukti-lomba"
RUTE_KOTAK_MASUK = "/admin/pesanan"
RUTE_TAGIHAN = RUTE_KOTAK_MASUK + "/tagihan"

# Saringan Kotak masuk (F2). Kunci `?status=` lama dipertahankan supaya tautan/bookmark lama tetap menunjuk filter
# yang sama; labelnya mengikuti istilah UI baru ("Lunas", bukan "Dibayar"). Tiap status ada di tepat satu kelompok.
STATUS_FILTER = (
    ("menunggu", "Menunggu verifikasi"),
    ("belum_bayar", "Menunggu pembayaran"),
    ("dibayar", "Lunas"),
    ("ditolak", "Ditolak"),
    ("kedaluwarsa", "Kedaluwarsa"),
    ("semua", "Semua"),
)
STATUS_BAWAAN = "menunggu"
KELOMPOK_FILTER = {
    "menunggu": (S_MENUNGGU,),
    "belum_bayar": (S_BELUM_BAYAR,),
    "dibayar": (S_LUNAS, S_PERLU_DIPERIKSA, S_DIREFUND),
    "ditolak": (S_DITOLAK, S_DIBATALKAN),
    "kedaluwarsa": (S_KEDALUWARSA,),
}
JENIS_FILTER = (
    (None, "Semua"),
    (JENIS_KELAS, "Paket Belajar"),
    (JENIS_HARIAN, "Latihan Harian"),
    (JENIS_PETA, "Peta Kemampuan"),
    (JENIS_LOMBA, "Paket Lomba"),
)
KODE_JENIS = frozenset(kode for kode, _label in JENIS_FILTER if kode is not None)
KODE_STATUS = frozenset(kode for kode, _label in STATUS_FILTER)


@dataclass(frozen=True)
class BarisBayar:
    """Satu order. `dibuat` = waktu ledger (UTC naif); `nominal` None bila tagihan belum tercatat.

    `siswa_id` dibawa dari ledger untuk `lengkapi_anak_akun`, yang mengisi `nama_anak` dan `akun` (login murid).
    None pada `nama_anak`/`akun` berarti tampil "-" (tidak ditemukan, ambigu, atau galat baca).
    """

    jenis: str
    order_id: str
    nominal: Optional[int]
    status: str
    dibuat: str
    siswa_id: Optional[int] = None
    nama_anak: Optional[str] = None
    akun: Optional[str] = None
    paket: Optional[str] = None      # nama paket yang dibeli ("Bulanan", "Private"); None = produk tanpa paket
    jumlah_bukti: Optional[int] = None  # banyak bukti yang sudah diunggah; None = tidak terbaca/pembaca lama
    diunggah: Optional[str] = None     # waktu bukti terakhir diunggah (UTC naif); None = belum ada bukti
    mime_bukti: Optional[str] = None   # mime bukti terakhir (image/jpeg, image/png, application/pdf); None = belum ada

    @property
    def jalur(self) -> str:
        """Halaman detail/ACC order ini: verifikasi bila menunggu (Peta: detail order selain itu)."""
        if self.jenis == JENIS_HARIAN:
            return "%s/verifikasi?order=%s" % (RUTE_HARIAN, self.order_id)
        if self.jenis == JENIS_KELAS:
            return "%s/verifikasi?order=%s" % (RUTE_KELAS, self.order_id)
        if self.jenis == JENIS_LOMBA:
            return "%s/verifikasi?order=%s" % (RUTE_LOMBA, self.order_id)
        if self.status == S_MENUNGGU:
            return "%s/verifikasi?order=%s" % (RUTE_PETA, self.order_id)
        return "%s/order?id=%s" % (RUTE_PETA, self.order_id)


def _peta(path_admin, kini: str, batas: int = BATAS_PER_JENIS) -> Tuple[BarisBayar, ...]:
    with pesanan.buka(path_admin) as kon:
        item, halaman = [], 1
        while len(item) < batas:
            per_halaman = min(pesanan_admin.BATAS_PER_HALAMAN, batas - len(item))
            daftar = pesanan.daftar_admin(kon, halaman=halaman, per_halaman=per_halaman, sekarang=kini)
            item.extend(daftar["items"])
            if len(item) >= daftar["total"] or not daftar["items"]:
                break
            halaman += 1
        ids = tuple(i["order_id"] for i in item)
        ringkas = pesanan_admin_transfer.ringkasan(kon, ids)
        ledger = _ledger_peta(kon, ids)
        rupiah = {b[0]: b[1] for b in ledger}
        siswa = {b[0]: b[2] for b in ledger}
        mime = _mime_bukti_peta(kon, ids)
    return tuple(BarisBayar(JENIS_PETA, i["order_id"],
                            ringkas.get(i["order_id"], {}).get("nominal") or rupiah.get(i["order_id"]),
                            _PETA.get(i["status"], i["status"]), i["dibuat"],
                            siswa_id=siswa.get(i["order_id"]),
                            jumlah_bukti=ringkas.get(i["order_id"], {}).get("jumlah_bukti"),
                            diunggah=ringkas.get(i["order_id"], {}).get("diunggah"),
                            mime_bukti=mime.get(i["order_id"])) for i in item)


def _mime_bukti_peta(kon, ids) -> dict:
    """Mime bukti terakhir (urutan tertinggi) per order Peta di `ids`; kosong bila tidak ada id atau transfer belum dipasang."""
    if not ids or not pesanan_transfer_baca.terpasang(kon):
        return {}
    baris = kon.execute(
        "SELECT b.order_id, b.mime FROM transfer_bukti b WHERE b.order_id IN (%s) AND b.urutan = "
        "(SELECT MAX(x.urutan) FROM transfer_bukti x WHERE x.order_id = b.order_id)" % ",".join("?" * len(ids)),
        ids).fetchall()
    return {b[0]: b[1] for b in baris}


def _ledger_peta(kon, ids) -> list:
    """(order_id, rupiah, siswa_id) untuk order Peta di `ids`; kosong bila tidak ada id."""
    if not ids:
        return []
    return kon.execute("SELECT order_id,rupiah,siswa_id FROM pesanan_order WHERE order_id IN (%s)"
                       % ",".join("?" * len(ids)), ids).fetchall()


def _harian(kini: str, batas: int = BATAS_PER_JENIS) -> Tuple[BarisBayar, ...]:
    with database.buka() as kon:
        baris = kon.execute(
            "SELECT o.id,o.siswa_id,o.dibuat,o.kedaluwarsa,o.paket,t.nominal_transfer AS nominal,"
            "(SELECT COUNT(*) FROM harian_bukti b WHERE b.order_id=o.id) AS jumlah_bukti,"
            "(SELECT MAX(b.diunggah) FROM harian_bukti b WHERE b.order_id=o.id) AS diunggah,"
            "(SELECT b.mime FROM harian_bukti b WHERE b.order_id=o.id ORDER BY b.diunggah DESC LIMIT 1) AS mime_bukti "
            "FROM harian_order o "
            "LEFT JOIN harian_tagihan t ON t.order_id=o.id ORDER BY o.dibuat DESC,o.id DESC LIMIT ?",
            (batas,)).fetchall()
        status = {b["id"]: harian_langganan_store.status_dari(
            b, harian_langganan_store.fakta_order(kon, b["id"]), kini) for b in baris}
    return tuple(BarisBayar(JENIS_HARIAN, b["id"], b["nominal"], _HARIAN.get(status[b["id"]], status[b["id"]]),
                            b["dibuat"], siswa_id=b["siswa_id"], paket=_paket_harian(b["paket"]),
                            jumlah_bukti=b["jumlah_bukti"], diunggah=b["diunggah"], mime_bukti=b["mime_bukti"])
                 for b in baris)


def _kelas(path_admin, kini: str, batas: int = BATAS_PER_JENIS) -> Tuple[BarisBayar, ...]:
    with kelas_store.buka(path_admin) as kon:
        baris = kon.execute(
            "SELECT o.id,o.siswa_id,o.dibuat,o.kedaluwarsa,o.paket,t.total_transfer AS nominal,"
            "(SELECT COUNT(*) FROM kelas_bukti b WHERE b.order_id=o.id) AS jumlah_bukti,"
            "(SELECT MAX(b.diunggah) FROM kelas_bukti b WHERE b.order_id=o.id) AS diunggah,"
            "(SELECT b.mime FROM kelas_bukti b WHERE b.order_id=o.id ORDER BY b.diunggah DESC LIMIT 1) AS mime_bukti "
            "FROM kelas_order o "
            "LEFT JOIN kelas_tagihan t ON t.order_id=o.id ORDER BY o.dibuat DESC,o.id DESC LIMIT ?",
            (batas,)).fetchall()
        status = {b["id"]: kelas_status.status_dari(b, kelas_status.fakta_order(kon, b["id"]), kini) for b in baris}
        # Refund kelas hanya catatan uang (paket tetap berjalan); pembukuan tetap memisahkannya dari Lunas/pemasukan.
        direfund = pengembalian_kelas_baca.order_direfund(kon)
    return tuple(BarisBayar(JENIS_KELAS, b["id"], b["nominal"],
                            S_DIREFUND if b["id"] in direfund else _KELAS.get(status[b["id"]], status[b["id"]]),
                            b["dibuat"], siswa_id=b["siswa_id"], paket=_paket_kelas(b["paket"]),
                            jumlah_bukti=b["jumlah_bukti"], diunggah=b["diunggah"], mime_bukti=b["mime_bukti"])
                 for b in baris)


def _lomba(kini: str, batas: int = BATAS_PER_JENIS) -> Tuple[BarisBayar, ...]:
    with database.buka() as kon:
        baris = kon.execute(
            "SELECT o.id,o.siswa_id,o.dibuat,o.kedaluwarsa,o.nama,e.nama AS event,t.nominal_transfer AS nominal,"
            "(SELECT COUNT(*) FROM lombapaket_bukti b WHERE b.order_id=o.id) AS jumlah_bukti,"
            "(SELECT MAX(b.diunggah) FROM lombapaket_bukti b WHERE b.order_id=o.id) AS diunggah,"
            "(SELECT b.mime FROM lombapaket_bukti b WHERE b.order_id=o.id ORDER BY b.id DESC LIMIT 1) AS mime_bukti "
            "FROM lombapaket_order o JOIN lomba_event e ON e.id=o.event_id "
            "LEFT JOIN lombapaket_tagihan t ON t.order_id=o.id ORDER BY o.dibuat DESC,o.id DESC LIMIT ?",
            (batas,)).fetchall()
        status = {b["id"]: ld.status_dari(b, ld.fakta_order(kon, b["id"]), kini) for b in baris}
    return tuple(BarisBayar(JENIS_LOMBA, b["id"], b["nominal"], _LOMBA.get(status[b["id"]], status[b["id"]]),
                            b["dibuat"], siswa_id=b["siswa_id"], paket="%s · %s" % (b["event"], b["nama"]),
                            jumlah_bukti=b["jumlah_bukti"], diunggah=b["diunggah"], mime_bukti=b["mime_bukti"])
                 for b in baris)


def _paket_harian(kode) -> str:
    """Nama paket Latihan Harian ("Bulanan"/"Tahunan"); kode asing = kode apa adanya."""
    paket = hd.PAKET.get(kode) if isinstance(kode, str) else None
    return paket.nama if paket is not None else str(kode or "-")


def _paket_kelas(kode) -> str:
    """Nama paket Paket Belajar ("Private"/"Mini Class"); kode asing = kode apa adanya."""
    try:
        return katalog.ambil(kode).nama
    except ValueError:
        return str(kode or "-")


def baca(path_admin, sekarang_iso: str, *, batas: int = BATAS_PER_JENIS):
    """(baris terbaru dulu, jenis yang tidak terbaca). Galat baca satu jenis tidak menggagalkan jenis lain.

    `batas` = jumlah order terbaru per jenis (bawaan `BATAS_PER_JENIS`); pemakai yang menjumlahkan
    periode lebih panjang boleh meminta lebih banyak tanpa mengubah perilaku pemanggil lama.
    """
    hasil, gagal = [], []
    for jenis, ambil in ((JENIS_PETA, lambda: _peta(path_admin, sekarang_iso, batas)),
                         (JENIS_HARIAN, lambda: _harian(sekarang_iso, batas)),
                         (JENIS_KELAS, lambda: _kelas(path_admin, sekarang_iso, batas)),
                         (JENIS_LOMBA, lambda: _lomba(sekarang_iso, batas))):
        try:
            hasil.extend(ambil())
        except menunggu.GALAT_BACA:
            gagal.append(jenis)
    urut = sorted(hasil, key=lambda b: (b.dibuat, b.order_id), reverse=True)
    return tuple(urut), tuple(gagal)


def hitung(baris) -> dict:
    """{kelompok: n, 'semua': n} atas seluruh baris (sebelum saringan)."""
    jumlah = {k: sum(1 for b in baris if b.status in status) for k, status in KELOMPOK.items()}
    jumlah["semua"] = len(baris)
    return jumlah


def saring(baris, kelompok: Optional[str]):
    """Baris dalam kelompok (None = semua), dipotong `BATAS_BARIS`. Kelompok tak dikenal = ValueError."""
    if kelompok is None:
        return tuple(baris[:BATAS_BARIS])
    if kelompok not in KELOMPOK:
        raise ValueError("kelompok tidak sah")
    return tuple(b for b in baris if b.status in KELOMPOK[kelompok])[:BATAS_BARIS]


# --- Kotak masuk (F2): label, saringan jenis/status, urutan ------------------------------------

def status_seragam(jenis: str, status: str) -> str:
    """Status satu jenis diterjemahkan ke nama seragam (`S_*`); status asing dikembalikan apa adanya.

    Dibagi dengan pembaca Kotak masuk supaya halaman detail tagihan dan daftar memakai satu terjemahan.
    """
    return {JENIS_PETA: _PETA, JENIS_HARIAN: _HARIAN, JENIS_KELAS: _KELAS,
            JENIS_LOMBA: _LOMBA}.get(jenis, {}).get(status, status)


def label_jenis(jenis: str) -> str:
    """Nama jenis yang dipakai UI; jenis asing dikembalikan apa adanya."""
    return dict(JENIS_FILTER).get(jenis) or str(jenis)


def label_status(status: str) -> str:
    """Nama status seragam versi UI ("Lunas" untuk `dibayar`); status tak dikenal apa adanya."""
    return dict(STATUS_FILTER).get(status) or str(status)


def jalur_tagihan(order_id: str) -> str:
    """Halaman detail tagihan (pola layar 48) untuk semua jenis, dari kode order."""
    return "%s?kode=%s" % (RUTE_TAGIHAN, order_id)


def jalur_verifikasi(jenis: str, order_id: str) -> str:
    """Halaman verifikasi bukti yang SUDAH ada untuk tiap jenis (dipakai tombol "Periksa")."""
    if jenis == JENIS_HARIAN:
        return "%s/verifikasi?order=%s" % (RUTE_HARIAN, order_id)
    if jenis == JENIS_KELAS:
        return "%s/verifikasi?order=%s" % (RUTE_KELAS, order_id)
    if jenis == JENIS_LOMBA:
        return "%s/verifikasi?order=%s" % (RUTE_LOMBA, order_id)
    return "%s/verifikasi?order=%s" % (RUTE_PETA, order_id)


def status_kelompok(status: str) -> Optional[str]:
    """Kunci `?status=` yang memuat status seragam ini; None bila status di luar empat kelompok."""
    for kunci, daftar in KELOMPOK_FILTER.items():
        if status in daftar:
            return kunci
    return None


def hitung_jenis(baris) -> dict:
    """{jenis|None: n} jumlah baris per jenis; kunci None = seluruh baris."""
    jumlah = {kode: sum(1 for b in baris if b.jenis == kode) for kode, _label in JENIS_FILTER if kode is not None}
    jumlah[None] = len(baris)
    return jumlah


def hitung_status(baris, jenis: Optional[str] = None) -> dict:
    """{kunci status: n} untuk baris (opsional hanya satu jenis); "semua" = seluruh baris terpilih."""
    dipilih = [b for b in baris if jenis is None or b.jenis == jenis]
    jumlah = {kunci: sum(1 for b in dipilih if b.status in daftar) for kunci, daftar in KELOMPOK_FILTER.items()}
    jumlah["semua"] = len(dipilih)
    return jumlah


def saring_jenis(baris, jenis: Optional[str]):
    """Baris satu jenis (None = semua jenis). Jenis tak dikenal = ValueError."""
    if jenis is None:
        return tuple(baris)
    if jenis not in KODE_JENIS:
        raise ValueError("jenis tidak sah")
    return tuple(b for b in baris if b.jenis == jenis)


def saring_status(baris, status: str):
    """Baris dalam satu kelompok status; "semua" = seluruh baris. Kunci tak dikenal = ValueError."""
    if status == "semua":
        return tuple(baris)
    if status not in KELOMPOK_FILTER:
        raise ValueError("status tidak sah")
    daftar = KELOMPOK_FILTER[status]
    return tuple(b for b in baris if b.status in daftar)


def waktu_tunggu(item: BarisBayar) -> str:
    """Waktu yang dipakai kolom "Menunggu": saat bukti terakhir diunggah (menunggu verifikasi), selain itu dibuat."""
    if item.status == S_MENUNGGU and item.diunggah:
        return item.diunggah
    return item.dibuat


def urutkan(baris) -> Tuple[BarisBayar, ...]:
    """Menunggu verifikasi terlama di atas (bukti paling lama menunggu), status lain terbaru di atas."""
    menunggu = sorted((b for b in baris if b.status == S_MENUNGGU), key=lambda b: (waktu_tunggu(b), b.order_id))
    lain = sorted((b for b in baris if b.status != S_MENUNGGU),
                  key=lambda b: (b.dibuat, b.order_id), reverse=True)
    return tuple(menunggu + lain)


def halaman_baris(baris, halaman: int, per_halaman: int) -> Tuple[BarisBayar, ...]:
    """Potongan satu halaman (1-based); halaman di luar jangkauan = kosong."""
    mulai = (max(1, int(halaman)) - 1) * max(1, int(per_halaman))
    return tuple(baris[mulai:mulai + max(1, int(per_halaman))])


def lengkapi_anak_akun(baris, path_auth) -> Tuple[BarisBayar, ...]:
    """Isi `nama_anak` dan `akun` (login murid) dari siswa_id: satu bacaan siswa dan satu bacaan akun per panggilan.

    Baca-saja; `path_auth` diberikan pemanggil. Galat baca, siswa tanpa baris, akun tidak ada, atau akun ambigu menjadi
    None (tampil "-"); tidak melempar. Dari berkas auth hanya `pengguna` yang keluar: tanpa sandi, hash, token,
    atau kontak.
    """
    siswa_ids = frozenset(b.siswa_id for b in baris if b.siswa_id is not None)
    nama = nama_anak(siswa_ids)
    akun = _akun_murid(siswa_ids, nama, path_auth)
    return tuple(replace(b, nama_anak=nama.get(b.siswa_id), akun=akun.get(b.siswa_id)) for b in baris)


def nama_anak(siswa_ids) -> dict:
    """{siswa_id: nama} untuk id yang ada; galat baca DB = kosong (semua nama tampil "-").

    Fungsi publik bersama: dipakai halaman pembayaran dan antrean verifikasi admin
    (`harian_langganan_admin_http`, `kelas_admin_http`). Tanpa kontak atau akun.
    """
    if not siswa_ids:
        return {}
    try:
        with database.buka() as kon:
            baris = kon.execute("SELECT id,nama FROM siswa WHERE id IN (%s)" % ",".join("?" * len(siswa_ids)),
                                tuple(siswa_ids)).fetchall()
    except GALAT_BACA_ANAK as galat:
        _log.warning("nama anak tidak terbaca: %s", type(galat).__name__)
        return {}
    return {b["id"]: b["nama"] for b in baris}


def _akun_murid(siswa_ids, nama: Mapping, path_auth) -> dict:
    """{siswa_id: pengguna} hanya untuk akun murid yang tunggal; galat baca auth = kosong."""
    if not siswa_ids:
        return {}
    try:
        akun = auth.muat_akun(path_auth)
    except GALAT_BACA_AKUN as galat:
        _log.warning("akun murid tidak terbaca: %s", type(galat).__name__)
        return {}
    murid = [a for a in akun if a.get("peran") == "murid"]
    return {sid: _login_tunggal(murid, sid, nama.get(sid)) for sid in siswa_ids}


def _login_tunggal(murid: list, siswa_id: int, nama: Optional[str]) -> Optional[str]:
    """Pengguna akun murid yang bertaut ke `siswa_id`: tepat satu, dan tidak ada akun lama (tanpa siswa_id) bernama sama.

    Tanpa nama anak, akun lama tidak bisa diperiksa, maka None: tidak menebak.
    """
    if nama is None:
        return None
    bertaut = [a.get("pengguna") for a in murid if a.get("siswa_id") == siswa_id]
    lama = [a for a in murid if a.get("siswa_id") is None and _sama_nama(a.get("pengguna"), nama)]
    if lama or len(bertaut) != 1 or not _nama_sah(bertaut[0]):
        return None
    return bertaut[0]


def _sama_nama(pengguna, nama: str) -> bool:
    return _nama_sah(pengguna) and pengguna.strip().casefold() == nama.strip().casefold()


def _nama_sah(pengguna) -> bool:
    return isinstance(pengguna, str) and pengguna.strip() != ""
