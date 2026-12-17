"""Tampilan kartu "Persiapan lomba" (mockup V3, Pemilik 17 Des 2026): kepala, batang beruas, ubin angka, titik salah, dan
baris Sering salah yang sekaligus ringkasan contoh. Hanya markup dan CSS; data, gerbang, dan akses diuji di
`test_orang_tua_kartu_lomba.py`. Data sintetis murni, tanpa DB.
"""
import dataclasses
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contest_contoh as CC  # noqa: E402
import contest_templates  # noqa: E402
import orang_tua_kartu_lomba as kartu_lomba  # noqa: E402
import orang_tua_style_mockup  # noqa: E402

DASAR = kartu_lomba.RingkasLomba(
    nama_lomba="Lomba Uji", tanggal="Sabtu, 12 Des", hitung_mundur="3 hari lagi", sesi_minggu_ini=3,
    target_minggu_ini=6, nilai_terbaik_latihan=8, jumlah_latihan=10, simulasi_terakhir=12, jumlah_simulasi=35,
    topik_perlu_dilatih="Pengukuran")
SOAL = CC.contoh_soal(contest_templates.katalog()[0].id, 1, 0)
RUAS = re.compile(r'<div class="ortu-titik-sesi-st"[^>]*>(.*?)</div>', re.S)


def _ruas(isi):
    dalam = RUAS.search(isi).group(1)
    return dalam.count("<span"), dalam.count('class="ortu-isi-st"')


def _jenis(salah=2, total=5, soal=SOAL, label="Jenis Uji", topik="Topik Uji"):
    return kartu_lomba.JenisContoh(label, topik, salah, total, soal)


def _baris(jenis):
    return kartu_lomba._baris_jenis(jenis, None, False, None)


def _titik(baris):
    dalam = re.search(r'<span class="ortu-titik-st"[^>]*>(.*?)</span></span>', baris, re.S)
    assert dalam, baris
    return dalam.group(1).count('class="ortu-titik-salah-st"'), dalam.group(1).count("<span")


# --- kepala ------------------------------------------------------------------------------------------

def test_kepala_memuat_judul_chip_hitung_mundur_lalu_nama_dan_tanggal():
    isi = kartu_lomba.blok(DASAR)

    assert ('<div class="ortu-kepala-k-st"><h2>Persiapan lomba</h2>'
            '<span class="ceria-lencana ceria-lencana-hijau">3 hari lagi</span></div>'
            '<p class="ortu-kecil-st">Lomba Uji · Sabtu, 12 Des</p>') in isi


def test_kepala_tanpa_chip_dan_tanpa_tanggal_tidak_menyisakan_pemisah():
    isi = kartu_lomba.blok(dataclasses.replace(DASAR, hitung_mundur="", tanggal=""))

    assert "ceria-lencana" not in isi and '<p class="ortu-kecil-st">Lomba Uji</p>' in isi


# --- latihan minggu ini ------------------------------------------------------------------------------

def test_batang_beruas_satu_ruas_per_target_dan_ruas_terisi_sebanyak_sesi():
    isi = kartu_lomba.blok(DASAR)

    assert _ruas(isi) == (6, 3)
    assert 'aria-label="3/6 latihan minggu ini"' in isi and "<b>3/6 minggu ini</b>" in isi


def test_sesi_melebihi_target_membatasi_ruas_terisi_pada_target():
    isi = kartu_lomba.blok(dataclasses.replace(DASAR, sesi_minggu_ini=9))

    assert _ruas(isi) == (6, 6)
    assert "<b>9/6 minggu ini</b>" in isi


def test_sesi_nol_tidak_mengisi_ruas_mana_pun():
    assert _ruas(kartu_lomba.blok(dataclasses.replace(DASAR, sesi_minggu_ini=0))) == (6, 0)


