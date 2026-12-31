"""Halaman akun orang tua: buat/ganti PIN, beranda, dan layar kembali dari mode anak. Murni render, tanpa DB.

Mockup "Akun orang tua" (24 Des 2026), layar 2, 4, 5, dan 6. Layar kembali tidak pernah memuat nomor WhatsApp,
nama akun, atau nama orang tua, dan tidak ada isian PIN/sandi yang dipantulkan balik.
"""
from __future__ import annotations

import html
from typing import Optional, Sequence

import brand
import design_tokens as T
from murid_shell import bungkus_murid, kepala_murid, tombol_keluar, topbar_murid
from orang_tua_pintu import href_wa_admin
from orang_tua_style import GAYA_ORTU
from style_stitch import gaya_stitch
import tka_asal
from teacher_style import SKRIP_MATA_SANDI

RUTE_BERANDA = "/orang-tua"
RUTE_PIN = "/orang-tua/pin"
RUTE_SELESAI_DAFTAR = "/orang-tua/selesai-daftar"  # halaman antara sesudah daftar dari iklan
JEDA_LANJUT_MS = 1500
RUTE_KUNCI = "/orang-tua/kunci"
RUTE_ANAK = "/orang-tua/anak/%d"
RUTE_MULAI = RUTE_ANAK + "/mulai"
RUTE_LOGIN = RUTE_ANAK + "/login"
RUTE_TAMBAH = "/orang-tua/anak/tambah"
RUTE_SANDI = "/orang-tua/sandi"
RUTE_EMAIL = "/orang-tua/email"
RUTE_BAHAN_TKA = "/tka/bahan"

# Tombol beranda anak dalam mode anak (layar 5); memakai gaya tautan garis yang sama dengan "Untuk Ayah/Bunda".
TOMBOL_PANGGIL = ('<p class="ortu-tautan-baris-st"><a class="ortu-tautan-st" href="%s">'
                  'Selesai, panggil Ayah/Bunda</a></p>') % RUTE_KUNCI

KEPERLUAN_TANPA_ANAK = "Akun saya belum berisi anak"
JUDUL_KUNCI = "Halaman Ayah/Bunda"
GALAT_SANDI = ("Sandi belum cocok", "Periksa lagi sandi akun Ayah/Bunda.")
GALAT_LAJU = ("Terlalu banyak percobaan", "Coba lagi 15 menit lagi.")
_JUDUL_TERKUNCI = "PIN terkunci"
_TEKS_TERKUNCI = "Sudah 5 kali salah. Buka dengan sandi akun Ayah/Bunda."
_TEKS_SANDI_DIGANTI = "Sandi akun sudah diganti. Buka dengan sandi yang baru."
_ATRIBUT_PIN = 'inputmode="numeric" pattern="[0-9]{4}" maxlength="4" autocomplete="off"'
_ATRIBUT_SANDI = 'autocomplete="current-password"'

GAYA_AKUN_ORTU = f"""
.aot-isi {{ display: grid; gap: {T.SP_4}; padding-bottom: {T.SP_5}; }}
.aot-sapa {{ display: grid; justify-items: center; gap: {T.SP_2}; text-align: center; }}
.aot-isi h1 {{ margin: 0; font: 800 {T.UKURAN_BAGIAN_STITCH}/1.2 {T.FONT_HEADLINE}; color: {T.TEKS_JUDUL}; }}
.aot-sapa p {{ margin: 0; font-size: {T.UKURAN_TEKS_BANTUAN}; line-height: 1.5; color: {T.TEKS_VARIAN}; }}
.aot-orang {{ display: flex; align-items: center; gap: {T.SP_3}; }}
.aot-orang i {{ display: grid; place-items: center; width: {T.TARGET_SENTUH}; height: {T.TARGET_SENTUH}; border-radius: 50%;
  background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA}; font: 800 {T.UKURAN_BADAN_LAYAR}/1 {T.FONT_HEADLINE}; }}
.aot-orang b {{ display: block; color: {T.TEKS_JUDUL}; }}
.aot-orang small {{ color: {T.TEKS_VARIAN}; font-size: {T.UKURAN_TEKS_META}; }}
.aot-petunjuk {{ margin: 0; font-size: {T.UKURAN_TEKS_META}; line-height: 1.5; color: {T.TEKS_VARIAN}; }}
.aot-banner {{ display: grid; gap: {T.SP_1}; padding: {T.SP_3} {T.SP_4}; border-radius: {T.RADIUS_KARTU};
  background: {T.LATAR_GALAT}; color: {T.TEKS_GALAT}; border: {T.TEBAL_GARIS} solid {T.BORDER_GALAT};
  font-size: {T.UKURAN_TEKS_BANTUAN}; }}
.aot-banner p {{ margin: 0; }}
.aot-banner.kunci {{ background: {T.ANAK_PERHATIAN_LATAR}; color: {T.ANAK_PERHATIAN_TEKS}; border-color: {T.AKSEN_MURID_AMBER}; }}
.aot-polos {{ display: flex; align-items: center; justify-content: center; min-height: {T.TARGET_SENTUH};
  color: {T.AKSEN_TEAL_TUA}; font: 700 {T.UKURAN_TEKS_LABEL}/1.4 {T.FONT_HEADLINE}; text-decoration: none; }}
button.aot-polos {{ width: 100%; border: 0; background: none; cursor: pointer; }}
.aot-polos:focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}
.aot-form {{ display: grid; }}
.aot-dua {{ display: grid; grid-template-columns: 1fr 1fr; gap: {T.SP_3}; }}
.aot-tiga {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: {T.SP_2}; }}
.aot-lipat > summary {{ min-height: {T.TARGET_SENTUH}; display: flex; align-items: center; justify-content: center;
  color: {T.AKSEN_TEAL_TUA}; font-weight: 700; cursor: pointer; }}
"""


