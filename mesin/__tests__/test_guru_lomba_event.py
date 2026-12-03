"""Panel Guru v2 Lomba (T4b-B): pemilih event aktif dan arsip, gerbang per aksi, Catat hasil setelah arsip, dan menu.

Memakai fixture dan helper 7d (`test_guru_lomba_v2`), data sintetis di `ServerUji`. Event tambahan ditanam langsung di
`lomba_event` (arsip, draf, tanpa tanggal) dengan bentuk yang dibaca `contest_event` (isian 2 dan 5, 10 soal). Jam uji
default = 2 Des 2026 (sebelum Corexis 12 Des); test yang butuh hari lomba memajukan jam lewat `guru_lomba_http._sekarang`.
"""
from __future__ import annotations

import dataclasses
import datetime
import re
import sqlite3

import pytest

import contest_paket as PK
import guru_lomba_baca as baca
import guru_lomba_http as lomba_http
from test_guru_lomba_v2 import (  # noqa: F401 - `s` adalah fixture 7d, dipakai ulang
    EVENT_ID, GURU_LAIN, _aktifkan, _ambil, _penugasan, _tidak_ada, _token, _token_halaman, raw, s,
)

UTC = datetime.timezone.utc
ARSIP = "uji_arsip"
TANPA_TANGGAL = "uji_tanpa_tanggal"
DRAF = "uji_draf"
LAIN = "uji_arsip_lain"
EPOCH_UJI = int(datetime.datetime(2026, 12, 2, 3, 0, tzinfo=UTC).timestamp())
EPOCH_HARI_LOMBA = int(datetime.datetime(2026, 12, 13, 3, 0, tzinfo=UTC).timestamp())
RUTE_TUGASKAN = "/guru/lomba/tugaskan"
RUTE_HASIL = "/guru/lomba/hasil"
MENU_LOMBA = b'href="/guru/lomba"'


def _tambah_event(s, event_id: str, status: str, tanggal, nama: str) -> None:
    with s.buka() as kon:
        kon.execute(
            "INSERT INTO lomba_event(id, nama, nama_pendek, tanggal, status, kelas_min, kelas_maks, jumlah_soal, "
            "jumlah_isian, isian_simulasi, durasi_latihan_detik, durasi_simulasi_detik, target_harian, "
            "tampil_hitung_mundur, bank_id, diubah_epoch, diubah_oleh) "
            "VALUES (?, ?, 'Latihan Uji', ?, ?, 1, 3, 10, 2, 5, 600, 1800, 2, 0, NULL, 1, 'uji')",
            (event_id, nama, tanggal, status))


def _token_hasil_event(s, event_id: str) -> str:
    """Token form Catat hasil di halaman event itu (token Tugaskan, bila ada, tampil sebelum form ini)."""
    _, _, isi = raw(s, f"/guru/lomba?event={event_id}")
    awal = isi.index(b'action="' + RUTE_HASIL.encode() + b'"')
    cocok = re.search(rb'name="token" value="([^"]+)"', isi[awal:])
    assert cocok is not None, "token Catat hasil tidak ditemukan"
    return cocok.group(1).decode()


def _hasil_tersimpan(s) -> list:
    with s.buka() as kon:
        return [tuple(b) for b in kon.execute(
            "SELECT event_id, siswa_id, hasil, catatan, dicatat_oleh FROM lomba_hasil_resmi ORDER BY id").fetchall()]


def _opsi(teks: str) -> list:
    return re.findall(r'<option value="([^"]*)"', teks)


@pytest.fixture()
def dunia(s):
    """Corexis aktif (a1), arsip (a2), tanpa tanggal (a4), draf (a3), arsip milik guru lain (lain)."""
    _tambah_event(s, ARSIP, "arsip", "2026-11-20", "Latihan Lomba Uji Coba")
    _tambah_event(s, TANPA_TANGGAL, "arsip", None, "Latihan Tanpa Tanggal")
    _tambah_event(s, DRAF, "draf", "2026-12-20", "Latihan Draf")
    _tambah_event(s, LAIN, "arsip", "2026-11-01", "Latihan Milik Guru Lain")
    _aktifkan(s, s.a1)
    _aktifkan(s, s.a2, ARSIP)
    _aktifkan(s, s.a3, DRAF)
    _aktifkan(s, s.a4, TANPA_TANGGAL)
    _aktifkan(s, s.lain, LAIN)
    return s


