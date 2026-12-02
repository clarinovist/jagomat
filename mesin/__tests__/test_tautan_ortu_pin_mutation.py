"""Mutation guard gerbang PIN tirai tautan orang tua (`/ortu/<token>`): tiap guard dimatikan satu per satu di salinan
source terisolasi. Tes terarah harus merah, lalu hijau lagi setelah dipulihkan (data sintetis).
"""
from pathlib import Path

import pytest

from harian_mutasi_kit import uji_mutasi

TES_PIN = "test_tautan_ortu_pin_http.py"
KIT = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py")))
SALIN_TES = KIT + ("conftest.py", TES_PIN)
TIRAI = "tirai_tautan.py"
HTTP = "tautan_ortu_http.py"

KASUS = (
    ("cookie_tidak_dicocokkan_ke_tautan", TIRAI, [
        ("        return hmac.compare_digest(entri[0], _sidik(bearer)) and entri[1] == siswa_id\n", "        return True\n"),
    ], "test_cookie_tautan_a_tidak_membuka_tautan_b_anak_lain"),
    ("token_form_diabaikan", HTTP, [
        ('        if not tirai_tautan.token_form_sah(data.get("token"), bearer, siswa_id):', "        if False:"),
    ], "test_token_form_tidak_sah_menjawab_403_form_tanpa_periksa_pin"),
    ("laju_diabaikan", HTTP, [
        ("        if laju_masuk.sedang_diblokir(*kunci):", "        if False:"),
    ], "test_pin_salah_lima_kali_lalu_percobaan_keenam_429_tanpa_periksa_pin"),
    ("get_mengabaikan_pin", HTTP, [
        ("        if pin_store.ada_pin(kon, siswa_id) and not (penangan is not None and _tirai_terbuka(penangan, jalur, siswa_id)):",
         "        if False:"),
    ], "test_get_anak_ber_pin_tanpa_cookie_hanya_form_pin_tanpa_data"),
)


@pytest.mark.parametrize("nama,berkas,ganti,tes", KASUS, ids=[k[0] for k in KASUS])
def test_guard_tautan_pin_merah_saat_dimatikan(tmp_path, nama, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES_PIN, tes, SALIN_TES)