def _e(teks) -> str:
    return html.escape(str(teks), quote=True)


def _dokumen(judul: str, isi: str, topbar_kanan: str = "", gaya: str = "") -> bytes:
    return (
        '<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="robots" content="noindex, nofollow">'
        f'<title>{_e(brand.judul(judul))}</title>{brand.tag_kepala()}'
        f'{kepala_murid(gaya_stitch() + GAYA_ORTU + GAYA_AKUN_ORTU + gaya)}</head><body class="st">'
        + bungkus_murid(topbar_murid(topbar_kanan) + '<main class="murid-kanvas-st aot-isi">' + isi + '</main>')
        + f'<script>{SKRIP_MATA_SANDI}</script></body></html>'
    ).encode("utf-8")


def _sapa(pose: str, judul: str, sub: str = "") -> str:
    teks = f"<p>{_e(sub)}</p>" if sub else ""
    return f'<div class="aot-sapa">{brand.maskot(pose, 96)}<h1>{_e(judul)}</h1>{teks}</div>'


def _medan(nama: str, label: str, atribut: str) -> str:
    return (f'<div class="masuk-field-st"><label for="aot-{nama}">{_e(label)}</label>'
            f'<input type="password" id="aot-{nama}" name="{nama}" {atribut} required></div>')


def _tombol(teks: str, varian: str = "koral", atribut: str = "") -> str:
    return f'<button type="submit" class="ortu-tombol-st ortu-tombol-{varian}-st"{atribut}>{_e(teks)}</button>'


def _banner(judul: str, teks: str, kelas: str = "") -> str:
    tambahan = f" {kelas}" if kelas else ""
    return f'<div class="aot-banner{tambahan}" role="alert"><p><b>{_e(judul)}</b></p><p>{_e(teks)}</p></div>'


def _galat(teks: str) -> str:
    return f'<p class="ortu-galat-st" role="alert">{_e(teks)}</p>' if teks else ""


def rute_pin(dari_tka: bool = False) -> str:
    """Alamat form PIN; `dari_tka` membawa penanda asal TKA."""
    return tka_asal.tandai(RUTE_PIN) if dari_tka else RUTE_PIN


def galat_pin_salah(sisa: int) -> tuple:
    return ("PIN belum cocok", "Masih ada %d kesempatan sebelum PIN terkunci." % sisa)


