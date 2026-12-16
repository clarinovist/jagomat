"""Halaman admin Event Lomba (7c): daftar, ubah, buat, dan ubah status `lomba_event` lewat HTTP.

Data sintetis: DB uji dari `cek_http_kit.server` (seed Corexis) dan akun pengelola/guru uji. Tanpa data anak.
Isian soal (jumlah soal, isian latihan, isian simulasi) tidak pernah bisa diubah dari form: baris yang
isiannya tidak sesuai perakit tidak dibaca `contest_event`, jadi bentuk itu diuji sebagai hal yang ditolak.
"""
from __future__ import annotations

import html
import http.cookies
import re

import pytest

import contest_event as CE
import contest_paket as PK
from cek_http_kit import AKUN_A, AKUN_ADMIN, minta_mentah, server  # noqa: F401
from admin_pesanan_kit import login_admin

RUTE = "/admin/lomba"
ID_CORE = PK.PAKET_AKTIF.id
ID_BARU = "uji_lomba_2026"
ID_LAIN = "uji_lomba_lain"
POLA_FORM = re.compile(r'<form method="post" action="([^"]+)"[^>]*>(.*?)</form>', re.S)
POLA_TOKEN = re.compile(r'name="token" value="([^"]+)"')
TOKEN_RUSAK = "1.deadbeef"
ARSIP_KONFIRMASI = ("Arsipkan event ini? Anak yang ditugaskan tidak bisa membuka Mode Lomba event ini lagi. "
                    "Sesi lama tetap tersimpan.")


# --- util ---------------------------------------------------------------------------------------

def _isian(**ubah) -> dict:
    """Isian form ubah/buat yang sah; nilai None menghapus field (untuk menguji field yang hilang)."""
    data = {
        "nama": "Lomba Uji 2026", "nama_pendek": "Lomba Uji", "tanggal": "2026-12-20",
        "kelas_min": "1", "kelas_maks": "3", "target_harian": "3",
        "durasi_latihan_menit": "20", "durasi_simulasi_menit": "45", "tampil_hitung_mundur": "1",
        "jumlah_isian": "2", "isian_simulasi": "5",
    }
    data.update(ubah)
    return {kunci: nilai for kunci, nilai in data.items() if nilai is not None}


def _cookie_admin(server) -> str:
    return login_admin(server)


def _cookie_guru(server) -> str:
    kode, _isi, tajuk = minta_mentah(server, "/masuk", None, {"nama": AKUN_A[0], "sandi": AKUN_A[1]})
    assert kode == 303
    return http.cookies.SimpleCookie(tajuk["Set-Cookie"])["osn_sesi"].value


def _kepala(cookie: str) -> dict:
    return {"Cookie": "osn_sesi=" + cookie} if cookie else {}


def _get(server, jalur, cookie=""):
    return minta_mentah(server, jalur, None, None, _kepala(cookie))


def _post(server, jalur, cookie="", data=None, headers=None):
    return minta_mentah(server, jalur, None, data if data is not None else {}, {**_kepala(cookie), **(headers or {})})


def _token_form(isi: str, aksi_jalur: str, penanda: str = "") -> str:
    """Token dari form yang beraksi ke `aksi_jalur` dan memuat `penanda` (mis. tujuan status) pada halaman `isi`."""
    for action, badan in POLA_FORM.findall(isi):
        if html.unescape(action) == aksi_jalur and penanda in badan:
            cocok = POLA_TOKEN.search(badan)
            assert cocok, f"form {aksi_jalur} tanpa token"
            return cocok.group(1)
    raise AssertionError(f"form {aksi_jalur} ({penanda}) tidak ada di halaman")


def _baris(server, id_event: str):
    with server.buka() as kon:
        baris = kon.execute("SELECT * FROM lomba_event WHERE id = ?", (id_event,)).fetchone()
    return None if baris is None else dict(baris)


