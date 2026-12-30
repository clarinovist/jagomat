"""DB Panel Guru v2, jurnal guru, pantauan, dan email orang tua di backup operasional dan backup harian; data sintetis."""
import importlib.util
from pathlib import Path
import sqlite3

import pytest
from test_operational_backup import backup, sumber, buat  # noqa: F401
from test_operational_backup_opsional import sahkan_ulang, ubah_sqlite

import guru_honor_bentuk
import guru_honor_dasar
import guru_kontak_jurnal
import guru_kontak_jurnal_bentuk
import guru_notifikasi_dasar
import guru_panel_v2_bentuk
import guru_pengganti_bentuk
import guru_pengganti_tawar
import guru_status_jurnal
import guru_status_jurnal_bentuk
import pantauan_bentuk
import pantauan_dasar
import surel_ortu_bentuk
import surel_ortu_dasar

SCRIPT_HARIAN = Path(__file__).resolve().parents[2] / "scripts" / "backup_harian.py"
_spec = importlib.util.spec_from_file_location("backup_harian_bentuk_uji", SCRIPT_HARIAN)
harian = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(harian)

BENTUK = {
    'guru-honor.db': guru_honor_bentuk,
    'guru-pengganti.db': guru_pengganti_bentuk,
    'guru-panel-v2.db': guru_panel_v2_bentuk,
    'guru-kontak-jurnal.db': guru_kontak_jurnal_bentuk,
    'guru-status-jurnal.db': guru_status_jurnal_bentuk,
    'pantauan.db': pantauan_bentuk,
    'surel-ortu.db': surel_ortu_bentuk,
}
LABEL = {
    'guru-honor.db': 'honor guru',
    'guru-pengganti.db': 'guru pengganti',
    'guru-panel-v2.db': 'panel guru v2',
    'guru-kontak-jurnal.db': 'jurnal kontak guru',
    'guru-status-jurnal.db': 'jurnal status guru',
    'pantauan.db': 'pantauan',
    'surel-ortu.db': 'surel orang tua',
}


def _buat_lewat_aplikasi(nama, path):
    """Buat DB memakai modul aplikasi aslinya (sumber skema), bukan DDL tiruan."""
    if nama == 'guru-honor.db':
        guru_honor_dasar._buka_tulis(path).close()
    elif nama == 'guru-pengganti.db':
        guru_pengganti_tawar._buka_tulis(path).close()
    elif nama == 'guru-panel-v2.db':
        guru_notifikasi_dasar._buka_tulis(path).close()
    elif nama == 'guru-kontak-jurnal.db':
        guru_kontak_jurnal._buka_tulis(path).close()
    elif nama == 'pantauan.db':
        with pantauan_dasar.buka_tulis(path):
            pass
    elif nama == 'surel-ortu.db':
        with surel_ortu_dasar.buka_tulis(path):
            pass
    else:
        kon = sqlite3.connect(path)
        guru_status_jurnal._pastikan_skema(kon)
        kon.commit()
        kon.close()


def _versi_dan_tabel(path):
    kon = sqlite3.connect(path)
    try:
        versi = kon.execute('PRAGMA user_version').fetchone()[0]
        tabel = {r[0] for r in kon.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        kon.close()
    return versi, tabel - {'sqlite_sequence'}


@pytest.mark.parametrize('nama', sorted(BENTUK))
def test_bentuk_sama_dengan_skema_modul_aplikasi(nama, tmp_path):
    path = tmp_path / nama
    _buat_lewat_aplikasi(nama, path)
    versi, tabel = _versi_dan_tabel(path)
    bentuk = BENTUK[nama]
    assert bentuk.NAMA_BERKAS == nama
    assert versi == bentuk.VERSI_SKEMA
    assert tabel == set(bentuk.TABEL_SKEMA)


def test_kedua_skrip_backup_mendaftarkan_db_bentuk_baru():
    for nama in BENTUK:
        assert nama in backup.OPSIONAL
        assert nama in harian.OPSIONAL
    assert set(harian.OPSIONAL) == set(backup.OPSIONAL)


def test_capture_db_bentuk_baru_tercatat_dan_skema_lolos(sumber, tmp_path):
    for nama in BENTUK:
        _buat_lewat_aplikasi(nama, sumber / nama)
    target = buat(sumber, tmp_path)
    opsional = backup.read_json(target / backup.MANIFEST)['optional']
    assert set(BENTUK) <= set(opsional)
    assert set(BENTUK) <= set(backup.validate(target)['optional'])


@pytest.mark.parametrize('nama', sorted(BENTUK))
def test_user_version_salah_ditolak(nama, sumber, tmp_path):
    _buat_lewat_aplikasi(nama, sumber / nama)
    target = buat(sumber, tmp_path)
    ubah_sqlite(target / 'opsional' / nama, 'PRAGMA user_version = 9')
    sahkan_ulang(target)
    with pytest.raises(backup.Ditolak, match='schema %s' % LABEL[nama]):
        backup.validate(target)


@pytest.mark.parametrize('nama', sorted(BENTUK))
def test_tabel_hilang_ditolak_saat_capture(nama, sumber, tmp_path):
    path = sumber / nama
    ubah_sqlite(path, 'PRAGMA user_version = 1', 'CREATE TABLE lain(id INTEGER)')
    with pytest.raises(backup.Ditolak, match='schema %s' % LABEL[nama]):
        buat(sumber, tmp_path)
    assert not (tmp_path / 'backup-uji').exists()


def test_backup_harian_menyalin_db_baru_bila_ada(tmp_path):
    data = tmp_path / 'data'
    data.mkdir(mode=0o700)
    kon = sqlite3.connect(data / 'latihan.db')
    kon.execute('CREATE TABLE t(x INTEGER)')
    kon.commit()
    kon.close()
    (data / 'sandi.json').write_text('{"akun": []}', encoding='utf-8')
    (data / 'sandi.json').chmod(0o600)
    _buat_lewat_aplikasi('guru-honor.db', data / 'guru-honor.db')
    hasil = harian.cadangkan(data, tmp_path / 'backup', wajib=('latihan.db',), sekarang=100)
    berkas = {p.name for p in Path(hasil).rglob('*.db')}
    assert 'guru-honor.db' in berkas
    assert 'guru-pengganti.db' not in berkas
