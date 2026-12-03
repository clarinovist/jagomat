"""Susunan Laporan Perkembangan mengikuti mockup 30 Nov 2026: kartu sapaan, donat skor, jalur per materi. Murni render
dengan data sintetis; semua grafik SVG server-side tanpa JS tambahan dan tanpa atribut gaya."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import laporan_perkembangan as lp  # noqa: E402

PAKET = {"jumlah": 8, "hadir": 7, "tugas": 6, "tugas_terkirim": 6, "bintang": 3, "lencana": [], "topik": []}


def _data(awal=25, akhir=60, naik=("Bilangan dasar",), kuat=()):
    return {"awal": {"skor": awal, "kategori": "Perlu pendampingan", "selesai_pada": "2026-11-14T02:00:00",
                     "ringkasan": {"kuat": [], "perlu": list(naik)}},
            "akhir": {"skor": akhir, "kategori": "Berkembang", "selesai_pada": "2026-12-26T02:00:00",
                      "ringkasan": {"kuat": list(naik) + list(kuat), "perlu": []}},
            "paket": PAKET}


def _baris(awal, akhir, status):
    return {"materi": "Pecahan", "awal": awal, "akhir": akhir, "total": 4, "dilatih": "Dilatih di sesi 6–8", "status": status}


def test_kartu_sapaan_memuat_kategori_lama_ke_baru_dan_kalimat_dari_data():
    html = lp.kartu_html(_data(), "Raka")
    assert "Perubahan setelah 8 sesi" in html and 'class="lp-kat-lama"' in html and 'class="lp-kat-baru"' in html
    assert "Bilangan dasar yang dulu perlu dilatih sekarang sudah kuat." in html and "lp-maskot" in html


def test_kartu_sapaan_tanpa_materi_naik_memakai_kalimat_selisih():
    html = lp.kartu_html(_data(naik=()), "Raka")
    assert 'class="lp-sosok-teks">Naik 35 poin dari cek pertama.' in html


def test_donat_skor_dua_cek_dengan_busur_sebanding_skor():
    html = lp.kartu_html(_data(awal=25, akhir=60), "Raka")
    assert html.count('class="lp-cincin-isi"') == 2
    assert 'stroke-dasharray="21.99 87.96"' in html and 'stroke-dasharray="52.78 87.96"' in html
    assert "+35 poin" in html


def test_donat_skor_dibatasi_0_sampai_100_dan_turun_ditandai():
    html = lp.kartu_html(_data(awal=80, akhir=50), "Raka")
    assert "−30 poin" in html and "lp-turun" in html
    assert lp._cincin(150, "x", "a", "").count("stroke-dasharray=\"87.96 87.96\"") == 1


def test_jalur_materi_svg_dengan_awal_akhir_dan_warna_menurut_penguasaan():
    kuasai = lp._jalur(0, 4, 4)
    perlu = lp._jalur(0, 2, 4)
    assert "lp-jalur-bar-kuasai" in kuasai and "lp-jalur-akhir-kuasai" in kuasai
    assert "lp-jalur-bar-perlu" in perlu and "lp-jalur-akhir-perlu" in perlu
    assert 'aria-hidden="true"' in perlu and "style=" not in perlu and "<script" not in perlu


def test_jalur_tanpa_perubahan_tidak_menggambar_batang():
    assert "lp-jalur-bar" not in lp._jalur(1, 1, 4)


def test_baris_materi_memuat_angka_status_dan_kelas_warna():
    html = lp.kartu_html({**_data(), "per_materi": {"baris": [_baris(0, 4, "Sekarang dikuasai"), _baris(1, 2, "Ikut naik"),
                                                              _baris(3, 1, "Turun"), _baris(2, 2, "Tetap")],
                                                  "berikutnya": "x"}}, "Raka")
    assert '<span class="lp-dari">0</span> → 4' in html and html.count('class="lp-jalur"') == 4
    assert "lp-s-kuasai" in html and "lp-s-perlu" in html and "lp-s-turun" in html
    assert html.count("Cek ulang, dikuasai") == 1  # legenda jalur satu kali


def test_kartu_tanpa_atribut_gaya_inline_dan_nama_di_escape():
    html = lp.kartu_html(_data(), "<i>Raka</i>")
    assert "<i>Raka</i>" not in html and "&lt;i&gt;Raka&lt;/i&gt;" in html
    badan = html.split("</style>", 1)[1]
    # Atribut gaya hanya dari <img> brand (maskot dan lambang), bukan dari markup laporan.
    assert badan.count('style="') == badan.count("<img") and 'class="lp-maskot"' in badan