def halaman_pin_baru(nama_anak: Optional[str], galat: str = "", tka: bool = False,
                     dari_tka: bool = False) -> bytes:
    """Buat PIN pertama. `nama_anak` hanya bila tepat satu anak; itu yang memunculkan tombol mulai.

    `tka` = tombol itu membuka bahan TKA, bukan cek anak. `dari_tka` menyimpan penanda asal di form.
    """
    sebutan = nama_anak or "anak"
    label = "Simpan, buka bahan TKA" if tka else "Simpan, mulai cek " + sebutan
    mulai = _tombol(label, atribut=' name="aksi" value="mulai"') if nama_anak else ""
    nanti = ('<button type="submit" class="aot-polos">Simpan, lihat beranda dulu</button>' if nama_anak
             else _tombol("Simpan, lihat beranda dulu"))
    isi = (
        _sapa("merayakan", "Buat PIN Ayah/Bunda",
              "PIN ini dipakai untuk kembali ke halaman Ayah/Bunda setelah %s selesai belajar." % sebutan)
        + _galat(galat)
        + f'<form method="post" action="{RUTE_PIN}" class="ortu-kartu-st">'
        + (tka_asal.bidang() if dari_tka else "")
        + _medan("pin", "PIN 4 angka", _ATRIBUT_PIN) + _medan("pin_ulang", "Ulangi PIN", _ATRIBUT_PIN)
        + f'<p class="aot-petunjuk">Hindari tanggal lahir atau angka yang mudah ditebak {_e(sebutan)}.</p>'
        + mulai + nanti + "</form>"
    )
    return _dokumen("Buat PIN", isi)


def halaman_selesai_daftar(skrip_kejadian: str, dari_tka: bool = False) -> bytes:
    """Tanpa nama, nomor, id akun, atau data anak. Lanjut sendiri ke PIN, juga bila `skrip_kejadian` diblokir."""
    tujuan = rute_pin(dari_tka)
    lanjut = f"<script>setTimeout(function(){{window.location.replace('{tujuan}')}},{JEDA_LANJUT_MS});</script>"
    isi = (
        _sapa("merayakan", "Akun Bunda sudah jadi",
              "Satu langkah lagi: buat PIN supaya halaman Bunda tertutup saat anak belajar.")
        + f'<a class="ortu-tombol-st ortu-tombol-koral-st" href="{tujuan}">Buat PIN</a>'
        + skrip_kejadian + lanjut
    )
    return _dokumen("Akun sudah jadi", isi)


def halaman_ganti_pin(galat: str = "") -> bytes:
    """PIN sudah ada: hanya form ganti, wajib sandi akun."""
    isi = (
        _sapa("gembok", "Ganti PIN Ayah/Bunda", "Masukkan PIN baru dan sandi akun Ayah/Bunda.")
        + _galat(galat)
        + f'<form method="post" action="{RUTE_PIN}" class="ortu-kartu-st">'
        + _medan("pin", "PIN baru 4 angka", _ATRIBUT_PIN) + _medan("pin_ulang", "Ulangi PIN baru", _ATRIBUT_PIN)
        + _medan("sandi", "Sandi akun Ayah/Bunda", _ATRIBUT_SANDI)
        + _tombol("Simpan PIN baru") + "</form>"
        + f'<a class="aot-polos" href="{RUTE_BERANDA}">Kembali ke beranda</a>'
    )
    return _dokumen("Ganti PIN", isi)


def _kartu_anak(siswa_id: int, nama: str, kelas: Optional[int]) -> str:
    huruf = nama.strip()[:1].upper()
    label = "<small>Kelas %d</small>" % kelas if type(kelas) is int else ""
    return (
        '<section class="ortu-kartu-st">'
        f'<div class="aot-orang"><i aria-hidden="true">{_e(huruf)}</i><div><b>{_e(nama)}</b>{label}</div></div>'
        f'<form method="post" action="{RUTE_MULAI % siswa_id}">{_tombol("Mulai belajar")}</form>'
        f'<a class="aot-polos" href="{RUTE_ANAK % siswa_id}">Hasil dan laporan</a>'
        f'<a class="aot-polos" href="{RUTE_LOGIN % siswa_id}">Login anak di HP sendiri</a></section>'
    )


def _tanpa_anak(url_dukungan: str) -> str:
    tautan = (f'<a class="aot-polos" href="{_e(href_wa_admin(url_dukungan, KEPERLUAN_TANPA_ANAK))}" rel="noopener noreferrer">Hubungi lewat WhatsApp</a>'
              if url_dukungan else "")
    return ('<section class="ortu-kartu-st"><p>Belum ada anak di akun ini. Hubungi tim Jagomat.</p>'
            f'{tautan}</section>')


def _kartu_tka() -> str:
    return ('<section class="ortu-kartu-st">'
            f'<a class="ortu-tombol-st ortu-tombol-garis-st" href="{RUTE_BAHAN_TKA}">Bahan TKA kelas 6</a></section>')