def _jumlah(server) -> int:
    with server.buka() as kon:
        return kon.execute("SELECT COUNT(*) FROM lomba_event").fetchone()[0]


def _tambah_event(server, id_event: str, status: str, nama: str = "Lomba Sintetis") -> None:
    with server.buka() as kon:
        kon.execute(
            "INSERT INTO lomba_event(id, nama, nama_pendek, tanggal, status, kelas_min, kelas_maks, jumlah_soal, "
            "jumlah_isian, isian_simulasi, durasi_latihan_detik, durasi_simulasi_detik, target_harian, "
            "tampil_hitung_mundur, bank_id, diubah_epoch, diubah_oleh) "
            "VALUES (?, ?, 'Sintetis', NULL, ?, 1, 3, 10, ?, ?, 600, 1800, 2, 0, NULL, 1, 'uji')",
            (id_event, nama, status, PK.JUMLAH_ISIAN_WAJIB, PK.JUMLAH_ISIAN_SIMULASI_WAJIB))


def _halaman_ubah(server, cookie: str, id_event: str = ID_CORE) -> str:
    kode, isi, _tajuk = _get(server, f"{RUTE}/{id_event}", cookie)
    assert kode == 200
    return isi


def _token_ubah(server, cookie: str, id_event: str = ID_CORE) -> str:
    return _token_form(_halaman_ubah(server, cookie, id_event), f"{RUTE}/{id_event}")


def _token_status(server, cookie: str, tujuan: str, id_event: str = ID_CORE) -> str:
    return _token_form(_halaman_ubah(server, cookie, id_event), f"{RUTE}/{id_event}/status",
                       f'name="tujuan" value="{tujuan}"')


# --- daftar -------------------------------------------------------------------------------------

def test_daftar_menampilkan_satu_tabel_dengan_aktif_draf_arsip_berurutan(server):
    # Arrange
    cookie = _cookie_admin(server)
    _tambah_event(server, ID_LAIN, "draf", nama="Lomba Draf Sintetis")
    _tambah_event(server, ID_BARU, "arsip", nama="Lomba Arsip Sintetis")

    # Act
    kode, isi, _tajuk = _get(server, RUTE, cookie)

    # Assert
    assert kode == 200
    assert isi.count("<table") == 1
    assert "<h2>Aktif</h2>" not in isi
    awal_aktif, awal_draf, awal_arsip = (isi.index(nama) for nama in (PK.PAKET_AKTIF.nama, "Lomba Draf Sintetis", "Lomba Arsip Sintetis"))
    assert awal_aktif < awal_draf < awal_arsip


def test_daftar_menyediakan_tombol_buat_dan_ubah_per_event(server):
    cookie = _cookie_admin(server)

    kode, isi, _tajuk = _get(server, RUTE, cookie)

    assert kode == 200
    assert f'href="{RUTE}/baru"' in isi
    assert f'href="{RUTE}/{ID_CORE}"' in isi


def test_buat_event_di_kepala_halaman_bukan_di_bawah_tab(server):
    cookie = _cookie_admin(server)

    kode, isi, _tajuk = _get(server, RUTE, cookie)

    assert kode == 200
    assert f'<div class="admin-aksi-header"><a class="admin-tombol" href="{RUTE}/baru">Buat event</a></div>' in isi
    assert isi.count('>Buat event</a>') == 1
    assert '<p class="admin-aksi-header">' not in isi


# --- form ubah ----------------------------------------------------------------------------------

def test_form_ubah_menampilkan_isian_per_event_sebagai_radio(server):
    cookie = _cookie_admin(server)

    isi = _halaman_ubah(server, cookie)

    assert "Jumlah soal tetap: 10 (Latihan) dan 35 (Simulasi Lomba)" in isi
    assert "Mengubah isian hanya berlaku untuk sesi BARU" in isi
    assert "Isian di Latihan" in isi and "Isian di Simulasi" in isi
    for nama_field in ("jumlah_soal", "id"):
        assert f'name="{nama_field}"' not in isi


