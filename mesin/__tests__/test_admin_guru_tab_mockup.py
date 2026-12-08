"""Tab detail guru ikut mockup: Honor (periode berjalan, sesi, rekening disamarkan, riwayat), Riwayat, dan Pemakaian."""
from __future__ import annotations

import dataclasses
from datetime import date
from types import SimpleNamespace
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_guru_akun as G  # noqa: E402
import admin_guru_baca as B  # noqa: E402
import admin_guru_rumah_pages as rumah  # noqa: E402
import admin_usage_heatmap as heat  # noqa: E402

ID_GURU = "akun_" + "8" * 32
REKENING = {"bank": "Bank Contoh", "nomor_rekening": "0018812", "nama_pemilik": "Guru Contoh"}
REKAP = {"periode": "2026-12", "total_rupiah": 640000, "jumlah_sesi": 7, "status": "dihitung", "tanggal_bayar": 5}
RIWAYAT = ({"periode": "2026-11", "jumlah_sesi": 6, "total_rupiah": 480000, "status": "dibayar",
            "dibayar_pada": "2026-12-05T10:00:00"},)


def _detail(*, honor_aktif=True, honor=REKAP, riwayat=RIWAYAT):
    baris = B.BarisGuru(ID_GURU, "Guru Uji", G.ASAL_ADMIN, "Lembaga Uji", G.PERAN_ANGGOTA, None, 0,
                        "Sen 16.00", False, None, None)
    guru = G.GuruRingkas(ID_GURU, "Guru Uji", G.ASAL_ADMIN, "Lembaga Uji", G.PERAN_ANGGOTA, 1, 2, None)
    return B.DetailGuru(
        guru=guru, baris=baris, anak=(), total_anak=0, pemakaian=None, sinyal=None,
        jadwal="Sen 16.00", jadwal_menunggu=False, jadwal_tersedia=True, kelas=None, kelas_tersedia=True,
        honor_aktif=honor_aktif, honor=honor, honor_riwayat=riwayat, rekening=REKENING, jurnal=(),
        gagal_jurnal=False, ruang_kelas=None,
    )


def test_tanggal_utc_dibayar_dibaca_sebagai_tanggal_wib():
    # Act and Assert
    assert rumah._tanggal_utc_wib("2026-12-04T18:00:00") == "5 Des 2026"
    assert rumah._tanggal_utc_wib("2026-12-04T16:59:59") == "4 Des 2026"
    assert rumah._tanggal_utc_wib(None) == "—"


def test_tanggal_bayar_jatuh_di_bulan_sesudah_periode():
    # Act and Assert
    assert rumah._tanggal_bayar("2026-12", 5) == "5 Jan 2027"
    assert rumah._tanggal_bayar("2026-11", 5) == "5 Des 2026"


def test_label_periode_memakai_nama_bulan_penuh_dan_membiarkan_nilai_aneh():
    # Act and Assert
    assert rumah._label_periode("2026-12") == "Desember 2026"
    assert rumah._label_periode("kode-aneh") == "kode-aneh"


def test_rekening_hanya_menampilkan_empat_digit_terakhir():
    # Act and Assert
    assert rumah._rekening_samar(REKENING) == "****8812"
    assert rumah._rekening_samar({}) == "—"


def test_tab_honor_memuat_periode_berjalan_sesi_dan_riwayat_garis_waktu():
    # Arrange
    data = _detail()

    # Act
    isi = rumah.render_detail(data, tab="honor", peta_nama={}, rekening_token=("c", "t"))

    # Assert
    assert "Desember 2026 (berjalan)" in isi
    assert "dibayar 5 Jan 2027" in isi
    assert "setelah laporan terkirim" in isi
    assert "****8812" in isi
    assert '<ol class="admin-perjalanan">' in isi
    assert "November 2026" in isi
    assert "ditransfer 5 Des 2026" in isi
    assert 'href="/admin/honor"' in isi


def test_tab_honor_tanpa_token_rekening_tidak_punya_tombol_ubah():
    # Arrange
    data = _detail()

    # Act
    isi = rumah.render_detail(data, tab="honor", peta_nama={}, rekening_token=None)

    # Assert
    assert 'class="admin-aksi-ubah"' not in isi


def test_tab_honor_tanpa_rekap_tetap_menampilkan_pesan_dan_riwayat_kosong():
    # Arrange
    data = _detail(honor=None, riwayat=())

    # Act
    isi = rumah.render_detail(data, tab="honor", peta_nama={}, rekening_token=None)

    # Assert
    assert rumah.COPY_TANPA_HONOR in isi
    assert "Belum ada pembayaran tercatat." in isi


def test_riwayat_status_tampil_sebagai_garis_waktu_dengan_aksi_dan_oleh():
    # Arrange
    jurnal = (SimpleNamespace(pada=1_800_000_000, aksi="nonaktifkan", oleh="akun_admin_uji", revisi=1),)
    data = dataclasses.replace(_detail(), jurnal=jurnal)

    # Act
    isi = rumah.render_detail(data, tab="riwayat", peta_nama={})

    # Assert
    assert '<ol class="admin-perjalanan">' in isi
    assert "<strong>Nonaktifkan</strong>" in isi
    assert ", oleh " in isi


def test_pemakaian_menampilkan_angka_per_minggu_dan_kalimat_sinyal_dua_minggu():
    # Arrange
    minggu = (SimpleNamespace(senin=date(2026, 11, 2), sesi_dibuat=0),
              SimpleNamespace(senin=date(2026, 11, 9), sesi_dibuat=4))
    data = dataclasses.replace(_detail(), pemakaian=SimpleNamespace(minggu=minggu), sinyal=heat.SINYAL_NAIK)

    # Act
    isi = rumah.render_detail(data, tab="pemakaian", peta_nama={})

    # Assert
    assert "Sesi per minggu · 8 minggu" in isi
    assert '<span class="admin-meta">4</span>' in isi
    assert "membandingkan 2 minggu terakhir dengan 2 minggu sebelumnya" in isi
