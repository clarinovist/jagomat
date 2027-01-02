"""Bank soal Tryout TKA: aturan pemeriksaan, cadangan soal contoh, sakelar tayang, dan proyeksi tanpa kunci.

Semua data sintetis; modul data `tka_data_<n>` disuntikkan lewat `sys.modules`.
"""
import re
import sys
import types
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pytest

import tka_bahan
import tka_contoh
import tka_gambar
import tka_soal
from harian_mutasi_kit import uji_mutasi

PDF = b"%PDF-1.4 sintetis"


def soal_sintetis(penanda: str = "SINTETIS") -> tuple:
    """30 soal sah dengan teks dan pembahasan berpenanda unik."""
    return tuple(replace(s, tanya="Tanya-%s-%d" % (penanda, s.no), bahas="Bahas-%s-%d" % (penanda, s.no))
                 for s in tka_contoh.SOAL)


def pasang_data(monkeypatch, nomor: int, soal) -> None:
    monkeypatch.setitem(sys.modules, "tka_data_%d" % nomor, types.SimpleNamespace(SOAL=soal))


def kosongkan_data(monkeypatch) -> None:
    """Seolah-olah belum ada satu pun modul data (walau kelak berkasnya ada di repo)."""
    for nomor in tka_soal.NOMOR_TRYOUT:
        monkeypatch.setitem(sys.modules, "tka_data_%d" % nomor, None)


def pasang_pdf(monkeypatch, folder: Path, kode=None) -> None:
    folder.mkdir(exist_ok=True)
    for satu in tka_bahan.BERKAS if kode is None else kode:
        (folder / (satu + ".pdf")).write_bytes(PDF)
    monkeypatch.setattr(tka_bahan, "FOLDER", folder)


def tutup_tka(monkeypatch, tmp_path) -> None:
    monkeypatch.delenv(tka_soal.ENV_PRATINJAU, raising=False)
    kosongkan_data(monkeypatch)
    pasang_pdf(monkeypatch, tmp_path / "pdf-kosong", kode=())


def buka_tka(monkeypatch, tmp_path, penanda: str = "SINTETIS") -> None:
    """Terbuka karena bahan lengkap, bukan karena env pratinjau."""
    monkeypatch.delenv(tka_soal.ENV_PRATINJAU, raising=False)
    for nomor in tka_soal.NOMOR_TRYOUT:
        pasang_data(monkeypatch, nomor, soal_sintetis("%s%d" % (penanda, nomor)))
    pasang_pdf(monkeypatch, tmp_path / "pdf")


@pytest.fixture(autouse=True)
def tertutup(monkeypatch, tmp_path):
    tutup_tka(monkeypatch, tmp_path)


# --- materi dan soal contoh ----------------------------------------------------

def test_materi_24_berurutan_dengan_kelompoknya():
    assert len(tka_soal.MATERI) == 24
    assert Counter(tka_soal.MATERI.values()) == {"Bilangan": 7, "Geometri dan pengukuran": 15, "Data": 2}
    assert list(tka_soal.MATERI)[0] == "Pecahan senilai, dengan gambar dan simbol"
    assert list(tka_soal.MATERI)[-1] == "Mengambil informasi dan memakai data"


def test_soal_contoh_sah_berawalan_contoh_dan_enam_ragam():
    soal = tka_contoh.SOAL
    assert tka_soal.periksa(soal) == ()
    assert all(s.tanya.startswith("Contoh: ") for s in soal)
    ragam = soal[:6]
    assert len({s.tanya for s in soal}) == 6
    assert Counter(s.bentuk for s in ragam) == {"pg": 2, "banyak": 2, "bs": 2}
    assert {s.kelompok for s in ragam} == set(tka_soal.KELOMPOK)
    assert any(s.gambar == "contoh_diagram_batang" for s in ragam)


def test_gambar_svg_tanpa_warna_tetap_dan_berjudul():
    for kunci, (svg, alt) in tka_gambar.GAMBAR.items():
        assert svg.startswith("<svg") and 'role="img"' in svg and "<title>%s</title>" % alt in svg, kunci
        assert not re.search(r"#[0-9a-fA-F]{3}|style=|<script| id=", svg), kunci
        assert "currentColor" in svg
    assert tka_gambar.svg("") == ""


