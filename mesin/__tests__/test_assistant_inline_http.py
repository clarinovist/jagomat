"""HTTP nyata host Pendamping inline: principal, draft, header, dan side effect."""

from pathlib import Path
import re
import sqlite3
import sys
import urllib.parse
import urllib.request

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import assistant_policy
import assistant_schema
import assistant_service
import assistant_store
import auth
import database
import sessions
from http_test_kit import ServerUji
from test_assistant_runtime import ProviderPalsu, _token_guru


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
        anak = database.tambah_siswa(kon, "Anak Inline", "P3", pemilik="guru")
        sesi = database.buat_sesi(kon, anak, seed=42, jumlah_soal=2)
        asing = database.tambah_siswa(kon, "Asing", "P3", pemilik="ortu-b")
        sesi_asing = database.buat_sesi(kon, asing, seed=43, jumlah_soal=2)
        database.tandai_selesai(kon, sesi)
    s.ids_inline = (anak, sesi, asing, sesi_asing)
    s.provider = palsu
    yield s
    s.berhenti()


def _origin(server):
    return {"Origin": server.alamat, "Sec-Fetch-Site": "same-origin"}


def _privat(header):
    assert header["Cache-Control"] == "no-store"
    assert header["Referrer-Policy"] == "no-referrer"
    assert header["X-Robots-Tag"] == "noindex, nofollow"
    assert header["X-Frame-Options"] == "DENY"
    assert "default-src 'none'" in header["Content-Security-Policy"]


def _draf(server, sesi):
    with server.buka() as kon:
        ids = [b["sesi_soal_id"] for b in database.isi_sesi(kon, sesi)]
    data = {"hadir_sertakan_pemetaan": "1"}
    nilai = (("", "K", "Baris satu\nbaris dua", "ragu", False, True),
             ("42", "benar", "Cara kedua", "bisa_menjelaskan", True, False))
    for sid, (jwb, kode, cara, paham, lewati, belum) in zip(ids, nilai):
        data.update({f"jwb_{sid}": jwb, f"kode_{sid}": kode, f"cara_{sid}": cara,
                     f"cek_pemahaman_{sid}": paham, f"hadir_dilewati_{sid}": "1",
                     f"hadir_belum_{sid}": "1"})
        if lewati: data[f"dilewati_{sid}"] = "1"
        if belum: data[f"belum_{sid}"] = "1"
    return ids, data




def test_query_host_existing_tetap_diterima_dan_query_bantuan_tetap_strict(server):
    token = _token_guru(server)
    anak, sesi, _, _ = server.ids_inline
    kode, isi, _ = server.minta(f"/anak/{anak}?pesan=Berhasil&sorot={sesi}", cookie=token)
    assert kode == 200 and f'id="sesi-{sesi}"' in isi  # panel: pesan hanya lewat kode dikenal, teks bebas diabaikan
    assert "Berhasil" not in isi
    assert server.minta(f"/anak/{anak}?bantuan=rencana&asing=1", cookie=token)[0] == 404












def test_resource_asing_hilang_404_identik_tanpa_stamp_direview(server):
    token = _token_guru(server)
    _, _, _, sesi_asing = server.ids_inline
    with server.buka() as kon:
        sebelum = kon.execute("SELECT direview FROM sesi WHERE id=?", (sesi_asing,)).fetchone()[0]
    a = server.minta(f"/sesi/{sesi_asing}?bantuan=soal&nomor=1", cookie=token)
    b = server.minta("/sesi/999999?bantuan=soal&nomor=1", cookie=token)
    assert a[0] == b[0] == 404
    assert a[1] == b[1]
    with server.buka() as kon:
        assert kon.execute("SELECT direview FROM sesi WHERE id=?", (sesi_asing,)).fetchone()[0] == sebelum
    assert server.provider.panggilan == []
















def _post_multi(server, token, aksi, data, *, fragment=False):
    req = urllib.request.Request(
        server.alamat + '/pendamping/inline/' + aksi,
        data=urllib.parse.urlencode(data, doseq=True).encode(),
        headers={'Content-Type': 'application/x-www-form-urlencoded',
                 'Cookie': f'osn_sesi={token}', **_origin(server),
                 **({'X-Pendamping-Panel': 'fragment'} if fragment else {})},
    )
    try:
        respons = urllib.request.urlopen(req, timeout=10)
    except urllib.error.HTTPError as galat:
        respons = galat
    with respons:
        return respons.status, respons.read().decode()






def test_pilih_sumber_nomor_hilang_asing_sama_404_tanpa_store(server):
    token = _token_guru(server)
    _, sesi, _, sesi_asing = server.ids_inline
    hasil = []
    with server.buka() as kon:
        sebelum = tuple(kon.iterdump())
    for sid, nomor in ((sesi, '999'), (sesi_asing, '1'), (999999, '1')):
        hasil.append(_post_multi(server, token, 'pilih-sumber', {
            'inline_host': 'sesi', 'inline_host_id': str(sid),
            'inline_posisi': 'sesi', 'pilih_nomor': nomor,
        }, fragment=True))
    assert all(h == hasil[0] for h in hasil)
    assert hasil[0][0] == 404
    assert not assistant_schema.BAWAAN.exists()
    assert server.provider.panggilan == []
    with server.buka() as kon:
        assert tuple(kon.iterdump()) == sebelum


@pytest.mark.parametrize('tambahan', [{'setuju': ['1', '1']}, {'asing': 'x' * 110001}])
def test_payload_ganda_atau_terlalu_besar_tidak_memberi_consent(server, tambahan):
    token = _token_guru(server)
    kode, _ = _post_multi(server, token, 'persetujuan', {
        'inline_host': 'anak', 'inline_host_id': str(server.ids_inline[0]),
        'inline_posisi': 'latihan', 'kebijakan': assistant_policy.VERSI_KEBIJAKAN,
        'setuju': '1', **tambahan,
    })
    assert kode in (404, 413)
    assert not assistant_schema.BAWAAN.exists()
    assert server.provider.panggilan == []






















