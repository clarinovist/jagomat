"""Pilihan dan transport native batch admin; mutasi tetap layanan domain."""
from __future__ import annotations

import html
import logging
import secrets
import sqlite3

import admin_bulk
import admin_security
import auth
import database
import nama_akun
from admin_contracts import AKSI_CABUT_SESI, AKSI_RESET_SANDI

_log = logging.getLogger(__name__)


def _e(nilai):
    return html.escape(str(nilai), quote=True)


def _hidden(nama, nilai):
    return '<input type="hidden" name="%s" value="%s">' % (_e(nama), _e(nilai))


def _panggilan(daftar) -> dict:
    """{id_akun: nama panggilan anak} untuk akun murid internal di `daftar`. Galat baca = {} (label memakai ekor id)."""
    internal = {a['id_akun']: a.get('siswa_id') for a in daftar if nama_akun.murid_internal(a.get('pengguna'))}
    ids = sorted({s for s in internal.values() if type(s) is int})
    if not ids:
        return {}
    try:
        with database.buka() as kon:
            nama = dict(tuple(b) for b in kon.execute(
                'SELECT id, nama FROM siswa WHERE id IN (%s)' % ','.join('?' * len(ids)), ids))
    except (sqlite3.Error, ValueError, OSError) as galat:
        _log.warning('nama panggilan anak tidak terbaca: %s', type(galat).__name__)
        return {}
    return {id_akun: nama[sid] for id_akun, sid in internal.items() if nama.get(sid)}


def _snapshot(akun):
    return [akun['id_akun'], auth.revisi_auth(akun), akun['peran']]


_AKSI_BULK = ((AKSI_RESET_SANDI, 'Setel ulang sandi unik'), (AKSI_CABUT_SESI, 'Keluarkan semua perangkat'))


def _aksi_awal(nilai: str) -> str:
    """Aksi awal form tinjau dari query GET: hanya nilai allow-list; kosong berarti tanpa preselect."""
    if nilai and nilai not in dict(_AKSI_BULK):
        raise ValueError('Aksi pilihan tidak sah.')
    return nilai


def _opsi_aksi(terpilih: str) -> str:
    return ''.join('<option value="%s"%s>%s</option>' % (
        _e(nilai), ' selected' if nilai == terpilih else '', _e(label)) for nilai, label in _AKSI_BULK)


