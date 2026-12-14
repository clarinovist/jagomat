"""Tombol "Bantu jelaskan dengan AI" di contoh "Sering salah" (kartu Persiapan lomba): teks, markup, skrip, sakelar, dan dua pintu.

Unit (tanpa DB): teks pertanyaan, kelas, gambar, escape atribut, markup tombol, skrip statis, CSS.
HTTP (fixture `ortu` dan `tautan` sintetis): sakelar mati tanpa perubahan; sakelar hidup di akun anak dan tautan; jalur
tautan tanpa pernyataan tulis; galat baca sakelar = kartu tampil tanpa tombol. Data sepenuhnya sintetis di tmp_path.
"""
import base64
import dataclasses
import hashlib
import html
import re
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_sakelar_pages  # noqa: E402
import contest_contoh as CC  # noqa: E402
import contest_core as C  # noqa: E402
import contest_templates  # noqa: E402
import orang_tua_bantu_ai as BA  # noqa: E402
import orang_tua_data  # noqa: E402
import orang_tua_kartu_lomba as kartu_lomba  # noqa: E402
import orang_tua_style_mockup  # noqa: E402
import pengaturan_les  # noqa: E402
from test_orang_tua_http import NAMA_A, PIN_A, RUTE, SANDI_A, _login, _pasang_pin, _req, dunia  # noqa: E402,F401
from test_orang_tua_kartu_lomba import (  # noqa: E402,F401
    ID_KARTU, SEKARANG, _bagian_kartu, _halaman_raka, _tugaskan_dan_isi, ortu,
)
from test_tautan_ortu_kartu_lomba import AWALAN_TULIS, POLA_TERLARANG, tautan  # noqa: E402,F401
from test_tautan_ortu_pin_http import _get, jejak_sql  # noqa: E402,F401

KELAS_UJI = 4
PENANDA_SKRIP = "<script>"
PENUTUP_SKRIP = "</script>"
BODI_SKRIP = BA.SKRIP_BANTU_AI[len(PENANDA_SKRIP):-len(PENUTUP_SKRIP)]
TERLARANG_TAG = ("form=", "formaction", "name=", "value=", "href", "onclick")
TERLARANG_SKRIP = ("fetch(", "XMLHttpRequest", "sendBeacon", "WebSocket", "EventSource", "import(", "location",
                   "cookie", "localStorage", "sessionStorage", "indexedDB", "window.open", "innerHTML", "eval(",
                   ".src", ".href")


def _soal():
    """Contoh sintetis tanpa gambar; ditentukan oleh katalog templat pertama dan indeks tetap."""
    return dataclasses.replace(CC.contoh_soal(contest_templates.katalog()[0].id, 1, 0), svg="", kunci_svg="")


def _sha256_csp(teks):
    return "'sha256-" + base64.b64encode(hashlib.sha256(teks.encode()).digest()).decode("ascii") + "'"


def _skrip_dalam_halaman(isi):
    return re.findall(r"<script>(.*?)</script>", isi, flags=re.S)


def _nyalakan_bantu_ai(ortu):
    with ortu.server.buka() as kon:
        pengaturan_les.simpan(kon, {"ortu_bantu_ai_aktif": "1"}, "uji", "2026-12-14 10:00:00")


def _halaman_akun(ortu):
    token = _login(ortu.server, "raka-m", SANDI_A)
    kode, isi, header = _req(ortu.server, RUTE, cookie=token)
    assert kode == 200
    return isi, header


def _arahan(csp):
    return [arahan.strip().split(" ", 1)[0] for arahan in csp.split(";") if arahan.strip()]


def _csp(penangan):
    return [nilai for nama, nilai in penangan.header_terkirim if nama == "Content-Security-Policy"][0]


# --- Unit: teks pertanyaan -------------------------------------------------------------------------

