"""Profil anak K2 `/guru/anak/<siswa_id>` dan anak akun di tabel Murid (P3 tahap 3b).

Pemilik keluarga (`siswa.pemilik`) dan guru penugasan aktif boleh membuka profil. Guru lain, guru asal setelah
ganti guru permanen, pengganti izin, murid, anonim, dan admin mendapat jawaban yang identik dengan rute tak dikenal
untuk akun yang sama, tanpa efek. Data sintetis; waktu dipatok lewat fixture `jam`.

Berkas ini hanya mengimpor modul produk dan *_kit.py agar harness mutasi (`test_guru_anak_mutation.py`) bisa
menyalinnya.
"""
from __future__ import annotations

import urllib.parse
from dataclasses import dataclass

import pytest

import admin_store
import auth
import guru_catatan_dasar as cat_dasar
import guru_izin
import guru_murid_baca
import guru_murid_http
import guru_panel_http
import guru_pertemuan_dasar as dasar
import jadwal_private_dasar as dsr
import jadwal_store as js
import kelas_kit
import schema_jadwal
import schema_tagihan_catatan
from cek_http_kit import (  # noqa: F401
    AKUN_A, AKUN_ADMIN, AKUN_B, AKUN_MURID, id_akun, jumlah, keadaan, server, tambah_anak,
)
from harian_kit import jam  # noqa: F401
from kelas_http_kit import pasang_skema

LOGIN_A, LOGIN_B = AKUN_A[0], AKUN_B[0]
LOGIN_C, SANDI_C = "guru-c", "sandi-guru-c-sintetis-1"
LOGIN_D, SANDI_D = "guru-d", "sandi-guru-d-sintetis-1"
AKUN_C = (LOGIN_C, SANDI_C)
AKUN_D = (LOGIN_D, SANDI_D)
ADMIN = "admin_sintetis"
LOKASI = "https://meet.google.com/abc-defg-hij"
KINI = "2026-11-24T02:00:00"
TANGGAL_MINI = "2026-11-21"
TANGGAL_PRIVAT = "2026-11-25"
NAMA_RUMAH = "Anak Sintetis Rumah"
NAMA_BETA = "Anak Sintetis Beta"
NAMA_ALFA = "Anak Sintetis Alfa"
NAMA_DELTA = "Anak Sintetis Delta"
NAMA_TITIPAN = "Anak Sintetis Titipan"
PATH_TIDAK_ADA = "/guru/tidak-ada"
ID_TIDAK_ADA = 999_999
JUMLAH_TAB_PRIVAT = 6  # lima tab lama + "Latihan & Diagnosis"


@pytest.fixture(autouse=True)
def berkas_ekstra(tmp_path, monkeypatch):
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-pertemuan-uji.db"))
    monkeypatch.setenv(cat_dasar.ENV_DB, str(tmp_path / "guru-catatan-uji.db"))
    monkeypatch.setenv(dsr.ENV_DB_PRIVATE if hasattr(dsr, "ENV_DB_PRIVATE") else dsr.ENV_BERKAS_DB,
                       str(tmp_path / "jadwal-private-uji.db"))


@pytest.fixture()
def v2_hidup(monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: True)
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: True)


@dataclass(frozen=True)
class Dunia:
    rumah: int  # pemilik A, tanpa order
    beta: int  # pemilik A, Private di A
    alfa: int  # pemilik A, Mini di kelompok A
    delta: int  # pemilik B, Private di B
    titipan: int  # pemilik B, Private di A (guru A bukan pemilik)
    ord_beta: str
    ord_delta: str
    ord_titipan: str


def _tempatkan_privat(kon, guru_id: str, siswa: int, n: int, tanggal: str, pukul: str = "16:30") -> str:
    tagihan = kelas_kit.lunas(kon, siswa, "private", n=n)
    js.tempatkan(kon, ADMIN, tagihan.order_id, guru_id=guru_id, tanggal=tanggal, jam=pukul,
                 sekarang=kelas_kit.SESUDAH_UPLOAD)
    return tagihan.order_id


def _tempatkan_mini(kon, kelompok_id: str, siswa: int, n: int) -> None:
    tagihan = kelas_kit.lunas(kon, siswa, "mini", n=n)
    js.tempatkan(kon, ADMIN, tagihan.order_id, kelompok_id=kelompok_id, sekarang=kelas_kit.SESUDAH_UPLOAD)