def test_target_tepat_batas_masih_beruas_dan_di_atas_batas_menjadi_batang_menerus():
    batas = kartu_lomba.MAKS_RUAS_LATIHAN

    beruas = kartu_lomba.blok(dataclasses.replace(DASAR, target_minggu_ini=batas, sesi_minggu_ini=batas))
    menerus = kartu_lomba.blok(dataclasses.replace(DASAR, target_minggu_ini=batas + 10, sesi_minggu_ini=5))

    assert _ruas(beruas) == (batas, batas)
    assert "ortu-titik-sesi-st" not in menerus
    assert 'aria-label="5/20 latihan minggu ini"><span style="width:25%">' in menerus
    assert "<b>5/20 minggu ini</b>" in menerus


def test_batang_menerus_dibatasi_seratus_persen_saat_sesi_melebihi_target():
    isi = kartu_lomba.blok(dataclasses.replace(DASAR, target_minggu_ini=14, sesi_minggu_ini=30))

    assert 'style="width:100%"' in isi.split("ortu-nilai-st")[0]


def test_tanpa_target_hanya_teks_jumlah_tanpa_batang():
    isi = kartu_lomba.blok(dataclasses.replace(DASAR, target_minggu_ini=None))
    kepala = isi.split("ortu-nilai-st")[0]

    assert '<p class="ortu-latihan-st"><b>3 latihan minggu ini</b></p>' in kepala
    assert "ortu-titik-sesi-st" not in kepala and "ortu-batang-st" not in kepala


# --- ubin nilai --------------------------------------------------------------------------------------

def test_dua_ubin_memuat_angka_besar_penyebut_kecil_dan_batang_persen():
    isi = kartu_lomba.blok(DASAR)

    assert isi.count('class="ortu-nilai-ubin-st"') == 2
    assert 'Latihan terbaik</span><b class="ortu-nilai-angka-st">8<small>/10</small></b>' in isi
    assert 'aria-label="Nilai terbaik Latihan: 8/10"><span style="width:80%">' in isi
    assert 'Simulasi terakhir</span><b class="ortu-nilai-angka-st">12<small>/35</small></b>' in isi
    assert 'aria-label="Simulasi terakhir: 12/35"><span style="width:34%">' in isi


@pytest.mark.parametrize("ubah,banyak", [
    ({"nilai_terbaik_latihan": None}, 1), ({"simulasi_terakhir": None}, 1),
    ({"nilai_terbaik_latihan": None, "simulasi_terakhir": None}, 0)])
def test_ubin_hanya_tampil_bila_nilainya_ada_dan_tanpa_ubin_tanpa_wadah(ubah, banyak):
    isi = kartu_lomba.blok(dataclasses.replace(DASAR, **ubah))

    assert isi.count('class="ortu-nilai-ubin-st"') == banyak
    assert ('class="ortu-nilai-st"' in isi) == bool(banyak)


def test_nilai_nol_tetap_tampil_sebagai_ubin_bukan_dianggap_kosong():
    isi = kartu_lomba.blok(dataclasses.replace(DASAR, nilai_terbaik_latihan=0, simulasi_terakhir=None))

    assert '0<small>/10</small>' in isi and 'style="width:0%"' in isi


@pytest.mark.parametrize("nilai,penyebut,persen", [(8, 10, 80), (0, 10, 0), (12, 10, 100), (-3, 10, 0), (5, 0, 0)])
def test_persen_dibatasi_nol_sampai_seratus_dan_aman_bila_penyebut_nol(nilai, penyebut, persen):
    assert kartu_lomba._persen(nilai, penyebut) == persen


def test_chip_topik_perlu_dilatih_hanya_bila_ada_topik():
    ada = kartu_lomba.blok(DASAR)
    tidak = kartu_lomba.blok(dataclasses.replace(DASAR, topik_perlu_dilatih=None))

    assert '<span class="ortu-chip-st ortu-chip-amber-st">Pengukuran</span>' in ada
    assert "Perlu dilatih" not in tidak and "ortu-chip-amber-st" not in tidak


# --- Sering salah ------------------------------------------------------------------------------------

