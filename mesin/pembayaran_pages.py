"""Susunan halaman Pembayaran bersama (mockup Pembayaran 30 Nov 2026): satu tampilan untuk semua produk.

Murni render: tanpa DB, HTTP, berkas, atau token buatan sendiri. Pemanggil (Peta, Paket Belajar, Latihan Harian) mengisi
`Pembayaran` dari ledger masing-masing; ledger, rute, dan penegak aturan tetap di modul produk. Keputusan Pemilik 30 Nov
2026: alamat lama tetap, yang diseragamkan hanya tampilan.

Susunan selalu sama: untuk siapa, produk dan rinciannya, baris tagihan + total, info, cara bayar (rekening + nominal
persis, tiga digit terakhir disorot), unggah bukti, lalu "Setelah lunas". Setelah bukti masuk: daftar empat tahap.

Aturan isi:

- Semua nilai dinamis di-escape; nominal dan baris tagihan hanya dari ledger/domain pemanggil.
- Tanpa janji kabar WhatsApp (keputusan Pemilik 30 Nov 2026): status dibaca lagi di halaman ini atau halaman orang tua.
- Halaman uang tenang: tanpa maskot; status selalu berupa teks (lencana, `aria-current`, teks tersembunyi).
"""
from __future__ import annotations

import html
from dataclasses import dataclass
from typing import Optional, Tuple

import playful_components as C
from pesanan_transfer_pages import COPY_LABEL_BERKAS, rupiah, waktu_wib

TAHAP_BAYAR = "bayar"
TAHAP_PERIKSA = "periksa"
TAHAP_TOLAK = "tolak"
TAHAP_LUNAS = "lunas"
TAHAP_SELESAI = "selesai"  # tagihan tidak lagi dibayar (kedaluwarsa/dihapus): info saja
WAKTU_KOSONG = ("", "", "")
TAHAP = (TAHAP_BAYAR, TAHAP_PERIKSA, TAHAP_TOLAK, TAHAP_LUNAS, TAHAP_SELESAI)
NADA_INFO = ("hijau", "kuning", "teal", "koral")
DIGIT_KODE = 3
_ACCEPT_BUKTI = "image/jpeg,image/png,application/pdf"

COPY_JUDUL = "Pembayaran"
COPY_UNTUK = "Untuk"
COPY_LABEL_TRANSFER = "Transfer ke"
COPY_LABEL_NOMINAL = "Nominal persis"
COPY_PERSIS = "Harus persis sampai tiga digit terakhir supaya cepat dicocokkan."
COPY_BATAS = "Batas waktu %s."
COPY_REKENING_KOSONG = "Rekening tujuan belum tersedia. Hubungi tim sebelum mentransfer."
COPY_TOTAL = "Total"
COPY_TOMBOL_UNGGAH = "Unggah bukti"
COPY_TOMBOL_UNGGAH_ULANG = "Unggah ulang bukti"
COPY_LENCANA = {TAHAP_BAYAR: ("kuning", "Menunggu pembayaran"), TAHAP_PERIKSA: ("kuning", "Diperiksa"),
                TAHAP_TOLAK: ("koral", "Unggah ulang"), TAHAP_LUNAS: ("hijau", "Lunas")}
COPY_TAHAP_DIBUAT = "Tagihan dibuat"
COPY_TAHAP_BUKTI = "Bukti diunggah"
COPY_TAHAP_PERIKSA = "Diperiksa tim"
COPY_TAHAP_DITOLAK = "Bukti belum sesuai"
COPY_TAHAP_DISETUJUI = "Disetujui"
COPY_DITOLAK_PADA = "Ditolak"
COPY_BIASANYA = "Tim memeriksa bukti satu per satu"
COPY_MENUNGGU = ("Bukti sudah kami terima. Halaman ini boleh ditutup. Statusnya berubah di sini dan di halaman "
                 "Ayah/Bunda setelah tim selesai memeriksa.")
