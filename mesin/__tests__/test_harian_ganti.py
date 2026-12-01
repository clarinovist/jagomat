"""Ganti latihan (P1, keputusan Pemilik K1): sesi berjalan TANPA jawaban boleh dibuang, sesi berjawaban tidak.

HTTP nyata lewat `ServerUji`; waktu dan seed dipalsukan; data sepenuhnya sintetis. Bukti aksi membandingkan keadaan
tabel Latihan Harian sebelum/sesudah, bukan hanya kode status. Mutation mengunci dua guard: syarat "tanpa jawaban"
dan kepemilikan `siswa_id`.
"""
from __future__ import annotations

import itertools
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import auth  # noqa: E402
import database  # noqa: E402
import harian_http  # noqa: E402
import harian_latihan_store as hs  # noqa: E402
import pesanan_http  # noqa: E402
import sessions  # noqa: E402
from harian_mutasi_kit import uji_mutasi  # noqa: E402
from http_test_kit import SANDI_MURID, ServerUji, _basic  # noqa: E402

T0 = 1_800_000_000  # 2027-01-15 15:00 WIB
SANDI_DUA = "sandi-budi-12345"
MURID_SATU = ("feby", SANDI_MURID)
MURID_DUA = ("budi-uji", SANDI_DUA)
DASAR = "/murid/latihan-harian"
GANTI = DASAR + "/ganti"
TES_MUTASI_JAWABAN = "test_sesi_berjawaban_tidak_terhapus"
TES_MUTASI_PEMILIK = "test_sesi_anak_lain_404_identik_tanpa_efek"


class _Jam:
    def __init__(self, awal):
        self.t = awal

    def __call__(self):
        return self.t


