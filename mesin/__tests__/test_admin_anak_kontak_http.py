"""Admin menyunting nomor WhatsApp orang tua di tab Orang tua detail anak (POST /admin/siswa/kontak), HTTP nyata.

Data SINTETIS: "Anak C" (dari harness server) dan "Anak Lain" dengan akun murid masing-masing. Nomor uji adalah
nomor fiksi. Tes membuktikan ikatan tinjauan->anak, validasi, sandi/CSRF, non-admin 404 identik, nomor tidak ada di
log/Location/galat, jejak jurnal tanpa nomor, dan halaman murid yang tidak memuat nomor.
"""
from __future__ import annotations

import logging
import re
import sqlite3

import pytest

import admin_anak_kontak_http as kontak
import auth
import database
import guru_kontak_jurnal
import kontak_akun
from test_admin_http_c import SANDI_ADMIN, _hidden, _login, _minta, server  # noqa: F401

ORIGIN = {"Sec-Fetch-Site": "same-origin"}
SANDI_MURID = "sandi-murid-kontak-123"
NOMOR = "081234567890"
NOMOR_NORMAL = "6281234567890"
POLA_FORM = re.compile(r'<form method="post" action="/admin/siswa/kontak"[^>]*>(.*?)</form>', re.S)


@pytest.fixture()
def anak(server, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setenv(guru_kontak_jurnal.ENV_BERKAS_DB, str(tmp_path / "jurnal-kontak-anak.db"))
    with server.buka() as kon:
        server.lain = database.tambah_siswa(kon, "Anak Lain", "P3", pemilik="Ortu-C")
        server.tanpa_akun = database.tambah_siswa(kon, "Anak Tanpa Akun", "P4", pemilik="Ortu-C")
    auth.tambah_akun("anak-c-m", SANDI_MURID, "murid", siswa_id=server.siswa_c)
    auth.tambah_akun("anak-lain-m", SANDI_MURID, "murid", siswa_id=server.lain)
    server.akun_c = auth.cari_akun("anak-c-m")["id_akun"]
    server.akun_lain = auth.cari_akun("anak-lain-m")["id_akun"]
    return server


def _detail(server, cookie, siswa_id, tab="orang_tua"):
    return _minta(server, "/admin?section=siswa&id=%d&tab=%s" % (siswa_id, tab), cookie=cookie)


def _muat_form(server, cookie, siswa_id) -> str:
    """Potongan isi form kontak dari detail anak; pasti ada (akun murid aktif)."""
    _, isi, _ = _detail(server, cookie, siswa_id)
    cocok = POLA_FORM.search(isi)
    assert cocok is not None, "form kontak tidak ada"
    return cocok.group(1)


def _kirim(server, cookie, form, siswa_id, *, wa=NOMOR, ubah=None):
    data = {
        "csrf": _hidden(form, "csrf"), "tinjauan": _hidden(form, "tinjauan"),
        "siswa_id": str(siswa_id), "wa": wa, "reauth": SANDI_ADMIN,
    }
    data.update(ubah or {})
    data = {nama: nilai for nama, nilai in data.items() if nilai is not None}
    return _minta(server, kontak.RUTE, cookie=cookie, data=data,
                  headers={"Origin": server.alamat, **ORIGIN})


def _kontak(server, id_akun):
    with server.buka() as kon:
        return kontak_akun.ambil(kon, id_akun)


def _jumlah_kontak(server) -> int:
    with server.buka() as kon:
        return kon.execute("SELECT COUNT(*) FROM kontak_akun").fetchone()[0]


@pytest.mark.parametrize("mentah", ["bukan-nomor-7788", "", "08", "0812345", "+1 555 0100"])
def test_validasi_nomor_menolak_isian_tidak_sah(mentah):
    with pytest.raises(ValueError):
        kontak._nomor_sah(mentah)


def test_validasi_nomor_menormalkan_format_umum():
    assert kontak._nomor_sah("+62 812-3456-7890") == NOMOR_NORMAL
    assert kontak._nomor_sah("0812 3456 7890") == NOMOR_NORMAL


def test_sunting_nomor_menyimpan_nomor_ternormalisasi(anak):
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)
    form = _muat_form(anak, cookie, anak.siswa_c)

    kode, _, hdr = _kirim(anak, cookie, form, anak.siswa_c)

    assert kode == 303
    assert "pesan=kontak-ubah" in hdr["Location"]
    assert NOMOR not in hdr["Location"] and NOMOR_NORMAL not in hdr["Location"]
    assert _kontak(anak, anak.akun_c)["wa"] == NOMOR_NORMAL
    assert _kontak(anak, anak.akun_lain) is None


