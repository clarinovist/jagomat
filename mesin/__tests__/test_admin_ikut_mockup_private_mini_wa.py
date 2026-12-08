"""Layar Jadwal Private, Kelompok Mini, dan Pesan WhatsApp mengikuti mockup "Admin Jagomat baru".

Mengunci struktur utama saja: "+ Buat slot" di kepala dengan form di dalam lipatan, pola orang tua terlipat dengan
jumlah menunggu, status slot sebagai chip, petunjuk Mini sebagai subjudul tanpa kotak amber, kolom Kursi sebelum
Pertemuan berikut, dan tab Antrean/Terkirim bergaris bawah dengan tautan Templat pesan kecil di bawah subjudul.
"""
from types import SimpleNamespace

import admin_pola
import jadwal_admin_pages as mini
import jadwal_private_admin_pages as pv
import wa_antrean
import wa_antrean_admin_http as wa_http

GURU = {"akun_" + "9" * 32: "guru-satu"}
TOKEN = {"csrf": "c", "tinjauan": "t"}
TOKEN_PRIVATE = {"csrf": "c", "tinjauan": "t", "buat": TOKEN, "batal": {}, "setujui": {}, "tolak": {},
                 "pola_setujui": {}, "pola_tolak": {}}


def test_aksi_kepala_private_membawa_form_buat_slot_dilipat():
    isi = pv.aksi_kepala(GURU, TOKEN)
    assert pv.COPY_BUAT_TOMBOL in isi and '<details class="admin-aksi-ubah">' in isi
    assert 'action="%s"' % pv.RUTE_SLOT in isi and 'name="guru_id"' in isi


def test_aksi_kepala_private_kosong_tanpa_guru_aktif():
    assert pv.aksi_kepala({}, TOKEN) == ""


def test_halaman_private_tidak_memuat_form_buat_slot_di_bawah_daftar():
    isi = pv.halaman([], [], GURU, TOKEN_PRIVATE)
    assert 'action="%s"' % pv.RUTE_SLOT not in isi
    assert pv.JUDUL_DAFTAR in isi


def test_halaman_private_tanpa_guru_menyebut_sebabnya_tanpa_form():
    isi = pv.halaman([], [], {}, TOKEN_PRIVATE)
    assert pv.COPY_TANPA_GURU in isi and 'action="%s"' % pv.RUTE_SLOT not in isi


def test_kartu_pengajuan_menyebut_jumlah_menunggu_hanya_bila_ada():
    kosong = pv._kartu_pengajuan([], [], GURU, TOKEN_PRIVATE, None, None)
    assert "menunggu" not in kosong
    token = {"csrf": "c", "tinjauan": "t", "setujui": {1: TOKEN, 2: TOKEN}, "tolak": {1: TOKEN, 2: TOKEN}}
    isi = pv._kartu_pengajuan([_pengajuan(1), _pengajuan(2)], [], GURU, token, None, None)
    assert admin_pola.chip(pv.COPY_POLA_MENUNGGU % 2, "perhatian") in isi


def test_status_slot_tampil_sebagai_chip_bernada():
    slot = SimpleNamespace(slot_id=1, guru_id="akun_x", mulai="2026-12-08T09:00:00", status="terisi")
    isi = pv._baris_slot(slot, {}, TOKEN_PRIVATE)
    assert admin_pola.chip(pv.LABEL_STATUS["terisi"], "baik") in isi


def test_blok_daftar_mini_tanpa_kotak_penjelasan_amber():
    assert "admin-catatan" not in mini.blok_daftar([], GURU, TOKEN)


def test_subjudul_mini_memuat_aturan_kelompok_dalam_satu_kalimat():
    assert "maksimal 5 anak" in mini.SUBJUDUL_DAFTAR and "dua kali seminggu" in mini.SUBJUDUL_DAFTAR


def test_kolom_kursi_mendahului_pertemuan_berikut():
    assert mini.KEPALA_DAFTAR.index("Kursi") < mini.KEPALA_DAFTAR.index("Pertemuan berikut")


