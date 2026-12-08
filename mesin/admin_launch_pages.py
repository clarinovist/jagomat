"""Panel layanan ringkas; renderer hanya menerima proyeksi terjaga."""

import html
from datetime import datetime

import kontrol_pil
import support_settings as dukungan
import admin_labels as L
import admin_harga_pages as hg
import admin_pola
import admin_sakelar_pages as sak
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
    terbuka = int(r.get('tagihan_terbuka') or 0)
    return '%d · belum dibayar' % jumlah if terbuka else '%d · lunas' % jumlah


def _teks_hak(r):
    jumlah = int(r.get('hak_akses') or 0)
    return '%d periode' % jumlah if jumlah else '—'


def daftar_langganan(rows,total,*,halaman,cari,csrf,kandidat=(),forms=None):
    """Daftar langganan lama (baca-saja): tanggal manusiawi, chip status, dan keadaan kosong berpola admin."""
    baris=''.join('<tr><td data-l="Akun">%s</td><td data-l="Mulai">%s</td><td data-l="Tagihan">%s</td>'
                  '<td data-l="Hak akses">%s</td></tr>'%(
        sel_nama(r['alias'],'/admin?section=langganan&id=%s'%r['akun_id']),_bulan_tahun(r['mulai']),
        e(_teks_tagihan(r)),e(_teks_hak(r))) for r in rows)
    daftar=(_tabel_langganan(baris,'%d tercatat · Halaman %d'%(total,halaman))
            +_pager_langganan(halaman,total,cari,csrf)) if rows else admin_pola.kosong(
        'Tidak ada langganan lama','Butir menu ini bisa dihapus (K9).')
    kartu_kandidat=''
    if cari and kandidat:
        baris_k=''.join('<tr><td>%s</td><td>%s</td></tr>'%(e(k['alias']),(forms or {}).get(k['akun_id'],'Tidak ada tindakan')) for k in kandidat)
        kartu_kandidat=('<section class="admin-kartu"><h2>Belum terdaftar di langganan · %d</h2>'%len(kandidat)
                        +tabel(('Keluarga','Tindakan'),baris_k,label='Keluarga calon transisi')
                        +'<p class="admin-meta">Jalur transisi untuk akun lama sebelum sinkron registrasi publik. Satu aksi melengkapi enrollment dan paket v2 akun; tidak membuat pembayaran dan tidak mengaktifkan paywall.</p></section>')
    stat='<section class="admin-grid-stat" aria-label="Ringkasan langganan"><div class="admin-stat"><h2>Keluarga tercatat</h2><div><strong>%d</strong></div></div></section>'%total
    return (_form_cari_langganan(csrf,cari)
            +daftar+stat
            +kartu_kandidat
            +'<p class="admin-meta">Akun yang belum diikutkan tidak dianggap kedaluwarsa. Panel ini tidak mengaktifkan paywall.</p>')


AKSES={'promo':'Promo aktif','trial':'Masa coba','aktif':'Aktif','expired':'Masa aktif habis','kedaluwarsa':'Masa aktif habis','belum_terverifikasi':'Belum terverifikasi','paid':'Berbayar'}
STATUS={'grant':'Hak akses tercatat','lunas':'Pembayaran tercatat','perlu_diperiksa':'Perlu diperiksa','belum_terverifikasi':'Belum terverifikasi','settlement':'Settlement teramati','ditutup':'Ditutup tanpa pembayaran'}


