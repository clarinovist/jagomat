"""Refund Paket Belajar order Private: guru pemilik lama tidak bisa membuka atau mengisi sesi lampau (404 identik).

Setelah `pengembalian_kelas.catat_refund_kelas`, baris penempatan order Private dihapus, sehingga
`guru_jadwal_baca._pertemuan_privat_milik` tidak lagi mengenali guru itu sebagai pemilik. Sesi ke-1 yang sudah mulai
sebelum waktu refund berlaku tetap ada dan tidak dibatalkan, tetapi `GET` dan `POST /guru/pertemuan/<id>` harus
menjawab 404 yang identik dengan rute tak dikenal dan dengan pertemuan milik guru lain. POST tidak menulis apa pun.

Kontrol: pada jam yang sama tetapi tanpa refund, guru yang sama mendapat 200 dan POST dengan isian yang sama diterima (303).
Jam hanya diubah sebelum kontrol; setelah kontrol satu-satunya yang berubah adalah refund.
Data sepenuhnya sintetis: akun dari cek_http_kit, anak buatan, dan jam uji lewat fixture `jam`.
"""
from __future__ import annotations

import hashlib
import re
import sqlite3
from pathlib import Path

import pytest

import admin_store
import form_token
import guru_catatan_dasar as catatan_dasar
import guru_pertemuan_aturan as aturan
import guru_pertemuan_dasar as dasar
import guru_pertemuan_http as gph
import jadwal_store as js
import kelas_kit
import pengembalian_kelas as pk
import pesanan
import schema_jadwal
import schema_pengembalian_kelas as spk
import schema_tagihan_catatan
import sessions
from cek_http_kit import AKUN_A, AKUN_B, id_akun, minta_mentah, server, tambah_anak  # noqa: F401
from harian_kit import jam  # noqa: F401
from kelas_http_kit import pasang_skema

TIDAK_ADA = "/guru/tidak-ada"
RUTE = "/guru/pertemuan/"
NAMA_ANAK_A = "Anak Sintetis Alfa"
NAMA_ANAK_B = "Anak Sintetis Beta"
TANGGAL_PRIVAT = "2026-11-25"  # sesi ke-1 16.30 WIB (09.30 UTC)
JAM_PRIVAT = "16:30"
SEBELUM_REFUND = "2026-11-25T12:00:00"  # sesi ke-1 sudah mulai dan masih di dalam jendela catat
REFUND = "2026-11-26T00:00:00"  # waktu berlaku refund
SESUDAH_REFUND = "2026-11-26T01:00:00"
OPERASI = "op-sintetis-404-0001"
TOPIK_AWAL = aturan.daftar_topik_jurnal()[0]
TOPIK_BEDA = aturan.daftar_topik_jurnal()[-1]
POLA_TOKEN = re.compile(r'name="token" value="([^"]+)"')
POLA_HANDLE = re.compile(r'name="anak_([0-9a-f]{16})"')


# --- fixture ------------------------------------------------------------------------------------

@pytest.fixture()
def berkas_catatan(tmp_path, monkeypatch):
    """Berkas catatan pertemuan dan catatan sesi, keduanya sementara di tmp_path."""
    berkas_pertemuan = tmp_path / "guru-pertemuan.db"
    berkas_catatan_sesi = tmp_path / "guru-catatan.db"
    monkeypatch.setenv(dasar.ENV_DB, str(berkas_pertemuan))
    monkeypatch.setenv(catatan_dasar.ENV_DB, str(berkas_catatan_sesi))
    return {"pertemuan": berkas_pertemuan, "catatan": berkas_catatan_sesi}


@pytest.fixture()
def privat(server, jam, berkas_catatan):
    """Guru A: order Private anak Alfa, sesi ke-1 sudah dicatat. Guru B: order Private anak Beta (pembanding asing)."""
    pasang_skema(admin_store.BAWAAN)
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    schema_tagihan_catatan.migrasikan(admin_store.BAWAAN)
    spk.migrasikan(admin_store.BAWAAN)
    jam.nilai = SEBELUM_REFUND
    anak_a = tambah_anak(server, NAMA_ANAK_A, "guru", None)
    anak_b = tambah_anak(server, NAMA_ANAK_B, "guru-b", None)
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        oid_a = _tempatkan_privat(kon, id_akun(AKUN_A), anak_a, n=1)
        oid_b = _tempatkan_privat(kon, id_akun(AKUN_B), anak_b, n=2)
        kon.commit()
    with js.buka(admin_store.BAWAAN) as kon:
        pid_a, mulai_a, _ = _ke1(kon, oid_a)
        pid_b, _, _ = _ke1(kon, oid_b)
    _tulis_sesi_ke1(oid_a, anak_a, pid_a, mulai_a)
    return {"oid_a": oid_a, "oid_b": oid_b, "anak_a": anak_a, "pid_a": pid_a, "pid_b": pid_b,
            "mulai_a": mulai_a, **{"berkas_" + k: v for k, v in berkas_catatan.items()}}


