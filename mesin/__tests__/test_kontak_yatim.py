"""Kontak WhatsApp yatim: hapus sinkron (admin hapus login, hapus siswa/akun murid) dan sapuan terjadwal.

Data sintetis; nomor rekaan. Kontak adalah data orang dewasa pembayar: tidak boleh tersisa ketika akunnya hilang.
"""
from __future__ import annotations

import json
import logging
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import account_pages
import admin_accounts
import admin_contracts as c
import admin_maintenance
import admin_service
import admin_store
import auth
import database
import kontak_akun
import kontak_sapuan
from test_admin_guru_akun_http import GURU_BARU, SANDI_ADMIN, _hidden, _id, _login, _minta, _post, isi_guru, server  # noqa: F401

ACTOR = "akun_" + "a" * 32
GURU = "akun_" + "b" * 32
GURU_LAIN = "akun_" + "c" * 32
TOKEN = "T" * 48
WA = "6281234567890"
WA_LAIN = "6285551234567"
EPOCH = 1_800_000_000  # 2027-01-15 08:00:00 UTC
WAKTU = datetime.fromtimestamp(EPOCH, timezone.utc)
FORMAT = "%Y-%m-%dT%H:%M:%S"


def _iso(selisih=timedelta(0)):
    return (WAKTU - selisih).strftime(FORMAT)


def _id_n(n):
    return "akun_%032x" % n


def _simpan(kon, id_akun, selisih=timedelta(hours=1), wa=WA):
    kontak_akun.simpan(kon, id_akun, wa, _iso(selisih))


def _ids(path):
    with sqlite3.connect(path) as kon:
        return {r[0] for r in kon.execute("SELECT id_akun FROM kontak_akun")}


@pytest.fixture(autouse=True)
def _reset_throttle():
    kontak_sapuan._terakhir.clear()
    yield
    kontak_sapuan._terakhir.clear()


# --- admin hapus login: kontak ikut hilang ------------------------------

def _akun(nama, peran, id_akun, **tambahan):
    return {"pengguna": nama, "peran": peran, "id_akun": id_akun, "revisi_auth": 0 if id_akun != ACTOR else 3,
            **tambahan, **auth.buat_hash("sandi-sintetis-12345")}


@pytest.fixture()
def toko(tmp_path):
    admin = tmp_path / "admin.db"
    akun = tmp_path / "sandi.json"
    db = tmp_path / "app.db"
    admin_store.siapkan(admin, sekarang=1)
    database.siapkan(db)
    akun.write_text(json.dumps({"operasi_admin": {}, "akun": [
        _akun("admin-s", "admin", ACTOR), _akun("guru-s", "guru", GURU), _akun("guru-lain", "guru", GURU_LAIN),
    ]}), encoding="utf-8")
    with database.buka(db) as kon:
        _simpan(kon, GURU)
        _simpan(kon, GURU_LAIN, wa=WA_LAIN)
        _simpan(kon, ACTOR, wa="6285550000001")
    return admin, akun, db


def _hapus(toko, nomor=1, *, path_db="isi", target=GURU, revisi=0, failpoint=None, aksi=c.AKSI_HAPUS_LOGIN):
    admin, akun, db = toko
    perintah = c.PerintahAkun("operasi_%04d" % nomor, ACTOR, 3, aksi, target, revisi, "guru", TOKEN)
    return admin_service.jalankan(
        admin, akun, perintah, sandi_baru="x" * 14 if aksi == c.AKSI_RESET_SANDI else None, sekarang=EPOCH,
        failpoint=failpoint, path_db=db if path_db == "isi" else path_db,
    )


def test_hapus_login_menghapus_kontak_akun_itu_saja(toko):
    _, akun, db = toko
    hasil = _hapus(toko)
    assert hasil.hasil.status == "succeeded"
    assert auth.cari_akun("guru-s", akun) is None
    assert _ids(db) == {GURU_LAIN, ACTOR}


def test_hapus_login_tanpa_path_db_tidak_menyentuh_kontak(toko):
    _hapus(toko, path_db=None)
    assert GURU in _ids(toko[2])


def test_aksi_lain_tidak_menghapus_kontak(toko):
    _hapus(toko, aksi=c.AKSI_CABUT_SESI)
    assert _ids(toko[2]) == {GURU, GURU_LAIN, ACTOR}


def test_hapus_login_gagal_sebelum_replace_membatalkan_hapus_kontak(toko):
    _, akun, db = toko
    hasil = _hapus(toko, failpoint="sebelum_replace")
    assert hasil.hasil.status == "failed_before_commit"
    assert auth.cari_akun("guru-s", akun) is not None
    assert GURU in _ids(db)


