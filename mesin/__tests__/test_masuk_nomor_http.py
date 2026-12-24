"""/masuk dengan nomor WhatsApp orang tua (F2): bentuk nomor, pesan seragam, kunci laju, panel, copy.

Data sintetis di tmp_path; akun orang tua dibuat lewat layanan, bukan lewat form daftar.
"""
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

import akun_ortu_gate
import akun_ortu_layanan as layanan
import auth
import auth_http
import daftar_anak_gate
import laju_masuk
import pengaturan_les
import sessions
from akun_ortu_kit import SANDI, daftarkan, siapkan_lembaga
from harian_mutasi_kit import uji_mutasi
from http_test_kit import SANDI_GURU, SANDI_MURID, ServerUji

BENTUK_NOMOR = ("081200000001", "0812-0000-0001", "+6281200000001", "6281200000001", " +62 812 0000 0001 ")
NOMOR_ASING = "081200000099"
SANDI_KELIRU = "contoh-salah-sintetis"
LABEL_NOMOR = "Nomor WhatsApp atau nama login"
PETUNJUK_NOMOR = (
    "Ayah/Bunda memakai nomor WhatsApp. Anak yang punya login sendiri memakai nama loginnya."
)


@pytest.fixture
def server(tmp_path, monkeypatch):
    s = ServerUji(tmp_path, monkeypatch)
    monkeypatch.setenv("SAKELAR_BERKAS_DB", str(tmp_path / "tidak-ada-sakelar.db"))
    monkeypatch.delenv("DAFTAR_AKUN_ANAK", raising=False)
    monkeypatch.setattr(laju_masuk, "_RIWAYAT", {})
    s.ortu = daftarkan(siapkan_lembaga()).principal
    yield s
    s.berhenti()


