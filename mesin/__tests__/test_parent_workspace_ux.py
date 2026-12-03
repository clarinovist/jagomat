"""Regresi hirarki ruang orang tua, tanpa perubahan izin atau data belajar."""
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import assistant_inline
import database
import share_links
import teacher_pages
from test_assistant_panel_shell import StrukturPanel


def test_header_akun_satu_kelompok_peran_nama_dan_tujuan_tetap():
    for peran, tujuan in [('guru', '/guru'), ('admin', '/admin')]:
        markup = teacher_pages._topbar_stitch('Akun <Sintetis>', peran)
        elemen = StrukturPanel(markup).elemen
        badge = next(atas for t, a, atas in elemen if a.get('class', '').startswith('badge-peran'))
        assert any(t == 'summary' for t, _ in badge)
        assert markup.count('<summary>') == 1
        assert 'Akun &lt;Sintetis&gt;' in markup
        assert f'href="{tujuan}"' in markup
        assert markup.count('action="/keluar"') == 1


@pytest.fixture()
def db(tmp_path):
    jalur = tmp_path / 'workspace.db'
    database.siapkan(jalur)
    with database.buka(jalur) as kon:
        anak = database.tambah_siswa(kon, 'Anak Sintetis', 'P3', pemilik='guru')
        sesi = database.buat_sesi(kon, anak, seed=42, jumlah_soal=2)
        kon.execute('UPDATE sesi SET topik=? WHERE id=?', ('gabungan:statistika,geometri-datar', sesi))
        share_links.buat(kon, sesi)
        yield kon, anak, sesi


def test_kartu_sesi_status_dekat_judul_topik_dilipat_dan_aksi_terkelompok(db):
    kon, anak, sesi = db
    sebelum = tuple(kon.iterdump())
    siswa = kon.execute('SELECT * FROM siswa WHERE id=?', (anak,)).fetchone()
    markup = teacher_pages.halaman_anak(
        kon, siswa, pengguna='guru', query='section=riwayat'
    ).decode().split('</style>')[-1]
    elemen = StrukturPanel(markup).elemen
    status = next(atas for t, a, atas in elemen if a.get('class', '').startswith('badge-direview'))
    assert any(a.get('class') == 'riwayat-status-st' for _, a in status)
    assert 'Gabungan 2 topik' in markup
    assert markup.count(f'href="/sesi/{sesi}"') == 1
    assert 'riwayat-kelola-st' not in markup
    halaman_sesi = teacher_pages.halaman_sesi_stitch(kon, sesi, pengguna='guru').decode()
    for akhiran in ['bagikan', 'cabut-tautan']:
        assert f'action="/sesi/{sesi}/{akhiran}"' in halaman_sesi
    assert 'Membuat tautan baru akan menonaktifkan tautan sebelumnya.' in halaman_sesi
    assert tuple(kon.iterdump()) == sebelum
