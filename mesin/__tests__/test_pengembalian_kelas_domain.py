"""Domain catat refund kelas: satu transaksi, replay, konflik, syarat lunas, nominal, dan atomisitas."""
from __future__ import annotations

import re

import pytest

import pengembalian_kelas as pk
import pesanan
import pesanan_dasar as d
from kelas_kit import ADMIN, lunas, siapkan_db_kelas, sisip_order, sisip_tagihan
from pengembalian_kelas_kit import (
    OPERASI, REFUND, SESUDAH_REFUND, baris_tabel, db_refund, kon_refund, nominal_tagihan,
)


def catat(kon, oid, *, operasi=OPERASI, aktor=ADMIN, kode="kebijakan", keterangan=None, nominal=None,
          sekarang=REFUND):
    return pk.catat_refund_kelas(kon, oid, operasi, aktor, kode, sekarang, keterangan=keterangan, nominal=nominal)


def test_catat_refund_penuh_menulis_ledger_dan_bisa_dibaca(kon_refund):
    oid = lunas(kon_refund).order_id
    tagihan = nominal_tagihan(kon_refund, oid)

    hasil = catat(kon_refund, oid)

    assert hasil == {"order_id": oid, "operasi_id": OPERASI, "status": "dicatat", "berlaku": REFUND,
                     "pertemuan_dibatalkan": 0, "penempatan_dilepas": 0}
    catatan = pk.baca_refund_kelas(kon_refund, oid)
    assert (catatan["catatan_kode"], catatan["keterangan"], catatan["nominal"], catatan["dicatat_oleh"]) == (
        "kebijakan", None, None, ADMIN)
    assert pk.tagihan_refund_kelas(kon_refund, oid) == {
        "tagihan": tagihan, "dikembalikan": tagihan, "penuh": True, "sudah_direfund": True}


def test_catat_refund_sebagian_membaca_nominal_dan_belum_penuh(kon_refund):
    oid = lunas(kon_refund).order_id
    tagihan = nominal_tagihan(kon_refund, oid)
    sebagian = tagihan // 2

    catat(kon_refund, oid, nominal=sebagian)

    assert pk.tagihan_refund_kelas(kon_refund, oid) == {
        "tagihan": tagihan, "dikembalikan": sebagian, "penuh": False, "sudah_direfund": True}


def test_catat_lainnya_menyimpan_keterangan_yang_dirapatkan(kon_refund):
    oid = lunas(kon_refund).order_id

    catat(kon_refund, oid, kode="lainnya", keterangan="  Pindah   kota  ")

    assert pk.baca_refund_kelas(kon_refund, oid)["keterangan"] == "Pindah kota"


def test_replay_identik_tidak_menulis_ulang_dan_mengembalikan_status(kon_refund):
    oid = lunas(kon_refund).order_id
    catat(kon_refund, oid)

    hasil = catat(kon_refund, oid, sekarang=SESUDAH_REFUND)

    assert hasil["status"] == "sudah_dicatat"
    assert hasil["berlaku"] == REFUND
    assert len(baris_tabel(kon_refund, "pengembalian_kelas")) == 1


@pytest.mark.parametrize("ganti", [
    {"kode": "permintaan_pembeli"},
    {"nominal": 50_000},
    {"kode": "lainnya", "keterangan": "alasan lain"},
], ids=["kode", "nominal", "keterangan"])
def test_replay_beda_isi_ditolak_konflik(kon_refund, ganti):
    oid = lunas(kon_refund).order_id
    catat(kon_refund, oid)

    with pytest.raises(d.PesananKonflik, match=re.escape(pk.PESAN_KONFLIK)):
        catat(kon_refund, oid, **ganti)
    assert baris_tabel(kon_refund, "pengembalian_kelas")[0][2] == "kebijakan"


def test_operasi_dipakai_order_lain_ditolak_konflik(kon_refund):
    pertama = lunas(kon_refund, siswa=1).order_id
    kedua = lunas(kon_refund, siswa=2, n=2).order_id
    catat(kon_refund, pertama)

    with pytest.raises(d.PesananKonflik, match=re.escape(pk.PESAN_KONFLIK)):
        catat(kon_refund, kedua)
    assert pk.baca_refund_kelas(kon_refund, kedua) is None


