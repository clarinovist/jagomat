"""Pembaca baca-saja satu tagihan untuk halaman Detail tagihan (F2, pola layar 48) dari tiga jenis pembayaran.

Halaman daftar Kotak masuk (`admin_pembayaran_semua`) sudah menyatukan ketiga ledger; modul ini melengkapi satu barisnya
menjadi kerangka yang sama untuk semua jenis: ringkasan, daftar bukti, dan garis waktu "Perjalanan".

Sumbernya pembaca yang SUDAH ada, tanpa kueri tulis dan tanpa salinan aturan status:

* Peta Kemampuan — `pesanan_admin_transfer.detail` (+ `pesanan_status.jendela_terbaru` untuk batas bayar).
* Latihan Harian — `harian_langganan_putusan.detail`.
* Paket Belajar — `kelas_putusan.detail`.

Jenis ditentukan dari awalan kode order (`ord_`, `hor_`, `kor_`); kode yang tidak sah atau tidak ditemukan = `None`.
Nama anak diisi pemanggil lewat `admin_pembayaran_semua.nama_anak` (modul ini tidak membaca kontak, akun, nama berkas,
atau sha256). Waktu tetap UTC naif seperti ledger; renderer menampilkannya dalam WIB.
"""
from __future__ import annotations

from typing import Optional

import admin_pembayaran_semua as semua
import database
import harian_langganan_dasar as hd
import harian_langganan_putusan as harian_putusan
import harian_refund
import kelas_dasar as kd
import kelas_putusan
import kelas_store
import pengembalian_kelas
import pesanan
import pesanan_admin_order
import pesanan_admin_transfer as pat
import pesanan_dasar as d

AWALAN = ((d.PREFIX_ORDER, semua.JENIS_PETA), (hd.PREFIX_ORDER, semua.JENIS_HARIAN), (kd.PREFIX_ORDER, semua.JENIS_KELAS))
JALUR_BUKTI = {
    semua.JENIS_PETA: "/admin/pesanan/bukti",
    semua.JENIS_HARIAN: "/admin/langganan/bukti",
    semua.JENIS_KELAS: "/admin/kelas/bukti",
}
LABEL_JUDUL = "Tagihan dibuat"
LABEL_BUKTI = "Bukti ke-%d diunggah"
LABEL_SETUJU = "Bukti disetujui"
LABEL_TOLAK = "Bukti ditolak"
LABEL_KEDALUWARSA = "Waktu bayar habis"
LABEL_REFUND = "Uang kembali dicatat"
NADA_MERAH = "merah"


def jenis_dari_kode(kode) -> Optional[str]:
    """Jenis pembayaran dari awalan kode order; None bila kode bukan milik ketiga ledger ini."""
    if type(kode) is not str:
        return None
    for awalan, jenis in AWALAN:
        if kode.startswith(awalan):
            return jenis
    return None


_PERIKSA_KODE = {semua.JENIS_PETA: d.periksa_order_id,
                 semua.JENIS_HARIAN: hd.periksa_order_id,
                 semua.JENIS_KELAS: kd.periksa_order_id}


def periksa_kode(nilai) -> str:
    """Kode order salah = `PesananDataTidakSah` (pemanggil menanggapinya sebagai 404, seperti rute lain).

    Bentuk kode divalidasi aturan domain jenisnya (`ord_`/`hor_`/`kor_` + 32 hex), bukan hanya awalannya, supaya kode
    cacat tidak lolos sampai kueri dan berakhir sebagai 503.
    """
    jenis = jenis_dari_kode(nilai)
    if jenis is None:
        raise d.PesananDataTidakSah("kode tagihan tidak sah")
    return _PERIKSA_KODE[jenis](nilai)


