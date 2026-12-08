"""N1a Periksa bukti: Setujui dan Tolak hanya aktif setelah centang dan sandi siap (skrip), tanpa `disabled` di HTML.

Server tetap otoritatif: tombol tidak diberi `disabled` di markup, dan kolom sandi bukti memakai label serta
keterangan 15 menit. Penanda `data-jendela` menandai jendela sandi yang masih sah (kolom sandi tidak dirender).
"""
import re

import admin_verifikasi_browser as browser
import admin_verifikasi_pages as V

TOKEN = ("csrf-sintetis", "tinjauan-sintetis")
JENDELA = "Sandi berlaku sampai 10.27 WIB"
LABEL_SANDI = "Sandi admin (sekali, berlaku 15 menit)"
KETERANGAN_SANDI = "Diisi sekali. Setelah Setujui atau Tolak, sandi berlaku 15 menit untuk bukti berikutnya."


def _tombol(markup):
    return re.findall(r"<button[^>]*>", markup)


def test_form_setujui_memberi_label_dan_keterangan_sandi_15_menit():
    isi = V._form_setujui(TOKEN)
    assert LABEL_SANDI in isi
    assert KETERANGAN_SANDI in isi
    assert "Sandi admin saat ini" not in isi


def test_form_tolak_juga_memakai_label_sandi_15_menit():
    isi = V._form_tolak(TOKEN)
    assert LABEL_SANDI in isi
    assert KETERANGAN_SANDI in isi


def test_tombol_setujui_dan_tolak_tidak_disabled_di_html_server():
    for isi in (V._form_setujui(TOKEN), V._form_tolak(TOKEN)):
        tombol = _tombol(isi)
        assert tombol
        assert all("disabled" not in t for t in tombol)


def test_kolom_sandi_jendela_menandai_data_jendela_dan_tanpa_kolom_password():
    kolom = V.kolom_sandi(JENDELA)
    assert 'data-jendela="1"' in kolom
    isi = V._form_setujui(TOKEN, kolom)
    assert JENDELA in isi
    assert 'name="reauth"' not in isi
    assert 'name="reauth"' not in V._form_tolak(TOKEN, kolom)


def test_kolom_sandi_biasa_tidak_memberi_penanda_jendela():
    assert "data-jendela" not in V.kolom_sandi()


def test_kolom_sandi_habis_memberi_spanduk_lalu_kolom_sandi_15_menit():
    kolom = V.kolom_sandi(habis=True)
    assert 'role="status"' in kolom and "sudah habis" in kolom and "data-jendela" not in kolom
    assert 'name="reauth"' in kolom
    assert "berlaku 15 menit" in V._form_setujui(TOKEN, kolom)
    assert V.kolom_sandi() == V.SANDI
    assert 'name="reauth"' in V.kolom_sandi()


def test_markup_keputusan_memuat_selektor_yang_dipakai_skrip():
    setujui = V._form_setujui(TOKEN)
    tolak = V._form_tolak(TOKEN)
    assert 'data-konfirmasi="' in setujui and 'data-konfirmasi="' in tolak
    assert 'class="admin-cek-nominal"' in setujui and 'class="admin-cek-nominal"' not in tolak
    assert 'name="reauth"' in setujui and 'name="reauth"' in tolak
    assert 'data-jendela="1"' in V._form_setujui(TOKEN, V.kolom_sandi(JENDELA))


def test_skrip_kunci_memakai_selektor_dan_penanda_jendela():
    skrip = browser.SKRIP_KUNCI_SETUJU
    for selektor in ("form[data-konfirmasi]", ".admin-cek-nominal input[type=checkbox]",
                     "input[name=reauth]", "[data-jendela]", "button[type=submit]"):
        assert selektor in skrip
    for terlarang in ('name="reauth"', 'type="password"', "innerHTML", "fetch", "XMLHttpRequest", "eval("):
        assert terlarang not in skrip
