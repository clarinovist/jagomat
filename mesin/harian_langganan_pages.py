"""Render halaman langganan Latihan Harian untuk murid (orang tua memakai akun anak) dan blok halaman orang tua.

Murni render: tanpa DB, tanpa token buatan sendiri (pemanggil menyuntik `token_untuk(aksi)`), tanpa JS baru.
Aturan isi:

- Nominal hanya dari tagihan ledger (harga paket + kode unik) dan disorot harus persis; harga paket dari
  konstanta domain, bukan dari form. Rekening hanya tampil bersama tagihan.
- Hemat tahunan dan setara per bulan dihitung dari `PAKET` saat render (tanpa angka tulis tangan).
- Alasan penolakan admin tampil ter-escape. Nomor WhatsApp, nama berkas, dan id order tidak pernah dirender.
- Satu aksi satu tombol: status menentukan hanya satu form (pilih paket, atau unggah bukti).
- Satu maskot per layar, dan status tidak pernah hanya warna (selalu ada lencana atau teks).
"""
from __future__ import annotations

import html
from dataclasses import replace
from typing import TYPE_CHECKING, Callable, Optional

import playful_components as C
from format_tanggal import tanggal_pendek
import akses_harian
import harian_langganan_dasar as h
import harian_langganan_ringkas as ringkas
import harian_langganan_style
import kelas_pages
import orang_tua_pintu as pintu
import ortu_ikon
import pembayaran_pages as byr
import pesanan_murid_pages
from harian_pages import teks_harga_ortu
from pesanan_transfer_pages import (COPY_BERKAS_BESAR, COPY_BERKAS_KOSONG, COPY_BERKAS_TAK_TERBACA,
                                    COPY_TIPE_TIDAK_DIDUKUNG, rupiah)
from pembayaran_style import GAYA_PEMBAYARAN
from playful_style import GAYA_CERIA

if TYPE_CHECKING:  # hanya untuk anotasi: modul render tidak menarik DB
    from pembayaran_identitas import Identitas

RUTE = "/murid/langganan"
RUTE_BUAT = RUTE + "/buat"
RUTE_BUKTI = RUTE + "/bukti"
AKSI_BUAT = "harian_buat:"
AKSI_BUKTI = "harian_bukti"
ID_JUDUL = "judul-langganan"
COPY_JUDUL = "Langganan Latihan Harian"
COPY_JUDUL_STATUS = "Status langganan"
_PEMBULATAN_SETARA = 1000  # "sekitar": setara per bulan dibulatkan ke ribuan terdekat
HARI_BUKA_PERPANJANG = 7  # langganan aktif dengan sisa <= nilai ini: pilihan perpanjang langsung terbuka

