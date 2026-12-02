"""Isolasi chat privat antar akun: lihat, kirim, hapus, dan cabut izin.

Akun B tidak boleh membaca atau mengubah resource chat akun A. Penolakan
harus identik dengan resource yang tidak ada (404 pada jalur aktif, 410 pada
adapter form lama), bukan 403, sehingga tidak menjadi oracle keberadaan chat:
tanpa baris ditulis, tanpa chat terhapus, dan tanpa memanggil provider.
Cabut izin milik B juga tidak boleh menyentuh izin/chat milik A.

Fixture sintetis; tidak memakai data anak nyata.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import assistant_context
import assistant_schema
import assistant_service
import assistant_store
import auth
import database
import sessions
from http_test_kit import ServerUji
from test_assistant_runtime import ProviderPalsu, _consent, _token_guru

AKUN_B = "ortu-b-isolasi"
CHAT_ID_HILANG = "chat_" + "f" * 32
CHAT_HILANG = "/pendamping/chat/" + CHAT_ID_HILANG
PESAN_A = "Isi privat sintetis akun A."
PESAN_B = "Pesan sintetis akun B."


def _origin(server):
    return {"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"}


def _dump(server):
    with assistant_schema.buka() as kon:
        pendamping = tuple(kon.iterdump())
    with server.buka() as kon:
        data = tuple(kon.iterdump())
    return pendamping, data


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
    with s.buka() as kon:
        s.anak = database.tambah_siswa(kon, "Anak Privat", "P3", pemilik="guru")
        s.anak_b = database.tambah_siswa(kon, "Anak B", "P3", pemilik=AKUN_B)
        s.versi_anak = assistant_context.versi_resource(
            kon, "anak", str(s.anak), pemilik="guru"
        )
    auth.tambah_akun(AKUN_B, "sandi-ortu-b-isolasi-123", "guru")
    akun_a = auth.cari_akun("guru")
    akun_b = auth.cari_akun(AKUN_B)
    s.akun_a = akun_a["id_akun"]
    s.akun_b = akun_b["id_akun"]
    s.token_a = _token_guru(s)
    s.token_b = sessions.buat(
        AKUN_B, "guru", id_akun=s.akun_b, revisi_auth=akun_b["revisi_auth"]
    )
    for token in (s.token_a, s.token_b):
        # Server uji mengikuti redirect; 200 berarti halaman tujuan berhasil.
        kode, _, _ = _consent(s, token)
        assert kode == 200
    with assistant_schema.buka() as kon:
        izin = assistant_store.beri_persetujuan_konteks(
            kon, s.akun_a, jenis="anak", resource_id=str(s.anak),
            resource_version=s.versi_anak, kategori="ringkasan_netral",
            sekarang=100,
        )
        s.chat = assistant_store.buat_chat(
            kon, s.akun_a, "aktif", sekarang=101,
            context_kind="anak", context_id=str(s.anak),
            context_version=izin.versi,
            context_resource_version=s.versi_anak,
            context_category="ringkasan_netral",
        )
        assistant_store.tambah_pesan(
            kon, s.akun_a, s.chat.id, "pengguna", PESAN_A,
            request_id="req_pemilik_awal", sekarang=102,
        )
        kon.commit()
    s.provider = palsu
    yield s
    s.berhenti()










