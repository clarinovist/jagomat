"""Lepas penempatan Private memadamkan baris `sesi_pengganti` lama supaya izin guru tidak menempel ke anak lain.

`jadwal_pertemuan.id` tanpa AUTOINCREMENT: id pertemuan yang dilepas terpakai ulang oleh anak berikutnya, sedangkan
override guru ada di jadwal-private.db yang append-only. Data sintetis.
"""
from __future__ import annotations

import logging
import sqlite3
from contextlib import closing

import pytest

import auth
import guru_izin
import guru_murid_baca as murid_baca
import guru_pengganti as gp
import guru_pengganti_tawar as gpt
import guru_tugas_baca
import jadwal_dasar as jd
import jadwal_lepas
import jadwal_private_dasar as dsr
import jadwal_store as js
import kelas_kit
import schema_jadwal
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401
from test_jadwal_admin_http import (  # noqa: F401
    LEPAS, PENEMPATAN, _aktif, _baris, _guru, _token, _token_lepas, admin, siap)
from admin_pesanan_kit import minta_admin

ADMIN = "admin_sintetis"
X, Y, Z = ("akun_" + c * 32 for c in "123")
SEKARANG = kelas_kit.SESUDAH_UPLOAD
SESUDAH_SESI_PERTAMA = "2026-11-24T00:00:00"


@pytest.fixture(autouse=True)
def berkas(tmp_path, monkeypatch):
    for env, nama in (("JADWAL_PRIVATE_DB", "jadwal-private.db"), ("GURU_PENGGANTI_DB", "guru-pengganti.db"),
                      ("GURU_PERTEMUAN_DB", "guru-pertemuan.db")):
        monkeypatch.setenv(env, str(tmp_path / nama))
    monkeypatch.setattr(auth, "BERKAS_SANDI", tmp_path / "sandi.json")
    return tmp_path


@pytest.fixture()
def kon(tmp_path):
    path = kelas_kit.siapkan_db_kelas(tmp_path)
    schema_jadwal.migrasikan(path)
    with js.buka(path, tulis_data=True) as koneksi:
        yield koneksi


def _tempat(kon, siswa, n, guru, tanggal="2026-11-23", pukul="16:30"):
    order = kelas_kit.lunas(kon, siswa, "private", n=n).order_id
    js.tempatkan(kon, ADMIN, order, guru_id=guru, tanggal=tanggal, jam=pukul, sekarang=SEKARANG)
    return order


def _ids(kon, order_id):
    return [s["id"] for s in js.ringkas_order(kon, order_id)["sesi"]]


def _alihkan(ids, guru=Y):
    guru_izin.tetapkan_banyak(ids, cara="ganti_guru", guru_id=guru, oleh=ADMIN, kini=SEKARANG)


def _lepas(kon, order_id, *, versi=None, sekarang=SEKARANG):
    versi = js.ringkas_order(kon, order_id)["dibuat"] if versi is None else versi
    jadwal_lepas.lepas(kon, ADMIN, order_id, versi=versi, sekarang=sekarang)


def _penanda():
    path = dsr.path_db(None)
    if not path.exists():
        return 0
    with closing(sqlite3.connect(str(path))) as kon_p:
        if not dsr.ada_tabel(kon_p, "pertemuan_dilepas"):
            return 0
        return kon_p.execute("SELECT COUNT(*) FROM pertemuan_dilepas").fetchone()[0]


def _anak_dipegang(kon, guru):
    return [m["siswa_id"] for m in murid_baca.murid_saya(kon, guru, SEKARANG)]


def _ganti_anak(kon):
    """Anak 1 (guru X) dialihkan ke Y, dilepas, lalu anak 2 ditempatkan ke guru Z pada id pertemuan yang sama."""
    lama = _tempat(kon, 1, 1, X)
    ids = _ids(kon, lama)
    _alihkan(ids)
    _lepas(kon, lama)
    baru = _tempat(kon, 2, 2, Z, tanggal="2026-11-24", pukul="10:00")
    assert _ids(kon, baru) == ids, "prasyarat: id pertemuan terpakai ulang"
    return ids


