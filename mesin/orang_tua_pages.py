"""Render halaman orang tua di akun murid: form PIN tirai dan isi baca-saja.

Murni render (tanpa DB). Satu-satunya token (form pesan Peta) dibuat lapisan HTTP dan hanya diteruskan.
Pakai ulang blok hasil cek (`cek_pages`), renderer laporan Guru (`parent_report_page.isi_laporan`), dan teks status pesanan (`pesanan_pages.COPY_STATUS`). Tanpa JS baru:
satu-satunya skrip modul ini adalah `SKRIP_MATA_SANDI` yang sudah disetujui (toggle mata untuk PIN). Kartu Persiapan lomba
yang diteruskan lapisan HTTP bisa membawa `SKRIP_BANTU_AI` (tombol salin pertanyaan, hanya bila sakelar
`ortu_bantu_ai_aktif` hidup; lihat `orang_tua_bantu_ai`).

DILARANG di halaman ini: kunci jawaban, malrule, kode diagnosis, pembahasan soal, dan kontak orang tua
(nomor WhatsApp tidak pernah dirender; hanya kalimat bahwa perubahan lewat tim). Cek: skor dan kategori boleh.
"""
from __future__ import annotations

import html
from datetime import datetime, timedelta
from typing import Optional

import brand
import cek_gratis_skor
import cek_pages
import format_tanggal
import guru_pertemuan_aturan as aturan
import guru_tugas_aturan
import harian_langganan_pages
import kelas_pages
import laporan_perkembangan
import orang_tua_kartu_les as kartu_les
import orang_tua_peta_kartu as kartu_peta
import orang_tua_pintu as pintu
import ortu_ikon
import paket_belajar_katalog as katalog
import riwayat_pembayaran
import topik_awam
import playful_components as C
import parent_report_page
import pesanan_dasar
import pesanan_pages
import pesanan_transfer_pages
import pesanan_voucher_pages
import peta_laporan_ortu_pages
from funnel_style import GAYA_FUNNEL
from murid_shell import PANAH_KEMBALI, aksi_topbar, bungkus_murid, kepala_murid, slot_tumpuk, teks_topbar, topbar_murid
from orang_tua_style import GAYA_ORTU, RUTE
from orang_tua_style_mockup import GAYA_ORTU_MOCKUP
from parent_report_page import GAYA_LO
from peta_style_laporan_v2 import GAYA_PETA_V2
from peta_style_laporan_v3 import GAYA_PETA_V3
from peta_style_laporan_v4 import GAYA_PETA_V4
from playful_style import GAYA_CERIA
from purna import VOUCHER_AKTIF
from style_stitch import gaya_stitch
from teacher_style import SKRIP_MATA_SANDI

RUTE_PIN = RUTE + "/pin"
RUTE_ATUR = RUTE_PIN + "/atur"
RUTE_HAPUS = RUTE_PIN + "/hapus"
RUTE_PETA = RUTE + "/peta"
RUTE_PAKET = kelas_pages.RUTE_PILIH  # pintu "Lihat kelas" kartu kecil sebelum bayar (jalur A): langsung ke pilih paket
RUTE_PILIH_KELOMPOK = kelas_pages.RUTE  # F4: pilih kelompok/jadwal dari kartu paket (daftar paket anak)

COPY_JUDUL = "Halaman Ayah/Bunda"
COPY_ALIS = "UNTUK AYAH/BUNDA"
COPY_LABEL_TOPBAR = "Halaman orang tua"
COPY_SAPAAN = "Halo, Ayah/Bunda"
COPY_RINGKASAN_ANAK = "Ringkasan belajar %s"
COPY_RINGKASAN_UMUM = "Ringkasan belajar anak"
COPY_DIBUKA_AKUN = "Dibuka dari akun %s"
COPY_KALIMAT = (
    "Halaman ini untuk Ayah/Bunda. Nomor WhatsApp untuk tagihan hanya bisa diubah lewat tim Jagomat."
)
COPY_CEK_JUDUL = "Hasil cek kemampuan"
COPY_CEK_BELUM = "Cek kemampuan belum dikerjakan."
COPY_CEK_BELUM_SELESAI = "Cek kemampuan belum selesai dikerjakan."
COPY_CEK_LANJUT = "Lanjutkan cek"
COPY_CEK_MULAI = "Mulai cek kemampuan"
COPY_CEK_SAMBUT = ("Cek kemampuan belum dikerjakan. Mulai cek singkat supaya Ayah/Bunda tahu materi mana "
                   "yang perlu dilatih lebih dulu.")
RUTE_BERANDA_ANAK = "/murid#judul-cek-murid"  # kartu cek ada di beranda; tombolnya POST, jadi tautan mengarah ke kartu
COPY_LAPORAN_JUDUL = "Laporan dari Guru"
COPY_LAPORAN_KOSONG = "Belum ada laporan dari Guru."
COPY_PESANAN_JUDUL = "Peta Kemampuan"
COPY_PESANAN_LANGKAH = "Langkah berikutnya"
COPY_PESANAN_HARGA_SUB = "Bukan langganan. Tidak ada tagihan bulan depan."
# Harfiah dari funnel_pages.COPY_PEMBATALAN_BUTIR (kalimat pertama); jangan diringkas.
COPY_PESANAN_TIDAK_KEMBALI = (
    "Laporan langsung terbit setelah pembayaran terverifikasi, jadi pembayaran tidak dapat dikembalikan."
)
COPY_PESANAN_BAYAR = "Buka Peta Kemampuan · %s"
COPY_PESANAN_BAYAR_ULANG = "Bayar ulang · %s"
COPY_LENCANA_DITOLAK = "Bukti ditolak"
COPY_PESANAN_LIHAT_STATUS = "Lihat status pembayaran"
COPY_PESANAN_LUNAS_TERBIT = "Lunas · laporan terbit"
COPY_BUKA_LAPORAN = "Buka laporan lengkap"
COPY_DAFTAR_KELAS = "Daftar kelas"
# Status yang tidak meminta pembeli membayar lagi: kalimat dari `COPY_STATUS` dipakai apa adanya (butir QA #1).
STATUS_PESANAN_TANPA_TINDAKAN = frozenset((
    pesanan_pages.STATUS_MENUNGGU_VERIFIKASI, pesanan_pages.STATUS_PERLU_DIPERIKSA, pesanan_pages.STATUS_DIREFUND,
))
# Belum lunas dan masih menunggu tindakan pembeli: kartu gelap "Buka Peta Kemampuan" dengan lencana statusnya.
STATUS_PESANAN_BUTUH_BAYAR = frozenset((
    pesanan_pages.STATUS_BELUM_BAYAR, pesanan_pages.STATUS_KEDALUWARSA, pesanan_pages.STATUS_DITOLAK,
))
# Kalimat status ikut tampil di kartu gelap; kalimat "belum bayar" memuat instruksi QRIS dan tidak ikut.
STATUS_PESANAN_KALIMAT_KARTU = frozenset((pesanan_pages.STATUS_KEDALUWARSA, pesanan_pages.STATUS_DITOLAK))
COPY_PESANAN_TERBIT = "Pembayaran diterima. Laporan Peta Kemampuan sudah tersedia."
COPY_PESANAN_DISIAPKAN = "Pembayaran diterima. Laporan sedang disiapkan."
COPY_PETA_BELUM_TERSEDIA = "Laporan Peta Kemampuan belum tersedia."
COPY_KEMBALI_ORTU = "Kembali ke Halaman Ayah/Bunda"
COPY_KEHADIRAN_JUDUL = "Kehadiran dan jurnal"
COPY_URUTAN_JUDUL = "Urutan belajar %s"
COPY_URUTAN_PERTAMA = "Fokus pertama"
COPY_URUTAN_BERIKUTNYA = "Berikutnya"
BATAS_URUTAN = 6
COPY_TUGAS_JUDUL = "Tugas dari Guru"
COPY_TUGAS_HITUNG = "%d dari %d selesai"
COPY_TENGGAT = "Tenggat %s"
COPY_LEWAT_TENGGAT = "Lewat tenggat"
COPY_BELUM_DIKERJAKAN = "Belum dikerjakan"
COPY_SELESAI = "Selesai · %d dari %d benar"
COPY_TOPIK = "Topik: %s"
COPY_BELUM_DICATAT = "Belum dicatat"
STATUS_HADIR_TAMPIL = {"hadir": "Hadir", "izin": "Izin", "tidak_hadir": "Tidak hadir"}
HARI_SINGKAT = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")
PEMISAH_WAKTU = " · "
COPY_PIN_MASUK_JUDUL = "Masukkan PIN"
COPY_PIN_MASUK_TEKS = "Halaman ini ditutup dengan PIN. Masukkan 4 angka PIN Ayah/Bunda untuk membukanya."
COPY_KONSULTASI_JUDUL = "Konsultasi 20 menit dengan Guru"
COPY_KONSULTASI_ISI = ("Sudah termasuk dalam Peta Kemampuan. Untuk mengatur waktunya, chat tim Jagomat lewat WhatsApp "
                       "dan sebutkan nama anak serta hari yang cocok.")
