"""/daftar akun orang tua (F2) lewat HTTP nyata: sakelar, form, validasi tanpa tulis, sesi, nomor terdaftar.

Data sintetis di tmp_path. Sakelar pendaftaran anak dinyalakan lewat env, sakelar akun orang tua lewat
`pengaturan_les`.
"""
import logging
import re
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

import admin_registration as reg
import admin_store
import akun_ortu_gate
import akun_ortu_layanan as layanan
import auth
import database
import laju_masuk
import pengaturan_les
import registration_ortu_http
import sessions
from akun_ortu_kit import KOORDINATOR, siapkan_lembaga
from harian_mutasi_kit import uji_mutasi
from http_test_kit import ServerUji

WA = "0812-0000-0011"
WA_NORMAL = "6281200000011"
WA_LAIN = "0812-0000-0012"
SANDI = "sandi-ortu-sintetis"
EMAIL = "raka.ortu@contoh.test"
NAMA_ANAK = "Raka Sintetis"
TUJUAN = "/orang-tua/pin"


@pytest.fixture
def server(tmp_path, monkeypatch):
    s = ServerUji(tmp_path, monkeypatch)
    monkeypatch.setenv("SAKELAR_BERKAS_DB", str(tmp_path / "tidak-ada-sakelar.db"))
    for nama in ("DAFTAR_AKUN_ANAK", "OSN_LEMBAGA_ANTREAN", "FUNNEL_AKTIF"):
        monkeypatch.delenv(nama, raising=False)
    monkeypatch.setattr(laju_masuk, "_RIWAYAT", {})
    s.lembaga_id = siapkan_lembaga()
    yield s
    s.berhenti()


def _setel_sakelar_ortu(server, hidup):
    with server.buka() as kon:
        pengaturan_les.simpan(kon, {akun_ortu_gate.KUNCI: "1" if hidup else "0"}, "admin-sintetis",
                              "2026-12-24T00:00:00")


def _setel_daftar_anak(server, monkeypatch):
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    monkeypatch.setenv("OSN_LEMBAGA_ANTREAN", str(server.lembaga_id))


@pytest.fixture
def mode_ortu(server, monkeypatch):
    _setel_daftar_anak(server, monkeypatch)
    _setel_sakelar_ortu(server, True)
    return server


