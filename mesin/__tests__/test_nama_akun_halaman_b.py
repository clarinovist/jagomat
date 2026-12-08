"""Nama login (bukan id akun mentah) di halaman admin tahap B: guru, riwayat, batch, AI, anak, verifikasi, tagihan.

Data sintetis saja. Yang dicek: nama muncul di teks yang terlihat, id 32-heks tidak muncul di teks itu (href, title,
value boleh), akun hilang tampil "Akun terhapus (...)", dan peta akun dibaca sekali per render, bukan per baris.
"""
from __future__ import annotations

import re
import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_anak_riwayat as anak_riwayat  # noqa: E402
import admin_guru_akun as guru_akun  # noqa: E402
import admin_guru_akun_pages as guru_akun_pages  # noqa: E402
import admin_guru_rumah_pages as guru_rumah  # noqa: E402
import admin_history_store  # noqa: E402
import admin_pages  # noqa: E402
import admin_pesanan_http  # noqa: E402
import admin_riwayat_pages as riwayat  # noqa: E402
import admin_store  # noqa: E402
import admin_verifikasi_pages as verifikasi  # noqa: E402
import ai_pages  # noqa: E402
import auth  # noqa: E402

ID_ADMIN = "akun_" + "a" * 32
ID_GURU = "akun_" + "c" * 32
ID_HAPUS = "akun_" + "d" * 32
ID_ORANG_TUA = "akun_" + "e" * 32
TEKS_HAPUS = "Akun terhapus (akun_dddddddd)"
PETA = {ID_ADMIN: "admin-contoh", ID_GURU: "guru-contoh", ID_ORANG_TUA: "ortu-contoh"}
WAKTU_ISO = "2026-12-01T10:00:00"
WAKTU_EPOCH = 1_764_583_200


def _teks(isi: str) -> str:
    """Teks yang terlihat: tag dibuang (atribut href/title/value tidak ikut dihitung)."""
    return re.sub(r"<[^>]+>", " ", isi)


def _kon_pesanan(*baris):
    kon = sqlite3.connect(":memory:")
    kon.row_factory = sqlite3.Row
    kon.execute("CREATE TABLE pesanan_order (order_id TEXT PRIMARY KEY, akun_id TEXT)")
    kon.executemany("INSERT INTO pesanan_order VALUES (?, ?)", baris)
    return kon


def _halaman(item) -> admin_history_store.HalamanRiwayat:
    return admin_history_store.HalamanRiwayat(tuple(item), len(item), 1, 25, 1)


def _akun_stub(monkeypatch, akun):
    monkeypatch.setattr(auth, "muat_akun", lambda: akun)


# --- guru: detail Riwayat status dan kartu Akun nonaktif -----------------------------------

def test_riwayat_status_guru_menampilkan_nama_pengelola_bukan_id():
    # Arrange
    jurnal = (SimpleNamespace(pada=WAKTU_ISO, aksi="nonaktifkan", oleh=ID_ADMIN, revisi=2),)
    data = SimpleNamespace(gagal_jurnal=False, jurnal=jurnal, riwayat_tambahan=(), guru=SimpleNamespace(id_akun=ID_GURU))

    # Act
    isi = guru_rumah._riwayat(data, PETA)

    # Assert
    assert "admin-contoh" in _teks(isi)
    assert ID_ADMIN not in _teks(isi)


def test_riwayat_status_guru_pengelola_terhapus_tampil_akun_terhapus():
    # Arrange
    jurnal = (SimpleNamespace(pada=WAKTU_ISO, aksi="aktifkan", oleh=ID_HAPUS, revisi=3),)
    data = SimpleNamespace(gagal_jurnal=False, jurnal=jurnal, riwayat_tambahan=(), guru=SimpleNamespace(id_akun=ID_GURU))

    # Act
    isi = guru_rumah._riwayat(data, PETA)

    # Assert
    assert TEKS_HAPUS in _teks(isi)
    assert "d" * 32 not in _teks(isi)


@pytest.mark.parametrize("oleh, tampil, rahasia", [
    (ID_ADMIN, "Dinonaktifkan oleh admin-contoh", ID_ADMIN),
    (ID_HAPUS, "Dinonaktifkan oleh " + TEKS_HAPUS, "d" * 32),
])
def test_kartu_akun_nonaktif_menampilkan_nama_yang_menonaktifkan(oleh, tampil, rahasia):
    # Arrange
    guru = guru_akun.GuruRingkas(
        id_akun=ID_GURU, pengguna="guru-contoh", asal="admin", lembaga=None, peran_lembaga=None,
        jumlah_siswa=0, jumlah_sesi=0, aktivitas_terakhir=None, nonaktif=True, nonaktif_oleh=oleh)

    # Act
    isi = guru_akun_pages._kartu_nonaktif(guru, PETA)

    # Assert
    assert tampil in _teks(isi)
    assert rahasia not in _teks(isi)


# --- riwayat admin: tindakan, AI, batch, dan status guru -----------------------------------