# --- data sintetis ------------------------------------------------------------------------------

def _tempatkan_privat(kon, guru_id, siswa_id, n):
    tagihan = kelas_kit.lunas(kon, siswa_id, "private", n=n)
    js.tempatkan(kon, kelas_kit.ADMIN, tagihan.order_id, guru_id=guru_id, tanggal=TANGGAL_PRIVAT, jam=JAM_PRIVAT,
                 sekarang=kelas_kit.SESUDAH_UPLOAD)
    return tagihan.order_id


def _tulis_sesi_ke1(oid, siswa_id, pertemuan_id, mulai):
    """Kehadiran dan catatan terkirim sesi ke-1, dicatat lewat jalur domain sebelum refund."""
    kunci = aturan.kunci_pertemuan(oid, 1)
    guru = id_akun(AKUN_A)
    dasar.catat(kunci=kunci, pertemuan_id=pertemuan_id, mulai=mulai, topik=TOPIK_AWAL, hadir={oid: "hadir"},
                oleh=guru, peran="guru", pada=SEBELUM_REFUND)
    catatan_dasar.catat(catatan_dasar.bentuk_baris(
        pertemuan_ref=kunci, mulai=mulai, pertemuan_ke=1, guru_akun=guru, materi=["Geometri"],
        catatan_anak_ortu={siswa_id: "Catatan sintetis"}, catatan_kelompok=None, status="terkirim",
        dibuat=SEBELUM_REFUND))


def _refund(oid):
    with pesanan.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        return pk.catat_refund_kelas(kon, oid, OPERASI, kelas_kit.ADMIN, "kebijakan", REFUND)


def _isian_kirim(pertemuan_id, handle):
    """Isian yang akan diterima bila guru masih pemilik: token baru, topik, status, dan catatan berbeda dari seed."""
    token = form_token.buat_token(_principal(AKUN_A), None, domain=gph.DOMAIN_TOKEN_PERTEMUAN,
                                  aksi="pertemuan:%d" % pertemuan_id)
    return {"token": token, "topik": TOPIK_BEDA, "aksi": "kirim", "materi": "Geometri",
            "anak_" + handle: "tidak_hadir", "catatan_" + handle: "Catatan uji sintetis lain"}


# --- pembaca keadaan ----------------------------------------------------------------------------

def _principal(akun):
    principal = sessions.principal_basic(*akun)
    assert principal is not None
    return principal


def _baca_admin(fungsi):
    with js.buka(admin_store.BAWAAN) as kon:
        return fungsi(kon)


def _ke1(kon, oid):
    """(id, mulai, dibatalkan) sesi ke-1 order Private."""
    return tuple(kon.execute(
        "SELECT id, mulai, dibatalkan FROM jadwal_pertemuan WHERE order_id=? AND ke=1", (oid,)).fetchone())


def _dibatalkan_per_ke(kon, oid):
    return [int(r[0]) for r in kon.execute(
        "SELECT dibatalkan FROM jadwal_pertemuan WHERE order_id=? ORDER BY ke", (oid,))]


def _penempatan(kon, oid):
    return kon.execute("SELECT kelompok_id, guru_id FROM jadwal_penempatan WHERE order_id=?", (oid,)).fetchone()


def _keadaan_admin(oid):
    """Baris pertemuan dan penempatan order secara utuh; membuktikan POST tidak menyentuh DB admin."""
    return _baca_admin(lambda kon: (
        [tuple(r) for r in kon.execute("SELECT * FROM jadwal_pertemuan WHERE order_id=? ORDER BY id", (oid,))],
        [tuple(r) for r in kon.execute("SELECT * FROM jadwal_penempatan WHERE order_id=?", (oid,))],
    ))


def _hitung_baris(berkas):
    """(jumlah jurnal, jumlah hadir) dibaca mode ro; (None, None) bila berkas belum ada."""
    if not Path(berkas).exists():
        return (None, None)
    kon = sqlite3.connect(f"{Path(berkas).resolve().as_uri()}?mode=ro", uri=True)
    try:
        return tuple(kon.execute("SELECT COUNT(*) FROM %s" % tabel).fetchone()[0]
                     for tabel in ("pertemuan_jurnal", "pertemuan_hadir"))
    finally:
        kon.close()


def _hash(berkas):
    return hashlib.sha256(Path(berkas).read_bytes()).hexdigest() if Path(berkas).exists() else None


def _keadaan(privat):
    """Semua yang bisa diubah POST: isi terkini sesi ke-1, jumlah baris, hash berkas, dan baris admin order."""
    oid, mulai, siswa = privat["oid_a"], privat["mulai_a"], privat["anak_a"]
    kunci = aturan.kunci_pertemuan(oid, 1)
    return {
        "terkini": dasar.terkini(kunci, mulai),
        "per_siswa": catatan_dasar.terkini_per_siswa(kunci, mulai, [siswa]),
        "baris": _hitung_baris(privat["berkas_pertemuan"]),
        "berkas": (_hash(privat["berkas_pertemuan"]), _hash(privat["berkas_catatan"])),
        "admin": _keadaan_admin(oid),
    }


