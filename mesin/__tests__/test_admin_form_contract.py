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


@pytest.mark.parametrize('nama', ['ringkasan','keluarga','siswa','pendaftaran','langganan','kpi','operasional','ai','riwayat','perhatian'])
def test_kontrak_form_http_sama_dengan_sebelum_redesain(server, nama):
    baseline = json.loads(Path(__file__).with_name('admin_form_contract.json').read_text())
    token = _login(server, 'Admin-C', SANDI_ADMIN)
    jalur = '/admin/'+nama if nama in ('ai',) else '/admin?section='+nama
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
        # P9-5: tab lama `sumber=panel` kini 303; kontrak form riwayat = filter daftar gabungan (`sumber=gabungan`).
        jalur += '&sumber=gabungan'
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
        # Form pembayaran dan dukungan harus identik dengan baseline. KP-36: satu-satunya tambahan adalah satu form
        # #form-sakelar (csrf, tinjauan, reauth, dan centang sakelar fitur serta Pengaturan les). Form les terpisah
        # tidak ada lagi di halaman ini; tidak ada form rekening (ubah rekening di rutenya).
        import feature_switch
        import pengaturan_les
        les_bool = set(pengaturan_les.KUNCI_SAKELAR_LES)
        # Kartu Meta Pixel (31 Des 2026): tepat satu form dengan tepat empat field.
        form_pixel = [form for form in form_domain if form['action'] == '/admin/iklan/pixel']
        form_domain = [form for form in form_domain if form['action'] != '/admin/iklan/pixel']
        assert len(form_pixel) == 1 and form_pixel[0]['method'] == 'post'
        assert sorted(f['name'] for f in form_pixel[0]['fields']) == ['csrf', 'pixel_id', 'reauth', 'tinjauan']
        tambahan = [form for form in form_domain if form['action'] == '/admin/sakelar']
        form_domain = [form for form in form_domain if form['action'] != '/admin/sakelar']
        assert len(tambahan) == 1
        nama_field = {f['name'] for f in tambahan[0]['fields']}
        assert {'csrf', 'tinjauan', 'reauth'} <= nama_field
        assert nama_field - {'csrf', 'tinjauan', 'reauth'} <= set(feature_switch.NAMA_SAKELAR) | les_bool
        assert not [form for form in form_domain if form['action'] == '/admin/kelas/pengaturan-les']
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
