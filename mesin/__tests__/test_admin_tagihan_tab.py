"""Halaman Tagihan bertab (K1b): Ringkasan / Bukti (n) / Perjalanan lewat ?tab=, zona refund hanya di Ringkasan,
anak sebagai tombol ke detail anak, dan zona refund per jenis (Peta, Latihan Harian, Paket Belajar). Data sintetis."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_pembayaran_semua as bayar_semua  # noqa: E402
import admin_pesanan_detail_pages as dui  # noqa: E402
import admin_pesanan_http as ap  # noqa: E402
import admin_tagihan_pages as tagihan_ui  # noqa: E402
from admin_pesanan_kit import login_admin, minta_admin, order_lunas  # noqa: E402
from pesanan_http_kit import bayar, jam, keluarga, server, tertutup  # noqa: E402,F401

KOTAK = "/admin/pesanan"


@pytest.fixture()
def admin(bayar):
    return login_admin(bayar)


@pytest.fixture()
def lunas(bayar, admin):
    order, _trx = order_lunas(bayar, admin)
    return order["order_id"]


def _halaman(bayar, admin, order_id, tab=None):
    jalur = KOTAK + "/tagihan?kode=" + order_id + ("" if tab is None else "&tab=" + tab)
    kode, isi, _t = minta_admin(bayar, jalur, admin)
    assert kode == 200
    return isi


def test_tab_bagian_menandai_tab_aktif_dan_menghitung_bukti():
    isi = tagihan_ui.tab_bagian("kor_" + "a" * 32, tagihan_ui.TAB_BUKTI, 2)
    assert isi.count('aria-selected="true"') == 1 and 'aria-selected="true"' in isi
    assert "Bukti (2)" in isi and 'role="tablist"' in isi


@pytest.mark.parametrize("nilai,hasil", [(None, "ringkasan"), ("", "ringkasan"), ("asing", "ringkasan"),
                                         ("bukti", "bukti"), ("perjalanan", "perjalanan")])
def test_tab_dari_nilai_asing_jatuh_ke_ringkasan(nilai, hasil):
    assert tagihan_ui.tab_dari(nilai) == hasil


def test_default_dan_tab_asing_menampilkan_ringkasan_dengan_zona_refund(bayar, admin, lunas):
    for tab in (None, "asing"):
        isi = _halaman(bayar, admin, lunas, tab)
        assert "<h2>Ringkasan</h2>" in isi and "<h2>Bukti</h2>" not in isi
        assert 'name="transfer_balik"' in isi


def test_tab_perjalanan_tanpa_zona_refund(bayar, admin, lunas):
    isi = _halaman(bayar, admin, lunas, "perjalanan")
    assert "<h2>Perjalanan</h2>" in isi and "<h2>Ringkasan</h2>" not in isi
    assert 'name="transfer_balik"' not in isi and 'name="nominal"' not in isi


def test_anak_menjadi_tombol_ke_detail_anak_admin(bayar, admin, lunas):
    isi = _halaman(bayar, admin, lunas)
    assert re.search(r'<a class="admin-tombol[^"]*" href="/admin\?section=siswa&amp;id=\d+">Anak', isi)


def test_zona_kelas_tampil_untuk_paket_bisa_direfund_dan_kosong_selain_itu():
    # Paket Belajar (5 Des 2026): zona refund tampil bila bisa direfund; tanpa token (baca saja) tidak ada form.
    lunas = {"jenis": bayar_semua.JENIS_KELAS, "status": bayar_semua.S_LUNAS, "bisa_refund": True,
             "rupiah": 250000, "nominal": 250000}
    zona_kelas = ap._zona_tagihan(lunas, False, None)
    assert dui.COPY_KEBIJAKAN_REFUND_KELAS in zona_kelas and "name=\"transfer_balik\"" not in zona_kelas
    assert "belum didukung" not in zona_kelas
    zona_form = ap._zona_tagihan(lunas, False, ("csrf-sintetis", "tinjauan-sintetis"))
    assert "name=\"transfer_balik\"" in zona_form and dui.COPY_KONFIRMASI_REFUND_KELAS in zona_form
    assert ap._zona_tagihan({**lunas, "bisa_refund": False}, False, None) == ""
    # Latihan Harian (5 Des 2026): zona refund ikut tampil; tanpa token (baca saja) tidak ada form.
    zona_harian = ap._zona_tagihan({"jenis": bayar_semua.JENIS_HARIAN, "status": bayar_semua.S_LUNAS,
                                    "bisa_refund": True, "rupiah": 49000, "nominal": 49001}, False, None)
    assert "belum didukung" not in zona_harian and "Akses Latihan Harian anak langsung berhenti" in zona_harian
    assert "name=\"transfer_balik\"" not in zona_harian


def test_bukti_kosong_hanya_kalimat_tanpa_tabel_dan_petunjuk_geser():
    isi = tagihan_ui.bukti([])
    assert tagihan_ui.COPY_BUKTI_KOSONG in isi
    assert "<table" not in isi and "admin-geser" not in isi and "admin-kosong" not in isi
    assert 'class="admin-meta admin-bukti-kosong"' in isi


def test_bukti_berisi_tampil_daftar_butir_dengan_chip_dan_tautan_buka():
    bukti = {"nomor": 1, "keadaan": "menunggu", "waktu": None, "mime": "image/jpeg", "ukuran": 1024,
             "jalur": "/admin/pesanan/bukti?id=1"}
    isi = tagihan_ui.bukti([bukti])
    assert '<ul class="kurikulum-daftar" aria-label="Bukti transfer">' in isi
    assert "<table" not in isi and "admin-geser" not in isi and tagihan_ui.COPY_BUKTI_KOSONG not in isi
    assert '<section class="admin-kartu"><ul class="kurikulum-daftar"' in isi and "admin-kartu-tabel" not in isi
    assert 'admin-chip admin-chip-perhatian">Menunggu</span>' in isi and ">Buka</a>" in isi


@pytest.mark.parametrize("keadaan, teks_chip, nada", [
    ("menunggu", "Menunggu", "perhatian"),
    ("diputuskan", "Sudah diputuskan", "netral"),
    ("dihapus", "Dihapus (retensi)", "netral"),
])
def test_chip_keadaan_bukti_mengikuti_status_bukti(keadaan, teks_chip, nada):
    bukti = {"nomor": 2, "keadaan": keadaan, "waktu": None, "mime": "application/pdf", "ukuran": 2048, "jalur": None}
    isi = tagihan_ui.bukti([bukti])
    assert 'admin-chip admin-chip-%s">%s</span>' % (nada, teks_chip) in isi


def test_tab_bukti_tanpa_bukti_menampilkan_kalimat_biasa(bayar, admin, lunas):
    isi = _halaman(bayar, admin, lunas, "bukti")
    assert tagihan_ui.COPY_BUKTI_KOSONG in isi and "<h2>Bukti</h2>" not in isi
    assert 'aria-label="Bukti transfer"' not in isi
