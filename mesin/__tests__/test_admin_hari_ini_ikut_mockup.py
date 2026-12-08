"""Hari ini ikut mockup (8 Des 2026): "lewat 24 jam" hanya untuk bukti, kalimat kartu kosong, dan tombol kecil. Data SINTETIS."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_antrean_pages as AP  # noqa: E402
import admin_hari_ini as H  # noqa: E402

BUKTI = "/admin/pesanan/verifikasi?order=ord_1"
PENEMPATAN = "/admin/kelas/penempatan-murid"
TOMBOL_KECIL = 'class="admin-tombol admin-tombol-sekunder admin-tombol-kecil"'


def _item(judul, jalur, tingkat="tinjau", umur=None):
    return AP.ItemAntrean(tingkat, judul, "Keterangan sintetis.", jalur, "Buka", umur_hari=umur)


def _isi(*butir):
    return H.render(H.RingkasHariIni(), antrean=SimpleNamespace(semua=butir))


def test_lewat_24_jam_hanya_tampil_untuk_butir_bukti_transfer():
    isi = _isi(_item("Bukti", BUKTI, "mendesak", 2), _item("Tempat", PENEMPATAN, "penting", 1))
    assert "lewat 24 jam · 2 hari" in isi
    assert "lewat 24 jam · 1 hari" not in isi and ">1 hari<" in isi


def test_pemasukan_kosong_dan_paket_tanpa_aktif_memakai_copy_mockup():
    assert H.keterangan_pemasukan(0) == "belum ada pembayaran lunas"
    assert H.keterangan_pemasukan(3) == "3 pembayaran lunas"
    assert H.rincian_paket(0, 0, 0) == "—"
    assert H.rincian_paket(15, 8, 23) == "15 Private · 8 Mini Class"


def test_lihat_anak_dan_sakelar_fitur_memakai_tombol_kecil():
    ringkas = H.RingkasHariIni(paket_habis=H.Kartu(2, tautan=H.JALUR_ANAK, label_tautan="Lihat anak"))
    isi = H.render(ringkas)
    assert "<a %s href=\"%s\">Lihat anak</a>" % (TOMBOL_KECIL, H.JALUR_ANAK) in isi
    assert "<a %s href=\"/admin/sakelar\">Sakelar fitur</a>" % TOMBOL_KECIL in isi
