"""Presentasi dukungan, pesan router, dan lembar tetap terpisah dari domain."""
from pathlib import Path
import hashlib
import re
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import design_tokens as T
import landing
import support_settings
import render
import web
from generator import buat_lembar
from print_style import GAYA_CETAK
from screen_style import GAYA_LAYAR
import support_pages
from support_pages import halaman_pesan, halaman_pesan_murid


@pytest.mark.parametrize('fungsi,kelas', [(landing.halaman_lupa_sandi, 'lupa-editorial-st'), (landing.halaman_kebijakan, 'privasi-editorial-st')])
def test_dukungan_publik_landmark_statis_dan_satu_masuk(fungsi, kelas):
    publik = support_settings.proyeksi_publik(support_settings.KonfigurasiDukungan(
        '082137111988', 'weekday_0900_1700_wib', 1, 3, 1, 1, 'sistem_uji'))
    isi = fungsi(dukungan=publik).decode()
    assert isi.count('<main ') == 1
    assert len(re.findall(r'<h1(?:>| )', isi)) == 1
    assert kelas in isi
    assert isi.count('href="/masuk"') == 1
    assert '<form' not in isi
    assert 'tidak pernah dikirim lewat email' in isi or 'Alamat email orang tua' in isi


def test_pesan_tidak_ada_kanonis_konstan_dan_hanya_tautan_publik():
    """Pintu Masuk F3: 404 lama dipetakan ke teks ramah yang konstan; satu-satunya aksi ke beranda publik."""
    import support_pages
    markup = '<h1>Halaman tidak ada</h1>'
    isi = halaman_pesan('404', markup)
    assert web._halaman is halaman_pesan
    assert isi == halaman_pesan('404', markup)
    assert support_pages.ISI_TIDAK_ADA.encode() in isi
    assert b'<main class="pesan-editorial-st">' in isi
    assert re.findall(rb'<a [^>]*>', isi) == [b'<a href="/">']
    assert b'<form' not in isi
    assert b'<script' not in isi
    assert b'&lt;judul&gt;' in halaman_pesan('<judul>', markup)
    murid = halaman_pesan_murid('404', markup)
    assert support_pages.ISI_TIDAK_ADA.encode() in murid and b'href="/murid' not in murid


def test_pesan_markup_lain_tetap_apa_adanya():
    markup = '<h1>Sesi tidak ada</h1>'
    assert markup.encode() in halaman_pesan('404', markup)
    assert b'<a ' not in halaman_pesan('404', markup)


def test_pesan_aksi_lama_tetap_satu():
    import support_pages
    markup = '<h1>Perlu masuk</h1><p><a href="/masuk">Masuk</a> untuk melanjutkan.</p>'
    isi = halaman_pesan('Perlu masuk', markup).decode()
    assert support_pages.ISI_PERLU_MASUK in isi
    assert isi.count('href="/masuk"') == 1
    murid = halaman_pesan_murid('Perlu masuk', '<h1>Halaman murid</h1>').decode()
    assert support_pages.ISI_PERLU_MASUK in murid and murid.count('href="/masuk"') == 1


@pytest.mark.parametrize('fungsi', [render.lembar_soal, render.lembar_penilaian])
@pytest.mark.parametrize('gaya', [None, GAYA_LAYAR])
def test_lembar_landmark_dan_konten_kartu_tetap(fungsi, gaya):
    soal = buat_lembar(seed=7).soal
    isi = fungsi(soal, nama='Contoh <aman>', gaya=gaya)
    assert '<body class="lembar-editorial">' in isi
    assert '<main class="wrap">' in isi
    assert isi.count('class="soal"') == 12
    assert 'Contoh &lt;aman&gt;' in isi
    badan = isi.split('</style>')[-1]
    if fungsi is render.lembar_soal:
        assert 'Kunci:' not in badan
        assert 'kunci-tabel' not in badan
        assert badan.count('Caraku:') == 12
    else:
        assert badan.count('Kunci:') == 12
        assert 'Kunci — Rahasia Guru' in badan


def test_cetak_browser_memakai_a4_dan_ruang_tulis_yang_sama():
    assert GAYA_CETAK in GAYA_LAYAR
    assert '@page { size: A4; margin: 13mm 12mm 11mm 12mm; }' in GAYA_CETAK
    for kelas, tinggi in [('kecil', 22), ('sedang', 26), ('besar', 30)]:
        assert re.search(r'\.cara\.' + kelas + r'\s*\{ height: ' + str(tinggi) + 'mm;', GAYA_CETAK)
    assert 'background-size: 4mm 7.5mm;' in GAYA_CETAK
    assert 'background-repeat: repeat;' in GAYA_CETAK
    assert 'table-layout: fixed; overflow-wrap: anywhere' in GAYA_LAYAR
    assert '.lembar-editorial .soal { border-width: .7pt; }' in GAYA_CETAK


def test_kontras_aksen_editorial_di_latar_terpakai():
    def luminansi(warna):
        kanal = [int(warna.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        linear = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in kanal]
        return sum(v * b for v, b in zip(linear, [.2126, .7152, .0722]))
    for depan, latar in [(T.TEKS_PUTIH, T.AKSEN_TEAL_TUA), (T.TEKS_PUTIH, T.AKSEN_KORAL_TUA), (T.AKSEN_TEAL_TUA, T.LATAR_MURID), (T.TEKS_VARIAN, T.LATAR_MURID)]:
        a, b = sorted([luminansi(depan), luminansi(latar)])
        assert (b + .05) / (a + .05) >= 4.5


@pytest.mark.parametrize('helper', [halaman_pesan, halaman_pesan_murid])
def test_halaman_404_memakai_satu_maskot_bingung_dan_tetap_identik(helper):
    tak_ada = helper('404', '<h1>Halaman tidak ada</h1>').decode()
    bukan_milik = helper('404', '<h1>Halaman tidak ada</h1>').decode()
    assert tak_ada == bukan_milik, 'keidentikan body 404 harus terjaga'
    assert tak_ada.count('/aset/maskot-') == 1 and tak_ada.count('/aset/maskot-bingung-v4-96.png') == 1
    lain = helper('Pesan', '<h1>Halo</h1>').decode()
    assert '/aset/maskot-' not in lain


# Sidik SHA-256 <main> halaman 404 sebelum restyle galat (8 Des 2026). Isi 404 tidak boleh berubah;
# CSS global boleh bertambah karena hanya markup <main> yang dikunci di sini.
SIDIK_MAIN_404 = "dfb69792ef270cd0852eec281c1cda00e8e8edf6f4f78d0e849670fa85ed4e91"


@pytest.mark.parametrize('helper', [halaman_pesan, halaman_pesan_murid])
def test_halaman_404_main_tetap_byte_identik_dengan_isi_tidak_ada(helper):
    isi = helper('404', '<h1>Halaman tidak ada</h1>').decode()
    main = re.search(r'<main class="pesan-editorial-st">.*</main>', isi, re.S).group(0)
    assert hashlib.sha256(main.encode()).hexdigest() == SIDIK_MAIN_404
    assert support_pages.ISI_TIDAK_ADA in main