def test_pertanyaan_memuat_jenis_contoh_langkah_jawaban_dan_diakhiri_aturan():
    soal = _soal()

    teks = BA.pertanyaan("Pengukuran", "Pengukuran", soal, KELAS_UJI)

    assert "Jenis soal: Pengukuran (topik: Pengukuran)" in teks
    assert f"Contoh soal: {soal.teks}" in teks
    assert f"Jawaban benar: {soal.kunci} " in teks
    for nomor, langkah in enumerate(soal.pembahasan, 1):
        assert f"{nomor}. {langkah}" in teks
    assert "(SD kelas 4)" in teks
    assert teks.endswith(BA.ATURAN[-1])


@pytest.mark.parametrize("kelas", [None, 0, 7, "4", True])
def test_kelas_selain_int_1_sampai_6_hanya_menulis_sd_tanpa_kata_kelas(kelas):
    teks = BA.pertanyaan("Pengukuran", "", _soal(), kelas)

    assert "(SD)" in teks
    assert "kelas" not in teks


def test_soal_bergambar_menambah_catatan_gambar_tepat_sekali():
    soal = dataclasses.replace(_soal(), svg="<svg></svg>")

    assert BA.pertanyaan("Pengukuran", "", soal).count(BA.COPY_GAMBAR) == 1


def test_soal_tanpa_gambar_tidak_memuat_catatan_gambar():
    assert BA.COPY_GAMBAR not in BA.pertanyaan("Pengukuran", "", _soal())


def test_topik_kosong_tidak_menulis_tanda_topik():
    teks = BA.pertanyaan("Pengukuran", "", _soal())

    assert "(topik:" not in teks
    assert "Jenis soal: Pengukuran\n" in teks


def test_pertanyaan_tidak_memuat_templat_parameter_pilihan_atau_hipotesis_kesalahan():
    soal = dataclasses.replace(
        _soal(), template_id="TPL-PENANDA", parameter="PARAM-PENANDA",
        pengecoh=(C.Pengecoh(nilai="PILIHAN-PENANDA", kesalahan="KESALAHAN-PENANDA"),))

    teks = BA.pertanyaan("Pengukuran", "Pengukuran", soal, KELAS_UJI)

    for penanda in ("TPL-PENANDA", "PARAM-PENANDA", "PILIHAN-PENANDA", "KESALAHAN-PENANDA"):
        assert penanda not in teks


# --- Unit: tombol dan skrip ----------------------------------------------------------------------

def test_tombol_meng_escape_teks_soal_dan_baris_baru_kembali_sama_setelah_unescape():
    palsu = dataclasses.replace(_soal(), teks='"><img src=x onerror=alert(1)>')

    markup = BA.tombol("Pengukuran", "Pengukuran", palsu, KELAS_UJI)
    nilai = re.search(r'data-pertanyaan="([^"]*)"', markup).group(1)

    assert "<img" not in markup and '"><img' not in markup
    assert "\n" not in markup
    assert html.unescape(nilai) == BA.pertanyaan("Pengukuran", "Pengukuran", palsu, KELAS_UJI)


def test_tombol_kosong_bila_soal_tidak_ada_atau_jawaban_berupa_gambar():
    assert BA.tombol("Pengukuran", "", None) == ""
    assert BA.tombol("Pengukuran", "", dataclasses.replace(_soal(), kunci_svg="<svg></svg>")) == ""


def test_markup_tombol_tanpa_form_tautan_atau_nama_dan_panel_tersembunyi():
    markup = BA.tombol("Pengukuran", "", _soal(), KELAS_UJI)
    tag = markup.split(' data-pertanyaan="', 1)[0]

    assert markup.startswith(BA.AWAL_TOMBOL)
    assert 'type="button"' in tag and " hidden" in tag
    assert not any(terlarang in tag for terlarang in TERLARANG_TAG)
    assert '<div class="ortu-ai-lanjut" hidden>' in markup


