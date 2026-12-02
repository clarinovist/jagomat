"""Kendali chat/izin lokal tanpa provider; fixture sintetis saja."""
import re

import pytest

import assistant_manage as manage
import assistant_policy as policy
import assistant_schema as schema
import assistant_service as service
import assistant_store as store
import auth
import database
import sessions
from http_test_kit import ServerUji, SANDI_GURU
from test_assistant_runtime import _token_guru, ProviderPalsu


@pytest.fixture()
def server(tmp_path, monkeypatch, request):
    monkeypatch.setenv('PENDAMPING_AKTIF', '0')
    monkeypatch.delenv('DEEPSEEK_API_KEY', raising=False)
    monkeypatch.setattr(schema, 'BAWAAN', tmp_path/'pendamping.db')
    s = ServerUji(tmp_path, monkeypatch)
    request.addfinalizer(s.berhenti)
    s.token = _token_guru(s)
    s.akun = auth.cari_akun('guru')['id_akun']
    schema.siapkan()
    with s.buka() as data:
        anak = database.tambah_siswa(data, 'Anak Sintetis', pemilik='guru')
        asing = database.tambah_siswa(data, 'Sumber Asing', pemilik='lain')
    with schema.buka() as kon:
        for _ in range(2):
            store.beri_persetujuan(kon,s.akun,policy_version=policy.VERSI_KEBIJAKAN,provider_id='deepseek',kategori='chat_umum',sekarang=100)
        konteks = store.beri_persetujuan_konteks(kon,s.akun,jenis='anak',resource_id=str(anak),resource_version='snapshot',kategori='ringkasan_netral',sekarang=100)
        s.chat = store.buat_chat(kon,s.akun,'aktif',sekarang=101,context_kind='anak',context_id=str(anak),context_version=konteks.versi,context_resource_version='snapshot',context_category='ringkasan_netral')
        store.tambah_pesan(kon,s.akun,s.chat.id,'pengguna','Isi privat sintetis jangan tampilkan.',request_id='req_awal',sekarang=102)
        s.umum=store.buat_chat(kon,s.akun,'aktif',sekarang=100)
        s.foreign=store.buat_chat(kon,'akun_'+'b'*32,'aktif',sekarang=100)
        izin_asing=store.beri_persetujuan_konteks(kon,s.akun,jenis='anak',resource_id=str(asing),resource_version='snapshot',kategori='ringkasan_netral',sekarang=100)
        s.sumber_asing=store.buat_chat(kon,s.akun,'aktif',sekarang=100,context_kind='anak',context_id=str(asing),context_version=izin_asing.versi,context_resource_version='snapshot',context_category='ringkasan_netral')
    def tidak_boleh(*a,**kw):pytest.fail('Kontrol lokal tidak boleh mengakses provider/entitlement')
    monkeypatch.setattr(service,'panggil_provider_default',tidak_boleh)
    monkeypatch.setattr(service,'tersedia',tidak_boleh)
    s.origin={'Origin':s.alamat,'Sec-Fetch-Site':'same-origin'}
    yield s


def form(server,path):
    code,body,head=server.minta(path,cookie=server.token)
    assert code==200
    return re.search(r'name="versi" value="([0-9]+)"',body).group(1)
