def test_order_belum_lunas_ditolak_tanpa_tulis(kon_refund):
    oid = sisip_order(kon_refund, 3)
    sisip_tagihan(kon_refund, oid)
    kon_refund.commit()

    with pytest.raises(d.PesananKonflik, match=re.escape(pk.PESAN_BELUM_LUNAS)):
        catat(kon_refund, oid)
    assert baris_tabel(kon_refund, "pengembalian_kelas") == []


def test_order_tanpa_tagihan_tidak_ditemukan(kon_refund):
    oid = sisip_order(kon_refund, 4)
    kon_refund.commit()

    with pytest.raises(d.PesananTidakDitemukan):
        catat(kon_refund, oid)


@pytest.mark.parametrize("selisih", [0, 1], ids=["sama-dengan-tagihan", "melebihi-tagihan"])
def test_nominal_sama_atau_melebihi_tagihan_ditolak_tanpa_tulis(kon_refund, selisih):
    oid = lunas(kon_refund).order_id
    tagihan = nominal_tagihan(kon_refund, oid)

    with pytest.raises(d.PesananDataTidakSah):
        catat(kon_refund, oid, nominal=tagihan + selisih)
    assert pk.baca_refund_kelas(kon_refund, oid) is None


@pytest.mark.parametrize("ganti", [
    {"operasi": "pendek"},
    {"operasi": "op dengan spasi"},
    {"kode": "lain"},
    {"kode": "kebijakan", "keterangan": "tidak boleh ada"},
    {"kode": "lainnya"},
    {"kode": "lainnya", "keterangan": "08123456789 hubungi saya"},
    {"nominal": 0},
    {"nominal": True},
    {"nominal": "100"},
    {"aktor": ""},
], ids=["operasi-pendek", "operasi-spasi", "kode-tidak-dikenal", "keterangan-untuk-kode-lain",
        "lainnya-tanpa-keterangan", "lainnya-berisi-hp", "nominal-nol", "nominal-bool", "nominal-teks",
        "aktor-kosong"])
def test_input_tidak_sah_ditolak_tanpa_tulis(kon_refund, ganti):
    oid = lunas(kon_refund).order_id

    with pytest.raises(d.PesananDataTidakSah):
        catat(kon_refund, oid, **ganti)
    assert pk.baca_refund_kelas(kon_refund, oid) is None


def test_tabel_belum_dipasang_ditolak_fail_closed(tmp_path):
    path = siapkan_db_kelas(tmp_path)

    with pesanan.buka(path, tulis_data=True) as kon:
        oid = lunas(kon).order_id
        with pytest.raises(d.PesananError, match=re.escape(pk.PESAN_BELUM_DIPASANG)):
            catat(kon, oid)
        assert pk.baca_refund_kelas(kon, oid) is None
        assert pk.tagihan_refund_kelas(kon, oid)["sudah_direfund"] is False


def test_efek_gagal_membatalkan_catatan_refund(kon_refund, monkeypatch):
    oid = lunas(kon_refund).order_id

    def gagal(*_argumen):
        raise RuntimeError("efek gagal (uji)")

    monkeypatch.setattr(pk, "batalkan_pertemuan_mendatang", gagal)
    with pytest.raises(RuntimeError):
        catat(kon_refund, oid)
    assert baris_tabel(kon_refund, "pengembalian_kelas") == []
    assert pk.baca_refund_kelas(kon_refund, oid) is None


def test_refund_tidak_mengubah_tagihan_verifikasi_dan_akses(kon_refund):
    oid = lunas(kon_refund).order_id
    tabel = ("kelas_tagihan", "kelas_verifikasi", "kelas_akses", "kelas_bukti")
    sebelum = {nama: baris_tabel(kon_refund, nama) for nama in tabel}

    catat(kon_refund, oid)

    assert {nama: baris_tabel(kon_refund, nama) for nama in tabel} == sebelum
