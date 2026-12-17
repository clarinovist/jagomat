"""Tombol "Salin pertanyaan untuk AI" di hasil Latihan Lomba anak (keputusan Pemilik 17 Des 2026, Tahap 1).

Unit: teks pertanyaan satu soal (isi dan invarian), markup tombol, kartu soal, halaman hasil anak, gaya.
HTTP (fixture `server` milik test_contest_http): sakelar `ortu_bantu_ai_aktif` mati/hidup, hash CSP, kelas anak, sesi
berjalan, halaman soal, galat baca sakelar. Data sepenuhnya sintetis di tmp_path.
"""
import base64
import hashlib
import html
import json
import re
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contest_guru_pages  # noqa: E402
import contest_results_pages as RP  # noqa: E402
import contest_style  # noqa: E402
import orang_tua_bantu_ai as BA  # noqa: E402
import pengaturan_les  # noqa: E402
from test_contest_http import (  # noqa: E402,F401
    MURID_SATU, _get, _huruf_kunci, _jawab, _mulai, _post, _soal_db, jam, server,
)
from test_contest_results_pages import KESALAHAN, SVG_PILIHAN, SVG_SOAL, _butir, _hasil, _isian, _salah  # noqa: E402

KELAS_UJI = 4
NAMA_AI = ("chatgpt", "gemini", "claude", "copilot", "openai", "anthropic")
PENANDA_TEMPLAT = "TPL-PENANDA"
PENANDA_JAWABAN_ANAK = "JAWABAN-ANAK-PENANDA"
PENANDA_KESALAHAN = "KESALAHAN-PENANDA"
NOMOR_KHAS = 91


def _kosong(**ubah):
    return _salah(**{**dict(jawaban=None, jawaban_teks=None, kesalahan=None), **ubah})


def _atribut(markup):
    """Isi atribut data-pertanyaan setelah unescape (persis yang diterima papan klip)."""
    return html.unescape(re.search(r'data-pertanyaan="([^"]*)"', markup).group(1))


def _semua_pertanyaan(isi):
    return [html.unescape(nilai) for nilai in re.findall(r'data-pertanyaan="([^"]*)"', isi)]


def _hash_csp(skrip):
    return "'sha256-" + base64.b64encode(hashlib.sha256(skrip.encode()).digest()).decode("ascii") + "'"


def _halaman_ai(butir=None, **kw):
    return RP.halaman_hasil_anak(_hasil(butir=butir), bantu_ai=True, **kw).decode()


# --- Unit: teks pertanyaan satu soal -------------------------------------------------------------

def test_pertanyaan_soal_pg_memuat_soal_pilihan_jawaban_langkah_dan_aturan():
    teks = BA.pertanyaan_soal(_salah(), KELAS_UJI)

    assert "satu soal matematika" in teks and "(SD kelas 4)" in teks
    assert "Topik: Bilangan" in teks
    assert "Anak saya belum bisa mengerjakan soal ini." in teks
    assert "Soal: Berapa 2 + 3?" in teks
    assert "Pilihan: A. 4; B. 5; C. 6; D. 7" in teks
    assert "Jawaban benar: B. 5 (pasti benar; jangan dihitung ulang dan jangan diganti)" in teks
    assert "Cara benar:\n1. 2 + 3 = 5.\n2. Jadi 5." in teks
    assert teks.endswith(BA.ATURAN_SOAL[-1])


def test_pertanyaan_soal_isian_tanpa_baris_pilihan_dan_kunci_apa_adanya():
    teks = BA.pertanyaan_soal(_isian(benar=False, jawaban="9", jawaban_teks="9"), KELAS_UJI)

    assert "Pilihan:" not in teks
    assert "Jawaban benar: 12 (pasti benar" in teks


def test_teks_salah_dan_kosong_sama_persis_supaya_tidak_membedakan_keduanya():
    assert BA.pertanyaan_soal(_salah(), KELAS_UJI) == BA.pertanyaan_soal(_kosong(), KELAS_UJI)


@pytest.mark.parametrize("kelas", [None, 0, 7, "4", True])
def test_kelas_selain_int_1_sampai_6_hanya_menulis_sd(kelas):
    teks = BA.pertanyaan_soal(_salah(), kelas)

    assert "(SD)" in teks and "kelas" not in teks.split("Topik:")[0]


