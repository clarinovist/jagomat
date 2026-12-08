"""Layar Kelompok Mini detail (mockup L.miniD): subjudul kepala, tab Anggota berbaris, dan status tugas/hadir.

Pembacaan jurnal dan tugas dipalsukan lewat monkeypatch (baca saja); tidak ada DB nyata.
"""
import contextlib

import pytest

import guru_pertemuan_dasar as jurnal
import guru_tugas_pertemuan as gtp
import guru_tugas_baca as tugas_baca
import database
import jadwal_admin_baca as baca
import jadwal_admin_pages as ui

GURU = {"akun_" + "9" * 32: "guru-satu"}
TOKEN = {"csrf": "c", "tinjauan": "t"}
KELOMPOK_ID = "klp_" + "a" * 32
TOKENS = {"ubah": TOKEN, "sesi_ubah": TOKEN, "sesi_batal": TOKEN, "pindah": {}, "hapus_tunggu": {},
          "tempatkan_tunggu": {}}
KINI = "2026-12-08T10:00:00"


def _kelompok(terisi=1, kuota=5):
    return {"id": KELOMPOK_ID, "nama": "Mini A", "lokasi": "https://meet.example/abc", "guru_id": "akun_" + "9" * 32,
            "kuota": kuota, "paket": "mini", "mulai_awal": "2026-12-01T09:00:00", "mulai_kedua": "2026-12-03T09:00:00"}


def _sesi(ke, mulai, dibatalkan=0):
    return {"ke": ke, "mulai": mulai, "menit": 60, "dibatalkan": dibatalkan, "bentrok": False, KUNCI_LUAR: False}


KUNCI_LUAR = ui.KUNCI_LUAR_JAM


def _detail(anggota=(), sesi=(), terisi=1):
    return {"kelompok": _kelompok(terisi=terisi), "terisi": terisi, "sesi": list(sesi), "anggota": list(anggota)}


def _anggota(order="ord_" + "a" * 32, siswa=7, nama_anak=None):
    return {"order_id": order, "siswa_id": siswa, "berakhir": "2026-12-31T00:00:00"}


def test_subjudul_kelompok_memuat_guru_jadwal_dan_terisi_kuota():
    """Mockup L.miniD: "guru · jadwal · terisi/kuota anak" (kelas belum tersimpan di kelompok)."""
    teks = ui.subjudul_kelompok(_kelompok(terisi=2, kuota=5), GURU, 2, "Sen & Kam 16.00")
    assert teks == "guru-satu · Sen &amp; Kam 16.00 · 2/5 anak"


def test_subjudul_kelompok_escape_nama_guru():
    teks = ui.subjudul_kelompok(_kelompok(), {"akun_" + "9" * 32: "<i>x</i>"}, 1, "Sen 16.00")
    assert "<i>" not in teks and "&lt;i&gt;x&lt;/i&gt;" in teks


def test_tab_anggota_menampilkan_hadir_tugas_dan_tautan_tagihan():
    status = {"ord_" + "a" * 32: {"hadir": 2, "jumlah": 3, "tugas": 2, "belum": 1}}
    isi = ui.halaman_kelompok(_detail(anggota=[_anggota()], sesi=[_sesi(1, "2026-12-01T09:00:00")]),
                              GURU, TOKENS, tab="anggota", status_anggota=status)
    assert "hadir 2/3" in isi and "tugas 1 belum dikirim" in isi
    assert "admin-antrean-item" in isi and "Lihat tagihan" in isi
    assert "ord_" + "a" * 32 in isi


def test_tab_anggota_tugas_lengkap_bila_semua_sudah_dikirim():
    status = {"ord_" + "a" * 32: {"hadir": 1, "jumlah": 1, "tugas": 1, "belum": 0}}
    isi = ui.halaman_kelompok(_detail(anggota=[_anggota()]), GURU, TOKENS, tab="anggota", status_anggota=status)
    assert "tugas lengkap" in isi


def test_tab_anggota_strip_bila_status_tidak_terbaca():
    isi = ui.halaman_kelompok(_detail(anggota=[_anggota()]), GURU, TOKENS, tab="anggota", status_anggota=None)
    assert "hadir —" in isi and "tugas —" in isi


def test_tab_anggota_kosong_memakai_copy_mockup():
    isi = ui.halaman_kelompok(_detail(), GURU, TOKENS, tab="anggota")
    assert "Belum ada anggota." in isi and "admin-antrean-item" not in isi


def test_daftar_tunggu_keadaan_tampil_sebagai_chip():
    entri = [type("E", (), {"id": 1, "order_id": "ord_" + "b" * 32, "dibuat": "2026-11-28T02:00:00",
                            "urutan": 1, "sudah_ditempatkan": False})()]
    isi = ui.blok_tunggu(entri, {}, None, (), tawaran=None, siswa={}, nama_anak={})
    assert 'class="admin-chip admin-chip-netral"' in isi and "menunggu kursi" in isi


def _palsu_jurnal(hadir_per_mulai):
    def terkini(kunci, mulai, *, path=None):
        return {"topik": "", "hadir": {"ord_" + "a" * 32: hadir_per_mulai.get(mulai, "tidak")}}
    return terkini


def test_status_anggota_menghitung_hadir_dan_tugas_belum_dikirim(monkeypatch):
    monkeypatch.setattr(jurnal, "terkini", _palsu_jurnal({"2026-12-01T09:00:00": "hadir",
                                                          "2026-12-03T09:00:00": "tidak"}))
    monkeypatch.setattr(gtp, "tugas_untuk_pertemuan",
                        lambda kunci, mulai, siswa, *, path=None: {"sesi_id": 55} if mulai.startswith("2026-12-01") else None)
    monkeypatch.setattr(tugas_baca, "skor_ringkas", lambda kon, pasangan: {55: {"selesai": False, "benar": None,
                                                                                "total": 5}})
    monkeypatch.setattr(database, "buka", lambda *a, **k: contextlib.nullcontext(None))
    sesi = [_sesi(1, "2026-12-01T09:00:00"), _sesi(2, "2026-12-03T09:00:00"), _sesi(3, "2026-12-10T09:00:00")]
    hasil = baca.status_anggota(KELOMPOK_ID, sesi, [_anggota()], KINI)
    assert hasil == {"ord_" + "a" * 32: {"hadir": 1, "jumlah": 2, "tugas": 1, "belum": 1}}


def test_status_anggota_galat_jurnal_menjadi_strip_bukan_angka(monkeypatch):
    def rusak(kunci, mulai, *, path=None):
        raise jurnal.GalatCatatan("rusak")
    monkeypatch.setattr(jurnal, "terkini", rusak)
    monkeypatch.setattr(gtp, "tugas_untuk_pertemuan", lambda *a, **k: None)
    monkeypatch.setattr(database, "buka", lambda *a, **k: contextlib.nullcontext(None))
    hasil = baca.status_anggota(KELOMPOK_ID, [_sesi(1, "2026-12-01T09:00:00")], [_anggota()], KINI)
    assert hasil["ord_" + "a" * 32]["hadir"] is None and hasil["ord_" + "a" * 32]["tugas"] == 0
