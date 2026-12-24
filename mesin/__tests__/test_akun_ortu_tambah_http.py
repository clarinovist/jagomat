"""Tambah anak dari akun orang tua lewat HTTP nyata: gerbang, validasi, kirim ulang, batas anak, dan mutation."""
import hashlib
import re
from pathlib import Path

import pytest

import admin_registration as reg
import akun_ortu_layanan as layanan
import akun_ortu_store as ortu
import auth
import database
from akun_ortu_kit import KINI, SANDI, WA, daftarkan
from harian_mutasi_kit import uji_mutasi
from test_akun_ortu_http import (akun_tanpa_anak, keadaan, keluarga, minta, server, token_ortu)  # noqa: F401

RUTE = "/orang-tua/anak/tambah"
NAMA = "Nadia Sintetis"


@pytest.fixture
def buka(server, tmp_path, monkeypatch):
    """Pendaftaran anak siap; sakelar akun orang tua sengaja dibiarkan mati."""
    monkeypatch.setenv("SAKELAR_BERKAS_DB", str(tmp_path / "tidak-ada-sakelar.db"))
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    monkeypatch.setenv("OSN_LEMBAGA_ANTREAN", str(server.lembaga))
    return server


def token_form(server, token) -> str:
    kode, isi, _ = minta(server, RUTE, token=token)
    assert kode == 200
    return re.search(r'name="token_form" value="([^"]+)"', isi)[1]


def isian(token_formulir, **ubah) -> dict:
    dasar = {"nama_lengkap": NAMA, "kelas_sekolah": "2", "setuju": "1", "token_form": token_formulir}
    return {kunci: nilai for kunci, nilai in {**dasar, **ubah}.items() if nilai is not None}


def anak_tersambung(hasil) -> tuple:
    with database.buka() as kon:
        return layanan.daftar_anak(kon, hasil.principal.id_akun)


def isi_penuh(server, hasil) -> None:
    """Tambah lewat layanan sampai satu kursi sebelum batas."""
    for nomor in range(len(anak_tersambung(hasil)), layanan.BATAS_ANAK - 1):
        layanan.tambah_anak(hasil.principal.id_akun, layanan.PermintaanAnak(
            operasi_id=f"tambah_uji_{nomor:06d}", token_domain=hashlib.sha256(f"isi-{nomor}".encode()).hexdigest(),
            nama_anak=f"Anak Sintetis {nomor}", kelas_sekolah=3, lembaga_id=server.lembaga), KINI)


def test_form_tambah_anak(buka, keluarga):
    kode, isi, tajuk = minta(buka, RUTE, token=token_ortu(keluarga))
    assert kode == 200 and tajuk["Cache-Control"] == "no-store"
    assert "Tambah anak" in isi and "Ayah/Bunda" in isi and 'name="nama_lengkap"' in isi
    assert isi.count('name="kelas_sekolah"') == 6 and 'name="setuju"' in isi and 'name="token_form"' in isi
    assert f'action="{RUTE}"' in isi and 'name="wa"' not in isi
    assert WA not in isi and WA[2:] not in isi


def test_tambah_anak_membuat_akun_internal_dan_sambungan(buka, keluarga):
    token = token_ortu(keluarga)
    kode, _, tajuk = minta(buka, RUTE, token=token, data=isian(token_form(buka, token)))
    assert (kode, tajuk["Location"]) == (303, "/orang-tua") and tajuk["Cache-Control"] == "no-store"
    lama, baru = anak_tersambung(keluarga)
    assert (baru.nama, baru.kelas_sekolah, baru.akun.peran) == (NAMA, 2, "murid")
    assert re.fullmatch(r"anak_[0-9a-f]{24}", baru.akun.pengguna) and baru.siswa_id != lama.siswa_id
    with database.buka() as kon:
        assert kon.execute("SELECT wa FROM kontak_akun WHERE id_akun = ?", (baru.akun.id_akun,)).fetchone()[0] == WA
    assert auth.autentikasi(baru.akun.pengguna, SANDI) is None
    _, beranda, _ = minta(buka, "/orang-tua", token=token)
    assert NAMA in beranda and "Raka Sintetis" in beranda