class _TanpaIkut(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Hasil:
    def __init__(self, kode, isi, header):
        self.kode, self.isi = kode, isi
        self.header = {k.lower(): v for k, v in header.items()}

    @property
    def lokasi(self):
        return self.header.get("location")


def _minta(uji, jalur, *, auth_=None, data=None, header=None):
    isi = urllib.parse.urlencode(data).encode() if data is not None else None
    req = urllib.request.Request(uji.alamat + jalur, data=isi, method="POST" if isi is not None else "GET")
    if isi is not None:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
    if auth_:
        req.add_header("Authorization", _basic(*auth_))
    for nama, nilai in (header or {}).items():
        req.add_header(nama, nilai)
    try:
        with urllib.request.build_opener(_TanpaIkut).open(req, timeout=10) as r:
            return Hasil(r.status, r.read().decode("utf-8", "replace"), dict(r.headers))
    except urllib.error.HTTPError as e:
        return Hasil(e.code, e.read().decode("utf-8", "replace"), dict(e.headers))


@pytest.fixture
def jam(monkeypatch):
    jam_uji = _Jam(T0)
    monkeypatch.setattr(harian_http, "_sekarang", jam_uji)
    return jam_uji


@pytest.fixture
def server(tmp_path, monkeypatch, jam):
    monkeypatch.setenv("LATIHAN_HARIAN", "1")
    monkeypatch.setenv("OSN_BILANGAN_SEKOLAH", "1")
    monkeypatch.setenv("OSN_DASAR_LENGKAP", "1")
    monkeypatch.delenv("OSN_LEMBAGA_ANTREAN", raising=False)
    benih = itertools.count(901)
    monkeypatch.setattr(hs, "_seed_baru", lambda: next(benih))
    uji = ServerUji(tmp_path, monkeypatch)
    try:
        with uji.buka() as kon:
            uji.anak_satu = database.tambah_siswa(kon, "feby", pemilik="guru")
            uji.anak_dua = database.tambah_siswa(kon, "Budi Sintetis", pemilik="guru")
        auth.tambah_akun("budi-uji", SANDI_DUA, "murid", siswa_id=uji.anak_dua)
        yield uji
    finally:
        uji.berhenti()


def _token(pengguna, sesi=None, aksi="harian_ganti"):
    principal = sessions.principal_basic(*pengguna)
    assert principal is not None
    return pesanan_http.buat_token(principal, sesi, aksi)


def _form(pengguna, sesi_id, *, token=None, ekstra=None, hapus=()):
    data = {"token": _token(pengguna) if token is None else token, "sesi": str(sesi_id)}
    data.update(ekstra or {})
    for kunci in hapus:
        data.pop(kunci, None)
    return data


def _mulai(uji, tingkat="t3", pengguna=MURID_SATU):
    hasil = _minta(uji, DASAR + "/mulai", auth_=pengguna, data={"tingkat": tingkat})
    cocok = re.fullmatch(r"/murid/latihan-harian/sesi/(\d+)\?no=(\d+)", hasil.lokasi or "")
    assert hasil.kode == 303 and cocok, (hasil.kode, hasil.lokasi)
    return int(cocok.group(1))


def _jawab(uji, sesi, nomor, pengguna=MURID_SATU):
    return _minta(uji, "%s/sesi/%d/jawab" % (DASAR, sesi), auth_=pengguna, data={"no": str(nomor), "pilihan": "A"})


def _ganti(uji, sesi, pengguna=MURID_SATU, **kw):
    return _minta(uji, GANTI, auth_=pengguna, data=_form(pengguna, sesi, **kw))


def _tabel(uji):
    with uji.buka() as kon:
        return {t: [tuple(b) for b in kon.execute("SELECT * FROM %s ORDER BY 1, 2" % t)]
                for t in ("harian_sesi", "harian_soal", "harian_jawaban")}


def _tidak_ada(uji, pengguna=MURID_SATU):
    return _minta(uji, "/murid/tidak-ada", auth_=pengguna)


# --- jalan bahagia ---------------------------------------------------------------------------

def test_sesi_kosong_dibuang_lalu_bisa_pilih_tingkat_lain(server):
    lama = _mulai(server, "t3")
    assert _tabel(server)["harian_sesi"] and _tabel(server)["harian_soal"]

    hasil = _ganti(server, lama)

    assert hasil.kode == 303 and hasil.lokasi == DASAR
    assert _tabel(server) == {"harian_sesi": [], "harian_soal": [], "harian_jawaban": []}
    baru = _mulai(server, "t5")
    assert baru != lama
    with server.buka() as kon:
        assert kon.execute("SELECT tingkat FROM harian_sesi WHERE id=?", (baru,)).fetchone()[0] == "t5"


def test_jatah_gratis_tidak_termakan_setelah_ganti(server):
    lama = _mulai(server, "t3")
    assert _ganti(server, lama).kode == 303
    with server.buka() as kon:
        assert hs.kuota(kon, server.anak_satu, T0).habis is False


def test_beranda_menampilkan_form_ganti_hanya_saat_sesi_kosong(server):
    sesi = _mulai(server, "t3")
    isi = _minta(server, DASAR, auth_=MURID_SATU).isi
    assert 'action="%s"' % GANTI in isi and "Ganti latihan" in isi and 'name="sesi" value="%d"' % sesi in isi
    assert "Lanjutkan" in isi
    _jawab(server, sesi, 1)
    isi = _minta(server, DASAR, auth_=MURID_SATU).isi
    assert 'action="%s"' % GANTI not in isi and "Ganti latihan" not in isi


def test_kartu_beranda_murid_menautkan_ganti_untuk_sesi_kosong(server):
    sesi = _mulai(server, "t3")
    isi = _minta(server, "/murid", auth_=MURID_SATU).isi
    assert "Salah pilih kelas? Ganti latihan." in isi and 'href="%s"' % DASAR in isi
    _jawab(server, sesi, 1)
    assert "Salah pilih kelas? Ganti latihan." not in _minta(server, "/murid", auth_=MURID_SATU).isi


# --- guard integritas ------------------------------------------------------------------------

def test_sesi_berjawaban_tidak_terhapus(server):
    sesi = _mulai(server, "t3")
    _jawab(server, sesi, 1)
    sebelum = _tabel(server)

    hasil = _ganti(server, sesi)

    assert hasil.kode == 404 and hasil.isi == _tidak_ada(server).isi
    assert _tabel(server) == sebelum
    assert [b[0] for b in _tabel(server)["harian_sesi"]] == [sesi]


def test_sesi_selesai_tidak_terhapus(server):
    sesi = _mulai(server, "t3")
    for nomor in range(1, 11):
        assert _jawab(server, sesi, nomor).kode == 303
    sebelum = _tabel(server)
    assert _ganti(server, sesi).kode == 404
    assert _tabel(server) == sebelum


def test_sesi_anak_lain_404_identik_tanpa_efek(server):
    sesi = _mulai(server, "t3")
    sebelum = _tabel(server)

    hasil = _ganti(server, sesi, MURID_DUA)

    assert hasil.kode == 404 and hasil.isi == _tidak_ada(server, MURID_DUA).isi
    assert _tabel(server) == sebelum


def test_sesi_tak_ada_atau_id_bukan_angka_404_identik(server):
    _mulai(server, "t3")
    acuan = _tidak_ada(server)
    for sesi in ("99999", "abc", "0", "-1", "1" * 13):
        hasil = _ganti(server, sesi)
        assert (hasil.kode, hasil.isi) == (acuan.kode, acuan.isi), sesi


# --- keamanan form ---------------------------------------------------------------------------

@pytest.mark.parametrize("kasus", ["tanpa_token", "token_salah", "aksi_lain", "tanpa_sesi", "sesi_hilang"])
def test_form_tidak_sah_ditolak_tanpa_efek(server, kasus):
    sesi = _mulai(server, "t3")
    sebelum = _tabel(server)
    data = {
        "tanpa_token": _form(MURID_SATU, sesi, hapus=("token",)),
        "token_salah": _form(MURID_SATU, sesi, token="salah"),
        "aksi_lain": _form(MURID_SATU, sesi, token=_token(MURID_SATU, aksi="harian_buat:bulanan")),
        "tanpa_sesi": _form(MURID_SATU, sesi, hapus=("sesi",)),
        "sesi_hilang": {"token": _token(MURID_SATU)},
    }[kasus]
    hasil = _minta(server, GANTI, auth_=MURID_SATU, data=data)
    assert hasil.kode in (400, 403)
    assert _tabel(server) == sebelum


def test_field_asing_ditolak_400_tanpa_efek(server):
    sesi = _mulai(server, "t3")
    sebelum = _tabel(server)
    for ekstra in ({"siswa_id": "2"}, {"order": "x"}, {"x": "1"}):
        assert _ganti(server, sesi, ekstra=ekstra).kode == 400
    assert _tabel(server) == sebelum


def test_siswa_id_di_form_tidak_bisa_menghapus_sesi_anak_lain(server):
    sesi_a = _mulai(server, "t3")
    _mulai(server, "t2", MURID_DUA)
    sebelum = _tabel(server)
    assert _ganti(server, sesi_a, MURID_DUA, ekstra={"siswa_id": str(server.anak_satu)}).kode == 400
    assert _tabel(server) == sebelum


def test_tanpa_sesi_anonim_ditolak_tanpa_efek(server):
    sesi = _mulai(server, "t3")
    sebelum = _tabel(server)
    hasil = _minta(server, GANTI, auth_=None, data={"token": "x", "sesi": str(sesi)})
    assert hasil.kode == 401
    assert _tabel(server) == sebelum


def test_lintas_situs_ditolak_tanpa_efek(server):
    sesi = _mulai(server, "t3")
    sebelum = _tabel(server)
    hasil = _minta(server, GANTI, auth_=MURID_SATU, data=_form(MURID_SATU, sesi),
                   header={"Sec-Fetch-Site": "cross-site"})
    assert hasil.kode == 403
    assert _tabel(server) == sebelum


def test_sakelar_mati_jawab_seperti_rute_tak_dikenal_tanpa_efek(server, monkeypatch):
    sesi = _mulai(server, "t3")
    monkeypatch.setenv("LATIHAN_HARIAN", "0")
    sebelum = _tabel(server)
    hasil = _minta(server, GANTI, auth_=MURID_SATU, data=_form(MURID_SATU, sesi))
    acuan = _minta(server, "/murid/tidak-ada", auth_=MURID_SATU, data={"x": "1"})
    assert (hasil.kode, hasil.isi) == (acuan.kode, acuan.isi)
    assert _tabel(server) == sebelum


# --- mutation: guard integritas data ---------------------------------------------------------

def _salin_tes():
    return tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + ("conftest.py", Path(__file__).name)


def test_mutation_guard_jawaban_merah_saat_dimatikan(tmp_path):
    """Syarat NOT EXISTS jawaban diganti selalu benar: tes sesi berjawaban harus merah."""
    ganti = [("AND NOT EXISTS (SELECT 1 FROM harian_jawaban WHERE sesi_id = ?)", "AND ? IS NOT NULL")]
    uji_mutasi(tmp_path, "harian_ganti.py", ganti, Path(__file__).name, TES_MUTASI_JAWABAN, _salin_tes())


def test_mutation_guard_pemilik_merah_saat_dimatikan(tmp_path):
    """Kepemilikan `siswa_id` dihapus dari DELETE: tes anak lain harus merah (sesi anak lain ikut terhapus)."""
    ganti = [("DELETE FROM harian_sesi WHERE id = ? AND siswa_id = ? AND status = 'berjalan'",
              "DELETE FROM harian_sesi WHERE id = ? AND status = 'berjalan'"),
             ("(sesi_id, siswa_id, sesi_id))", "(sesi_id, sesi_id))")]
    uji_mutasi(tmp_path, "harian_ganti.py", ganti, Path(__file__).name, TES_MUTASI_PEMILIK, _salin_tes())
