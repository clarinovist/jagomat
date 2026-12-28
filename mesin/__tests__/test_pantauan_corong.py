"""Corong per keluarga dan kartu pantauan di `/admin/laporan`, data sintetis.

Waktu acuan: keluarga didaftarkan lewat layanan asli, kegiatan ditulis langsung dengan bentuk waktu tiap sumber
(`sesi.mulai` WIB naif, harian/lomba epoch, `ortu_login.dibuat` UTC naif).
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import admin_pembayaran_semua as bayar
import akun_ortu_kit as kit
import akun_ortu_store as ortu
import auth
import database
import pantauan_corong
import pantauan_dasar
import pantauan_pages
import sessions
from admin_transfer_kit import login_admin, minta_admin
from harian_mutasi_kit import uji_mutasi
from http_test_kit import SANDI_GURU, SANDI_MURID
from pesanan_http_kit import jam, keluarga, server, tertutup  # noqa: F401
from pesanan_transfer_http_kit import transfer  # noqa: F401

UTC = timezone.utc


def _epoch(tahun, bulan, hari, jam_utc=3, menit=0) -> int:
    return int(datetime(tahun, bulan, hari, jam_utc, menit, tzinfo=UTC).timestamp())


DAFTAR_MALAM = _epoch(2027, 1, 15, 18)  # 16 Jan 01.00 WIB
SEKARANG = _epoch(2027, 1, 20)  # 20 Jan 10.00 WIB


@pytest.fixture
def lembaga(tmp_path, monkeypatch):
    monkeypatch.setattr(bayar, "baca", lambda *_a, **_k: ((), ()))
    return kit.siapkan(tmp_path, monkeypatch)


def _keluarga(lembaga, nomor=1, kini=DAFTAR_MALAM):
    hasil = kit.layanan.daftar(kit.permintaan(lembaga, nomor, wa="62812000001%02d" % nomor), kini)
    return hasil.principal.id_akun, hasil.siswa_id


def _anak_tambahan(id_akun, nama="Adik Sintetis"):
    with database.buka() as kon:
        siswa = kon.execute("INSERT INTO siswa(nama, tingkat, pemilik) VALUES (?, 'P3', 'guru')", (nama,)).lastrowid
        ortu.sambungkan(kon, id_akun, siswa, "admin-sintetis", "uji", DAFTAR_MALAM)
    return siswa


def _sesi(siswa_id, mulai_wib):
    with database.buka() as kon:
        kon.execute("INSERT INTO sesi(siswa_id, seed, mulai) VALUES (?, 1, ?)", (siswa_id, mulai_wib))


def _harian(siswa_id, epoch):
    with database.buka() as kon:
        kon.execute("INSERT INTO harian_sesi(siswa_id, tingkat, seed, jumlah_soal, mulai_epoch, selesai_epoch, status)"
                    " VALUES (?, 't3', 1, 10, ?, ?, 'selesai')", (siswa_id, epoch, epoch))


def _lomba(siswa_id, epoch):
    with database.buka() as kon:
        kon.execute("INSERT INTO lomba_sesi(siswa_id, paket_id, seed, mulai_epoch, batas_epoch, status)"
                    " VALUES (?, 'sintetis', 1, ?, ?, 'berjalan')", (siswa_id, epoch, epoch + 60))


def _cek(siswa_id, id_akun, selesai_pada=None):
    hasil = (80, "Cukup baik", "sintetis") if selesai_pada else (None, None, None)
    with database.buka() as kon:
        kon.execute(
            "INSERT INTO cek_gratis(siswa_id, id_akun, setuju_pada, versi_notice, dibuat, selesai_pada, skor, "
            "kategori, ringkasan) VALUES (?, ?, '2027-01-16T00:00:00', 'v', '2027-01-16T00:00:00', ?, ?, ?, ?)",
            (siswa_id, id_akun, selesai_pada, *hasil))


def _isi_pantauan(sql, baris):
    with pantauan_dasar.buka_tulis() as kon:
        kon.executemany(sql, baris)


def _lunas(monkeypatch, *siswa, status=bayar.S_LUNAS, gagal=()):
    baris = tuple(bayar.BarisBayar(bayar.JENIS_HARIAN, "o%d" % i, 1000, status, "2027-01-17T00:00:00", siswa_id=s)
                  for i, s in enumerate(siswa))
    monkeypatch.setattr(bayar, "baca", lambda *_a, **_k: (baris, gagal))


def _corong(sekarang=SEKARANG):
    return pantauan_corong.baca_corong(None, sekarang)


def _tahap(angka):
    return (angka.daftar, angka.mulai, angka.selesai, angka.kembali, angka.bayar)


# --- corong ----------------------------------------------------------------------

def test_kosong_tanpa_keluarga(lembaga):
    corong = _corong()
    assert [(hari, _tahap(a)) for hari, a in corong.per_hari] == [(7, (0,) * 5), (30, (0,) * 5)]
    assert corong.per_sumber == () and corong.kosong


def test_kohort_tujuh_dan_tiga_puluh_hari_memakai_tanggal_wib(lembaga):
    _keluarga(lembaga, 1, DAFTAR_MALAM)
    _keluarga(lembaga, 2, _epoch(2027, 1, 13, 17, 30))  # 14 Jan 00.30 WIB: hari ke-7 dari 20 Jan
    _keluarga(lembaga, 3, _epoch(2027, 1, 13, 16, 30))  # 13 Jan 23.30 WIB: di luar 7 hari
    _keluarga(lembaga, 4, _epoch(2026, 12, 1))  # di luar 30 hari
    assert [a.daftar for _hari, a in _corong().per_hari] == [2, 3]


def test_kegiatan_di_tanggal_daftar_wib_bukan_kembali(lembaga):
    id_akun, siswa = _keluarga(lembaga)
    _sesi(siswa, "2027-01-16 09:00:00")
    _harian(siswa, _epoch(2027, 1, 16, 10))  # 16 Jan 17.00 WIB
    _lomba(siswa, _epoch(2027, 1, 16, 16, 30))  # 16 Jan 23.30 WIB
    assert _corong().per_hari[1][1].kembali == 0


@pytest.mark.parametrize("catat", [
    lambda s: _sesi(s, "2027-01-17 00:10:00"),
    lambda s: _harian(s, _epoch(2027, 1, 16, 17, 30)),  # 17 Jan 00.30 WIB
    lambda s: _lomba(s, _epoch(2027, 1, 18)),
], ids=["sesi", "harian", "lomba"])
def test_kegiatan_sesudah_tanggal_daftar_adalah_kembali(lembaga, catat):
    _id_akun, siswa = _keluarga(lembaga)
    catat(siswa)
    assert _corong().per_hari[1][1].kembali == 1


def test_mulai_dan_selesai_dari_cek_anak_dan_dari_penanda_mulai(lembaga):
    id_a, siswa_a = _keluarga(lembaga, 1)
    id_b, _siswa_b = _keluarga(lembaga, 2)
    id_c, siswa_c = _keluarga(lembaga, 3)
    _cek(siswa_a, "akun_" + "b" * 32, selesai_pada="2027-01-16T09:00:00")  # mode anak: id akun anak
    _isi_pantauan("INSERT INTO mulai_cek VALUES (?, ?)", [(id_b, "2027-01-16")])  # cek sudah disapu
    _cek(siswa_c, id_c)
    assert _tahap(_corong().per_hari[1][1]) == (3, 3, 1, 0, 0)


def test_anak_kedua_tidak_menggandakan_keluarga(lembaga, monkeypatch):
    id_akun, siswa = _keluarga(lembaga)
    adik = _anak_tambahan(id_akun)
    for s in (siswa, adik):
        _cek(s, id_akun, selesai_pada="2027-01-16T09:00:00")
        _sesi(s, "2027-01-18 09:00:00")
    _lunas(monkeypatch, siswa, adik)
    assert _tahap(_corong().per_hari[1][1]) == (1, 1, 1, 1, 1)


def test_wali_yang_dicabut_tidak_dihitung(lembaga, monkeypatch):
    id_akun, _siswa = _keluarga(lembaga)
    adik = _anak_tambahan(id_akun)
    with database.buka() as kon:
        ortu.cabut(kon, id_akun, adik, "admin-sintetis", "uji cabut", DAFTAR_MALAM)
    _cek(adik, id_akun, selesai_pada="2027-01-16T09:00:00")
    _sesi(adik, "2027-01-18 09:00:00")
    _lunas(monkeypatch, adik)
    assert _tahap(_corong().per_hari[1][1]) == (1, 0, 0, 0, 0)


def test_bayar_hanya_status_lunas(lembaga, monkeypatch):
    _id_akun, siswa = _keluarga(lembaga)
    _lunas(monkeypatch, siswa, status=bayar.S_MENUNGGU)
    assert _corong().per_hari[1][1].bayar == 0
    _lunas(monkeypatch, siswa)
    assert _corong().per_hari[1][1].bayar == 1


def test_bayar_tidak_terbaca_atau_terpotong_bukan_nol(lembaga, monkeypatch):
    _id_akun, siswa = _keluarga(lembaga)
    _lunas(monkeypatch, siswa, gagal=(bayar.JENIS_KELAS,))
    assert _corong().per_hari[1][1].bayar is None
    monkeypatch.setattr(pantauan_corong, "BATAS_ORDER", 1)
    _lunas(monkeypatch, siswa)
    assert _corong().per_hari[1][1].bayar is None


def test_bayar_tidak_terbaca_berlaku_juga_untuk_kelompok_tanpa_keluarga(lembaga, monkeypatch):
    _isi_pantauan("INSERT INTO kunjungan VALUES (?, ?, ?, ?)", [("2027-01-19", "landing", "yt", 4)])
    _lunas(monkeypatch, gagal=(bayar.JENIS_KELAS,))
    corong = _corong()
    assert [a.bayar for _hari, a in corong.per_hari] == [None, None]
    assert {b.angka.bayar for b in corong.per_sumber + corong.per_tujuan} == {None}


def test_rincian_per_sumber_dan_tujuan(lembaga):
    id_a, _ = _keluarga(lembaga, 1)
    id_b, _ = _keluarga(lembaga, 2)
    _keluarga(lembaga, 3)  # tanpa baris asal: tidak tercatat, bukan "langsung"
    _isi_pantauan("INSERT INTO asal_daftar VALUES (?, ?, ?, '2027-01-15T18:00:00')",
                  [(id_a, "lomba", "ig"), (id_b, None, "langsung")])
    _isi_pantauan("INSERT INTO kunjungan VALUES (?, ?, ?, ?)", [
        ("2027-01-19", "landing", "ig", 7), ("2027-01-20", "daftar", "ig", 2), ("2027-01-19", "landing", "yt", 4),
        ("2026-12-01", "landing", "wa", 9)])
    corong = _corong()
    sumber = {b.kunci: (b.landing, b.daftar_halaman, b.angka.daftar) for b in corong.per_sumber}
    assert sumber == {"langsung": (0, 0, 1), "ig": (7, 2, 1), "yt": (4, 0, 0), None: (None, None, 1)}
    assert {b.kunci: b.angka.daftar for b in corong.per_tujuan} == {"nilai": 0, "lomba": 1, "kebiasaan": 0, None: 2}


def test_tanpa_db_pantauan_corong_tetap_dihitung(lembaga):
    _keluarga(lembaga)
    corong = _corong()
    assert corong.per_hari[1][1].daftar == 1
    assert [b.kunci for b in corong.per_sumber] == [None]


# --- materi ----------------------------------------------------------------------

def test_materi_bulan_ini_dan_bulan_lalu(lembaga):
    _isi_pantauan("INSERT INTO materi_cek VALUES (?, ?, ?, ?, ?, ?)", [
        ("2027-01", 4, "Pecahan", 6, 9, 12), ("2026-12", 0, "Pola", 2, 1, 2), ("2026-11", 4, "Lama", 8, 1, 2)])
    baris = pantauan_corong.baca_materi(SEKARANG)
    assert [(b.bulan, b.kelas, b.materi, b.anak, b.benar, b.total) for b in baris] == [
        ("2027-01", 4, "Pecahan", 6, 9, 12), ("2026-12", 0, "Pola", 2, 1, 2)]


def test_tabel_materi_menandai_data_sedikit_dan_meng_escape(lembaga):
    _isi_pantauan("INSERT INTO materi_cek VALUES (?, ?, ?, ?, ?, ?)", [
        ("2027-01", 4, "<b>Pecahan</b>", 5, 9, 12), ("2027-01", 0, "Pola", 4, 0, 0)])
    isi = pantauan_pages.kartu_materi(pantauan_corong.kartu_materi(SEKARANG))
    assert "<b>Pecahan</b>" not in isi and "&lt;b&gt;Pecahan&lt;/b&gt;" in isi
    assert isi.count("Data masih sedikit") == 1 and ">75%<" in isi and ">—<" in isi
    assert "Tidak diketahui" in isi and "Januari 2027" in isi


# --- render kartu dan galat --------------------------------------------------------

def test_kartu_kosong_menjelaskan_bukan_tabel_kosong(lembaga):
    isi = pantauan_pages.bagian(pantauan_corong.kartu_corong(None, SEKARANG), pantauan_corong.kartu_materi(SEKARANG))
    assert "Belum ada data perjalanan" in isi and "Belum ada hasil Cek" in isi and "<table" not in isi


def test_kartu_berisi_angka_label_dan_catatan(lembaga, monkeypatch):
    _keluarga(lembaga)
    _lunas(monkeypatch, gagal=(bayar.JENIS_KELAS,))
    isi = pantauan_pages.kartu_perjalanan(pantauan_corong.kartu_corong(None, SEKARANG))
    for teks in ("Corong keluarga", "7 hari", "30 hari", "Per sumber tautan", "Per tujuan", "Tidak tercatat",
                 "Belum diisi", "kunjungan halaman, bukan orang", "24 Des 2026"):
        assert teks in isi, teks
    assert ">—<" in isi


def test_db_pantauan_rusak_menjadi_kartu_galat(lembaga, monkeypatch, tmp_path):
    berkas = tmp_path / "rusak.db"
    berkas.write_bytes(b"bukan sqlite sama sekali " * 64)
    monkeypatch.setenv("PANTAUAN_DB", str(berkas))
    corong, materi = pantauan_corong.kartu_corong(None, SEKARANG), pantauan_corong.kartu_materi(SEKARANG)
    assert corong.galat and materi.galat
    isi = pantauan_pages.bagian(corong, materi)
    assert isi.count('role="alert"') == 2 and "<table" not in isi


# --- HTTP ----------------------------------------------------------------------------

def test_laporan_admin_memuat_kartu_pantauan(transfer):
    kode, isi, _ = minta_admin(transfer, "/admin/laporan", login_admin(transfer))
    assert kode == 200
    assert "Belum ada data perjalanan" in isi and "Belum ada hasil Cek" in isi and "Honor guru per bulan" in isi


def test_laporan_admin_tetap_200_saat_pantauan_rusak(transfer, monkeypatch, tmp_path):
    berkas = tmp_path / "rusak.db"
    berkas.write_bytes(b"bukan sqlite sama sekali " * 64)
    monkeypatch.setenv("PANTAUAN_DB", str(berkas))
    kode, isi, _ = minta_admin(transfer, "/admin/laporan", login_admin(transfer))
    assert kode == 200 and "Corong keluarga tidak bisa dimuat" in isi and "Honor guru per bulan" in isi


@pytest.mark.parametrize("akun", [None, ("guru", SANDI_GURU), ("feby", SANDI_MURID), "orang_tua"],
                         ids=["anonim", "guru", "murid", "orang_tua"])
def test_bukan_admin_mendapat_404_tanpa_isi_pantauan(transfer, akun):
    cookie = None
    if akun == "orang_tua":
        cookie, akun = sessions.buat_dari_principal(auth.terbitkan_akun_orang_tua("akun_" + "c" * 32, "s" * 12)), None
    kode, isi, _ = transfer.minta("/admin/laporan", auth=akun, cookie=cookie)
    assert kode == 404 and "Corong keluarga" not in isi and "data perjalanan" not in isi


# --- mutation ------------------------------------------------------------------------

TES = Path(__file__).name
SALIN = tuple(sorted(p.name for p in Path(__file__).parent.glob("*_kit.py"))) + ("conftest.py", TES)


@pytest.mark.parametrize("berkas,ganti,tes", [
    ("pantauan_corong.py", [("(waktu_baku(teks) + pantauan_dasar.SELISIH_WIB)", "waktu_baku(teks)")],
     "test_kegiatan_di_tanggal_daftar or test_kohort"),
    ("pantauan_corong.py", [("WHERE dicabut IS NULL", "WHERE 1")], "test_wali_yang_dicabut"),
    ("pantauan_corong.py", [("if gagal or ", "if ")], "test_bayar_tidak_terbaca"),
    ("admin_laporan_http.py",
     [("    if principal is None:\n        h._tidak_ada(penangan)\n        return True\n", "")],
     "test_bukan_admin"),
], ids=["wib", "wali_aktif", "bayar_gagal", "admin_saja"])
def test_guard_merah_saat_dimatikan(tmp_path, berkas, ganti, tes):
    uji_mutasi(tmp_path, berkas, ganti, TES, tes, SALIN)