def test_form_ubah_memakai_nama_event_dan_target_harian_pilihan_0_sampai_5(server):
    cookie = _cookie_admin(server)
    isi = _halaman_ubah(server, cookie)
    target = _baris(server, ID_CORE)["target_harian"]

    assert "Nama event" in isi and "Nama lomba" not in isi
    assert "Tampil ke admin, guru, dan orang tua. Tidak tampil ke anak." in isi
    assert 'type="text" name="target_harian"' not in isi
    for nilai in range(0, 6):
        assert f'<input type="radio" name="target_harian" value="{nilai}"' in isi
    assert f'value="{target}" checked' in isi


def test_nama_kosong_ditolak_dengan_sebutan_nama_event(server):
    cookie = _cookie_admin(server)
    token = _token_ubah(server, cookie)

    kode, isi, _tajuk = _post(server, f"{RUTE}/{ID_CORE}", cookie, _isian(token=token, nama=""))

    assert kode == 400 and "Nama event wajib diisi" in isi


def test_ubah_menyimpan_perubahan_dan_jejak_pengubah(server):
    # Arrange
    cookie = _cookie_admin(server)
    token = _token_ubah(server, cookie)

    # Act
    kode, _isi, tajuk = _post(server, f"{RUTE}/{ID_CORE}", cookie,
                              _isian(token=token, tanggal="2026-12-20", durasi_latihan_menit="20",
                                     durasi_simulasi_menit="45", target_harian="3"))

    # Assert
    assert kode == 303
    assert tajuk["Location"] == f"{RUTE}/{ID_CORE}?hasil=tersimpan"
    baris = _baris(server, ID_CORE)
    assert baris["tanggal"] == "2026-12-20"
    assert baris["target_harian"] == 3
    assert baris["durasi_latihan_detik"] == 1200
    assert baris["durasi_simulasi_detik"] == 2700
    assert baris["tampil_hitung_mundur"] == 1
    assert baris["status"] == "aktif"
    assert baris["diubah_oleh"] == AKUN_ADMIN[0]
    assert baris["diubah_epoch"] > 1
    with server.buka() as kon:
        assert CE.muat(kon, ID_CORE).durasi_detik == 1200


def test_ubah_tanpa_tanggal_dan_tanpa_hitung_mundur_menyimpan_null_dan_nol(server):
    cookie = _cookie_admin(server)
    token = _token_ubah(server, cookie)

    kode, _isi, _tajuk = _post(server, f"{RUTE}/{ID_CORE}", cookie,
                               _isian(token=token, tanggal="", tampil_hitung_mundur=None))

    assert kode == 303
    baris = _baris(server, ID_CORE)
    assert baris["tanggal"] is None
    assert baris["tampil_hitung_mundur"] == 0


def test_nama_disimpan_sebagai_teks_dan_di_tampilkan_ter_escape(server):
    cookie = _cookie_admin(server)
    token = _token_ubah(server, cookie)

    kode, _isi, _tajuk = _post(server, f"{RUTE}/{ID_CORE}", cookie,
                               _isian(token=token, nama="<b>Uji</b> 2026"))
    kode_halaman, isi, _ = _get(server, f"{RUTE}/{ID_CORE}", cookie)

    assert kode == 303 and kode_halaman == 200
    assert "&lt;b&gt;Uji&lt;/b&gt; 2026" in isi
    assert "<b>Uji</b> 2026" not in isi


# --- validasi: 400 tanpa tulis ------------------------------------------------------------------

