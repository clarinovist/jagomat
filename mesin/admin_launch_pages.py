"""Panel layanan ringkas; renderer hanya menerima proyeksi terjaga."""

import html
from datetime import datetime

import kontrol_pil
import support_settings as dukungan
import admin_labels as L
import admin_harga_pages as hg
import admin_pola
import admin_sakelar_pages as sak
import admin_surel_ortu_pages as surel
from admin_daftar_pages import sel_nama
from admin_komponen import badge_aktif, baris_aksi, kartu_baris, kepala_cari, teks_meta


def e(nilai):
    return html.escape(str(nilai),quote=True)


def rupiah(n):
    return 'Rp'+format(n,',').replace(',','.')


def tanggal(epoch):
    return L.tanggal(epoch)


def tabel(kepala,baris, *, label='Rincian layanan'):
    return '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="'+e(label)+'"><table class="admin-tabel"><thead><tr>'+''.join('<th scope="col">'+e(x)+'</th>' for x in kepala)+'</tr></thead><tbody>'+(''.join(baris) or '<tr><td colspan="%d" class="admin-kosong">Belum ada catatan untuk tampilan ini. Data muncul setelah aktivitas terkait tercatat.</td></tr>'%len(kepala))+'</tbody></table></div>'


def formulir(aksi,csrf,token,isi,tombol,hidden=(),konfirmasi=None):
    fields=(('csrf',csrf),('tinjauan',token),*hidden)
    atribut=' data-konfirmasi="%s"'%e(konfirmasi) if konfirmasi else ''
    return '<form method="post" action="/admin/layanan/'+e(aksi)+'"'+atribut+'>'+''.join('<input type="hidden" name="%s" value="%s">'%(e(k),e(v)) for k,v in fields)+isi+'<label>Sandi admin saat ini<input type="password" name="reauth" required autocomplete="current-password"></label><button class="admin-tombol" type="submit">'+e(tombol)+'</button></form>'


def _form_cari_langganan(csrf,cari):
    if not csrf: return ''
    return kepala_cari('<form class="admin-form-cari" method="post" action="/admin/layanan/cari">'
            '<input type="hidden" name="csrf" value="%s">'
            '<label class="admin-cari"><span class="admin-sr">Cari akun orang tua</span>'
            '<input name="cari" maxlength="80" value="%s" placeholder="Cari akun orang tua"></label>'
            '<button class="admin-tombol admin-tombol-sekunder" type="submit">Cari</button></form>')%(e(csrf),e(cari))


def _pager_langganan(halaman,total,cari,csrf):
    kontrol=''
    for nomor, label in ((halaman-1, 'Sebelumnya'), (halaman+1, 'Berikutnya')):
        if nomor < 1 or (nomor > halaman and halaman*25 >= total):
            continue
        if cari and csrf:
            kontrol += ('<form method="post" action="/admin/layanan/cari">'
                        '<input type="hidden" name="csrf" value="%s">'
                        '<input type="hidden" name="cari" value="%s">'
                        '<input type="hidden" name="halaman" value="%d">'
                        '<button class="admin-tombol admin-tombol-sekunder" type="submit">%s</button></form>'
                        % (e(csrf), e(cari), nomor, label))
        else:
            kontrol += '<a class="admin-tautan" href="/admin?section=langganan&amp;halaman=%d">%s</a>' % (nomor,label)
    return '<div class="admin-aksi-baca">%s</div>'%kontrol if kontrol else ''


def _tabel_langganan(baris, keterangan):
    """Tabel kartu di HP: tidak ada tautan atau status yang perlu digeser di lebar 390 px."""
    return ('<section class="admin-kartu admin-kartu-tabel"><div class="admin-kartu-kepala">'
            '<h2>Langganan keluarga</h2><span class="admin-meta">%s</span></div>'
            '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="Langganan keluarga">'
            '<table class="admin-tabel admin-tabel-kartu"><thead><tr><th scope="col">Akun</th>'
            '<th scope="col">Mulai</th><th scope="col">Tagihan</th><th scope="col">Hak akses</th>'
            '</tr></thead><tbody>%s</tbody></table></div></section>' % (e(keterangan), baris))


