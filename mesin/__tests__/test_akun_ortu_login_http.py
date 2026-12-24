"""Login anak sendiri dan ganti sandi akun lewat HTTP nyata, matriks peran rute kelola, laju bersama, dan mutation."""
import json
from pathlib import Path

import pytest

import admin_registration as reg
import admin_store
import akun_ortu_layanan as layanan
import akun_ortu_store as ortu
import auth
import database
import laju_masuk
import sessions
from akun_ortu_kit import KINI, KOORDINATOR, PIN, SANDI, WA, WA_LAIN, daftarkan, mulai, pasang_pin
from harian_mutasi_kit import uji_mutasi
from test_akun_ortu_http import (BERANDA, KUNCI, MASUK, OK, PERAN, TIDAK, _identitas, akun_anak, keadaan, keluarga,
                                 kuki_baru, minta, server, tanpa_pin, token_ortu)  # noqa: F401

LOGIN = "/orang-tua/anak/{}/login"
SANDI_RUTE = "/orang-tua/sandi"
TAMBAH = "/orang-tua/anak/tambah"
NAMA_LOGIN = "raka.sintetis"
SANDI_ANAK = "sandi-anak-sintetis"
SANDI_BARU = "sandi-ortu-baru-sintetis"
SALAH = "sandi-salah-sintetis"


def isian_login(**ubah) -> dict:
    return {"nama_login": NAMA_LOGIN, "sandi_anak": SANDI_ANAK, "sandi": SANDI, **ubah}


def isian_sandi(**ubah) -> dict:
    return {"sandi_lama": SANDI, "sandi_baru": SANDI_BARU, "sandi_ulang": SANDI_BARU, **ubah}


def kirim_login(server, hasil, token, **ubah):
    return minta(server, LOGIN.format(hasil.siswa_id), token=token, data=isian_login(**ubah))


# --- matriks peran -----------------------------------------------------------------------------------------

MATRIKS = {
    ("GET", TAMBAH): (MASUK, OK, TIDAK, TIDAK, KUNCI, TIDAK, TIDAK),
    ("GET", SANDI_RUTE): (MASUK, OK, TIDAK, TIDAK, KUNCI, TIDAK, TIDAK),
    ("GET", LOGIN): (MASUK, OK, TIDAK, TIDAK, KUNCI, TIDAK, TIDAK),
    ("POST", TAMBAH): (MASUK, (403, None), TIDAK, TIDAK, TIDAK, TIDAK, TIDAK),  # pendaftaran anak mati
    ("POST", SANDI_RUTE): (MASUK, BERANDA, TIDAK, TIDAK, TIDAK, TIDAK, TIDAK),
    ("POST", LOGIN): (MASUK, OK, TIDAK, TIDAK, TIDAK, TIDAK, TIDAK),
}
ISIAN = {TAMBAH: {"token_form": "x"}, SANDI_RUTE: isian_sandi(), LOGIN: isian_login()}


@pytest.mark.parametrize("peran", PERAN)
@pytest.mark.parametrize("metode,rute", list(MATRIKS), ids=[m + " " + r for m, r in MATRIKS])
def test_matriks_peran(server, keluarga, monkeypatch, metode, rute, peran):
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "0")
    identitas = _identitas(keluarga, peran)
    data = ISIAN[rute] if metode == "POST" else None
    acuan = minta(server, "/rute-tidak-ada", token=_identitas(keluarga, "guru")["token"],
                  data={} if metode == "POST" else None)
    awal = keadaan(server)
    kode, isi, tajuk = minta(server, rute.format(keluarga.siswa_id), data=data, **identitas)
    harap_kode, harap_lokasi = MATRIKS[(metode, rute)][PERAN.index(peran)]
    assert (kode, tajuk.get("Location")) == (harap_kode, harap_lokasi)
    assert tajuk.get("Cache-Control") == "no-store"
    if harap_kode == 404:
        assert acuan[0] == 404 and isi == acuan[1]
    if peran != "ortu" or metode == "GET":
        assert keadaan(server) == awal


