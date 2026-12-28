"""Pantauan Tahap A: total Cek per materi disalin ke `pantauan.db` sebelum bahan disapu; semua data sintetis.

Waktu: `cek_gratis.selesai_pada` sudah WIB (salinan `sesi.selesai`), sedangkan `cek_gratis.dibuat` UTC.
`PANTAUAN_DB` menunjuk folder sementara lewat fixture autouse di conftest.
"""
from __future__ import annotations

import os
import sqlite3
import stat
import sys
from contextlib import closing
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import auth  # noqa: E402
import akun_ortu_store as ortu  # noqa: E402
import cek_gratis  # noqa: E402
import cek_retensi  # noqa: E402
import database  # noqa: E402
import pantauan_bentuk  # noqa: E402
import pantauan_dasar  # noqa: E402
import pantauan_harian  # noqa: E402
import reports  # noqa: E402
from cek_gratis_kit import (  # noqa: E402
    ID_A, ID_B, ID_C, SEKARANG, jawab, mulai_cek, tambah_anak, tandai_selesai,
)

HIDUP = frozenset({ID_A, ID_B, ID_C})
BENAR = {"Bilangan dasar": 3, "Pecahan": 1}
MATERI_KELAS_4 = {"Bilangan dasar", "Pecahan", "Pengukuran", "Data & diagram", "Geometri"}
TIGA_PULUH_SATU_HARI = "2026-10-17 09:00:00"


@pytest.fixture()
def db(tmp_path):
    jalur = tmp_path / "latihan.db"
    database.siapkan(jalur)
    return jalur


@pytest.fixture()
def kon(db):
    with database.buka(db) as koneksi:
        yield koneksi


def _cek(kon, id_akun=ID_A, pemilik="guru-a", *, selesai="2026-11-18 09:00:00", benar=None, nama="Anak Sintetis"):
    """Satu cek kelas 4 yang selesai dan sudah dinilai; (siswa_id, sesi_id)."""
    anak = tambah_anak(kon, nama, pemilik, 4)
    sesi_id = mulai_cek(kon, id_akun, anak, pemilik)
    jawab(kon, sesi_id, benar_per_materi=BENAR if benar is None else benar)
    tandai_selesai(kon, sesi_id, selesai)
    assert cek_gratis.selesaikan_jika_siap(kon, id_akun, SEKARANG) is True
    return anak, sesi_id


def _jalankan(kon, hidup=HIDUP, sekarang=SEKARANG):
    kon.commit()
    return pantauan_harian.jalankan(kon, hidup, sekarang)


ID_ORTU = "akun_" + "9" * 32


def _wali(kon, anak, id_ortu=ID_ORTU):
    if ortu.nomor_dari(kon, id_ortu) is None:
        ortu.daftarkan_login(kon, id_ortu, "6281200000011", 1_796_000_000)
    ortu.sambungkan(kon, id_ortu, anak, "admin-sintetis", "uji", 1_796_000_000)


def _isi(sql, argumen=()):
    with closing(sqlite3.connect(os.environ["PANTAUAN_DB"])) as pk:
        return [tuple(r) for r in pk.execute(sql, argumen).fetchall()]


def _materi():
    return _isi("SELECT bulan, kelas, materi, anak, benar, total FROM materi_cek ORDER BY bulan, kelas, materi")


def _penanda():
    return _isi("SELECT cek_id, selesai_pada FROM materi_tercatat ORDER BY cek_id")


# --- agregat per materi -----------------------------------------------------

def test_tercatat_tepat_sekali_walau_dijalankan_berulang(kon):
    _cek(kon)

    pertama = _jalankan(kon)
    awal = (_materi(), _penanda())
    kedua = _jalankan(kon)
    _jalankan(kon)

    assert pertama["cek_dicatat"] == 1 and kedua["cek_dicatat"] == 0
    assert (_materi(), _penanda()) == awal
    assert len(_penanda()) == 1 and {b[3] for b in _materi()} == {1}


