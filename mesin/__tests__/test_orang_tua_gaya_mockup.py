"""Struktur markup halaman orang tua yang mengikuti mockup 30 Nov 2026: titik sesi, urutan belajar, keadaan kartu tagihan,
chip tugas, dan kartu Latihan Harian (hari bercentang, cincin persen). Murni render, data sintetis, tanpa DB dan tanpa JS."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import harian_latihan_store as hs  # noqa: E402
import harian_pages  # noqa: E402
import kelas_masa as km  # noqa: E402
import kelas_pages as kp  # noqa: E402
import orang_tua_kartu_les as kartu_les  # noqa: E402
import orang_tua_data as od  # noqa: E402
import orang_tua_pages as op  # noqa: E402

WA = "https://wa.me/628000000000"


def _tagihan(status: str, **tambahan) -> km.KartuTagihan:
    return km.KartuTagihan("private", "Private", 2, status, "2026-12-02T10:00:00", 640_000, 640_123,
                           diunggah="2026-11-30T09:00:00", mulai="2026-12-05T00:00:00", **tambahan)


def test_titik_sesi_satu_segmen_per_sesi_dan_yang_selesai_terisi():
    html = kartu_les._titik_sesi(3, 8)
    assert html.count("<span") == 8 and html.count('class="ortu-isi-st"') == 3
    assert 'aria-hidden="true"' in html


def test_titik_sesi_tanpa_sesi_selesai_semua_kosong():
    html = kartu_les._titik_sesi(0, 4)
    assert html.count("<span") == 4 and "ortu-isi-st" not in html


@pytest.mark.parametrize("status,keadaan", [("belum_bayar", "belum"), ("menunggu", "periksa"),
                                             ("ditolak", "tolak"), ("aktif", "lunas")])
def test_kartu_tagihan_membawa_keadaan_untuk_warna(status, keadaan):
    html = kp.kartu_tagihan([_tagihan(status)], "Raka", WA)
    assert f'data-keadaan="{keadaan}"' in html and 'id="ortu-tagihan-banner"' in html


def test_tombol_koral_hanya_untuk_bayar_dan_unggah_ulang():
    assert "ortu-tombol-koral-st" in kp.kartu_tagihan([_tagihan("belum_bayar")], "Raka", WA)
    assert "ortu-tombol-koral-st" in kp.kartu_tagihan([_tagihan("ditolak")], "Raka", WA)
    assert "ortu-tombol-koral-st" not in kp.kartu_tagihan([_tagihan("menunggu")], "Raka", WA)
    assert "ortu-tombol-koral-st" not in kp.kartu_tagihan([_tagihan("aktif")], "Raka", WA)


def test_urutan_belajar_dari_laporan_peta_dengan_fokus_pertama():
    peta = {"isi": {"perlu_dilatih": ["Bilangan dasar", "Pecahan", "Pengukuran"]}}
    html = op._blok_urutan(peta, "Raka")
    assert 'id="ortu-urutan"' in html and "Urutan belajar Raka" in html
    assert html.count("<li>") == 3 and html.count("Fokus pertama") == 1 and html.count("Berikutnya") == 2
    assert "href=" not in html and "Buka laporan" not in html  # temuan uji 9 Des: tautan cukup di kartu Peta
    assert "sedang dilatih" not in html.lower()


def test_urutan_belajar_kosong_tanpa_laporan_peta_atau_tanpa_materi():
    assert op._blok_urutan(None, "Raka") == ""
    assert op._blok_urutan({"isi": {"perlu_dilatih": []}}, "Raka") == ""


def test_urutan_belajar_meng_escape_nama_materi_dan_anak():
    html = op._blok_urutan({"isi": {"perlu_dilatih": ["<b>x</b>"]}}, "<i>Y</i>")
    assert "<b>x</b>" not in html and "<i>Y</i>" not in html and "&lt;b&gt;x&lt;/b&gt;" in html


def test_urutan_belajar_dibatasi_jumlahnya():
    peta = {"isi": {"perlu_dilatih": [f"Materi {i}" for i in range(20)]}}
    assert op._blok_urutan(peta, "Raka").count("<li>") == op.BATAS_URUTAN


def test_chip_tugas_menghitung_selesai_dari_total():
    tugas = [{"topik": "A", "selesai": True, "benar": 3, "total": 5, "status_tenggat": "berjalan", "tenggat": None},
             {"topik": "B", "selesai": False, "benar": 0, "total": 5, "status_tenggat": "berjalan", "tenggat": None}]
    assert "1 dari 2 selesai" in op._blok_tugas(tugas)


def test_latihan_harian_dua_angka_besar_dan_cincin_dari_ringkasan():
    hari = tuple(("2027-01-%02d" % (9 + i), i in (1, 5)) for i in range(7))
    html = harian_pages.blok_orang_tua(hs.RingkasanHarian("t5", hari, 12, 9))
    assert html.count('<p class="ortu-angka-st">') == 2 and "<b>2</b><span>hari latihan</span>" in html
    assert 'aria-label="75% tepat"' in html and "ortu-ubin-st" not in html


PAKET_AKTIF = {"nama": "Private", "rincian": "2 dari 8 sesi selesai"}


def _data_belum_lunas(peta=None):
    return od.DataOrangTua("Raka", {"status": "belum_mulai"}, None, None, peta=peta)


def test_kartu_kelas_aktif_tidak_ganda_saat_kartu_les_sudah_memuat_paket():
    assert op._kartu_kelas_ortu(_data_belum_lunas(), True, PAKET_AKTIF, kartu_les_tampil=True) == ""


def test_kartu_kelas_aktif_tetap_tampil_tanpa_kartu_les():
    html = op._kartu_kelas_ortu(_data_belum_lunas(), True, PAKET_AKTIF, kartu_les_tampil=False)
    assert "Kelas sedang diikuti" in html and "Paket Private" in html


def test_kartu_kelas_dengan_tombol_pilih_tetap_tampil_walau_kartu_les_ada():
    paket = {**PAKET_AKTIF, "pilih": {"kode": "private", "href": "/murid/paket/pilih"}}
    assert "Kelas sedang diikuti" in op._kartu_kelas_ortu(_data_belum_lunas(), True, paket, kartu_les_tampil=True)


def test_halaman_isi_kartu_lomba_tampil_sebelum_urutan_belajar():
    peta = {"isi": {"perlu_dilatih": ["Pecahan"]}}
    html = op.halaman_isi(_data_belum_lunas(peta), False,
                          kartu_lomba_html='<section id="uji-kartu-lomba"></section>').decode()
    assert 'id="ortu-urutan"' in html and "uji-kartu-lomba" in html
    assert html.index("uji-kartu-lomba") < html.index('id="ortu-urutan"')


def test_kartu_peta_lunas_tanpa_kelas_aktif_ganda_saat_kartu_les_ada():
    html = op._blok_pesanan(op.pesanan_pages.STATUS_SUDAH_DIBAYAR, True, tautan_paket=True, nama_anak="Raka",
                            paket_aktif=PAKET_AKTIF, kartu_les_tampil=True)
    assert 'id="ortu-pesanan"' in html and "Kelas sedang diikuti" not in html


def test_kartu_peta_lunas_tetap_memuat_kelas_aktif_tanpa_kartu_les_atau_dengan_tombol_pilih():
    tanpa_les = op._blok_pesanan(op.pesanan_pages.STATUS_SUDAH_DIBAYAR, True, tautan_paket=True, nama_anak="Raka",
                                 paket_aktif=PAKET_AKTIF, kartu_les_tampil=False)
    paket = {**PAKET_AKTIF, "pilih": {"kode": "private", "href": "/murid/paket/pilih"}}
    dengan_pilih = op._blok_pesanan(op.pesanan_pages.STATUS_SUDAH_DIBAYAR, True, tautan_paket=True, nama_anak="Raka",
                                    paket_aktif=paket, kartu_les_tampil=True)
    assert "Kelas sedang diikuti" in tanpa_les and "Kelas sedang diikuti" in dengan_pilih
