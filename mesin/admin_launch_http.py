"""Rute layanan admin menggunakan palang principal/form existing."""

import sqlite3
import time
import urllib.parse

import admin_http as h
import admin_security
import admin_store
import auth
import database
import sessions
import admin_subscription as billing
import admin_operations
import admin_launch_pages as ui
import admin_launch_service as guard
import support_settings as dukungan

SECTION = {'langganan','perhatian','operasional','kpi'}
# 'kpi' tidak lagi memuat KPI (plan matikan-kpi-dan-ai, Fase 4): hanya dasbor sensor yang masih tampil di sini.
JUDUL = {'langganan':'Langganan lama','perhatian':'Perlu ditangani','operasional':'Sakelar fitur','kpi':'Sensor internal'}
RUTE_PENGATURAN = '/admin/sakelar'  # halaman kanonis Pengaturan layanan (dulu ?section=operasional)
FEEDBACK_DUKUNGAN = {'tersimpan': 'Kontak bantuan tersimpan dan sudah dipakai di halaman yang dilihat orang tua.'}
# Pesan gagal menyebut sebab dan langkah berikutnya; rincian teknis tidak ditampilkan.
GALAT_SANDI = 'Sandi admin salah, atau halaman tadi sudah terlalu lama dibuka. Buka lagi halamannya, lalu coba sekali lagi.'
GALAT_BERUBAH = 'Datanya sudah berubah sejak halaman tadi dibuka. Buka lagi halamannya dan periksa dulu sebelum mencoba lagi.'
GALAT_BELUM_BISA = 'Belum bisa diproses sekarang. Coba lagi nanti, dan jangan membuat pembayaran pengganti.'
GALAT_ISIAN = 'Ada isian yang belum benar. Buka lagi halamannya dan periksa sebelum mencoba lagi.'
GALAT_ISIAN_RUTE = {
    '/admin/layanan/pembayaran': 'Status QRIS tidak berubah. Membuka harus satu langkah setiap kali, dan syarat untuk langkah itu harus sudah siap.',
    '/admin/layanan/dukungan': 'Kontak bantuan tidak berubah. Nomor WhatsApp ditulis mulai dari 08 tanpa +62, dan hari kerja diisi 1 sampai 30.',
}


def _form(penangan,p,aksi,meta):
    akun=h._akun_principal(p)
    token_sesi=h._wajib_cookie(penangan,p)
    return h._csrf(akun,token_sesi),admin_security.buat_tinjauan(akun,token_sesi,aksi,meta)


def _kirim(penangan,p,section,isi,kode=200,skrip_tambahan=""):
    if h._principal_admin(penangan) != p:
        return h._tidak_ada(penangan)
    h._kirim_privat(penangan,h._halaman_admin(p,section,isi,penangan=penangan,skrip=True,judul=JUDUL[section],subjudul=None,skrip_tambahan=skrip_tambahan),kode,skrip=True,skrip_tambahan=skrip_tambahan)


