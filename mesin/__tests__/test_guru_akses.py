"""Guard akses guru ke anak lewat `guru_akses` (P3 tahap 3a, keputusan Pemilik K1 = a, 2 Des 2026).

Guru boleh memakai alat diagnosis untuk anak bila ia pemilik keluarga ATAU punya penugasan aktif (Private, kelompok
Mini, atau ganti guru permanen). Guru pengganti karena izin (satu sesi) TIDAK mendapat akses, dan akses penugasan
berakhir saat order tidak aktif. Fail-closed: jadwal yang tak terbaca menolak cabang penugasan, pemilik tetap diizinkan.
Data sepenuhnya sintetis; waktu dipatok lewat argumen `kini` (unit) dan fixture `jam` (HTTP).
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass

import pytest

import admin_store
import admin_store_core
import auth
import database
import guru_akses
import guru_catatan_dasar as cat_dasar
import guru_izin
import guru_pertemuan_dasar as dasar
import jadwal_private_dasar as dsr
import jadwal_store as js
import kelas_kit
import schema_jadwal
import schema_tagihan_catatan
import sessions
from cek_http_kit import AKUN_A, AKUN_ADMIN, AKUN_B, id_akun, server, tambah_anak  # noqa: F401
from harian_kit import jam  # noqa: F401
from kelas_http_kit import pasang_skema

ADMIN = "admin_sintetis"
LOKASI = "https://meet.google.com/abc-defg-hij"
LOGIN_C = "guru-c"
LOGIN_D = "guru-d"
SANDI_GURU_C = "sandi-guru-c-sintetis-1"
SANDI_GURU_D = "sandi-guru-d-sintetis-1"
AKUN_C = (LOGIN_C, SANDI_GURU_C)
AKUN_D = (LOGIN_D, SANDI_GURU_D)
LOGIN_MURID = "feby"
NAMA_PRIVAT = "Anak Sintetis Privat"
NAMA_MINI = "Anak Sintetis Mini"
NAMA_GANTI = "Anak Sintetis Ganti"
NAMA_BELUM = "Anak Sintetis Belum"
NAMA_MENUNGGU = "Anak Sintetis Menunggu"
NAMA_PEMILIK_ASAL = "Anak Sintetis Pemilik Asal"
TANGGAL_PRIVAT = "2026-11-25"
TANGGAL_MINI = "2026-11-21"
KINI_AKTIF = "2026-11-24T02:00:00"
KINI_BELUM_BAYAR = "2026-11-21T10:00:00"
KINI_GANTI_KEDUA = "2026-11-24T03:00:00"
TANGGAL_PEMILIK_ASAL = "2026-11-26"
ID_TIDAK_ADA = 999_999
ID_ANAK_PERTAMA = 1
JALUR_SESI = "/sesi/{}"
JALUR_BAGIKAN = "/sesi/{}/bagikan"
JALUR_HAPUS = "/sesi/{}/hapus"
TABEL_TAUTAN = "tautan_sesi"


@pytest.fixture(autouse=True)
def berkas_ekstra(tmp_path, monkeypatch):
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-pertemuan-uji.db"))
    monkeypatch.setenv(cat_dasar.ENV_DB, str(tmp_path / "guru-catatan-uji.db"))
    monkeypatch.setenv(dsr.ENV_DB_PRIVATE if hasattr(dsr, "ENV_DB_PRIVATE") else dsr.ENV_BERKAS_DB,
                       str(tmp_path / "jadwal-private-uji.db"))


@dataclass(frozen=True)
class Dunia:
    """Kondisi sintetis: anak privat (pemilik guru-b, Private di guru A), anak Mini (kelompok guru A), anak ganti."""

    privat: int
    mini: int
    ganti: int
    order_privat: str
    order_ganti: str
    sesi_privat: int


def _prinsipal(login: str, peran: str = "guru") -> sessions.Principal:
    akun = auth.cari_akun(login)
    return sessions.Principal(pengguna=login, peran=peran, id_akun=akun["id_akun"], revisi_auth=1, metode="basic")


def _id_akun(login: str) -> str:
    return auth.cari_akun(login)["id_akun"]


def _tempatkan_privat(kon, guru_id: str, siswa: int, n: int, tanggal: str) -> str:
    tagihan = kelas_kit.lunas(kon, siswa, "private", n=n)
    js.tempatkan(kon, ADMIN, tagihan.order_id, guru_id=guru_id, tanggal=tanggal, jam="16:30",
                 sekarang=kelas_kit.SESUDAH_UPLOAD)
    return tagihan.order_id


def _tempatkan_mini(kon, kelompok_id: str, siswa: int, n: int) -> None:
    tagihan = kelas_kit.lunas(kon, siswa, "mini", n=n)
    js.tempatkan(kon, ADMIN, tagihan.order_id, kelompok_id=kelompok_id, sekarang=kelas_kit.SESUDAH_UPLOAD)


def _pertemuan_order(order_id: str) -> list:
    with js.buka(admin_store.BAWAAN) as kon:
        return [int(b[0]) for b in kon.execute("SELECT id FROM jadwal_pertemuan WHERE order_id=? ORDER BY mulai",
                                               (order_id,))]


def _boleh_siswa(server, principal, siswa_id, kini: str = KINI_AKTIF) -> bool:
    with server.buka() as kon:
        return guru_akses.boleh_siswa(kon, principal, siswa_id, kini=kini)


def _boleh_sesi(server, principal, sesi_id, kini: str = KINI_AKTIF) -> bool:
    with server.buka() as kon:
        return guru_akses.boleh_sesi(kon, principal, sesi_id, kini=kini)


def _ganti_guru_pertemuan(pertemuan_ids, login: str, kini: str = KINI_AKTIF) -> None:
    guru_izin.tetapkan_banyak(pertemuan_ids, cara=guru_izin.CARA_GANTI_GURU, guru_id=_id_akun(login),
                              oleh=_id_akun(AKUN_ADMIN[0]), kini=kini)


def _ganti_guru_permanen(order_id: str, login: str, kini: str = KINI_AKTIF) -> None:
    _ganti_guru_pertemuan(_pertemuan_order(order_id), login, kini)


def _pengganti_izin(pertemuan_id: int, login: str) -> None:
    guru_izin.tetapkan_pengganti(pertemuan_id, izin_id=None, cara=guru_izin.CARA_PENGGANTI,
                                 guru_id=_id_akun(login), oleh=_id_akun(AKUN_ADMIN[0]), kini=KINI_AKTIF)


def _jumlah_tautan(server) -> int:
    with server.buka() as kon:
        return int(kon.execute(f"SELECT COUNT(*) FROM {TABEL_TAUTAN}").fetchone()[0])


def _sesi_ada(server, sesi_id: int) -> bool:
    with server.buka() as kon:
        return kon.execute("SELECT 1 FROM sesi WHERE id = ?", (sesi_id,)).fetchone() is not None


def _buka_gagal(galat: Exception):
    def _buka(*_args, **_kwargs):
        raise galat
    return _buka


@pytest.fixture()
def dunia(server, jam):
    """Jadwal sintetis: Private anak pertama (id 1) di guru A, Mini di kelompok guru A, Private anak ganti di guru B."""
    jam.nilai = KINI_AKTIF
    pasang_skema(admin_store.BAWAAN)
    schema_jadwal.migrasikan(admin_store.BAWAAN)
    schema_tagihan_catatan.migrasikan(admin_store.BAWAAN)
    auth.tambah_akun(LOGIN_C, SANDI_GURU_C, "guru", path=auth.BERKAS_SANDI)
    auth.tambah_akun(LOGIN_D, SANDI_GURU_D, "guru", path=auth.BERKAS_SANDI)
    guru_a, guru_b = id_akun(AKUN_A), id_akun(AKUN_B)
    privat = tambah_anak(server, NAMA_PRIVAT, AKUN_B[0], None)
    mini = tambah_anak(server, NAMA_MINI, AKUN_B[0], None)
    ganti = tambah_anak(server, NAMA_GANTI, AKUN_A[0], None)
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        kelompok = js.buat_kelompok(kon, ADMIN, nama="Mini Sintetis", lokasi=LOKASI, guru_id=guru_a, kuota=5,
                                    tanggal=TANGGAL_MINI, jam="09:00", sekarang=kelas_kit.KINI)
        order_privat = _tempatkan_privat(kon, guru_a, privat, n=1, tanggal=TANGGAL_PRIVAT)
        _tempatkan_mini(kon, kelompok, mini, n=2)
        order_ganti = _tempatkan_privat(kon, guru_b, ganti, n=3, tanggal=TANGGAL_PRIVAT)
        kon.commit()
    with server.buka() as kon:
        sesi = database.buat_sesi(kon, privat, seed=7)
        kon.commit()
    return Dunia(privat=privat, mini=mini, ganti=ganti, order_privat=order_privat, order_ganti=order_ganti,
                 sesi_privat=sesi)


# --- Unit: boleh_siswa / boleh_sesi --------------------------------------------------------------------------


def test_admin_selalu_diizinkan(server, dunia):
    assert _boleh_siswa(server, _prinsipal(AKUN_ADMIN[0], "admin"), dunia.privat)


def test_pemilik_diizinkan_tanpa_membaca_jadwal(server, dunia, monkeypatch):
    panggilan = []

    def _catat(*args, **_kwargs):
        panggilan.append(args)
        return False

    monkeypatch.setattr(guru_akses, "_siswa_ditugaskan", _catat)
    assert _boleh_siswa(server, _prinsipal(AKUN_B[0]), dunia.privat)
    assert panggilan == []
    assert not _boleh_siswa(server, _prinsipal(AKUN_A[0]), dunia.privat)
    assert len(panggilan) == 1  # kontrol: non-pemilik memang sampai ke cabang penugasan


def test_guru_private_nonpemilik_diizinkan_lewat_penugasan(server, dunia):
    assert _boleh_siswa(server, _prinsipal(AKUN_A[0]), dunia.privat)


def test_guru_mini_kelompok_diizinkan_lewat_penugasan(server, dunia):
    assert _boleh_siswa(server, _prinsipal(AKUN_A[0]), dunia.mini)


def test_guru_ganti_guru_permanen_diizinkan(server, dunia):
    assert not _boleh_siswa(server, _prinsipal(LOGIN_C), dunia.ganti)  # sebelum ganti: tidak ada penugasan
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    assert _boleh_siswa(server, _prinsipal(LOGIN_C), dunia.ganti)


def test_guru_asal_kehilangan_penugasan_setelah_ganti_guru_permanen(server, dunia):
    asal = _prinsipal(AKUN_B[0])
    assert _boleh_siswa(server, asal, dunia.ganti)  # kontrol: guru penempatan asal, bukan pemilik anak
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    assert not _boleh_siswa(server, asal, dunia.ganti)
    assert _boleh_siswa(server, _prinsipal(LOGIN_C), dunia.ganti)


def test_izin_sesudah_ganti_guru_tidak_mengembalikan_guru_asal(server, dunia):
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    for pid in _pertemuan_order(dunia.order_ganti):  # izin menutupi baris ganti di SEMUA pertemuan order
        _pengganti_izin(pid, AKUN_A[0])
    assert not _boleh_siswa(server, _prinsipal(AKUN_B[0]), dunia.ganti)
    assert _boleh_siswa(server, _prinsipal(LOGIN_C), dunia.ganti)


def test_riwayat_ganti_guru_tak_terbaca_menutup_semua_penugasan(server, dunia, monkeypatch):
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    assert _boleh_siswa(server, _prinsipal(LOGIN_C), dunia.ganti)  # kontrol

    def _gagal(*_a, **_k):
        raise OSError("uji")
    monkeypatch.setattr(guru_izin, "ganti_guru_terbaru", _gagal)
    assert not _boleh_siswa(server, _prinsipal(AKUN_B[0]), dunia.ganti)  # guru asal tidak kembali
    assert not _boleh_siswa(server, _prinsipal(LOGIN_C), dunia.ganti)
    assert not _boleh_siswa(server, _prinsipal(AKUN_A[0]), dunia.privat)  # pemegang tak bisa dipastikan
    assert _boleh_siswa(server, _prinsipal(AKUN_B[0]), dunia.privat)  # pemilik tetap


def test_guru_asal_pemilik_keluarga_tetap_akses_setelah_ganti_guru(server, dunia):
    anak = tambah_anak(server, NAMA_PEMILIK_ASAL, AKUN_A[0], None)
    guru_a = _id_akun(AKUN_A[0])
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        order = _tempatkan_privat(kon, guru_a, anak, n=4, tanggal=TANGGAL_PEMILIK_ASAL)
        kon.commit()
    assert guru_akses._siswa_ditugaskan(guru_a, anak, KINI_AKTIF)  # kontrol: penugasan asal ada sebelum ganti
    _ganti_guru_permanen(order, LOGIN_C)
    assert not guru_akses._siswa_ditugaskan(guru_a, anak, KINI_AKTIF)  # penugasan asal sudah lepas
    assert _boleh_siswa(server, _prinsipal(AKUN_A[0]), anak)  # tetap lewat cabang pemilik keluarga
    assert _boleh_siswa(server, _prinsipal(LOGIN_C), anak)


@pytest.mark.parametrize("login_akhir", [LOGIN_D, AKUN_B[0]], ids=["guru_lain", "kembali_ke_asal"])
def test_ganti_guru_terakhir_menentukan_pemegang(server, dunia, login_akhir):
    pertemuan = _pertemuan_order(dunia.order_ganti)
    assert len(pertemuan) >= 3  # kontrol: order punya beberapa pertemuan untuk ganti sebagian
    _ganti_guru_pertemuan(pertemuan, LOGIN_C)
    assert _boleh_siswa(server, _prinsipal(LOGIN_C), dunia.ganti)  # kontrol: ganti pertama berlaku
    _ganti_guru_pertemuan(pertemuan[1:2], login_akhir, kini=KINI_GANTI_KEDUA)
    for login in (AKUN_B[0], LOGIN_C, LOGIN_D):
        assert _boleh_siswa(server, _prinsipal(login), dunia.ganti) == (login == login_akhir), login


def test_guru_pengganti_izin_ditolak_dan_penugasan_asal_tetap(server, dunia):
    pertemuan = _pertemuan_order(dunia.order_privat)[0]
    _pengganti_izin(pertemuan, LOGIN_D)
    assert guru_izin.penanganan()[pertemuan]["cara"] == guru_izin.CARA_PENGGANTI  # pengganti benar-benar tercatat
    assert not _boleh_siswa(server, _prinsipal(LOGIN_D), dunia.privat)
    assert _boleh_siswa(server, _prinsipal(AKUN_A[0]), dunia.privat)  # kontrol: guru penugasan asal tetap berlaku


def test_guru_lain_tanpa_penugasan_ditolak(server, dunia):
    assert _boleh_siswa(server, _prinsipal(AKUN_A[0]), dunia.privat)  # kontrol
    assert not _boleh_siswa(server, _prinsipal(LOGIN_C), dunia.privat)


def _tempatkan_belum_lunas(kon, order_id: str, guru_id: str) -> None:
    """Penempatan Private langsung lewat SQL untuk order yang belum lunas (`js.tempatkan` menolaknya)."""
    kon.execute("INSERT INTO jadwal_penempatan(order_id,kelompok_id,guru_id,lokasi,dibuat,diubah,dibuat_oleh,"
                "diubah_oleh) VALUES(?,?,?,?,?,?,?,?)",
                (order_id, None, guru_id, LOKASI, KINI_AKTIF, KINI_AKTIF, ADMIN, ADMIN))


def test_order_belum_bayar_dan_kedaluwarsa_tidak_memberi_penugasan(server, dunia):
    anak = tambah_anak(server, NAMA_BELUM, AKUN_B[0], None)
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        tagihan = kelas_kit.tagih(kon, anak, "private", sekarang=kelas_kit.KINI)
        _tempatkan_belum_lunas(kon, tagihan.order_id, _id_akun(AKUN_A[0]))
        kon.commit()
    assert not _boleh_siswa(server, _prinsipal(AKUN_A[0]), anak, kini=KINI_BELUM_BAYAR)  # belum_bayar
    assert not _boleh_siswa(server, _prinsipal(AKUN_A[0]), anak, kini=KINI_AKTIF)  # jendela bayar sudah lewat


def test_order_menunggu_verifikasi_tidak_memberi_penugasan_sampai_lunas(server, dunia):
    anak = tambah_anak(server, NAMA_MENUNGGU, AKUN_B[0], None)
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        tagihan, bukti_id = kelas_kit.menunggu(kon, anak, "private", n=4)
        _tempatkan_belum_lunas(kon, tagihan.order_id, _id_akun(AKUN_A[0]))
        kon.commit()
    assert not _boleh_siswa(server, _prinsipal(AKUN_A[0]), anak)  # menunggu keputusan admin
    with js.buka(admin_store.BAWAAN, tulis_data=True) as kon:
        kelas_kit.setuju(kon, tagihan, bukti_id)
        kon.commit()
    assert _boleh_siswa(server, _prinsipal(AKUN_A[0]), anak)  # kontrol: sama persis setelah lunas


def test_siswa_id_bukan_bilangan_bulat_tidak_lolos_penugasan(server, dunia):
    assert dunia.privat == ID_ANAK_PERTAMA, "uji tipe butuh anak ber-id 1 agar True == 1 dan 1.0 == 1 terbaca"
    principal = _prinsipal(AKUN_A[0])
    assert _boleh_siswa(server, principal, ID_ANAK_PERTAMA)  # kontrol
    for nilai in (True, 1.0, "1", 0, -1):
        assert not _boleh_siswa(server, principal, nilai), repr(nilai)


def test_peran_murid_tidak_pernah_lolos_penugasan(server, dunia):
    assert not _boleh_siswa(server, _prinsipal(LOGIN_MURID, "murid"), dunia.privat)


def test_mode_lokal_tanpa_principal_hanya_pemilik(server, dunia):
    with server.buka() as kon:
        assert guru_akses.boleh_siswa(kon, None, dunia.privat, pengguna=AKUN_B[0], peran="guru", kini=KINI_AKTIF)
        assert not guru_akses.boleh_siswa(kon, None, dunia.privat, pengguna=AKUN_A[0], peran="guru",
                                          kini=KINI_AKTIF)


@pytest.mark.parametrize("galat", [sqlite3.OperationalError("uji"), admin_store_core.StoreBelumSiap("uji")],
                         ids=["sqlite", "belum_siap"])
def test_jadwal_tak_terbaca_tetap_menolak_penugasan(server, dunia, monkeypatch, galat):
    assert _boleh_siswa(server, _prinsipal(AKUN_A[0]), dunia.privat)  # kontrol: jadwal terbaca
    monkeypatch.setattr(js, "buka", _buka_gagal(galat))
    assert not _boleh_siswa(server, _prinsipal(AKUN_A[0]), dunia.privat)
    assert _boleh_siswa(server, _prinsipal(AKUN_B[0]), dunia.privat)  # pemilik tidak bergantung pada jadwal


def test_guard_sesi_mengikuti_anak_pemilik_sesi(server, dunia):
    assert _boleh_sesi(server, _prinsipal(AKUN_A[0]), dunia.sesi_privat)
    assert not _boleh_sesi(server, _prinsipal(LOGIN_C), dunia.sesi_privat)
    assert not _boleh_sesi(server, _prinsipal(AKUN_ADMIN[0], "admin"), ID_TIDAK_ADA)  # sesi tidak ada


# --- HTTP: server nyata, rute guru yang memakai guard ----------------------------------------------------------


def test_http_guru_penugasan_melihat_sesi_dan_membagikan_tautan(server, dunia):
    kode, isi, _ = server.minta(JALUR_SESI.format(dunia.sesi_privat), auth=AKUN_A)
    assert kode == 200 and f'action="/sesi/{dunia.sesi_privat}/bagikan"' in isi
    assert _jumlah_tautan(server) == 0
    kode, isi, _ = server.minta(JALUR_BAGIKAN.format(dunia.sesi_privat), auth=AKUN_A, data={})
    assert kode == 200 and 'id="tautan-sesi"' in isi
    assert _jumlah_tautan(server) == 1


def test_http_guru_penugasan_melihat_profil_anak(server, dunia):
    kode, isi, _ = server.minta(f"/anak/{dunia.privat}", auth=AKUN_A)
    assert kode == 200 and NAMA_PRIVAT in isi


def test_http_pemilik_dan_admin_tetap_melihat_sesi(server, dunia):
    for akun in (AKUN_B, AKUN_ADMIN):
        kode, _, _ = server.minta(JALUR_SESI.format(dunia.sesi_privat), auth=akun)
        assert kode == 200, akun[0]


def test_http_guru_lain_404_identik_tanpa_efek(server, dunia):
    acuan = server.minta(JALUR_SESI.format(ID_TIDAK_ADA), auth=AKUN_C)
    kode, isi, _ = server.minta(JALUR_SESI.format(dunia.sesi_privat), auth=AKUN_C)
    assert kode == 404 == acuan[0] and isi == acuan[1]
    acuan_bagikan = server.minta(JALUR_BAGIKAN.format(ID_TIDAK_ADA), auth=AKUN_C, data={})
    tautan_sebelum = _jumlah_tautan(server)
    kode, isi, _ = server.minta(JALUR_BAGIKAN.format(dunia.sesi_privat), auth=AKUN_C, data={})
    assert kode == 404 == acuan_bagikan[0] and isi == acuan_bagikan[1]
    assert _jumlah_tautan(server) == tautan_sebelum
    kode, _, _ = server.minta(JALUR_HAPUS.format(dunia.sesi_privat), auth=AKUN_C, data={"konfirmasi": "1"})
    assert kode == 404
    assert _sesi_ada(server, dunia.sesi_privat)


def test_http_pengganti_izin_404_identik_tanpa_efek(server, dunia):
    _pengganti_izin(_pertemuan_order(dunia.order_privat)[0], LOGIN_D)
    acuan = server.minta(JALUR_SESI.format(ID_TIDAK_ADA), auth=AKUN_D)
    kode, isi, _ = server.minta(JALUR_SESI.format(dunia.sesi_privat), auth=AKUN_D)
    assert kode == 404 == acuan[0] and isi == acuan[1]
    tautan_sebelum = _jumlah_tautan(server)
    kode, _, _ = server.minta(JALUR_BAGIKAN.format(dunia.sesi_privat), auth=AKUN_D, data={})
    assert kode == 404
    assert _jumlah_tautan(server) == tautan_sebelum
    assert server.minta(JALUR_SESI.format(dunia.sesi_privat), auth=AKUN_A)[0] == 200  # kontrol


def test_http_guru_asal_404_identik_tanpa_efek_setelah_ganti_guru(server, dunia):
    with server.buka() as kon:
        sesi = database.buat_sesi(kon, dunia.ganti, seed=11)
        kon.commit()
    jalur = JALUR_SESI.format(sesi)
    assert server.minta(jalur, auth=AKUN_B)[0] == 200  # kontrol: guru asal masih punya penugasan
    _ganti_guru_permanen(dunia.order_ganti, LOGIN_C)
    acuan = server.minta(JALUR_SESI.format(ID_TIDAK_ADA), auth=AKUN_B)
    kode, isi, _ = server.minta(jalur, auth=AKUN_B)
    assert kode == 404 == acuan[0] and isi == acuan[1]
    acuan_bagikan = server.minta(JALUR_BAGIKAN.format(ID_TIDAK_ADA), auth=AKUN_B, data={})
    tautan_sebelum = _jumlah_tautan(server)
    kode, isi, _ = server.minta(JALUR_BAGIKAN.format(sesi), auth=AKUN_B, data={})
    assert kode == 404 == acuan_bagikan[0] and isi == acuan_bagikan[1]
    assert _jumlah_tautan(server) == tautan_sebelum
    kode, _, _ = server.minta(JALUR_HAPUS.format(sesi), auth=AKUN_B, data={"konfirmasi": "1"})
    assert kode == 404
    assert _sesi_ada(server, sesi)
    assert server.minta(jalur, auth=AKUN_C)[0] == 200  # kontrol: guru penugasan baru tetap berakses


def test_masa_akses_lewat_mencabut_penugasan(server, dunia):
    """Order lunas tetap berstatus aktif, tetapi setelah MAX(kelas_akses.berakhir) lewat guru penugasan ditolak."""
    import admin_store
    import jadwal_store
    with jadwal_store.buka(admin_store.BAWAAN) as kon:
        berakhir = kon.execute("SELECT MAX(berakhir) FROM kelas_akses WHERE order_id = ?",
                               (dunia.order_privat,)).fetchone()[0]
    assert berakhir is not None and berakhir > KINI_AKTIF
    assert _boleh_siswa(server, _prinsipal(AKUN_A[0]), dunia.privat, kini=KINI_AKTIF)
    assert not _boleh_siswa(server, _prinsipal(AKUN_A[0]), dunia.privat, kini=berakhir)
