"""Continuation login: allowlist ketat dan otorisasi ulang lewat HTTP sintetis."""

from __future__ import annotations

import html
import http.client
from html.parser import HTMLParser
from pathlib import Path
import sys
import urllib.parse

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import assistant_policy  # noqa: E402
import assistant_schema  # noqa: E402
import assistant_service  # noqa: E402
import assistant_store  # noqa: E402
import auth  # noqa: E402
import database  # noqa: E402
import laju_masuk  # noqa: E402
import sessions  # noqa: E402
import web  # noqa: E402
from http_test_kit import SANDI_GURU, SANDI_MURID, ServerUji  # noqa: E402


BATAS_ID = 2**63 - 1
TUJUAN_SAH = (
    "/pendamping",
    "/pendamping/konteks/anak/1",
    "/pendamping/konteks/sesi/42",
    "/pendamping/konteks/soal/42:1",
    f"/pendamping/konteks/anak/{BATAS_ID}",
    f"/pendamping/konteks/soal/{BATAS_ID}:{BATAS_ID}",
)
TUJUAN_TIDAK_SAH = (
    "", "https://asing.example/pendamping", "//asing.example/pendamping",
    "javascript:alert(1)", "/\\asing.example", "\\pendamping",
    "/pendamping/", "/pendamping//", "/pendamping?x=1", "/pendamping#x",
    "/pendamping/../admin", "/pendamping/konteks/anak/1/",
    "/pendamping/konteks//anak/1", "/pendamping/konteks/anak/1?x=1",
    "/pendamping/konteks/anak/1#x", "/pendamping/konteks/anak/1\\x",
    "/pendamping/konteks/anak/%31", "%2Fpendamping", "%252Fpendamping",
    "/pendamping%2f%2fasing.example", "/pendamping/konteks/anak/0",
    "/pendamping/konteks/anak/01", "/pendamping/konteks/anak/-1",
    "/pendamping/konteks/anak/+1", "/pendamping/konteks/anak/١",
    "/pendamping/konteks/anak/１", "/pendamping/konteks/anak/1:2",
    "/pendamping/konteks/sesi/1:2", "/pendamping/konteks/soal/1",
    "/pendamping/konteks/soal/1:0", "/pendamping/konteks/soal/01:1",
    "/pendamping/konteks/soal/1:01", "/pendamping/konteks/soal/1:1:1",
    f"/pendamping/konteks/anak/{BATAS_ID + 1}",
    f"/pendamping/konteks/soal/1:{BATAS_ID + 1}",
    "/pendamping/konteks/anak/" + "9" * 1000,
    " /pendamping", "/pendamping ", "/pendamping\n", "/pendamping\r\nX-Test: 1",
    "/pendamping\t", "/pendamping\x00", "/Pendamping", "/pendamping/memori",
    "/pendamping/konteks/pilih", "/pendamping/chat/chat_" + "a" * 32,
    "/guru", "/admin", "/murid", '<script id="redirect-asing">x</script>',
)


class _Isian(HTMLParser):
    def __init__(self, isi):
        super().__init__()
        self.lanjut = []
        self.feed(isi)

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == "input" and data.get("name") == "lanjut":
            assert data.get("type") == "hidden"
            self.lanjut.append(data.get("value"))


def _minta(server, jalur, *, data=None, cookie=""):
    """Tanpa mengikuti redirect; tak mungkin mengunjungi URL luar dari Location."""
    koneksi = http.client.HTTPConnection(*server.server.server_address, timeout=10)
    tajuk = {}
    if cookie:
        tajuk["Cookie"] = cookie
    isi = None
    if data is not None:
        isi = urllib.parse.urlencode(data).encode("utf-8")
        tajuk["Content-Type"] = "application/x-www-form-urlencoded"
    try:
        koneksi.request("POST" if data is not None else "GET", jalur, isi, tajuk)
        respons = koneksi.getresponse()
        return respons.status, respons.read().decode("utf-8"), dict(respons.getheaders())
    finally:
        koneksi.close()


def _masuk(server, lanjut, *, nama="guru", sandi=SANDI_GURU):
    return _minta(server, "/masuk", data={"nama": nama, "sandi": sandi, "lanjut": lanjut})


def _snapshot(server):
    """Bandingkan isi belajar/privat, bukan token autentikasi yang memang baru."""
    with server.buka() as kon:
        belajar = tuple(kon.iterdump())
    with assistant_schema.buka() as kon:
        privat = tuple(kon.iterdump())
    return belajar, privat


