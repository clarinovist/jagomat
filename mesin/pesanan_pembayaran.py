"""Isi halaman Pembayaran bersama untuk pesanan Peta Kemampuan di permukaan murid (renderer murni, tanpa DB).

Keputusan Pemilik 30 Nov 2026: tampilan bayar semua produk diseragamkan (`pembayaran_pages`), transfer saja (QRIS
menyusul), tanpa janji kabar WhatsApp. Ledger transfer, token, dan rute tetap milik `pesanan_transfer`/`pesanan_http`:
modul ini hanya memetakan `TampilanTransfer` ke `Pembayaran`. Nominal hanya dari tagihan ledger (49.000 + kode unik).
Status yang masih dibayar (belum bayar, menunggu pemeriksaan, ditolak) dipetakan `pembayaran`; lunas dengan laporan
terbit dipetakan `pembayaran_lunas`; keadaan jarang (kedaluwarsa, perlu diperiksa, refund, lunas yang laporannya belum
terbit) dipetakan `pembayaran_akhir`, jadi murid tidak lagi melihat halaman status lama selama rekening transfer siap.
"""
from __future__ import annotations

from typing import Optional

import pembayaran_pages as byr
import pesanan_transfer_pages as trf
from pesanan_dasar import (
    RUPIAH_PAKET, STATUS_BELUM_BAYAR, STATUS_DIREFUND, STATUS_DITOLAK, STATUS_KEDALUWARSA, STATUS_MENUNGGU_VERIFIKASI,
    STATUS_PERLU_DIPERIKSA, STATUS_SUDAH_DIBAYAR,
)
from pesanan_permukaan import Rute
from pesanan_transfer_pages import AKSI_BUKTI, AKSI_TAGIHAN, rupiah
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
COPY_LALU = ("Setelah lunas: buka laporan", "Laporan Peta Kemampuan %s langsung terbit.")
COPY_TAHAP_AKHIR = "Laporan terbit"
COPY_KEMBALI_ORTU = "Kembali ke halaman Ayah/Bunda"
COPY_LUNAS_JUDUL = "Laporan %s sudah terbit"
COPY_LUNAS_SUB = "Laporan Peta Kemampuan ada di halaman Ayah/Bunda."
COPY_TOMBOL_LAPORAN = "Buka laporan Peta Kemampuan"
# Keadaan jarang (`pembayaran_akhir`): kalimat dari halaman status lama, tanpa janji kabar WhatsApp (30 Nov 2026).
COPY_LABEL_KEDALUWARSA = "Waktu pembayaran habis"
COPY_LABEL_DITOLAK_LEWAT = "Bukti ditolak, waktu bayar habis"
COPY_KEDALUWARSA = "Waktu pembayaran habis dan belum ada pembayaran yang tercatat."
COPY_TIDAK_BISA_ULANG = "Pembayaran ini tidak bisa dibuat ulang lagi dari halaman ini. Hubungi tim lewat WhatsApp."
COPY_LABEL_DIPERIKSA = "Sedang diperiksa"
COPY_DIPERIKSA = "Pembayaran Anda sedang diperiksa tim. Tidak perlu membayar lagi."
COPY_LABEL_REFUND = "Dikembalikan"
COPY_REFUND = "Pembayaran ini sudah dikembalikan oleh tim."
COPY_DITERIMA_JUDUL = "Pembayaran diterima"
COPY_DITERIMA_SUB = "Laporan Peta Kemampuan sedang disiapkan."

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


def _catatan(tampil) -> str:
    return COPY_PENGANTAR_TAGIHAN if tampil.nominal is None else ""


def _batas_unggah(tampil, unggah) -> bool:
    """Bukti sudah mencapai batas: kotak unggah ditutup, tim yang membantu (mockup Pembayaran 8 Des 2026)."""
    return tampil.nominal is not None and unggah is None and tampil.jumlah_bukti >= MAKS_BUKTI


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
        catatan_bayar=_catatan(tampil), batas_unggah=_batas_unggah(tampil, unggah),
        setelah_lunas=(COPY_LALU[0], COPY_LALU[1] % anak), tahap_akhir=COPY_TAHAP_AKHIR)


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