def detail_langganan(r,forms):
    a=r['akses']
    isi='<p class="admin-jejak"><a href="/admin?section=langganan">← Kembali ke daftar langganan</a></p><section class="admin-kartu"><h2>%s</h2><dl class="admin-rincian"><dt>Status akses</dt><dd>%s</dd><dt>Batas periode</dt><dd>%s</dd><dt>Cakupan terbaru</dt><dd>%d profil</dd><dt>Promo tersisa</dt><dd>%d periode berbayar</dd></dl></section>'%(e(r['alias']),e(AKSES.get(a.status,a.status)),tanggal(a.akhir),r['jumlah_profil'],r['promo_tersisa'])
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
            '<label for="dukungan-wa">Nomor WhatsApp Business'
            '<input id="dukungan-wa" name="whatsapp" inputmode="numeric" autocomplete="off" '
            'maxlength="24" value="%s" aria-describedby="dukungan-wa-bantuan" required></label>'
            '<p id="dukungan-wa-bantuan" class="admin-meta">Contoh: 0821 3711 1988. URL wa.me dibuat oleh aplikasi; jangan masukkan URL atau kode negara.</p>'
            '<label for="dukungan-jam">Jam layanan<select id="dukungan-jam" name="jam_layanan">%s</select></label>'
            '<label for="dukungan-respons">SLA respons awal (hari kerja)'
            '<input id="dukungan-respons" name="sla_respons" type="number" min="1" max="30" value="%d" required></label>'
            '<label for="dukungan-status">SLA status atau penyelesaian awal (hari kerja)'
            '<input id="dukungan-status" name="sla_status" type="number" min="1" max="30" value="%d" required></label>'
            '<label><input type="checkbox" name="konfirmasi" value="1" required> Saya memahami perubahan ini langsung menjadi kontak dan janji layanan pada halaman publik.</label>'
            '<label for="dukungan-reauth">Sandi admin saat ini<input id="dukungan-reauth" type="password" name="reauth" required autocomplete="current-password"></label>'
            '<button class="admin-tombol" type="submit">Simpan dukungan</button></form>')%(
                e(csrf),e(token),e(dukungan._kelompok_nomor(config.whatsapp_digits)),opsi,
                config.sla_respons_hari,config.sla_status_hari)


LABEL_TAHAP={'nonaktif':'Tutup','rekonsiliasi':'Tutup untuk pesanan baru (pesanan lama tetap diproses)','checkout':'Buka','penegakan':'Buka + akses berbayar'}
BADGE_TAHAP={'nonaktif':('Tutup',''),'rekonsiliasi':('Tutup untuk pesanan baru',' perhatian'),'checkout':('Buka',' bien'),'penegakan':('Buka + akses berbayar',' bien')}
DAMPAK_TAHAP={'nonaktif':'Pembeli tidak bisa membayar lewat QRIS dan tidak ada transaksi QRIS yang diperiksa.',
              'rekonsiliasi':'Tidak ada pesanan QRIS baru. Pesanan yang sudah berjalan tetap diperiksa sampai selesai.',
              'checkout':'Pembeli bisa membayar lewat QRIS. Pesanan yang berjalan tetap diperiksa.',
              'penegakan':'Sama seperti Buka, ditambah akses berbayar mulai diberlakukan.'}
TAHAP_PEMBAYARAN=('nonaktif','rekonsiliasi','checkout','penegakan')
TAHAP_QRIS_TUTUP=('nonaktif','rekonsiliasi')


def stepper_tahap(tahap_kini):
    """Stepper 4 tahap pembayaran (K2, 4 Des 2026): kartu radio berurutan, tahap sekarang tercentang.

    Hanya tampilan: field `tahap` dan nilainya sama dengan select lama; aturan satu langkah tetap di server."""
    opsi=[(nilai,'%d. %s%s'%(i,LABEL_TAHAP[nilai],' (sekarang)' if nilai==tahap_kini else ''),DAMPAK_TAHAP[nilai])
          for i,nilai in enumerate(TAHAP_PEMBAYARAN,1)]
    return kontrol_pil.kartu_radio('tahap',opsi,tahap_kini,legend='Status tujuan',kelas='pil-stepper')
PRASYARAT_QRIS=(('provider_produksi','Kunci Midtrans produksi terpasang di server'),
                ('callback','Server siap menerima notifikasi pembayaran dari Midtrans'),
                ('recovery','Pemulihan rilis (rollback) sudah terverifikasi'),
                ('kebijakan','Kebijakan refund, pajak, dan penghapusan data sudah diputuskan'))