def _kartu_email(tombol: str) -> str:
    """Ajakan mengisi atau mengonfirmasi email; sengaja tanpa alamat."""
    return ('<section class="ortu-kartu-st"><h2>Terima kabar lewat email</h2><p>Tagihan, masa paket, dan jadwal les.</p>'
            f'<a class="ortu-tombol-st ortu-tombol-garis-st" href="{RUTE_EMAIL}">{_e(tombol)}</a></section>')


def halaman_beranda(anak: Sequence, url_dukungan: str = "", tka: bool = False, ajakan_email: str = "") -> bytes:
    """Satu kartu per anak (`siswa_id`, `nama`, `kelas_sekolah`); hanya aksi yang rutenya sudah ada.

    `tka` menambah kartu ke bahan TKA; False = halaman sama persis seperti tanpa fitur itu.
    `ajakan_email` = tulisan tombol kartu ajakan email; "" = tanpa kartu.
    """
    kartu = "".join(_kartu_anak(a.siswa_id, a.nama, a.kelas_sekolah) for a in anak) or _tanpa_anak(url_dukungan)
    isi = ("<h1>Siapa yang belajar hari ini?</h1>" + kartu + (_kartu_tka() if tka else "")
           + (_kartu_email(ajakan_email) if ajakan_email else "")
           + f'<a class="ortu-tombol-st ortu-tombol-garis-st" href="{RUTE_TAMBAH}">Tambah anak</a>'
           + f'<div class="aot-tiga"><a class="aot-polos" href="{RUTE_PIN}">Ganti PIN</a>'
           + f'<a class="aot-polos" href="{RUTE_SANDI}">Ganti sandi</a>'
           + f'<a class="aot-polos" href="{RUTE_EMAIL}">Email</a></div>')
    return _dokumen("Beranda Ayah/Bunda", isi, tombol_keluar())


def _form_pin() -> str:
    return (f'<form method="post" action="{RUTE_KUNCI}" class="ortu-kartu-st">'
            + _medan("pin", "PIN 4 angka", _ATRIBUT_PIN) + _tombol("Buka") + "</form>")


def _form_sandi(terbuka: bool) -> str:
    keadaan = " open" if terbuka else ""
    return (f'<details{keadaan} class="aot-lipat"><summary>Buka dengan sandi akun</summary>'
            f'<form method="post" action="{RUTE_KUNCI}" class="ortu-kartu-st">'
            + _medan("sandi", "Sandi akun Ayah/Bunda", _ATRIBUT_SANDI) + _tombol("Buka dengan sandi", "garis")
            + "</form></details>")


def halaman_kunci(*, galat: Optional[tuple] = None, terkunci: bool = False, buka_sandi: bool = False,
                  sandi_diganti: bool = False) -> bytes:
    """Layar 6: kembali dari mode anak. Terkunci atau sandi akun sudah diganti = isian PIN hilang, tinggal sandi."""
    teks_terkunci = _TEKS_SANDI_DIGANTI if sandi_diganti else _TEKS_TERKUNCI
    terkunci = terkunci or sandi_diganti
    sub = "" if terkunci else "Masukkan PIN untuk melanjutkan."
    isi = (
        _sapa("gembok", JUDUL_KUNCI, sub)
        + (_banner(*galat) if galat else "")
        + (_banner(_JUDUL_TERKUNCI, teks_terkunci, "kunci") if terkunci else _form_pin())
        + _form_sandi(terkunci or buka_sandi)
        + '<a class="aot-polos" href="/murid">Kembali belajar</a>'
    )
    return _dokumen(JUDUL_KUNCI, isi)


def _halaman_keluar_dulu(teks: str) -> bytes:
    isi = (
        _sapa("gembok", JUDUL_KUNCI, teks)
        + f'<form method="post" action="/keluar" class="ortu-kartu-st">{_tombol("Keluar")}</form>'
        + '<a class="aot-polos" href="/murid">Kembali belajar</a>'
    )
    return _dokumen(JUDUL_KUNCI, isi)


def halaman_kunci_biasa() -> bytes:
    """Anak masuk dengan loginnya sendiri: PIN tidak berlaku di sini."""
    return _halaman_keluar_dulu(
        "Untuk membuka halaman Ayah/Bunda, keluar dulu lalu masuk dengan sandi akun Ayah/Bunda.")


def halaman_tidak_berlaku() -> bytes:
    """Mode anak yang sambungan atau akun orang tuanya sudah tidak berlaku."""
    return _halaman_keluar_dulu(
        "Halaman ini tidak bisa dibuka dari sini. Keluar dulu, lalu masuk dengan sandi akun Ayah/Bunda.")