def _bulan_tahun(nilai):
    """Kolom Mulai (mockup): bulan dan tahun WIB, mis. "Okt 2026"; "—" bila tidak sah."""
    dt = L.waktu(nilai)
    return '%s %d' % (L.BULAN[dt.month - 1], dt.year) if dt else '—'


def _teks_tagihan(r):
    """Kolom Tagihan (mockup): jumlah tagihan dan statusnya; "—" bila tidak ada."""
    jumlah = int(r.get('tagihan') or 0)
    if not jumlah:
        return '—'
    lunas = int(r.get('hak_akses') or 0)
    if int(r.get('tagihan_terbuka') or 0):
        return '%d · belum dibayar' % jumlah
    if not lunas:
        return '%d · ditutup tanpa dibayar' % jumlah
    return '%d · lunas' % jumlah if lunas == jumlah else '%d · %d lunas' % (jumlah, lunas)


def _teks_hak(r):
    jumlah = int(r.get('hak_akses') or 0)
    return '%d periode' % jumlah if jumlah else '—'


def _langganan_kosong(cari):
    if cari:
        return admin_pola.kosong('Tidak ada akun yang cocok','Coba cari dengan nama lain.')
    return admin_pola.kosong('Tidak ada langganan lama','Halaman ini hilang dari menu dengan sendirinya.')


def daftar_langganan(rows,total,*,halaman,cari,csrf,kandidat=(),forms=None,terhapus=0):
    """Daftar langganan lama (baca-saja): tanggal manusiawi, chip status, dan keadaan kosong berpola admin.

    `terhapus` = jumlah akun yang catatannya masih ada tetapi akunnya sudah dihapus; tidak ikut didaftar."""
    baris=''.join('<tr><td data-l="Akun">%s</td><td data-l="Mulai">%s</td><td data-l="Tagihan">%s</td>'
                  '<td data-l="Hak akses">%s</td></tr>'%(
        sel_nama(r['alias'],'/admin?section=langganan&id=%s'%r['akun_id']),_bulan_tahun(r['mulai']),
        e(_teks_tagihan(r)),e(_teks_hak(r))) for r in rows)
    daftar=(_tabel_langganan(baris,'%d tercatat · Halaman %d'%(total,halaman))
            +_pager_langganan(halaman,total,cari,csrf)) if rows else _langganan_kosong(cari)
    kartu_kandidat=''
    if cari and kandidat:
        baris_k=''.join('<tr><td>%s</td><td>%s</td></tr>'%(e(k['alias']),(forms or {}).get(k['akun_id'],'Tidak ada tindakan')) for k in kandidat)
        kartu_kandidat=('<section class="admin-kartu"><h2>Belum terdaftar di langganan · %d</h2>'%len(kandidat)
                        +tabel(('Keluarga','Tindakan'),baris_k,label='Keluarga calon transisi')
                        +'<p class="admin-meta">Akun ini belum punya catatan langganan. Tombolnya hanya membuat catatan itu: tidak menagih dan tidak mengunci apa pun.</p></section>')
    stat='<section class="admin-grid-stat" aria-label="Ringkasan langganan"><div class="admin-stat"><h2>Keluarga tercatat</h2><div><strong>%d</strong></div></div></section>'%total
    hilang='<p class="admin-meta">%d akun lain sudah dihapus. Catatannya tetap disimpan.</p>'%terhapus if terhapus else ''
    return (_form_cari_langganan(csrf,cari)
            +daftar+stat
            +kartu_kandidat
            +hilang
            +'<p class="admin-meta">Akun yang tidak ada di daftar ini tidak terpengaruh. Halaman ini tidak menagih dan tidak mengunci akun siapa pun.</p>')


AKSES={'promo':'Promo aktif','trial':'Masa coba','aktif':'Aktif','expired':'Masa aktif habis','kedaluwarsa':'Masa aktif habis','belum_terverifikasi':'Belum terverifikasi','paid':'Berbayar'}
STATUS={'grant':'Hak akses tercatat','lunas':'Pembayaran tercatat','perlu_diperiksa':'Perlu diperiksa','belum_terverifikasi':'Belum terverifikasi','settlement':'Settlement teramati','ditutup':'Ditutup tanpa pembayaran'}


_KEMBALI_LANGGANAN='<p class="admin-jejak"><a href="/admin?section=langganan">← Kembali ke daftar langganan</a></p>'


