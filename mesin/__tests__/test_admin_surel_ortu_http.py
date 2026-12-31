"""`GET /admin/email` lewat HTTP nyata: admin saja, baca-saja, tanpa PII, dan butirnya di Hari ini.

Data sintetis; tanpa jaringan keluar. Conftest menghapus RESEND_API_KEY dan memakai DB email sementara; GET admin tidak
memicu pengiriman (hanya `serve.py` yang menjalankan putaran email).
"""
from __future__ import annotations

import pytest

import admin_sinyal_cache
import akun_ortu_store as ortu
import auth
import database
import laju_masuk
import sessions
import surel_ortu_dasar as dasar
from admin_pesanan_kit import login_admin, minta_admin
from akun_ortu_kit import daftarkan, siapkan_lembaga
from cek_http_kit import AKUN_ADMIN, SANDI_ADMIN, minta_mentah
from http_test_kit import SANDI_GURU, SANDI_MURID, ServerUji
from test_admin_surel_ortu import (
    AKUN_UNIK, SUREL_UNIK, TOKEN_BERHENTI, TOKEN_KONFIRMASI, TOKEN_SANDI, WA_UNIK, _alamat, _kiriman,
)

RUTE = "/admin/email"
TAK_ADA = "/admin/tidak-ada"


@pytest.fixture()
def uji(tmp_path, monkeypatch):
    monkeypatch.setattr(laju_masuk, "_RIWAYAT", {})
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "surel-ortu.db"))
    s = ServerUji(tmp_path, monkeypatch)
    s.db_surel = tmp_path / "surel-ortu.db"
    auth.tambah_akun(AKUN_ADMIN[0], SANDI_ADMIN, "admin")
    admin_sinyal_cache.kosongkan()
    try:
        yield s
    finally:
        s.berhenti()
        admin_sinyal_cache.kosongkan()


@pytest.fixture()
def admin(uji):
    return login_admin(uji)


def _isi_data(uji):
    """Satu akun unik yang belum konfirmasi dan punya kiriman gagal; kembalikan id anaknya."""
    _alamat(AKUN_UNIK, surel=SUREL_UNIK, token_konfirmasi=TOKEN_KONFIRMASI, token_berhenti=TOKEN_BERHENTI)
    _kiriman(id_akun=AKUN_UNIK, selesai="2020-01-01T00:00:00")
    _kiriman("sandi", dasar.KIRIM_GAGAL, selesai="2099-01-01T00:00:00", id_akun=AKUN_UNIK,
             data='{"token":"%s"}' % TOKEN_SANDI)
    with database.buka() as kon:
        ortu.daftarkan_login(kon, AKUN_UNIK, WA_UNIK, 1800000000)
        siswa = database.tambah_siswa(kon, "Anak Pantauan", "P3", pemilik="guru")
        ortu.sambungkan(kon, AKUN_UNIK, siswa, "admin-sintetis", "uji sintetis", 1800000000)
    return siswa


def test_admin_melihat_halaman_tanpa_pii_dan_tanpa_cache(uji, admin, monkeypatch):
    monkeypatch.setenv("RESEND_API_KEY", "re_kunci_tes_sintetis")
    siswa = _isi_data(uji)

    kode, isi, tajuk = minta_admin(uji, RUTE, admin)

    assert kode == 200
    assert "no-store" in tajuk["Cache-Control"]
    assert '<h1 id="judul-admin">Email orang tua</h1>' in isi
    assert 'href="/admin/sakelar" aria-current="page"' in isi  # disorot di menu induk
    assert "5432" in isi
    assert 'href="/admin?section=siswa&amp;id=%d&amp;tab=orang_tua"' % siswa in isi
    for nilai in (SUREL_UNIK, "kotak-unik", TOKEN_KONFIRMASI, TOKEN_BERHENTI, TOKEN_SANDI, AKUN_UNIK,
                  WA_UNIK, WA_UNIK[2:]):
        assert nilai not in isi, nilai
    assert "re_kunci_tes_sintetis" not in isi


def test_tautan_detail_anak_hidup(uji, admin):
    siswa = _isi_data(uji)

    kode, _isi, _tajuk = minta_admin(uji, "/admin?section=siswa&id=%d&tab=orang_tua" % siswa, admin)

    assert kode == 200


def test_query_dan_post_404(uji, admin):
    assert minta_admin(uji, RUTE + "?x=1", admin)[0] == 404
    assert minta_admin(uji, RUTE, admin, {"x": "1"})[0] == 404


def _kuki_ortu() -> str:
    hasil = daftarkan(siapkan_lembaga())
    return sessions.buat_dari_principal(hasil.principal)


@pytest.mark.parametrize("peran", ["anonim", "guru", "murid", "orang_tua"])
def test_bukan_admin_404_identik_rute_tak_dikenal(uji, peran):
    _isi_data(uji)
    masuk = {"anonim": None, "guru": ("guru", SANDI_GURU), "murid": ("feby", SANDI_MURID), "orang_tua": None}
    header = {"Cookie": "osn_sesi=" + _kuki_ortu()} if peran == "orang_tua" else None

    kode, isi, _ = minta_mentah(uji, RUTE, masuk[peran], None, header)
    kode_asing, isi_asing, _ = minta_mentah(uji, TAK_ADA, masuk[peran], None, header)

    assert (kode, isi) == (404, isi_asing)
    assert kode_asing == 404
    assert "Email orang tua" not in isi


def test_get_tidak_mengubah_byte_db(uji, admin):
    _isi_data(uji)
    sebelum = (uji.db_surel.read_bytes(), uji.db.read_bytes())

    assert minta_admin(uji, RUTE, admin)[0] == 200
    assert minta_admin(uji, "/admin", admin)[0] == 200

    assert (uji.db_surel.read_bytes(), uji.db.read_bytes()) == sebelum


def test_get_tanpa_db_email_tidak_membuatnya(uji, admin):
    kode, isi, _ = minta_admin(uji, RUTE, admin)

    assert kode == 200 and "Tidak ada email gagal" in isi
    assert minta_admin(uji, "/admin", admin)[0] == 200
    assert not uji.db_surel.exists()


def test_db_email_rusak_halaman_dan_hari_ini_tetap_200(uji, admin):
    uji.db_surel.write_bytes(b"sampah " * 100)

    kode, isi, _ = minta_admin(uji, RUTE, admin)

    assert kode == 200 and "Angka email belum terbaca" in isi
    assert minta_admin(uji, "/admin", admin)[0] == 200


def test_hari_ini_menampilkan_butir_di_grup_sistem(uji, admin):
    _isi_data(uji)  # alamat tersimpan, kunci Resend kosong (dihapus conftest)

    kode, isi, _ = minta_admin(uji, "/admin", admin)

    assert kode == 200
    sistem = isi.split('<section class="admin-kartu admin-prioritas" aria-label="Sistem">', 1)[1]
    sistem = sistem.split("</section>", 1)[0]
    assert "Email orang tua tidak terkirim" in sistem and 'href="%s"' % RUTE in sistem


def test_pengaturan_layanan_menautkan_halaman_email(uji, admin):
    kode, isi, _ = minta_admin(uji, "/admin/sakelar", admin)

    assert kode == 200 and 'href="%s"' % RUTE in isi
