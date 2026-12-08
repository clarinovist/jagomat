"""Halaman pesanan Paket Coba (funnel Fase 3c-3): status pesanan dan pesan jujur.

Hanya HTML native (tanpa JS). Renderer murni: tidak membuka basis data, tidak membuat
token, dan tidak menghubungi provider; `pesanan_http` memberi nilai yang sudah
diputuskan. Batas isi:

- Nominal hanya satu: `pesanan_dasar.RUPIAH_PAKET` (lewat kalimat harga disetujui
  `funnel_pages.COPY_HARGA`). Tidak ada nominal dari form, URL, atau provider.
- `sudah_dibayar` hanya menyatakan pembayaran diterima; tidak ada akses laporan,
  latihan, atau konsultasi di fase ini. Tidak ada tombol "saya sudah bayar" yang
  mengubah status: satu-satunya tombol periksa meminta server menanyakan provider.
- Gambar QR hanya `<img src="/pesanan/qr">` (same-origin); URL provider tidak tampil.
- Nama anak tampil di badan halaman (di-escape), tidak pernah di URL atau pesan galat.
"""
from __future__ import annotations

import brand
from cek_pages import RUTE_HASIL, _a, _bungkus, _e, _kepala
from funnel_pages import COPY_HARGA
from peta_hero import hero_peta
from playful_style import GAYA_CERIA
from pesanan_dasar import (
    RUPIAH_PAKET, STATUS_BELUM_BAYAR, STATUS_DIREFUND, STATUS_DITOLAK, STATUS_KEDALUWARSA,
    STATUS_MENUNGGU_VERIFIKASI, STATUS_PERLU_DIPERIKSA, STATUS_SUDAH_DIBAYAR,
)
from pesanan_permukaan import RUTE_GURU, Rute, rute_untuk_peran
from pesanan_transfer_pages import COPY_JUDUL_QRIS, COPY_PETUNJUK_QRIS, COPY_STATUS_PILIH, rupiah
from pesanan_voucher_pages import kartu_voucher

RUTE_STATUS = "/pesanan"
RUTE_QR = "/pesanan/qr"
RUTE_PERIKSA = "/pesanan/periksa"
RUTE_ULANG = "/pesanan/ulang"
RUTE_BUAT = "/pesanan/buat"
RUTE_KONTAK = "/akun/kontak"
ALIS = "PAKET COBA"
ID_JUDUL = "judul-pesanan"

COPY_JUDUL = "Pesanan Peta Kemampuan"
COPY_TUTUP = (
    "Pembayaran Peta Kemampuan belum dibuka. Belum ada tagihan yang dibuat, jadi tidak ada "
    "yang perlu Anda bayar sekarang."
)
COPY_TUTUP_SUDAH_BAYAR = (
    "Jika Anda sudah pernah membayar, pembayaran itu tetap tercatat. "
    "Hubungi tim lewat WhatsApp bila ada yang perlu dipastikan."
)
# Selaras COPY_PEMBATALAN (24 Nov 2026: tanpa uang kembali otomatis; Rp49.000 menjadi deposit).
COPY_REFUND = (
    "Laporan langsung terbit setelah pembayaran terverifikasi, jadi pembayaran tidak dapat dikembalikan. Rp49.000 Anda menjadi potongan biaya bulan pertama kelas Jagomat, bila Anda daftar dalam 90 hari. Kalau laporan belum terbit, "
    "hubungi tim lewat WhatsApp. Kami bantu sampai laporan Anda terbit. Tidak ada uang kembali otomatis."
)
# Versi ringkas untuk murid (/murid/pesanan): fakta sama dengan COPY_REFUND, tanpa klaim baru.
COPY_REFUND_RINGKAS = (
    f"Tidak dapat dikembalikan. {rupiah(RUPIAH_PAKET)} ini jadi potongan biaya bulan pertama "
    "kelas Jagomat bila daftar dalam 90 hari."
)
COPY_KUOTA_HABIS = (
    "Antrean pembayaran Peta Kemampuan sedang penuh. Silakan coba lagi nanti; "
    "akun dan hasil yang sudah ada tetap bisa dibuka."
)
COPY_BUTUH_KONTAK = (
    "Nomor WhatsApp Anda belum tersimpan. Kami butuh nomor itu untuk menghubungi Anda "
    "setelah pembayaran. Lengkapi dulu nomornya, lalu kembali ke hasil cek."
)
COPY_CEK_BELUM_SELESAI = (
    "Peta Kemampuan dibuka setelah cek gratis anak selesai. Cek belum selesai, jadi belum "
    "ada pesanan yang dibuat."
)
COPY_BELUM_SIAP = (
    "Pesanan belum bisa diproses sekarang. Tidak ada yang berubah; coba lagi nanti "
    "atau hubungi tim lewat WhatsApp."
)
COPY_BENTROK = (
    "Pesanan Anda perlu dicek tim sebelum bisa dilanjutkan. Tidak perlu membayar lagi; "
    "tim akan menghubungi lewat WhatsApp."
)
COPY_BATAS_ULANG = (
    "Pembayaran ini tidak bisa dibuat ulang lagi dari halaman ini. "
    "Hubungi tim lewat WhatsApp."
)
COPY_FORM_TIDAK_SAH = "Form tidak sah atau sudah kedaluwarsa. Muat ulang halaman, lalu coba lagi."
COPY_TERLALU_BANYAK = "Terlalu banyak permintaan. Coba lagi sebentar."

