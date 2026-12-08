"""Pembacaan Lomba per event (T4b): layar awal anak, Hasil, dan kartu orang tua hanya memakai sesi event penugasan.

Skenario: satu anak punya sesi di event lama yang sudah diarsipkan (Corexis) dan di event aktif baru. Angka event lama
tidak boleh ikut ke layar awal anak, banding/terbaik Hasil sesi event aktif, maupun kartu orang tua (akun dan tautan WA).
Sesi event lama dibuat lewat jalur store langsung supaya urutan id mengikuti skenario. Data sintetis di tmp_path.
"""
import sys
from collections import namedtuple
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import contest_anak as A  # noqa: E402
import contest_guru_http as GH  # noqa: E402
import contest_guru_pages as GP  # noqa: E402
import contest_assignment_store as AS  # noqa: E402
import contest_paket as PK  # noqa: E402
import contest_results as R  # noqa: E402
import contest_store as K  # noqa: E402
import database  # noqa: E402
import contest_awal as W  # noqa: E402
import contest_home as H  # noqa: E402
import contest_komponen as KP  # noqa: E402
import contest_pages as P  # noqa: E402
import orang_tua_kartu_lomba as kartu_lomba  # noqa: E402
from test_orang_tua_http import dunia  # noqa: E402,F401
from test_orang_tua_kartu_lomba import (  # noqa: E402,F401
    ID_KARTU, SEKARANG, _bagian_kartu, _halaman_raka, _jawaban, ortu,
)
from test_tautan_ortu_kartu_lomba import _tautan_get, tautan  # noqa: E402,F401

SENIN = PK.awal_hari_wib(SEKARANG) - 2 * PK.DETIK_PER_HARI   # Senin 16 Nov 2026, 00.00 WIB
X_ID = PK.PAKET_AKTIF.id                                       # event lama: Grand Final Corexis (diarsipkan)
Y_ID = "lomba_baru_uji"                                        # event aktif baru
NAMA_Y = "Lomba Baru Uji"
Skenario = namedtuple("Skenario", "x1 y1 x1b x2 y2")


@pytest.fixture
def kon(tmp_path, monkeypatch):
    monkeypatch.setenv("OSN_LOMBA", "1")
    monkeypatch.setenv("SAKELAR_BERKAS_DB", str(tmp_path / "tidak-ada-sakelar.db"))
    jalur = tmp_path / "dua-event.db"
    database.siapkan(jalur)
    with database.buka(jalur) as k:
        yield k


@pytest.fixture
def anak(kon):
    return database.tambah_siswa(kon, "Anak Sintetis Dua Event", pemilik="guru")


def _tambah_event_baru(kon):
    kon.execute(
        "INSERT INTO lomba_event(id, nama, nama_pendek, tanggal, status, kelas_min, kelas_maks, jumlah_soal, "
        "jumlah_isian, isian_simulasi, durasi_latihan_detik, durasi_simulasi_detik, target_harian, "
        "tampil_hitung_mundur, bank_id, diubah_epoch, diubah_oleh) "
        "VALUES (?, ?, 'Baru Uji', '2026-12-20', 'aktif', 1, 3, 10, 2, 5, 900, 3600, 2, 1, NULL, 1, 'uji')",
        (Y_ID, NAMA_Y))


def _tugaskan(kon, siswa, paket_id, epoch):
    AS.atur(kon, siswa, aktif=True, target_harian=None, tampil_hitung_mundur=None, durasi_latihan_detik=None,
            durasi_simulasi_detik=None, tanggal_lomba=None, nama_lomba=None, sekarang=epoch, oleh="guru-uji",
            paket_id=paket_id)


def _kerjakan(kon, siswa, mulai, *, paket_id, benar, terisi=10, lama=400, mode=PK.MODE_LATIHAN):
    sesi = K.mulai_atau_lanjut(kon, siswa, mulai, seed=mulai % 10_007, mode=mode, paket_id=paket_id)
    soal = kon.execute("SELECT nomor, jenis, kunci, pilihan_json FROM lomba_soal WHERE sesi_id = ? ORDER BY nomor",
                       (sesi.id,)).fetchall()
    for baris in soal[:terisi]:
        K.simpan_jawaban(kon, siswa, sesi.id, baris["nomor"], _jawaban(baris, baris["nomor"] <= benar), mulai + 1)
    K.kumpulkan(kon, siswa, sesi.id, mulai + lama)
    return sesi.id


