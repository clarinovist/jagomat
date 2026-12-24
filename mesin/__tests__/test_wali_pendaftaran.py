"""Fondasi akun orang tua di berkas bersidik kontrak: pendaftaran anak berwali dan operasi akun di `auth`."""
from pathlib import Path

import pytest

import admin_registration as reg
import akun_ortu_store as ortu
import auth
import database
from harian_mutasi_kit import uji_mutasi
from test_registration_anak import WA, _daftar, _mode, _tabel, _tanpa_efek, kasus  # noqa: F401

WALI = "akun_" + "1" * 32
WALI_LAIN = "akun_" + "2" * 32
SANDI = "sandi-ortu-sintetis"


@pytest.fixture
def berwali(kasus):  # noqa: F811
    paths, _ = kasus
    with database.buka(paths[2]) as kon:
        ortu.daftarkan_login(kon, WALI, WA, 1)
        ortu.daftarkan_login(kon, WALI_LAIN, "081200000002", 1)
    auth.terbitkan_akun_orang_tua(WALI, SANDI, paths[1])
    return kasus


def _wali(paths, siswa_id):
    with database.buka(paths[2]) as kon:
        return ortu.wali_dari(kon, siswa_id)


# --- pendaftaran anak berwali --------------------------------------------------------------------------


def test_anak_langsung_tersambung_dan_replay_tidak_menggandakan(berwali):
    paths, _ = berwali
    akun = _daftar(berwali, mode_anak=_mode(berwali, wali=WALI))
    assert _wali(paths, akun.siswa_id) == WALI
    ulang = _daftar(berwali, mode_anak=_mode(berwali, wali=WALI))
    assert ulang.siswa_id == akun.siswa_id and not ulang.baru
    assert _tabel(paths, "SELECT COUNT(*) FROM wali_anak") == [(1,)]


def test_tanpa_wali_tidak_menyambungkan_walau_nomor_sama(berwali):
    akun = _daftar(berwali, mode_anak=_mode(berwali))
    assert _wali(berwali[0], akun.siswa_id) is None


@pytest.mark.parametrize("ubah", [
    dict(wali="bukan-id"), dict(wali=WALI_LAIN), dict(wali="akun_" + "9" * 32), dict(wali=WALI, pin="4821"),
], ids=["bentuk", "login_tanpa_akun", "tak_terdaftar", "dengan_pin_tirai"])
def test_wali_tidak_sah_ditolak_tanpa_efek(berwali, ubah):
    with pytest.raises(ValueError):
        _daftar(berwali, mode_anak=_mode(berwali, **ubah))
    _tanpa_efek(berwali[0])


def test_wali_harus_berperan_orang_tua(berwali):
    """Id guru sengaja diberi baris login supaya trigger DB lolos: yang menolak harus pemeriksaan peran."""
    paths, _ = berwali
    guru = auth.cari_akun("koordinator-jagomat", paths[1])["id_akun"]
    with database.buka(paths[2]) as kon:
        ortu.daftarkan_login(kon, guru, "081200000003", 1)
    with pytest.raises(ValueError, match="wali pendaftar"):
        _daftar(berwali, mode_anak=_mode(berwali, wali=guru))
    _tanpa_efek(berwali[0])


def test_replay_dengan_wali_lain_ditolak(berwali):
    paths, _ = berwali
    akun = _daftar(berwali, mode_anak=_mode(berwali, wali=WALI))
    auth.terbitkan_akun_orang_tua(WALI_LAIN, SANDI, paths[1])
    for lain in (WALI_LAIN, None):
        with pytest.raises(ValueError):
            _daftar(berwali, mode_anak=_mode(berwali, wali=lain))
    assert _wali(paths, akun.siswa_id) == WALI


@pytest.mark.parametrize("titik", ["sebelum_intent", "setelah_intent", "setelah_db", "setelah_auth"])
def test_putus_di_tiap_titik_pulih_tanpa_duplikat(berwali, titik):
    paths, _ = berwali
    with pytest.raises(RuntimeError):
        _daftar(berwali, mode_anak=_mode(berwali, wali=WALI), failpoint=titik)
    akun = _daftar(berwali, mode_anak=_mode(berwali, wali=WALI))
    assert _wali(paths, akun.siswa_id) == WALI
    assert _tabel(paths, "SELECT COUNT(*) FROM siswa") == [(1,)]
    assert _tabel(paths, "SELECT COUNT(*) FROM wali_anak") == [(1,)]


# --- operasi akun ----------------------------------------------------------------------------------------


@pytest.fixture
def akun(tmp_path):
    p = tmp_path / "sandi.json"
    auth.tambah_akun("admin-uji", "sandi-admin-sintetis", "admin", p)
    auth.tambah_akun("raka.uji", "sandi-anak-sintetis", "murid", p, siswa_id=7)
    auth.tambah_akun("nadia.uji", "sandi-anak-sintetis", "murid", p, siswa_id=8)
    auth.terbitkan_akun_orang_tua(WALI, SANDI, p)
    return p