COPY_KONSULTASI_TOMBOL = "Atur waktu lewat WhatsApp"
COPY_PIN_LUPA = "Lupa PIN? Hubungi admin Jagomat lewat WhatsApp. Admin bisa menghapus PIN, lalu Ayah/Bunda memasang PIN baru."
COPY_PIN_SALAH = "PIN belum cocok. Coba lagi."
COPY_PIN_DIBLOKIR = "Coba lagi beberapa menit lagi."
COPY_PIN_PERLU_BUKA = "Masukkan PIN dulu, ya."
COPY_PIN_TIDAK_SAH = "PIN harus 4 angka, dan isian ulangnya harus sama."
COPY_KONFIRMASI_WAJIB = "Centang konfirmasi dulu untuk menghapus PIN."
COPY_PIN_KARTU = "PIN halaman Ayah/Bunda"
COPY_PIN_STATUS_ADA = "Sudah dipasang"
COPY_PIN_STATUS_TIDAK_ADA = "Belum dipasang"
COPY_PIN_ADA = "PIN sudah dipasang. Halaman ini tertutup sampai PIN dimasukkan."
COPY_PIN_TIDAK_ADA = "Belum ada PIN. Siapa pun yang memegang akun anak bisa membuka halaman ini."
COPY_PIN_CATATAN = "PIN ini penutup halaman, bukan pengaman data."
COPY_KONFIRMASI_HAPUS = "Saya yakin ingin menghapus PIN. Setelah itu halaman ini terbuka tanpa PIN."
KABAR = {
    "pin-dipasang": "PIN sudah disimpan.",
    "pin-dihapus": "PIN sudah dihapus.",
}

_ATRIBUT_PIN = ' inputmode="numeric" pattern="[0-9]{4}" maxlength="4" autocomplete="off" required'


def _e(teks) -> str:
    return html.escape(str(teks), quote=True)


def _field_pin(id_, label, nama) -> str:
    return (
        '<div class="masuk-field-st">'
        f'<label for="{id_}">{_e(label)}</label>'
        f'<input type="password" id="{id_}" name="{nama}"{_ATRIBUT_PIN}></div>'
    )


def _tombol(teks, varian: str = "") -> str:
    """Tombol kirim; `varian` "koral" (CTA utama) atau "garis" (sekunder) mengikuti mockup Halaman Orang Tua O8."""
    tambahan = f" ortu-tombol-{varian}-st" if varian else ""
    return f'<button type="submit" class="ortu-tombol-st{tambahan}">{_e(teks)}</button>'


def _pesan(kabar: str, galat: str) -> str:
    teks = KABAR.get(kabar, "")
    kabar_html = f'<p class="ortu-kabar-st" role="status">{_e(teks)}</p>' if teks else ""
    galat_html = f'<p class="ortu-galat-st" role="alert">{_e(galat)}</p>' if galat else ""
    return kabar_html + galat_html


def _kepala() -> str:
    return (
        '<header class="ortu-kepala-st">'
        f'<p class="editorial-alis-st">{_e(COPY_ALIS)}</p><h1 id="judul-ortu">{_e(COPY_JUDUL)}</h1>'
        f'<p>{_e(COPY_KALIMAT)}</p></header>'
    )


def _kanan_topbar(kembali_href: str, kembali_label: str, kembali: bool, sub: str = "") -> str:
    """Slot kanan topbar (mockup): label "Halaman orang tua" di atas tautan Kembali.

    Jalur tautan (tanpa Kembali) menampilkan `sub` ("Nama · Kelas N", mockup layar 1B/5) bila diberikan.
    """
    if kembali:
        aksi = aksi_topbar(kembali_href, kembali_label, PANAH_KEMBALI)
    else:
        aksi = teks_topbar(sub) if sub else ""
    return slot_tumpuk(COPY_LABEL_TOPBAR, aksi)


def _sub_topbar_tautan(data) -> str:
    """"Nama · Kelas N" untuk topbar jalur tautan; tanpa kelas = nama saja; tanpa nama = kosong."""
    nama = data.nama_anak or ""
    kelas = getattr(data, "kelas", None)
    return f"{nama} · Kelas {kelas}" if nama and type(kelas) is int else nama


def _dokumen(badan: str, ceria: bool = False, *, kembali_href: str = "/murid", kembali_label: str = "Kembali",
             judul: str = COPY_JUDUL, kembali: bool = True, sub_topbar: str = "") -> bytes:
    css = (gaya_stitch() + GAYA_FUNNEL + GAYA_LO + GAYA_ORTU + GAYA_PETA_V2 + GAYA_PETA_V3
           + GAYA_PETA_V4 + ((GAYA_CERIA + GAYA_ORTU_MOCKUP) if ceria else ""))
    topbar = topbar_murid(_kanan_topbar(kembali_href, kembali_label, kembali, sub_topbar))
    return (
        '<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="robots" content="noindex, nofollow">'
        f'<title>{_e(brand.judul(judul))}</title>{brand.tag_kepala()}{kepala_murid(css)}</head>'
        f'<body class="st">{bungkus_murid(topbar + "<main id=utama class=murid-kanvas-st>" + badan + "</main>")}'
        f'<script>{SKRIP_MATA_SANDI}</script></body></html>'
    ).encode("utf-8")


