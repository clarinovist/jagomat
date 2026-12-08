"""Teks hari dan jam pertemuan kelompok (`jadwal_pilih.teks_hari_jam`): fungsi murni tanpa DB.

Data sintetis. 1, 3, dan 8 Des 2026 berturut-turut Selasa, Kamis, dan Selasa; 09:00 UTC = 16.00 WIB.
"""
import jadwal_pilih as jp

SELASA_1 = "2026-12-01T09:00:00"
KAMIS_3 = "2026-12-03T09:00:00"
SELASA_8 = "2026-12-08T09:00:00"
SABTU_5 = "2026-12-05T09:00:00"


def test_dua_hari_berbeda_dipisah_ampersand_dan_jam_wib_dengan_titik():
    assert jp.teks_hari_jam([SELASA_1, KAMIS_3]) == "Selasa & Kamis, 16.00"


def test_satu_hari_berulang_hanya_ditulis_sekali():
    assert jp.teks_hari_jam([SELASA_1, SELASA_8]) == "Selasa, 16.00"


def test_satu_pertemuan_menulis_satu_hari():
    assert jp.teks_hari_jam([KAMIS_3]) == "Kamis, 16.00"


def test_hanya_dua_pertemuan_pertama_yang_dipakai():
    assert jp.teks_hari_jam([SELASA_1, KAMIS_3, SABTU_5]) == "Selasa & Kamis, 16.00"


def test_tanpa_pertemuan_hasilnya_kosong():
    assert jp.teks_hari_jam([]) == ""
