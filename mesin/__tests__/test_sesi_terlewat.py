"""Sesi Mini terlewat + tombol WhatsApp pindah di halaman orang tua (Fase B, 30 Nov 2026; data sintetis)."""
from __future__ import annotations

import urllib.parse

import pytest

import guru_catatan_dasar as catatan_sesi
import guru_pertemuan_aturan as aturan
import guru_pertemuan_dasar as catatan
import jadwal_store as js
import kelas_kit
import orang_tua_http
import orang_tua_kartu_les as kartu
import orang_tua_kartu_les_baca as baca
import schema_jadwal
import schema_tagihan_catatan
import sesi_terlewat
from pesanan_kit import AKUN_A

ADMIN = "admin_sintetis"
GURU = "akun_" + "a" * 32
PADA = "2026-11-22T10:00:00"
KINI = "2026-11-23T03:00:00"          # Mini ke-1 (21 Nov) sudah lewat, ke-2 belum
RAHASIA = "Catatan pribadi anak dua"
NOMOR = "https://wa.me/6281234567890"
KODE = "JM-ABC-123"


@pytest.fixture()
def db(tmp_path, monkeypatch):
    monkeypatch.setenv(catatan.ENV_DB, str(tmp_path / "pertemuan.db"))
    monkeypatch.setenv(catatan_sesi.ENV_DB, str(tmp_path / "guru-catatan.db"))
    path = kelas_kit.siapkan_db_kelas(tmp_path)
    schema_jadwal.migrasikan(path)
    schema_tagihan_catatan.migrasikan(path)
    return path


@pytest.fixture()
def kelas(db):
    with js.buka(db, tulis_data=True) as kon:
        kid = js.buat_kelompok(kon, ADMIN, nama="Mini Alfa", lokasi="Ruang 1", guru_id=GURU, kuota=5,
                               tanggal="2026-11-21", jam="09:00", sekarang=kelas_kit.KINI)
        hasil = {"kelompok": kid}
        for siswa in (1, 2):
            order = kelas_kit.lunas(kon, siswa, "mini", n=siswa)
            js.tempatkan(kon, ADMIN, order.order_id, kelompok_id=kid, sekarang=kelas_kit.SESUDAH_UPLOAD)
            hasil[siswa] = order.order_id
        privat = kelas_kit.lunas(kon, 3, "private", n=3)
        js.tempatkan(kon, ADMIN, privat.order_id, guru_id=GURU, tanggal="2026-11-21", jam="16:30",
                     sekarang=kelas_kit.SESUDAH_UPLOAD)
        kon.commit()
        sesi = dict(kon.execute("SELECT id, mulai FROM jadwal_pertemuan WHERE kelompok_id=? AND ke=1", (kid,)).fetchone())
    hasil["sesi1"] = sesi
    hasil["db"] = db
    return hasil


def _hadir(kelas, status_1, status_2="hadir", peran="guru"):
    catatan.catat(kunci=aturan.kunci_pertemuan(kelas["kelompok"], 1), pertemuan_id=kelas["sesi1"]["id"],
                  mulai=kelas["sesi1"]["mulai"], topik="pola-bilangan",
                  hadir={kelas[1]: status_1, kelas[2]: status_2}, oleh=GURU, peran=peran, pada=PADA)


def _catatan_guru(kelas, status="terkirim"):
    baris = catatan_sesi.bentuk_baris(
        pertemuan_ref=aturan.kunci_pertemuan(kelas["kelompok"], 1), mulai=kelas["sesi1"]["mulai"], pertemuan_ke=1,
        guru_akun=GURU, materi=["Nilai tempat ribuan"], catatan_anak_ortu={2: RAHASIA},
        catatan_kelompok="Membandingkan bilangan 4 angka", status=status, dibuat=PADA)
    catatan_sesi.catat(baris)


def _terlewat(kelas, siswa):
    with js.buka(kelas["db"]) as kon:
        return sesi_terlewat.terlewat_untuk_anak(kon, AKUN_A, siswa, KINI)


