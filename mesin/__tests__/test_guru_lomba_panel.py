"""Lomba guru T4b-C: ringkasan, baris anak, panel samping, Atur lewat panel, dan perbaikan tahap B (P1-P3).

Memakai fixture `s` dan helper dari test_guru_lomba_v2: dua guru, anak sintetis (a1-a4, `lain`), Corexis aktif di EVENT_ID.
Event tambahan (arsip, aktif kedua) dibuat per tes. Waktu dipalsukan lewat fixture `s` (EPOCH_UJI, Rabu 2 Des 2026).
"""
from __future__ import annotations

import re

import pytest

from test_guru_lomba_v2 import (  # noqa: F401 - `s` adalah fixture 7d, dipakai ulang
    ADMIN, EVENT_ID, GURU, SENIN_UJI, _aktifkan, _ambil, _jawaban_benar, _penugasan, _tidak_ada, _token, raw, s,
)
import contest_core as C  # noqa: E402
import contest_guru_pages as H  # noqa: E402
import contest_paket as PK  # noqa: E402
import contest_store as K  # noqa: E402

ARSIP = "uji_arsip"
EVENT_KEDUA = "uji_aktif_kedua"
RUTE_TUGASKAN = "/guru/lomba/tugaskan"
RUTE_HASIL = "/guru/lomba/hasil"
BELUM_ANAK = "Belum ada anak yang kamu tugaskan ke lomba ini."


def _tambah_event(s, event_id: str, status: str, tanggal: str, nama: str) -> None:
    with s.buka() as kon:
        kon.execute(
            "INSERT INTO lomba_event(id, nama, nama_pendek, tanggal, status, kelas_min, kelas_maks, jumlah_soal, "
            "jumlah_isian, isian_simulasi, durasi_latihan_detik, durasi_simulasi_detik, target_harian, "
            "tampil_hitung_mundur, bank_id, diubah_epoch, diubah_oleh) "
            "VALUES (?, ?, 'Latihan Uji', ?, ?, 1, 3, 10, 2, 5, 600, 1800, 2, 0, NULL, 1, 'uji')",
            (event_id, nama, tanggal, status))


def _teks(isi: bytes) -> str:
    return isi.decode("utf-8")


def _panel(s, event_id: str, siswa_id, auth=GURU):
    return raw(s, f"/guru/lomba?event={event_id}&anak={siswa_id}", auth=auth)


def _token_hasil(s, event_id: str) -> str:
    _, _, isi = raw(s, f"/guru/lomba?event={event_id}")
    awal = isi.index(b'action="' + RUTE_HASIL.encode() + b'"')
    cocok = re.search(rb'name="token" value="([^"]+)"', isi[awal:])
    assert cocok is not None, "token Catat hasil tidak ditemukan"
    return cocok.group(1).decode()


def _token_tugaskan(s, event_id: str) -> str:
    _, _, isi = raw(s, f"/guru/lomba?event={event_id}")
    return _token(isi)


def _hasil_tersimpan(s) -> list:
    with s.buka() as kon:
        return [tuple(b) for b in kon.execute(
            "SELECT event_id, siswa_id, hasil FROM lomba_hasil_resmi ORDER BY id").fetchall()]


def _target(s, siswa_id: int):
    return _ambil(s, siswa_id).target_harian


def _jawaban_salah(baris) -> str:
    if baris["jenis"] == "isian":
        return str(int(baris["kunci"]) + 1)
    benar = _jawaban_benar(baris)
    return next(h for h in C.HURUF if h != benar)


def _sesi(s, siswa_id: int, mulai: int, mode: str, *, benar: int, durasi: int = 1200) -> int:
    """Satu sesi selesai: nomor 1..benar dijawab benar, sisanya salah; dikumpulkan `durasi` detik sesudah mulai."""
    with s.buka() as kon:
        sesi = K.mulai_atau_lanjut(kon, siswa_id, mulai, seed=mulai % 10_007, mode=mode)
        soal = kon.execute("SELECT nomor, jenis, kunci, pilihan_json FROM lomba_soal WHERE sesi_id = ? ORDER BY nomor",
                           (sesi.id,)).fetchall()
        for baris in soal:
            jawaban = _jawaban_benar(baris) if baris["nomor"] <= benar else _jawaban_salah(baris)
            K.simpan_jawaban(kon, siswa_id, sesi.id, baris["nomor"], jawaban, mulai + 1)
        K.kumpulkan(kon, siswa_id, sesi.id, mulai + durasi)
        return sesi.id


# --- P1: hasil event arsip tetap bisa dicatat walau anak sudah ditugaskan ke event aktif baru -------

