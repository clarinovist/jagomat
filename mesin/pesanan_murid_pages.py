"""Bingkai halaman pesanan untuk akun anak (murid): shell murid + gaya kartu/tombol akun.

Murni render, tanpa DB. Isi kartu (status, transfer, QR) dirakit oleh `pesanan_pages` yang sama
dengan sisi guru; modul ini hanya membungkusnya dengan topbar/kolom murid dan menyediakan
kartu "Pesan" untuk anak yang belum punya pesanan. Tidak ada kontak orang tua di sini.
"""
from __future__ import annotations

from typing import Optional

import brand
import design_tokens as T
from account_style import GAYA_AKUN
from cek_pages import _a, _e
from murid_shell import PANAH_KEMBALI, aksi_topbar, bungkus_murid, kepala_murid, topbar_murid
from style_stitch import gaya_stitch

KELAS_UTAMA = "pendamping-editorial-st akun-editorial-st akun-sempit-st funnel-halaman-st"
COPY_JUDUL_PESAN = "Pesan Peta Kemampuan"
COPY_TOMBOL_PESAN = "Pesan Peta Kemampuan"
# Tautan kembali topbar murid untuk Paket, Latihan Harian, dan Peta (dimasuki dari Halaman Ayah/Bunda).
# TUJUAN sama dengan `orang_tua_style.RUTE`, LABEL sama dengan `orang_tua_pages.COPY_JUDUL` (dijaga tes).
TUJUAN_ORANG_TUA = "/murid/orang-tua"
LABEL_ORANG_TUA = "Halaman Ayah/Bunda"
# Penekanan nominal bayar Peta: hanya dimuat di shell murid (kelas `pesanan-nominal` tidak ada di halaman guru).
GAYA_PESANAN_MURID = f"""
.pesanan-nominal {{ font-size: {T.UKURAN_BAGIAN_STITCH}; font-weight: 800; color: {T.TEKS_JUDUL}; }}
.trf-rinci {{ display: grid; grid-template-columns: 1fr; gap: {T.SP_2}; margin: {T.SP_3} 0; padding: {T.SP_3};
  border: 1px solid {T.ANAK_BORDER}; border-radius: {T.RADIUS_SEDANG}; background: {T.ANAK_LATAR_KARTU_HALUS}; }}
.trf-rinci > div {{ display: flex; justify-content: space-between; align-items: baseline; gap: {T.SP_3}; flex-wrap: wrap; }}
.trf-rinci dt {{ color: {T.TEKS_VARIAN}; font-size: {T.UKURAN_TEKS_META}; }}
.trf-rinci dd {{ margin: 0; color: {T.TEKS_JUDUL}; text-align: right; }}
.trf-nominal-box {{ margin: {T.SP_3} 0; padding: {T.SP_3}; border: 1.5px dashed {T.AKSEN_TEAL_TUA};
  border-radius: {T.RADIUS_SEDANG}; background: {T.ANAK_AKSEN_LATAR}; }}
.trf-nominal-box p {{ margin: 0; color: {T.TEKS_JUDUL}; }}
.trf-berkas {{ display: flex; flex-direction: column; gap: {T.SP_2}; margin: {T.SP_3} 0; padding: {T.SP_3};
  border: 2px dashed {T.BORDER_KONTROL}; border-radius: {T.RADIUS_SEDANG}; background: {T.ANAK_LATAR_KARTU_HALUS};
  font-weight: 700; color: {T.TEKS_JUDUL}; }}
.trf-berkas input {{ width: 100%; font-size: {T.UKURAN_TEKS_META}; color: {T.TEKS_VARIAN}; }}
.trf-lencana-lunas {{ display: inline-block; margin: 0 0 {T.SP_2}; padding: 2px {T.SP_3}; border-radius: {T.RADIUS_PIL};
  background: {T.LATAR_TERSIMPAN}; border: 1px solid {T.BORDER_TERSIMPAN}; color: {T.TEKS_TERSIMPAN};
  font: 700 {T.UKURAN_TEKS_META}/1.4 {T.FONT_HEADLINE}; }}
.funnel-halaman-st .kartu-st {{ background: {T.LATAR_KARTU}; border: 1px solid {T.ANAK_BORDER};
  border-radius: {T.RADIUS_KARTU_BESAR}; padding: {T.SP_4} {T.SP_5}; margin-bottom: {T.SP_4}; }}
.funnel-halaman-st .lg-isi .kartu-st {{ margin-bottom: 0; }}
.funnel-halaman-st .kartu-st > h2 {{ margin: 0 0 {T.SP_2};
  font: 800 {T.UKURAN_BAGIAN_STITCH}/1.25 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.funnel-halaman-st .kartu-st > p:last-child {{ margin-bottom: 0; }}
"""