# --- beranda -----------------------------------------------------------------------------------------------


def test_beranda_memuat_tautan_kelola(server, keluarga):
    _, isi, _ = minta(server, "/orang-tua", token=token_ortu(keluarga))
    assert f'href="{TAMBAH}"' in isi and "Tambah anak" in isi
    assert f'href="{LOGIN.format(keluarga.siswa_id)}"' in isi and "Login anak di HP sendiri" in isi
    assert f'href="{SANDI_RUTE}"' in isi and "Ganti sandi" in isi and "Ganti PIN" in isi


# --- login anak --------------------------------------------------------------------------------------------


def test_form_login_anak(server, keluarga):
    kode, isi, tajuk = minta(server, LOGIN.format(keluarga.siswa_id), token=token_ortu(keluarga))
    assert kode == 200 and tajuk["Cache-Control"] == "no-store"
    assert "Raka Sintetis" in isi and "Ayah/Bunda" in isi
    assert 'name="nama_login"' in isi and 'name="sandi_anak"' in isi and 'name="sandi"' in isi
    assert "kolom-sandi" in isi and "anak_" not in isi and WA not in isi


def test_login_anak_tersimpan_dan_sesi_lama_anak_mati(server, keluarga):
    internal = akun_anak(keluarga)
    di_hp_anak = sessions.buat_dari_principal(internal)
    mode_anak = mulai(keluarga)[1]
    token = token_ortu(keluarga)
    kode, isi, tajuk = kirim_login(server, keluarga, token)
    assert kode == 200 and tajuk["Cache-Control"] == "no-store" and "Set-Cookie" not in tajuk
    assert NAMA_LOGIN in isi and SANDI_ANAK not in isi and SANDI not in isi
    baru = auth.autentikasi(NAMA_LOGIN, SANDI_ANAK)
    assert (baru.peran, baru.id_akun) == ("murid", internal.id_akun) and baru.revisi_auth > internal.revisi_auth
    assert sessions.ambil_principal(di_hp_anak) is None and sessions.ambil_principal(mode_anak) is None
    assert sessions.ambil_principal(token) is not None and akun_anak(keluarga).pengguna == NAMA_LOGIN
    assert minta(server, "/murid", token=sessions.buat_dari_principal(baru))[0] == 200
    assert f'value="{NAMA_LOGIN}"' in minta(server, LOGIN.format(keluarga.siswa_id), token=token)[1]


def test_ganti_sandi_login_anak_dengan_nama_tetap(server, keluarga):
    token = token_ortu(keluarga)
    kirim_login(server, keluarga, token)
    assert kirim_login(server, keluarga, token, sandi_anak="sandi-anak-kedua")[0] == 200
    assert auth.autentikasi(NAMA_LOGIN, "sandi-anak-kedua") is not None
    assert auth.autentikasi(NAMA_LOGIN, SANDI_ANAK) is None


@pytest.mark.parametrize("ubah,pesan", [
    ({"nama_login": " "}, "Nama login anak wajib diisi."),
    ({"nama_login": "ab"}, "Nama login hanya boleh"),
    ({"nama_login": "raka sintetis"}, "Nama login hanya boleh"),
    ({"nama_login": "081200000001"}, "tidak boleh berupa nomor HP"),
    ({"nama_login": "+62 812-0000-0001"}, "tidak boleh berupa nomor HP"),
    ({"nama_login": "anak_" + "a" * 24}, "tidak bisa dipakai"),
    ({"nama_login": "ORTU_" + "b" * 32}, "tidak bisa dipakai"),
    ({"sandi_anak": "pendek7"}, "Sandi anak minimal 8 karakter."),
    ({"sandi_anak": "p" * 4097}, "Sandi anak maksimal"),
    ({"sandi": ""}, "Isi sandi akun Ayah/Bunda."),
], ids=["kosong", "pendek", "spasi", "nomor", "nomor_plus", "nama_anak", "nama_ortu", "sandi_pendek",
        "sandi_panjang", "tanpa_sandi_ortu"])