def _pertemuan_order(order_id: str) -> list:
    with js.buka(admin_store.BAWAAN) as kon:
        return [int(b[0]) for b in kon.execute("SELECT id FROM jadwal_pertemuan WHERE order_id=? ORDER BY mulai",
                                               (order_id,))]


def _id_login(login: str) -> str:
    return auth.cari_akun(login)["id_akun"]


def _ganti_guru_permanen(order_id: str, login: str) -> None:
    guru_izin.tetapkan_banyak(_pertemuan_order(order_id), cara=guru_izin.CARA_GANTI_GURU, guru_id=_id_login(login),
                              oleh=_id_login(AKUN_ADMIN[0]), kini=KINI)


def _pengganti_izin(pertemuan_id: int, login: str) -> None:
    guru_izin.tetapkan_pengganti(pertemuan_id, izin_id=None, cara=guru_izin.CARA_PENGGANTI,
                                 guru_id=_id_login(login), oleh=_id_login(AKUN_ADMIN[0]), kini=KINI)


@pytest.fixture()
def dunia(server, jam, v2_hidup):  # noqa: F811
    jam.nilai = KINI
    pasang_skema(admin_store.BAWAAN)
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    schema_tagihan_catatan.migrasikan(admin_store.BAWAAN)
    auth.tambah_akun(LOGIN_C, SANDI_C, "guru", path=auth.BERKAS_SANDI)
    auth.tambah_akun(LOGIN_D, SANDI_D, "guru", path=auth.BERKAS_SANDI)
    guru_a, guru_b = id_akun(AKUN_A), id_akun(AKUN_B)
    rumah = tambah_anak(server, NAMA_RUMAH, LOGIN_A, None)
    beta = tambah_anak(server, NAMA_BETA, LOGIN_A, None)
    alfa = tambah_anak(server, NAMA_ALFA, LOGIN_A, None)
    delta = tambah_anak(server, NAMA_DELTA, LOGIN_B, None)
    titipan = tambah_anak(server, NAMA_TITIPAN, LOGIN_B, None)
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        kelompok = js.buat_kelompok(kon, ADMIN, nama="Mini Sintetis", lokasi=LOKASI, guru_id=guru_a, kuota=5,
                                    tanggal=TANGGAL_MINI, jam="09:00", sekarang=kelas_kit.KINI)
        ord_beta = _tempatkan_privat(kon, guru_a, beta, n=2, tanggal=TANGGAL_PRIVAT)
        _tempatkan_mini(kon, kelompok, alfa, n=1)
        ord_delta = _tempatkan_privat(kon, guru_b, delta, n=3, tanggal=TANGGAL_PRIVAT)
        ord_titipan = _tempatkan_privat(kon, guru_a, titipan, n=4, tanggal=TANGGAL_PRIVAT, pukul="10:00")
        kon.commit()
    return Dunia(rumah=rumah, beta=beta, alfa=alfa, delta=delta, titipan=titipan,
                 ord_beta=ord_beta, ord_delta=ord_delta, ord_titipan=ord_titipan)


def _jalur(siswa_id: int) -> str:
    return "/guru/anak/%d" % siswa_id


def _tautan_anak(siswa_id: int) -> str:
    return 'href="/guru/anak/%d"' % siswa_id


def _keadaan_db(server) -> tuple:
    return keadaan(server) + (jumlah(server, "siswa"),)


def _identik_dengan_rute_tak_dikenal(server, jalur: str, akun) -> None:
    acuan = server.minta(PATH_TIDAK_ADA, auth=akun)
    kode, isi, _ = server.minta(jalur, auth=akun)
    assert (kode, isi) == acuan[:2], jalur


def _404_identik_tanpa_efek(server, jalur: str, akun) -> None:
    sebelum = _keadaan_db(server)
    _identik_dengan_rute_tak_dikenal(server, jalur, akun)
    assert server.minta(jalur, auth=akun)[0] == 404, jalur
    assert _keadaan_db(server) == sebelum, jalur


# --- profil anak: yang boleh melihat ----------------------------------------------------------------------------


def test_pemilik_tanpa_order_melihat_profil_anak(server, dunia):
    kode, isi, _ = server.minta(_jalur(dunia.rumah), auth=AKUN_A)
    assert kode == 200 and NAMA_RUMAH in isi
    assert 'href="/anak/%d/persiapan"' % dunia.rumah in isi and "Ruang kerja lama" not in isi
    assert "Anak saya" in isi
    for terlarang in ("Beri tugas", "kunci-tingkat", "kor_", "siswa_id"):
        assert terlarang not in isi, terlarang


