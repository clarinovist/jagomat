"""Ikut mockup Harga & rekening (G1, 8 Des 2026): galat 409/503 berbentuk kartu galat, tombol Ubah berganti
Tutup saat baris terbuka dari server, dan chip transfer serta tombol rekening mengikuti rekening terisi.

Data SINTETIS. Tanpa I/O dan tanpa DB.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_harga_baca as baca  # noqa: E402
import admin_harga_pages as ui  # noqa: E402
import admin_rekening_pages as rekening_ui  # noqa: E402

TOKEN = ("csrf-sintetis", "tinjauan-sintetis")
KEADAAN_TERISI_SINTETIS = {
    "status": rekening_ui.KEADAAN_TERISI, "nama_bank": "Bank Contoh", "nomor": "1234567890",
    "atas_nama": "Jagomat Contoh", "revisi": 2, "diperbarui": "2026-12-01T03:05:00", "actor": "admin-contoh",
}
KEADAAN_KOSONG_SINTETIS = {"status": rekening_ui.KEADAAN_KOSONG}


def _tampilan():
    return baca.Tampilan(
        terpasang=True,
        produk=(baca.BarisProduk("private", "Private", 640_000, True, "", 591_000),
                baca.BarisProduk("mini", "Mini Class", 300_000, True, "", 251_000)),
        riwayat=(), harian=(baca.BarisHarian("bulanan", "Bulanan", 39_000),))


def _tokens():
    return {"private": TOKEN, "mini": TOKEN}


def test_galat_belum_dipasang_memakai_banner_dan_kartu_galat_dengan_coba_lagi():
    # Arrange / Act
    isi = ui.galat_belum_dipasang()

    # Assert
    assert 'class="admin-kartu admin-catatan" role="note"' in isi and "<b>Harga belum dipasang.</b>" in isi
    assert "admin-galat-kartu" in isi and 'role="alert"' in isi
    assert "Harga tidak bisa dimuat" in isi and ui.KALIMAT_GALAT_HARGA in isi and "Coba lagi" in isi


def test_galat_layanan_memakai_kartu_galat_dengan_coba_lagi():
    # Arrange / Act
    isi = ui.galat_layanan()

    # Assert
    assert "admin-galat-kartu" in isi and "Coba lagi" in isi
    assert ui.COPY_LAYANAN in isi


def test_galat_skema_rusak_tetap_memakai_kartu_galat_dengan_coba_lagi():
    isi = ui.galat_skema_rusak()
    assert "admin-galat-kartu" in isi and "Coba lagi" in isi


def test_baris_produk_terbuka_dari_server_menampilkan_tutup_bukan_ubah():
    # Arrange / Act
    isi = ui.halaman(_tampilan(), _tokens(), None, terbuka_untuk="private")

    # Assert
    assert 'href="#ubah-private"' not in isi
    assert 'href="%s#produk">Tutup</a>' % ui.RUTE in isi
    assert 'href="#ubah-mini"' in isi
    assert 'id="ubah-private" class="admin-ubah-baris admin-ubah-baris-terbuka"' in isi


def test_baris_produk_tertutup_ubah_dan_tutup_di_tombol_yang_sama_dipilih_css_target():
    """G1-34: tombol baris produk Ubah <-> Tutup (mockup); tidak ada Tutup kedua di bawah form."""
    import admin_style_payments
    import design_tokens as T
    isi = ui.halaman(_tampilan(), _tokens(), None)
    for medan in ("private", "mini"):
        assert ('admin-harga-ubah" href="#ubah-%s">Ubah</a><a class="admin-tombol admin-tombol-sekunder '
                'admin-tombol-kecil admin-harga-tutup" href="#produk">Tutup</a>' % medan) in isi
    assert isi.count('href="#produk">Tutup</a>') == isi.count('admin-harga-tutup"')
    css = "".join(f(T) for n, f in vars(admin_style_payments).items() if n.startswith("gaya") and callable(f))
    assert "tr:has(+ .admin-ubah-baris:target) .admin-harga-ubah" in css
    assert "tr:not(:has(+ .admin-ubah-baris:target)) .admin-harga-tutup" in css


def test_chip_transfer_hidup_hanya_bila_sakelar_dan_rekening_terisi():
    isi = rekening_ui.kartu_ubah(KEADAAN_TERISI_SINTETIS, None, sakelar_aktif=True)
    assert "Transfer hidup" in isi


def test_chip_transfer_tertutup_bila_rekening_kosong_walau_sakelar_hidup():
    isi = rekening_ui.kartu_ubah(KEADAAN_KOSONG_SINTETIS, TOKEN, sakelar_aktif=True)
    assert "Transfer tertutup" in isi and "Transfer hidup" not in isi


def test_isi_rekening_kosong_memakai_tombol_utama_dan_ubah_rekening_sekunder():
    kosong = rekening_ui.kartu_ubah(KEADAAN_KOSONG_SINTETIS, TOKEN)
    terisi = rekening_ui.kartu_ubah(KEADAAN_TERISI_SINTETIS, TOKEN)
    assert '<summary class="admin-tombol"><span class="admin-label-tertutup">Isi rekening</span>' in kosong
    assert ('<summary class="admin-tombol admin-tombol-sekunder"><span class="admin-label-tertutup">Ubah rekening</span>'
            in terisi)
