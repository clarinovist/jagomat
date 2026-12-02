"""Konteks anak/sesi Pendamping harus minimum, eksplisit, dan tetap dimiliki."""

from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
import sqlite3
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import assistant_context  # noqa: E402
import assistant_schema  # noqa: E402
import assistant_policy  # noqa: E402
import assistant_service  # noqa: E402
import assistant_store  # noqa: E402
import database  # noqa: E402
import question_views  # noqa: E402

from test_assistant_runtime import ProviderPalsu  # noqa: E402

AKUN = "akun_" + "a" * 32


@pytest.fixture()
def db(tmp_path):
    path = tmp_path / "latihan.db"
    database.siapkan(path)
    return path


@pytest.fixture()
def privat(tmp_path):
    path = tmp_path / "pendamping.db"
    assistant_schema.siapkan(path)
    return path




def test_konteks_soal_minimum_dari_snapshot_yang_sama(db):
    with database.buka(db) as kon:
        siswa = database.tambah_siswa(kon, "Anak Sintetis", "P3", pemilik="ortu")
        sesi = database.buat_sesi(kon, siswa, seed=42)
        sumber = database.isi_sesi(kon, sesi)[0]
        hasil = assistant_context.konteks_soal(kon, sesi, 1, pemilik="ortu")
        penyajian = question_views.penyajian_dari_baris(sumber)
        soal = question_views.soal_dari_baris(sumber)

    assert hasil.resource_id == f"{sesi}:1"
    assert hasil.versi == penyajian.fingerprint_penyajian
    assert hasil.muatan["teks_soal"] == penyajian.teks_soal
    assert hasil.muatan["kunci"] == soal.kunci
    assert hasil.muatan["pembahasan"] == soal.pembahasan
    assert set(hasil.muatan) == {
        "jenis", "nomor", "template_id", "level", "teks_soal",
        "descriptor", "kunci", "pembahasan", "fingerprint_penyajian",
    }
    mentah = json.dumps(hasil.muatan)
    for terlarang in ("Anak Sintetis", "jawaban_anak", "diagnosis", "malrule", "catatan"):
        assert terlarang not in mentah


def test_konteks_soal_asing_dan_hilang_identik(db):
    with database.buka(db) as kon:
        siswa = database.tambah_siswa(kon, "Anak A", pemilik="ortu-a")
        sesi = database.buat_sesi(kon, siswa, seed=42)
        assert assistant_context.konteks_soal(kon, sesi, 1, pemilik="ortu-b") is None
        assert assistant_context.konteks_soal(kon, 999999, 1, pemilik="ortu-b") is None
        assert assistant_context.konteks_sesi(kon, sesi, pemilik="ortu-b") is None
        assert assistant_context.konteks_sesi(kon, 999999, pemilik="ortu-b") is None


def test_snapshot_rusak_tidak_fallback_ke_soal_baru(db, monkeypatch):
    with database.buka(db) as kon:
        siswa = database.tambah_siswa(kon, "Anak A", pemilik="ortu")
        sesi = database.buat_sesi(kon, siswa, seed=42)
        kon.execute(
            "UPDATE sesi_soal SET penyajian_json = '{rusak' WHERE sesi_id = ? AND nomor = 1",
            (sesi,),
        )
        monkeypatch.setitem(
            question_views.REGISTRI,
            "deret_aritmetika",
            lambda **_: pytest.fail("snapshot rusak tidak boleh regenerate"),
        )
        with pytest.raises(ValueError, match="snapshot"):
            assistant_context.konteks_soal(kon, sesi, 1, pemilik="ortu")


def test_ringkasan_anak_netral_tanpa_nama_atau_kode(db):
    with database.buka(db) as kon:
        siswa = database.tambah_siswa(kon, "Nama Tidak Boleh Keluar", "P4", pemilik="ortu")
        hasil = assistant_context.konteks_anak(kon, siswa, pemilik="ortu")
    assert hasil.resource_id == str(siswa)
    assert set(hasil.muatan) == {"jenis", "level", "tahap", "tersedia_pada", "posisi", "target", "tinjauan"}
    mentah = json.dumps(hasil.muatan)
    assert "Nama Tidak Boleh Keluar" not in mentah
    assert not any(kode in hasil.muatan["tahap"] for kode in ("K", "B", "H", "E", "N", "T"))










def _chat_konteks(kon, resource_id="1"):
    konteks = assistant_context.KonteksPendamping(
        jenis="anak", resource_id=resource_id, versi="v1",
        kategori="ringkasan_netral", muatan={"jenis": "ringkasan_anak", "level": "P3"},
    )
    izin = assistant_store.beri_persetujuan_konteks(
        kon, AKUN, jenis=konteks.jenis, resource_id=konteks.resource_id,
        resource_version=konteks.versi, kategori=konteks.kategori, sekarang=100,
    )
    chat = assistant_store.buat_chat(
        kon, AKUN, "aktif", sekarang=100,
        context_kind=konteks.jenis, context_id=konteks.resource_id,
        context_version=izin.versi, context_resource_version=konteks.versi,
        context_category=konteks.kategori,
    )
    return chat, konteks, izin


def _izin_provider(kon):
    assistant_store.beri_persetujuan(
        kon, AKUN, policy_version=assistant_policy.VERSI_KEBIJAKAN,
        provider_id=assistant_policy.PROVIDER_ID, kategori="chat_umum", sekarang=100,
    )