def halaman_pengaturan(penangan,p,*,kode_dukungan='',sakelar='',pendaftaran='',status_rekening=None,pendaftaran_dibuka=None,kesiapan_rekening=None,pixel=''):
    """Isi halaman Pengaturan layanan; ``sakelar``/``pendaftaran``/``pixel`` dirender pemiliknya (admin_sakelar_http).

    ``status_rekening`` dan ``pendaftaran_dibuka`` hanya bahan ringkasan dan checklist (tanpa efek pada form)."""
    kini=int(time.time())
    runtime=billing.runtime_penangan(penangan)
    kesiapan=billing.kesiapan_penangan(penangan)
    ringkas=admin_operations.ringkasan(h._path_admin(),sekarang=kini,runtime=runtime,
                                       kesiapan=kesiapan)
    form=''
    form_dukungan=''
    config=ringkas['pembayaran_config']
    if p.metode=='cookie' and config:
        c,t=_form(penangan,p,'atur_pembayaran',{'revisi':config['revisi'],'tahap':config['tahap']})
        # Aturan berurutan sudah tampil di atas form (`ui.COPY_ATURAN_QRIS`), jadi tidak diulang di sini.
        fields='%s<label><input type="checkbox" name="konfirmasi" value="1" required> Saya sudah membaca akibatnya untuk pembayaran baru dan yang sedang berjalan.</label>'%ui.stepper_tahap(config['tahap'])
        form=ui.formulir('pembayaran',c,t,fields,'Simpan status QRIS')
    config_dukungan=ringkas['dukungan_config']
    if p.metode=='cookie' and config_dukungan:
        akun=h._akun_principal(p);token_sesi=h._wajib_cookie(penangan,p)
        c=h._csrf(akun,token_sesi)
        t=admin_security.buat_tinjauan(akun,token_sesi,'atur_dukungan',{
            'revisi':config_dukungan.revisi,
            'sidik':dukungan.sidik_konfigurasi(config_dukungan),
        })
        form_dukungan=ui.formulir_dukungan(c,t,config_dukungan)
    return ui.operasional(ringkas,form,form_dukungan,
                          feedback=FEEDBACK_DUKUNGAN.get(kode_dukungan,''),
                          sakelar=sakelar,pendaftaran=pendaftaran,
                          status_rekening=status_rekening,pendaftaran_dibuka=pendaftaran_dibuka,kesiapan_rekening=kesiapan_rekening,pixel=pixel)


def get(penangan,p,q):
    section=q['section']; kini=int(time.time()); csrf=''
    runtime = billing.runtime_penangan(penangan)
    if p.metode=='cookie': csrf=h._csrf(h._akun_principal(p),h._wajib_cookie(penangan,p))
    if section=='langganan':
        if q.get('id'):
            r=billing.detail(h._path_admin(),auth.BERKAS_SANDI,p,q['id'],sekarang=kini)
            forms={}
            target=next((a for a in auth.muat_akun() if a.get('id_akun')==q['id'] and a.get('peran')=='guru'),None)
            if p.metode=='cookie' and target:
                for inv in r['invoices']:
                    if inv.get('dapat_ditutup'):
                        meta=dict(akun=q['id'],invoice=inv['invoice_id'],revisi=auth.revisi_auth(target))
                        c,t=_form(penangan,p,'tutup_tagihan',meta)
                        forms[inv['invoice_id']]=ui.formulir('tutup',c,t,
                            '<p>Tagihan <strong>%s</strong> kedaluwarsa tanpa pembayaran. Menutup menandai tagihan selesai untuk transisi paket; tidak menghapus data dan tidak membuat pembayaran.</p>'%ui.e(inv['invoice_id']),
                            'Tutup tagihan',
                            konfirmasi='Tutup tagihan %s sebagai kedaluwarsa tanpa pembayaran? Tindakan ber-audit dan tidak dapat dibatalkan.'%inv['invoice_id'])
            if p.metode=='cookie' and target and runtime:
                for inv in r['invoices']:
                    if inv['dapat_periksa'] and inv['invoice_id'] not in forms:
                        meta=dict(akun=q['id'],invoice=inv['invoice_id'],revisi=auth.revisi_auth(target))
                        c,t=_form(penangan,p,'periksa_pembayaran',meta)
                        forms[inv['invoice_id']]=ui.formulir('periksa',c,t,'<p>Query order yang sama; tidak membuat pembayaran baru.</p>','Periksa pembayaran')
            isi=ui.detail_langganan(r,forms)
        else:
            halaman=h._angka(q.get('halaman'),1)
            rows,total=billing.daftar(h._path_admin(),auth.BERKAS_SANDI,p,halaman=halaman)
            terhapus=billing.hitung_akun(h._path_admin(),auth.BERKAS_SANDI)[1]
            isi=ui.daftar_langganan(rows,total,halaman=halaman,cari='',csrf=csrf,terhapus=terhapus)
    elif section=='perhatian':
        rows,total=admin_operations.antrean(h._path_admin(),halaman=h._angka(q.get('halaman'),1))
        isi=ui.antrean(rows,total,halaman=h._angka(q.get('halaman'),1))
    elif section=='operasional':
        # Halaman kanonis pindah ke RUTE_PENGATURAN; bookmark lama tetap sampai (GET saja, handler POST tidak berubah).
        # Fragmen (#kesiapan dst.) sengaja tidak ditulis ulang: peramban membawanya dari URL asal.
        lokasi=RUTE_PENGATURAN+('?dukungan='+q['dukungan'] if q.get('dukungan') in FEEDBACK_DUKUNGAN else '')
        return h._redirect(penangan,lokasi)
    else:
        # Halaman KPI dimatikan (plan matikan-kpi-dan-ai, Fase 4); dasbor sensor tetap tampil di sini.
        import sensor_http
        import sensor_report
        import sensor_pages
        laporan_sensor=sensor_report.laporan(h._path_admin(),siap=sensor_http.SIAP,sekarang=kini)
        isi=sensor_pages.dashboard(laporan_sensor)
    return _kirim(penangan,p,section,isi)