def test_guru_lama_tidak_memegang_apa_pun_milik_anak_baru(kon):
    _ganti_anak(kon)
    for guru in (X, Y):
        assert _anak_dipegang(kon, guru) == []
        assert gp.pertemuan_mendatang(kon, guru, SEKARANG) == []
        assert guru_tugas_baca.daftar_tertaut(kon, guru, SEKARANG) == []
    assert _anak_dipegang(kon, Z) == [2]
    assert len(gp.pertemuan_mendatang(kon, Z, SEKARANG)) == 8
    assert guru_izin.penanganan() == {}
    assert guru_izin.ganti_guru_terbaru() == {}
    assert guru_izin.ganti_guru_sejak("2000-01-01T00:00:00") == []


def test_ganti_guru_sesudah_lepas_tetap_berlaku(kon):
    ids = _ganti_anak(kon)
    _alihkan(ids, guru=X)
    assert set(guru_izin.ganti_guru_terbaru()) == set(ids)
    assert len(guru_izin.ganti_guru_sejak("2000-01-01T00:00:00")) == 8
    assert _anak_dipegang(kon, X) == [2]
    assert len(gp.pertemuan_mendatang(kon, X, SEKARANG)) == 8
    assert gp.pertemuan_mendatang(kon, Z, SEKARANG) == []


def test_penanda_hanya_untuk_pertemuan_yang_punya_override(kon):
    lama = _tempat(kon, 1, 1, X)
    _alihkan(_ids(kon, lama)[:3])
    _lepas(kon, lama)
    assert _penanda() == 3


def test_lepas_ditolak_karena_versi_basi_tidak_menulis_penanda(kon):
    lama = _tempat(kon, 1, 1, X)
    ids = _ids(kon, lama)
    _alihkan(ids)
    with pytest.raises(jd.JadwalKonflik):
        _lepas(kon, lama, versi="2000-01-01T00:00:00")
    assert _penanda() == 0
    assert set(guru_izin.ganti_guru_terbaru()) == set(ids)
    assert _ids(kon, lama) == ids


def test_lepas_ditolak_setelah_pertemuan_mulai_tidak_menulis_penanda(kon):
    lama = _tempat(kon, 1, 1, X)
    _alihkan(_ids(kon, lama))
    with pytest.raises(jd.JadwalKonflik):
        _lepas(kon, lama, sekarang=SESUDAH_SESI_PERTAMA)
    assert _penanda() == 0 and len(guru_izin.penanganan()) == 8


def test_lepas_tanpa_penempatan_tetap_tidak_ditemukan_walau_berkas_private_ada(kon):
    order = _tempat(kon, 1, 1, X)
    _alihkan(_ids(kon, order))
    _lepas(kon, order)
    with pytest.raises(jd.JadwalTidakDitemukan):
        _lepas(kon, order, versi=SEKARANG)


def test_berkas_private_belum_ada_lepas_tetap_jalan_tanpa_membuat_berkas(kon, berkas):
    order = _tempat(kon, 1, 1, X)
    _lepas(kon, order)
    assert js.ringkas_order(kon, order) is None
    assert not (berkas / "jadwal-private.db").exists()
    assert not (berkas / "guru-pengganti.db").exists()


def test_berkas_private_kosong_dianggap_belum_ada(kon, berkas):
    (berkas / "jadwal-private.db").write_bytes(b"")
    order = _tempat(kon, 1, 1, X)
    _lepas(kon, order)
    assert js.ringkas_order(kon, order) is None


