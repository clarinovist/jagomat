"""Kartu "Perjalanan les" dan "Les berikutnya" di beranda anak (Ruang Anak les 1a): markup murni, data sintetis."""
from __future__ import annotations

import guru_tugas_aturan as aturan
import jadwal_anak_kartu as jadwal_kartu
import perjalanan_les_kartu as perjalanan
import les_anak_teks as teks

MULAI = "2026-12-03T09:00:00"  # Kamis 16.00 WIB


def _titik(ke, sudah, hadir=None, topik=None):
    return {"ke": ke, "mulai": MULAI, "sudah_mulai": sudah, "hadir": hadir, "topik": topik}


def test_teks_waktu_wib_dengan_hari():
    assert teks.hari_jam_wib(MULAI) == "Kamis, 3 Des pukul 16.00"
    assert teks.hari_tanggal_wib("2026-12-03T18:00:00") == "Jumat, 4 Des"
    assert teks.sapaan_guru(None) == "Guru" and teks.sapaan_guru("mutia") == "Kak mutia"


def test_perjalanan_titik_ringkasan_dan_ajakan_tidak_hadir():
    data = [_titik(1, True, "hadir"), _titik(2, True, "tidak_hadir", "Nilai tempat <ribuan>"), _titik(3, True, "izin"),
            _titik(4, False)]
    tugas = {1: {"selesai": True}, 2: {"selesai": False}}
    isi = perjalanan.kartu_html(data, tugas)
    assert "Pertemuan 1: hadir" in isi and "Pertemuan 2: tidak hadir" in isi and "Pertemuan 3: izin" in isi
    assert "Pertemuan 4: belum" in isi
    assert "Hadir <b>1 dari 3</b>" in isi and "Tugas selesai <b>1 dari 2</b>" in isi
    assert "Kamu tidak ikut pertemuan 2 (Kamis, 3 Des)" in isi
    assert "Yang dibahas: <b>Nilai tempat &lt;ribuan&gt;</b>. Tanyakan ke gurumu di les berikutnya, ya." in isi
    assert "<ribuan>" not in isi


def test_perjalanan_kosong_tanpa_kartu_dan_gaya_bisa_dilewati():
    assert perjalanan.kartu_html([], {}) == ""
    isi = perjalanan.kartu_html([_titik(1, False)], {}, gaya=False)
    assert "<style>" not in isi and "Tugas selesai 0" not in isi


def test_perjalanan_gerbang_mati_tanpa_baca(monkeypatch):
    monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", False)
    monkeypatch.setattr(perjalanan, "paket_anak", lambda *a: (_ for _ in ()).throw(AssertionError("dibaca")))
    assert perjalanan.kartu_beranda_untuk("akun_" + "a" * 32, 1, [], None) == ""


def test_kartu_les_berikutnya_pertemuan_dari_delapan_tanpa_tautan():
    sesi = {"guru_id": "akun_" + "a" * 32, "ke": 4, "mulai": MULAI, "menit": 90, "berlangsung": False}
    isi = jadwal_kartu.kartu_les_html(sesi, "Mutia & <b>")
    assert "Les berikutnya" in isi and "16.00" in isi
    assert "Pertemuan 4 dari 8 · bersama Kak Mutia &amp; &lt;b&gt;" in isi
    assert "href" not in isi and "akun_" not in isi and "Kelompok" not in isi


def test_kartu_les_mini_menampilkan_kelompok_dan_jumlah_teman():
    sesi = {"guru_id": "akun_" + "a" * 32, "ke": 4, "mulai": MULAI, "menit": 60, "berlangsung": False,
            "kelompok": "Kelompok Bilangan <A>", "anggota": 4}
    isi = jadwal_kartu.kartu_les_html(sesi, "Mutia")
    assert "Kelompok Bilangan &lt;A&gt; · Kak Mutia dan 4 teman" in isi and "<A>" not in isi
    assert "akun_" not in isi