def test_hapus_login_konflik_revisi_tidak_menghapus_kontak(toko):
    _, akun, db = toko
    hasil = _hapus(toko, revisi=9)
    assert hasil.hasil.status == "conflict"
    assert auth.cari_akun("guru-s", akun) is not None
    assert GURU in _ids(db)


def test_hapus_login_crash_setelah_replace_tetap_menghapus_kontak(toko):
    _, akun, db = toko
    with pytest.raises(admin_service.CrashSebelumFinalisasi):
        _hapus(toko, failpoint="setelah_replace")
    assert auth.cari_akun("guru-s", akun) is None
    assert GURU not in _ids(db)


def test_hapus_login_db_tak_bisa_dikunci_gagal_bersih_tanpa_hapus_akun(toko, tmp_path):
    _, akun, _db = toko
    hasil = _hapus(toko, path_db=tmp_path / "tidak-ada.db")
    assert hasil.hasil.status == "failed_before_commit"
    assert auth.cari_akun("guru-s", akun) is not None


def test_hapus_login_db_tanpa_tabel_kontak_tetap_berhasil(toko, tmp_path):
    kosong = tmp_path / "kosong.db"
    sqlite3.connect(kosong).close()
    hasil = _hapus(toko, path_db=kosong)
    assert hasil.hasil.status == "succeeded"
    assert auth.cari_akun("guru-s", toko[1]) is None


def test_hapus_login_db_terkunci_menolak_tanpa_hapus_akun(toko, monkeypatch):
    _, akun, db = toko
    monkeypatch.setattr("admin_kontak_hapus._TIMEOUT_DB_DETIK", 0.05)
    penahan = sqlite3.connect(db)
    penahan.execute("BEGIN IMMEDIATE")
    try:
        hasil = _hapus(toko)
    finally:
        penahan.rollback()
        penahan.close()
    assert hasil.hasil.status == "failed_before_commit"
    assert auth.cari_akun("guru-s", akun) is not None
    assert GURU in _ids(db)


def test_hapus_login_lewat_http_menghapus_kontak_guru(isi_guru):
    with isi_guru.buka() as kon:
        _simpan(kon, _id(GURU_BARU))
        _simpan(kon, _id("Koordinator-C"), wa=WA_LAIN)
    token = _login(isi_guru, "Admin-C", SANDI_ADMIN)
    _, review, _ = _minta(isi_guru, "/admin/tinjau?aksi=account_login_delete&id=%s&dari=guru" % _id(GURU_BARU),
                          cookie=token)
    id_hapus = _id(GURU_BARU)
    kode, _, _ = _post(isi_guru, token, {"aksi": "account_login_delete", "csrf": _hidden(review, "csrf"),
                                         "tinjauan": _hidden(review, "tinjauan"), "reauth": SANDI_ADMIN,
                                         "konfirmasi": "1"})
    assert kode == 303 and auth.cari_akun(GURU_BARU) is None
    assert id_hapus not in _ids(database.BAWAAN)
    assert _id("Koordinator-C") in _ids(database.BAWAAN)


# --- account_pages: hapus siswa / akun murid ------------------------------

@pytest.fixture()
def siap(tmp_path, monkeypatch):
    db = tmp_path / "uji.db"
    berkas = tmp_path / "sandi.json"
    database.siapkan(db)
    monkeypatch.setattr(database, "BAWAAN", db)
    monkeypatch.setattr(auth, "BERKAS_SANDI", berkas)
    auth.simpan_sandi("sandi-lama-panjang", "guru", berkas)
    return db


def _murid_dengan_kontak(db, nama="Anak Uji", pemilik="guru"):
    with database.buka(db) as kon:
        sid = database.tambah_siswa(kon, nama, "P3", pemilik=pemilik)
    auth.tambah_akun(nama.lower().replace(" ", "-"), "sandi-murid-123", "murid", siswa_id=sid)
    login = nama.lower().replace(" ", "-")
    id_akun = auth.cari_akun(login)["id_akun"]
    with database.buka(db) as kon:
        _simpan(kon, id_akun)
        _simpan(kon, _id_n(99), wa=WA_LAIN)
    return sid, login, id_akun


def test_siswa_hapus_menghapus_kontak_akun_murid(siap):
    sid, login, id_akun = _murid_dengan_kontak(siap)
    with database.buka(siap) as kon:
        _pesan, galat = account_pages.proses_akun(kon, {"aksi": "siswa_hapus", "siswa_id": str(sid)}, "guru")
    assert galat == "" and auth.cari_akun(login) is None
    assert _ids(siap) == {_id_n(99)}