def topbar_pembayaran(nama_produk: str, judul: str = "Pembayaran") -> str:
    """Bilah atas khusus halaman Pembayaran: logo Jagomat di kiri, kanan dua baris 'Pembayaran' + nama produk."""
    kanan = (f'<span class="by-topbar-kanan"><b>{_e(judul)}</b>'
             f'<span>{_e(nama_produk)}</span></span>')
    return (
        '<header class="murid-topbar-st by-topbar">'
        f'<span class="murid-brand-st">{brand.mark("topbar")}<span>{_e(T.NAMA_PRODUK)}</span></span>'
        f'{kanan}</header>'
    )


def halaman_murid(judul: str, id_judul: str, isi: str, beranda: str, label_beranda: str,
                  css_tambahan: str = "", topbar_kustom: Optional[str] = None) -> bytes:
    """Halaman pesanan dalam shell murid; `isi` adalah markup tepercaya dari renderer pesanan.

    `css_tambahan` (CSS tepercaya dari modul gaya, bukan masukan pengguna) ditambahkan setelah `GAYA_AKUN`;
    kosong (bawaan) berarti byte halaman sama dengan sebelum parameter ini ada (halaman Peta pesanan).
    `topbar_kustom` mengganti bilah atas hanya bila diberikan (dipakai halaman Pembayaran).
    """
    topbar = topbar_kustom if topbar_kustom is not None else topbar_murid(aksi_topbar(beranda, label_beranda, PANAH_KEMBALI))
    utama = f'<main class="{KELAS_UTAMA}" aria-labelledby="{_a(id_judul)}">{isi}</main>'
    return f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(brand.judul(judul))}</title>
{brand.tag_kepala()}{kepala_murid(gaya_stitch() + GAYA_AKUN + css_tambahan)}</head>
<body class="st">{bungkus_murid(topbar + utama)}</body></html>""".encode()


def harga_tebal(kalimat: str, nominal: str) -> str:
    """Kalimat harga ter-escape dengan `nominal` (sudah diformat, mis. `Rp49.000`) dibungkus `pesanan-nominal`.

    Teks yang tampak tetap sama. Tanpa `nominal`, atau bila tidak ditemukan dalam kalimat, hasilnya kalimat biasa.
    """
    teks, sorot = _e(kalimat), _e(nominal)
    if not sorot or sorot not in teks:
        return teks
    return teks.replace(sorot, f'<strong class="pesanan-nominal">{sorot}</strong>', 1)


def kartu_pesan(rute_pesan: str, token: str, harga: str, nominal: str = "") -> str:
    """Kartu pertama kali memesan: harga dari domain (nominal ditebalkan bila diberikan) + satu tombol POST bertoken."""
    return (
        '<div class="kartu-st">'
        f"<h2>{_e(COPY_JUDUL_PESAN)}</h2><p>{harga_tebal(harga, nominal)}</p>"
        f'<form method="post" action="{_a(rute_pesan)}">'
        f'<input type="hidden" name="token" value="{_a(token)}">'
        '<p class="akun-aksi-sandi">'
        f'<button type="submit" class="tombol-utama-akun">{_e(COPY_TOMBOL_PESAN)}</button></p>'
        "</form></div>"
    )
