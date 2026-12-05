"""Refund Paket Belajar melepas penempatan (D1): kursi Mini dan slot Private; honor sesi lampau tetap.

Data sintetis saja (akun, guru, dan anak fiktif). Honor dihitung lewat hitung_semua dengan berkas hadir, catatan, dan
honor sementara (env), sehingga tidak menyentuh DB nyata. Pengganti dan akun dikosongkan: tidak dibahas di sini.
"""
from __future__ import annotations

import pytest

import guru_catatan_dasar as cat_dasar
import guru_honor_dasar as hd
import guru_honor_hitung as hitung
import guru_pertemuan_aturan as aturan_p
import guru_pertemuan_dasar as dasar
import jadwal_dasar as jd
import jadwal_private_baca as bc
import jadwal_private_dasar as dsr
import jadwal_store as js
import jadwal_tunggu_mini as jtm
import pengembalian_kelas as pk
from kelas_kit import AKUN_A, ADMIN, lunas
from pengembalian_kelas_kit import (
    GURU, JAM, OPERASI, REFUND, SESUDAH_REFUND, SESUDAH_UPLOAD, TANGGAL, baris_tabel, db_refund, kon_refund,
    pertemuan, privat_berjalan,
)

PERIODE = "2026-11"
KINI_SEBELUM = "2026-11-20T09:00:00"
JAM_UJI = "2026-11-22T12:00:00"  # jurnal dan catatan: sesudah sesi ke-1 (02.00 UTC), sebelum refund
LOKASI = "https://meet.google.com/abc-defg-hij"
TANGGAL_LANJUT = "2026-11-29"  # sesi masa depan untuk penempatan ulang


@pytest.fixture
def berkas(tmp_path, monkeypatch):
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-pertemuan-uji.db"))
    monkeypatch.setenv(cat_dasar.ENV_DB, str(tmp_path / "guru-catatan-uji.db"))
    monkeypatch.setenv(dsr.ENV_BERKAS_DB, str(tmp_path / "jadwal-private-uji.db"))
    monkeypatch.setenv(hd.ENV_BERKAS_DB, str(tmp_path / "guru-honor-uji.db"))
    monkeypatch.setattr(hitung.auth, "muat_akun", lambda: [])
    monkeypatch.setattr(hitung.guru_pengganti, "peta", lambda: {})


def _refund(kon, oid, *, operasi=OPERASI, sekarang=REFUND):
    return pk.catat_refund_kelas(kon, oid, operasi, ADMIN, "kebijakan", sekarang)


def _kelompok(kon, kuota):
    return js.buat_kelompok(kon, ADMIN, nama="Mini uji", lokasi=LOKASI, guru_id=GURU, kuota=kuota,
                            tanggal=TANGGAL, jam=JAM, sekarang=KINI_SEBELUM)


def _mini(kon, kid, siswa):
    oid = lunas(kon, siswa=siswa, paket="mini", n=siswa).order_id
    js.tempatkan(kon, ADMIN, oid, kelompok_id=kid, sekarang=SESUDAH_UPLOAD)
    return oid


def _sesi_ke1(kon, kolom, id_awal):
    baris = kon.execute("SELECT id, ke, mulai FROM jadwal_pertemuan WHERE %s=? AND ke=1 AND dibatalkan=0" % kolom,
                        (id_awal,)).fetchone()
    return {"id": int(baris[0]), "ke": 1, "mulai": baris[2]}


def _tulis_sesi(kon, id_awal, sesi, anggota):
    """Hadir untuk semua anggota (order, siswa) dan catatan terkirim per anak, dibuat sebelum refund."""
    kunci = aturan_p.kunci_pertemuan(id_awal, sesi["ke"])
    dasar.catat(kunci=kunci, pertemuan_id=sesi["id"], mulai=sesi["mulai"],
                topik=next(iter(aturan_p.daftar_topik_jurnal())), hadir={oid: "hadir" for oid, _ in anggota},
                oleh=GURU, peran="guru", pada=JAM_UJI)
    for _, siswa in anggota:
        cat_dasar.catat(cat_dasar.bentuk_baris(
            pertemuan_ref=kunci, mulai=sesi["mulai"], pertemuan_ke=sesi["ke"], guru_akun=GURU, materi=["Geometri"],
            catatan_anak_ortu={siswa: "Catatan sintetis"}, catatan_kelompok=None, status="terkirim", dibuat=JAM_UJI))