COPY_STATUS = {
    STATUS_BELUM_BAYAR: ("Menunggu pembayaran",
                         "Pindai kode QRIS dengan aplikasi pembayaran Anda. Status berubah "
                         "setelah pembayaran terverifikasi, bukan saat Anda menekan tombol."),
    STATUS_SUDAH_DIBAYAR: ("Pembayaran diterima", "Pembayaran diterima. Laporan sedang disiapkan."),
    STATUS_PERLU_DIPERIKSA: ("Pembayaran sedang diperiksa",
                             "Pembayaran Anda sedang diperiksa tim. Tidak perlu membayar lagi; "
                             "tim akan menghubungi lewat WhatsApp."),
    STATUS_KEDALUWARSA: ("Waktu pembayaran habis",
                         "Waktu pembayaran habis dan belum ada pembayaran yang tercatat."),
    STATUS_DIREFUND: ("Pembayaran dikembalikan", "Pembayaran ini sudah dikembalikan oleh tim."),
    STATUS_MENUNGGU_VERIFIKASI: ("Bukti diterima, menunggu pemeriksaan",
                                 "Bukti transfer Anda sudah kami terima dan sedang diperiksa tim. "
                                 "Tidak perlu membayar lagi."),
    STATUS_DITOLAK: ("Bukti belum sesuai",
                     "Bukti transfer Anda belum bisa diterima. Periksa alasannya, lalu unggah ulang "
                     "atau hubungi tim lewat WhatsApp."),
}
# Tampilan saja (status domain tetap kedaluwarsa): bukti terakhir ditolak lalu waktu bayar habis.
COPY_STATUS_DITOLAK_LEWAT = ("Bukti ditolak, waktu bayar habis",
                             "Bukti transfer Anda ditolak tim dan waktu pembayarannya sudah habis. Buka waktu "
                             "pembayaran baru lalu unggah bukti yang sesuai, atau hubungi tim lewat WhatsApp.")
# Status belum bayar bila jalur transfer ikut ditawarkan (QRIS, bila ada, menjadi pilihan kedua).
COPY_STATUS_PILIH_CARA = ("Menunggu pembayaran", COPY_STATUS_PILIH)
COPY_STATUS_TERBIT = "Pembayaran diterima. Laporan lengkap sudah terbit di halaman Ayah/Bunda."
COPY_QR_BELUM_ADA = "Kode QR belum tersedia saat ini."
COPY_BELUM_TERPERIKSA = (
    "Status terbaru belum bisa diperiksa ke penyedia pembayaran sekarang. "
    "Tampilan ini belum tentu yang terbaru."
)
COPY_ALT_QR = "Kode QRIS untuk membayar Peta Kemampuan"
COPY_TOMBOL = {
    "periksa": "Periksa status pembayaran",
    "buat": "Coba lagi",
    "ulang": "Buat ulang pembayaran",
}
AKSI_RUTE = {"periksa": RUTE_PERIKSA, "buat": RUTE_BUAT, "ulang": RUTE_ULANG}
UKURAN_QR = 240


def _rute(ident) -> Rute:
    """Peta rute menurut peran identitas halaman (guru bila tidak ada)."""
    return rute_untuk_peran(ident[1] if ident else None)


def _murid(ident) -> bool:
    return _rute(ident) is not RUTE_GURU


def _kepala_ident(ident, nama_anak: str = "") -> str:
    rute = _rute(ident)
    # Murid: tautan kembali sudah ada di topbar shell murid, jadi jejak dalam isi dikosongkan.
    return _kepala(ALIS, COPY_JUDUL, ID_JUDUL, nama_anak,
                   beranda="" if _murid(ident) else rute.beranda, label_beranda=rute.label_beranda)