COPY_AKTIF = "Latihan Harian tanpa batas aktif sampai %s."
COPY_AKTIF_JUDUL = "Tanpa batas sampai %s"
COPY_AKTIF_ISI = "Anak bisa mulai sesi Latihan Harian kapan saja."
COPY_LES = "Anak ini murid les, jadi Latihan Harian tanpa batas tanpa perlu berlangganan."
COPY_LES_JUDUL = "Tanpa batas lewat les"
COPY_PAKET = "Paket kelas anak ini sedang aktif, jadi Latihan Harian tanpa batas tanpa perlu berlangganan."
COPY_PAKET_JUDUL = "Tanpa batas lewat paket kelas"
COPY_GRATIS = "Belum berlangganan. Anak tetap bisa 1 sesi Latihan Harian gratis setiap hari."
COPY_GRATIS_JUDUL = "Latihan Harian"
COPY_GRATIS_ISI = "Anak tetap bisa 1 sesi Latihan Harian gratis setiap hari."
COPY_LABEL_KARTU = "Langganan Latihan Harian"
COPY_TOMBOL_LIHAT_PAKET = "Dapatkan latihan tanpa batas"
COPY_TOMBOL_TANPA_BATAS = "Latihan tanpa batas"  # tombol di kartu Latihan Harian orang tua (mockup V2, 17 Des 2026)
RUTE_PEMBAYARAN = "/pembayaran?produk=langganan"
COPY_TOMBOL_PERPANJANG = "Perpanjang"
COPY_TOMBOL_LANJUT_BAYAR = "Lanjutkan pembayaran"
COPY_TOMBOL_LIHAT_STATUS = "Lihat status"
COPY_PENGANTAR = "Pilih paket, lalu transfer ke rekening kami dan unggah bukti transfernya. Tim akan memeriksa bukti Anda."
COPY_PENGANTAR_PERPANJANG = "Perpanjangan menyambung dari tanggal berakhir, jadi hari yang tersisa tidak hilang."
COPY_LIPAT_PERPANJANG = "Perpanjang lebih awal"
COPY_JUDUL_PILIH = "Pilih paket"
COPY_SAPA_PILIH = "Pilih yang cocok ya, Ayah/Bunda!"
COPY_SAPA_AKTIF_AWAL = "Yeay! Langganan "
COPY_SAPA_AKTIF_TEBAL = "aktif"
COPY_BELUM_DIBUKA = "Pembayaran langganan belum dibuka. Coba lagi nanti."
COPY_JUDUL_TAGIHAN = "Bayar lewat transfer"
COPY_MENUNGGU_JUDUL = "Bukti sudah kami terima"
COPY_MENUNGGU_ISI = "Tim akan memeriksanya; langganan aktif setelah bukti disetujui."
COPY_LENCANA_MENUNGGU = "Menunggu pemeriksaan"
COPY_LENCANA_BELUM_BAYAR = "Menunggu pembayaran"
COPY_JUDUL_BELUM_BAYAR = "Tagihan sedang berjalan"
COPY_LENCANA_DITOLAK = "Bukti perlu diperbaiki"
COPY_DITOLAK_JUDUL = "Bukti terakhir belum sesuai"
COPY_ALASAN_TIM = "Alasan dari tim:"
COPY_LENCANA_LES = "Dari les"
COPY_LENCANA_PAKET = "Dari paket kelas"
COPY_LENCANA_AKTIF = "Aktif"
COPY_LENCANA_SEGERA = "Berakhir %d hari lagi"
COPY_LENCANA_TAGIHAN_BELUM = "Belum dibayar"
COPY_LENCANA_TAGIHAN_DITOLAK = "Bukti belum sesuai"
COPY_TAGIHAN_BELUM = "Tagihan Latihan Harian %s belum dibayar."
COPY_TAGIHAN_DITOLAK = "Tagihan Latihan Harian %s belum dibayar: bukti ditolak."
COPY_JUDUL_SEGERA = "Perpanjang supaya latihan tidak terputus"
COPY_BATAS_BUKTI = "Batas bukti untuk tagihan ini sudah tercapai. Hubungi tim bila masih perlu bantuan."
COPY_TOMBOL_UNGGAH = "Unggah bukti"
COPY_TOMBOL_UNGGAH_ULANG = "Unggah ulang bukti"
# Halaman Pembayaran (susunan bersama `pembayaran_pages`)
COPY_PRODUK = "Latihan Harian tanpa batas"
COPY_PRODUK_BILAH = "Latihan Harian"
COPY_KET_PAKET = "Paket %s"
COPY_KET_BULANAN = "Berhenti kapan saja"
COPY_KET_TAHUNAN = "Bayar sekali untuk 12 bulan"
COPY_KET_PERPANJANG = "Perpanjangan · %s"
COPY_RINCI_PERIODE = "Periode"
COPY_RINCI_ISI = "Isi"
COPY_RINCI_ISI_NILAI = "Tingkat 1–6, Tantangan OSN, lencana"
COPY_RINCI_AKTIF_SAMPAI = "Aktif sekarang sampai"
COPY_RINCI_SETELAH = "Setelah diperpanjang"
COPY_RINCI_AKTIF = "Aktif"
COPY_RINCI_AKTIF_NILAI = "%d bulan sejak disetujui"
COPY_INFO_HEMAT = "Hemat %s dibanding %d × %s."
COPY_LALU = ("Setelah lunas: langsung aktif", "Latihan Harian tanpa batas terbuka di akun anak begitu bukti disetujui.")
COPY_LALU_PERPANJANG = ("Setelah lunas: langsung lanjut", "Latihan Harian %s tidak terputus.")
COPY_LALU_TAUTAN_BULANAN = "Perpanjang 1 bulan · %s"
COPY_LALU_TAUTAN_TAHUNAN = "Ganti ke tahunan · %s"
COPY_TAHAP_AKHIR = "Langganan aktif"
COPY_KEMBALI_ORTU = "Kembali ke halaman Ayah/Bunda"
COPY_GAGAL_BUAT = "Tagihan belum bisa dibuat. Selesaikan tagihan yang sedang berjalan, atau coba lagi nanti."
COPY_KODE_HABIS = "Tagihan belum bisa dibuat sekarang. Coba lagi nanti atau hubungi tim."
COPY_TIDAK_TERIMA = "Tidak ada tagihan yang sedang menerima bukti. Buat tagihan dulu, atau waktu pembayaran sudah habis."
COPY_BELUM_SIAP = "Belum bisa diproses sekarang. Coba lagi nanti."
COPY_ISIAN_TIDAK_SAH = "Isian tidak sah. Muat ulang halaman, lalu coba lagi."
COPY_BERKAS = {"kosong": COPY_BERKAS_KOSONG, "besar": COPY_BERKAS_BESAR, "tipe": COPY_TIPE_TIDAK_DIDUKUNG,
               "terbaca": COPY_BERKAS_TAK_TERBACA}

