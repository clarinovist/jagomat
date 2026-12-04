"""Layar Ketersediaan Panel Guru v2 mengikuti mockup: kelas v2 bergaya, field formulir identik v1.

Regresi: sebelum ini jalur v2 memakai markup v1 (`kt-`/`jt-`) tanpa CSS-nya, sehingga grid jam tampil sebagai teks.
Render murni dengan data sintetis; tanpa DB dan HTTP.
"""
from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import guru_jadwal_tetap_aturan as aturan  # noqa: E402
import guru_ketersediaan_v2 as kv2  # noqa: E402
import guru_notifikasi_dasar  # noqa: E402
import guru_v2_pages as v2  # noqa: E402
import guru_v2_style  # noqa: E402

SENIN = date(2026, 12, 14)
AKTIF = ((1, 900, 1140), (2, 900, 1140), (3, 900, 1140), (4, 960, 1140), (6, 540, 720))


def _pekan():
    ruas = {0: [(900, 1020, "terisi"), (1020, 1140, "kosong")], 4: [(900, 960, "izin")]}
    return [(SENIN + timedelta(days=i), ruas.get(i, [])) for i in range(7)]


def _izin():
    daftar = [SimpleNamespace(id=7, tanggal="2026-12-19", status="menunggu", alasan="Acara keluarga",
                              dibuat="2026-12-03T10:00")]
    return {"daftar": daftar, "token_ajukan": "tok-izin", "token_batal": {7: "tok-batal"}, "hari_minimal": 3,
            "tanggal_min": "2026-12-07", "penanganan": {}, "dampak": {7: 2}}


def _tampilan(**ubah):
    dasar = {"tidak_terbaca": False, "aktif": AKTIF, "terjadwal": None, "menunggu": None, "menunggu_mulai": None,
             "ditolak": False, "pilihan": AKTIF, "opsi_mulai": (date(2026, 12, 21),), "mulai_terpilih": None,
             "token": "tok-ubah", "tersimpan": False, "usulan": []}
    return {**dasar, **ubah}


def _halaman(tampilan=None, izin="bawaan", pekan="bawaan") -> str:
    izin = _izin() if izin == "bawaan" else izin
    pekan = _pekan() if pekan == "bawaan" else pekan
    bagian = {"pekan": kv2.bagian_pekan(pekan, SENIN, {"sesudah": "/guru/jadwal-tetap?minggu=x"}),
              "izin": kv2.bagian_izin(izin), "pengajuan": kv2.bagian_pengajuan(izin, [])}
    html = v2.ketersediaan(tampilan or _tampilan(), bagian, menu=[], nama_guru="Ani").decode("utf-8")
    return html.split('<main class="v2-isi">', 1)[1]  # isi layar saja, tanpa CSS bingkai yang juga memuat nama kelas


@pytest.fixture(autouse=True)
def _tanpa_notifikasi(monkeypatch):
    monkeypatch.setattr(guru_notifikasi_dasar, "aktif", lambda: False)


def test_layar_v2_memakai_kelas_mockup_dan_tanpa_kelas_v1_tak_bergaya():
    # Act
    html = _halaman()

    # Assert
    for kelas in ("v2-mgrid", "v2-m-isi", "v2-m-kosong", "v2-m-izin", "v2-m-luar", "v2-leg-g", "v2-form-izin",
                  "v2-ajuan-g", "v2-ubah-tetap"):
        assert 'class="%s' % kelas in html
    assert 'class="kt-' not in html
    assert "Ketersediaan saya" in html


def test_kelas_baru_layar_ketersediaan_punya_aturan_css():
    # Arrange
    gaya = guru_v2_style.GAYA

    # Assert
    for pemilih in (".v2-m-izin", ".v2-sr", ".v2-nav-m", ".v2-ubah-tetap .jt-blok-st", ".v2-ubah-tetap .jt-tombol-st",
                    ".v2-ubah-tetap details > summary"):
        assert pemilih in gaya


def test_label_sel_grid_tersembunyi_visual_bukan_teks_sel():
    # Act
    html = _halaman()

    # Assert
    assert '<span class="v2-sr">Terisi murid</span>' in html
    assert 'title="Kosong, ditawarkan ke orang tua"' in html


def test_formulir_perubahan_memuat_semua_field_v1():
    # Act
    html = _halaman()

    # Assert
    for nama in aturan.KUNCI_FORM:
        assert 'name="%s"' % nama in html
    assert 'name="mulai"' in html and 'value="tok-ubah"' in html
    assert 'action="/guru/jadwal-tetap"' in html


def test_formulir_izin_dan_pengajuan_mempertahankan_kontrak():
    # Act
    html = _halaman()

    # Assert
    assert 'action="/guru/izin"' in html and 'name="tanggal"' in html and 'min="2026-12-07"' in html
    assert 'name="alasan" maxlength="200"' in html
    assert 'action="/guru/izin/batal"' in html and 'value="tok-batal"' in html
    assert "2 sesi terdampak" in html


def test_izin_mati_menyembunyikan_kartu_izin():
    # Act
    html = _halaman(izin=None)

    # Assert
    assert "Ajukan izin" not in html and 'action="/guru/izin"' not in html


def test_galat_baca_tanpa_formulir_dan_tanpa_grid():
    # Act
    html = _halaman(tampilan=_tampilan(tidak_terbaca=True, token=None), pekan=None)

    # Assert
    assert "Jadwal tetap belum bisa dibaca sekarang." in html
    assert "Ketersediaan belum bisa dibaca sekarang." in html
    assert 'name="mulai"' not in html and 'class="v2-mgrid"' not in html


def test_kabar_tersimpan_memakai_role_status():
    # Act
    html = _halaman(tampilan=_tampilan(tersimpan=True))

    # Assert
    assert 'role="status"' in html and "Usulan jadwal sudah diterima." in html


def test_ringkas_blok_menggabung_hari_berurutan_dengan_jam_sama():
    # Act
    hasil = kv2.ringkas_blok(AKTIF + ((7, 540, 600), (7, 660, 720)))

    # Assert
    assert hasil == [("Senin–Rabu", "15.00–19.00"), ("Kamis", "16.00–19.00"), ("Sabtu", "09.00–12.00"),
                     ("Minggu", "09.00–10.00, 11.00–12.00")]