# --- permintaan HTTP ----------------------------------------------------------------------------

def _jalur(pertemuan_id):
    return f"{RUTE}{pertemuan_id}"


def _handle(isi):
    return POLA_HANDLE.search(isi).group(1)


def _kode_isi(respons):
    return respons[0], respons[1]


# --- kontrol: sebelum refund ---------------------------------------------------------------------

def test_sebelum_refund_guru_pemilik_dapat_200_dengan_form(server, privat):
    # Arrange: fixture sudah menaruh order Private guru A dan guru B, sesi ke-1 sudah dicatat

    # Act
    kode, isi, _ = server.minta(_jalur(privat["pid_a"]), auth=AKUN_A)
    kode_b, _, _ = server.minta(_jalur(privat["pid_b"]), auth=AKUN_B)

    # Assert: guru A melihat form dengan token dan handle anak; pembanding guru B juga 200
    assert kode == 200
    assert kode_b == 200
    assert POLA_TOKEN.search(isi) and POLA_HANDLE.search(isi)
    assert NAMA_ANAK_A in isi


def test_tanpa_refund_post_serupa_pada_jam_yang_sama_diterima_303(server, privat, jam):
    # Arrange: jam sama dengan jam kontrol 404 (sesudah waktu berlaku), tanpa refund; handle dari halaman
    jam.nilai = SESUDAH_REFUND
    _, isi, _ = server.minta(_jalur(privat["pid_a"]), auth=AKUN_A)
    isian = _isian_kirim(privat["pid_a"], _handle(isi))

    # Act
    kode, _, _ = minta_mentah(server, _jalur(privat["pid_a"]), AKUN_A, isian)

    # Assert: isian ini memang diterima bila guru masih pemilik, jadi 404 setelah refund bukan karena isiannya
    assert kode == 303
    assert _keadaan(privat)["terkini"]["hadir"] == {privat["oid_a"]: "tidak_hadir"}


# --- setelah refund: GET -------------------------------------------------------------------------

def test_setelah_refund_get_sesi_lampau_404_identik_dengan_rute_tak_dikenal_dan_milik_asing(server, privat, jam):
    # Arrange: jam sudah sesudah waktu berlaku; kontrol 200 pada jam itu; lalu refund (satu-satunya yang berubah)
    jam.nilai = SESUDAH_REFUND
    kode_sebelum, _, _ = server.minta(_jalur(privat["pid_a"]), auth=AKUN_A)
    assert kode_sebelum == 200
    hasil = _refund(privat["oid_a"])
    acuan_tak_ada = server.minta(TIDAK_ADA, auth=AKUN_A)
    acuan_asing = server.minta(_jalur(privat["pid_b"]), auth=AKUN_A)

    # Act
    kode, isi, _ = server.minta(_jalur(privat["pid_a"]), auth=AKUN_A)

    # Assert: sesi ke-1 lampau (mulai < berlaku) tidak dibatalkan, slot dilepas, sesi ke-2 dibatalkan
    assert privat["mulai_a"] < hasil["berlaku"]
    assert _baca_admin(lambda kon: _ke1(kon, privat["oid_a"]))[2] == 0
    assert _baca_admin(lambda kon: _dibatalkan_per_ke(kon, privat["oid_a"]))[1:] == [1] * 7
    assert _baca_admin(lambda kon: _penempatan(kon, privat["oid_a"])) is None
    # 404 identik dengan rute tak dikenal dan dengan pertemuan milik guru lain
    assert kode == 404
    assert _kode_isi((kode, isi)) == _kode_isi(acuan_tak_ada)
    assert _kode_isi((kode, isi)) == _kode_isi(acuan_asing)
    assert NAMA_ANAK_A not in isi


# --- setelah refund: POST ------------------------------------------------------------------------

def test_setelah_refund_post_sesi_lampau_404_identik_tanpa_tulis(server, privat, jam):
    # Arrange: jam sesudah waktu berlaku; kontrol 200 dan handle pada jam itu; refund (satu-satunya yang berubah)
    jam.nilai = SESUDAH_REFUND
    kode_form, isi, _ = server.minta(_jalur(privat["pid_a"]), auth=AKUN_A)
    assert kode_form == 200
    handle = _handle(isi)
    _refund(privat["oid_a"])
    acuan_tak_ada = server.minta(TIDAK_ADA, auth=AKUN_A)
    sebelum = _keadaan(privat)
    assert sebelum["terkini"]["hadir"] == {privat["oid_a"]: "hadir"}

    # Act
    kode, isi_post, _ = minta_mentah(server, _jalur(privat["pid_a"]), AKUN_A,
                                     _isian_kirim(privat["pid_a"], handle))

    # Assert: 404 identik dengan rute tak dikenal dan tidak ada keadaan yang berubah
    assert _kode_isi((kode, isi_post)) == _kode_isi(acuan_tak_ada)
    assert kode == 404
    assert _keadaan(privat) == sebelum