def test_benar_dan_total_cocok_dengan_jawaban_sintetis(kon):
    _cek(kon, ID_A, "guru-a", benar={"Bilangan dasar": 3, "Pecahan": 1})
    _cek(kon, ID_B, "guru-b", benar={"Bilangan dasar": 2, "Geometri": 4})

    assert _jalankan(kon)["cek_dicatat"] == 2

    assert {b[:2] for b in _materi()} == {("2026-11", 4)}
    assert {b[2]: b[3:] for b in _materi()} == {
        "Bilangan dasar": (2, 5, 8), "Pecahan": (2, 1, 8), "Geometri": (2, 4, 8),
        "Pengukuran": (2, 0, 8), "Data & diagram": (2, 0, 8),
    }


def test_kelas_tak_diketahui_dicatat_sebagai_0(kon):
    anak, _sesi = _cek(kon)
    kon.execute("UPDATE profil_belajar SET kelas_sekolah = NULL WHERE siswa_id = ?", (anak,))

    assert _jalankan(kon)["cek_dicatat"] == 1

    assert {b[1] for b in _materi()} == {0}


def test_tetap_ada_setelah_sapuan_menghapus_bahan(db, tmp_path, capsys):
    sandi = tmp_path / "sandi.json"
    auth.tambah_akun("guru-uji", "sandi-sintetis-uji", "guru", sandi)
    id_akun = next(a["id_akun"] for a in auth.muat_akun(sandi) if a["pengguna"] == "guru-uji")
    with database.buka(db) as kon:
        _anak, sesi_id = _cek(kon, id_akun, "guru-uji", selesai=TIGA_PULUH_SATU_HARI)
    argumen = ["--database", str(db), "--sandi", str(sandi)]

    assert cek_retensi.main(argumen, sekarang=SEKARANG) == 0
    awal = _materi()
    assert cek_retensi.main(argumen, sekarang=SEKARANG) == 0

    with database.buka(db) as kon:
        assert kon.execute("SELECT COUNT(*) FROM sesi WHERE id = ?", (sesi_id,)).fetchone()[0] == 0
    assert {b[2] for b in awal} == MATERI_KELAS_4 and {b[0] for b in awal} == {"2026-10"}
    assert _materi() == awal
    keluaran = capsys.readouterr()
    assert "1 bahan dihapus" in keluaran.out and keluaran.err == ""


def test_belum_dinilai_dilewati_tanpa_penanda_lalu_tercatat(kon):
    _anak, sesi_id = _cek(kon)
    kon.execute(
        "DELETE FROM diagnosis WHERE jawaban_id = (SELECT j.id FROM jawaban j "
        "JOIN sesi_soal ss ON ss.id = j.sesi_soal_id WHERE ss.sesi_id = ? LIMIT 1)", (sesi_id,))

    assert _jalankan(kon)["cek_dicatat"] == 0
    assert _penanda() == [] and _materi() == []

    reports.diagnosa_murid(kon, sesi_id)
    assert _jalankan(kon)["cek_dicatat"] == 1
    assert len(_penanda()) == 1 and len(_materi()) == 5


def test_cek_belum_selesai_tidak_dicatat(kon):
    anak = tambah_anak(kon, "Anak Sintetis", "guru-a", 4)
    mulai_cek(kon, ID_A, anak, "guru-a")

    assert _jalankan(kon)["cek_dicatat"] == 0
    assert _penanda() == [] and _materi() == []


def test_akun_mati_tidak_dicatat(kon):
    _cek(kon, ID_B, "guru-b")

    assert _jalankan(kon, hidup=frozenset({ID_A}))["cek_dicatat"] == 0
    assert _materi() == [] and _isi("SELECT * FROM mulai_cek") == []


def test_anak_hilang_tidak_dicatat(kon, db):
    anak, _sesi = _cek(kon)
    kon.commit()
    with closing(sqlite3.connect(str(db))) as lain, lain:  # tanpa FK: baris cek tidak ikut cascade
        lain.execute("DELETE FROM siswa WHERE id = ?", (anak,))

    assert _jalankan(kon)["cek_dicatat"] == 0
    assert _materi() == []


def test_penanda_dibatalkan_bila_kenaikan_agregat_gagal(kon, monkeypatch):
    _cek(kon)

    def gagal(*_args):
        raise RuntimeError("putus di tengah")

    monkeypatch.setattr(pantauan_harian, "_tambah_materi", gagal)

    with pytest.raises(RuntimeError):
        _jalankan(kon)

    assert _penanda() == [] and _materi() == []