def test_isian_login_tidak_sah_tanpa_efek(server, keluarga, ubah, pesan):
    token = token_ortu(keluarga)
    awal = keadaan(server)
    kode, isi, _ = kirim_login(server, keluarga, token, **ubah)
    assert kode == 400 and pesan in isi and keadaan(server) == awal
    assert SANDI not in isi and SANDI_ANAK not in isi and "0812" not in isi and "812-0000" not in isi


@pytest.mark.parametrize("data", [
    {"nama_login": NAMA_LOGIN, "sandi_anak": SANDI_ANAK},
    {**isian_login(), "peran": "guru"},
    [("sandi", SANDI), ("sandi", SANDI)],
], ids=["kurang", "asing", "ganda"])
def test_isian_login_cacat_400(server, keluarga, data):
    token = token_ortu(keluarga)
    awal = keadaan(server)
    assert minta(server, LOGIN.format(keluarga.siswa_id), token=token, data=data)[0] == 400
    assert keadaan(server) == awal


def _cadangkan_nama(server, alias) -> None:
    """Pendaftaran yang terputus sebelum akun terbit: namanya sudah dicadangkan."""
    with pytest.raises(reg.RegistrasiBelumSelesai):
        reg.daftar_dengan_profil(
            admin_store.BAWAAN, auth.BERKAS_SANDI, database.BAWAAN, operasi_id="daftar_cadang_000001",
            alias=alias, sandi="sandi-cadangan-sintetis", token_form="f" * 64, nama_anak="Cadangan Sintetis",
            kelas_sekolah=3, sekarang=KINI, wa=WA_LAIN, failpoint="setelah_db",
            mode_anak=reg.ModeAnak(lembaga_id=server.lembaga, setuju=True))


@pytest.mark.parametrize("sumber", ["guru", "anak_lain", "pemilik", "cadangan"])
def test_nama_terpakai_ditolak_ramah_tanpa_efek(server, keluarga, sumber):
    nama = {"guru": KOORDINATOR.upper(), "anak_lain": "bima.sintetis", "pemilik": "pemilik.lama",
            "cadangan": "nama.dicadangkan"}[sumber]
    if sumber == "anak_lain":
        lain = daftarkan(server.lembaga, 2, wa=WA_LAIN, nama_anak="Bima Sintetis")
        auth.setel_login_murid(akun_anak(lain).id_akun, nama, "sandi-anak-lain")
    elif sumber == "pemilik":
        with database.buka() as kon:
            database.tambah_siswa(kon, "Arsip Sintetis", "P3", pemilik=nama)
    elif sumber == "cadangan":
        _cadangkan_nama(server, nama)
    token = token_ortu(keluarga)
    awal = keadaan(server)
    kode, isi, _ = kirim_login(server, keluarga, token, nama_login=nama)
    assert kode == 200 and "Nama login sudah dipakai. Pakai nama lain, ya." in isi
    assert keadaan(server) == awal and "Bima" not in isi and SANDI_ANAK not in isi


def test_sandi_orang_tua_salah_tanpa_efek(server, keluarga):
    token = token_ortu(keluarga)
    awal = keadaan(server)
    kode, isi, _ = kirim_login(server, keluarga, token, sandi=SALAH)
    assert kode == 200 and "belum cocok" in isi and keadaan(server) == awal
    assert SALAH not in isi and SANDI_ANAK not in isi


