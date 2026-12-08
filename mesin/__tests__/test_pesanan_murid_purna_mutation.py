"""Mutation guard kartu deposit pembeli dan rute pilihan yang sudah dihapus, pada SALINAN repo terisolasi.

Meniru `test_pesanan_murid_mutation.py`: tiap kasus menonaktifkan satu guard di salinan lalu menjalankan tes yang
menjaganya; hasil harus MERAH karena asersi (bukan import/fixture rusak). Kontrol: tanpa mutasi, tes yang sama HIJAU di
salinan yang sama. Pola mutasi harus unik di berkasnya. Salinan tanpa `.venv`, cadangan, `*.db`, `*.json`.

Catatan: `pesanan_status.ambil_order` di `keadaan_order` adalah lapis kedua (order sudah diturunkan dari akun sesi
lewat `order_id_akun`); karena itu kasus kepemilikan juga mengganti SUMBER order ke order mana pun di DB.

Ikut mockup (8 Des 2026): kotak "Potongan dan laporan" tidak lagi tampil di /murid/pesanan dan tautan "Lihat potongan"
dihapus dari kartu Peta orang tua. Akibatnya dua kasus lama kini setara (equivalent) dan dihapus: syarat status
`sudah_dibayar` di `keadaan_kartu` (V6) dan syarat peran murid di `_data_voucher` (V7) tidak lagi punya efek
teramati, karena `_lunas_murid`/`_pembayaran_murid` memeriksa status dan peran sendiri dan halaman status lama tidak
lagi menerima `purna`. Kasus kartu (V2-V4) dijaga tes unit renderer; V8 kini menjaga pilihan layar lunas.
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
P = "mesin/__tests__/test_pesanan_murid_purna.py::"
U = "mesin/__tests__/test_pesanan_voucher_pages.py::"
K = "mesin/__tests__/test_orang_tua_pesanan_kartu.py::"
BACA, HALAMAN, HTTP, MURID = (
    "mesin/pesanan_voucher_baca.py", "mesin/pesanan_voucher_pages.py", "mesin/pesanan_http.py",
    "mesin/pesanan_murid_http.py")
ORTU = "mesin/orang_tua_pages.py"
KARTU_AKHIR = "        + _blok_laporan(k)\n    )"
PILIH_BARU = '"/murid/pesanan/pilih"'
JANJI_ORTU = ("    if purna is not None and not terbit:  # mockup 8 Des: setelah terbit lencana sudah cukup, tanpa tautan Pembayaran\n"
              "        isi += f'<p>{_e(pesanan_voucher_pages.teks_janji(purna))}</p>'")

KASUS = (
    ("V1a-rute-pilih-dihidupkan-lagi-untuk-murid",
     ((MURID, "_RUTE.bukti, _RUTE.ulang_transfer})", "_RUTE.bukti, _RUTE.ulang_transfer, %s})" % PILIH_BARU),),
     (P + "test_murid_post_rute_pilih_404_identik_dengan_rute_tak_dikenal_tanpa_efek",)),
    ("V2-kartu-memuat-tombol",
     ((HALAMAN, KARTU_AKHIR, "        + _blok_laporan(k)\n        + '<button type=\"submit\">Pilih</button>'\n    )"),),
     (U + "test_kartu_tanpa_tombol_form_atau_pilihan_apa_pun",)),
    ("V3-kartu-menampilkan-kode-voucher",
     ((HALAMAN, KARTU_AKHIR, "        + _blok_laporan(k)\n        + '<code>%s</code>' % k.kode\n    )"),),
     (U + "test_kode_voucher_internal_tidak_ditampilkan_ke_pembeli",)),
    ("V4-kartu-merender-kontak",
     ((HALAMAN, KARTU_AKHIR, "        + _blok_laporan(k)\n        + '<a href=\"https://wa.me/6281234567890\">Hubungi</a>'\n    )"),),
     (U + "test_kartu_tanpa_kontak_dan_id_internal",)),
    ("V5-kartu-tanpa-syarat-purna-terpasang",
     ((BACA, "            if not purna.terpasang(kon):\n                return None\n", ""),),
     (P + "test_kartu_tidak_tampil_bila_skema_purna_belum_dipasang",
      P + "test_halaman_orang_tua_tanpa_baris_janji_bila_purna_belum_dipasang")),
    ("V8-kepemilikan-layar-lunas-order-bukan-dari-akun-sesi",
     ((BACA, "    order_id = alur.order_id_akun(admin_store.BAWAAN, principal)\n    if order_id is None:\n        return None\n",
       "    with pesanan_transfer.buka(admin_store.BAWAAN) as kon0:\n"
       "        baris0 = kon0.execute('SELECT order_id FROM pesanan_order ORDER BY rowid LIMIT 1').fetchone()\n"
       "    order_id = None if baris0 is None else baris0[0]\n    if order_id is None:\n        return None\n"),
      (BACA, "            order = pesanan_status.ambil_order(kon, order_id, akun_id)\n",
       "            order = {\"order_id\": order_id}\n")),
     (P + "test_layar_lunas_murid_b_memakai_order_miliknya_bukan_order_milik_lain",)),
    ("V9-baris-janji-orang-tua-tidak-tampil-saat-belum-terbit",
     ((ORTU, JANJI_ORTU, JANJI_ORTU.replace("if purna is not None and not terbit:", "if purna is None and not terbit:")),),
     (K + "test_sudah_dibayar_belum_terbit_dengan_purna_satu_baris_janji_tanpa_tautan_potongan_atau_form",
      P + "test_halaman_orang_tua_memuat_satu_baris_janji_tanpa_tombol_dan_beranda_tetap_satu_tautan")),
    ("V9b-baris-janji-orang-tua-diulang-setelah-terbit",
     ((ORTU, JANJI_ORTU, JANJI_ORTU.replace("if purna is not None and not terbit:", "if purna is not None:")),),
     (K + "test_lunas_laporan_terbit_ikut_mockup_lencana_fokus_dan_buka_laporan_saja",)),
    ("V10-tautan-potongan-ke-pembayaran-muncul-lagi-setelah-lunas",
     ((ORTU, JANJI_ORTU, JANJI_ORTU + "\n    isi += _tautan_bayar('Lihat potongan & rincian pesanan', baca_saja=baca_saja, nomor_wa=nomor_wa)"),),
     (K + "test_sudah_dibayar_belum_terbit_dengan_purna_satu_baris_janji_tanpa_tautan_potongan_atau_form",
      K + "test_lunas_laporan_terbit_ikut_mockup_lencana_fokus_dan_buka_laporan_saja")),
    ("V11-kotak-potongan-ditempel-lagi-di-layar-lunas-murid",
     ((HTTP, "    return pembayaran_pages.isi(data)\n", "    return pembayaran_pages.isi(data) + halaman.kartu_voucher(voucher)\n"),),
     (P + "test_halaman_pesanan_lunas_ikut_mockup_tanpa_kotak_potongan_sebelum_dan_sesudah_terbit",)),
)


@pytest.fixture(scope="module")
def salinan(tmp_path_factory):
    akar = tmp_path_factory.mktemp("pesanan-murid-purna-mutasi") / "repo"
    shutil.copytree(AKAR / "mesin", akar / "mesin", ignore=shutil.ignore_patterns(
        ".venv", "__pycache__", ".pytest_cache", "cadangan", "*.db", "*.json"))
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
def test_guard_pilih_dan_kartu_menangkap_mutasi(salinan, nama, suntingan, sasaran):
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
