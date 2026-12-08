"""Render peta kapasitas admin (B1-B5): kartu detail sel, legenda, lencana pengajuan, tabel guru. Data sintetis."""
from datetime import date

import pytest

import admin_kapasitas_pages as halaman
import kapasitas as k

SENIN = date(2026, 12, 7)
G_SARI = "akun_" + "a" * 32
G_BUDI = "akun_" + "b" * 32
NAMA = {G_SARI: "Kak Sari", G_BUDI: "Pak Budi"}


def test_detail_tanpa_sel_terpilih_tetap_tampil_dengan_petunjuk():
    isi = halaman.detail_sel(SENIN, None, {}, NAMA, {}, frozenset())

    assert 'class="kap-detail"' not in isi
    assert "Pilih satu sel — lihat guru yang masih kosong dan sesi yang sudah terisi di jam itu." in isi


def test_detail_sel_terpilih_memisahkan_sesi_dan_izin_dalam_hitungan():
    # Arrange: Kak Sari izin pada Senin itu, Pak Budi punya sesi
    peta = {(1, 900): k.Sel((), (G_SARI, G_BUDI))}
    izin = frozenset({(G_SARI, SENIN)})

    # Act
    isi = halaman.detail_sel(SENIN, (1, 900), peta, NAMA, {}, izin)

    # Assert
    assert "Senin 7 Des pukul 15.00 WIB" in isi
    assert "0 guru kosong · 1 sesi terisi" in isi
    assert "Masih kosong" in isi and "Tidak ada." in isi
    assert "Kak Sari" in isi and "Izin" in isi
    assert "Pak Budi" in isi and "Sesi" in isi
    assert "Pilih satu sel" not in isi


def test_detail_sel_kosong_menyebut_nama_guru_dan_kelas_bila_ada():
    peta = {(1, 900): k.Sel((G_SARI,), (G_BUDI,))}

    isi = halaman.detail_sel(SENIN, (1, 900), peta, NAMA, {G_SARI: (1, 6)}, frozenset())

    assert "1 guru kosong · 1 sesi terisi" in isi
    assert "Kak Sari · Kelas 1–6" in isi


def test_detail_sel_tanpa_guru_berjadwal_menyebut_tidak_ada_guru():
    isi = halaman.detail_sel(SENIN, (1, 900), {}, NAMA, {}, frozenset())

    assert "Tidak ada guru berjadwal." in isi


@pytest.mark.parametrize("jumlah_kosong, kelas", [
    (0, "kap-penuh"), (1, "kap-tipis"), (2, "kap-banyak"), (3, "kap-banyak"), (4, "kap-banyak"), (5, "kap-banyak"),
    (9, "kap-banyak"),
])
def test_kelas_sel_mengikuti_jumlah_guru_kosong(jumlah_kosong, kelas):
    isi = k.Sel(tuple("akun_%02d" % i for i in range(jumlah_kosong)), ())

    assert halaman.kelas_sel(isi) == kelas


def test_sel_di_luar_jam_layanan_memakai_kelas_luar():
    assert halaman.kelas_sel(None) == "kap-luar"


def test_legenda_memuat_empat_tingkat_seperti_mockup():
    isi = halaman.legenda()

    for label in ("0 guru", "1 guru", "2 guru atau lebih", "Di luar jam layanan"):
        assert label in isi


def test_daftar_guru_memuat_lencana_izin_ajukan_ubah_dan_tautan_isi_jadwal():
    baris = [{"guru": G_SARI, "nama": "Kak Sari", "blok_teks": "Senin 15.00–17.00", "total": 120, "terisi": 60,
              "kelas_html": "", "izin_tgl": "17 Des", "ajukan": True}]

    isi = halaman.daftar_guru(baris, {G_SARI: (1, 6)})

    assert "Izin 17 Des" in isi and "Ajukan ubah" in isi
    assert 'href="/admin/jadwal/kapasitas?guru=%s"' % G_SARI in isi and "Isi jadwal" in isi
    assert "SD 1–6 · 1 jam kosong · 1 jam terisi" in isi
    assert "<meter" not in isi


def test_daftar_guru_tanpa_jam_tetap_tetap_memuat_tautan_isi_jadwal():
    baris = [{"guru": G_BUDI, "nama": "Pak Budi", "blok_teks": "Belum ada jadwal tetap", "total": 0, "terisi": 0,
              "kelas_html": "", "izin_tgl": None, "ajukan": False}]

    isi = halaman.daftar_guru(baris, {})

    assert "Pak Budi" in isi and "Isi jadwal" in isi
    assert "SD " not in isi and "0 jam kosong · 0 jam terisi" in isi


def test_kartu_pengajuan_menggabungkan_izin_dan_usulan_dengan_lencana_dan_tinjau():
    ubah = [{"guru": G_SARI, "nama": "Kak Sari", "selisih": "Hapus Jumat 16.00–17.00", "mulai": "4 Jan",
             "dampak": "1 sesi terdampak: Kelompok Data (Jumat 16.00)"}]

    isi = halaman.kartu_pengajuan(izin_html="<p>BLOK IZIN</p>", ubah=ubah, jumlah=2)

    assert "Perlu keputusan" in isi and '<span class="kap-tanda">2</span>' in isi
    assert "BLOK IZIN" in isi
    assert "Kak Sari · hapus Jumat 16.00–17.00" in isi and "mulai 4 Jan" in isi
    assert 'href="/admin/jadwal/tetap/%s"' % G_SARI in isi and "Tinjau" in isi
    assert 'name="putusan"' not in isi


def test_tautan_sel_di_peta_hanya_di_escape_sekali():
    peta = {(1, 900): k.Sel((G_SARI,), ())}

    isi = halaman.tabel_peta(SENIN, peta, None)

    assert 'href="/admin/jadwal/kapasitas?minggu=2026-12-07&amp;sel=1-900"' in isi
    assert "&amp;amp;" not in isi


def test_kartu_pengajuan_kosong_tidak_tampil():
    assert halaman.kartu_pengajuan(izin_html="", ubah=[], jumlah=0) == ""