def test_terbitkan_idempoten_dan_sandi_beda_ditolak(akun):
    awal = akun.read_bytes()
    assert auth.terbitkan_akun_orang_tua(WALI, SANDI, akun).id_akun == WALI
    with pytest.raises(ValueError):
        auth.terbitkan_akun_orang_tua(WALI, "sandi-lain-sintetis", akun)
    assert akun.read_bytes() == awal


def test_terbitkan_tidak_mengambil_alih_akun_berperan_lain(akun):
    murid = auth.cari_akun("raka.uji", akun)
    with pytest.raises(ValueError):
        auth.terbitkan_akun_orang_tua(murid["id_akun"], "sandi-anak-sintetis", akun)
    assert auth.cari_akun("raka.uji", akun) == murid


def test_setel_sandi_orang_tua_menaikkan_revisi(akun):
    baru = auth.setel_sandi_orang_tua(WALI, "sandi-baru-sintetis", akun)
    assert baru.revisi_auth == 2
    nama = auth.nama_akun_orang_tua(WALI)
    assert auth.autentikasi(nama, SANDI, akun) is None
    assert auth.autentikasi(nama, "sandi-baru-sintetis", akun).peran == "orang_tua"


def test_setel_sandi_orang_tua_tidak_menyentuh_peran_lain(akun):
    awal = akun.read_bytes()
    assert auth.setel_sandi_orang_tua(auth.cari_akun("admin-uji", akun)["id_akun"], "x" * 12, akun) is None
    assert akun.read_bytes() == awal


def test_setel_login_murid_mengganti_nama_dan_menjaga_siswa(akun):
    id_akun = auth.cari_akun("raka.uji", akun)["id_akun"]
    auth.setel_login_murid(id_akun, "raka.baru", "sandi-baru-sintetis", akun)
    assert auth.cari_akun("raka.uji", akun) is None
    hasil = auth.cari_akun("raka.baru", akun)
    assert (hasil["id_akun"], hasil["siswa_id"], hasil["revisi_auth"]) == (id_akun, 7, 2)


@pytest.mark.parametrize("nama", ["NADIA.uji", "admin-uji", "  ", None])
def test_setel_login_murid_nama_terpakai_atau_kosong_ditolak(akun, nama):
    awal = akun.read_bytes()
    with pytest.raises(ValueError):
        auth.setel_login_murid(auth.cari_akun("raka.uji", akun)["id_akun"], nama, "sandi-baru-sintetis", akun)
    assert akun.read_bytes() == awal


def test_setel_login_murid_menolak_akun_bukan_murid(akun):
    assert auth.setel_login_murid(WALI, "nama.baru", "sandi-baru-sintetis", akun) is None


def test_hapus_akun_orang_tua_hanya_peran_itu(akun):
    assert auth.hapus_akun_orang_tua(auth.cari_akun("raka.uji", akun)["id_akun"], akun) is False
    assert auth.hapus_akun_orang_tua(WALI, akun) is True
    assert auth.cari_akun_id(WALI, "orang_tua", akun) is None
    assert auth.cari_akun("raka.uji", akun) is not None


def test_nomor_dan_hapus_login(berwali):
    paths, _ = berwali
    anak = _daftar(berwali, mode_anak=_mode(berwali, wali=WALI))
    with database.buka(paths[2]) as kon:
        assert ortu.nomor_dari(kon, WALI) == WA
        with pytest.raises(ortu.AkunMasihTersambung):
            ortu.hapus_login(kon, WALI)
        ortu.cabut(kon, WALI, anak.siswa_id, "admin", "uji", 2)
        assert ortu.hapus_login(kon, WALI) is True
        assert ortu.nomor_dari(kon, WALI) is None


# --- mutation --------------------------------------------------------------------------------------------

TES = Path(__file__).name
SALIN = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + (
    "conftest.py", TES, "test_registration_anak.py")


@pytest.mark.parametrize("berkas,ganti,tes", [
    ("admin_registration.py", [("a.get('peran') == auth.PERAN_ORANG_TUA for a in akun", "True for a in akun")],
     "test_wali_harus_berperan"),
    ("admin_registration.py", [("            sidik = _sidik_registrasi((sidik, 'wali', mode_anak.wali))\n",
                                "            pass\n")], "test_replay_dengan_wali_lain"),
    ("auth.py", [('            if (lama.get("peran") != PERAN_ORANG_TUA or lama.get("id_akun") != id_akun\n',
                  '            if (False\n')], "test_terbitkan_tidak_mengambil_alih"),
], ids=["peran_wali", "sidik_wali", "ambil_alih"])
def test_guard_merah_saat_dimatikan(tmp_path, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN)