def _bungkus_ident(ident, isi: str, css_tambahan: str = "") -> bytes:
    """Guru: bingkai pengelola lama; murid: shell murid dengan tautan kembali ke Halaman Ayah/Bunda.

    `css_tambahan` hanya untuk shell murid; gaya penekanan nominal selalu ikut di shell murid.
    """
    if not _murid(ident):
        return _bungkus(ident, COPY_JUDUL, ID_JUDUL, isi)
    import pesanan_murid_pages
    return pesanan_murid_pages.halaman_murid(
        COPY_JUDUL, ID_JUDUL, isi, pesanan_murid_pages.TUJUAN_ORANG_TUA, pesanan_murid_pages.LABEL_ORANG_TUA,
        css_tambahan + pesanan_murid_pages.GAYA_PESANAN_MURID)


def _nominal_murid(ident) -> str:
    """Nominal paket yang ditebalkan di halaman murid; kosong untuk guru (markup guru tetap)."""
    return rupiah(RUPIAH_PAKET) if _murid(ident) else ""


def _kalimat_harga(ident) -> str:
    """Kalimat harga paket; nominal ditebalkan hanya di shell murid."""
    import pesanan_murid_pages
    return pesanan_murid_pages.harga_tebal(COPY_HARGA, _nominal_murid(ident))


def _kartu(isi: str) -> str:
    return f'<div class="kartu-st">{isi}</div>'


def _tautan(tujuan) -> str:
    if not tujuan:
        return ""
    href, label = tujuan
    return f'<p class="akun-aksi-sandi"><a href="{_a(href)}">{_e(label)}</a></p>'


def _catatan_refund(ident=None) -> str:
    """Catatan refund: versi ringkas di permukaan murid; guru tetap kalimat lengkap (COPY_REFUND)."""
    teks = COPY_REFUND_RINGKAS if _murid(ident) else COPY_REFUND
    return f'<p class="funnel-catatan-st">{_e(teks)}</p>'


def halaman_tertutup(ident) -> bytes:
    """Gerbang pembayaran tertutup: status jujur, tanpa form, tanpa nama atau data order."""
    isi = (
        _kepala_ident(ident)
        + _kartu(f"<h2>Belum dibuka</h2><p>{_e(COPY_TUTUP)}</p><p>{_e(COPY_TUTUP_SUDAH_BAYAR)}</p>")
        + _catatan_refund(ident)
    )
    return _bungkus_ident(ident, isi)


def halaman_info(ident, judul: str, teks: str, tautan=None) -> bytes:
    """Pesan tetap tanpa form (kontak kosong, kuota habis, cek belum selesai, galat)."""
    isi = (
        _kepala_ident(ident)
        + _kartu(f"<h2>{_e(judul)}</h2><p>{_e(teks)}</p>")
        + _tautan(tautan)
    )
    return _bungkus_ident(ident, isi)


def _blok_qr(rute: Rute, pilihan_kedua: bool = False) -> str:
    gambar = (
        f'<p><img src="{rute.qr}" alt="{_a(COPY_ALT_QR)}" width="{UKURAN_QR}" '
        f'height="{UKURAN_QR}"></p>'
    )
    if not pilihan_kedua:
        return gambar
    return f"<h2>{_e(COPY_JUDUL_QRIS)}</h2><p>{_e(COPY_PETUNJUK_QRIS)}</p>" + gambar


def _form(rute: Rute, aksi: str, token: str) -> str:
    alamat = {"periksa": rute.periksa, "buat": rute.buat, "ulang": rute.ulang}[aksi]
    return (
        f'<form method="post" action="{alamat}">'
        f'<input type="hidden" name="token" value="{_a(token)}">'
        '<p class="akun-aksi-sandi">'
        f'<button type="submit" class="tombol-utama-akun">{_e(COPY_TOMBOL[aksi])}</button></p>'
        "</form>"
    )


def _catatan_status(tampilan: dict) -> str:
    teks = []
    if (tampilan["status"] == STATUS_BELUM_BAYAR and not tampilan["qr"] and not tampilan["boleh_ulang"]
            and tampilan.get("qris", True)):
        teks.append(COPY_QR_BELUM_ADA)
    if tampilan["belum_terperiksa"]:
        teks.append(COPY_BELUM_TERPERIKSA)
    return "".join(f'<p class="funnel-catatan-st">{_e(t)}</p>' for t in teks)