COPY_DITOLAK = "Bukti belum sesuai. Unggah bukti yang benar sebelum batas waktu."
COPY_ALASAN = "Alasan dari tim:"
COPY_UNGGAH_LAGI = "Salah kirim bukti? Unggah bukti yang benar di sini."
COPY_SR_SELESAI = " (selesai)"
COPY_SR_SEKARANG = " (tahap sekarang)"


@dataclass(frozen=True)
class FormAksi:
    """Satu form POST bertoken: `aksi` = alamat (sudah termasuk kueri bila perlu), `teks` = label tombol."""
    aksi: str
    token: str
    teks: str


@dataclass(frozen=True)
class Pembayaran:
    """Isi satu halaman Pembayaran. Teks polos (di-escape saat render), kecuali disebut lain."""
    produk: str
    keterangan: str = ""
    tahap: str = TAHAP_BAYAR
    untuk: str = ""                                  # nama anak
    kelas: str = ""                                  # mis. "Kelas 4"
    kode_murid: str = ""
    rincian: Tuple[Tuple[str, str], ...] = ()        # (label, nilai)
    baris: Tuple[Tuple[str, int], ...] = ()          # (label, rupiah); negatif = potongan
    info: Tuple[str, str] = ("", "")                 # (nada, teks)
    nominal: Optional[int] = None                    # nominal transfer (total + kode unik); None = belum ada tagihan
    rekening: Tuple[Tuple[str, str], ...] = ()       # (label, nilai); kosong = rekening belum tersedia
    batas: str = ""                                  # waktu ledger (UTC naif) batas bayar
    alasan_tolak: str = ""
    form_tagihan: Optional[FormAksi] = None          # tombol buat tagihan (sebelum rekening tampil)
    form_unggah: Optional[FormAksi] = None           # unggah bukti (multipart)
    catatan_bayar: str = ""                          # catatan di bawah cara bayar (mis. batas bukti tercapai)
    setelah_lunas: Tuple[str, str] = ("", "")        # (judul, keterangan) sebelum lunas
    tahap_akhir: str = ""                            # label tahap 4, mis. "Lunas, lanjut pilih jadwal"
    lunas: Tuple[str, str] = ("", "")                # (judul, keterangan) saat lunas
    tombol_lunas: Optional[Tuple[str, str]] = None   # (teks, href internal)
    tautan: Tuple[Tuple[str, str], ...] = ()         # tautan kecil di bawah: (teks, href internal)
    label_selesai: str = ""                          # lencana tahap selesai, mis. "Kedaluwarsa"
    daftar_tahap_lunas: bool = True                  # False bila cara bayar lunas tak pasti transfer (mis. QRIS)
    waktu: Tuple[str, str, str] = ("", "", "")       # waktu ledger (UTC naif): tagihan dibuat, bukti terakhir, putusan

    def __post_init__(self) -> None:
        if self.tahap not in TAHAP:
            raise ValueError("tahap pembayaran tidak dikenal: %r" % (self.tahap,))
        if self.info[0] and self.info[0] not in NADA_INFO:
            raise ValueError("nada info tidak dikenal: %r" % (self.info[0],))
        if self.tahap == TAHAP_SELESAI and self.info[0] not in C.NADA_STATUS:
            raise ValueError("tahap selesai butuh info bernada kuning/hijau/koral")


def _e(teks: object) -> str:
    return html.escape(str(teks), quote=True)


def _kartu(isi: str, kelas: str = "lg-kartu") -> str:
    return f'<section class="{kelas}">{isi}</section>'


def _href(href: str) -> str:
    """Hanya alamat dalam situs (awalan '/' tunggal); selain itu ValueError (tidak pernah dari input pengguna)."""
    if not href.startswith("/") or href.startswith("//"):
        raise ValueError("tautan pembayaran harus alamat dalam situs")
    return _e(href)


