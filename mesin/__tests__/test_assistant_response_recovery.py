"""Regresi respons terpotong dan pemulihan Pendamping dengan data sintetis."""

import json
import re
import sqlite3
from pathlib import Path

import pytest

import ai_errors
import ai_policy
import ai_service
import ai_store
import assistant_browser
import assistant_client
import assistant_schema
import assistant_service
from test_assistant_browser import mulai
from test_assistant_errors import _transport
from test_assistant_inline_http import server, _origin


_PANGGIL_DEFAULT = assistant_service.panggil_provider_default


def test_transport_mematikan_thinking_tanpa_menaikkan_batas(monkeypatch):
    panggilan = _transport(monkeypatch)
    assistant_client.kirim(
        assistant_client.Konfigurasi("https://contoh.invalid", "sintetis", "deepseek-flash"), []
    )
    muatan = json.loads(panggilan[0].data)
    assert muatan.get("thinking") == {"type": "disabled"}
    assert muatan["max_tokens"] == ai_policy.profil("pendamping").max_output == 1200
    assert muatan["response_format"] == {"type": "json_object"}
    assert ai_policy.profil("pendamping").timeout == 25
    assert ai_policy.profil("pendamping").reservasi_micro_usd == 15000
    assert len(panggilan) == 1


def test_truncation_punya_penjelasan_tersendiri_bukan_json_rusak():
    pesan = ai_errors.pesan_pendamping("respons_terpotong")
    assert "terpotong" in pesan
    assert "tidak ditampilkan" in pesan
    assert pesan != ai_errors.pesan_pendamping("respons_json")


def _gagalkan(server, monkeypatch):
    token, data, _, _ = mulai(server)
    monkeypatch.setattr(assistant_service, "panggil_provider_default", _PANGGIL_DEFAULT)
    panggilan = _transport(monkeypatch, akhir="length")
    kode, isi, _ = server.minta(
        "/pendamping/inline/pesan", cookie=token, headers=_origin(server),
        data={**data, "pesan": "Jelaskan contoh pola sintetis."},
    )
    assert kode == 409
    return token, data, isi, panggilan


def _jalur(server, data):
    return f'/anak/{server.ids_inline[0]}?bantuan=rencana&chat={data["chat"]}'








def _catat_ledger(*, akun="akun_sintetis", fitur="pendamping", status="tak_pasti", kategori="respons_terpotong"):
    with ai_store.buka(ai_service.path_store()) as kon:
        kon.execute(
            """INSERT INTO ledger(operasi_id,fitur,bucket_akun,revisi,model,status,
                   reservation,kategori,periode_hari,periode_bulan,dibuat)
               VALUES(?,?,?,1,'sintetis',?,15000,?,'2026-09-15','2026-09',1)""",
            ("pendamping:req_sintetis", fitur, akun, status, kategori),
        )


@pytest.mark.parametrize("ubah", [
    {"akun": "akun_lain"}, {"fitur": "cerita"}, {"status": "selesai"},
    {"kategori": "ISI_PRIVAT_SINTETIS"},
])
def test_kategori_tidak_dipinjam_dari_akun_fitur_status_atau_teks_asing(ubah):
    _catat_ledger(**ubah)
    assert ai_service.kategori_gagal_pendamping("akun_sintetis", "req_sintetis") == ""


def test_kategori_hanya_request_pemilik_yang_sesuai(monkeypatch):
    _catat_ledger()
    assert ai_service.kategori_gagal_pendamping("akun_sintetis", "req_lain") == ""
    sambung = sqlite3.connect
    koneksi = []
    def periksa(*args, **kwargs):
        assert args[0].endswith("?mode=ro") and kwargs["uri"] is True
        kon = sambung(*args, **kwargs)
        koneksi.append(kon)
        return kon
    monkeypatch.setattr(sqlite3, "connect", periksa)
    assert ai_service.kategori_gagal_pendamping("akun_sintetis", "req_sintetis") == "respons_terpotong"
    with pytest.raises(sqlite3.ProgrammingError):
        koneksi[0].execute("SELECT 1")


@pytest.mark.parametrize("jenis", ["hilang", "rusak", "tanpa_tabel"])
def test_metadata_tidak_tersedia_tidak_membuat_db_dan_fallback(tmp_path, monkeypatch, jenis):
    path = tmp_path / "metadata.db"
    if jenis == "rusak":
        path.write_bytes(b"bukan sqlite")
    elif jenis == "tanpa_tabel":
        sqlite3.connect(path).close()
    sebelum = path.read_bytes() if path.exists() else None
    monkeypatch.setenv("AI_BERKAS_DB", str(path))
    assert ai_service.kategori_gagal_pendamping("akun_sintetis", "req_sintetis") == ""
    assert (path.read_bytes() if path.exists() else None) == sebelum










def test_browser_tidak_mengklaim_pesan_belum_sampai_server():
    assert "Pesan belum terkirim" not in assistant_browser.SKRIP_CHAT
    assert "Balasan belum tersedia" in assistant_browser.SKRIP_CHAT
    assert "tidak ada pengiriman ulang otomatis" in assistant_browser.SKRIP_CHAT
