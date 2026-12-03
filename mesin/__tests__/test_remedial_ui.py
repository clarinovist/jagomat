"""Alur UI remedial terarah dari profil anak dan hasil satu sesi."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import database  # noqa: E402
import teacher_pages  # noqa: E402
import topics  # noqa: E402
from http_test_kit import SANDI_GURU, ServerUji  # noqa: E402


@pytest.fixture()
def db(tmp_path, monkeypatch):
    path = tmp_path / "uji.db"
    database.siapkan(path)
    monkeypatch.setattr(database, "BAWAAN", path)
    return path


@pytest.fixture()
def server(tmp_path, monkeypatch):
    s = ServerUji(tmp_path, monkeypatch)
    yield s
    s.berhenti()


def _catat(kon, siswa_id, template_id, kode="K", *, direview=True):
    paket = topics.paket_untuk_template([template_id])
    level = next(iter(paket.komposisi))
    sesi_id = database.buat_sesi_dari_urutan(
        kon,
        siswa_id,
        seed=20_000 + kon.execute("SELECT COUNT(*) FROM sesi").fetchone()[0],
        urutan=(template_id,),
        topik=paket,
        level=level,
    )
    butir = database.isi_sesi(kon, sesi_id)[0]
    jawaban_id = database.simpan_jawaban(
        kon, butir["sesi_soal_id"], jawaban="999999", cara="hitung"
    )
    database.simpan_diagnosis(
        kon,
        jawaban_id,
        benar=False,
        kode_usulan=kode,
        kode_final=kode,
        alasan="Belum memahami hubungan umur" if kode == "K" else "Perlu lebih teliti",
    )
    database.tandai_selesai(kon, sesi_id)
    if direview:
        kon.execute(
            "UPDATE sesi SET direview = datetime('now', '+7 hours') WHERE id = ?",
            (sesi_id,),
        )
    return sesi_id


def test_hasil_belum_selesai_tidak_menampilkan_form_remedial(db):
    with database.buka(db) as kon:
        siswa_id = database.tambah_siswa(kon, "Anak Belum", pemilik="guru")
        sesi_id = database.buat_sesi(kon, siswa_id, seed=7, jumlah_soal=1)
        halaman = teacher_pages.halaman_sesi_stitch(kon, sesi_id).decode()

    assert "Perbaiki kesalahan dari sesi ini" not in halaman


def test_riwayat_guru_dan_murid_menandai_sesi_remedial(db):
    with database.buka(db) as kon:
        siswa_id = database.tambah_siswa(kon, "Anak Riwayat", pemilik="guru")
        _catat(kon, siswa_id, "soal_umur", "K")
        paket = topics.paket_untuk_template(["soal_umur"])
        remedial_id = database.buat_sesi_dari_urutan(
            kon,
            siswa_id,
            seed=123,
            urutan=("soal_umur",) * 10,
            topik=paket,
            level=next(iter(paket.komposisi)),
            jenis="remedial",
        )
        siswa = kon.execute("SELECT * FROM siswa WHERE id = ?", (siswa_id,)).fetchone()
        guru = teacher_pages.halaman_anak(
            kon, siswa, query="section=riwayat"
        ).decode()
        import student_pages
        murid = student_pages.halaman_daftar_sesi_baru(
            kon, siswa_id, "Anak Riwayat"
        ).decode()

    assert f"Sesi #{remedial_id}" in guru
    assert "Remedial" in guru
    assert "Latihan bebas · Remedial" in guru
    assert "Logika &amp; Penalaran" in guru
    assert "Latihan terarah" in murid
    assert "Remedial" not in murid
    assert "Fokus Soal tentang umur" not in murid