# Refund langganan (5 Des 2026): akses berhenti; sengaja tanpa keterangan admin dan tanpa nominal, untuk anak dan orang tua.
COPY_DIHENTIKAN = "Langganan Latihan Harian dihentikan."

# sumber akses tanpa batas selain langganan -> (lencana, judul kartu, kalimat status)
_COPY_BUKAN_LANGGANAN = {
    akses_harian.SUMBER_LES: (COPY_LENCANA_LES, COPY_LES_JUDUL, COPY_LES),
    akses_harian.SUMBER_PAKET: (COPY_LENCANA_PAKET, COPY_PAKET_JUDUL, COPY_PAKET),
}

TokenUntuk = Callable[[str], str]


def _e(teks: object) -> str:
    return html.escape(str(teks), quote=True)


def _p(teks: str) -> str:
    return f"<p>{_e(teks)}</p>"


def _kartu(isi: str) -> str:
    return f'<section class="lg-kartu">{isi}</section>'


def _tombol(teks: str) -> str:
    return f'<button type="submit" class="ceria-tombol">{_e(teks)}</button>'


def tanggal_berakhir(berakhir: str) -> str:
    return tanggal_pendek(h.tanggal_wib(berakhir))


def kalimat_status(r: ringkas.Ringkasan) -> str:
    """Satu kalimat status akses (dipakai halaman langganan dan kartu halaman orang tua). Tanpa alasan atau nominal refund."""
    if r.langganan_aktif and r.berakhir:
        return COPY_AKTIF % tanggal_berakhir(r.berakhir)
    if r.dihentikan:
        return COPY_DIHENTIKAN
    return _COPY_BUKAN_LANGGANAN.get(r.sumber, (None, None, COPY_GRATIS))[2]


# --- hemat dan setara per bulan: dihitung dari PAKET, bukan tulis tangan ----------------------

def hitung_hemat(paket: h.Paket) -> Optional[tuple]:
    """(setara per bulan terbulat, hemat) paket multi-bulan terhadap harga bulanan, atau None bila tak berhemat."""
    bulanan = h.paket_berlaku().get(h.PAKET_BULANAN)
    if bulanan is None or paket.bulan <= 1 or paket.kode == bulanan.kode:
        return None
    hemat = bulanan.rupiah // bulanan.bulan * paket.bulan - paket.rupiah
    if hemat <= 0:
        return None
    setara = round(paket.rupiah / paket.bulan / _PEMBULATAN_SETARA) * _PEMBULATAN_SETARA
    return setara, hemat


# --- keadaan status di halaman langganan ------------------------------------------------------

def _tanpa_batas_lain(r: Optional[ringkas.Ringkasan]) -> bool:
    """Tanpa batas bukan dari langganan (murid les atau paket kelas lunas): tanpa ajakan, tagihan, atau tombol bayar."""
    return r is not None and r.sumber in _COPY_BUKAN_LANGGANAN


def _kartu_tanpa_batas_lain(r: ringkas.Ringkasan, **id_) -> str:
    lencana, judul, isi = _COPY_BUKAN_LANGGANAN[r.sumber]
    return C.kartu_status("hijau", lencana, judul, _p(isi), level=2, **id_)


def _kartu_status_biasa(r: ringkas.Ringkasan) -> str:
    if _tanpa_batas_lain(r):
        return _kartu_tanpa_batas_lain(r)
    return _kartu(f"<h2>{_e(COPY_JUDUL_STATUS)}</h2>{_p(kalimat_status(r))}")


def _hero_aktif(r: ringkas.Ringkasan) -> str:
    sapa = C.maskot_bicara("merayakan", COPY_SAPA_AKTIF_AWAL, COPY_SAPA_AKTIF_TEBAL, "!")
    judul = f'<h2 class="ceria-sr">{_e(COPY_JUDUL_STATUS)}</h2>'
    return C.hero(judul + sapa + _p(kalimat_status(r)), konfeti=True)


def _status_dan_maskot(r: ringkas.Ringkasan) -> tuple:
    """(markup status, apakah sudah memuat maskot); hanya dipakai saat tidak ada tagihan terbuka."""
    if r.langganan_aktif:
        return _hero_aktif(r), True
    return _kartu_status_biasa(r), False


# --- pilih paket ------------------------------------------------------------------------------

def _teks_tombol_paket(paket: h.Paket, perpanjang: bool) -> str:
    return "%s %s %s" % ("Perpanjang" if perpanjang else "Pilih", paket.nama, rupiah(paket.rupiah))


def _form_paket(paket: h.Paket, token_untuk: TokenUntuk, perpanjang: bool) -> str:
    return (f'<form method="post" action="{RUTE_BUAT}">'
            f'<input type="hidden" name="token" value="{_e(token_untuk(AKSI_BUAT + paket.kode))}">'
            f'<input type="hidden" name="paket" value="{_e(paket.kode)}">'
            f'{_tombol(_teks_tombol_paket(paket, perpanjang))}</form>')