def test_transaksi_belajar_tidak_disentuh(kon):
    _cek(kon)
    kon.commit()
    awal = kon.total_changes

    pantauan_harian.jalankan(kon, HIDUP, SEKARANG)

    assert kon.total_changes == awal and kon.in_transaction is False


@pytest.mark.parametrize("hidup", [frozenset(), None, [ID_A], {"bukan-id"}])
def test_daftar_akun_tidak_sah_ditolak_tanpa_menulis(kon, hidup):
    with pytest.raises(ValueError):
        pantauan_harian.jalankan(kon, hidup, SEKARANG)

    assert not os.path.exists(os.environ["PANTAUAN_DB"])


# --- waktu WIB --------------------------------------------------------------

@pytest.mark.parametrize("selesai_wib,bulan", [
    ("2027-01-01 01:00:00", "2027-01"),  # 31 Des 18.00 UTC
    ("2026-12-31 18:00:00", "2026-12"),  # sudah WIB: tidak boleh digeser lagi
])
def test_bulan_selesai_mengikuti_wib(kon, selesai_wib, bulan):
    _cek(kon, selesai=selesai_wib)

    _jalankan(kon)

    assert {b[0] for b in _materi()} == {bulan}


@pytest.mark.parametrize("dibuat_utc,tanggal", [
    ("2026-12-31T16:59:59", "2026-12-31"),
    ("2026-12-31T17:00:00", "2027-01-01"),
])
def test_tanggal_mulai_dikonversi_dari_utc_ke_wib(kon, dibuat_utc, tanggal):
    anak = tambah_anak(kon, "Anak Sintetis", "guru-a", 4)
    mulai_cek(kon, ID_A, anak, "guru-a")
    kon.execute("UPDATE cek_gratis SET dibuat = ?", (dibuat_utc,))
    _wali(kon, anak)

    _jalankan(kon, hidup=HIDUP | {ID_ORTU})

    assert _isi("SELECT id_akun, tanggal FROM mulai_cek") == [(ID_ORTU, tanggal)]


def test_mulai_cek_hanya_untuk_akun_orang_tua_yang_tersambung(kon):
    """Cek dari mode anak memakai id akun anak; id itu sendiri tidak pernah disimpan."""
    tanpa_wali = tambah_anak(kon, "Anak Sintetis", "guru-a", 4)
    mulai_cek(kon, ID_A, tanpa_wali, "guru-a")

    _jalankan(kon, hidup=HIDUP | {ID_ORTU})

    assert _isi("SELECT * FROM mulai_cek") == []


def test_satu_cek_rusak_tidak_menahan_cek_lain(kon, monkeypatch):
    _anak, sesi_rusak = _cek(kon)
    _cek(kon, ID_B, "guru-b", nama="Anak Sintetis Dua")
    asli = pantauan_harian.per_materi

    def _per_materi(koneksi, sesi_id):
        if sesi_id == sesi_rusak:
            raise ValueError("rusak")
        return asli(koneksi, sesi_id)
    monkeypatch.setattr(pantauan_harian, "per_materi", _per_materi)

    hasil = _jalankan(kon)

    assert (hasil["cek_dicatat"], hasil["cek_gagal"]) == (1, 1)
    assert len(_penanda()) == 1


# --- mulai cek dan rekonsiliasi ---------------------------------------------

def test_mulai_cek_bertahan_setelah_baris_cek_disapu(db, tmp_path):
    sandi = tmp_path / "sandi.json"
    auth.tambah_akun("guru-uji", "sandi-sintetis-uji", "guru", sandi)
    id_akun = next(a["id_akun"] for a in auth.muat_akun(sandi) if a["pengguna"] == "guru-uji")
    auth.terbitkan_akun_orang_tua(ID_ORTU, "sandi-sintetis-ortu", sandi)
    with database.buka(db) as kon:
        anak = tambah_anak(kon, "Anak Sintetis", "guru-uji", 4)
        mulai_cek(kon, id_akun, anak, "guru-uji")
        _wali(kon, anak)
        kon.execute("UPDATE cek_gratis SET dibuat = '2026-11-01T00:00:00'")
    argumen = ["--database", str(db), "--sandi", str(sandi)]

    assert cek_retensi.main(argumen, sekarang=SEKARANG) == 0

    with database.buka(db) as kon:
        assert kon.execute("SELECT COUNT(*) FROM cek_gratis").fetchone()[0] == 0
        lain = tambah_anak(kon, "Anak Sintetis Dua", "guru-uji", 4)
        mulai_cek(kon, id_akun, lain, "guru-uji")
        _wali(kon, lain)
    assert cek_retensi.main(argumen, sekarang=SEKARANG) == 0
    assert _isi("SELECT id_akun, tanggal FROM mulai_cek") == [(ID_ORTU, "2026-11-01")]


