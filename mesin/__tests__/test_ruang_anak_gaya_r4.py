"""Tes sinkron gaya Ruang Anak Fase R4 (butir 1–5): kartu harian ringkas, urutan tugas, lencana, dan sapaan."""
from __future__ import annotations

from datetime import date

import akses_harian
import database
import guru_catatan_dasar as catatan
import guru_tugas_aturan as aturan
import guru_tugas_dasar as dasar
import guru_tugas_kartu as kartu_guru
import guru_tugas_pertemuan as gtp
import harian_http
import harian_latihan_store as hs
import harian_pages
import harian_waktu
import jadwal_anak_kartu as jk
import lencana_anak
import paket_belajar_gate
import paket_selesai_pages as ps
import perjalanan_les_kartu as pk
import pesanan_alur
import student_pages

HARI_INI = date(2026, 12, 9)
GURU = "akun_" + "a" * 32
AKUN = "akun_" + "b" * 32
KLP = "klp_" + "c" * 32


def test_kartu_ringkas_les_dengan_tanpa_tingkat_dan_sakelar_mati(tmp_path, monkeypatch):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    sekarang = 1796806800  # 2026-12-09 WIB
    monkeypatch.setattr(harian_http, "_sekarang", lambda: sekarang)
    with database.buka(jalur) as kon:
        sid = database.tambah_siswa(kon, "Raka", tingkat="P4", pemilik="guru")

        monkeypatch.setattr(akses_harian, "aktif", lambda: False)
        assert harian_http.kartu_ringkas_les(kon, sid) == ""

        monkeypatch.setattr(akses_harian, "aktif", lambda: True)
        tanpa_tingkat = harian_http.kartu_ringkas_les(kon, sid)
        assert 'class="la-lh"' in tanpa_tingkat
        assert "Latihan Harian" in tanpa_tingkat
        assert "Belum pilih tingkat · 0 hari minggu ini" in tanpa_tingkat
        assert f'href="{harian_pages.ALAMAT_AWAL}"' in tanpa_tingkat
        assert "Latihan →" in tanpa_tingkat

        monkeypatch.setattr(hs, "tingkat_terakhir", lambda _k, _s: "t4")
        pekan = tuple((t, i < 4) for i, t in enumerate(harian_waktu.pekan_wib(sekarang)))
        monkeypatch.setattr(hs, "hari_latihan", lambda _k, _s, _p, _sek: pekan)
        dengan_tingkat = harian_http.kartu_ringkas_les(kon, sid)
        assert "Tingkat 4 · 4 hari minggu ini" in dengan_tingkat
        assert "hari beruntun" not in dengan_tingkat


def test_beranda_les_pakai_kartu_ringkas_dan_tanpa_paket_pakai_kartu_lama(tmp_path, monkeypatch):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    sekarang = 1796806800
    monkeypatch.setattr(harian_http, "_sekarang", lambda: sekarang)
    monkeypatch.setattr(akses_harian, "aktif", lambda: True)
    with database.buka(jalur) as kon:
        sid = database.tambah_siswa(kon, "Raka", tingkat="P4", pemilik="guru")
        kartu_lama = harian_http.kartu_beranda_untuk(kon, sid)
        kartu_ringkas = harian_http.kartu_ringkas_les(kon, sid)

        html_tanpa = student_pages.halaman_daftar_sesi_baru(
            kon, sid, "Raka", kartu_harian=kartu_lama, ada_paket=False
        ).decode()
        assert "Pilih kelasmu" in html_tanpa
        assert 'class="la-lh"' not in html_tanpa

        html_les = student_pages.halaman_daftar_sesi_baru(
            kon, sid, "Raka", kartu_harian=kartu_ringkas, ada_paket=True, info_les="Private · Kak Mutia"
        ).decode()
        assert 'class="la-lh"' in html_les
        assert "Belum pilih tingkat · 0 hari minggu ini" in html_les
        assert "Mulai latihan" not in html_les


def test_urutan_kartu_tugas_terkirim_di_atas_belum(tmp_path, monkeypatch):
    jalur = tmp_path / "belajar.db"
    berkas = tmp_path / "guru-tugas.db"
    monkeypatch.setenv(dasar.ENV_DB, str(berkas))
    monkeypatch.setenv(catatan.ENV_DB, str(tmp_path / "guru-catatan.db"))
    monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", True)
    database.siapkan(jalur)
    with database.buka(jalur) as kon:
        sid = database.tambah_siswa(kon, "Raka", tingkat="P4", pemilik="guru")
        s_belum = database.buat_sesi(kon, sid, seed=11, level="P4", jumlah_soal=4)
        dasar.catat(sesi_id=s_belum, siswa_id=sid, guru_akun=GURU, topik="pola-bilangan",
                    tenggat="2026-12-05", dibuat="2026-12-01T09:00:00", path=berkas)
        gtp.tautkan(sesi_id=s_belum, pertemuan_ref=f"{KLP}:2", mulai="2026-12-01T09:00:00",
                    pertemuan_ke=2, siswa_id=sid, tenggat="2026-12-05T08:00:00", dibuat="2026-12-01T09:00:00")

        s_kirim = database.buat_sesi(kon, sid, seed=12, level="P4", jumlah_soal=4)
        dasar.catat(sesi_id=s_kirim, siswa_id=sid, guru_akun=GURU, topik="kombinatorik",
                    tenggat="2026-12-10", dibuat="2026-12-03T09:00:00", path=berkas)
        gtp.tautkan(sesi_id=s_kirim, pertemuan_ref=f"{KLP}:3", mulai="2026-12-03T09:00:00",
                    pertemuan_ke=3, siswa_id=sid, tenggat="2026-12-10T08:00:00", dibuat="2026-12-03T09:00:00")
        database.tandai_selesai(kon, s_kirim)

        kartu, sembunyi = kartu_guru.tugas_beranda_untuk(kon, sid, HARI_INI)
        pos_kirim = kartu.find(f"/murid/tugas/{s_kirim}/terkirim")
        pos_belum = kartu.find(f"/murid/kerjakan/{s_belum}")
        assert pos_kirim != -1 and pos_belum != -1
        assert pos_kirim < pos_belum
        assert sembunyi == frozenset({s_belum})