def _keterangan_paket(paket: h.Paket) -> str:
    isi = f'<p class="lg-ket">Berlaku {paket.bulan} bulan</p>'
    hemat = hitung_hemat(paket)
    if hemat is not None:
        isi += (f'<p class="lg-ket">Setara sekitar {_e(rupiah(hemat[0]))}/bulan</p>'
                f'<p class="lg-hemat">Hemat {_e(rupiah(hemat[1]))}</p>')
    return isi


def _kartu_paket(paket: h.Paket, token_untuk: TokenUntuk, perpanjang: bool) -> str:
    hemat = hitung_hemat(paket) is not None
    stiker = C.stiker("Paling hemat", "kanan") if hemat else ""
    kelas = "lg-paket lg-paket-hemat" if hemat else "lg-paket"
    return (f'<section class="{kelas}" id="paket-{_e(paket.kode)}">{stiker}<div class="lg-paket-kepala"><div class="lg-paket-nama">'
            f'<h3>{_e(paket.nama)}</h3>{_keterangan_paket(paket)}</div>'
            f'<p class="lg-harga">{_e(rupiah(paket.rupiah))}</p></div>'
            f'{_form_paket(paket, token_untuk, perpanjang)}</section>')


def _kartu_pilih(r: ringkas.Ringkasan, token_untuk: TokenUntuk, dengan_maskot: bool) -> str:
    pengantar = COPY_PENGANTAR + (" " + COPY_PENGANTAR_PERPANJANG if r.langganan_aktif else "")
    sapa = C.maskot_bicara("menunjuk", COPY_SAPA_PILIH) if dengan_maskot else ""
    kartu = "".join(_kartu_paket(p, token_untuk, r.langganan_aktif) for p in h.paket_berlaku().values())
    return (f'{sapa}<div class="lg-pilih-judul"><h2>{_e(COPY_JUDUL_PILIH)}</h2>{_p(pengantar)}</div>{kartu}')


# --- tagihan (susunan bersama `pembayaran_pages`, mockup Pembayaran 30 Nov 2026) -------------------------

class _TanpaIdentitas:
    nama = kelas = kode_murid = ""


_IDENTITAS_KOSONG = _TanpaIdentitas()
_TAHAP_HARIAN = {h.STATUS_BELUM_BAYAR: byr.TAHAP_BAYAR, h.STATUS_MENUNGGU: byr.TAHAP_PERIKSA,
                 h.STATUS_DITOLAK: byr.TAHAP_TOLAK}


def _periode(paket: h.Paket) -> str:
    return "%d bulan" % paket.bulan


def _info_tagihan(r: ringkas.Ringkasan, paket: h.Paket) -> tuple:
    hemat = hitung_hemat(paket)
    if hemat is not None:
        return "hijau", COPY_INFO_HEMAT % (rupiah(hemat[1]), paket.bulan, rupiah(h.paket_berlaku()[h.PAKET_BULANAN].rupiah))
    if r.langganan_aktif:
        return "teal", COPY_PENGANTAR_PERPANJANG
    return "", ""


def _keterangan(r: ringkas.Ringkasan, paket: h.Paket) -> str:
    """Keterangan produk (mockup Pembayaran): bulanan/tahunan; perpanjangan diawali 'Perpanjangan · '."""
    dasar = {h.PAKET_BULANAN: COPY_KET_BULANAN, h.PAKET_TAHUNAN: COPY_KET_TAHUNAN}.get(paket.kode,
                                                                                    COPY_KET_PAKET % paket.nama)
    if not r.langganan_aktif:
        return dasar
    return COPY_KET_PERPANJANG % (dasar[:1].lower() + dasar[1:])


def _rincian_tagihan(r: ringkas.Ringkasan, paket: h.Paket, berakhir_baru: Optional[str] = None) -> tuple:
    """Periode dan isi; perpanjangan: tanggal berakhir sekarang + setelah diperpanjang (`berakhir_baru`, rumus yang sama
    dengan saat disetujui); langganan baru: lama aktif dihitung sejak disetujui (tanggalnya belum pasti)."""
    rincian = ((COPY_RINCI_PERIODE, _periode(paket)), (COPY_RINCI_ISI, COPY_RINCI_ISI_NILAI))
    if r.langganan_aktif and r.berakhir:
        rincian += ((COPY_RINCI_AKTIF_SAMPAI, tanggal_berakhir(r.berakhir)),)
        if berakhir_baru:
            rincian += ((COPY_RINCI_SETELAH, tanggal_berakhir(berakhir_baru)),)
    elif not r.langganan_aktif:
        rincian += ((COPY_RINCI_AKTIF, COPY_RINCI_AKTIF_NILAI % paket.bulan),)
    return rincian