def angka_sorot(nominal: int) -> str:
    """'Rp640.<span>017</span>': tiga digit terakhir (kode unik) disorot; teks yang tampak tetap rupiah utuh."""
    teks = rupiah(nominal)
    return f'{_e(teks[:-DIGIT_KODE])}<span class="by-kode-unik">{_e(teks[-DIGIT_KODE:])}</span>'


def _untuk(p: Pembayaran) -> str:
    if not p.untuk and not p.kode_murid:
        return ""
    kiri = f"{_e(COPY_UNTUK)} <b>{_e(p.untuk)}</b>" if p.untuk else ""
    if p.kelas:
        kiri += f" · {_e(p.kelas)}"
    kode = f'<span class="by-kode">{_e(p.kode_murid)}</span>' if p.kode_murid else ""
    return f'<p class="by-untuk"><span>{kiri}</span>{kode}</p>'


def _rincian(p: Pembayaran) -> str:
    if not p.rincian:
        return ""
    isi = "".join(f"<dt>{_e(a)}</dt><dd>{_e(b)}</dd>" for a, b in p.rincian)
    return f'<dl class="by-rinci">{isi}</dl>'


def _kartu_produk(p: Pembayaran) -> str:
    ket = f'<p class="lg-kecil">{_e(p.keterangan)}</p>' if p.keterangan else ""
    return _kartu(f'<div class="by-produk"><h2>{_e(p.produk)}</h2>{ket}</div>{_rincian(p)}')


def _baris_tagihan(label: str, nilai: int) -> str:
    angka = "−" + rupiah(-nilai) if nilai < 0 else rupiah(nilai)
    kelas = ' class="by-kurang"' if nilai < 0 else ""
    return f'<li{kelas}><span>{_e(label)}</span><span class="by-angka">{_e(angka)}</span></li>'


def _kartu_tagihan(p: Pembayaran) -> str:
    if not p.baris:
        return ""
    total = sum(v for _, v in p.baris)
    isi = "".join(_baris_tagihan(a, v) for a, v in p.baris)
    isi += (f'<li class="by-total"><span>{_e(COPY_TOTAL)}</span>'
            f'<span class="by-angka">{_e(rupiah(total))}</span></li>')
    return _kartu(f'<ul class="by-tagihan">{isi}</ul>')


def _info(nada: str, isi_html: str) -> str:
    return f'<p class="by-info by-info-{nada}">{isi_html}</p>'


def _info_produk(p: Pembayaran) -> str:
    nada, teks = p.info
    return _info(nada, _e(teks)) if nada and teks else ""


_IKON_UNGGAH = ('<svg class="by-ik-unggah" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
               'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
               '<path d="M12 16V5M7 10l5-5 5 5M5 20h14"/></svg>')


def _form(f: FormAksi, unggah: bool) -> str:
    berkas = ""
    enctype = ""
    if unggah:
        enctype = ' enctype="multipart/form-data"'
        berkas = (f'<label class="lg-berkas">{_IKON_UNGGAH}{_e(COPY_LABEL_BERKAS)}'
                  f'<input type="file" name="berkas" accept="{_ACCEPT_BUKTI}" required></label>')
    return (f'<form method="post" action="{_href(f.aksi)}"{enctype}>'
            f'<input type="hidden" name="token" value="{_e(f.token)}">{berkas}'
            f'<button type="submit" class="ceria-tombol">{_e(f.teks)}</button></form>')


def _rekening(p: Pembayaran) -> str:
    if not p.rekening:
        return f'<p class="lg-kecil">{_e(COPY_REKENING_KOSONG)}</p>'
    isi = "".join(f"<dt>{_e(a)}</dt><dd>{_e(b)}</dd>" for a, b in p.rekening)
    return f'<dl class="by-rinci">{isi}</dl>'


