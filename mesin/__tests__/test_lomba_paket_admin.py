"""Paket Lomba per event (F2, mockup U1): skema, jarak harga dua arah, dan rute admin. Data sintetis."""
from __future__ import annotations

import re
import sqlite3

import pytest

import contest_paket as PK
import database
import harga
import harga_validasi as hv
import lomba_paket_katalog as katalog
from cek_http_kit import server  # noqa: F401
from test_admin_lomba import _cookie_admin, _cookie_guru, _get, _post, _tambah_event

EVENT = PK.PAKET_AKTIF.id
RUTE = "/admin/lomba/%s" % EVENT
BARU = RUTE + "/paket/baru"
KELAS = {"private": 640_000, "mini": 300_000, "peta": 49_000}
HARIAN = {"bulanan": 39_000, "tahunan": 299_000}
KINI = "2026-12-15T03:00:00"


def _isian(**ubah):
    return {**{"nama": "Persiapan 8x", "pertemuan": "8", "harga": "900000", "harga_upgrade": "250000"}, **ubah}


def _token(server, cookie, jalur=BARU):
    kode, isi, _ = _get(server, jalur, cookie)
    assert kode == 200, kode
    badan = re.search(r'<form method="post" action="%s"[^>]*>(.*?)</form>' % re.escape(jalur), isi, re.S).group(1)
    return re.search(r'name="token" value="([^"]+)"', badan).group(1)


def _buat(server, cookie, **ubah):
    return _post(server, BARU, cookie, {"token": _token(server, cookie), **_isian(**ubah)})


def _semua(server):
    with server.buka() as kon:
        return [dict(b) for b in kon.execute("SELECT * FROM lombapaket_katalog ORDER BY id")]


# --- jalur utama ------------------------------------------------------------------------------

def test_admin_menambah_paket_dan_tampil_di_halaman_event(server):
    cookie = _cookie_admin(server)
    kode, _isi, tajuk = _buat(server, cookie)
    assert (kode, tajuk["Location"]) == (303, RUTE + "?hasil=paket_dibuat")
    (baris,) = _semua(server)
    assert (baris["event_id"], baris["nama"], baris["pertemuan"], baris["harga"], baris["harga_upgrade"],
            baris["status"]) == (EVENT, "Persiapan 8x", 8, 900_000, 250_000, "aktif")
    assert baris["diubah_oleh"]
    isi = _get(server, RUTE + "?hasil=paket_dibuat", cookie)[1]
    kartu = isi.split('id="paket"')[1].split("</section>")[0]
    assert "Persiapan 8x" in kartu and "Rp900.000" in kartu and "Rp250.000" in kartu and "+ Tambah paket" in kartu
    assert "Paket ditambahkan." in isi


def test_admin_mengubah_dan_mengarsipkan_paket(server):
    cookie = _cookie_admin(server)
    _buat(server, cookie)
    jalur = RUTE + "/paket/%d" % _semua(server)[0]["id"]
    token = _token(server, cookie, jalur)
    data = {"token": token, **_isian(pertemuan="12", harga="1200000"), "status": "arsip"}
    assert _post(server, jalur, cookie, data)[0] == 303
    (baris,) = _semua(server)
    assert (baris["pertemuan"], baris["harga"], baris["status"], baris["revisi"]) == (12, 1_200_000, "arsip", 2)
    # Form lama (revisi 1) tidak boleh menimpa.
    assert _post(server, jalur, cookie, {**data, "harga": "1500000"})[0] == 403
    assert _semua(server) == [baris]


def test_tanpa_paket_menjelaskan_orang_tua_belum_bisa_membeli(server):
    assert "Belum ada paket" in _get(server, RUTE, _cookie_admin(server))[1]


# --- ditolak tanpa tulis ------------------------------------------------------------------------

@pytest.mark.parametrize("ubah, pesan", [
    ({"nama": "  "}, "Nama paket wajib diisi"),
    ({"pertemuan": "0"}, "Jumlah pertemuan harus"),
    ({"pertemuan": "25"}, "Jumlah pertemuan harus"),
    ({"harga": "900.000"}, "angka saja"),
    ({"harga": "900500"}, "kelipatan"),
    ({"harga": "9000"}, "rentang"),
    ({"harga_upgrade": "901000"}, "lebih besar dari harga paket"),
    ({"harga": "640000"}, "terlalu dekat dengan Private"),
    ({"harga_upgrade": "39000"}, "terlalu dekat dengan Bulanan"),
    ({"harga_upgrade": "49000"}, "terlalu dekat dengan Peta"),
])
def test_isian_tidak_sah_ditolak_400_tanpa_tulis(server, ubah, pesan):
    kode, isi, _ = _buat(server, _cookie_admin(server), **ubah)
    assert kode == 400 and pesan in isi
    assert _semua(server) == []


def test_nama_kembar_di_event_sama_ditolak(server):
    cookie = _cookie_admin(server)
    _buat(server, cookie)
    kode, isi, _ = _buat(server, cookie, nama="persiapan 8X")
    assert kode == 400 and "sudah dipakai" in isi and len(_semua(server)) == 1


def test_dua_paket_lomba_boleh_berharga_sama(server):
    cookie = _cookie_admin(server)
    assert _buat(server, cookie)[0] == _buat(server, cookie, nama="Persiapan 10x", pertemuan="10")[0] == 303