def test_hasil_event_arsip_tetap_bisa_dicatat_setelah_anak_ditugaskan_ke_event_aktif(s):
    _tambah_event(s, ARSIP, "arsip", "2026-11-20", "Latihan Lomba Uji Coba")
    _aktifkan(s, s.a1, ARSIP)
    _aktifkan(s, s.a1, EVENT_ID)
    token = _token_hasil(s, ARSIP)

    kode, header, _ = raw(s, RUTE_HASIL, data=[
        ("token", token), ("event", ARSIP), ("siswa", str(s.a1)), ("hasil", "perak")])

    assert kode == 303 and "hasil=dicatat" in header["location"]
    assert _hasil_tersimpan(s) == [(ARSIP, s.a1, "perak")]


def test_hasil_ditolak_400_tanpa_tulis_bila_anak_tidak_punya_penugasan_ke_event_itu(s):
    _tambah_event(s, ARSIP, "arsip", "2026-11-20", "Latihan Lomba Uji Coba")
    _aktifkan(s, s.a1, ARSIP)
    token = _token_hasil(s, ARSIP)

    kode, _, _ = raw(s, RUTE_HASIL, data=[
        ("token", token), ("event", ARSIP), ("siswa", str(s.a2)), ("hasil", "perak")])

    assert kode == 400
    assert _hasil_tersimpan(s) == []


def test_hasil_ditolak_400_bila_anak_hanya_punya_penugasan_aktif_ke_event_lain(s):
    _tambah_event(s, ARSIP, "arsip", "2026-11-20", "Latihan Lomba Uji Coba")
    _aktifkan(s, s.a1, ARSIP)
    _aktifkan(s, s.a2, EVENT_ID)
    token = _token_hasil(s, ARSIP)

    kode, header, _ = raw(s, RUTE_HASIL, data=[
        ("token", token), ("event", ARSIP), ("siswa", str(s.a2)), ("hasil", "perak")])

    assert kode == 400 and "location" not in header
    assert _hasil_tersimpan(s) == []


# --- P2: event aktif tanpa anak guru tampil; gerbang menu dan halaman tetap ---------------------------

def test_event_aktif_tanpa_anak_guru_tampil_dengan_teks_kosong_dan_form_tugaskan(s):
    _aktifkan(s, s.a1)
    _tambah_event(s, EVENT_KEDUA, "aktif", "2027-03-06", "Olimpiade Uji 2027")

    kode, _, isi = raw(s, f"/guru/lomba?event={EVENT_KEDUA}")

    teks = _teks(isi)
    assert kode == 200
    assert f'<option value="{EVENT_KEDUA}" selected>' in teks
    assert BELUM_ANAK in teks
    assert f'name="event" value="{EVENT_KEDUA}"' in teks


def test_guru_tanpa_anak_ditugaskan_dapat_404_identik_dan_tidak_melihat_menu(s):
    _tambah_event(s, EVENT_KEDUA, "aktif", "2027-03-06", "Olimpiade Uji 2027")
    tidak_ada = _tidak_ada(s)

    assert raw(s, f"/guru/lomba?event={EVENT_KEDUA}")[::2] == (tidak_ada[0], tidak_ada[1])
    assert raw(s, f"/guru/lomba?event={EVENT_ID}")[::2] == (tidak_ada[0], tidak_ada[1])
    assert raw(s, "/guru/lomba")[::2] == (tidak_ada[0], tidak_ada[1])
    kode, _, isi = raw(s, RUTE_TUGASKAN, data=[
        ("token", "tanpa-token"), ("event", EVENT_KEDUA), ("siswa", str(s.a1))])
    assert (kode, isi) == tidak_ada
    assert _penugasan(s) == []
    _, _, menu = raw(s, "/guru/jadwal-mengajar")
    assert b'href="/guru/lomba"' not in menu


def test_tugaskan_ke_event_aktif_kedua_diterima_untuk_anak_yang_belum_aktif(s):
    _aktifkan(s, s.a1)
    _tambah_event(s, EVENT_KEDUA, "aktif", "2027-03-06", "Olimpiade Uji 2027")
    token = _token_tugaskan(s, EVENT_KEDUA)

    kode, header, _ = raw(s, RUTE_TUGASKAN, data=[
        ("token", token), ("event", EVENT_KEDUA), ("siswa", str(s.a2))])

    assert kode == 303 and "hasil=ditugaskan" in header["location"]
    assert _ambil(s, s.a2).paket_id == EVENT_KEDUA


# --- P3: pengaturan hanya untuk penugasan ke event AKTIF; kembali tervalidasi -------------------------

