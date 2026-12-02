"""Jalur cabut analitik dan penjaga form token; tidak ada pengumpulan baru.

Pengumpulan KPI sudah dimatikan (plan matikan-kpi-dan-ai, Fase 4). Yang tersisa:
- ``_principal``/``_token``/``_cek``: form token bertanda yang juga dipakai sensor dan kebijakan;
- ``form_akun`` + ``tangani_post`` (hanya cabut): menghapus mapping KPI akun sampai tabel ``kpi_*``
  dibuang lewat migrasi.
"""

import base64
import hashlib
import hmac
import html
import json
import sqlite3
import time

import admin_security
import admin_store
import auth
import product_analytics_store as store
import admin_launch_service as guard
from support_pages import halaman_pesan

JALUR_CABUT = '/analitik/cabut'
AKSI_CABUT = 'cabut'


def _principal(penangan):
    p=penangan._principal()
    if p is None or p.metode!='cookie' or p.peran!='guru':
        raise LookupError('resource tidak ditemukan')
    guard.principal_hidup(auth.muat_akun(),p,'guru')
    return p


def _token(p,session,aksi):
    a=auth.cari_akun(p.pengguna)
    body=json.dumps([p.id_akun,p.revisi_auth,hashlib.sha256(session.encode()).hexdigest(),aksi,int(time.time())+900],separators=(',',':')).encode()
    mac=hmac.new(bytes.fromhex(a['kunci']),b'kpi-form-v1:'+body,hashlib.sha256).digest()
    return base64.urlsafe_b64encode(body).decode()+'.'+mac.hex()


def _cek(p,session,aksi,token):
    try:
        encoded,signature=token.split('.')
        body=base64.b64decode(encoded,altchars=b'-_',validate=True)
        nilai=json.loads(body)
        a=auth.cari_akun(p.pengguna)
        mac=hmac.new(bytes.fromhex(a['kunci']),b'kpi-form-v1:'+body,hashlib.sha256).hexdigest()
        if (not hmac.compare_digest(signature,mac) or nilai[:4]!=[p.id_akun,p.revisi_auth,hashlib.sha256(session.encode()).hexdigest(),aksi]
                or type(nilai[4]) is not int or int(time.time())>=nilai[4]):
            raise ValueError()
    except (ValueError,TypeError,KeyError,IndexError,AttributeError):
        raise PermissionError('form analitik tidak sah') from None


def form_akun(penangan):
    """Panel cabut untuk akun yang masih punya mapping analitik; selain itu kosong."""
    p=_principal(penangan)
    r=store.status_peserta(admin_store.BAWAAN,auth.BERKAS_SANDI,p)
    if not r:
        return ''
    token=_token(p,penangan._ambil_token(),AKSI_CABUT)
    return ('<section class="admin-kartu"><h2>Analitik opsional</h2><p>Ikut evaluasi Jagomat. '
            'Cabut menghapus mapping, aktivitas, dan survei analitik aktif; data belajar/langganan tidak berubah.</p>'
            '<form method="post" action="/analitik/cabut"><input type="hidden" name="token" value="'+html.escape(token)+'">'
            '<label><input type="checkbox" name="konfirmasi" value="1" required> Hapus data analitik terkait akun ini</label>'
            '<button type="submit">Cabut persetujuan dan hapus analitik</button></form></section>')


def tangani_post(penangan,jalur):
    if jalur != JALUR_CABUT: return False
    try:
        p=_principal(penangan)
        data=admin_security.baca_form(penangan,maksimum_field=3)
        _cek(p,penangan._ambil_token(),AKSI_CABUT,data.pop('token',''))
        if data!={'konfirmasi':'1'}: raise ValueError('konfirmasi wajib')
        store.cabut(admin_store.BAWAAN,auth.BERKAS_SANDI,p)
        penangan.send_response(303)
        penangan.send_header('Location','/akun?section=akun')
        penangan.send_header('Cache-Control','no-store')
        penangan.send_header('Content-Length','0');penangan.end_headers()
    except LookupError:
        penangan._kirim_privat(halaman_pesan('Tidak ada','<h1>Halaman tidak ada</h1>'),404)
    except PermissionError:
        penangan._kirim_privat(halaman_pesan('Form tidak sah','<h1>Form tidak sah</h1>'),403)
    except (ValueError,RuntimeError,OSError,sqlite3.Error):
        penangan._kirim_privat(halaman_pesan('Belum tersimpan','<h1>Belum tersimpan</h1>'),400)
    return True
