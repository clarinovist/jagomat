"""Chat umum Pendamping: policy, client, service, HTTP, dan UI privat."""

from __future__ import annotations

import io
import json
from pathlib import Path
import sys
import urllib.error

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import assistant_catalog  # noqa: E402
import assistant_client  # noqa: E402
import assistant_policy  # noqa: E402
import assistant_schema  # noqa: E402
import assistant_service  # noqa: E402
import assistant_store  # noqa: E402
import auth  # noqa: E402
import sessions  # noqa: E402
from http_test_kit import SANDI_GURU, SANDI_MURID, ServerUji  # noqa: E402


AKUN = "akun_" + "a" * 32


class ProviderPalsu:
    def __init__(self, respons=None, galat=None):
        self.respons = respons or {
            "jawaban": "Mari kita bahas satu langkah dulu.",
            "draft_memori": None,
            "usulan_latihan": None,
            "butuh_klarifikasi": False,
        }
        self.galat = galat
        self.panggilan = []

    def __call__(self, pesan):
        self.panggilan.append(pesan)
        if self.galat:
            raise self.galat
        return self.respons


def _kon(tmp_path):
    path = tmp_path / "pendamping.db"
    assistant_schema.siapkan(path)
    return assistant_schema.buka(path)


def test_policy_karakter_dan_output_ketat():
    sistem = assistant_policy.PROMPT_SISTEM
    for teks in (
        "hangat", "ringkas", "tidak asal mengiyakan", "tanpa mengambil alih",
        "bukan profesional kesehatan", "bukan diagnosis",
    ):
        assert teks in sistem.lower()

    sah = assistant_policy.validasi_respons({
        "jawaban": "Kita cek bagian yang membingungkan dulu.",
        "draft_memori": None,
        "usulan_latihan": None,
        "butuh_klarifikasi": True,
    })
    assert sah.jawaban.startswith("Kita cek")
    for rusak in (
        {"jawaban": "x", "draft_memori": None, "usulan_latihan": None,
         "butuh_klarifikasi": False, "asing": 1},
        {"jawaban": "<script>alert(1)</script>", "draft_memori": None,
         "usulan_latihan": None, "butuh_klarifikasi": False},
        {"jawaban": "orang@example.test", "draft_memori": None,
         "usulan_latihan": None, "butuh_klarifikasi": False},
        {"jawaban": "x", "draft_memori": {}, "usulan_latihan": None,
         "butuh_klarifikasi": False},
    ):
        with pytest.raises(ValueError):
            assistant_policy.validasi_respons(rusak)


def test_client_request_exact_dan_api_key_hanya_header(monkeypatch):
    terlihat = []

    class Respons:
        status = 200
        headers = {"Content-Type": "application/json"}

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self, _batas):
            return json.dumps({
                "choices": [{"message": {"content": json.dumps({
                    "jawaban": "Jawaban aman.", "draft_memori": None,
                    "usulan_latihan": None, "butuh_klarifikasi": False,
                })}}]
            }).encode()

    def buka(req, timeout):
        terlihat.append((req, timeout))
        return Respons()

    class Pembuka:
        def open(self, req, timeout):
            return buka(req, timeout)

    def buat_pembuka(handler):
        assert isinstance(handler, urllib.request.HTTPRedirectHandler)
        return Pembuka()

    monkeypatch.setattr(assistant_client.urllib.request, "build_opener", buat_pembuka)
    cfg = assistant_client.Konfigurasi(
        base_url="https://api.deepseek.com", api_key="kunci-sintetis",
        model="deepseek-flash",
    )
    hasil = assistant_client.kirim(
        cfg, [{"role": "system", "content": "sistem"},
              {"role": "user", "content": "halo"}]
    )
    req, timeout = terlihat[0]
    tubuh = json.loads(req.data)
    assert req.full_url == "https://api.deepseek.com/chat/completions"
    assert req.headers["Authorization"] == "Bearer kunci-sintetis"
    assert tubuh == {
        "model": "deepseek-flash",
        "messages": [{"role": "system", "content": "sistem"},
                     {"role": "user", "content": "halo"}],
        "temperature": 0.4,
        "max_tokens": 1200,
        "thinking": {"type": "disabled"},
        "response_format": {"type": "json_object"},
    }
    assert "kunci-sintetis" not in req.data.decode()
    assert timeout == assistant_client.BATAS_WAKTU_DETIK
    assert hasil["jawaban"] == "Jawaban aman."