# --- pemilih event ----------------------------------------------------------------------------------

def test_pemilih_memuat_event_aktif_dan_arsip_milik_anak_guru_saja(dunia):
    kode, _, isi = raw(dunia, "/guru/lomba")
    teks = isi.decode("utf-8")

    assert kode == 200
    assert EVENT_ID in _opsi(teks) and ARSIP in _opsi(teks) and TANPA_TANGGAL in _opsi(teks)
    assert DRAF not in _opsi(teks) and LAIN not in _opsi(teks)
    assert "Arsip: Latihan Lomba Uji Coba" in teks
    assert f"{PK.PAKET_AKTIF.nama}</option>" in teks


def test_pemilih_mengurutkan_aktif_dulu_lalu_arsip_terbaru(dunia):
    _, _, isi = raw(dunia, "/guru/lomba")

    urutan = [v for v in _opsi(isi.decode("utf-8")) if v in (EVENT_ID, ARSIP, TANPA_TANGGAL)]
    assert urutan == [EVENT_ID, ARSIP, TANPA_TANGGAL]


def test_tanpa_parameter_memilih_event_aktif_bawaan(dunia):
    _, _, isi = raw(dunia, "/guru/lomba")
    teks = isi.decode("utf-8")

    assert f'<option value="{EVENT_ID}" selected>' in teks
    assert f'href="/guru/lomba?event={EVENT_ID}&amp;anak={dunia.a1}"' in teks        # Atur tampil untuk event aktif


def test_tanpa_parameter_jatuh_ke_arsip_bila_guru_tidak_punya_anak_di_event_aktif(s):
    _tambah_event(s, ARSIP, "arsip", "2026-11-20", "Latihan Lomba Uji Coba")
    _aktifkan(s, s.a2, ARSIP)

    _, _, isi = raw(s, "/guru/lomba")
    teks = isi.decode("utf-8")

    assert f'<option value="{ARSIP}" selected>' in teks
    assert 'action="/guru/lomba/tugaskan"' not in teks


def test_event_arsip_dibuka_tanpa_kartu_tugaskan_dan_tanpa_tautan_atur(dunia):
    kode, _, isi = raw(dunia, f"/guru/lomba?event={ARSIP}")
    teks = isi.decode("utf-8")

    assert kode == 200
    assert 'action="/guru/lomba/tugaskan"' not in teks
    assert f'href="/anak/{dunia.a2}/lomba"' not in teks
    assert 'action="/guru/lomba/hasil"' in teks           # tanggal lomba sudah lewat: hasil tetap bisa dicatat


@pytest.mark.parametrize("event", [DRAF, LAIN, "tidak_ada"])
def test_event_draf_asing_atau_tak_ada_404_identik(dunia, event):
    acuan = _tidak_ada(dunia)

    kode, _, isi = raw(dunia, f"/guru/lomba?event={event}")

    assert (kode, isi) == acuan


def test_event_arsip_milik_guru_lain_404_identik_dan_tampil_untuk_pemiliknya(dunia):
    kode_asing, _, isi_asing = raw(dunia, f"/guru/lomba?event={ARSIP}", auth=GURU_LAIN)
    kode_milik, _, _ = raw(dunia, f"/guru/lomba?event={LAIN}", auth=GURU_LAIN)

    assert (kode_asing, isi_asing) == _tidak_ada(dunia, auth=GURU_LAIN)
    assert kode_milik == 200


# --- gerbang per aksi -------------------------------------------------------------------------------

def test_tugaskan_ke_event_arsip_404_identik_tanpa_tulis(dunia):
    token = _token_halaman(dunia)
    acuan = _tidak_ada(dunia)
    sebelum = _penugasan(dunia)

    kode, _, isi = raw(dunia, RUTE_TUGASKAN, data=[("token", token), ("event", ARSIP), ("siswa", str(dunia.a4))])

    assert (kode, isi) == acuan
    assert _penugasan(dunia) == sebelum


