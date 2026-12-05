"""Ledger refund Latihan Harian (5 Des 2026): domain, skema append-only, replay, dan guard DB (data sintetis)."""
import sqlite3

import pytest

import database
import harian_langganan_dasar as h
import harian_langganan_putusan as putusan
import harian_langganan_store as store
import harian_refund as hr
import pesanan_dasar as d
import schema_harian_langganan as sk

T0 = "2026-11-23T03:00:00"
T1 = "2026-11-25T03:00:00"
ADMIN = "admin_sintetis"
OPERASI = "rfd_" + "a" * 32
ORDER_ASING = "hor_" + "0" * 32
ALASAN_KONTAK = "hubungi di 081234567890 untuk pengembalian"


@pytest.fixture
def kon(tmp_path):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    with database.buka(jalur) as k:
        yield k


_nomor = [0]


def anak(kon, nama="Anak Uji"):
    siswa = kon.execute("INSERT INTO siswa(nama, tingkat, pemilik) VALUES (?, 'P3', 'guru')", (nama,)).lastrowid
    kon.commit()
    return siswa


def lunas(kon, siswa, waktu=T0):
    """Order bulanan yang sudah disetujui (ada baris harian_akses)."""
    _nomor[0] += 1
    tagihan = store.buat_tagihan(kon, siswa, "bulanan", waktu)
    bukti = store.catat_bukti(kon, siswa, "image/png", 100, "%064x" % _nomor[0], "%032x" % _nomor[0], waktu)
    putusan.setujui(kon, tagihan["order_id"], ADMIN, waktu, bukti_dilihat=bukti["bukti_id"])
    return tagihan["order_id"]


def jumlah(kon, tabel):
    return kon.execute("SELECT COUNT(*) FROM %s" % tabel).fetchone()[0]


def _mentah(kon, order_id, operasi=OPERASI, catatan="permintaan_pembeli", keterangan=None, nominal=None):
    kon.execute(
        "INSERT INTO harian_refund(order_id,operasi_id,catatan_kode,keterangan,nominal,berlaku,dicatat_oleh,dibuat) "
        "VALUES(?,?,?,?,?,?,?,?)", (order_id, operasi, catatan, keterangan, nominal, T1, ADMIN, T1))


def test_tabel_refund_terdaftar_di_skema_dan_daftar_tabel(kon):
    assert "harian_refund" in sk.TABEL
    assert kon.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='harian_refund'").fetchone()


def test_refund_penuh_menulis_baris_dengan_berlaku_waktu_refund(kon):
    # Arrange
    oid = lunas(kon, anak(kon))
    # Act
    hasil = hr.catat_refund_harian(kon, oid, OPERASI, ADMIN, "permintaan_pembeli", T1)
    # Assert
    assert hasil == {"status": h.STATUS_DIREFUND, "baru": True}
    baris = tuple(kon.execute("SELECT order_id,catatan_kode,keterangan,nominal,berlaku,dicatat_oleh FROM harian_refund").fetchone())
    assert baris == (oid, "permintaan_pembeli", None, None, T1, ADMIN)


def test_refund_sebagian_menyimpan_nominal_sebagian(kon):
    oid = lunas(kon, anak(kon))
    nominal = hr.rupiah_order(kon, oid) - 1
    hr.catat_refund_harian(kon, oid, OPERASI, ADMIN, "kebijakan", T1, nominal=nominal)
    assert hr.baca(kon, oid) == {"kode": "kebijakan", "nominal": nominal, "berlaku": T1}


def test_nominal_sama_tagihan_dicatat_sebagai_penuh(kon):
    oid = lunas(kon, anak(kon))
    hr.catat_refund_harian(kon, oid, OPERASI, ADMIN, "kebijakan", T1, nominal=hr.rupiah_order(kon, oid))
    assert hr.baca(kon, oid)["nominal"] is None


@pytest.mark.parametrize("kode", ["nol", "negatif", "lebih", "teks", "pecahan", "bool"])
def test_nominal_tidak_sah_ditolak_tanpa_tulis(kon, kode):
    oid = lunas(kon, anak(kon))
    tagihan = hr.rupiah_order(kon, oid)
    nilai = {"nol": 0, "negatif": -1, "lebih": tagihan + 1, "teks": "1000", "pecahan": 1.5, "bool": True}[kode]
    with pytest.raises(d.PesananDataTidakSah):
        hr.catat_refund_harian(kon, oid, OPERASI, ADMIN, "kebijakan", T1, nominal=nilai)
    assert jumlah(kon, "harian_refund") == 0


def test_order_asing_tidak_ditemukan_tanpa_tulis(kon):
    with pytest.raises(d.PesananTidakDitemukan):
        hr.catat_refund_harian(kon, ORDER_ASING, OPERASI, ADMIN, "kebijakan", T1)
    assert jumlah(kon, "harian_refund") == 0


def test_order_belum_lunas_ditolak_konflik_tanpa_tulis(kon):
    siswa = anak(kon)
    tagihan = store.buat_tagihan(kon, siswa, "bulanan", T0)
    with pytest.raises(d.PesananKonflik):
        hr.catat_refund_harian(kon, tagihan["order_id"], OPERASI, ADMIN, "kebijakan", T1)
    assert jumlah(kon, "harian_refund") == 0


def test_replay_identik_no_op_dan_tidak_menulis_ulang(kon):
    oid = lunas(kon, anak(kon))
    hr.catat_refund_harian(kon, oid, OPERASI, ADMIN, "permintaan_pembeli", T1)
    hasil = hr.catat_refund_harian(kon, oid, OPERASI, ADMIN, "permintaan_pembeli", T1)
    assert hasil == {"status": h.STATUS_DIREFUND, "baru": False}
    assert jumlah(kon, "harian_refund") == 1