def _render(penangan, principal, *, peran, pilihan, cari='', halaman=1, aksi=''):
    import admin_http as H
    if peran not in ('guru', 'murid') or not 1 <= halaman <= 100000:
        raise ValueError('Pilihan tidak sah.')
    if len(cari) > 80 or any(ord(c) < 32 for c in cari):
        raise ValueError('Pencarian tidak sah.')
    akun, sesi = H._akun_principal(principal), H._wajib_cookie(penangan, principal)
    semua = [a for a in auth.muat_akun() if a.get('peran') == peran]
    indeks = {a['id_akun']: a for a in semua}
    cocok = sorted((a for a in semua if cari.casefold() in a['pengguna'].casefold()),
                   key=lambda a: (a['pengguna'].casefold(), a['id_akun']))
    jumlah_halaman = max(1, (len(cocok) + 24) // 25)
    halaman = min(halaman, jumlah_halaman)
    daftar = cocok[(halaman - 1) * 25:halaman * 25]
    token = admin_security.buat_tinjauan(akun, sesi, 'bulk_selection',
                                        {'pilihan': pilihan, 'target_peran': peran})
    token_halaman = admin_security.buat_tinjauan(akun, sesi, 'bulk_page',
        {'pilihan': [_snapshot(a) for a in daftar], 'target_peran': peran})
    dasar = _hidden('pilihan', token) + _hidden('csrf', H._csrf(akun, sesi))
    panggilan = _panggilan(semua)
    label = {a['id_akun']: nama_akun.label_akun(a, panggilan.get(a['id_akun'], '')) for a in semua}
    opsi = ''.join('<label><input type="checkbox" name="target" value="%s"> %s</label>'
                   % (_e(a['id_akun']), _e(label[a['id_akun']])) for a in daftar)
    dipilih = ''.join('<label><input type="checkbox" name="hapus" value="%s"> %s%s</label>' % (
        _e(x[0]), _e(label.get(x[0], x[0])),
        ' — berubah, tinjau ulang' if x[0] not in indeks or _snapshot(indeks[x[0]]) != x else '',
    ) for x in pilihan)
    isi = (
        '<section class="admin-kartu"><h2>Pilih akun %s</h2>'
        '<p>Maksimal 100 akun. Filter dan pindah halaman tidak mengubah pilihan.</p>'
        '<form class="admin-form-pendek" method="post" action="/admin/bulk/pilih">%s%s'
        '<label>Cari alias<input name="cari" maxlength="80" value="%s"></label>'
        '<button name="mode" value="cari" class="admin-tombol admin-tombol-sekunder">Cari</button></form>'
        '<form class="admin-form-pendek" method="post" action="/admin/bulk/pilih">%s%s%s%s'
        '<fieldset><legend>Halaman %d dari %d</legend>%s</fieldset>'
        '<div class="admin-aksi-baca"><button name="mode" value="tambah" class="admin-tombol">Tambahkan yang dicentang</button>'
        '<button name="mode" value="halaman" class="admin-tombol admin-tombol-sekunder">Tambahkan halaman ini ke pilihan</button></div>'
        '</form>'
        % ('orang tua' if peran == 'guru' else 'murid', dasar, _hidden('halaman', 1), _e(cari),
           dasar, _hidden('halaman_token', token_halaman), _hidden('halaman', halaman), _hidden('cari', cari),
           halaman, jumlah_halaman, opsi or '<p>Tidak ada hasil.</p>')
    )
    for tujuan, label in ((halaman - 1, 'Sebelumnya'), (halaman + 1, 'Berikutnya')):
        if 1 <= tujuan <= jumlah_halaman:
            isi += '<form method="post" action="/admin/bulk/pilih">%s%s%s<button name="mode" value="cari" class="admin-tautan">%s</button></form>' % (
                dasar, _hidden('halaman', tujuan), _hidden('cari', cari), label)
    isi += ('</section><section class="admin-kartu"><h2>Pilihan: %d akun</h2>'
        '<form class="admin-form-pendek" method="post" action="/admin/bulk/pilih">%s%s'
        '<div class="admin-aksi-baca"><button name="mode" value="hapus" class="admin-tautan">Hapus yang dicentang dari pilihan</button>'
        '<button name="mode" value="kosongkan" class="admin-tautan">Kosongkan pilihan</button></div></form>'
        '<form class="admin-form-pendek" method="post" action="/admin/bulk/pilih">%s'
        '<label>Aksi<select name="aksi">%s</select></label>'
        '<label><input type="checkbox" name="verifikasi_independen" value="1"> Untuk reset sandi, saya sudah memverifikasi setiap pemohon secara independen.</label>'
        '<label>Sandi admin saat ini<input type="password" name="reauth" autocomplete="current-password" required></label>'
        '<button name="mode" value="tinjau" class="admin-tombol">Tinjau pilihan</button></form></section>'
        % (len(pilihan), dasar, dipilih or '<p>Belum ada pilihan.</p>', dasar, _opsi_aksi(aksi)))
    H._kirim_privat(penangan, H._halaman_admin(principal, 'keluarga' if peran == 'guru' else 'siswa', isi, penangan=penangan, skrip=True), skrip=True)


def get_pilihan(penangan, principal):
    import admin_http as H
    query = H._query(penangan, diizinkan={'peran', 'aksi'})
    _render(penangan, principal, peran=query.get('peran', 'guru'), pilihan=[],
            aksi=_aksi_awal(query.get('aksi', '')))


def post_pilihan(penangan, principal, data):
    import admin_http as H
    akun, sesi = H._akun_principal(principal), H._wajib_cookie(penangan, principal)
    H._cek_csrf(akun, sesi, data.pop('csrf', None))
    signed = admin_security.periksa_tinjauan(akun, sesi, data.pop('pilihan', None))
    if signed['aksi'] != 'bulk_selection':
        raise PermissionError('Pilihan tidak sah.')
    pilihan = signed['data']['pilihan']
    peran = signed['data']['target_peran']
    mode = data.pop('mode', '')
    fields = {
        'cari': {'halaman', 'cari'},
        'tambah': {'halaman', 'cari', 'target', 'halaman_token'},
        'halaman': {'halaman', 'cari', 'target', 'halaman_token'},
        'hapus': {'hapus'}, 'kosongkan': {'hapus'},
        'tinjau': {'aksi', 'reauth', 'verifikasi_independen'},
    }
    if mode not in fields or set(data) - fields[mode]:
        raise ValueError('Field tidak dikenal untuk tindakan ini.')
    halaman = H._angka(data.pop('halaman', '1'))
    cari = data.pop('cari', '')
    target = data.pop('target', [])
    hapus = data.pop('hapus', [])
    if len(target) != len(set(target)) or len(hapus) != len(set(hapus)):
        raise ValueError('ID ganda tidak sah.')
    if mode in ('tambah', 'halaman'):
        page = admin_security.periksa_tinjauan(akun, sesi, data.pop('halaman_token', None))
        if page['aksi'] != 'bulk_page' or page['data']['target_peran'] != peran:
            raise PermissionError('Halaman tidak cocok.')
        daftar = page['data']['pilihan']
        tersedia = {x[0]: x for x in daftar}
        if set(target) - set(tersedia):
            raise ValueError('Target di luar halaman.')
        tambah = daftar if mode == 'halaman' else [tersedia[x] for x in target]
        ada = {x[0] for x in pilihan}
        pilihan = pilihan + [x for x in tambah if x[0] not in ada]
        if len(pilihan) > 100:
            raise ValueError('Maksimal 100 target.')
    elif mode == 'hapus':
        if set(hapus) - {x[0] for x in pilihan}:
            raise ValueError('Target di luar pilihan.')
        pilihan = [x for x in pilihan if x[0] not in hapus]
    elif mode == 'kosongkan':
        pilihan = []
    elif mode == 'tinjau':
        aksi = data.pop('aksi', '')
        terverifikasi = data.pop('verifikasi_independen', '')
        reauth = data.pop('reauth', '')
        if aksi not in (AKSI_RESET_SANDI, AKSI_CABUT_SESI) or not pilihan or data or target or hapus:
            raise ValueError('Tinjauan tidak sah.')
        if aksi == AKSI_RESET_SANDI and terverifikasi != '1':
            raise PermissionError('Reset ditahan sampai verifikasi independen selesai.')
        if terverifikasi not in ('', '1'):
            raise ValueError('Penanda verifikasi tidak sah.')
        if not H._reauth(principal, reauth):
            raise PermissionError('Autentikasi ulang gagal.')
        semua = {a['id_akun']: a for a in auth.muat_akun()}
        if any(x[2] != peran or x[0] not in semua or _snapshot(semua[x[0]]) != x for x in pilihan):
            raise H.admin_store.KonflikOperasi('Target berubah.')
        targets = tuple(admin_bulk.TargetBulk('item_' + secrets.token_hex(16),
            'op_' + secrets.token_hex(16), x[0], x[1], peran) for x in pilihan)
        return H.buat_tinjauan_batch(penangan, principal, aksi, peran, targets)
    elif mode != 'cari':
        raise ValueError('Aksi pilihan tidak sah.')
    if data:
        raise ValueError('Field tidak dikenal.')
    _render(penangan, principal, peran=peran, pilihan=pilihan, cari=cari, halaman=halaman)