@pytest.mark.parametrize("event", [LAIN, DRAF, "tidak_ada"])
def test_tugaskan_ke_event_asing_atau_draf_404_identik_tanpa_tulis(dunia, event):
    token = _token_halaman(dunia)
    acuan = _tidak_ada(dunia)
    sebelum = _penugasan(dunia)

    kode, _, isi = raw(dunia, RUTE_TUGASKAN, data=[("token", token), ("event", event), ("siswa", str(dunia.a4))])

    assert (kode, isi) == acuan
    assert _penugasan(dunia) == sebelum


def test_tugaskan_ke_event_aktif_lewat_parameter_event_sukses(dunia):
    token = _token_halaman(dunia)

    kode, header, _ = raw(dunia, RUTE_TUGASKAN, data=[("token", token), ("event", EVENT_ID), ("siswa", str(dunia.a4))])

    assert kode == 303 and header["location"] == f"/guru/lomba?hasil=ditugaskan&event={EVENT_ID}"
    assert _ambil(dunia, dunia.a4).paket_id == EVENT_ID


def test_catat_hasil_event_arsip_untuk_anak_sendiri_tersimpan(dunia):
    token = _token_hasil_event(dunia, ARSIP)

    kode, header, _ = raw(dunia, RUTE_HASIL,
                          data=[("token", token), ("event", ARSIP), ("siswa", str(dunia.a2)), ("hasil", "emas")])

    assert kode == 303 and header["location"] == f"/guru/lomba?hasil=dicatat&event={ARSIP}"
    assert _hasil_tersimpan(dunia) == [(ARSIP, dunia.a2, "emas", None, "guru")]


def test_catat_hasil_event_arsip_untuk_anak_guru_lain_404_identik_tanpa_tulis(dunia):
    _aktifkan(dunia, dunia.lain, ARSIP)           # anak guru lain SUDAH ditugaskan ke arsip ini
    token = _token_hasil_event(dunia, ARSIP)
    acuan = _tidak_ada(dunia)

    kode, _, isi = raw(dunia, RUTE_HASIL,
                       data=[("token", token), ("event", ARSIP), ("siswa", str(dunia.lain)), ("hasil", "perak")])

    assert (kode, isi) == acuan
    assert _hasil_tersimpan(dunia) == []


def test_catat_hasil_event_arsip_oleh_guru_lain_404_identik_tanpa_tulis(dunia):
    kode_halaman, _, isi_halaman = raw(dunia, f"/guru/lomba?event={LAIN}", auth=GURU_LAIN)
    token = _token(isi_halaman)                   # token milik guru lain untuk arsip miliknya sendiri
    acuan = _tidak_ada(dunia, auth=GURU_LAIN)

    kode, _, isi = raw(dunia, RUTE_HASIL, auth=GURU_LAIN,
                       data=[("token", token), ("event", ARSIP), ("siswa", str(dunia.a2)), ("hasil", "emas")])

    assert kode_halaman == 200
    assert (kode, isi) == acuan
    assert _hasil_tersimpan(dunia) == []


def test_catat_hasil_event_asing_404_identik_tanpa_tulis(dunia):
    token = _token_halaman(dunia)                 # token untuk Corexis; a1 tidak punya penugasan di LAIN
    acuan = _tidak_ada(dunia)

    kode, _, isi = raw(dunia, RUTE_HASIL,
                       data=[("token", token), ("event", LAIN), ("siswa", str(dunia.a1)), ("hasil", "emas")])

    assert (kode, isi) == acuan
    assert _hasil_tersimpan(dunia) == []


def test_catat_hasil_event_draf_404_identik_tanpa_tulis(dunia):
    token = _token_halaman(dunia)
    acuan = _tidak_ada(dunia)

    kode, _, isi = raw(dunia, RUTE_HASIL,
                       data=[("token", token), ("event", DRAF), ("siswa", str(dunia.a3)), ("hasil", "emas")])

    assert (kode, isi) == acuan
    assert _hasil_tersimpan(dunia) == []


# --- hari lomba (WIB) -------------------------------------------------------------------------------

