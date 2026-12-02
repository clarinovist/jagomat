"""Bandingkan nama, metode, endpoint dan validasi form dengan baseline sebelum redesain."""
import json
from html.parser import HTMLParser
from pathlib import Path

import pytest
from test_admin_http_c import server, _login, _minta, SANDI_ADMIN


class KontrakForm(HTMLParser):
    def __init__(self):
        super().__init__()
        self._forms = []
        self._luar = []
        self.kini = None

    @property
    def forms(self):
        """Kontrol di luar <form> yang memakai atribut ``form`` ikut form target."""
        hasil = []
        for form_id, form in self._forms:
            fields = form['fields'] + [row for target, row in self._luar if form_id and target == form_id]
            fields.sort(key=lambda x: x['name'])
            hasil.append(dict(form, fields=fields))
        return hasil

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'form':
            assert self.kini is None, 'form bersarang'
            self._id = a.get('id')
            self.kini = {'action': a.get('action'), 'method': a.get('method', 'get'), 'fields': []}
        elif tag in ('input', 'select', 'textarea', 'button') and a.get('name') and (self.kini is not None or a.get('form')):
            tipe = a.get('type', 'text' if tag == 'input' else 'select-one' if tag == 'select' else 'textarea' if tag == 'textarea' else 'submit')
            row = dict(name=a['name'], type=tipe, required='required' in a, disabled='disabled' in a)
            if tag == 'input':
                row.update({k:a.get(k,'') for k in ('min','max','step')})
            if a.get('form') and self.kini is None:
                self._luar.append((a['form'], row))
            else:
                self.kini['fields'].append(row)

    def handle_endtag(self, tag):
        if tag == 'form':
            assert self.kini is not None
            self._forms.append((self._id, self.kini))
            self.kini = None


def _kanonis(forms):
    return sorted((json.dumps(f,sort_keys=True) for f in forms))


