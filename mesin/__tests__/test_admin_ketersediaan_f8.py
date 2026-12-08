"""F8 (papan P9): grid ketersediaan guru hari x jam, dasar tanpa JS, JS K7 berhash CSP, peta tetap.

Data sintetis lewat kit HTTP admin yang sudah dipakai tes lain. Yang diuji: grid merender blok tersimpan,
submit tanpa JS menyimpan blok yang sama (format `sel`), format lama 28 field tetap diterima, input sel rusak
ditolak tanpa efek samping, CSP hash cocok dengan isi skrip, skrip tanpa jaringan/penyimpanan, peta kapasitas
tetap tampil, dan non-admin 404 identik.
"""
from __future__ import annotations

import base64
import hashlib
import re

import pytest

import admin_jadwal_tetap_http as jt
import admin_store
import auth
import form_token
import guru_jadwal_tetap_aturan as aturan
import guru_jadwal_tetap_dasar as tetap
import schema_jadwal
import sessions
from admin_ketersediaan_browser import SKRIP_KETERSEDIAAN
from admin_pesanan_kit import login_admin, minta_admin
from cek_http_kit import AKUN_ADMIN, AKUN_B, minta_mentah
from kelas_http_kit import jam, kidup, kmati, server  # noqa: F401

RUTE = "/admin/jadwal/kapasitas"
RUTE_TETAP = "/admin/jadwal/tetap"
TAK_ADA = "/admin/tidak-ada"
DIBUAT = "2026-11-19T00:00:00"
BLOK = "1@480-600;3@900-1020"  # Senin 08.00-10.00 dan Rabu 15.00-17.00 WIB
SEL_BLOK = ("1-480", "1-510", "1-540", "1-570", "3-900", "3-930", "3-960", "3-990")
POLA_FORM = re.compile(r'<form method="post" action="([^"]+)"[^>]*>(.*?)</form>', re.S)
POLA_HIDDEN = re.compile(r'<input type="hidden" name="(\w+)" value="([^"]*)">')
POLA_SEL = re.compile(r'<input type="checkbox" name="sel" value="([^"]+)"( checked)?')
POLA_SCRIPT = re.compile(r"<script>(.*?)</script>", re.S)


@pytest.fixture()
def siap(kidup, tmp_path, monkeypatch):  # noqa: F811
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    monkeypatch.setenv("JADWAL_PRIVATE_DB", str(tmp_path / "jadwal-private.db"))
    monkeypatch.setenv(tetap.ENV_DB, str(tmp_path / "guru-jadwal-tetap.db"))
    return kidup


@pytest.fixture()
def admin(siap):
    return login_admin(siap)


def test_css_baris_grid_dirapatkan_tanpa_mengecilkan_checkbox():
    """F13: satu baris grid ±38 px (dulu ±78 px); checkbox tetap 24 px agar nyaman disentuh."""
    from admin_style import GAYA_ADMIN
    assert (".admin-kartu .admin-grid-ketersediaan label.admin-grid-sel { min-height: 1.75rem; padding: 0;"
            in GAYA_ADMIN)
    assert ".admin-grid-sel input { width: 1.5rem; height: 1.5rem;" in GAYA_ADMIN
    # 1.5rem = 24 px dan 1.75rem = 28 px pada akar 16 px: baris = 28 + padding sel 8 + garis 2 = 38 px.
    assert (1.5 * 16, 1.75 * 16) == (24, 28)


def _guru() -> str:
    return auth.cari_akun("guru-b")["id_akun"]


def _id_admin() -> str:
    return auth.cari_akun(AKUN_ADMIN[0])["id_akun"]


def _simpan(blok: str = BLOK) -> None:
    tetap.tetapkan_admin(guru_akun=_guru(), blok=blok, admin_akun=_id_admin(), dibuat=DIBUAT)


def _halaman(server, cookie_sesi: str, jalur=None):
    jalur = RUTE + "?guru=" + _guru() if jalur is None else jalur
    kode, isi, tajuk = minta_admin(server, jalur, cookie_sesi)
    assert kode == 200, kode
    return isi, tajuk


def _form_grid(isi: str):
    """(action, hidden, nilai sel tercentang) dari form grid di halaman ketersediaan."""
    for aksi, badan in POLA_FORM.findall(isi):
        tersembunyi = dict(POLA_HIDDEN.findall(badan))
        if tersembunyi.get("bentuk") != "grid":
            continue
        tercentang = [nilai for nilai, centang in POLA_SEL.findall(badan) if centang]
        return aksi, tersembunyi, tercentang
    raise AssertionError("form grid ketersediaan tidak ditemukan")


def _post_grid(server, cookie_sesi: str, aksi: str, tersembunyi: dict, sel):
    data = dict(tersembunyi)
    data["sel"] = [""] + list(sel)
    return minta_admin(server, aksi, cookie_sesi, data)