@pytest.mark.parametrize("wa", ["bukan-nomor-7788", "+1 555 0100", "", "0812abc", "0812345", "+62812345678901234567"])
def test_nomor_tidak_sah_ditolak_tanpa_efek(anak, wa):
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)
    form = _muat_form(anak, cookie, anak.siswa_c)

    kode, isi, _ = _kirim(anak, cookie, form, anak.siswa_c, wa=wa)

    assert kode == 400
    assert wa == "" or wa not in isi
    assert _jumlah_kontak(anak) == 0


@pytest.mark.parametrize("ubah", [
    {"nama": "Ibu Sintetis"},
    {"wa": None},
])
def test_isian_asing_atau_kurang_ditolak_tanpa_efek(anak, ubah):
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)
    form = _muat_form(anak, cookie, anak.siswa_c)

    kode, _, _ = _kirim(anak, cookie, form, anak.siswa_c, ubah=ubah)

    assert kode == 400
    assert _jumlah_kontak(anak) == 0


def test_sandi_salah_ditolak_tanpa_efek(anak):
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)
    form = _muat_form(anak, cookie, anak.siswa_c)

    kode, _, _ = _kirim(anak, cookie, form, anak.siswa_c, ubah={"reauth": "sandi-salah-sintetis"})

    assert kode == 403
    assert _jumlah_kontak(anak) == 0


def test_csrf_salah_ditolak_tanpa_efek(anak):
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)
    form = _muat_form(anak, cookie, anak.siswa_c)

    kode, _, _ = _kirim(anak, cookie, form, anak.siswa_c, ubah={"csrf": "csrf-palsu-sintetis"})

    assert kode == 403
    assert _jumlah_kontak(anak) == 0


def test_tinjauan_anak_lain_ditolak_tanpa_efek(anak):
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)
    form = _muat_form(anak, cookie, anak.siswa_c)

    kode, _, _ = _kirim(anak, cookie, form, anak.siswa_c, ubah={"siswa_id": str(anak.lain)})

    assert kode == 403
    assert _jumlah_kontak(anak) == 0
    assert _kontak(anak, anak.akun_lain) is None


def test_revisi_akun_berubah_ditolak_409_tanpa_efek(anak):
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)
    form = _muat_form(anak, cookie, anak.siswa_c)
    auth.naikkan_revisi_auth(anak.akun_c)

    kode, _, _ = _kirim(anak, cookie, form, anak.siswa_c)

    assert kode == 409
    assert _jumlah_kontak(anak) == 0


def test_non_admin_mendapat_404_identik(anak):
    acuan = _minta(anak, "/admin/tidak-ada", data={})
    cookie_murid = _login(anak, "anak-c-m", SANDI_MURID)

    kode, isi, _ = _minta(
        anak, kontak.RUTE, cookie=cookie_murid,
        data={"siswa_id": str(anak.siswa_c), "wa": NOMOR, "reauth": SANDI_MURID},
        headers={"Origin": anak.alamat, **ORIGIN},
    )

    assert (kode, isi) == acuan[:2]
    assert _jumlah_kontak(anak) == 0


def test_nomor_tidak_masuk_log_location_dan_header_privat(anak, caplog):
    caplog.set_level(logging.DEBUG)
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)
    form = _muat_form(anak, cookie, anak.siswa_c)

    kode, _, hdr = _kirim(anak, cookie, form, anak.siswa_c)

    assert kode == 303
    assert hdr["Cache-Control"] == "no-store"
    for teks in (NOMOR, NOMOR_NORMAL):
        assert teks not in hdr["Location"]
        assert teks not in caplog.text