@pytest.fixture()
def server(tmp_path, monkeypatch):
    monkeypatch.setenv("PENDAMPING_AKTIF", "1")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "kunci-sintetis")
    monkeypatch.setenv("DEEPSEEK_MODEL", "deepseek-flash")
    monkeypatch.setattr(sessions, "BERKAS_SESI", tmp_path / "sesi.json")
    laju_masuk._reset()
    monkeypatch.setattr(assistant_schema, "BAWAAN", tmp_path / "pendamping.db")
    monkeypatch.setattr(web.Penangan, "log_message", lambda *args: None)
    panggilan = []

    def provider_terlarang(*args, **kwargs):
        panggilan.append(True)
        raise AssertionError("Navigasi tidak boleh memanggil provider.")

    monkeypatch.setattr(assistant_service, "panggil_provider_default", provider_terlarang)
    s = ServerUji(tmp_path, monkeypatch)
    try:
        auth.tambah_akun("pengelola", SANDI_GURU, "admin")
        auth.tambah_akun("ortu-b", SANDI_GURU, "guru")
        assistant_schema.siapkan()
        # Consent provider saja; GET sumber tidak boleh otomatis membuat izin konteks.
        with assistant_schema.buka() as kon:
            for nama in ("guru", "ortu-b"):
                assistant_store.beri_persetujuan(
                    kon, auth.cari_akun(nama)["id_akun"],
                    policy_version=assistant_policy.VERSI_KEBIJAKAN,
                    provider_id=assistant_policy.PROVIDER_ID, kategori="chat_umum",
                    sekarang=100,
                )
        with s.buka() as kon:
            anak = database.tambah_siswa(kon, "Anak Navigasi", "P3", pemilik="guru")
            sesi = database.buat_sesi(kon, anak, seed=42)
            asing = database.tambah_siswa(kon, "Anak Asing Navigasi", "P3", pemilik="ortu-b")
            sesi_asing = database.buat_sesi(kon, asing, seed=43)
            database.tandai_selesai(kon, sesi)
        s.ids = (anak, sesi, asing, sesi_asing)
        yield s
        assert not panggilan
    finally:
        s.berhenti()


@pytest.mark.parametrize("tujuan", TUJUAN_SAH)
def test_helper_tujuan_kanonik_dan_tautan(tujuan):
    from assistant_navigation import tautan_masuk, tujuan_lanjut

    assert tujuan_lanjut(tujuan) == tujuan
    tautan = tautan_masuk(tujuan)
    assert tautan == "/masuk?" + urllib.parse.urlencode({"lanjut": tujuan})
    assert urllib.parse.parse_qs(urllib.parse.urlsplit(tautan).query) == {"lanjut": [tujuan]}


@pytest.mark.parametrize("nilai", (*TUJUAN_TIDAK_SAH, None, 1, [], {}, b"/pendamping"))
def test_helper_tolak_tujuan_nonkanonik(nilai):
    from assistant_navigation import tautan_masuk, tujuan_lanjut

    assert tujuan_lanjut(nilai) == ""
    assert tautan_masuk(nilai) == "/masuk"








@pytest.mark.parametrize("tujuan", TUJUAN_TIDAK_SAH)
def test_http_unsafe_get_dan_post_tidak_echo_atau_redirect(server, tujuan):
    kode, isi, tajuk = _minta(server, "/masuk?" + urllib.parse.urlencode({"lanjut": tujuan}))
    assert kode == 200
    assert _Isian(isi).lanjut == []
    if tujuan and tujuan not in ("/guru", "/admin", "/murid"):
        assert html.escape(tujuan) not in isi
    kode, isi, tajuk = _masuk(server, tujuan)
    assert kode == 303
    assert tajuk["Location"] == "/guru"
    assert isi == ""


@pytest.mark.parametrize("nilai", (
    ("/pendamping", "/pendamping"),
    ("/pendamping", ""),
    ("", "/pendamping"),
    ("/pendamping", "//asing.example"),
    ("//asing.example", "/pendamping"),
    ("/pendamping", "/pendamping/konteks/anak/1"),
))
def test_http_lanjut_ganda_dibuang_pada_get_post_dan_error(server, nilai):
    pasangan = [("lanjut", item) for item in nilai]
    kode, isi, _ = _minta(server, "/masuk?" + urllib.parse.urlencode(pasangan))
    assert kode == 200
    assert _Isian(isi).lanjut == []
    kode, isi, tajuk = _minta(server, "/masuk", data=[("nama", "guru"), ("sandi", "salah"), *pasangan])
    assert kode == 200
    assert _Isian(isi).lanjut == []
    assert "Set-Cookie" not in tajuk
    kode, isi, tajuk = _minta(server, "/masuk", data=[("nama", "guru"), ("sandi", SANDI_GURU), *pasangan])
    assert kode == 303
    assert tajuk["Location"] == "/guru"
    assert isi == ""


def test_http_post_tidak_meminjam_query_lanjut(server):
    kode, _, tajuk = _minta(server, "/masuk?lanjut=%2Fpendamping", data={"nama": "guru", "sandi": SANDI_GURU})
    assert kode == 303
    assert tajuk["Location"] == "/guru"


@pytest.mark.parametrize("nama,sandi,tujuan", (
    ("guru", SANDI_GURU, "/guru"),
    ("feby", SANDI_MURID, "/murid"),
    ("pengelola", SANDI_GURU, "/admin"),
))
def test_http_tanpa_lanjut_mempertahankan_dashboard_peran(server, nama, sandi, tujuan):
    kode, isi, tajuk = _minta(server, "/masuk", data={"nama": nama, "sandi": sandi})
    assert kode == 303
    assert tajuk["Location"] == tujuan
    assert isi == ""












def test_http_akun_tidak_dikenal_tetap_gagal_tanpa_echo(server):
    kode, isi, tajuk = _masuk(server, "//asing.example/redirect-rahasia", nama="bukan-akun")
    assert kode == 200
    assert 'role="alert"' in isi
    assert _Isian(isi).lanjut == []
    assert "redirect-rahasia" not in isi
    assert "Set-Cookie" not in tajuk
    assert "Location" not in tajuk
    assert not sessions.BERKAS_SESI.exists()