def _token(cookie_sesi: str, aksi: str) -> str:
    principal = sessions.ambil_principal(cookie_sesi, path=sessions.BERKAS_SESI, path_akun=auth.BERKAS_SANDI)
    assert principal is not None
    return form_token.buat_token(principal, cookie_sesi, domain=jt.DOMAIN_TOKEN, aksi=aksi)


def test_grid_merender_blok_tersimpan_dan_peta_kapasitas_tetap(siap, admin):
    _simpan()

    isi, _tajuk = _halaman(siap, admin)

    _aksi, _tersembunyi, tercentang = _form_grid(isi)
    assert set(tercentang) == set(SEL_BLOK)
    assert "1-600" not in tercentang and "3-1020" not in tercentang
    assert "Jadwal tetap · guru-b" in isi and "4 jam / minggu" in isi
    assert "Peta kapasitas" in isi and "Semua guru pekan ini" in isi and "Isi jadwal" in isi
    assert 'aria-current="true"' in isi


def test_submit_tanpa_js_menyimpan_blok_yang_sama(siap, admin):
    _simpan()
    isi, _tajuk = _halaman(siap, admin)
    aksi, tersembunyi, tercentang = _form_grid(isi)

    kode, _isi, tajuk = _post_grid(siap, admin, aksi, tersembunyi, tercentang)

    assert kode == 303
    assert tajuk["Location"] == RUTE + "?guru=" + _guru()
    assert tetap.aktif(_guru())["blok"] == BLOK


@pytest.mark.parametrize("sel", [
    ["8-480"],              # hari di luar 1-7
    ["0-480"],              # hari nol
    ["1-475"],              # bukan kelipatan 30 menit
    ["1-1440"],             # menit di luar satu hari
    ["x"],                  # bukan format sel
    ["1-480", "1-600"],     # dua blok 30 menit, kurang dari 60 menit
], ids=["hari_8", "hari_0", "bukan_kelipatan", "lewat_tengah_malam", "bukan_format", "blok_terlalu_pendek"])
def test_sel_rusak_ditolak_400_tanpa_efek_samping(siap, admin, sel):
    _simpan()
    isi, _tajuk = _halaman(siap, admin)
    aksi, tersembunyi, _tercentang = _form_grid(isi)

    kode, _isi, _tajuk = _post_grid(siap, admin, aksi, tersembunyi, sel)

    assert kode == 400
    assert tetap.aktif(_guru())["blok"] == BLOK


def test_field_tak_dikenal_pada_grid_ditolak_400_tanpa_tulis(siap, admin):
    _simpan()
    isi, _tajuk = _halaman(siap, admin)
    aksi, tersembunyi, tercentang = _form_grid(isi)
    data = dict(tersembunyi)
    data["sel"] = [""] + tercentang
    data["lain"] = "x"

    kode, _isi, _tajuk = minta_admin(siap, aksi, admin, data)

    assert kode == 400
    assert tetap.aktif(_guru())["blok"] == BLOK


def test_sel_kosong_mengosongkan_jadwal(siap, admin):
    _simpan()
    isi, _tajuk = _halaman(siap, admin)
    aksi, tersembunyi, _tercentang = _form_grid(isi)

    kode, _isi, _tajuk = _post_grid(siap, admin, aksi, tersembunyi, [])

    assert kode == 303
    assert tetap.aktif(_guru())["blok"] == ""


def test_format_lama_28_field_tetap_diterima(siap, admin):
    data = {"token": _token(admin, "tetapkan:" + _guru()), "aksi": "tetapkan"}
    data.update({nama: "" for nama in aturan.KUNCI_FORM})
    data["h2a_m"], data["h2a_s"] = "600", "720"

    kode, _isi, _tajuk = minta_admin(siap, RUTE_TETAP + "/" + _guru(), admin, data)

    assert kode == 303
    assert tetap.aktif(_guru())["blok"] == "2@600-720"


def test_csp_hash_cocok_dengan_isi_skrip_dan_tanpa_jaringan(siap, admin):
    _simpan()
    isi, tajuk = _halaman(siap, admin)

    skrip = POLA_SCRIPT.findall(isi)
    assert len(skrip) == 1 and SKRIP_KETERSEDIAAN in skrip[0]
    digest = base64.b64encode(hashlib.sha256(skrip[0].encode()).digest()).decode()
    assert "'sha256-" + digest + "'" in tajuk["Content-Security-Policy"]
    for terlarang in ("fetch", "XMLHttpRequest", "localStorage", "sessionStorage", "WebSocket"):
        assert terlarang not in skrip[0], terlarang


def test_query_guru_tidak_sah_404(siap, admin):
    for jalur in (RUTE + "?guru=abc", RUTE + "?guru=akun_" + "f" * 32):
        assert minta_admin(siap, jalur, admin)[0] == 404


def test_non_admin_404_identik(siap):
    acuan = minta_mentah(siap, TAK_ADA, None)[:2]
    for akun in (None, AKUN_B):
        assert minta_mentah(siap, RUTE + "?guru=" + _guru(), akun)[:2] == acuan
