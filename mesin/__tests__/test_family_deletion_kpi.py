"""Penghapusan keluarga tetap menghapus mapping kpi_* selama tabelnya masih ada.

Plan matikan-kpi-dan-ai, Fase 4 butir 1: pelepasan panggilan KPI tidak boleh membuat
penghapusan akun meninggalkan baris kpi_* milik akun target. Data sintetis saja.
"""
from __future__ import annotations

import sqlite3
from contextlib import closing

import admin_backup
import family_deletion as hapus
from test_admin_backup import _portable
from test_family_deletion import LAIN, TARGET, _jalankan, _perintah, penyimpanan  # noqa: F401  (fixture bersama)

EKSPERIMEN = "uji-hapus-kpi"
BERKAS_ADMIN = admin_backup.BERKAS_WAJIB["admin"]


def _tanam_kpi(path_admin, akun_ids):
    with closing(sqlite3.connect(path_admin)) as kon:
        kon.execute(
            "INSERT INTO kpi_eksperimen VALUES(?,?,?,?,?,?,?,?,?)",
            (EKSPERIMEN, "uji-coba-v1", 1, 2_000_000_000, 1, 1, "lengkap", "boot-uji", 1),
        )
        for nomor, akun in enumerate(akun_ids, 1):
            peserta = f"peserta-{nomor}"
            kon.execute(
                "INSERT INTO kpi_peserta VALUES(?,?,?,?,?,?,?,?,?)",
                (peserta, EKSPERIMEN, akun, 1, 1, "uji-coba-v1", "boot-uji", "tidak_diketahui", 0),
            )
            kon.execute("INSERT INTO kpi_aktivitas VALUES(?,?,?,?)", (peserta, "2026-11-18", "latihan_dikirim", 1))
        kon.commit()


def _segarkan_bundle_admin(data):
    paths, bundle, *_ = data
    salinan = bundle / BERKAS_ADMIN
    _portable(paths["admin"], salinan)
    salinan.chmod(0o600)
    (bundle / admin_backup.NAMA_MANIFEST).unlink()
    admin_backup.buat_manifest(bundle, bundle_id="backup-recourse-001", cutoff=20)


def test_hapus_keluarga_ikut_menghapus_kpi_peserta_dan_aktivitas_target_saja(penyimpanan):
    paths, _bundle, hasil, *_ = penyimpanan
    _tanam_kpi(paths["admin"], [TARGET, LAIN])
    _segarkan_bundle_admin(penyimpanan)
    inv = hapus.preview(paths["belajar"], paths["auth"], paths["admin"],
                        paths["ai"], paths["pendamping"], target_id=TARGET)

    _jalankan(penyimpanan, _perintah(inv))

    with closing(sqlite3.connect(hasil / "bundle" / BERKAS_ADMIN)) as kon:
        akun = [r[0] for r in kon.execute("SELECT akun_id FROM kpi_peserta ORDER BY akun_id")]
        aktivitas = [r[0] for r in kon.execute("SELECT peserta FROM kpi_aktivitas ORDER BY peserta")]
    assert akun == [LAIN]
    assert aktivitas == ["peserta-2"]