def test_tab_antrean_dan_terkirim_bergaris_bawah(monkeypatch):
    monkeypatch.setattr(wa_antrean, "jendela_hari", lambda: 14)
    isi = wa_http.halaman([], {}, tab="antrean")
    assert 'class="admin-tab-baris"' in isi and 'class="admin-tab" aria-current="page"' in isi
    assert "admin-tab-bukti" not in isi


def test_tombol_templat_di_kepala_halaman_bukan_di_isi_section(monkeypatch):
    """Mockup L.wa: "Templat pesan" adalah tombol di kepala (aksi_header), bukan tautan di badan section."""
    monkeypatch.setattr(wa_antrean, "jendela_hari", lambda: 14)
    isi = wa_http.halaman([], {}, tab="antrean")
    tombol = wa_http._tautan_templat()
    assert 'id="templat-pesan"' in tombol and 'href="/admin/templat-pesan"' in tombol
    assert 'id="templat-pesan"' not in isi
    assert "dipindah ke Konten" not in isi


def test_chip_momen_menyebut_jumlah_tiap_momen():
    isi = wa_http._chip_momen([{"momen": "a"}, {"momen": "a"}, {"momen": "b"}], "")
    assert '<span class="admin-cnt">3</span>' in isi
    assert '<span class="admin-cnt">2</span>' in isi and '<span class="admin-cnt">1</span>' in isi


def test_tab_antrean_menyebut_jumlah_antrean():
    assert "Antrean (3)" in wa_http._tab("antrean", "", 14, 3)


def test_daftar_tunggu_kosong_memakai_kartu_bermaskot():
    isi = mini.blok_tunggu([], {})
    assert "admin-kosong-kartu" in isi and "Daftar tunggu kosong" in isi
    assert mini.COPY_TUNGGU_KOSONG in isi


def test_pengajuan_private_bermaskot_dan_slot_kosong_satu_kalimat():
    antrean = pv._kartu_pengajuan([], [], GURU, TOKEN_PRIVATE, None, None)
    assert "admin-kosong-kartu" in antrean and pv.COPY_ANTREAN_KOSONG in antrean
    slot = pv._kartu_daftar([], GURU, TOKEN_PRIVATE)
    assert '<p class="admin-meta">%s</p>' % pv.COPY_SLOT_KOSONG in slot and "admin-kosong-kartu" not in slot


def test_antrean_wa_kosong_memakai_kartu_bermaskot():
    isi = wa_http.halaman([], {}, tab="antrean")
    assert "admin-kosong-kartu" in isi and wa_http.COPY_KOSONG in isi


def test_tertahan_tanpa_nomor_memakai_label_perbaiki_nomor_dan_tab_orang_tua():
    tanpa_nomor = wa_http._tautan_perbaikan({"wa": None, "url": "https://x", "siswa_id": 3})
    assert "Perbaiki nomor" in tanpa_nomor and "tab=orang_tua" in tanpa_nomor
    ada_nomor = wa_http._tautan_perbaikan({"wa": "+62812", "url": "https://x", "siswa_id": 3})
    assert "Perbaiki nomor" not in ada_nomor and wa_http.COPY_PERBAIKAN in ada_nomor


def _pengajuan(pid):
    return SimpleNamespace(pengajuan_id=pid, order_id="kor_" + "d" * 32, guru_id="akun_" + "9" * 32,
                           mulai="2026-12-08T09:00:00", dibuat="2026-12-01T10:00:00", bentrok=[], basi=None,
                           alasan_basi=None)


def test_kepala_pengajuan_orang_tua_memuat_jumlah_menunggu():
    """Mockup private: kartu Pengajuan orang tua memuat chip "N menunggu" di kepala."""
    token = {"csrf": "c", "tinjauan": "t", "setujui": {1: TOKEN, 2: TOKEN}, "tolak": {1: TOKEN, 2: TOKEN}}
    isi = pv._kartu_pengajuan([_pengajuan(1), _pengajuan(2)], [], GURU, token, None, None)
    assert pv.JUDUL_ANTREAN in isi and admin_pola.chip("2 menunggu", "perhatian") in isi