def test_teks_tanpa_data_anak_templat_kesalahan_nomor_dan_nama_aplikasi_ai():
    butir = _salah(nomor=NOMOR_KHAS, template_id=PENANDA_TEMPLAT, jawaban="C", jawaban_teks=PENANDA_JAWABAN_ANAK,
                   kesalahan=PENANDA_KESALAHAN)

    teks = BA.pertanyaan_soal(butir, KELAS_UJI)

    for penanda in (PENANDA_TEMPLAT, PENANDA_JAWABAN_ANAK, PENANDA_KESALAHAN, KESALAHAN, str(NOMOR_KHAS), "Soal 91"):
        assert penanda not in teks
    assert not [nama for nama in NAMA_AI if nama in teks.lower()]
    assert "Jawabanmu" not in teks and "jawaban anak" not in teks.lower()


def test_soal_bergambar_menambah_catatan_gambar_tepat_sekali_dan_tanpa_gambar_tidak():
    assert BA.pertanyaan_soal(_salah(svg=SVG_SOAL), KELAS_UJI).count(BA.COPY_GAMBAR) == 1
    assert BA.COPY_GAMBAR not in BA.pertanyaan_soal(_salah(), KELAS_UJI)
    assert "<svg" not in BA.pertanyaan_soal(_salah(svg=SVG_SOAL), KELAS_UJI)


def test_aturan_soal_menyebut_satu_soal_dan_aturan_lama_tidak_berubah():
    gabungan = "\n".join(BA.ATURAN_SOAL)

    assert "jenis soal" not in gabungan and "contoh soal" not in gabungan
    assert "soal di atas" in gabungan and len(BA.ATURAN_SOAL) == len(BA.ATURAN)
    assert "jenis soal ini" in BA.ATURAN[1] and "contoh soal di atas" in BA.ATURAN[2]


# --- Unit: markup tombol -------------------------------------------------------------------------

@pytest.mark.parametrize("butir", [
    _butir(), _salah(pembahasan=()), _salah(gambar_pilihan=tuple(SVG_PILIHAN)),
], ids=["benar", "pembahasan-kosong", "pilihan-bergambar"])
def test_tombol_soal_kosong_untuk_soal_benar_tanpa_pembahasan_atau_pilihan_bergambar(butir):
    assert BA.tombol_soal(butir, KELAS_UJI) == ""


@pytest.mark.parametrize("butir", [_salah(), _kosong(), _isian(benar=False, jawaban="9", jawaban_teks="9")],
                         ids=["pg-salah", "pg-kosong", "isian-salah"])
def test_tombol_soal_ada_untuk_soal_salah_atau_kosong(butir):
    markup = BA.tombol_soal(butir, KELAS_UJI)

    assert markup.startswith(BA.AWAL_TOMBOL_SOAL)
    assert _atribut(markup) == BA.pertanyaan_soal(butir, KELAS_UJI)


def test_markup_tombol_soal_label_di_dalam_tombol_panel_mengikuti_dan_tanpa_form():
    markup = BA.tombol_soal(_salah(), KELAS_UJI)
    tag, sisa = markup.split(">", 1)
    isi_tombol, panel = sisa.split("</button>", 1)

    assert 'type="button"' in tag and " hidden" in tag and "data-bantu-ai" in tag
    assert not any(terlarang in tag for terlarang in ("form=", "formaction", "name=", "value=", "href", "onclick"))
    assert BA.COPY_UNTUK_ORTU in isi_tombol and BA.COPY_TOMBOL_SOAL in isi_tombol
    assert panel.startswith('<div class="ortu-ai-lanjut" hidden><p class="ortu-ai-ok" role="status"></p>')
    assert BA.COPY_UNTUK_ORTU not in panel


def test_tombol_soal_meng_escape_teks_dan_baris_baru_kembali_sama_setelah_unescape():
    butir = _salah(teks='"><img src=x onerror=alert(1)>')

    markup = BA.tombol_soal(butir, KELAS_UJI)

    assert "<img" not in markup and "\n" not in markup
    assert _atribut(markup) == BA.pertanyaan_soal(butir, KELAS_UJI)


# --- Unit: kartu soal ----------------------------------------------------------------------------

