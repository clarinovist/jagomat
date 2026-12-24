"""Layanan akun orang tua: pendaftaran idempoten, masuk dengan nomor, mode anak, PIN, dan mutation guard-nya."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

import admin_registration as reg
import akun_ortu_layanan as layanan
import akun_ortu_store as ortu
import auth
import database
import laju_masuk
import sessions
from akun_ortu_kit import KINI, PIN, SANDI, WA, WA_LAIN, daftarkan, mulai, pasang_pin, permintaan, siapkan
from harian_mutasi_kit import uji_mutasi


@pytest.fixture
def lembaga(tmp_path, monkeypatch):
    monkeypatch.setattr(laju_masuk, "_RIWAYAT", {})
    return siapkan(tmp_path, monkeypatch)


def _hitung(tabel):
    with database.buka() as kon:
        return kon.execute("SELECT COUNT(*) FROM " + tabel).fetchone()[0]


def _akun_ortu():
    return [a for a in auth.muat_akun() if a["peran"] == "orang_tua"]


def _gagal_pin():
    with database.buka() as kon:
        return kon.execute("SELECT gagal_beruntun FROM ortu_pin").fetchone()[0]


# --- pendaftaran -------------------------------------------------------------------------------------------


def test_daftar_membuat_dua_akun_dan_satu_anak_tersambung(lembaga):
    hasil = daftarkan(lembaga)
    assert hasil.principal.peran == "orang_tua"
    with database.buka() as kon:
        anak, = layanan.daftar_anak(kon, hasil.principal.id_akun)
    assert (anak.siswa_id, anak.nama, anak.kelas_sekolah, anak.akun.peran) == (hasil.siswa_id, "Raka Sintetis", 4, "murid")
    teks = json.dumps(auth.muat_sandi(auth.BERKAS_SANDI))
    assert WA not in teks and "Raka" not in teks and SANDI not in teks


def test_ulang_dengan_token_sama_tidak_menggandakan(lembaga):
    assert daftarkan(lembaga) == daftarkan(lembaga)
    assert (_hitung("siswa"), _hitung("ortu_login"), _hitung("wali_anak"), len(_akun_ortu())) == (1, 1, 1, 1)


def test_nomor_terdaftar_ditolak_tanpa_efek(lembaga):
    daftarkan(lembaga)
    awal = auth.BERKAS_SANDI.read_bytes()
    with pytest.raises(ortu.NomorSudahTerdaftar):
        daftarkan(lembaga, 2, nama_anak="Nadia Sintetis", sandi="sandi-lain-sintetis")
    assert auth.BERKAS_SANDI.read_bytes() == awal
    assert (_hitung("siswa"), _hitung("wali_anak")) == (1, 1)


def test_dua_pendaftaran_serentak_nomor_sama_hanya_satu_yang_jadi(lembaga):
    def coba(nomor):
        try:
            return daftarkan(lembaga, nomor)
        except ortu.NomorSudahTerdaftar:
            return None

    with ThreadPoolExecutor(2) as kolam:
        hasil = list(kolam.map(coba, (1, 2)))
    assert sum(h is not None for h in hasil) == 1
    assert (_hitung("siswa"), len(_akun_ortu())) == (1, 1)


def test_anak_gagal_didaftarkan_membatalkan_akun_dan_membebaskan_nomor(lembaga):
    with pytest.raises(reg.AntreanBelumSiap):
        daftarkan(lembaga + 99)
    assert (_hitung("ortu_login"), _akun_ortu()) == (0, [])
    assert daftarkan(lembaga, 2, sandi="sandi-lain-sintetis").siswa_id


def test_putus_setelah_akun_terbit_dilanjutkan_token_sama(lembaga, monkeypatch):
    asli = layanan._daftarkan_anak
    monkeypatch.setattr(layanan, "_batalkan_akun", lambda _id: None)  # seperti proses mati di tengah

    def putus(*_):
        raise OSError("putus")

    monkeypatch.setattr(layanan, "_daftarkan_anak", putus)
    with pytest.raises(OSError):
        daftarkan(lembaga)
    monkeypatch.setattr(layanan, "_daftarkan_anak", asli)
    assert daftarkan(lembaga).siswa_id
    assert (_hitung("siswa"), len(_akun_ortu())) == (1, 1)


def test_gagal_ulang_setelah_anak_ada_tidak_menghapus_akun(lembaga, monkeypatch):
    hasil = daftarkan(lembaga)

    def putus(*_):
        raise ValueError("putus")

    monkeypatch.setattr(layanan, "_daftarkan_anak", putus)
    with pytest.raises(ValueError):
        daftarkan(lembaga)
    layanan._batalkan_akun(hasil.principal.id_akun)
    assert len(_akun_ortu()) == 1 and _hitung("ortu_login") == 1


def test_nomor_yatim_dari_pendaftaran_terputus_bisa_dipakai_lagi(lembaga):
    with database.buka() as kon:
        ortu.daftarkan_login(kon, "akun_" + "9" * 32, WA, KINI)
    assert daftarkan(lembaga).siswa_id
    assert _hitung("ortu_login") == 1


def test_sandi_json_tak_terbaca_tidak_membuat_nomor_tampak_yatim(lembaga):
    daftarkan(lembaga)
    auth.BERKAS_SANDI.write_text("{rusak", encoding="utf-8")
    with pytest.raises(auth.AkunTakTerbaca):
        daftarkan(lembaga, 2)
    assert _hitung("ortu_login") == 1


def test_rahasia_tidak_ikut_repr(lembaga):
    minta = permintaan(lembaga)
    teks = repr(minta) + repr(layanan.HasilKembali("berhasil", "token-rahasia"))
    for rahasia in (WA, SANDI, minta.token_domain, "Raka", "token-rahasia"):
        assert rahasia not in teks


# --- masuk -------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("isian", ["081200000001", "0812-0000-0001", "+62 812 0000 0001", WA])
def test_semua_bentuk_nomor_menuju_akun_dan_hitungan_yang_sama(lembaga, isian):
    hasil = daftarkan(lembaga)
    nama, kunci = layanan.identitas_masuk(isian)
    assert auth.autentikasi(nama, SANDI) == hasil.principal
    assert kunci == layanan.identitas_masuk(WA)[1] and "81200000001" not in kunci


def test_nomor_tak_dikenal_dan_nama_biasa(lembaga):
    nama, kunci = layanan.identitas_masuk("081299999999")
    assert auth.autentikasi(nama, SANDI) is None and "99999999" not in kunci
    assert layanan.identitas_masuk("raka.p") == ("raka.p", "raka.p")


# --- mode anak ---------------------------------------------------------------------------------------------


def test_mulai_menukar_sesi_dan_menutup_sesi_orang_tua(lembaga):
    hasil = daftarkan(lembaga)
    pasang_pin(hasil)
    lama, anak = mulai(hasil)
    assert sessions.ambil_principal(lama) is None
    assert sessions.ambil_principal(anak).peran == "murid"
    assert sessions.asal_mode_anak(anak) == hasil.principal.id_akun


def test_mulai_tanpa_pin_ditolak_dan_sesi_tetap(lembaga):
    hasil = daftarkan(lembaga)
    token = sessions.buat_dari_principal(hasil.principal)
    with database.buka() as kon, pytest.raises(layanan.PinBelumAda):
        layanan.mulai_mode_anak(kon, hasil.principal, token, hasil.siswa_id)
    assert sessions.ambil_principal(token) is not None


def test_anak_keluarga_lain_atau_yang_dicabut_tidak_terbuka(lembaga):
    satu, dua = daftarkan(lembaga), daftarkan(lembaga, 2, wa=WA_LAIN, nama_anak="Nadia Sintetis")
    pasang_pin(satu)
    token = sessions.buat_dari_principal(satu.principal)
    with database.buka() as kon:
        assert layanan.mulai_mode_anak(kon, satu.principal, token, dua.siswa_id) is None
        ortu.cabut(kon, satu.principal.id_akun, satu.siswa_id, "admin", "uji", KINI)
        assert layanan.mulai_mode_anak(kon, satu.principal, token, satu.siswa_id) is None
    assert sessions.ambil_principal(token) is not None


# --- kembali -----------------------------------------------------------------------------------------------


@pytest.fixture
def mode_anak(lembaga):
    hasil = daftarkan(lembaga)
    pasang_pin(hasil)
    return hasil, mulai(hasil)[1]


def test_pin_benar_membuka_orang_tua_dan_menutup_sesi_anak(mode_anak):
    hasil, token = mode_anak
    kembali = layanan.kembali_dengan_pin(token, PIN, KINI)
    assert kembali.status == layanan.BERHASIL
    assert sessions.ambil_principal(kembali.token).id_akun == hasil.principal.id_akun
    assert sessions.ambil_principal(token) is None


def test_lima_kali_salah_mengunci_sampai_sandi(mode_anak):
    _, token = mode_anak
    status = [layanan.kembali_dengan_pin(token, "0000", KINI).status for _ in range(5)]
    assert status == [layanan.PIN_SALAH] * 4 + [layanan.PIN_TERKUNCI]
    assert _gagal_pin() == 5  # tersimpan, bukan tergulung
    assert layanan.kembali_dengan_pin(token, PIN, KINI).status == layanan.PIN_TERKUNCI
    assert layanan.kembali_dengan_sandi(token, "sandi-salah-sintetis", "ip", KINI).status == layanan.SANDI_SALAH
    assert _gagal_pin() == 5
    assert layanan.kembali_dengan_sandi(token, SANDI, "ip", KINI).status == layanan.BERHASIL
    assert _gagal_pin() == 0


def test_tebakan_sandi_dibatasi(mode_anak):
    _, token = mode_anak
    for _ in range(laju_masuk.BATAS_GAGAL):
        layanan.kembali_dengan_sandi(token, "sandi-salah-sintetis", "ip", KINI)
    assert layanan.kembali_dengan_sandi(token, SANDI, "ip", KINI).status == layanan.LAJU_PENUH


def test_login_anak_biasa_tidak_bisa_memakai_pin(mode_anak):
    hasil, _ = mode_anak
    with database.buka() as kon:
        akun = layanan.anak_milik(kon, hasil.principal.id_akun, hasil.siswa_id).akun
    biasa = sessions.buat_dari_principal(akun)
    assert layanan.kembali_dengan_pin(biasa, PIN, KINI).status == layanan.TIDAK_BERLAKU
    assert layanan.kembali_dengan_sandi(biasa, SANDI, "ip", KINI).status == layanan.TIDAK_BERLAKU
    assert layanan.kembali_dengan_pin(None, PIN, KINI).status == layanan.TIDAK_BERLAKU
    assert sessions.ambil_principal(biasa) is not None


def test_sambungan_dicabut_saat_belajar_menutup_jalan_kembali(mode_anak):
    hasil, token = mode_anak
    with database.buka() as kon:
        ortu.cabut(kon, hasil.principal.id_akun, hasil.siswa_id, "admin", "uji", KINI)
    assert layanan.kembali_dengan_pin(token, PIN, KINI).status == layanan.TIDAK_BERLAKU
    assert sessions.ambil_principal(token) is not None


def test_akun_orang_tua_dihapus_menutup_jalan_kembali(mode_anak):
    hasil, token = mode_anak
    auth.hapus_akun_orang_tua(hasil.principal.id_akun)
    assert layanan.kembali_dengan_pin(token, PIN, KINI).status == layanan.TIDAK_BERLAKU


def test_ganti_pin_wajib_sandi(lembaga):
    hasil = daftarkan(lembaga)
    with database.buka() as kon:
        layanan.atur_pin(kon, hasil.principal, PIN, None, KINI)
        for sandi in (None, "", "sandi-salah-sintetis"):
            with pytest.raises(layanan.SandiPerlu):
                layanan.atur_pin(kon, hasil.principal, "1357", sandi, KINI)
        layanan.atur_pin(kon, hasil.principal, "1357", SANDI, KINI)
        assert ortu.periksa_pin(kon, hasil.principal.id_akun, "1357", KINI) == ortu.PIN_COCOK


# --- mutation ----------------------------------------------------------------------------------------------

TES = Path(__file__).name
SALIN = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + ("conftest.py", TES)
M = "akun_ortu_layanan.py"


@pytest.mark.parametrize("ganti,tes", [
    ([("not ortu.tersambung(kon, id_ortu, siswa_id):\n        return None\n    pengguna", "False:\n        return None\n    pengguna")],
     "test_anak_keluarga_lain"),
    ([("        sessions.hapus(token_ortu)\n", "        pass\n")], "test_mulai_menukar_sesi"),
    ([("    if not ortu.ada_pin(kon, principal.id_akun):\n        raise PinBelumAda()\n", "")], "test_mulai_tanpa_pin"),
    ([("    sessions.hapus(token_anak)\n", "")], "test_pin_benar_membuka"),
    ([("    if hasil != ortu.PIN_COCOK:\n        return HasilKembali(hasil)\n", "")], "test_lima_kali_salah"),
    ([("siswa_id is None or not ortu.tersambung(kon, id_ortu, siswa_id) or", "siswa_id is None or")],
     "test_sambungan_dicabut"),
    ([("    if laju_masuk.sedang_diblokir(kunci, kunci_ip):\n        return HasilKembali(LAJU_PENUH)\n", "")],
     "test_tebakan_sandi"),
    ([("akun = auth.muat_akun_ketat()", "akun = auth.muat_akun()")], "test_sandi_json_tak_terbaca"),
    ([("            raise SandiPerlu()\n", "            pass\n")], "test_ganti_pin_wajib_sandi"),
], ids=["kepemilikan", "tutup_ortu", "wajib_pin", "tutup_anak", "cek_pin", "sambungan", "laju", "akun_ketat", "ganti_pin"])
def test_guard_merah_saat_dimatikan(tmp_path, ganti, tes):
    uji_mutasi(tmp_path, M, ganti, TES, tes, SALIN)