def halaman_status(ident, tampilan: dict, token) -> bytes:
    """Status pesanan milik akun sesi.

    `tampilan`: status (salah satu status turunan), nama_anak, qr (bool), aksi (None,
    'periksa', 'buat', atau 'ulang'), boleh_ulang, belum_terperiksa. Opsional `ditolak_lewat` (kedaluwarsa
    setelah bukti ditolak: judul/kalimat status khusus). `token` hanya
    dipakai bila `aksi` ada. Satu aksi satu tombol. Opsional (jalur transfer):
    `blok_transfer` (HTML kartu transfer dari `pesanan_transfer_pages`, tampil sebelum QRIS)
    dan `qris` (False bila gerbang Midtrans tertutup: tanpa catatan QR). Opsional: `purna`
    (`purna.KeadaanPurna`; kartu "Deposit dan laporan", tanpa tombol).
    """
    transfer = tampilan.get("blok_transfer", "")
    pilih_cara = bool(transfer) and tampilan["status"] == STATUS_BELUM_BAYAR
    judul, kalimat = COPY_STATUS_PILIH_CARA if pilih_cara else COPY_STATUS[tampilan["status"]]
    if tampilan["status"] == STATUS_KEDALUWARSA and tampilan.get("ditolak_lewat"):
        judul, kalimat = COPY_STATUS_DITOLAK_LEWAT
    purna = tampilan.get("purna")
    if (not pilih_cara and tampilan["status"] == STATUS_SUDAH_DIBAYAR
            and purna is not None and purna.terbit is not None):
        kalimat = COPY_STATUS_TERBIT
    maskot = (brand.maskot("terima-kasih", 96, kelas="funnel-maskot-st")
              if tampilan["status"] == STATUS_SUDAH_DIBAYAR and not pilih_cara else "")
    # Penawaran ramai di atas (lead magnet, butir QA #9/#10); blok bayar di bawahnya tetap tenang.
    ramai = _murid(ident) and tampilan["status"] == STATUS_BELUM_BAYAR
    lencana_lunas = '<p class="trf-lencana-lunas">Lunas</p>' if tampilan["status"] == STATUS_SUDAH_DIBAYAR else ""
    isi = (
        _kepala_ident(ident, tampilan["nama_anak"])
        + (hero_peta() if ramai else "")
        + _kartu(f"{maskot}{lencana_lunas}<h2>{_e(judul)}</h2><p>{_e(kalimat)}</p>"
                 f'<p class="funnel-catatan-st">{_kalimat_harga(ident)}</p>')
    )
    isi += transfer
    if tampilan["qr"]:
        isi += _kartu(_blok_qr(_rute(ident), pilihan_kedua=bool(transfer)))
    isi += _catatan_status(tampilan)
    if tampilan.get("purna") is not None:  # order lunas + purna terpasang (diputuskan pemanggil)
        isi += kartu_voucher(tampilan["purna"])
    if tampilan["aksi"] is not None:
        isi += _kartu(_form(_rute(ident), tampilan["aksi"], token))
    isi += _catatan_refund(ident)
    return _bungkus_ident(ident, isi, GAYA_CERIA if ramai else "")


def halaman_pembayaran_murid(ident, isi_bayar: str, nama_produk: str = "") -> bytes:
    """Halaman Pembayaran murid (susunan bersama `pembayaran_pages`, keputusan Pemilik 30 Nov 2026).

    `isi_bayar` = HTML tepercaya dari `pembayaran_pages.isi`. Sama dengan halaman bayar Paket Belajar dan Latihan
    Harian: judul "Pembayaran", bilah atas khusus pembayaran, tanpa hero/maskot, tanpa QRIS, dan tanpa catatan refund.
    """
    import harian_langganan_style
    import pembayaran_pages
    import pembayaran_style
    import pesanan_murid_pages
    import pesanan_pembayaran
    badan = f'<div class="lg-isi"><h1 id="{ID_JUDUL}" class="ceria-sr">{_e(pembayaran_pages.COPY_JUDUL)}</h1>{isi_bayar}</div>'
    css = GAYA_CERIA + harian_langganan_style.GAYA_LANGGANAN_HARIAN + pembayaran_style.GAYA_PEMBAYARAN
    topbar = pesanan_murid_pages.topbar_pembayaran(nama_produk or pesanan_pembayaran.COPY_PRODUK, pembayaran_pages.COPY_JUDUL)
    return pesanan_murid_pages.halaman_murid(
        pembayaran_pages.COPY_JUDUL, ID_JUDUL, badan, pesanan_murid_pages.TUJUAN_ORANG_TUA,
        pesanan_murid_pages.LABEL_ORANG_TUA, css + pesanan_murid_pages.GAYA_PESANAN_MURID,
        topbar_kustom=topbar)


def tautan_hasil(rute: Rute = RUTE_GURU):
    return (rute.hasil, rute.label_hasil)


def tautan_kontak(rute: Rute = RUTE_GURU):
    """Tautan lengkapi kontak; None bila permukaan ini tidak punya halaman kontak (murid)."""
    return None if rute.kontak is None else (rute.kontak, rute.label_kontak)
