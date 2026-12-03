"""Satu klik awal, decline sah, stale dan replay tidak mengaktifkan ulang."""
import time
import auth
import admin_store
import database
import policy_http
import policy_store as s
import policy_schema
import sensor_http
import sensor_store
from test_admin_http_c import server,_minta,_login,SANDI_ADMIN
from test_subscription_http import FormParser
from http_test_kit import SANDI_GURU


def setup(monkeypatch):
    policy_schema.migrasikan(admin_store.BAWAAN)
    monkeypatch.setattr(sensor_http,'SIAP',True)


def test_existing_gate_decline_tidak_ditanya_lagi(server,monkeypatch):
    setup(monkeypatch)
    token=_login(server,'guru',SANDI_GURU)
    code,body,_=_minta(server,'/guru',cookie=token)
    assert code==200 and 'Satu persetujuan' in body
    form=FormParser(body).forms['/persetujuan']
    assert _minta(server,'/persetujuan',cookie=token,data={**form,'policy_aksi':'pilihan'})[0]==303
    assert 'Satu persetujuan' not in _minta(server,'/guru',cookie=token)[1]
    assert s.baca(admin_store.BAWAAN,auth.autentikasi('guru',SANDI_GURU).id_akun)['alur']==0
    assert _minta(server,'/syarat-penggunaan')[0]==200
    assert _minta(server,'/kebijakan-privasi')[0]==200


def test_stale_epoch_dan_cabut_form_ditolak(server,monkeypatch):
    setup(monkeypatch)
    token=_login(server,'guru',SANDI_GURU)
    form=FormParser(_minta(server,'/persetujuan',cookie=token)[1]).forms['/persetujuan']
    assert _minta(server,'/persetujuan',cookie=token,data={**form,'policy_aksi':'semua'})[0]==303
    p=auth.autentikasi('guru',SANDI_GURU)
    sensor_store.cabut(admin_store.BAWAAN,auth.BERKAS_SANDI,p)
    kode, gagal, _ = _minta(server,'/persetujuan',cookie=token,data={**form,'policy_aksi':'semua'})
    assert kode == 409
    assert '<a href="/persetujuan">Tinjau kembali pilihan data</a>' in gagal
    assert '<form' not in gagal
    assert sensor_store.izin(admin_store.BAWAAN,p.id_akun,sekarang=int(time.time())) is None
    fresh=FormParser(_minta(server,'/persetujuan',cookie=token)[1]).forms['/persetujuan']
    monkeypatch.setattr(s,'EPOCH','e'*32)
    assert _minta(server,'/persetujuan',cookie=token,data={**fresh,'policy_aksi':'semua'})[0]==403


def test_register_satu_form_dan_replay_tidak_menimpa(server,monkeypatch):
    import admin_registration
    setup(monkeypatch)
    admin_registration.migrasikan_profil_registrasi(database.BAWAAN)
    body=_minta(server,'/daftar')[1]
    assert '/syarat-penggunaan' in body and 'Setuju dan aktifkan semua pilihan' in body
    form=FormParser(body).forms['/daftar']
    form.update(nama='Policy-baru',sandi='policy-sandi-123',nama_anak='Sintetis',kelas_sekolah='',setuju='1',policy_aksi='semua')
    assert _minta(server,'/daftar',data=form)[0]==303
    p=auth.autentikasi('Policy-baru','policy-sandi-123')
    assert s.berlaku(s.baca(admin_store.BAWAAN,p.id_akun))
    sensor_store.cabut(admin_store.BAWAAN,auth.BERKAS_SANDI,p)
    _minta(server,'/daftar',data=form)
    assert s.baca(admin_store.BAWAAN,p.id_akun)['alur']==0


def test_cabut_sebelum_receipt_menolak_form_lama(server,monkeypatch):
    setup(monkeypatch)
    token=_login(server,'guru',SANDI_GURU)
    form=FormParser(_minta(server,'/persetujuan',cookie=token)[1]).forms['/persetujuan']
    account=FormParser(_minta(server,'/akun?section=akun',cookie=token)[1]).forms['/analitik/sensor-cabut']
    assert _minta(server,'/analitik/sensor-cabut',cookie=token,data={**account,'konfirmasi':'1'})[0]==303
    assert _minta(server,'/persetujuan',cookie=token,data={**form,'policy_aksi':'semua'})[0]==409
    row=s.baca(admin_store.BAWAAN,auth.autentikasi('guru',SANDI_GURU).id_akun)
    assert row['alur']==0 and not s.berlaku(row)


def test_policy_absent_tidak_memblokir_guru(server,monkeypatch):
    import sensor_schema
    sensor_schema.migrasikan(admin_store.BAWAAN)
    monkeypatch.setattr(sensor_http,'SIAP',True)
    token=_login(server,'guru',SANDI_GURU)
    assert 'Satu persetujuan' not in _minta(server,'/guru',cookie=token)[1]
    with admin_store.buka_baca() as c:
        assert not policy_schema.validasi(c)


def test_admin_tidak_digated_dan_post_anonim_ditolak(server,monkeypatch):
    setup(monkeypatch)
    token=_login(server,'Admin-C',SANDI_ADMIN)
    assert 'Satu persetujuan' not in _minta(server,'/admin',cookie=token)[1]
    assert _minta(server,'/persetujuan',data={})[0]==404


def test_gate_dan_persetujuan_tanpa_tautan_atau_teks_pendamping(server,monkeypatch):
    setup(monkeypatch)
    token=_login(server,'guru',SANDI_GURU)
    gate=_minta(server,'/guru',cookie=token)[1]
    tinjau=_minta(server,'/persetujuan',cookie=token)[1]
    assert 'Satu persetujuan' in gate and 'Tidak ada hak penggunaan data tanpa batas.' in gate
    assert 'Tidak ada hak penggunaan data tanpa batas.' in tinjau
    for halaman in (gate,tinjau):
        assert '/pendamping' not in halaman and 'Izin penyedia AI' not in halaman


# --- Pintu Masuk F5: tombol utama hanya menyimpan yang dicentang; Pendamping tidak lagi diizinkan -----

def _data(**k):
    return {'policy_versi': s.VERSI, 'policy_epoch': s.EPOCH, **k}


def test_tombol_utama_tanpa_centang_tidak_mengaktifkan_opsional():
    assert policy_http.pilihan(_data(policy_aksi='pilihan')) == (False, False, False)


def test_tombol_utama_hanya_yang_dicentang():
    assert policy_http.pilihan(_data(policy_aksi='pilihan', policy_alur='1')) == (True, False, False)
    assert policy_http.pilihan(_data(policy_aksi='pilihan', policy_alur='1', policy_hasil='1')) == (True, True, False)


def test_semua_dan_form_lama_tidak_pernah_mengizinkan_chat():
    assert policy_http.pilihan(_data(policy_aksi='semua')) == (True, True, False)
    lama = _data(policy_aksi='pilihan', policy_alur='1', policy_hasil='1', policy_chat='1')
    assert policy_http.pilihan(lama) == (True, True, False)


def test_gate_tombol_utama_pilihan_dan_tanpa_centang_pendamping():
    import policy_pages
    h = policy_pages.bidang(revisi=0, operasi='x')
    utama = h.index('value="pilihan">' + policy_pages.COPY_TOMBOL_UTAMA)
    semua = h.index('value="semua">' + policy_pages.COPY_TOMBOL_SEMUA)
    assert utama < semua and 'masuk-tombol-st" type="submit" name="policy_aksi" value="pilihan"' in h
    assert 'name="policy_chat"' not in h and 'Pendamping' not in h and ' checked' not in h
