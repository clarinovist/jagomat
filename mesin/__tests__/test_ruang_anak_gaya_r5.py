"""Tes sinkron gaya Ruang Anak Fase R5: baris 'Dari les <Hari>, <tgl> <Bln>. Disiapkan khusus untuk <nama anak>.'"""
from __future__ import annotations

from datetime import date

import database
import guru_catatan_dasar as catatan
import guru_tugas_aturan as aturan
import guru_tugas_dasar as dasar
import guru_tugas_kartu as kartu_guru
import guru_tugas_pertemuan as gtp
import reports
import tugas_anak_baca as tab

GURU = "akun_" + "a" * 32
KLP = "klp_" + "d" * 32
HARI_INI = date(2026, 12, 9)


def _siapkan_env(tmp_path, monkeypatch):
    jalur = tmp_path / "belajar.db"
    berkas_tugas = tmp_path / "guru-tugas.db"
    berkas_catatan = tmp_path / "guru-catatan.db"
    monkeypatch.setenv(dasar.ENV_DB, str(berkas_tugas))
    monkeypatch.setenv(catatan.ENV_DB, str(berkas_catatan))
    monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", True)
    database.siapkan(jalur)
    return jalur, berkas_tugas


def test_tugas_anak_baca_mulai_pertemuan_dan_tanpa_tautan(tmp_path, monkeypatch):
    jalur, berkas_tugas = _siapkan_env(tmp_path, monkeypatch)
    with database.buka(jalur) as kon:
        sid = database.tambah_siswa(kon, "Raka", tingkat="P4", pemilik="guru")
        s_taut = database.buat_sesi(kon, sid, seed=11, level="P4", jumlah_soal=4)
        dasar.catat(sesi_id=s_taut, siswa_id=sid, guru_akun=GURU, topik="pola-bilangan",
                    tenggat="2026-12-10", dibuat="2026-12-08T09:00:00", path=berkas_tugas)
        gtp.tautkan(sesi_id=s_taut, pertemuan_ref=f"{KLP}:3", mulai="2026-12-08T09:00:00",
                    pertemuan_ke=3, siswa_id=sid, tenggat="2026-12-10T08:00:00", dibuat="2026-12-08T09:00:00")

        s_lepas = database.buat_sesi(kon, sid, seed=12, level="P4", jumlah_soal=4)
        dasar.catat(sesi_id=s_lepas, siswa_id=sid, guru_akun=GURU, topik="kombinatorik",
                    tenggat="2026-12-11", dibuat="2026-12-08T09:00:00", path=berkas_tugas)

        daftar = {t["sesi_id"]: t for t in tab.tugas_anak(kon, sid)}
    assert daftar[s_taut]["mulai_pertemuan"] == "2026-12-08T09:00:00"
    assert daftar[s_lepas]["mulai_pertemuan"] is None