def test_skrip_satu_blok_polos_tanpa_jaringan_penyimpanan_atau_navigasi():
    skrip = BA.SKRIP_BANTU_AI

    assert skrip.startswith(PENANDA_SKRIP) and skrip.endswith(PENUTUP_SKRIP)
    assert skrip.count(PENANDA_SKRIP) == 1
    assert PENUTUP_SKRIP not in BODI_SKRIP and "<form" not in BODI_SKRIP
    assert [terlarang for terlarang in TERLARANG_SKRIP if terlarang in BODI_SKRIP] == []


def _aturan_css(pemilih):
    """Isi blok deklarasi aturan pertama yang pemilihnya memuat `pemilih` (tidak terikat spasi atau urutan pemilih)."""
    cocok = re.search(re.escape(pemilih) + r"[^{}]*\{([^{}]*)\}", orang_tua_style_mockup.GAYA_ORTU_MOCKUP)
    assert cocok, pemilih
    return cocok.group(1)


def test_css_menyembunyikan_tombol_dan_panel_dengan_atribut_hidden():
    assert "display: none" in _aturan_css(".ortu-contoh .ortu-ai-tombol[hidden]")
    assert "display: none" in _aturan_css(".ortu-ai-lanjut[hidden]")


def test_css_panel_tanpa_kabar_tidak_terlihat_dan_catatannya_tidak_dibacakan():
    tertutup = _aturan_css(".ortu-ai-lanjut:not([data-buka])")

    assert "position: absolute" in tertutup and "clip: rect(0, 0, 0, 0)" in tertutup
    assert "display: none" in _aturan_css(".ortu-ai-lanjut:not([data-buka]) .ortu-ai-cat")
    assert "display: grid" in _aturan_css(".ortu-ai-lanjut[data-buka]")
    assert "content" in _aturan_css(".ortu-ai-lanjut[data-buka] .ortu-ai-ok::before")


# --- Unit: blok contoh -------------------------------------------------------------------------

def test_blok_contoh_bawaan_tanpa_tombol_dan_tombol_setelah_jawaban_bila_sakelar_hidup():
    jenis = kartu_lomba.JenisContoh("Pengukuran", "Pengukuran", 1, 2, _soal())

    bawaan = kartu_lomba._blok_contoh(jenis)
    hidup = kartu_lomba._blok_contoh(jenis, kelas=KELAS_UJI, bantu_ai=True)

    assert bawaan == kartu_lomba._blok_contoh(jenis, kelas=KELAS_UJI, bantu_ai=False)
    assert "data-bantu-ai" not in bawaan
    assert hidup.index("Jawaban: ") < hidup.index(BA.AWAL_TOMBOL) < hidup.index("</details>")


# --- Sakelar admin ------------------------------------------------------------------------------

def test_sakelar_admin_bawaan_mati_dan_masuk_area_belajar_tepat_setelah_lomba_fokus():
    definisi = pengaturan_les.DEFINISI["ortu_bantu_ai_aktif"]
    belajar = next(keys for kode, _judul, keys in admin_sakelar_pages.AREA if kode == "belajar")

    assert definisi[0] == pengaturan_les.BOOL and definisi[1] is False
    assert "ortu_bantu_ai_aktif" in pengaturan_les.KUNCI_SAKELAR_LES
    assert belajar.index("ortu_bantu_ai_aktif") == belajar.index("lomba_fokus_aktif") + 1
    assert admin_sakelar_pages.INDUK["ortu_bantu_ai_aktif"] == "OSN_LOMBA"


# --- HTTP: dua pintu ----------------------------------------------------------------------------

def test_sakelar_mati_akun_dan_tautan_tanpa_tombol_skrip_atau_hash(ortu, tautan):
    _tugaskan_dan_isi(ortu)
    isi, header = _halaman_akun(ortu)
    penangan = _get(tautan.a)
    teks_tautan = penangan.teks()
    hash_skrip = _sha256_csp(BODI_SKRIP)

    assert penangan.kode == 200
    for halaman in (isi, teks_tautan):
        assert "data-bantu-ai" not in halaman
        assert BA.SKRIP_BANTU_AI not in halaman
    assert hash_skrip not in header["Content-Security-Policy"]
    assert hash_skrip not in _csp(penangan)


