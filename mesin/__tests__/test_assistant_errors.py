"""Regresi balasan Pendamping: metadata aman, ledger, dan gagal tanpa efek samping."""

import io
import json
import logging
import socket
import urllib.error
from contextlib import closing

import pytest

import ai_errors
import ai_service
import ai_store
import assistant_client
import assistant_policy
import assistant_schema
import assistant_service
import assistant_store
from test_assistant_runtime import AKUN, ProviderPalsu, _kon
from test_assistant_inline_http import server, _origin
from test_assistant_browser import mulai


_PANGGIL_DEFAULT = assistant_service.panggil_provider_default


RAHASIA = "RAHASIA_SINTETIS_JANGAN_DICATAT"


def _respons(**ganti):
    return {**ProviderPalsu().respons, **ganti}


def _transport(monkeypatch, *, konten=None, mentah=None, galat=None, akhir="stop"):
    panggilan = []

    class Respons:
        headers = {}

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self, _batas):
            if galat:
                raise galat
            if mentah is not None:
                return mentah
            return json.dumps({"choices": [{
                "finish_reason": akhir,
                "message": {"content": konten if konten is not None else json.dumps(_respons())},
            }]}).encode()

    class Pembuka:
        def open(self, req, timeout):
            panggilan.append(req)
            if isinstance(galat, urllib.error.HTTPError):
                raise galat
            return Respons()

    monkeypatch.setattr(assistant_client.urllib.request, "build_opener", lambda *_: Pembuka())
    return panggilan


def _chat(kon):
    assistant_store.beri_persetujuan(
        kon, AKUN, kategori="chat_umum", policy_version=assistant_policy.VERSI_KEBIJAKAN,
        provider_id=assistant_policy.PROVIDER_ID, sekarang=1,
    )
    chat = assistant_store.buat_chat(kon, AKUN, "tanpa_memori", sekarang=1)
    kon.commit()
    return chat


def _siapkan_default(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "kunci-sintetis")
    monkeypatch.setenv("PENDAMPING_AKTIF", "1")
    monkeypatch.setenv("AI_NONAKTIF", "0")






@pytest.mark.parametrize("kode,kategori", [
    (302, "provider_redirect"), (401, "provider_otorisasi"),
    (403, "provider_otorisasi"), (429, "provider_batas"), (500, "provider_gagal"),
])
def test_kategori_http_tanpa_body_atau_url(monkeypatch, kode, kategori):
    galat = urllib.error.HTTPError("https://contoh.invalid/" + RAHASIA, kode, RAHASIA, {}, io.BytesIO(RAHASIA.encode()))
    _transport(monkeypatch, galat=galat)
    with pytest.raises(assistant_client.GalatProvider) as gagal:
        assistant_client.kirim(assistant_client.Konfigurasi("https://contoh.invalid", "kunci", "model"), [])
    assert getattr(gagal.value, "kategori", None) == kategori
    assert RAHASIA not in str(gagal.value)
    assert galat.fp.closed


@pytest.mark.parametrize("galat,kategori", [
    (socket.timeout(RAHASIA), "provider_timeout"),
    (urllib.error.URLError(socket.timeout(RAHASIA)), "provider_timeout"),
    (urllib.error.URLError(RAHASIA), "provider_koneksi"),
    (OSError(RAHASIA), "provider_koneksi"),
])
def test_transport_dibedakan_tanpa_exception_mentah(monkeypatch, galat, kategori):
    _transport(monkeypatch, galat=galat)
    with pytest.raises(assistant_client.GalatProvider) as gagal:
        assistant_client.kirim(assistant_client.Konfigurasi("https://contoh.invalid", "kunci", "model"), [])
    assert getattr(gagal.value, "kategori", None) == kategori
    assert RAHASIA not in str(gagal.value)


@pytest.mark.parametrize("pilihan,kategori", [
    ({"akhir": "length"}, "respons_terpotong"),
    ({"konten": "bukan JSON " + RAHASIA}, "respons_json"),
    ({"mentah": b'not json'}, "respons_json"),
    ({"mentah": b'{}'}, "respons_json"),
])
def test_json_dan_truncation_fail_closed(monkeypatch, pilihan, kategori):
    _transport(monkeypatch, **pilihan)
    with pytest.raises(assistant_client.GalatProvider) as gagal:
        assistant_client.kirim(assistant_client.Konfigurasi("https://contoh.invalid", "kunci", "model"), [])
    assert getattr(gagal.value, "kategori", None) == kategori
    assert RAHASIA not in str(gagal.value)








@pytest.mark.parametrize("kategori", [RAHASIA, [RAHASIA], {"isi": RAHASIA}, 1, None])
def test_kategori_asing_tidak_diteruskan(kategori):
    galat = ValueError(RAHASIA)
    galat.kategori = kategori
    assert ai_errors.kategori_aman(galat) == "network_atau_provider"






@pytest.mark.parametrize("sql,kategori", [
    ("UPDATE konfigurasi SET dihentikan=1", "ai_nonaktif"),
    ("UPDATE batas_fitur SET aktif=0 WHERE fitur='pendamping'", "ai_nonaktif"),
    ("UPDATE batas_fitur SET batas_harian=0 WHERE fitur='global'", "ai_kuota"),
    ("UPDATE batas_fitur SET batas_bulanan=0 WHERE fitur='global'", "ai_kuota"),
    ("UPDATE batas_fitur SET batas_harian=0 WHERE fitur='pendamping'", "ai_kuota"),
    ("UPDATE batas_fitur SET batas_bulanan=0 WHERE fitur='pendamping'", "ai_kuota"),
])
def test_admission_semua_batas_tetap_fail_closed(monkeypatch, sql, kategori):
    _siapkan_default(monkeypatch)
    with ai_store.buka(ai_service.path_store()) as kon:
        kon.execute(sql)
    panggilan = []
    with pytest.raises(ai_service.AIUnavailable) as gagal:
        ai_service.panggil("pendamping", AKUN, lambda: panggilan.append(1))
    assert gagal.value.kategori == kategori
    assert panggilan == []
    with ai_store.buka(ai_service.path_store()) as kon:
        assert kon.execute("SELECT COUNT(*) FROM ledger").fetchone()[0] == 0


def test_fitur_lain_tidak_berubah_kategori(monkeypatch):
    _siapkan_default(monkeypatch)
    def gagal():
        raise assistant_policy.GalatRespons("Teks sintetis.", kategori="respons_jawaban")
    with pytest.raises(assistant_policy.GalatRespons):
        ai_service.panggil("cerita", AKUN, gagal)
    with ai_store.buka(ai_service.path_store()) as kon:
        assert kon.execute("SELECT kategori FROM ledger").fetchone()[0] == "network_atau_provider"


def test_prompt_menyatakan_kontrak_lengkap_dan_batas():
    sistem = assistant_policy.PROMPT_SISTEM
    contoh = '{"jawaban":"Mari bahas satu langkah dulu.","draft_memori":null,"usulan_latihan":null,"butuh_klarifikasi":false}'
    assert contoh in sistem
    assistant_policy.validasi_respons(json.loads(contoh))
    for batas in ("6000", "10, 15, 20, 25, atau 30", "maksimal 8", "tanpa HTML", "boolean"):
        assert batas in sistem
