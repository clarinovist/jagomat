"""Layar "Ringkasan" (`/murid/paket/ringkasan?kode=`): potongan Peta hanya bila ada, form buat yang sudah ada, dan gerbang.

Data sintetis lewat HTTP nyata; POST buat tetap milik `kelas_murid_http` (tidak diubah di sini).
"""
from __future__ import annotations

import re

import pytest

import design_tokens as T
import kelas_murid_http
import kelas_ringkasan as ringkasan
import pembayaran_identitas
import pembayaran_style
import tirai_aksi
from kelas_alur_kit import kartu
from kelas_http_kit import (BUAT, buat, buat_murid, kidup, kirim, kmati, minta_mentah,  # noqa: F401
                            jam, order_terakhir, peta_lunas_untuk, server)

RINGKASAN = "/murid/paket/ringkasan"
TAK_DIKENAL = "/murid/tidak-ada-rute"
FORM_BUAT = 'action="/murid/paket/buat"'


@pytest.fixture()
def dua(kidup):  # noqa: F811
    kidup.a = buat_murid(kidup, "murid-a", "Anak Alfa")
    kidup.b = buat_murid(kidup, "murid-b", "Anak Beta")
    return kidup


def teks(isi: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", isi))


def _ringkasan(server_, murid, kode="private"):
    return minta_mentah(server_, RINGKASAN + "?kode=" + kode, murid.akun)


def _token_form(isi: str) -> str:
    cocok = re.search(r'name="token" value="([^"]+)"', isi)
    assert cocok, "form buat harus membawa token"
    return cocok.group(1)


# --- render murni -----------------------------------------------------------------------------

def test_render_tanpa_potongan_tanpa_baris_potongan():
    isi = ringkasan.halaman_ringkasan("Raka", kartu("private"), token="tok", tautan_pilih="/murid/paket/pilih").decode()
    assert "Total bayar Rp640.000" in teks(isi)
    assert "Potongan Peta Kemampuan" not in teks(isi)


def test_render_dengan_potongan_menampilkan_baris_potongan_dan_total_bersih():
    kartu_hemat = kartu("private", potongan=49000)
    isi = ringkasan.halaman_ringkasan("Raka", kartu_hemat, token="tok", tautan_pilih="/murid/paket/pilih").decode()
    assert "Potongan Peta Kemampuan −Rp49.000" in teks(isi)
    assert "Total bayar Rp591.000" in teks(isi)


def test_render_tagihan_terbuka_tanpa_form_buat_tetapi_tautan_tagihan():
    isi = ringkasan.halaman_ringkasan("Raka", kartu("mini", ada_tagihan=True), token="tok",
                                      tautan_pilih="/murid/paket/pilih").decode()
    assert FORM_BUAT not in isi and 'href="/murid/paket/tagihan?kode=mini"' in isi


def test_render_tanpa_token_tanpa_form_dan_meng_escape_nama():
    isi = ringkasan.halaman_ringkasan("<b>Raka</b>", kartu("mini"), token=None,
                                      tautan_pilih="/murid/paket/pilih").decode()
    assert FORM_BUAT not in isi and "<b>Raka</b>" not in isi and "&lt;b&gt;" in isi


def test_render_memuat_langkah_satu_dan_jadwal_setelah_lunas():
    isi = ringkasan.halaman_ringkasan("Raka", kartu("private"), token="tok",
                                      tautan_pilih="/murid/paket/pilih").decode()
    assert "Langkah 1 dari 4 · Ringkasan" in teks(isi)
    assert "Jadwal diatur setelah lunas" in teks(isi)


# --- render kartu Ringkasan -----------------------------------------------------------------

def _halaman(kartu_, **kwargs) -> str:
    return ringkasan.halaman_ringkasan("Raka", kartu_, token="tok", tautan_pilih="/murid/paket/pilih",
                                       **kwargs).decode()


def test_render_baris_kelas_menyertakan_kelas_sekolah_anak():
    isi = _halaman(kartu("private"), kelas_sekolah="Kelas 4")
    assert "<dt>Kelas</dt><dd>Private · Kelas 4</dd>" in isi


def test_render_baris_kelas_tanpa_kelas_sekolah_tanpa_pemisah_titik():
    isi = _halaman(kartu("private"))
    assert "<dt>Kelas</dt><dd>Private</dd>" in isi and "Private ·" not in isi


def test_render_mini_tanpa_kelas_sekolah_memakai_nama_mini_class():
    assert "<dt>Kelas</dt><dd>Mini Class</dd>" in _halaman(kartu("mini"))


def test_render_isi_paket_dan_jadwal_sama_untuk_private_dan_mini():
    for kode in ("private", "mini"):
        isi = teks(_halaman(kartu(kode)))
        assert "Isi paket 8 pertemuan × 60 menit, 2× seminggu, online" in isi
        assert "Jadwal Dipilih setelah pembayaran" in isi


def test_render_tanpa_baris_guru_dan_urutan_materi():
    isi = _halaman(kartu("private"))
    assert "<dt>Guru</dt>" not in isi and "Urutan materi" not in isi


def test_render_tanpa_subjudul_lama_dan_memuat_judul_dan_penanda_lebar():
    isi = _halaman(kartu("private"), kelas_sekolah="Kelas 4")
    assert "<h3" not in isi and "Kelas Private · Raka" not in teks(isi)
    assert '<h2 class="lg-ringkas-judul">Cek dulu sebelum bayar</h2>' in isi
    assert '<span class="lg-halaman-hp" hidden></span>' in isi


def test_render_aksi_ganti_pilihan_sebagai_tombol_garis_ke_tautan_pilih():
    isi = _halaman(kartu("private"))
    assert '<a class="lg-tombol-garis" href="/murid/paket/pilih">Ganti pilihan kelas</a>' in isi


def test_render_tanpa_potongan_tanpa_info_hijau():
    isi = _halaman(kartu("private"))
    assert 'class="by-info by-info-hijau"' not in isi and "Potongan terpasang" not in isi


def test_render_dengan_potongan_memuat_info_hijau_bernama_anak():
    isi = _halaman(kartu("private", potongan=49000))
    assert 'class="by-info by-info-hijau"' in isi
    assert "Potongan terpasang karena Peta Kemampuan Raka sudah lunas." in teks(isi)


def test_render_mini_tagihan_satu_baris_harga_dan_total():
    isi = teks(_halaman(kartu("mini")))
    assert "Mini Class, 8 pertemuan Rp300.000" in isi and "Total bayar Rp300.000" in isi


def test_render_kelas_sekolah_di_escape():
    isi = _halaman(kartu("private"), kelas_sekolah="<i>K4</i>")
    assert "<i>K4</i>" not in isi and "&lt;i&gt;K4&lt;/i&gt;" in isi


def test_gaya_pembayaran_melebarkan_ringkasan_seukuran_hp():
    aturan = ".murid-wadah-st:has(.lg-halaman-hp) { max-width: calc(%s + 2 * %s); }" % (T.BATAS_HP, T.ANAK_GUTTER)
    assert aturan in pembayaran_style.GAYA_PEMBAYARAN


# --- HTTP ---------------------------------------------------------------------------------------

def test_tanpa_peta_tampil_harga_normal_tanpa_potongan(dua):
    kode, isi, _ = _ringkasan(dua, dua.a, "private")
    assert kode == 200 and "Total bayar Rp640.000" in teks(isi)
    assert "Potongan Peta Kemampuan" not in teks(isi)


def test_peta_lunas_menampilkan_potongan_dan_total_bersih(dua):
    peta_lunas_untuk(dua.a)
    kode, isi, _ = _ringkasan(dua, dua.a, "private")
    assert kode == 200
    assert "Potongan Peta Kemampuan −Rp49.000" in teks(isi) and "Total bayar Rp591.000" in teks(isi)


def test_form_buat_yang_sudah_ada_membuat_tagihan_lewat_rute_asli(dua):
    kode, isi, _ = _ringkasan(dua, dua.a, "private")
    assert kode == 200 and FORM_BUAT in isi
    kode_post, _, _ = kirim(dua, BUAT, dua.a, {"token": _token_form(isi), "kode": "private"})
    assert kode_post == 303
    assert order_terakhir()["paket"] == "private"


def test_tagihan_terbuka_menaut_ke_tagihan_bukan_form_buat(dua):
    assert buat(dua, dua.a, "mini")[0] == 303
    kode, isi, _ = _ringkasan(dua, dua.a, "mini")
    assert kode == 200 and FORM_BUAT not in isi
    assert 'href="/murid/paket/tagihan?kode=mini"' in isi


def test_kode_asing_404_sebelum_db(dua):
    kode, _, _ = minta_mentah(dua, RINGKASAN + "?kode=asing", dua.a.akun)
    assert kode == 404


def test_tanpa_kode_404(dua):
    kode, _, _ = minta_mentah(dua, RINGKASAN, dua.a.akun)
    assert kode == 404


def test_anak_lain_tidak_tampil(dua):
    _, isi_a, _ = _ringkasan(dua, dua.a)
    _, isi_b, _ = _ringkasan(dua, dua.b)
    assert "Anak Beta" not in teks(isi_a) and "Anak Alfa" not in teks(isi_b)


def test_tirai_tertutup_tanpa_form_buat(dua, monkeypatch):
    monkeypatch.setattr(tirai_aksi, "tertutup", lambda *_a, **_k: True)
    kode, isi, _ = _ringkasan(dua, dua.a, "private")
    assert kode == 200 and FORM_BUAT not in isi and "terkunci PIN" in teks(isi)


def test_rekening_belum_dibuka_tanpa_rincian(dua, monkeypatch):
    monkeypatch.setattr(kelas_murid_http, "_rekening", lambda: None)
    kode, isi, _ = _ringkasan(dua, dua.a, "private")
    assert kode == 200 and "Belum dibuka" in teks(isi) and "Total bayar" not in teks(isi)


def test_sakelar_mati_sama_dengan_rute_tak_dikenal(kmati):  # noqa: F811
    murid = buat_murid(kmati, "murid-a", "Anak Alfa")
    harap = minta_mentah(kmati, TAK_DIKENAL, murid.akun)[:2]
    assert minta_mentah(kmati, RINGKASAN + "?kode=private", murid.akun)[:2] == harap


def test_mini_tampil_harga_normal(dua):
    kode, isi, _ = _ringkasan(dua, dua.a, "mini")
    assert kode == 200 and "Total bayar Rp300.000" in teks(isi)


def test_kelas_sekolah_anak_dari_identitas_tampil_di_ringkasan(dua, monkeypatch):
    identitas = pembayaran_identitas.Identitas(kelas="Kelas 4")
    monkeypatch.setattr(pembayaran_identitas, "baca", lambda _siswa_id: identitas)
    _, isi, _ = _ringkasan(dua, dua.a, "private")
    assert "<dd>Private · Kelas 4</dd>" in isi
