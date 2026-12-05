"""Mutation guard refund kelas (pengembalian_kelas) pada SALINAN terisolasi, pola test_refund_nominal_mutation.py.

Tiap kasus menonaktifkan satu guard di salinan lalu menjalankan tes penjaganya: hasil harus MERAH karena asersi (bukan
import/fixture rusak). Kontrol: tanpa mutasi, tes yang sama HIJAU di salinan yang sama. Pola mutasi harus unik per berkas.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

AKAR = Path(__file__).resolve().parents[2]
EFEK = "mesin/__tests__/test_pengembalian_kelas_efek.py::"
SKEMA = "mesin/__tests__/test_pengembalian_kelas_schema.py::"
DOMAIN = "mesin/__tests__/test_pengembalian_kelas_domain.py::"
LEPAS = "mesin/__tests__/test_pengembalian_kelas_lepas.py::"
SRC_DOMAIN, SRC_SKEMA = "mesin/pengembalian_kelas.py", "mesin/schema_pengembalian_kelas.py"

KASUS = (
    ("status-abaikan-refund",
     (("mesin/kelas_status.py",
       "    if fakta.direfund_pada is not None and fakta.direfund_pada <= kini:\n",
       "    if False:\n"),),
     (EFEK + "test_status_direfund_berlaku_sejak_waktu_refund",
      EFEK + "test_akses_harian_anak_berhenti_setelah_refund")),
    ("batal-ikut-sesi-lampau",
     ((SRC_DOMAIN, "WHERE order_id=? AND mulai>=? AND dibatalkan=0",
       "WHERE order_id=? AND ?<>'x' AND dibatalkan=0"),),
     (EFEK + "test_pertemuan_mendatang_dibatalkan_dan_sesi_lampau_tetap",)),
    ("trigger-nominal-tidak-dijaga",
     ((SRC_SKEMA, "WHEN {tidak_sebagian}\n", "WHEN 0\n"),),
     (SKEMA + "test_nominal_positif_dan_kurang_dari_tagihan",)),
    ("domain-nominal-tidak-dijaga",
     ((SRC_DOMAIN, "    if jumlah is not None and jumlah >= tagihan:\n", "    if False:\n"),),
     (DOMAIN + "test_nominal_sama_atau_melebihi_tagihan_ditolak_tanpa_tulis",)),
    ("akses-guru-abaikan-refund",
     (("mesin/guru_akses.py",
       "    if pkb.sudah_direfund(kon, order_id, kelas_dasar.ke_baku(kini)):\n        return True\n",
       "    if False:\n        return True\n"),),
     (EFEK + "test_akses_guru_berakhir_pada_waktu_refund",)),
    ("masa-paket-abaikan-refund",
     (("mesin/kelas_masa.py",
       '    klausa, par = pkb.filter_belum_direfund(kon, "a.order_id", kini)\n',
       '    klausa, par = "", ()\n'),),
     (EFEK + "test_masa_paket_anak_tidak_memuat_paket_direfund",)),
    ("jadwal-ubah-sesudah-refund",
     (("mesin/jadwal_store.py",
       '    if sesi["order_id"] and pkb.sudah_direfund(kon, sesi["order_id"], kini):\n',
       "    if False:\n"),),
     (EFEK + "test_pertemuan_tidak_bisa_diubah_atau_dipulihkan_setelah_refund",)),
    ("honor-abaikan-snapshot",
     (("mesin/guru_honor_hitung.py",
       "    ids = ids + _order_direfund_sesi(row, direfund, ids)\n",
       "    ids = ids\n"),),
     (LEPAS + "test_honor_mini_periode_lampau_identik_sebelum_dan_sesudah_refund",
      LEPAS + "test_honor_private_periode_lampau_identik_sesudah_refund")),
    ("lepas-penempatan-dimatikan",
     ((SRC_DOMAIN,
       "    dilepas = lepas_penempatan_order(kon, oid)\n    return _hasil(oid, op, \"dicatat\", kini, dibatalkan, dilepas)\n",
       "    dilepas = 0\n    return _hasil(oid, op, \"dicatat\", kini, dibatalkan, dilepas)\n"),),
     (LEPAS + "test_refund_melepas_kursi_mini_dan_slot_private",)),
    ("snapshot-tidak-disimpan",
     ((SRC_DOMAIN,
       "    kelompok_id, guru_id = _penempatan_order(kon, oid)\n",
       "    kelompok_id, guru_id = None, None\n"),),
     (LEPAS + "test_snapshot_penempatan_tersimpan_di_ledger",
      LEPAS + "test_honor_mini_periode_lampau_identik_sebelum_dan_sesudah_refund")),
)


@pytest.fixture(scope="module")
def salinan(tmp_path_factory):
    akar = tmp_path_factory.mktemp("pengembalian-kelas-mutasi") / "repo"
    shutil.copytree(AKAR / "mesin", akar / "mesin", ignore=shutil.ignore_patterns(
        ".venv", "__pycache__", ".pytest_cache", "cadangan", "*.db"))
    return akar


def _jalankan(akar: Path, sasaran):
    env = dict(os.environ, PYTHONPATH=str(akar / "mesin"),
               PYTHONDONTWRITEBYTECODE="1", OSN_PBKDF2_ITERASI="1000")
    return subprocess.run(
        [sys.executable, "-m", "pytest", *sasaran, "-q", "-W", "error", "-p", "no:cacheprovider"],
        cwd=akar, env=env, text=True, capture_output=True, timeout=240)


def test_kontrol_tanpa_mutasi_hijau_di_salinan(salinan):
    sasaran = sorted({t.split("::")[0] for _, _, ts in KASUS for t in ts})
    hasil = _jalankan(salinan, sasaran)
    assert hasil.returncode == 0, hasil.stdout + hasil.stderr


@pytest.mark.parametrize("nama,suntingan,sasaran", KASUS, ids=[k[0] for k in KASUS])
def test_guard_refund_kelas_menangkap_mutasi(salinan, nama, suntingan, sasaran):
    asli = {}
    try:
        for rel, lama, baru in suntingan:
            berkas = salinan / rel
            sumber = asli.setdefault(rel, berkas.read_text(encoding="utf-8"))
            terkini = berkas.read_text(encoding="utf-8")
            assert terkini.count(lama) == 1, "%s: pola mutasi harus unik di %s" % (nama, rel)
            berkas.write_text(terkini.replace(lama, baru), encoding="utf-8")
            assert sumber != berkas.read_text(encoding="utf-8")
        hasil = _jalankan(salinan, sasaran)
    finally:
        for rel, sumber in asli.items():
            (salinan / rel).write_text(sumber, encoding="utf-8")
    keluaran = hasil.stdout + hasil.stderr
    assert hasil.returncode == 1, keluaran
    assert re.search(r"\b\d+ failed", keluaran), keluaran
    assert not re.search(r"\b\d+ error", keluaran), keluaran