def halaman_pin(galat: str = "", *, aksi: str = RUTE_PIN, token_form: Optional[str] = None,
                kembali: bool = True) -> bytes:
    """Form PIN saja (tirai tertutup): tanpa satu pun data anak.

    Bawaan = akun murid (`RUTE_PIN`). Jalur tautan `/ortu/<token>` memberi `aksi` = jalur tautan itu sendiri dan
    `token_form` (CSRF `tirai_tautan`) karena tidak ada sesi login.
    """
    tersembunyi = ('<input type="hidden" name="token" value="%s">' % _e(token_form)) if token_form else ""
    form = (
        f'<form method="post" action="{_e(aksi)}">{tersembunyi}{_field_pin("pin", "PIN Ayah/Bunda", "pin")}'
        f'{_tombol("Buka halaman", "koral")}</form>'
    )
    maskot = brand.maskot("gembok", 96, kelas="ortu-pin-maskot-st")
    badan = (
        '<div class="funnel-alur-st">' + _kepala() + _pesan("", galat)
        + f'<section class="ortu-kartu-st" id="ortu-pin-masuk">{maskot}<h2>{_e(COPY_PIN_MASUK_JUDUL)}</h2>'
        f'<p>{_e(COPY_PIN_MASUK_TEKS)}</p>{form}<p class="ortu-kecil-st">{_e(COPY_PIN_LUPA)}</p></section></div>'
    )
    return _dokumen(badan, kembali=kembali)


def _tautan_lanjut_cek(*, baca_saja: bool = False, nomor_wa: str = "") -> str:
    return pintu.tautan_akun(RUTE_BERANDA_ANAK, COPY_CEK_LANJUT, baca_saja=baca_saja, nomor_wa=nomor_wa,
                             gaya="ortu-tombol-st ortu-tombol-pinggir-st")


def _kartu_sambutan_cek(*, baca_saja: bool = False, nomor_wa: str = "") -> str:
    """Keadaan kosong (K4 1 Des 2026): kartu sambutan dengan satu CTA "Mulai cek kemampuan".

    Menggantikan paragraf polos + tombol "Lanjutkan cek" saat anak belum pernah mulai cek kemampuan.
    Tanpa maskot sendiri (keputusan Pemilik 17 Des 2026): pita sapaan di atasnya sudah membawa maskot menyapa.
    """
    tombol = pintu.tautan_akun(RUTE_BERANDA_ANAK, COPY_CEK_MULAI, baca_saja=baca_saja, nomor_wa=nomor_wa,
                               gaya="ortu-tombol-st")
    return (f'<section class="ortu-kartu-st ortu-sambutan-st" id="ortu-hasil-cek">'
            f'<h2>{_e(COPY_CEK_JUDUL)}</h2><p>{_e(COPY_CEK_SAMBUT)}</p>{tombol}</section>')


def _blok_cek(hasil: dict, nama_anak: str, *, baca_saja: bool = False, nomor_wa: str = "") -> str:
    if hasil["status"] == "belum_mulai":
        return _kartu_sambutan_cek(baca_saja=baca_saja, nomor_wa=nomor_wa)
    if hasil["status"] != "selesai":
        isi = f'<p>{_e(COPY_CEK_BELUM_SELESAI)}</p>' + _tautan_lanjut_cek(baca_saja=baca_saja, nomor_wa=nomor_wa)
    else:
        isi = (
            cek_pages._blok_kepala_hasil(hasil, nama_anak, None)
            + '<section class="funnel-ringkasan-st" aria-labelledby="judul-ringkasan">'
            '<h3 class="funnel-sub-judul-st" id="judul-ringkasan">Ringkasan awal</h3>'
            f'{cek_pages._blok_ringkasan(hasil["ringkasan"])}</section>'
        )
    return (f'<section class="ortu-kartu-st ortu-hasil-st" id="ortu-hasil-cek"><h2>{_e(COPY_CEK_JUDUL)}</h2>'
            f'{isi}</section>')


def _kartu_laporan_kosong(bermaskot: bool = True) -> str:
    """Kartu sabar: satu kalimat. Maskot membaca hanya bila layar tidak menampilkan kartu sambutan cek (layar kosong tetap ringkas)."""
    maskot = brand.maskot("membaca", C.UKURAN_MASKOT_BICARA, kelas="ceria-maskot") if bermaskot else ""
    return (f'<section class="ortu-kartu-st ortu-kosong-st" id="ortu-laporan">{maskot}'
            f'<h2>{_e(COPY_LAPORAN_JUDUL)}</h2><p>{_e(COPY_LAPORAN_KOSONG)}</p></section>')


def _blok_laporan(laporan, bermaskot: bool = True) -> str:
    if laporan is None:
        return _kartu_laporan_kosong(bermaskot)
    isi = parent_report_page.isi_laporan(
        nama=laporan["nama"], isi=laporan["isi"], catatan=laporan["catatan"], guru=laporan["guru"],
        periode=laporan["periode"], diterbitkan=laporan["diterbitkan"], judul_tag="h3",
        tanpa_batas_berlaku=True,
    )
    return f'<section class="ortu-kartu-st" id="ortu-laporan"><h2>{_e(COPY_LAPORAN_JUDUL)}</h2>{isi}</section>'


def _sudah_terbit(laporan_terbit: bool, purna) -> bool:
    return laporan_terbit or (purna is not None and purna.terbit is not None)


def _teks_lunas(terbit: bool) -> str:
    """Kalimat lunas: laporan sudah tersedia, atau sedang disiapkan (tanpa kata Guru)."""
    return COPY_PESANAN_TERBIT if terbit else COPY_PESANAN_DISIAPKAN


def _potongan_aktif(nominal_bayar, purna) -> Optional[int]:
    """Nominal potongan bila benar-benar aktif (nominal Peta terbaca DAN voucher aktif); selain itu None."""
    if nominal_bayar is None or purna is None or purna.voucher != VOUCHER_AKTIF:
        return None
    return int(nominal_bayar)


def _opsi_guru(harga_kelas: dict) -> list:
    return [{"kode": p.kode, "nama": p.nama, "harga": harga_kelas.get(p.kode), "kuota": p.kuota,
             "menit_teks": "%d × %d menit" % (p.pertemuan, p.menit)} for p in katalog.DAFTAR_PAKET]