# --- periksa -------------------------------------------------------------------

def _ganti(urutan: int, **ubah) -> tuple:
    soal = soal_sintetis()
    return soal[:urutan] + (replace(soal[urutan], **ubah),) + soal[urutan + 1:]


# Indeks soal contoh: 0 = pg, 2 = banyak, 4 = bs.
@pytest.mark.parametrize("urutan,ubah,pesan", [
    (0, {"no": 9}, "nomor harus urut"),
    (0, {"materi": "Aljabar"}, "materi tidak dikenal"),
    (0, {"kelompok": "Data"}, "kelompok tidak cocok"),
    (0, {"bentuk": "isian"}, "bentuk soal tidak dikenal"),
    (0, {"opsi": ("1", "2", "3")}, "jumlah pilihan harus 4"),
    (0, {"opsi": ("1", "2", "3", " ")}, "pilihan kosong"),
    (0, {"opsi": ("1 cm", "1  cm", "3", "4")}, "pilihan kembar"),
    (0, {"kunci": ()}, "jumlah kunci"),
    (0, {"kunci": (0, 1)}, "jumlah kunci"),
    (0, {"kunci": (4,)}, "pilihan yang tidak ada"),
    (2, {"kunci": (0,)}, "jumlah kunci"),
    (2, {"kunci": (0, 1, 2, 3)}, "jumlah kunci"),
    (2, {"kunci": (1, 1)}, "berulang"),
    (4, {"opsi": ("a", "b", "c", "d")}, "jumlah pilihan harus 3"),
    (4, {"kunci": (3,)}, "pilihan yang tidak ada"),
    (0, {"tanya": "  "}, "teks soal kosong"),
    (0, {"bahas": ""}, "pembahasan kosong"),
    (0, {"gambar": "tidak_ada"}, "gambar tidak dikenal"),
    (0, {"tanya": "[Gambar: persegi] Luasnya?"}, "[GAMBAR"),
    (0, {"tanya": "Luas <b>persegi</b>?"}, "tag HTML"),
    (0, {"opsi": ("<img src=x onerror=a()>", "2", "3", "4")}, "tag HTML"),
    (0, {"bahas": "</script><script>"}, "tag HTML"),
    (0, {"kunci": [0]}, "susunan data tidak sah"),
    (0, {"opsi": ["1", "2", "3", "4"]}, "susunan data tidak sah"),
])
def test_periksa_menolak(urutan, ubah, pesan):
    masalah = tka_soal.periksa(_ganti(urutan, **ubah))
    assert any(pesan in m and m.startswith("Soal %d:" % (urutan + 1)) for m in masalah), masalah


@pytest.mark.parametrize("urutan,ubah", [
    (0, {"tanya": "Mana yang benar: 3 < 5 atau 7 > 9?"}),
    (0, {"opsi": ("<", ">", "=", "< =")}),
    (4, {"kunci": ()}),
    (4, {"kunci": (0, 1, 2)}),
    (2, {"kunci": (0, 1, 3)}),
])
def test_periksa_menerima(urutan, ubah):
    assert tka_soal.periksa(_ganti(urutan, **ubah)) == ()


def test_periksa_jumlah_soal_dan_butir_bukan_soal():
    assert any("jumlah soal harus 30" in m for m in tka_soal.periksa(soal_sintetis()[:29]))
    assert any("susunan data" in m for m in tka_soal.periksa(({"no": 1},) * 30))


# --- sumber data dan sakelar ---------------------------------------------------

def test_tanpa_data_memakai_contoh():
    assert tka_soal.tryout(1) == tka_contoh.SOAL and tka_soal.contoh(1) is True


def test_data_sah_dipakai_data_rusak_kembali_ke_contoh(monkeypatch):
    pasang_data(monkeypatch, 2, soal_sintetis("DUA"))
    assert tka_soal.contoh(2) is False and tka_soal.tryout(2)[0].tanya == "Tanya-DUA-1"
    assert tka_soal.contoh(1) is True
    pasang_data(monkeypatch, 2, soal_sintetis("DUA")[:29])
    assert tka_soal.contoh(2) is True and tka_soal.tryout(2) == tka_contoh.SOAL
    monkeypatch.setitem(sys.modules, "tka_data_2", types.SimpleNamespace())
    assert tka_soal.contoh(2) is True