def _detail_paket_baru(r):
    """Akun yang sudah pindah ke paket baru: catatan lamanya saja, tanpa status akses model lama dan tanpa tindakan."""
    baris=['<tr><td>%s</td><td>%s</td><td>%s</td></tr>'%(
        L.referensi(i['invoice_id']),rupiah(i['rupiah']),e(STATUS.get(i['status'],i['status']))) for i in r['invoices']]
    tagihan=(tabel(('Tagihan','Nominal','Status'),baris,label='Tagihan lama') if baris
             else '<p class="admin-meta">Tidak ada tagihan lama.</p>')
    return (_KEMBALI_LANGGANAN+'<section class="admin-kartu"><h2>%s</h2>'
            '<p>Sudah pindah ke paket baru. Yang tampil di sini hanya catatan lamanya.</p>'
            '<dl class="admin-rincian"><dt>Mulai</dt><dd>%s</dd></dl></section>'
            '<section class="admin-kartu"><h2>Tagihan lama</h2>%s</section>')%(
                e(r['alias']),_bulan_tahun(r['enrollment'].mulai),tagihan)


def detail_langganan(r,forms):
    if r.get('paket_baru'):
        return _detail_paket_baru(r)
    a=r['akses']
    isi=_KEMBALI_LANGGANAN+'<section class="admin-kartu"><h2>%s</h2><dl class="admin-rincian"><dt>Status akses</dt><dd>%s</dd><dt>Batas periode</dt><dd>%s</dd><dt>Cakupan terbaru</dt><dd>%d profil</dd><dt>Promo tersisa</dt><dd>%d periode berbayar</dd></dl></section>'%(e(r['alias']),e(AKSES.get(a.status,a.status)),tanggal(a.akhir),r['jumlah_profil'],r['promo_tersisa'])
    baris=[]
    for i in r['invoices']:
        g=i['grant']
        baris.append('<tr><td>%s<br><small>Periode %d</small></td><td>%s<br>%d profil</td><td>%s</td><td>%s</td><td>%s</td></tr>'%(L.referensi(i['invoice_id']),i['urutan'],rupiah(i['rupiah']),i['jumlah_profil'],e(STATUS.get(i['status'],i['status'])),tanggal(g.periode.akhir) if g else 'Belum ada grant',forms.get(i['invoice_id'],'Tidak ada tindakan provider')))
    return isi+'<section class="admin-kartu"><h2>Invoice dan hak akses</h2>'+tabel(('Referensi','Nominal','Pembayaran','Akhir grant','Tindakan'),baris,label='Invoice dan hak akses')+'</section><p class="admin-meta">Pembayaran tercatat tidak selalu berarti akses aktif sekarang. Refund, pembayaran lebih, dan kasus terlambat tetap perlu keputusan; tidak ada tombol paksa lunas.</p>'


def antrean(rows,total,halaman=1):
    baris=[]
    for r in rows:
        link='/admin?section=langganan&amp;id='+e(r['akun']) if r['sumber'] in ('pembayaran','layanan') and r['akun'].startswith('akun_') else '/admin?section=riwayat'
        baris.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td><a href="%s">Periksa sumber</a></td></tr>'%(e(L.label_status(r['sumber'])),L.referensi(r['ref']),'<span class="admin-badge perhatian">'+e(L.label_status(r['status']))+'</span>',tanggal(r['waktu']),link))
    pager = ''
    if halaman > 1:
        pager += '<a class="admin-tautan" href="/admin?section=perhatian&amp;halaman=%d">Sebelumnya</a> ' % (halaman-1)
    if halaman*25 < total:
        pager += '<a class="admin-tautan" href="/admin?section=perhatian&amp;halaman=%d">Berikutnya</a>' % (halaman+1)
    return '<section class="admin-kartu"><h2>Perlu ditangani · %d</h2>'%total+tabel(('Sumber','Referensi','Status','Sejak','Lanjut'),baris,label='Antrean layanan')+('<nav class="admin-pager" aria-label="Halaman antrean">'+pager+'</nav>' if pager else '')+'</section><p class="admin-meta">Status belum pasti bukan gagal aman. Periksa hasil operasinya; jangan mengulang atau memaksa status lunas. Jangan membuat pembayaran atau kelompok pengganti.</p>'


