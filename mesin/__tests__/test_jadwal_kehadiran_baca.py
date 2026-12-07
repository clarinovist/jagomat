"""Pembaca kehadiran dan tanda laporan terkirim per pertemuan Mini untuk detail kelompok admin (baca-saja).

Data sintetis: DB jurnal dan catatan dibuat di tmp_path; tidak ada DB sungguhan yang disentuh.
"""
import pytest

import guru_catatan_dasar as catatan
import guru_pertemuan_aturan as aturan
import guru_pertemuan_dasar as jurnal
import jadwal_kehadiran_baca as jkb

KELOMPOK = "klp_" + "c" * 32
ID_GURU = "akun_" + "a" * 32
ORDER_A = "kor_" + "1" * 32
ORDER_B = "kor_" + "2" * 32
KINI = "2026-12-07T10:00:00"
SESI = [
    {"ke": 1, "mulai": "2026-11-10T10:00:00", "dibatalkan": 0},
    {"ke": 2, "mulai": "2026-11-12T10:00:00", "dibatalkan": 0},
    {"ke": 3, "mulai": "2026-11-20T10:00:00", "dibatalkan": 1},
    {"ke": 4, "mulai": "2026-12-30T10:00:00", "dibatalkan": 0},
]


@pytest.fixture(autouse=True)
def env_ke_berkas_sintetis(tmp_path, monkeypatch):
    monkeypatch.setenv(jurnal.ENV_DB, str(tmp_path / "env-sintetis.db"))


def _catat_jurnal(path, ke, mulai, hadir):
    jurnal.catat(kunci=aturan.kunci_pertemuan(KELOMPOK, ke), pertemuan_id=ke, mulai=mulai, topik=aturan.TOPIK_LAINNYA,
                 hadir=hadir, oleh=ID_GURU, peran="guru", pada="2026-11-10T11:00:00", path=path)


def test_hitung_hanya_status_hadir_dan_jumlah_catatan_terkini(tmp_path):
    berkas = tmp_path / "pertemuan.db"
    _catat_jurnal(berkas, 1, "2026-11-10T10:00:00", {ORDER_A: "hadir", ORDER_B: "izin"})
    hasil = jkb.kehadiran_pertemuan(KELOMPOK, SESI, [], KINI, path_jurnal=berkas, path_catatan=tmp_path / "c.db")
    assert hasil[1] == {"hadir": 1, "jumlah": 2, "laporan": False}


def test_pertemuan_belum_mulai_dan_dibatalkan_tidak_dibaca(tmp_path):
    hasil = jkb.kehadiran_pertemuan(KELOMPOK, SESI, [], KINI, path_jurnal=tmp_path / "x.db",
                                    path_catatan=tmp_path / "y.db")
    assert set(hasil) == {1, 2}


def test_berkas_jurnal_rusak_tidak_mengarang_angka(tmp_path):
    rusak = tmp_path / "rusak.db"
    rusak.write_bytes(b"bukan database sqlite" * 100)
    hasil = jkb.kehadiran_pertemuan(KELOMPOK, SESI, [], KINI, path_jurnal=rusak, path_catatan=tmp_path / "y.db")
    assert hasil[1]["hadir"] is None and hasil[1]["jumlah"] is None


def test_laporan_terkirim_dibaca_dari_catatan_sesi(tmp_path, monkeypatch):
    def terkini(kunci, mulai, siswa_ids, *, path=None):
        status = "terkirim" if mulai == "2026-11-10T10:00:00" else "draf"
        return {siswa: {"status": status} for siswa in siswa_ids}

    monkeypatch.setattr(catatan, "terkini_per_siswa", terkini)
    hasil = jkb.kehadiran_pertemuan(KELOMPOK, SESI, [12], KINI, path_jurnal=tmp_path / "x.db",
                                    path_catatan=tmp_path / "y.db")
    assert hasil[1]["laporan"] is True and hasil[2]["laporan"] is False