@pytest.mark.parametrize("ubah", [
    {"catatan": "kesalahan_sistem"},
    {"nominal": 1},
    {"operasi": "rfd_" + "b" * 32},
])
def test_replay_beda_ditolak_konflik_tanpa_tulis(kon, ubah):
    oid = lunas(kon, anak(kon))
    hr.catat_refund_harian(kon, oid, OPERASI, ADMIN, "permintaan_pembeli", T1)
    argumen = {"operasi": OPERASI, "catatan": "permintaan_pembeli", "nominal": None, **ubah}
    with pytest.raises(d.PesananKonflik):
        hr.catat_refund_harian(kon, oid, argumen["operasi"], ADMIN, argumen["catatan"], T1, nominal=argumen["nominal"])
    assert jumlah(kon, "harian_refund") == 1


def test_lainnya_wajib_keterangan_dan_dinormalkan(kon):
    oid = lunas(kon, anak(kon))
    with pytest.raises(d.PesananDataTidakSah):
        hr.catat_refund_harian(kon, oid, OPERASI, ADMIN, "lainnya", T1)
    hr.catat_refund_harian(kon, oid, OPERASI, ADMIN, "lainnya", T1, keterangan="  Salah   bayar  ")
    assert hr.baca(kon, oid)["kode"] == "lainnya"
    assert kon.execute("SELECT keterangan FROM harian_refund").fetchone()[0] == "Salah bayar"


def test_keterangan_untuk_kode_lain_ditolak(kon):
    oid = lunas(kon, anak(kon))
    with pytest.raises(d.PesananDataTidakSah):
        hr.catat_refund_harian(kon, oid, OPERASI, ADMIN, "kebijakan", T1, keterangan="tidak boleh")
    assert jumlah(kon, "harian_refund") == 0


def test_keterangan_berisi_kontak_ditolak(kon):
    oid = lunas(kon, anak(kon))
    with pytest.raises(d.PesananDataTidakSah):
        hr.catat_refund_harian(kon, oid, OPERASI, ADMIN, "lainnya", T1, keterangan=ALASAN_KONTAK)
    assert jumlah(kon, "harian_refund") == 0


def test_db_tolak_update_dan_delete_ledger_refund(kon):
    oid = lunas(kon, anak(kon))
    hr.catat_refund_harian(kon, oid, OPERASI, ADMIN, "kebijakan", T1)
    with pytest.raises(sqlite3.IntegrityError, match="immutable"):
        kon.execute("UPDATE harian_refund SET catatan_kode='kesalahan_sistem'")
    kon.rollback()
    with pytest.raises(sqlite3.IntegrityError, match="immutable"):
        kon.execute("DELETE FROM harian_refund")
    kon.rollback()
    assert jumlah(kon, "harian_refund") == 1


def test_db_tolak_order_atau_operasi_ganda(kon):
    oid = lunas(kon, anak(kon))
    hr.catat_refund_harian(kon, oid, OPERASI, ADMIN, "kebijakan", T1)
    with pytest.raises(sqlite3.IntegrityError):
        _mentah(kon, oid, operasi="rfd_" + "c" * 32, catatan="kebijakan")
    kon.rollback()
    with pytest.raises(sqlite3.IntegrityError):
        _mentah(kon, lunas(kon, anak(kon, "Anak Dua")), operasi=OPERASI, catatan="kebijakan")
    kon.rollback()


def test_db_tolak_refund_tanpa_akses_lunas(kon):
    tagihan = store.buat_tagihan(kon, anak(kon), "bulanan", T0)
    with pytest.raises(sqlite3.IntegrityError, match="tanpa akses"):
        _mentah(kon, tagihan["order_id"], catatan="kebijakan")
    kon.rollback()


def test_db_tolak_nominal_tidak_kurang_dari_tagihan(kon):
    oid = lunas(kon, anak(kon))
    with pytest.raises(sqlite3.IntegrityError, match="tidak kurang dari tagihan"):
        _mentah(kon, oid, catatan="kebijakan", nominal=hr.rupiah_order(kon, oid))
    kon.rollback()


def test_db_tolak_catatan_kode_asing_dan_keterangan_tidak_konsisten(kon):
    oid = lunas(kon, anak(kon))
    with pytest.raises(sqlite3.IntegrityError):
        _mentah(kon, oid, catatan="asing")
    kon.rollback()
    with pytest.raises(sqlite3.IntegrityError):
        _mentah(kon, oid, catatan="lainnya", keterangan=None)
    kon.rollback()


def test_baca_refund_none_sebelum_dan_dict_sesudah(kon):
    oid = lunas(kon, anak(kon))
    assert hr.baca(kon, oid) is None
    hr.catat_refund_harian(kon, oid, OPERASI, ADMIN, "kebijakan", T1)
    assert hr.baca(kon, oid) == {"kode": "kebijakan", "nominal": None, "berlaku": T1}


def test_refund_tidak_mengubah_akses_dan_verifikasi(kon):
    oid = lunas(kon, anak(kon))
    sebelum = (jumlah(kon, "harian_akses"), jumlah(kon, "harian_verifikasi"), jumlah(kon, "harian_order"))
    hr.catat_refund_harian(kon, oid, OPERASI, ADMIN, "kebijakan", T1)
    assert (jumlah(kon, "harian_akses"), jumlah(kon, "harian_verifikasi"), jumlah(kon, "harian_order")) == sebelum


def test_catatan_di_luar_kode_refund_ditolak_tanpa_tulis(kon):
    oid = lunas(kon, anak(kon))
    with pytest.raises(d.PesananDataTidakSah):
        hr.catat_refund_harian(kon, oid, OPERASI, ADMIN, "asing", T1)
    assert jumlah(kon, "harian_refund") == 0