def formulir_dukungan(csrf, token, config):
    opsi=''.join('<option value="%s"%s>%s</option>'%(e(k),' selected' if k==config.jam_layanan_kode else '',e(v)) for k,v in dukungan.JAM_LAYANAN.items())
    return ('<form method="post" action="/admin/layanan/dukungan">'
            '<input type="hidden" name="csrf_dukungan" value="%s">'
            '<input type="hidden" name="tinjauan_dukungan" value="%s">'
            '<label for="dukungan-wa">Nomor WhatsApp'
            '<input id="dukungan-wa" name="whatsapp" inputmode="numeric" autocomplete="off" '
            'maxlength="24" value="%s" aria-describedby="dukungan-wa-bantuan" required></label>'
            '<p id="dukungan-wa-bantuan" class="admin-meta">Contoh: 0821 3711 1988. Tulis nomornya saja, mulai dari 08, tanpa +62.</p>'
            '<label for="dukungan-jam">Jam layanan<select id="dukungan-jam" name="jam_layanan">%s</select></label>'
            '<label for="dukungan-respons">Balasan pertama paling lambat (hari kerja)'
            '<input id="dukungan-respons" name="sla_respons" type="number" min="1" max="30" value="%d" required></label>'
            '<label for="dukungan-status">Kabar perkembangan paling lambat (hari kerja)'
            '<input id="dukungan-status" name="sla_status" type="number" min="1" max="30" value="%d" required></label>'
            '<label><input type="checkbox" name="konfirmasi" value="1" required> Saya paham nomor dan janji ini langsung tampil ke semua orang.</label>'
            '<label for="dukungan-reauth">Sandi admin saat ini<input id="dukungan-reauth" type="password" name="reauth" required autocomplete="current-password"></label>'
            '<button class="admin-tombol" type="submit">Simpan kontak</button></form>')%(
                e(csrf),e(token),e(dukungan._kelompok_nomor(config.whatsapp_digits)),opsi,
                config.sla_respons_hari,config.sla_status_hari)


LABEL_TAHAP={'nonaktif':'Tutup','rekonsiliasi':'Tutup untuk pesanan baru (pesanan lama tetap diproses)','checkout':'Buka','penegakan':'Buka + batas baca foto'}
BADGE_TAHAP={'nonaktif':('Tutup',''),'rekonsiliasi':('Tutup untuk pesanan baru',' perhatian'),'checkout':('Buka',' bien'),'penegakan':('Buka + batas baca foto',' bien')}
DAMPAK_TAHAP={'nonaktif':'Pembeli tidak bisa membayar lewat QRIS. Pembayaran QRIS yang sedang berjalan juga tidak diperiksa.',
              'rekonsiliasi':'Tidak ada pesanan QRIS baru. Pesanan yang sudah berjalan tetap diperiksa sampai selesai.',
              'checkout':'Pembeli bisa membayar lewat QRIS. Pesanan yang berjalan tetap diperiksa.',
              'penegakan':'Sama seperti Buka, ditambah batas jumlah foto jawaban yang dibaca otomatis sesuai paket. Batas ini baru berlaku kalau juga dinyalakan di server.'}
TAHAP_PEMBAYARAN=('nonaktif','rekonsiliasi','checkout','penegakan')
TAHAP_QRIS_TUTUP=('nonaktif','rekonsiliasi')


def stepper_tahap(tahap_kini):
    """Stepper 4 tahap pembayaran (K2, 4 Des 2026): kartu radio berurutan, tahap sekarang tercentang.

    Hanya tampilan: field `tahap` dan nilainya sama dengan select lama; aturan satu langkah tetap di server."""
    opsi=[(nilai,'%d. %s%s'%(i,LABEL_TAHAP[nilai],' (sekarang)' if nilai==tahap_kini else ''),DAMPAK_TAHAP[nilai])
          for i,nilai in enumerate(TAHAP_PEMBAYARAN,1)]
    return kontrol_pil.kartu_radio('tahap',opsi,tahap_kini,legend='Ubah menjadi',kelas='pil-stepper')


PRASYARAT_QRIS=(('provider_produksi','Kunci Midtrans untuk pembayaran sungguhan'),
                ('callback','Penerima kabar pembayaran dari Midtrans'),
                ('recovery','Cara kembali ke versi aplikasi sebelumnya bila pembaruan bermasalah'),
                ('kebijakan','Aturan pengembalian uang, pajak, dan penghapusan data'))