def tangani_post(penangan,jalur):
    if jalur not in ('/admin/layanan/cari','/admin/layanan/periksa','/admin/layanan/pembayaran','/admin/layanan/dukungan','/admin/layanan/transisi','/admin/layanan/tutup'):
        return False
    p=h._principal_admin(penangan)
    if p is None:
        h._tidak_ada(penangan);return True
    try:
        h._wajib_cookie(penangan,p)
        data=admin_security.baca_form(penangan,maksimum_field=16)
        if jalur.endswith('/cari'):
            h._cek_csrf(h._akun_principal(p),h._wajib_cookie(penangan,p),data.pop('csrf',None))
            cari=data.pop('cari','')
            halaman=h._angka(data.pop('halaman','1'),1)
            if data: raise ValueError('isian asing')
            rows,total=billing.daftar(h._path_admin(),auth.BERKAS_SANDI,p,cari=cari,halaman=halaman)
            csrf=h._csrf(h._akun_principal(p),h._wajib_cookie(penangan,p))
            kandidat=billing.kandidat_transisi(h._path_admin(),auth.BERKAS_SANDI,p,cari=cari)
            forms={}
            if p.metode=='cookie':
                for k in kandidat:
                    c,t=_form(penangan,p,'aktifkan_transisi',{'akun':k['akun_id'],'revisi':k['revisi']})
                    forms[k['akun_id']]=ui.formulir('transisi',c,t,
                        '<p>Buat catatan langganan untuk <strong>%s</strong>. Tidak ada yang ditagih.</p>'
                        '<label><input type="checkbox" name="konfirmasi" value="1" required> Saya sudah memastikan akunnya benar.</label>'%ui.e(k['alias']),'Aktifkan langganan')
            _kirim(penangan,p,'langganan',ui.daftar_langganan(rows,total,halaman=halaman,cari=cari,csrf=csrf,kandidat=kandidat,forms=forms))
            return True
        aksi={'periksa':'periksa_pembayaran','pembayaran':'atur_pembayaran','dukungan':'atur_dukungan','transisi':'aktifkan_transisi','tutup':'tutup_tagihan'}[jalur.rsplit('/',1)[-1]]
        if aksi=='atur_dukungan':
            data['csrf']=data.pop('csrf_dukungan',None)
            data['tinjauan']=data.pop('tinjauan_dukungan',None)
        akun,tinjauan,token=h._token_final(penangan,p,data,aksi)
        meta=tinjauan['data']; operasi=tinjauan['op']; kini=int(time.time())
        if aksi=='periksa_pembayaran':
            if data: raise ValueError('isian asing')
            tok=penangan._ambil_token()
            def hidup():
                current=sessions.ambil_principal(tok,path=sessions.BERKAS_SESI,path_akun=auth.BERKAS_SANDI)
                return current is not None and current.id_akun==p.id_akun and current.revisi_auth==p.revisi_auth
            hasil = billing.periksa(h._path_admin(),auth.BERKAS_SANDI,database.BAWAAN,p,
                            akun_id=meta['akun'],invoice_id=meta['invoice'],target_revisi=meta['revisi'],
                            operasi=operasi,sekarang=kini,periksa_sesi=hidup,
                            runtime=billing.runtime_penangan(penangan),jam=time.time)
            h._redirect(penangan,'/admin?section=langganan&id='+meta['akun'])
        elif aksi=='aktifkan_transisi':
            if set(data)!={'konfirmasi'} or data.get('konfirmasi')!='1':
                raise ValueError('konfirmasi transisi tidak sah')
            akun_t=meta.get('akun'); revisi_t=meta.get('revisi')
            if type(akun_t) is not str or type(revisi_t) is not int or revisi_t<0:
                raise ValueError('snapshot transisi tidak sah')
            guard.aktifkan_transisi(h._path_admin(),auth.BERKAS_SANDI,p,operasi=operasi,
                akun_id=akun_t,target_revisi=revisi_t,sekarang=kini)
            h._redirect(penangan,'/admin?section=langganan&id='+akun_t)
        elif aksi=='tutup_tagihan':
            if data: raise ValueError('isian asing')
            akun_t=meta.get('akun'); inv_t=meta.get('invoice'); rev_t=meta.get('revisi')
            if type(akun_t) is not str or type(inv_t) is not str or type(rev_t) is not int or rev_t<0:
                raise ValueError('snapshot penutupan tidak sah')
            guard.tutup_tagihan(h._path_admin(),auth.BERKAS_SANDI,p,operasi=operasi,
                akun_id=akun_t,invoice_id=inv_t,target_revisi=rev_t,sekarang=kini)
            h._redirect(penangan,'/admin?section=langganan&id='+akun_t)
        elif aksi=='atur_pembayaran':
            if set(data)-{'tahap','konfirmasi'} or data.get('konfirmasi')!='1':
                raise ValueError('konfirmasi pembayaran tidak sah')
            if meta.get('tahap') not in guard.TAHAP_PEMBAYARAN:
                raise ValueError('snapshot pembayaran tidak sah')
            guard.atur_pembayaran(h._path_admin(),auth.BERKAS_SANDI,p,
                operasi=operasi,tahap=data.get('tahap',''),revisi=meta['revisi'],
                kesiapan=billing.kesiapan_penangan(penangan),sekarang=kini)
            h._redirect(penangan,'/admin?section=operasional')
        elif aksi=='atur_dukungan':
            if set(data)-{'whatsapp','jam_layanan','sla_respons','sla_status','konfirmasi'} or data.get('konfirmasi')!='1':
                raise ValueError('konfirmasi dukungan tidak sah')
            revisi=meta.get('revisi');sidik_awal=meta.get('sidik')
            if type(revisi) is not int or type(sidik_awal) is not str:
                raise ValueError('snapshot dukungan tidak sah')
            def angka(nama):
                nilai=data.get(nama,'')
                if not nilai.isascii() or not nilai.isdigit():
                    raise ValueError('SLA dukungan tidak sah')
                return int(nilai)
            dukungan.ubah(h._path_admin(),auth.BERKAS_SANDI,p,
                operasi=operasi,revisi=revisi,sidik_awal=sidik_awal,
                whatsapp=data.get('whatsapp',''),jam_layanan=data.get('jam_layanan',''),
                sla_respons=angka('sla_respons'),sla_status=angka('sla_status'),
                sekarang=kini)
            h._redirect(penangan,'/admin?section=operasional&dukungan=tersimpan')
    except LookupError:
        h._tidak_ada(penangan)
    except PermissionError:
        h._galat(penangan,403,GALAT_SANDI)
    except admin_store.KonflikOperasi:
        h._galat(penangan,409,GALAT_BERUBAH)
    except (ValueError,KeyError,TypeError):
        h._galat(penangan,400,GALAT_ISIAN_RUTE.get(jalur,GALAT_ISIAN))
    except (RuntimeError,sqlite3.Error,OSError):
        h._galat(penangan,503,GALAT_BELUM_BISA)
    return True
