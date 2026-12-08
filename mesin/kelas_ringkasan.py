"""Layar "Ringkasan" (`/murid/paket/ringkasan?kode=`): rincian sebelum bayar; baris potongan Peta hanya bila ada potongan.

Render murni dari `KartuPaket` (rincian dihitung server) dan token form yang disuntik pemanggil. Form POST ke
`/murid/paket/buat` yang SUDAH ADA (token + kode) tampil bila tidak ada tagihan terbuka untuk paket ini dan `token`
bukan None. `token` None (tirai PIN menahan) = tanpa form; tagihan terbuka = tautan ke halaman tagihan, bukan form.
Nominal tidak pernah dari form. Semua nilai dinamis di-escape.
"""
from __future__ import annotations

import html
from typing import Optional

import kelas_bilah
import kelas_langkah as langkah
import kelas_pages as halaman
import paket_belajar_katalog as k
from pesanan_transfer_pages import rupiah

COPY_CEK = "Cek dulu sebelum bayar"
COPY_BARIS_KELAS = "Kelas"
COPY_BARIS_ISI = "Isi"
COPY_BARIS_HARGA = "Harga paket"
COPY_BARIS_POTONGAN = "Potongan Peta Kemampuan"
COPY_BARIS_TOTAL = "Total bayar"
COPY_POTONGAN_TERPASANG = "Potongan terpasang karena Peta Kemampuan %s sudah lunas."
COPY_ANAK_CADANGAN = "anak"
COPY_JADWAL_NANTI = ("Jadwal diatur setelah lunas. Pilih sendiri hari dan jamnya, "
                     "atau admin bantu atur bila jam yang diinginkan penuh.")
COPY_TOMBOL_BAYAR = "Lanjut ke pembayaran"
COPY_TAGIHAN_ADA = "Tagihan %s sudah ada. Lanjutkan pembayarannya di sana."
COPY_TAUTAN_TAGIHAN = "Lanjutkan pembayaran"
COPY_GANTI = "Ganti pilihan kelas"
BILAH_JUDUL = "Ringkasan"


def _e(teks: object) -> str:
    return html.escape(str(teks), quote=True)


def _p(teks: str, kelas: str = "") -> str:
    atribut = f' class="{kelas}"' if kelas else ""
    return f"<p{atribut}>{_e(teks)}</p>"


def _kartu(isi: str) -> str:
    return f'<section class="lg-kartu">{isi}</section>'


def _baris(label: str, nilai: str) -> str:
    return f'<div class="lg-baris"><span>{_e(label)}</span> <strong>{_e(nilai)}</strong></div>'


def _rincian(kartu: k.KartuPaket) -> str:
    """Baris kelas, isi, harga, potongan (hanya bila > 0), dan total bayar; nominal dari rincian server."""
    paket, rincian = kartu.paket, kartu.rincian
    baris = [_baris(COPY_BARIS_KELAS, paket.nama),
             _baris(COPY_BARIS_ISI, f"{paket.pertemuan} pertemuan × {paket.menit} menit"),
             _baris(COPY_BARIS_HARGA, rupiah(rincian.harga_dasar))]
    if rincian.potongan_deposit > 0:
        baris.append(_baris(COPY_BARIS_POTONGAN, "-" + rupiah(rincian.potongan_deposit)))
    baris.append(_baris(COPY_BARIS_TOTAL, rupiah(rincian.nominal)))
    return "".join(baris)


def _catatan(kartu: k.KartuPaket, nama_anak: str) -> str:
    """Potongan terpasang (hanya bila ada) dan catatan jadwal setelah lunas."""
    potongan = ""
    if kartu.rincian.potongan_deposit > 0:
        potongan = _p(COPY_POTONGAN_TERPASANG % (nama_anak or COPY_ANAK_CADANGAN), "lg-kecil")
    return potongan + _p(COPY_JADWAL_NANTI, "lg-kecil")


def _aksi(kartu: k.KartuPaket, token: Optional[str]) -> str:
    """Tautan ke tagihan bila sudah ada; form buat bila boleh; kosong bila tirai menahan (token None)."""
    paket = kartu.paket
    if kartu.ada_tagihan_terbuka:
        tautan = f'<a href="{halaman.RUTE_TAGIHAN}?kode={_e(paket.kode)}">{_e(COPY_TAUTAN_TAGIHAN)}</a>'
        return _kartu(_p(COPY_TAGIHAN_ADA % paket.nama, "lg-kecil") + f"<p>{tautan}</p>")
    if token is None:
        return ""
    return (f'<form method="post" action="{halaman.RUTE_BUAT}">'
            f'<input type="hidden" name="token" value="{_e(token)}">'
            f'<input type="hidden" name="kode" value="{_e(paket.kode)}">'
            f'<button type="submit" class="ceria-tombol">{_e(COPY_TOMBOL_BAYAR)}</button></form>')


def _judul(kartu: k.KartuPaket, nama_anak: str) -> str:
    return f"Kelas {kartu.paket.nama}" + (f" · {nama_anak}" if nama_anak else "")


def halaman_ringkasan(nama_anak: str, kartu: k.KartuPaket, *, token: Optional[str], tautan_pilih: str,
                      kabar: str = "") -> bytes:
    """Halaman ringkasan satu paket: penanda langkah 1, rincian, catatan, aksi, dan tautan ganti pilihan."""
    pesan = _kartu(_p(kabar)) if kabar else ""
    ringkasan = _kartu(f"<h2>{_e(COPY_CEK)}</h2><h3>{_e(_judul(kartu, nama_anak))}</h3>"
                       f"{_rincian(kartu)}{_catatan(kartu, nama_anak)}")
    ganti = f'<p class="lg-kembali"><a href="{_e(tautan_pilih)}">{_e(COPY_GANTI)}</a></p>'
    bilah = (BILAH_JUDUL, kelas_bilah.label_produk(kartu.paket.kode, nama_anak))
    return halaman.bungkus_alur(pesan + langkah.penanda_langkah(langkah.RINGKASAN) + ringkasan
                                + _aksi(kartu, token) + ganti, topbar=bilah)
