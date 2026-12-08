"""Layar "Terdaftar" (`/murid/paket/terdaftar?kode=`): hanya bila lunas DAN berpenempatan; selain itu arahkan ke layar tepat.

Data sintetis lewat HTTP nyata: pembayaran disetujui lewat `kelas_putusan`, penempatan Mini lewat `jadwal_store`.
Tidak ada klaim "lunas" atau "jadwal dikunci" tanpa keadaan yang benar-benar terbukti di DB.
"""
from __future__ import annotations

import re

import pytest

import kelas_murid_http
import kelas_terdaftar as terdaftar
import paket_belajar_katalog as katalog
import tirai_aksi
from kelas_alur_kit import buat_guru, buat_kelompok, lunaskan, siapkan_jadwal, tempatkan_mini
from kelas_http_kit import buat, buat_dan_unggah, buat_murid, jam, kidup, kmati, minta_mentah, server  # noqa: F401

TERDAFTAR = "/murid/paket/terdaftar"
TAK_DIKENAL = "/murid/tidak-ada-rute"


@pytest.fixture()
def siap(kidup):  # noqa: F811
    siapkan_jadwal()
    kidup.a = buat_murid(kidup, "murid-a", "Anak Alfa")
    kidup.b = buat_murid(kidup, "murid-b", "Anak Beta")
    return kidup