COPY_ATURAN_QRIS=('Membuka harus berurutan, satu langkah setiap kali. Menutup boleh langsung. '
                  'Kalau ada yang sedang membayar, pilih Tutup untuk pesanan baru supaya pembayarannya tetap diperiksa.')
COPY_KUNCI_QRIS='Kunci Midtrans dipasang langsung di server dan isinya tidak pernah tampil di sini.'
COPY_SYARAT_MENUNGGU='Syarat lain baru diperiksa setelah kuncinya terpasang.'
# Label sambungan dari `admin_operations.ringkasan` ditulis ulang di sini; label aslinya dipakai modul lain.
SAMBUNGAN_QRIS={'Terkonfigurasi':'Tersambung ke Midtrans','Sandbox terkonfigurasi':'Tersambung ke Midtrans mode uji coba'}
COPY_CADANGAN_BELUM='Belum bisa diperiksa dari halaman ini. Bukan berarti cadangannya tidak ada.'
COPY_CADANGAN_RUSAK='Berkas cadangannya rusak atau tidak lengkap. Buat cadangan baru di server.'
COPY_BANTUAN_SANDI=('Chat WhatsApp bukan bukti bahwa pengirimnya pemilik akun. Sebelum mengganti sandi, pastikan orangnya '
                    'lewat cara lain. Kalau tidak bisa dipastikan, jangan diganti.')
JUDUL_KONTAK='Kontak bantuan'
COPY_DUKUNGAN_BELUM=('Kontak bantuan belum bisa dibaca, jadi nomornya tidak ditampilkan di halaman mana pun. '
                     'Minta pengelola server memperbaikinya.')


def _baris_status(nama,nilai,perhatian=False):
    return '<li class="admin-baris-status%s"><span>%s</span><span class="admin-badge%s">%s</span></li>'%(' perhatian' if perhatian else '',e(nama),' perhatian' if perhatian else '',e(nilai))


PRI_PENTING, PRI_SIAP, PRI_TUTUP = 'Penting', 'Siap', 'Tutup'


def _baris_kesiapan(pri,penting,judul,keterangan,aksi=''):
    """Satu baris Kesiapan layanan (mockup): label status kecil di kiri, judul dan keterangan di tengah, aksi kecil di kanan."""
    kelas=' perhatian' if penting else ''
    html=('<li class="admin-kesiapan-baris"><span class="admin-pri%s">● %s</span>'
          '<div class="admin-kesiapan-isi"><strong>%s</strong>%s</div>%s</li>')%(kelas,pri,e(judul),keterangan,aksi)
    return html,penting


def _baris_rekening(rekening):
    """Baris Rekening transfer: `rekening` = (penting, subjudul) dari admin_rekening_pages; tombol kecil ke Harga & rekening."""
    penting,subjudul=rekening
    aksi='<a class="admin-antrean-cta admin-kesiapan-aksi" href="%s">Harga &amp; rekening</a>'%e(hg.RUTE)
    return _baris_kesiapan(PRI_PENTING if penting else PRI_SIAP,penting,'Rekening transfer',
                           '<span class="admin-meta">%s</span>'%e(subjudul),aksi)


def _syarat_siap(kesiapan):
    return sum(1 for k,_ in PRASYARAT_QRIS if kesiapan.get(k))


def _baris_qris(r):
    """Pembayaran QRIS: Tutup bila tahap menutup pesanan baru, Siap bila terbuka dan syaratnya lengkap, selain itu Penting."""
    cfg=r.get('pembayaran_config')
    kesiapan=r.get('pembayaran_kesiapan',{})
    siap=_syarat_siap(kesiapan)
    if cfg is not None and cfg['tahap'] in TAHAP_QRIS_TUTUP: pri=PRI_TUTUP
    elif cfg is not None and siap==len(PRASYARAT_QRIS): pri=PRI_SIAP
    else: pri=PRI_PENTING
    keterangan='<span class="admin-meta">%s · %d dari %d syarat siap</span>'%(
        SAMBUNGAN_QRIS.get(r['pembayaran'],'Belum tersambung ke Midtrans'),siap,len(PRASYARAT_QRIS))
    return _baris_kesiapan(pri,pri==PRI_PENTING,'Pembayaran QRIS (Midtrans)',keterangan,_syarat_qris(kesiapan))