def _honor(kon):
    return hitung.hitung_semua(kon, kon, PERIODE)


def _jumlah(kon, tabel, oid=None):
    if oid is None:
        return kon.execute("SELECT COUNT(*) FROM %s" % tabel).fetchone()[0]
    return kon.execute("SELECT COUNT(*) FROM %s WHERE order_id=?" % tabel, (oid,)).fetchone()[0]


def _penempatan(kon, oid):
    return kon.execute("SELECT kelompok_id, guru_id FROM jadwal_penempatan WHERE order_id=?", (oid,)).fetchone()


def _kursi(kon, kid, kini):
    return next(k for k in jtm.kelompok_berkursi(kon, kini, path=None) if k.kelompok_id == kid)


def test_honor_mini_periode_lampau_identik_sebelum_dan_sesudah_refund(kon_refund, berkas):
    # Arrange: dua anak hadir dan catatan terkirim di sesi ke-1 (sebelum refund)
    kid = _kelompok(kon_refund, kuota=2)
    a = _mini(kon_refund, kid, siswa=1)
    b = _mini(kon_refund, kid, siswa=2)
    _tulis_sesi(kon_refund, kid, _sesi_ke1(kon_refund, "kelompok_id", kid), [(a, 1), (b, 2)])
    sebelum = _honor(kon_refund)

    # Act: anak pertama direfund (penempatannya dilepas)
    _refund(kon_refund, a)

    # Assert: penempatan a hilang, honor periode lampau identik
    assert _penempatan(kon_refund, a) is None
    assert sebelum[GURU]["jumlah_sesi"] == 1 and sebelum[GURU]["total_rupiah"] > 0
    assert _honor(kon_refund) == sebelum


def test_honor_private_periode_lampau_identik_sesudah_refund(kon_refund, berkas):
    # Arrange: order Private hadir dan catatan terkirim di sesi ke-1
    oid = privat_berjalan(kon_refund, n=1)
    _tulis_sesi(kon_refund, oid, _sesi_ke1(kon_refund, "order_id", oid), [(oid, 1)])
    sebelum = _honor(kon_refund)

    # Act
    _refund(kon_refund, oid)

    # Assert: slot dilepas (guru dari snapshot), honor periode lampau identik
    assert _penempatan(kon_refund, oid) is None
    assert sebelum[GURU]["jumlah_sesi"] == 1 and sebelum[GURU]["total_rupiah"] > 0
    assert _honor(kon_refund) == sebelum


def test_refund_melepas_kursi_mini_dan_slot_private(kon_refund, berkas):
    # Arrange: kelompok Mini penuh (dua anak) dan satu slot Private
    kid = _kelompok(kon_refund, kuota=2)
    a = _mini(kon_refund, kid, siswa=1)
    _mini(kon_refund, kid, siswa=2)
    p = privat_berjalan(kon_refund, n=3)
    slot = (GURU, _sesi_ke1(kon_refund, "order_id", p)["mulai"])
    assert _jumlah(kon_refund, "jadwal_penempatan WHERE kelompok_id='%s'" % kid) == 2
    assert slot in bc.terisi_penempatan(kon_refund)

    # Act
    _refund(kon_refund, a)
    _refund(kon_refund, p, operasi="op-uji-slot-0002")

    # Assert: kursi bertambah 1 (dua penempatan jadi satu), slot Private bebas
    assert _jumlah(kon_refund, "jadwal_penempatan WHERE kelompok_id='%s'" % kid) == 1
    assert slot not in bc.terisi_penempatan(kon_refund)


def test_tawaran_daftar_tunggu_muncul_setelah_kursi_dilepas(kon_refund, berkas):
    # Arrange: kelompok kuota 1 penuh, satu anak menunggu di daftar tunggu
    kid = _kelompok(kon_refund, kuota=1)
    a = _mini(kon_refund, kid, siswa=1)
    menunggu = lunas(kon_refund, siswa=2, paket="mini", n=2).order_id
    jtm.masuk(kon_refund, AKUN_A, 2, kid, sekarang=KINI_SEBELUM, path=None)
    sebelum = _kursi(kon_refund, kid, KINI_SEBELUM)
    assert sebelum.sisa == 0

    # Act
    _refund(kon_refund, a)

    # Assert: kursi kosong dan antrean menunggu tampil sebagai penawaran
    sesudah = _kursi(kon_refund, kid, SESUDAH_REFUND)
    assert sesudah.sisa == 1
    assert [e.order_id for e in sesudah.antre] == [menunggu]