def test_berkas_private_lama_tanpa_tabel_penanda_tetap_terbaca(kon):
    order = _tempat(kon, 1, 1, X)
    ids = _ids(kon, order)
    _alihkan(ids)
    with closing(sqlite3.connect(str(dsr.path_db(None)))) as kon_p:
        kon_p.execute("DROP TABLE IF EXISTS pertemuan_dilepas")
        kon_p.commit()
    assert set(guru_izin.penanganan()) == set(ids)
    assert set(guru_izin.ganti_guru_terbaru()) == set(ids)
    assert len(guru_izin.ganti_guru_sejak("2000-01-01T00:00:00")) == 8


@pytest.mark.parametrize("sql", ["UPDATE pertemuan_dilepas SET batas_pengganti=0", "DELETE FROM pertemuan_dilepas"])
def test_penanda_hanya_boleh_ditambah(kon, sql):
    _ganti_anak(kon)
    with closing(sqlite3.connect(str(dsr.path_db(None)))) as kon_p:
        with pytest.raises(sqlite3.IntegrityError):
            kon_p.execute(sql)


def _status_tawaran():
    return {(t["pertemuan_id"], t["guru_id"]): t["status"] for t in gpt.semua_tawaran()}


def test_lepas_membatalkan_tawaran_hidup_tanpa_memulihkan_guru_asal(kon):
    order = _tempat(kon, 1, 1, X)
    ids = _ids(kon, order)
    gpt.tawarkan(ids[0], None, X, Y, ADMIN, SEKARANG)
    gpt.tawarkan(ids[1], None, X, Z, ADMIN, SEKARANG)
    gpt.tawarkan(9999, None, X, Y, ADMIN, SEKARANG)
    with closing(sqlite3.connect(str(dsr.path_db(None).parent / "guru-pengganti.db"))) as kon_t:
        kon_t.execute("UPDATE pengganti_tawaran SET status='dikonfirmasi' WHERE pertemuan_id=?", (ids[1],))
        kon_t.commit()
    _lepas(kon, order)
    assert _status_tawaran() == {(ids[0], Y): "batal", (ids[1], Z): "batal", (9999, Y): "ditawarkan"}
    assert guru_izin.penanganan() == {}


def test_tawaran_gagal_dibatalkan_tidak_menggagalkan_lepas(kon, monkeypatch, caplog):
    order = _tempat(kon, 1, 1, X)

    def _rusak(*_a, **_k):
        raise gpt.GalatTawaran("rusak")

    monkeypatch.setattr(gpt, "batalkan_untuk_pertemuan", _rusak, raising=False)
    with caplog.at_level(logging.ERROR):
        _lepas(kon, order)
    assert js.ringkas_order(kon, order) is None
    assert "tawaran" in caplog.text


def _tempat_http(server_uji, cookie):
    order = _aktif("private")
    data = _token(cookie, "jadwal_tempatkan", {"order_id": order})
    data.update({"guru_id": _guru(), "tanggal": "2026-11-25", "jam": "16:30"})
    assert minta_admin(server_uji, PENEMPATAN, cookie, data)[0] == 303
    ids = [b["id"] for b in _baris("SELECT id FROM jadwal_pertemuan WHERE order_id=? ORDER BY ke", (order,))]
    _alihkan(ids)
    return order, ids


def test_lepas_lewat_http_menulis_penanda(siap, admin):  # noqa: F811
    order, ids = _tempat_http(siap, admin)
    assert minta_admin(siap, LEPAS, admin, _token_lepas(admin, order))[0] == 303
    assert _penanda() == len(ids) == 8
    assert guru_izin.penanganan() == {}


def test_lepas_lewat_http_berkas_private_rusak_503_tanpa_efek(siap, admin, berkas):  # noqa: F811
    order, _ids_ = _tempat_http(siap, admin)
    lepas = _token_lepas(admin, order)
    (berkas / "jadwal-private.db").write_bytes(b"bukan basis data " * 100)
    kode, isi, _ = minta_admin(siap, LEPAS, admin, lepas)
    assert kode == 503 and "Jadwal belum siap" in isi
    assert _baris("SELECT COUNT(*) AS n FROM jadwal_penempatan WHERE order_id=?", (order,))[0]["n"] == 1
