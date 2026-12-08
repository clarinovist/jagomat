"""Susunan halaman Pembayaran bersama (mockup Pembayaran 30 Nov 2026): satu tampilan untuk semua produk.

Murni render: tanpa DB, HTTP, berkas, atau token buatan sendiri. Pemanggil (Peta, Paket Belajar, Latihan Harian) mengisi
`Pembayaran` dari ledger masing-masing; ledger, rute, dan penegak aturan tetap di modul produk. Keputusan Pemilik 30 Nov
2026: alamat lama tetap, yang diseragamkan hanya tampilan.

Susunan selalu sama: untuk siapa, produk dan rinciannya, baris tagihan + total, info, cara bayar (rekening + nominal
persis, tiga digit terakhir disorot), kotak unggah terpisah, "Setelah lunas", lalu tombol aksi. Setelah bukti masuk:
kartu status empat tahap + kotak info + satu tombol.

Aturan isi:

- Semua nilai dinamis di-escape; nominal dan baris tagihan hanya dari ledger/domain pemanggil.
- Tanpa janji kabar WhatsApp (keputusan Pemilik 30 Nov 2026): status dibaca lagi di halaman ini atau halaman orang tua.
- Halaman uang tenang: tanpa maskot; status selalu berupa teks (lencana, `aria-current`, teks tersembunyi).
"""
from __future__ import annotations

import html
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional, Tuple

import playful_components as C
from format_tanggal import BULAN_PENDEK
from pesanan_transfer_pages import WIB_JAM, rupiah

TAHAP_BAYAR = "bayar"
TAHAP_PERIKSA = "periksa"
TAHAP_TOLAK = "tolak"
TAHAP_LUNAS = "lunas"
TAHAP_SELESAI = "selesai"  # tagihan tidak lagi dibayar (kedaluwarsa/dihapus): info saja
WAKTU_KOSONG = ("", "", "")
TAHAP = (TAHAP_BAYAR, TAHAP_PERIKSA, TAHAP_TOLAK, TAHAP_LUNAS, TAHAP_SELESAI)
NADA_INFO = ("hijau", "kuning", "teal", "koral")
IKON_PRODUK = ("", "peta", "kelas", "lh")
DIGIT_KODE = 3
KELAS_PENANDA = "by-halaman-bayar"  # penanda halaman Pembayaran (lebar laptop di pembayaran_style), tak tampil
FORMAT_WAKTU_LEDGER = "%Y-%m-%dT%H:%M:%S"  # sama dengan ledger transfer (UTC naif)
_ACCEPT_BUKTI = "image/jpeg,image/png,application/pdf"

COPY_JUDUL = "Pembayaran"
COPY_UNTUK = "Untuk"
COPY_LABEL_TRANSFER = "Transfer ke"
COPY_LABEL_NOMINAL = "Nominal persis"
COPY_PERSIS = "Harus persis sampai tiga digit terakhir supaya cepat dicocokkan."
COPY_BATAS = "Batas waktu %s."
COPY_REKENING_KOSONG = "Rekening tujuan belum tersedia. Hubungi tim sebelum mentransfer."
COPY_TOTAL = "Total"
COPY_UNGGAH_JUDUL = "Pilih foto atau PDF bukti transfer"
COPY_UNGGAH_SUB = "JPEG, PNG, atau PDF, maksimal 5 MB"
COPY_TOMBOL_UNGGAH = "Unggah bukti"
COPY_TOMBOL_UNGGAH_ULANG = "Unggah ulang bukti"
COPY_TOMBOL_ORTU = "Ke halaman orang tua"
COPY_TOMBOL_CEK = "Cek status pembayaran"
COPY_LENCANA = {
    TAHAP_BAYAR: ("kuning", "Menunggu pembayaran"),
    TAHAP_PERIKSA: ("biru", "Bukti diperiksa"),
    TAHAP_TOLAK: ("koral", "Perlu unggah ulang"),
    TAHAP_LUNAS: ("hijau", "Lunas"),
}
COPY_TAHAP_DIBUAT = "Tagihan dibuat"
COPY_TAHAP_BUKTI = "Bukti diunggah"
COPY_TAHAP_PERIKSA = "Diperiksa tim"
COPY_TAHAP_DITOLAK = "Bukti belum sesuai"
COPY_TAHAP_DISETUJUI = "Disetujui"
COPY_DITOLAK_PADA = "Ditolak"
COPY_BIASANYA = "Paling lambat 1×24 jam"
COPY_MENUNGGU = ("Bukti sudah kami terima. Halaman ini boleh ditutup. Begitu lunas, kabarnya muncul di sini dan di "
                 "halaman Ayah/Bunda, bersama tombol langkah berikutnya.")