def test_kartu_soal_salah_memuat_tombol_di_bawah_pembahasan():
    kartu = RP.kartu_soal(_salah(), bantu_ai=True, kelas=KELAS_UJI)

    assert kartu.count(BA.AWAL_TOMBOL_SOAL) == 1
    assert kartu.index('class="hl-bahas"') < kartu.index(BA.AWAL_TOMBOL_SOAL) < kartu.index("</article>")
    assert "(SD kelas 4)" in _atribut(kartu)


def test_kartu_soal_benar_tidak_memuat_tombol_walau_bantu_ai_hidup():
    assert RP.kartu_soal(_butir(), bantu_ai=True) == RP.kartu_soal(_butir())


@pytest.mark.parametrize("butir", [_salah(), _kosong()], ids=["salah", "kosong"])
def test_kartu_soal_untuk_guru_tidak_pernah_memuat_tombol_walau_argumen_diberikan(butir):
    kartu = RP.kartu_soal(butir, untuk_guru=True, bantu_ai=True, kelas=KELAS_UJI)

    assert kartu == RP.kartu_soal(butir, untuk_guru=True)
    assert "data-bantu-ai" not in kartu and BA.COPY_TOMBOL_SOAL not in kartu


def test_halaman_guru_tanpa_tombol_dan_tanpa_skrip():
    hasil = _hasil(butir=[_salah(nomor=1), _kosong(nomor=2)])

    isi = contest_guru_pages.halaman_detail({"id": 1, "nama": "Anak Uji"}, hasil, None).decode()

    assert "data-bantu-ai" not in isi and BA.SKRIP_BANTU_AI not in isi


# --- Unit: halaman hasil anak --------------------------------------------------------------------

def test_halaman_bawaan_tanpa_tombol_tanpa_skrip_dan_tanpa_gaya_tambahan():
    hasil = _hasil(butir=[_butir(nomor=1), _salah(nomor=2), _kosong(nomor=3)])

    bawaan = RP.halaman_hasil_anak(hasil)

    assert bawaan == RP.halaman_hasil_anak(hasil, bantu_ai=False, kelas=KELAS_UJI)
    isi = bawaan.decode()
    assert "data-bantu-ai" not in isi and "<script" not in isi
    assert contest_style.GAYA_BANTU_AI_ANAK not in isi


def test_halaman_hidup_tombol_hanya_di_soal_salah_dan_kosong_dan_skrip_satu_kali():
    isi = _halaman_ai([_butir(nomor=1), _salah(nomor=2), _kosong(nomor=3)])

    assert isi.count(BA.AWAL_TOMBOL_SOAL) == 2
    assert isi.count(BA.SKRIP_BANTU_AI) == 1 and isi.count("<script") == 1
    assert contest_style.GAYA_BANTU_AI_ANAK in isi
    benar_kartu = re.search(r'<article class="hl-soal" aria-labelledby="soal-1">.*?</article>', isi, re.S).group(0)
    assert "data-bantu-ai" not in benar_kartu


def test_halaman_semua_benar_tanpa_tombol_dan_tanpa_skrip_walau_bantu_ai_hidup():
    hasil = _hasil(butir=[_butir(nomor=1), _butir(nomor=2)])

    assert RP.halaman_hasil_anak(hasil, bantu_ai=True, kelas=KELAS_UJI) == RP.halaman_hasil_anak(hasil)


def test_halaman_tanpa_pembahasan_atau_pilihan_bergambar_tanpa_tombol_dan_skrip():
    isi = _halaman_ai([_salah(nomor=1, pembahasan=()), _salah(nomor=2, gambar_pilihan=tuple(SVG_PILIHAN))])

    assert "data-bantu-ai" not in isi and "<script" not in isi and contest_style.GAYA_BANTU_AI_ANAK not in isi


def test_halaman_fokus_juga_memuat_tombol_dan_kelas_dipakai_semua_tombol():
    isi = _halaman_ai([_salah(nomor=1), _kosong(nomor=2)], fokus=True, kelas=KELAS_UJI)

    assert isi.count(BA.AWAL_TOMBOL_SOAL) == 2
    assert all("(SD kelas 4)" in teks for teks in _semua_pertanyaan(isi))


def test_halaman_soal_bergambar_catatan_gambar_sekali_per_tombol():
    isi = _halaman_ai([_salah(nomor=1, svg=SVG_SOAL)])

    assert _semua_pertanyaan(isi)[0].count(BA.COPY_GAMBAR) == 1
    assert isi.count(SVG_SOAL) == 1