def _bukti(daftar, jenis: str) -> tuple:
    """Daftar bukti untuk renderer: nomor, waktu, jenis berkas, ukuran, keadaan, dan tautan buka.

    Tanpa nama berkas dan tanpa sha256: hanya yang sudah tampil di halaman verifikasi jenis itu.
    """
    alamat = JALUR_BUKTI[jenis]
    return tuple({"nomor": nomor, "waktu": b.get("diunggah") or b.get("waktu"),
                  "mime": b.get("mime") or "", "ukuran": b.get("ukuran"),
                  "keadaan": b.get("keadaan") or "menunggu",
                  "jalur": "%s?id=%s" % (alamat, b.get("id"))}
                 for nomor, b in enumerate(daftar or (), 1))


def _langkah(dibuat, bukti, keputusan, kedaluwarsa, status: str, refund: bool = False) -> tuple:
    """Garis waktu "Perjalanan": hanya langkah yang datanya ada, terurut waktu (tanpa waktu = paling akhir)."""
    langkah = [{"judul": LABEL_JUDUL, "keterangan": "", "waktu": dibuat, "nada": ""}]
    for b in bukti:
        langkah.append({"judul": LABEL_BUKTI % b["nomor"], "keterangan": "", "waktu": b["waktu"], "nada": ""})
    for k in keputusan or ():
        setuju = k.get("keputusan") == "setuju"
        langkah.append({"judul": LABEL_SETUJU if setuju else LABEL_TOLAK,
                        "keterangan": k.get("alasan") or "", "waktu": k.get("dibuat"),
                        "nada": "" if setuju else NADA_MERAH})
    if refund:
        langkah.append({"judul": LABEL_REFUND, "keterangan": "", "waktu": None, "nada": NADA_MERAH})
    if status == semua.S_KEDALUWARSA:
        langkah.append({"judul": LABEL_KEDALUWARSA, "keterangan": "", "waktu": kedaluwarsa, "nada": NADA_MERAH})
    return tuple(sorted(langkah, key=lambda x: x["waktu"] or ""))


def _peta(path_admin, kode: str, sekarang_iso: str) -> Optional[dict]:
    """Peta Kemampuan: `pesanan_admin_order.detail_order` (tanpa perlu transfer terpasang) + daftar bukti transfer."""
    with pesanan.buka(path_admin) as kon:
        detail = pesanan_admin_order.detail_order(kon, kode, sekarang_iso)
        if detail is None:
            return None
        transfer = pat.detail(kon, kode, sekarang_iso) or {}
        baris = kon.execute("SELECT siswa_id FROM pesanan_order WHERE order_id=?", (kode,)).fetchone()
    status = semua.status_seragam(semua.JENIS_PETA, detail["status"])
    bukti = _bukti(transfer.get("bukti"), semua.JENIS_PETA)
    keputusan = transfer.get("keputusan") or ()
    return {"jenis": semua.JENIS_PETA, "order_id": kode, "siswa_id": baris["siswa_id"] if baris else None,
            "akun": detail["akun"], "produk": semua.label_jenis(semua.JENIS_PETA), "paket": "",
            "nominal": detail["nominal"], "status": status, "status_mentah": detail["status"],
            "dibuat": detail["dibuat"], "kedaluwarsa": detail["kedaluwarsa"], "bukti": bukti,
            "keputusan": keputusan, "purna": detail["purna"],
            "langkah": _langkah(detail["dibuat"], bukti, keputusan, detail["kedaluwarsa"], status,
                                refund=detail["status"] == d.STATUS_DIREFUND),
            "bisa_refund": detail["status"] in d.STATUS_BISA_REFUND}