def _rekening_baris(rekening) -> tuple:
    if rekening is None:
        return ()
    return (("Bank", rekening.nama_bank), ("Nomor", rekening.nomor_label), ("Atas nama", rekening.atas_nama))


def _tautan_setelah_lunas(r: ringkas.Ringkasan, paket_dibayar) -> tuple[tuple[str, str], ...]:
    """Tautan paket lain di blok setelah lunas (maintenance butir 6, opsi 2).

    Hanya untuk perpanjangan: langganan harus masih aktif. Paket yang sedang
    dibayar tidak ditawarkan lagi; harga selalu diambil dari paket berlaku.
    """
    if not r.langganan_aktif:
        return ()
    hasil = []
    for kode, paket in h.paket_berlaku().items():
        if kode == paket_dibayar.kode:
            continue
        if kode == h.PAKET_BULANAN:
            teks = COPY_LALU_TAUTAN_BULANAN % rupiah(paket.rupiah)
        elif kode == h.PAKET_TAHUNAN:
            teks = COPY_LALU_TAUTAN_TAHUNAN % rupiah(paket.rupiah)
        else:
            continue
        hasil.append((teks, RUTE + "#paket-" + paket.kode))
    return tuple(hasil)


def _setelah_lunas(r: ringkas.Ringkasan, nama_anak: str) -> tuple:
    if not r.langganan_aktif:
        return COPY_LALU
    judul, kalimat = COPY_LALU_PERPANJANG
    return judul, kalimat % (nama_anak or "anak")


def pembayaran(r: ringkas.Ringkasan, tampil, rekening, token_untuk: TokenUntuk,
               identitas: Optional["Identitas"] = None, berakhir_baru: Optional[str] = None) -> byr.Pembayaran:
    """Isi halaman Pembayaran untuk tagihan langganan terbuka (`harian_langganan_store.Tampilan`)."""
    paket = tampil.paket
    ditolak = tampil.status == h.STATUS_DITOLAK
    unggah = None
    if rekening is not None and tampil.boleh_unggah:
        unggah = byr.FormAksi(RUTE_BUKTI, token_untuk(AKSI_BUKTI),
                              COPY_TOMBOL_UNGGAH_ULANG if ditolak else COPY_TOMBOL_UNGGAH)
    batas_unggah = rekening is not None and unggah is None and tampil.jumlah_bukti >= h.MAKS_BUKTI
    ident = identitas if identitas is not None else _IDENTITAS_KOSONG
    return byr.Pembayaran(
        produk=COPY_PRODUK, keterangan=_keterangan(r, paket), tahap=_TAHAP_HARIAN.get(tampil.status, byr.TAHAP_BAYAR),
        untuk=ident.nama, kelas=ident.kelas, kode_murid=ident.kode_murid, ikon="lh",
        rincian=_rincian_tagihan(r, paket, berakhir_baru),
        baris=(("Latihan Harian, " + _periode(paket), paket.rupiah),), info=_info_tagihan(r, paket),
        nominal=tampil.nominal, rekening=_rekening_baris(rekening), batas=tampil.kedaluwarsa,
        alasan_tolak=tampil.alasan_tolak or "", form_unggah=unggah, batas_unggah=batas_unggah,
        setelah_lunas=_setelah_lunas(r, ident.nama), setelah_lunas_tautan=_tautan_setelah_lunas(r, paket),
        tahap_akhir=COPY_TAHAP_AKHIR)


# --- rakitan halaman --------------------------------------------------------------------------

def _sisa_hampir_habis(r: ringkas.Ringkasan) -> bool:
    """Tanggal akhir diketahui dan sisa masa aktif sudah dekat (<= `HARI_BUKA_PERPANJANG`)."""
    return bool(r.berakhir) and r.sisa_hari <= HARI_BUKA_PERPANJANG


def _lipat_perpanjang(r: ringkas.Ringkasan, isi: str) -> str:
    """Pilihan perpanjang saat langganan aktif tanpa tagihan: dilipat, terbuka bila sisa masa aktif sudah dekat."""
    buka = " open" if _sisa_hampir_habis(r) else ""
    return (f'<details class="lg-lain"{buka}><summary>{_e(COPY_LIPAT_PERPANJANG)}</summary>'
            f'<div class="lg-lain-isi">{isi}</div></details>')


def _badan(r: ringkas.Ringkasan, rekening, token_untuk: TokenUntuk) -> str:
    """Status + pilih paket (tanpa tagihan terbuka); tagihan terbuka dirender `halaman_langganan` sebagai Pembayaran.

    Langganan aktif tanpa tagihan: pilih paket (perpanjang) dilipat supaya tidak mendominasi halaman setelah bayar.
    """
    status, ada_maskot = _status_dan_maskot(r)
    if rekening is None:
        return status + _kartu(f"<h2>{_e(COPY_JUDUL_TAGIHAN)}</h2>{_p(COPY_BELUM_DIBUKA)}")
    pilih = _kartu_pilih(r, token_untuk, dengan_maskot=not ada_maskot)
    if r.langganan_aktif and r.status_tagihan is None:
        return status + _lipat_perpanjang(r, pilih)
    return status + pilih


