"""Lembar ganti/jeda lewat admin (C2 g): pilihan kueri yang sah, pesan terisi, tautan WhatsApp ter-encode, tanpa token.

Data sintetis. Handler diuji dengan seam (principal, siswa, nama, dukungan, tirai) yang diganti; tanpa jaringan.
"""
from __future__ import annotations

import urllib.parse

import pytest

import orang_tua_ganti_http as http_ganti
import orang_tua_ganti_pages as ganti
import orang_tua_kartu_les_baca as baca

NOMOR = "https://wa.me/6281234567890"
ANAK = "Raka Sintetis & <Ani> #1"
KINI = "2026-12-24T02:00:00"


def _les(kode="private", selesai=3):
    nama = "Private" if kode == "private" else "Mini Class"
    return baca.Les(paket_kode=kode, paket_nama=nama, mode="online", sesi_selesai=selesai, total=8,
                    jadwal_rutin="", kelompok=None, berikutnya=None)


# --- pilihan kueri dan pesan ------------------------------------------------------------------------

def test_pilih_tujuan_hanya_mini_dan_jeda():
    assert ganti.pilih_tujuan("mini") == "mini" and ganti.pilih_tujuan("jeda") == "jeda"
    for nilai in ("", "berhenti", "<script>", "mini "):
        assert ganti.pilih_tujuan(nilai) is None


def test_pilih_alasan_hanya_kode_yang_dikenal():
    assert ganti.pilih_alasan("biaya") == "Biaya"
    assert ganti.pilih_alasan("jadwal") == "Jadwal tidak cocok"
    assert ganti.pilih_alasan("teman") == "Ingin belajar bareng teman"
    assert ganti.pilih_alasan("lainnya") == "Lainnya"
    for nilai in ("", "uang", "<b>"):
        assert ganti.pilih_alasan(nilai) is None


def test_pesan_terisi_memuat_nama_tujuan_alasan_tanpa_id_atau_kode():
    pesan = ganti.pesan_admin("Raka", "Private", "mini", "Biaya")
    assert "saya Ayah/Bunda Raka" in pesan and "ingin ganti ke Mini Class" in pesan
    assert "Alasan: Biaya" in pesan and "Kode" not in pesan and "12" not in pesan


def test_pesan_tanpa_token_tanpa_tautan_dan_tanpa_kontak():
    pesan = ganti.pesan_admin("Raka", "Private", "mini", "Biaya").lower()
    for terlarang in ("/ortu/", "token", "tautan", "62812", "@"):
        assert terlarang not in pesan, terlarang


def test_pesan_jeda_tanpa_alasan_tanpa_kalimat_alasan():
    pesan = ganti.pesan_admin("Raka", "Private", "jeda", None)
    assert "Alasan" not in pesan and "jeda atau berhenti" in pesan.lower()


def test_tautan_wa_ter_encode_dan_bisa_dibaca_kembali_utuh():
    pesan = ganti.pesan_admin(ANAK, "Private", "mini", "Biaya")
    tautan = ganti.tautan_wa(NOMOR, pesan)
    assert tautan.startswith(NOMOR + "?text=")
    assert urllib.parse.unquote(tautan.split("?text=", 1)[1]) == pesan


def test_tautan_kueri_lembar_hanya_memuat_tujuan():
    assert ganti.tautan("mini") == "/murid/paket/ganti?tujuan=mini"
    assert ganti.tautan("jeda") == "/murid/paket/ganti?tujuan=jeda"


def test_pilih_dari_kueri_mengabaikan_nilai_tak_sah():
    assert ganti.pilih_dari_kueri("/murid/paket/ganti?tujuan=xx&alasan=<b>") == (None, None)
    assert ganti.pilih_dari_kueri("/murid/paket/ganti?tujuan=mini&alasan=biaya") == ("mini", "Biaya")


# --- halaman ----------------------------------------------------------------------------------------

def test_halaman_menampilkan_yang_bisa_dibicarakan_dan_tombol_batal():
    html = ganti.halaman(ANAK, _les("private"), None, None, NOMOR).decode()
    assert "Yang bisa dibicarakan" in html
    for label in ganti.ALASAN_SAH.values():
        assert label in html
    assert ">Batal</a>" in html and 'href="/murid/orang-tua"' in html


def test_halaman_wa_memakai_nama_anak_ter_encode_dan_tanpa_nama_mentah():
    html = ganti.halaman(ANAK, _les("private"), "mini", "biaya", NOMOR).decode()
    assert "<Ani>" not in html and "%3CAni%3E" in html
    assert "wa.me/6281234567890?text=" in html


def test_tanpa_nomor_dukungan_tanpa_tombol_wa_dan_ajak_hubungi_tim():
    html = ganti.halaman(ANAK, _les("private"), "mini", "biaya", None).decode()
    assert "wa.me" not in html and "hubungi tim" in html.lower()


