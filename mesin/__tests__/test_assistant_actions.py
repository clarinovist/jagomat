"""Usulan latihan Pendamping: allow-list, tinjau, konfirmasi, dan idempotensi."""

from __future__ import annotations

import html
import json
import urllib.parse
from pathlib import Path
import re
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import assistant_actions  # noqa: E402
import assistant_policy  # noqa: E402
import assistant_schema  # noqa: E402
import assistant_service  # noqa: E402
import assistant_store  # noqa: E402
import auth  # noqa: E402
import database  # noqa: E402
import sessions  # noqa: E402
from http_test_kit import ServerUji  # noqa: E402
from test_assistant_runtime import ProviderPalsu, _consent, _token_guru  # noqa: E402


USULAN_SAH = {
    "topik_id": "pola-bilangan",
    "template_ids": ["deret_aritmetika"],
    "level": "P3",
    "jumlah_soal": 10,
}


def _origin(server):
    return {"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"}


def _field_tinjau(isi):
    cocok = re.search(
        r'name="data_aksi" value="([^"]+)"[^>]+formaction="/pendamping/inline/konfirmasi-usulan"',
        isi,
    )
    if cocok:
        return dict(urllib.parse.parse_qsl(html.unescape(cocok.group(1))))
    return {
        nama: re.search(r'name="' + nama + r'" value="([^"]+)"', isi).group(1)
        for nama in ("usulan", "versi_usulan", "hash_usulan", "request_id")
    }


@pytest.fixture()
def server(tmp_path, monkeypatch):
    monkeypatch.setenv("PENDAMPING_AKTIF", "1")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "kunci-sintetis")
    monkeypatch.setenv("DEEPSEEK_MODEL", "deepseek-flash")
    monkeypatch.setattr(sessions, "BERKAS_SESI", tmp_path / "sesi.json")
    monkeypatch.setattr(assistant_schema, "BAWAAN", tmp_path / "pendamping.db")
    provider = ProviderPalsu({
        "jawaban": "Saya sudah menyiapkan usulan untuk ditinjau.",
        "draft_memori": None,
        "usulan_latihan": USULAN_SAH,
        "butuh_klarifikasi": False,
    })
    monkeypatch.setattr(assistant_service, "panggil_provider_default", provider)
    s = ServerUji(tmp_path, monkeypatch)
    with s.buka() as kon:
        s.anak = database.tambah_siswa(
            kon, "Anak Usulan", "P3", pemilik="guru"
        )
    s.provider = provider
    yield s
    s.berhenti()


def _buat_usulan_http(server):
    token = _token_guru(server)
    _consent(server, token)
    _, pilih, _ = server.minta(
        f"/pendamping/konteks/anak/{server.anak}", cookie=token
    )
    versi = re.search(
        r'name="resource_version" value="([0-9a-f]+)"', pilih
    ).group(1)
    _, chat_html, _ = server.minta(
        "/pendamping/konteks/pilih",
        cookie=token,
        data={
            "jenis": "anak",
            "resource_id": str(server.anak),
            "resource_version": versi,
            "kategori": "ringkasan_netral",
            "mode": "aktif",
        },
        headers=_origin(server),
    )
    chat_id = re.search(
        r'name="chat" value="(chat_[0-9a-f]{32})"', chat_html
    ).group(1)
    request_id = re.search(
        r'name="request_id" value="([^"]+)"', chat_html
    ).group(1)
    kode, hasil, _ = server.minta(
        f"/pendamping/chat/{chat_id}/pesan",
        cookie=token,
        data={"pesan": "Tolong usulkan latihan.", "request_id": request_id},
        headers=_origin(server),
    )
    assert kode == 200
    usulan_id = re.search(
        r'(usulan_[0-9a-f]{32})', hasil
    ).group(1)
    return token, chat_id, usulan_id


def test_validator_hanya_menerima_katalog_aktual_dan_field_allow_list():
    hasil = assistant_actions.validasi_usulan(USULAN_SAH)
    assert hasil.topik_id == "pola-bilangan"
    assert hasil.template_ids == ("deret_aritmetika",)

    rusak = (
        {**USULAN_SAH, "owner": "guru"},
        {**USULAN_SAH, "topik_id": "kurikulum-baru"},
        {**USULAN_SAH, "level": "kelas-3"},
        {**USULAN_SAH, "jumlah_soal": 50},
        {**USULAN_SAH, "template_ids": ["template_buatan_ai"]},
        {**USULAN_SAH, "topik_id": "statistika"},
    )
    for data in rusak:
        with pytest.raises(assistant_actions.GalatTindakan):
            assistant_actions.validasi_usulan(data)


def test_chat_umum_tidak_boleh_menyimpan_usulan(tmp_path):
    account_id = "akun_" + "a" * 32
    path = tmp_path / "pendamping.db"
    assistant_schema.siapkan(path)
    provider = ProviderPalsu({
        "jawaban": "Ada usulan.",
        "draft_memori": None,
        "usulan_latihan": USULAN_SAH,
        "butuh_klarifikasi": False,
    })
    with assistant_schema.buka(path) as kon:
        assistant_store.beri_persetujuan(
            kon, account_id,
            policy_version=assistant_policy.VERSI_KEBIJAKAN,
            provider_id=assistant_policy.PROVIDER_ID,
            kategori="chat_umum", sekarang=100,
        )
        chat = assistant_store.buat_chat(kon, account_id, "aktif", sekarang=100)
        with pytest.raises(
            assistant_service.GalatPendamping, match="Pilih konteks"
        ):
            assistant_service.kirim_pesan(
                kon, account_id, chat.id, "Buat latihan.",
                request_id="req_usulan_umum", panggil_provider=provider,
                sekarang=101,
            )
        assert assistant_store.daftar_pesan(kon, account_id, chat.id) == ()
        assert kon.execute("SELECT COUNT(*) FROM usulan_latihan").fetchone()[0] == 0






