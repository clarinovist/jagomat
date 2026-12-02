"""Isi halaman Pembayaran bersama untuk pesanan Peta Kemampuan di permukaan murid (renderer murni, tanpa DB).

Keputusan Pemilik 30 Nov 2026: tampilan bayar semua produk diseragamkan (`pembayaran_pages`), transfer saja (QRIS
menyusul), tanpa janji kabar WhatsApp. Ledger transfer, token, dan rute tetap milik `pesanan_transfer`/`pesanan_http`:
modul ini hanya memetakan `TampilanTransfer` ke `Pembayaran`. Nominal hanya dari tagihan ledger (49.000 + kode unik).
Status yang masih dibayar (belum bayar, menunggu pemeriksaan, ditolak) dipetakan `pembayaran`; lunas dengan laporan
terbit dipetakan `pembayaran_lunas`. Status lain memakai halaman status lama (kedaluwarsa, perlu diperiksa, refund,
lunas yang laporannya belum terbit).
"""
from __future__ import annotations

from typing import Optional

import pembayaran_pages as byr
from pesanan_dasar import RUPIAH_PAKET, STATUS_BELUM_BAYAR, STATUS_DITOLAK, STATUS_MENUNGGU_VERIFIKASI
from pesanan_permukaan import Rute
from pesanan_transfer_pages import AKSI_BUKTI, AKSI_TAGIHAN, COPY_BATAS_TERCAPAI, rupiah
from schema_transfer import MAKS_BUKTI

COPY_PRODUK = "Peta Kemampuan"
COPY_KETERANGAN = "Laporan lengkap dari cek kemampuan %s"
COPY_RINCIAN = (("Isi", "Peta materi, pola salah, urutan belajar"), ("Bentuk", "Halaman web dan PDF"),
                ("Terbit", "Otomatis setelah lunas"))
COPY_BARIS = "Peta Kemampuan, sekali bayar"
COPY_INFO = (
    "Bukan langganan dan tidak dapat dikembalikan. %s ini jadi potongan saat Ayah/Bunda "
    "mendaftarkan %s ke kelas pertama dalam 90 hari."
)
COPY_TOMBOL_TAGIHAN = "Tampilkan rekening dan nominal"
COPY_PENGANTAR_TAGIHAN = "Tekan tombol di bawah untuk melihat rekening dan nominal persis yang harus Anda transfer."
COPY_TOMBOL_UNGGAH = "Unggah bukti"
COPY_TOMBOL_UNGGAH_ULANG = "Unggah ulang bukti"
COPY_LALU = ("Setelah lunas: buka laporan", "Laporan Peta Kemampuan langsung terbit di halaman Ayah/Bunda.")
COPY_TAHAP_AKHIR = "Laporan terbit"
COPY_KEMBALI_ORTU = "Kembali ke halaman Ayah/Bunda"
COPY_LUNAS_JUDUL = "Laporan %s sudah terbit"
COPY_LUNAS_SUB = "Laporan Peta Kemampuan ada di halaman Ayah/Bunda."
COPY_TOMBOL_LAPORAN = "Buka laporan Peta Kemampuan"

_TAHAP = {STATUS_BELUM_BAYAR: byr.TAHAP_BAYAR, STATUS_MENUNGGU_VERIFIKASI: byr.TAHAP_PERIKSA,
          STATUS_DITOLAK: byr.TAHAP_TOLAK}


def _rekening(rekening) -> tuple:
    if rekening is None:
        return ()
    return (("Bank", rekening.nama_bank), ("Nomor", rekening.nomor_label), ("Atas nama", rekening.atas_nama))


def _form_unggah(tampil, token_untuk, rute: Rute) -> Optional[byr.FormAksi]:
    if not tampil.boleh_unggah:
        return None
    teks = COPY_TOMBOL_UNGGAH_ULANG if tampil.status == STATUS_DITOLAK else COPY_TOMBOL_UNGGAH
    return byr.FormAksi(rute.bukti, token_untuk(AKSI_BUKTI), teks)


def _catatan(tampil, unggah) -> str:
    if tampil.nominal is None:
        return COPY_PENGANTAR_TAGIHAN
    if unggah is None and tampil.jumlah_bukti >= MAKS_BUKTI:
        return COPY_BATAS_TERCAPAI
    return ""


def pembayaran(tampil, rekening, token_untuk, rute: Rute, nama_anak: str = "", kelas: str = "",
               kode_murid: str = "") -> Optional[byr.Pembayaran]:
    """`Pembayaran` untuk pesanan yang masih dibayar lewat transfer; None bila status/tagihan tidak cocok."""
    tahap = _TAHAP.get(tampil.status)
    if tahap is None or (tampil.nominal is None and not tampil.boleh_tagihan):
        return None
    form_tagihan = (byr.FormAksi(rute.tagihan, token_untuk(AKSI_TAGIHAN), COPY_TOMBOL_TAGIHAN)
                    if tampil.boleh_tagihan else None)
    unggah = _form_unggah(tampil, token_untuk, rute)
    anak = nama_anak or "anak"
    info_teks = COPY_INFO % (rupiah(RUPIAH_PAKET), anak)
    return byr.Pembayaran(
        produk=COPY_PRODUK, keterangan=COPY_KETERANGAN % anak, tahap=tahap, untuk=nama_anak,
        kelas=kelas, kode_murid=kode_murid, ikon="peta", rincian=COPY_RINCIAN, baris=((COPY_BARIS, RUPIAH_PAKET),),
        info=("hijau", info_teks), nominal=tampil.nominal, rekening=_rekening(rekening), batas=tampil.kedaluwarsa,
        alasan_tolak=tampil.alasan_tolak or "", form_tagihan=form_tagihan, form_unggah=unggah,
        catatan_bayar=_catatan(tampil, unggah), setelah_lunas=COPY_LALU, tahap_akhir=COPY_TAHAP_AKHIR)


def pembayaran_lunas(nama_anak: str = "", kelas: str = "", kode_murid: str = "") -> byr.Pembayaran:
    """Layar lunas Peta: hanya dipanggil pemanggil bila order `sudah_dibayar` DAN laporan sudah terbit (purna)."""
    from pesanan_murid_pages import TUJUAN_ORANG_TUA
    anak = nama_anak or "anak"
    return byr.Pembayaran(
        produk=COPY_PRODUK, keterangan=COPY_KETERANGAN % anak,
        tahap=byr.TAHAP_LUNAS, untuk=nama_anak, kelas=kelas, kode_murid=kode_murid, ikon="peta",
        rincian=COPY_RINCIAN, baris=((COPY_BARIS, RUPIAH_PAKET),),
        info=("hijau", COPY_INFO % (rupiah(RUPIAH_PAKET), anak)),
        tahap_akhir=COPY_TAHAP_AKHIR, lunas=(COPY_LUNAS_JUDUL % anak, COPY_LUNAS_SUB),
        tombol_lunas=(COPY_TOMBOL_LAPORAN, TUJUAN_ORANG_TUA), daftar_tahap_lunas=False)  # bisa lunas lewat QRIS