def _harian(kode: str, sekarang_iso: str) -> Optional[dict]:
    with database.buka() as kon:
        detail = harian_putusan.detail(kon, kode, sekarang_iso)
        if detail is None:
            return None
        order = kon.execute("SELECT dibuat,kedaluwarsa,rupiah FROM harian_order WHERE id=?", (kode,)).fetchone()
        refund = harian_refund.baca(kon, kode)
    status = semua.status_seragam(semua.JENIS_HARIAN, detail["status"])
    bukti = _bukti(detail["bukti"], semua.JENIS_HARIAN)
    dibuat, kedaluwarsa = (order["dibuat"], order["kedaluwarsa"]) if order else (None, None)
    return {"jenis": semua.JENIS_HARIAN, "order_id": kode, "siswa_id": detail["siswa_id"],
            "produk": semua.label_jenis(semua.JENIS_HARIAN), "paket": detail["paket"],
            "nominal": detail["nominal"], "rupiah": order["rupiah"] if order else None,
            "status": status, "status_mentah": detail["status"],
            "refund_nominal": (refund or {}).get("nominal"),
            "dibuat": dibuat, "kedaluwarsa": kedaluwarsa,
            "bukti": bukti, "keputusan": detail["keputusan"],
            "langkah": _langkah(dibuat, bukti, detail["keputusan"], kedaluwarsa, status),
            # Refund hanya untuk order lunas yang belum direfund (status mentah = aktif).
            "bisa_refund": detail["status"] == hd.STATUS_AKTIF}


def _kelas(path_admin, kode: str, sekarang_iso: str) -> Optional[dict]:
    with kelas_store.buka(path_admin) as kon:
        detail = kelas_putusan.detail(kon, kode, sekarang_iso)
        if detail is None:
            return None
        order = kon.execute("SELECT dibuat,kedaluwarsa FROM kelas_order WHERE id=?", (kode,)).fetchone()
        tagihan = pengembalian_kelas.tagihan_refund_kelas(kon, kode) or {}
        refund = pengembalian_kelas.baca_refund_kelas(kon, kode)
    # Refund kelas hanya catatan uang: paket tetap aktif, tetapi tampilan tagihan memakai label refund (sama dengan
    # daftar Pembayaran) supaya baris "Uang kembali" tampil dan tagihan tidak terbaca lunas biasa.
    mentah = d.STATUS_DIREFUND if refund is not None else detail["status"]
    status = semua.S_DIREFUND if refund is not None else semua.status_seragam(semua.JENIS_KELAS, detail["status"])
    bukti = _bukti(detail["bukti"], semua.JENIS_KELAS)
    dibuat, kedaluwarsa = (order["dibuat"], order["kedaluwarsa"]) if order else (None, None)
    return {"jenis": semua.JENIS_KELAS, "order_id": kode, "siswa_id": detail["siswa_id"],
            "produk": semua.label_jenis(semua.JENIS_KELAS), "paket": semua._paket_kelas(detail["kode_paket"]),
            "nominal": detail["total"], "status": status, "dibuat": dibuat, "kedaluwarsa": kedaluwarsa,
            "bukti": bukti, "keputusan": detail["keputusan"],
            "langkah": _langkah(dibuat, bukti, detail["keputusan"], kedaluwarsa, status, refund=refund is not None),
            "status_mentah": mentah, "rupiah": tagihan.get("tagihan"),
            "refund_nominal": (refund or {}).get("nominal"),
            # Refund hanya catatan uang: paket tetap aktif sesudahnya, jadi gerbangnya juga "belum ada catatan refund".
            "bisa_refund": detail["status"] == kd.STATUS_AKTIF and refund is None}


def baca(path_admin, kode, sekarang_iso: str) -> Optional[dict]:
    """Detail satu tagihan (dict baru) atau None bila kodenya tidak dikenal jenisnya/order tidak ditemukan.

    Galat baca ledger diteruskan ke pemanggil (pola halaman admin lain: 503 jujur, bukan halaman kosong).
    """
    kode = periksa_kode(kode)
    jenis = jenis_dari_kode(kode)
    if jenis == semua.JENIS_PETA:
        return _peta(path_admin, kode, sekarang_iso)
    if jenis == semua.JENIS_HARIAN:
        return _harian(kode, sekarang_iso)
    return _kelas(path_admin, kode, sekarang_iso)