def _dua_event_dan_isi(kon, siswa):
    """Corexis (lama) lalu event baru ditugaskan belakangan; Corexis diarsipkan di akhir.

    Latihan terbaik event lama 9 (sebelum Y), event baru 6 (terbaik Y); simulasi hanya di event lama.
    """
    _tugaskan(kon, siswa, X_ID, SENIN - PK.DETIK_PER_HARI)
    x1 = _kerjakan(kon, siswa, SENIN + 3600, paket_id=X_ID, benar=9)
    _tambah_event_baru(kon)
    _tugaskan(kon, siswa, Y_ID, SENIN)
    y1 = _kerjakan(kon, siswa, SENIN + 7200, paket_id=Y_ID, benar=5)
    x1b = _kerjakan(kon, siswa, SENIN + 10800, paket_id=X_ID, benar=7)
    x2 = _kerjakan(kon, siswa, SEKARANG - 7200, paket_id=X_ID, benar=12, terisi=15, lama=1200,
                   mode=PK.MODE_SIMULASI)
    y2 = _kerjakan(kon, siswa, SEKARANG - 3600, paket_id=Y_ID, benar=6)
    kon.execute("UPDATE lomba_event SET status = 'arsip' WHERE id = ?", (X_ID,))
    return Skenario(x1, y1, x1b, x2, y2)


def _semua_sesi_tanpa_filter(kon, siswa):
    """Pembanding (guard): riwayat tanpa filter event, supaya skenario benar-benar membedakan dua pembacaan."""
    return R.riwayat_sesi(kon, siswa, SEKARANG)


# --- layar awal anak: muat_ringkas ----------------------------------------------------------------

def test_muat_ringkas_hanya_memakai_sesi_event_penugasan_aktif(kon, anak):
    skenario = _dua_event_dan_isi(kon, anak)

    ringkas = A.muat_ringkas(kon, anak, SEKARANG)

    assert ringkas.paket.id == Y_ID
    assert (ringkas.nilai_terbaik, ringkas.nilai_terakhir, ringkas.terbaik_simulasi) == (6, 6, None)
    assert (ringkas.jumlah_terakhir, ringkas.selesai_hari_ini) == (10, 1)
    assert [s.sesi_id for s in ringkas.riwayat] == [skenario.y2, skenario.y1]


def test_guard_riwayat_tanpa_filter_memuat_kedua_event(kon, anak):
    skenario = _dua_event_dan_isi(kon, anak)

    semua = _semua_sesi_tanpa_filter(kon, anak)

    assert len(semua) == 5
    assert max(s.nilai for s in semua if s.mode == PK.MODE_LATIHAN) == 9
    assert semua[-1].sesi_id == skenario.y2


def test_muat_ringkas_baca_saja_jalur_tautan_memakai_event_penugasan_aktif(kon, anak):
    skenario = _dua_event_dan_isi(kon, anak)

    ringkas = A.muat_ringkas(kon, anak, SEKARANG, baca_saja=True)

    assert (ringkas.nilai_terbaik, ringkas.terbaik_simulasi) == (6, None)
    assert [s.sesi_id for s in ringkas.riwayat] == [skenario.y2, skenario.y1]


def test_layar_awal_anak_hanya_menampilkan_nilai_event_penugasan_aktif(kon, anak):
    skenario = _dua_event_dan_isi(kon, anak)

    isi = W.halaman_awal(A.muat_ringkas(kon, anak, SEKARANG)).decode("utf-8")

    assert "6/10" in isi and "9/10" not in isi and "12/35" not in isi
    assert P.alamat_hasil(skenario.y1) in isi and P.alamat_hasil(skenario.y2) in isi
    assert P.alamat_hasil(skenario.x1) not in isi and P.alamat_hasil(skenario.x2) not in isi
    assert 'aria-label="Target hari ini 1 dari 2"' in isi and 'aria-label="Target hari ini 2 dari 2"' not in isi


def test_kartu_beranda_hanya_menghitung_target_dan_nilai_event_penugasan_aktif(kon, anak):
    _dua_event_dan_isi(kon, anak)

    kartu = H.kartu_beranda(A.muat_ringkas(kon, anak, SEKARANG))

    assert "Nilai terakhir: 6/10" in kartu
    assert KP.blok_target(1, 2) in kartu and KP.blok_target(2, 2) not in kartu


# --- Hasil: banding dan terbaik per sesi event sendiri -----------------------------------------

def test_nilai_sebelumnya_hanya_membandingkan_dengan_sesi_event_yang_sama(kon, anak):
    skenario = _dua_event_dan_isi(kon, anak)

    assert A.nilai_sebelumnya(kon, anak, skenario.y1, SEKARANG) is None
    assert A.nilai_sebelumnya(kon, anak, skenario.y2, SEKARANG) == 5
    assert A.nilai_sebelumnya(kon, anak, skenario.x1b, SEKARANG) == 9
    assert A.nilai_sebelumnya(kon, anak, skenario.x2, SEKARANG) is None