def halaman_langganan(r: ringkas.Ringkasan, tampil, rekening, token_untuk: TokenUntuk,
                      tautan_paket: bool = False, identitas: Optional["Identitas"] = None,
                      waktu: tuple = byr.WAKTU_KOSONG, berakhir_baru: Optional[str] = None) -> bytes:
    """Halaman /murid/langganan: status akses + (pilih paket | tagihan terbuka).

    `tautan_paket` (pemanggil menyalakannya hanya saat sakelar PAKET_BELAJAR aktif) menambah satu tautan kecil ke
    `/murid/paket`; mati = byte halaman sama dengan sebelum parameter ini ada.
    """
    if tampil is not None:  # tagihan terbuka: halaman Pembayaran yang sama dengan produk lain, tanpa pilih paket
        data = replace(pembayaran(r, tampil, rekening, token_untuk, identitas, berakhir_baru), waktu=waktu)
        return _bungkus(byr.isi(data), byr.COPY_JUDUL, topbar_produk=f"{COPY_PRODUK_BILAH} · {tampil.paket.nama}")
    return _bungkus(_badan(r, rekening, token_untuk) + (kelas_pages.tautan_masuk() if tautan_paket else ""))


def halaman_info(judul: str, teks: str, ikon: tuple = ("info", "amber")) -> bytes:
    """Pesan tetap tanpa form, dengan tautan kembali ke halaman langganan; `ikon` = (nama, nada) ubin."""
    isi = (_kartu(ortu_ikon.info_berikon(f"<h2>{_e(judul)}</h2>", _p(teks), ikon))
           + f'<p class="lg-kembali"><a href="{RUTE}">Kembali ke langganan</a></p>')
    return _bungkus(isi)


def _bungkus(isi: str, judul: str = COPY_JUDUL, topbar_produk: Optional[str] = None) -> bytes:
    kelas_h1 = ' class="ceria-sr"' if topbar_produk is not None else ""
    badan = f'<div class="lg-isi"><h1 id="{ID_JUDUL}"{kelas_h1}>{_e(judul)}</h1>{isi}</div>'
    css = GAYA_CERIA + harian_langganan_style.GAYA_LANGGANAN_HARIAN + GAYA_PEMBAYARAN
    topbar = pesanan_murid_pages.topbar_pembayaran(topbar_produk, judul) if topbar_produk is not None else None
    return pesanan_murid_pages.halaman_murid(
        judul, ID_JUDUL, badan, pesanan_murid_pages.TUJUAN_ORANG_TUA, pesanan_murid_pages.LABEL_ORANG_TUA,
        css_tambahan=css, topbar_kustom=topbar)


# --- halaman orang tua: banner dan kartu enam keadaan -----------------------------------------

def _tautan_perpanjang(baca_saja: bool, nomor_wa: str) -> str:
    """Tautan "Perpanjang": dua pilihan paket di jalur akun; di jalur tautan satu tautan WA admin atau kalimat."""
    if baca_saja:
        return pintu.tautan_akun(RUTE, "Perpanjang", baca_saja=True, nomor_wa=nomor_wa)
    berlaku = h.paket_berlaku()
    bulanan, tahunan = berlaku.get(h.PAKET_BULANAN), berlaku.get(h.PAKET_TAHUNAN)
    if bulanan is None or tahunan is None:
        return f'<a href="{RUTE}">Perpanjang</a>'
    # mockup Daftar Kelas langkah 4: dua pilihan, harga dari PAKET
    return (f'<a href="{RUTE}#paket-{_e(bulanan.kode)}">Perpanjang 1 bulan · {_e(rupiah(bulanan.rupiah))}</a> '
            f'<a href="{RUTE}#paket-{_e(tahunan.kode)}">Ganti ke tahunan · {_e(rupiah(tahunan.rupiah))}</a>')


def banner_orang_tua(r: Optional[ringkas.Ringkasan], nama_anak: str, *, baca_saja: bool = False,
                     nomor_wa: str = "") -> str:
    """Banner 'berakhir N hari lagi' bila langganan aktif dan sisa <= HARI_PENGINGAT; selain itu ''."""
    if r is None or not r.perlu_pengingat:
        return ""
    teks = "Latihan Harian %s berakhir %d hari lagi." % (nama_anak or "anak", r.sisa_hari)
    tautan = _tautan_perpanjang(baca_saja, nomor_wa)
    return (f'<p class="ortu-banner-st" id="ortu-langganan-banner" role="status">'
            f'{C.lencana("Segera berakhir", "koral")} {_e(teks)} {tautan}</p>')