def test_guru_penugasan_non_pemilik_melihat_profil_anak(server, dunia):
    kode, isi, _ = server.minta(_jalur(dunia.titipan), auth=AKUN_A)
    assert kode == 200 and NAMA_TITIPAN in isi


def test_pemilik_dengan_order_di_guru_lain_tetap_melihat_profil(server, dunia):
    assert server.minta(_jalur(dunia.titipan), auth=AKUN_B)[0] == 200


# --- profil anak: yang ditolak identik dengan rute tak dikenal ---------------------------------------------------


def test_guru_lain_404_identik_tanpa_efek(server, dunia):
    for sid in (dunia.beta, dunia.alfa):
        _404_identik_tanpa_efek(server, _jalur(sid), AKUN_B)


def test_guru_asal_setelah_ganti_guru_404_identik_tanpa_efek(server, dunia):
    assert server.minta(_jalur(dunia.titipan), auth=AKUN_A)[0] == 200  # kontrol: penugasan masih berlaku
    _ganti_guru_permanen(dunia.ord_titipan, LOGIN_C)
    _404_identik_tanpa_efek(server, _jalur(dunia.titipan), AKUN_A)
    assert server.minta(_jalur(dunia.titipan), auth=AKUN_C)[0] == 200  # guru pengganti tetap berakses
    assert server.minta(_jalur(dunia.titipan), auth=AKUN_B)[0] == 200  # pemilik keluarga tetap berakses


def test_pengganti_izin_404_identik_tanpa_efek(server, dunia):
    _pengganti_izin(_pertemuan_order(dunia.ord_titipan)[0], LOGIN_D)
    _404_identik_tanpa_efek(server, _jalur(dunia.titipan), AKUN_D)
    assert server.minta(_jalur(dunia.titipan), auth=AKUN_A)[0] == 200  # kontrol: guru asal tetap berakses


@pytest.mark.parametrize("akun", [AKUN_MURID, None], ids=["murid", "anonim"])
def test_murid_dan_anonim_identik_dengan_rute_tak_dikenal(server, dunia, akun):
    _identik_dengan_rute_tak_dikenal(server, _jalur(dunia.beta), akun)


def test_admin_404_identik_karena_bukan_principal_guru(server, dunia):
    _404_identik_tanpa_efek(server, _jalur(dunia.beta), AKUN_ADMIN)


def _teks_cacat(sid: int) -> list:
    """Bentuk id yang harus ditolak. `0<sid>`, `+<sid>` dan fullwidth lolos bila memakai int() langsung."""
    lebar_penuh = "".join(chr(ord(c) + 0xFEE0) for c in str(sid))
    return ["0", "01", "0%d" % sid, "+%d" % sid, "%d_0" % sid, "1_0", "abc", "%d/x" % sid,
            str(ID_TIDAK_ADA), urllib.parse.quote(lebar_penuh)]


def test_id_cacat_404_identik_tanpa_efek(server, dunia):
    sebelum = _keadaan_db(server)
    for teks in _teks_cacat(dunia.beta):
        jalur = "/guru/anak/" + teks
        _identik_dengan_rute_tak_dikenal(server, jalur, AKUN_A)
        assert server.minta(jalur, auth=AKUN_A)[0] == 404, teks
    assert _keadaan_db(server) == sebelum


def test_sakelar_v2_mati_404_identik(server, dunia, monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: False)
    _404_identik_tanpa_efek(server, _jalur(dunia.beta), AKUN_A)


def test_sakelar_profil_murid_mati_404_identik(server, dunia, monkeypatch):
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: False)
    _404_identik_tanpa_efek(server, _jalur(dunia.beta), AKUN_A)


# --- daftar /guru/murid: anak akun di tabel Murid ---------------------------------------------------------------


def test_daftar_bagian_anak_akun_tanpa_duplikat_private(server, dunia):
    kode, isi, _ = server.minta("/guru/murid", auth=AKUN_A)
    assert kode == 200 and 'id="anak-akun"' in isi
    assert _tautan_anak(dunia.rumah) in isi  # tanpa order, pemilik keluarga
    assert _tautan_anak(dunia.alfa) not in isi  # Mini guru ini: sejak 7 Des 2026 di tabel lewat order-nya
    assert _tautan_anak(dunia.beta) not in isi  # Private guru ini: hanya di tabel Private
    assert 'href="/guru/murid/%s"' % dunia.ord_beta in isi  # tabel Private tetap memuat murid itu
    assert _tautan_anak(dunia.delta) not in isi  # anak keluarga lain
    assert _tautan_anak(dunia.titipan) not in isi  # pemilik B, bukan guru ini