def test_sakelar_hidup_akun_anak_tombol_per_contoh_dan_skrip_satu_kali_dengan_hash_terkirim(ortu):
    _tugaskan_dan_isi(ortu)
    _, header_mati = _halaman_akun(ortu)
    _nyalakan_bantu_ai(ortu)

    isi, header = _halaman_akun(ortu)
    bagian = _bagian_kartu(isi)
    jumlah_contoh = bagian.count('<details class="ortu-contoh"')
    servis = [skrip for skrip in _skrip_dalam_halaman(isi) if skrip == BODI_SKRIP]

    assert jumlah_contoh >= 1
    assert bagian.count(BA.AWAL_TOMBOL) == jumlah_contoh
    assert isi.count(BA.SKRIP_BANTU_AI) == 1 and len(servis) == 1
    assert _sha256_csp(servis[0]) in header["Content-Security-Policy"]
    assert _arahan(header["Content-Security-Policy"]) == _arahan(header_mati["Content-Security-Policy"])


def test_sakelar_hidup_tautan_tanpa_pernyataan_tulis_dan_kartu_sama_dengan_pintu_akun(ortu, tautan, jejak_sql,
                                                                                      monkeypatch):
    _tugaskan_dan_isi(ortu)
    penangan_mati = _get(tautan.a)
    _nyalakan_bantu_ai(ortu)
    monkeypatch.setattr(kartu_lomba, "nama_guru_pengubah", lambda *_: None)
    jejak_sql.clear()

    penangan = _get(tautan.a)
    teks = penangan.teks()
    tulis = [pernyataan for pernyataan in jejak_sql if pernyataan.lstrip().upper().startswith(AWALAN_TULIS)]
    with ortu.server.buka() as kon:
        kartu = kartu_lomba.kartu(kon, ortu.a, SEKARANG, kelas=orang_tua_data._kelas_anak(kon, ortu.a), bantu_ai=True)
    servis = [skrip for skrip in _skrip_dalam_halaman(teks) if skrip == BODI_SKRIP]

    assert penangan.kode == 200 and jejak_sql and tulis == []
    assert kartu and BA.AWAL_TOMBOL in kartu and kartu in teks
    assert len(servis) == 1 and _sha256_csp(servis[0]) in _csp(penangan)
    assert _arahan(_csp(penangan)) == _arahan(_csp(penangan_mati))


def test_tautan_setelah_tombol_salin_dibuang_tidak_ada_pola_terlarang_dan_tombol_memenuhi_aturan(ortu, tautan):
    _tugaskan_dan_isi(ortu)
    _nyalakan_bantu_ai(ortu)
    bagian = _bagian_kartu(_get(tautan.a).teks())
    tombol = re.findall(re.escape(BA.AWAL_TOMBOL) + r".*?</button>", bagian, flags=re.S)

    assert len(tombol) == bagian.count(BA.AWAL_TOMBOL) >= 1
    for markup in tombol:
        tag = markup.split(' data-pertanyaan="', 1)[0]
        assert 'type="button"' in tag and " hidden" in tag
        assert not any(terlarang in tag for terlarang in TERLARANG_TAG)
    sisa = bagian
    for markup in tombol:
        sisa = sisa.replace(markup, "")
    assert [pola for pola in POLA_TERLARANG if pola in sisa] == []