def test_galat_simpan_menjadi_503_tanpa_nomor_dan_tanpa_efek(anak, caplog, monkeypatch):
    caplog.set_level(logging.DEBUG)

    def gagal(*_args, **_kwargs):
        raise sqlite3.OperationalError("database terkunci sintetis")

    monkeypatch.setattr(kontak_akun, "simpan", gagal)
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)
    form = _muat_form(anak, cookie, anak.siswa_c)

    kode, isi, hdr = _kirim(anak, cookie, form, anak.siswa_c)

    assert kode == 503
    assert hdr["Cache-Control"] == "no-store"
    assert NOMOR not in isi and NOMOR_NORMAL not in isi and NOMOR not in caplog.text
    assert _jumlah_kontak(anak) == 0


def test_jejak_ubah_tercatat_tanpa_nomor_dan_tampil_di_riwayat(anak):
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)
    form = _muat_form(anak, cookie, anak.siswa_c)
    _kirim(anak, cookie, form, anak.siswa_c)

    jurnal = guru_kontak_jurnal.daftar(id_akun=anak.akun_c)
    assert len(jurnal) == 1 and jurnal[0].aksi == "ubah" and jurnal[0].oleh == auth.cari_akun("Admin-C")["id_akun"]
    assert NOMOR_NORMAL not in repr(jurnal[0])

    _, riwayat, _ = _detail(anak, cookie, anak.siswa_c, tab="riwayat")
    assert "Ubah nomor WA orang tua" in riwayat
    assert NOMOR_NORMAL not in riwayat and NOMOR not in riwayat


def test_jurnal_kontak_tak_terbaca_tidak_memunculkan_galat_riwayat_admin(anak, monkeypatch):
    def gagal(**_kwargs):
        raise guru_kontak_jurnal.GalatJurnal("jurnal sintetis tidak terbaca")

    monkeypatch.setattr(guru_kontak_jurnal, "daftar", gagal)
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)

    kode, riwayat, _ = _detail(anak, cookie, anak.siswa_c, tab="riwayat")

    assert kode == 200
    assert "Riwayat admin belum bisa dibaca" not in riwayat
    assert "Jurnal admin belum bisa dibaca" not in riwayat


def test_detail_setelah_simpan_menampilkan_nomor_lengkap_untuk_admin_tanpa_isian_asli(anak):
    """Keputusan 8 Des (K1): detail admin memuat nomor lengkap ter-normalisasi + Salin; isian asli tidak pernah dipantulkan."""
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)
    form = _muat_form(anak, cookie, anak.siswa_c)
    _kirim(anak, cookie, form, anak.siswa_c)

    kode, isi, _ = _detail(anak, cookie, anak.siswa_c)

    assert kode == 200 and "Kontak orang tua" in isi
    assert "+" + NOMOR_NORMAL in isi and 'data-salin="+%s"' % NOMOR_NORMAL in isi
    assert NOMOR not in isi
    assert POLA_FORM.search(isi) is not None


def test_anak_tanpa_akun_murid_tidak_menampilkan_form(anak):
    cookie = _login(anak, "Admin-C", SANDI_ADMIN)

    kode, isi, _ = _detail(anak, cookie, anak.tanpa_akun)

    assert kode == 200 and POLA_FORM.search(isi) is None


def test_halaman_orang_tua_murid_tidak_memuat_nomor(anak, monkeypatch, tmp_path):
    monkeypatch.setenv("SAKELAR_BERKAS_DB", str(tmp_path / "tidak-ada-sakelar.db"))
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    cookie_admin = _login(anak, "Admin-C", SANDI_ADMIN)
    form = _muat_form(anak, cookie_admin, anak.siswa_c)
    _kirim(anak, cookie_admin, form, anak.siswa_c)

    cookie_murid = _login(anak, "anak-c-m", SANDI_MURID)
    kode, isi, _ = _minta(anak, "/murid/orang-tua", cookie=cookie_murid)

    assert kode == 200
    assert 'id="judul-ortu"' in isi and "Halaman Ayah/Bunda" in isi
    assert NOMOR_NORMAL not in isi and NOMOR not in isi