def test_selain_admin_404_identik_dan_tanpa_tulis(server):
    cookie = _cookie_admin(server)
    data = {"token": _token(server, cookie), **_isian()}
    acuan = _get(server, "/admin/tidak-ada-sama-sekali", _cookie_guru(server))
    for kuki in (_cookie_guru(server), ""):
        assert _get(server, BARU, kuki)[:2] == acuan[:2]
        assert _post(server, BARU, kuki, data)[:2] == acuan[:2]
    assert _semua(server) == []


def test_paket_event_lain_dan_id_asing_404(server):
    cookie = _cookie_admin(server)
    _buat(server, cookie)
    _tambah_event(server, "uji_lain", "aktif")
    pid = _semua(server)[0]["id"]
    sebelum = _semua(server)
    for jalur in ("/admin/lomba/uji_lain/paket/%d" % pid, RUTE + "/paket/999", "/admin/lomba/tak_ada/paket/baru",
                  RUTE + "/paket/0", RUTE + "/paket/x"):
        assert _get(server, jalur, cookie)[0] == 404, jalur
        assert _post(server, jalur, cookie, {"token": "x", **_isian(), "status": "arsip"})[0] == 404, jalur
    assert _semua(server) == sebelum


def test_token_salah_dan_field_asing_ditolak(server):
    cookie = _cookie_admin(server)
    assert _post(server, BARU, cookie, {"token": "1.deadbeef", **_isian()})[0] == 403
    assert _post(server, BARU, cookie, {"token": _token(server, cookie), **_isian(), "event_id": "lain"})[0] == 400
    assert _semua(server) == []


def test_event_arsip_tidak_menerima_paket_baru(server):
    cookie = _cookie_admin(server)
    token = _token(server, cookie)
    with server.buka() as kon:
        kon.execute("UPDATE lomba_event SET status='arsip' WHERE id=?", (EVENT,))
    assert _post(server, BARU, cookie, {"token": token, **_isian()})[0] == 409
    assert "Tambah paket" not in _get(server, RUTE, cookie)[1]
    assert _semua(server) == []


def test_harga_produk_lain_tidak_terbaca_503_tanpa_tulis(server, monkeypatch):
    import pengaturan_les
    cookie = _cookie_admin(server)
    token = _token(server, cookie)

    def rusak(path=None):
        raise OSError("sintetis")
    monkeypatch.setattr(pengaturan_les, "harga_harian_ketat", rusak)
    assert _post(server, BARU, cookie, {"token": token, **_isian()})[0] == 503
    assert _semua(server) == []


# --- arah sebaliknya: harga produk lain tidak boleh mendekati harga Lomba -----------------------

def test_harga_kelas_dan_harian_ditolak_bila_mendekati_harga_lomba():
    lain = {"mini": 300_000, "peta": 49_000}
    assert hv.validasi_harga("private", 700_000, lain, HARIAN, (900_000,)) is None
    with pytest.raises(ValueError, match="Paket Lomba"):
        hv.validasi_harga("private", 900_000, lain, HARIAN, (900_000,))
    with pytest.raises(ValueError, match="Paket Lomba"):  # nominal setelah deposit Peta
        hv.validasi_harga("private", 949_000, lain, HARIAN, (900_000,))
    with pytest.raises(ValueError, match="Paket Lomba"):
        hv.validasi_harga_harian({"bulanan": 60_000, "tahunan": 350_000}, KELAS, (60_000,))


def test_ubah_harga_kelas_membaca_harga_lomba_dari_db(server, tmp_path, monkeypatch):
    with server.buka() as kon:
        katalog.buat(kon, EVENT, katalog.Isian("P8", 8, 900_000, 250_000), oleh="uji", kini=KINI)
    assert katalog.harga_ketat() == (250_000, 900_000)
    import admin_store
    import schema_harga
    path = tmp_path / "harga-uji.db"
    admin_store.siapkan(path)
    schema_harga.migrasikan(path)
    with pytest.raises(ValueError, match="Paket Lomba"):
        harga.ubah_harga(path, "private", 900_000, 640_000, "uji", KINI)
    with admin_store.buka_baca(path) as kon:
        assert harga.harga_aktif(kon, "private") == 640_000


def test_harga_ketat_berkas_rusak_melempar_bukan_menebak(tmp_path):
    rusak = tmp_path / "rusak.db"
    rusak.write_bytes(b"bukan sqlite" * 100)
    with pytest.raises(OSError):
        katalog.harga_ketat(rusak)
    assert katalog.harga_ketat(tmp_path / "tidak-ada.db") == ()


# --- skema ------------------------------------------------------------------------------------------

@pytest.fixture()
def db(tmp_path):
    path = tmp_path / "latihan.db"
    database.siapkan(path)
    database.siapkan(path)  # idempoten
    with database.buka(path) as kon:
        yield kon


def test_skema_menolak_hapus_pindah_event_dan_nilai_di_luar_batas(db):
    pid = katalog.buat(db, EVENT, katalog.Isian("P8", 8, 900_000, 250_000), oleh="uji", kini=KINI)
    for sql in ("DELETE FROM lombapaket_katalog", "UPDATE lombapaket_katalog SET event_id='lain'",
                "UPDATE lombapaket_katalog SET harga=900500", "UPDATE lombapaket_katalog SET pertemuan=25",
                "UPDATE lombapaket_katalog SET harga_upgrade=901000", "UPDATE lombapaket_katalog SET status='x'"):
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(sql)
    assert katalog.ambil(db, EVENT, pid).harga == 900_000
    assert katalog.ambil(db, "event_lain", pid) is None