def test_rekonsiliasi_membuang_akun_mati_dengan_tenggang_satu_hari(kon):
    mati_lama, mati_baru, mati_tepat, hidup = ("akun_" + h * 32 for h in "def0")
    with pantauan_dasar.buka_tulis() as pk:
        for id_akun, dibuat in ((mati_lama, "2026-11-17T09:59:59"), (mati_baru, "2026-11-17T12:00:00"),
                                (mati_tepat, "2026-11-17T10:00:00"), (hidup, "2026-10-01T00:00:00")):
            pk.execute("INSERT INTO asal_daftar VALUES (?, NULL, 'langsung', ?)", (id_akun, dibuat))
        for id_akun in (mati_lama, hidup):
            pk.execute("INSERT INTO mulai_cek VALUES (?, '2026-11-01')", (id_akun,))

    hasil = _jalankan(kon, hidup=frozenset({hidup}))

    assert {r[0] for r in _isi("SELECT id_akun FROM asal_daftar")} == {mati_baru, mati_tepat, hidup}
    assert _isi("SELECT id_akun FROM mulai_cek") == [(hidup,)]
    assert (hasil["asal_dihapus"], hasil["mulai_dihapus"]) == (1, 1)


def test_penanda_dibuang_setelah_baris_cek_dihapus_tetapi_agregat_tetap(kon):
    anak, _sesi = _cek(kon)
    _jalankan(kon)
    sebelum = _materi()
    kon.execute("DELETE FROM cek_gratis WHERE siswa_id = ?", (anak,))

    _jalankan(kon)

    assert _penanda() == [] and _materi() == sebelum != []


def test_akun_mati_tetap_dibuang_walau_pencatatan_gagal(kon, monkeypatch):
    with pantauan_dasar.buka_tulis() as pk:
        pk.execute("INSERT INTO asal_daftar VALUES (?, NULL, 'ig', '2026-10-01T00:00:00')", (ID_ORTU,))

    def _gagal(*_a):
        raise RuntimeError("rusak")
    monkeypatch.setattr(pantauan_harian, "_catat_materi", _gagal)
    with pytest.raises(RuntimeError):
        _jalankan(kon)

    assert _isi("SELECT * FROM asal_daftar") == []


# --- pantauan gagal tidak menahan sapuan ------------------------------------

def _siapkan_cli(db, tmp_path):
    sandi = tmp_path / "sandi.json"
    auth.tambah_akun("guru-uji", "sandi-sintetis-uji", "guru", sandi)
    id_akun = next(a["id_akun"] for a in auth.muat_akun(sandi) if a["pengguna"] == "guru-uji")
    with database.buka(db) as kon:
        _anak, sesi_id = _cek(kon, id_akun, "guru-uji", selesai=TIGA_PULUH_SATU_HARI)
    return ["--database", str(db), "--sandi", str(sandi)], sesi_id


def _sesi_tersisa(db, sesi_id):
    with database.buka(db) as kon:
        return kon.execute("SELECT COUNT(*) FROM sesi WHERE id = ?", (sesi_id,)).fetchone()[0]


def test_berkas_pantauan_berupa_direktori_tidak_menahan_sapuan(db, tmp_path, monkeypatch, capsys):
    argumen, sesi_id = _siapkan_cli(db, tmp_path)
    monkeypatch.setenv("PANTAUAN_DB", str(tmp_path))

    assert cek_retensi.main(argumen, sekarang=SEKARANG) == 0

    keluaran = capsys.readouterr()
    assert _sesi_tersisa(db, sesi_id) == 0
    assert "1 bahan dihapus" in keluaran.out
    assert "GalatPantauan" in keluaran.err and str(tmp_path) not in keluaran.err