def test_client_menolak_config_redirect_dan_respons_besar(monkeypatch):
    with pytest.raises(ValueError, match="HTTPS"):
        assistant_client.Konfigurasi("http://contoh.test", "k", "m")

    def redirect(*_args, **_kwargs):
        raise urllib.error.HTTPError(
            "https://api.deepseek.com/chat/completions", 302, "redirect",
            {"Location": "https://asing.test/ambil"}, io.BytesIO(b""),
        )

    cfg = assistant_client.Konfigurasi("https://api.deepseek.com", "k", "m")

    class PembukaRedirect:
        def open(self, req, timeout):
            return redirect(req, timeout)

    monkeypatch.setattr(
        assistant_client.urllib.request, "build_opener", lambda *_: PembukaRedirect()
    )
    with pytest.raises(assistant_client.GalatProvider, match="redirect"):
        assistant_client.kirim(cfg, [{"role": "user", "content": "x"}])

    class ResponsBesar:
        headers = {"Content-Length": str(assistant_client.BATAS_RESPONS_BYTE + 1)}
        def __enter__(self): return self
        def __exit__(self, *_): return False
        def read(self, _batas): return b""

    class PembukaBesar:
        def open(self, req, timeout): return ResponsBesar()

    monkeypatch.setattr(
        assistant_client.urllib.request, "build_opener", lambda *_: PembukaBesar()
    )
    with pytest.raises(assistant_client.GalatProvider, match="terlalu besar"):
        assistant_client.kirim(cfg, [{"role": "user", "content": "x"}])














@pytest.fixture()
def server(tmp_path, monkeypatch):
    monkeypatch.setenv("PENDAMPING_AKTIF", "1")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "kunci-sintetis")
    monkeypatch.setenv("DEEPSEEK_MODEL", "deepseek-flash")
    monkeypatch.setattr(sessions, "BERKAS_SESI", tmp_path / "sesi.json")
    monkeypatch.setattr(assistant_schema, "BAWAAN", tmp_path / "pendamping.db")
    palsu = ProviderPalsu()
    monkeypatch.setattr(assistant_service, "panggil_provider_default", palsu)
    s = ServerUji(tmp_path, monkeypatch)
    s.provider = palsu
    yield s
    s.berhenti()


def _token_guru(server):
    akun = auth.cari_akun("guru")
    return sessions.buat(
        akun["pengguna"], "guru", id_akun=akun["id_akun"],
        revisi_auth=akun["revisi_auth"],
    )


def _consent(server, token):
    return server.minta(
        "/pendamping/persetujuan", cookie=token,
        data={"setuju": "1", "kebijakan": assistant_policy.VERSI_KEBIJAKAN},
        headers={"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"},
    )






def test_http_feature_flag_default_nonaktif(tmp_path, monkeypatch):
    monkeypatch.delenv("PENDAMPING_AKTIF", raising=False)
    monkeypatch.setattr(sessions, "BERKAS_SESI", tmp_path / "sesi.json")
    monkeypatch.setattr(assistant_schema, "BAWAAN", tmp_path / "pendamping.db")
    s = ServerUji(tmp_path, monkeypatch)
    try:
        kode, _, _ = s.minta("/pendamping", cookie=_token_guru(s))
        assert kode == 404
        assert not assistant_schema.BAWAAN.exists()
    finally:
        s.berhenti()


def test_nav_pendamping_standalone_tidak_lagi_ditawarkan():
    import teacher_pages

    assert 'href="/pendamping"' not in teacher_pages._topbar("ortu", "guru")
    assert 'href="/pendamping"' not in teacher_pages._topbar_stitch("ortu", "guru")
    assert 'href="/pendamping"' not in teacher_pages._topbar("admin", "admin")
    assert 'href="/pendamping"' not in teacher_pages._topbar_stitch("admin", "admin")