def _teks_cadangan(r):
    if r['backup_cutoff'] is not None:
        return 'Cadangan lengkap. Isinya data sampai %s.'%tanggal(r['backup_cutoff'])
    return COPY_CADANGAN_RUSAK if r['backup']=='Bukti backup tidak valid' else COPY_CADANGAN_BELUM


def _baris_cadangan(r):
    penting=r['backup_cutoff'] is None
    return _baris_kesiapan(PRI_PENTING if penting else PRI_SIAP,penting,'Cadangan data',
                           '<span class="admin-meta">%s</span>'%e(_teks_cadangan(r)))


def _kartu_kesiapan(r,rekening=None):
    """Kesiapan layanan (mockup Admin baru): satu baris per status nyata yang sudah dihitung; "Penting" = perlu dilihat.

    Urutan mengikuti mockup (Cadangan, Rekening transfer, QRIS).
    `rekening` = (penting, subjudul) dari admin_rekening_pages; None = tanpa baris rekening."""
    baris=[_baris_cadangan(r),*([_baris_rekening(rekening)] if rekening is not None else []),
           _baris_qris(r)]
    perlu=sum(int(penting) for _html,penting in baris)+int(not r.get('dukungan_config'))
    badge=('<span class="admin-badge perhatian">%d perlu dilihat</span>'%perlu if perlu else
           '<span class="admin-badge bien">Semua siap</span>')
    return ('<section class="admin-kartu admin-kesiapan" id="kesiapan"><div class="admin-kesiapan-kepala"><h2>Kesiapan layanan</h2>%s</div>'
            '<ul class="admin-kesiapan-daftar">%s</ul></section>'
            )%(badge,''.join(html for html,_penting in baris))


def _kartu_dukungan(r,form_dukungan):
    """Kontak bantuan (dulu bagian dari lipatan Kesehatan sistem); form ubah tetap di rutenya sendiri."""
    support=r.get('dukungan_config')
    if not support:
        return kartu_baris('dukungan',JUDUL_KONTAK,badge_aktif(False,'Siap','Belum siap'),'',
                           isi_atas=teks_meta(COPY_DUKUNGAN_BELUM))
    publik=dukungan.proyeksi_publik(support)
    isi=('<dl class="admin-rincian"><dt>Nomor WhatsApp</dt><dd>%s</dd><dt>Jam layanan</dt><dd>%s</dd>'
         '<dt>Balasan pertama</dt><dd>Paling lambat %d hari kerja</dd><dt>Kabar perkembangan</dt><dd>Paling lambat %d hari kerja</dd></dl>%s')%(
             e(publik.whatsapp_label),e(publik.jam_layanan_label),
             support.sla_respons_hari,support.sla_status_hari,teks_meta(COPY_BANTUAN_SANDI))
    baris=baris_aksi('Tampil ke semua orang',teks_meta('Di halaman depan, lupa sandi, kebijakan privasi, dan halaman orang tua.'),
                     'Ubah kontak',form_dukungan)
    return kartu_baris('dukungan',JUDUL_KONTAK,badge_aktif(True,'Siap','Belum siap'),baris,isi_atas=isi)


def _syarat_qris(kesiapan):
    """Syarat QRIS dilipat di baris QRIS dengan tombol "Lihat syarat"; selalu tertutup, juga saat belum lengkap."""
    baris=''.join(_baris_status(label,'Siap' if kesiapan.get(k) else 'Belum siap',not kesiapan.get(k)) for k,label in PRASYARAT_QRIS)
    catatan=COPY_KUNCI_QRIS if kesiapan.get('provider_produksi') else COPY_KUNCI_QRIS+' '+COPY_SYARAT_MENUNGGU
    return ('<details class="admin-kesiapan-syarat"><summary class="admin-antrean-cta">Lihat syarat</summary>'
            '<ul class="admin-daftar-status">%s</ul>%s</details>')%(baris,teks_meta(catatan))


