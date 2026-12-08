"""Lomba guru per event (perbaikan kebenaran T4b-C): angka anak dan target diambil dari event yang sedang dibuka.

Anak `a1` ditugaskan ke dua event: Corexis (`EVENT_ID`, aktif) dan event arsip `ARSIP`. Sesi dicatat lewat `paket_id`
masing-masing, jadi tiap event punya angka sendiri. Modul ini juga mengunci pilihan "Tidak ikut" (hanya bila DB sudah
termigrasi) dan galat 503 tanpa tulis bila migrasi belum berjalan. Data sintetis di `ServerUji` (tmp_path).
"""
from __future__ import annotations

import datetime
import re

import pytest

from test_guru_lomba_v2 import (  # noqa: F401 - `s` adalah fixture 7d, dipakai ulang
    EPOCH_UJI, EVENT_ID, SENIN_UJI, _aktifkan, _jawaban_benar, raw, s,
)
from test_guru_lomba_panel import (  # noqa: F401
    ARSIP, _hasil_tersimpan, _jawaban_salah, _tambah_event, _teks, _token_hasil,
)
import contest_assignment_store as AS  # noqa: E402
import contest_paket as PK  # noqa: E402
import contest_results as R  # noqa: E402
import contest_store as K  # noqa: E402
import guru_lomba_http as lomba_http  # noqa: E402
import lomba_hasil_resmi as hasil_resmi  # noqa: E402
import orang_tua_kartu_lomba as kartu  # noqa: E402

RUTE_HASIL = "/guru/lomba/hasil"
# Corexis bertanggal 12 Des 2026: Catat hasil dibuka pada hari lomba. Jam uji 13 Des 2026, 10.00 WIB.
EPOCH_HARI_LOMBA = int(datetime.datetime(2026, 12, 13, 3, 0, tzinfo=datetime.timezone.utc).timestamp())
PESAN_BELUM_SIAP = "Pilihan ini belum bisa dipakai. Coba lagi nanti."
KALIMAT_HASIL_TAMPIL = "Hasil tampil di halaman orang tua dan riwayat anak. Tidak wajib diisi."
PILIHAN_BARU = ["", "emas", "perak", "perunggu", "peserta", "tidak_ikut"]
PILIHAN_LAMA = ["", "emas", "perak", "perunggu", "peserta"]
LABEL_BARU = ["Pilih hasil", "Medali emas", "Medali perak", "Medali perunggu", "Peserta", "Tidak ikut"]
# Bentuk tabel sebelum `perlebar_hasil_resmi`: CHECK `hasil` belum memuat 'tidak_ikut'.
DDL_HASIL_SEBELUM = (
    "CREATE TABLE lomba_hasil_resmi (id INTEGER PRIMARY KEY, "
    "event_id TEXT NOT NULL REFERENCES lomba_event(id), "
    "siswa_id INTEGER NOT NULL REFERENCES siswa(id) ON DELETE CASCADE, "
    "hasil TEXT NOT NULL CHECK (hasil IN ('emas', 'perak', 'perunggu', 'peserta')), "
    "catatan TEXT CHECK (catatan IS NULL OR length(catatan) <= 200), "
    "dicatat_oleh TEXT NOT NULL DEFAULT '' CHECK (length(dicatat_oleh) <= 64), "
    "dicatat_epoch INTEGER NOT NULL, UNIQUE (event_id, siswa_id))",
    "CREATE INDEX IF NOT EXISTS idx_lomba_hasil_resmi_siswa ON lomba_hasil_resmi(siswa_id)",
)


@pytest.fixture()
def hari_lomba(s, monkeypatch):
    """Hari lomba sudah tiba: form Catat hasil tampil dan POST hasil diterima tanggalnya."""
    monkeypatch.setattr(lomba_http, "_sekarang", lambda: EPOCH_HARI_LOMBA)
    return s


def _dua_event(s) -> None:
    """Corexis aktif dan ARSIP (arsip) sama-sama ditugaskan ke a1."""
    _tambah_event(s, ARSIP, "arsip", "2026-11-20", "Latihan Lomba Uji Coba")
    _aktifkan(s, s.a1, ARSIP)
    _aktifkan(s, s.a1, EVENT_ID)


def _sesi_event(s, siswa_id: int, mulai: int, mode: str, *, benar: int, paket_id: str, durasi: int = 1200) -> None:
    """Satu sesi selesai di `paket_id`: 1..benar dijawab benar, sisanya salah; dikumpulkan `durasi` detik kemudian."""
    with s.buka() as kon:
        sesi = K.mulai_atau_lanjut(kon, siswa_id, mulai, seed=mulai % 10_007, mode=mode, paket_id=paket_id)
        soal = kon.execute("SELECT nomor, jenis, kunci, pilihan_json FROM lomba_soal WHERE sesi_id = ? ORDER BY nomor",
                           (sesi.id,)).fetchall()
        for baris in soal:
            jawaban = _jawaban_benar(baris) if baris["nomor"] <= benar else _jawaban_salah(baris)
            K.simpan_jawaban(kon, siswa_id, sesi.id, baris["nomor"], jawaban, mulai + 1)
        K.kumpulkan(kon, siswa_id, sesi.id, mulai + durasi)


