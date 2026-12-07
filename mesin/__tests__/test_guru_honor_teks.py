"""Riwayat & Honor Panel Guru: "Cara honor dihitung" dari aturan aktif + chip bulan (keputusan Pemilik 7 Des 2026)."""
from __future__ import annotations

import re

import guru_honor_dasar as hd
import guru_honor_teks as ht
import guru_v2_pages as pages
from cek_http_kit import AKUN_A, server  # noqa: F401
from test_guru_honor import berkas_ekstra, honor_hidup, jadwal  # noqa: F401
from harian_kit import jam  # noqa: F401

DATA_KOSONG = {"periode": "2026-12", "rekening_samar": "", "rekening_bank": "", "status": "dihitung",
               "total_rupiah": 0, "jumlah_sesi": 0, "tanggal_bayar": 5, "rincian": []}


def _render(aturan=None, periode="2026-12", kini="2026-12"):
    data = dict(DATA_KOSONG, periode=periode)
    return pages.honor(data, [], menu=[], nama_guru="Ani", aturan_honor=aturan, periode_kini=kini).decode()


def test_cara_honor_dihitung_memakai_aturan_bawaan_mockup():
    isi = _render()
    assert "Private</b> 50% dari yang ditransfer orang tua, dibagi 8 sesi." in isi
    assert "Mini Class</b> 25% dari yang ditransfer per anak, dibagi 8 sesi, untuk tiap anak yang hadir." in isi
    assert "Pembayaran</b> tanggal 5 bulan berikutnya." in isi
    for judul in ("Tidak hadir tanpa kabar", "Izin dengan kabar", "Sesi pengganti", "Laporan sesi harus terkirim"):
        assert "<b>%s</b>" % judul in isi
    assert ht.SUBJUDUL in isi


def test_cara_honor_dihitung_ikut_aturan_yang_diubah_admin():
    # Mutasi: bila teks memakai angka tetap, persen/tanggal dari admin tidak muncul -> merah.
    isi = _render({"persen_private": 60, "persen_mini": 30, "tanggal_bayar": 10})
    assert "Private</b> 60% dari" in isi and "Mini Class</b> 30% dari" in isi
    assert "tanggal 10 bulan berikutnya" in isi
    assert "50% dari" not in isi and "25% dari" not in isi


def test_aturan_rusak_jatuh_ke_bawaan():
    assert ht.aturan_atau_bawaan({"persen_private": "x"}) == {
        "persen_private": hd.PERSEN_PRIVATE_BAWAAN, "persen_mini": hd.PERSEN_MINI_BAWAAN,
        "tanggal_bayar": hd.TANGGAL_BAYAR_BAWAAN}


def test_chip_bulan_ini_dan_bulan_lalu_bernama_bulan_dan_menandai_yang_terbuka():
    kini = _render(periode="2026-12", kini="2026-12")
    assert '<a class="v2-fchip" href="/guru/honor" aria-pressed="true">Desember</a>' in kini
    assert '<a class="v2-fchip" href="/guru/honor?periode=2026-11" aria-pressed="false">November</a>' in kini
    lalu = _render(periode="2026-11", kini="2026-12")
    assert 'aria-pressed="false">Desember</a>' in lalu and 'aria-pressed="true">November</a>' in lalu


def test_bulan_lalu_dari_januari_ke_desember_tahun_sebelumnya():
    assert ht.bulan_sebelumnya("2027-01") == "2026-12"


def test_halaman_guru_honor_memakai_aturan_tersimpan_admin(server, jadwal, jam, honor_hidup):  # noqa: F811
    hd.simpan_aturan(70, 35, 12, "admin_sintetis", "2026-11-29T10:00:00")
    kode, isi, _ = server.minta("/guru/honor", auth=AKUN_A)
    assert kode == 200
    assert "Private</b> 70% dari" in isi and "Mini Class</b> 35% dari" in isi and "tanggal 12 bulan berikutnya" in isi
    assert re.search(r'aria-pressed="true">[A-Z][a-z]+</a>', isi)

# --- Kenop Mini Class izin (keputusan Pemilik 7 Des 2026) ---------------------------------

def _butir_izin(mini_izin_dihitung: bool) -> str:
    return dict(ht.butir_aturan(None, mini_izin_dihitung))["Izin dengan kabar"]


def test_butir_izin_dengan_kabar_bawaan_mini_izin_tidak_dihitung():
    assert _butir_izin(False) == ("sesi Private dijadwal ulang dan dibayar saat sesinya terlaksana; "
                                  "anak Mini Class yang izin tidak dihitung.")


def test_butir_izin_dengan_kabar_mengikuti_kenop_mini_izin_dihitung():
    assert _butir_izin(True) == ("sesi Private dijadwal ulang dan dibayar saat sesinya terlaksana; "
                                 "anak Mini Class yang izin tetap dihitung.")


def test_daftar_aturan_html_membawa_kalimat_sesuai_kenop():
    assert "anak Mini Class yang izin tetap dihitung." in ht.daftar_aturan_html(None, "x-", True)
    assert "anak Mini Class yang izin tidak dihitung." in ht.daftar_aturan_html(None, "x-")
