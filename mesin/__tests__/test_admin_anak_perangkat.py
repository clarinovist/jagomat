"""Tab Login anak: Perangkat aktif dibaca dari sesi yang ada; Keluarkan perangkat berupa formulir langsung.

Data SINTETIS. Token sesi dan nilai rahasia tidak boleh muncul di keluaran apa pun.
"""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_anak_pages as P  # noqa: E402
import admin_anak_perangkat as AP  # noqa: E402
import sessions  # noqa: E402

AKUN_ID = "akun_murid_uji"
REVISI = 3
TTL = 100
SEKARANG = 1000.0
TOKEN_RAHASIA = "TOKEN-RAHASIA-UJI-123"
CSRF = "csrf-uji"
TINJAUAN = "tinjauan-uji"


def _akun(**ubah):
    return {**{"id_akun": AKUN_ID, "pengguna": "murid-uji", "peran": "murid", "revisi_auth": REVISI}, **ubah}


def _sesi(id_akun=AKUN_ID, revisi=REVISI, kedaluarsa=1500):
    return {"id_akun": id_akun, "revisi_auth": revisi, "kedaluarsa": kedaluarsa, "pengguna": "murid-uji", "peran": "murid"}


def _data(perangkat, login_id=AKUN_ID):
    anak = SimpleNamespace(login_pengguna="murid-uji", login_id=login_id, id=7)
    return SimpleNamespace(anak=anak, perangkat=perangkat)


def test_ringkas_hanya_menghitung_sesi_akun_yang_belum_kedaluarsa():
    # Arrange
    entri = [
        _sesi(kedaluarsa=1500),
        _sesi(kedaluarsa=900),
        _sesi(id_akun="akun_lain", kedaluarsa=1500),
        _sesi(revisi=REVISI - 1, kedaluarsa=1500),
        {"pengguna": "murid-uji", "peran": "murid", "kedaluarsa": 1500},
        _sesi(kedaluarsa=True),
    ]

    # Act
    hasil = AP.ringkas(entri, _akun(), SEKARANG, TTL)

    # Assert
    assert hasil == AP.RingkasPerangkat(1, 1400.0)


def test_ringkas_mengambil_kedaluarsa_terbesar_sebagai_masuk_terakhir():
    # Arrange
    entri = [_sesi(kedaluarsa=1500), _sesi(kedaluarsa=1800)]

    # Act
    hasil = AP.ringkas(entri, _akun(), SEKARANG, TTL)

    # Assert
    assert hasil == AP.RingkasPerangkat(2, 1700.0)


def test_ringkas_tanpa_sesi_aktif_nol_dan_tanpa_waktu():
    # Arrange
    entri = [_sesi(kedaluarsa=900)]

    # Act
    hasil = AP.ringkas(entri, _akun(), SEKARANG, TTL)

    # Assert
    assert hasil == AP.RingkasPerangkat(0, None)


def test_baca_tidak_membawa_token_sesi_ke_hasil(monkeypatch):
    # Arrange
    monkeypatch.setattr(sessions, "muat", lambda path=None: {TOKEN_RAHASIA: _sesi()})

    # Act
    hasil = AP.baca(_akun(), sekarang=SEKARANG)

    # Assert
    assert hasil.jumlah == 1
    assert TOKEN_RAHASIA not in repr(hasil)


def test_form_keluarkan_memuat_sandi_dan_konfirmasi_wajib():
    # Arrange / Act
    form = AP.form_keluarkan(CSRF, TINJAUAN)

    # Assert
    assert 'action="/admin/akun"' in form
    assert 'value="account_session_revoke"' in form
    assert 'name="reauth" required' in form
    assert 'name="konfirmasi" value="1" required' in form
    assert ">Keluarkan perangkat</button>" in form
    assert "<details" not in form


def test_form_keluarkan_meng_escape_nilai_csrf():
    # Arrange / Act
    form = AP.form_keluarkan('"><x', TINJAUAN)

    # Assert
    assert '"><x' not in form
    assert "&quot;&gt;&lt;x" in form


def test_tab_login_menampilkan_perangkat_aktif_dan_masuk_terakhir():
    # Arrange
    data = _data(AP.RingkasPerangkat(2, 1700.0))
    tanggal = P._tanggal_epoch(1700)

    # Act
    isi = P._login(data, AP.form_keluarkan(CSRF, TINJAUAN), True)

    # Assert
    assert "<dt>Perangkat aktif</dt><dd>2 perangkat</dd>" in isi
    assert "<dt>Masuk terakhir</dt><dd>" + tanggal + "</dd>" in isi
    assert 'name="konfirmasi"' in isi and "<details" not in isi


def test_tab_login_tanpa_sesi_aktif_tampilkan_tidak_ada_dan_strip():
    # Arrange
    data = _data(AP.RingkasPerangkat(0, None))

    # Act
    isi = P._login(data, "", True)

    # Assert
    assert "<dt>Perangkat aktif</dt><dd>Tidak ada</dd>" in isi
    assert "<dt>Masuk terakhir</dt><dd>—</dd>" in isi


def test_tab_login_tanpa_formulir_tetap_tautan_ke_halaman_tinjau():
    # Arrange
    data = _data(AP.RingkasPerangkat(1, 1400.0))

    # Act
    isi = P._login(data, "", True)

    # Assert
    assert "/admin/tinjau?aksi=account_session_revoke" in isi
    assert 'name="konfirmasi"' not in isi


def test_tab_login_baca_saja_tanpa_formulir_dan_tanpa_aksi():
    # Arrange
    data = _data(AP.RingkasPerangkat(1, 1400.0))

    # Act
    isi = P._login(data, AP.form_keluarkan(CSRF, TINJAUAN), False)

    # Assert
    assert "Perangkat aktif" in isi
    assert "Keluarkan perangkat</button>" not in isi and "/admin/tinjau" not in isi
    assert 'action="/admin/akun"' not in isi and 'name="reauth"' not in isi


def test_tab_login_tidak_memuat_token_sesi():
    # Arrange
    data = _data(AP.RingkasPerangkat(1, 1400.0))

    # Act
    isi = P._login(data, AP.form_keluarkan(CSRF, TINJAUAN), True)

    # Assert
    assert TOKEN_RAHASIA not in isi