def test_akun_murid_hapus_menghapus_kontak_milik_akun_itu(siap):
    _sid, login, _id_akun = _murid_dengan_kontak(siap)
    with database.buka(siap) as kon:
        _pesan, galat = account_pages.proses_akun(kon, {"aksi": "akun_murid_hapus", "nama": login}, "guru")
    assert galat == "" and auth.cari_akun(login) is None
    assert _ids(siap) == {_id_n(99)}


def test_akun_murid_hapus_bukan_milik_tidak_menghapus_kontak(siap):
    _sid, login, id_akun = _murid_dengan_kontak(siap, pemilik="keluarga-lain")
    with database.buka(siap) as kon:
        _pesan, galat = account_pages.proses_akun(kon, {"aksi": "akun_murid_hapus", "nama": login}, "guru")
    assert galat and auth.cari_akun(login) is not None
    assert id_akun in _ids(siap)


@pytest.mark.parametrize("peran", ["guru", "admin"])
def test_admin_akun_murid_hapus_dengan_nama_akun_non_murid_tidak_menghapus_kontaknya(siap, peran):
    auth.tambah_akun("bu-guru-uji", "sandi-guru-1234567", "guru")
    id_guru = auth.cari_akun("bu-guru-uji")["id_akun"]
    with database.buka(siap) as kon:
        _simpan(kon, id_guru)
        _pesan, galat = account_pages.proses_akun(kon, {"aksi": "akun_murid_hapus", "nama": "bu-guru-uji"}, "pengguna-uji", peran=peran)
    assert galat and auth.cari_akun("bu-guru-uji") is not None
    assert id_guru in _ids(siap)


@pytest.mark.parametrize("aksi", ["siswa_hapus", "akun_murid_hapus"])
def test_hapus_murid_gagal_di_auth_mengembalikan_kontak(siap, monkeypatch, aksi):
    sid, login, id_akun = _murid_dengan_kontak(siap)

    def rusak(*_a, **_k):
        raise OSError("disk penuh sintetis")

    monkeypatch.setattr(auth, "hapus_akun", rusak)
    data = {"aksi": aksi, "siswa_id": str(sid)} if aksi == "siswa_hapus" else {"aksi": aksi, "nama": login}
    with pytest.raises(OSError):
        with database.buka(siap) as kon:
            account_pages.proses_akun(kon, data, "guru")
    assert id_akun in _ids(siap)


def test_hapus_murid_tanpa_tabel_kontak_tetap_berhasil(siap):
    _sid, login, _ = _murid_dengan_kontak(siap)
    with database.buka(siap) as kon:
        kon.execute("DROP TABLE kontak_akun")
        _pesan, galat = account_pages.proses_akun(kon, {"aksi": "akun_murid_hapus", "nama": login}, "guru")
    assert galat == "" and auth.cari_akun(login) is None


# --- sapuan terjadwal -----------------------------------------------------

@pytest.fixture()
def sapuan(tmp_path):
    db = tmp_path / "sapu.db"
    akun = tmp_path / "sandi.json"
    database.siapkan(db)
    akun.write_text(json.dumps({"akun": [_akun("guru-s", "guru", GURU), _akun("guru-lain", "guru", GURU_LAIN)]}),
                    encoding="utf-8")
    return db, akun


def _isi(db, ids, selisih=timedelta(days=3)):
    with database.buka(db) as kon:
        for i in ids:
            _simpan(kon, i, selisih)


def test_sapuan_menghapus_yatim_dan_kedaluwarsa_dan_mempertahankan_akun_hidup(sapuan):
    db, akun = sapuan
    _isi(db, [GURU, GURU_LAIN])
    _isi(db, [_id_n(1)])  # yatim lama
    with database.buka(db) as kon:
        _simpan(kon, GURU_LAIN, timedelta(days=400))  # akun hidup tapi kedaluwarsa (365 hari)
    hasil = kontak_sapuan.sapu_terjadwal(db, akun, sekarang=EPOCH)
    assert hasil == {"kedaluwarsa": 1, "yatim": 1}
    assert _ids(db) == {GURU}