def _kartu_lunas(purna, laporan_terbit: bool, tautan_paket: bool, harga_kelas: dict, nominal_bayar, *,
                 nama_anak: str = "", peta=None, paket_aktif=None, href_peta: str = RUTE_PETA,
                 baca_saja: bool = False, nomor_wa: str = "", kartu_les_tampil: bool = False) -> str:
    """Setelah lunas (Usulan A): kartu putih Peta (lencana, fokus pertama, buka laporan) lalu, bila tautan paket aktif,
    kartu navy "Belajar dengan guru" dengan harga kelas setelah potongan atau ringkasan kelas aktif.

    Ikut mockup peta-kemampuan-harga.html (keputusan 8 Des 2026): tidak ada tautan "Lihat potongan" ke halaman
    Pembayaran; baris janji laporan hanya selama laporan belum terbit (termasuk kalimat maaf bila terlambat).

    `kartu_les_tampil` (mockup 3 Des): kartu les sudah memuat paket aktif, jadi ringkasan "Kelas sedang diikuti" tidak
    diulang di sini; paket lunas yang masih punya tombol pilih (`pilih`) tetap tampil."""
    terbit = _sudah_terbit(laporan_terbit, purna)
    lencana = COPY_PESANAN_LUNAS_TERBIT if terbit else pesanan_pages.COPY_STATUS[pesanan_pages.STATUS_SUDAH_DIBAYAR][0]
    urutan = kartu_peta.fokus(peta)
    fokus = kartu_peta.kalimat_fokus(urutan)
    tunggu = not terbit and not fokus   # mockup Halaman Orang Tua O9: kalimat tunggu laporan di kotak amber berikon jam
    teks_lunas = (f'<p class="ortu-tunggu-laporan-st">{ortu_ikon.ubin("jam", "amber")}<span>{_e(_teks_lunas(terbit))}</span></p>'
                  if tunggu else f'<p>{_e(_teks_lunas(terbit))}</p>')
    isi = C.lencana(lencana, "hijau") + (f'<p class="ortu-fokus-st">{_e(fokus)}</p>' if fokus else teks_lunas)
    if purna is not None and not terbit:  # mockup 8 Des: setelah terbit lencana sudah cukup, tanpa tautan Pembayaran
        isi += f'<p>{_e(pesanan_voucher_pages.teks_janji(purna))}</p>'
    if laporan_terbit:
        isi += (f'<a class="ortu-tombol-st ortu-tombol-pinggir-st" href="{_e(href_peta)}">'
                f'{_e(COPY_BUKA_LAPORAN)} &rarr;</a>')
    judul = COPY_PESANAN_JUDUL + (" " + nama_anak if nama_anak else "")
    kelas_tunggu = " ortu-pesanan-tunggu-st" if tunggu else ""
    kartu = (f'<section class="ortu-kartu-st ortu-pesanan-st{kelas_tunggu}" id="ortu-pesanan"><h2>{_e(judul)}</h2>'
             f'{isi}</section>')
    ganda = (kartu_les_tampil and paket_aktif is not None and "pilih" not in paket_aktif
             and not paket_aktif.get("tambahan"))
    if tautan_paket and not ganda:
        kartu += kartu_peta.kartu_belajar_guru(
            nama_anak=nama_anak, urutan=urutan, opsi=_opsi_guru(harga_kelas),
            potongan=_potongan_aktif(nominal_bayar, purna), rupiah=pesanan_transfer_pages.rupiah,
            href_ringkasan=kelas_pages.RUTE_RINGKASAN,
            teks_tombol=COPY_DAFTAR_KELAS, paket_aktif=paket_aktif, baca_saja=baca_saja, nomor_wa=nomor_wa)
    return kartu


def _blok_laporan_lama(laporan, status_pesanan, bermaskot: bool = True) -> str:
    """Laporan Guru jalur lama. Kartu kosong tidak tampil bagi pesanan lunas (laporan Peta tanpa Guru)."""
    if laporan is None and status_pesanan == pesanan_pages.STATUS_SUDAH_DIBAYAR:
        return ""
    return _blok_laporan(laporan, bermaskot)


def _lencana_kalimat(status, ditolak_lewat: bool) -> tuple:
    """(lencana, kalimat) kartu gelap. Ditolak (dan kedaluwarsa setelah ditolak) koral; lainnya kuning."""
    if not status:
        return "", ""
    if status == pesanan_pages.STATUS_KEDALUWARSA and ditolak_lewat:
        return (C.lencana(COPY_LENCANA_DITOLAK, "koral"),
                f'<p>{_e(pesanan_pages.COPY_STATUS_DITOLAK_LEWAT[1])}</p>')
    nada = "koral" if status == pesanan_pages.STATUS_DITOLAK else "kuning"
    kalimat = f'<p>{_e(pesanan_pages.COPY_STATUS[status][1])}</p>' if status in STATUS_PESANAN_KALIMAT_KARTU else ""
    return C.lencana(pesanan_pages.COPY_STATUS[status][0], nada), kalimat


def _kartu_sebelum_bayar(status, nama_anak: str = "", hasil=None, token_pesan: Optional[str] = None, *,
                         baca_saja: bool = False, nomor_wa: str = "", ditolak_lewat: bool = False,
                         paket_aktif=None) -> str:
    """Sebelum bayar (Usulan A): kartu gelap, harga sekali bayar, dan SATU tombol ke pesanan (tanpa tautan lain).

    `status` None untuk pembeli tanpa pesanan; untuk pesanan belum bayar, kedaluwarsa, atau ditolak, lencana
    statusnya ikut tampil, dan kalimat status ikut tampil untuk kedaluwarsa dan ditolak. `token_pesan` (hanya tanpa
    pesanan, dari sesi akun anak): tombol jadi form POST langsung ke pesan, lalu Pembayaran; None = tautan GET.
    `paket_aktif` (F1): paket kelas aktif walau Peta belum dibeli; diteruskan ke kartu, jalur ikut bercentang.
    """
    lencana, kalimat = _lencana_kalimat(status, ditolak_lewat)
    harga = pesanan_transfer_pages.rupiah(pesanan_dasar.RUPIAH_PAKET)
    hasil = hasil or {}
    perlu = (hasil.get("ringkasan") or {}).get("perlu") or []
    teks_hasil = kartu_peta.kalimat_hasil(hasil, topik_awam.dari_nama_lama(perlu[0]) if perlu else None)
    return kartu_peta.kartu_sebelum_bayar(
        nama_anak=nama_anak, kalimat=teks_hasil, harga=harga, href=_href_pesanan(),
        teks_tombol=(COPY_PESANAN_BAYAR_ULANG if ditolak_lewat else COPY_PESANAN_BAYAR) % harga,
        judul=COPY_PESANAN_JUDUL, harga_sub=COPY_PESANAN_HARGA_SUB,
        tidak_kembali=COPY_PESANAN_TIDAK_KEMBALI, lencana_html=lencana, status_html=kalimat,
        token=token_pesan, aksi_pesan=_href_pesan(), baca_saja=baca_saja, nomor_wa=nomor_wa,
        paket_aktif=paket_aktif)


def _kartu_status_tanpa_bayar(status: str, *, baca_saja: bool = False, nomor_wa: str = "") -> str:
    """Status yang tidak meminta pembeli membayar lagi (QA #1): lencana kuning, kalimat status, satu tautan status."""
    judul, kalimat = pesanan_pages.COPY_STATUS[status]
    return (f'<section class="ortu-kartu-st ortu-pesanan-st" id="ortu-pesanan"><h2>{_e(COPY_PESANAN_JUDUL)}</h2>'
            f'{C.lencana(judul, "kuning")}<p>{_e(kalimat)}</p>{_tautan_bayar(COPY_PESANAN_LIHAT_STATUS, baca_saja=baca_saja, nomor_wa=nomor_wa)}</section>')


