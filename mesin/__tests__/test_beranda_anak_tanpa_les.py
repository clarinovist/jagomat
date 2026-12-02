"""Beranda anak tanpa les (Fase E1 mockup Ruang Anak 23 Nov 2026): lencana terkumpul, kartu Peta sudah jadi +
"Kabari Ayah/Bunda", dan promo "Latihan tanpa batas" bila belum berlangganan. Data sintetis, tanpa jaringan."""
from __future__ import annotations

import re

import pytest

import akses_harian
import beranda_anak
import harian_beruntun
import lencana_anak
import paket_belajar_gate
import parent_report_store
from harian_kit import buat_murid, hidup, jam, mati, minta_mentah, server  # noqa: F401

JALUR = "/murid"


@pytest.fixture()
def murid(hidup, monkeypatch):
    monkeypatch.setenv("DAFTAR_AKUN_ANAK", "1")
    return buat_murid(hidup, "murid-e1", "Anak E1")


def _halaman(server_uji, pembeli):
    kode, isi, _ = minta_mentah(server_uji, JALUR, pembeli.akun)
    return kode, isi


def _tanpa_batas(monkeypatch):
    monkeypatch.setattr(akses_harian, "akses", lambda kon, siswa_id, kini: akses_harian.Akses(True, "les", None))


def test_kartu_belajar_bareng_tanpa_paket_dan_tanpa_harga(monkeypatch):
    monkeypatch.setattr(paket_belajar_gate, "aktif", lambda: True)
    html = beranda_anak.kartu_belajar_bareng(ada_paket=False, ada_ortu=True)
    assert "Belajar bareng guru" in html and "Untuk Ayah/Bunda di bawah" in html
    # Maintenance 2 Des 2026: satu pintu ke halaman orang tua; kartu ini tidak punya tombol sendiri.
    assert "<a " not in html and "Buka halaman Ayah/Bunda" not in html
    assert "Rp" not in html and "/bulan" not in html
    assert beranda_anak.kartu_belajar_bareng(ada_paket=True, ada_ortu=True) == ""
    assert beranda_anak.kartu_belajar_bareng(ada_paket=False, ada_ortu=False) == ""


def test_promo_latihan_tanpa_batas_tampil_bila_belum_berlangganan(hidup, murid):
    kode, isi = _halaman(hidup, murid)
    assert kode == 200 and "Latihan" in isi and "tanpa batas" in isi
    assert 'href="/murid/orang-tua"' in isi


def test_beranda_anak_tanpa_nominal_atau_tombol_bayar(hidup, murid):
    """K3: tagihan, harga, dan tombol bayar hanya di halaman orang tua, bukan layar anak."""
    kode, isi = _halaman(hidup, murid)
    assert kode == 200
    tampak = re.sub(r"<(style|script)\b.*?</\1>", " ", isi, flags=re.S)
    for terlarang in ("Rp", "/bulan", "bayar", "Bayar", "/pembayaran", "/murid/paket", "/murid/langganan"):
        assert terlarang not in tampak, terlarang


def test_promo_hilang_bila_sudah_tanpa_batas(hidup, murid, monkeypatch):
    _tanpa_batas(monkeypatch)
    kode, isi = _halaman(hidup, murid)
    assert kode == 200 and "tanpa batas" not in isi


def test_lencana_terkumpul_tampil_dengan_hitungan(hidup, murid):
    with hidup.buka() as kon:
        lencana_anak.catat(kon, murid.siswa_id, ["rajin", "tepat_waktu"], "kor_" + "a" * 32)
        lencana_anak.catat(kon, murid.siswa_id, ["rajin"], "kor_" + "b" * 32)
    kode, isi = _halaman(hidup, murid)
    assert kode == 200 and 'id="judul-lencana-anak"' in isi
    assert "<strong>3 terkumpul</strong>" in isi


def test_tanpa_lencana_tanpa_kartu_lencana(hidup, murid):
    assert 'id="judul-lencana-anak"' not in _halaman(hidup, murid)[1]


def _terbitkan_peta(server_uji, siswa_id: int) -> None:
    with server_uji.buka() as kon:
        lap = parent_report_store.buat_draf(kon, siswa_id, "2026-11-01", "2026-11-15",
                                            {"topik": ["Pecahan"], "langkah": "Latih satu soal sehari."})
        parent_report_store.terbitkan(kon, siswa_id, lap, "Bu Guru", sekarang=1_790_000_000)


def test_peta_sudah_jadi_tampil_dengan_kabari_ayah_bunda(hidup, murid):
    _terbitkan_peta(hidup, murid.siswa_id)
    kode, isi = _halaman(hidup, murid)
    assert kode == 200 and 'id="judul-peta-jadi-anak"' in isi
    assert "Peta kemampuanmu sudah jadi!" in isi and "Kabari Ayah/Bunda" in isi
    assert 'href="/murid/orang-tua"' in isi


def test_peta_belum_terbit_tanpa_kartu(hidup, murid):
    assert 'id="judul-peta-jadi-anak"' not in _halaman(hidup, murid)[1]


def test_kartu_hari_beruntun_tampil_bila_ada_streak(hidup, murid, monkeypatch):
    monkeypatch.setattr(harian_beruntun, "hari", lambda kon, siswa_id, sekarang: 5)
    isi = _halaman(hidup, murid)[1]
    assert 'id="judul-beruntun"' in isi and "5 hari beruntun" in isi


def test_tanpa_streak_tanpa_kartu_beruntun(hidup, murid, monkeypatch):
    monkeypatch.setattr(harian_beruntun, "hari", lambda kon, siswa_id, sekarang: 0)
    assert 'id="judul-beruntun"' not in _halaman(hidup, murid)[1]