def test_daftar_pemilik_dengan_order_di_guru_lain_tampil_di_bagian_anak(server, dunia):
    kode, isi, _ = server.minta("/guru/murid", auth=AKUN_B)
    assert kode == 200
    assert _tautan_anak(dunia.titipan) in isi  # pemilik B, order di A: tampil di bagian anak B
    assert 'href="/guru/murid/%s"' % dunia.ord_titipan not in isi  # tidak di tabel Private B
    assert _tautan_anak(dunia.delta) not in isi  # sudah di tabel Private B
    assert 'href="/guru/murid/%s"' % dunia.ord_delta in isi


def test_daftar_tanpa_anak_milik_tidak_menampilkan_bagian(server, dunia):
    kode, isi, _ = server.minta("/guru/murid", auth=AKUN_C)
    assert kode == 200 and 'href="/guru/anak/' not in isi


def test_daftar_v1_tanpa_bagian_anak(server, dunia, monkeypatch):
    monkeypatch.setattr(guru_panel_http, "aktif", lambda: False)
    kode, isi, _ = server.minta("/guru/murid", auth=AKUN_A)
    assert kode == 200 and 'href="/guru/anak/' not in isi


def test_bagian_anak_dibatasi_dan_menyebut_total(server, dunia, monkeypatch):
    monkeypatch.setattr(guru_murid_baca, "MAKS_ANAK_AKUN", 0)
    kode, isi, _ = server.minta("/guru/murid", auth=AKUN_A)
    assert kode == 200 and "Menampilkan 0 dari 1 anak." in isi  # rumah saja; beta (Private) dan alfa (Mini) di tabel


# --- tab Latihan & Diagnosis di profil Private ---------------------------------------------------------------


def test_profil_private_punya_tab_latihan_diagnosis(server, dunia):
    kode, isi, _ = server.minta("/guru/murid/%s?tab=diagnosis" % dunia.ord_beta, auth=AKUN_A)
    assert kode == 200 and "Latihan &amp; Diagnosis" in isi
    assert 'href="/anak/%d/persiapan"' % dunia.beta in isi and "Ruang kerja lama" not in isi
    pos = isi.index('href="/guru/murid/%s?tab=diagnosis" aria-current="page"' % dunia.ord_beta)
    nav = isi[isi.rindex("<nav", 0, pos):isi.index("</nav>", pos)]
    assert nav.count('href="/guru/murid/%s?tab=' % dunia.ord_beta) == JUMLAH_TAB_PRIVAT
    assert 'href="/guru/murid/%s?tab=diagnosis" aria-current="page"' % dunia.ord_beta in isi


# --- beranda v2: kartu "Latihan mandiri" (tahap 3e) ------------------------------------------------------------


def test_beranda_v2_latihan_mandiri_menuju_daftar_anak(server, dunia):
    kode, isi, _ = server.minta("/guru", auth=AKUN_A)
    assert kode == 200 and "Latihan mandiri" in isi
    assert 'href="/guru/murid#anak-akun"' in isi
    assert "tampilan=latihan" not in isi  # alat lama tidak ditaut dari v2
    daftar = server.minta("/guru/murid", auth=AKUN_A)[1]
    assert 'id="anak-akun"' in daftar  # jangkar tujuan ada


def test_beranda_v2_profil_murid_mati_tanpa_kartu_latihan_mandiri(server, dunia, monkeypatch):
    monkeypatch.setattr(guru_murid_http, "aktif", lambda: False)
    kode, isi, _ = server.minta("/guru", auth=AKUN_A)
    assert kode == 200 and "Latihan mandiri" not in isi  # tab tujuan tak terjangkau, kartu disembunyikan
    assert "Buka daftar anak" not in isi and 'href="/guru/murid#anak-akun"' not in isi


def test_beranda_v2_tanpa_anak_tanpa_kartu_latihan(server, dunia):
    kode, isi, _ = server.minta("/guru", auth=AKUN_C)
    assert kode == 200 and "Latihan mandiri" not in isi and "#anak-akun" not in isi