def _blok_pesanan(status, cek_selesai: bool, purna=None, laporan_terbit: bool = False, *,
                  tautan_paket: bool = False, harga_kelas=None, nominal_bayar=None, nama_anak: str = "",
                  hasil=None, peta=None, paket_aktif=None, href_peta: str = RUTE_PETA,
                  token_pesan: Optional[str] = None, baca_saja: bool = False, nomor_wa: str = "",
                  ditolak_lewat: bool = False, kartu_les_tampil: bool = False) -> str:
    """Kartu Peta Kemampuan di halaman orang tua (F1): sebelum bayar (gelap), setelah lunas (A2), atau status.

    `laporan_terbit`: True bila laporan Peta anak sudah terbit (`data.peta` ada); tautan "Buka laporan lengkap" ikut.
    `purna` (`KeadaanPurna` atau None): janji terbit dan tautan rincian deposit bila ada.
    `tautan_paket`: blok pilihan kelas di kartu lunas hanya bila sakelar paket aktif.
    `paket_aktif` (F1): sebelum bayar, langkah Kelas ikut bercentang dan butir potongan Peta disembunyikan (D1).
    `harga_kelas` dan `nominal_bayar`: lihat `_kartu_lunas`; None berarti tanpa angka dan tanpa kalimat potongan.

    Tanpa pesanan dan cek belum selesai, kartu tidak tampil. Pesanan menunggu pemeriksaan tidak ditawari bayar lagi.
    """
    if status == pesanan_pages.STATUS_SUDAH_DIBAYAR:
        return _kartu_lunas(purna, laporan_terbit, tautan_paket, harga_kelas or {}, nominal_bayar,
                            nama_anak=nama_anak, peta=peta, paket_aktif=paket_aktif, href_peta=href_peta,
                            baca_saja=baca_saja, nomor_wa=nomor_wa, kartu_les_tampil=kartu_les_tampil)
    if status in STATUS_PESANAN_TANPA_TINDAKAN:
        return _kartu_status_tanpa_bayar(status, baca_saja=baca_saja, nomor_wa=nomor_wa)
    if status in STATUS_PESANAN_BUTUH_BAYAR:
        return _kartu_sebelum_bayar(status, nama_anak, hasil, baca_saja=baca_saja, nomor_wa=nomor_wa,
                                    ditolak_lewat=ditolak_lewat, paket_aktif=paket_aktif)
    if cek_selesai:
        return _kartu_sebelum_bayar(None, nama_anak, hasil, token_pesan, baca_saja=baca_saja, nomor_wa=nomor_wa,
                                    paket_aktif=paket_aktif)
    return ""


def _href_pesanan() -> str:
    import pesanan_permukaan
    return pesanan_permukaan.RUTE_MURID.status


def _href_pesan() -> str:
    import pesanan_permukaan
    return pesanan_permukaan.RUTE_MURID.pesan


def _tautan_bayar(teks: str, *, baca_saja: bool = False, nomor_wa: str = "") -> str:
    return pintu.tautan_akun(_href_pesanan(), teks, baca_saja=baca_saja, nomor_wa=nomor_wa,
                             gaya="ortu-tombol-st ortu-tombol-pinggir-st")


def _waktu_ramah(mulai_utc: str) -> str:
    """Waktu baku UTC jadwal sebagai 'Sen, 30 Nov 2026 · 15.00' (WIB)."""
    waktu = datetime.strptime(mulai_utc, aturan.FORMAT_WAKTU) + timedelta(hours=pesanan_transfer_pages.WIB_JAM)
    return f"{HARI_SINGKAT[waktu.weekday()]}, {format_tanggal.tanggal_pendek(waktu.date())}{PEMISAH_WAKTU}{waktu:%H.%M}"


def _baris_kehadiran(item: dict) -> str:
    hadir = item.get("hadir")
    status = STATUS_HADIR_TAMPIL.get(hadir, COPY_BELUM_DICATAT)
    kelas = "ortu-ok-st" if hadir == "hadir" else ("ortu-belum-st" if hadir == "tidak_hadir" else "")
    topik = f"<p>{_e(COPY_TOPIK % item['topik'])}</p>" if item.get("topik") else ""
    return f'<li class="{kelas}"><b>{_e(_waktu_ramah(item["mulai"]))}</b><p>{_e(status)}</p>{topik}</li>'


def _blok_kehadiran(riwayat: list) -> str:
    if not riwayat:
        return ""
    baris = "".join(_baris_kehadiran(item) for item in riwayat)
    return (f'<section class="ortu-kartu-st" id="ortu-kehadiran"><h2>{_e(COPY_KEHADIRAN_JUDUL)}</h2>'
            f'<ul class="ortu-daftar-st ortu-daftar-hadir-st">{baris}</ul></section>')


def _baris_tugas(item: dict) -> str:
    tenggat = (f"<p>{_e(COPY_TENGGAT % format_tanggal.tanggal_dari_teks(item['tenggat']))}</p>"
               if item.get("tenggat") else "")
    if item["selesai"]:
        status, lewat, kelas = COPY_SELESAI % (item["benar"], item["total"]), "", "ortu-ok-st"
    else:
        status = COPY_BELUM_DIKERJAKAN
        terlewat = item["status_tenggat"] == guru_tugas_aturan.TENGGAT_LEWAT
        lewat = f"<p>{_e(COPY_LEWAT_TENGGAT)}</p>" if terlewat else ""
        kelas = "ortu-belum-st" if terlewat else ""
    return f'<li class="{kelas}"><b>{_e(item["topik"])}</b>{tenggat}{lewat}<p>{_e(status)}</p></li>'


def _blok_tugas(tugas: list) -> str:
    if not tugas:
        return ""
    baris = "".join(_baris_tugas(item) for item in tugas)
    selesai = sum(1 for item in tugas if item["selesai"])
    chip = f'<span class="ortu-chip-st">{_e(COPY_TUGAS_HITUNG % (selesai, len(tugas)))}</span>'
    return (f'<section class="ortu-kartu-st" id="ortu-tugas"><div class="ortu-kepala-k-st">'
            f'<h2>{_e(COPY_TUGAS_JUDUL)}</h2>{chip}</div><ul class="ortu-daftar-st ortu-daftar-tugas-st">{baris}</ul></section>')


def _blok_guru(guru) -> str:
    """Kehadiran/jurnal dan tugas dari Guru (`orang_tua_guru.kumpulkan_guru`). Kosong bila `guru` None atau kedua daftar kosong."""
    if not guru:
        return ""
    return _blok_kehadiran(guru.get("kehadiran") or []) + _blok_tugas(guru.get("tugas") or [])


