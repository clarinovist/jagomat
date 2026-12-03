"""Nama tipe soal konsisten dari usulan sampai pilihan latihan ulang."""

from __future__ import annotations

import html
import json
import re

import pytest

import database
import learning_cycle_ui
import reports
import rumus
import teacher_pages
import topics


@pytest.fixture()
def db(tmp_path, monkeypatch):
    lokasi = tmp_path / "label-sintetis.db"
    database.siapkan(lokasi)
    monkeypatch.setattr(database, "BAWAAN", lokasi)
    return lokasi


def test_badge_soal_dan_remedial_geometri_sama_dengan_usulan(db):
    with database.buka(db) as kon:
        siswa_id = database.tambah_siswa(kon, "Anak Sintetis", pemilik="guru")
        template_ids = ("deret_aritmetika", "siklus_huruf", "deret_geometri")
        sesi_id = database.buat_sesi_dari_urutan(
            kon, siswa_id, seed=27, urutan=template_ids, level="P3",
            topik=topics.ambil("pola-bilangan"),
        )
        for butir in database.isi_sesi(kon, sesi_id):
            salah = butir["template_id"] == "deret_geometri"
            jawaban_id = database.simpan_jawaban(
                kon, butir["sesi_soal_id"],
                jawaban="999999" if salah else butir["kunci"], cara="hitung",
            )
            database.simpan_diagnosis(
                kon, jawaban_id, benar=not salah,
                kode_usulan="K" if salah else None, kode_final="K" if salah else None,
                alasan="Catatan sintetis",
            )
        database.tandai_selesai(kon, sesi_id)
        kon.execute("UPDATE sesi SET direview = datetime('now') WHERE id = ?", (sesi_id,))
        halaman = teacher_pages.halaman_sesi_stitch(kon, sesi_id).decode()
        badge = re.findall(r'<span class="koreksi-tipe-st">(.*?)</span>', halaman)
        # Exception-first mengurutkan kelompok pekerjaan, tetapi setiap tipe tetap
        # tampil tepat sekali dengan label resmi yang sama.
        assert sorted(badge) == sorted(teacher_pages._nama_template(tid) for tid in template_ids)
        assert len(badge) == len(set(badge)) == len(template_ids)
        assert "Barisan geometri" in badge
        paket_ulang = topics.paket_untuk_template(["deret_geometri"])
        ulang = database.buat_sesi_dari_urutan(
            kon, siswa_id, seed=28, urutan=("deret_geometri",) * 10,
            topik=paket_ulang, level=next(iter(paket_ulang.komposisi)),
            jenis="remedial", sumber_sesi_id=sesi_id,
        )
        assert [b["template_id"] for b in database.isi_sesi(kon, ulang)] == ["deret_geometri"] * 10


def test_fallback_label_warisan_tetap_terbaca_dan_di_escape():
    template_id = 'pola_<lama>-asing'
    nama = teacher_pages._nama_template(template_id)
    assert nama == reports._nama_tipe_soal(template_id)
    assert nama == learning_cycle_ui._nama_template(template_id)
