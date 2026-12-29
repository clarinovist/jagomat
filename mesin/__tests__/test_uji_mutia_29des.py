"""Regresi temuan daftar uji Mutia 29 Des 2026: ganti guru (C18), kabar foto (C10), tombol selesai (C11), alasan laporan
terkunci (C13), target Peta (B12), pesan konsultasi (B16). Data sintetis."""
from __future__ import annotations

import re
import urllib.parse
from datetime import datetime

import pytest

import admin_penempatan_pages as penempatan_pages
import admin_store
import guru_izin
import guru_kalender_pages
import guru_v2_pages
import jadwal_dasar as jd
import jadwal_store as js
import kapasitas_baca
import kelas_kit
import orang_tua_pages
import penempatan_baca
import peta_style_laporan_v3 as gaya_v3
import tugas_anak_pages
from cek_http_kit import AKUN_A, AKUN_B
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401
from test_admin_ganti_guru_pemegang import (_ganti, _guru, _jumlah_ganti, _kartu, _murid, _siapkan, admin,  # noqa: F401
                                            guru_a_luas, jam_tetap, siap)

URL_WA = "https://wa.me/620000000000"
LAMPIRAN_KOSONG = {"coretan": {}, "foto": []}


def _sesi(oid: str) -> list:
    with js.buka(admin_store.BAWAAN) as kon:
        return penempatan_baca.sesi_mendatang_order(kon, oid, kelas_kit.KINI)


def _izin(guru: str, sesi: dict) -> int:
    nomor = guru_izin.ajukan(guru, jd.tanggal_wib(sesi["mulai"]).isoformat(), "Keperluan keluarga", kini=kelas_kit.KINI)
    guru_izin.putus(nomor, "disetujui", oleh="admin", kini=kelas_kit.KINI)
    return nomor


def test_pengganti_satu_sesi_tetap_bisa_mengambil_semua_sesi(siap, admin, guru_a_luas, jam_tetap):  # noqa: F811
    oid = _siapkan(siap, admin)
    sesi = _sesi(oid)[2]
    izin = _izin(_guru(AKUN_B[0]), sesi)
    guru_izin.tetapkan_pengganti(sesi["id"], izin_id=izin, cara="pengganti", guru_id=guru_a_luas, oleh="admin",
                                 kini=kelas_kit.KINI)
    assert _kartu(siap, admin)[1] == [guru_a_luas]
    assert _ganti(siap, admin, oid, guru_a_luas) == 303
    assert (_murid(AKUN_A[0]), _murid(AKUN_B[0])) == ([oid], [])


def test_calon_yang_izin_tetap_ditolak_dan_alasannya_tampil(siap, admin, guru_a_luas, jam_tetap):  # noqa: F811
    oid = _siapkan(siap, admin)
    _izin(guru_a_luas, _sesi(oid)[2])
    _nama, calon, isi = _kartu(siap, admin)
    assert calon is None and penempatan_pages.COPY_GANTI_TANPA_CALON in isi
    assert _ganti(siap, admin, oid, guru_a_luas) == 409 and _jumlah_ganti() == 0


def test_bentrok_dengan_murid_lain_tetap_ditolak(siap, admin, guru_a_luas, jam_tetap, monkeypatch):  # noqa: F811
    oid = _siapkan(siap, admin)
    asli, bentrok = kapasitas_baca.sesi_semua, _sesi(oid)[2]
    lain = {"id": 999999, "mulai": bentrok["mulai"], "menit": bentrok["menit"], "guru": guru_a_luas, "order_id": "kor_lain"}
    monkeypatch.setattr(kapasitas_baca, "sesi_semua", lambda kon: asli(kon) + [lain])
    assert _kartu(siap, admin)[1] is None
    assert _ganti(siap, admin, oid, guru_a_luas) == 409 and _jumlah_ganti() == 0


@pytest.mark.parametrize("berhasil, kelas, bukan", [(True, "la-baik-foto", "la-galat-foto"),
                                                   (False, "la-galat-foto", "la-baik-foto")])
def test_kabar_foto_membedakan_berhasil_dan_gagal(berhasil, kelas, bukan):
    isi = tugas_anak_pages._cara_mengerjakan(1, LAMPIRAN_KOSONG, "Kabar", foto_tersimpan=berhasil)
    assert kelas in isi and bukan not in isi


def _detail(**ubah) -> dict:
    return {"wib": datetime(2026, 12, 29, 16), "mulai": "2026-12-29T09:00:00", "menit": 60, "judul": "Private: Uji",
            "ke": 1, "id": 1, "jenis": "private", "guru_utama": "Guru Uji", "status": "akan_datang", "pengganti": False, "laporan_href": None, "laporan_alasan": None, **ubah}


@pytest.mark.parametrize("panel", [guru_v2_pages._panel_detail, guru_kalender_pages._panel_detail])
def test_panel_jadwal_menyebut_alasan_laporan_belum_bisa_diisi(panel):
    assert "Pertemuan belum dimulai." in panel(_detail(laporan_alasan="Pertemuan belum dimulai."))
    terbuka = panel(_detail(laporan_href="/guru/pertemuan/1"))
    assert "Isi laporan sesi" in terbuka and "belum dimulai" not in terbuka


def test_target_peta_berada_di_atas_garis_jalur():
    aturan = re.search(r"(?m)^\.ortu-peta-v3-ujung-st \{(.*?)\}", gaya_v3.GAYA_PETA_V3, re.S).group(1)
    assert "position: relative" in aturan and "z-index: 1" in aturan and "background: transparent" not in aturan


def test_konsultasi_membawa_pesan_siap_kirim_dengan_kode_murid():
    isi = orang_tua_pages._kartu_konsultasi(URL_WA, "JM-K7P-4QX")
    href = re.search(r'href="([^"]+)"', isi).group(1)
    teks = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)["text"][0]
    assert "Konsultasi 20 menit" in teks and "JM-K7P-4QX" in teks
    assert f'href="{URL_WA}"' in orang_tua_pages._kartu_konsultasi(URL_WA)


def test_jarak_kalimat_urutan_peta_tidak_dikalahkan_aturan_paragraf_umum():
    """`.ortu-peta-v3-st p` (margin 0) lebih spesifik daripada satu kelas, jadi nomor pulau pertama menimpa kalimatnya."""
    aturan = re.search(r"(?m)^\.ortu-peta-v3-st \.ortu-peta-v3-urut-teks-st \{(.*?)\}", gaya_v3.GAYA_PETA_V3, re.S).group(1)
    assert "margin-bottom" in aturan