def test_galat_apa_pun_dari_pantauan_tidak_menahan_sapuan(db, tmp_path, monkeypatch, capsys):
    argumen, sesi_id = _siapkan_cli(db, tmp_path)

    def gagal(*_args, **_kwargs):
        raise RuntimeError("isi rahasia")

    monkeypatch.setattr(pantauan_harian, "jalankan", gagal)

    assert cek_retensi.main(argumen, sekarang=SEKARANG) == 0

    keluaran = capsys.readouterr()
    assert _sesi_tersisa(db, sesi_id) == 0
    assert "RuntimeError" in keluaran.err and "isi rahasia" not in keluaran.err


# --- berkas, skema, privasi -------------------------------------------------

def test_tidak_ada_nama_atau_siswa_id_di_pantauan(kon):
    _cek(kon, nama="Nama Rahasia Sintetis")
    _jalankan(kon)

    kolom = {r[0] for t in pantauan_bentuk.TABEL_SKEMA
             for r in _isi("SELECT name FROM pragma_table_info(?)", (t,))}

    assert not kolom & {"siswa_id", "sesi_id", "nama", "jawaban"}
    assert b"Nama Rahasia Sintetis" not in Path(os.environ["PANTAUAN_DB"]).read_bytes()


def test_berkas_baru_privat_berskema_lima_tabel():
    with pantauan_dasar.buka_tulis():
        pass

    tabel = {r[0] for r in _isi("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert tabel == set(pantauan_bentuk.TABEL_SKEMA)
    assert _isi("PRAGMA user_version") == [(pantauan_bentuk.VERSI_SKEMA,)]
    assert stat.S_IMODE(os.stat(os.environ["PANTAUAN_DB"]).st_mode) == 0o600


def test_buka_baca_tidak_membuat_berkas():
    with pantauan_dasar.buka_baca() as pk:
        assert pk is None

    assert not os.path.exists(os.environ["PANTAUAN_DB"])


def test_buka_baca_hanya_baca():
    with pantauan_dasar.buka_tulis():
        pass

    with pantauan_dasar.buka_baca() as pk:
        with pytest.raises(sqlite3.OperationalError):
            pk.execute("DELETE FROM mulai_cek")


def test_versi_asing_ditolak():
    with closing(sqlite3.connect(os.environ["PANTAUAN_DB"])) as pk:
        pk.execute("PRAGMA user_version = 9")

    with pytest.raises(pantauan_dasar.GalatPantauan):
        with pantauan_dasar.buka_tulis():
            pass
    with pytest.raises(pantauan_dasar.GalatPantauan):
        with pantauan_dasar.buka_baca():
            pass


def test_berkas_kosong_dibuang_bila_tulis_pertama_gagal(monkeypatch):
    monkeypatch.setattr(pantauan_dasar, "DDL_SKEMA", ("INI BUKAN SQL",))

    with pytest.raises(pantauan_dasar.GalatPantauan):
        with pantauan_dasar.buka_tulis():
            pass

    assert not os.path.exists(os.environ["PANTAUAN_DB"])


@pytest.mark.parametrize("sql", [
    "INSERT INTO asal_daftar VALUES ('%s', 'lain-lain', 'ig', '2026-11-18T10:00:00')" % ID_A,
    "INSERT INTO asal_daftar VALUES ('%s', NULL, 'fb', '2026-11-18T10:00:00')" % ID_A,
    "INSERT INTO asal_daftar VALUES ('akun_zz', NULL, 'ig', '2026-11-18T10:00:00')",
    "INSERT INTO mulai_cek VALUES ('%s', '18-11-2026')" % ID_A,
    "INSERT INTO kunjungan VALUES ('2026-11-18', 'harga', 'ig', 1)",
    "INSERT INTO materi_cek VALUES ('2026-11', 7, 'Pecahan', 1, 1, 4)",
    "INSERT INTO materi_cek VALUES ('2026-11', 4, 'Pecahan', 0, 1, 4)",
    "INSERT INTO materi_cek VALUES ('2026-11', 4, 'Pecahan', 1, 5, 4)",
    "INSERT INTO materi_cek VALUES ('2026-11-01', 4, 'Pecahan', 1, 1, 4)",
])
def test_nilai_di_luar_allowlist_ditolak_skema(sql):
    with pantauan_dasar.buka_tulis() as pk:
        with pytest.raises(sqlite3.IntegrityError):
            pk.execute(sql)
