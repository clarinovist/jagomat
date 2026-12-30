"""Rute akun orang tua lewat HTTP nyata: tiap rute x tiap peran, serah terima mode anak, PIN, sandi, dan mutation guard."""
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

import akun_ortu_layanan as layanan
import akun_ortu_store as ortu
import auth
import database
import laju_masuk
import sessions
from akun_ortu_kit import (KINI, PIN, SANDI, WA, WA_LAIN, daftarkan, mulai, pasang_pin, siapkan_lembaga)
from harian_mutasi_kit import uji_mutasi
from http_test_kit import SANDI_GURU, ServerUji, _basic

SANDI_ADMIN = "sandi-admin-sintetis"
PIN_BARU = "1357"
SANDI_SALAH = "sandi-salah-sintetis"
ID_ORTU_KOSONG = "akun_" + "e" * 32


class _TanpaIkut(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def minta(server, jalur, *, token=None, basic=None, data=None, header=None):
    """(kode, isi, header) tanpa mengikuti pengalihan. `data` dict/list = form; bytes = body mentah."""
    isi = data if data is None or isinstance(data, bytes) else urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(server.alamat + jalur, data=isi, method="GET" if isi is None else "POST")
    if isi is not None:
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
    if token:
        req.add_header("Cookie", "osn_sesi=" + token)
    if basic:
        req.add_header("Authorization", _basic(*basic))
    for nama, nilai in (header or {}).items():
        req.add_header(nama, nilai)
    try:
        with urllib.request.build_opener(_TanpaIkut).open(req, timeout=10) as r:
            return r.status, r.read().decode("utf-8"), dict(r.headers)
    except urllib.error.HTTPError as galat:
        return galat.code, galat.read().decode("utf-8", "replace"), dict(galat.headers)


def kuki_baru(tajuk) -> str:
    nilai = tajuk.get("Set-Cookie", "")
    assert nilai.startswith("osn_sesi=") and "HttpOnly" in nilai and "SameSite=Lax" in nilai
    return nilai.split(";")[0].split("=", 1)[1]


def akun_anak(hasil):
    with database.buka() as kon:
        return layanan.anak_milik(kon, hasil.principal.id_akun, hasil.siswa_id).akun


def token_ortu(hasil) -> str:
    return sessions.buat_dari_principal(hasil.principal)


def keadaan(server) -> tuple:
    """Potret akun, sesi, dan DB belajar untuk memastikan tidak ada efek samping."""
    with server.buka() as kon:
        dump = tuple(kon.iterdump())
    sesi = sessions.BERKAS_SESI.read_bytes() if sessions.BERKAS_SESI.exists() else b""
    return auth.BERKAS_SANDI.read_bytes(), sesi, dump


def gagal_pin() -> int:
    with database.buka() as kon:
        return kon.execute("SELECT gagal_beruntun FROM ortu_pin").fetchone()[0]


def pin_cocok(hasil, pin) -> bool:
    with database.buka() as kon:
        return ortu.periksa_pin(kon, hasil.principal.id_akun, pin, KINI) == ortu.PIN_COCOK


def akun_tanpa_anak():
    principal = auth.terbitkan_akun_orang_tua(ID_ORTU_KOSONG, SANDI)
    with database.buka() as kon:
        ortu.daftarkan_login(kon, ID_ORTU_KOSONG, WA_LAIN, KINI)
    return principal


@pytest.fixture
def server(tmp_path, monkeypatch):
    monkeypatch.setattr(laju_masuk, "_RIWAYAT", {})
    uji = ServerUji(tmp_path, monkeypatch)
    try:
        uji.lembaga = siapkan_lembaga()
        yield uji
    finally:
        uji.berhenti()


@pytest.fixture
def keluarga(server):
    hasil = daftarkan(server.lembaga)
    pasang_pin(hasil)
    return hasil


@pytest.fixture
def tanpa_pin(server):
    return daftarkan(server.lembaga)


# --- matriks rute x peran ----------------------------------------------------------------------------------

PERAN = ("anonim", "ortu", "ortu_basic", "murid", "mode_anak", "guru", "admin")
MASUK, KUNCI, BERANDA, MURID = (303, "/masuk"), (303, "/orang-tua/kunci"), (303, "/orang-tua"), (303, "/murid")
OK, TIDAK = (200, None), (404, None)
RUTE_MULAI = "/orang-tua/anak/{}/mulai"
MATRIKS = {
    # (metode, rute): (anonim, ortu, ortu_basic, murid, mode_anak, guru, admin)
    ("GET", "/orang-tua"): (MASUK, OK, TIDAK, TIDAK, KUNCI, TIDAK, TIDAK),
    ("GET", "/orang-tua/pin"): (MASUK, OK, TIDAK, TIDAK, KUNCI, TIDAK, TIDAK),
    ("GET", "/orang-tua/kunci"): (MASUK, BERANDA, TIDAK, OK, OK, TIDAK, TIDAK),
    ("POST", "/orang-tua/pin"): (MASUK, BERANDA, TIDAK, TIDAK, TIDAK, TIDAK, TIDAK),
    ("POST", RUTE_MULAI): (MASUK, MURID, TIDAK, TIDAK, TIDAK, TIDAK, TIDAK),
    ("POST", "/orang-tua/kunci"): (MASUK, BERANDA, TIDAK, OK, OK, TIDAK, TIDAK),
}
ISIAN = {
    "/orang-tua/pin": {"pin": PIN_BARU, "pin_ulang": PIN_BARU, "sandi": SANDI},
    RUTE_MULAI: {},
    "/orang-tua/kunci": {"pin": "0000"},
}
BEREFEK = {("ortu", "/orang-tua/pin"), ("ortu", RUTE_MULAI), ("mode_anak", "/orang-tua/kunci")}


def _identitas(hasil, peran) -> dict:
    if peran == "anonim":
        return {}
    if peran == "ortu_basic":
        return {"basic": (hasil.principal.pengguna, SANDI)}
    if peran == "ortu":
        return {"token": token_ortu(hasil)}
    if peran == "murid":
        return {"token": sessions.buat_dari_principal(akun_anak(hasil))}
    if peran == "mode_anak":
        return {"token": mulai(hasil)[1]}
    nama, sandi = ("guru", SANDI_GURU) if peran == "guru" else ("admin-sintetis", SANDI_ADMIN)
    return {"token": sessions.buat_dari_principal(auth.autentikasi(nama, sandi))}


@pytest.mark.parametrize("peran", PERAN)
@pytest.mark.parametrize("metode,rute", list(MATRIKS), ids=[m + " " + r for m, r in MATRIKS])
def test_matriks_peran(server, keluarga, metode, rute, peran):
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
    if (peran, rute) not in BEREFEK or metode == "GET":
        assert keadaan(server) == awal


# --- beranda orang tua -------------------------------------------------------------------------------------


def test_beranda_memuat_kartu_anak_dan_hanya_tautan_yang_ada(server, keluarga):
    daftarkan_kedua(server, keluarga)
    kode, isi, _ = minta(server, "/orang-tua", token=token_ortu(keluarga))
    assert kode == 200 and "Siapa yang belajar hari ini?" in isi
    assert "Raka Sintetis" in isi and "Kelas 4" in isi and "Nadia Sintetis" in isi and "Kelas 2" in isi
    assert isi.count("Mulai belajar") == 2 and 'action="/keluar"' in isi
    assert isi.count("Hasil dan laporan") == 2 and f'href="/orang-tua/anak/{keluarga.siswa_id}"' in isi
    tanpa_ajakan_email = isi.replace("Tagihan, masa paket, dan jadwal les.", "")  # kartu ajakan email, bukan tautan
    for belum_ada in ("Tagihan", "anak_"):
        assert belum_ada not in tanpa_ajakan_email


def daftarkan_kedua(server, keluarga) -> int:
    """Anak kedua disambungkan admin ke akun yang sama."""
    lain = daftarkan(server.lembaga, 2, wa=WA_LAIN, nama_anak="Nadia Sintetis", kelas_sekolah=2)
    with database.buka() as kon:
        ortu.cabut(kon, lain.principal.id_akun, lain.siswa_id, "admin", "uji", KINI)
        ortu.sambungkan(kon, keluarga.principal.id_akun, lain.siswa_id, "admin", "uji", KINI)
    return lain.siswa_id


def test_beranda_tanpa_pin_diarahkan_membuat_pin(server, tanpa_pin):
    kode, _, tajuk = minta(server, "/orang-tua", token=token_ortu(tanpa_pin))
    assert (kode, tajuk["Location"]) == (303, "/orang-tua/pin")


def test_beranda_tanpa_anak_berpesan_jujur(server):
    principal = akun_tanpa_anak()
    with database.buka() as kon:
        ortu.pasang_pin(kon, principal.id_akun, PIN, KINI)
    kode, isi, _ = minta(server, "/orang-tua", token=sessions.buat_dari_principal(principal))
    assert kode == 200 and "Belum ada anak di akun ini. Hubungi tim Jagomat." in isi
    assert "Mulai belajar" not in isi


# --- mulai mode anak ---------------------------------------------------------------------------------------


def test_mulai_mematikan_kuki_orang_tua_lama(server, keluarga):
    lama = token_ortu(keluarga)
    kode, _, tajuk = minta(server, RUTE_MULAI.format(keluarga.siswa_id), token=lama, data={})
    baru = kuki_baru(tajuk)
    assert (kode, tajuk["Location"]) == (303, "/murid") and baru != lama
    assert sessions.asal_mode_anak(baru) == keluarga.principal.id_akun
    assert minta(server, "/orang-tua", token=lama)[2]["Location"] == "/masuk"
    assert minta(server, "/murid", token=baru)[0] == 200


def test_anak_keluarga_lain_404_identik_tanpa_efek(server, keluarga):
    lain = daftarkan(server.lembaga, 2, wa=WA_LAIN, nama_anak="Nadia Sintetis")
    token = token_ortu(keluarga)
    acuan = minta(server, "/rute-tidak-ada", token=_identitas(keluarga, "guru")["token"], data={})
    awal = keadaan(server)
    for id_teks in (str(lain.siswa_id), "999999", "0", "01", "abc", "-1", "9" * 30):
        kode, isi, tajuk = minta(server, RUTE_MULAI.format(id_teks), token=token, data={})
        assert (kode, isi) == (404, acuan[1]), id_teks
        assert "Set-Cookie" not in tajuk
    assert keadaan(server) == awal
    assert sessions.ambil_principal(token) is not None


def test_mulai_tanpa_pin_diarahkan_tanpa_efek(server, tanpa_pin):
    token = token_ortu(tanpa_pin)
    awal = keadaan(server)
    kode, _, tajuk = minta(server, RUTE_MULAI.format(tanpa_pin.siswa_id), token=token, data={})
    assert (kode, tajuk["Location"]) == (303, "/orang-tua/pin") and "Set-Cookie" not in tajuk
    assert keadaan(server) == awal


# --- buat dan ganti PIN ------------------------------------------------------------------------------------


def test_halaman_buat_pin_satu_anak_menawarkan_mulai_cek(server, tanpa_pin):
    kode, isi, _ = minta(server, "/orang-tua/pin", token=token_ortu(tanpa_pin))
    assert kode == 200 and "Buat PIN Ayah/Bunda" in isi
    assert "Simpan, mulai cek Raka" in isi and "Simpan, lihat beranda dulu" in isi
    assert 'name="sandi"' not in isi


def test_halaman_buat_pin_dua_anak_tanpa_tombol_mulai(server, tanpa_pin):
    daftarkan_kedua(server, tanpa_pin)
    _, isi, _ = minta(server, "/orang-tua/pin", token=token_ortu(tanpa_pin))
    assert "Simpan, mulai cek" not in isi and "Simpan, lihat beranda dulu" in isi


def test_buat_pin_lalu_mulai(server, tanpa_pin):
    token = token_ortu(tanpa_pin)
    kode, _, tajuk = minta(server, "/orang-tua/pin", token=token,
                           data={"pin": PIN, "pin_ulang": PIN, "aksi": "mulai"})
    assert (kode, tajuk["Location"]) == (303, "/murid")
    assert sessions.asal_mode_anak(kuki_baru(tajuk)) == tanpa_pin.principal.id_akun
    assert sessions.ambil_principal(token) is None and pin_cocok(tanpa_pin, PIN)


def test_buat_pin_lalu_beranda(server, tanpa_pin):
    token = token_ortu(tanpa_pin)
    kode, _, tajuk = minta(server, "/orang-tua/pin", token=token, data={"pin": PIN, "pin_ulang": PIN})
    assert (kode, tajuk["Location"]) == (303, "/orang-tua") and "Set-Cookie" not in tajuk
    assert pin_cocok(tanpa_pin, PIN) and sessions.ambil_principal(token) is not None


@pytest.mark.parametrize("isian,pesan", [
    ({"pin": "123", "pin_ulang": "123"}, "PIN harus 4 angka."),
    ({"pin": "abcd", "pin_ulang": "abcd"}, "PIN harus 4 angka."),
    ({"pin": PIN, "pin_ulang": PIN_BARU}, "Ulangan PIN belum sama."),
], ids=["pendek", "huruf", "beda"])
def test_pin_tidak_sah_ditolak_tanpa_efek_dan_tidak_dipantulkan(server, tanpa_pin, isian, pesan):
    token = token_ortu(tanpa_pin)
    awal = keadaan(server)
    kode, isi, _ = minta(server, "/orang-tua/pin", token=token, data=isian)
    assert kode == 400 and pesan in isi and "value=\"" + isian["pin"] not in isi
    assert keadaan(server) == awal


@pytest.mark.parametrize("data", [
    {"pin": PIN, "pin_ulang": PIN, "asing": "1"},
    {"pin": PIN},
    {"pin": PIN, "pin_ulang": PIN, "aksi": "lain"},
    {"pin": PIN, "pin_ulang": PIN, "sandi": SANDI},
    [("pin", PIN), ("pin", PIN), ("pin_ulang", PIN)],
    {"pin": PIN, "pin_ulang": "1" * 4000},
    {**{"k%d" % n: "1" for n in range(9)}},
], ids=["asing", "kurang", "aksi", "sandi_saat_buat", "ganda", "besar", "terlalu_banyak"])
def test_isian_pin_cacat_400_tanpa_efek(server, tanpa_pin, data):
    token = token_ortu(tanpa_pin)
    awal = keadaan(server)
    kode, _, tajuk = minta(server, "/orang-tua/pin", token=token, data=data)
    assert kode == 400 and tajuk["Cache-Control"] == "no-store"
    assert keadaan(server) == awal


def test_isian_pada_mulai_ditolak_tanpa_efek(server, keluarga):
    token = token_ortu(keluarga)
    awal = keadaan(server)
    assert minta(server, RUTE_MULAI.format(keluarga.siswa_id), token=token, data={"x": "1"})[0] == 400
    assert keadaan(server) == awal


@pytest.mark.parametrize("kode_ke,tujuan", [
    ("cek", "/murid#judul-cek-murid"), ("fokus", "/murid/lomba/fokus"), ("cek-ulang", "/murid/cek-ulang")])
def test_mulai_dengan_tujuan_tetap(server, keluarga, kode_ke, tujuan):
    kode, _, tajuk = minta(server, RUTE_MULAI.format(keluarga.siswa_id), token=token_ortu(keluarga),
                           data={"ke": kode_ke})
    assert (kode, tajuk["Location"]) == (303, tujuan)
    assert sessions.asal_mode_anak(kuki_baru(tajuk)) == keluarga.principal.id_akun


@pytest.mark.parametrize("data", [
    {"ke": "lain"}, {"ke": ""}, {"ke": "//jahat.test"}, {"ke": "https://jahat.test/"}, {"ke": "/murid/pesanan"},
    {"ke": "/murid/cek-ulang"}, {"ke": "cek", "x": "1"}, {"x": "cek"}, [("ke", "cek"), ("ke", "fokus")],
], ids=["asing", "kosong", "skema_relatif", "url", "rute_beli", "alamat_mentah", "tambahan", "kolom_lain", "ganda"])
def test_tujuan_mulai_di_luar_daftar_ditolak_tanpa_sesi_baru(server, keluarga, data):
    token = token_ortu(keluarga)
    awal = keadaan(server)
    kode, _, tajuk = minta(server, RUTE_MULAI.format(keluarga.siswa_id), token=token, data=data)
    assert kode == 400 and "Set-Cookie" not in tajuk and "Location" not in tajuk
    assert keadaan(server) == awal


def test_tujuan_sah_tetap_menjaga_kepemilikan_dan_pin(server, keluarga):
    lain = daftarkan(server.lembaga, 2, wa=WA_LAIN, nama_anak="Nadia Sintetis")
    token = token_ortu(keluarga)
    awal = keadaan(server)
    kode, _, tajuk = minta(server, RUTE_MULAI.format(lain.siswa_id), token=token, data={"ke": "cek"})
    assert kode == 404 and "Set-Cookie" not in tajuk
    assert keadaan(server) == awal
    kode, _, tajuk = minta(server, RUTE_MULAI.format(lain.siswa_id), token=token_ortu(lain), data={"ke": "cek"})
    assert (kode, tajuk["Location"]) == (303, "/orang-tua/pin") and "Set-Cookie" not in tajuk


def test_ganti_pin_wajib_sandi(server, keluarga):
    token = token_ortu(keluarga)
    _, isi, _ = minta(server, "/orang-tua/pin", token=token)
    assert "Ganti PIN" in isi and 'name="sandi"' in isi and "Simpan, mulai cek" not in isi
    baru = {"pin": PIN_BARU, "pin_ulang": PIN_BARU}
    assert "Isi sandi akun" in minta(server, "/orang-tua/pin", token=token, data={**baru, "sandi": ""})[1]
    _, isi, _ = minta(server, "/orang-tua/pin", token=token, data={**baru, "sandi": SANDI_SALAH})
    assert "Sandi belum cocok" in isi and SANDI_SALAH not in isi and PIN_BARU not in isi
    assert pin_cocok(keluarga, PIN)
    kode, _, tajuk = minta(server, "/orang-tua/pin", token=token, data={**baru, "sandi": SANDI})
    assert (kode, tajuk["Location"]) == (303, "/orang-tua") and pin_cocok(keluarga, PIN_BARU)


def test_tebakan_sandi_ganti_pin_dibatasi(server, keluarga):
    token = token_ortu(keluarga)
    baru = {"pin": PIN_BARU, "pin_ulang": PIN_BARU}
    for _ in range(laju_masuk.BATAS_GAGAL):
        assert minta(server, "/orang-tua/pin", token=token, data={**baru, "sandi": SANDI_SALAH})[0] == 200
    assert minta(server, "/orang-tua/pin", token=token, data={**baru, "sandi": SANDI})[0] == 429
    assert pin_cocok(keluarga, PIN)


# --- kembali dari mode anak --------------------------------------------------------------------------------


@pytest.fixture
def mode_anak(keluarga):
    return keluarga, mulai(keluarga)[1]


def kirim_kunci(server, token, **data):
    return minta(server, "/orang-tua/kunci", token=token, data=data)


def test_pin_benar_kembali_ke_orang_tua(server, mode_anak):
    hasil, token = mode_anak
    kode, _, tajuk = kirim_kunci(server, token, pin=PIN)
    assert (kode, tajuk["Location"]) == (303, "/orang-tua")
    baru = kuki_baru(tajuk)
    assert sessions.ambil_principal(baru).peran == "orang_tua"
    assert sessions.ambil_principal(token) is None
    assert minta(server, "/orang-tua", token=baru)[0] == 200


def test_lima_kali_salah_mengunci_sampai_sandi(server, mode_anak):
    _, token = mode_anak
    for sisa in (4, 3, 2, 1):
        _, isi, _ = kirim_kunci(server, token, pin="0000")
        assert "PIN belum cocok" in isi and "Masih ada %d kesempatan" % sisa in isi
    _, isi, _ = kirim_kunci(server, token, pin="0000")
    assert "Sudah 5 kali salah. Buka dengan sandi akun Ayah/Bunda." in isi and "<details open" in isi
    assert gagal_pin() == 5
    kode, isi, tajuk = kirim_kunci(server, token, pin=PIN)
    assert kode == 200 and "Sudah 5 kali salah" in isi and "Set-Cookie" not in tajuk and gagal_pin() == 5
    assert "Sudah 5 kali salah" in minta(server, "/orang-tua/kunci", token=token)[1]
    _, isi, _ = kirim_kunci(server, token, sandi=SANDI_SALAH)
    assert "Sandi belum cocok" in isi and SANDI_SALAH not in isi and gagal_pin() == 5
    kode, _, tajuk = kirim_kunci(server, token, sandi=SANDI)
    assert (kode, tajuk["Location"]) == (303, "/orang-tua") and kuki_baru(tajuk) and gagal_pin() == 0


def test_tebakan_sandi_di_kunci_dibatasi(server, mode_anak):
    _, token = mode_anak
    for _ in range(laju_masuk.BATAS_GAGAL):
        kirim_kunci(server, token, sandi=SANDI_SALAH)
    kode, isi, tajuk = kirim_kunci(server, token, sandi=SANDI)
    assert kode == 429 and "Terlalu banyak percobaan" in isi and "Set-Cookie" not in tajuk


@pytest.mark.parametrize("data", [
    {}, {"pin": PIN, "sandi": SANDI}, {"pin": PIN, "asing": "1"}, [("pin", PIN), ("pin", PIN)],
    {"sandi": "s" * 4000},
], ids=["kosong", "keduanya", "asing", "ganda", "besar"])
def test_isian_kunci_cacat_400_tanpa_efek(server, mode_anak, data):
    _, token = mode_anak
    awal = keadaan(server)
    assert minta(server, "/orang-tua/kunci", token=token, data=data)[0] == 400
    assert keadaan(server) == awal


def test_login_murid_biasa_tidak_bisa_memakai_pin(server, keluarga):
    biasa = sessions.buat_dari_principal(akun_anak(keluarga))
    _, isi, _ = minta(server, "/orang-tua/kunci", token=biasa)
    assert "keluar dulu lalu masuk dengan sandi akun Ayah/Bunda" in isi
    assert 'name="pin"' not in isi and 'name="sandi"' not in isi and 'action="/keluar"' in isi
    awal = keadaan(server)
    for data in ({"pin": PIN}, {"sandi": SANDI}):
        kode, isi, tajuk = kirim_kunci(server, biasa, **data)
        assert kode == 200 and "Set-Cookie" not in tajuk and 'action="/keluar"' in isi
    assert keadaan(server) == awal


def test_sambungan_dicabut_menutup_jalan_kembali(server, mode_anak):
    hasil, token = mode_anak
    with database.buka() as kon:
        ortu.cabut(kon, hasil.principal.id_akun, hasil.siswa_id, "admin", "uji", KINI)
    _, isi, _ = minta(server, "/orang-tua/kunci", token=token)
    assert 'name="pin"' not in isi and 'action="/keluar"' in isi
    awal = keadaan(server)
    kode, isi, tajuk = kirim_kunci(server, token, pin=PIN)
    assert kode == 200 and "Set-Cookie" not in tajuk and 'action="/keluar"' in isi
    assert keadaan(server) == awal


@pytest.mark.parametrize("percobaan", [0, 1, 5], ids=["biasa", "salah", "terkunci"])
def test_halaman_kunci_tidak_membocorkan_akun_orang_tua(server, mode_anak, percobaan):
    hasil, token = mode_anak
    for _ in range(percobaan):
        isi = kirim_kunci(server, token, pin="0000")[1]
    if not percobaan:
        isi = minta(server, "/orang-tua/kunci", token=token)[1]
    assert "Halaman Ayah/Bunda" in isi and 'href="/murid"' in isi and "Kembali belajar" in isi
    for rahasia in (WA, WA[2:], hasil.principal.pengguna, hasil.principal.id_akun, "ortu_", "anak_"):
        assert rahasia not in isi


@pytest.mark.parametrize("jalur", ["/orang-tua/pin", RUTE_MULAI, "/orang-tua/kunci"])
def test_post_lintas_situs_ditolak_tanpa_efek(server, keluarga, jalur):
    token = mulai(keluarga)[1] if jalur == "/orang-tua/kunci" else token_ortu(keluarga)
    awal = keadaan(server)
    kode, _, _ = minta(server, jalur.format(keluarga.siswa_id), token=token, data=ISIAN[jalur],
                       header={"Sec-Fetch-Site": "cross-site"})
    assert kode == 403
    assert keadaan(server) == awal


def test_basic_orang_tua_tidak_dilayani(server, keluarga):
    basic = (keluarga.principal.pengguna, SANDI)
    awal = keadaan(server)
    assert minta(server, "/orang-tua", basic=basic)[0] == 404
    assert minta(server, RUTE_MULAI.format(keluarga.siswa_id), basic=basic, data={})[0] == 404
    assert keadaan(server) == awal


# --- mutation ----------------------------------------------------------------------------------------------

TES = Path(__file__).name
SALIN = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + ("conftest.py", TES)
M = "akun_ortu_http.py"


@pytest.mark.parametrize("ganti,tes", [
    ([("peran_cocok = principal.peran == auth.PERAN_ORANG_TUA", "peran_cocok = True")], "test_matriks_peran"),
    ([('lewat_kuki = principal.metode == "cookie"', "lewat_kuki = True")], "test_basic_orang_tua"),
    ([("    if token is None:\n        return tidak_ada_post(penangan)\n", "")], "test_anak_keluarga_lain"),
    ([("if sudah_ada and laju_masuk.sedang_diblokir(*_kunci_laju(penangan, principal)):", "if False:")],
     "test_tebakan_sandi_ganti_pin"),
    ([("return akun_ortu_ruang.TUJUAN_ANAK.get(data[\"ke\"])",
       "return akun_ortu_ruang.TUJUAN_ANAK.get(data[\"ke\"], data[\"ke\"])")], "test_tujuan_mulai_di_luar_daftar"),
], ids=["peran", "kuki", "anak_bukan_milik", "laju_ganti", "daftar_tujuan"])
def test_guard_merah_saat_dimatikan(tmp_path, ganti, tes):
    uji_mutasi(tmp_path, M, ganti, TES, tes, SALIN)
