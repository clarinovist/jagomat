"""Bingkai presentasional untuk pesan singkat; tanpa akses data atau routing."""

import html

import brand
import design_tokens as T
from font_lokal import tag_font_lokal, tanpa_impor_font_cdn
from murid_shell import bungkus_murid, kepala_murid, topbar_murid
from style_stitch import gaya_stitch


JUDUL_TIDAK_ADA = "404"

# Pintu Masuk F3 (mockup 3 Des 2026): teks ramah untuk "tidak ada" dan "perlu masuk". Isinya KONSTAN: tidak
# memuat alamat yang diminta, nama, atau apa pun per permintaan, jadi 404 "tidak ada" dan 404 "bukan milikmu"
# tetap identik byte per byte. Tautannya hanya ke halaman publik (/ dan /masuk), bukan kapabilitas baru.
ISI_TIDAK_ADA = (
    "<h1>Halamannya tidak ketemu</h1>"
    "<p>Alamatnya mungkin salah ketik, atau halamannya sudah tidak dipakai.</p>"
    '<p class="pesan-aksi-st"><a href="/">Ke beranda Jagomat</a></p>'
)
ISI_PERLU_MASUK = (
    "<h1>Masuk dulu, ya</h1>"
    "<p>Halaman ini hanya bisa dibuka setelah masuk dengan akunmu.</p>"
    '<p class="pesan-aksi-st"><a href="/masuk">Masuk</a></p>'
)
# Markup lama dari router -> isi baru. Pemetaan murni (masukan sama -> keluaran sama), jadi relasi
# identik/berbeda antar-jalur yang sudah dijaga test kepemilikan tidak berubah. Varian lain
# ("Sesi tidak ada", "Berkas hilang", dll.) sengaja dibiarkan apa adanya.
_ISI_KANONIS = {
    "<h1>Halaman tidak ada</h1>": ISI_TIDAK_ADA,
    "<h1>Halaman murid</h1>": ISI_PERLU_MASUK,
    '<h1>Perlu masuk</h1><p><a href="/masuk">Masuk</a> untuk melanjutkan.</p>': ISI_PERLU_MASUK,
}


def isi_kanonis(isi: str) -> str:
    """Isi baru untuk markup lama yang dikenal; selain itu `isi` dikembalikan apa adanya."""
    return _ISI_KANONIS.get(isi, isi)


def _hiasan(judul: str) -> str:
    """Maskot untuk semua halaman 404. Satu masukan -> satu body, jadi 404 'tak ada' dan 'bukan milikmu' tetap identik."""
    if judul != JUDUL_TIDAK_ADA:
        return ""
    return brand.maskot("bingung", 96, kelas="pesan-maskot-st")


def _catatan(isi: str, hiasan: str = "") -> str:
    return f"""<section class="pesan-catatan-st">
<p class="pesan-alis-st">CATATAN DARI {html.escape(T.NAMA_PRODUK.upper())}</p>
{hiasan}{isi}
</section>"""


def _topbar_pesan() -> str:
    """Lockup topbar guru (`st-topbar`) tanpa menu dan tanpa tautan: halaman pesan bisa anonim."""
    return (f'<header class="st-topbar"><span class="brand">{brand.mark("topbar")}'
            f'<span class="nama">{html.escape(T.NAMA_PRODUK)}</span></span></header>')


def halaman_pesan(judul: str, isi: str) -> bytes:
    """Bungkus markup tepercaya dari router tanpa mengubah pesan atau aksinya.

    ``isi`` sudah di-escape oleh pemanggil bila memuat nilai dinamis. Tidak
    menambah tautan selain isi kanonis (/ dan /masuk, publik): kapabilitas halaman token tetap terbatas.
    Input sama menghasilkan body identik, termasuk semua jalur 404.
    """
    return f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(brand.judul(judul))}</title>
{brand.tag_kepala()}{tag_font_lokal()}<style>{tanpa_impor_font_cdn(gaya_stitch())}</style></head>
<body class="st"><div class="bungkus-st shell-guru-st">{_topbar_pesan()}
<main class="pesan-editorial-st">{_catatan(isi_kanonis(isi), _hiasan(judul))}</main></div></body></html>""".encode()


def halaman_pesan_murid(judul: str, isi: str) -> bytes:
    """Varian `halaman_pesan` untuk jalur anak: shell murid (topbar bersama, font lokal).

    Slot kanan topbar sengaja kosong: tidak menambah tautan, jadi halaman token
    (`/mulai/<token>`) tidak pernah menautkan ke /murid. Input sama menghasilkan
    body identik, termasuk semua jalur 404.
    """
    return f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(brand.judul(judul))}</title>
{brand.tag_kepala()}{kepala_murid(gaya_stitch())}</head>
<body class="st">{bungkus_murid(topbar_murid() + '<main class="pesan-editorial-st">' + _catatan(isi_kanonis(isi), _hiasan(judul)) + '</main>')}</body></html>""".encode()