COPY_MENUNGGU_JUDUL = "Bukti sudah kami terima."
COPY_DITOLAK_JUDUL = "Bukti belum sesuai."
COPY_DITOLAK = "Unggah bukti yang benar sebelum batas waktu."
COPY_ALASAN = "Alasan dari tim:"
COPY_BATAS_LENCANA = ("kuning", "Dibantu tim")
COPY_BATAS_LABEL = "Batas unggah tercapai"
COPY_BATAS_JUDUL = "Tim yang akan membantu"
COPY_BATAS_ISI = "Bukti untuk tagihan ini sudah mencapai batas unggah, jadi kotak unggah ditutup supaya tidak dobel."
COPY_BATAS_ALASAN = "Alasan penolakan terakhir: %s."
COPY_BATAS_HUBUNGI = "Hubungi tim lewat WhatsApp untuk menyelesaikannya."
COPY_SR_SELESAI = " (selesai)"
COPY_SR_SEKARANG = " (tahap sekarang)"

_IKON_CEK = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
             'stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
             '<path d="M5 12.5l4.5 4.5L19 7.5"/></svg>')
_IKON_CEK_BESAR = ('<svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                   'stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" '
                   'focusable="false"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>')
_IKON_KUNCI = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
               'stroke-width="2" stroke-linecap="round" aria-hidden="true" focusable="false">'
               '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>')
_IKON_PANAH = ('<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
               'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" '
               'focusable="false"><path d="M5 12h14M13 6l6 6-6 6"/></svg>')
_IKON_UNGGAH = ('<svg class="by-ik-unggah" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
                '<path d="M12 16V4M7 9l5-5 5 5"/><path d="M5 20h14"/></svg>')
_IKON_MAP_PRODUK = {
    "peta": ('<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
             '<path d="M9 4L3 6v14l6-2 6 2 6-2V4l-6 2-6-2z"/><path d="M9 4v14M15 6v14"/></svg>'),
    "kelas": ('<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
              'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
              '<circle cx="9" cy="8" r="3.5"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/>'
              '<path d="M16 4.5a3.5 3.5 0 0 1 0 7M21 20c0-2.6-1.6-4.8-4-5.6"/></svg>'),
    "lh": ('<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
           'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'
           '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4M8 15l2.5 2.5L16 13"/></svg>'),
}
SKRIP_BERKAS = (
    '<script>(function(){document.querySelectorAll(\'.by-input-berkas\').forEach(function(i){'
    "i.addEventListener('change',function(){var n=i.closest('.by-unggah').querySelector('.by-unggah-nama');"
    "if(n){n.textContent=i.files&&i.files[0]?i.files[0].name:'';}});});})();</script>"
)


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
    ikon: str = ""                                   # "", "peta", "kelas", "lh"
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
    setelah_lunas_tautan: Tuple[Tuple[str, str], ...] = ()  # tautan di blok setelah lunas: (teks, href internal)
    tahap_akhir: str = ""                            # label tahap 4, mis. "Lunas, lanjut pilih jadwal"
    lunas: Tuple[str, str] = ("", "")                # (judul, keterangan) saat lunas
    tombol_lunas: Optional[Tuple[str, str]] = None   # (teks, href internal)
    tujuan_ortu: Tuple[str, str] = (COPY_TOMBOL_ORTU, "/murid/orang-tua")
    tautan: Tuple[Tuple[str, str], ...] = ()         # tautan kecil di bawah: (teks, href internal)
    label_selesai: str = ""                          # lencana tahap selesai, mis. "Kedaluwarsa"
    daftar_tahap_lunas: bool = True                  # False bila cara bayar lunas tak pasti transfer (mis. QRIS)
    waktu: Tuple[str, str, str] = ("", "", "")       # waktu ledger (UTC naif): tagihan dibuat, bukti terakhir, putusan
    batas_unggah: bool = False                       # bukti sudah mencapai batas: kotak unggah ditutup, tim membantu

    def __post_init__(self) -> None:
        if self.tahap not in TAHAP:
            raise ValueError("tahap pembayaran tidak dikenal: %r" % (self.tahap,))
        if self.info[0] and self.info[0] not in NADA_INFO:
            raise ValueError("nada info tidak dikenal: %r" % (self.info[0],))
        if self.ikon not in IKON_PRODUK:
            raise ValueError("ikon produk tidak dikenal: %r" % (self.ikon,))
        if self.tahap == TAHAP_SELESAI and self.info[0] not in C.NADA_STATUS:
            raise ValueError("tahap selesai butuh info bernada kuning/hijau/koral")


