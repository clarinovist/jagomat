"""Regresi Pendamping: fakta aplikasi minimum, versi dan empat tab native."""
import json
import re

import assistant_components
import assistant_http
import assistant_policy
import assistant_schema
import assistant_service
import assistant_store
import auth
import profile_history

import pytest

import assistant_context
import assistant_inline
import database
from test_assistant_inline_http import server, _token_guru, _origin


def test_ringkasan_memilih_antrean_otoritatif_dan_tidak_mengirim_identitas(server):
    anak, sesi, asing, sesi_asing = server.ids_inline
    with server.buka() as kon:
        konteks = assistant_context.konteks_anak(kon, anak, pemilik='guru')
        assert konteks.muatan['tinjauan']['sesi'] == [
            {'alias': 'Sesi A', 'jumlah_soal': 2, 'status': 'perlu_ditinjau'}]
        assert konteks.tautan_sesi == (('Sesi A', sesi),)
        assert konteks.muatan['posisi']['total'] == 6
        assert set(konteks.muatan) == {'jenis', 'level', 'tahap', 'tersedia_pada', 'posisi', 'target', 'tinjauan'}
        assert set(konteks.muatan['target']) == {'total', 'dipelajari', 'terbukti', 'perlu_cek', 'belum_dinilai'}
        assert set(konteks.muatan['tinjauan']) == {'urutan', 'sesi'}
        assert assistant_context.konteks_anak(kon, asing, pemilik='guru') is None
    mentah = json.dumps(konteks.muatan)
    for terlarang in ('Anak Inline', 'Asing', 'siswa_id', 'sesi_id', 'jawaban', 'diagnosis', 'catatan', 'pemilik'):
        assert terlarang not in mentah


def test_versi_berubah_saat_sesi_dikirim_dan_dibatalkan(server):
    anak = server.ids_inline[0]
    with server.buka() as kon:
        sesi = database.buat_sesi(kon, anak, seed=47, jumlah_soal=2)
        awal = assistant_context.konteks_anak(kon, anak, pemilik='guru')
        database.tandai_selesai(kon, sesi)
        terkirim = assistant_context.konteks_anak(kon, anak, pemilik='guru')
        assert terkirim.versi != awal.versi
        kon.execute("UPDATE sesi SET dibatalkan='2026-10-20 00:00:00' WHERE id=?", (sesi,))
        batal = assistant_context.konteks_anak(kon, anak, pemilik='guru')
        assert batal.versi != terkirim.versi
        assert assistant_context.versi_ringkasan_anak(kon, anak, pemilik='guru') == batal.versi




def _mulai(server, tab='rencana'):
    token = _token_guru(server)
    anak = server.ids_inline[0]
    dasar = {'inline_host': 'anak', 'inline_host_id': str(anak), 'inline_posisi': tab}
    kode, isi, _ = server.minta('/pendamping/inline/persetujuan', cookie=token,
        data={**dasar, 'kebijakan': assistant_policy.VERSI_KEBIJAKAN, 'setuju': '1'}, headers=_origin(server))
    assert kode == 200
    versi = re.search(r'name="resource_version" value="([0-9a-f]+)"', isi).group(1)
    kode, isi, _ = server.minta('/pendamping/inline/mulai', cookie=token,
        data={**dasar, 'resource_version': versi, 'kategori': 'ringkasan_netral',
              'mode_chat': 'aktif', 'request_id': 'buka_regresi_pendamping', 'setuju_konteks': '1'}, headers=_origin(server))
    assert kode == 200
    chat = re.search(r'name="chat" value="(chat_[0-9a-f]{32})"', isi).group(1)
    return token, dasar, chat, isi




def test_antrean_memakai_konfirmasi_aktif_terlama_batas_tiga(server):
    anak, sesi = server.ids_inline[:2]
    with server.buka() as kon:
        kon.execute("UPDATE sesi SET tanggal='2026-01-01',dikonfirmasi_guru='2026-01-02' WHERE id=?", (sesi,))
        ids = [sesi]
        for i in range(5):
            baru = database.buat_sesi(kon, anak, seed=70+i, jumlah_soal=1)
            kon.execute('UPDATE sesi SET tanggal=? WHERE id=?', (f'2026-01-0{2+i}', baru))
            database.tandai_selesai(kon, baru)
            ids.append(baru)
        butir = database.isi_sesi(kon, ids[1])[0]['sesi_soal_id']
        database.konfirmasi_hasil(kon, ids[1], guru='guru', dilewati={butir})
        database.batalkan_sesi(kon, ids[2], 'Sintetis')
        kon.execute('UPDATE sesi SET selesai=NULL WHERE id=?', (ids[3],))
        assert [r['id'] for r in profile_history.metadata_tinjauan(kon, anak)] == [ids[0], ids[4], ids[5]]
        kon.execute("UPDATE sesi SET fingerprint_konfirmasi='usang' WHERE id=?", (ids[1],))
        assert [r['id'] for r in profile_history.metadata_tinjauan(kon, anak)] == [ids[0], ids[1], ids[4]]


def test_binding_alias_berubah_meski_payload_sama(server):
    anak, sesi = server.ids_inline[:2]
    with server.buka() as kon:
        berikut = database.buat_sesi(kon, anak, seed=60, jumlah_soal=2)
        kon.execute("UPDATE sesi SET tanggal='2026-01-01' WHERE id=?", (sesi,))
        awal = assistant_context.konteks_anak(kon, anak, pemilik='guru')
        kon.execute('UPDATE sesi SET selesai=NULL WHERE id=?', (sesi,))
        database.tandai_selesai(kon, berikut)
        akhir = assistant_context.konteks_anak(kon, anak, pemilik='guru')
        assert awal.muatan == akhir.muatan
        assert awal.versi != akhir.versi






def test_tautan_bukan_dari_teks_model_dan_stale_tanpa_alias():
    from types import SimpleNamespace
    chat = SimpleNamespace(id='chat_' + 'a'*32, mode_memori='aktif')
    pesan = SimpleNamespace(peran='asisten', teks='Sesi Z https://asing.invalid/sesi/99', request_id='req_sintetis')
    konteks = assistant_context.KonteksPendamping('anak', '7', 'v2', 'ringkasan_netral', {}, (('Sesi A', 8),))
    panel = assistant_components.panel_chat(assistant_inline.tujuan_anak(7), chat, (pesan,), (),
        sumber={}, konteks=konteks, hanya_baca=True)
    assert 'href="https://asing' not in panel
    assert 'href="/sesi/8"' not in panel
