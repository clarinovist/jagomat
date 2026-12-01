"""Layar Ketersediaan guru (sisa mockup 30 Nov 2026): selisih jadwal, grid minggu, judul minggu, penanganan izin.

Data sintetis. Tanpa jaringan, tanpa data anak nyata.
"""
from __future__ import annotations

import re
from datetime import date

import pytest

import admin_store
import guru_izin
import guru_izin_aturan
import guru_izin_penanganan as penanganan
import guru_jadwal_tetap_aturan as aturan
import guru_jadwal_tetap_selisih as selisih
import guru_ketersediaan_pages as kp
import jadwal_store as js
import kapasitas_baca as kb
import kelas_kit
import schema_jadwal
import schema_tagihan_catatan

ADMIN = "admin_sintetis"
GURU_A = "akun_" + "a" * 32
GURU_B = "akun_" + "b" * 32
KINI = "2026-11-20T03:00:00"


def _b(teks):
    return aturan.urai_blok(teks)


@pytest.mark.parametrize("lama, baru, harapan", [
    (None, "7@600-720", ("Tambah Minggu 10.00–12.00",)),
    ("5@960-1080", "", ("Hapus Jumat 16.00–18.00",)),
    ("2@900-1020", "2@960-1080", ("Ubah Selasa 15.00–17.00 → 16.00–18.00",)),
    ("1@900-1020", "1@900-1020", ()),
    ("1@900-1020;5@960-1080", "1@900-1020;6@540-660",
     ("Hapus Jumat 16.00–18.00", "Tambah Sabtu 09.00–11.00")),
])
def test_ringkas_selisih_per_hari(lama, baru, harapan):
    assert selisih.ringkas_selisih(None if lama is None else _b(lama), _b(baru)) == harapan


def test_ringkas_hari_total_jam_dan_label_waktu():
    blok = _b("1@900-1020;1@1080-1200;3@960-1050")
    assert selisih.ringkas_hari(blok) == ("Senin 15.00–17.00, 18.00–20.00", "Rabu 16.00–17.30")
    assert selisih.total_jam(blok) == "5,5"
    assert selisih.total_jam(()) == "0"
    assert selisih.hari_jam_wib("2026-12-04T09:00:00") == "Jumat 16.00"


def test_judul_minggu_dalam_dan_lintas_bulan():
    assert kp.judul_minggu(date(2026, 12, 14)) == "Minggu 14–20 Des"
    assert kp.judul_minggu(date(2026, 12, 28)) == "Minggu 28 Des–3 Jan"


def test_status_sel_prioritas_terisi_izin_kosong_luar():
    ruas = [(900, 960, "kosong"), (960, 1020, "terisi"), (1200, 1260, "luar")]
    assert kp.status_sel(ruas, 15) == "kosong"
    assert kp.status_sel(ruas, 16) == "isi"
    assert kp.status_sel(ruas, 20) == "isi"
    assert kp.status_sel(ruas, 18) == "luar"
    assert kp.status_sel([(900, 1020, "izin")], 15) == "izin"


def test_bagian_pekan_grid_legenda_dan_hitungan():
    senin = date(2026, 12, 14)
    pekan = [(date(2026, 12, 14 + i), [(900, 1020, "terisi" if i == 0 else "kosong")] if i < 2 else [])
             for i in range(7)]
    isi = kp.bagian_pekan(pekan, senin, {"sebelum": None, "sesudah": "/guru/jadwal-tetap?minggu=2026-12-21",
                                         "ini": None})
    assert "Minggu 14–20 Des" in isi
    assert "2 terisi &middot; 2 kosong" in isi
    for label in ("Terisi murid", "Kosong, ditawarkan ke orang tua", "Di luar jadwal"):
        assert label in isi
    assert "minggu=2026-12-21" in isi