def _kartu_bayar(p: Pembayaran) -> str:
    """Cara bayar: rekening + nominal persis + batas, atau tombol buat tagihan bila nominal belum ada."""
    if p.nominal is None:
        catatan = f'<p class="lg-kecil">{_e(p.catatan_bayar)}</p>' if p.catatan_bayar else ""
        isi = _form(p.form_tagihan, unggah=False) if p.form_tagihan is not None else ""
        return _kartu(f'<p class="by-label">{_e(COPY_LABEL_TRANSFER)}</p>{catatan}{isi}', "lg-kartu lg-kertas by-kertas")
    if not p.rekening:  # rekening hanya tampil bersama nominal; tanpa rekening tidak ada nominal atau unggah
        return _kartu(f'<p class="by-label">{_e(COPY_LABEL_TRANSFER)}</p>{_rekening(p)}', "lg-kartu lg-kertas by-kertas")
    batas = " " + _e(COPY_BATAS % waktu_wib(p.batas)) if p.batas else ""
    isi = (f'<p class="by-label">{_e(COPY_LABEL_TRANSFER)}</p>{_rekening(p)}'
           f'<p class="by-label">{_e(COPY_LABEL_NOMINAL)}</p>'
           f'<p class="lg-nominal"><strong>{angka_sorot(p.nominal)}</strong></p>'
           f'<p class="lg-kecil">{_e(COPY_PERSIS)}{batas}</p>')
    if p.form_unggah is not None:
        isi += _form(p.form_unggah, unggah=True)
    if p.catatan_bayar:
        isi += f'<p class="lg-kecil">{_e(p.catatan_bayar)}</p>'
    return _kartu(isi, "lg-kartu lg-kertas by-kertas")


def _setelah_lunas(p: Pembayaran) -> str:
    judul, ket = p.setelah_lunas
    if not judul:
        return ""
    return f'<p class="by-lalu"><b>{_e(judul)}</b><span>{_e(ket)}</span></p>'


def _butir_tahap(nomor: int, teks: str, keadaan: str, kecil: str = "") -> str:
    """`keadaan`: 'selesai', 'sekarang', atau 'belum'; teks tersembunyi menjelaskan keadaan (bukan hanya warna)."""
    tanda = "✓" if keadaan == "selesai" else str(nomor)
    atribut = ' aria-current="step"' if keadaan == "sekarang" else (' class="by-belum"' if keadaan == "belum" else "")
    sr = {"selesai": COPY_SR_SELESAI, "sekarang": COPY_SR_SEKARANG}.get(keadaan, "")
    sr_html = f'<span class="ceria-sr">{_e(sr)}</span>' if sr else ""
    small = f"<small>{_e(kecil)}</small>" if kecil else ""
    return (f'<li{atribut}><span class="by-bulat" aria-hidden="true">{_e(tanda)}</span>'
            f"<span>{_e(teks)}{sr_html}{small}</span></li>")


def _gabung(*bagian: str) -> str:
    return " · ".join(b for b in bagian if b)


def _jam(baku: str) -> str:
    return waktu_wib(baku) if baku else ""


def _ket_putusan(p: Pembayaran) -> str:
    putusan = p.waktu[2]
    if p.tahap == TAHAP_LUNAS:
        return _gabung(COPY_TAHAP_DISETUJUI, _jam(putusan))
    if p.tahap == TAHAP_TOLAK:
        return _gabung(COPY_DITOLAK_PADA, _jam(putusan))
    return COPY_BIASANYA


def _daftar_tahap(p: Pembayaran) -> str:
    lunas = p.tahap == TAHAP_LUNAS
    dibuat, bukti, _putusan = p.waktu
    nominal = rupiah(p.nominal) if p.nominal is not None else ""
    ketiga = COPY_TAHAP_DITOLAK if p.tahap == TAHAP_TOLAK else COPY_TAHAP_PERIKSA
    butir = (_butir_tahap(1, COPY_TAHAP_DIBUAT, "selesai", _gabung(_jam(dibuat), nominal))
             + _butir_tahap(2, COPY_TAHAP_BUKTI, "selesai", _jam(bukti))
             + _butir_tahap(3, ketiga, "selesai" if lunas else "sekarang", _ket_putusan(p))
             + _butir_tahap(4, p.tahap_akhir or COPY_LENCANA[TAHAP_LUNAS][1], "selesai" if lunas else "belum"))
    return f'<ol class="by-tahap" aria-label="Tahap pembayaran">{butir}</ol>'


