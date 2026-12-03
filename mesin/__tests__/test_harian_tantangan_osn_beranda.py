"""Kartu "Tantangan OSN" di beranda anak tanpa les (4e-3b, 3 Des 2026): tautan ke alur Latihan Harian yang memuat
Tantangan OSN. Tidak tampil bila tingkat terakhir sudah Tantangan OSN, supaya entri OSN tidak ganda. Data sintetis.
"""
import harian_http
import harian_pages as P
import harian_tingkat as ht

KALIMAT = "Tantangan OSN · soal tipe olimpiade, 10 soal per latihan"
KODE_KELAS = "t3"


def test_kartu_tantangan_osn_memuat_kalimat_tautan_dan_label_sendiri():
    isi = P.kartu_tantangan_osn()
    assert KALIMAT in isi
    assert f'href="{P.ALAMAT_AWAL}"' in isi
    assert "Lihat Tantangan OSN" in isi and ">Mulai latihan<" not in isi  # tidak menduplikasi CTA beranda
    assert 'aria-labelledby="judul-osn-harian"' in isi and 'id="judul-osn-harian"' in isi


def test_kartu_tampil_bila_belum_pernah_latihan_atau_tingkat_kelas():
    assert harian_http._perlu_kartu_osn(None) is True
    assert harian_http._perlu_kartu_osn(KODE_KELAS) is True


def test_kartu_tidak_tampil_bila_tingkat_terakhir_sudah_tantangan_osn():
    assert harian_http._perlu_kartu_osn(ht.KODE_OSN_PEMULA) is False
    assert harian_http._perlu_kartu_osn(ht.KODE_OSN_LANJUT) is False