def _e(teks: object) -> str:
    return html.escape(str(teks), quote=True)


def _kartu(isi: str, kelas: str = "lg-kartu by-kartu") -> str:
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
    return f'<dl class="by-rinci by-rinci-pisah">{isi}</dl>'


def _kartu_produk(p: Pembayaran) -> str:
    ikon = f'<span class="by-ikon by-ikon-{p.ikon}" aria-hidden="true">{_IKON_MAP_PRODUK[p.ikon]}</span>' if p.ikon else ""
    ket = f"<small>{_e(p.keterangan)}</small>" if p.keterangan else ""
    kepala = f'<div class="by-produk-k">{ikon}<div class="by-produk-teks"><h2>{_e(p.produk)}</h2>{ket}</div></div>'
    return _kartu(kepala + _rincian(p))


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
    ikon = _IKON_CEK if nada in ("hijau", "teal") else _IKON_KUNCI
    return f'<div class="by-info by-info-{nada}">{ikon}<span>{isi_html}</span></div>'


def _info_produk(p: Pembayaran) -> str:
    nada, teks = p.info
    if not nada or not teks:
        return ""
    if nada == "hijau" and ". " in teks:
        awal, sisa = teks.split(". ", 1)
        return _info(nada, f"<b>{_e(awal)}.</b> {_e(sisa)}")
    if nada == "hijau":
        return _info(nada, f"<b>{_e(teks)}</b>")
    return _info(nada, _e(teks))


def _form_tagihan(f: FormAksi) -> str:
    return (f'<form method="post" action="{_href(f.aksi)}">'
            f'<input type="hidden" name="token" value="{_e(f.token)}">'
            f'<button type="submit" class="ceria-tombol by-tombol-aksi">{_e(f.teks)}</button></form>')


def _form_unggah(f: FormAksi, bawah_html: str = "") -> str:
    return (f'<form class="by-form-unggah" method="post" action="{_href(f.aksi)}" enctype="multipart/form-data">'
            f'<input type="hidden" name="token" value="{_e(f.token)}">'
            f'<label class="by-unggah">'
            f'<input class="by-input-berkas" type="file" name="berkas" accept="{_ACCEPT_BUKTI}" required>'
            f'{_IKON_UNGGAH}<b>{_e(COPY_UNGGAH_JUDUL)}</b>'
            f'<span>{_e(COPY_UNGGAH_SUB)}</span>'
            f'<span class="by-unggah-nama" aria-live="polite"></span>'
            f'</label>{bawah_html}'
            f'<button type="submit" class="ceria-tombol by-tombol-aksi">{_e(f.teks)}</button></form>{SKRIP_BERKAS}')


def _rekening(p: Pembayaran) -> str:
    if not p.rekening:
        return f'<p class="lg-kecil">{_e(COPY_REKENING_KOSONG)}</p>'
    isi = "".join(f"<dt>{_e(a)}</dt><dd>{_e(b)}</dd>" for a, b in p.rekening)
    return f'<dl class="by-rinci by-rek">{isi}</dl>'


def _setelah_lunas(p: Pembayaran) -> str:
    judul, ket = p.setelah_lunas
    if not judul and not p.setelah_lunas_tautan:
        return ""
    isi = (f"<b>{_e(judul)}</b>" if judul else "") + (f"<span>{_e(ket)}</span>" if ket else "")
    if p.setelah_lunas_tautan:
        tautan = " · ".join(f'<a href="{_href(h)}">{_e(t)}</a>' for t, h in p.setelah_lunas_tautan)
        isi += f'<span class="by-lalu-tautan">{tautan}</span>'
    return f'<div class="by-lalu">{_IKON_PANAH}<span>{isi}</span></div>'