_ISIAN_SALAH = [
    ("nama kosong", {"nama": ""}),
    ("nama_pendek hanya spasi", {"nama_pendek": "   "}),
    ("nama lebih dari 80 karakter", {"nama": "A" * 81}),
    ("kelas_min lebih besar dari kelas_maks", {"kelas_min": "3", "kelas_maks": "2"}),
    ("kelas_maks di luar 1..9", {"kelas_maks": "10"}),
    ("kelas bukan angka", {"kelas_min": "satu"}),
    ("target_harian 6", {"target_harian": "6"}),
    ("tanggal tidak ada (30 Februari)", {"tanggal": "2026-02-30"}),
    ("tanggal bukan YYYY-MM-DD", {"tanggal": "12-12-2026"}),
    ("durasi latihan 4 menit", {"durasi_latihan_menit": "4"}),
    ("durasi simulasi 181 menit", {"durasi_simulasi_menit": "181"}),
    ("isian Latihan 4", {"jumlah_isian": "4"}),
    ("isian Simulasi 2", {"isian_simulasi": "2"}),
    ("durasi bukan angka", {"durasi_latihan_menit": "dua puluh"}),
    ("soal tetap ikut dikirim", {"jumlah_soal": "35"}),
    ("field wajib hilang", {"target_harian": None}),
]


@pytest.mark.parametrize("nama_kasus,ubah", _ISIAN_SALAH, ids=[k for k, _ in _ISIAN_SALAH])
def test_ubah_isian_salah_ditolak_400_tanpa_mengubah_baris(server, nama_kasus, ubah):
    # Arrange
    cookie = _cookie_admin(server)
    token = _token_ubah(server, cookie)
    sebelum = _baris(server, ID_CORE)

    # Act
    kode, isi, _tajuk = _post(server, f"{RUTE}/{ID_CORE}", cookie, _isian(token=token, **ubah))

    # Assert
    assert kode == 400, nama_kasus
    assert "Tidak ada yang diubah" in isi
    assert _baris(server, ID_CORE) == sebelum


# --- buat ---------------------------------------------------------------------------------------

def test_id_otomatis_dan_petunjuk_latihan(server):
    cookie = _cookie_admin(server)
    for slug in ("final_2026_level_1", "final_2026_level_1_2"):
        rute = f"{RUTE}/baru"
        isi = _get(server, rute, cookie)[1]
        assert "8 pilihan ganda" in isi and 'type="hidden" name="id"' in isi
        data = _isian(token=_token_form(isi, rute), id="", nama="Final 2026 - Level 1")
        kode, _, h = _post(server, rute, cookie, data)
        assert kode == 303 and h["Location"] == f"{RUTE}/{slug}?hasil=dibuat"


def test_buat_event_baru_berstatus_draf_dengan_isian_dari_konstanta(server):
    # Arrange
    cookie = _cookie_admin(server)
    token = _token_form(_get(server, f"{RUTE}/baru", cookie)[1], f"{RUTE}/baru")

    # Act
    kode, _isi, tajuk = _post(server, f"{RUTE}/baru", cookie, _isian(token=token, id=ID_BARU))

    # Assert
    assert kode == 303
    assert tajuk["Location"] == f"{RUTE}/{ID_BARU}?hasil=dibuat"
    baris = _baris(server, ID_BARU)
    assert baris["status"] == "draf"
    assert baris["jumlah_soal"] == PK.JUMLAH_SOAL_WAJIB
    assert baris["jumlah_isian"] == PK.JUMLAH_ISIAN_WAJIB
    assert baris["isian_simulasi"] == PK.JUMLAH_ISIAN_SIMULASI_WAJIB
    assert baris["diubah_oleh"] == AKUN_ADMIN[0]
    with server.buka() as kon:
        assert CE.baca(kon, ID_BARU) is not None
        assert CE.aktif(kon, ID_BARU) is False


@pytest.mark.parametrize("id_salah", ["Uji Lomba", "ab", "UJI_2026", "baru", "x" * 65, "uji-2026"])
def test_buat_id_tidak_sesuai_slug_ditolak_400(server, id_salah):
    cookie = _cookie_admin(server)
    token = _token_form(_get(server, f"{RUTE}/baru", cookie)[1], f"{RUTE}/baru")
    sebelum = _jumlah(server)

    kode, isi, _tajuk = _post(server, f"{RUTE}/baru", cookie, _isian(token=token, id=id_salah))

    assert kode == 400
    assert "Tidak ada yang diubah" in isi
    assert _jumlah(server) == sebelum