def test_titik_salah_merah_dulu_lalu_netral_sebanyak_sisa():
    baris = _baris(_jenis(salah=2, total=5))

    assert _titik(baris) == (2, 5)
    assert baris.index("ortu-titik-salah-st") < baris.index("<span></span>")
    assert 'role="img" aria-label="salah 2 dari 5"' in baris


def test_titik_semua_salah_dan_tanpa_salah():
    assert _titik(_baris(_jenis(salah=4, total=4))) == (4, 4)
    assert _titik(_baris(_jenis(salah=0, total=3))) == (0, 3)


def test_total_di_atas_batas_titik_diganti_teks_salah_x_dari_y():
    batas = kartu_lomba.MAKS_TITIK_SALAH

    pas = _baris(_jenis(salah=1, total=batas))
    lewat = _baris(_jenis(salah=3, total=batas + 1))

    assert _titik(pas) == (1, batas)
    assert "ortu-titik-st" not in lewat
    assert '<span class="ortu-salah-teks-st">salah 3 dari 9</span>' in lewat


def test_jenis_tanpa_contoh_baris_biasa_tanpa_details_dan_tanpa_ringkasan():
    baris = _baris(_jenis(soal=None))

    assert baris.startswith('<div class="ortu-baris-jenis-st">')
    assert "<details" not in baris and "<summary" not in baris
    assert "Lihat contoh" not in baris


def test_jenis_dengan_contoh_barisnya_adalah_summary_dan_panel_hanya_isi_contoh():
    baris = _baris(_jenis())

    assert baris.startswith('<details class="ortu-contoh"><summary class="ortu-baris-jenis-st">')
    ringkasan, isi = baris.split("</summary>")
    assert "Jenis Uji" in ringkasan and "<small>Topik Uji</small>" in ringkasan and "ortu-titik-st" in ringkasan
    assert "Lihat contoh" not in baris
    assert isi.startswith('<div class="ortu-contoh-isi">') and "Jawaban: " in isi
    assert "Jenis Uji" not in isi


def test_label_dan_topik_di_escape_pada_baris_dengan_dan_tanpa_contoh():
    for soal in (SOAL, None):
        baris = _baris(_jenis(soal=soal, label="<b>x</b>", topik="<i>y</i>"))

        assert "<b>x</b>" not in baris and "<i>y</i>" not in baris
        assert "&lt;b&gt;x&lt;/b&gt;" in baris and "<small>&lt;i&gt;y&lt;/i&gt;</small>" in baris


def test_blok_sering_satu_li_per_jenis_dan_isi_contoh_urutan_tetap():
    isi = kartu_lomba._blok_sering((_jenis(label="A"), _jenis(label="B", soal=None)))

    assert len(re.findall(r'<li><(?:details|div class="ortu-baris-jenis-st")', isi)) == 2
    assert isi.count("<details") == 1
    contoh = re.search(r'<details class="ortu-contoh">.*?</details>', isi, re.S).group(0)
    assert contoh.index("<ol>") < contoh.index("Jawaban: ")


# --- CSS ---------------------------------------------------------------------------------------------

def test_css_kartu_lomba_tanpa_hex_literal():
    sumber = Path(orang_tua_style_mockup.__file__).read_text(encoding="utf-8")

    assert not re.findall(r"#[0-9a-fA-F]{3,8}\b", re.sub(r"/\*.*?\*/", "", sumber, flags=re.S))


def test_css_chevron_berputar_saat_terbuka_dan_panah_bawaan_disembunyikan():
    css = orang_tua_style_mockup.GAYA_ORTU_MOCKUP

    assert ".ortu-contoh[open] > summary::after { transform: rotate(-135deg); }" in css
    assert ".ortu-contoh > summary::-webkit-details-marker { display: none; }" in css
    assert "list-style: none" in css and "summary:focus-visible" in css


def test_css_panel_krem_ada_di_isi_contoh_bukan_di_details():
    css = orang_tua_style_mockup.GAYA_ORTU_MOCKUP

    assert ".ortu-contoh[open] {" not in css
    assert re.search(r"\.ortu-contoh-isi \{[^}]*background", css)