@pytest.mark.parametrize('nama', ['ringkasan','keluarga','siswa','pendaftaran','langganan','kpi','operasional','ai','riwayat','riset','perhatian'])
def test_kontrak_form_http_sama_dengan_sebelum_redesain(server, nama):
    baseline = json.loads(Path(__file__).with_name('admin_form_contract.json').read_text())
    token = _login(server, 'Admin-C', SANDI_ADMIN)
    jalur = '/admin/'+nama if nama in ('ai','riset') else '/admin?section='+nama
    if nama == 'operasional':
        # Halaman Operasional sudah digabung ke Pengaturan layanan (/admin/sakelar); rute lama hanya 303.
        code, _body, kepala = _minta(server, jalur, cookie=token)
        assert code == 303 and kepala['Location'] == '/admin/sakelar'
        jalur = kepala['Location']
    if nama == 'pendaftaran':
        # Pendaftaran mandiri pindah ke Pengaturan layanan (sakelar ke-6); rute lama hanya 303.
        code, _body, kepala = _minta(server, jalur, cookie=token)
        assert code == 303 and kepala['Location'] == '/admin/sakelar#pendaftaran'
        jalur = '/admin/sakelar'
    if nama == 'perhatian':
        # Ringkasan + Perlu ditangani digabung jadi Hari ini (F1); rute lama hanya 303.
        code, _body, kepala = _minta(server, jalur, cookie=token)
        assert code == 303 and kepala['Location'] == '/admin'
        jalur = '/admin'
    if nama == 'riwayat':
        # G2B: kontrak form lama dijaga di tab `sumber=panel`; bawaan kini form gabungan baru.
        jalur += '&sumber=panel'
    if nama in ('siswa', 'keluarga'):
        _kontrak_anak_ortu(server, token, nama, baseline[nama])
        return
    code, body, _ = _minta(server, jalur, cookie=token)
    assert code == 200
    parser = KontrakForm(); parser.feed(body)
    assert parser.kini is None
    # Pemilih tema adalah kontrak baru yang sengaja dibagikan seluruh shell admin;
    # baseline ini tetap menjaga form domain lama tidak berubah.
    form_tema = [form for form in parser.forms if form['action'] == '/admin/tema']
    assert len(form_tema) == 1
    assert {field['name'] for field in form_tema[0]['fields']} == {'tema', 'token_tema'}
    form_domain = [form for form in parser.forms if form['action'] != '/admin/tema']
    form_pendaftaran = [form for form in form_domain if form['action'] == '/admin/pendaftaran']
    if nama == 'pendaftaran':
        # Halaman Pengaturan layanan memuat form lain; form pendaftaran harus identik dengan baseline lama.
        form_domain = form_pendaftaran + [form for form in form_domain if form['action'] == '/keluar']
    if nama == 'operasional':
        # Bagian Pendaftaran mandiri ikut di halaman ini; kontraknya dijaga oleh kasus 'pendaftaran'.
        assert len(form_pendaftaran) == 1
        form_domain = [form for form in form_domain if form['action'] != '/admin/pendaftaran']
        # Form pembayaran dan dukungan harus identik dengan baseline; satu-satunya tambahan adalah form sakelar
        # fitur (rute POST /admin/sakelar tidak berubah) dan tidak ada form rekening (ubah rekening di rutenya).
        tambahan = [form for form in form_domain if form['action'] == '/admin/sakelar']
        form_domain = [form for form in form_domain if form['action'] != '/admin/sakelar']
        # S3: form baris (mematikan sakelar hidup) tetap csrf/tinjauan/reauth; form area menambah aksi dan
        # centang sakelar yang terhubung lewat atribut `form`.
        baris = [form for form in tambahan if 'aksi' not in {f['name'] for f in form['fields']}]
        area = [form for form in tambahan if 'aksi' in {f['name'] for f in form['fields']}]
        assert baris and all(
            {f['name'] for f in form['fields']} == {'csrf', 'tinjauan', 'reauth'} for form in baris)
        assert area and all(
            {'csrf', 'tinjauan', 'reauth', 'aksi'} <= {f['name'] for f in form['fields']} for form in area)
        # F12: sakelar Pengaturan les pindah ke halaman ini dan tetap POST ke handler lamanya dengan
        # form yang sama (semua kunci pengaturan les + csrf/tinjauan).
        import pengaturan_les
        sakelar_les = [form for form in form_domain if form['action'] == '/admin/kelas/pengaturan-les']
        form_domain = [form for form in form_domain if form['action'] != '/admin/kelas/pengaturan-les']
        assert len(sakelar_les) == len(
            [k for k, d in pengaturan_les.DEFINISI.items() if d[0] == pengaturan_les.BOOL])
        for form in sakelar_les:
            assert {f['name'] for f in form['fields']} == set(pengaturan_les.DEFINISI) | {'csrf', 'tinjauan'}
    assert _kanonis(form_domain) == _kanonis(baseline[nama])


def _form_halaman(server, token, jalur):
    code, body, _ = _minta(server, jalur, cookie=token)
    assert code == 200
    parser = KontrakForm(); parser.feed(body)
    return [form for form in parser.forms if form['action'] != '/admin/tema']


def _kontrak_anak_ortu(server, token, nama, baseline):
    """P11 (admin baru F4): daftar Keluarga + Siswa diganti "Anak & orang tua".

    Daftar Keluarga lama hanya 303 ke filter Akun lama. Form cari (POST /admin, Keputusan 20 Nov #3) boleh kehilangan
    filter lanjutan lama dan mendapat `filter`; field lain tidak boleh bertambah. Form domain lain (impor CSV bulk,
    keluar) harus tetap ada dan identik dengan baseline.
    """
    if nama == 'keluarga':
        code, _body, kepala = _minta(server, '/admin?section=keluarga', cookie=token)
        assert code == 303 and kepala['Location'] == '/admin?section=siswa&filter=akun_lama'
        halaman = (_form_halaman(server, token, '/admin?section=siswa')
                   + _form_halaman(server, token, kepala['Location']))
    else:
        halaman = _form_halaman(server, token, '/admin?section=siswa')
    kini = set(_kanonis(halaman))
    for form in baseline:
        nama_field = {f['name'] for f in form['fields']}
        if form['action'] == '/admin' and 'cari' in nama_field:
            cari = [f for f in halaman if f['action'] == '/admin' and any(x['name'] == 'cari' for x in f['fields'])]
            assert cari, 'form cari hilang'
            for baru in cari:
                assert baru['method'] == 'post'
                assert {f['name'] for f in baru['fields']} - nama_field <= {'filter'}
            continue
        assert _kanonis([form])[0] in kini, form['action']
