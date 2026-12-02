"""Regresi bukti tinjauan dan transaksi dua DB; seluruh data sintetis."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import shutil
import sqlite3
import threading
from pathlib import Path
import html
import re
import urllib.parse
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import assistant_actions
import assistant_context
import assistant_policy
import assistant_schema
import assistant_store
import database
import auth
from test_assistant_actions import (
    USULAN_SAH, _buat_usulan_http, _origin, server,
)
from test_admin_backup import _portable


@pytest.fixture()
def kasus(tmp_path, monkeypatch):
    data = tmp_path / "belajar.db"
    privat = tmp_path / "pendamping.db"
    database.siapkan(data)
    assistant_schema.siapkan(privat)
    monkeypatch.setattr(database, "BAWAAN", data)
    monkeypatch.setattr(assistant_schema, "BAWAAN", privat)
    akun = "akun_" + "a" * 32
    with database.buka() as kon:
        anak = database.tambah_siswa(kon, "Anak Sintetis", "P3", pemilik="guru")
        sumber = database.buat_sesi_dari_urutan(
            kon, anak, 7, ("deret_aritmetika",), level="P3"
        )
        versi = assistant_context.versi_resource(
            kon, "sesi", str(sumber), pemilik="guru"
        )
    with assistant_schema.buka() as kon:
        assistant_store.beri_persetujuan(
            kon, akun, policy_version=assistant_policy.VERSI_KEBIJAKAN,
            provider_id=assistant_policy.PROVIDER_ID, kategori="chat_umum",
            sekarang=100,
        )
        izin = assistant_store.beri_persetujuan_konteks(
            kon, akun, jenis="sesi", resource_id=str(sumber),
            resource_version=versi, kategori="ringkasan_netral", sekarang=100,
        )
        chat = assistant_store.buat_chat(
            kon, akun, "aktif", sekarang=100, context_kind="sesi",
            context_id=str(sumber), context_version=izin.versi,
            context_resource_version=versi, context_category=izin.kategori,
        )
        operasi = assistant_store.mulai_operasi(
            kon, akun, chat.id, "req_sintetis_usulan", consent_version=1,
            memory_version=0, context_version=izin.versi, sekarang=100,
        )
        kon.execute("UPDATE operasi SET status = 'selesai', selesai = 100")
        import json
        sah = assistant_actions.validasi_usulan(USULAN_SAH)
        usulan = assistant_store.simpan_usulan(
            kon, akun, chat.id, operasi.request_id,
            payload_json=json.dumps(sah.ke_dict()),
            hash_usulan=assistant_actions.hash_usulan(sah),
            chat_version=chat.versi, consent_version=1,
            context_version=izin.versi, context_resource_version=versi,
            sekarang=100,
        )
    return {"akun": akun, "anak": anak, "sumber": sumber, "usulan": usulan,
            "chat": chat, "privat": privat, "data": data}


def _tinjau(kasus):
    with assistant_schema.buka() as kon:
        return assistant_actions.tinjau_usulan(
            kon, kasus["akun"], "guru", kasus["usulan"].id, sekarang=101
        )


def _konfirmasi(kasus, token, **ubah):
    parameter = {
        "versi": kasus["usulan"].versi,
        "hash_diharapkan": kasus["usulan"].hash_usulan,
        "request_id": token,
        "sekarang": 102,
    }
    parameter.update(ubah)
    with assistant_schema.buka() as kon:
        return assistant_actions.konfirmasi_dan_buat_sesi(
            kon, kasus["akun"], "guru", kasus["usulan"].id, **parameter
        )


def _jumlah_sesi():
    with database.buka() as kon:
        return kon.execute("SELECT COUNT(*) FROM sesi").fetchone()[0]










def _ambil_hasil(kasus):
    with assistant_schema.buka() as kon:
        return assistant_actions.ambil_hasil_usulan(
            kon, kasus["akun"], "guru", kasus["usulan"].id
        )






































def _form_review(server, cookie, usulan_id):
    kode, isi, _ = server.minta(f"/pendamping/usulan/{usulan_id}", cookie=cookie)
    assert kode == 200
    cocok = re.search(
        r'name="data_aksi" value="([^"]+)"[^>]+formaction="/pendamping/inline/konfirmasi-usulan"',
        isi,
    )
    if cocok:
        data = dict(urllib.parse.parse_qsl(html.unescape(cocok.group(1))))
        return {
            "versi": data["versi_usulan"], "hash": data["hash_usulan"],
            "request_id": data["request_id"],
        }
    nama_baru = {
        "versi": "versi_usulan", "hash": "hash_usulan",
        "request_id": "request_id",
    }
    return {
        lama: re.search(
            r'name="' + baru + r'" value="([^"]+)"', isi
        ).group(1)
        for lama, baru in nama_baru.items()
    }






