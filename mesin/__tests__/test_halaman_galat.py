"""Halaman galat statis (scripts/halaman_galat.py): berkas commit sama dengan generator, isi aman, penanda sama dengan tahan."""
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

import pytest

AKAR = Path(__file__).resolve().parents[2]
SKRIP = AKAR / "scripts" / "halaman_galat.py"
MAKS_BYTE = 60 * 1024
BASE64_DATA_URI = re.compile(r"data:image/png;base64,[A-Za-z0-9+/=]+")
NAMA_SNIPPET = "caddy-handle-errors.caddy"
ISI_HALAMAN = {
    "503.html": ("Jagomat sedang diperbarui", "Kami sedang memasang perbaikan. Biasanya selesai dalam 5–10 menit."),
    "502.html": ("Jagomat sedang tidak bisa dibuka", "Ada gangguan di server kami. Biasanya pulih sendiri sebentar lagi."),
}


def _muat(nama, jalur):
    spec = importlib.util.spec_from_file_location(nama, jalur)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


hg = _muat("halaman_galat", SKRIP)
ta = _muat("tahan_akses", AKAR / "scripts" / "tahan_akses.py")
KELUARAN = hg.bangun_keluaran()
SNIPPET = KELUARAN[NAMA_SNIPPET]


def test_berkas_commit_sama_dengan_hasil_generator():
    assert hg.beda(KELUARAN) == []


def test_periksa_keluar_nol_bila_berkas_sesuai():
    hasil = subprocess.run([sys.executable, "-B", str(SKRIP), "--periksa"], capture_output=True, text=True, timeout=60)
    assert hasil.returncode == 0, hasil.stdout + hasil.stderr


def test_periksa_menandai_berkas_yang_hilang_dan_beda(tmp_path):
    for nama, isi in KELUARAN.items():
        (tmp_path / nama).write_text(isi, encoding="utf-8")
    (tmp_path / "502.html").write_text("<!doctype html>\n", encoding="utf-8")
    (tmp_path / NAMA_SNIPPET).unlink()
    assert sorted(hg.beda(KELUARAN, tmp_path)) == ["502.html", NAMA_SNIPPET]


@pytest.mark.parametrize("nama", sorted(ISI_HALAMAN))
def test_halaman_memuat_judul_dan_sub_sesuai_kondisi(nama):
    judul, sub = ISI_HALAMAN[nama]
    isi = KELUARAN[nama]
    assert f"<h1>{judul}</h1>" in isi and f'<p class="sub">{sub}</p>' in isi and f"<title>{judul}</title>" in isi


@pytest.mark.parametrize("nama", sorted(ISI_HALAMAN))
def test_halaman_memakai_refresh_30_detik_dan_bahasa_indonesia(nama):
    isi = KELUARAN[nama]
    assert '<meta http-equiv="refresh" content="30">' in isi and '<html lang="id">' in isi and 'name="viewport"' in isi


@pytest.mark.parametrize("nama", sorted(ISI_HALAMAN))
def test_halaman_tanpa_skrip_tautan_atau_url_eksternal(nama):
    sisa = BASE64_DATA_URI.sub("", KELUARAN[nama])  # "//" hanya sah di dalam base64 maskot
    for terlarang in ("<script", "<link", "@import", "url(", "//", "http:", "https:"):
        assert terlarang not in sisa, terlarang
    assert "http" not in sisa.replace("http-equiv", "")


@pytest.mark.parametrize("nama", sorted(ISI_HALAMAN))
def test_maskot_disematkan_sebagai_data_uri_dengan_alt_kosong(nama):
    isi = KELUARAN[nama]
    assert 'src="data:image/png;base64,' in isi and 'alt=""' in isi and 'width="112"' in isi


@pytest.mark.parametrize("nama", sorted(ISI_HALAMAN))
def test_halaman_memakai_warna_design_tokens_dan_ukuran_wajar(nama):
    tok = _muat("design_tokens", AKAR / "mesin" / "design_tokens.py")
    isi = KELUARAN[nama]
    for warna in (tok.LATAR_MURID, tok.TEKS_JUDUL, tok.AKSEN_KORAL_TUA, tok.LATAR_TERSIMPAN):
        assert warna in isi
    assert len(isi.encode("utf-8")) < MAKS_BYTE


def test_penanda_snippet_sama_dengan_penanda_tahan_akses():
    assert hg.PENANDA == ta.PENANDA_GALAT
    assert SNIPPET.startswith("\t" + ta.PENANDA_GALAT + " ")


def test_snippet_memakai_status_503_dan_placeholder_untuk_502_504():
    assert "handle_errors 503 {" in SNIPPET and "\t\t\tstatus 503\n" in SNIPPET
    assert "handle_errors 502 504 {" in SNIPPET and "\t\t\tstatus {err.status_code}\n" in SNIPPET
    assert "rewrite * /503.html" in SNIPPET and "rewrite * /502.html" in SNIPPET


def test_snippet_memakai_retry_after_dan_tanpa_cache():
    assert 'header Retry-After "60"' in SNIPPET and 'header Cache-Control "no-store"' in SNIPPET
