"""Nama dan penjelasan semua sakelar fitur ditulis untuk Pemilik: singkat, tanpa istilah teknis, dan jujur saat mati.

Murni teks dan renderer (tanpa DB, tanpa server).
"""
from __future__ import annotations

import html
import re
import runpy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_sakelar_pages as ui  # noqa: E402
import admin_style  # noqa: E402
import feature_switch as fs  # noqa: E402
import pengaturan_les as pl  # noqa: E402
import sakelar_les_teks  # noqa: E402
import sakelar_registry as reg  # noqa: E402

BATAS_NAMA, BATAS_HIDUP, BATAS_MATI = 50, 160, 230  # huruf; lebih dari ini tidak terbaca sekali lihat di HP
ISTILAH_TEKNIS = re.compile(
    r"\b(env|server|database|db|revisi|prasyarat|bawaan|modul|gerbang|sakelar|rute|skema|antrean|terkurasi|bertimer|"
    r"v\d+|\w+_\w+)\b", re.I)


def _semua_teks():
    """{kunci: (nama, saat hidup, saat mati)} untuk sakelar fitur dan sakelar Pengaturan les."""
    fitur = {n: (reg.info(n).label, reg.info(n).dampak, reg.info(n).akibat_mati) for n in fs.NAMA_SAKELAR}
    les = {k: (pl.DEFINISI[k][2], sakelar_les_teks.teks(k).dampak, sakelar_les_teks.teks(k).akibat_mati)
           for k in pl.KUNCI_SAKELAR_LES}
    return {**fitur, **les}


def _baris(isi, kunci):
    id_ = ui.id_kartu(kunci) if kunci in fs.NAMA_SAKELAR else ui.id_baris(kunci)
    return re.search(r'<li class="admin-sakelar-baris[^"]*" id="%s".*?</div></li>' % re.escape(id_), isi, re.S).group(0)


def test_nama_tidak_kembar_dan_penjelasan_singkat():
    semua = _semua_teks()
    assert len({nama for nama, _h, _m in semua.values()}) == len(semua)
    for kunci, (nama, hidup, mati) in semua.items():
        assert 0 < len(nama) <= BATAS_NAMA, kunci
        assert hidup.endswith(".") and len(hidup) <= BATAS_HIDUP, kunci
        assert mati.endswith(".") and len(mati) <= BATAS_MATI, kunci


def test_teks_tanpa_istilah_teknis_dan_tanda_khusus():
    for kunci, bagian in _semua_teks().items():
        for teks in bagian:
            assert not ISTILAH_TEKNIS.search(teks), (kunci, ISTILAH_TEKNIS.search(teks))
            assert html.escape(teks, quote=True) == teks, kunci  # tanda kutip dan ampersand tampil rusak di dialog


@pytest.mark.parametrize("hidup", [True, False])
def test_panel_selalu_menampilkan_saat_hidup_dan_saat_mati(hidup):
    daftar = tuple(fs.Sakelar(n, hidup, 1, "db") for n in fs.NAMA_SAKELAR)
    les = {**{k: v[1] for k, v in pl.DEFINISI.items()}, **{k: hidup for k in pl.KUNCI_SAKELAR_LES}}
    isi = ui.bagian(daftar, boleh=frozenset(_semua_teks()), token=("csrf", "tinjauan"), les=les).tabel
    for kunci, (_nama, saat_hidup, saat_mati) in _semua_teks().items():
        baris = _baris(isi, kunci)
        assert "<b>Saat hidup:</b> %s</p>" % saat_hidup in baris, kunci
        assert "<b>Saat mati:</b> %s</p>" % saat_mati in baris, kunci


def test_peringatan_mati_menyebut_yang_kena_ke_orang_tua_yang_sudah_membayar():
    mati = {kunci: bagian[2] for kunci, bagian in _semua_teks().items()}
    assert "masa paketnya tetap berjalan" in mati["PAKET_BELAJAR"] and "masuk kelas" in mati["PAKET_BELAJAR"]
    assert "masa langganannya tetap berjalan" in mati["LATIHAN_HARIAN"]
    assert "sudah lunas" in mati["OSN_LOMBA"]
    assert "Laporan Perkembangan" in mati["FUNNEL_AKTIF"]
    assert "Halaman orang tua tidak bisa dibuka" in mati["DAFTAR_AKUN_ANAK"]


def test_mematikan_transfer_tidak_menakuti_soal_pembayaran_lain():
    """Sakelar ini hanya menutup transfer Peta Kemampuan; tiga pembayaran lain punya jalurnya sendiri."""
    mati = reg.info("PESANAN_TRANSFER_AKTIF").akibat_mati
    assert "Peta Kemampuan tidak bisa dibayar" in mati
    assert all(nama in mati for nama in ("paket les", "Latihan Harian", "Paket Lomba")) and "tetap bisa" in mati


def test_baris_terkunci_tidak_menghimpit_nama_dan_penjelasan_selebar_kartu_di_hp():
    """Tanpa batas lebar, kalimat syarat di kolom kanan membuat nama sakelar pecah satu huruf per baris."""
    css = admin_style.GAYA_ADMIN
    kolom = css.index(".admin-sakelar-area .admin-sakelar-aksi { max-width: 22rem; }")
    hp = re.search(r"@media \(max-width: 32rem\) \{ \.admin-sakelar-area .*", css[kolom:]).group(0)
    assert ".admin-sakelar-area .admin-sakelar-aksi { max-width: 10rem; }" in hp
    assert ".admin-sakelar-area .admin-sakelar-ket { grid-row: 2; grid-column: 1 / -1; }" in hp
    # Saringan menyembunyikan baris lewat [hidden]; aturannya harus sesudah display: grid supaya tetap menang.
    assert css.index(".admin-sakelar-baris[hidden]") > css.index(hp)
    isi = ui.bagian(tuple(fs.Sakelar(n, False, 1, "db") for n in fs.NAMA_SAKELAR)).tabel
    assert isi.count('class="admin-sakelar-ket"') == isi.count('<div id="ket-') == len(_semua_teks())


def test_sakelar_les_baru_tanpa_penjelasan_ditolak_saat_impor(monkeypatch):
    monkeypatch.setattr(pl, "KUNCI_SAKELAR_LES", tuple(pl.KUNCI_SAKELAR_LES) + ("sakelar_baru_aktif",))
    with pytest.raises(RuntimeError, match="KUNCI_SAKELAR_LES"):
        runpy.run_path(sakelar_les_teks.__file__)