def test_buat_id_duplikat_ditolak_409_tanpa_tulis(server):
    cookie = _cookie_admin(server)
    token = _token_form(_get(server, f"{RUTE}/baru", cookie)[1], f"{RUTE}/baru")
    sebelum = _baris(server, ID_CORE)
    jumlah_sebelum = _jumlah(server)

    kode, isi, _tajuk = _post(server, f"{RUTE}/baru", cookie, _isian(token=token, id=ID_CORE))

    assert kode == 409
    assert "sudah dipakai" in isi
    assert _jumlah(server) == jumlah_sebelum
    assert _baris(server, ID_CORE) == sebelum


# --- status -------------------------------------------------------------------------------------

def test_form_arsip_memakai_konfirmasi_yang_menyebut_konsekuensi(server):
    cookie = _cookie_admin(server)

    isi = _halaman_ubah(server, cookie)

    assert f'data-konfirmasi="{html.escape(ARSIP_KONFIRMASI, quote=True)}"' in isi


def test_ubah_status_ke_arsip_menutup_akses_anak_dan_bisa_diaktifkan_lagi(server):
    # Arrange
    cookie = _cookie_admin(server)
    token_arsip = _token_status(server, cookie, "arsip")

    # Act
    kode, _isi, tajuk = _post(server, f"{RUTE}/{ID_CORE}/status", cookie,
                              {"token": token_arsip, "tujuan": "arsip"})

    # Assert
    assert kode == 303
    assert tajuk["Location"] == f"{RUTE}/{ID_CORE}?hasil=status"
    assert _baris(server, ID_CORE)["status"] == "arsip"
    with server.buka() as kon:
        assert CE.aktif(kon, ID_CORE) is False
        assert CE.muat(kon, ID_CORE) is not None
    token_aktif = _token_status(server, cookie, "aktif")
    kode_aktif, _isi, _tajuk = _post(server, f"{RUTE}/{ID_CORE}/status", cookie,
                                     {"token": token_aktif, "tujuan": "aktif"})
    assert kode_aktif == 303
    with server.buka() as kon:
        assert CE.aktif(kon, ID_CORE) is True


def test_tujuan_status_di_luar_draf_aktif_arsip_ditolak_400(server):
    cookie = _cookie_admin(server)
    token = _token_status(server, cookie, "arsip")

    kode, _isi, _tajuk = _post(server, f"{RUTE}/{ID_CORE}/status", cookie,
                               {"token": token, "tujuan": "hapus"})

    assert kode == 400
    assert _baris(server, ID_CORE)["status"] == "aktif"


# --- form token, origin, dan non-admin ----------------------------------------------------------

def test_token_rusak_ditolak_403_tanpa_mengubah_baris(server):
    cookie = _cookie_admin(server)
    sebelum = _baris(server, ID_CORE)

    kode, _isi, _tajuk = _post(server, f"{RUTE}/{ID_CORE}", cookie, _isian(token=TOKEN_RUSAK))

    assert kode == 403
    assert _baris(server, ID_CORE) == sebelum


def test_token_event_lain_tidak_berlaku_untuk_event_ini(server):
    cookie = _cookie_admin(server)
    _tambah_event(server, ID_LAIN, "draf")
    token_lain = _token_ubah(server, cookie, ID_LAIN)
    sebelum = _baris(server, ID_CORE)

    kode, _isi, _tajuk = _post(server, f"{RUTE}/{ID_CORE}", cookie, _isian(token=token_lain))

    assert kode == 403
    assert _baris(server, ID_CORE) == sebelum


def test_token_status_tujuan_lain_tidak_berlaku(server):
    cookie = _cookie_admin(server)
    token_arsip = _token_status(server, cookie, "arsip")
    sebelum = _baris(server, ID_CORE)

    kode, _isi, _tajuk = _post(server, f"{RUTE}/{ID_CORE}/status", cookie,
                               {"token": token_arsip, "tujuan": "draf"})

    assert kode == 403
    assert _baris(server, ID_CORE) == sebelum


