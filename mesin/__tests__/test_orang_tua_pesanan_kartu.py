"""Kartu Peta Kemampuan di halaman orang tua: satu pintu ke pembayaran akun anak (F2c)."""
import orang_tua_pages as halaman
import pesanan_pages
import pesanan_permukaan


def test_tanpa_pesanan_dan_cek_selesai_menawarkan_buka_peta_dengan_harga():
    # Arrange / Act
    html = halaman._blok_pesanan(None, True)
    # Assert
    assert 'href="%s"' % pesanan_permukaan.RUTE_MURID.status in html
    assert "Buka Peta Kemampuan · Rp49.000" in html


def test_tanpa_pesanan_dan_cek_belum_selesai_kartu_tidak_tampil():
    assert halaman._blok_pesanan(None, False) == ""


def test_belum_bayar_tidak_mengulang_instruksi_qris_dan_menautkan_pembayaran():
    status = next(s for s in pesanan_pages.COPY_STATUS if s != pesanan_pages.STATUS_SUDAH_DIBAYAR)
    html = halaman._blok_pesanan(status, True)
    assert "QRIS" not in html
    assert pesanan_permukaan.RUTE_MURID.status in html


def test_sudah_dibayar_belum_terbit_dengan_purna_satu_baris_janji_tanpa_tautan_potongan_atau_form():
    # Arrange
    import pesanan_voucher_pages as hv
    from pesanan_murid_kit import KEADAAN_TERLAMBAT as DASAR
    # Act
    html = halaman._blok_pesanan(pesanan_pages.STATUS_SUDAH_DIBAYAR, True, DASAR)
    # Assert
    assert hv.teks_janji(DASAR) in html and html.count(hv.COPY_TERLAMBAT) == 1 and hv.COPY_JANJI not in html
    assert "<button" not in html and "<form" not in html and "pilih" not in html
    assert "Pembayaran diterima. Laporan sedang disiapkan." in html
    # Ikut mockup (8 Des 2026): setelah lunas tidak ada tautan ke halaman Pembayaran / "Lihat potongan".
    assert f'href="{pesanan_permukaan.RUTE_MURID.status}"' not in html
    assert "Lihat potongan" not in html


def test_lunas_laporan_terbit_ikut_mockup_lencana_fokus_dan_buka_laporan_saja():
    # Arrange
    import pesanan_voucher_pages as hv
    from dataclasses import replace
    from pesanan_murid_kit import KEADAAN_TERLAMBAT as DASAR
    terbit_purna = replace(DASAR, terbit="2026-11-19T10:00:00", terlambat=False)
    # Act
    html = halaman._blok_pesanan(pesanan_pages.STATUS_SUDAH_DIBAYAR, True, terbit_purna, True)
    # Assert: peta-kemampuan-harga.html "setelah lunas" = lencana, fokus, satu tombol buka laporan.
    assert halaman.COPY_PESANAN_LUNAS_TERBIT in html
    assert hv.COPY_TERBIT not in html                      # tanpa baris kedua "Laporan sudah terbit."
    assert f'href="{pesanan_permukaan.RUTE_MURID.status}"' not in html and "Lihat potongan" not in html
    assert html.count(halaman.COPY_BUKA_LAPORAN) == 1
    assert "Perkiraan terbit menyusul" not in html


def test_belum_dibayar_dengan_purna_tidak_menambah_baris_janji():
    from pesanan_murid_kit import KEADAAN_TERLAMBAT as DASAR
    status = next(s for s in pesanan_pages.COPY_STATUS if s != pesanan_pages.STATUS_SUDAH_DIBAYAR)
    assert "dijanjikan" not in halaman._blok_pesanan(status, True, DASAR)


def test_sudah_dibayar_tanpa_purna_tetap_seperti_semula():
    html = halaman._blok_pesanan(pesanan_pages.STATUS_SUDAH_DIBAYAR, True, None)
    assert "dijanjikan" not in html


def test_sudah_dibayar_menampilkan_status_tanpa_tombol_bayar():
    html = halaman._blok_pesanan(pesanan_pages.STATUS_SUDAH_DIBAYAR, True)
    assert "Pembayaran diterima" in html
    assert pesanan_permukaan.RUTE_MURID.status not in html