def test_rincian_tindakan_pelaku_dan_target_akun_tampil_sebagai_nama():
    # Arrange
    item = SimpleNamespace(dibuat=WAKTU_ISO, actor_id=ID_ADMIN, aksi="account_password_reset",
                           target_id=ID_ORANG_TUA)

    # Act
    teks = _teks(riwayat._rincian_entri(item, PETA))

    # Assert
    assert "admin-contoh" in teks and "ortu-contoh" in teks
    assert ID_ADMIN not in teks and ID_ORANG_TUA not in teks


def test_rincian_tindakan_target_bukan_akun_tetap_referensi_kode():
    # Arrange
    item = SimpleNamespace(dibuat=WAKTU_ISO, actor_id=ID_ADMIN, aksi="student_level_update",
                           target_id="student_12")

    # Act
    teks = _teks(riwayat._rincian_entri(item, PETA))

    # Assert
    assert "student_12" in teks


def test_riwayat_ai_pelaku_tampil_sebagai_nama():
    # Arrange
    aksi = next(iter(riwayat.LABEL_AKSI_AI))
    baris = SimpleNamespace(dibuat=WAKTU_ISO, actor_id=ID_ADMIN, aksi=aksi, status="sukses",
                            operasi_id=None, revisi=0)

    # Act
    isi = riwayat.render_riwayat_ai(_halaman([baris]), peta_nama=PETA)

    # Assert
    assert "admin-contoh" in _teks(isi)
    assert ID_ADMIN not in _teks(isi)


def test_riwayat_batch_pelaku_tampil_sebagai_nama():
    # Arrange
    aksi = next(iter(riwayat.LABEL_AKSI_BATCH))
    baris = SimpleNamespace(batch_id="batch_contoh", actor_id=ID_ADMIN, aksi=aksi, jumlah_total=2,
                            jumlah_status=(("sukses", 2),), dibuat=WAKTU_ISO)

    # Act
    isi = riwayat.render_audit_batch(_halaman([baris]), peta_nama=PETA)

    # Assert
    assert "admin-contoh" in _teks(isi)
    assert ID_ADMIN not in _teks(isi)


def test_status_guru_oleh_admin_dan_guru_hilang_tampil_nama_atau_akun_terhapus():
    # Arrange
    baris = (
        SimpleNamespace(pada=WAKTU_ISO, aksi="nonaktifkan", id_akun=ID_GURU, oleh=ID_ADMIN, revisi=1),
        SimpleNamespace(pada=WAKTU_ISO, aksi="aktifkan", id_akun=ID_HAPUS, oleh=ID_ADMIN, revisi=2),
    )

    # Act
    isi = riwayat.render_riwayat_guru(_halaman(baris), nama_akun={ID_GURU: "guru-contoh"}, peta_nama=PETA)

    # Assert
    teks = _teks(isi)
    assert "guru-contoh" in teks and "admin-contoh" in teks and TEKS_HAPUS in teks
    assert ID_ADMIN not in teks and ID_HAPUS not in teks


def test_peta_nama_dibaca_sekali_per_render_bukan_per_baris(monkeypatch):
    # Arrange
    panggilan = []

    def muat_akun():
        panggilan.append(1)
        return [{"id_akun": ID_ADMIN, "pengguna": "admin-contoh", "peran": "admin"}]

    monkeypatch.setattr(auth, "muat_akun", muat_akun)
    baris = tuple(SimpleNamespace(pada=WAKTU_ISO, aksi="nonaktifkan", id_akun=ID_GURU, oleh=ID_ADMIN, revisi=i)
                  for i in range(5))

    # Act
    isi = riwayat.render_riwayat_guru(_halaman(baris), nama_akun={ID_GURU: "guru-contoh"})

    # Assert
    assert len(panggilan) == 1
    assert "admin-contoh" in _teks(isi)


# --- detail batch admin dan riwayat AI di kartu Akun ----------------------------------------

def test_detail_batch_actor_dan_penyerahan_tampil_sebagai_nama():
    # Arrange
    batch = SimpleNamespace(batch_id="batch_contoh", actor_id=ID_ADMIN, aksi="kirim", status="sukses",
                            jumlah_total=1)
    penyerahan = (SimpleNamespace(operasi_id="op_contoh", actor_id=ID_ORANG_TUA, jumlah=1, dibuat=WAKTU_ISO),)
    data = SimpleNamespace(batch=batch, item=(), kelompok=(), penyerahan=penyerahan)

    # Act
    isi = admin_pages.render_audit_batch_detail(data, PETA)

    # Assert
    teks = _teks(isi)
    assert "Actor: admin-contoh" in teks
    assert "ortu-contoh" in teks
    assert ID_ADMIN not in teks and ID_ORANG_TUA not in teks