def _kartu_bayar(p: Pembayaran, dengan_lalu: bool = True) -> str:
    """Cara bayar: kartu Transfer ke + kotak unggah mandiri (di luar kartu) + Setelah lunas + tombol submit."""
    lalu = _setelah_lunas(p) if dengan_lalu else ""
    if p.nominal is None:
        catatan = f'<p class="lg-kecil">{_e(p.catatan_bayar)}</p>' if p.catatan_bayar else ""
        isi = _form_tagihan(p.form_tagihan) if p.form_tagihan is not None else ""
        return _kartu(f'<p class="by-label">{_e(COPY_LABEL_TRANSFER)}</p>{catatan}{isi}', "lg-kartu lg-kertas by-kertas") + lalu
    if not p.rekening:  # rekening hanya tampil bersama nominal; tanpa rekening tidak ada nominal atau unggah
        return _kartu(f'<p class="by-label">{_e(COPY_LABEL_TRANSFER)}</p>{_rekening(p)}', "lg-kartu lg-kertas by-kertas") + lalu
    batas = " " + _e(COPY_BATAS % tanggal_jam_wib(p.batas)) if p.batas else ""
    isi = (f'<p class="by-label">{_e(COPY_LABEL_TRANSFER)}</p>{_rekening(p)}'
           f'<p class="by-label">{_e(COPY_LABEL_NOMINAL)}</p>'
           f'<p class="lg-nominal"><strong>{angka_sorot(p.nominal)}</strong></p>'
           f'<p class="lg-kecil">{_e(COPY_PERSIS)}{batas}</p>')
    if p.catatan_bayar:
        isi += f'<p class="lg-kecil">{_e(p.catatan_bayar)}</p>'
    kartu = _kartu(isi, "lg-kartu lg-kertas by-kertas")
    if p.form_unggah is not None:
        return kartu + _form_unggah(p.form_unggah, lalu)
    return kartu + lalu


def _butir_tahap(nomor: int, teks: str, keadaan: str, kecil: str = "") -> str:
    """`keadaan`: 'selesai', 'sekarang', atau 'belum'; teks tersembunyi menjelaskan keadaan (bukan hanya warna)."""
    tanda = "✓" if keadaan == "selesai" else str(nomor)
    atribut = ' aria-current="step"' if keadaan == "sekarang" else (' class="by-belum"' if keadaan == "belum" else "")
    sr = {"selesai": COPY_SR_SELESAI, "sekarang": COPY_SR_SEKARANG}.get(keadaan, "")
    sr_html = f'<span class="ceria-sr">{_e(sr)}</span>' if sr else ""
    small = f"<small>{_e(kecil)}</small>" if kecil else ""
    return (f'<li{atribut}><span class="by-bulat" aria-hidden="true">{_e(tanda)}</span>'
            f"<span>{_e(teks)}{sr_html}{small}</span></li>")


def _waktu_wib(waktu_utc: str) -> datetime:
    return datetime.strptime(waktu_utc, FORMAT_WAKTU_LEDGER) + timedelta(hours=WIB_JAM)


def tanggal_jam_wib(waktu_utc: str) -> str:
    """Waktu ledger (UTC naif) sebagai '3 Des 2026, 09.00 WIB' untuk kalimat batas bayar."""
    waktu = _waktu_wib(waktu_utc)
    return f"{waktu.day} {BULAN_PENDEK[waktu.month - 1]} {waktu.year}, {waktu:%H.%M} WIB"


def jam_pendek_wib(waktu_utc: str) -> str:
    """Waktu ledger (UTC naif) sebagai '30 Nov, 09.12 WIB' (tanpa tahun) untuk daftar tahap."""
    waktu = _waktu_wib(waktu_utc)
    return f"{waktu.day} {BULAN_PENDEK[waktu.month - 1]}, {waktu:%H.%M} WIB"


def _gabung(*bagian: str) -> str:
    return " · ".join(b for b in bagian if b)


def _jam(baku: str) -> str:
    return jam_pendek_wib(baku) if baku else ""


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
    nada, teks = COPY_BATAS_LENCANA if p.batas_unggah else COPY_LENCANA[p.tahap]
    kepala = f'<div class="by-kepala-k"><h2>{_e(p.produk)}</h2><span class="by-chip by-chip-{nada}">{_e(teks)}</span></div>'
    return _kartu(kepala + _daftar_tahap(p))