def _tagihan_diingatkan(r: Optional[ringkas.Ringkasan]) -> bool:
    """Tagihan belum_bayar atau ditolak yang boleh diingatkan: bukan murid les/paket (kartunya menutup tagihan)."""
    return (r is not None and not _tanpa_batas_lain(r) and r.nama_paket_tagihan is not None
            and r.status_tagihan in (h.STATUS_BELUM_BAYAR, h.STATUS_DITOLAK))


def banner_tagihan(r: Optional[ringkas.Ringkasan], *, baca_saja: bool = False, nomor_wa: str = "") -> str:
    """Banner tagihan Latihan Harian yang belum dibayar: lencana, nama paket, dan tautan bayar; '' bila tak ada.

    Tanpa nama anak, id order, nominal, atau kode unik. Pembaca sudah menutup menunggu, lunas, dan kedaluwarsa.
    Sakelar LATIHAN_HARIAN mati berarti `r` None, jadi tidak ada banner.
    """
    if not _tagihan_diingatkan(r):
        return ""
    if r.status_tagihan == h.STATUS_DITOLAK:
        lencana, kalimat = C.lencana(COPY_LENCANA_TAGIHAN_DITOLAK, "koral"), COPY_TAGIHAN_DITOLAK
        nama_ikon, nada = "peringatan", "koral"
    else:
        lencana, kalimat = C.lencana(COPY_LENCANA_TAGIHAN_BELUM, "kuning"), COPY_TAGIHAN_BELUM
        nama_ikon, nada = "struk", "amber"
    teks = kalimat % _e(r.nama_paket_tagihan)
    tautan = pintu.tautan_akun(RUTE, COPY_TOMBOL_LANJUT_BAYAR, baca_saja=baca_saja, nomor_wa=nomor_wa)
    return (f'<p class="ortu-banner-st" id="ortu-harian-tagihan-banner" role="status">'
            f'{ortu_ikon.baris_banner(nama_ikon, f"{lencana} {teks} {tautan}", nada)}</p>')


def _kartu_navy_belum(*, baca_saja: bool = False, nomor_wa: str = "") -> str:
    """Belum berlangganan (mockup 30 Nov 2026): kartu putih kecil "Latihan Harian" + tautan "Langganan →".

    Pintu jalur C (`/pembayaran?produk=langganan`), bukan kartu navy besar.
    """
    return (f'<section class="ortu-kartu-st ortu-langgan-kecil-st" id="ortu-langganan" '
            f'aria-labelledby="judul-langganan-ortu"><h2 id="judul-langganan-ortu">{_e(COPY_GRATIS_JUDUL)}</h2>'
            f'{ajakan_tanpa_batas(baca_saja=baca_saja, nomor_wa=nomor_wa)}</section>')


def tanpa_batas_belum(r: Optional[ringkas.Ringkasan]) -> bool:
    """True bila kartu langganan halaman orang tua yang tampil adalah ajakan "tanpa batas".

    Syarat sama dengan `kartu_orang_tua`: bukan lewat les, tidak ada tagihan terbuka, dan belum berlangganan aktif.
    Dipakai halaman orang tua untuk menggabungkan ajakan ke kartu Latihan Harian saat belum ada latihan (K4).
    """
    return (r is not None and not _tanpa_batas_lain(r) and r.status_tagihan is None
            and not (r.langganan_aktif and r.berakhir))


def ajakan_tanpa_batas(*, baca_saja: bool = False, nomor_wa: str = "") -> str:
    """Isi ajakan "tanpa batas" tanpa bingkai kartu; dipakai kartu langganan dan kartu Latihan Harian gabungan."""
    tautan = pintu.tautan_akun(RUTE_PEMBAYARAN, COPY_TOMBOL_LIHAT_PAKET, baca_saja=baca_saja, nomor_wa=nomor_wa,
                               gaya="ortu-langgan-aksi-st")
    return (f"<p>{_e(COPY_GRATIS_ISI)}</p>"
            f'<p>Buka latihan {C.sorot("tanpa batas")} {_e(teks_harga_ortu())}.</p>'
            f"<p>{tautan}</p>")


def tombol_tanpa_batas(*, baca_saja: bool = False, nomor_wa: str = "") -> str:
    """Varian ajakan khusus kartu Latihan Harian orang tua (mockup V2): SATU tombol selebar kartu, tujuan sama dengan tautan lama.

    Teks "Latihan tanpa batas · <harga>" dengan harga dari `teks_harga_ortu()` (sumber yang sama dengan kalimat ajakan).
    Di jalur tautan (`baca_saja`) `tautan_akun` mengganti tombol dengan tautan WA admin atau kalimat, seperti ajakan lama.
    Dipakai hanya saat anak belum berlangganan (syarat `tanpa_batas_belum`); `ajakan_tanpa_batas` tidak berubah.
    """
    teks = f"{COPY_TOMBOL_TANPA_BATAS} · {teks_harga_ortu()}"
    return pintu.tautan_akun(RUTE_PEMBAYARAN, teks, baca_saja=baca_saja, nomor_wa=nomor_wa,
                             gaya="ortu-tombol-st ortu-lebar-st")