def test_anak_tidak_hadir_mendapat_ringkasan_materi_kelompok_tanpa_catatan_anak_lain(kelas):
    _hadir(kelas, "tidak_hadir")
    _catatan_guru(kelas)
    hasil = _terlewat(kelas, 1)
    assert [(x["ke"], x["status"]) for x in hasil] == [(1, "tidak_hadir")]
    assert hasil[0]["ringkasan"] == {"materi": ["Nilai tempat ribuan"], "kelompok": "Membandingkan bilangan 4 angka"}
    assert RAHASIA not in repr(hasil)


def test_anak_lain_yang_hadir_tidak_melihat_status_anak_ini(kelas):
    _hadir(kelas, "tidak_hadir")
    assert _terlewat(kelas, 2) == []


def test_izin_ikut_terlewat_dan_koreksi_admin_hadir_menghapusnya(kelas):
    _hadir(kelas, "izin")
    assert [x["status"] for x in _terlewat(kelas, 1)] == ["izin"]
    _hadir(kelas, "hadir", peran="admin")
    assert _terlewat(kelas, 1) == []


def test_tanpa_catatan_terkirim_ringkasan_menyusul(kelas):
    _hadir(kelas, "tidak_hadir")
    _catatan_guru(kelas, status="draf")
    assert _terlewat(kelas, 1)[0]["ringkasan"] is None


def test_private_tidak_ikut(kelas):
    assert _terlewat(kelas, 3) == []


def _les(terlewat=(), paket="mini"):
    return baca.Les(paket_kode=paket, paket_nama="Mini Class", mode="online", sesi_selesai=1, total=8,
                    jadwal_rutin="", kelompok="Mini Alfa", berikutnya=None, terlewat=tuple(terlewat))


def test_render_kalimat_details_dan_menyusul():
    item = {"ke": 2, "mulai": "2026-12-03T09:00:00", "status": "tidak_hadir", "topik": None,
            "ringkasan": {"materi": ["Nilai <ribuan>"], "kelompok": None}}
    kosong = dict(item, ke=3, status="izin", ringkasan=None)
    isi = kartu.kartu_paket(_les([item, kosong]), pilihan_lain=False, kelas=None, nama_anak="Raka")
    assert "Raka tidak hadir Kamis, 3 Des (sesi 2)." in isi and "Raka izin" in isi
    assert "<summary>Lihat ringkasan materi sesi 2</summary>" in isi and "Nilai &lt;ribuan&gt;" in isi
    assert kartu.COPY_RINGKASAN_MENYUSUL in isi and kartu.COPY_TIDAK_BISA_ULANG in isi
    assert kartu.COPY_TIDAK_BISA_ULANG not in kartu.kartu_paket(_les(), pilihan_lain=False, kelas=None, nama_anak="Raka")


def test_tombol_wa_berisi_kode_murid_tanpa_nama_dan_aman():
    href = kartu.href_wa_pindah(NOMOR, KODE, "mini", kelas=None, paket_nama="")
    pesan = urllib.parse.unquote(href.split("?text=", 1)[1])
    assert href.startswith(NOMOR + "?text=") and KODE in pesan and "Mini Class" in pesan
    isi = kartu.blok(_les(), None, "Raka Sintetis", pilihan_lain=False, kelas=None, nomor_wa=NOMOR, kode_murid=KODE)
    assert kartu.LABEL_PINDAH["mini"] in isi and 'target="_blank" rel="noopener noreferrer"' in isi
    tautan = isi[isi.index(NOMOR):isi.index('"', isi.index(NOMOR))]
    assert "Raka" not in urllib.parse.unquote(tautan)
    assert "jam%20Private" in kartu.href_wa_pindah(NOMOR, KODE, "private", kelas=None, paket_nama="")


def test_tanpa_nomor_atau_kode_tanpa_tombol(monkeypatch):
    assert kartu.href_wa_pindah("", KODE, "mini", kelas=None, paket_nama="") == "" and kartu.href_wa_pindah(NOMOR, None, "mini", kelas=None, paket_nama="") == ""
    isi = kartu.blok(_les(), None, "Raka", pilihan_lain=False, kelas=None, nomor_wa="", kode_murid=KODE)
    assert kartu.LABEL_PINDAH["mini"] not in isi and "wa.me" not in isi
    monkeypatch.setattr("support_settings.baca_publik", lambda: None)
    assert orang_tua_http._nomor_wa() == ""