def test_kalimat_banding_hasil_sesi_event_lama_tidak_membaca_event_baru(kon, anak):
    skenario = _dua_event_dan_isi(kon, anak)

    banding_y1 = A.kalimat_banding(5, A.nilai_sebelumnya(kon, anak, skenario.y1, SEKARANG))
    banding_x1b = A.kalimat_banding(7, A.nilai_sebelumnya(kon, anak, skenario.x1b, SEKARANG))

    assert banding_y1 == ""
    assert banding_x1b == "Turun 2 dari latihan sebelumnya"


def test_sesi_terbaik_hanya_dibandingkan_dalam_event_sesi_itu(kon, anak):
    skenario = _dua_event_dan_isi(kon, anak)

    assert A.sesi_terbaik(kon, anak, skenario.y2, SEKARANG) is True
    assert A.sesi_terbaik(kon, anak, skenario.y1, SEKARANG) is False
    assert A.sesi_terbaik(kon, anak, skenario.x1b, SEKARANG) is False
    assert A.sesi_terbaik(kon, anak, skenario.x2, SEKARANG) is True


# --- kartu Persiapan lomba orang tua: baca (akun) dan baca saja (tautan) -------------------------

def test_kartu_baca_hanya_memakai_sesi_event_penugasan_aktif(kon, anak, monkeypatch):
    monkeypatch.setattr(kartu_lomba, "nama_guru_pengubah", lambda _pengubah: "")
    _dua_event_dan_isi(kon, anak)

    for baca_saja in (False, True):
        data = kartu_lomba.baca(kon, anak, SEKARANG, baca_saja=baca_saja)

        assert data.nama_lomba == NAMA_Y
        assert (data.sesi_minggu_ini, data.target_minggu_ini) == (2, 6)
        assert data.nilai_terbaik_latihan == 6
        assert data.simulasi_terakhir is None


# --- HTTP: akun orang tua dan jalur tautan WA ---------------------------------------------------

def test_akun_orang_tua_hanya_memuat_event_penugasan_aktif(ortu):
    with ortu.server.buka() as kon:
        _dua_event_dan_isi(kon, ortu.a)

    kartu = _bagian_kartu(_halaman_raka(ortu))

    assert ID_KARTU in kartu
    assert "2/6 latihan minggu ini" in kartu and "Nilai terbaik Latihan: 6/10" in kartu
    assert "Simulasi terakhir" not in kartu and "9/10" not in kartu


def test_tautan_wa_hanya_memuat_event_penugasan_aktif(ortu, tautan):
    with ortu.server.buka() as kon:
        _dua_event_dan_isi(kon, ortu.a)

    kartu = _bagian_kartu(_tautan_get(tautan.a))

    assert "2/6 latihan minggu ini" in kartu and "Nilai terbaik Latihan: 6/10" in kartu
    assert "Simulasi terakhir" not in kartu and "9/10" not in kartu


# --- halaman Latihan guru lama (/anak/<id>/lomba): progres dan sering salah per event -------------------------

def _total_jenis(daftar) -> int:
    return sum(j.total for j in daftar)


def test_jenis_sering_salah_dengan_event_hanya_menghitung_sesi_event_itu(kon, anak):
    _dua_event_dan_isi(kon, anak)

    semua = R.jenis_sering_salah(kon, anak, SEKARANG, batas=100)
    event_baru = R.jenis_sering_salah(kon, anak, SEKARANG, batas=100, paket_id=Y_ID)

    assert _total_jenis(semua) > _total_jenis(event_baru)
    assert sum(j.salah for j in event_baru) == (10 - 5) + (10 - 6)


def test_halaman_latihan_guru_lama_hanya_memuat_sesi_event_penugasan(kon, anak, monkeypatch):
    monkeypatch.setattr(GH, "_sekarang", lambda: SEKARANG)
    skenario = _dua_event_dan_isi(kon, anak)
    siswa = kon.execute("SELECT * FROM siswa WHERE id = ?", (anak,)).fetchone()

    asli = R.jenis_sering_salah
    diminta = []
    monkeypatch.setattr(R, "jenis_sering_salah", lambda *a, **kw: diminta.append(kw.get("paket_id")) or asli(*a, **kw))

    isi = GH._progres(kon, siswa, ("guru", "guru"), False).decode("utf-8")

    assert diminta == [Y_ID]
    assert GP.alamat_detail(anak, skenario.y1) in isi and GP.alamat_detail(anak, skenario.y2) in isi
    for sesi_lama in (skenario.x1, skenario.x1b, skenario.x2):
        assert GP.alamat_detail(anak, sesi_lama) not in isi
