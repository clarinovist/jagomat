"""Ikut mockup verifikasi Harian & Paket Belajar (G1, 9 Des 2026): teks bantu Setujui, Riwayat keputusan, berkas rusak.

Data SINTETIS. Bagian render murni memakai data kelas sintetis; bagian HTTP memakai server loopback dan pemuat berkas palsu.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import bukti_berkas  # noqa: E402
import harian_langganan_admin_http as harian_http  # noqa: E402
import harian_langganan_admin_pages as harian_ui  # noqa: E402
import kelas_admin_http as kelas_http  # noqa: E402
import kelas_admin_pages as kelas_ui  # noqa: E402
import admin_verifikasi_pages as vp  # noqa: E402
import paket_belajar_katalog as k  # noqa: E402
from admin_pesanan_kit import login_admin, minta_admin  # noqa: E402
from bukti_kit import JPEG  # noqa: E402
from harian_kit import buat, buat_murid, hidup, jam, mati, server, unggah  # noqa: E402,F401
from kelas_http_kit import buat_dan_unggah, buat_murid as buat_murid_kelas, kidup, kmati  # noqa: E402,F401

COPY_BANTU = "Centang kecocokan nominal dan isi sandi admin untuk menyetujui."
COPY_RUSAK = "Berkas bukti tidak bisa dibuka"
HARIAN_DETAIL = "/admin/langganan/verifikasi"
KELAS_DETAIL = "/admin/kelas/verifikasi"
ORDER = "kls_" + "b" * 32
FORMS = {"setujui": ("csrf-s", "tinjauan-s"), "tolak": ("csrf-t", "tinjauan-t")}
KEPUTUSAN_TOLAK = ({"keputusan": "tolak", "alasan": "Bukti tidak terbaca", "dibuat": "2026-11-24T05:00:00"},)


def _item():
    return k.ItemAntrean(ORDER, 7654321, k.KODE_PRIVATE, 591_427, "2026-11-24T03:00:00")


def _tagihan():
    r = k.hitung_rincian(k.KODE_PRIVATE, potongan_deposit=k.RUPIAH_DEPOSIT)
    return k.TagihanKelas(ORDER, k.KODE_PRIVATE, r, 427, r.nominal + 427, k.STATUS_MENUNGGU, "2026-11-25T03:00:00", 1, None)


def _bukti():
    return kelas_ui.BuktiView(id="123", waktu="2026-11-24T03:00:00", ukuran=2049, mime="image/png", keadaan="menunggu")


def _berkas_tak_cocok(_bukti_id):
    raise bukti_berkas.BuktiBerkasError("berkas tidak cocok dengan catatan")


def _order_harian_terakhir(hidup_server):
    with hidup_server.buka() as kon:
        return kon.execute("SELECT id FROM harian_order ORDER BY dibuat DESC,id DESC").fetchone()[0]


def test_form_setujui_harian_memuat_teks_bantu_seperti_mockup():
    isi = harian_ui._form_setujui(FORMS["setujui"])
    assert "data-bantu-setujui" in isi and COPY_BANTU in isi


def test_form_setujui_kelas_memuat_teks_bantu_seperti_mockup():
    isi = kelas_ui._form_setujui(FORMS["setujui"])
    assert "data-bantu-setujui" in isi and COPY_BANTU in isi


def test_detail_kelas_memuat_riwayat_keputusan_seperti_mockup():
    isi = kelas_ui.halaman_detail(_item(), _tagihan(), [_bukti()], FORMS, keputusan=KEPUTUSAN_TOLAK)
    assert "Riwayat keputusan" in isi and "Bukti tidak terbaca" in isi


def test_detail_kelas_berkas_rusak_menyembunyikan_setujui_dan_tampilkan_kartu():
    isi = kelas_ui.halaman_detail(_item(), _tagihan(), [_bukti()], FORMS, berkas_rusak=True)
    assert COPY_RUSAK in isi and "Setujui transfer" not in isi and COPY_BANTU not in isi
    assert 'action="/admin/kelas/tolak"' in isi


def test_harian_detail_menunggu_memuat_teks_bantu_dan_riwayat(hidup):
    admin = login_admin(hidup)
    murid = buat_murid(hidup, "murid-a", "Anak Alfa")
    assert buat(hidup, murid)[0] == 303 and unggah(hidup, murid, JPEG)[0] == 303
    kode, isi, _t = minta_admin(hidup, "%s?order=%s" % (HARIAN_DETAIL, _order_harian_terakhir(hidup)), admin)
    assert kode == 200 and COPY_BANTU in isi and "Riwayat keputusan" in isi


def test_harian_berkas_rusak_menampilkan_kartu_tanpa_setujui(hidup, monkeypatch):
    admin = login_admin(hidup)
    murid = buat_murid(hidup, "murid-a", "Anak Alfa")
    assert buat(hidup, murid)[0] == 303 and unggah(hidup, murid, JPEG)[0] == 303
    monkeypatch.setattr(harian_http, "_muat_bukti", _berkas_tak_cocok)
    kode, isi, _t = minta_admin(hidup, "%s?order=%s" % (HARIAN_DETAIL, _order_harian_terakhir(hidup)), admin)
    assert kode == 200 and COPY_RUSAK in isi and "Setujui transfer" not in isi and COPY_BANTU not in isi


def test_kelas_detail_menunggu_memuat_teks_bantu_dan_riwayat(kidup):
    admin = login_admin(kidup)
    murid = buat_murid_kelas(kidup, "murid-a", "Anak Alfa")
    oid = buat_dan_unggah(kidup, murid, "mini", JPEG)
    kode, isi, _t = minta_admin(kidup, "%s?order=%s" % (KELAS_DETAIL, oid), admin)
    assert kode == 200 and COPY_BANTU in isi and "Riwayat keputusan" in isi


def test_kelas_berkas_rusak_menampilkan_kartu_tanpa_setujui(kidup, monkeypatch):
    admin = login_admin(kidup)
    murid = buat_murid_kelas(kidup, "murid-a", "Anak Alfa")
    oid = buat_dan_unggah(kidup, murid, "mini", JPEG)
    monkeypatch.setattr(kelas_http, "_muat_bukti", _berkas_tak_cocok)
    kode, isi, _t = minta_admin(kidup, "%s?order=%s" % (KELAS_DETAIL, oid), admin)
    assert kode == 200 and COPY_RUSAK in isi and "Setujui transfer" not in isi and COPY_BANTU not in isi

def test_form_setujui_harian_memakai_label_sandi_15_menit_seperti_peta():
    isi = harian_ui._form_setujui(FORMS["setujui"])
    assert vp.SANDI_BUKTI in isi


def test_form_setujui_kelas_memakai_label_sandi_15_menit_seperti_peta():
    isi = kelas_ui._form_setujui(FORMS["setujui"])
    assert vp.SANDI_BUKTI in isi


def test_form_tolak_harian_dan_kelas_memakai_label_sandi_15_menit():
    assert vp.SANDI_BUKTI in harian_ui._form_tolak(FORMS["tolak"])
    assert vp.SANDI_BUKTI in kelas_ui._form_tolak(FORMS["tolak"])