def test_permintaan_lintas_situs_ditolak_403_tanpa_mengubah_baris(server):
    cookie = _cookie_admin(server)
    token = _token_ubah(server, cookie)
    sebelum = _baris(server, ID_CORE)

    kode, _isi, _tajuk = _post(server, f"{RUTE}/{ID_CORE}", cookie, _isian(token=token),
                               headers={"Sec-Fetch-Site": "cross-site"})

    assert kode == 403
    assert _baris(server, ID_CORE) == sebelum


def test_guru_tidak_bisa_membuka_atau_mengubah_event(server):
    # Arrange
    cookie_guru = _cookie_guru(server)
    sebelum = _baris(server, ID_CORE)
    jumlah_sebelum = _jumlah(server)
    _kode_asing, isi_asing, _ = _get(server, "/admin/tidak-ada", cookie_guru)

    # Act
    permintaan = [
        _get(server, RUTE, cookie_guru),
        _get(server, f"{RUTE}/{ID_CORE}", cookie_guru),
        _post(server, f"{RUTE}/baru", cookie_guru, _isian(token=TOKEN_RUSAK, id=ID_LAIN)),
        _post(server, f"{RUTE}/{ID_CORE}", cookie_guru, _isian(token=TOKEN_RUSAK, nama="Diubah guru")),
        _post(server, f"{RUTE}/{ID_CORE}/status", cookie_guru, {"token": TOKEN_RUSAK, "tujuan": "arsip"}),
    ]

    # Assert
    for kode, isi, _tajuk in permintaan:
        assert kode == 404
        assert isi == isi_asing
    assert _baris(server, ID_CORE) == sebelum
    assert _jumlah(server) == jumlah_sebelum


def test_anonim_tidak_bisa_mengubah_event(server):
    sebelum = _baris(server, ID_CORE)

    kode, _isi, _tajuk = _post(server, f"{RUTE}/{ID_CORE}", "", _isian(token=TOKEN_RUSAK, nama="Anonim"))

    assert kode == 404
    assert _baris(server, ID_CORE) == sebelum


def test_id_tidak_ada_dijawab_404(server):
    cookie = _cookie_admin(server)

    kode_get, _isi, _ = _get(server, f"{RUTE}/tidak_ada_2026", cookie)
    kode_post, _isi, _ = _post(server, f"{RUTE}/tidak_ada_2026", cookie, _isian(token=TOKEN_RUSAK))
    kode_status, _isi, _ = _post(server, f"{RUTE}/tidak_ada_2026/status", cookie,
                                 {"token": TOKEN_RUSAK, "tujuan": "arsip"})

    assert kode_get == kode_post == kode_status == 404


def test_hasil_tidak_dikenal_di_query_dijawab_404(server):
    cookie = _cookie_admin(server)

    kode, _isi, _ = _get(server, f"{RUTE}/{ID_CORE}?hasil=rahasia", cookie)

    assert kode == 404


def test_hasil_tersimpan_menampilkan_umpan_balik(server):
    cookie = _cookie_admin(server)

    kode, isi, _ = _get(server, f"{RUTE}/{ID_CORE}?hasil=tersimpan", cookie)

    assert kode == 200
    assert "Event lomba tersimpan" in isi


def test_menu_lomba_ada_di_grup_konten_dan_menyorot_halaman_lomba():
    # Arrange
    import admin_pages
    import admin_lomba_http

    # Act
    konten = dict(admin_pages.GRUP_SECTION)["Konten"]
    rute = dict((sid, url) for sid, _label, url in admin_pages.SECTION)

    # Assert
    assert "lomba" in konten
    assert rute["lomba"] == "/admin/lomba"
    assert admin_lomba_http.SEKSI == "lomba"