def _kartu_status(p: Pembayaran) -> str:
    nada, teks = COPY_LENCANA[p.tahap]
    return C.kartu_status(nada, teks, p.produk, _daftar_tahap(p), level=2)


def _info_tahap(p: Pembayaran) -> str:
    if p.tahap == TAHAP_PERIKSA:
        return _info("teal", _e(COPY_MENUNGGU))
    if p.tahap == TAHAP_TOLAK:
        alasan = f" {_e(COPY_ALASAN)} <strong>{_e(p.alasan_tolak)}</strong>" if p.alasan_tolak else ""
        return _info("kuning", _e(COPY_DITOLAK) + alasan)
    return ""


def _sukses(p: Pembayaran) -> str:
    judul, ket = p.lunas
    if not judul:
        return ""
    lencana = C.lencana(COPY_LENCANA[TAHAP_LUNAS][1], COPY_LENCANA[TAHAP_LUNAS][0])
    sub = f'<p class="lg-kecil">{_e(ket)}</p>' if ket else ""
    return _kartu(f'<div class="by-sukses">{lencana}<h2>{_e(judul)}</h2>{sub}</div>')


def _tombol_lunas(p: Pembayaran) -> str:
    if p.tombol_lunas is None:
        return ""
    teks, href = p.tombol_lunas
    return f'<a class="ceria-tombol by-tombol" href="{_href(href)}">{_e(teks)}</a>'


def _tautan(p: Pembayaran) -> str:
    if not p.tautan:
        return ""
    isi = " · ".join(f'<a href="{_href(h)}">{_e(t)}</a>' for t, h in p.tautan)
    return f'<p class="by-tautan">{isi}</p>'


def _unggah_lagi(p: Pembayaran) -> str:
    """Saat diperiksa: unggah bukti yang lebih baru hanya bila produk mengizinkan (pemanggil memberi `form_unggah`)."""
    if p.form_unggah is None or not p.rekening:
        return ""
    return _kartu(f'<p class="lg-kecil">{_e(COPY_UNGGAH_LAGI)}</p>{_form(p.form_unggah, unggah=True)}')


def _kartu_selesai(p: Pembayaran) -> str:
    nada, teks = p.info
    return C.kartu_status(nada, p.label_selesai or teks, p.produk, f"<p>{_e(teks)}</p>", level=2)


def _bagian_bayar(p: Pembayaran) -> str:
    return _kartu_produk(p) + _kartu_tagihan(p) + _info_produk(p) + _kartu_bayar(p) + _setelah_lunas(p)


def isi(p: Pembayaran) -> str:
    """HTML isi halaman Pembayaran (tanpa bingkai) sesuai tahap."""
    kepala = _untuk(p)
    if p.tahap == TAHAP_BAYAR:
        badan = _bagian_bayar(p)
    elif p.tahap == TAHAP_TOLAK:
        badan = _kartu_status(p) + _info_tahap(p) + _bagian_bayar(p)
    elif p.tahap == TAHAP_PERIKSA:
        badan = (_kartu_status(p) + _info_tahap(p) + _kartu_produk(p) + _kartu_tagihan(p) + _setelah_lunas(p)
                 + _unggah_lagi(p))
    elif p.tahap == TAHAP_LUNAS:
        status = _kartu_status(p) if p.daftar_tahap_lunas else ""
        badan = _sukses(p) + _kartu_produk(p) + _kartu_tagihan(p) + _info_produk(p) + status + _tombol_lunas(p)
    else:
        badan = _kartu_selesai(p) + _kartu_produk(p)
    return kepala + badan + _tautan(p)
