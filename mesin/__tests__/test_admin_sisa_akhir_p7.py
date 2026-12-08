"""Sisa akhir lintas layar admin ikut mockup (P7, 8 Des 2026).

Chip "berikutnya" teal di Kelompok Mini, kolom Transaksi di Laporan, judul kartu Buat akun guru hanya di jalur lama,
dan preselect aksi bulk lewat query GET (allow-list; POST tidak berubah).
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import admin_bulk_http
import admin_laporan_pages
import admin_pages
import jadwal_admin_pages
from admin_contracts import AKSI_CABUT_SESI, AKSI_RESET_SANDI
from test_admin_http_c import server, _minta, _login, SANDI_ADMIN


def test_status_berikutnya_memakai_chip_teal():
    isi = jadwal_admin_pages._chip_status("berikutnya")
    assert "admin-chip-teal" in isi and "berikutnya" in isi


def test_status_selesai_hijau_dan_status_lain_netral():
    assert "admin-chip-baik" in jadwal_admin_pages._chip_status("selesai · laporan terkirim")
    assert "admin-chip-netral" in jadwal_admin_pages._chip_status("terjadwal")


def test_kolom_angka_laporan_memakai_transaksi_untuk_pemasukan():
    assert admin_laporan_pages._kolom(True) == ("Pemasukan", "Transaksi")
    assert admin_laporan_pages._kolom(False) == ("Honor", "Guru")


def test_form_buat_guru_tanpa_jejak_tidak_mengulang_judul_kartu():
    isi = admin_pages.form_buat_keluarga("csrf-uji", "tinjauan-uji", jejak=False)
    assert "<h2>Buat akun guru</h2>" not in isi and 'name="alias"' in isi and 'name="reauth"' in isi


def test_form_buat_jalur_lama_tetap_memuat_judul_kartu():
    isi = admin_pages.form_buat_keluarga("csrf-uji", "tinjauan-uji")
    assert "<h2>Buat akun guru</h2>" in isi


def test_aksi_awal_menerima_hanya_allow_list():
    assert admin_bulk_http._aksi_awal("") == ""
    assert admin_bulk_http._aksi_awal(AKSI_CABUT_SESI) == AKSI_CABUT_SESI
    with pytest.raises(ValueError):
        admin_bulk_http._aksi_awal("account_teacher_create")


def test_opsi_aksi_menandai_hanya_aksi_terpilih():
    isi = admin_bulk_http._opsi_aksi(AKSI_CABUT_SESI)
    assert 'value="%s" selected' % AKSI_CABUT_SESI in isi
    assert 'value="%s" selected' % AKSI_RESET_SANDI not in isi
    assert 'value="%s"' % AKSI_RESET_SANDI in isi


def test_pilih_bulk_get_dengan_aksi_memilihkan_opsi(server):
    token = _login(server, "Admin-C", SANDI_ADMIN)
    kode, isi, _ = _minta(server, "/admin/bulk/pilih?peran=murid&aksi=account_session_revoke", cookie=token)
    assert kode == 200 and 'value="account_session_revoke" selected' in isi


def test_pilih_bulk_get_dengan_aksi_di_luar_allow_list_ditolak(server):
    token = _login(server, "Admin-C", SANDI_ADMIN)
    kode, isi, _ = _minta(server, "/admin/bulk/pilih?peran=murid&aksi=account_teacher_create", cookie=token)
    kode_peran_asing, _, _ = _minta(server, "/admin/bulk/pilih?peran=alien", cookie=token)
    assert kode == kode_peran_asing != 200 and " selected" not in isi