def test_tanpa_paket_aktif_tanpa_tombol_wa():
    html = ganti.halaman(ANAK, None, None, None, NOMOR).decode()
    assert "wa.me" not in html and "Belum ada paket aktif" in html


def test_mini_tidak_ditawari_ganti_ke_mini_class():
    html = ganti.halaman(ANAK, _les("mini"), None, None, NOMOR).decode()
    assert "tujuan=mini" not in html and "tujuan=jeda" in html


def test_tujuan_belum_dipilih_tidak_menampilkan_wa():
    html = ganti.halaman(ANAK, _les("private"), None, None, NOMOR).decode()
    assert "wa.me" not in html and "tujuan=mini" in html


def test_halaman_memuat_empat_alasan_dan_pilihan_lewati():
    html = ganti.halaman(ANAK, _les("private"), "mini", None, NOMOR).decode()
    for label in ("Biaya", "Jadwal tidak cocok", "Ingin belajar bareng teman", "Lainnya", "Lewati"):
        assert label in html


def test_halaman_terkunci_tanpa_data_anak():
    html = ganti.halaman_terkunci().decode()
    assert "PIN" in html and "Raka" not in html and "wa.me" not in html


# --- handler (seam diganti) -------------------------------------------------------------------------

class _Penangan:
    def __init__(self):
        self.isi = None

    def _kirim_privat(self, isi, *_, **__):
        self.isi = isi.decode() if isinstance(isi, bytes) else isi


class _Principal:
    id_akun = "akun-sintetis-a"
    pengguna = "murid-sintetis-a"
    peran = "murid"
    metode = "cookie"


@pytest.fixture()
def gerbang(monkeypatch):
    monkeypatch.setattr(http_ganti.paket_belajar_gate, "aktif", lambda: True)
    monkeypatch.setattr(http_ganti, "_principal", lambda penangan: _Principal())
    monkeypatch.setattr(http_ganti, "_siswa", lambda principal: 1)
    monkeypatch.setattr(http_ganti, "_nama_anak", lambda siswa_id: ANAK)
    monkeypatch.setattr(http_ganti, "_dukungan_url", lambda: NOMOR)
    monkeypatch.setattr(http_ganti, "_kini", lambda: KINI)
    monkeypatch.setattr(http_ganti.tirai_aksi, "tertutup", lambda penangan, principal, siswa_id: False)
    monkeypatch.setattr(http_ganti.baca, "baca", lambda akun_id, siswa_id, kini, **_: _les("private"))


def test_gate_mati_tidak_menjawab(gerbang, monkeypatch):
    monkeypatch.setattr(http_ganti.paket_belajar_gate, "aktif", lambda: False)
    penangan = _Penangan()
    assert http_ganti.tangani_get(penangan, ganti.RUTE_GANTI) is False and penangan.isi is None


def test_jalur_lain_tidak_ditangani(gerbang):
    penangan = _Penangan()
    assert http_ganti.tangani_get(penangan, "/murid/paket") is False and penangan.isi is None


def test_tanpa_principal_murid_tidak_ditangani(gerbang, monkeypatch):
    monkeypatch.setattr(http_ganti, "_principal", lambda penangan: None)
    penangan = _Penangan()
    assert http_ganti.tangani_get(penangan, ganti.RUTE_GANTI) is False and penangan.isi is None


def test_tirai_tertutup_tidak_menampilkan_data_anak(gerbang, monkeypatch):
    monkeypatch.setattr(http_ganti.tirai_aksi, "tertutup", lambda penangan, principal, siswa_id: True)
    penangan = _Penangan()
    assert http_ganti.tangani_get(penangan, ganti.RUTE_GANTI, "/murid/paket/ganti?tujuan=mini") is True
    assert "Raka" not in penangan.isi and "wa.me" not in penangan.isi


def test_get_dengan_tujuan_dan_alasan_sah_menampilkan_wa(gerbang):
    penangan = _Penangan()
    jalur = "/murid/paket/ganti?tujuan=mini&alasan=biaya"
    assert http_ganti.tangani_get(penangan, ganti.RUTE_GANTI, jalur) is True
    assert "wa.me/6281234567890?text=" in penangan.isi and "Biaya" in penangan.isi


def test_kueri_tak_sah_tidak_menghasilkan_wa_atau_skrip(gerbang):
    penangan = _Penangan()
    jalur = "/murid/paket/ganti?tujuan=xx&alasan=%3Cscript%3E"
    assert http_ganti.tangani_get(penangan, ganti.RUTE_GANTI, jalur) is True
    assert "wa.me" not in penangan.isi and "<script>" not in penangan.isi