def test_pengaturan_event_arsip_404_tanpa_tulis(s):
    _tambah_event(s, ARSIP, "arsip", "2026-11-20", "Latihan Lomba Uji Coba")
    _aktifkan(s, s.a1, ARSIP)

    kode, _, _ = raw(s, f"/anak/{s.a1}/lomba/pengaturan", data=[("aktif", "1"), ("target", "5")])

    assert kode == 404
    assert _target(s, s.a1) is None


def test_pengaturan_panel_tanpa_penugasan_aktif_404_dan_tidak_membuat_baris(s):
    kode, _, _ = raw(s, f"/anak/{s.a2}/lomba/pengaturan", data=[
        ("aktif", "1"), ("target", "5"), ("event", EVENT_ID), ("kembali", H.alamat_panel(EVENT_ID, s.a2))])

    assert kode == 404
    assert _penugasan(s) == []


def test_pengaturan_panel_ke_event_aktif_tersimpan_lalu_kembali_ke_panel(s):
    _aktifkan(s, s.a1)
    kembali = H.alamat_panel(EVENT_ID, s.a1)

    kode, header, _ = raw(s, f"/anak/{s.a1}/lomba/pengaturan", data=[
        ("aktif", "1"), ("target", "3"), ("hitung_mundur", "0"), ("event", EVENT_ID), ("kembali", kembali)])

    assert kode == 303 and header["location"] == kembali + "&hasil=atur"
    assert _target(s, s.a1) == 3


def test_pengaturan_panel_durasi_tak_sah_kembali_ke_panel_dengan_galat_tanpa_tulis(s):
    _aktifkan(s, s.a1)
    kembali = H.alamat_panel(EVENT_ID, s.a1)

    kode, header, _ = raw(s, f"/anak/{s.a1}/lomba/pengaturan", data=[
        ("aktif", "1"), ("target", "3"), ("durasi_latihan", "3"), ("event", EVENT_ID), ("kembali", kembali)])

    assert kode == 303 and header["location"] == kembali + "&galat=durasi"
    assert _target(s, s.a1) is None


@pytest.mark.parametrize("kembali_mentah", [
    "//evil.example/guru/lomba?event={e}&anak={a}",
    "https://evil.example/guru/lomba?event={e}&anak={a}",
    "/guru/lomba?event={e}&anak={a}&x=1",
    "/anak/{a}/lomba",
    "/guru/lomba?event={e}&anak=99",
    "/guru/lomba?event=lain&anak={a}",
    "/guru/lomba?event={e}",
    "/guru/lomba?event={e}&anak={a}#atas",
    "/guru/lomba\\?event={e}&anak={a}",
    "/guru/lomba?event={e}&anak={a}\r\nSet-Cookie: x=1",
])
def test_kembali_tidak_aman_ditolak_400_tanpa_tulis(s, kembali_mentah):
    _aktifkan(s, s.a1)
    kembali = kembali_mentah.format(e=EVENT_ID, a=s.a1)

    kode, header, _ = raw(s, f"/anak/{s.a1}/lomba/pengaturan", data=[
        ("aktif", "1"), ("target", "3"), ("event", EVENT_ID), ("kembali", kembali)])

    assert kode == 400 and "location" not in header
    assert _target(s, s.a1) is None


def test_halaman_latihan_lama_guru_dialihkan_ke_panel_bila_anak_ada_di_event_aktif(s):
    _aktifkan(s, s.a1)

    kode, header, _ = raw(s, f"/anak/{s.a1}/lomba")

    assert kode == 303 and header["location"] == H.alamat_panel(EVENT_ID, s.a1)


def test_halaman_latihan_lama_admin_tetap_halaman_lama(s):
    _aktifkan(s, s.a1)

    kode, _, isi = raw(s, f"/anak/{s.a1}/lomba", auth=ADMIN)

    assert kode == 200 and b'name="target"' in isi and b"Mode Lomba" in isi


def test_halaman_latihan_lama_arsip_tampil_baca_saja_tanpa_form(s):
    _tambah_event(s, ARSIP, "arsip", "2026-11-20", "Latihan Lomba Uji Coba")
    _aktifkan(s, s.a1, ARSIP)

    kode, _, isi = raw(s, f"/anak/{s.a1}/lomba")

    assert kode == 200 and b"Event sudah diarsipkan" in isi
    assert f'action="/anak/{s.a1}/lomba/pengaturan"'.encode() not in isi


# --- C1-C3: ringkasan, baris anak, panel samping ----------------------------------------------------