def test_halaman_sebelum_hari_lomba_hanya_judul_dan_muncul_setelah(dunia):
    _, _, isi = raw(dunia, "/guru/lomba")
    teks = isi.decode("utf-8")

    assert "Catat hasil lomba" in teks and "Muncul setelah Sabtu, 12 Des" in teks
    assert 'action="/guru/lomba/hasil"' not in teks


def test_catat_hasil_sebelum_hari_lomba_400_tanpa_tulis(dunia, monkeypatch):
    monkeypatch.setattr(lomba_http, "_sekarang", lambda: EPOCH_HARI_LOMBA)
    token = _token_hasil_event(dunia, EVENT_ID)   # form hanya tampil saat hari lomba; token dibawa ke hari sebelumnya
    monkeypatch.setattr(lomba_http, "_sekarang", lambda: EPOCH_UJI)

    kode, _, _ = raw(dunia, RUTE_HASIL, data=[("token", token), ("siswa", str(dunia.a1)), ("hasil", "emas")])

    assert kode == 400 and _hasil_tersimpan(dunia) == []


def test_event_tanpa_tanggal_form_catat_hasil_tetap_tampil(dunia):
    _, _, isi = raw(dunia, f"/guru/lomba?event={TANPA_TANGGAL}")
    teks = isi.decode("utf-8")

    assert 'action="/guru/lomba/hasil"' in teks and "Muncul setelah" not in teks


@pytest.mark.parametrize("epoch_utc, boleh", [
    (datetime.datetime(2026, 12, 11, 16, 59, tzinfo=UTC), False),   # 11 Des 23.59 WIB
    (datetime.datetime(2026, 12, 11, 17, 0, tzinfo=UTC), True),     # 12 Des 00.00 WIB
])
def test_hasil_dicatat_mulai_00_00_wib_hari_lomba(epoch_utc, boleh):
    paket = dataclasses.replace(PK.PAKET_AKTIF, tanggal_lomba=datetime.date(2026, 12, 12))

    assert baca.hasil_boleh_dicatat(paket, int(epoch_utc.timestamp())) is boleh


def test_hasil_tanpa_tanggal_lomba_selalu_boleh_dicatat():
    paket = dataclasses.replace(PK.PAKET_AKTIF, tanggal_lomba=None)

    assert baca.hasil_boleh_dicatat(paket, EPOCH_UJI) is True


# --- menu Lomba (KP-26 diperluas) ------------------------------------------------------------------

def test_menu_lomba_tampil_untuk_arsip_yang_anaknya_belum_punya_hasil(s):
    _tambah_event(s, ARSIP, "arsip", "2026-11-20", "Latihan Lomba Uji Coba")
    _aktifkan(s, s.a2, ARSIP)

    _, _, isi = raw(s, "/guru/jadwal-mengajar")

    assert MENU_LOMBA in isi


def test_menu_lomba_hilang_setelah_semua_anak_arsip_punya_hasil(s):
    _tambah_event(s, ARSIP, "arsip", "2026-11-20", "Latihan Lomba Uji Coba")
    _aktifkan(s, s.a2, ARSIP)
    token = _token_hasil_event(s, ARSIP)
    kode, _, _ = raw(s, RUTE_HASIL, data=[("token", token), ("event", ARSIP), ("siswa", str(s.a2)), ("hasil", "peserta")])

    _, _, isi = raw(s, "/guru/jadwal-mengajar")

    assert kode == 303 and MENU_LOMBA not in isi


def test_menu_lomba_tidak_tampil_untuk_arsip_milik_guru_lain(s):
    _tambah_event(s, LAIN, "arsip", "2026-11-01", "Latihan Milik Guru Lain")
    _aktifkan(s, s.lain, LAIN)

    _, _, isi = raw(s, "/guru/jadwal-mengajar")

    assert MENU_LOMBA not in isi


def test_menu_lomba_fail_closed_saat_baca_anak_gagal(s, monkeypatch):
    _aktifkan(s, s.a1)

    def _galat(*_args, **_kwargs):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(baca, "anak_guru", _galat)
    _, _, isi = raw(s, "/guru/jadwal-mengajar")

    assert MENU_LOMBA not in isi