class _TanpaIkut(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _post(server, data, jalur="/daftar", headers=None):
    req = urllib.request.Request(
        server.alamat + jalur, data=urllib.parse.urlencode(data).encode(), method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded", **(headers or {})})
    try:
        with urllib.request.build_opener(_TanpaIkut).open(req, timeout=10) as r:
            return r.status, r.read().decode("utf-8"), dict(r.headers)
    except urllib.error.HTTPError as galat:
        return galat.code, galat.read().decode("utf-8", "replace"), dict(galat.headers)


def _form(server, **tambahan):
    kode, isi, _ = server.minta("/daftar")
    assert kode == 200
    token = re.search(r'name="token_form" value="([^"]+)"', isi).group(1)
    data = dict(wa=WA, email=EMAIL, sandi=SANDI, nama_lengkap=NAMA_ANAK, kelas_sekolah="4", setuju="1",
                token_form=token)
    return {**data, **tambahan}


def _hitung(server):
    with server.buka() as kon:
        return {t: kon.execute("SELECT COUNT(*) FROM " + t).fetchone()[0]
                for t in ("siswa", "ortu_login", "wali_anak", "kontak_akun", "persetujuan_daftar_anak")}


def _akun_ortu():
    return [a for a in auth.muat_akun() if a.get("peran") == "orang_tua"]


def _jejak(server):
    return _hitung(server), auth.BERKAS_SANDI.read_bytes()


def _tanpa_efek(server, sebelum):
    assert _jejak(server) == sebelum
    assert set(sebelum[0].values()) == {0} and _akun_ortu() == []


def _pesan(isi):
    cocok = re.search(r'id="pesan-daftar"[^>]*>(.*?)</div>', isi, re.S)
    return cocok.group(1) if cocok else ""


def _tanpa_value(isi):
    return re.sub(r'value="[^"]*"', 'value=""', isi)


def _token_kuki(header):
    return header["Set-Cookie"].split(";")[0].split("=", 1)[1]


# --- sakelar mati = alur lama -----------------------------------------------

def test_sakelar_ortu_mati_tetap_form_dan_alur_akun_anak(server, monkeypatch):
    _setel_daftar_anak(server, monkeypatch)
    _setel_sakelar_ortu(server, False)
    kode, isi, _ = server.minta("/daftar")
    assert kode == 200 and "Nama login anak" in isi and "Akun Ayah/Bunda" not in isi
    token = re.search(r'name="token_form" value="([^"]+)"', isi).group(1)
    kode, _, header = _post(server, dict(
        nama="raka-login", sandi=SANDI, nama_lengkap=NAMA_ANAK, kelas_sekolah="4", wa=WA, setuju="1",
        token_form=token))
    assert kode == 303 and header["Location"] == "/murid/akun-siap"
    assert _akun_ortu() == [] and _hitung(server)["ortu_login"] == 0


def test_sakelar_ortu_hidup_tanpa_daftar_anak_tetap_alur_lama(server):
    _setel_sakelar_ortu(server, True)
    kode, isi, _ = server.minta("/daftar")
    assert kode == 200 and 'name="nama_anak"' in isi and "Akun Ayah/Bunda" not in isi


def test_sakelar_ortu_hidup_antrean_belum_siap_tetap_ditolak_jujur(server, monkeypatch):
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    _setel_sakelar_ortu(server, True)
    sebelum = _jejak(server)
    kode, isi, _ = server.minta("/daftar")
    assert kode == 503 and "<form" not in isi
    kode, _, header = _post(server, dict(wa=WA, sandi=SANDI, token_form="x" * 64))
    assert kode == 503 and "Set-Cookie" not in header
    _tanpa_efek(server, sebelum)


# --- form --------------------------------------------------------------------

def test_form_ortu_berisi_field_dan_urutan_sesuai_mockup(mode_ortu):
    kode, isi, _ = mode_ortu.minta("/daftar")
    assert kode == 200
    for nama in ("wa", "email", "sandi", "nama_lengkap", "kelas_sekolah", "setuju", "token_form"):
        assert 'name="%s"' % nama in isi, nama
    for nama in ("nama", "pin", "pin_ulang", "nama_anak", "jalur"):
        assert 'name="%s"' % nama not in isi, nama
    urutan = [isi.index(t) for t in (
        "Halo, Ayah/Bunda!", "Buat akun, lalu anak cek gratis", "Akun Ayah/Bunda", "Nomor WhatsApp", "Buat sandi",
        "Data anak", "Nama lengkap anak", "Kelas berapa sekarang?", 'name="setuju"', "Daftar dan lanjut",
        "Kakak dan adik ditambahkan nanti dari beranda.")]
    assert urutan == sorted(urutan)
    assert isi.count('name="kelas_sekolah"') == 6
    assert 'href="/masuk"' in isi and "Belum bisa didaftarkan" not in isi


def test_jalur_cek_diteruskan_dan_diterima(mode_ortu, monkeypatch):
    monkeypatch.setenv("FUNNEL_AKTIF", "1")
    kode, isi, _ = mode_ortu.minta("/daftar?jalur=cek")
    assert kode == 200 and '<input type="hidden" name="jalur" value="cek">' in isi
    kode, _, header = _post(mode_ortu, _form(mode_ortu, jalur="cek"))
    assert kode == 303 and header["Location"] == TUJUAN


# --- sukses ------------------------------------------------------------------

def test_sukses_membuat_dua_akun_sambungan_dan_sesi_orang_tua(mode_ortu):
    kode, _, header = _post(mode_ortu, _form(mode_ortu))
    assert kode == 303 and header["Location"] == TUJUAN and "osn_sesi=" in header["Set-Cookie"]
    principal = sessions.ambil_principal(_token_kuki(header))
    assert principal.peran == "orang_tua"
    assert [a["id_akun"] for a in _akun_ortu()] == [principal.id_akun]
    with mode_ortu.buka() as kon:
        siswa = kon.execute("SELECT id, nama, pemilik FROM siswa").fetchall()
        assert [(s["nama"], s["pemilik"]) for s in siswa] == [(NAMA_ANAK, KOORDINATOR)]
        assert [tuple(b) for b in kon.execute("SELECT id_akun, wa FROM ortu_login")] == [
            (principal.id_akun, WA_NORMAL)]
        assert [tuple(b) for b in kon.execute("SELECT id_akun, siswa_id FROM wali_anak")] == [
            (principal.id_akun, siswa[0]["id"])]
    murid = [a for a in auth.muat_akun() if a.get("peran") == "murid" and a.get("siswa_id") == siswa[0]["id"]]
    assert len(murid) == 1


def test_sukses_tidak_membocorkan_sandi_atau_nomor(mode_ortu, caplog):
    caplog.set_level(logging.DEBUG)
    kode, isi, header = _post(mode_ortu, _form(mode_ortu))
    assert kode == 303
    jejak = auth.BERKAS_SANDI.read_text() + header["Location"] + header["Set-Cookie"] + isi + caplog.text
    for rahasia in (SANDI, WA, WA_NORMAL):
        assert rahasia not in jejak


def test_kirim_ulang_token_sama_tidak_menggandakan(mode_ortu):
    data = _form(mode_ortu)
    assert _post(mode_ortu, data)[0] == 303
    sebelum = _jejak(mode_ortu)
    kode, _, header = _post(mode_ortu, data)
    assert kode == 303 and header["Location"] == TUJUAN
    assert _jejak(mode_ortu) == sebelum
    hitung = sebelum[0]
    assert (hitung["siswa"], hitung["ortu_login"], hitung["wali_anak"]) == (1, 1, 1) and len(_akun_ortu()) == 1


# --- validasi tanpa tulis ------------------------------------------------------

@pytest.mark.parametrize("ubah,potongan", [
    (dict(wa=""), "nomor WhatsApp"),
    (dict(wa="12345"), "nomor WhatsApp"),
    (dict(sandi="pendek"), "minimal 8 karakter"),
    (dict(sandi=""), "minimal 8 karakter"),
    (dict(sandi="x" * 4097), "maksimal 4096"),
    (dict(nama_lengkap=""), "Nama lengkap anak wajib diisi"),
    (dict(nama_lengkap="   "), "Nama lengkap anak wajib diisi"),
    (dict(nama_lengkap="A" * 81), "maksimal 80 karakter"),
    (dict(nama_lengkap="Raka\x07Uji"), "Nama lengkap anak tidak sah"),
    (dict(kelas_sekolah=""), "Pilih kelas anak"),
    (dict(kelas_sekolah="7"), "belum dapat digunakan"),
    (dict(setuju="0"), "persetujuan"),
    (dict(setuju=""), "persetujuan"),
])
def test_validasi_ditolak_tanpa_efek(mode_ortu, ubah, potongan):
    data = _form(mode_ortu, **ubah)
    sebelum = _jejak(mode_ortu)
    kode, isi, header = _post(mode_ortu, data)
    assert kode in (200, 400) and "Set-Cookie" not in header
    assert potongan in _pesan(isi)
    if len(data["sandi"]) >= 6:
        assert data["sandi"] not in isi
    _tanpa_efek(mode_ortu, sebelum)


def test_tanpa_centang_setuju_ditolak_tanpa_efek(mode_ortu):
    data = {k: v for k, v in _form(mode_ortu).items() if k != "setuju"}
    sebelum = _jejak(mode_ortu)
    kode, isi, header = _post(mode_ortu, data)
    assert kode == 200 and "persetujuan" in _pesan(isi) and "Set-Cookie" not in header
    _tanpa_efek(mode_ortu, sebelum)


@pytest.mark.parametrize("tambahan", [
    dict(admin="1"), dict(nama="raka-login"), dict(pin="4826"), dict(jalur="lain"), dict(nama_anak="Raka"),
])
def test_field_asing_ditolak_400_tanpa_efek(mode_ortu, tambahan):
    data = _form(mode_ortu, **tambahan)
    sebelum = _jejak(mode_ortu)
    kode, _, header = _post(mode_ortu, data)
    assert kode == 400 and "Set-Cookie" not in header
    _tanpa_efek(mode_ortu, sebelum)


@pytest.mark.parametrize("hilang", ["wa", "sandi"])
def test_field_pokok_hilang_ditolak_400(mode_ortu, hilang):
    data = {k: v for k, v in _form(mode_ortu).items() if k != hilang}
    sebelum = _jejak(mode_ortu)
    assert _post(mode_ortu, data)[0] == 400
    _tanpa_efek(mode_ortu, sebelum)


def test_nilai_isian_di_escape_dan_sandi_tidak_dikembalikan(mode_ortu):
    data = _form(mode_ortu, wa='"><b>x</b>', nama_lengkap='"><i>y</i>')
    _, isi, _ = _post(mode_ortu, data)
    assert '"><b>x</b>' not in isi and "&quot;&gt;&lt;b&gt;x&lt;/b&gt;" in isi
    assert '"><i>y</i>' not in isi and SANDI not in isi
    assert "&lt;b&gt;" not in _pesan(isi)


def test_galat_isian_menyimpan_nomor_hanya_di_atribut_value(mode_ortu):
    _, isi, _ = _post(mode_ortu, _form(mode_ortu, setuju="0"))
    assert 'value="%s"' % WA in isi
    for rahasia in (SANDI, WA, WA_NORMAL):
        assert rahasia not in _tanpa_value(isi)


def test_token_form_tidak_sah_403_tanpa_efek(mode_ortu):
    data = _form(mode_ortu, token_form="x" * 64)
    sebelum = _jejak(mode_ortu)
    kode, isi, header = _post(mode_ortu, data)
    assert kode == 403 and "sudah tidak berlaku" in _pesan(isi) and "Set-Cookie" not in header
    _tanpa_efek(mode_ortu, sebelum)


def test_permintaan_lintas_situs_ditolak_tanpa_efek(mode_ortu):
    data = _form(mode_ortu)
    sebelum = _jejak(mode_ortu)
    kode, _, header = _post(mode_ortu, data, headers={"Sec-Fetch-Site": "cross-site"})
    assert kode == 403 and "Set-Cookie" not in header
    _tanpa_efek(mode_ortu, sebelum)


def test_pendaftaran_ditutup_admin_403_tanpa_efek(mode_ortu, monkeypatch):
    data = _form(mode_ortu)
    sebelum = _jejak(mode_ortu)
    monkeypatch.setattr(reg, "status", lambda _p: reg.StatusPendaftaran(True, False, "", 1))
    kode, isi, header = _post(mode_ortu, data)
    assert kode == 403 and "ditutup" in isi and "<form" not in isi and "Set-Cookie" not in header
    _tanpa_efek(mode_ortu, sebelum)


# --- galat layanan -------------------------------------------------------------

def _lempar(galat):
    def _palsu(*_a, **_k):
        raise galat
    return _palsu


@pytest.mark.parametrize("galat", [
    reg.RegistrasiBelumSelesai("rahasia-internal"),
    admin_store.StoreBelumSiap("rahasia-internal"),
    OSError("rahasia-internal"),
    auth.AkunTakTerbaca("rahasia-internal"),
    sqlite3.OperationalError("rahasia-internal"),
])
def test_galat_sementara_503_token_sama_lalu_bisa_dilanjutkan(mode_ortu, monkeypatch, galat):
    data = _form(mode_ortu)
    with monkeypatch.context() as sementara:
        sementara.setattr(layanan, "daftar", _lempar(galat))
        kode, isi, header = _post(mode_ortu, data)
    assert kode == 503 and "Set-Cookie" not in header and "rahasia-internal" not in isi
    assert "Pendaftaran belum selesai" in _pesan(isi)
    assert 'name="token_form" value="%s"' % data["token_form"] in isi
    assert _post(mode_ortu, data)[0] == 303


def test_gagal_menulis_anak_membatalkan_akun_dan_bisa_diulang(mode_ortu, monkeypatch):
    data = _form(mode_ortu)
    with monkeypatch.context() as sementara:
        sementara.setattr(reg, "daftar_dengan_profil", _lempar(OSError("disk penuh sintetis")))
        assert _post(mode_ortu, data)[0] == 503
    assert _akun_ortu() == [] and _hitung(mode_ortu)["ortu_login"] == 0
    assert _post(mode_ortu, data)[0] == 303


@pytest.mark.parametrize("galat,kode_harap,potongan", [
    (reg.AntreanBelumSiap("rahasia-internal"), 503, "belum dibuka"),
    (PermissionError("rahasia-internal"), 403, "sudah tidak berlaku"),
    (ValueError("rahasia-internal"), 400, "belum dapat digunakan"),
])
def test_galat_lain_tidak_menampilkan_pesan_internal(mode_ortu, monkeypatch, galat, kode_harap, potongan):
    data = _form(mode_ortu)
    monkeypatch.setattr(layanan, "daftar", _lempar(galat))
    kode, isi, header = _post(mode_ortu, data)
    assert kode == kode_harap and potongan in isi and "rahasia-internal" not in isi
    assert "Set-Cookie" not in header


def test_sesi_tidak_terbit_409_tanpa_kuki(mode_ortu, monkeypatch):
    data = _form(mode_ortu)
    monkeypatch.setattr(sessions, "buat_dari_principal", lambda *_a, **_k: None)
    kode, isi, header = _post(mode_ortu, data)
    assert kode == 409 and "Silakan masuk lagi" in isi and "Set-Cookie" not in header


# --- nomor sudah terdaftar -----------------------------------------------------

def test_nomor_terdaftar_tanpa_efek_dengan_tautan_masuk(mode_ortu, caplog):
    assert _post(mode_ortu, _form(mode_ortu))[0] == 303
    sebelum = _jejak(mode_ortu)
    caplog.set_level(logging.DEBUG)
    kode, isi, header = _post(mode_ortu, _form(mode_ortu, wa="+62 812-0000-0011", nama_lengkap="Anak Lain"))
    assert kode == 200 and "Set-Cookie" not in header and _jejak(mode_ortu) == sebelum
    kotak = _pesan(isi)
    assert "Belum bisa didaftarkan" in kotak
    assert "Kalau sudah punya akun, masuk dengan nomor ini. Kalau lupa sandi, hubungi tim." in kotak
    assert 'href="/masuk"' in kotak and 'href="/lupa-sandi"' in kotak
    for rahasia in (SANDI, "812-0000-0011", WA_NORMAL):
        assert rahasia not in _tanpa_value(isi) and rahasia not in caplog.text
    assert not any("812" in nama for nama, _ip in laju_masuk._RIWAYAT)


def test_nomor_terdaftar_diblokir_setelah_lima_kali(mode_ortu):
    assert _post(mode_ortu, _form(mode_ortu))[0] == 303
    sebelum = _jejak(mode_ortu)
    kode = [_post(mode_ortu, _form(mode_ortu))[0] for _ in range(5)]
    assert kode == [200] * 5
    status, isi, header = _post(mode_ortu, _form(mode_ortu))
    assert status == 429 and "Terlalu banyak percobaan" in _pesan(isi) and "Set-Cookie" not in header
    # Terblokir diperiksa sebelum layanan: nomor lain dari IP yang sama pun belum dilayani.
    assert _post(mode_ortu, _form(mode_ortu, wa=WA_LAIN))[0] == 429
    assert _jejak(mode_ortu) == sebelum
    # Kunci laju tetap: hitungan konfirmasi email (daftar pertama) dan percobaan nomor; nomor tidak pernah jadi kunci.
    assert [nama for nama, _ip in laju_masuk._RIWAYAT] == [registration_ortu_http.RUANG_LAJU_SUREL,
                                                           registration_ortu_http.KUNCI_LAJU_NOMOR]


# --- mutation ------------------------------------------------------------------

TES = Path(__file__).name
SALIN = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + ("conftest.py", TES)
M = "registration_ortu_http.py"


@pytest.mark.parametrize("ganti,tes", [
    ([("    if not isian.setuju:\n        return daftar_anak.PESAN_SETUJU, bersih\n", "")],
     "test_tanpa_centang_setuju"),
    ([("set(data) - KUNCI_FORM or ", "")], "test_field_asing"),
    ([("        if laju_masuk.sedang_diblokir(KUNCI_LAJU_NOMOR, kunci_ip):\n", "        if False:\n")],
     "test_nomor_terdaftar_diblokir"),
    ([("        laju_masuk.catat_gagal(KUNCI_LAJU_NOMOR, kunci_ip)\n", "        pass\n")],
     "test_nomor_terdaftar_diblokir"),
], ids=["setuju", "whitelist", "laju_cek", "laju_catat"])
def test_guard_merah_saat_dimatikan(tmp_path, ganti, tes):
    uji_mutasi(tmp_path, M, ganti, TES, tes, SALIN)
