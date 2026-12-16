"""Tombol "Buka Peta Kemampuan" di halaman orang tua langsung memesan (POST) lalu ke Pembayaran (2 Des 2026).

Halaman perantara "Pesanan Peta Kemampuan" dihapus: GET /murid/pesanan tanpa pesanan dialihkan ke kartu Peta di
halaman orang tua tanpa efek; token form diambil dari HTML halaman orang tua (bukti ikatan akun + sesi + aksi).
Data sintetis di tmp_path; provider pembayaran palsu; HTTP nyata.
"""
from __future__ import annotations

import http.cookies
import re

import pytest

import database
import orang_tua_http
import orang_tua_pintu as pintu
import pesanan_pages
import pin_orang_tua_store as pin_store
import tirai_orang_tua as tirai
from cek_http_kit import keluarga  # noqa: F401
from pesanan_http_kit import KOSONG, jam, keadaan_ledger, kirim, minta_mentah, server, tertutup, teks_tampak  # noqa: F401
from pesanan_murid_kit import M, NAMA_ANAK_A, SANDI, buat_murid, sakelar_hidup  # noqa: F401
from pesanan_transfer_http_kit import BANK, NOMOR_LABEL, POLA_NOMINAL, hitung, transfer  # noqa: F401

ORTU = "/murid/orang-tua"
AKSI_FORM = 'action="/murid/pesanan/pesan"'
TUJUAN_KARTU = "/murid/orang-tua#ortu-pesanan"
POLA_FORM = re.compile(r'<form method="post" action="/murid/pesanan/pesan"[^>]*>(.*?)</form>', re.S)
POLA_TOKEN = re.compile(r'<input type="hidden" name="token" value="([^"]+)">')


@pytest.fixture()
def murid(transfer, sakelar_hidup):
    tirai._reset()
    yield buat_murid(transfer, "murid-pesan-langsung", NAMA_ANAK_A)
    tirai._reset()


def _cookie(server_uji, murid) -> str:
    kode, _isi, tajuk = minta_mentah(server_uji, "/masuk", None, {"nama": murid.akun[0], "sandi": SANDI})
    assert kode == 303
    return http.cookies.SimpleCookie(tajuk["Set-Cookie"])["osn_sesi"].value


def _dengan_sesi(sesi: str) -> dict:
    return {"Cookie": "osn_sesi=" + sesi}


def _halaman_ortu(server_uji, sesi: str) -> str:
    kode, isi, _ = minta_mentah(server_uji, ORTU, None, None, _dengan_sesi(sesi))
    assert kode == 200
    return isi


def _token_dari_form(isi: str) -> str:
    form = POLA_FORM.findall(isi)
    assert len(form) == 1, "harus tepat satu form pesan"
    field = re.findall(r'<input[^>]*name="([^"]+)"', form[0])
    assert field == ["token"], field
    return POLA_TOKEN.search(form[0]).group(1)


def _pesan(server_uji, sesi: str, tok: str):
    return minta_mentah(server_uji, M + "/pesan", None, {"token": tok}, _dengan_sesi(sesi))


def _jumlah_order() -> int:
    return keadaan_ledger()["pesanan_order"]


@pytest.mark.parametrize("mandiri", [False, True])
def test_satu_klik_dari_halaman_orang_tua_membuat_pesanan_lalu_tampil_pembayaran(transfer, murid, monkeypatch, mandiri):
    # Arrange
    if mandiri:
        transfer.server.pembayaran_runtime = None
        monkeypatch.setenv("OSN_TRANSFER_PRODUKSI", "1")
    sesi = _cookie(transfer, murid)
    tok = _token_dari_form(_halaman_ortu(transfer, sesi))

    # Act
    kode, _isi, tajuk = _pesan(transfer, sesi, tok)
    kode_bayar, isi_bayar, _ = minta_mentah(transfer, M, None, None, _dengan_sesi(sesi))

    # Assert
    assert (kode, tajuk.get("Location")) == (303, M)
    assert kode_bayar == 200
    tampak = teks_tampak(isi_bayar)
    assert BANK in tampak and NOMOR_LABEL in tampak and POLA_NOMINAL.search(tampak)
    assert "Pesan Peta Kemampuan" not in tampak
    assert _jumlah_order() == 1
    assert hitung("transfer_tagihan") == 1