def test_panel_menampilkan_judul_topik_sesi_dan_form_atur_untuk_anak(s):
    _aktifkan(s, s.a1)
    sesi_id = _sesi(s, s.a1, SENIN_UJI, PK.MODE_SIMULASI, benar=20, durasi=1800)

    kode, _, isi = _panel(s, EVENT_ID, s.a1)

    teks = _teks(isi)
    assert kode == 200
    assert 'Anak Sintetis A1 <span class="v2-sub">Latihan dan simulasi</span>' in teks
    assert "Atur untuk Anak Sintetis A1" in teks
    assert "Bawaan dari event. Ubah di sini hanya untuk Anak Sintetis A1." in teks
    assert f'action="/anak/{s.a1}/lomba/pengaturan"' in teks
    assert f"/anak/{s.a1}/lomba/{sesi_id}" in teks
    assert "Simulasi" in teks and "35 soal" in teks


def test_panel_asal_kumpul_tampil_sebagai_tidak_dihitung(s):
    _aktifkan(s, s.a1)
    _sesi(s, s.a1, SENIN_UJI, PK.MODE_LATIHAN, benar=3, durasi=60)

    kode, _, isi = _panel(s, EVENT_ID, s.a1)

    assert kode == 200 and "Asal kumpul: 1 menit, 10 terisi. Tidak dihitung." in _teks(isi)


def test_panel_anak_tidak_ditugaskan_atau_milik_guru_lain_404_identik(s):
    _aktifkan(s, s.a1)
    tidak_ada = _tidak_ada(s)

    for siswa in (s.a3, s.lain, "abc"):
        kode, _, isi = _panel(s, EVENT_ID, siswa)
        assert (kode, isi) == tidak_ada


def test_panel_event_arsip_baca_saja_tanpa_form_atur(s):
    _tambah_event(s, ARSIP, "arsip", "2026-11-20", "Latihan Lomba Uji Coba")
    _aktifkan(s, s.a1, ARSIP)
    _sesi(s, s.a1, SENIN_UJI, PK.MODE_LATIHAN, benar=5)

    kode, _, isi = _panel(s, ARSIP, s.a1)

    teks = _teks(isi)
    assert kode == 200 and "Event sudah diarsipkan" in teks and "Atur untuk" not in teks


def test_ringkasan_dan_baris_menampilkan_terbaik_latihan_dan_simulasi_minggu_ini(s):
    _aktifkan(s, s.a1)
    _sesi(s, s.a1, SENIN_UJI, PK.MODE_LATIHAN, benar=8)
    _sesi(s, s.a1, SENIN_UJI + 3600, PK.MODE_SIMULASI, benar=20, durasi=1800)

    kode, _, isi = raw(s, "/guru/lomba")

    teks = _teks(isi)
    assert kode == 200
    assert "<b>8/10</b><small>terbaik</small>" in teks  # nilai terbaik Latihan saja, Simulasi tidak dihitung
    assert "<b>1</b><span>simulasi selesai</span>" in teks
    assert "<b>1</b><span>anak kamu ditugaskan</span>" in teks


def test_baris_anak_tanpa_sesi_menampilkan_chip_tiga_hari_belum_latihan(s):
    _aktifkan(s, s.a2)

    kode, _, isi = raw(s, "/guru/lomba")

    teks = _teks(isi)
    assert kode == 200 and "3 hari belum latihan" in teks
    assert f'href="/guru/lomba?event={EVENT_ID}&amp;anak={s.a2}"' in teks


# --- token form Atur di panel (Low #4, 4 Des 2026) ----------------------------------------------------------

def _token_atur(isi: bytes) -> str:
    form = isi[isi.index(b'form-atur" method="post"'):]
    cocok = re.search(rb'name="token" value="([^"]+)"', form)
    assert cocok is not None, "token form Atur tidak ditemukan"
    return cocok.group(1).decode()


def test_form_atur_panel_membawa_token_yang_diterima(s):
    _aktifkan(s, s.a1)
    kembali = H.alamat_panel(EVENT_ID, s.a1)
    token = _token_atur(_panel(s, EVENT_ID, s.a1)[2])

    kode, header, _ = raw(s, f"/anak/{s.a1}/lomba/pengaturan", data=[
        ("token", token), ("aktif", "1"), ("target", "3"), ("event", EVENT_ID), ("kembali", kembali)])

    assert kode == 303 and header["location"] == kembali + "&hasil=atur"
    assert _target(s, s.a1) == 3


def test_token_tugaskan_tidak_berlaku_untuk_atur_403_tanpa_tulis(s):
    _aktifkan(s, s.a1)
    kembali = H.alamat_panel(EVENT_ID, s.a1)

    kode, _, _ = raw(s, f"/anak/{s.a1}/lomba/pengaturan", data=[
        ("token", _token_tugaskan(s, EVENT_ID)), ("aktif", "1"), ("target", "3"), ("event", EVENT_ID),
        ("kembali", kembali)])

    assert kode == 403 and _target(s, s.a1) is None