def test_orang_tua_tanpa_anak_bisa_menambah(buka):
    principal = akun_tanpa_anak()
    with database.buka() as kon:
        ortu.pasang_pin(kon, principal.id_akun, "4826", KINI)
    import sessions
    token = sessions.buat_dari_principal(principal)
    assert f'href="{RUTE}"' in minta(buka, "/orang-tua", token=token)[1]
    assert minta(buka, RUTE, token=token, data=isian(token_form(buka, token)))[0] == 303
    with database.buka() as kon:
        assert len(layanan.daftar_anak(kon, principal.id_akun)) == 1


def test_kirim_ulang_token_sama_tidak_menggandakan(buka, keluarga):
    token = token_ortu(keluarga)
    data = isian(token_form(buka, token))
    assert minta(buka, RUTE, token=token, data=data)[0] == 303
    awal = keadaan(buka)
    kode, _, tajuk = minta(buka, RUTE, token=token, data=data)
    assert (kode, tajuk["Location"]) == (303, "/orang-tua")
    assert len(anak_tersambung(keluarga)) == 2 and keadaan(buka)[2] == awal[2]


def test_token_sama_dengan_isian_lain_tidak_menambah(buka, keluarga):
    token = token_ortu(keluarga)
    data = isian(token_form(buka, token))
    minta(buka, RUTE, token=token, data=data)
    kode, isi, _ = minta(buka, RUTE, token=token, data={**data, "nama_lengkap": "Bima Sintetis"})
    assert kode == 400 and "Cek beranda dulu" in isi and len(anak_tersambung(keluarga)) == 2
    assert re.search(r'name="token_form" value="([^"]+)"', isi)[1] != data["token_form"]


@pytest.mark.parametrize("ubah,pesan", [
    ({"nama_lengkap": "  "}, "Nama lengkap anak wajib diisi"),
    ({"nama_lengkap": "N" * 81}, "maksimal 80 karakter"),
    ({"kelas_sekolah": None}, "Pilih kelas anak dulu"),
    ({"kelas_sekolah": "7"}, "Pilih kelas anak dulu"),
    ({"setuju": None}, "Centang persetujuan"),
], ids=["kosong", "panjang", "tanpa_kelas", "kelas_7", "tanpa_setuju"])
def test_isian_tidak_sah_ditolak_tanpa_efek(buka, keluarga, ubah, pesan):
    token = token_ortu(keluarga)
    formulir = token_form(buka, token)
    awal = keadaan(buka)
    kode, isi, _ = minta(buka, RUTE, token=token, data=isian(formulir, **ubah))
    assert kode == 400 and pesan in isi and keadaan(buka) == awal


@pytest.mark.parametrize("data", [
    {"nama_lengkap": NAMA, "kelas_sekolah": "2", "setuju": "1"},
    {"nama_lengkap": NAMA, "kelas_sekolah": "2", "setuju": "1", "token_form": "x", "wa": WA},
    [("token_form", "x"), ("token_form", "y")],
], ids=["tanpa_token", "field_asing", "ganda"])
def test_isian_cacat_400_tanpa_efek(buka, keluarga, data):
    token = token_ortu(keluarga)
    awal = keadaan(buka)
    assert minta(buka, RUTE, token=token, data=data)[0] == 400
    assert keadaan(buka) == awal


def test_token_palsu_ditolak_tanpa_efek(buka, keluarga):
    token = token_ortu(keluarga)
    awal = keadaan(buka)
    kode, isi, _ = minta(buka, RUTE, token=token, data=isian("palsu.palsu"))
    assert kode == 403 and "sudah tidak berlaku" in isi and keadaan(buka) == awal