def test_sapuan_tidak_menghapus_kontak_baru_yang_akunnya_belum_terlihat(sapuan):
    db, akun = sapuan
    _isi(db, [_id_n(2)], selisih=timedelta(minutes=30))  # dalam tenggang saga registrasi
    _isi(db, [_id_n(3)], selisih=kontak_sapuan.TENGGANG_YATIM_DETIK * timedelta(seconds=1) + timedelta(minutes=1))
    kontak_sapuan.sapu_terjadwal(db, akun, sekarang=EPOCH)
    assert _ids(db) == {_id_n(2)}


def test_sapuan_daftar_akun_kosong_tidak_menghapus_apa_pun(sapuan, tmp_path):
    db, _ = sapuan
    _isi(db, [GURU, _id_n(1)])
    kosong = tmp_path / "kosong.json"
    kosong.write_text(json.dumps({"akun": []}), encoding="utf-8")
    with pytest.raises(ValueError):
        kontak_sapuan.sapu_terjadwal(db, kosong, sekarang=EPOCH)
    assert _ids(db) == {GURU, _id_n(1)}


def test_sapuan_berkas_akun_hilang_tidak_menghapus_apa_pun(sapuan, tmp_path):
    db, _ = sapuan
    _isi(db, [GURU, _id_n(1)])
    with pytest.raises((ValueError, OSError)):
        kontak_sapuan.sapu_terjadwal(db, tmp_path / "tidak-ada.json", sekarang=EPOCH)
    assert _ids(db) == {GURU, _id_n(1)}


def _tabel_besar(db, akun, tmp_path, total, hidup):
    """total baris kontak; 'hidup' pertama punya akun, sisanya yatim lama."""
    ids = [_id_n(1000 + n) for n in range(total)]
    akun.write_text(json.dumps({"akun": [_akun("a%d" % n, "guru", ids[n]) for n in range(hidup)]}), encoding="utf-8")
    _isi(db, ids)
    return ids


def test_guard_menahan_putaran_bila_yatim_melebihi_batas_baris(sapuan, tmp_path, caplog):
    db, akun = sapuan
    total = kontak_sapuan.BATAS_YATIM_BARIS + 1 + 200
    _tabel_besar(db, akun, tmp_path, total, hidup=200)
    caplog.set_level(logging.WARNING)
    assert kontak_sapuan.sapu_terjadwal(db, akun, sekarang=EPOCH) is None
    assert len(_ids(db)) == total
    peringatan = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(peringatan) == 1
    pesan = peringatan[0].getMessage()
    assert "akun_" not in pesan and WA not in pesan and str(kontak_sapuan.BATAS_YATIM_BARIS + 1) in pesan


def test_guard_membolehkan_tepat_di_batas_baris(sapuan, tmp_path):
    db, akun = sapuan
    batas = kontak_sapuan.BATAS_YATIM_BARIS
    _tabel_besar(db, akun, tmp_path, batas + 200, hidup=200)
    assert kontak_sapuan.sapu_terjadwal(db, akun, sekarang=EPOCH) == {"kedaluwarsa": 0, "yatim": batas}
    assert len(_ids(db)) == 200


def test_guard_menahan_bila_yatim_melebihi_persen_dan_batas_bawah(sapuan, tmp_path):
    db, akun = sapuan
    _tabel_besar(db, akun, tmp_path, 10, hidup=6)  # 4 yatim = 40% > 20% dan > batas bawah
    assert kontak_sapuan.sapu_terjadwal(db, akun, sekarang=EPOCH) is None
    assert len(_ids(db)) == 10


def test_guard_tabel_kecil_dengan_sedikit_yatim_tetap_disapu(sapuan, tmp_path):
    db, akun = sapuan
    _tabel_besar(db, akun, tmp_path, 4, hidup=2)  # 2 yatim = 50%, tapi <= batas bawah
    assert kontak_sapuan.sapu_terjadwal(db, akun, sekarang=EPOCH)["yatim"] == 2
    assert len(_ids(db)) == 2


def test_guard_menahan_membatalkan_juga_penghapusan_kedaluwarsa(sapuan, tmp_path):
    db, akun = sapuan
    total = kontak_sapuan.BATAS_YATIM_BARIS + 1 + 200
    ids = _tabel_besar(db, akun, tmp_path, total, hidup=200)
    with database.buka(db) as kon:
        _simpan(kon, ids[0], timedelta(days=500))  # hidup tapi kedaluwarsa
    assert kontak_sapuan.sapu_terjadwal(db, akun, sekarang=EPOCH) is None
    assert ids[0] in _ids(db)


