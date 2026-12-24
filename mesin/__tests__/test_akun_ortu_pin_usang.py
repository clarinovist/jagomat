"""PIN tidak lagi membuka halaman orang tua dari mode anak yang dibuka sebelum sandi akunnya diganti."""
from pathlib import Path

import pytest

import akun_ortu_layanan as layanan
import akun_ortu_store as ortu
import auth
import database
import sessions
from akun_ortu_kit import KINI, PIN, SANDI, daftarkan, mulai, pasang_pin, siapkan
from harian_mutasi_kit import uji_mutasi
from test_akun_ortu_http import keluarga, minta, server  # noqa: F401

SANDI_BARU = "sandi-ortu-baru-sintetis"
SALIN_TES = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + (
    "conftest.py", "test_akun_ortu_http.py", Path(__file__).name)


@pytest.fixture
def anak(tmp_path, monkeypatch):
    hasil = daftarkan(siapkan(tmp_path, monkeypatch))
    pasang_pin(hasil)
    return hasil


def _gagal(hasil) -> int:
    with database.buka() as kon:
        return kon.execute("SELECT gagal_beruntun FROM ortu_pin WHERE id_akun = ?",
                           (hasil.principal.id_akun,)).fetchone()[0]


def test_pin_ditolak_sesudah_sandi_diganti(anak):
    token = mulai(anak)[1]
    assert auth.setel_sandi_orang_tua(anak.principal.id_akun, SANDI_BARU) is not None
    awal = sessions.muat()
    benar, salah = (layanan.kembali_dengan_pin(token, pin, KINI) for pin in (PIN, "0000"))
    assert benar == salah == layanan.HasilKembali(layanan.PIN_TERKUNCI)  # tidak membocorkan PIN mana yang benar
    assert sessions.muat() == awal and _gagal(anak) == 0


def test_sandi_baru_tetap_membuka_dan_mode_anak_berikutnya_memakai_pin(anak):
    token = mulai(anak)[1]
    auth.setel_sandi_orang_tua(anak.principal.id_akun, SANDI_BARU)
    assert layanan.kembali_dengan_sandi(token, SANDI, "ip-uji", KINI).status == layanan.SANDI_SALAH
    hasil = layanan.kembali_dengan_sandi(token, SANDI_BARU, "ip-uji", KINI)
    assert hasil.status == layanan.BERHASIL
    with database.buka() as kon:
        lagi = layanan.mulai_mode_anak(kon, sessions.ambil_principal(hasil.token), hasil.token, anak.siswa_id)
    assert layanan.kembali_dengan_pin(lagi, PIN, KINI).status == layanan.BERHASIL


def test_ganti_pin_saja_tidak_membuat_sesi_usang(anak):
    token = mulai(anak)[1]
    with database.buka() as kon:
        ortu.pasang_pin(kon, anak.principal.id_akun, "1357", KINI)
    assert layanan.kembali_dengan_pin(token, "1357", KINI).status == layanan.BERHASIL


def test_tanda_tanpa_revisi_tidak_berlaku_untuk_pin(anak):
    with database.buka() as kon:
        akun = layanan.anak_milik(kon, anak.principal.id_akun, anak.siswa_id).akun
    token = sessions.buat_dari_principal(akun, mode_anak_oleh=anak.principal.id_akun)
    assert layanan.kembali_dengan_pin(token, PIN, KINI).status == layanan.PIN_TERKUNCI


def test_layar_kunci_hanya_menawarkan_sandi(server, keluarga):  # noqa: F811
    token = mulai(keluarga)[1]
    assert 'name="pin"' in minta(server, "/orang-tua/kunci", token=token)[1]
    auth.setel_sandi_orang_tua(keluarga.principal.id_akun, SANDI_BARU)
    for data in (None, {"pin": PIN}):
        kode, isi, _ = minta(server, "/orang-tua/kunci", token=token, data=data)
        assert kode == 200 and 'name="pin"' not in isi and 'name="sandi"' in isi
        assert "Sandi akun sudah diganti" in isi and "5 kali salah" not in isi


def test_guard_merah_saat_dimatikan(tmp_path):
    uji_mutasi(tmp_path, "akun_ortu_layanan.py", [("    if not konteks.pin_berlaku:\n", "    if False:\n")],
               Path(__file__).name, "pin_ditolak_sesudah_sandi", SALIN_TES)