def _info_tahap(p: Pembayaran) -> str:
    if p.tahap == TAHAP_PERIKSA:
        sisa = COPY_MENUNGGU[len(COPY_MENUNGGU_JUDUL):].lstrip()
        return _info("teal", f"<b>{_e(COPY_MENUNGGU_JUDUL)}</b> {_e(sisa)}")
    if p.tahap == TAHAP_TOLAK:
        alasan = f" {_e(COPY_ALASAN)} <strong>{_e(p.alasan_tolak)}</strong>." if p.alasan_tolak else ""
        return _info("kuning", f"<b>{_e(COPY_DITOLAK_JUDUL)}</b>{alasan} {_e(COPY_DITOLAK)}")
    return ""


def _tombol_cek() -> str:
    """Muat ulang alamat yang sedang dibuka (href kosong = dokumen ini, tanpa POST ulang): semua jalur bayar PRG ke GET."""
    return f'<a class="ceria-tombol by-tombol" href="">{_e(COPY_TOMBOL_CEK)}</a>'


def _tombol_ortu(p: Pembayaran) -> str:
    teks, href = p.tujuan_ortu
    return f'<a class="by-tombol-garis" href="{_href(href)}">{_e(teks)}</a>'


def _sukses(p: Pembayaran) -> str:
    judul, ket = p.lunas
    if not judul:
        return ""
    sub = f'<p class="lg-kecil">{_e(ket)}</p>' if ket else ""
    return f'<div class="by-sukses"><span class="by-sukses-ikon" aria-hidden="true">{_IKON_CEK_BESAR}</span><h2>{_e(judul)}</h2>{sub}</div>'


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


def _kartu_batas(p: Pembayaran) -> str:
    """Kartu kuning batas unggah (mockup Pembayaran 8 Des 2026, layar 5): tanpa kotak unggah, tim yang membantu."""
    alasan = " " + COPY_BATAS_ALASAN % p.alasan_tolak if p.alasan_tolak else ""
    teks = f"{COPY_BATAS_ISI}{alasan} {COPY_BATAS_HUBUNGI}"
    return C.kartu_status("kuning", COPY_BATAS_LABEL, COPY_BATAS_JUDUL, f"<p>{_e(teks)}</p>", level=2)


def _kartu_selesai(p: Pembayaran) -> str:
    nada, teks = p.info
    return C.kartu_status(nada, p.label_selesai or teks, p.produk, f"<p>{_e(teks)}</p>", level=2)


def _bagian_bayar(p: Pembayaran) -> str:
    return _kartu_produk(p) + _kartu_tagihan(p) + _info_produk(p) + _kartu_bayar(p, dengan_lalu=True)


def isi(p: Pembayaran) -> str:
    """HTML isi halaman Pembayaran (tanpa bingkai) sesuai tahap; diawali penanda tersembunyi `KELAS_PENANDA`."""
    kepala = f'<span class="{KELAS_PENANDA}" hidden></span>' + _untuk(p)
    if p.batas_unggah and p.tahap == TAHAP_BAYAR:
        return kepala + _kartu_produk(p) + _kartu_tagihan(p) + _kartu_batas(p) + _tombol_ortu(p)
    if p.batas_unggah and p.tahap == TAHAP_TOLAK:
        return kepala + _kartu_status(p) + _kartu_batas(p) + _tombol_ortu(p)
    if p.tahap == TAHAP_BAYAR:
        return kepala + _bagian_bayar(p) + _tautan(p)
    if p.tahap == TAHAP_TOLAK:
        return kepala + _kartu_status(p) + _info_tahap(p) + _kartu_bayar(p, dengan_lalu=False)
    if p.tahap == TAHAP_PERIKSA:
        return kepala + _kartu_status(p) + _info_tahap(p) + _tombol_cek() + _tombol_ortu(p)
    if p.tahap == TAHAP_LUNAS:
        status = _kartu_status(p) if p.daftar_tahap_lunas else ""
        return kepala + _sukses(p) + status + _tombol_lunas(p) + _tautan(p)
    aksi = _form_tagihan(p.form_tagihan) if p.form_tagihan is not None else ""  # mis. buka waktu bayar baru (Peta)
    return kepala + _kartu_selesai(p) + _kartu_produk(p) + aksi + _tautan(p)