def test_throttle_melewati_putaran_sebelum_interval(sapuan):
    db, akun = sapuan
    _isi(db, [GURU, _id_n(1)])
    assert kontak_sapuan.sapu_terjadwal(db, akun, sekarang=EPOCH)["yatim"] == 1
    _isi(db, [_id_n(2)])
    assert kontak_sapuan.sapu_terjadwal(db, akun, sekarang=EPOCH + 60) is None
    assert _id_n(2) in _ids(db)
    assert kontak_sapuan.sapu_terjadwal(db, akun, sekarang=EPOCH + kontak_sapuan.INTERVAL_SAPUAN_DETIK)["yatim"] == 1
    assert _id_n(2) not in _ids(db)


def test_percobaan_gagal_tetap_dihitung_throttle_supaya_tidak_berulang_tiap_putaran(sapuan, tmp_path):
    db, _ = sapuan
    _isi(db, [GURU, _id_n(1)])
    with pytest.raises((ValueError, OSError)):
        kontak_sapuan.sapu_terjadwal(db, tmp_path / "tidak-ada.json", sekarang=EPOCH)
    # putaran 60 detik kemudian dilewati walau berkas akun kini ada
    akun = tmp_path / "ada.json"
    akun.write_text(json.dumps({"akun": [_akun("guru-s", "guru", GURU)]}), encoding="utf-8")
    assert kontak_sapuan.sapu_terjadwal(db, akun, sekarang=EPOCH + 60) is None
    assert _id_n(1) in _ids(db)


def test_sapuan_db_tanpa_tabel_dilewati_dan_db_hilang_menjadi_galat_sqlite(sapuan, tmp_path):
    _, akun = sapuan
    kosong = tmp_path / "kosong.db"
    sqlite3.connect(kosong).close()
    assert kontak_sapuan.sapu_terjadwal(kosong, akun, sekarang=EPOCH) is None
    with pytest.raises(sqlite3.Error):
        kontak_sapuan.sapu_terjadwal(tmp_path / "hilang.db", akun, sekarang=EPOCH)


# --- pemeliharaan admin ---------------------------------------------------

def _pemeliharaan(tmp_path):
    admin = tmp_path / "admin.db"
    transient = tmp_path / "transient.db"
    import admin_bulk
    admin_store.siapkan(admin, sekarang=1)
    admin_bulk.siapkan_transient(transient)
    return admin, transient


def test_pemeliharaan_menjalankan_sapuan_hanya_bila_path_kontak_diberikan(sapuan, tmp_path, monkeypatch):
    db, akun = sapuan
    monkeypatch.setattr(database, "BAWAAN", db)  # DB bawaan = DB uji: sapuan tak boleh menyentuhnya tanpa path eksplisit
    monkeypatch.setattr(auth, "BERKAS_SANDI", akun)
    _isi(db, [GURU, _id_n(1)])
    admin, transient = _pemeliharaan(tmp_path)
    admin_maintenance.jalankan(admin, transient, sekarang=EPOCH)
    assert _id_n(1) in _ids(db)  # tanpa path eksplisit: DB aplikasi tak disentuh
    admin_maintenance.jalankan(admin, transient, sekarang=EPOCH, path_kontak_db=db, path_auth_kontak=akun)
    assert _ids(db) == {GURU}


def test_galat_sapuan_tidak_menggagalkan_pemeliharaan_dan_tidak_membocorkan_detail(sapuan, tmp_path, monkeypatch, capsys):
    db, akun = sapuan
    admin, transient = _pemeliharaan(tmp_path)

    def rusak(*_a, **_k):
        raise OSError("rahasia-path-sintetis")

    monkeypatch.setattr(kontak_sapuan, "sapu_terjadwal", rusak)
    hasil = admin_maintenance.jalankan(admin, transient, sekarang=EPOCH, path_kontak_db=db, path_auth_kontak=akun)
    assert hasil.audit_dihapus >= 0
    err = capsys.readouterr().err
    assert "Sapuan kontak tertunda" in err and "rahasia" not in err


def test_server_meneruskan_path_kontak_ke_pemeliharaan(monkeypatch, tmp_path):
    import sys
    from types import SimpleNamespace
    import serve
    panggilan = []
    monkeypatch.setitem(sys.modules, "admin_maintenance", SimpleNamespace(
        jalankan=lambda *a, **k: panggilan.append(k)))
    layanan = serve.PemeliharaanAdmin(tmp_path / "a.db", tmp_path / "t.db", None, tmp_path / "app.db", tmp_path / "s.json")
    layanan._putaran()
    assert panggilan == [{"path_riset": None, "path_kontak_db": tmp_path / "app.db",
                          "path_auth_kontak": tmp_path / "s.json"}]