def test_login_anak_keluarga_lain_404_identik_tanpa_efek(server, keluarga):
    lain = daftarkan(server.lembaga, 2, wa=WA_LAIN, nama_anak="Nadia Sintetis")
    token = token_ortu(keluarga)
    for data in (None, isian_login()):
        acuan = minta(server, "/rute-tidak-ada", token=_identitas(keluarga, "guru")["token"],
                      data=None if data is None else {})
        awal = keadaan(server)
        for id_teks in (str(lain.siswa_id), "999999", "0", "abc"):
            kode, isi, _ = minta(server, LOGIN.format(id_teks), token=token, data=data)
            assert (kode, isi) == (404, acuan[1]), id_teks
        assert keadaan(server) == awal


def test_akun_warisan_tanpa_siswa_id_diarahkan_ke_tim(server, keluarga):
    """Akun itu terhubung lewat namanya; mengganti nama akan memutus anak dari riwayatnya."""
    mentah = json.loads(auth.BERKAS_SANDI.read_text())
    internal = akun_anak(keluarga).pengguna
    akun = [{**{k: v for k, v in a.items() if k != "siswa_id"}, "pengguna": "Raka Sintetis"}
            if a["pengguna"] == internal else a for a in mentah["akun"]]
    auth.BERKAS_SANDI.write_text(json.dumps({**mentah, "akun": akun}))
    token = token_ortu(keluarga)
    awal = keadaan(server)
    kode, isi, _ = minta(server, LOGIN.format(keluarga.siswa_id), token=token)
    assert kode == 200 and "Hubungi tim" in isi and 'name="nama_login"' not in isi
    kode, isi, _ = kirim_login(server, keluarga, token)
    assert kode == 409 and "Hubungi tim" in isi and keadaan(server) == awal


# --- ganti sandi -------------------------------------------------------------------------------------------


def test_form_ganti_sandi(server, keluarga):
    kode, isi, _ = minta(server, SANDI_RUTE, token=token_ortu(keluarga))
    assert kode == 200 and "Ayah/Bunda" in isi and "kolom-sandi" in isi
    for nama in ("sandi_lama", "sandi_baru", "sandi_ulang"):
        assert f'name="{nama}"' in isi


def test_ganti_sandi_mematikan_sesi_lama_dan_menerbitkan_yang_baru(server, keluarga):
    token, perangkat_lain = token_ortu(keluarga), token_ortu(keluarga)
    kode, isi, tajuk = minta(server, SANDI_RUTE, token=token, data=isian_sandi())
    assert (kode, tajuk["Location"]) == (303, "/orang-tua") and tajuk["Cache-Control"] == "no-store"
    baru = kuki_baru(tajuk)
    assert sessions.ambil_principal(token) is None and sessions.ambil_principal(perangkat_lain) is None
    assert sessions.ambil_principal(baru).peran == "orang_tua" and baru != token
    assert minta(server, "/orang-tua", token=baru)[0] == 200
    nama = keluarga.principal.pengguna
    assert auth.autentikasi(nama, SANDI_BARU) is not None and auth.autentikasi(nama, SANDI) is None
    assert SANDI_BARU not in isi and SANDI_BARU not in str(tajuk)


@pytest.mark.parametrize("ubah,pesan", [
    ({"sandi_lama": ""}, "Isi sandi lama."),
    ({"sandi_baru": "pendek7", "sandi_ulang": "pendek7"}, "Sandi baru minimal 8 karakter."),
    ({"sandi_baru": "p" * 4097, "sandi_ulang": "p" * 4097}, "Sandi baru maksimal"),
    ({"sandi_ulang": SANDI_BARU + "x"}, "Ulangan sandi baru belum sama."),
], ids=["tanpa_lama", "pendek", "panjang", "beda"])
def test_isian_sandi_tidak_sah_tanpa_efek(server, keluarga, ubah, pesan):
    token = token_ortu(keluarga)
    awal = keadaan(server)
    kode, isi, _ = minta(server, SANDI_RUTE, token=token, data=isian_sandi(**ubah))
    assert kode == 400 and pesan in isi and keadaan(server) == awal
    assert SANDI not in isi and SANDI_BARU not in isi and "pendek7" not in isi