def _atur_target(s, siswa_id: int, paket_id: str, target: int, sekarang: int) -> None:
    with s.buka() as kon:
        AS.atur(kon, siswa_id, aktif=True, target_harian=target, tampil_hitung_mundur=None,
                durasi_latihan_detik=None, durasi_simulasi_detik=None, tanggal_lomba=None, nama_lomba=None,
                sekarang=sekarang, oleh="guru", paket_id=paket_id)


def _halaman_event(s, event_id: str) -> str:
    kode, _, isi = raw(s, f"/guru/lomba?event={event_id}")
    assert kode == 200
    return _teks(isi)


def _jumlah_sesi_panel(s, event_id: str, siswa_id: int) -> int:
    kode, _, isi = raw(s, f"/guru/lomba?event={event_id}&anak={siswa_id}")
    assert kode == 200
    return len(re.findall(rb'href="/anak/%d/lomba/[0-9]+"' % siswa_id, isi))   # satu tautan soal per sesi


def _tabel_hasil_sebelum_migrasi(s) -> None:
    with s.buka() as kon:
        kon.execute("DROP TABLE lomba_hasil_resmi")
        for ddl in DDL_HASIL_SEBELUM:
            kon.execute(ddl)


def _pilihan_hasil(isi: bytes) -> tuple:
    """(nilai, label) pilihan pada select Hasil satu anak, dalam urutan tampil."""
    blok = re.search(rb'<select name="hasil"[^>]*>(.*?)</select>', isi, re.S)
    assert blok is not None, "pilihan Hasil tidak ditemukan"
    pasangan = re.findall(rb'<option value="([^"]*)"[^>]*>([^<]*)</option>', blok.group(1))
    return [n.decode() for n, _ in pasangan], [t.decode() for _, t in pasangan]


# --- angka per event: hanya sesi event yang dibuka ----------------------------------------------

def test_terbaik_dan_jumlah_sesi_hanya_dari_event_yang_dibuka(s):
    _dua_event(s)
    _sesi_event(s, s.a1, SENIN_UJI, PK.MODE_LATIHAN, benar=8, paket_id=EVENT_ID)
    _sesi_event(s, s.a1, SENIN_UJI + 3600, PK.MODE_LATIHAN, benar=6, paket_id=EVENT_ID)
    _sesi_event(s, s.a1, SENIN_UJI + 7200, PK.MODE_LATIHAN, benar=3, paket_id=ARSIP)

    corexis, arsip = _halaman_event(s, EVENT_ID), _halaman_event(s, ARSIP)

    assert "<b>8/10</b><small>terbaik</small>" in corexis and "<b>3/10</b>" not in corexis
    assert "<b>3/10</b><small>terbaik</small>" in arsip and "<b>8/10</b>" not in arsip
    assert _jumlah_sesi_panel(s, EVENT_ID, s.a1) == 2
    assert _jumlah_sesi_panel(s, ARSIP, s.a1) == 1


def test_latihan_minggu_ini_dan_belum_latihan_mengikuti_event_yang_dibuka(s):
    _dua_event(s)
    _sesi_event(s, s.a1, SENIN_UJI, PK.MODE_LATIHAN, benar=8, paket_id=EVENT_ID)
    _sesi_event(s, s.a1, SENIN_UJI + 3600, PK.MODE_LATIHAN, benar=6, paket_id=EVENT_ID)
    target = kartu.target_minggu_ini(2, EPOCH_UJI)     # target bawaan event 2 x hari ke-3 (Rabu)

    corexis, arsip = _halaman_event(s, EVENT_ID), _halaman_event(s, ARSIP)

    assert f"latihan 2/{target} minggu ini" in corexis
    assert f"latihan 0/{target} minggu ini" in arsip and f"latihan 2/{target} minggu ini" not in arsip
    assert "<b>0</b><span>anak belum latihan 3 hari</span>" in corexis
    assert "<b>1</b><span>anak belum latihan 3 hari</span>" in arsip


def test_simulasi_minggu_ini_hanya_dari_event_yang_dibuka(s):
    _dua_event(s)
    _sesi_event(s, s.a1, SENIN_UJI, PK.MODE_SIMULASI, benar=20, paket_id=EVENT_ID, durasi=1800)

    corexis, arsip = _halaman_event(s, EVENT_ID), _halaman_event(s, ARSIP)

    assert "<b>1</b><span>simulasi selesai</span>" in corexis
    assert "<b>0</b><span>simulasi selesai</span>" in arsip