# --- Unit: gaya ----------------------------------------------------------------------------------

def _aturan(pemilih):
    cocok = re.search(re.escape(pemilih) + r"[^{}]*\{([^{}]*)\}", contest_style.GAYA_BANTU_AI_ANAK)
    assert cocok, pemilih
    return cocok.group(1)


def test_gaya_menyembunyikan_tombol_dan_panel_hidden_serta_panel_tanpa_kabar():
    assert "display: none" in _aturan(".hl-ai-tombol[hidden]")
    assert "display: none" in _aturan(".ortu-ai-lanjut[hidden]")
    assert "clip: rect(0, 0, 0, 0)" in _aturan(".ortu-ai-lanjut:not([data-buka])")
    assert "display: none" in _aturan(".ortu-ai-lanjut:not([data-buka]) .ortu-ai-cat")
    assert "width: 100%" in _aturan(".hl-ai-tombol")


def test_gaya_tanpa_warna_hex_hardcoded_di_sumber():
    sumber = Path(contest_style.__file__).read_text(encoding="utf-8")
    blok = sumber[sumber.index("GAYA_BANTU_AI_ANAK = f"):]

    assert "{T." in blok and not re.search(r"#[0-9a-fA-F]{3,8}\b", blok)


# --- HTTP ----------------------------------------------------------------------------------------

def _nyalakan(uji):
    with uji.buka() as kon:
        pengaturan_les.simpan(kon, {BA.KUNCI_SAKELAR: "1"}, "uji", "2026-12-17 10:00:00")


def _isi_kelas(uji, kelas):
    with uji.buka() as kon:
        kon.execute("INSERT OR REPLACE INTO profil_belajar (siswa_id, kelas_sekolah, revisi) VALUES (?, ?, 1)",
                    (uji.anak_satu, kelas))
        kon.commit()


def _selesai_campur(uji):
    """Sesi dikumpulkan: soal 1 benar, soal 2 salah, sisanya kosong. Mengembalikan id sesi."""
    sesi_id = _mulai(uji)
    soal = {s["nomor"]: s for s in _soal_db(uji, sesi_id)}
    benar = _huruf_kunci(soal[1]) if soal[1]["jenis"] == "pg" else soal[1]["kunci"]
    assert _jawab(uji, sesi_id, no=1, jawaban=benar).kode == 303
    salah = next(h for h in "ABCD" if h != _huruf_kunci(soal[2])) if soal[2]["jenis"] == "pg" else "999"
    assert _jawab(uji, sesi_id, no=2, jawaban=salah).kode == 303
    assert _post(uji, f"/murid/lomba/sesi/{sesi_id}/kumpul").kode == 303
    return sesi_id


def _kartu_perlu_tombol(isi):
    """Kartu soal salah/kosong tanpa pilihan bergambar (pilihan bergambar sengaja tanpa tombol), dan sebaliknya."""
    kartu = re.findall(r'<article class="hl-soal".*?</article>', isi, re.S)
    bukan_benar = [k for k in kartu if "hl-status hl-benar" not in k]
    dengan = [k for k in bukan_benar if '<span class="hl-isi"><svg' not in k]
    return dengan, [k for k in bukan_benar if k not in dengan]


def _hasil_http(uji, sesi_id):
    hasil = _get(uji, f"/murid/lomba/hasil/{sesi_id}")
    assert hasil.kode == 200
    return hasil, hasil.isi.decode(), hasil.header["content-security-policy"]


def test_http_sakelar_mati_tanpa_tombol_skrip_dan_csp_tanpa_hash(server):
    sesi_id = _selesai_campur(server)

    _, isi, csp = _hasil_http(server, sesi_id)

    assert "data-bantu-ai" not in isi and "<script" not in isi
    assert "script-src 'none'" in csp and _hash_csp(BA.SKRIP_BANTU_AI[8:-9]) not in csp