@pytest.mark.parametrize("nomor", [0, 4, "1"])
def test_nomor_tryout_di_luar_daftar_ditolak(nomor):
    with pytest.raises(ValueError):
        tka_soal.tryout(nomor)


def test_terbuka_hanya_bila_tiga_data_dan_semua_pdf(monkeypatch, tmp_path):
    assert tka_soal.siap() is False and tka_soal.terbuka() is False
    buka_tka(monkeypatch, tmp_path)
    assert tka_soal.siap() is True and tka_soal.terbuka() is True
    pasang_data(monkeypatch, 3, ())
    assert tka_soal.terbuka() is False


@pytest.mark.parametrize("kode", list(tka_bahan.BERKAS))
def test_satu_pdf_hilang_menutup(monkeypatch, tmp_path, kode):
    buka_tka(monkeypatch, tmp_path)
    (tka_bahan.FOLDER / (kode + ".pdf")).unlink()
    assert tka_soal.terbuka() is False


@pytest.mark.parametrize("nilai,harap", [("1", True), ("0", False), ("ya", False), ("", False)])
def test_pratinjau_hanya_nilai_satu(monkeypatch, nilai, harap):
    monkeypatch.setenv(tka_soal.ENV_PRATINJAU, nilai)
    assert tka_soal.terbuka() is harap and tka_soal.siap() is False


# --- proyeksi ------------------------------------------------------------------

def test_publik_tanpa_kunci_dan_pembahasan(monkeypatch):
    pasang_data(monkeypatch, 1, soal_sintetis("RAHASIA"))
    butir = tka_soal.publik(1)
    assert len(butir) == 30
    assert all(set(b) == {"no", "materi", "kelompok", "bentuk", "tanya", "opsi", "gambar"} for b in butir)
    assert "Bahas-RAHASIA" not in repr(butir)
    assert butir[0]["gambar"] == "" and butir[1]["gambar"].startswith("<svg")


def test_kunci_urut_nomor(monkeypatch):
    soal = soal_sintetis()
    pasang_data(monkeypatch, 1, soal)
    hasil = tka_soal.kunci(1)
    assert hasil == {"kunci": [list(s.kunci) for s in soal], "bahas": [s.bahas for s in soal],
                     # soal sintetis: sidiknya bukan sidik langkah atau keliru yang ditulis
                     "langkah": [None] * len(soal), "keliru": [None] * len(soal)}


@pytest.mark.parametrize("ubah", [{"kunci": (1,)}, {"tanya": "Revisi"}, {"bahas": "Revisi"}])
def test_sidik_berubah_saat_soal_direvisi(monkeypatch, ubah):
    pasang_data(monkeypatch, 1, soal_sintetis())
    lama = tka_soal.sidik(1)
    assert re.fullmatch("[0-9a-f]{12}", lama) and tka_soal.sidik(1) == lama
    pasang_data(monkeypatch, 1, _ganti(0, **ubah))
    assert tka_soal.sidik(1) != lama


# --- mutation ------------------------------------------------------------------

TES = Path(__file__).name
SALIN = ("conftest.py", "harian_mutasi_kit.py", TES)


@pytest.mark.parametrize("ganti,tes", [
    ([('"opsi": list(s.opsi), "gambar"', '"opsi": list(s.opsi), "bahas": s.bahas, "gambar"')],
     "test_publik_tanpa_kunci"),
    ([('return pratinjau() or siap()', 'return True')], "test_terbuka_hanya_bila"),
    ([('and all(tka_bahan.ada(kode) for kode in tka_bahan.BERKAS))', ')')], "test_satu_pdf_hilang"),
], ids=["kunci_tidak_bocor", "sakelar", "pdf_wajib"])
def test_guard_merah_saat_dimatikan(tmp_path, ganti, tes):
    uji_mutasi(tmp_path, "tka_soal.py", ganti, TES, tes, SALIN)