def test_baris_dari_les_tampil_wib_di_semua_keadaan_dan_urut_terkirim(tmp_path, monkeypatch):
    jalur, berkas_tugas = _siapkan_env(tmp_path, monkeypatch)
    with database.buka(jalur) as kon:
        sid = database.tambah_siswa(kon, "Raka", tingkat="P4", pemilik="guru")

        # 1. Terlambat (pertemuan 1: Senin, 23 Nov, UTC 09.00 -> hari yang sama WIB)
        s_telat = database.buat_sesi(kon, sid, seed=21, level="P4", jumlah_soal=4)
        dasar.catat(sesi_id=s_telat, siswa_id=sid, guru_akun=GURU, topik="pola-bilangan",
                    tenggat="2026-12-01", dibuat="2026-11-23T09:00:00", path=berkas_tugas)
        gtp.tautkan(sesi_id=s_telat, pertemuan_ref=f"{KLP}:1", mulai="2026-11-23T09:00:00",
                    pertemuan_ke=1, siswa_id=sid, tenggat="2026-12-01T08:00:00", dibuat="2026-11-23T09:00:00")

        # 2. Tenggat aktif (pertemuan 2: Selasa, 8 Des, UTC 09.00 -> Selasa, 8 Des WIB)
        s_tenggat = database.buat_sesi(kon, sid, seed=22, level="P4", jumlah_soal=4)
        dasar.catat(sesi_id=s_tenggat, siswa_id=sid, guru_akun=GURU, topik="pola-bilangan",
                    tenggat="2026-12-10", dibuat="2026-12-08T09:00:00", path=berkas_tugas)
        gtp.tautkan(sesi_id=s_tenggat, pertemuan_ref=f"{KLP}:2", mulai="2026-12-08T09:00:00",
                    pertemuan_ke=2, siswa_id=sid, tenggat="2026-12-10T08:00:00", dibuat="2026-12-08T09:00:00")

        # 3. Terkirim dari pertemuan terbaru (pertemuan 3: Selasa, 8 Des, UTC 18.00 -> Rabu, 9 Des WIB)
        s_kirim = database.buat_sesi(kon, sid, seed=23, level="P4", jumlah_soal=4)
        dasar.catat(sesi_id=s_kirim, siswa_id=sid, guru_akun=GURU, topik="kombinatorik",
                    tenggat="2026-12-12", dibuat="2026-12-08T18:00:00", path=berkas_tugas)
        gtp.tautkan(sesi_id=s_kirim, pertemuan_ref=f"{KLP}:3", mulai="2026-12-08T18:00:00",
                    pertemuan_ke=3, siswa_id=sid, tenggat="2026-12-12T08:00:00", dibuat="2026-12-08T18:00:00")
        reports.diagnosa_murid(kon, s_kirim)
        database.tandai_selesai(kon, s_kirim)

        html = kartu_guru.kartu_beranda_untuk(kon, sid, HARI_INI)

    assert "Dari les Senin, 23 Nov. Disiapkan khusus untuk Raka." in html
    assert "Dari les Selasa, 8 Des. Disiapkan khusus untuk Raka." in html
    assert "Dari les Rabu, 9 Des. Disiapkan khusus untuk Raka." in html
    # Pada kartu terkirim, baris "Dari les ..." tampil sebelum catatan nomor yang dibahas
    pos_dari_les = html.index("Dari les Rabu, 9 Des. Disiapkan khusus untuk Raka.")
    pos_dibahas = html.index("akan dibahas")
    assert pos_dari_les < pos_dibahas


def test_baris_dari_les_tidak_tampil_tanpa_tautan(tmp_path, monkeypatch):
    jalur, berkas_tugas = _siapkan_env(tmp_path, monkeypatch)
    with database.buka(jalur) as kon:
        sid = database.tambah_siswa(kon, "Raka", tingkat="P4", pemilik="guru")
        sesi = database.buat_sesi(kon, sid, seed=31, level="P4", jumlah_soal=4)
        dasar.catat(sesi_id=sesi, siswa_id=sid, guru_akun=GURU, topik="pola-bilangan",
                    tenggat="2026-12-10", dibuat="2026-12-08T09:00:00", path=berkas_tugas)
        html = kartu_guru.kartu_beranda_untuk(kon, sid, HARI_INI)
    assert "Dari les" not in html


def test_baris_dari_les_nama_anak_diescape(tmp_path, monkeypatch):
    jalur, berkas_tugas = _siapkan_env(tmp_path, monkeypatch)
    with database.buka(jalur) as kon:
        sid = database.tambah_siswa(kon, 'Raka <script>alert(1)</script>', tingkat="P4", pemilik="guru")
        sesi = database.buat_sesi(kon, sid, seed=41, level="P4", jumlah_soal=4)
        dasar.catat(sesi_id=sesi, siswa_id=sid, guru_akun=GURU, topik="pola-bilangan",
                    tenggat="2026-12-10", dibuat="2026-12-08T09:00:00", path=berkas_tugas)
        gtp.tautkan(sesi_id=sesi, pertemuan_ref=f"{KLP}:3", mulai="2026-12-08T09:00:00",
                    pertemuan_ke=3, siswa_id=sid, tenggat="2026-12-10T08:00:00", dibuat="2026-12-08T09:00:00")
        html = kartu_guru.kartu_beranda_untuk(kon, sid, HARI_INI)
    assert "<script>alert(1)</script>" not in html
    assert "Dari les Selasa, 8 Des. Disiapkan khusus untuk Raka &lt;script&gt;alert(1)&lt;/script&gt;." in html