def _blok_harian(ringkas, xp=None, ajakan: str = "") -> str:
    """Kartu ringkasan Latihan Harian (F4) + baris XP/Level bila ada; kosong bila sakelar mati (`ringkas` None).

    `ajakan` = isi ajakan "tanpa batas" yang digabung ke kartu yang sama saat keadaan kosong (K4).
    """
    if ringkas is None:
        return ""
    import harian_pages
    return harian_pages.blok_orang_tua(ringkas, xp, ajakan)


def _gabung_harian_tanpa_batas(data) -> bool:
    """True bila kartu langganan hanyalah ajakan "tanpa batas" dan kartu Latihan Harian tampil.

    K4 (1 Des 2026): dua kartu berjudul "Latihan Harian" digabung jadi satu; ajakan ikut di kartu ringkasan
    (keadaan kosong maupun sudah berlatih). Anak les atau yang sudah berlangganan tidak digabung: kartunya lain.
    """
    return data.harian is not None and harian_langganan_pages.tanpa_batas_belum(data.langganan)


def _blok_urutan(peta, nama_anak: str) -> str:
    """Urutan materi dari laporan Peta terbit (mockup 30 Nov 2026): nomor bulat, materi pertama ditandai "Fokus pertama".

    Hanya memakai `perlu_dilatih` dari laporan Peta yang sudah ada; tanpa laporan Peta, kartu tidak tampil. Tidak
    menyebut "sedang dilatih": app tidak punya data materi yang sedang dikerjakan guru. Tanpa tautan laporan: kartu
    Peta sudah punya "Buka laporan lengkap" ke tujuan yang sama (temuan uji 9 Des 2026).
    """
    urutan = kartu_peta.fokus(peta)[:BATAS_URUTAN]
    if not urutan:
        return ""
    baris = "".join(
        f'<li><span class="ortu-nomor-st">{nomor}</span><span>{_e(materi)}</span>'
        f'<span class="ortu-chip-st{" ortu-chip-biru-st" if nomor == 1 else ""}">'
        f'{_e(COPY_URUTAN_PERTAMA if nomor == 1 else COPY_URUTAN_BERIKUTNYA)}</span></li>'
        for nomor, materi in enumerate(urutan, 1))
    judul = COPY_URUTAN_JUDUL % (nama_anak or "anak")
    return f'<section class="ortu-kartu-st" id="ortu-urutan"><h2>{_e(judul)}</h2><ol class="ortu-urut-st">{baris}</ol></section>'


def _form_atur(ada_pin: bool) -> str:
    return (
        f'<form method="post" action="{RUTE_ATUR}">'
        + _field_pin("pin-baru", "PIN baru (4 angka)", "pin") + _field_pin("pin-ulang", "Ulangi PIN", "pin_ulang")
        + _tombol("Ganti PIN" if ada_pin else "Pasang PIN", "garis") + "</form>"
    )


def _form_hapus() -> str:
    return (
        f'<form method="post" action="{RUTE_HAPUS}">'
        '<label class="ortu-konfirmasi-st"><input type="checkbox" name="konfirmasi" value="1" required>'
        f'<span>{_e(COPY_KONFIRMASI_HAPUS)}</span></label>{_tombol("Hapus PIN")}</form>'
    )


def _blok_pin(ada_pin: bool, terbuka: bool = False) -> str:
    """PIN dilipat dalam `<details>` native; `terbuka` membuka lipatan (umpan balik PIN terlihat). Form tak berubah."""
    status = COPY_PIN_ADA if ada_pin else COPY_PIN_TIDAK_ADA
    lencana = C.lencana(COPY_PIN_STATUS_ADA if ada_pin else COPY_PIN_STATUS_TIDAK_ADA, "hijau" if ada_pin else "kuning")
    forms = _form_atur(ada_pin) + (_form_hapus() if ada_pin else "")
    buka = " open" if terbuka else ""
    return (f'<details class="ortu-pin-st" id="ortu-pin"{buka}><summary><span>{_e(COPY_PIN_KARTU)}</span>{lencana}</summary>'
            f'<div class="ortu-pin-isi-st"><p>{_e(status)}</p>{forms}</div></details>')


def _hero_ringkasan(nama_anak: str, kode: Optional[str] = None) -> str:
    """Sapaan "Halo, Ayah/Bunda" di pita teal muda dengan maskot (mockup 30 Nov 2026) + nama anak (+ kode murid bila ada).

    Tiga angka Latihan Harian tidak lagi di sini: mereka tampil sebagai ubin di kartu Latihan Harian (`harian_pages`).
    """
    ringkasan = COPY_RINGKASAN_ANAK % nama_anak if nama_anak else COPY_RINGKASAN_UMUM
    kode_html = f'<p class="ortu-kode-murid-st">Kode murid: <strong>{_e(kode)}</strong></p>' if kode else ""
    isi = (f'<p class="ceria-alis-hero">{_e(COPY_ALIS)}</p>'
           f'<h1 id="judul-ortu" class="ortu-judul-hero-st">{_e(COPY_SAPAAN)}</h1><p>{_e(ringkasan)}</p>{kode_html}')
    maskot = brand.maskot("menyapa", 96, kelas="ortu-sapa-maskot-st")
    return f'<div class="ortu-sapa-st">{maskot}{C.hero(isi)}</div>'


def _kode_di_peta(data) -> str:
    """K-C: baris kode murid tepat di atas laporan Peta terbit (berkas Peta tidak diubah); tanpa laporan/kode = ""."""
    kode = getattr(data, "kode_murid", None)
    if not kode or not getattr(data, "peta", None):
        return ""
    return f'<p class="ortu-kaki-st">Kode murid untuk laporan ini: <strong>{_e(kode)}</strong></p>'


def _kartu_konsultasi(nomor_wa: str = "", kode_murid=None) -> str:
    """Cara mengatur konsultasi yang termasuk dalam Peta (uji 28 Des 2026). Di luar blok Peta: tidak ikut cetak, PDF, atau panel guru.
    `nomor_wa` = URL wa.me dukungan; kosong = kalimat tanpa tautan."""
    tombol = (f'<a class="ortu-tombol-st ortu-tombol-pinggir-st" href="{_e(kartu_les.href_wa_konsultasi(nomor_wa, kode_murid))}" target="_blank" '
              f'rel="noopener noreferrer">{_e(COPY_KONSULTASI_TOMBOL)}</a>') if nomor_wa else ""
    return (f'<section class="ortu-kartu-st" id="ortu-konsultasi"><h2>{_e(COPY_KONSULTASI_JUDUL)}</h2>'
            f'<p>{_e(COPY_KONSULTASI_ISI)}</p>{tombol}</section>')


def _kaki() -> str:
    return (f'<p class="ortu-kaki-st">{_e(COPY_PIN_CATATAN)}</p><p class="ortu-kaki-st">{_e(COPY_KALIMAT)}</p>')