def _kepala_qris(tahap):
    if tahap not in BADGE_TAHAP:
        return '<span class="admin-badge admin-status-besar">Tidak bisa dibaca</span>'
    teks,varian=BADGE_TAHAP[tahap]
    return '<span class="admin-badge admin-status-besar%s">%s</span>'%(varian,e(teks))


def _kartu_pembayaran(r,form_pembayaran):
    cfg=r.get('pembayaran_config')
    tahap=cfg['tahap'] if cfg else None
    judul='Status sekarang: %s'%(BADGE_TAHAP[tahap][0] if tahap in BADGE_TAHAP else 'tidak bisa dibaca')
    dampak=teks_meta(DAMPAK_TAHAP.get(tahap,'Coba muat ulang halaman. Tidak ada yang berubah.'))
    if form_pembayaran:
        keterangan=dampak
        panel=teks_meta(COPY_ATURAN_QRIS)+form_pembayaran
    else:
        # Baca-saja tanpa blok ubah: aturan tampil sebagai keterangan.
        keterangan=dampak+teks_meta(COPY_ATURAN_QRIS)
        panel=''
    return kartu_baris('pembayaran','Pembayaran QRIS (Midtrans)',_kepala_qris(tahap),
                       baris_aksi(judul,keterangan,'Ubah status',panel))


def _tab_sakelar():
    """Dua tab (role=tab). Bar tab disembunyikan sampai skrip berjalan; tanpa JS kedua panel tampil berurutan."""
    return ('<div class="admin-tab-sakelar" role="tablist" aria-label="Bagian Pengaturan layanan" hidden>'
            '<button class="admin-sakelar-tab" type="button" role="tab" id="tab-sakelar" '
            'aria-controls="panel-sakelar" aria-selected="true" data-tab="sakelar">Sakelar</button>'
            '<button class="admin-sakelar-tab" type="button" role="tab" id="tab-layanan" '
            'aria-controls="panel-layanan" aria-selected="false" data-tab="layanan">Pembayaran dan layanan</button>'
            '</div>')


def operasional(r,form_pembayaran='',form_dukungan='',feedback='',*,sakelar='',pendaftaran='',status_rekening=None,pendaftaran_dibuka=None,kesiapan_rekening=None,pixel=''):
    """Halaman Pengaturan layanan dua tab (mockup Admin baru). Panel "Sakelar": umpan balik sakelar, catatan, tabel
    sakelar, dan catatan teknis. Panel "Pembayaran dan layanan": status dukungan, umpan pendaftaran, kesiapan layanan,
    QRIS, tautan pengaturan, pendaftaran mandiri, dukungan, dan Meta Pixel. Tanpa JS kedua panel tampil berurutan.

    `sakelar` = `BagianSakelar` (atau HTML galat), `pendaftaran` dan `pixel` sudah dirender modul pemiliknya.
    `kesiapan_rekening` = (penting, subjudul) untuk baris Rekening transfer di Kesiapan layanan; None = tanpa baris.
    `status_rekening`/`pendaftaran_dibuka` tetap diterima pemanggil lama walau tidak lagi dipakai render."""
    status='<p class="admin-kartu admin-catatan" role="status" aria-atomic="true">%s</p>'%e(feedback) if feedback else ''
    bagian=sakelar if isinstance(sakelar,sak.BagianSakelar) else None
    umpan=bagian.umpan_balik if bagian else ''
    umpan_pendaftaran=bagian.umpan_pendaftaran if bagian else ''
    catatan=bagian.catatan if bagian else ''
    teknis=bagian.catatan_teknis if bagian else ''
    tabel=(bagian.galat_les+bagian.tabel) if bagian else sakelar
    panel_sakelar=('<div class="admin-tab-panel" id="panel-sakelar" role="tabpanel" aria-labelledby="tab-sakelar">'
                   +umpan+catatan+tabel+teknis+'</div>')
    panel_layanan=('<div class="admin-tab-panel" id="panel-layanan" role="tabpanel" aria-labelledby="tab-layanan">'
                   +status+umpan_pendaftaran+_kartu_kesiapan(r,kesiapan_rekening)+_kartu_pembayaran(r,form_pembayaran)
                   +hg.tautan_pengaturan()+surel.tautan_pengaturan()+pendaftaran+_kartu_dukungan(r,form_dukungan)+pixel+'</div>')
    return _tab_sakelar()+panel_sakelar+panel_layanan
