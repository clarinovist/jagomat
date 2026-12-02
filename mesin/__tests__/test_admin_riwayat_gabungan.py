"""Riwayat admin gabungan: urutan lintas sumber, saringan, batas, galat, dan keamanan.

Semua data sintetis; jurnal/jadwal/sakelar diarahkan ke berkas tmp_path. Tidak ada
kontak orang tua, nominal bukti per anak, sandi, atau token yang dipakai pembaca.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import re
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import admin_riwayat_gabungan as G  # noqa: E402
import admin_riwayat_pages as H  # noqa: E402
import feature_switch  # noqa: E402
import guru_jadwal_tetap_dasar  # noqa: E402
import guru_status_jurnal  # noqa: E402
from admin_transfer_kit import TAK_ADA, login_admin, minta_admin  # noqa: E402
from cek_http_kit import AKUN_A, minta_mentah  # noqa: E402
from pesanan_transfer_http_kit import (  # noqa: E402,F401
    keluarga, jam, server, tertutup, transfer,
)


@pytest.fixture(autouse=True)
def _berkas_sumber_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv(guru_status_jurnal.ENV_BERKAS_DB, str(tmp_path / "guru.db"))
    monkeypatch.setenv(guru_jadwal_tetap_dasar.ENV_DB, str(tmp_path / "jadwal.db"))
    monkeypatch.setenv(feature_switch.ENV_BERKAS_DB, str(tmp_path / "sakelar.db"))


def _waktu(bulan, hari, jam, menit):
    """Waktu UTC sintetis; jam WIB = jam UTC + 7."""
    return int(datetime(2026, bulan, hari, jam, menit, tzinfo=timezone.utc).timestamp())


def _sintetis(monkeypatch):
    """Enam sumber palsu dengan waktu sengaja tidak urut menurut urutan pembacaan."""
    Contoh = G.EntriGabungan
    data = {
        "baca_akun": (Contoh(_waktu(11, 30, 1, 12), "Akun", "Reset sandi pada akun", "admin-contoh"),),
        "baca_sakelar": (Contoh(_waktu(12, 1, 14, 50), "Sakelar", '"Panel Guru baru" dinyalakan', "admin-contoh"),),
        "baca_harga": (Contoh(_waktu(12, 1, 3, 5), "Harga", "Harga Mini Class Rp250.000 → Rp300.000", "admin-contoh"),),
        "baca_bukti": (Contoh(_waktu(12, 2, 1, 12), "Pembayaran", "Bukti transfer disetujui", "admin-contoh"),
                       Contoh(_waktu(11, 29, 3, 5), "Pembayaran", "Bukti Latihan Harian ditolak", "admin-contoh")),
        "baca_guru": (Contoh(_waktu(11, 29, 10, 5), "Guru", "Guru dinonaktifkan", "admin-contoh"),),
        "baca_jadwal": (Contoh(_waktu(11, 29, 9, 40), "Jadwal", "Jadwal guru disetujui", "admin-contoh"),),
    }
    for nama, isi in data.items():
        monkeypatch.setattr(G, nama, lambda *args, isi=isi: isi)
    return data


def test_gabungan_terurut_waktu_dari_enam_sumber_sintetis(monkeypatch):
    _sintetis(monkeypatch)
    hasil = G.kumpulkan()
    assert len(hasil.item) == 7
    assert not hasil.dilewati
    assert [x.waktu for x in hasil.item] == sorted((x.waktu for x in hasil.item), reverse=True)
    assert {x.jenis for x in hasil.item} == set(G.JENIS)
    assert [x.tindakan for x in hasil.item][0] == "Bukti transfer disetujui"
    assert all(isinstance(x, G.EntriGabungan) for x in hasil.item)


def test_saring_jenis_tanggal_pengelola_dan_halaman(monkeypatch):
    _sintetis(monkeypatch)
    hasil = G.kumpulkan()
    pembayaran = G.saring(hasil, jenis="Pembayaran")
    assert pembayaran.total == 2 and {x.jenis for x in pembayaran.item} == {"Pembayaran"}
    assert G.saring(hasil, jenis="Tidak dikenal").total == 7
    # 1 Des 2026 WIB sampai 2 Des 2026 WIB: tiga kejadian, termasuk yang pukul 08.12 WIB.
    rentang = G.saring(hasil, mulai="2026-12-01", selesai="2026-12-02")
    assert rentang.total == 3 and all(x.waktu >= _waktu(12, 1, 0, 0) - 7 * 3600 for x in rentang.item)
    assert G.saring(hasil, mulai="2026-12-02", selesai="2026-12-01").total == 7
    assert G.saring(hasil, oleh="admin-CONTOH").total == 7
    assert G.saring(hasil, oleh="orang lain").total == 0
    satu = G.saring(hasil, per_halaman=2, halaman=2)
    assert len(satu.item) == 2 and satu.halaman == 2 and satu.jumlah_halaman == 4
    assert G.saring(hasil, halaman=99).halaman == 1


def test_batas_per_sumber_diterapkan(monkeypatch):
    contoh = G.EntriGabungan(_waktu(12, 2, 1, 12), "Akun", "Reset sandi pada akun", "admin-contoh")
    monkeypatch.setattr(G, "baca_akun", lambda path, batas: tuple(contoh for _ in range(batas + 25)))
    for nama in ("baca_sakelar", "baca_bukti", "baca_guru", "baca_jadwal"):
        monkeypatch.setattr(G, nama, lambda batas: ())
    monkeypatch.setattr(G, "baca_harga", lambda path, batas: ())
    hasil = G.kumpulkan(batas_per_sumber=20)
    assert len(hasil.item) == 20
    with pytest.raises(ValueError):
        G.kumpulkan(batas_per_sumber=0)


def test_galat_satu_sumber_dilewati_dan_halaman_tetap_terrender(monkeypatch):
    _sintetis(monkeypatch)

    def _rusak(*args):
        raise OSError("jurnal sakelar tidak terbaca")

    monkeypatch.setattr(G, "baca_sakelar", _rusak)
    hasil = G.kumpulkan()
    assert "Sakelar" in hasil.dilewati
    assert len(hasil.item) == 6
    halaman = H.render_riwayat_gabungan(G.saring(hasil), filter_data={})
    assert "Sumber tidak terbaca: Sakelar" in halaman
    assert "admin-tabel-kartu" in halaman and "Bukti transfer disetujui" in halaman
    assert "Perubahan lembaga dan aturan honor belum tercatat di riwayat." in halaman


def test_tampilan_gabungan_tidak_memakai_data_sensitif(monkeypatch):
    _sintetis(monkeypatch)
    halaman = H.render_riwayat_gabungan(G.saring(G.kumpulkan()), filter_data={})
    for rahasia in ("081234567890", "sandi-rahasia", "token-rahasia", "Anak Contoh", "Rp49.321"):
        assert rahasia not in halaman
    assert halaman.count('aria-label="Jenis riwayat"') == 1
    for jenis in G.JENIS:
        assert 'jenis=%s' % jenis in halaman.replace("&amp;", "&")
    sql = " ".join(re.findall(r'"(?:SELECT|INSERT|UPDATE|DELETE)[^"]+"',
                             (Path(G.__file__).parent / "admin_riwayat_gabungan.py").read_text()))
    for kolom in ("telepon", "sandi", "token", "nominal", "alasan"):
        assert kolom not in sql.lower()


def test_http_riwayat_gabungan_dan_tab_lama_tetap_200_dan_non_admin_404(transfer, monkeypatch):
    monkeypatch.setattr(G, "baca_akun", lambda path, batas: (
        G.EntriGabungan(_waktu(12, 2, 1, 12), "Akun", "Reset sandi pada akun", "admin-contoh"),))
    cookie = login_admin(transfer)
    kode, isi, _ = minta_admin(transfer, "/admin?section=riwayat", cookie)
    assert kode == 200
    for kolom in ("Waktu", "Jenis", "Tindakan", "Oleh"):
        assert 'data-l="%s"' % kolom in isi
    assert "Perubahan lembaga dan aturan honor belum tercatat di riwayat." in isi
    assert 'aria-label="Jenis riwayat"' in isi
    assert 'href="/admin?section=riwayat&amp;sumber=panel">Tindakan akun dan siswa</a>' in isi
    for sumber in ("panel", "batch", "ai", "guru"):
        kode_lama, _, _ = minta_admin(transfer, "/admin?section=riwayat&sumber=" + sumber, cookie)
        assert kode_lama == 200, sumber
    kode_saring, isi_saring, _ = minta_admin(transfer, "/admin?section=riwayat&jenis=Harga", cookie)
    assert kode_saring == 200 and 'aria-current="true"' in isi_saring
    acuan = minta_mentah(transfer, TAK_ADA, AKUN_A)[0:2]
    dapat = minta_mentah(transfer, "/admin?section=riwayat", AKUN_A)[0:2]
    assert dapat == acuan == (404, acuan[1])