def test_progres_dengan_paket_id_hanya_menghitung_sesi_event_itu(s):
    _dua_event(s)
    _sesi_event(s, s.a1, SENIN_UJI, PK.MODE_LATIHAN, benar=8, paket_id=EVENT_ID)
    _sesi_event(s, s.a1, SENIN_UJI + 3600, PK.MODE_LATIHAN, benar=6, paket_id=EVENT_ID)
    _sesi_event(s, s.a1, SENIN_UJI + 7200, PK.MODE_LATIHAN, benar=3, paket_id=ARSIP)

    with s.buka() as kon:
        corexis = R.progres(kon, s.a1, EPOCH_UJI, paket_id=EVENT_ID)
        arsip = R.progres(kon, s.a1, EPOCH_UJI, paket_id=ARSIP)
        semua = R.progres(kon, s.a1, EPOCH_UJI)

    assert (corexis.jumlah, arsip.jumlah, semua.jumlah) == (2, 1, 3)
    assert (corexis.terbaik, arsip.terbaik) == (8, 3)
    assert sum(n.total for n in corexis.per_topik_total) == 20
    assert sum(n.total for n in arsip.per_topik_total) == 10


# --- target dan hitung dari penugasan (siswa, event yang dibuka) --------------------------------

def test_target_latihan_per_event_memakai_penugasan_event_yang_dibuka(s):
    _dua_event(s)
    # Baris Corexis paling baru diubah: `AS.ambil` akan memilihnya untuk semua halaman bila memakai penugasan terpilih.
    _atur_target(s, s.a1, EVENT_ID, target=4, sekarang=EPOCH_UJI + 60)
    _atur_target(s, s.a1, ARSIP, target=1, sekarang=EPOCH_UJI)

    corexis, arsip = _halaman_event(s, EVENT_ID), _halaman_event(s, ARSIP)

    assert f"latihan 0/{kartu.target_minggu_ini(4, EPOCH_UJI)} minggu ini" in corexis
    assert f"latihan 0/{kartu.target_minggu_ini(1, EPOCH_UJI)} minggu ini" in arsip
    assert f"latihan 0/{kartu.target_minggu_ini(4, EPOCH_UJI)} minggu ini" not in arsip


# --- Catat hasil: "Tidak ikut" dan galat 503 tanpa tulis -------------------------------------------

def test_pilihan_hasil_urut_dengan_tidak_ikut_dan_kalimat_bawah_di_db_termigrasi(s, hari_lomba):
    _aktifkan(s, s.a1)

    kode, _, isi = raw(s, f"/guru/lomba?event={EVENT_ID}")

    assert kode == 200
    assert _pilihan_hasil(isi) == (PILIHAN_BARU, LABEL_BARU)
    assert KALIMAT_HASIL_TAMPIL in _teks(isi)


def test_pilihan_tidak_ikut_disembunyikan_di_db_lama_tanpa_memicu_migrasi(s, hari_lomba):
    _aktifkan(s, s.a1)
    _tabel_hasil_sebelum_migrasi(s)

    kode, _, isi = raw(s, f"/guru/lomba?event={EVENT_ID}")

    assert kode == 200 and _pilihan_hasil(isi)[0] == PILIHAN_LAMA
    with s.buka() as kon:
        assert hasil_resmi.menerima_tidak_ikut(kon) is False


def test_hasil_tidak_ikut_di_db_lama_dijawab_503_ramah_tanpa_tulis(s, hari_lomba):
    _aktifkan(s, s.a1)
    _tabel_hasil_sebelum_migrasi(s)
    token = _token_hasil(s, EVENT_ID)

    kode, _, isi = raw(s, RUTE_HASIL, data=[
        ("token", token), ("event", EVENT_ID), ("siswa", str(s.a1)), ("hasil", "tidak_ikut")])

    assert kode == 503 and PESAN_BELUM_SIAP in _teks(isi)
    assert _hasil_tersimpan(s) == []


def test_hasil_tidak_ikut_di_db_termigrasi_tersimpan(s, hari_lomba):
    _aktifkan(s, s.a1)
    token = _token_hasil(s, EVENT_ID)

    kode, header, _ = raw(s, RUTE_HASIL, data=[
        ("token", token), ("event", EVENT_ID), ("siswa", str(s.a1)), ("hasil", "tidak_ikut")])

    assert kode == 303 and "hasil=dicatat" in header["location"]
    assert _hasil_tersimpan(s) == [(EVENT_ID, s.a1, "tidak_ikut")]
