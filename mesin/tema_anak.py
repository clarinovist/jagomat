"""Pilihan tampilan anak: Ikut HP / Terang / Gelap, disimpan di kuki `jagomat_tema` (bukan di DB, tanpa data anak).

Mode gelap halaman anak ditulis di dalam `@media screen and (prefers-color-scheme: dark)` (`gelap_dasar.MEDIA_GELAP`).
Pilihan Terang atau Gelap diterapkan dengan menukar kepala media itu di bagian `<head>` respons: "gelap" menjadi
`@media screen` (selalu berlaku di layar), "terang" menjadi `@media not all` (tidak pernah berlaku). "Ikut HP" tidak
mengubah apa pun. Isi `<body>` tidak pernah disentuh, jadi teks anak aman. Modul ini murni: tanpa DB, tanpa jaringan.
"""
from __future__ import annotations

from typing import Union

import design_tokens as T
import gelap_dasar

COOKIE = "jagomat_tema"
PILIHAN = ("sistem", "terang", "gelap")
ALAMAT = "/murid/tampilan"
TEMA_BAWAAN = "sistem"
UMUR_KUKI_DETIK = 31536000  # setahun

_LABEL = {"sistem": "Ikut HP", "terang": "Terang", "gelap": "Gelap"}
_PENGGANTI = {"gelap": "@media screen", "terang": "@media not all"}
_PENUTUP_HEAD = "</head>"
_BADAN_IKON = {
    "sistem": '<rect x="7" y="2.5" width="10" height="19" rx="2.5"/><path d="M11 18.5h2"/>',
    "terang": ('<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2'
               'M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/>'),
    "gelap": '<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/>',
}

Isi = Union[str, bytes]


def baca(header_cookie: Union[str, None]) -> str:
    """Tema dari header Cookie: "terang"/"gelap" bila sah, selain itu "sistem". Tidak pernah melempar."""
    for potongan in (header_cookie or "").split(";"):
        nama, sama, nilai = potongan.strip().partition("=")
        if sama and nama == COOKIE and nilai in _PENGGANTI:
            return nilai
    return TEMA_BAWAAN


def header_cookie(tema: str, https: bool) -> str:
    """Nilai header Set-Cookie untuk `tema`; "sistem" menghapus kuki. Nilai di luar PILIHAN: ValueError."""
    if tema not in PILIHAN:
        raise ValueError("tema tidak dikenal")
    if tema == TEMA_BAWAAN:
        return f"{COOKIE}=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"
    aman = "; Secure" if https else ""
    return f"{COOKIE}={tema}; Path=/; Max-Age={UMUR_KUKI_DETIK}; HttpOnly; SameSite=Lax{aman}"


def _ganti_di_kepala(isi: Isi, lama: Isi, baru: Isi, penutup: Isi) -> Isi:
    posisi = isi.find(penutup)
    if posisi < 0:
        return isi
    return isi[:posisi].replace(lama, baru) + isi[posisi:]


def terapkan(isi: Isi, tema: str) -> Isi:
    """Tukar kepala media gelap di `<head>` sesuai `tema`; "sistem" (atau tema asing) mengembalikan `isi` apa adanya.

    Mengikuti tipe pengirim (str atau bytes). Tanpa `</head>` (potongan halaman) tidak ada yang diubah.
    """
    pengganti = _PENGGANTI.get(tema)
    if pengganti is None:
        return isi
    if isinstance(isi, bytes):
        return _ganti_di_kepala(isi, gelap_dasar.MEDIA_GELAP.encode(), pengganti.encode(), _PENUTUP_HEAD.encode())
    return _ganti_di_kepala(isi, gelap_dasar.MEDIA_GELAP, pengganti, _PENUTUP_HEAD)


def _tombol(nilai: str, aktif: str) -> str:
    ikon = ('<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{_BADAN_IKON[nilai]}</svg>')
    tekan = "true" if nilai == aktif else "false"
    return (f'<button type="submit" name="tema" value="{nilai}" aria-pressed="{tekan}">'
            f'{ikon}<span>{_LABEL[nilai]}</span></button>')


def kontrol(tema: str) -> str:
    """Form tiga tombol "Ikut HP / Terang / Gelap" untuk beranda anak; `tema` yang aktif bertanda aria-pressed."""
    aktif = tema if tema in PILIHAN else TEMA_BAWAAN
    return (f'<form class="murid-tampilan-st" method="post" action="{ALAMAT}">'
            '<span class="murid-tampilan-label-st">Tampilan</span>'
            '<div class="murid-tampilan-pil-st" role="group" aria-label="Tampilan">'
            + "".join(_tombol(nilai, aktif) for nilai in PILIHAN) + '</div></form>')


_B = "body.st.murid-beranda-st"

GAYA_KONTROL = f"""
.murid-tampilan-st {{ display: grid; gap: {T.SP_2}; margin: {T.SP_5} 0 0; }}
.murid-tampilan-label-st {{ font: 700 {T.UKURAN_TEKS_LABEL}/1.3 {T.FONT_HEADLINE}; color: {T.ANAK_TEKS_REDUP}; }}
.murid-tampilan-pil-st {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: {T.SP_2}; }}
.murid-tampilan-pil-st button {{ display: flex; align-items: center; justify-content: center; gap: {T.SP_2};
  min-height: {T.TARGET_SENTUH}; padding: 0 {T.SP_2}; background: {T.LATAR_KARTU}; color: {T.ANAK_TEKS};
  border: {T.TEBAL_GARIS} solid {T.BORDER_KONTROL}; border-radius: {T.RADIUS_PIL}; font: 700 {T.UKURAN_TEKS_LABEL}/1.2 {T.FONT_HEADLINE}; cursor: pointer; }}
.murid-tampilan-pil-st button[aria-pressed="true"] {{ background: {T.ANAK_AKSEN_LATAR}; color: {T.AKSEN_TEAL_TUA};
  border-color: {T.AKSEN_TEAL_TUA}; }}
.murid-tampilan-pil-st button:focus-visible {{ outline: {T.TEBAL_FOKUS} solid {T.FOKUS_AKSEN}; outline-offset: 2px; }}
"""

GAYA_KONTROL_GELAP = gelap_dasar.media(f"""
  {_B} .murid-tampilan-label-st {{ color: {T.MALAM_REDUP}; }}
  {_B} .murid-tampilan-pil-st button {{ background: {T.MALAM_KARTU}; color: {T.MALAM_TEKS};
    border-color: {T.MALAM_BATAS_PILIHAN}; }}
  {_B} .murid-tampilan-pil-st button[aria-pressed="true"] {{ background: {T.MALAM_AKSEN_LATAR}; color: {T.MALAM_AKSEN};
    border-color: {T.MALAM_AKSEN}; }}
  {_B} .murid-tampilan-pil-st button:focus-visible {{ outline-color: {T.MALAM_FOKUS}; }}
""")