def _kartu_aksi_langganan(nada: str, lencana: str, judul: str, isi: str, teks_tombol: str, *, baca_saja: bool,
                          nomor_wa: str) -> str:
    """Kartu status langganan dengan satu tombol ke /murid/langganan; di jalur tautan tombol diganti tautan WA atau kalimat."""
    if baca_saja:
        pengganti = pintu.tautan_akun(RUTE, teks_tombol, baca_saja=True, nomor_wa=nomor_wa, gaya="ceria-tombol")
        return C.kartu_status(nada, lencana, judul, isi + pengganti, id_="ortu-langganan", level=2)
    return C.kartu_status(nada, lencana, judul, isi, id_="ortu-langganan", tombol=(RUTE, teks_tombol), level=2)


def _kartu_ortu_tagihan(r: ringkas.Ringkasan, *, baca_saja: bool = False, nomor_wa: str = "") -> Optional[str]:
    """Kartu untuk tagihan terbuka (ditolak, menunggu, belum bayar), atau None bila tak ada tagihan."""
    if r.status_tagihan == h.STATUS_DITOLAK:
        isi = f"<p>{_e(COPY_ALASAN_TIM)} <strong>{_e(r.alasan_tolak)}</strong></p>" if r.alasan_tolak else ""
        return _kartu_aksi_langganan("koral", COPY_LENCANA_DITOLAK, COPY_DITOLAK_JUDUL, isi + _p(kalimat_status(r)),
                                     COPY_TOMBOL_UNGGAH_ULANG, baca_saja=baca_saja, nomor_wa=nomor_wa)
    if r.status_tagihan == h.STATUS_MENUNGGU:
        return _kartu_aksi_langganan("kuning", COPY_LENCANA_MENUNGGU, COPY_MENUNGGU_JUDUL,
                                     _p(COPY_MENUNGGU_ISI) + _p(kalimat_status(r)), COPY_TOMBOL_LIHAT_STATUS,
                                     baca_saja=baca_saja, nomor_wa=nomor_wa)
    if r.status_tagihan is not None:
        return _kartu_aksi_langganan("kuning", COPY_LENCANA_BELUM_BAYAR, COPY_JUDUL_BELUM_BAYAR, _p(kalimat_status(r)),
                                     COPY_TOMBOL_LANJUT_BAYAR, baca_saja=baca_saja, nomor_wa=nomor_wa)
    return None


def _kartu_ortu_aktif(r: ringkas.Ringkasan, *, baca_saja: bool = False, nomor_wa: str = "") -> str:
    """Aktif (hijau) atau segera berakhir (koral lembut); keduanya dengan tombol Perpanjang."""
    if r.perlu_pengingat:
        isi = _p(kalimat_status(r)) + _p(COPY_PENGANTAR_PERPANJANG)
        return _kartu_aksi_langganan("koral", COPY_LENCANA_SEGERA % r.sisa_hari, COPY_JUDUL_SEGERA, isi,
                                     COPY_TOMBOL_PERPANJANG, baca_saja=baca_saja, nomor_wa=nomor_wa)
    return _kartu_aksi_langganan("hijau", COPY_LENCANA_AKTIF, COPY_AKTIF_JUDUL % tanggal_berakhir(r.berakhir or ""),
                                 _p(COPY_AKTIF_ISI), COPY_TOMBOL_PERPANJANG, baca_saja=baca_saja, nomor_wa=nomor_wa)


def kartu_orang_tua(r: Optional[ringkas.Ringkasan], *, baca_saja: bool = False, nomor_wa: str = "") -> str:
    """Kartu status langganan enam keadaan + paling banyak satu tombol ke halaman langganan; '' bila fitur mati (r None).

    Urutan: les atau paket kelas lunas, tagihan terbuka (ditolak, menunggu, belum bayar), aktif (segera berakhir atau tidak), belum berlangganan.
    Di jalur tautan (`baca_saja`) tombol ke rute berlogin diganti tautan WA admin atau kalimat.
    """
    if r is None:
        return ""
    if _tanpa_batas_lain(r):
        return _kartu_tanpa_batas_lain(r, id_="ortu-langganan")
    kartu_tagihan = _kartu_ortu_tagihan(r, baca_saja=baca_saja, nomor_wa=nomor_wa)
    if kartu_tagihan is not None:
        return kartu_tagihan
    if r.langganan_aktif and r.berakhir:
        return _kartu_ortu_aktif(r, baca_saja=baca_saja, nomor_wa=nomor_wa)
    return _kartu_navy_belum(baca_saja=baca_saja, nomor_wa=nomor_wa)