COPY_ATURAN_QRIS=('Membuka dilakukan bertahap, satu langkah sekali. Menutup boleh langsung saat ada masalah; '
                  'pilih Tutup untuk pesanan baru supaya pesanan yang sudah berjalan tetap diperiksa. '
                  'Kunci rahasia hanya dipasang di server dan isinya tidak pernah tampil di panel.')
COPY_DUKUNGAN_BELUM=('Pengaturan dukungan belum terpasang atau rusak di server ini, jadi kontak publik ditahan. '
                     'Operator perlu memasangnya dan memeriksa pemulihan sebelum layanan dibuka.')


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


def _baris_qris(r):
    """Pembayaran QRIS: Tutup bila tahap menutup pesanan baru, Siap bila tahap terbuka, Penting bila tahap tak terbaca."""
    cfg=r.get('pembayaran_config')
    if cfg is None: pri=PRI_PENTING
    elif cfg['tahap'] in TAHAP_QRIS_TUTUP: pri=PRI_TUTUP
    else: pri=PRI_SIAP
    keterangan='<span class="admin-meta">%s</span>'%e(r['pembayaran'])
    return _baris_kesiapan(pri,pri==PRI_PENTING,'Pembayaran QRIS (Midtrans)',keterangan,_syarat_qris(r.get('pembayaran_kesiapan',{})))


def _baris_cadangan(r):
    penting=r['backup_cutoff'] is None
    cutoff='belum tercatat' if penting else tanggal(r['backup_cutoff'])
    keterangan=('<span class="admin-meta">%s · Cadangan mencakup data sampai: %s</span>'
                %(e(r['backup']),e(cutoff)))
    return _baris_kesiapan(PRI_PENTING if penting else PRI_SIAP,penting,'Cadangan',keterangan)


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
    """Dukungan pengguna (dulu bagian dari lipatan Kesehatan sistem); form ubah tetap di rutenya sendiri."""
    support=r.get('dukungan_config')
    if not support:
        return kartu_baris('dukungan','Dukungan pengguna',badge_aktif(False,'Siap','Belum siap'),'',
                           isi_atas=teks_meta(COPY_DUKUNGAN_BELUM))
    publik=dukungan.proyeksi_publik(support)
    isi=('<dl class="admin-rincian"><dt>WhatsApp Business</dt><dd>%s</dd><dt>Jam layanan</dt><dd>%s</dd>'
         '<dt>Respons awal</dt><dd>Maksimal %d hari kerja</dd><dt>Status awal</dt><dd>Maksimal %d hari kerja</dd></dl>'
         '<p class="admin-meta">WhatsApp adalah kanal komunikasi, bukan bukti kepemilikan akun. Reset hanya setelah verifikasi independen; bila tidak tersedia, reset ditahan.</p>'
         '<details class="admin-detail-teknis"><summary>Detail teknis</summary><p class="admin-meta">Revisi %d.</p></details>')%(
             e(publik.whatsapp_label),e(publik.jam_layanan_label),
             support.sla_respons_hari,support.sla_status_hari,support.revisi)
    baris=baris_aksi('Kontak dukungan',teks_meta('Nomor yang tampil di halaman bantuan dan pesan otomatis.'),
                     'Ubah kontak',form_dukungan)
    return kartu_baris('dukungan','Dukungan pengguna',badge_aktif(True,'Siap','Belum siap'),baris,isi_atas=isi)