def _kartu_kelas_ortu(data, tautan_paket: bool, paket_aktif=None, *, baca_saja: bool = False, nomor_wa: str = "",
                      kartu_les_tampil: bool = False) -> str:
    """Kartu kelas lama hanya bila belum lunas; setelah lunas, blok kelas di kartu Peta (A2) jadi pintunya.
    Paket aktif walau Peta belum dibeli (F4) memakai kartu kelas aktif, bukan ajakan beli kelas.
    `kartu_les_tampil` (kartu les sudah memuat paket aktif, mockup 3 Des) membuang kartu ganda; paket yang
    masih punya tombol pilih (`pilih`) tetap tampil."""
    lunas = data.status_pesanan == pesanan_pages.STATUS_SUDAH_DIBAYAR
    if not tautan_paket or lunas:
        return ""
    if paket_aktif is not None:
        if kartu_les_tampil and "pilih" not in paket_aktif and not paket_aktif.get("tambahan"):
            return ""
        return kartu_peta.kartu_paket_aktif(nama_anak=data.nama_anak, urutan=(), paket_aktif=paket_aktif,
                                            dengan_jalur=False, baca_saja=baca_saja, nomor_wa=nomor_wa)
    return kartu_peta.kartu_kelas_kecil(RUTE_PAKET, pesanan_transfer_pages.rupiah(pesanan_dasar.RUPIAH_PAKET),
                                        baca_saja=baca_saja, nomor_wa=nomor_wa)


def _ringkas_masa_tagihan(masa_paket, tagihan_paket, kode: Optional[str] = None) -> Optional[dict]:
    """Ringkasan paket aktif dari masa atau tagihan (butir #14); `kode` membatasi ke satu paket (F4)."""
    for masa in masa_paket or ():
        cocok = kode is None or masa.kode_paket == kode
        if cocok and masa.status in (kelas_pages.km.STATUS_AKTIF, kelas_pages.km.STATUS_SEGERA):
            return {"nama": masa.nama, "rincian": f"Aktif sampai {kelas_pages._tanggal(masa.berakhir)}"}
    for tagihan in tagihan_paket or ():
        cocok = kode is None or tagihan.kode_paket == kode
        if cocok and tagihan.status == katalog.STATUS_AKTIF:
            rincian = f"Aktif mulai {kelas_pages._tanggal(tagihan.mulai)}" if tagihan.mulai else "Paket sudah aktif"
            return {"nama": tagihan.nama, "rincian": rincian}
    return None


def _daftar_belum(belum_pilih) -> tuple:
    """`belum_pilih` boleh satu kode (str), urutan kode, atau None; hasil selalu tuple kode."""
    if belum_pilih is None:
        return ()
    return (belum_pilih,) if isinstance(belum_pilih, str) else tuple(belum_pilih)


def _kode_aktif(masa_paket, tagihan_paket, belum: tuple) -> tuple:
    """Kode paket aktif unik: belum berpenempatan dulu, lalu masa aktif/segera, lalu tagihan lunas (urutan lama)."""
    kode = list(belum)
    kode += [m.kode_paket for m in masa_paket or ()
             if m.status in (kelas_pages.km.STATUS_AKTIF, kelas_pages.km.STATUS_SEGERA)]
    kode += [t.kode_paket for t in tagihan_paket or () if t.status == katalog.STATUS_AKTIF]
    return tuple(dict.fromkeys(kode))


def _ringkas_paket(kode: str, masa_paket, tagihan_paket, belum: tuple) -> dict:
    """Ringkasan satu paket; paket lunas yang belum berpenempatan membawa tujuan tombol pilih (F4)."""
    ringkas = _ringkas_masa_tagihan(masa_paket, tagihan_paket, kode) or {"nama": katalog.ambil(kode).nama, "rincian": ""}
    return {**ringkas, "pilih": {"kode": kode, "href": RUTE_PILIH_KELOMPOK}} if kode in belum else ringkas


def _ringkas_les(les) -> dict:
    bagian = [f"{les.sesi_selesai} dari {les.total} sesi selesai"]
    if les.jadwal_rutin:
        bagian.append(les.jadwal_rutin)
    if les.kelompok:
        bagian.append(f"Kelompok {les.kelompok}")
    return {"nama": les.paket_nama, "rincian": " · ".join(bagian)}


def _paket_aktif(les, masa_paket, tagihan_paket, belum_pilih=None) -> Optional[dict]:
    """Ringkasan kelas yang sedang diikuti untuk kartu Belajar dengan guru (butir #14); None bila belum ada paket aktif.

    Paket utama + `lain` (paket aktif berikutnya, temuan uji 9 Des 2026: dua paket lunas harus tampil keduanya).
    Anak berpenempatan: paket les sudah tampil di kartu les, jadi ringkasan ini hanya memuat paket LAIN dengan
    penanda `tambahan`; tanpa paket lain, ringkasan les (kartu ganda dibuang pemanggil). `belum_pilih` (F4): kode paket
    lunas yang belum berpenempatan; ringkasannya membawa tujuan tombol pilih."""
    belum = _daftar_belum(belum_pilih)
    kode = [k for k in _kode_aktif(masa_paket, tagihan_paket, belum) if les is None or k != les.paket_kode]
    daftar = [_ringkas_paket(k, masa_paket, tagihan_paket, belum) for k in kode]
    if les is not None and not daftar:
        return _ringkas_les(les)
    if not daftar:
        return None
    utama = {**daftar[0], "tambahan": True} if les is not None else dict(daftar[0])
    return {**utama, "lain": tuple(daftar[1:])} if len(daftar) > 1 else utama


def _blok_les(data, les, catatan, pilihan_lain: bool, selesai=None, nomor_wa: str = "",
              baca_saja: bool = False) -> str:
    """Kartu les (Les berikutnya, paket, paket selesai, catatan); kosong bila gerbang paket mati (pemanggil memberi None)."""
    return kartu_les.blok(les, catatan, data.nama_anak, pilihan_lain=pilihan_lain, selesai=selesai,
                          nomor_wa=nomor_wa, kode_murid=getattr(data, "kode_murid", None), baca_saja=baca_saja,
                          kelas=data.kelas)


def halaman_peta(data, nomor_wa: str = "") -> bytes:
    """Halaman tersendiri untuk laporan Peta Kemampuan lengkap (`/murid/orang-tua/peta`)."""
    if data.peta is None:
        badan = (
            '<div class="funnel-alur-st">'
            f'<section class="ortu-kartu-st" id="ortu-peta-kosong"><h2>{_e(COPY_PESANAN_JUDUL)}</h2>'
            f'<p>{_e(COPY_PETA_BELUM_TERSEDIA)}</p>'
            f'<a class="ortu-tombol-st ortu-tombol-pinggir-st" href="{RUTE}">{_e(COPY_KEMBALI_ORTU)}</a>'
            '</section></div>'
        )
    else:
        badan = ('<div class="funnel-alur-st">' + _kode_di_peta(data) + peta_laporan_ortu_pages.blok_peta(data.peta)
                 + _kartu_konsultasi(nomor_wa, getattr(data, "kode_murid", None)) + "</div>")
    return _dokumen(badan, ceria=True, kembali_href=RUTE, judul=COPY_PESANAN_JUDUL)


