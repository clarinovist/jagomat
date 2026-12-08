"""Layar "Ringkasan" (`/murid/paket/ringkasan?kode=`): "Cek dulu sebelum bayar" sesuai mockup "Ringkasan dan potongan".

Render murni dari `KartuPaket` (rincian dihitung server), nama dan kelas sekolah anak, serta token form yang disuntik
pemanggil. Form POST ke `/murid/paket/buat` yang SUDAH ADA (token + kode) tampil bila tidak ada tagihan terbuka untuk
paket ini dan `token` bukan None. `token` None (tirai PIN menahan) = tanpa form; tagihan terbuka = tautan ke halaman
tagihan, bukan form. Nominal tidak pernah dari form. Semua nilai dinamis di-escape.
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
COPY_BARIS_ISI = "Isi paket"
COPY_ISI = "%d pertemuan × %d menit, 2× seminggu, online"
COPY_BARIS_JADWAL = "Jadwal"
COPY_JADWAL_PILIH = "Dipilih setelah pembayaran"
COPY_TAGIHAN_PERTEMUAN = ", %d pertemuan"
COPY_BARIS_POTONGAN = "Potongan Peta Kemampuan"
COPY_BARIS_TOTAL = "Total bayar"
COPY_POTONGAN_TERPASANG = "Potongan terpasang karena Peta Kemampuan %s sudah lunas."
COPY_JADWAL_TEBAL = "Jadwal diatur setelah lunas."
COPY_JADWAL_NANTI = ("Pilih sendiri hari dan jamnya, "
                     "atau admin bantu atur bila jam yang diinginkan penuh.")
COPY_ANAK_CADANGAN = "anak"
COPY_TOMBOL_BAYAR = "Lanjut ke pembayaran"
COPY_TAGIHAN_ADA = "Tagihan %s sudah ada. Lanjutkan pembayarannya di sana."
COPY_TAUTAN_TAGIHAN = "Lanjutkan pembayaran"
COPY_GANTI = "Ganti pilihan kelas"
BILAH_JUDUL = "Ringkasan"
TANDA_KURANG = "−"  # U+2212, sama dengan pembayaran_pages
KELAS_KARTU = "lg-kartu"
KELAS_KARTU_RINCI = "lg-kartu by-kartu"
PENANDA_LEBAR = '<span class="lg-halaman-hp" hidden></span>'  # penanda lebar HP (pembayaran_style), tak tampil
_IKON_CEK = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
             'stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
             '<path d="M5 12.5l4.5 4.5L19 7.5"/></svg>')
_IKON_KALENDER = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                  'stroke-width="2.2" stroke-linecap="round" aria-hidden="true" focusable="false">'
                  '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/></svg>')


def _e(teks: object) -> str:
    return html.escape(str(teks), quote=True)


def _p(teks: str, kelas: str = "") -> str:
    atribut = f' class="{kelas}"' if kelas else ""
    return f"<p{atribut}>{_e(teks)}</p>"


def _kartu(isi: str, kelas: str = KELAS_KARTU) -> str:
    return f'<section class="{kelas}">{isi}</section>'


def _ada_potongan(kartu: k.KartuPaket) -> bool:
    return kartu.rincian.potongan_deposit > 0


def _dl(label: str, nilai: str) -> str:
    return f"<dt>{_e(label)}</dt><dd>{_e(nilai)}</dd>"


def _kartu_rincian(kartu: k.KartuPaket, kelas_sekolah: str) -> str:
    """Kartu Kelas, Isi paket, dan Jadwal; kelas sekolah anak ikut di baris Kelas bila ada."""
    paket = kartu.paket
    kelas = " · ".join(bagian for bagian in (paket.nama, kelas_sekolah) if bagian)
    isi = (_dl(COPY_BARIS_KELAS, kelas)
           + _dl(COPY_BARIS_ISI, COPY_ISI % (paket.pertemuan, paket.menit))
           + _dl(COPY_BARIS_JADWAL, COPY_JADWAL_PILIH))
    return _kartu(f'<dl class="by-rinci">{isi}</dl>', KELAS_KARTU_RINCI)


def _baris_tagihan(label: str, angka: str, kelas: str = "") -> str:
    atribut = f' class="{kelas}"' if kelas else ""
    return f'<li{atribut}><span>{_e(label)}</span><span class="by-angka">{_e(angka)}</span></li>'


def _kartu_tagihan(kartu: k.KartuPaket) -> str:
    """Harga paket, potongan Peta (hanya bila > 0), dan total bayar; nominal dari rincian server."""
    paket, rincian = kartu.paket, kartu.rincian
    label_paket = kelas_bilah.label_produk(paket.kode) + COPY_TAGIHAN_PERTEMUAN % paket.pertemuan
    potongan = ([_baris_tagihan(COPY_BARIS_POTONGAN, TANDA_KURANG + rupiah(rincian.potongan_deposit), "by-kurang")]
                if _ada_potongan(kartu) else [])
    baris = [_baris_tagihan(label_paket, rupiah(rincian.harga_dasar)), *potongan,
             _baris_tagihan(COPY_BARIS_TOTAL, rupiah(rincian.nominal), "by-total")]
    isi = "".join(baris)
    return _kartu(f'<ul class="by-tagihan">{isi}</ul>', KELAS_KARTU_RINCI)


def _info(nada: str, ikon: str, isi_aman: str) -> str:
    return f'<div class="by-info by-info-{nada}">{ikon}<span>{isi_aman}</span></div>'


def _catatan(kartu: k.KartuPaket, nama_anak: str) -> str:
    """Potongan terpasang (hanya bila ada) lalu catatan jadwal setelah lunas (selalu)."""
    potongan = (_info("hijau", _IKON_CEK, _e(COPY_POTONGAN_TERPASANG % (nama_anak or COPY_ANAK_CADANGAN)))
                if _ada_potongan(kartu) else "")
    jadwal = _info("teal", _IKON_KALENDER, f"<b>{_e(COPY_JADWAL_TEBAL)}</b> {_e(COPY_JADWAL_NANTI)}")
    return potongan + jadwal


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


def _dorong(kartu: k.KartuPaket, token: Optional[str], tautan_pilih: str) -> str:
    """Aksi utama (tagihan, form, atau kosong) lalu tautan ganti pilihan kelas sebagai tombol garis."""
    ganti = f'<a class="lg-tombol-garis" href="{_e(tautan_pilih)}">{_e(COPY_GANTI)}</a>'
    return f'<div class="lg-dorong">{_aksi(kartu, token)}{ganti}</div>'


def halaman_ringkasan(nama_anak: str, kartu: k.KartuPaket, *, token: Optional[str], tautan_pilih: str,
                      kabar: str = "", kelas_sekolah: str = "") -> bytes:
    """Halaman ringkasan satu paket: penanda langkah 1, judul, kartu rincian dan tagihan, catatan, lalu aksi."""
    pesan = _kartu(_p(kabar)) if kabar else ""
    judul = f'<h2 class="lg-ringkas-judul">{_e(COPY_CEK)}</h2>'
    isi = (PENANDA_LEBAR + pesan + langkah.penanda_langkah(langkah.RINGKASAN) + judul
           + _kartu_rincian(kartu, kelas_sekolah) + _kartu_tagihan(kartu) + _catatan(kartu, nama_anak)
           + _dorong(kartu, token, tautan_pilih))
    bilah = (BILAH_JUDUL, kelas_bilah.label_produk(kartu.paket.kode, nama_anak))
    return halaman.bungkus_alur(isi, topbar=bilah)