def test_sandi_lama_salah_dan_field_asing(server, keluarga):
    token = token_ortu(keluarga)
    awal = keadaan(server)
    kode, isi, tajuk = minta(server, SANDI_RUTE, token=token, data=isian_sandi(sandi_lama=SALAH))
    assert kode == 200 and "Sandi lama belum cocok" in isi and "Set-Cookie" not in tajuk
    assert SALAH not in isi and SANDI_BARU not in isi
    assert minta(server, SANDI_RUTE, token=token, data=isian_sandi(asing="1"))[0] == 400
    assert keadaan(server) == awal


# --- laju bersama dan lintas situs -------------------------------------------------------------------------


def _percobaan(server, hasil, token, form, sandi) -> int:
    if form == "pin":
        return minta(server, "/orang-tua/pin", token=token,
                     data={"pin": "1357", "pin_ulang": "1357", "sandi": sandi})[0]
    if form == "login":
        return kirim_login(server, hasil, token, sandi=sandi)[0]
    return minta(server, SANDI_RUTE, token=token, data=isian_sandi(sandi_lama=sandi))[0]


@pytest.mark.parametrize("terakhir", ["pin", "login", "sandi"])
def test_laju_tebakan_sandi_bersama_antar_form(server, keluarga, terakhir):
    token = token_ortu(keluarga)
    for form in ("pin", "login", "sandi", "pin", "login"):
        assert _percobaan(server, keluarga, token, form, SALAH) == 200
    awal = keadaan(server)
    assert laju_masuk.BATAS_GAGAL == 5
    assert _percobaan(server, keluarga, token, terakhir, SANDI) == 429
    assert keadaan(server) == awal


def test_membuat_pin_pertama_tidak_mereset_hitungan(server, tanpa_pin):
    token = token_ortu(tanpa_pin)
    for _ in range(4):
        kirim_login(server, tanpa_pin, token, sandi=SALAH)
    minta(server, "/orang-tua/pin", token=token, data={"pin": PIN, "pin_ulang": PIN})
    assert kirim_login(server, tanpa_pin, token, sandi=SALAH)[0] == 200
    assert kirim_login(server, tanpa_pin, token)[0] == 429


@pytest.mark.parametrize("rute", [SANDI_RUTE, LOGIN])
def test_post_lintas_situs_ditolak_tanpa_efek(server, keluarga, rute):
    token = token_ortu(keluarga)
    awal = keadaan(server)
    kode = minta(server, rute.format(keluarga.siswa_id), token=token, data=ISIAN[rute],
                 header={"Sec-Fetch-Site": "cross-site"})[0]
    assert kode == 403 and keadaan(server) == awal


# --- mutation ----------------------------------------------------------------------------------------------

TES = Path(__file__).name
SALIN = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + (
    "conftest.py", "test_akun_ortu_http.py", TES)
L = "akun_ortu_layanan.py"
K = "akun_ortu_kelola_http.py"


@pytest.mark.parametrize("berkas,ganti,tes", [
    (L, [("not ortu.tersambung(kon, id_ortu, siswa_id):\n        return None\n    pengguna",
          "False:\n        return None\n    pengguna")], "test_login_anak_keluarga_lain"),
    (K, [("if not layanan.sandi_cocok(principal, sandi):", "if False:")], "test_sandi_orang_tua_salah"),
    (K, [("if laju_masuk.sedang_diblokir(*kunci):", "if False:")], "test_laju_tebakan_sandi"),
    (L, [('return akun is not None and akun.get("siswa_id") == anak.siswa_id', "return True")],
     "test_akun_warisan"),
], ids=["kepemilikan", "wajib_sandi", "laju", "warisan"])
def test_guard_merah_saat_dimatikan(tmp_path, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN)