def test_kartu_riwayat_pengaturan_ai_diubah_oleh_nama():
    # Arrange
    audit = [{"revisi": 1, "actor_id": ID_ADMIN, "field": "aktif", "dibuat": WAKTU_ISO}]

    # Act
    isi = ai_pages._kartu_riwayat(audit, PETA)

    # Assert
    assert "diubah oleh admin-contoh" in _teks(isi)
    assert ID_ADMIN not in _teks(isi)


# --- riwayat anak: jejak PIN, kontak, dan pembacaan jurnal ---------------------------------

def test_jejak_pin_dan_kontak_memakai_nama_atau_akun_terhapus():
    # Arrange
    peta_anak = {ID_ADMIN: "admin-contoh"}
    jejak_pin = [("hapus_admin", ID_ADMIN, WAKTU_ISO)]
    entri_kontak = [SimpleNamespace(pada=WAKTU_EPOCH, aksi="ubah", oleh=ID_HAPUS)]

    # Act
    gabung = anak_riwayat.gabung_jejak_pin(anak_riwayat.HasilRiwayat((), 0), jejak_pin, nama_akun=peta_anak)
    gabung = anak_riwayat.gabung_jejak_kontak(gabung, entri_kontak, nama_akun=peta_anak)

    # Assert
    oleh = {b.aksi: b.oleh for b in gabung.baris}
    assert oleh[anak_riwayat.LABEL_JEJAK_PIN["hapus_admin"]] == "admin-contoh"
    assert oleh[anak_riwayat.LABEL_JEJAK_KONTAK["ubah"]] == TEKS_HAPUS


def test_baca_riwayat_anak_pelaku_hilang_tampil_akun_terhapus(monkeypatch):
    # Arrange
    entri = SimpleNamespace(target_id="student_7", hasil_id=None, jenis_target="student",
                            dibuat=WAKTU_EPOCH, aksi="student_level_update", actor_id=ID_HAPUS, status="sukses")
    daftar = SimpleNamespace(item=(entri,), jumlah_halaman=1)
    monkeypatch.setattr(admin_store, "daftar_riwayat", lambda path_admin, halaman, per_halaman: daftar)

    # Act
    hasil = anak_riwayat.baca("contoh.db", 7, (), nama_akun=PETA)

    # Assert
    assert [b.oleh for b in hasil.baris] == [TEKS_HAPUS]


# --- verifikasi dan tagihan: akun pemesan lewat nama login ---------------------------------

@pytest.mark.parametrize("akun_nama, tampil, tidak_tampil", [
    ("ortu-contoh", "Akun ortu-contoh", "akun_eeeeeeee"),
    (None, "akun_eeeeeeee", "ortu-contoh"),
])
def test_ringkasan_verifikasi_menampilkan_nama_pemesan_atau_awalan_id(akun_nama, tampil, tidak_tampil):
    # Arrange
    detail = {"order_id": "ord_" + "f" * 32, "akun": "akun_eeeeeeee", "status": verifikasi.STATUS_MENUNGGU,
              "akun_nama": akun_nama}

    # Act
    isi = verifikasi._ringkasan(detail)

    # Assert
    assert tampil in _teks(isi)
    assert tidak_tampil not in _teks(isi)


def test_nama_akun_order_memetakan_id_penuh_ledger_ke_nama(monkeypatch):
    # Arrange
    from admin_verifikasi_http import _nama_akun_order

    _akun_stub(monkeypatch, [{"id_akun": ID_ORANG_TUA, "pengguna": "ortu-contoh", "peran": "murid"}])
    kon = _kon_pesanan(("ord_1", ID_ORANG_TUA), ("ord_2", ID_HAPUS))

    # Act / Assert
    assert _nama_akun_order(kon, "ord_1") == "ortu-contoh"
    assert _nama_akun_order(kon, "ord_2") is None
    assert _nama_akun_order(kon, "ord_9") is None


def test_peta_username_memetakan_pemesan_dan_melewatkan_akun_tombstone(monkeypatch):
    # Arrange
    _akun_stub(monkeypatch, [
        {"id_akun": ID_ORANG_TUA, "pengguna": "ortu-contoh", "peran": "murid"},
        {"id_akun": ID_HAPUS, "pengguna": "keluarga_dihapus_xyz", "peran": "murid"},
    ])
    kon = _kon_pesanan(("ord_1", ID_ORANG_TUA), ("ord_2", ID_HAPUS))

    # Act
    peta = admin_pesanan_http._peta_username(kon, ("ord_1", "ord_2"))

    # Assert
    assert peta == {"ord_1": "ortu-contoh"}


def test_akun_tagihan_tampil_nama_login_atau_awalan_id():
    # Arrange
    dengan_nama = {"akun": "akun_eeeeeeee", "akun_nama": "ortu-contoh"}
    tanpa_nama = {"akun": "akun_eeeeeeee"}

    # Act / Assert
    assert admin_pesanan_http._akun_tagihan(dengan_nama) == "ortu-contoh"
    assert admin_pesanan_http._akun_tagihan(tanpa_nama) == '<code class="admin-id">akun_eeeeeeee</code>'
