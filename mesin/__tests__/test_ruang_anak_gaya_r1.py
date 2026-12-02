"""Tes sinkron gaya Ruang Anak Fase R1 (beranda anak les): K1, K2, kartu les, dan keamanan tautan (data sintetis)."""
from __future__ import annotations

import re
from datetime import date

import database
import guru_catatan_dasar as catatan
import guru_tugas_aturan as aturan
import guru_tugas_dasar as dasar
import guru_tugas_kartu as kartu_guru
import guru_tugas_pertemuan as gtp
import jadwal_anak_kartu as jadwal_kartu
import masuk_kelas
import student_pages
import students

HARI_INI = date(2026, 12, 9)
GURU = "akun_" + "a" * 32
KLP = "klp_" + "b" * 32


def _taut_tugas(kon, berkas, siswa_id: int, ke: int, *, tenggat_tgl: str, tenggat_wkt: str,
                selesai: bool = False, seed: int = 10) -> int:
    sesi = database.buat_sesi(kon, siswa_id, seed=seed, level="P4", jumlah_soal=4)
    dasar.catat(sesi_id=sesi, siswa_id=siswa_id, guru_akun=GURU, topik="pola-bilangan",
                tenggat=tenggat_tgl, dibuat="2026-12-01T09:00:00", path=berkas)
    gtp.tautkan(sesi_id=sesi, pertemuan_ref=f"{KLP}:{ke}", mulai="2026-12-01T09:00:00",
                pertemuan_ke=ke, siswa_id=siswa_id, tenggat=tenggat_wkt, dibuat="2026-12-01T09:00:00")
    if selesai:
        database.tandai_selesai(kon, sesi)
    return sesi


def test_k1_paket_aktif_tanpa_daftar_lama_dan_tanpa_paket_byte_identik(tmp_path):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    with database.buka(jalur) as kon:
        sid = database.tambah_siswa(kon, "Raka", tingkat="P4", pemilik="guru")
        s_utama = database.buat_sesi(kon, sid, seed=1, level="P4", jumlah_soal=4)
        s_lain = database.buat_sesi(kon, sid, seed=2, level="P4", jumlah_soal=4)
        s_tunggu = database.buat_sesi(kon, sid, seed=3, level="P4", jumlah_soal=4)
        database.tandai_selesai(kon, s_tunggu)
        s_riwayat = database.buat_sesi(kon, sid, seed=4, level="P4", jumlah_soal=4)
        database.tandai_selesai(kon, s_riwayat)
        kon.execute("UPDATE sesi SET direview = '2026-12-01T09:00:00' WHERE id = ?", (s_riwayat,))
        assert s_utama and s_lain

        tanpa_param = student_pages.halaman_daftar_sesi_baru(kon, sid, "Raka", orang_tua=True)
        dengan_false = student_pages.halaman_daftar_sesi_baru(kon, sid, "Raka", orang_tua=True, ada_paket=False)
        assert tanpa_param == dengan_false
        html_tanpa = tanpa_param.decode()
        assert "Latihan lainnya" in html_tanpa
        assert "Menunggu diperiksa" in html_tanpa
        assert "Latihan selesai" in html_tanpa
        assert "Untuk Ayah/Bunda" in html_tanpa

        html_paket = student_pages.halaman_daftar_sesi_baru(
            kon, sid, "Raka", orang_tua=True, ada_paket=True, info_les="Private · Kak Mutia"
        ).decode()
        assert "Latihan lainnya" not in html_paket
        assert "Menunggu diperiksa" not in html_paket
        assert "Latihan selesai" not in html_paket
        assert "Laporan untuk Ayah/Bunda" in html_paket
        assert "Private · Kak Mutia" in html_paket
        utama = students.beranda_murid(kon, sid)["utama_id"]
        assert f"/murid/kerjakan/{utama}" in html_tanpa
        assert f"/murid/kerjakan/{utama}" in html_paket  # K1 tidak membuang latihan utama


def test_k2_pemilihan_kartu_tugas_beranda(tmp_path, monkeypatch):
    jalur = tmp_path / "belajar.db"
    berkas = tmp_path / "guru-tugas.db"
    monkeypatch.setenv(dasar.ENV_DB, str(berkas))
    monkeypatch.setenv(catatan.ENV_DB, str(tmp_path / "guru-catatan.db"))
    monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", True)
    database.siapkan(jalur)
    with database.buka(jalur) as kon:
        sid = database.tambah_siswa(kon, "Raka", tingkat="P4", pemilik="guru")
        # Pertemuan 1: terkirim lama (tidak boleh tampil); 2: terlambat; 3: terkirim paling baru (tampil)
        t1 = _taut_tugas(kon, berkas, sid, 1, tenggat_tgl="2026-12-02", tenggat_wkt="2026-12-02T08:00:00",
                         selesai=True, seed=11)
        t2 = _taut_tugas(kon, berkas, sid, 2, tenggat_tgl="2026-12-05", tenggat_wkt="2026-12-05T08:00:00",
                         selesai=False, seed=12)
        t3 = _taut_tugas(kon, berkas, sid, 3, tenggat_tgl="2026-12-10", tenggat_wkt="2026-12-10T08:00:00",
                         selesai=True, seed=13)
        kartu, sembunyi = kartu_guru.tugas_beranda_untuk(kon, sid, HARI_INI)
        assert f"/murid/kerjakan/{t2}" in kartu
        assert "la-tugas telat" in kartu and "Kerjakan sekarang" in kartu
        assert f"/murid/tugas/{t3}/terkirim" in kartu
        assert f"/murid/tugas/{t1}/terkirim" not in kartu
        assert sembunyi == frozenset({t2})


def test_kartu_les_tanpa_href_meeting_dan_tombol_belum_buka_bukan_tautan():
    mulai = "2026-12-10T09:00:00"
    sesi = {"guru_id": GURU, "ke": 4, "mulai": mulai, "menit": 60, "berlangsung": False}
    belum = masuk_kelas.keadaan(mulai, 60, "2026-12-09T09:00:00", 10)
    html_belum = jadwal_kartu.kartu_les_html(sesi, "Mutia", masuk=belum, sekarang="2026-12-09T09:00:00")
    assert "href=" not in html_belum
    assert "<a " not in html_belum
    assert "Bisa ditekan mulai Kamis 15.50" in html_belum

    buka = masuk_kelas.keadaan(mulai, 60, "2026-12-10T08:52:00", 10)
    html_buka = jadwal_kartu.kartu_les_html(
        sesi, "Mutia", masuk=buka, ada_tautan=True, sekarang="2026-12-10T08:52:00"
    )
    hrefs = re.findall(r'href="([^"]+)"', html_buka)
    assert hrefs == ["/murid/kelas/masuk"]
    assert "Mulai 8 menit lagi" in html_buka


def test_kartu_les_judul_relatif_besok_dan_hari_ini():
    mulai = "2026-12-10T09:00:00"  # Kamis 16.00 WIB
    sesi = {"guru_id": GURU, "ke": 4, "mulai": mulai, "menit": 90, "berlangsung": False}
    besok = jadwal_kartu.kartu_les_html(sesi, "Mutia", sekarang="2026-12-09T09:00:00")
    hari_ini = jadwal_kartu.kartu_les_html(sesi, "Mutia", sekarang="2026-12-10T02:00:00")
    nanti = jadwal_kartu.kartu_les_html(sesi, "Mutia", sekarang="2026-12-07T09:00:00")
    assert "Besok · Kamis, 16.00" in besok
    assert "Hari ini" not in hari_ini and ", 16.00" in hari_ini
    assert "Kamis, 10 Des · 16.00" in nanti