def test_lencana_berjalan_tanpa_nama_ganda():
    nilai = {"rajin_mungkin": True, "sisa_rajin": 5, "selesai": False, "jumlah": 8}
    isi = pk.lencana_html({}, nilai, 0)
    assert "<b>Lencana Jagoan Rajin</b>" in isi
    assert "Hadir dan kumpulkan tugas di 8 pertemuan. Tinggal 5 lagi!" in isi
    assert isi.count("Jagoan Rajin") == 1


def test_paket_selesai_satu_grid_lencana_dan_alis_kecil():
    nilai = {
        "hadir": 8, "jumlah": 8, "tugas": 8, "tugas_terkirim": 8, "bintang": 21,
        "lencana": [lencana_anak.RAJIN],
        "lencana_materi": [{"kode": "pecahan", "label": "Pecahan", "benar": 55, "total": 64}],
    }
    isi = ps._lencana(nilai, {lencana_anak.RAJIN: 1}, "Raka")
    assert 'class="la-sub-label">Lencana Raka</h2>' in isi
    assert "Lencana materi" not in isi
    assert isi.count('<ul class="la-lencana-grid">') == 1
    assert "Jagoan Rajin" in isi and "Selalu Tepat Waktu" in isi
    assert "Belum kali ini" in isi
    assert "Jago Pecahan" in isi and "55/64" in isi


def test_sapaan_beranda_les_jam_hanya_saat_jendela_buka(tmp_path, monkeypatch):
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    import domain_clock
    monkeypatch.setattr(domain_clock, "hari_wib", lambda: date(2026, 12, 9))
    with database.buka(jalur) as kon:
        sid = database.tambah_siswa(kon, "Raka", tingkat="P4", pemilik="guru")
        tutup = student_pages.halaman_daftar_sesi_baru(
            kon, sid, "Raka", ada_paket=True, info_les="Private · Kak Mutia", kini_buka=""
        ).decode()
        assert '<p class="la-sapa-meta">Rabu, 9 Des</p>' in tutup
        assert "15.52" not in tutup

        buka = student_pages.halaman_daftar_sesi_baru(
            kon, sid, "Raka", ada_paket=True, info_les="Mini Class · Kak Mutia",
            kini_buka="2026-12-10T08:52:00",
        ).decode()
        assert '<p class="la-sapa-meta">Kamis, 10 Des · 15.52</p>' in buka


def test_kartu_beranda_dan_buka_mengikuti_jendela_masuk_kelas(monkeypatch):
    monkeypatch.setattr(paket_belajar_gate, "aktif", lambda: True)
    monkeypatch.setattr(aturan, "guru_tugas_aktif", lambda: True)
    sesi = {"guru_id": GURU, "ke": 4, "mulai": "2026-12-10T09:00:00", "menit": 60, "berlangsung": False}
    monkeypatch.setattr(jk.baca, "sesi_berikutnya_murid", lambda *_a: sesi)
    monkeypatch.setattr(jk, "_nama_guru", lambda _g: "Mutia")
    monkeypatch.setattr(jk.jadwal_store, "buka", lambda _p: _KonDummy())
    import masuk_kelas
    monkeypatch.setattr(masuk_kelas, "tujuan", lambda *_a: None)

    panggilan = []
    monkeypatch.setattr(pesanan_alur, "waktu_sekarang", lambda: panggilan.append(1) or "2026-12-09T09:00:00")
    html_tutup, buka_tutup = jk.kartu_beranda_dan_buka(AKUN, 1)
    assert not buka_tutup and html_tutup
    assert len(panggilan) == 1

    html_buka, buka_ya = jk.kartu_beranda_dan_buka(AKUN, 1, sekarang="2026-12-10T08:52:00")
    assert buka_ya and html_buka
    assert len(panggilan) == 1  # memakai parameter sekarang, tidak memanggil waktu_sekarang() lagi


class _KonDummy:
    def __enter__(self):
        return self

    def __exit__(self, *_a):
        return False