def _syarat_qris(kesiapan):
    """Syarat QRIS dilipat di baris QRIS dengan tombol "Lihat syarat"; selalu tertutup, juga saat belum lengkap."""
    siap=sum(1 for k,_ in PRASYARAT_QRIS if kesiapan.get(k))
    baris=''.join(_baris_status(label,'Siap' if kesiapan.get(k) else 'Belum siap',not kesiapan.get(k)) for k,label in PRASYARAT_QRIS)
    return ('<details class="admin-kesiapan-syarat"><summary class="admin-antrean-cta">Lihat syarat</summary>'
            '<p class="admin-meta">Syarat membuka QRIS · %d dari %d siap</p><ul class="admin-daftar-status">%s</ul></details>')%(
                siap,len(PRASYARAT_QRIS),baris)


def _kepala_qris(tahap):
    if tahap not in BADGE_TAHAP:
        return '<span class="admin-badge admin-status-besar">Tidak bisa dibaca</span>'
    teks,varian=BADGE_TAHAP[tahap]
    return '<span class="admin-badge admin-status-besar%s">%s</span>'%(varian,e(teks))


def _detail_teknis(teks):
    return '<details class="admin-detail-teknis"><summary>Detail teknis</summary>%s</details>'%teks_meta(teks)


def _kartu_pembayaran(r,form_pembayaran):
    cfg=r.get('pembayaran_config')
    tahap=cfg['tahap'] if cfg else None
    teknis=('Tahap internal: %s · revisi %d.'%(tahap,cfg['revisi'])) if cfg else ''
    judul='Status sekarang: %s'%(BADGE_TAHAP[tahap][0] if tahap in BADGE_TAHAP else 'tidak bisa dibaca')
    dampak=teks_meta(DAMPAK_TAHAP.get(tahap,'Status pembayaran QRIS tidak tersedia.'))
    detail=_detail_teknis(teknis) if teknis else ''
    if form_pembayaran:
        keterangan=dampak
        panel=teks_meta(COPY_ATURAN_QRIS)+form_pembayaran+detail
    else:
        # Baca-saja tanpa blok ubah: aturan tampil sebagai keterangan; teknis tetap terlipat.
        keterangan=dampak+teks_meta(COPY_ATURAN_QRIS)+detail
        panel=''
    return kartu_baris('pembayaran','Pembayaran QRIS (Midtrans)',_kepala_qris(tahap),
                       baris_aksi(judul,keterangan,'Ubah status',panel))


def _tab_sakelar(jumlah_sakelar):
    """Dua tab (role=tab). Bar tab disembunyikan sampai skrip berjalan; tanpa JS kedua panel tampil berurutan."""
    return ('<div class="admin-tab-sakelar" role="tablist" aria-label="Bagian Pengaturan layanan" hidden>'
            '<button class="admin-sakelar-pil" type="button" role="tab" id="tab-sakelar" '
            'aria-controls="panel-sakelar" aria-selected="true" aria-pressed="true" data-tab="sakelar">Sakelar (%d)</button>'
            '<button class="admin-sakelar-pil" type="button" role="tab" id="tab-layanan" '
            'aria-controls="panel-layanan" aria-selected="false" aria-pressed="false" data-tab="layanan">Pembayaran dan layanan</button>'
            '</div>' % jumlah_sakelar)


def operasional(r,form_pembayaran='',form_dukungan='',feedback='',*,sakelar='',pendaftaran='',status_rekening=None,pendaftaran_dibuka=None,kesiapan_rekening=None):
    """Halaman Pengaturan layanan dua tab (mockup Admin baru). Panel "Sakelar": umpan balik sakelar, catatan, tabel
    sakelar, dan catatan teknis. Panel "Pembayaran dan layanan": status dukungan, umpan pendaftaran, kesiapan layanan,
    QRIS, tautan pengaturan, pendaftaran mandiri, dan dukungan. Tanpa JS kedua panel tampil berurutan.

    `sakelar` = `BagianSakelar` (atau HTML galat), `pendaftaran` sudah dirender modul pemiliknya.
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
                   +hg.tautan_pengaturan()+pendaftaran+_kartu_dukungan(r,form_dukungan)+'</div>')
    return _tab_sakelar(len(sak.URUTAN))+panel_sakelar+panel_layanan
