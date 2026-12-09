"""Cabut analitik akun sintetis; jalur setuju dan survei sudah tidak ada."""

import time
import pytest
import auth
import admin_store
import database
import product_analytics_store as s
from test_admin_http_c import server, _login, _minta, SANDI_ADMIN
from test_subscription_http import FormParser


@pytest.fixture(autouse=True)
def schema_registrasi(server):
    import admin_registration
    admin_registration.migrasikan_profil_registrasi(database.BAWAAN)


def test_cabut_http_menghapus_mapping_dan_jalur_lama_tidak_ada(server):
    now=int(time.time())
    admin=auth.autentikasi('Admin-C',SANDI_ADMIN)
    s.atur_eksperimen(admin_store.BAWAAN,auth.BERKAS_SANDI,admin,operasi='uji_flow_cabut',mulai=now,aktif=True,revisi=0,sekarang=now)
    body=_minta(server,'/daftar')[1]
    form=FormParser(body).forms['/daftar']
    form.update(nama='Keluarga-flow',sandi='sandi-flow-sintetis',setuju='1',
                nama_anak='Profil Sintetis',profil_parameter='P4',kelas_sekolah='')
    assert _minta(server,'/daftar',data=form)[0]==303
    p=auth.autentikasi('Keluarga-flow','sandi-flow-sintetis')
    token=_login(server,'Keluarga-flow','sandi-flow-sintetis')
    s.setuju(admin_store.BAWAAN,auth.BERKAS_SANDI,p,sumber='rekomendasi',sekarang=int(time.time()),saat_daftar=True)
    assert s.status_peserta(admin_store.BAWAAN,auth.BERKAS_SANDI,p) is not None
    body=_minta(server,'/akun?section=akun',cookie=token)[1]
    cf=FormParser(body).forms['/analitik/cabut']
    assert _minta(server,'/analitik/cabut',cookie=token,data={**cf,'konfirmasi':'1'})[0]==303
    assert s.status_peserta(admin_store.BAWAAN,auth.BERKAS_SANDI,p) is None
    with admin_store.buka_baca() as c:
        assert c.execute('SELECT COUNT(*) FROM kpi_peserta').fetchone()[0]==0
    assert _minta(server,'/analitik/setuju',cookie=token,data={'konfirmasi':'1'})[0]==404
    assert _minta(server,'/analitik/survei',cookie=token,data={'jawaban':'ya'})[0]==404