def test_bagian_pekan_galat_dan_kosong_tanpa_tabel():
    assert "belum bisa dibaca" in kp.bagian_pekan(None, date(2026, 12, 14))
    kosong = kp.bagian_pekan([(date(2026, 12, 14), [])], date(2026, 12, 14))
    assert "<table" not in kosong and "Belum ada jam tetap" in kosong


# --- penanganan izin -----------------------------------------------------------------------

@pytest.fixture()
def dunia(tmp_path, monkeypatch):
    monkeypatch.setenv("JADWAL_PRIVATE_DB", str(tmp_path / "jadwal-private.db"))
    monkeypatch.setattr(guru_izin_aturan, "aktif", lambda: True)
    path = kelas_kit.siapkan_db_kelas(tmp_path)
    schema_jadwal.migrasikan(path)
    schema_tagihan_catatan.migrasikan(path)
    with js.buka(path, tulis_data=True) as kon:
        tagihan = kelas_kit.lunas(kon, 1, "private", n=1)
        js.tempatkan(kon, ADMIN, tagihan.order_id, guru_id=GURU_A, tanggal="2026-11-23", jam="16:30",
                     sekarang=kelas_kit.SESUDAH_UPLOAD)
        pid = kon.execute("SELECT id FROM jadwal_pertemuan WHERE order_id=? AND ke=2", (tagihan.order_id,)).fetchone()[0]
    monkeypatch.setattr(admin_store, "BAWAAN", path)
    monkeypatch.setattr(kb, "guru_aktif", lambda: {GURU_A: "Kak Bayu", GURU_B: "Kak Sari"})
    return pid


def test_penanganan_izin_menyebut_pengganti_tanpa_nama_anak(dunia):
    izin_id = guru_izin.ajukan(GURU_A, "2026-12-05", "Acara keluarga", kini=KINI)
    guru_izin.putus(izin_id, guru_izin.PUTUSAN_SETUJU, oleh=ADMIN, kini=KINI)
    guru_izin.tetapkan_pengganti(dunia, izin_id=izin_id, cara=guru_izin.CARA_PENGGANTI, guru_id=GURU_B, oleh=ADMIN,
                                 kini=KINI)

    hasil = penanganan.teks_per_izin([izin_id])

    assert len(hasil[izin_id]) == 1
    kalimat = hasil[izin_id][0]
    assert kalimat.startswith("Sesi Private ") and kalimat.endswith("diajar Kak Sari.")


def test_penanganan_jadwal_ulang_dan_izin_lain_tidak_bocor(dunia):
    izin_id = guru_izin.ajukan(GURU_A, "2026-12-05", "Acara keluarga", kini=KINI)
    guru_izin.putus(izin_id, guru_izin.PUTUSAN_SETUJU, oleh=ADMIN, kini=KINI)
    guru_izin.tetapkan_pengganti(dunia, izin_id=izin_id, cara=guru_izin.CARA_JADWAL_ULANG, guru_id=None, oleh=ADMIN,
                                 kini=KINI)

    assert penanganan.teks_per_izin([izin_id])[izin_id][0].endswith("dijadwal ulang dengan orang tua.")
    assert penanganan.teks_per_izin([izin_id + 1]) == {}
    assert penanganan.teks_per_izin([]) == {}


def test_grid_selalu_09_sampai_20_dan_meluas_bila_ada_ruas_di_luar():
    senin = date(2026, 12, 14)
    pekan = [(date(2026, 12, 14 + i), [(960, 1020, "terisi")] if i == 0 else []) for i in range(7)]
    isi = kp.bagian_pekan(pekan, senin)
    jam = re.findall(r'<th scope="row" class="kt-jam">(\d\d\.\d\d)</th>', isi)
    assert jam[0] == "09.00" and jam[-1] == "20.00" and len(jam) == 12
    luas = kp.bagian_pekan([(date(2026, 12, 14), [(420, 480, "terisi"), (1260, 1320, "kosong")])], senin)
    jam = re.findall(r'<th scope="row" class="kt-jam">(\d\d\.\d\d)</th>', luas)
    assert jam[0] == "07.00" and jam[-1] == "21.00"
