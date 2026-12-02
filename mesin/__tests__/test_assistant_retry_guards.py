"""Retry harus terikat chat asal dan tidak menghasilkan histori hantu."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sqlite3
import sys
import threading

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import assistant_client
import assistant_policy
import assistant_schema
import assistant_service
import assistant_store
import auth
from test_assistant_runtime import ProviderPalsu, _consent, _token_guru, server

AKUN = "akun_" + "a" * 32


@pytest.fixture()
def privat(tmp_path):
    path = tmp_path / "privat.db"
    assistant_schema.siapkan(path)
    with assistant_schema.buka(path) as kon:
        assistant_store.beri_persetujuan(
            kon, AKUN, policy_version=assistant_policy.VERSI_KEBIJAKAN,
            provider_id=assistant_policy.PROVIDER_ID, kategori="chat_umum", sekarang=100,
        )
    return path


def _kirim(kon, chat_id, provider, teks="Pertanyaan pertama.", request_id="req_retry_asal"):
    return assistant_service.kirim_pesan(
        kon, AKUN, chat_id, teks, request_id=request_id,
        panggil_provider=provider, sekarang=101,
    )










def _chat_awal(kon, provider, mode="aktif", request_id="req_awal_identik"):
    return assistant_service.mulai_chat_dan_kirim(
        kon, AKUN, mode, "Pertanyaan pertama.", request_id=request_id,
        panggil_provider=provider, sekarang=101,
    )














def _snapshot_privat():
    # siapkan() HTTP menjalankan PRAGMA user_version; header SQLite bisa berubah
    # tanpa mutasi resource. Bandingkan SELURUH schema/isi, bukan header fisik.
    with assistant_schema.buka() as kon:
        return tuple(kon.iterdump())


def _post(server, token, jalur, data):
    return server.minta(jalur, cookie=token, data=data, headers={
        "Origin": server.alamat, "Sec-Fetch-Site": "same-origin",
    })