def halaman_isi(data, ada_pin: Optional[bool], kabar: str = "", galat: str = "", *, tautan_paket: bool = False,
                masa_paket=(), tagihan_paket=(), pindah=None, kartu_kode: str = "", guru=None, harga_kelas=None,
                les=None, catatan=None, pilihan_lain: bool = False, perkembangan=None, selesai=None,
                riwayat=(), nomor_wa: str = "", sertakan_peta: bool = False, baca_saja: bool = False,
                dibuka_dari_akun: bool = False, token_pesan: Optional[str] = None,
                kartu_lomba_html: str = "", belum_pilih=None) -> bytes:
    """Isi halaman (tirai terbuka atau anak tanpa PIN); `data` = `orang_tua_data.DataOrangTua`.

    Urutan: banner perpanjang Latihan Harian, banner tagihan Latihan Harian belum dibayar, kartu tagihan paket belajar
    (hanya bila `tautan_paket`, isi `tagihan_paket`; empat keadaan mockup 30 Nov) lalu banner perpanjang paket,
    hero ringkasan, kartu les (`les`, `catatan`; hanya bila `tautan_paket`), kehadiran dan jurnal serta tugas dari Guru (`guru`, kosong bila tidak tampil; sesudah kartu les, mockup 3 Des), hasil cek, pesanan Peta, Peta lengkap (hanya bila `sertakan_peta` True, mis. jalur tautan), Latihan Harian, Persiapan lomba (`kartu_lomba_html`), Urutan belajar, langganan, kartu paket belajar (hanya bila `tautan_paket` dan belum lunas; lunas memakai blok kelas di kartu Peta), kartu kode anak untuk guru (`kartu_kode`, kosong bila tidak tampil), laporan Guru, riwayat pembayaran, PIN (lipat).

    `pilihan_lain`: di akun murid berisi tautan "Ganti ke Mini Class"/"Jeda atau berhenti"; di jalur tautan
    (`baca_saja=True`) hanya tautan WhatsApp admin, tanpa rute tulis. `dibuka_dari_akun` menambah penanda asal halaman.
    Saat belum ada latihan dan anak belum berlangganan, ajakan "tanpa batas" digabung ke kartu Latihan Harian sehingga
    tidak ada dua kartu berjudul sama (K4 1 Des 2026). `kartu_lomba_html` = kartu Persiapan lomba (kosong bila anak
    tidak ditugaskan atau jalur tautan); kartu ini hanya ada di isi halaman, jadi tertutup bersama tirai PIN.

    `ada_pin=None` (dibuka dari akun orang tua) menghilangkan blok dan catatan PIN tirai.
    `belum_pilih` (F4): kode (atau tuple kode) paket lunas yang belum berpenempatan; None = tanpa tombol pilih.
    """
    pin_terbuka = bool(KABAR.get(kabar) or galat)
    gabung_harian = _gabung_harian_tanpa_batas(data)
    ajakan_harian = (harian_langganan_pages.tombol_tanpa_batas(baca_saja=baca_saja, nomor_wa=nomor_wa)
                       if gabung_harian else "")
    sambutan_cek = data.hasil_cek.get("status") == "belum_mulai"
    banner_paket = (kelas_pages.banner_pindah(pindah, data.nama_anak)
                    + kelas_pages.kartu_tagihan(tagihan_paket, data.nama_anak, nomor_wa, baca_saja=baca_saja,
                                                kode_murid=getattr(data, "kode_murid", None))
                    + kelas_pages.banner_orang_tua(masa_paket, data.nama_anak, baca_saja=baca_saja, nomor_wa=nomor_wa)) if tautan_paket else ""
    bagian_les = _blok_les(data, les if tautan_paket else None, catatan if tautan_paket else None, pilihan_lain,
                           selesai if tautan_paket else None, nomor_wa, baca_saja)
    paket_aktif = _paket_aktif(les, masa_paket, tagihan_paket, belum_pilih) if tautan_paket else None
    tujuan_peta = f"#{peta_laporan_ortu_pages.ID_BLOK}" if sertakan_peta else RUTE_PETA
    blok_peta_isi = (_kode_di_peta(data) + peta_laporan_ortu_pages.blok_peta(data.peta)
                     + (_kartu_konsultasi(nomor_wa, getattr(data, "kode_murid", None)) if data.peta else "")) if sertakan_peta else ""
    badan = (
        '<div class="funnel-alur-st">' + _pesan(kabar, galat)
        + harian_langganan_pages.banner_orang_tua(data.langganan, data.nama_anak, baca_saja=baca_saja, nomor_wa=nomor_wa)
        + harian_langganan_pages.banner_tagihan(data.langganan, baca_saja=baca_saja, nomor_wa=nomor_wa)
        + banner_paket
        + ((f'<p class="ortu-kecil-st">{_e(COPY_DIBUKA_AKUN % data.nama_anak)}</p>')
           if dibuka_dari_akun and data.nama_anak else "")
        + _hero_ringkasan(data.nama_anak, getattr(data, "kode_murid", None))
        + bagian_les
        + _blok_guru(guru)
        + laporan_perkembangan.kartu_html(perkembangan, data.nama_anak, getattr(data, "kode_murid", None))
        + _blok_cek(data.hasil_cek, data.nama_anak, baca_saja=baca_saja, nomor_wa=nomor_wa)
        + _blok_pesanan(data.status_pesanan, data.hasil_cek.get("status") == "selesai", data.purna,
                        data.peta is not None, tautan_paket=tautan_paket, harga_kelas=harga_kelas,
                        nominal_bayar=data.nominal_bayar, nama_anak=data.nama_anak, hasil=data.hasil_cek,
                        peta=data.peta, paket_aktif=paket_aktif, href_peta=tujuan_peta, token_pesan=token_pesan,
                        baca_saja=baca_saja, nomor_wa=nomor_wa,
                        ditolak_lewat=getattr(data, "pesanan_ditolak_lewat", False),
                        kartu_les_tampil=tautan_paket and les is not None)
        + blok_peta_isi
        + _blok_harian(data.harian, getattr(data, "xp", None), ajakan_harian)
        + kartu_lomba_html
        + _blok_urutan(data.peta, data.nama_anak)
        + ("" if gabung_harian else harian_langganan_pages.kartu_orang_tua(data.langganan, baca_saja=baca_saja,
                                                                      nomor_wa=nomor_wa))
        + _kartu_kelas_ortu(data, tautan_paket, paket_aktif, baca_saja=baca_saja, nomor_wa=nomor_wa,
                            kartu_les_tampil=tautan_paket and les is not None)
        + kartu_kode + _blok_laporan_lama(data.laporan, data.status_pesanan, bermaskot=not sambutan_cek)
        + riwayat_pembayaran.kartu_html(list(riwayat), pesanan_transfer_pages.rupiah)
        + ("" if ada_pin is None else _blok_pin(ada_pin, pin_terbuka) + _kaki()) + "</div>"
    )
    return _dokumen(badan, ceria=True, kembali=not baca_saja,
                    sub_topbar=_sub_topbar_tautan(data) if baca_saja else "")