def test_anak_yang_sama_bisa_ditempatkan_ulang_dengan_order_baru(kon_refund, berkas):
    # Arrange: anak 1 punya slot Private yang sudah direfund
    oid = privat_berjalan(kon_refund, n=1)
    _refund(kon_refund, oid)

    # Act: order baru untuk anak yang sama ditempatkan di sesi masa depan
    baru = lunas(kon_refund, siswa=1, paket="private", n=7).order_id
    js.tempatkan(kon_refund, ADMIN, baru, guru_id=GURU, tanggal=TANGGAL_LANJUT, jam=JAM, sekarang=SESUDAH_REFUND)

    # Assert
    assert _jumlah(kon_refund, "jadwal_penempatan", baru) == 1
    assert _jumlah(kon_refund, "jadwal_penempatan", oid) == 0


def test_replay_refund_idempoten_tanpa_efek_kedua(kon_refund, berkas):
    kid = _kelompok(kon_refund, kuota=2)
    a = _mini(kon_refund, kid, siswa=1)

    pertama = _refund(kon_refund, a)
    kedua = _refund(kon_refund, a)

    assert pertama["penempatan_dilepas"] == 1
    assert kedua["status"] == "sudah_dicatat" and kedua["penempatan_dilepas"] == 0
    assert _jumlah(kon_refund, "pengembalian_kelas") == 1


def test_refund_gagal_setelah_hapus_penempatan_dikembalikan_utuh(kon_refund, berkas, monkeypatch):
    # Arrange: slot Private dengan pertemuan mendatang; pelepasan dibuat gagal setelah DELETE
    p = privat_berjalan(kon_refund, n=5)
    pertemuan_sebelum = pertemuan(kon_refund, p)

    def hapus_lalu_gagal(kon, oid):
        kon.execute("DELETE FROM jadwal_penempatan WHERE order_id=?", (oid,))
        raise RuntimeError("uji: gagal setelah hapus penempatan")

    monkeypatch.setattr(pk, "lepas_penempatan_order", hapus_lalu_gagal)

    # Act / Assert: galat merambat, dan semua tulis (ledger, pembatalan, DELETE) dibatalkan
    with pytest.raises(RuntimeError):
        _refund(kon_refund, p)
    assert _penempatan(kon_refund, p) is not None
    assert pk.baca_refund_kelas(kon_refund, p) is None
    assert pertemuan(kon_refund, p) == pertemuan_sebelum


def test_snapshot_penempatan_tersimpan_di_ledger(kon_refund, berkas):
    kid = _kelompok(kon_refund, kuota=2)
    a = _mini(kon_refund, kid, siswa=1)
    p = privat_berjalan(kon_refund, n=2)
    seharusnya = {oid: _penempatan(kon_refund, oid) for oid in (a, p)}

    _refund(kon_refund, a, operasi="op-uji-snap-0001")
    _refund(kon_refund, p, operasi="op-uji-snap-0002")

    tersimpan = {oid: tuple(kon_refund.execute(
        "SELECT kelompok_id, guru_id FROM pengembalian_kelas WHERE order_id=?", (oid,)).fetchone())
        for oid in (a, p)}
    assert tersimpan == {oid: tuple(seharusnya[oid]) for oid in (a, p)}
    assert tersimpan[a][0] == kid and tersimpan[p][1] == GURU


def test_tempatkan_order_direfund_ditolak_dengan_pesan_jelas(kon_refund, berkas):
    kid = _kelompok(kon_refund, kuota=2)
    oid = lunas(kon_refund, siswa=1, paket="mini", n=1).order_id
    _refund(kon_refund, oid)

    with pytest.raises(jd.JadwalKonflik, match="paket sudah direfund"):
        js.tempatkan(kon_refund, ADMIN, oid, kelompok_id=kid, sekarang=SESUDAH_REFUND)
    assert _jumlah(kon_refund, "jadwal_penempatan", oid) == 0


def test_order_private_direfund_tidak_aktif_untuk_tawaran(kon_refund, berkas):
    # Tawaran Private (antrean) hanya memuat order yang fakta.aktif; order direfund tidak aktif lagi
    oid = privat_berjalan(kon_refund, n=4)
    assert bc.fakta_order(kon_refund, oid, KINI_SEBELUM).aktif is True

    _refund(kon_refund, oid)

    assert bc.fakta_order(kon_refund, oid, SESUDAH_REFUND).aktif is False
