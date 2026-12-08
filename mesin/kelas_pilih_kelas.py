"""Layar "Pilih kelas" (`/murid/paket/pilih`): Private atau Mini Class dengan harga normal, sebelum ringkasan.

Render murni: angka dari `KartuPaket` (harga normal katalog/harga aktif), tanpa DB atau HTTP. Satu form GET native ke
`/murid/paket/ringkasan` dengan radio `kode` (wajib) dan satu tombol; tanpa JS dan tanpa token. Kartu hemat Peta hanya
tampil bila `hemat` (Peta anak belum lunas) dan tidak menghalangi pilihan. Semua nilai dinamis di-escape.
"""
from __future__ import annotations

import html
from typing import Sequence

import kelas_bilah
import kelas_pages as halaman
import paket_belajar_katalog as k
from pesanan_transfer_pages import rupiah

COPY_JUDUL = "Pilih kelas untuk %s"
COPY_JUDUL_TANPA_NAMA = "Pilih kelas"
COPY_PENGANTAR = "Harga normal. Potongan Peta Kemampuan hanya berlaku bila Peta anak sudah lunas."
COPY_TOMBOL = "Lanjut"
COPY_HEMAT = ("Mau hemat %s? Beli Peta Kemampuan dulu. Guru langsung tahu harus mulai dari mana, "
              "dan %s jadi potongan saat daftar kelas.")
COPY_LIHAT_PETA = "Lihat Peta Kemampuan →"
COPY_PRIVAT = "1 guru untuk %s saja, jadwal dipilih sendiri"
COPY_MINI = "Kelas kecil, maksimal %d anak, jadwal kelompok"
COPY_ANAK_CADANGAN = "anak"
BILAH_JUDUL = "Daftar kelas"


def _e(teks: object) -> str:
    return html.escape(str(teks), quote=True)


def _p(teks: str, kelas: str = "") -> str:
    atribut = f' class="{kelas}"' if kelas else ""
    return f"<p{atribut}>{_e(teks)}</p>"


def _kartu(isi: str) -> str:
    return f'<section class="lg-kartu">{isi}</section>'


def _keterangan(paket: k.PaketBelajar, nama_anak: str) -> str:
    """Satu baris ringkas per paket: jumlah pertemuan, durasi, lalu sifat kelasnya (Private atau Mini)."""
    if paket.kode == k.KODE_MINI:
        sifat = COPY_MINI % int(paket.kuota or 0)
    else:
        sifat = COPY_PRIVAT % (nama_anak or COPY_ANAK_CADANGAN)
    return f"{paket.pertemuan} pertemuan × {paket.menit} menit · {sifat}"


def _pilihan(kartu: k.KartuPaket, nama_anak: str) -> str:
    """Satu pilihan kelas: seluruh kartu bisa diklik (label), radio `kode` wajib; tanda centang besar saat dipilih."""
    paket = kartu.paket
    return ('<label class="lg-paket lg-pilihan lg-pilih-kartu">'
            f'<input type="radio" name="kode" value="{_e(paket.kode)}" required>'
            '<span class="lg-centang" aria-hidden="true"></span>'
            f'<span class="lg-paket-nama"><strong>{_e(paket.nama)}</strong>'
            f'<span class="lg-ket">{_e(_keterangan(paket, nama_anak))}</span></span>'
            f'<span class="lg-harga">{_e(rupiah(paket.harga))}</span></label>')


def _kartu_hemat(tautan_peta: str) -> str:
    """Tawaran hemat Peta: satu kalimat dan satu tautan; tidak menghalangi memilih kelas."""
    kalimat = COPY_HEMAT % (rupiah(k.RUPIAH_DEPOSIT), rupiah(k.RUPIAH_DEPOSIT))
    return _kartu(_p(kalimat, "lg-kecil") + f'<p><a href="{_e(tautan_peta)}">{_e(COPY_LIHAT_PETA)}</a></p>')


def _judul(nama_anak: str) -> str:
    return COPY_JUDUL % nama_anak if nama_anak else COPY_JUDUL_TANPA_NAMA


def halaman_pilih(nama_anak: str, kartu: Sequence[k.KartuPaket], *, hemat: bool, tautan_peta: str,
                  kabar: str = "") -> bytes:
    """Halaman pilih kelas. `kabar` (mis. tirai terkunci) tampil di atas; `hemat` menambah kartu Peta di bawah."""
    pilihan = "".join(_pilihan(x, nama_anak) for x in kartu)
    form = (f'<form method="get" action="{halaman.RUTE_RINGKASAN}">{pilihan}'
            f'<button type="submit" class="ceria-tombol">{_e(COPY_TOMBOL)}</button></form>')
    judul = f'<div class="lg-pilih-judul"><h2>{_e(_judul(nama_anak))}</h2>{_p(COPY_PENGANTAR)}</div>'
    pesan = _kartu(_p(kabar)) if kabar else ""
    tawaran = _kartu_hemat(tautan_peta) if hemat else ""
    return halaman.bungkus_alur(pesan + judul + form + tawaran, topbar=(BILAH_JUDUL, kelas_bilah.untuk_nama(nama_anak)))