class _TanpaIkut(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _masuk(server, nama, sandi=SANDI, jalur="/masuk"):
    req = urllib.request.Request(
        server.alamat + jalur, data=urllib.parse.urlencode({"nama": nama, "sandi": sandi}).encode(), method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.build_opener(_TanpaIkut).open(req, timeout=10) as r:
            return r.status, r.read().decode("utf-8"), dict(r.headers)
    except urllib.error.HTTPError as galat:
        return galat.code, galat.read().decode("utf-8", "replace"), dict(galat.headers)


def _principal_kuki(header):
    return sessions.ambil_principal(header["Set-Cookie"].split(";")[0].split("=", 1)[1])


# --- masuk dengan nomor ---------------------------------------------------------

@pytest.mark.parametrize("nomor", BENTUK_NOMOR)
def test_masuk_dengan_tiap_bentuk_nomor_ke_beranda_orang_tua(server, nomor):
    kode, _, header = _masuk(server, nomor)
    assert kode == 303 and header["Location"] == "/orang-tua"
    assert _principal_kuki(header).id_akun == server.ortu.id_akun


def test_nomor_tak_dikenal_identik_dengan_sandi_salah(server):
    asing = _masuk(server, NOMOR_ASING, SANDI_KELIRU)
    salah = _masuk(server, BENTUK_NOMOR[0], SANDI_KELIRU)
    assert asing[0] == salah[0] == 200 and asing[1] == salah[1]
    assert "Set-Cookie" not in asing[2] and "Set-Cookie" not in salah[2]
    assert NOMOR_ASING not in asing[1]


@pytest.mark.parametrize("nomor", [BENTUK_NOMOR[0], NOMOR_ASING])
def test_blokir_lima_kali_berlaku_lintas_bentuk_nomor(server, nomor):
    ekor = nomor[1:]
    bentuk = ("0" + ekor, "62" + ekor, "+62" + ekor, "0" + ekor, "62" + ekor)
    assert [_masuk(server, b, SANDI_KELIRU)[0] for b in bentuk] == [200] * 5
    kode, isi, header = _masuk(server, "+62" + ekor, SANDI)
    assert kode == 429 and "Terlalu banyak percobaan" in isi and "Set-Cookie" not in header
    assert not any(ekor in nama for nama, _ip in laju_masuk._RIWAYAT)


def test_berhasil_masuk_mengosongkan_hitungan_nomor(server):
    for _ in range(2):
        for _ in range(4):
            assert _masuk(server, BENTUK_NOMOR[0], SANDI_KELIRU)[0] == 200
        assert _masuk(server, BENTUK_NOMOR[2])[0] == 303


def test_murid_dan_guru_lama_tetap_bisa_masuk(server):
    kode, _, header = _masuk(server, "guru", SANDI_GURU)
    assert kode == 303 and header["Location"] == "/guru"
    kode, _, header = _masuk(server, "feby", SANDI_MURID)
    assert kode == 303 and header["Location"] == "/murid"


@pytest.mark.parametrize("panel", ["/guru/masuk", "/admin/masuk"])
def test_panel_menolak_akun_orang_tua(server, panel):
    for nama in (BENTUK_NOMOR[0], auth.nama_akun_orang_tua(server.ortu.id_akun)):
        kode, _, header = _masuk(server, nama, jalur=panel)
        assert kode == 200 and "Set-Cookie" not in header


def test_panel_tidak_mencari_nomor(server, monkeypatch):
    def _jangan(_isian):
        raise AssertionError("panel tidak boleh mencari nomor")
    monkeypatch.setattr(layanan, "identitas_masuk", _jangan)
    kode, _, header = _masuk(server, "guru", SANDI_GURU, jalur="/guru/masuk")
    assert kode == 303 and header["Location"] == "/guru"


def test_beranda_orang_tua():
    assert auth_http.beranda_peran("orang_tua") == "/orang-tua"


# --- copy halaman masuk ----------------------------------------------------------

def _halaman(monkeypatch, hidup, **kw):
    monkeypatch.setattr(daftar_anak_gate, "aktif", lambda: True)
    monkeypatch.setattr(pengaturan_les, "nilai", lambda kunci: hidup and kunci == akun_ortu_gate.KUNCI)
    return auth_http.halaman_masuk(**kw).decode()


def test_copy_lama_saat_sakelar_mati(monkeypatch):
    isi = _halaman(monkeypatch, False)
    assert '<label for="nama">Nama pengguna</label>' in isi and auth_http.COPY_PETUNJUK_NAMA in isi
    assert auth_http.COPY_CATATAN_ORTU in isi and LABEL_NOMOR not in isi


def test_copy_nomor_saat_sakelar_hidup(monkeypatch):
    isi = _halaman(monkeypatch, True)
    assert '<label for="nama">%s</label>' % LABEL_NOMOR in isi and PETUNJUK_NOMOR in isi
    assert auth_http.COPY_CATATAN_ORTU not in isi and 'href="/daftar"' in isi
    assert '<input type="text" id="nama" name="nama"' in isi


@pytest.mark.parametrize("panel", ["guru", "admin"])
def test_copy_panel_tidak_berubah(monkeypatch, panel):
    assert _halaman(monkeypatch, True, panel=panel) == _halaman(monkeypatch, False, panel=panel)


def test_sakelar_tak_terbaca_memakai_copy_lama(monkeypatch):
    mati = _halaman(monkeypatch, False)

    def _rusak(_kunci):
        raise RuntimeError("pengaturan tak terbaca")
    monkeypatch.setattr(pengaturan_les, "nilai", _rusak)
    assert auth_http.halaman_masuk().decode() == mati


# --- mutation --------------------------------------------------------------------

TES = Path(__file__).name
SALIN = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + ("conftest.py", TES)
M = "auth_http.py"


@pytest.mark.parametrize("ganti,tes", [
    ([("else akun_ortu_layanan.identitas_masuk(nama)",
       "else (akun_ortu_layanan.identitas_masuk(nama)[0], nama)")], "test_blokir_lima_kali"),
    ([("(nama, nama) if panel else ", "")], "test_panel_tidak_mencari_nomor"),
], ids=["kunci_laju_nomor", "panel_tanpa_nomor"])
def test_guard_merah_saat_dimatikan(tmp_path, ganti, tes):
    uji_mutasi(tmp_path, M, ganti, TES, tes, SALIN)