def teks(isi: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", isi))


def _sesi(ke: int, mulai: str, dibatalkan: bool = False) -> dict:
    return {"ke": ke, "mulai": mulai, "menit": 60, "dibatalkan": dibatalkan}


def test_kalimat_lunas_memakai_hari_dan_jam_dua_sesi_pertama_yang_tidak_dibatalkan():
    sesi = [_sesi(1, "2026-12-01T09:00:00"), _sesi(2, "2026-12-05T09:00:00", dibatalkan=True), _sesi(3, "2026-12-03T09:00:00")]
    isi = terdaftar.halaman_terdaftar("Raka", katalog.ambil("mini"), guru=None, sesi_pertama=sesi[0], sesi_semua=sesi).decode()
    assert "Pembayaran lunas dan jadwal Selasa &amp; Kamis, 16.00 sudah dikunci." in isi
    assert "Sabtu" not in isi


def test_kalimat_lunas_kembali_ke_nama_paket_bila_semua_sesi_dibatalkan():
    sesi = [_sesi(1, "2026-12-01T09:00:00", dibatalkan=True)]
    isi = terdaftar.halaman_terdaftar("Raka", katalog.ambil("mini"), guru=None, sesi_pertama=None, sesi_semua=sesi).decode()
    assert "Pembayaran lunas dan jadwal Mini Class sudah dikunci." in teks(isi)


def test_kalimat_lunas_tanpa_sesi_memakai_nama_paket():
    isi = terdaftar.halaman_terdaftar("Raka", katalog.ambil("mini"), guru=None, sesi_pertama=None).decode()
    assert "Pembayaran lunas dan jadwal Mini Class sudah dikunci." in teks(isi)


def test_avatar_berisi_inisial_huruf_besar_dan_nama_guru():
    isi = terdaftar.halaman_terdaftar("Raka", katalog.ambil("mini"), guru="kak mutia", sesi_pertama=None).decode()
    assert '<span class="lg-avatar" aria-hidden="true">K</span>' in isi
    assert "<b>kak mutia</b>" in isi and "Guru Mini Class kamu." in teks(isi)


def test_nama_guru_berisi_tag_di_escape_termasuk_avatar():
    isi = terdaftar.halaman_terdaftar("Raka", katalog.ambil("mini"), guru="<x>", sesi_pertama=None).decode()
    assert "<x>" not in isi and "&lt;x&gt;" in isi


def test_blok_sesi_pertama_memakai_hari_tanggal_dan_jam_wib():
    isi = terdaftar.halaman_terdaftar("Raka", katalog.ambil("mini"), guru=None,
                                      sesi_pertama=_sesi(1, "2026-12-01T09:00:00")).decode()
    assert 'class="lg-sesi"' in isi and "Selasa, 1 Des · 16.00" in teks(isi)


def test_materi_awal_hanya_tampil_untuk_private():
    sesi = _sesi(1, "2026-12-01T09:00:00")
    private = terdaftar.halaman_terdaftar("Raka", katalog.ambil("private"), guru=None, sesi_pertama=sesi,
                                          materi_awal="Pecahan").decode()
    mini = terdaftar.halaman_terdaftar("Raka", katalog.ambil("mini"), guru=None, sesi_pertama=sesi,
                                       materi_awal="Pecahan").decode()
    assert "Materi: Pecahan" in teks(private) and "Materi:" not in teks(mini)


def test_tanpa_sesi_tanpa_blok_sesi_dan_tanpa_kata_sesi_pertama():
    isi = terdaftar.halaman_terdaftar("Raka", katalog.ambil("mini"), guru=None, sesi_pertama=None).decode()
    assert 'class="lg-sesi"' not in isi and "Sesi pertama" not in teks(isi)


def test_tanpa_klaim_peta_sudah_dibaca_guru():
    isi = terdaftar.halaman_terdaftar("Raka", katalog.ambil("private"), guru="Kak Mutia", sesi_pertama=None).decode()
    assert "Sudah membaca" not in teks(isi)


def test_nama_anak_dan_guru_berisi_script_di_escape_tanpa_escape_ganda():
    isi = terdaftar.halaman_terdaftar("<script>x</script>", katalog.ambil("mini"), guru="<script>y</script>",
                                      sesi_pertama=None).decode()
    assert "<script>" not in isi and "&lt;script&gt;" in isi and "&amp;lt;" not in isi


def test_bilah_selesai_dengan_label_produk_dan_nama():
    isi = terdaftar.halaman_terdaftar("Raka", katalog.ambil("mini"), guru=None, sesi_pertama=None).decode()
    assert "<b>Selesai</b><span>Mini Class · Raka</span>" in isi


def test_tombol_garis_kalender_tampil_sesudah_tombol_orang_tua():
    isi = terdaftar.halaman_terdaftar("Raka", katalog.ambil("mini"), guru=None, sesi_pertama=None).decode()
    assert 'class="lg-tombol-garis" href="/murid/paket/kalender.ics"' in isi
    assert isi.index('href="/murid/orang-tua"') < isi.index('class="lg-tombol-garis"')


def _terdaftar(server_, murid, kode: str):
    return minta_mentah(server_, TERDAFTAR + "?kode=" + kode, murid.akun)


def _lunas_mini_terpasang(server_, murid, nama_guru: str = "pengajar-alfa") -> None:
    order_id = buat_dan_unggah(server_, murid, "mini")
    lunaskan(order_id)
    tempatkan_mini(order_id, buat_kelompok(buat_guru(nama_guru)))


# --- render murni -----------------------------------------------------------------------------

def test_render_menampilkan_langkah_empat_guru_dan_sesi_pertama():
    sesi = [{"ke": 1, "mulai": "2026-12-01T09:00:00", "menit": 60, "dibatalkan": False}]
    isi = terdaftar.halaman_terdaftar("Raka", katalog.ambil("mini"), guru="Kak Mutia", sesi_pertama=sesi[0]).decode()
    assert "Raka sudah terdaftar" in teks(isi)
    assert "Langkah 4 dari 4 · Terdaftar" in teks(isi)
    assert "Kak Mutia" in teks(isi) and "Guru Mini Class kamu." in teks(isi) and "Sesi pertama" in teks(isi)


def test_render_tanpa_guru_dan_tanpa_sesi_tanpa_klaim_palsu():
    isi = terdaftar.halaman_terdaftar("", katalog.ambil("mini"), guru=None, sesi_pertama=None).decode()
    assert "Guru dipilihkan sesuai jadwal" in teks(isi)
    assert "Sesi pertama" not in teks(isi)
    assert "Anak Anda sudah terdaftar" in teks(isi)


def test_render_meng_escape_nama_dan_guru():
    isi = terdaftar.halaman_terdaftar("<i>Raka</i>", katalog.ambil("mini"), guru="<u>Guru</u>",
                                      sesi_pertama=None).decode()
    assert "<i>Raka</i>" not in isi and "&lt;i&gt;" in isi
    assert "<u>Guru</u>" not in isi


def test_render_tautan_halaman_orang_tua_dan_kalender():
    import design_tokens as T
    isi = terdaftar.halaman_terdaftar("Raka", katalog.ambil("mini"), guru=None, sesi_pertama=None).decode()
    assert 'class="ceria-tombol by-tombol" href="/murid/orang-tua"' in isi
    assert ".lg-isi a.lg-tombol-garis {" in isi
    assert 'href="/murid/paket/kalender.ics"' in isi
    assert f".lg-isi a.by-tombol {{" in isi
    assert f"color: {T.TEKS_PUTIH};" in isi


# --- HTTP: arahkan bila belum terdaftar ------------------------------------------------------------

def test_belum_ada_tagihan_dan_belum_lunas_arahkan_ke_pilih_kelas(siap):
    kode, _, tajuk = _terdaftar(siap, siap.a, "private")
    assert kode == 303 and tajuk["Location"] == "/murid/paket/pilih"


def test_tagihan_belum_bayar_arahkan_ke_tagihan(siap):
    assert buat(siap, siap.a, "mini")[0] == 303
    kode, _, tajuk = _terdaftar(siap, siap.a, "mini")
    assert kode == 303 and tajuk["Location"] == "/murid/paket/tagihan?kode=mini"


def test_lunas_tanpa_penempatan_arahkan_ke_daftar_paket(siap):
    lunaskan(buat_dan_unggah(siap, siap.a, "mini"))
    kode, _, tajuk = _terdaftar(siap, siap.a, "mini")
    assert kode == 303 and tajuk["Location"] == "/murid/paket"


def test_kode_lain_yang_lunas_dan_terpasang_tidak_ikut(siap):
    _lunas_mini_terpasang(siap, siap.a)
    kode, _, tajuk = _terdaftar(siap, siap.a, "private")
    assert kode == 303 and tajuk["Location"] == "/murid/paket/pilih"


def test_anak_lain_tanpa_pembayaran_tidak_melihat_penempatan_anak_pertama(siap):
    _lunas_mini_terpasang(siap, siap.a)
    kode, isi, tajuk = _terdaftar(siap, siap.b, "mini")
    assert kode == 303 and tajuk["Location"] == "/murid/paket/pilih"
    assert "sudah terdaftar" not in teks(isi)


def test_kode_asing_404(siap):
    kode, _, _ = minta_mentah(siap, TERDAFTAR + "?kode=asing", siap.a.akun)
    assert kode == 404


# --- HTTP: lunas dan terpasang ---------------------------------------------------------------------

def test_lunas_dan_terpasang_menampilkan_terdaftar(siap):
    _lunas_mini_terpasang(siap, siap.a)
    kode, isi, _ = _terdaftar(siap, siap.a, "mini")
    assert kode == 200
    assert "Anak Alfa sudah terdaftar" in teks(isi)
    assert "Pembayaran lunas dan jadwal Selasa &amp; Jumat, 09.00 sudah dikunci." in isi  # hari-jam dua sesi pertama (fixture)
    assert "Sesi pertama" in teks(isi) and "Langkah 4 dari 4 · Terdaftar" in teks(isi)


def test_guru_dari_penempatan_tampil_dengan_nama_login(siap):
    _lunas_mini_terpasang(siap, siap.a, nama_guru="pengajar-alfa")
    _, isi, _ = _terdaftar(siap, siap.a, "mini")
    assert "pengajar-alfa" in teks(isi) and "Guru Mini Class kamu." in teks(isi)


def test_tautan_orang_tua_dan_kalender_tampil(siap):
    _lunas_mini_terpasang(siap, siap.a)
    _, isi, _ = _terdaftar(siap, siap.a, "mini")
    assert 'href="/murid/orang-tua"' in isi and 'href="/murid/paket/kalender.ics"' in isi


def test_tirai_tertutup_menutup_jadwal(siap, monkeypatch):
    _lunas_mini_terpasang(siap, siap.a)
    monkeypatch.setattr(tirai_aksi, "tertutup", lambda *_a, **_k: True)
    kode, isi, _ = _terdaftar(siap, siap.a, "mini")
    assert kode == 403 and "sudah terdaftar" not in teks(isi)


def test_rekening_belum_dibuka_tanpa_klaim(siap, monkeypatch):
    _lunas_mini_terpasang(siap, siap.a)
    monkeypatch.setattr(kelas_murid_http, "_rekening", lambda: None)
    kode, isi, _ = _terdaftar(siap, siap.a, "mini")
    assert kode == 200 and "Belum dibuka" in teks(isi) and "sudah terdaftar" not in teks(isi)


def test_sakelar_mati_sama_dengan_rute_tak_dikenal(kmati):  # noqa: F811
    murid = buat_murid(kmati, "murid-a", "Anak Alfa")
    harap = minta_mentah(kmati, TAK_DIKENAL, murid.akun)[:2]
    assert minta_mentah(kmati, TERDAFTAR + "?kode=mini", murid.akun)[:2] == harap


def test_kartu_guru_private_berkalimat_guru_private():
    isi = terdaftar.halaman_terdaftar("Raka", katalog.ambil(katalog.KODE_PRIVATE), guru="Kak Mutia",
                                      sesi_pertama=None).decode()
    assert "Guru private kamu." in teks(isi) and "Kelas private kamu" not in teks(isi)


def test_layar_lunas_setelah_kelompok_dipilih_tidak_mengajak_pilih_lagi(siap):
    """Keputusan 8 Des 2026: paket pertama yang sudah berpenempatan memakai varian Lunas "aktif sampai" + ke halaman orang tua."""
    order_id = buat_dan_unggah(siap, siap.a, "mini")
    lunaskan(order_id)
    jalur = kelas_murid_http.halaman.RUTE_TAGIHAN + "?kode=mini"
    sebelum = teks(minta_mentah(siap, jalur, siap.a.akun)[1])
    assert "Sekarang pilih kelompok" in sebelum
    tempatkan_mini(order_id, buat_kelompok(buat_guru("kak-lunas")))
    kode, isi = minta_mentah(siap, jalur, siap.a.akun)[:2]
    t = teks(isi)
    assert kode == 200 and "Pembayaran lunas" in t and "Paket aktif sampai" in t
    assert "Kembali ke halaman orang tua" in t
    assert "Sekarang pilih kelompok" not in t and "Kelompok penuh?" not in t and "Paket lanjutan" not in t
    assert "Lunas, kelompok sudah dipilih" in t and "Lunas, lanjut pilih kelompok" not in t