def _kedaluwarsa(tampil, token_untuk, rute: Rute) -> tuple:
    """(label, teks, form) untuk tagihan yang waktu bayarnya habis; form hanya bila jendela baru boleh dibuka."""
    alasan = f" {byr.COPY_ALASAN} {tampil.alasan_tolak}." if tampil.ditolak_lewat and tampil.alasan_tolak else ""
    label = COPY_LABEL_DITOLAK_LEWAT if tampil.ditolak_lewat else COPY_LABEL_KEDALUWARSA
    if tampil.boleh_ulang:
        pengantar = trf.COPY_PENGANTAR_ULANG_DITOLAK if tampil.ditolak_lewat else trf.COPY_PENGANTAR_ULANG
        form = byr.FormAksi(rute.ulang_transfer, token_untuk(trf.AKSI_ULANG), trf.COPY_TOMBOL_ULANG)
        return label, pengantar + alasan, form
    if tampil.ditolak_lewat:
        return label, trf.COPY_DITOLAK_LEWAT_BANTUAN + alasan, None
    return label, f"{COPY_KEDALUWARSA} {COPY_TIDAK_BISA_ULANG}", None


def _selesai(tampil, token_untuk, rute: Rute) -> Optional[tuple]:
    """(nada, label, teks, form) untuk tagihan yang tidak lagi dibayar; None bila status bukan keadaan selesai."""
    if tampil.status == STATUS_KEDALUWARSA:
        label, teks, form = _kedaluwarsa(tampil, token_untuk, rute)
        return "koral", label, teks, form
    if tampil.status == STATUS_PERLU_DIPERIKSA:
        return "kuning", COPY_LABEL_DIPERIKSA, COPY_DIPERIKSA, None
    if tampil.status == STATUS_DIREFUND:
        return "kuning", COPY_LABEL_REFUND, COPY_REFUND, None
    return None


def pembayaran_akhir(tampil, token_untuk, rute: Rute, nama_anak: str = "", kelas: str = "", kode_murid: str = "",
                     laporan_terbit: bool = False) -> Optional[byr.Pembayaran]:
    """`Pembayaran` untuk keadaan jarang (kedaluwarsa, perlu diperiksa, refund, lunas yang laporannya belum terbit).

    None bila status masih dibayar (`pembayaran`) atau lunas dengan laporan terbit (`pembayaran_lunas`).
    Tidak ada catatan "tidak dapat dikembalikan" di sini: kalimat itu salah untuk order yang direfund.
    """
    from pesanan_murid_pages import TUJUAN_ORANG_TUA
    anak = nama_anak or "anak"
    umum = dict(produk=COPY_PRODUK, keterangan=COPY_KETERANGAN % anak, untuk=nama_anak, kelas=kelas,
                kode_murid=kode_murid, ikon="peta", rincian=COPY_RINCIAN, baris=((COPY_BARIS, RUPIAH_PAKET),))
    if tampil.status == STATUS_SUDAH_DIBAYAR:
        if laporan_terbit:
            return None
        return byr.Pembayaran(tahap=byr.TAHAP_LUNAS, tahap_akhir=COPY_TAHAP_AKHIR,
                              lunas=(COPY_DITERIMA_JUDUL, COPY_DITERIMA_SUB),
                              tombol_lunas=(COPY_KEMBALI_ORTU, TUJUAN_ORANG_TUA), daftar_tahap_lunas=False, **umum)
    selesai = _selesai(tampil, token_untuk, rute)
    if selesai is None:
        return None
    nada, label, teks, form = selesai
    return byr.Pembayaran(tahap=byr.TAHAP_SELESAI, info=(nada, teks), label_selesai=label, form_tagihan=form, **umum)
