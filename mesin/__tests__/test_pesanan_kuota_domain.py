"""Domain kuota antrean pesanan: argumen kuota opsional, validasi sebelum tulis, bawaan d.KUOTA_ORDER."""
from __future__ import annotations

import pytest

import pesanan
import pesanan_dasar as d
import pesanan_jendela as jd
import pesanan_kit as kit
import pesanan_transfer_tampil as tt
import pesanan_transfer_ulang as tu
from pesanan_kit import AKUN_A, AKUN_B, SEKARANG, SESUDAH_KEDALUWARSA, buat, operasi, ord_id, siapkan_db

SALAH = (True, False, 0, -1, "5", 1.5)


def test_batas_kuota_none_mengikuti_konstanta_saat_dipanggil(monkeypatch):
    monkeypatch.setattr(d, "KUOTA_ORDER", 7)
    assert d.batas_kuota() == 7 and d.batas_kuota(None) == 7
    assert d.batas_kuota(3) == 3


@pytest.mark.parametrize("salah", SALAH)
def test_batas_kuota_tidak_sah_ditolak_tanpa_angka(salah):
    with pytest.raises(d.PesananDataTidakSah) as galat:
        d.batas_kuota(salah)
    assert str(galat.value) == "kuota pesanan tidak sah"


@pytest.mark.parametrize("salah", SALAH)
def test_buat_order_kuota_tidak_sah_ditolak_sebelum_tulis(tmp_path, salah):
    path = siapkan_db(tmp_path)
    with pesanan.buka(path, tulis_data=True) as kon:
        with pytest.raises(d.PesananDataTidakSah):
            buat(kon, 1, kuota=salah)
        assert kit.hitung(kon, "pesanan_order") == 0 and kit.hitung(kon, "pesanan_jendela") == 0


@pytest.mark.parametrize("salah", SALAH)
def test_buka_jendela_ulang_kuota_tidak_sah_ditolak_sebelum_tulis(tmp_path, salah):
    path = siapkan_db(tmp_path)
    with pesanan.buka(path, tulis_data=True) as kon:
        buat(kon, 1)
        sebelum = kit.hitung(kon, "pesanan_jendela")
        with pytest.raises(d.PesananDataTidakSah):
            jd.buka_jendela_ulang(kon, ord_id(1), AKUN_A, SESUDAH_KEDALUWARSA, operasi(2), kuota=salah)
        assert kit.hitung(kon, "pesanan_jendela") == sebelum


@pytest.mark.parametrize("salah", SALAH)
def test_tampilan_dan_buka_ulang_transfer_kuota_tidak_sah_ditolak(tmp_path, salah):
    path = siapkan_db(tmp_path)
    with pesanan.buka(path, tulis_data=True) as kon:
        buat(kon, 1)
        with pytest.raises(d.PesananDataTidakSah):
            tt.baca(kon, ord_id(1), AKUN_A, SEKARANG, kuota=salah)
        with pytest.raises(d.PesananDataTidakSah):
            tu.buka_ulang(kon, ord_id(1), AKUN_A, SESUDAH_KEDALUWARSA, operasi(2), kuota=salah)
        assert kit.hitung(kon, "pesanan_jendela") == 1


def test_buka_jendela_ulang_memakai_kuota_argumen_bukan_konstanta(tmp_path):
    path = siapkan_db(tmp_path)
    with pesanan.buka(path, tulis_data=True) as kon:
        buat(kon, 1)                                              # order yang dibuka ulang, kedaluwarsa nanti
        buat(kon, 2, akun=AKUN_B, sekarang=SESUDAH_KEDALUWARSA)   # satu order aktif lain
        with pytest.raises(d.PesananKuotaHabis):
            jd.buka_jendela_ulang(kon, ord_id(1), AKUN_A, SESUDAH_KEDALUWARSA, operasi(2), kuota=1)
        baru = jd.buka_jendela_ulang(kon, ord_id(1), AKUN_A, SESUDAH_KEDALUWARSA, operasi(2), kuota=2)
        assert baru["baru"] is True and baru["urutan"] == 2


def test_buat_order_kuota_argumen_menang_atas_konstanta_monkeypatch(tmp_path, monkeypatch):
    path = siapkan_db(tmp_path)
    monkeypatch.setattr(d, "KUOTA_ORDER", 1)
    with pesanan.buka(path, tulis_data=True) as kon:
        buat(kon, 1)
        with pytest.raises(d.PesananKuotaHabis):
            buat(kon, 2, akun=AKUN_B)
        buat(kon, 2, akun=AKUN_B, kuota=2)
        assert kit.hitung(kon, "pesanan_order") == 2
