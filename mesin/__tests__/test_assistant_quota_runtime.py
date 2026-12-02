"""Writer kuota runtime Pendamping: urutan provider, simpan, dan rekonsiliasi."""
import pytest

import assistant_client
import assistant_entitlement_runtime as runtime
import assistant_policy
import assistant_schema
import assistant_service
import assistant_store

AKUN = "akun_" + "a" * 32
RESPONS = {
    "jawaban": "Jawaban sintetis.", "draft_memori": None,
    "usulan_latihan": None, "butuh_klarifikasi": False,
}


def _chat(path):
    assistant_schema.siapkan(path)
    kon = assistant_schema.buka(path)
    assistant_store.beri_persetujuan(
        kon, AKUN, policy_version=assistant_policy.VERSI_KEBIJAKAN,
        provider_id=assistant_policy.PROVIDER_ID, kategori="chat_umum", sekarang=1,
    )
    chat = assistant_store.buat_chat(kon, AKUN, "tanpa_memori", sekarang=1)
    kon.commit()
    return kon, chat


def test_runtime_off_reservasi_finalisasi_tanpa_io(monkeypatch):
    monkeypatch.delenv("PENDAMPING_ENTITLEMENT_AKTIF", raising=False)
    assert runtime.reservasi(
        AKUN, fitur="balasan_pendamping", identitas="req_sintetis", sekarang=1,
    ) is None
    runtime.finalisasi(None, sekarang=2)
    runtime.tandai_unknown(None, sekarang=2)








def test_runtime_operasi_id_tidak_menyimpan_teks_request():
    oid = runtime.operasi_id(
        AKUN, "balasan_pendamping", "req_teks_yang_tidak_boleh_tersimpan",
    )
    assert oid.startswith("kuota_") and len(oid) == 38
    assert "teks" not in oid and "req_" not in oid