def test_http_sakelar_hidup_tombol_di_soal_salah_dan_kosong_dengan_hash_skrip_di_csp(server):
    sesi_id = _selesai_campur(server)
    _nyalakan(server)

    _, isi, csp = _hasil_http(server, sesi_id)

    dengan, bergambar = _kartu_perlu_tombol(isi)
    assert len(dengan) >= 5 and all(BA.AWAL_TOMBOL_SOAL in k for k in dengan)
    assert all("data-bantu-ai" not in k for k in bergambar)
    assert isi.count(BA.AWAL_TOMBOL_SOAL) == len(dengan) and isi.count(BA.SKRIP_BANTU_AI) == 1
    assert _hash_csp(BA.SKRIP_BANTU_AI[len("<script>"):-len("</script>")]) in csp
    assert re.search(r'id="soal-1">.*?</article>', isi, re.S).group(0).count("data-bantu-ai") == 0


def test_http_teks_salinan_memuat_soal_dan_kunci_tetapi_tanpa_nama_login_atau_jawaban_anak(server):
    sesi_id = _selesai_campur(server)
    _nyalakan(server)
    soal = {s["nomor"]: s for s in _soal_db(server, sesi_id)}

    _, isi, _ = _hasil_http(server, sesi_id)
    teks = _semua_pertanyaan(isi)

    assert len(teks) == len(_kartu_perlu_tombol(isi)[0]) >= 5
    pilihan_kunci = (f"{_huruf_kunci(soal[4])}. {soal[4]['kunci']}" if soal[4]["jenis"] == "pg" else soal[4]["kunci"])
    langkah = json.loads(soal[4]["pembahasan_json"])
    assert any(f"Soal: {soal[4]['teks']}" in t and f"Jawaban benar: {pilihan_kunci} (pasti benar" in t
               and all(f"{n}. {baris}" in t for n, baris in enumerate(langkah, 1)) for t in teks)
    assert all(MURID_SATU[0] not in t.lower() and "murid" not in t.lower() for t in teks)
    assert all("Jawabanmu" not in t and "Pilihanmu" not in t for t in teks)


@pytest.mark.parametrize("kelas,harapan", [(5, "(SD kelas 5)"), (None, "(SD)")])
def test_http_kelas_anak_dipakai_di_jenjang_dan_tanpa_kelas_hanya_sd(server, kelas, harapan):
    sesi_id = _selesai_campur(server)
    _nyalakan(server)
    if kelas is not None:
        _isi_kelas(server, kelas)

    _, isi, _ = _hasil_http(server, sesi_id)

    assert all(harapan in t for t in _semua_pertanyaan(isi))


def test_http_sesi_berjalan_dialihkan_dan_halaman_soal_tanpa_tombol(server):
    _nyalakan(server)
    sesi_id = _mulai(server)

    hasil = _get(server, f"/murid/lomba/hasil/{sesi_id}")
    soal = _get(server, f"/murid/lomba/sesi/{sesi_id}?no=1")

    assert hasil.kode == 303 and hasil.isi == b""
    assert soal.kode == 200
    assert "data-bantu-ai" not in soal.isi.decode() and BA.SKRIP_BANTU_AI not in soal.isi.decode()


def test_http_galat_baca_sakelar_halaman_tetap_tampil_tanpa_tombol_dan_skrip(server, monkeypatch, caplog):
    sesi_id = _selesai_campur(server)
    _nyalakan(server)
    asli = pengaturan_les.semua

    class SakelarRusak(dict):
        def __getitem__(self, kunci):
            if kunci == BA.KUNCI_SAKELAR:
                raise sqlite3.OperationalError("uji")
            return super().__getitem__(kunci)

    monkeypatch.setattr(pengaturan_les, "semua", lambda kon=None: SakelarRusak(asli(kon)))

    _, isi, csp = _hasil_http(server, sesi_id)

    assert "Sesi selesai!" in isi
    assert "data-bantu-ai" not in isi and "<script" not in isi and "script-src 'none'" in csp
    assert "tombol Bantu jelaskan dilewati: OperationalError" in caplog.text


def test_http_halaman_hasil_hanya_membaca_tanpa_menulis_data(server):
    sesi_id = _selesai_campur(server)
    _nyalakan(server)
    with server.buka() as kon:
        sebelum = [tuple(b) for b in kon.execute("SELECT * FROM lomba_jawaban ORDER BY sesi_id, nomor")]

    _hasil_http(server, sesi_id)

    with server.buka() as kon:
        sesudah = [tuple(b) for b in kon.execute("SELECT * FROM lomba_jawaban ORDER BY sesi_id, nomor")]
    assert sebelum == sesudah