def test_atribut_pertanyaan_di_kedua_pintu_sama_dengan_fungsi_dan_tanpa_nama_anak(ortu, tautan, monkeypatch):
    _tugaskan_dan_isi(ortu)
    _nyalakan_bantu_ai(ortu)
    monkeypatch.setattr(orang_tua_data, "_kelas_anak", lambda kon, siswa_id: KELAS_UJI)
    with ortu.server.buka() as kon:
        data = kartu_lomba.baca(kon, ortu.a, SEKARANG, baca_saja=True)
    harapan = [BA.pertanyaan(j.label, j.topik, j.soal, KELAS_UJI)
               for j in data.sering_salah if j.soal is not None and not j.soal.kunci_svg]

    isi, _header = _halaman_akun(ortu)
    teks_tautan = _get(tautan.a).teks()

    assert harapan
    for halaman in (isi, teks_tautan):
        nilai = [html.unescape(v) for v in re.findall(r'data-pertanyaan="([^"]*)"', halaman)]
        assert nilai == harapan
        assert not any(NAMA_A in v for v in nilai)


def test_galat_baca_sakelar_kartu_tetap_tampil_tanpa_tombol_dan_skrip(ortu, monkeypatch, caplog):
    _tugaskan_dan_isi(ortu)
    _nyalakan_bantu_ai(ortu)
    asli = pengaturan_les.semua

    class SakelarRusak(dict):
        """Hanya pembacaan kunci tombol ini yang gagal; pembaca sakelar lain di halaman yang sama tetap jalan."""

        def __getitem__(self, kunci):
            if kunci == BA.KUNCI_SAKELAR:
                raise sqlite3.OperationalError("uji")
            return super().__getitem__(kunci)

    monkeypatch.setattr(pengaturan_les, "semua", lambda kon=None: SakelarRusak(asli(kon)))

    isi = _halaman_raka(ortu)

    assert ID_KARTU in isi
    assert "data-bantu-ai" not in isi and BA.SKRIP_BANTU_AI not in isi
    assert "tombol Bantu jelaskan dilewati: OperationalError" in caplog.text


# --- Sakelar hidup tetapi tidak ada tombol: tanpa skrip dan tanpa hash ------------------------------

def _tanpa_jejak_tombol(isi, csp):
    hash_skrip = _sha256_csp(BODI_SKRIP)
    return "data-bantu-ai" not in isi and BODI_SKRIP not in isi and hash_skrip not in csp


def test_sakelar_hidup_pin_tirai_terpasang_tanpa_kartu_tombol_dan_skrip_di_kedua_pintu(ortu, tautan):
    _tugaskan_dan_isi(ortu)
    _nyalakan_bantu_ai(ortu)
    _pasang_pin(ortu, ortu.a, PIN_A)

    isi, header = _halaman_akun(ortu)
    penangan = _get(tautan.a)

    assert penangan.kode == 200
    assert ID_KARTU not in isi and ID_KARTU not in penangan.teks()
    assert _tanpa_jejak_tombol(isi, header["Content-Security-Policy"])
    assert _tanpa_jejak_tombol(penangan.teks(), _csp(penangan))


def test_sakelar_hidup_anak_tanpa_penugasan_lomba_tanpa_kartu_tombol_dan_skrip(ortu, tautan):
    _nyalakan_bantu_ai(ortu)

    isi, header = _halaman_akun(ortu)
    penangan = _get(tautan.a)

    assert penangan.kode == 200
    assert ID_KARTU not in isi and ID_KARTU not in penangan.teks()
    assert _tanpa_jejak_tombol(isi, header["Content-Security-Policy"])
    assert _tanpa_jejak_tombol(penangan.teks(), _csp(penangan))


def test_sakelar_hidup_kartu_tanpa_contoh_tidak_membawa_skrip_atau_hash(ortu):
    _tugaskan_dan_isi(ortu, sesi=False)
    _nyalakan_bantu_ai(ortu)

    isi, header = _halaman_akun(ortu)

    assert ID_KARTU in isi and '<details class="ortu-contoh"' not in isi
    assert _tanpa_jejak_tombol(isi, header["Content-Security-Policy"])