@pytest.mark.parametrize("tutup", ["sakelar", "antrean", "admin"])
def test_pendaftaran_tertutup_tanpa_form_dan_tanpa_efek(buka, keluarga, monkeypatch, tutup):
    token = token_ortu(keluarga)
    formulir = token_form(buka, token)
    if tutup == "sakelar":
        monkeypatch.setenv("DAFTAR_AKUN_ANAK", "0")
    elif tutup == "antrean":
        monkeypatch.delenv("OSN_LEMBAGA_ANTREAN")
    else:
        monkeypatch.setattr(reg, "status", lambda _p: reg.StatusPendaftaran(True, False, "", 1))
    awal = keadaan(buka)
    kode, isi, _ = minta(buka, RUTE, token=token)
    assert kode == 200 and "belum dibuka" in isi and f'action="{RUTE}"' not in isi
    kode, isi, _ = minta(buka, RUTE, token=token, data=isian(formulir))
    assert kode == 403 and "belum dibuka" in isi and keadaan(buka) == awal


def test_batas_anak_per_akun(buka, keluarga):
    token = token_ortu(keluarga)
    isi_penuh(buka, keluarga)
    terlambat = isian(token_form(buka, token), nama_lengkap="Sembilan Sintetis")
    kedelapan = isian(token_form(buka, token), nama_lengkap="Delapan Sintetis")
    assert minta(buka, RUTE, token=token, data=kedelapan)[0] == 303
    assert layanan.BATAS_ANAK == 8 and len(anak_tersambung(keluarga)) == 8
    awal = keadaan(buka)
    kode, isi, _ = minta(buka, RUTE, token=token, data=terlambat)
    assert kode == 409 and "Hubungi tim" in isi and f'action="{RUTE}"' not in isi
    kode, isi, _ = minta(buka, RUTE, token=token)
    assert kode == 200 and "Hubungi tim" in isi and f'action="{RUTE}"' not in isi
    assert keadaan(buka) == awal
    assert minta(buka, RUTE, token=token, data=kedelapan)[0] == 303  # kirim ulang anak ke-8 tetap sah
    assert len(anak_tersambung(keluarga)) == 8


def test_daftar_terputus_dilanjutkan_dengan_form_yang_sama(buka, keluarga, monkeypatch):
    token = token_ortu(keluarga)
    data = isian(token_form(buka, token))
    asli = reg._publikasikan_profil
    monkeypatch.setattr(reg, "_publikasikan_profil", _gagal(OSError("rahasia-internal")))
    kode, isi, _ = minta(buka, RUTE, token=token, data=data)
    assert kode == 503 and "Coba kirim lagi" in isi and "rahasia-internal" not in isi
    assert data["token_form"] in isi
    monkeypatch.setattr(reg, "_publikasikan_profil", asli)
    assert minta(buka, RUTE, token=token, data=data)[0] == 303
    assert [a.nama for a in anak_tersambung(keluarga)] == ["Raka Sintetis", NAMA]


def _gagal(galat):
    def _palsu(*_a, **_k):
        raise galat
    return _palsu


def test_post_lintas_situs_ditolak(buka, keluarga):
    token = token_ortu(keluarga)
    data = isian(token_form(buka, token))
    awal = keadaan(buka)
    assert minta(buka, RUTE, token=token, data=data, header={"Sec-Fetch-Site": "cross-site"})[0] == 403
    assert keadaan(buka) == awal


def test_nama_kembar_keluarga_lain_tetap_baris_baru(buka, keluarga):
    lain = daftarkan(buka.lembaga, 2, wa="6281200000002", nama_anak=NAMA)
    token = token_ortu(keluarga)
    assert minta(buka, RUTE, token=token, data=isian(token_form(buka, token)))[0] == 303
    baru = anak_tersambung(keluarga)[1]
    assert baru.siswa_id != lain.siswa_id and baru.nama.startswith(NAMA)


TES = Path(__file__).name
SALIN = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + (
    "conftest.py", "test_akun_ortu_http.py", TES)


def test_guard_batas_anak_merah_saat_dimatikan(tmp_path):
    uji_mutasi(tmp_path, "akun_ortu_layanan.py",
               [("if belum and anak_penuh(kon, id_ortu):", "if False:")], TES, "test_batas_anak_per_akun", SALIN)
