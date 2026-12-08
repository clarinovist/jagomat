"""Jumlah Private/Mini guru dan tab Murid ikut mockup: dihitung dari penempatan, nama paket dari katalog, strip bila kosong."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_guru_akun as G  # noqa: E402
import admin_guru_baca as B  # noqa: E402
import admin_guru_rumah_pages as rumah  # noqa: E402
import paket_belajar_katalog as katalog  # noqa: E402

ID_GURU = "akun_" + "9" * 32


def _detail(*, privat=0, mini=0, total=3, anak=()):
    baris = B.BarisGuru(ID_GURU, "Guru Uji", G.ASAL_ADMIN, "Lembaga Uji", G.PERAN_ANGGOTA, None, total,
                        "Sen 16.00", False, None, None, jumlah_privat=privat, jumlah_mini=mini)
    guru = G.GuruRingkas(ID_GURU, "Guru Uji", G.ASAL_ADMIN, "Lembaga Uji", G.PERAN_ANGGOTA, 1, 2, None)
    return B.DetailGuru(
        guru=guru, baris=baris, anak=anak, total_anak=total, pemakaian=None, sinyal=None,
        jadwal="Sen 16.00", jadwal_menunggu=False, jadwal_tersedia=True, kelas=None, kelas_tersedia=True,
        honor_aktif=False, honor=None, honor_riwayat=(), rekening=None, jurnal=(), gagal_jurnal=False,
        ruang_kelas=None,
    )


def test_jumlah_jenis_menghitung_private_dan_mini_per_guru():
    # Arrange
    penempatan = {ID_GURU: {1: katalog.KODE_PRIVATE, 2: katalog.KODE_MINI, 3: katalog.KODE_MINI}, "lain": {}}

    # Act
    hasil = B._jumlah_jenis(penempatan)

    # Assert
    assert hasil == {ID_GURU: (1, 2), "lain": (0, 0)}


def test_nama_paket_memakai_katalog_dan_strip_tanpa_kode():
    # Act and Assert
    assert B._nama_paket(katalog.KODE_MINI) == katalog.ambil(katalog.KODE_MINI).nama
    assert B._nama_paket(None) is None
    assert B._nama_paket("kode-tak-dikenal") == "kode-tak-dikenal"


def test_ringkasan_dan_baris_daftar_memuat_jumlah_private_dan_mini():
    # Arrange
    data = _detail(privat=2, mini=1, total=3)

    # Act
    ringkasan = rumah.render_detail(data, peta_nama={})
    baris = rumah._baris_tabel(data.baris, True)

    # Assert
    assert "2 Private · 1 Mini" in ringkasan
    assert "2 Private · 1 Mini" in baris


def test_tab_murid_memuat_kolom_paket_dan_strip_tanpa_penempatan():
    # Arrange
    anak = (B.AnakGuru(1, "Anak Uji", 3, "Paket Uji"), B.AnakGuru(2, "Anak Dua", None, None))
    data = _detail(anak=anak, total=2)

    # Act
    isi = rumah.render_detail(data, tab="murid", peta_nama={})

    # Assert
    assert '<td data-l="Paket">Paket Uji</td>' in isi
    assert '<td data-l="Paket"><span class="admin-redup">—</span></td>' in isi
    assert "Paket" in isi.split("<thead>", 1)[1].split("</thead>", 1)[0]