def test_titik_masuk_tanpa_pesanan_dialihkan_ke_kartu_peta_tanpa_efek(transfer, murid):
    # Act
    hasil = [minta_mentah(transfer, jalur, murid.akun) for jalur in (M, "/pembayaran?produk=peta")]

    # Assert
    for kode, _isi, tajuk in hasil:
        assert (kode, tajuk.get("Location")) == (303, TUJUAN_KARTU)
    assert keadaan_ledger() == KOSONG


def test_tirai_tertutup_menolak_post_pesan_tanpa_efek(transfer, murid):
    # Arrange: PIN terpasang, tirai dibuka supaya token terambil dari halaman, lalu ditutup lagi
    with database.buka() as kon:
        pin_store.simpan(kon, murid.siswa_id, "4821", 1_800_000_000)
    sesi = _cookie(transfer, murid)
    assert AKSI_FORM not in _halaman_ortu(transfer, sesi)  # tirai tertutup: form PIN, bukan form pesan
    tirai.buka(sesi, murid.id_akun, murid.siswa_id)
    tok = _token_dari_form(_halaman_ortu(transfer, sesi))
    tirai.tutup(sesi, murid.id_akun, murid.siswa_id)

    # Act
    kode, isi, _ = _pesan(transfer, sesi, tok)

    # Assert
    assert kode == 403 and "PIN" in isi
    assert keadaan_ledger() == KOSONG


def test_kirim_ganda_tetap_satu_pesanan_dan_satu_tagihan(transfer, murid):
    # Arrange
    sesi = _cookie(transfer, murid)
    tok = _token_dari_form(_halaman_ortu(transfer, sesi))

    # Act
    pertama = _pesan(transfer, sesi, tok)[0]
    kedua = _pesan(transfer, sesi, tok)[0]

    # Assert
    assert (pertama, kedua) == (303, 303)
    assert _jumlah_order() == 1
    assert hitung("transfer_tagihan") == 1


def test_sudah_ada_pesanan_kartu_memakai_tautan_bukan_form(transfer, murid):
    # Arrange
    assert kirim(transfer, M + "/pesan", murid.akun, aksi="pesan")[0] == 303

    # Act
    isi = minta_mentah(transfer, ORTU, murid.akun)[1]

    # Assert
    assert AKSI_FORM not in isi
    assert 'href="/murid/pesanan"' in isi


def test_jalur_tautan_baca_saja_tidak_pernah_memuat_form_pesan(transfer, murid):
    # Arrange
    ctx = orang_tua_http.konteks_tautan(murid.id_akun, murid.siswa_id)

    # Act: token dipaksa ada pun tetap diabaikan di jalur baca-saja
    with database.buka() as kon:
        isi = orang_tua_http.isi_halaman(kon, ctx, ada_pin=False, baca_saja=True, token_pesan="tok-sintetis").decode()

    # Assert
    assert AKSI_FORM not in isi and "tok-sintetis" not in isi
    # 4e-2 (3 Des 2026): rute berlogin di jalur tautan diganti tautan WA admin atau kalimat, bukan href ke /murid
    assert 'href="/murid/pesanan"' not in isi
    assert pintu.COPY_MINTA_BUKA_AKUN in isi or 'target="_blank"' in isi


def test_prasyarat_belum_terpenuhi_kartu_tautan_dan_pesan_prasyarat_tetap(transfer, sakelar_hidup):
    # Arrange: tanpa kontak WA orang tua
    tanpa_kontak = buat_murid(transfer, "murid-tanpa-kontak", "Anak Murid Gamma", kontak=False)

    # Act
    isi_ortu = minta_mentah(transfer, ORTU, tanpa_kontak.akun)[1]
    kode, isi, _ = minta_mentah(transfer, M, tanpa_kontak.akun)

    # Assert
    assert AKSI_FORM not in isi_ortu and 'href="/murid/pesanan"' in isi_ortu
    assert kode != 303 and pesanan_pages.COPY_BUTUH_KONTAK in teks_tampak(isi)
    assert keadaan_ledger() == KOSONG
